#!/usr/bin/env python3
"""Where the time of a part goes: profile.py part_flight 12000 200 (part, first frame, frames)"""
import bisect, os, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
part, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
subprocess.run(f"64tass -q -a -b -o build/x.bin -l build/x.lbl src/{part}.asm".split(), check=True)
lab = []
for f, lo, hi in (("build/x.lbl", 0xE000, 0xFF00), ("build/engine.lbl", 0x400, 0xC00)):
    for l in open(f):
        k, _, v = l.replace(" ", "").strip().partition("=")
        if v.startswith("$") and "." not in k and k.islower() and lo <= int(v[1:], 16) < hi:
            lab.append((int(v[1:], 16), k))
lab.sort(); A = [a for a, _ in lab]
r = subprocess.run(f"./build/c64u build/forty-winters.prg build/forty-winters.reu -f {first + n} -s {first} -l build/log.txt".split(), env={**os.environ, "PROF": "build/prof.txt"}, stderr=subprocess.PIPE, text=True)
tot = {}
for l in open("build/prof.txt"):
    a, c = l.split(); a = int(a, 16)
    k = "INTERRUPT" if a == 0 else lab[max(0, bisect.bisect_right(A, a) - 1)][1]
    tot[k] = tot.get(k, 0) + int(c)
print("cycles a frame, of 1238000")
for k, v in sorted(tot.items(), key=lambda q: -q[1])[:24]:
    print(f"  {k:12s} {v / n:9.0f}  {v / n / 12380:5.1f} %")
