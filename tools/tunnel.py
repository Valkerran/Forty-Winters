"""Texture, fog and shape maps for the tunnel (src/part_tunnel.asm)."""
import numpy as np
from PIL import Image, ImageDraw

RAMPS = [(1, 5), (6, 9), (10, 13)]     # blue, gold, red: first and last colour, dark to light

ICONS = {
    "flake": ["...#...#...", "....#.#....", "#....#....#", ".#...#...#.", "..#..#..#..", "...#.#.#...", "###########", "...#.#.#...", "..#..#..#..", ".#...#...#.", "#....#....#", "....#.#....", "...#...#..."],
    "star": [".....#.....", ".....#.....", "....###....", "....###....", "###########", ".#########.", "..#######..", "...#####...", "...#####...", "..###.###..", "..##...##..", ".##.....##.", "..........."],
    "heart": ["...........", ".###...###.", "#####.#####", "###########", "###########", "###########", ".#########.", "..#######..", "...#####...", "....###....", ".....#.....", "...........", "..........."],
    "gift": ["..##...##..", ".#..#.#..#.", "..##.#.##..", "###########", "#...###...#", "###########", ".#..###..#.", ".#..###..#.", ".#..###..#.", ".#..###..#.", ".#..###..#.", ".#########.", "..........."],
    "note": ["....#######", "....#######", "....#.....#", "....#.....#", "....#.....#", "....#.....#", "....#.....#", "....#.....#", "..###...###", ".####..####", ".####..####", "..##....##.", "..........."],
    "stick": [".....#.....", "....###....", "....###....", ".....#.....", ".....#.....", ".....#.....", ".....#.....", "..#######..", ".##.#######", ".##.#######", ".##########", ".##########", "..........."],
    "tree": [".....#.....", "....###....", "...#####...", "....###....", "...#####...", "..#######..", "...#####...", "..#######..", ".#########.", "###########", ".....#.....", "....###....", "..........."],
    "tape": ["...........", "###########", "#.........#", "#.#######.#", "#.#..#..#.#", "#.##.#.##.#", "#.#######.#", "#.........#", "#..#####..#", "#.#.....#.#", "###########", "...........", "..........."],
}


def level(ramp, x):
    """A brightness 0..1 of a ramp as a pair of colours; 0 is black."""
    a, b = RAMPS[ramp]
    v = np.clip(x, 0, 1) * (b - a + 1)
    lo = int(np.floor(v + 0.25)); hi = int(np.floor(v + 0.75))
    c = lambda k: 0 if k == 0 else min(a + k - 1, b)
    return c(lo) | c(hi) << 4


def split(byte):
    """The inverse for the fog: (ramp, brightness) of one colour."""
    if byte == 0:
        return 0, 0.0
    for r, (a, b) in enumerate(RAMPS):
        if a <= byte <= b:
            return r, (byte - a + 1) / (b - a + 1)
    return None


def texture(seed=0):
    names = list(ICONS)
    val = np.zeros((32, 256)); ramp = np.zeros((32, 256), int)
    for k in range(16):
        i, j = k % 8, k // 8
        ic = ICONS[names[(i * 3 + j * 5) % len(names)]]
        g = np.array([[ch == "#" for ch in row] for row in ic], float)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((22, 13), 0)
        m = np.asarray(im) > 127
        y, x = j * 16 + 1, i * 32 + 5
        r = 1 + (i + j) % 2
        val[y:y + 13, x:x + 22][m] = 1.0
        ramp[y:y + 13, x:x + 22][m] = r
    # frames between the icons
    fr = np.zeros((32, 256))
    fr[::16] = .95; fr[15::16] = .5; fr[:, ::32] = .95; fr[:, 31::32] = .6; fr[:, 1::32] = np.maximum(fr[:, 1::32], .6)
    val = np.where(ramp > 0, val, np.maximum(fr, 0.22))
    t = np.zeros((32, 256), np.uint8)
    for y in range(32):
        for x in range(256):
            t[y, x] = level(ramp[y, x], val[y, x])
    return t


def fogtables(levels=(1.0, .66, .33, 0.0)):
    out = np.zeros((4, 256), np.uint8)
    for l, f in enumerate(levels):
        for b in range(256):
            a, c = split(b & 15), split(b >> 4)
            if a is None or c is None:
                out[l, b] = b if f else 0
                continue
            r = a[0] if a[1] >= c[1] else c[0]
            out[l, b] = b if f == 1 else level(r, (a[1] + c[1]) / 2 * f)
    return out


def shape(kind, th):
    """Radius of the tunnel at angle th (a quarter, 0 = sideways)."""
    if kind == "round":
        return np.ones_like(th)
    if kind == "flower":
        return 1 + .22 * np.cos(8 * th)
    if kind == "star":
        k = np.abs(((th / (np.pi / 4)) % 2) - 1)
        return .72 + .55 * k ** 1.6
    if kind == "square":
        return np.minimum(1 / np.maximum(np.abs(np.cos(th)), 1e-3), 1 / np.maximum(np.abs(np.sin(th)), 1e-3)) * .88
    if kind == "wide":
        return np.minimum(1.9 / np.maximum(np.abs(np.cos(th)), 1e-3), .62 / np.maximum(np.abs(np.sin(th)), 1e-3))


def onemap(rad_fn, k=2300.0):
    c, r = np.meshgrid(np.arange(80), np.arange(42), indexing="ij")
    x, y = (79.5 - c) * .9365, (41.5 - r)
    th = np.arctan2(y, x)
    d = np.hypot(x, y) / rad_fn(th)
    u = np.round(th * 128 / np.pi)
    v = np.clip(k / np.maximum(d, .1) - 18, 0, 255)
    # page order: 80 columns of angles, then depths for the right hand columns, which run backwards
    m = np.zeros((160, 42), np.uint8)
    m[:80] = u.astype(np.uint8)
    m[159 - np.arange(80)] = v.astype(np.uint8)
    return m.tobytes().ljust(8192, b"\0")


def maps(kinds=("round", "flower", "star", "square", "wide"), steps=24):
    """A ring of shapes, each blending into the next. Returns (data, frames per shape)."""
    out = []
    for a, b in zip(kinds, kinds[1:] + kinds[:1]):
        for i in range(steps):
            t = i / steps
            t = t * t * (3 - 2 * t)
            out.append(onemap(lambda th: shape(a, th) * (1 - t) + shape(b, th) * t))
    return b"".join(out), steps


def install(s):
    ft = np.zeros(256, np.uint8)
    for v in range(256):
        ft[v] = 0 if v < 62 else 1 if v < 110 else 2 if v < 170 else 3
    s.symbol("TUN_TEX", texture().tobytes(), "tunnel", 256)
    s.symbol("TUN_FOG", fogtables().tobytes(), "tunnel", 256)
    s.symbol("TUN_FTAB", ft.tobytes(), "tunnel", 256)
    m, n = maps()
    s.symbol("TUN_MAP", m, "tunnel", 8192, cross=True)      # each map fits between the boundaries
    return len(m) // 8192, n
