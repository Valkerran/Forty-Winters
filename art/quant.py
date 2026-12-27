"""Turns light-pass renders into one index picture plus colours per light, so the C64 can
relight a still by redefining its palette."""
import os
import numpy as np
from numba import njit
from PIL import Image

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "render")
W, H = 320, 168


def load(name, size=(W, H)):
    """Linear light, area-averaged down to the C64 picture."""
    a = np.load(os.path.join(R, name + ".npy")).astype(np.float32)
    a = np.clip(a, 0, 6)
    out = np.empty((size[1], size[0], 3), np.float32)
    for c in range(3):
        out[:, :, c] = np.asarray(Image.fromarray(a[:, :, c], "F").resize(size, Image.LANCZOS if a.shape[1] > size[0] * 2 else Image.BOX))
    return np.maximum(out, 0)


def tone(lin):
    """Linear light to 0-255 with a soft shoulder that keeps saturated lamps coloured."""
    x = np.maximum(np.asarray(lin, float), 0)
    m = x.max(-1, keepdims=True)
    k = np.where(m > 0.6, (0.6 + 0.4 * (1 - np.exp(-(m - 0.6) / 0.4))) / np.maximum(m, 1e-6), 1.0)
    y = x * k
    over = np.clip((m - 1.0) / 5.0, 0, 0.55)               # very bright: towards white
    y = y + (y.max(-1, keepdims=True) - y) * over
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - 0.055) * 255


M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.0827717662, -0.8086757660]])


CHROMA = 1.5


def lab(rgb255, chroma=None):
    s = np.asarray(rgb255, float) / 255
    l = np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
    v = np.cbrt(np.maximum(l @ M1.T, 0)) @ M2.T
    return v * np.array([1.0, chroma or CHROMA, chroma or CHROMA])      # hue counts more than it does by itself


def mix(passes, w):
    """Weighted sum of light passes. w: {pass: weight or (r, g, b) weights}."""
    t = 0
    for k, v in w.items():
        t = t + passes[k] * np.asarray(v, np.float32)
    return t


@njit(cache=True)
def _dither(f, pal, w, first, strength, noise, clamp):
    h, wd, d = f.shape
    e = np.zeros((h + 1, wd + 4, d))
    out = np.zeros((h, wd), np.uint8)
    n = pal.shape[0]
    for y in range(h):
        rng = range(wd) if y % 2 == 0 else range(wd - 1, -1, -1)
        s = 1 if y % 2 == 0 else -1
        for x in rng:
            best, bi = 1e18, 0
            for i in range(n):
                t = 0.0
                for k in range(d):
                    q = f[y, x, k] + e[y, x + 2, k] * strength + noise[y, x] * w[k] - pal[i, k]
                    t += q * q
                    if t >= best:
                        break
                if t < best:
                    best, bi = t, i
            out[y, x] = bi + first
            for k in range(d):
                q = f[y, x, k] + e[y, x + 2, k] * strength - pal[bi, k]
                if q > clamp: q = clamp
                if q < -clamp: q = -clamp
                e[y, x + 2 + s, k] += q * 7 / 16
                e[y + 1, x + 2 - s, k] += q * 3 / 16
                e[y + 1, x + 2, k] += q * 5 / 16
                e[y + 1, x + 2 + s, k] += q * 1 / 16
    return out


@njit(cache=True)
def _assign(f, c):
    n, d = f.shape
    lab_, tot = np.zeros(n, np.int64), 0.0
    for i in range(n):
        b, bi = 1e18, 0
        for j in range(c.shape[0]):
            t = 0.0
            for k in range(d):
                q = f[i, k] - c[j, k]
                t += q * q
            if t < b:
                b, bi = t, j
        lab_[i] = bi
        tot += b
    return lab_, tot


def kmeans(f, k, weight=None, tries=4, seed=0):
    rng = np.random.default_rng(seed)
    n = len(f)
    w = np.ones(n) if weight is None else weight.astype(float)
    best = (1e18, None)
    for _ in range(tries):
        c = [f[rng.integers(n)]]
        dist = ((f - c[0]) ** 2).sum(1)
        for _ in range(k - 1):
            c.append(f[rng.choice(n, p=dist * w / (dist * w).sum())])
            dist = np.minimum(dist, ((f - c[-1]) ** 2).sum(1))
        c = np.array(c)
        for _ in range(30):
            l, _t = _assign(f, c)
            for j in range(k):
                m = l == j
                if m.any():
                    c[j] = (f[m] * w[m, None]).sum(0) / w[m].sum()
        l, _t = _assign(f, c)
        t = (((f - c[l]) ** 2).sum(1) * w).sum()
        if t < best[0]:
            best = (t, c.copy(), l)
    return best[1], best[2]


