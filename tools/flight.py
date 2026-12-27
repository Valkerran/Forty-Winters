"""The land for the flight: heights and colours for every depth step, camera path and lists."""
import os
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

NSL = 40
F, FY = 123.0, 115.0                       # screen columns and rows for one unit at depth one
HOR = 33                                   # row of the horizon
L = 256.0                                  # the land repeats after this distance
RES = 4                                    # cells of the world map in one unit
XW = 160.0                                 # half width of the world map
D = 15.0 * (210 / 15.0) ** (np.arange(NSL) / (NSL - 1))
R = 13.0                                   # the camera stays within +-R


def noise2(shape, cells, rng):
    """Smooth noise, periodic along the first axis."""
    nz, nx = cells
    g = rng.normal(size=(nz, nx + 3))
    z = np.arange(shape[0]) * nz / shape[0]
    x = np.arange(shape[1]) * nx / shape[1]
    return map_coordinates(np.vstack([g, g[:4]])[:, :], np.meshgrid(z, x, indexing="ij"), order=3, mode="nearest")


def world(seed=3):
    """(height, colour) maps, first axis along the flight."""
    rng = np.random.default_rng(seed)
    nz, nx = int(L * RES), int(2 * XW * RES)
    z = np.arange(nz) / RES
    x = np.arange(nx) / RES - XW
    X = np.broadcast_to(x, (nz, nx)); Z = np.broadcast_to(z[:, None], (nz, nx))
    # the valley winds about, periodically
    mid = 9 * np.sin(Z * 2 * np.pi / L) + 5 * np.sin(Z * 4 * np.pi / L + 1)
    a = np.abs(X - mid)
    ridge = np.clip((a - 17) / 60, 0, 1) ** 1.25
    n1, n2, n3 = noise2((nz, nx), (8, 12), rng), noise2((nz, nx), (24, 34), rng), noise2((nz, nx), (90, 120), rng)
    h = ridge * (34 + 13 * n1 + 7 * n2) + 1.0 * n2 * np.clip(a / 20, .15, 1) + ridge * 1.6 * n3
    h = np.maximum(h, 0.0)
    water = (a < 3.2 + 1.2 * np.sin(Z * 2 * np.pi * 5 / L)) & (np.abs(Z - 128) > 34)
    h = np.where(water, -0.5, h)
    base = np.empty((nz, nx, 3))
    gz, gx = np.gradient(h, 1 / RES)
    moon = np.array([-.55, .62, -.45]); moon /= np.linalg.norm(moon)
    nrm = np.stack([-gx, np.ones_like(h), -gz], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    lit = np.clip(nrm @ moon, 0, 1)
    snow = np.array([.17, .27, .62]) * (.10 + 1.25 * lit[..., None] ** 1.6)
    base[:] = snow
    base[water] = np.array([.012, .02, .075])
    steep = np.clip((np.hypot(gx, gz) - 1.0) * 1.2, 0, 1)[..., None]
    base = base * (1 - steep * .75) + np.array([.05, .06, .11]) * steep * .75

    glow = np.zeros((nz, nx, 3))
    def light(zc, xc, r, c):
        i0, j0 = int(zc * RES), int((xc + XW) * RES)
        k = int(r * RES * 2.2)
        for i in range(i0 - k, i0 + k + 1):
            for_j = np.arange(max(0, j0 - k), min(nx, j0 + k + 1))
            d2 = ((i - i0) ** 2 + (for_j - j0) ** 2) / (r * RES) ** 2
            glow[i % nz, for_j] += np.exp(-d2 * 1.6)[:, None] * np.array(c)

    def tree(zc, xc, H, lamps=False):
        i0, j0 = int(zc * RES), int((xc + XW) * RES)
        r = H * .27 * RES
        k = int(np.ceil(r))
        g = h[i0 % nz, min(max(j0, 0), nx - 1)]
        for i in range(i0 - k, i0 + k + 1):
            for j in range(max(0, j0 - k), min(nx, j0 + k + 1)):
                d = np.hypot(i - i0, j - j0) / r
                if d <= 1:
                    top = g + H * (1 - d)
                    if top > h[i % nz, j]:
                        h[i % nz, j] = top
                        s = .5 + .5 * (j0 - j) / r
                        c = np.array([.008, .055, .055]) * (.5 + 1.5 * s)
                        if rng.random() < .30: c = np.array([.20, .30, .62]) * (.4 + .7 * s)
                        if lamps and rng.random() < .55: c = [(1.6, .25, .15), (1.5, 1.0, .25), (.25, 1.3, .45), (.35, .6, 1.8)][rng.integers(4)]
                        base[i % nz, j] = c

    def house(zc, xc, w, d, H, roof, tower=0):
        g = h[int(zc * RES) % nz, int((xc + XW) * RES)]
        light(zc - d / 2 - 1.0, xc, w * .75, (.75, .30, .05))
        for iz in range(int(d * RES)):
            for ix in range(int(w * RES)):
                i = (int((zc - d / 2) * RES) + iz) % nz; j = int((xc - w / 2 + XW) * RES) + ix
                f = 1 - abs(2 * (ix + .5) / (w * RES) - 1)
                if iz == 0:                                 # the wall that faces us
                    hh = H
                    c = (1.7, 1.0, .32) if (ix // 3) % 2 == 1 else (.20, .09, .07)
                else:
                    hh = H + f * roof
                    c = np.array([.26, .38, .80]) * (.45 + .6 * (ix < w * RES / 2))
                h[i, j] = g + hh; base[i, j] = c
        if tower:
            tw = 2.2
            for iz in range(int(tw * RES)):
                for ix in range(int(tw * RES)):
                    i = (int((zc - d / 2 - .3) * RES) + iz) % nz; j = int((xc - tw / 2 + XW) * RES) + ix
                    f = 1 - max(abs(2 * (ix + .5) / (tw * RES) - 1), abs(2 * (iz + .5) / (tw * RES) - 1))
                    h[i, j] = g + tower + f * 6
                    base[i, j] = (.42, .55, .95) if iz else ((1.7, 1.05, .35) if 3 <= ix <= 5 else (.22, .20, .26))
    # forests on the slopes
    for _ in range(1500):
        zc, xc = rng.uniform(0, L), rng.uniform(-95, 95)
        m = 9 * np.sin(zc * 2 * np.pi / L) + 5 * np.sin(zc * 4 * np.pi / L + 1)
        a_ = abs(xc - m)
        if a_ < 8 or (100 < zc < 156 and a_ < 24) or rng.random() < (a_ - 25) / 60:
            continue
        tree(zc, xc, rng.uniform(2.6, 4.6))
    # the village in the middle of the valley, one farm elsewhere
    m = 9 * np.sin(np.pi) + 5 * np.sin(2 * np.pi + 1)
    house(140, m + 1.5, 5, 8, 4.5, 3, 11)
    for dz, dx, w in ((108, -9, 4.5), (112, 8, 5), (118, -13, 5), (121, 13, 4.5), (126, -8, 5), (131, 11, 5), (137, -14, 5), (145, 15, 5), (149, -10, 4.5), (153, 9, 5), (115, -19, 4.5), (129, 19, 4.5)):
        house(dz, m + dx, w, 4, 3, 2.2)
    tree(127, m + 1.0, 9, True); light(125, m + 1, 4, (.6, .25, .06))
    house(30, 12, 5, 4, 3, 2.2); house(214, -14, 5, 4, 3, 2.2); house(66, 16, 4.5, 4, 3, 2.2)
    for zc in range(100, 160, 6):
        light(zc, m + (3.5 if zc % 12 else -3.5), 1.1, (1.0, .42, .08))
    base = base + glow * (.35 + base)
    return h, np.clip(base, 0, 2)


HAZE = np.array([.022, .042, .16])


def slices(h, c):
    """For each depth: (P rows, colour rows in linear RGB, columns per unit, rows per unit)."""
    out = []
    nz, nx = h.shape
    for d in D:
        step = d / F                                       # units per column
        pitch = max(.42, d * .030)
        rows = int(np.ceil(L / pitch)); pitch = L / rows
        half = R + 82 * step
        cols = int(np.ceil(2 * half / step / 2)) * 2
        x = (np.arange(cols) - cols / 2 + .5) * step
        z = np.arange(rows) * pitch
        # keep thin things when the steps get wider than the world's cells: highest of a few
        blur = max(0, step * RES / 2 - .4)
        hs = h if blur <= 0 else np.maximum(gaussian_filter(h, (blur * .5, blur), mode=("wrap", "nearest")), h - .15 * d * .05)
        cs = c if blur <= 0 else np.stack([gaussian_filter(c[..., k], (blur * .6, blur), mode=("wrap", "nearest")) for k in range(3)], -1)
        co = np.meshgrid(z * RES, np.clip((x + XW) * RES, 0, nx - 1), indexing="ij")
        near = lambda a: a[np.round(co[0]).astype(int) % nz, np.round(co[1]).astype(int)]
        P = near(hs) * FY / d
        x2 = x.reshape(-1, 2).mean(1)
        co = np.meshgrid(z * RES, np.clip((x2 + XW) * RES, 0, nx - 1), indexing="ij")
        C = cs[np.round(co[0]).astype(int) % nz, np.round(co[1]).astype(int)]
        f = np.clip((d - 40) / 200, 0, 1) ** .8 * .92
        C = C * (1 - f) + HAZE * f
        out.append((P, C, step, pitch))
    return out


def path(n, speed=.25):
    """Camera: x, z, height for every frame."""
    t = np.arange(n)
    z = t * speed
    mid = 9 * np.sin((z + 30) * 2 * np.pi / L) + 5 * np.sin((z + 30) * 4 * np.pi / L + 1)
    x = np.clip(gaussian_filter(mid * .85, 60, mode="nearest") + 2.0 * np.sin(t * .011), -R, R)
    y = 12.5 + 2.6 * np.sin(t * .0075 + .5) + 1.0 * np.sin(t * .019)
    return x, z, y


def lists(sl, addr, n, cam):
    """Per frame: NSL entries of P address, C address, K, and which of the two are new."""
    x, z, y = cam
    out = np.zeros((n, NSL, 8), np.uint8)
    for i, ((P, C, step, pitch), (pa, ca)) in enumerate(zip(sl, addr)):
        rows, cols = P.shape
        r = np.round(((z + D[i]) % L) / pitch).astype(int) % rows
        off = np.round(x / step / 2).astype(int) * 2 + (cols - 160) // 2
        off = np.clip(off, 0, cols - 160)
        a = pa + r * cols + off
        b = ca + r * (cols // 2) + off // 2
        k = np.clip(np.round(HOR + y * FY / D[i]), 0, 255).astype(int)
        for q in range(3):
            out[:, i, q] = a >> 8 * q & 255
            out[:, i, 3 + q] = b >> 8 * q & 255
        out[:, i, 6] = k
        out[1:, i, 7] = (a[1:] != a[:-1]) | (b[1:] != b[:-1]) << 1
        out[0, i, 7] = 3
    return out


# --- colours -------------------------------------------------------------------------------
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "art"))
from quant import tone, lab, kmeans                       # noqa: E402


def srgb_lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def pairs(pal, first, spread=.55):
    """All two-colour cells: (bytes, their look in lab, a penalty for harsh patterns)."""
    n = len(pal)
    lin, lb = srgb_lin(pal), lab(pal)
    b, look, pen = [], [], []
    for i in range(n):
        for j in range(i, n):
            m = (lin[i] + lin[j]) / 2
            s = np.where(m <= .0031308, m * 12.92, 1.055 * m ** (1 / 2.4) - .055) * 255
            b.append((i + first) | (j + first) << 4)
            look.append(lab(s)); pen.append(((lb[i] - lb[j]) ** 2).sum() * spread ** 2 * .35)
    return np.array(b, np.uint8), np.array(look), np.array(pen)


def topairs(rgb, table, noise=0.0, seed=0):
    b, look, pen = table
    f = lab(rgb).reshape(-1, 3)
    if noise:
        f = f + np.random.default_rng(seed).normal(0, noise, (len(f), 1)) * np.array([1, 0, 0])
    out = np.empty(len(f), np.uint8)
    for i in range(0, len(f), 65536):
        d = ((f[i:i + 65536, None] - look[None]) ** 2).sum(-1) + pen
        out[i:i + 65536] = b[d.argmin(1)]
    return out.reshape(rgb.shape[:-1])


def skycolours():
    """248 entries: slides down by 0-47 rows with the northern lights."""
    y = np.arange(248)
    stops = [(0, (.002, .003, .014)), (14, (.004, .007, .035)), (26, (.012, .012, .070)), (36, (.010, .060, .085)), (46, (.012, .140, .110)), (55, (.045, .640, .240)), (60, (.040, .520, .220)), (68, (.008, .130, .110)), (80, HAZE), (248, HAZE)]
    k = np.array([p for p, _ in stops]); c = np.array([c for _, c in stops])
    return np.stack([np.interp(y, k, c[:, i]) for i in range(3)], -1)


def sleigh_cells():
    a = np.load(os.path.join(ROOT, "build", "render", "sleigh.npy")).astype(np.float32)   # 8, 448, 512, rgba
    f, h, w, _ = a.shape
    a = np.minimum(a, 3).reshape(f, 56, 8, 64, 8, 4).mean((2, 4))
    al = a[..., 3]
    return a[..., :3] / np.maximum(al, .2)[..., None] * 1.25, al > .42


def moon_cells():
    y, x = np.mgrid[0:24, 0:22]
    r = np.hypot((x - 10.5) * .9365, y - 11.5)
    cr = np.zeros((24, 22))
    for cx, cy, s, d in ((7, 8, 3.2, .3), (13, 13, 2.6, .25), (12, 6, 1.7, .2), (8, 15, 2, .2)):
        cr += d * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / s ** 2)
    c = np.array([1.0, .95, .78]) * (1 - cr)[..., None]
    return c, r < 9.8


