"""The story's pictures: which lights they have, and how each becomes 16 colours."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "art"))
from quant import *                                        # noqa: E402,F403
import quant                                               # noqa: E402

LAMPS = [(10, (1, .05, .03)), (11, (.05, .9, .1)), (12, (.08, .25, 1)), (13, (1, .55, .05))]     # red green blue gold
LAMP_RGB = {10: (255, 52, 38), 11: (60, 220, 84), 12: (84, 130, 255), 13: (255, 190, 72)}


def sky_noise(p, names, rows, amount=.10, seed=3):
    """A little grain in smooth skies, so that they dither evenly."""
    rng = np.random.default_rng(seed)
    g = rng.normal(0, amount, (H, W))
    for n in names:
        p[n][:rows] *= (1 + g[:rows, :, None]).astype(np.float32)


def stars(p, name, spots, level=.5):
    for x, y, b in spots:
        p[name][y, x] = np.array([.75, .85, 1.0]) * level * b


def house(seasons=False):
    names = ["night", "window", "child", "xmas", "dawn", "day"]
    man = not seasons
    P = {n: load(("houseman_" if man else "house_") + n) for n in names}
    if seasons:
        for n in ("summer", "spring", "autumn"):
            P[n] = load("house_" + n)
    rng = np.random.default_rng(12)
    P["stars"] = np.zeros_like(P["night"])
    lum = P["night"][..., 2] - P["night"][..., 0]
    base = P["night"].copy()
    for _ in range(90):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, 78))
        blk = base[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
        if y > 2 and np.ptp(blk[..., 0]) < .004 and blk[..., 0].max() < .03:
            P["stars"][y, x] = np.array([.7, .8, 1.0]) * rng.choice([.25, .5, 1.0], p=[.4, .4, .2])
    if not seasons:
        lamps = lampmask(P["xmas"], LAMPS, .16)
        looks = [({"night": 1, "window": 1, "child": 1, "xmas": .9, "stars": 1}, 1.0), ({"night": 1, "stars": 1}, .6), ({"night": 1, "window": 1}, .4), ({"night": .7, "child": 1.2}, 1.1)]
        return Still(P, looks, 9, 1, lamps=lamps, clamp=.08, chroma=2.2)
    looks = [({"night": 1, "window": 1, "child": 1, "xmas": .8}, 1.1), ({"night": 1}, .5), ({"dawn": .9, "window": .3}, .5), ({"day": .9}, .7), ({"summer": .9}, .8), ({"spring": .9}, .6), ({"autumn": .9}, .6)]
    P.pop("stars")
    return Still(P, looks, 12, 1, clamp=.08)                 # 13 is what falls: snow, blossom, leaves


def room(kind):
    P = {n: load(kind + "_" + n) for n in ("fire", "fill", "lamp", "tree", "glow")}
    lamps = lampmask(P["tree"], LAMPS, .12)
    lamps[142:] = -1                                       # shine on the floor is not a lamp
    looks = [({"fire": 1, "fill": 1, "lamp": 1, "tree": 1, "glow": 1 if kind == "open" else .3}, 1.0), ({"fire": 1.1, "fill": 1}, .5), ({"tree": 1.2, "fill": .8}, .35), ({"lamp": 1, "fire": .4}, .3)]
    if kind == "open":
        looks.append(({"fill": 1, "glow": 1.5, "fire": .3}, .6))
    return Still(P, looks, 9, 1, lamps=lamps, clamp=.10, detail=2.0, chroma=3.2)


def tv(kind):
    P = {n: load(kind + "_" + n) for n in ("tv", "fill", "lamp", "fairy" if kind == "tv" else "sky")}
    x0, y0, x1, y1 = json.load(open(os.path.join(quant.R, kind + ".json")))
    lamps = lampmask(P["fairy"], LAMPS, .16) if kind == "tv" else np.full((H, W), -1, np.int16)
    box = (int(np.ceil(x0 / 2)) * 2, int(np.ceil(y0)), int(x1 // 2) * 2, int(y1))
    # the tube is painted later, by patches in colours 10-13 (or 14, 15): keep it dark here
    other = "fairy" if kind == "tv" else "sky"
    looks = [({"tv": 1, "fill": 1, "lamp": .7, other: .6}, 1.0), ({"tv": 1.2, "fill": .3}, .7), ({"fill": 1, "lamp": 1, other: .5}, .4)]
    return Still(P, looks, 8 if kind == "tv" else 10, 1, lamps=lamps, clamp=.10, detail=2.0, chroma=3.0), box


def beam(shape, window, spot, w0, w1):
    """Moonlight in dusty air, from the window to the floor."""
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
    (x0, y0), (x1, y1) = window, spot
    t = ((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)
    px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    d = np.hypot(xx - px, yy - py) / (w0 + (w1 - w0) * np.clip(t, 0, 1.2))
    v = np.exp(-d ** 4) * np.clip(t * 6, 0, 1) * np.clip((1.12 - t) * 5, 0, 1) * (1 - .45 * np.clip(t, 0, 1))
    streak = .82 + .18 * np.sin((xx - px) * .9 + 2) * np.sin((yy - py) * .5)
    return (v * streak)[..., None].astype(np.float32) * np.array([.45, .62, 1.0], np.float32)


def attic(kind):
    P = {n: load(kind + "_" + n) for n in ("moon", "sky", "fill") + (("hall", "lamp") if kind == "door" else ())}
    wx0, wy0, wx1, wy1, bx, by = json.load(open(os.path.join(quant.R, "attic.json")))
    P["moon"] = P["moon"] * np.array([1.1, 1.45, 2.1], np.float32) + beam((H, W), ((wx0 + wx1) / 2, (wy0 + wy1) / 2), (bx - 6, by + 6), 15, 40) * .075
    looks = [({"moon": 1, "sky": 1, "fill": 1, **({"hall": 1} if kind == "door" else {})}, 1.0), ({"moon": 1.2, "sky": .6, "fill": 1.8}, .7)]
    if kind == "door":
        looks.append(({"hall": 1, "fill": 1, "lamp": .6}, .7))
    return Still(P, looks, 13 if kind == "door" else 12, 1, clamp=.07, detail=2.5, chroma=2.6), (wx0, wy0, wx1, wy1)


def finale():
    """Mirrored, so that the tree's lights stay in the first 256 columns."""
    P = {n: load("finale_" + n)[:, ::-1].copy() for n in ("night", "windows", "tree", "fire")}
    looks = [({"night": 1, "windows": 1, "tree": .6}, 1.0), ({"night": 1, "windows": 1}, .6), ({"night": 1, "windows": 1, "fire": 1}, .5)]
    S = Still(P, looks, 7, 1, clamp=.10, detail=2.5, chroma=3.2)
    j = json.load(open(os.path.join(quant.R, "finale.json")))
    S.axis = round(W - j["top"][0])
    S.shape = (j["top"][1] + 6, j["foot"][1] - 6, abs(j["edge"][0] - j["foot"][0]) + 1)
    return S


