"""The sampler's instruments, synthesised from nothing: bells, choir, strings, drums, weather."""
import os
import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def T(sec):
    return np.arange(int(sec * SR)) / SR


def filt(x, lo=None, hi=None, order=2):
    if lo and hi:
        s = butter(order, [lo, hi], "band", fs=SR, output="sos")
    elif lo:
        s = butter(order, lo, "high", fs=SR, output="sos")
    else:
        s = butter(order, hi, "low", fs=SR, output="sos")
    return sosfilt(s, x)


def reverb(x, sec=2.2, wet=.3, dark=3500, pre=.018, seed=1):
    rng = np.random.default_rng(seed)
    t = T(sec)
    ir = rng.normal(size=len(t)) * np.exp(-t * 6.9 / sec)
    ir = filt(ir, None, dark, 1) * (1 - np.exp(-t * 80))
    ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    ir /= np.sqrt((ir ** 2).sum())
    w = fftconvolve(x, ir)[: len(x)]
    k = np.sqrt((x ** 2).mean() / max((w ** 2).mean(), 1e-12))
    return x * (1 - wet * .5) + w * k * wet


def fade(x, a=.002, r=.05):
    n, m = int(a * SR), int(r * SR)
    x = x.copy()
    if n: x[:n] *= np.linspace(0, 1, n)
    if m: x[-m:] *= np.linspace(1, 0, m) ** 2
    return x


def musicbox(m=84):
    f, t = hz(m), T(2.6)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.3) + .30 * np.sin(2 * np.pi * f * 2.003 * t) * np.exp(-t * 4) + .16 * np.sin(2 * np.pi * f * 3.01 * t + 1) * np.exp(-t * 6) + .10 * np.sin(2 * np.pi * f * 5.42 * t) * np.exp(-t * 14)
    rng = np.random.default_rng(1)
    x += filt(rng.normal(size=len(t)), 2500, 7000) * np.exp(-t * 260) * .5
    return fade(reverb(x, 2.0, .34, 5000), .0008, .5)


def bell(m=60):
    f, t = hz(m), T(5.5)
    x = 0
    for r, a, d in ((.5, .35, .55), (1, 1, .8), (1.183, .55, 1.2), (1.506, .35, 1.5), (2.0, .75, 1.3), (2.51, .28, 2.3), (2.66, .20, 2.6), (3.01, .28, 2.8), (4.16, .22, 3.8), (5.43, .14, 5.5), (6.8, .08, 8)):
        x = x + a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * d) * (1 + .12 * np.sin(2 * np.pi * (.7 + r * .3) * t))
    return fade(reverb(x, 3.2, .30, 4000), .0015, 1.2)


def glock(m=84):
    f, t = hz(m), T(1.9)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.0) + .45 * np.sin(2 * np.pi * f * 2.756 * t) * np.exp(-t * 6) + .22 * np.sin(2 * np.pi * f * 5.404 * t) * np.exp(-t * 13)
    return fade(reverb(x, 2.0, .30, 7000), .0006, .5)


def _ensemble(m, formants, n=9, sec=3.4, det=13, vib=16, slope=1.25, seed=0, bright=1.0, breath=.02):
    """Many slightly different voices singing one note."""
    rng = np.random.default_rng(seed + m)
    t = T(sec)
    out = np.zeros(len(t))
    f0 = hz(m)
    H = int(min(9500 / f0, 60))
    k = np.arange(1, H + 1)
    for v in range(n):
        c = rng.normal(0, det)
        vr, vd, vp = rng.uniform(4.7, 5.9), rng.uniform(.6, 1.2) * vib, rng.uniform(0, 6.28)
        drift = np.interp(t, np.linspace(0, sec, 9), rng.normal(0, 5, 9))
        cents = c + drift + vd * np.sin(2 * np.pi * vr * t + vp) * np.clip((t - .15) * 3, 0, 1)
        ph = 2 * np.pi * np.cumsum(f0 * 2 ** (cents / 1200)) / SR + rng.uniform(0, 6.28)
        sc = rng.uniform(.95, 1.06)
        fk = k * f0
        if formants:
            a = sum(g / (1 + ((fk - F * sc) / (B / 1.6)) ** 2) for F, B, g in formants) + .012
            a = a / k ** (slope - 1.0) * .6
        else:
            a = 1 / k ** slope / (1 + (fk / (3000 * bright)) ** 3)
        for i, h in enumerate(k):
            if a[i] > .0015:
                out += a[i] * np.sin(ph * h + rng.uniform(0, 6.28)) * (1 + .1 * np.sin(2 * np.pi * rng.uniform(.3, 1.2) * t + i))
    if breath:
        nz = rng.normal(size=len(t))
        out += filt(nz, 1200, 5000) * out.std() * breath * 6
    return out


