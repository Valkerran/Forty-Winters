#!/usr/bin/env python3
"""What instructions really cost: runs probes/probe3.asm on the machine and in the emulator.
costs.py [hw]"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAMES = """nop|lda #|lda abs|lda abs,x c9|lda abs,x a0|sta abs|sta abs,x c9|sta abs,x a0|sta (),y c9|sta (),y a0|lda (),y|inc abs|inc zp|lda zp|sta zp|pha pla|jsr rts|beq taken
sta d021|sta df02|lda d012|inx|land inner loop|land fill loop|dma 1|dma 80|dma 160|sta d418|lda dd06""".replace("\n", "|").split("|")
subprocess.run("64tass -q -a -o build/probe3.prg probes/probe3.asm".split(), check=True)
subprocess.run("./build/c64u build/probe3.prg build/forty-winters.reu -f 1500 -r build/probe3.ram".split(), stderr=subprocess.DEVNULL)
emu = open("build/probe3.ram", "rb").read()[0xC000:0xC100]
hw = None
if "hw" in sys.argv:
    from u64 import DEMO, U64
    u = U64(); u.apply(DEMO); u.write(0xC0FF, b"\0"); u.run_prg(open("build/probe3.prg", "rb").read())
    for _ in range(40):
        time.sleep(.5)
        hw = u.read(0xC000, 256)
        if hw[255] == 0x5A:
            break
    u.reset()
v = lambda r, i: (r[i * 2] | r[i * 2 + 1] << 8) * 63 / (512 if i in (24, 25, 26, 28) else 4096)
for i, n in enumerate(NAMES):
    e = v(emu, i)
    print(f"{n:16s} emulator {e:7.2f}" + (f"   machine {v(hw, i):7.2f}   {v(hw, i) - e:+6.2f}" if hw else ""))
