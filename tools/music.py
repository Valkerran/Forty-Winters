"""The score: carols from the public domain, arranged as one suite for 24 SID voices and samples."""
import numpy as np
from player import Player, at, chords, midi, notes

# ---- where everything happens, in frames ------------------------------------------------------
CUE = {}
_t = 0
for _n, _l in (("prologue", 864), ("house", 1728), ("room", 1920), ("tv", 640), ("tunnel", 1920), ("years", 2040), ("attic", 1500),
               ("flight", 3024), ("door", 1728), ("type", 1200), ("joy", 1920), ("wish", 1920), ("coda", 760)):
    CUE[_n] = _t
    _t += _l
CUE["end"] = _t

# ---- the tunes, in C -------------------------------------------------------------------------
SILENT = ("G4:1.5 A4:.5 G4:1 E4:3 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 B4:3 C5:2 C5:1 G4:3 "
          "A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 "
          "D5:2 D5:1 F5:1.5 D5:.5 B4:1 C5:3 E5:3 C5:1 G4:1 E4:1 G4:1.5 F4:.5 D4:1 C4:6")
SILENT_CH = "C:12 G:3 G7:3 C:6 F:6 C:6 F:6 C:6 G:3 G7:3 C:3 C7:3 C:3 G7:3 C:6"
DECK = ("G4:1.5 F4:.5 E4:1 D4:1 C4:1 D4:1 E4:1 C4:1 D4:.5 E4:.5 F4:.5 D4:.5 E4:1.5 D4:.5 C4:1 B3:1 C4:2 ")
DECKB = ("D4:1.5 E4:.5 F4:1 D4:1 E4:1.5 F4:.5 G4:1 D4:1 E4:.5 F#4:.5 G4:1 A4:.5 B4:.5 C5:1 B4:1 A4:1 G4:2 "
         "G4:1.5 F4:.5 E4:1 D4:1 C4:1 D4:1 E4:1 C4:1 A4:.5 A4:.5 A4:.5 A4:.5 G4:1.5 F4:.5 E4:1 D4:1 C4:2 ")
DECK_CH = "C:8 G7:2 C:2 C/G:1 G7:1 C:2 "
DECKB_CH = "G7:4 C:2 G:2 Am:1 G:1 D7:2 G:1 D7:1 G:2 C:8 F:2 C:2 C/G:1 G7:1 C:2 "
JINGLE = ("E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 G4:1 C4:1.5 D4:.5 E4:4 F4:1 F4:1 F4:1.5 F4:.5 F4:1 E4:1 E4:1 E4:.5 E4:.5 E4:1 D4:1 D4:1 E4:1 D4:2 G4:2 "
          "E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 G4:1 C4:1.5 D4:.5 E4:4 F4:1 F4:1 F4:1.5 F4:.5 F4:1 E4:1 E4:1 E4:.5 E4:.5 G4:1 G4:1 F4:1 D4:1 C4:4 ")
JINGLE_CH = "C:16 F:4 C:4 D7:4 G7:4 C:16 F:4 C:4 G7:4 C:4 "
DASH = "G3:1 E4:1 D4:1 C4:1 G3:3 G3:.5 G3:.5 G3:1 E4:1 D4:1 C4:1 A3:4 A3:1 F4:1 E4:1 D4:1 B3:4 G4:1 G4:1 F4:1 D4:1 E4:4 "
DASH_CH = "C:8 C:4 F:4 F:4 G:4 G7:4 C:4 "
AULD = ("C4:1.5 C4:.5 C4:1 E4:1 D4:1.5 C4:.5 D4:1 E4:1 C4:1.5 C4:.5 E4:1 G4:1 A4:3 A4:1 G4:1.5 E4:.5 E4:1 C4:1 D4:1.5 C4:.5 D4:1 E4:1 C4:1.5 A3:.5 A3:1 G3:1 C4:3 A4:1 "
        "G4:1.5 E4:.5 E4:1 C4:1 D4:1.5 C4:.5 D4:1 A4:1 G4:1.5 E4:.5 E4:1 G4:1 A4:3 A4:1 G4:1.5 E4:.5 E4:1 C4:1 D4:1.5 C4:.5 D4:1 E4:1 C4:1.5 A3:.5 A3:1 G3:1 C4:4 ")
AULD_CH = "C:4 G7:4 C:2 C7:2 F:4 C:4 G7:4 F:2 G7:2 C:4 C:4 G7:4 C:2 C7:2 F:4 C:4 G7:4 F:2 G7:2 C:4 "
JOY = ("C5:2 B4:1.5 A4:.5 G4:3 F4:1 E4:2 D4:2 C4:3 G4:1 A4:3 A4:1 B4:3 B4:1 C5:3 C5:1 C5:1 B4:1 A4:1 G4:1 G4:1.5 F4:.5 E4:1 C5:1 C5:1 B4:1 A4:1 G4:1 G4:1.5 F4:.5 E4:1 E4:1 "
       "E4:1 E4:1 E4:1 E4:.5 F4:.5 G4:3 F4:.5 E4:.5 D4:1 D4:1 D4:1 D4:.5 E4:.5 F4:3 E4:.5 D4:.5 C4:1 C5:2 A4:1 G4:1.5 F4:.5 E4:1 F4:1 E4:2 D4:2 C4:4 ")
JOY_CH = "C:2 G:2 C:3 F:1 C/G:2 G7:2 C:4 F:4 G:4 C:4 C:4 C:4 C:4 C:4 C:4 C:4 G7:4 G7:4 C:2 F:2 C:3 F:1 C/G:2 G7:2 C:4 "
WISH = ("C5:1 C5:.5 D5:.5 C5:.5 B4:.5 A4:1 A4:1 A4:1 D5:1 D5:.5 E5:.5 D5:.5 C5:.5 B4:1 G4:1 G4:1 E5:1 E5:.5 F5:.5 E5:.5 D5:.5 C5:1 A4:1 G4:.5 G4:.5 A4:1 D5:1 B4:1 C5:2 G4:1 ")
WISH_CH = "C:3 F:3 D7:3 G:3 E7:3 Am:3 F:1 G7:2 C:3 "
TIDE = "C5:1 C5:1 C5:1 B4:2 B4:1 C5:1 B4:1 A4:1 G4:2 D5:1 E5:1 D5:1 C5:1 G5:1 G4:1 G4:.5 G4:.5 A4:1 D5:1 B4:1 C5:2 G4:1 "
TIDE_CH = "C:3 G:3 Am:1 D7:2 G:3 C:3 G:3 F:1 G7:2 C:3 "


