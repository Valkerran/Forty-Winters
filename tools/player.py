"""Turns notes into what the C64 writes 50 times a second: 24 SID voices and 7 sampler channels."""
import numpy as np
import samples

FPS = 985248 / 19656
CHIP = [0x00, 0x20, 0x80, 0xA0, 0x40, 0x60, 0xC0, 0xE0]     # even = left, odd = right
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(n):
    """'Bb4' -> 70"""
    k = NAMES[n[0]] + n.count("#") - n[1:].count("b")
    return k + 12 * (int(n[-1]) + 1)


def notes(text, tr=0):
    """'G4:1.5 A4:.5 -:1 | E4:3' -> [(start beat, beats, midi)]"""
    out, t = [], 0.0
    for w in text.replace("|", " ").split():
        n, d = w.split(":")
        d = float(d)
        if n != "-":
            out.append((t, d, midi(n) + tr))
        t += d
    return out


QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "sus": (0, 5, 7), "dim": (0, 3, 6), "add9": (0, 4, 7, 14), "5": (0, 7, 12), "9": (0, 4, 10, 14)}


def chords(text, tr=0):
    """'C:3 G7:3 F/A:3' -> [(start, beats, root class, pitch classes, bass class)]"""
    out, t = [], 0.0
    for w in text.replace("|", " ").split():
        c, d = w.split(":")
        c, _, b = c.partition("/")
        r = c[0] + ("#" if c[1:2] == "#" else "b" if c[1:2] == "b" else "")
        root = (NAMES[r[0]] + r.count("#") - r[1:].count("b") + tr) % 12
        pcs = [(root + q) % 12 for q in QUAL[c[len(r):]]]
        bass = root if not b else (NAMES[b[0]] + b.count("#") - b[1:].count("b") + tr) % 12
        out.append((t, float(d), root, pcs, bass))
        t += float(d)
    return out


def at(ch, beat):
    for c in ch:
        if c[0] <= beat < c[0] + c[1]:
            return c
    return ch[-1]


# lock: the waveform starts from zero with every note (test bit), so that the same bass note left
# and right adds up. Without it the two are in any phase, and some notes cancel out.
# waveform bits: 1 gate, $10 triangle, $20 saw, $40 pulse, $80 noise, 4 ring, 2 sync
INST = {
    "lead":  dict(w=0x40, ad=0x07, sr=0xA8, pw=0x700, pwd=0x260, pwr=.35, vib=(14, 13, 5.6)),
    "lead2": dict(w=0x20, ad=0x18, sr=0x99, pw=0x800, vib=(12, 11, 5.3)),
    "chip":  dict(w=0x40, ad=0x09, sr=0x78, pw=0x500, pwd=0x300, pwr=.6, vib=(10, 18, 6.3)),
    "flute": dict(w=0x10, ad=0x48, sr=0xA8, vib=(14, 12, 5.2)),
    "soft":  dict(w=0x10, ad=0x69, sr=0x9A, vib=(20, 8, 4.8)),
    "pad":   dict(w=0x20, ad=0xA9, sr=0x9B, vib=(30, 5, 4.6)),
    "padp":  dict(w=0x40, ad=0x99, sr=0x8B, pw=0x800, pwd=0x500, pwr=.17),
    "stab":  dict(w=0x20, ad=0x07, sr=0x37),
    "pluck": dict(w=0x40, ad=0x08, sr=0x06, pw=0x300, pwd=0x120, pwr=.8),
    "pizz":  dict(w=0x10, ad=0x06, sr=0x04, lock=1),
    "bell":  dict(w=0x10, ad=0x0A, sr=0x0A),
    "ring":  dict(w=0x14, ad=0x0A, sr=0x0A),
    "arp":   dict(w=0x40, ad=0x06, sr=0x46, pw=0x400, pwd=0x200, pwr=.5),
    "bass":  dict(w=0x40, ad=0x08, sr=0x88, pw=0x600, pwd=0x200, pwr=.3),
    "sub":   dict(w=0x10, ad=0x18, sr=0xA9, lock=1),
    "sbass": dict(w=0x20, ad=0x07, sr=0x67, lock=1),
}
# drums: a wave and a frequency for each frame
DRUM = {
    "kick": [(0x81, 6000), (0x41, 3400), (0x11, 2100), (0x11, 1400), (0x11, 950), (0x11, 700), (0x10, 520), (0x10, 420)],
    "snare": [(0x81, 14000), (0x41, 4300), (0x81, 11000), (0x81, 9800), (0x80, 9000), (0x80, 8200), (0x80, 7600)],
    "hat": [(0x81, 52000), (0x80, 60000), (0x80, 60000)],
    "tom": [(0x81, 9000), (0x11, 5200), (0x11, 4300), (0x11, 3500), (0x10, 2900), (0x10, 2400), (0x10, 2000)],
}


