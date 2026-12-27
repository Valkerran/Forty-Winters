"""The show as data: builds the REU image, the include files and the program.

Python decides everything that happens in a frame (sound events, palette, lights,
picture patches) and the C64 plays it; the moving things are computed on the C64."""
import samples
import os, struct, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "build", *p)
S = lambda *p: os.path.join(ROOT, "src", *p)
NAME = "forty-winters"
MAGIC = b"FORTY WINTERS v2"          # new with every release: the data of an older one may still be in the REU
REU_SMP = 0x003000
REU_ENGINE, REU_SCENES, REU_IDX, REU_PAR, REU_FREE = 0x000400, 0x002000, 0x010000, 0x090000, 0x0F0000
CHIP = [0x00, 0x20, 0x80, 0xA0, 0x40, 0x60, 0xC0, 0xE0]  # event byte bases: $D400 $D420 $D480 $D4A0 $D500 $D520 $D580 $D5A0


def lift(p, most=13.0):
    """Many televisions take the machine's HDMI levels for "limited range" and show everything
    below 16 as black. Dark colours are raised a little so that they stay apart either way;
    black stays black and bright colours stay as they are."""
    p = np.asarray(p, float)
    y = np.clip(p @ [.299, .587, .114], 0, 255)[..., None]
    return p + most * (1 - y / 255) ** 2 * (1 - np.exp(-(y / 8) ** 2))


class Reu:
    def __init__(self):
        self.mem = bytearray(1 << 24)
        self.top = REU_FREE
        self.seen = {}
        self.gaps = []
        self.use = {}

    def add(self, data, what="other", align=1, share=True, reach=0, cross=False):
        """Finds room. The REU cannot count past a 512 KB boundary, so nothing that is copied
        by DMA may lie across one (reach: bytes that are always read, cross: may cross)."""
        data = bytes(data)
        if share and (data, align) in self.seen:
            return self.seen[(data, align)]
        n, need = len(data), max(len(data), reach)
        up = lambda a: (a + align - 1) // align * align
        fits = lambda a: cross or need == 0 or a >> 19 == (a + need - 1) >> 19
        for g in self.gaps:                                # holes left before the boundaries
            a = up(g[0])
            if a + need <= g[1] and fits(a):
                if a > g[0]:
                    self.gaps.append([g[0], a])
                g[0] = a + n
                break
        else:
            a = up(self.top)
            if not fits(a):
                assert need <= 1 << 19, (what, need)
                self.gaps.append([a, (a | 0x7FFFF) + 1])
                a = up((a | 0x7FFFF) + 1)
            if a + n > len(self.mem):
                raise SystemExit("REU full: " + str(self.use))
            self.top = a + n
        self.mem[a:a + n] = data
        self.use[what] = self.use.get(what, 0) + n
        if share:
            self.seen[(data, align)] = a
        return a

    def put(self, addr, data):
        self.mem[addr:addr + len(data)] = bytes(data)


def le3(a):
    return bytes((a & 255, a >> 8 & 255, a >> 16 & 255))


def pack(img):
    """Colour indices (rows x even columns) to columns of bytes: left pixel in the low nibble."""
    img = np.asarray(img, np.uint8)
    return (img[:, 0::2] | img[:, 1::2] << 4).T.copy()  # [byte column][row]