AH = [(760, 130, 1.0), (1150, 140, .62), (2750, 220, .22), (3500, 260, .16)]
OO = [(340, 90, 1.0), (760, 110, .28), (2500, 220, .05)]


def looped(x, start, length, xf=.45):
    """Cuts a loop with a crossfade. -> samples, (loop start, loop end)."""
    s, n, k = int(start * SR), int(length * SR), int(xf * SR)
    y = x[: s + n].copy()
    r = np.sin(np.linspace(0, np.pi / 2, k))
    y[s + n - k: s + n] = y[s + n - k: s + n] * r[::-1] + x[s - k: s] * r
    return y, (s, s + n)


def choir(m, kind="ah"):
    x = _ensemble(m, AH if kind == "ah" else OO, seed=3 if kind == "ah" else 7)
    x = reverb(x, 2.4, .35, 4500, seed=5)
    return looped(fade(x, .12, 0.0), 1.1, 1.9)


def strings(m):
    x = _ensemble(m, None, n=8, det=9, vib=11, slope=1.05, seed=11, bright=1.0, breath=.01)
    x = filt(x, 90, None, 1) if False else x
    x = reverb(x, 2.0, .30, 4500, seed=6)
    return looped(fade(x, .05, 0.0), 1.1, 1.9)


def piano(m=60):
    f, t = hz(m), T(3.4)
    x = 0
    B = .0004
    for k in range(1, 15):
        fk = k * f * np.sqrt(1 + B * k * k)
        if fk > 9000: break
        a = 1 / k ** 1.25 * abs(np.sin(np.pi * k * .13)) * 2.2 / (1 + (fk / 2600) ** 2)
        d = .9 + .28 * k
        x = x + a * (np.sin(2 * np.pi * fk * t) + .8 * np.sin(2 * np.pi * fk * 1.0006 * t + .5)) * (.75 * np.exp(-t * d * 1.6) + .25 * np.exp(-t * d * .5))
    rng = np.random.default_rng(2)
    x += filt(rng.normal(size=len(t)), 150, 900) * np.exp(-t * 60) * .25
    return fade(reverb(x, 2.2, .26, 3500), .002, .8)


def harp(m=60):
    f, n = hz(m), int(2.4 * SR)
    p = SR / f
    N = int(p)
    rng = np.random.default_rng(4)
    b = filt(rng.normal(size=N * 4), None, 4500)[-N:]
    x = np.zeros(n); x[:N] = b - b.mean()
    y = lfilter([1], np.concatenate([[1], np.zeros(N - 1), [-.498, -.498]]), x)
    # the string's length is a whole number of samples: correct the pitch
    y = np.interp(np.arange(n) * (f * (N + .5) / SR), np.arange(n), y, right=0)
    return fade(reverb(y / np.abs(y).max(), 1.8, .25, 5000), .001, .6)


def sleighbells(seed=0):
    rng = np.random.default_rng(seed)
    t = T(.42)
    x = np.zeros(len(t))
    for _ in range(26):
        f0 = rng.uniform(3800, 11000); at = max(0, rng.normal(.008, .012))
        u = np.maximum(t - at, 0)
        x += np.sin(2 * np.pi * f0 * u) * np.exp(-u * rng.uniform(14, 38)) * (t >= at) * rng.uniform(.3, 1)
    x += filt(rng.normal(size=len(t)), 6000, None) * np.exp(-t * 40) * 2
    return fade(x, .001, .08)


def timpani(m=38):
    f, t = hz(m), T(2.6)
    x = 0
    for r, a, d in ((1, 1, 2.0), (1.504, .6, 2.8), (1.99, .38, 3.6), (2.44, .22, 4.5), (2.89, .14, 6)):
        x = x + a * np.sin(2 * np.pi * f * r * t * (1 + .004 * np.exp(-t * 12))) * np.exp(-t * d)
    rng = np.random.default_rng(3)
    x += filt(rng.normal(size=len(t)), None, 600) * np.exp(-t * 45) * 1.3
    return fade(reverb(x, 2.0, .28, 2000), .001, .7)


def crash():
    rng = np.random.default_rng(6)
    t = T(3.2)
    x = filt(rng.normal(size=len(t)), 2500, None) * (np.exp(-t * 1.7) * .7 + np.exp(-t * 14))
    for f in rng.uniform(2200, 9500, 40):
        x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * rng.uniform(1.5, 4)) * .05
    return fade(x, .001, .8)


