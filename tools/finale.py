"""Points of the tree of light and the fireworks for src/part_tree.asm."""
import numpy as np

# colour indices the finale's picture leaves to the lights
RED, GREEN, BLUE, GOLD, WHITE = 9, 10, 11, 12, 13


def tree(top=26, foot=150, rmax=66, seed=2, green=7):
    """1024 lights in 4 banks: garlands that wind up a cone, needles in between, a star."""
    rng = np.random.default_rng(seed)
    pts = []                                               # angle, radius (3 px units), row, colours
    rad = lambda f: rmax * (1 - f) ** .92 * (1 - .10 * np.abs(np.sin(f * np.pi * 6)))
    row = lambda f: foot - (foot - top) * f
    dim = 8
    for g, col in enumerate((RED, GOLD, BLUE, WHITE)):    # four garlands, seven and a half turns
        n = 120
        for i in range(n):
            f = (i + g / 4) / n
            a = f ** .8 * 5.5 * 256 + g * 64
            pts.append((a, rad(f), row(f), col | dim << 4))
    while len(pts) < 1024 - 34:                           # green needles
        f = 1 - np.sqrt(rng.random())
        r = rad(f) * rng.uniform(.80, 1.0)
        pts.append((rng.uniform(0, 256), r, row(f) + rng.uniform(-2, 3), (GREEN if rng.random() < .45 else green) | green << 4))
    for i in range(34):                                    # the star turns with the tree
        k = i / 34 * 10
        j = int(k); u = k - j
        p = lambda q: (9 if q % 2 == 0 else 3.6) * np.array([np.sin(q * np.pi / 5), -np.cos(q * np.pi / 5)])
        x, y = p(j) * (1 - u) + p(j + 1) * u
        pts.append((64 if x >= 0 else 192, abs(x), top - 7 + y, WHITE | GOLD << 4))
    pts = np.array(pts)
    # star and garlands first, then needles, mixed so that each bank fills the whole tree
    o = np.concatenate([np.arange(990, 1024), rng.permutation(480), 480 + rng.permutation(990 - 480)])
    pts = pts[o]
    a = np.round(pts[:, 0]).astype(int) & 255
    r = np.clip(np.round(pts[:, 1] / 3), 0, 31).astype(int)
    w = np.clip(np.round(pts[:, 2]), 2, 165).astype(int)
    c = pts[:, 3].astype(int)
    u8 = lambda v: np.asarray(v).astype(np.uint8).tobytes()
    return u8(a) + u8(0xE8 + (r >> 2)) + u8((r & 3) << 6) + u8(w) + u8(c)


class Fireworks:
    """Rockets and bursts as sparks per frame: at most 85 in each of two lists."""

    def __init__(self, frames, floor=150, seed=4):
        self.f = [[] for _ in range(frames)]
        self.rng = np.random.default_rng(seed)
        self.floor = floor

    def add(self, i, x, y, c, big=False):
        """x in pixels."""
        if 0 <= i < len(self.f) and 0 <= x < 320 and 1 <= y < self.floor:
            x = int(x)
            self.f[i].append((x // 2, int(y), (c | c << 4) if big else (c if x % 2 == 0 else c << 4)))

    def rocket(self, at, x, y, c, c2=WHITE, n=46, size=1.0, kind="ball", rise=34):
        """Bursts at frame `at`; the rocket starts `rise` frames before."""
        rng = self.rng
        x0 = x + rng.uniform(-18, 18)
        for i in range(rise):
            u = i / rise
            e = 1 - (1 - u) ** 2
            px, py = x0 + (x - x0) * e, self.floor + (y - self.floor) * e
            for k in range(3):
                self.add(at - rise + i, px + rng.integers(-1, 2) * (k > 0), py + k * 2, WHITE if k == 0 else 12)
        if kind == "ring":
            an = np.arange(n) / n * 2 * np.pi; sp = np.full(n, 1.55)
        elif kind == "heart":
            u = np.arange(n) / n * 2 * np.pi
            hx = 16 * np.sin(u) ** 3; hy = -(13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u))
            an = np.arctan2(hy, hx); sp = np.hypot(hx, hy) / 11
        elif kind == "star":
            u = np.arange(n) / n * 10
            k = np.where(np.floor(u) % 2 == 0, 1 - (u % 1) * .58, .42 + (u % 1) * .58)
            an = u / 10 * 2 * np.pi - np.pi / 2; sp = 1.75 * k
        else:
            an = rng.uniform(0, 2 * np.pi, n); sp = 1.7 * np.sqrt(rng.uniform(.05, 1, n))
        vx, vy = np.cos(an) * sp * size * 1.07, np.sin(an) * sp * size
        life = rng.integers(48, 74, n)
        px, py = np.full(n, float(x)), np.full(n, float(y))
        for i in range(74):
            drag = .955
            vx, vy = vx * drag, vy * drag + .018
            px, py = px + vx, py + vy
            for j in range(n):
                if i < life[j]:
                    if i > life[j] - 18 and rng.random() < .5:
                        continue
                    self.add(at + i, px[j], py[j], c2 if i < 7 else c, big=i < 44)
                    if i < 26 and j % 2 == 0:              # two rows high while they are bright
                        self.add(at + i, px[j], py[j] + 1, c2 if i < 7 else c, big=True)

    def pack(self, s):
        """-> REU address for every frame."""
        out, worst = [], 0
        for l in self.f:
            worst = max(worst, len(l))
            l = l[:170]
            out.append([s.reu.add(bytes([len(q)]) + b"".join(bytes(v) for v in q), "fireworks", reach=256) for q in (l[::2], l[1::2])])
        return out, worst


def params(s, start, end, fw, axis, spin=.9, shape=(26, 150, 66), green=7):
    s.symbol("TREE_PTS", tree(*shape, green=green), "tree")
    ad, worst = fw.pack(s)
    for i in range(end - start):
        f = start + i
        s.par[f, 0] = int(i * spin) & 255
        s.par[f, 1] = axis
        s.par[f, 2] = 4 if i > 40 else 0
        for at, a in zip((3, 7), ad[i]):
            s.par[f, at:at + 3] = a & 255, a >> 8 & 255, a >> 16
        g = np.clip((i - 40) / 200, 0, 1)
        s.par[f, 6] = int(168 * (1 - g))
    return worst