def snowpaths(period=128, n=55):
    """Flakes in space, falling and coming closer; one is always somewhere on its way."""
    q = np.random.default_rng(8)
    x0, y0, ph = q.uniform(-34, 34, n), q.uniform(-10, 26, n), q.uniform(0, period, n)
    out = np.full((period, 128), 255, np.uint8)
    for t in range(period):
        a = ((t + ph) % period) / period                    # 0 = far, 1 = at the camera
        zz = 40 * (1 - a) + 1.2
        c = np.round(80 + x0 * F * .5 / zz).astype(int)
        r = np.round(36 + (26 * a - y0) * FY * .35 / zz).astype(int)
        ok = (c >= 0) & (c < 160) & (r >= 0) & (r < 84) & (a > .12)
        out[t, :n] = np.where(ok, c, 255)
        out[t, 64:64 + n] = np.where(ok, r | np.where(zz < 11, 128, 0), 0)
    return out.tobytes()


PALETTE = [(9, 11, 34), (22, 29, 78), (44, 62, 130), (84, 112, 186), (150, 182, 234), (252, 246, 224), (255, 200, 84), (214, 110, 30),
           (92, 12, 22), (200, 30, 36), (14, 88, 84), (62, 216, 136), (98, 62, 40)]


def install(s, start, end, cam_speed=.25, cachefile=None):
    """Adds the flight's data for show frames start..end and fills the parameters.
    Returns the 13 colours (index 1-13)."""
    n = end - start
    h, c = world()
    sl = slices(h, c)
    sky, (sc, sm), (mc, mm) = skycolours(), sleigh_cells(), moon_cells()
    pal = np.array(PALETTE, float)
    tab = pairs(pal, 1)
    addr = []
    for i, (P, C, step, pitch) in enumerate(sl):
        a = s.reu.add(np.clip(np.round(P), 0, 255).astype(np.uint8).tobytes(), "land", 1, share=False)
        b = s.reu.add(topairs(tone(C), tab, .012, i).tobytes(), "land", 1, share=False)
        addr.append((a, b))
    cam = path(n, cam_speed)
    ls = lists(sl, addr, n, cam)
    la = [s.reu.add(q.tobytes(), "flight path", 1, share=False) for q in ls]
    s.symbol("FLY_SKY", topairs(tone(sky), tab).tobytes(), "land")
    cells = np.where(sm, topairs(tone(sc), tab), 0xEE).astype(np.uint8)
    s.symbol("FLY_SLEIGH", b"".join(cells[f][:55].T.tobytes().ljust(4096, b"\0") for f in range(8)), "land", 4096)
    s.symbol("FLY_MOON", np.where(mm, topairs(tone(mc), tab), 0xEE).astype(np.uint8).T.tobytes(), "land")
    hi, mid = 6, 4
    r = np.random.default_rng(5)
    st = [(int(r.integers(0, 160)), int(r.integers(0, 40)), hi if r.random() < .4 else (hi << 4 if r.random() < .5 else mid)) for _ in range(56)]
    skyb = topairs(tone(sky), tab)
    with open(os.path.join(ROOT, "build", "stars.inc"), "w") as f:
        f.write(f"NSTAR = {len(st)}\n")
        f.write("starc   .byte " + ",".join(str(q[0]) for q in st) + "\nstarr   .byte " + ",".join(str(q[1]) for q in st) + "\n")
        # the other pixel of a star's cell is plain night
        nb = int(skyb[4]) & 15
        f.write("starb   .byte " + ",".join(str(q[2] | nb << 4 if q[2] < 16 else q[2] | nb) for q in st) + "\n")
    s.symbol("FLY_SNOW", snowpaths(), "land", 256 * 64)
    x, z, y = cam
    for i in range(n):
        f = start + i
        a = la[i]
        turn = (x[min(i + 25, n - 1)] - x[max(i - 5, 0)])
        s.par[f, :3] = a & 255, a >> 8 & 255, a >> 16
        intro = np.clip((i - 60) / 170, 0, 1); intro = intro * intro * (3 - 2 * intro)
        sx = 44 + 10 * np.sin(i * .013) + 7 * np.clip(turn, -2, 2) - (1 - intro) * 0
        sy = 26 + 3.5 * np.sin(i * .021) + 1.2 * np.sin(i * .09)
        out = np.clip((i - (n - 170)) / 170, 0, 1) ** 2
        s.par[f, 3] = int(np.clip(round(sx + out * 34), 0, 96)); s.par[f, 4] = int(np.clip(round(sy - out * 20), 0, 28))
        s.par[f, 5] = (i // 3) % 8 if i > 55 else 255
        s.par[f, 6] = int(i * .55) & 255; s.par[f, 7] = int(-i * .83) & 255
        s.par[f, 8] = 122 - int(i * 30 / n); s.par[f, 9] = 3
    return pal
