#!/usr/bin/env python3
"""Compares a recording of the real machine (tools/record_hw.sh) with the emulator's video of the
same build, frame by frame.   compare_hw.py CAPTURE.mkv REFERENCE.mkv OUTDIR [loop length]
Writes OUTDIR/score.npy (capture frame, show frame, difference in levels, ...) and prints what stands out."""
import subprocess, sys
import numpy as np

CAP, REF, OUT = sys.argv[1:4]
LOOP = int(sys.argv[4]) if len(sys.argv) > 4 else 21164
GW, GH = 80, 50                                            # both are compared as 80 x 50 averages


def frames(path, w, h, vf):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-an", "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    n = w * h * 3
    out = []
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        out.append(np.frombuffer(b, np.uint8).reshape(h, w, 3))
    return np.array(out)


def small(path, crop):
    return frames(path, GW, GH, f"crop={crop},scale={GW}:{GH}:flags=area")


# the 320 x 200 window: reference pixels 40-359, lines 35-234; capture pixels (see calibrate below)
ref = small(REF, "320:200:40:35").astype(np.float32)
cap = small(CAP, "600:400:59:87").astype(np.float32)
print(len(ref), "reference frames,", len(cap), "captured frames")
if len(ref) > LOOP:
    ref = ref[:LOOP]

# the way to the recording treats the picture as limited range twice (measured), and draws scan lines
f = lambda v: np.clip((v - 16) * 255 / 219, 0, 255)
ref = f(f(ref)) if len(sys.argv) < 6 else ref
g = lambda a: a.reshape(len(a), -1)
R, C = g(ref), g(cap)
C = C * (np.percentile(R[::20], 98) / max(1, np.percentile(C[::20], 98)))

# when each frame was captured
pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", CAP], capture_output=True, text=True).stdout
pts = np.array(sorted(float(q.strip(",")) for q in pts.split()))[:len(C)]
FPS = 985248 / 63 / 312
due = (pts - pts[0]) * FPS                                  # frames shown since the first one


def dist(c, idx):
    return np.sqrt(((R[idx] - c) ** 2).mean(1))


# the start is where many frames from everywhere fit together
probe = np.linspace(5, len(C) - 5, 160).astype(int)
tot = np.zeros(LOOP)
allr = np.arange(LOOP)
for i in probe:
    d = np.minimum(dist(C[i:i + 1], allr), 40)
    tot += np.roll(d, -int(round(due[i])) % LOOP)
off = int(tot.argmin())
print("the recording starts at show frame", off, f"(mean difference {tot[off] / len(probe):.1f}, typical elsewhere {np.median(tot) / len(probe):.1f})")
res = []
lag = 0.0
for i in range(len(C)):
    p = int(round(off + due[i] + lag))
    idx = np.arange(p - 3, p + 4)
    d = dist(C[i:i + 1], idx % LOOP)
    k = int(d.argmin())
    if d.max() - d.min() > 1.5:                             # something moves: follow it
        lag += .1 * (idx[k] - p)
    res.append((i, idx[k] % LOOP, d[k], C[i].mean(), R[idx[k] % LOOP].mean(), lag))
res = np.array(res)
np.save(OUT + "/score.npy", res)
d = res[:, 2]
print(f"difference: median {np.median(d):.3f}, 90% {np.percentile(d, 90):.3f}, 99% {np.percentile(d, 99):.3f}, worst {d.max():.3f}")
bad = np.where(d > max(9, 4 * np.median(d)))[0]
runs = []
for i in bad:
    if runs and i - runs[-1][1] <= 3:
        runs[-1][1] = i
    else:
        runs.append([i, i])
print(len(bad), "frames stand out, in", len(runs), "places")
for a, b in runs[:60]:
    print(f"  captured {a}-{b}  show frame {int(res[a, 1])}-{int(res[b, 1])}  worst {d[a:b + 1].max():.2f}")
print("drift at the end", round(lag, 1), "frames")
for name, (x, y) in {"prologue": (0, 864), "house": (864, 2592), "room": (2592, 4512), "tv": (4512, 5152), "tunnel": (5152, 7072), "years": (7072, 9112), "attic": (9112, 10612),
                     "flight": (10612, 13636), "door": (13636, 15364), "ready": (15364, 16564), "finale": (16564, 20684), "end": (20684, LOOP)}.items():
    q = (res[:, 1] >= x) & (res[:, 1] < y)
    if q.any():
        st = np.diff(res[q, 1])
        print(f"  {name:9s} {q.sum():5d} frames, difference median {np.median(d[q]):5.2f}  99% {np.percentile(d[q], 99):6.2f}  worst {d[q].max():6.2f}")
