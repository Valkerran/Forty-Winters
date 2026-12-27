#!/bin/sh
# tools/shot.sh FRAME OUT.png [emulator options]: one frame from the emulator as a picture
cd "$(dirname "$0")/.." || exit 1
f=$1; o=$2; shift 2
./build/c64u build/forty-winters.prg build/forty-winters.reu -f $((f+1)) -s "$f" -v build/f.rgb -w -l build/log.txt "$@" 2>&1 | tail -6
python3 -c "
import numpy as np,sys; from PIL import Image
a=np.fromfile('build/f.rgb',np.uint8).reshape(-1,272,384,3); Image.fromarray(a[-1]).resize((768,544),0).save('$o')"
