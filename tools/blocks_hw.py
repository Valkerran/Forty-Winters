#!/usr/bin/env python3
"""Colour-blind check of a recording: is every 32 x 20 pixel block of the picture the right one?
blocks_hw.py CAPTURE.mkv REFERENCE.mkv OUTDIR   (after compare_hw.py)"""
import multiprocessing as mp, os, subprocess, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
CAP, REF, OUT = sys.argv[1:4]
W, H, BW, BH, LOOP = 160, 100, 16, 10, 21164
pair = np.load(OUT + "/score.npy")[:, 1].astype(int)


def load(path, crop):
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-nostdin", "-i", path, "-an", "-vf", f"crop={crop},scale={W}:{H}:flags=area,format=gray", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


ref, cap = load(REF, "320:200:40:35"), load(CAP, "600:400:59:87")
blk = lambda a: a.reshape(H // BH, BH, W // BW, BW).transpose(0, 2, 1, 3).reshape(-1, BH * BW).astype(np.float32)


def job(i):
    c = blk(cap[i]); c = c - c.mean(1, keepdims=True); cn = np.sqrt((c ** 2).sum(1))
    best = np.full(len(c), -1.0); flat = np.zeros(len(c), bool)
    for k in range(-3, 4):
        r = blk(ref[(pair[i] + k) % LOOP]); r = r - r.mean(1, keepdims=True); rn = np.sqrt((r ** 2).sum(1))
        flat |= rn < 60                                     # nothing to recognise (fades, sky, crushed blacks)
        best = np.maximum(best, (c * r).sum(1) / (cn * rn + 1))
    # a block of the recording that has structure where the show has none is wrong as well
    dark = cn < 60
    return np.where(flat & (cn > 700), -1, np.where(flat | dark, 1, best))


with mp.get_context("fork").Pool(12) as pool:
    q = np.array(pool.map(job, range(len(cap)), chunksize=64))
np.save(OUT + "/blocks.npy", q)
bad = q < .35
n = bad.sum(1)
print(f"{len(cap)} frames, {q.size} blocks, agreement median {np.median(q[q < 1]):.2f}; wrong blocks {int(n.sum())} in {int((n > 0).sum())} frames")
runs = []
for i in np.where(n > 0)[0]:
    if runs and i - runs[-1][1] <= 8:
        runs[-1][1] = i
    else:
        runs.append([i, i])
for a, b in sorted(runs, key=lambda z: -n[z[0]:z[1] + 1].max())[:40]:
    k = a + int(n[a:b + 1].argmax())
    print(f"  captured {a}-{b}  show {pair[a]}-{pair[b]}  up to {n[a:b + 1].max()} of 100 blocks at {k}, rows {sorted(set((np.where(bad[k])[0] // 10 * 20).tolist()))}")