# --- captions: rows 168-199, colours 14 (half) and 15 -----------------------------------------
FONT = "/usr/share/fonts/gnu-free/FreeSerifItalic.otf"


def caption(lines, size=16, font=FONT):
    """-> 32 x 320 of 0, 14, 15, or a taller block for more lines."""
    f = ImageFont.truetype(font, size * 4)
    im = Image.new("L", (320 * 4, 32 * 4), 0)
    d = ImageDraw.Draw(im)
    wide = lambda t: d.textlength(t, font=f) / .9365 * 1.02
    if isinstance(lines, str):                              # too long: two lines of about the same length
        ws = lines.split()
        lines = [lines] if wide(lines) < 1180 else min(([" ".join(ws[:i]), " ".join(ws[i:])] for i in range(1, len(ws))), key=lambda q: max(map(wide, q)))
    lh = 15 if len(lines) > 1 else 0
    for i, t in enumerate(lines):
        # letters are drawn wider, because PAL pixels are narrow
        w = d.textlength(t, font=f)
        l = Image.new("L", (int(w) + 40, 36 * 4), 0)
        ImageDraw.Draw(l).text((20, 0), t, font=f, fill=255)
        l = l.resize((int(l.width / .9365 * 1.02), l.height), Image.LANCZOS)
        y = (6 if len(lines) == 1 else 0) * 4 + i * lh * 4
        im.paste(255, ((1280 - l.width) // 2, y), l)
    a = np.asarray(im.resize((320, 32), Image.BOX)).astype(float) / 255
    out = np.zeros((32, 320), np.uint8)
    out[a > .26] = 14
    out[a > .56] = 15
    return out


if __name__ == "__main__":
    import time
    o = sys.argv[1]
    t0 = time.time()
    A = house(); B = house(True)
    G, O = room("gift"), room("open")
    (T, tb), (T2, tb2) = tv("tv"), tv("atv")
    (AT, wb), (DO, _) = attic("attic"), attic("door")
    F = finale()
    print(time.time() - t0, "s", tb, tb2, wb)
    def lampshow(s, w, on=True):
        p = np.zeros((16, 3)); p[s.first:s.first + s.k] = s.pal(w)
        if s.k in (8, 9):
            for k, v in LAMP_RGB.items(): p[k] = np.array(v) * (1 if on else .3)
        p[14], p[15] = 120, 235
        return np.clip(p[s.idx], 0, 255).astype(np.uint8)
    im = [lampshow(A, {"night": 1, "window": 1, "child": 1, "xmas": .9, "stars": 1}), lampshow(B, {"night": 1, "window": 1, "child": 1, "xmas": .8}),
          lampshow(G, {"fire": 1, "fill": 1, "lamp": 1, "tree": 1}), lampshow(O, {"fire": .8, "fill": 1, "lamp": .8, "tree": .8, "glow": 1.2}),
          lampshow(T, {"tv": 1, "fill": 1, "lamp": .3, "fairy": .5}), lampshow(T2, {"tv": 1, "fill": 1, "lamp": .5, "sky": .5}),
          lampshow(AT, {"moon": 1, "sky": 1, "fill": 1}), lampshow(DO, {"moon": .8, "sky": 1, "fill": 1, "hall": 1}), lampshow(F, {"night": 1, "windows": 1, "tree": .5})]
    c = np.zeros((168, 320, 3), np.uint8)
    pc = np.array([[0, 0, 0]] * 14 + [[120] * 3, [235] * 3], np.uint8)
    for i, t in enumerate(("Christmas Eve, 1986.", "And behind one yellow window, a child could not sleep.", "\u201cThat,\u201d said the one who had never quite forgotten, \u201cis a friend of mine.\u201d", "Under the tree: a box.")):
        c[i * 36 + 4:i * 36 + 36] = pc[caption(t)]
    im.append(c)
    sheet(im, o, 2, 3)
