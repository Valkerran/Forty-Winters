#!/usr/bin/env python3
"""quit_hw.py - does quitting leave a real machine as it was? After run_hw.py (the data must be in the REU).

Nobody presses a key: the engine's look at the keyboard is replaced, in memory, by "RUN/STOP and Q are down".
Starting a program over the network resets the palette, so nothing here does that: programs are written into
memory and started from BASIC, by typing into its keyboard buffer."""
import os, struct, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from u64 import U64
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda n: open(os.path.join(root, "build", n), "rb").read()
u = U64(); prg, eng = B("forty-winters.prg"), B("engine.bin")
lab = {a.strip(): b.strip() for a, b in (l.split("=", 1) for l in B("engine.lbl").decode().splitlines() if "=" in l)}
at = lambda n: int(lab[n].lstrip(":").strip().replace("$", "0x"), 0)
DEFAULT = bytes.fromhex("000000f7f7f78d2f346ad4cd9835a44cb4422c29b1efef5d984e205b3800d1676d4a4a4a7b7b7b9fef936d6aefb2b2b2")
PROBE = """* = $c100
        ldx #0
-       lda $df1c
        and #$30
        bne -
-       lda $c001,x
        sta $df1d
        inx
        cpx $c000
        bne -
        lda #1
        sta $df1c
-       lda $df1c
        and #$30
        cmp #$10
        beq -
        ldx #0
-       bit $df1c
        bpl +
        lda $df1e
        sta $c040,x
        inx
        bne -
+       lda #2
        sta $df1c
        lda #$5a
        sta $c0ff
        rts
"""
with tempfile.TemporaryDirectory() as d:
    open(d + "/p.asm", "w").write(PROBE); subprocess.run(["64tass", "-q", "--nostart", "-o", d + "/p", d + "/p.asm"], check=True); probe = open(d + "/p", "rb").read()


def basic():
    s = bytes(u.read(0x400, 1000)); t = "".join(chr(c + 64) if 1 <= c < 27 else chr(c) if 32 <= c < 64 else "." for c in s)
    return "COMMODORE 64 BASIC V2" in t and "READY." in t


def typed(line):
    assert basic(), "not in BASIC"
    u.write(0x277, line.encode() + b"\r"); u.write(0xC6, bytes([len(line) + 1])); time.sleep(.6)


def uci(*cmd):
    u.write(0xC100, probe); u.write(0xC000, bytes([len(cmd), *cmd])); u.write(0xC0FF, b"\0"); typed("SYS49408")
    r = u.read(0xC000, 256); assert r[255] == 0x5A, "probe did not run"; return bytes(r[0x40:0x70])


def show(first, seconds=11):
    ends = [struct.unpack_from("<H", eng, at("PARTTAB") - 0x400 + 8 * i)[0] for i in range(16)]
    u.reu_write(struct.pack("<HB", first, next(i for i, e in enumerate(ends) if e > first)), at("startfr"))
    u.write(0x801, prg[2:]); typed("RUN"); time.sleep(seconds)
    f = struct.unpack("<H", u.read(6, 2))[0]; assert first < f < first + 2000, ("show is not running", f)
    return f, bytes(u.read(at("PALSAVE"), 48))


def leave():
    u.write(eng.index(b"\xad\x01\xdc") + 0x400, b"\xa9\x3f\xea"); time.sleep(2)
    io = u.read(0xD000, 64); return basic(), io[0x20] & 15, io[0x21] & 15, io[0x31]


name = lambda p: "factory" if p == DEFAULT else "own" if p == mine else "the show's" if p else "none"
mine = bytes(v * 7 // 8 + 3 for v in DEFAULT); bad = 0
def check(what, first, want):
    global bad
    before = uci(4, 0x51); f, saved = show(first); back = leave(); now = uci(4, 0x51); ok = back == (True, 14, 6, 0) and now == want == saved; bad += not ok
    print(f"{what}: palette before {name(before)}, saved {name(saved)}, after quitting at frame {f} {name(now)}; BASIC {back} -> {'OK' if ok else 'WRONG'}", flush=True)

u.reset(); time.sleep(3)
try:
    uci(4, 0x54); check("house", 1000, DEFAULT)
    uci(4, 0x52, *mine); check("tunnel", 5400, mine)
    f, _ = show(11000); pal = bytes(u.read(0x300, 48)); u.reset(); time.sleep(3); print("after a reset in the middle of the flight the palette is", name(uci(4, 0x51)))
    uci(4, 0x52, *pal); check("flight, starting with the show's colours", 11000, DEFAULT)
finally:
    u.reu_write(bytes(3), at("startfr"))
sys.exit(bad)