def below(ch, beat, m, gap=3):
    """The nearest note of the chord under a melody note: a second voice that always fits."""
    pcs = at(ch, beat)[3]
    for k in range(m - gap, m - 14, -1):
        if k % 12 in pcs:
            return k
    return m - 12


def voicing(ch, lo, hi, n=3):
    """Chords as n close notes between lo and hi, each voice moving as little as it can."""
    out, prev = [], None
    for t, d, root, pcs, bass in ch:
        best = None
        cand = [m for m in range(lo, hi + 1) if m % 12 in pcs]
        for i in range(len(cand) - n + 1):
            v = cand[i:i + n]
            need = len(set(q % 12 for q in v)) + (2 if (root + 4) % 12 in [q % 12 for q in v] or (root + 3) % 12 in [q % 12 for q in v] else 0)
            c = -need * 6 + (sum(abs(a - b) for a, b in zip(v, prev)) if prev else abs(sum(v) / n - (lo + hi) / 2))
            if best is None or c < best[0]:
                best = (c, v)
        prev = best[1]
        out.append((t, d, prev))
    return out


def near(pc, lo):
    return lo + (pc - lo) % 12


class Section:
    """A stretch of music with a steady beat: writes notes given in beats."""

    def __init__(self, p, start, beat):
        self.p, self.f0, self.b = p, start, beat

    def f(self, beat):
        return self.f0 + beat * self.b

    def lead(self, ns, inst="lead", pair=0, voice=0, vel=1.0, legato=.92, det=5, tr=0, off=0.0):
        for t, d, m in ns:
            self.p.pair(pair, voice, self.f(t + off), max(3, d * self.b * legato), m + tr, inst, vel, det)

    def one(self, ns, chip, voice, inst, vel=1.0, legato=.92, tr=0, off=0.0, det=0, arp=None):
        for t, d, m in ns:
            self.p.note(chip, voice, self.f(t + off), max(3, d * self.b * legato), m + tr, inst, vel, det, arp)

    def second(self, ns, ch, off=0.0, tr=0, **k):
        self.lead([(t, d, below(ch, t + off, m)) for t, d, m in ns], voice=k.pop("voice", 1), off=off, tr=tr, **k)

    def echo(self, ns, delay=.75, inst="flute", vel=.45, tr=0, off=0.0, pair=0):
        """Left and right in turn, later and softer."""
        for i, (t, d, m) in enumerate(ns):
            self.p.note(2 * pair + i % 2, 2, self.f(t + off + delay), max(3, min(d, 1.0) * self.b * .8), m + tr, inst, vel)

    def pad(self, ch, inst="pad", pair=1, lo=55, hi=74, vel=1.0, det=7, legato=.97, off=0.0):
        for t, d, v in voicing(ch, lo, hi):
            for i, m in enumerate(v):
                self.p.pair(pair, i, self.f(t + off), d * self.b * legato, m, inst, vel, det if i != 1 else -det)

    def bass(self, ch, pat, inst="bass", pair=3, voice=0, lo=33, vel=1.0, det=0, off=0.0):
        """pat: (beat in the chord's grid, beats, 'r' root / 'b' bass / '5' fifth / 'o' octave), every `span` beats."""
        span, steps = pat
        end = ch[-1][0] + ch[-1][1]
        n = int(np.ceil((end - ch[0][0]) / span))
        for k in range(n):
            for bt, d, w in steps:
                t = ch[0][0] + k * span + bt
                if t >= end - 1e-6:
                    continue
                c = at(ch, t)
                r = near(c[4], lo)
                m = {"r": near(c[2], lo), "b": r, "5": near((c[2] + 7) % 12, lo - 3), "o": r + 12}[w]
                self.p.pair(pair, voice, self.f(t + off), d * self.b * .88, m, inst, vel, det)

    def arps(self, ch, step=.25, inst="pluck", pair=2, voice=0, lo=67, order=(0, 1, 2, 3, 4, 3, 2, 1), vel=.8, chips=(0, 1), off=0.0, legato=.9, accent=None):
        end = ch[-1][0] + ch[-1][1]
        t, i = ch[0][0], 0
        while t < end - 1e-6:
            c = at(ch, t)
            tones = sorted(near(q, lo) for q in c[3][:3]); tones += [q + 12 for q in tones]
            m = tones[order[i % len(order)] % len(tones)]
            v = vel * (1.15 if accent and i % accent == 0 else 1)
            self.p.note(2 * pair + chips[i % len(chips)], voice, self.f(t + off), step * self.b * legato * (len(chips) if len(set(chips)) > 1 else 1), m, inst, min(v, 1.3))
            t += step; i += 1

    def drums(self, pat, beats, start=0.0, sampled=0.0, chips=(6, 7), voice=1, vol=.6):
        """pat: (length in beats, [(beat, kind)])"""
        span, hits = pat
        k = 0
        while k * span < beats - 1e-6:
            for bt, kind in hits:
                t = k * span + bt
                if t < beats - 1e-6:
                    f = self.f(start + t)
                    if kind in ("kick", "snare", "tom"):
                        for c in chips: self.p.drum(c, voice, f, kind)
                        if sampled and kind != "tom": self.p.play(kind, f, vol=sampled, prio=2)
                    elif kind == "hat":
                        for c in chips[:2]: self.p.drum(c, 2, f, "hat")
                    elif kind == "sleigh":
                        self.p.play("sleigh", f, vol=vol * (1 if (bt % 1) == 0 else .6), pan=-.35 if int(bt * 2) % 2 else .35, prio=0)
            k += 1

    def choir(self, ch, name="ah", vol=.5, lo=50, hi=72, attack=10, voices=3, off=0.0, prio=1, pans=(-.6, .1, .6, 0)):
        for t, d, v in voicing(ch, lo, hi, voices):
            for i, m in enumerate(v):
                src = ("ah3" if m < 55 else "ah4" if m < 66 else "ah5") if name == "ah" else ("str2" if m < 50 else "str3" if m < 61 else "str4") if name == "str" else ("oo3" if m < 56 else "oo4")
                self.p.play(src, self.f(t + off), m, vol, pans[i], d * self.b * .98, attack, 14, prio)

    def tune(self, ns, name, vol=.7, tr=0, pan=0.0, off=0.0, prio=2, alt=0.0):
        for i, (t, d, m) in enumerate(ns):
            m += tr
            src = name if name != "piano" else ("piano3" if m < 55 else "piano4" if m < 69 else "piano5")
            # quick notes are damped, so that neighbours do not ring into each other
            self.p.play(src, self.f(t + off), m, vol * (1 if t % 1 == 0 else .85), pan + (alt if i % 2 else -alt), d * self.b if d <= .5 else None, release=9, prio=prio)