class Still:
    """passes: {name: linear picture}. looks: [(weights, importance)], the light moods that the
    colours must serve together. After that, pal(weights) gives the colours for any mood."""

    def __init__(self, passes, looks, colours=12, first=1, strength=0.85, detail=1.5, noise=0.0, seed=0, focus=None, lamps=None, clamp=0.10, chroma=1.5):
        self.first, self.k = first, colours
        self.p = passes
        fs, ws = [], []
        for w, imp in looks:
            fs.append(lab(tone(mix(passes, w)), chroma) * imp)
            ws += [imp, 0, 0]
        f = np.concatenate(fs, -1)
        h, wd, d = f.shape
        # detail counts more than flat areas; k-means on a weighted sample
        g = np.abs(np.diff(f, axis=1, prepend=f[:, :1])).sum(-1) + np.abs(np.diff(f, axis=0, prepend=f[:1])).sum(-1)
        wt = 1 + detail * np.clip(g / (g.mean() + 1e-6), 0, 4)
        if focus is not None:
            wt = wt * focus
        if lamps is not None:                              # these pixels get their own colours below
            wt = np.where(lamps >= 0, 0.0, wt)
        flat = f.reshape(-1, d)
        c, l = kmeans(flat[::2], colours, wt.reshape(-1)[::2], seed=seed)
        # order by brightness in the first look, so particles and fades are predictable
        o = np.argsort(c[:, 0])
        c = c[o]
        self.c = c
        nz = np.random.default_rng(1).normal(0, noise, (h, wd)) if noise else np.zeros((h, wd))
        self.idx = _dither(f, c, np.array(ws, float), first, strength, nz, clamp)
        l, _ = _assign(flat, c)
        if lamps is not None:
            self.idx = np.where(lamps >= 0, lamps, self.idx).astype(np.uint8)
            l = np.where(lamps.reshape(-1) >= 0, -1, l)
        self.lin = {k: np.array([v.reshape(-1, 3)[l == j].mean(0) if (l == j).any() else np.zeros(3) for j in range(colours)]) for k, v in passes.items()}

    def pal(self, w):
        """Colours first .. first+k-1 as 0-255 for the light weights w."""
        return tone(mix(self.lin, w))

    def show(self, w, extra=None):
        p = np.zeros((16, 3))
        p[self.first:self.first + self.k] = self.pal(w)
        return np.clip(p[self.idx], 0, 255).astype(np.uint8)


def lampmask(p, hues, thresh=0.12, sat=0.35):
    """Pixels that belong to coloured lamps in the linear pass p, by hue.
    hues: list of (index, (r, g, b)). Returns indices, -1 elsewhere."""
    m = p.max(-1)
    n = p / np.maximum(m[..., None], 1e-6)
    s = 1 - n.min(-1)
    h = np.array([np.array(c) / np.max(c) for _, c in hues])
    k = ((n[:, :, None] - h) ** 2).sum(-1).argmin(-1)
    # only the middles of the lamps: brighter than what is around them
    pad = np.pad(m, 2, mode="edge")
    loc = np.mean([pad[2 + dy:pad.shape[0] - 2 + dy, 2 + dx:pad.shape[1] - 2 + dx] for dy in range(-2, 3) for dx in range(-2, 3)], 0)
    on = (m > thresh) & (s > sat) & (m > loc * 1.25)
    return np.where(on, np.array([i for i, _ in hues])[k], -1).astype(np.int16)


def sheet(images, path, cols=3, scale=2):
    """Contact sheet at the PAL pixel shape."""
    h, w = images[0].shape[:2]
    W2, H2 = int(w * scale * 0.9365), h * scale
    rows = (len(images) + cols - 1) // cols
    s = Image.new("RGB", (W2 * cols, H2 * rows))
    for i, im in enumerate(images):
        s.paste(Image.fromarray(im).resize((w * scale, h * scale), 0).resize((W2, H2), Image.BICUBIC), ((i % cols) * W2, (i // cols) * H2))
    s.save(path)