class Show:
    def __init__(self, frames):
        self.n = frames
        self.reu = Reu()
        self.lines = np.full(frames, 200)                  # 168: no caption strip in this frame, which saves time
        self.pal = np.zeros((frames, 16, 3))
        self.led = np.zeros((frames // 4 + 1, 84, 3))
        self.ev = [[] for _ in range(frames)]
        self.pat = [[] for _ in range(frames)]
        self.par = np.zeros((frames, 16), np.uint8)
        self.parts = []
        self.scenes = []
        self.samples = []

    # --- content ---
    def picture(self, idx):
        assert idx.shape == (200, 320), idx.shape
        return self.reu.add(pack(idx).tobytes(), "pictures")

    def patch_data(self, idx):
        """A patch (rows x even columns of colour indices) -> (address, columns, rows)."""
        p = pack(idx)
        return self.reu.add(p.tobytes(), "patches"), p.shape[0], p.shape[1]

    def patch(self, frame, x, y, data):
        a, w, h = data
        assert x % 2 == 0 and 0 <= x // 2 and x // 2 + w <= 160 and y + h <= 200, (x, y, w, h)
        if 0 <= frame < self.n:
            self.pat[frame].append((x // 2, y, w, h, a))

    def scene(self, picture, particles=None, wind=None):
        """particles: list of up to 2 dicts of 256-entry arrays x y vx vy col (see part_scene.asm)."""
        blk = b""
        for p in particles or []:
            f = lambda v: np.round(np.asarray(v, float) * 256).astype(np.int64) & 0xFFFF
            xs, ys, vx, vy = f(p["x"]), f(p["y"]), f(p["vx"]), f(p["vy"])
            for v in (xs, ys, vx, vy):
                blk += (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()
            blk += np.asarray(p["col"], np.uint8).tobytes() + bytes(256)
        blk = blk.ljust(5120, b"\0")
        if wind is None:
            wind = np.zeros(256)
        w = np.round(np.asarray(wind) * 256).astype(np.int64) & 0xFFFF
        wb = (w & 255).astype(np.uint8).tobytes() + (w >> 8).astype(np.uint8).tobytes()
        rec = le3(picture) + le3(self.reu.add(blk, "particles")) + bytes([len(particles or [])]) + le3(self.reu.add(wb, "particles"))
        self.scenes.append(rec.ljust(64, b"\0"))
        return len(self.scenes) - 1

    def symbol(self, name, data, what="tables", align=1, cross=False):
        """Data that a part finds by name."""
        if not hasattr(self, "symbols"):
            self.symbols = {}
        self.symbols[name] = self.reu.add(data, what, align, share=False, cross=cross)

    def part(self, end, code, arg=0):
        self.parts.append((end, code, arg))

    def sample(self, pcm, rate, vol=63, pan=7, loop=None):
        """A 16-bit sample. loop = (start, end) in samples. Returns its number."""
        d = np.clip(np.round(np.asarray(pcm)), -32768, 32767).astype("<i2").tobytes()
        a = self.reu.add(d, "samples", 2, cross=True)
        be3 = lambda v: bytes((v >> 16 & 255, v >> 8 & 255, v & 255))
        div = samples.divider(rate)
        # The sampler tests "loop end reached?" before "length reached?", also when the loop bit is
        # off, and then does nothing: a loop end equal to the length lets a sample play on for ever.
        # 0 is never reached.
        lo, hi = loop or (0, 0)
        r = bytearray(32)
        r[0] = 0x11 | (2 if loop else 0)
        r[1], r[2] = vol, pan
        r[4:8] = bytes([1]) + be3(a)
        r[9:12] = be3(len(d))
        r[14:16] = bytes((div >> 8, div & 255))
        r[0x11:0x14] = be3(lo * 2)
        r[0x15:0x18] = be3(hi * 2)
        self.samples.append((bytes(r), rate, np.frombuffer(d, "<i2"), loop))
        return len(self.samples) - 1

    # --- building ---
    def asm(self, src, out, labels=None):
        cmd = ["64tass", "-q", "-C", "--cbm-prg" if src == "main.asm" else "--nostart", "-I", S(), "-o", out, S(src)]
        if labels:
            cmd += ["-l", labels]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)

    def build(self, first=0):
        os.makedirs(B(), exist_ok=True)
        reu = self.reu
        with open(B("reumap.inc"), "w") as f:
            f.write(f"REU_ENGINE = ${REU_ENGINE:06x}\nREU_SCENES = ${REU_SCENES:06x}\nREU_IDX = ${REU_IDX:06x}\nREU_SMP = ${REU_SMP:06x}\n")
            for k, v in getattr(self, "symbols", {}).items():
                f.write(f"{k} = ${v:06x}\n")
        assert len(self.scenes) <= 32
        reu.put(REU_SCENES, b"".join(self.scenes))
        code = {}
        with open(B("parts.inc"), "w") as f:
            for end, src, arg in self.parts:
                if src not in code:
                    self.asm(src, B(src.replace(".asm", ".bin")))
                    blob = open(B(src.replace(".asm", ".bin")), "rb").read().ljust(0x1F00, b"\0")
                    assert len(blob) == 0x1F00, (src, len(blob))
                    code[src] = reu.add(blob, "code", 256)
                f.write(f"        .word {end}\n        .byte {','.join(str(b) for b in le3(code[src]))}, {arg}, 0, 0\n")
            f.write("        .word 0, 0, 0, 0\n")
        assert len(self.samples) <= 128, len(self.samples)
        reu.put(REU_SMP, b"".join(r for r, *_ in self.samples))
        self.asm("engine.asm", B("engine.bin"), B("engine.lbl"))
        eng = bytearray(open(B("engine.bin"), "rb").read())
        assert len(eng) <= 0x1C00, len(eng)
        if first:  # development: start in the middle
            lab = dict("".join(l.split()).split("=", 1) for l in open(B("engine.lbl")) if "=" in l)
            v = lambda n: int(lab[n].replace("$", "0x"), 0) - 0x400
            k = next(i for i, p in enumerate(self.parts) if p[0] > first)
            eng[v("startfr")], eng[v("startfr") + 1], eng[v("startpt")] = first & 255, first >> 8, k
        reu.put(REU_ENGINE, eng)
        pal = np.clip(np.round(lift(self.pal)), 0, 255).astype(np.uint8)
        g = pal.reshape(-1, 48)[:, [1, 34, 37, 46, 4]].astype(int)     # boot.asm: never the greys of a C64 in order
        assert not (np.diff(g) > 0).all(1).any(), "a palette of the show looks like the C64's own"
        led = np.clip(np.round(self.led), 0, 255).astype(np.uint8)
        lastp = lastl = None
        idx = bytearray(self.n * 16)
        assert len(idx) <= 0x60000
        most = 0
        for i in range(self.n):
            ev = self.ev[i]
            most = max(most, len(ev))
            assert len(ev) <= 127, f"frame {i}: {len(ev)} sound events"
            m = reu.add(bytes([len(ev)]) + b"".join(bytes(e) for e in ev), "events", reach=256)
            flags = 0
            p = pal[i].tobytes()
            pa = reu.add(p, "palettes")
            if p != lastp or i == first:
                flags |= 1
                lastp = p
            la = 0
            if i % 4 == 0 or i == first:
                l = led[i // 4].tobytes()
                la = reu.add(l, "lights")
                if l != lastl or i == first:
                    flags |= 2
                    lastl = l
            if i == self.n - 1:
                flags |= 0x80
            pt = self.pat[i]
            assert len(pt) <= 18, (i, len(pt))
            pa2 = reu.add(b"".join(bytes(q[:4]) + le3(q[4]) + b"\0" for q in pt), "patch lists") if pt else 0
            idx[i * 16:i * 16 + 15] = le3(m) + le3(pa) + le3(la) + bytes([flags, len(pt)]) + le3(pa2) + bytes([self.lines[i]])
        reu.put(REU_IDX, idx)
        reu.put(REU_PAR, self.par.tobytes())
        reu.put(0, MAGIC)
        # the signature again as the file's last 16 bytes: shows that all of it has been loaded
        end = (reu.top + 0xFFF & ~0xFFF) - 16
        if end < reu.top:
            end += 0x1000
        assert end + 16 <= 0xFFFFF0, "no room for the end mark"
        reu.put(end, MAGIC)
        with open(B("reuend.inc"), "w") as f:
            f.write(f"REU_END = ${end:06x}\n")
        self.asm("main.asm", B(NAME + ".prg"))
        size = end + 16
        with open(B(NAME + ".reu"), "wb") as f:
            f.write(reu.mem[:size])
        write_cfg()
        print(f"{self.n} frames ({self.n/50.125:.0f} s), REU {size/1048576:.1f} MB, busiest frame {most} sound events")
        print("  " + ", ".join(f"{k} {v//1024} KB" for k, v in sorted(reu.use.items(), key=lambda x: -x[1])))


def write_cfg():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from u64 import DEMO
    cats = {}
    for (c, i), v in DEMO.items():
        cats.setdefault(c, []).append((i, v))
    with open(B(NAME + ".cfg"), "w", newline="\n") as f:
        f.write("# FORTY WINTERS: what the demo needs. Loaded by the C64 Ultimate when\n"
                "# forty-winters.prg is run from the same folder. Settings not listed here\n"
                "# stay as they are, and nothing is saved: a power cycle undoes them.\n")
        for c, items in cats.items():
            f.write(f"[{c}]\n" + "".join(f"{i}={v}\n" for i, v in items) + "\n")
