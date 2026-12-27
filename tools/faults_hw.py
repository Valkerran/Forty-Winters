#!/usr/bin/env python3
"""Looks for small faults (stray characters, missing pieces) in a recording of the real machine.
faults_hw.py CAPTURE.mkv REFERENCE.mkv OUTDIR   (run compare_hw.py first: it says which frame is which)"""
import subprocess, sys
import numpy as np
CAP, REF, OUT = sys.argv[1:4]
GW, GH = 160, 100
pair = np.load(OUT + "/score.npy")[:, 1].astype(int)


def stream(path, crop):
    p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-nostdin", "-i", path, "-an", "-vf", f"crop={crop},scale={GW}:{GH}:flags=area", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    while len(b := p.stdout.read(GW * GH * 3)) == GW * GH * 3:
        yield np.frombuffer(b, np.uint8).reshape(GH, GW, 3)


ref = np.array(list(stream(REF, "320:200:40:35")))
cap = np.array(list(stream(CAP, "600:400:59:87")))
bars = (cap[:, 50, 10].min(1) > 240) & (cap[:, 50, 30, 2] < 40) & (cap[:, 50, 130, 0] < 40)
print(int(bars.sum()), "frames without a signal")


def feat(a):
    a = a.reshape(-1, 3).astype(np.float32) / 255
    r, g, b = a.T
    return np.stack([np.ones_like(r), r, g, b, r * r, g * g, b * b, r * g, g * b, r * b], 1)


def job(i):
    """How many cells of captured frame i cannot be explained by the show's frames around it."""
    c = cap[i].astype(np.float32); y = c.reshape(-1, 3)
    if bars[i]:
        return 0, 0, 0
    best = None
    for k in range(pair[i] - 2, pair[i] + 3):
        d = ref[k % 21164][::3, ::3].astype(np.float32) - c[::3, ::3]
        e = float((d - d.mean((0, 1))).std())
        if best is None or e < best[0]:
            best = e, k
    X = feat(ref[best[1] % 21164]); w = np.ones(len(X), bool)
    for _ in range(3):                                      # the colours of the signal path, fitted for this frame
        A = X[w][::3]; M = np.linalg.solve(A.T @ A + 1e-2 * np.eye(10), A.T @ y[w][::3])
        e = np.abs(np.clip(X @ M, 0, 255) - y).max(1); w = e <= max(15, np.percentile(e, 85))
    lo = hi = None
    for k in range(best[1] - 1, best[1] + 2):
        v = np.clip(feat(ref[k % 21164]) @ M, 0, 255).reshape(GH, GW, 3)
        lo = v if lo is None else np.minimum(lo, v); hi = v if hi is None else np.maximum(hi, v)
    for ax in (0, 1):                                       # the grids of both pictures do not lie exactly on each other
        lo = np.minimum(np.minimum(lo, np.roll(lo, 1, ax)), np.roll(lo, -1, ax)); hi = np.maximum(np.maximum(hi, np.roll(hi, 1, ax)), np.roll(hi, -1, ax))
    m = np.maximum(lo - c, c - hi).max(2) > 40
    return int(m.sum()), best[1] % 21164, int(m.any(1).sum())


import multiprocessing as mp, os
os.environ["OMP_NUM_THREADS"] = "1"
with mp.get_context("fork").Pool(12) as pool:
    out = np.array(pool.map(job, range(len(cap)), chunksize=64), float)
np.save(OUT + "/faults.npy", out); 
n = out[:, 0]
print("cells of 16000 that do not fit: median", np.median(n), " 99%", np.percentile(n, 99), " worst", n.max())
runs = []
for i in np.where(n > 25)[0]:
    if runs and i - runs[-1][1] <= 5:
        runs[-1][1] = i
    else:
        runs.append([i, i])
print(len(runs), "places")
for a, b in sorted(runs, key=lambda q: -n[q[0]:q[1] + 1].max())[:40]:
    k = a + int(n[a:b + 1].argmax()); print(f"  captured {a}-{b}, show {pair[a]}-{pair[b]}: most {int(n[k])} cells at captured {k} show {int(out[k, 1])}")
