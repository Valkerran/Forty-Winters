#!/usr/bin/env python3
"""Compares a recording of the real machine's sound with the offline mix, moment by moment.
compare_sound.py CAPTURE.wav MIX.wav OUTDIR [how many places to list]

The mix is laid on the recording first as a whole and then piece by piece (the two clocks differ).
Every 10 ms and every third of a semitone-ish band is then compared; a gain for each band and scene
takes out the differences between the machine's SID and the simple model of it. What is left is
listed: extra (in the recording only) and missing (in the mix only), and overload (flat peaks)."""
import os, sys, wave
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, uniform_filter1d, median_filter
from scipy.signal import resample_poly, fftconvolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import CUE
CUES = {k: v for k, v in CUE.items() if k in ("prologue", "house", "room", "tv", "tunnel", "years", "attic", "flight", "door", "type", "joy", "wish", "coda")}
FPS, LOOP, SR, HOP = 985248 / 63 / 312, 21164, 48000, 480


def load(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(np.float32) / 32768
        r = w.getframerate()
    return (resample_poly(x, 160, 147, axis=0).astype(np.float32) if r == 44100 else x), r


def spec(x, n=4096):
    """Log-spaced bands (4 a semitone low down would be too fine: 2 a semitone from 55 Hz to 14 kHz)."""
    w = np.hanning(n).astype(np.float32)
    pad = np.pad(x, (n // 2, n // 2))
    k = (len(pad) - n) // HOP + 1
    fr = np.fft.rfftfreq(n, 1 / SR)
    ed = 55 * 2 ** (np.arange(0, 8 * 12 + 1) / 12)
    M = np.zeros((len(ed) - 1, len(fr)), np.float32)
    for i in range(len(ed) - 1):
        c = np.sqrt(ed[i] * ed[i + 1]); bw = max((ed[i + 1] - ed[i]) / 2, SR / n * .8)
        M[i] = np.clip(1.5 - np.abs(fr - c) / bw, 0, 1)
    out = np.empty((k, len(ed) - 1), np.float32)
    for a in range(0, k, 2000):
        idx = np.arange(a, min(k, a + 2000))[:, None] * HOP + np.arange(n)[None]
        out[a:a + 2000] = (np.abs(np.fft.rfft(pad[idx] * w, axis=1)) ** 2).astype(np.float32) @ M.T
    return out


def onsets(s):
    l = 10 * np.log10(s + 1e-7 * s.max())
    o = np.clip(np.diff(l, axis=0, prepend=l[:1]), 0, 20)
    return o - o.mean(0)


if __name__ == "__main__":
    out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    cap, _ = load(sys.argv[1]); mix, _ = load(sys.argv[2])
    many = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    n = int(round(LOOP / FPS * SR)); mix = np.pad(mix, ((0, max(0, n - len(mix))), (0, 0)))[:n]
    A, B = spec(cap.mean(1)), spec(mix.mean(1))
    # where in the loop the recording starts: note starts in every band, over the whole length
    # (the rhythm alone repeats too much)
    m = len(B); oa, ob = onsets(A), onsets(B); k = min(len(oa), m)
    F = lambda z: np.fft.rfft(z, m, axis=0)
    cc = sum(np.fft.irfft(F(oa[:k, b]) * np.conj(F(ob[:, b])), m) for b in range(0, 96, 2))
    start = -int(np.argmax(cc)) % m
    far = np.delete(cc, np.arange(np.argmax(cc) - 30, np.argmax(cc) + 31) % m).max()
    print(f"recording starts at show frame {start * HOP / SR * FPS:.0f}; match {cc.max() / np.sqrt((oa[:k, ::2] ** 2).sum() * (ob[:, ::2] ** 2).sum()):.2f}, next best place {far / cc.max():.2f} of that")
    if far > .7 * cc.max(): print("  NOT SURE about the start")
    # piece by piece: 12 s windows, +-150 ms, with the waveforms' envelopes at 1 ms
    T, D = [], []
    for t in range(0, len(oa) - 1200, 400):
        x = oa[t:t + 1200, ::2]; idx = (t + start + np.arange(-15, 1215)) % m; y = ob[idx][:, ::2]
        c = np.array([(x * y[q:q + 1200]).sum() for q in range(31)]); q = int(np.clip(np.argmax(c), 1, 29))
        T.append((t + 600) * 10); D.append(10 * (q - 15 + .5 * (c[q - 1] - c[q + 1]) / (c[q - 1] - 2 * c[q] + c[q + 1])))
    D = median_filter(np.array(D, float), 9); fit = np.polyfit(T, D, 1)
    keep = np.abs(D - np.polyval(fit, T)) < 15; fit = np.polyfit(np.array(T)[keep], D[keep], 1)
    print(f"offset {np.polyval(fit, 0):+.0f} ms, drift {fit[0] * 1e6:+.0f} ppm, jitter {np.abs(D - np.polyval(fit, T))[keep].max():.0f} ms, {100 * keep.mean():.0f} % of pieces agree")
    i = np.arange(len(A)); j = i + start + np.polyval(fit, i * 10) / 10
    show = (j * HOP / SR * FPS) % LOOP
    R = B[np.round(j).astype(int) % len(B)]
    fl = 1e-7 * max(A.max(), R.max())
    a, r = 10 * np.log10(A + fl), 10 * np.log10(R + fl)
    names = sorted(CUES, key=CUES.get); ends = [CUES[k] for k in names[1:]] + [LOOP]
    g = np.zeros_like(a); d = a - r
    lvl = lambda x: 10 * np.log10((x ** 2).mean() + 1e-12)
    print("scene      agreement  level against mix   loudest peak  flat peaks")
    for k, e in zip(names, ends):
        q = (show >= CUES[k]) & (show < e)
        if q.sum() < 100: continue
        w = np.maximum(a[q], r[q]) > np.maximum(a[q], r[q]).max() - 45
        gain = np.array([np.median(d[q][w[:, b], b]) if w[:, b].sum() > 30 else np.nan for b in range(a.shape[1])])
        gain = np.where(np.isnan(gain), np.nanmedian(gain), gain); g[q] = np.clip(gaussian_filter1d(gain, 1), -25, 25)
        t = np.where(q)[0]; x = cap[np.repeat(q, HOP)[:len(cap)].nonzero()[0]]; pk = np.abs(x).max()   # a scene can be there twice
        flat = int(((np.abs(x[1:]) > .9 * pk) & (np.abs(np.diff(x, axis=0)) < 2e-4)).sum())
        c = np.corrcoef((a[q] - g[q]).ravel(), r[q].ravel())[0, 1]
        mx = mix[((np.round(j[t]).astype(int) % len(B))[:, None] * HOP + np.arange(0, HOP, 7)[None]) % len(mix)]
        print(f"  {k:9s} {c:.3f}      {lvl(x) - lvl(mx):+5.1f} dB          {20 * np.log10(pk):+5.1f} dB      {flat}")
    a = a - g
    np.savez_compressed(out + "/sound.npz", a=a.astype(np.float16), r=r.astype(np.float16), show=show.astype(np.float32), g=g[::50].astype(np.float16))
    # what one side has and the other, 40 ms either way and a semitone up or down, has not
    near = lambda z: maximum_filter1d(maximum_filter1d(z, 9, axis=0), 3, axis=1)
    loud = np.maximum(a.max(1), r.max(1)); ref = uniform_filter1d(loud, 100)
    ex = np.clip(a - near(r) - 9, 0, 20) * (a > (ref - 26)[:, None]); mi = np.clip(r - near(a) - 9, 0, 20) * (r > (ref - 26)[:, None])
    for name, z in (("extra", ex), ("missing", mi)):
        v = uniform_filter1d(z.sum(1), 10)
        print(f"{name}: mean {v.mean():.2f}")
        w = v.copy(); lst = []
        for _ in range(many):
            k = int(np.argmax(w))
            if w[k] < 6: break
            lo, hi = k, k
            while lo > 0 and v[lo - 1] > max(3, v[k] * .25): lo -= 1
            while hi < len(v) - 1 and v[hi + 1] > max(3, v[k] * .25): hi += 1
            w[max(0, lo - 10):hi + 11] = 0
            bs = np.argsort(-z[lo:hi + 1].sum(0))[:4]; lst.append((v[lo:hi + 1].sum(), lo, hi, k, bs))
        for tot, lo, hi, k, bs in sorted(lst, key=lambda q: -q[0]):
            f = show[lo]; sc = [n_ for n_ in names if CUES[n_] <= f][-1]
            print(f"  {tot:7.0f}  at {lo / 100:6.2f} s for {(hi - lo + 1) * 10:5d} ms  show {f:7.1f} = {sc} + {f - CUES[sc]:6.1f}  bands " + " ".join(["C C#D D#E F F#G G#A A#B "[2 * ((b + 9) % 12):][:2].strip() + str((b + 9) // 12 + 1) for b in bs]))