def swell():
    x = crash()[: int(2.4 * SR)][::-1]
    t = np.linspace(0, 1, len(x))
    return fade(x * t ** 1.4, .2, .03)


def kick():
    t = T(.36)
    f = 46 + 130 * np.exp(-t * 38)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    x += np.random.default_rng(1).normal(size=len(t)) * np.exp(-t * 400) * .4
    return fade(np.tanh(x * 1.6), .0005, .08)


def snare():
    rng = np.random.default_rng(9)
    t = T(.42)
    x = filt(rng.normal(size=len(t)), 1300, 9000) * np.exp(-t * 15) * 1.6 + np.sin(2 * np.pi * (185 + 60 * np.exp(-t * 60)) * t) * np.exp(-t * 22) * .8
    return fade(reverb(np.tanh(x * 1.2), .8, .25, 6000), .0005, .08)


def wind():
    rng = np.random.default_rng(15)
    n = int(7.0 * SR)
    t = np.arange(n) / SR
    nz = rng.normal(size=n)
    x = 0
    for f, w, r, p in ((280, 90, .21, 0), (520, 110, .13, 2), (840, 120, .31, 4)):
        g = .5 + .5 * np.sin(2 * np.pi * r * t + p) + .25 * np.sin(2 * np.pi * r * 2.7 * t)
        x = x + filt(nz, f - w, f + w, 1) * np.maximum(g, .05) ** 1.5 * (400 / f) ** .4
    return looped(fade(x, .4, 0), 1.0, 5.5, .9)


def fire():
    rng = np.random.default_rng(16)
    n = int(5.0 * SR)
    x = filt(rng.normal(size=n), 60, 420, 1) * .20
    for _ in range(150):
        at = rng.integers(0, n - 3000); L = rng.integers(120, 1500)
        e = np.exp(-np.arange(L) / (L * .18))
        x[at:at + L] += filt(rng.normal(size=L + 400), 900, rng.uniform(3000, 9000))[400:] * e * rng.uniform(.2, 1.6) ** 2
    return looped(fade(x, .3, 0), .8, 3.8, .5)


def boom():
    rng = np.random.default_rng(17)
    t = T(2.4)
    x = filt(rng.normal(size=len(t)), None, 260, 2) * np.exp(-t * 3.6) * 5
    for _ in range(70):
        at = int(rng.uniform(.28, 1.6) * SR); L = 500
        x[at:at + L] += filt(rng.normal(size=L), 2500, None) * np.exp(-np.arange(L) / 60) * rng.uniform(.05, .3)
    return fade(reverb(np.tanh(x), 2.2, .30, 1800), .002, .6)


def whistle():
    t = T(.85)
    f = 700 + 1500 * (t / .85) ** .7
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR + 2 * np.sin(2 * np.pi * 31 * t)) * (.3 + t), .05, .2)