def compose(p):
    C = CUE
    ALL = range(8)
    L4 = lambda k: (2 * k, 2 * k + 1)

    # ================= prologue and house: Silent Night, in B flat ==============================
    s = Section(p, C["prologue"], 36)
    sn, sc = notes(SILENT, -2), chords(SILENT_CH, -2)
    p.play("wind", 0, vol=.30, pan=-.5, dur=2500, attack=120, release=90, prio=0)
    head = [q for q in sn if q[0] < 24]
    s.tune(head, "box", .62, 12, alt=.12)
    s.one([(t, d, m) for t, d, m in head if t >= 12], 4, 0, "bell", .5, tr=12, det=3)
    s.one([(t, d, m) for t, d, m in head if t >= 12], 5, 0, "bell", .5, tr=24, det=-3)
    p.ramp(p.vol, L4(1), 0, 400, 0, 0); p.ramp(p.vol, L4(1), 400, 1700, 0, 9); p.ramp(p.vol, L4(1), 1700, 2592, 9, 12)
    s.pad([q for q in sc if q[0] >= 12], "pad", lo=53, hi=70)
    p.filt(L4(1), 0, 2592, 260, 820, 3)
    p.ramp(p.vol, L4(0), 0, 2592, 11)
    p.filt(L4(0), 0, 2592, 900, 1300, 2, 1)
    tail = [q for q in sn if q[0] >= 24]
    s.lead(tail, "flute", vel=.85, legato=.96)
    s.second([q for q in tail if q[0] >= 48], sc, inst="soft", vel=.8, legato=.96)
    s.echo(tail, 1.0, "bell", .5, 12)
    s.tune([q for q in tail if q[0] >= 24], "box", .42, 12, alt=.2)
    s.arps([q for q in sc if q[0] >= 24], .5, "bell", lo=70, order=(0, 1, 2, 3, 4, 2), vel=.5)
    p.ramp(p.vol, L4(2), 0, 2592, 8, 10)
    s.bass([q for q in sc if q[0] >= 24], (3, [(0, 2.9, "b")]), "sub", lo=34)
    p.ramp(p.vol, L4(3), 0, 2592, 10, 12)
    s.choir([q for q in sc if q[0] >= 48], "oo", .34, 50, 68, 24)
    for t in (24, 48, 69):
        p.play("bell", s.f(t), midi("Bb3"), .30, .5, prio=2)

    # ================= living room: Deck the Halls, in F ========================================
    s = Section(p, C["room"], 24)
    f0, f1 = C["room"], C["tv"]
    p.play("fire", f0, vol=.38, pan=-.6, dur=1880, attack=40, release=40, prio=0)
    d1, dc = notes(DECK, 5), chords(DECK_CH, 5)
    d2, dc2 = notes(DECKB, 5), chords(DECKB_CH, 5)
    intro = chords("F:4 C7:4 F:4 C7:4")
    s.arps(intro, .5, "pizz", lo=65, order=(0, 2, 1, 2), vel=.9)
    s.bass(intro, (2, [(0, .5, "b"), (1, .5, "5")]), "pizz", lo=36)
    s.drums((2, [(0, "sleigh"), (1, "sleigh"), (1.5, "sleigh")]), 72, 0, vol=.26)
    form = d1 + [(t + 16, d, m) for t, d, m in d1] + [(t + 32, d, m) for t, d, m in d2]
    fch = dc + [(t + 16, *q) for t, *q in dc] + [(t + 32, *q) for t, *q in dc2]
    form = [q for q in form if q[0] < 56]; fch = [q for q in fch if q[0] < 56]      # the box opens after that
    s.tune([q for q in form if q[0] < 16], "glock", .48, 12, off=16, alt=.2)
    s.one([q for q in form if q[0] < 16], 0, 0, "flute", .9, off=16); s.one([q for q in form if q[0] < 16], 1, 1, "flute", .7, off=16, tr=-12)
    s.lead([q for q in form if q[0] >= 16], "flute", vel=.95, off=16)
    s.second([q for q in form if q[0] >= 16], fch, inst="soft", off=0, vel=.8) if False else None
    s.lead([(t, d, below(fch, t, m)) for t, d, m in form if t >= 16], "soft", voice=1, vel=.85, off=16)
    s.tune([q for q in form if q[0] >= 32], "harp", .50, 12, off=16, alt=.3)
    s.echo([q for q in form if q[0] >= 16], .5, "bell", .5, 12, off=16)
    s.arps(fch, .5, "pizz", lo=65, order=(0, 2, 1, 2, 3, 2, 1, 2), vel=.9, off=16)
    s.bass(fch, (2, [(0, .5, "b"), (1, .5, "5")]), "pizz", lo=36, off=16)
    s.pad([q for q in fch if q[0] >= 16], "pad", lo=55, hi=72, off=16)
    p.ramp(p.vol, L4(0), f0, f1, 12); p.ramp(p.vol, L4(1), f0, f1, 6, 11); p.ramp(p.vol, L4(2), f0, f1, 11); p.ramp(p.vol, L4(3), f0, f1, 13)
    p.filt(L4(1), f0, f1, 420, 1100, 3); p.filt(L4(0), f0, f1, 1200, 1600, 1, 0)
    # the box is open: everything holds its breath (beats 72-80 of 80)
    s2 = Section(p, C["room"] + 72 * 24, 24)
    glow = chords("Db:4 Eb:2 C7:2")
    s2.pad(glow, "padp", lo=58, hi=77); s2.arps(glow, .25, "pluck", lo=70, order=(0, 1, 2, 3, 4, 5, 4, 3), vel=.8)
    s2.choir(glow, "ah", .40, 56, 75, 30)
    s2.bass(glow, (4, [(0, 3.9, "b")]), "sub", lo=32)
    p.play("swell", C["tv"] - 122, vol=.42, prio=2)

    # ================= television, 1986: one SID, Jingle Bells in C ==============================
    f0 = C["tv"]
    p.play("tvon", f0 + 24, vol=.60, prio=3)
    j, jc = notes(JINGLE), chords(JINGLE_CH)
    s = Section(p, f0 + 160, 20)
    p.ramp(p.vol, ALL, f0, f0 + 640, 13)
    for c in (0, 1):                                       # the same tune on both sides: one chip in the middle
        s.one([q for q in j if q[0] < 16], c, 0, "chip", 1.0, .85, tr=12)
        for t, d, root, pcs, b in [q for q in chords("C:16")]:
            pass
        for k in range(32):
            cc = at(jc, k * .5)
            r = near(cc[2], 36)
            p.note(c, 1, s.f(k * .5), 8, r + (12 if k % 2 else 0), "bass", .9)
        for k in range(16):
            cc = at(jc, float(k))
            p.drum(c, 2, s.f(k), "kick" if k % 2 == 0 else "snare")
            a = [near(q, 60) for q in cc[3][:3]]
            p.note(c, 2, s.f(k + .5), 8, a[0], "arp", .8, 0, tuple(q - a[0] for q in a))
    # the build into the dream
    s3 = Section(p, f0 + 480, 20)
    up = chords("F:2 G:2 G7:4")
    for c in (0, 1):
        s3.one(notes("F4:.5 A4:.5 C5:.5 F5:.5 G4:.5 B4:.5 D5:.5 G5:.5 G4:.25 B4:.25 D5:.25 F5:.25 G5:.25 F5:.25 D5:.25 B4:.25 G4:.25 B4:.25 D5:.25 F5:.25 G5:.25 B5:.25 D6:.25 G6:.25"), c, 0, "chip", 1.0, .8)
    s3.bass(up, (.5, [(0, .4, "b")]), "sbass", lo=31)
    s3.pad(up, "pad", lo=55, hi=74); p.filt(L4(1), f0 + 480, f0 + 640, 250, 1900, 7)
    for i, k in enumerate(np.concatenate([np.arange(0, 4, .5), np.arange(4, 8, .25)])):
        p.play("snare", s3.f(k), vol=.12 + .40 * k / 8, prio=2)
    p.play("swell", C["tunnel"] - 122, vol=.60, prio=3)

    # ================= the tunnel: Jingle Bells for everything there is ===========================
    s = Section(p, C["tunnel"], 20)
    f0, f1 = C["tunnel"], C["years"]
    p.ramp(p.vol, L4(0), f0, f1, 14); p.ramp(p.vol, L4(1), f0, f1, 10); p.ramp(p.vol, L4(2), f0, f1, 9); p.ramp(p.vol, L4(3), f0, f1, 14)
    p.filt(L4(1), f0, f0 + 640, 500, 1500, 5); p.filt(L4(1), f0 + 640, f0 + 1280, 1500, 700, 5); p.filt(L4(1), f0 + 1280, f1, 700, 2000, 5)
    p.filt(L4(3), f0, f1, 520, 900, 6, 1); p.filt(L4(0), f0, f1, 1800, 1800, 0, 0)
    beat4 = (4, [(0, "kick"), (1, "snare"), (2, "kick"), (2.5, "kick"), (3, "snare"), (.5, "hat"), (1.5, "hat"), (2.75, "hat"), (3.5, "hat")])
    s.drums(beat4, 96, 0, .55); s.drums((1, [(0, "sleigh"), (.5, "sleigh")]), 96, 0, vol=.30)
    ch1 = jc; da, dac = notes(DASH), chords(DASH_CH)
    A = (j, ch1, 0); B = (da, dac, 64)
    s.lead(j[:len(j) // 2 + 0] if False else [q for q in j], "lead", tr=12)
    s.second(j, jc, tr=12, inst="lead2", vel=.8)
    s.echo(j, .75, "chip", .5, 12)
    s.lead(da, "lead", tr=12, off=64); s.lead([(t, d, below(dac, t, m)) for t, d, m in da], "lead2", voice=1, tr=12, vel=.8, off=64); s.echo(da, .75, "chip", .5, 24, off=64)
    allch = jc + [(t + 64, *q) for t, *q in dac]
    s.pad(allch, "pad", lo=55, hi=74); s.arps(allch, .25, "pluck", lo=72, order=(0, 1, 2, 3, 5, 3, 2, 1), vel=.8)
    s.bass(allch, (2, [(0, .5, "b"), (.5, .4, "o"), (1, .5, "5"), (1.5, .4, "o")]), "sbass", lo=33)
    s.tune([q for q in j if q[0] >= 32], "glock", .40, 12, alt=.4); s.choir([q for q in jc if q[0] >= 32], "ah", .26, 55, 74, 6)
    p.play("crash", f0, vol=.65, prio=3); p.play("crash", s.f(32), vol=.45, prio=2); p.play("crash", s.f(64), vol=.5, prio=2)
    p.play("timp", f0, midi("C2"), .7, prio=2)
    # last chord turns to F for what follows
    s.f0 = f0
    p.play("swell", f1 - 122, vol=.30, prio=2)

    # ================= the years: Auld Lang Syne, in F, thinning out ==============================
    f0, f1 = C["years"], C["attic"]
    s = Section(p, f0 + 30, 30)
    a, ac = notes(AULD, 5), chords(AULD_CH, 5)
    p.pair(0, 0, f0, 28, midi("C4"), "flute"); p.play("piano4", f0, midi("C4"), .6, prio=2)
    first, last = [q for q in a if q[0] < 32], [q for q in a if q[0] >= 32]
    s.tune(first, "piano", .62, 0, prio=3); s.lead(first, "flute", vel=.85); s.lead([(t, d, below(ac, t, m)) for t, d, m in first], "soft", voice=1, vel=.8)
    s.pad(ac, "pad", lo=53, hi=70); s.bass(ac, (4, [(0, 1.9, "b"), (2, 1.9, "5")]), "sub", lo=34)
    s.choir([q for q in ac if q[0] < 40], "str", .24, 52, 70, 16, voices=2)
    # the left hand rolls every chord the same way: up from the bass and back, two notes a beat
    for t, d, root, pcs, b in [q for q in ac if q[0] < 48]:
        r = near(b, 41)
        up = [k for k in range(r + 1, r + 30) if k % 12 in pcs]
        roll = [r, up[1], up[2], up[3], up[4], up[3], up[2], up[1]]
        for k in range(int(d * 2)):
            m = roll[k % 8]
            p.play("piano3" if m < 55 else "piano4", s.f(t + k / 2), m, .34 if k == 0 else .20 if k % 2 else .25, -.25, dur=32, release=16, prio=1)
    s.lead([q for q in last if q[0] < 48], "flute", vel=.8); s.tune([q for q in last if q[0] < 56], "piano", .55, 12, prio=3)
    s.tune([q for q in last if q[0] >= 56], "box", .50, 12, prio=3)
    p.ramp(p.vol, L4(0), f0, f1, 12, 9); p.ramp(p.vol, L4(1), f0, f0 + 1200, 11, 11); p.ramp(p.vol, L4(1), f0 + 1200, f1, 11, 1)
    p.ramp(p.vol, L4(2), f0, f1, 9, 5); p.ramp(p.vol, L4(3), f0, f0 + 1300, 12); p.ramp(p.vol, L4(3), f0 + 1300, f1, 12, 2)
    p.filt(L4(1), f0, f1, 1100, 240, 2)

    # ================= the attic: Silent Night far away, in G minor ===============================
    f0, f1 = C["attic"], C["flight"]
    s = Section(p, f0 + 60, 42)
    p.play("wind", f0 - 60, vol=.50, pan=.4, dur=f1 - f0 + 40, attack=100, release=60, prio=1)
    mn = notes("D5:1.5 Eb5:.5 D5:1 Bb4:3 D5:1.5 Eb5:.5 D5:1 Bb4:3 A5:2 A5:1 F#5:3 G5:2 G5:1 D5:3")
    s.tune(mn, "box", .52, 0, alt=.15, prio=3)
    for t, m in ((3, "G2"), (9, "G2"), (12, "D3"), (18, "Eb2"), (21, "D3")):
        p.play("piano3", s.f(t), midi(m), .42, -.3, prio=2)
    ac2 = chords("Gm:12 D:6 Eb:3 D:3 Gm:3 Eb:6 D7:3")
    s.pad(ac2, "pad", lo=50, hi=67, legato=.99)
    p.ramp(p.vol, L4(1), f0, f0 + 700, 2, 7); p.ramp(p.vol, L4(1), f0 + 700, f1, 7, 13)
    p.filt(L4(1), f0, f0 + 1000, 180, 380, 6); p.filt(L4(1), f0 + 1000, f1, 380, 1500, 6)
    s.bass(ac2, (3, [(0, 2.95, "b")]), "sub", lo=31); p.ramp(p.vol, L4(3), f0, f1, 8, 13)
    p.ramp(p.vol, L4(0), f0, f1, 10); p.ramp(p.vol, L4(2), f0, f1, 8)
    CUE["star"] = f0 + 1090
    p.play("shimmer", CUE["star"], vol=.75, pan=-.2, prio=3)
    s.choir([q for q in ac2 if q[0] >= 27], "oo", .40, 50, 69, 50)
    p.play("timp", f1 - 126, midi("D2"), .35, prio=2); p.play("timp", f1 - 63, midi("D2"), .5, prio=2)
    for k in range(10):
        p.play("timp", f1 - 42 + k * 4, midi("D2"), .2 + .045 * k, prio=2)
    p.play("swell", f1 - 122, vol=.55, prio=3)

    # ================= the flight: Carol of the Bells, in G minor =================================
    f0, f1 = C["flight"], C["door"]
    s = Section(p, f0, 18)
    ost = lambda tr=0: [(0, 1, midi("Bb4") + tr), (1, .5, midi("A4") + tr), (1.5, .5, midi("Bb4") + tr), (2, 1, midi("G4") + tr)]
    bars = lambda n0, n, tr=0: [(k * 3 + t, d, m) for k in range(n0, n0 + n) for t, d, m in ost(tr)]
    p.ramp(p.vol, L4(0), f0, f1, 13); p.ramp(p.vol, L4(1), f0, f1, 11); p.ramp(p.vol, L4(2), f0, f1, 11); p.ramp(p.vol, L4(3), f0, f1, 14)
    # A: bells alone (8)
    s.lead(bars(0, 8), "pluck", pair=2, voice=0, det=3); s.tune(bars(0, 4), "glock", .45, 12, alt=.4); s.tune(bars(4, 4), "glock", .5, 12, alt=.4)
    p.play("bell", f0, midi("G3"), .55, prio=3); p.play("bell", s.f(12), midi("G3"), .5, prio=3)
    desc = chords("Gm:3 F:3 Eb:3 D:3 " * 2)
    # B: the line that comes down (8)
    b0 = 24
    s.lead(bars(8, 8), "pluck", pair=2, voice=0, det=3); s.tune(bars(8, 8), "glock", .42, 12, alt=.4)
    low = notes("G3:3 F3:3 Eb3:3 D3:3 G3:3 F3:3 Eb3:3 D3:3")
    s.lead(low, "lead2", vel=.9, off=b0, legato=.97); s.lead(low, "flute", voice=1, tr=12, off=b0, vel=.7)
    s.bass([(t + b0, *q) for t, *q in desc], (3, [(0, 2.9, "b")]), "sub", lo=31)
    s.choir([(t + b0 + 12, *q) for t, *q in desc[:4]], "oo", .36, 50, 69, 10)
    # C: with a pulse (8)
    c0 = 48
    drive = (3, [(0, "kick"), (1, "hat"), (1.5, "hat"), (2, "snare"), (2.5, "hat")])
    s.lead(bars(16, 8), "lead", vel=1.0); s.lead(bars(16, 8, -12), "pluck", pair=2, voice=0, det=3); s.tune(bars(16, 8), "glock", .40, 12, alt=.4)
    cch = [(t + c0, *q) for t, *q in desc]
    s.pad(cch, "pad", lo=55, hi=74); s.bass(cch, (3, [(0, .9, "b"), (1, .45, "o"), (1.5, .45, "b"), (2, .9, "5")]), "sbass", lo=31)
    s.drums((3, [(0, "kick"), (2, "snare")]), 24, c0, .42); s.drums((3, [(0, "sleigh"), (1, "sleigh"), (2, "sleigh")]), 96, c0, vol=.28)
    s.second([q for q in bars(16, 8)], cch, inst="lead2", vel=.7)
    p.play("crash", s.f(c0), vol=.42, prio=2)
    # D: the tune climbs (8)
    d0 = 72
    mot = lambda n, k: [(k * 3, 1, n), (k * 3 + 1, .5, n - (1 if n % 12 in (10, 3, 5, 0) and n % 12 != 5 and n % 12 != 0 else 2)), (k * 3 + 1.5, .5, n), (k * 3 + 2, 1, None)]
    climb = notes("D5:1 C5:.5 D5:.5 Bb4:1 D5:1 C5:.5 D5:.5 Bb4:1 Eb5:1 D5:.5 Eb5:.5 C5:1 Eb5:1 D5:.5 Eb5:.5 C5:1 F5:1 Eb5:.5 F5:.5 D5:1 F5:1 Eb5:.5 F5:.5 D5:1 G5:1 F5:.5 G5:.5 Eb5:1 F#5:1 E5:.5 F#5:.5 D5:1")
    clch = chords("Gm:6 Cm:6 Bb:6 Eb:3 D:3"); clc = [(t + d0, *q) for t, *q in clch]
    s.lead(climb, "lead", off=d0); s.lead([(t, d, below(clch, t, m)) for t, d, m in climb], "lead2", voice=1, off=d0, vel=.8)
    s.arps(clc, .25, "pluck", lo=67, order=(0, 1, 2, 3, 2, 1), vel=.85); s.pad(clc, "pad", lo=55, hi=74)
    s.bass(clc, (3, [(0, .9, "b"), (1, .45, "o"), (1.5, .45, "b"), (2, .9, "5")]), "sbass", lo=31)
    s.drums(drive, 24, d0, .45); s.choir(clc, "str", .30, 50, 72, 8)
    p.play("swell", s.f(96) - 122, vol=.6, prio=3)
    # E: everybody (12)
    e0 = 96
    big = chords("Gm:3 F:3 Eb:3 D:3 Gm:3 F:3 Eb:3 Bb/D:3 Cm:3 Gm/Bb:3 Cm:3 D7:3"); bc = [(t + e0, *q) for t, *q in big]
    top = notes("G5:3 A5:3 Bb5:3 A5:3 D5:3 F5:3 G5:3 F5:3 Eb5:3 D5:3 C5:3 D5:3")
    s.lead(top, "lead", off=e0, legato=.98); s.lead([(t, d, below(big, t, m)) for t, d, m in top], "lead2", voice=1, off=e0, vel=.85, legato=.98)
    s.lead(bars(32, 12), "pluck", pair=2, voice=0, det=3, vel=1.1); s.lead(bars(32, 12, 12), "bell", pair=2, voice=1, det=3)
    s.tune(bars(32, 12), "glock", .36, 12, alt=.45, prio=1)
    s.pad(bc, "pad", lo=55, hi=74); s.bass(bc, (3, [(0, .9, "b"), (1, .45, "o"), (1.5, .45, "b"), (2, .9, "5")]), "sbass", lo=31)
    s.drums(drive, 36, e0, .55); s.choir(bc, "ah", .50, 55, 77, 5, prio=2)
    p.play("crash", s.f(e0), vol=.65, prio=3); p.play("bell", s.f(e0), midi("G3"), .6, prio=3); p.play("crash", s.f(e0 + 24), vol=.45, prio=2)
    for k in range(4):
        p.play("timp", s.f(e0 + k * 12), midi("G2"), .55, prio=1); p.play("timp", s.f(e0 + k * 12 + 9), midi("D2"), .55, prio=1)
    # F: up the stairs (8)
    g0 = 132
    run = notes("G4:.5 A4:.5 Bb4:.5 C5:.5 D5:.5 Eb5:.5 F5:1 D5:1 Bb4:1 A4:.5 Bb4:.5 C5:.5 D5:.5 Eb5:.5 F5:.5 G5:1 Eb5:1 C5:1 "
                "Bb4:.5 C5:.5 D5:.5 Eb5:.5 F5:.5 G5:.5 A5:1 F5:1 D5:1 D5:.5 E5:.5 F#5:.5 G5:.5 A5:.5 Bb5:.5 C6:1 A5:1 F#5:1")
    rc = chords("Gm:3 Bb:3 F:3 Cm:3 Gm:3 D:3 D7:6"); rcc = [(t + g0, *q) for t, *q in rc]
    s.lead(run, "lead", off=g0); s.lead([(t, d, below(rc, t, m)) for t, d, m in run], "lead2", voice=1, off=g0, vel=.8); s.tune(run, "harp", .40, 0, off=g0, alt=.4)
    s.pad(rcc, "pad", lo=55, hi=74); s.arps(rcc, .25, "pluck", lo=67, order=(0, 1, 2, 3, 2, 1), vel=.8); s.bass(rcc, (1.5, [(0, .7, "b"), (.75, .6, "o")]), "sbass", lo=31)
    s.drums(drive, 24, g0, .55); s.choir(rcc, "ah", .42, 55, 74, 5, prio=2)
    for k in range(12):
        p.play("snare", s.f(g0 + 18 + k * .5), vol=.15 + .035 * k, prio=2)
    # G: once more, and away (12)
    h0 = 156
    last = chords("Gm:3 F:3 Eb:3 D:3 Gm:12"); lc = [(t + h0, *q) for t, *q in last]
    s.lead(bars(52, 4, 12), "lead", vel=1.0) if False else None
    s.lead([(t, d, m) for t, d, m in bars(52, 4)], "lead"); s.lead(bars(52, 4, 12), "bell", pair=2, voice=0, det=3); s.tune(bars(52, 4), "glock", .45, 12, alt=.45)
    s.pad(lc[:4], "pad", lo=55, hi=74); s.bass(lc[:4], (3, [(0, 2.9, "b")]), "sbass", lo=31); s.choir(lc[:4], "ah", .46, 55, 77, 5, prio=2)
    p.play("crash", s.f(h0), vol=.6, prio=3); p.play("bell", s.f(h0), midi("G3"), .6, prio=3); p.play("timp", s.f(h0), midi("G2"), .7, prio=3)
    p.ramp(p.vol, ALL, s.f(h0 + 6), f1, 13, 5)
    p.filt(L4(1), f0, s.f(e0), 500, 1500, 4); p.filt(L4(1), s.f(e0), s.f(h0), 1700, 1900, 4); p.filt(L4(1), s.f(h0), f1, 1500, 400, 4)
    p.filt(L4(3), f0, f1, 700, 900, 5, 1); p.filt(L4(0), f0, f1, 1900, 1900, 0, 0)

    # ================= the door opens: Silent Night, in B flat, with everyone ======================
    f0, f1 = C["door"], C["type"]
    s = Section(p, f0, 36)
    tl = [(t - 24, d, m) for t, d, m in sn if t >= 24]; tc = [(t - 24, *q) for t, *q in sc if t >= 24]
    p.ramp(p.vol, L4(0), f0, f1, 9, 13); p.ramp(p.vol, L4(1), f0, f0 + 900, 6, 12); p.ramp(p.vol, L4(1), f0 + 900, f1, 12, 10); p.ramp(p.vol, L4(2), f0, f1, 7, 10); p.ramp(p.vol, L4(3), f0, f1, 10, 13)
    p.filt(L4(1), f0, f0 + 1000, 380, 1300, 2); p.filt(L4(1), f0 + 1000, f1, 1300, 700, 2); p.filt(L4(0), f0, f1, 1500, 1700, 0, 0)
    s.tune([q for q in tl if q[0] < 24], "piano", .62, 0, prio=3); s.lead(tl, "flute", vel=.9, legato=.97)
    s.lead([(t, d, below(tc, t, m)) for t, d, m in tl if t >= 12], "soft", voice=1, vel=.85, legato=.97)
    s.pad(tc, "pad", lo=53, hi=70); s.bass(tc, (3, [(0, 2.9, "b")]), "sub", lo=34)
    s.arps(tc, .5, "bell", lo=70, order=(0, 1, 2, 3, 4, 2), vel=.5)
    s.choir([q for q in tc if q[0] < 12], "str", .28, 50, 67, 20); s.choir([q for q in tc if q[0] >= 12], "ah", .44, 53, 72, 14, prio=2)
    s.tune([q for q in tl if q[0] >= 24], "box", .50, 12, alt=.2, prio=3)
    for t in (12, 24, 30, 36):
        p.play("bell", s.f(t), midi("Bb3"), .42, .3, prio=2)
    p.play("timp", s.f(24), midi("F2"), .4, prio=1); p.play("timp", s.f(30), midi("Bb2"), .4, prio=1)

    # ================= at the keyboard, 2026: one SID again, and then not ==========================
    f0 = C["type"]
    p.play("tvon", f0 + 24, vol=.60, prio=3)
    p.ramp(p.vol, ALL, f0, C["joy"], 12)
    CUE["run"] = f0 + 720
    s = Section(p, f0 + 240, 24)
    q = chords("D:4 D:4 G:2 A:2 D:4 D:4")
    for c in (0, 1):
        for k in range(40):
            cc = at(q, k * .5)
            if s.f(k * .5) < CUE["run"] - 30:
                a = [near(w, 60) for w in cc[3][:3]]
                p.note(c, 1, s.f(k * .5), 7, near(cc[2], 38) + (12 if k % 2 else 0), "bass", .7)
                p.note(c, 2, s.f(k * .5), 10, a[0], "arp", .5, 0, tuple(w - a[0] for w in a))
    s = Section(p, CUE["run"], 24)                        # 20 beats to the finale
    bl = chords("D:4 G:4 A:4 A7:8")
    s.lead(notes("D5:.5 F#5:.5 A5:.5 D6:.5 A5:.5 F#5:.5 D5:.5 F#5:.5 G5:.5 B5:.5 D6:.5 G6:.5 D6:.5 B5:.5 G5:.5 B5:.5 A5:.5 C#6:.5 E6:.5 A6:.5 E6:.5 C#6:.5 A5:.5 C#6:.5", -12), "chip", legato=.8)
    s.lead(notes("A4:.25 C#5:.25 E5:.25 G5:.25 A5:.25 G5:.25 E5:.25 C#5:.25 A4:.25 C#5:.25 E5:.25 G5:.25 A5:.25 C#6:.25 E6:.25 G6:.25 A6:.25 G6:.25 E6:.25 C#6:.25 A5:.25 C#6:.25 E6:.25 G6:.25 A6:.25 G6:.25 E6:.25 G6:.25 A6:1", -12), "chip", legato=.8, off=12)
    s.pad(bl, "pad", lo=54, hi=73); s.bass(bl, (.5, [(0, .4, "b")]), "sbass", lo=33); s.arps(bl, .25, "pluck", lo=69, vel=.8)
    s.drums((4, [(0, "kick"), (1, "snare"), (2, "kick"), (3, "snare")]), 12, 0, .45); s.drums((1, [(0, "sleigh"), (.5, "sleigh")]), 20, 0, vol=.3)
    p.filt(L4(1), f0, CUE["run"], 300, 300, 5); p.filt(L4(1), CUE["run"], C["joy"], 350, 2000, 6)
    p.ramp(p.vol, L4(1), CUE["run"], C["joy"], 7, 13)
    s.choir(bl, "ah", .36, 54, 74, 10, prio=1)
    for k in range(32):
        p.play("snare", s.f(12 + k * .25), vol=.10 + .013 * k, prio=2)
    for k in range(16):
        p.play("timp", s.f(16 + k * .25), midi("A2"), .2 + .028 * k, prio=2)
    p.play("crash", CUE["run"], vol=.5, prio=3); p.play("swell", C["joy"] - 122, vol=.75, prio=3)

    # ================= finale: Joy to the World, in D ==============================================
    f0, f1 = C["joy"], C["wish"]
    s = Section(p, f0, 24)
    y, yc = notes(JOY, 2), chords(JOY_CH, 2)
    p.ramp(p.vol, L4(0), f0, C["coda"], 14); p.ramp(p.vol, L4(1), f0, C["coda"], 11); p.ramp(p.vol, L4(2), f0, C["coda"], 10); p.ramp(p.vol, L4(3), f0, C["coda"], 14)
    p.filt(L4(1), f0, C["coda"], 1500, 1900, 3); p.filt(L4(3), f0, C["coda"], 800, 1000, 5, 1); p.filt(L4(0), f0, C["coda"], 1900, 1900, 0, 0)
    s.lead(y, "lead", legato=.93); s.lead([(t, d, below(yc, t, m)) for t, d, m in y], "lead2", voice=1, vel=.85)
    s.lead(y, "bell", pair=2, voice=1, tr=12)
    s.pad(yc, "pad", lo=54, hi=73); s.arps(yc, .25, "pluck", lo=69, order=(0, 1, 2, 3, 5, 3, 2, 1), vel=.75)
    s.bass(yc, (2, [(0, .9, "b"), (1, .45, "o"), (1.5, .45, "5")]), "sbass", lo=33)
    s.drums((4, [(0, "kick"), (1, "snare"), (2, "kick"), (3, "snare"), (.5, "hat"), (1.5, "hat"), (2.5, "hat"), (3.5, "hat")]), 76, 0, .5)
    s.drums((1, [(0, "sleigh"), (.5, "sleigh")]), 76, 0, vol=.26)
    s.choir(yc, "ah", .42, 54, 74, 5, prio=2); s.tune([q for q in y if q[0] % 2 == 0], "glock", .32, 12, alt=.4, prio=1)
    for t in (0, 16, 32, 48, 64):
        p.play("crash", s.f(t), vol=.6 if t == 0 else .38, prio=3 if t == 0 else 2)
        p.play("bell", s.f(t), midi("D4"), .55, -.3, prio=2); p.play("timp", s.f(t), midi("D2"), .7, prio=2)
    # four beats to turn round into G
    p.play("bell", s.f(76), midi("D4"), .5, prio=2)
    turn = chords("D7:4")
    t0 = Section(p, s.f(76), 24)
    t0.pad(turn, "pad", lo=54, hi=73); t0.arps(turn, .25, "pluck", lo=69, vel=.8); t0.bass(turn, (1, [(0, .8, "b")]), "sbass", lo=33)
    t0.lead(notes("D5:1 E5:1 F#5:1 D5:1", -12 + 12), "lead")
    for k in range(8): p.play("snare", t0.f(2 + k * .25), vol=.2 + .04 * k, prio=2)

    # ================= We Wish You a Merry Christmas, in G =========================================
    f0, f1 = C["wish"], C["coda"]
    s = Section(p, f0, 20)
    parts = [(WISH, WISH_CH), (TIDE, TIDE_CH), (WISH, WISH_CH)]
    mel, har = [], []
    for i, (m, h) in enumerate(parts):
        mel += [(t + i * 24, d, k) for t, d, k in notes(m, -5)]; har += [(t + i * 24, *q_) for t, *q_ in chords(h, -5)]
    # the last time a tone higher, and slower at the very end
    up = [(t + 72, d, k) for t, d, k in notes(WISH, -3) if t < 21]; uh = [(t + 72, *q_) for t, *q_ in chords(WISH_CH, -3) if t < 21]
    mel = [q_ for q_ in mel if q_[0] < 71] + [(71, 1, midi("A4"))] + up; har += uh
    s.lead(mel, "lead", tr=0, legato=.9); s.lead([(t, d, below(har, t, m)) for t, d, m in mel], "lead2", voice=1, vel=.85); s.lead(mel, "bell", pair=2, voice=1, tr=12)
    s.pad(har, "pad", lo=54, hi=73); s.arps(har, .5, "pluck", lo=67, order=(0, 2, 1, 3, 2, 4), vel=.8)
    s.bass(har, (3, [(0, .9, "b"), (1, .8, "5"), (2, .8, "o")]), "sbass", lo=31)
    s.drums((3, [(0, "kick"), (1, "snare"), (2, "snare"), (1.5, "hat"), (2.5, "hat")]), 93, 0, .45); s.drums((1, [(0, "sleigh"), (.5, "sleigh")]), 93, 0, vol=.26)
    s.choir([q_ for q_ in har if q_[0] >= 24], "ah", .40, 54, 74, 5, prio=2); s.tune([q_ for q_ in mel if q_[0] >= 48], "glock", .34, 12, alt=.4, prio=1)
    s.tune([q_ for q_ in mel if q_[0] < 24], "harp", .4, 12, alt=.3, prio=1)
    for t in (0, 24, 48, 72):
        p.play("crash", s.f(t), vol=.5, prio=3); p.play("timp", s.f(t), midi("G2") if t < 72 else midi("A2"), .65, prio=2); p.play("bell", s.f(t), midi("G3") if t < 72 else midi("A3"), .5, prio=2)
    # the end, in A
    e = f0 + 93 * 20
    ending = chords("A:9"); se = Section(p, e, 36)
    se.lead([(0, 8, midi("A5"))], "lead"); se.lead([(0, 8, midi("C#5"))], "lead2", voice=1); se.pad(ending, "pad", lo=57, hi=76)
    se.bass(ending, (9, [(0, 8.5, "b")]), "sbass", lo=33); se.choir(ending, "ah", .5, 57, 76, 6, prio=2); se.arps(ending, .125, "pluck", lo=69, order=(0, 1, 2, 3, 4, 5, 4, 3, 2, 1), vel=.7)
    p.play("crash", e, vol=.7, prio=3); p.play("bell", e, midi("A3"), .7, prio=3); p.play("timp", e, midi("A2"), .8, prio=3)
    p.ramp(p.vol, ALL, e + 60, e + 330, 13, 0); p.ramp(p.vol, ALL, e + 330, C["end"], 0)
    # and quietly, READY.
    s = Section(p, e + 340, 40)
    s.tune(notes("E5:1.5 F#5:.5 E5:1 C#5:3"), "box", .5, 12, prio=3)
    p.play("bell", e + 340, midi("A3"), .2, prio=2)
    return p


if __name__ == "__main__":
    import struct, subprocess, sys, os
    from show import Show
    n = CUE["end"]
    p = compose(Player(n))
    sh = Show(n)
    a = p.sid_frames(); b, played = p.sampler_frames(sh)
    ev = [x + y for x, y in zip(a, b)]
    print("frames", n, n / 50.125, "s; most events", max(map(len, ev)), "samples used", len(sh.samples), "notes", sum(map(len, p.v.values())), "+", len(played))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(root + "/build/events.bin", "wb") as f:
        for i, l in enumerate(ev):
            for r, v in l: f.write(struct.pack("<IBB", i, r, v & 255))
    with open(root + "/build/samples.bin", "wb") as f:
        f.write(struct.pack("<I", len(sh.samples)))
        for r, rate, d, loop in sh.samples: f.write(r + struct.pack("<I", len(d)) + d.tobytes())
    for part in ("s", "p", "sp"):
        subprocess.run([root + "/build/sidmix", root + "/build/events.bin", root + "/build/samples.bin", root + f"/build/music_{part}.wav", part])
