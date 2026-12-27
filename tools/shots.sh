#!/bin/sh
# tools/shots.sh OUT.png COLUMNS FRAME...: several emulator frames on one sheet (picture window only)
cd "$(dirname "$0")/.." || exit 1
o=$1; c=$2; shift 2; rm -f "$o"
last=0; for f in "$@"; do [ "$f" -gt "$last" ] && last=$f; done
v=$(awk '$1=="vsync"{sub(/.*\$/,"");print}' build/engine.lbl)
./build/c64u build/forty-winters.prg build/forty-winters.reu -f $((last+1)) -s 0 -v build/f.rgb -K "$(echo "$@" | tr ' ' ',')" -i "$v" -w -l build/log.txt 2>&1 | tail -4
python3 - "$o" "$c" "$@" <<'P'
import numpy as np, sys
from PIL import Image
o, c, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
a = np.fromfile("build/f.rgb", np.uint8).reshape(-1, 272, 384, 3)[:, 34:236, 39:361]
w, h = 604, 404
s = Image.new("RGB", (w * c, h * ((len(a) + c - 1) // c)))
for i, im in enumerate(a):
    s.paste(Image.fromarray(im).resize((644, 404), 0).resize((w, h), Image.BICUBIC), (i % c * w, i // c * h))
s.save(o)
P