def shimmer():
    """A falling star: a glissando of tiny bells."""
    rng = np.random.default_rng(18)
    t = T(3.6)
    x = np.zeros(len(t))
    sc = [0, 2, 4, 7, 9]
    for i in range(44):
        m = 108 - i // 1 * .62
        o = int(m // 12) * 12 + min(sc, key=lambda q: abs(q - m % 12))
        at = .03 + i * .034 + rng.uniform(0, .01)
        u = np.maximum(t - at, 0)
        x += np.sin(2 * np.pi * hz(o) * u) * np.exp(-u * 5) * (t >= at) * (.35 + .65 * np.exp(-((i - 18) / 14) ** 2))
    return fade(reverb(x, 3.0, .5, 7000), .003, 1.0)


def key():
    rng = np.random.default_rng(19)
    t = T(.09)
    x = filt(rng.normal(size=len(t)), 900, 5000) * (np.exp(-t * 180) + .6 * np.exp(-np.abs(t - .045) * 300))
    return fade(x, .0003, .02)


def tvon():
    rng = np.random.default_rng(20)
    t = T(1.6)
    x = filt(rng.normal(size=len(t)), None, 700) * np.exp(-t * 60) * 6 + np.sin(2 * np.pi * 100 * t) * .25 * np.exp(-t * 2.2) + filt(rng.normal(size=len(t)), 2000, 8000) * .3 * np.exp(-np.abs(t - .25) * 9)
    return fade(x, .001, .5)


# name: (maker, arguments, root note, sample rate, loudness 0-1)
BANK = {
    "box": (musicbox, (84,), 84, 24000, .80), "bell": (bell, (60,), 60, 24000, .85), "glock": (glock, (84,), 84, 24000, .75),
    "box_lo": (musicbox, (84,), 84, 40000, .80), "glock_lo": (glock, (84,), 84, 40000, .75),
    "piano3": (piano, (48,), 48, 24000, .85), "piano4": (piano, (62,), 62, 20000, .85), "piano5": (piano, (76,), 76, 22000, .80),
    "harp": (harp, (64,), 64, 22000, .80),
    "ah3": (choir, (50, "ah"), 50, 24000, .80), "ah4": (choir, (60, "ah"), 60, 24000, .80), "ah5": (choir, (70, "ah"), 70, 24000, .80),
    "oo3": (choir, (50, "oo"), 50, 22000, .80), "oo4": (choir, (62, "oo"), 62, 22000, .80),
    "str2": (strings, (43,), 43, 22000, .80), "str3": (strings, (55,), 55, 24000, .80), "str4": (strings, (67,), 67, 20000, .80),
    "sleigh": (sleighbells, (), 60, 28000, .60), "timp": (timpani, (38,), 38, 18000, .95), "crash": (crash, (), 60, 24000, .70), "swell": (swell, (), 60, 24000, .75),
    "kick": (kick, (), 60, 16000, .95), "snare": (snare, (), 60, 22000, .85), "wind": (wind, (), 60, 18000, .80), "fire": (fire, (), 60, 18000, .70),
    "boom": (boom, (), 60, 14000, .95), "whistle": (whistle, (), 60, 14000, .4), "shimmer": (shimmer, (), 60, 24000, .75), "key": (key, (), 60, 20000, .7), "tvon": (tvon, (), 60, 18000, .8),
}


# The sampler plays steps, without a filter: everything in a sample appears again above it, mirrored
# at the sample rate. These are stored finer than their sound needs, to have that out of hearing;
# the number is the rate their treble is cut for.
TREBLE = {"box_lo": 24000, "glock_lo": 24000, "wind": 9000, "oo3": 13000, "oo4": 13000, "timp": 9000, "bell": 16000, "piano3": 16000, "str2": 14000, "str3": 16000, "ah3": 18000, "ah4": 18000, "ah5": 18000}


# far below their own note these would run at 12 kHz: there a finer copy of the same sound plays
LOW = {"box": ("box_lo", 78), "glock": ("glock_lo", 78)}


def divider(rate):
    """The sampler's rate register. One sample takes two ticks of the 6.25 MHz clock more than it
    says (measured on the machine: without this every note is flat, the high ones by a quarter tone)."""
    return max(20, min(65535, round(6250000 / rate) - 2))


def render(name):
    """-> (pcm int16 range, rate, root note, loop or None)"""
    c = os.path.join(ROOT, "build", "samples", name + ".npz")
    if os.path.exists(c) and os.path.getmtime(c) > os.path.getmtime(__file__):
        d = np.load(c)
        return d["x"], int(d["r"]), int(d["m"]), tuple(d["l"]) if d["l"][1] else None
    fn, args, root, rate, loud = BANK[name]
    y = fn(*args)
    x, loop = y if isinstance(y, tuple) else (y, None)
    # to the sample's own rate
    n = int(len(x) * rate / SR)
    s = butter(8, min(.92, .92 * TREBLE.get(name, rate) / SR), "low", output="sos")
    x = np.interp(np.arange(n) * SR / rate, np.arange(len(x)), sosfilt(s, np.concatenate([x, np.zeros(64)]))[:len(x)])
    if loop:
        loop = (int(loop[0] * rate / SR), min(int(loop[1] * rate / SR), n))
        x = x[:loop[1]]
    pk = np.abs(x).max()
    x = np.round(x / pk * loud * 32000).astype(np.int16)
    os.makedirs(os.path.dirname(c), exist_ok=True)
    np.savez(c, x=x, r=rate, m=root, l=np.array(loop or (0, 0)))
    return x, rate, root, loop


if __name__ == "__main__":
    tot = 0
    for k in BANK:
        x, r, m, l = render(k)
        tot += len(x) * 2
        sp = np.abs(np.fft.rfft(x.astype(float) * np.hanning(len(x))))
        print(f"{k:8s} {len(x)*2/1024:6.0f} KB  {len(x)/r:5.2f} s  root {hz(m):7.1f} Hz, strongest {sp.argmax()*r/len(x):7.1f} Hz  rms {np.sqrt((x.astype(float)**2).mean())/32768:.3f}  loop {l}")
    print(tot / 1048576, "MB")