class Player:
    def __init__(self, frames):
        self.n = frames
        self.v = {(c, k): [] for c in range(8) for k in range(3)}
        self.vol = np.full((8, frames), 12.0)
        self.cut = np.full((8, frames), 1200.0)
        self.res = np.zeros((8, frames), int)
        self.route = np.zeros((8, frames), int)
        self.mode = np.full((8, frames), 0x10)
        self.smp = []                                      # frame, name, midi, volume, pan, frames or None, attack

    # --- SID ---
    def note(self, chip, voice, f, dur, m, inst, vel=1.0, det=0.0, arp=None, slide=0):
        if 0 <= f < self.n and dur > 0:
            self.v[chip, voice].append((int(round(f)), int(round(dur)), m, inst, vel, det, arp, slide))

    def pair(self, p, voice, f, dur, m, inst, vel=1.0, det=5.0, **k):
        """The same note left and right, slightly out of tune against each other."""
        self.note(2 * p, voice, f, dur, m, inst, vel, det, **k)
        self.note(2 * p + 1, voice, f, dur, m, inst, vel, -det, **k)

    def drum(self, chip, voice, f, kind):
        self.v[chip, voice].append((int(round(f)), len(DRUM[kind]), None, kind, 1.0, 0, None, 0))

    def ramp(self, arr, chips, f0, f1, a, b=None, shape=1.0):
        f0, f1 = int(max(0, f0)), int(min(self.n, f1))
        if f1 > f0:
            x = np.linspace(0, 1, f1 - f0) ** shape
            for c in chips:
                arr[c, f0:f1] = a + ((a if b is None else b) - a) * x

    def filt(self, chips, f0, f1, cut0, cut1=None, res=4, route=7, mode=0x10):
        self.ramp(self.cut, chips, f0, f1, cut0, cut1)
        f0, f1 = int(f0), int(f1)
        for c in chips:
            self.res[c, f0:f1], self.route[c, f0:f1], self.mode[c, f0:f1] = res, route, mode

    # --- sampler ---
    def play(self, name, f, m=None, vol=.8, pan=0.0, dur=None, attack=0, release=12, prio=1):
        """pan -1 .. 1; dur in frames for the looped ones."""
        if 0 <= f < self.n:
            self.smp.append((int(round(f)), name, m, vol, pan, None if dur is None else int(round(dur)), attack, release, prio))

    # --- to registers ---
    def sid_frames(self):
        n = self.n
        ev = [[] for _ in range(n)]
        pwev = [[] for _ in range(n)]
        for (c, k), lst in self.v.items():
            lst.sort(key=lambda q: q[0])
            fr, pw = np.zeros(n, int), np.zeros(n, int)
            ct = np.zeros(n, int); ad = np.zeros(n, int); sr = np.zeros(n, int)
            lock = np.zeros(n, bool)
            for i, (f, d, m, inst, vel, det, arp, slide) in enumerate(lst):
                nxt = lst[i + 1][0] if i + 1 < len(lst) else n
                if nxt == f:
                    continue
                end = min(nxt, n)
                L = end - f
                if L <= 0:
                    continue
                t = np.arange(L)
                if inst in DRUM:
                    tab = DRUM[inst]
                    for j in range(min(L, len(tab))):
                        ct[f + j], fr[f + j] = tab[j]
                    if L > len(tab):
                        ct[f + len(tab):end] = tab[-1][0] & 0xF0; fr[f + len(tab):end] = tab[-1][1]
                    pw[f:end] = 0x800
                    ad[f:end], sr[f:end] = 0x00, 0xA7 if inst != "hat" else 0x54
                else:
                    I = INST[inst]
                    cents = np.full(L, float(det))
                    if "vib" in I:
                        dl, dp, rt = I["vib"]
                        cents += dp * np.sin(2 * np.pi * rt * (t - dl) / FPS) * np.clip((t - dl) / 14, 0, 1)
                    semi = np.zeros(L)
                    if arp:
                        semi = np.array(arp)[(t // 1) % len(arp)].astype(float)
                    if slide:
                        semi += slide * np.exp(-t / 2.2)
                    h = samples.hz(m + semi + cents / 100)
                    fr[f:end] = np.clip(np.round(h * 16777216 / 985248), 0, 65535)
                    if "pw" in I:
                        pw[f:end] = np.clip(I["pw"] + I.get("pwd", 0) * np.sin(2 * np.pi * I.get("pwr", 0) * (f + t) / FPS + c * 1.3), 60, 4000)
                    g = min(d, L if nxt >= n else L - 2)   # the gate closes two frames before the next note
                    ct[f:f + max(g, 1)] = I["w"] | 1
                    lock[f] = "lock" in I
                    ct[f + max(g, 1):end] = I["w"]
                    s = int(round((I["sr"] >> 4) * vel))
                    a, dcy = I["ad"] >> 4, I["ad"] & 15
                    ad[f:end] = I["ad"]; sr[f:end] = min(s, 15) << 4 | I["sr"] & 15
                if nxt < n and L > 3:                      # hard restart: envelope to zero in time
                    ad[end - 2:end] = 0; sr[end - 2:end] = 0
                    ct[end - 2:end] &= 0xFE
            b = CHIP[c] + 7 * k
            old = [None] * 7
            for f in range(n):
                new = (fr[f] & 255, fr[f] >> 8, pw[f] & 255, pw[f] >> 8, ct[f], ad[f], sr[f])
                gateon = (ct[f] & 1) and (f == 0 or not ct[f - 1] & 1)
                if gateon and lock[f]:                     # the envelope is at zero now, a frame earlier it may not be
                    ev[f].append((b + 4, int(ct[f] & 0xF0 | 8)))
                for r in ((5, 6, 0, 1, 2, 3, 4)):
                    if new[r] != old[r] or (gateon and r == 4):
                        (pwev if r == 2 and not gateon else ev)[f].append((b + r, int(new[r])))
                        old[r] = new[r]
        for c in range(8):
            b = CHIP[c]
            old = [None] * 4
            cu = np.clip(np.round(self.cut[c]), 0, 2047).astype(int)
            vo = np.clip(np.round(self.vol[c]), 0, 15).astype(int)
            for f in range(n):
                new = (cu[f] & 7, cu[f] >> 3, int(self.res[c, f]) << 4 | int(self.route[c, f]), int(self.mode[c, f]) | vo[f])
                for r in range(4):
                    if new[r] != old[r]:
                        ev[f].append((b + 21 + r, int(new[r])))
                        old[r] = new[r]
        # not more than the C64's buffer holds: slow parts of the pulse width can wait
        for f in range(n):
            room = 104 - len(ev[f])
            keep = pwev[f][:max(room, 0)] if f % 2 == 0 or len(pwev[f]) < 6 else []
            ev[f] = ev[f] + keep
        return ev

    def sampler_frames(self, show):
        """Gives the notes to the seven channels. Returns events per frame, and the notes as played."""
        n = self.n
        ev = [[] for _ in range(n)]
        num, info, played = {}, {}, []
        free = [0] * 7
        cur = [None] * 7
        for f, name, m, vol, pan, dur, attack, release, prio in sorted(self.smp, key=lambda q: (q[0], -q[8])):
            pn = min((1, 4, 7, 11, 14), key=lambda q: abs(q - 7.5 - pan * 7.5))
            if name in samples.LOW and m is not None and m < samples.LOW[name][1]:
                name = samples.LOW[name][0]
            if name not in info:
                info[name] = samples.render(name)
                info[name] = (len(info[name][0]),) + info[name][1:]
            if (name, pn) not in num:
                x, rate, root, loop = samples.render(name)
                num[name, pn] = show.sample(x, rate, 0, pn, loop)
            ln, rate, root, loop = info[name]
            r = rate * 2 ** (((m if m is not None else root) - root) / 12)
            length = int(ln / r * FPS) + 1 if not loop else (dur or 100) + release
            # a free channel, else the one that has played longest among the less important
            idle = [k for k in range(7) if free[k] <= f]
            if idle:
                k = min(idle, key=lambda q: free[q])
            else:
                c = [q for q in range(7) if cur[q][1] <= prio]
                if not c:
                    continue
                k = min(c, key=lambda q: (cur[q][1], cur[q][0]))
            free[k], cur[k] = f + length, (f, prio)
            played.append([f, name, r, vol, pn, dur, attack, release, k, length])
        # a stolen channel's volume curve ends where the next note starts
        nextat = [n] * 7
        for p in reversed(played):
            p.append(nextat[p[8]]); nextat[p[8]] = p[0]
        for f, name, r, vol, pan, dur, attack, release, k, length, stop in played:
            b = k << 5
            div = samples.divider(r)
            v0 = 0 if attack else round(vol * 63)
            ev[f] += [(b | 0x1F, num[name, pan]), (b | 0x1B, div & 255), (b | 0x1C, div >> 8), (b | 0x1E, v0)]
            last = v0
            if dur is not None or attack:
                end = min(f + length, stop, n)
                for g in range(f + 1, end):
                    e = min(1, (g - f) / attack) if attack else 1
                    if dur is not None and g > f + dur:
                        e *= max(0, 1 - (g - f - dur) / release)
                    v = round(vol * 63 * e)
                    if v != last:
                        ev[g].append((b | 0x1E, v)); last = v
                if dur is not None and f + length < min(stop, n):
                    ev[f + length].append((b | 0x1D, 0))
        return ev, played
