#!/usr/bin/env python3
"""Looks into the running demo over the network: frame counter against the clock, and the
picture itself, rebuilt from the C64's memory.   watch_hw.py OUT.png [seconds between looks] [looks]
Every look stops the C64's processor for a moment."""
import os, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from u64 import U64
u = U64()
out, gap, looks = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 5, int(sys.argv[3]) if len(sys.argv) > 3 else 6
ims, last = [], None
for k in range(looks):
    t = time.time()
    fr = u.read(6, 2); f = fr[0] | fr[1] << 8
    pal = np.frombuffer(u.read(0x300, 48), np.uint8).reshape(16, 3)
    mode = 0
    fb = b"".join(u.read(0x2000 + i * 0x1000, 0x1000) for i in range(10))
    fb = np.frombuffer(fb, np.uint8).reshape(160, 256)
    px = np.zeros((200, 320), np.uint8)
    half = 5152 < f < 7072 or 10612 < f < 13636
    rows = np.concatenate([np.arange(168) // 2, np.arange(168, 200)]) if half else np.arange(200)
    b = fb[:, rows].T
    px[:, 0::2], px[:, 1::2] = b & 15, b >> 4
    if half:
        px[1::2] = np.roll(px[1::2], 1, 1)
    ims.append(np.asarray(pal)[px].astype(np.uint8))
    s = "" if last is None else f"  {(f - last[0]) / (t - last[1]):.2f} frames a second since the last look"
    print(f"frame {f}{s}", flush=True)
    last = (f, t)
    time.sleep(max(0, gap - (time.time() - t)))
c = min(4, len(ims)); r = (len(ims) + c - 1) // c
s = Image.new("RGB", (600 * c, 400 * r))
for i, im in enumerate(ims):
    s.paste(Image.fromarray(im).resize((600, 400), 0), (i % c * 600, i // c * 400))
s.save(out)
