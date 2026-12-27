#!/usr/bin/env python3
"""FORTY WINTERS: the whole show on its timeline. Writes build/forty-winters.prg, .cfg and .reu.
    python3 tools/build.py [first frame]        (a first frame other than 0 is for looking at parts)"""
import os, struct, sys
from colorsys import hsv_to_rgb
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import basic, finale, flight, music, stills, tunnel        # noqa: E402
from music import CUE as C                                 # noqa: E402
from player import Player                                  # noqa: E402
from show import B, Show                                   # noqa: E402
from stills import LAMP_RGB, caption                       # noqa: E402

N = C["end"]
s = Show(N)
p = music.compose(Player(N))
T = np.arange(N)
rng = np.random.default_rng(26)
cream = np.array([250, 240, 214.])
capa = np.zeros(N)                                         # how bright the caption is
capc = np.tile(cream, (N, 1))
BLANK = np.zeros((32, 320), np.uint8)
SAID = []                                                  # every text and when: (first frame, last frame, kind, text), for tools/subtitles.py


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(f0, f1, frames=T):
    """0 before f0, 1 after f1."""
    return ease((frames - f0) / max(1, f1 - f0))


def window(f0, f1, a=24, b=24):
    return ramp(f0, f0 + a) * (1 - ramp(f1 - b, f1))


def say(text, f0, f1, a=22, b=22, col=None, half=False):
    """A caption from f0 to f1, fades included. half: over a part with double-height rows,
    where odd lines sit one pixel further right."""
    SAID.append((f0, f1, "story", text))
    c = caption(text)
    if half:
        c = c.copy(); c[1::2] = np.roll(c[1::2], -1, 1)
    s.patch(f0, 0, 168, s.patch_data(c))
    s.patch(f1, 0, 168, s.patch_data(BLANK))
    s.lines[f0:f1 + 1] = 168 + int(np.where(c.any(1))[0].max()) + 2        # nothing below the text needs drawing
    capa[f0:f1] = np.maximum(capa[f0:f1], window(f0 + 1, f1, a, b)[f0:f1])
    if col is not None:
        capc[f0:f1] = col


def full(idx, rows=168):
    out = np.zeros((200, 320), np.uint8)
    out[:idx.shape[0]] = idx
    return out


def relight(still, f0, f1, w):
    """Colours of a still for its lights over time. w: {pass: array over f0..f1 or number}"""
    tot = 0
    for k, v in w.items():
        v = np.broadcast_to(np.asarray(v, float), (f1 - f0,)) if np.ndim(v) < 2 else v
        tot = tot + (v[:, None, None] if v.ndim == 1 else v[:, None, :]) * still.lin[k][None]
    s.pal[f0:f1, still.first:still.first + still.k] = stills.tone(tot)


def lamps(f0, f1, level, speed=30.0, depth=.65):
    """The four lamp colours, taking turns."""
    t = np.arange(f1 - f0)
    for i, (k, c) in enumerate(LAMP_RGB.items()):
        v = 1 - depth * (.5 + .5 * np.sin(2 * np.pi * (t / speed / 4 + i / 4)))
        s.pal[f0:f1, k] = np.array(c)[None] * (v * level)[:, None]


def flicker(n, seed, rate=.22, amount=.22):
    """Firelight: smooth noise around 1."""
    r = np.random.default_rng(seed)
    x = np.interp(np.arange(n) * rate, np.arange(int(n * rate) + 3), r.normal(0, 1, int(n * rate) + 3))
    y = np.interp(np.arange(n) * rate * .3, np.arange(int(n * rate) + 3), r.normal(0, 1, int(n * rate) + 3))
    return np.clip(1 + amount * (.6 * x + .6 * y), .45, 1.5)


def snow(n, colours, vy=(.35, .9), vx=(-.10, .12), seed=1, big=()):
    r = np.random.default_rng(seed)
    d = r.uniform(0, 1, 256)
    c = np.array([colours[min(int(q * len(colours)), len(colours) - 1)] for q in d])
    c = np.where(np.isin(np.arange(256), np.argsort(-d)[:len(big) and int(256 * .10)]), big[0] * 17 if big else 0, c)
    o = np.arange(256) % n                                 # fewer than 256: the rest are twins
    return {k: v[o] for k, v in dict(x=r.uniform(0, 160, 256), y=r.uniform(0, 166, 256), vx=r.uniform(*vx, 256), vy=vy[0] + (vy[1] - vy[0]) * d, col=c).items()}


breeze = .10 * np.sin(np.arange(256) / 256 * 2 * np.pi) + .06 * np.sin(np.arange(256) / 256 * 6 * np.pi + 1)
END = {}
stage = np.zeros(N)                                        # light of the whole picture


# ================================================================ prologue
def prologue():
    f0, f1 = C["prologue"], C["house"]
    yy, xx = np.mgrid[0:200, 0:320].astype(float)
    r = np.random.default_rng(3)
    # night: colours 1-5, dark above, a glow behind the hills
    v = np.clip(yy / 150, 0, 1) ** 1.6 * 4 + r.uniform(-.5, .5, yy.shape)
    im = np.clip(np.round(v), 0, 4).astype(np.uint8) + 1
    hill = lambda b, h, ph, k: b - h * (np.sin(xx * k + ph) * .6 + np.sin(xx * k * 2.7 + ph * 2) * .25 + np.sin(xx * k * .4 + ph) * .5)
    im[yy > hill(138, 10, 1.0, .021)] = 6
    im[(yy > hill(139, 10, 1.0, .021)) & (r.random(yy.shape) < .3)] = 7
    im[yy > hill(152, 8, 3.1, .017)] = 7
    im[(yy > hill(153.5, 8, 3.1, .017)) & (r.random(yy.shape) < np.clip((yy - 150) / 40, .1, .5))] = 8
    for _ in range(120):
        x, y = int(r.integers(0, 320)), int(r.integers(0, 105))
        im[y, x] = 9 + r.integers(0, 2)
    # the title: 11-13 from edge to middle; snow on top of the letters in 15's place is 13 again
    S = 4
    f = ImageFont.truetype("/usr/share/fonts/gnu-free/FreeSerif.otf", 44 * S)
    t = Image.new("L", (320 * S, 60 * S), 0)
    d = ImageDraw.Draw(t)
    word = "FORTY WINTERS"
    gap = 1.2 * S
    wd = sum(d.textlength(c, font=f) + gap for c in word)
    k = 300 * S / wd if wd > 300 * S else 1
    if k < 1:
        f = ImageFont.truetype("/usr/share/fonts/gnu-free/FreeSerif.otf", int(44 * S * k)); wd = sum(d.textlength(c, font=f) + gap for c in word)
    x = (320 * S - wd) / 2
    for c in word:
        d.text((x, 4 * S), c, font=f, fill=255); x += d.textlength(c, font=f) + gap
    a = np.asarray(t.resize((320, 60), Image.BOX)).astype(float) / 255
    top = np.zeros((200, 320)); top[52:112] = a
    ti = np.zeros((200, 320), np.uint8)
    ti[top > .22] = 11; ti[top > .5] = 12
    # snow caps
    cap = (top > .35) & (np.roll(top, 2, 0) < .3)
    capped = ti.copy()
    capped[cap] = 13; capped[np.roll(cap, -1, 0) & (r.random(cap.shape) < .8)] = 13; capped[np.roll(cap, -2, 0) & (r.random(cap.shape) < .3)] = 13
    im[168:] = 0
    base = im.copy(); base[:168][capped[:168] > 0] = capped[:168][capped[:168] > 0]
    # title pixels hidden at first: the sky without them; three patches bring them in
    sc = s.scene(s.picture(im), [snow(256, (4, 5, 9), seed=5, big=(10,)), snow(256, (3, 4, 5), vy=(.18, .4), seed=6)], breeze)
    s.part(f1, "part_scene.asm", sc)
    A = 330
    for i in range(16):                                    # in strips, over 16 frames, while its colours are the sky's
        s.patch(f0 + A + i, i * 20, 52, s.patch_data(base[52:112, i * 20:i * 20 + 20]))
    n = f1 - f0
    P = np.zeros((16, 3))
    P[1:6] = [(3, 5, 20), (6, 10, 36), (12, 19, 58), (24, 34, 88), (44, 56, 122)]
    P[6], P[7], P[8] = (20, 30, 66), (34, 48, 96), (62, 82, 142)
    P[9], P[10] = (120, 140, 190), (235, 240, 255)
    s.pal[f0:f1] = P
    night = np.array([(5, 8, 30), (8, 13, 44), (12, 18, 56)], float)
    gold = np.array([(120, 78, 40), (255, 214, 130), (255, 255, 255)], float)
    u = ramp(f0 + A + 24, f0 + A + 130)[f0:f1, None]
    s.pal[f0:f1, 11] = night[0] * (1 - u) + gold[0] * u
    s.pal[f0:f1, 12] = night[1] * (1 - u) + gold[1] * u
    u = ramp(f0 + A + 60, f0 + A + 260)[f0:f1, None]
    s.pal[f0:f1, 13] = night[1] * (1 - u) + gold[2] * u
    shine = np.exp(-((T[f0:f1] - (f0 + A + 270)) / 16.0) ** 2)[:, None]
    s.pal[f0:f1, 12] += (np.array([255, 250, 235]) - s.pal[f0:f1, 12]) * shine
    stage[f0:f1] = ramp(f0 + 10, f0 + 190)[f0:f1] * (1 - ramp(f1 - 40, f1 - 4)[f0:f1])
    say("A Christmas story for the Commodore 64 Ultimate", f0 + 540, f0 + 800)


# ================================================================ the house, 1986
def smoke(still_idx, x0, y0, w, h, src, frames=16, seed=2, cols=(5, 6, 7)):
    """Chimney smoke over a piece of the picture: a loop of patches."""
    r = np.random.default_rng(seed)
    M = 26
    ph, jit, sz = np.arange(M) / M, r.uniform(-1, 1, M), r.uniform(.8, 1.25, M)
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(float)
    dots = r.random((h, w))
    out = []
    for i in range(frames):
        v = np.zeros((h, w))
        for k in range(M):
            # every puff comes round once in the loop, at its own time
            a = (ph[k] + i / frames / 3 + (k % 3) / 3) % 1
            px, py = src[0] + 46 * a ** 1.5 + jit[k] * 5 * a + 2 * np.sin(a * 7 + k), src[1] - 22 * a ** .8
            rad = (1.6 + 7 * a) * sz[k]
            v += np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / rad ** 2) * (1 - a) ** 1.3 * .55
        b = still_idx[y0:y0 + h, x0:x0 + w].copy()
        q = np.clip(v, 0, 1)
        b = np.where(q > .20 + .5 * dots, cols[0], b); b = np.where(q > .45 + .5 * dots, cols[1], b); b = np.where(q > .75 + .4 * dots, cols[2], b)
        out.append(b.astype(np.uint8))
    return out


def house86():
    f0, f1 = C["house"], C["room"]
    A = stills.house()
    pic = full(A.idx)
    # the snow is drawn in the picture's own light colours
    sc = s.scene(s.picture(pic), [snow(256, (6, 7, 8), seed=7, big=(8,)), snow(256, (5, 6), vy=(.2, .45), seed=8)], breeze)
    s.part(f1, "part_scene.asm", sc)
    n = f1 - f0; t = np.arange(n)
    # downstairs goes dark; the child's window does not
    down = 1 - .97 * ramp(f0 + 760, f0 + 860)[f0:f1]
    fairy = 1 - .75 * ramp(f0 + 900, f0 + 1000)[f0:f1]
    relight(A, f0, f1, {"night": 1.0, "window": down, "child": 1.0 + .06 * np.sin(t * .11), "xmas": .85 * fairy, "stars": .8 + .2 * np.sin(t * .05)})
    lamps(f0, f1, fairy, 36)
    sm = [s.patch_data(q) for q in smoke(pic, 226, 0, 94, 22, (240, 23), cols=(4, 5, 6))]
    for f in range(f0 + 4, f1 - 4, 4):
        s.patch(f, 226, 0, sm[(f // 4) % len(sm)])
    stage[f0:f1] = window(f0 + 8, f1 - 4, 60, 40)[f0:f1]
    say("Christmas Eve, 1986.", f0 + 90, f0 + 330)
    say("Snow had been falling since noon.", f0 + 390, f0 + 650)
    say("And behind one yellow window, a child could not sleep.", f0 + 900, f0 + 1330)
    say("Something was going to happen.", f0 + 1400, f0 + 1670)


# ================================================================ the living room
def flames(pic, x0, y0, w, h, n=12, seed=4):
    """The fire moves: rows of the picture swing sideways, more at the top, and stretch."""
    out = []
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    r = np.random.default_rng(seed)
    a, b = r.uniform(0, 6.28, 2)
    for i in range(n):
        k = i / n * 2 * np.pi
        up = (1 - yy / h)
        dx = (1.8 * np.sin(yy * .55 + k * 2 + a) + 1.3 * np.sin(yy * .27 - k * 3 + b)) * up
        dy = (1.4 * np.sin(xx * .5 + k * 2) + 1.2 * np.sin(xx * .31 - k * 3 + 1)) * up
        edge = np.minimum(np.minimum(xx, w - 1 - xx) / 5, np.minimum(yy, h - 1 - yy) / 4).clip(0, 1)
        out.append(pic[y0:y0 + h, x0:x0 + w][np.clip(yy + dy * edge, 0, h - 1).round().astype(int), np.clip(xx + dx * edge, 0, w - 1).round().astype(int)])
    return out


def livingroom():
    f0, f1 = C["room"], C["tv"]
    op = C["room"] + 72 * 24                                # the box opens
    G, O = stills.room("gift"), stills.room("open")
    pg, po = full(G.idx), full(O.idx)
    s.part(op, "part_scene.asm", s.scene(s.picture(pg)))
    s.part(f1, "part_scene.asm", s.scene(s.picture(po)))
    n = f1 - f0; t = np.arange(n); fl = flicker(n, 5)
    k = op - f0
    relight(G, f0, op, {"fire": 1.25 * fl[:k], "fill": 1.3, "lamp": 1.2, "tree": 1.0 + .06 * np.sin(t[:k] * .13), "glow": .15 * ramp(op - 160, op - 10)[f0:op]})
    burst = np.exp(-np.arange(f1 - op) / 46.0)
    gl = 1.0 + .25 * np.sin(np.arange(f1 - op) * .10) + 1.6 * burst
    relight(O, op, f1, {"fire": 1.0 * fl[k:], "fill": 1.2, "lamp": .9, "tree": .8, "glow": gl[:, None] * np.array([.75, .95, 1.25])[None]})
    lamps(f0, f1, np.ones(n), 24)
    for pic, a, b in ((pg, f0, op), (po, op, f1)):
        fs = [s.patch_data(q) for q in flames(pic, 80, 72, 34, 34)]
        for f in range(a + 4, b - 2, 4):
            s.patch(f, 80, 72, fs[((f - a) // 4) % len(fs)])
    stage[f0:f1] = window(f0 + 8, f1 - 4, 50, 36)[f0:f1]
    # white light at the moment it opens
    w = np.exp(-np.abs(T - op) / 5.0) * (np.abs(T - op) < 40)
    END["flash"] = (op, w)
    say("In the morning nobody else was up yet.", f0 + 110, f0 + 380)
    say("Under the tree: a box.", f0 + 640, f0 + 900)
    say("It was heavier than it looked.", f0 + 1160, f0 + 1430)
    say("Inside the box: a whole universe.", op + 14, f1 - 6, 14, 14)


# ================================================================ television
BLUE, LIGHT = np.array((52, 44, 168.)), np.array((124, 112, 238.))


def tube_on(tvidx, box, f, bg, li):
    """The picture tube comes on: a line, which opens."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i, hh in enumerate((2, 2, 6, 16, 32, h)):
        im = tvidx[y0:y1, x0:x1].copy()
        ww = [w // 4 * 2, w - 8, w - 4, w, w, w][i]
        a, b = (h - hh) // 2, (w - ww) // 2
        im[a:a + hh, b:b + ww] = li if i < 3 else bg
        yy, xx = np.mgrid[0:h, 0:w] + .5
        dx, dy = np.maximum(7 - np.minimum(xx, w - xx), 0), np.maximum(7 - np.minimum(yy, h - yy), 0)
        im = np.where(np.hypot(dx, dy) > 7, tvidx[y0:y1, x0:x1], im)
        s.patch(f + i * 2, x0, y0, s.patch_data(im))


def halves(frame, im):
    """A new full picture in two frames."""
    s.patch(frame, 0, 0, s.patch_data(im[:, :160])); s.patch(frame + 1, 160, 0, s.patch_data(im[:, 160:]))


def cells(f, img, col, n, row, cursor=None, fg=0):
    x, y, px = basic.strip(img, col, n, row, cursor, fg)
    s.patch(f, x, y, s.patch_data(px))


def typing(img, col, row, text, f, step, fg, bg, seed=0):
    """Types with key clicks; returns the frame after it. The cursor goes along."""
    r = np.random.default_rng(seed + row * 41); start = f
    for i, c in enumerate(text):
        basic.put(img, col + i, row, c, fg, bg)
        cells(f, img, col + i, 2, row, col + i + 1, fg)
        p.play("key", f, None, .34 + .12 * r.random(), -.1 + .2 * r.random(), prio=1)
        f += max(3, step + int(r.integers(-1, 3)) + (4 if c == " " else 0))
    if col + len(text) < 40:
        cells(f, img, col + len(text), 1, row)
    p.play("key", f, None, .55, .15, prio=1)
    SAID.append((start, f, "typed", text))
    return f + 2


def line(img, col, row, text, f, fg, bg, cursor=True):
    SAID.append((f, f, "screen", text))
    basic.put(img, col, row, text, fg, bg)
    cells(f, img, col, len(text), row)
    if cursor:
        cells(f, img, 0, 1, row + 1, 0, fg)


def blinker(img, f0, f1, col, row, fg, start=0):
    for i, f in enumerate(range(f0, f1, 17)):
        cells(f, img, col, 1, row, col if (i + start) % 2 == 0 else None, fg)


def television(kind, f0, cut, lampw, words):
    """The television comes on, says READY., and the camera goes in. Ends at `cut`."""
    A, box = stills.tv(kind)
    bg, li = (9, 12) if kind == "tv" else (11, 12)
    pic = full(A.idx)
    s.part(cut, "part_scene.asm", s.scene(s.picture(pic)))
    boot = basic.boot(1, 0)
    empty = np.zeros((200, 320), np.uint8)
    tube_on(pic, box, f0 + 26, bg, li)
    s.patch(f0 + 62, box[0], box[1], s.patch_data(basic.ontube(empty, box, li, bg, li, pic)))
    s.patch(f0 + 84, box[0], box[1], s.patch_data(basic.ontube(boot, box, li, bg, li, pic)))
    n = cut - f0; t = np.arange(n)
    glow = np.where(t < 26, 0, .35 + .65 * ramp(f0 + 26, f0 + 90)[f0:cut]) + .8 * np.exp(-np.abs(t - 30) / 5.0)
    glow = glow * (1 + .02 * np.sin(t * .9))
    other = "fairy" if kind == "tv" else "sky"
    relight(A, f0, cut, {"tv": 1.7 * glow, "fill": 1.5, "lamp": 1.5 * lampw, other: 1.0})
    if kind == "tv":
        lamps(f0, cut, np.ones(n), 30)
    warm = ramp(f0 + 24, f0 + 100)[f0:cut, None]
    s.pal[f0:cut, bg] = BLUE * warm + np.array([10, 10, 14.]) * (1 - warm)
    s.pal[f0:cut, li] = LIGHT * (.35 + .65 * warm) + 90 * np.exp(-np.abs(t - 30) / 6.0)[:, None]
    ims = basic.push_in(pic, box, boot, li, bg, li, 22)
    for i, im in enumerate(ims):
        halves(cut - 48 + i * 2, im)
    # the room's captions are part of the picture that is left behind
    stage[f0:cut] = ramp(f0 + 8, f0 + 40)[f0:cut]
    for w, a, b in words:
        say(w, f0 + a, f0 + b)


def screen_colours(f0, f1):
    s.pal[f0:f1, 0] = LIGHT; s.pal[f0:f1, 1] = BLUE; s.pal[f0:f1, 2] = LIGHT


def tv86():
    f0, f1 = C["tv"], C["tunnel"]
    cut = f0 + 296
    television("tv", f0, cut, .35, [("It said READY.", 100, 176), ("And so was the child.", 178, 246)])
    im = basic.boot(2, 1)
    s.part(f1, "part_scene.asm", s.scene(s.picture(im)))
    screen_colours(cut, f1)
    stage[cut:f1] = 1
    f = cut + 8
    cells(f, im, 0, 1, 6, 0, 2)
    f = typing(im, 0, 6, 'LOAD"DREAMS",8,1', f + 12, 4, 2, 1)
    cells(f, im, 0, 1, 8)
    line(im, 0, 8, "SEARCHING FOR DREAMS", f + 4, 2, 1, False)
    line(im, 0, 9, "LOADING", f + 30, 2, 1, False)
    line(im, 0, 10, "READY.", f + 66, 2, 1)
    f = typing(im, 0, 11, "RUN", f + 80, 5, 2, 1)
    # and then it falls away, and we go after it
    steps = (f1 - 6 - f - 4) // 3
    for i, q in enumerate(basic.fall_in(im, 1, steps)):
        for k in range(3):
            s.patch(f + 4 + i * 3 + k, k * 108, 0, s.patch_data(q[:, k * 108:k * 108 + 108]))
    u = ramp(f, f1 - 10)[cut:f1, None]
    s.pal[cut:f1, 0] = LIGHT * (1 - ramp(f - 4, f + 10)[cut:f1, None])
    s.pal[cut:f1, 1] = BLUE * (1 - u) + np.array([10, 12, 70]) * u
    s.pal[cut:f1, 2] = LIGHT * (1 - u) + np.array([255, 220, 140]) * u
    print("typing over at", f - f0, "of", f1 - f0, "fall", steps)


# ================================================================ the tunnel
def grad(cols, n):
    c = np.array(cols, float); x = np.linspace(0, len(c) - 1, n)
    return np.array([[np.interp(v, range(len(c)), c[:, k]) for k in range(3)] for v in x])


def dream():
    f0, f1 = C["tunnel"], C["years"]
    nm, st = tunnel.install(s)
    s.part(f1, "part_tunnel.asm", 0)
    n = f1 - f0; t = np.arange(n)
    beat = t / 20.0
    pump = np.exp(-(beat % 1) * 4.0)
    depth = np.cumsum(.42 + .10 * np.sin(t * .008) + .35 * pump * .6)
    rot = np.cumsum(.55 * np.sin(t * .0065 + .4) + .5 * np.sin(t * .0021))
    m = np.cumsum(np.where(t > 160, .28, 0))
    s.par[f0:f1, 0] = np.floor(rot).astype(int) & 255
    s.par[f0:f1, 1] = np.floor(depth).astype(int) & 31
    s.par[f0:f1, 2] = np.floor(m).astype(int) % nm
    # its three colour ramps go round the colour circle, each at its own pace
    looks = [[[(14, 12, 60), (60, 60, 190), (150, 190, 255)], [(90, 30, 0), (230, 140, 20), (255, 240, 170)], [(80, 0, 20), (220, 30, 50), (255, 170, 170)]],
             [[(8, 34, 40), (20, 120, 110), (150, 250, 210)], [(90, 0, 60), (240, 60, 150), (255, 210, 235)], [(80, 50, 0), (240, 180, 30), (255, 250, 190)]],
             [[(40, 6, 60), (130, 40, 180), (230, 170, 255)], [(0, 60, 30), (40, 200, 90), (210, 255, 190)], [(90, 30, 0), (250, 120, 30), (255, 225, 160)]],
             [[(50, 8, 14), (170, 30, 40), (255, 160, 140)], [(0, 60, 24), (30, 180, 70), (200, 255, 190)], [(70, 60, 40), (220, 200, 150), (255, 255, 245)]],
             [[(14, 12, 60), (60, 60, 190), (150, 190, 255)], [(90, 30, 0), (230, 140, 20), (255, 240, 170)], [(80, 0, 20), (220, 30, 50), (255, 170, 170)]]]
    R = np.array([np.concatenate([grad(a, 5), grad(b, 4), grad(c, 4)]) for a, b, c in looks])
    q = t / 440.0
    i = np.minimum(q.astype(int), 3); u = ease(np.clip((q - i) * 2.2 - 1.2, 0, 1))[:, None, None]
    c = R[i] * (1 - u) + R[i + 1] * u
    light = (.78 + .34 * pump * ramp(f0, f0 + 60)[f0:f1])[:, None, None]
    s.pal[f0:f1, 1:14] = np.clip(c * light, 0, 255)
    stage[f0:f1] = window(f0 + 4, f1 - 4, 20, 40)[f0:f1]
    say("It held more colours than anyone had counted,", f0 + 200, f0 + 520, half=True)
    say("and music made of nothing but electricity,", f0 + 640, f0 + 960, half=True)
    say("and it answered, whatever you asked.", f0 + 1080, f0 + 1380, half=True)
    say("That winter lasted a hundred years.", f0 + 1500, f0 + 1830, half=True)


# ================================================================ forty years
def year_card(y):
    f = ImageFont.truetype("/usr/share/fonts/gnu-free/FreeSerif.otf", 26 * 4)
    im = Image.new("L", (72 * 4, 28 * 4), 0)
    d = ImageDraw.Draw(im); t = str(y)
    # fixed places for the digits
    for i, ch in enumerate(t):
        d.text((36 * 4 + (i - 1.5) * 15 * 4, -2 * 4), ch, font=f, fill=255, anchor="ma")
    a = np.asarray(im.resize((72, 28), Image.BOX)) / 255.0
    return np.where(a > .56, 15, np.where(a > .26, 14, 0)).astype(np.uint8)


def years():
    f0, f1 = C["years"], C["attic"]
    A = stills.house(True)
    pic = full(A.idx)
    k13 = 13
    r = np.random.default_rng(9)
    drift = dict(x=r.uniform(0, 160, 256), y=r.uniform(0, 166, 256), vx=r.uniform(-.22, .22, 256), vy=r.uniform(.22, .7, 256), col=np.where(r.random(256) < .25, k13 * 17, k13))
    o = np.arange(256) % 150
    s.part(f1, "part_scene.asm", s.scene(s.picture(pic), [{k: v[o] for k, v in drift.items()}], breeze * 1.6))
    n = f1 - f0; t = np.arange(n)
    # the length of every year: the first is long, later ones fly
    ln = np.maximum(21, 250 * .72 ** np.arange(40))
    ln = ln * (1290 / ln.sum()) if ln.sum() > 1290 else ln
    start = 190 + np.concatenate([[0], np.cumsum(ln)])
    ph = np.interp(t, start, np.arange(41))                 # 0 = Christmas 1986, 40 = Christmas 2026
    print("years: last one at", start[-1], "shortest", ln.min())
    fr = ph % 1
    bump = lambda c, w: np.exp(-(np.minimum(np.abs(fr - c), 1 - np.abs(fr - c)) / w) ** 2)
    win, spr, summ, aut = bump(0, .13), bump(.30, .11), bump(.53, .13), bump(.78, .12)
    tot = win + spr + summ + aut + 1e-6
    ws = np.stack([win, spr, summ, aut], 1) / tot[:, None]
    # the shorter the years, the more they run together: nothing may flash
    from scipy.ndimage import gaussian_filter1d
    slow, mid = gaussian_filter1d(ws, 3, axis=0), gaussian_filter1d(ws, 5.5, axis=0)
    m = np.clip((np.interp(ph, np.arange(40), ln) - 24) / 60, 0, 1)[:, None]
    # and over many years a slow tide of seasons, so that the decades differ
    tide = .5 + .5 * np.cos(2 * np.pi * (ph[:, None] / 9.0 - np.arange(4)[None] / 4)); tide = tide ** 3; tide /= tide.sum(1, keepdims=True)
    ws = slow * m + (.55 * mid + .45 * tide) * (1 - m)
    night = np.maximum(1 - ramp(f0 + 150, f0 + 260)[f0:f1], ramp(f0 + 1560, f0 + 1720)[f0:f1])
    late = ramp(f0 + 1600, f0 + 1860)[f0:f1]                 # 2026: the windows are dark
    day = 1 - night
    lit = night * (1 - .97 * late)
    relight(A, f0, f1, {"night": night * .95, "window": lit, "child": lit, "xmas": night * .8 * (1 - ramp(f0 + 60, f0 + 200)[f0:f1] * (T[f0:f1] < f0 + 900)) * (1 - late),
                        "dawn": day * ws[:, 0] * .35, "day": day * ws[:, 0] * .75, "spring": day * ws[:, 1] * .95, "summer": day * ws[:, 2] * .95, "autumn": day * ws[:, 3] * .95})
    pc = np.array([(235, 240, 255), (255, 176, 208), (255, 236, 120), (236, 110, 30)], float)
    s.pal[f0:f1, k13] = (ws @ pc) * day[:, None] + np.array([190, 205, 240]) * night[:, None]
    stage[f0:f1] = window(f0 + 8, f1 - 6, 40, 60)[f0:f1]
    say("Years fell like snow.", f0 + 30, f0 + 180)
    s.patch(f0 + 188, 124, 170, s.patch_data(year_card(1986)))
    for y in range(1, 41):
        s.patch(f0 + int(round(start[y - 1] + .05 * ln[y - 1])), 124, 170, s.patch_data(year_card(1986 + y)))
    e = int(f0 + start[-1] + 90)
    capa[f0 + 189:e] = window(f0 + 189, e, 20, 24)[f0 + 189:e]
    s.patch(e, 0, 168, s.patch_data(BLANK))
    say("Children grow. Boxes go up to the attic.", e + 14, f1 - 20)
    END["year"] = (f0, ws, night, late)


# ================================================================ the attic
def attic():
    f0, f1 = C["attic"], C["flight"]
    A, box = stills.attic("attic")
    pic = full(A.idx)
    d = snow(70, (13,), vy=(.02, .10), vx=(-.05, .06), seed=14)
    s.part(f1, "part_scene.asm", s.scene(s.picture(pic), [d], breeze * .35))
    n = f1 - f0; t = np.arange(n)
    st = C["star"]
    cloud = .82 + .18 * np.sin(t * .011 + 1)
    glint = np.exp(-np.maximum(t - (st - f0), 0) / 60.0) * (t >= st - f0)
    relight(A, f0, f1, {"moon": 1.6 * cloud + 1.2 * glint, "sky": 1.1 + .5 * glint, "fill": 2.4 + .8 * glint})
    s.pal[f0:f1, 13] = np.array([58, 74, 112]) * cloud[:, None]
    # something falls past the round window
    x0, y0, x1, y1 = [int(v) for v in (box[0] // 2 * 2, box[1], box[2] // 2 * 2 + 2, box[3] + 1)]
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    cx, cy, rad = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (box[3] - box[1]) / 2 - 1.5
    glass = np.hypot((xx - cx) * rad / ((box[2] - box[0]) / 2 - 1.5), yy - cy) < rad
    cross = (np.abs(xx - cx) < 1.6) | (np.abs(yy - cy) < 1.6)
    base = pic[y0:y1, x0:x1]
    for i in range(22):
        u = i / 21
        hx, hy = x1 + 2 - (x1 - x0 + 8) * u, y0 - 4 + (y1 - y0) * .85 * u
        dx, dy = xx - hx, yy - hy
        L = np.hypot(x1 - x0 + 8, (y1 - y0) * .85); ux, uy = (x1 - x0 + 8) / L, -(y1 - y0) * .85 / L
        along, off = dx * ux + dy * uy, np.abs(dx * -uy + dy * ux)
        tail = (along > -1.5) & (along < 20) & (off < np.clip(1.6 - along * .07, .5, 2))
        head = np.hypot(dx, dy) < 2.3
        im = np.where((tail | head) & glass & ~cross, np.where(head | (along < 9), 15, 14), base).astype(np.uint8)
        s.patch(st + 2 + i * 2, x0, y0, s.patch_data(im))
    s.patch(st + 48, x0, y0, s.patch_data(base))
    stage[f0:f1] = window(f0 + 10, f1 - 4, 130, 60)[f0:f1]
    capa[st:st + 50] = 1; capc[st:st + 50] = (235, 244, 255)
    say("And in the dark, it waited.", f0 + 190, f0 + 480)
    say("Forty winters.", f0 + 640, f0 + 920)
    say("Machines that are loved do not sleep. They dream.", st + 90, f1 - 30)


# ================================================================ the flight
def dreamflight():
    f0, f1 = C["flight"], C["door"]
    pal = flight.install(s, f0, f1)
    s.part(f1, "part_flight.asm", 0)
    n = f1 - f0; t = np.arange(n)
    P = np.tile(np.asarray(pal, float)[None], (n, 1, 1))
    pulse = np.exp(-((t / 54.0) % 1) * 3.0) * ramp(f0 + 860, f0 + 900)[f0:f1]
    # the aurora (colours 11, 12) changes with the music's sections
    hues = np.interp(t, [0, 430, 860, 1300, 1728, 2376, 2800, n], [.44, .47, .42, .52, .80, .92, .60, .46])
    for i in range(n):
        P[i, 10] = np.array(hsv_to_rgb(hues[i] % 1, .85, .38)) * 255
        P[i, 11] = np.array(hsv_to_rgb((hues[i] - .06) % 1, .72, .80 + .2 * pulse[i])) * 255
    P[:, 6] *= (1 + .10 * pulse)[:, None]
    s.pal[f0:f1, 1:14] = np.clip(P, 0, 255)
    stage[f0:f1] = window(f0 + 6, f1 - 4, 60, 110)[f0:f1]
    say("It dreamed of snow it had never seen,", f0 + 110, f0 + 420, half=True)
    say("of bells, and of villages keeping their lamps lit,", f0 + 560, f0 + 900, half=True)
    say("and of someone coming a very long way to find it.", f0 + 1050, f0 + 1420, half=True)
    say("Every line it had ever been taught, it still knew by heart.", f0 + 1760, f0 + 2160, half=True)
    say("All it needed was somebody to press a key.", f0 + 2400, f0 + 2800, half=True)
    END["pulse"] = pulse


# ================================================================ the door
def door():
    f0, f1 = C["door"], C["type"]
    A, box = stills.attic("door")
    d = snow(90, (13,), vy=(.02, .11), vx=(-.05, .06), seed=15)
    # 13 image colours here: the dust takes the brightest of them
    s.part(f1, "part_scene.asm", s.scene(s.picture(full(A.idx)), [dict(d, col=np.full(256, 7))], breeze * .35))
    n = f1 - f0; t = np.arange(n)
    hall = ramp(f0 + 330, f0 + 470)[f0:f1]
    relight(A, f0, f1, {"moon": 1.5 - .5 * hall, "sky": 1.1, "fill": 2.3 - .8 * hall, "hall": hall * (1 + .02 * np.sin(t * .2)), "lamp": .55 * ramp(f0 + 1330, f0 + 1360)[f0:f1]})
    stage[f0:f1] = window(f0 + 10, f1 - 4, 90, 40)[f0:f1]
    say("Christmas Eve, 2026.", f0 + 90, f0 + 310)
    say("Feet on the stairs. A line of light.", f0 + 400, f0 + 660)
    say("\u201cWhat\u2019s this?\u201d", f0 + 760, f0 + 930)
    say("\u201cThat,\u201d said the one who had never quite forgotten, \u201cis a friend of mine.\u201d", f0 + 970, f0 + 1310)
    say("There was still a television.", f0 + 1400, f0 + 1650)
    END["hall"] = hall


# ================================================================ READY.
def rainbow(k, n, t, sat=.62, val=1.0):
    return np.array(hsv_to_rgb((k / n + t) % 1, sat, val)) * 255


def ready():
    f0, f1 = C["type"], C["joy"]
    cut = f0 + 296
    television("atv", f0, cut, .55, [("\u201cDoes it still work?\u201d", 24, 96), ("It said READY.", 104, 240)])
    im = basic.boot(2, 1)
    s.part(f1, "part_scene.asm", s.scene(s.picture(im)))
    screen_colours(cut, f1)
    stage[cut:f1] = 1
    f = cut + 6
    cells(f, im, 0, 1, 6, 0, 2)
    f = typing(im, 0, 6, '10 PRINT "MERRY CHRISTMAS 2026 ";', f + 14, 6, 2, 1)
    f = typing(im, 0, 7, "20 GOTO 10", f + 6, 6, 2, 1)
    run = C["run"]
    print("listing typed at", f - f0, "RUN at", run - f0)
    assert f < run - 24
    cells(f + 1, im, 0, 1, 8, 0, 2)
    blinker(im, f + 10, run - 20, 0, 8, 2)
    typing(im, 0, 8, "RUN", run - 17, 5, 2, 1)
    # the screen fills: every letter's colour goes by its diagonal, so the palette makes them run
    msg = ("MERRY CHRISTMAS 2026 " * 60)
    K = 12
    order = list(range(10, 25)) + list(range(0, 10))
    g = run + 4
    for i, row in enumerate(order):
        r_ = np.full((8, 320), 1, np.uint8)
        for c in range(40):
            basic.put(r_, c, 0, msg[(row * 40 + c) % len(msg)], 3 + (c + row * 2) % K)
        s.patch(g, 0, row * 8, s.patch_data(r_))
        g += max(1, 4 - i // 5)
    t = np.arange(cut, f1)
    hot = ramp(run, run + 90)[cut:f1]
    for k in range(K):
        c = np.array([rainbow(-k, K, (q - run) / 96.0) for q in t])
        s.pal[cut:f1, 3 + k] = LIGHT * (1 - hot[:, None]) + c * hot[:, None]
    # screen and frame go from blue to midnight as the colours take over
    s.pal[cut:f1, 1] = BLUE * (1 - hot[:, None]) + np.array([10, 8, 34]) * hot[:, None]
    s.pal[cut:f1, 0] = LIGHT * (1 - hot[:, None]) + np.array([10, 8, 34]) * hot[:, None]
    w = ramp(f1 - 40, f1 - 4)[cut:f1, None]                 # into white
    for k in range(0, 16):
        s.pal[cut:f1, k] = s.pal[cut:f1, k] * (1 - w) + 255 * w


# ================================================================ the finale
def big_title(lines, size, width, rows):
    S = 4
    out = np.zeros((rows, width), np.uint8)
    y = 0
    for text, sz in lines:
        f = ImageFont.truetype("/usr/share/fonts/gnu-free/FreeSerifBoldItalic.otf", sz * S)
        im = Image.new("L", (width * S, (sz + 12) * S), 0)
        d = ImageDraw.Draw(im)
        l = Image.new("L", (int(d.textlength(text, font=f)) + 60, (sz + 12) * S), 0)
        ImageDraw.Draw(l).text((20, 0), text, font=f, fill=255)
        l = l.resize((int(l.width / .9365), l.height), Image.LANCZOS)
        im.paste(l, ((width * S - l.width) // 2, 0))
        a = np.asarray(im.resize((width, sz + 12), Image.BOX)) / 255.0
        h = min(sz + 12, rows - y)
        q = out[y:y + h]
        q[a[:h] > .28] = finale.GOLD; q[a[:h] > .60] = finale.WHITE
        y += sz + 4
    return out


def celebration():
    f0, f1 = C["joy"], C["wish"] + 1860 + 340
    F = stills.finale()
    pic = full(F.idx)
    g = F.c.copy()                                         # the picture's own dark green
    green = int(np.argmin(F.lin["night"][:, 0] - F.lin["night"][:, 1] + F.lin["night"][:, 2] * .5 + F.lin["night"].sum(1) * .3)) + F.first
    sc = s.scene(s.picture(pic))
    n = f1 - f0; t = np.arange(n)
    J, W = C["joy"], C["wish"]
    fw = finale.Fireworks(n, 112)
    c4 = (finale.RED, finale.GREEN, finale.BLUE, finale.GOLD)
    r = np.random.default_rng(7)
    kinds = ("ball", "ball", "ring", "ball", "star", "ball", "heart")
    bursts = []
    for i, at in enumerate(range(96 * 2, 76 * 24, 96)):
        bursts.append((at, i))
    for i, at in enumerate(range(1920, 1920 + 72 * 20, 60)):
        bursts.append((at, i + 30))
    for i, at in enumerate(range(1920 + 72 * 20, 1920 + 1860, 40)):
        bursts.append((at, i + 60))
    E = 1920 + 1860
    for i in range(6):
        bursts.append((E + i * 22, i + 90))
    for at, i in bursts:
        x = (176, 292, 232, 150, 268, 205, 304, 20)[i % 8]
        fw.rocket(at, x + r.uniform(-8, 8), r.uniform(26, 58), c4[(i * 3 + i // 4) % 4], n=64, size=r.uniform(1.15, 1.5), kind=kinds[i % 7])
        p.play("whistle", J + at - 34, vol=.10, pan=(x - 160) / 170, prio=0)
        p.play("boom", J + at + 5, vol=.30 if at < E else .42, pan=(x - 160) / 170, prio=1)
    s.par[:, :] = s.par
    print("sparks, most in a frame:", finale.params(s, f0, f1, fw, axis=F.axis, spin=.85, shape=F.shape, green=green))
    s.part(f1, "part_tree.asm", sc)
    fire = np.zeros(n)
    for at, i in bursts:
        fire += .55 * np.exp(-np.maximum(t - at, 0) / 16.0) * (t >= at)
    fire = np.minimum(fire, 1.1)
    grown = ramp(f0 + 40, f0 + 240)[f0:f1]
    relight(F, f0, f1, {"night": 1.35, "windows": 1.15, "tree": 1.0 * grown * (1 + .08 * np.sin(t * .11)), "fire": fire})
    tw = lambda k: .82 + .18 * np.sin(t * .13 + k * 1.57)
    for k, c in ((9, (255, 60, 48)), (10, (64, 224, 96)), (11, (92, 140, 255)), (12, (255, 196, 78)), (13, (255, 250, 232))):
        s.pal[f0:f1, k] = np.array(c, float)[None] * (tw(k) if k < 12 else np.ones(n))[:, None]
    s.pal[f0:f1, 8] = (118, 70, 44)
    # out of white, and at the end into the dark
    w = (1 - ramp(f0 + 6, f0 + 50))[f0:f1, None]
    s.pal[f0:f1, 1:14] = s.pal[f0:f1, 1:14] * (1 - w[..., None]) + 255 * w[..., None]
    s.pal[f0:f1, 0] = 255 * w
    stage[f0:f1] = 1 - ramp(f1 - 90, f1 - 6)[f0:f1]
    # the greeting, letter by letter with the tune
    X, Y, WW, HH = 142, 12, 178, 88
    ti = big_title([("Merry", 34), ("Christmas", 38)], 0, WW, HH)
    under = pic[Y:Y + HH, X:X + WW]
    both = np.where(ti > 0, ti, under).astype(np.uint8)
    cols = 16
    step = WW // cols // 2 * 2
    k = 0
    for half, start in ((slice(0, 40), 250), (slice(40, HH), 440)):
        for i in range(0, WW, step):
            w_ = min(step, WW - i)
            s.patch(f0 + start + i // step * 6, X + i, Y + half.start, s.patch_data(both[half, i:i + w_]))
    # 2026 in the houses' snow would be small: it goes where the words were, in the second song
    t2 = big_title([("Happy", 34), ("2027", 44)], 0, WW, HH)
    b2 = np.where(t2 > 0, t2, under).astype(np.uint8)
    b3 = np.where((q := big_title([("Christmas", 36), ("2026", 44)], 0, WW, HH)) > 0, q, under).astype(np.uint8)
    for new, start in ((b3, 1010), (b2, 1920 + 480), (both, 1920 + 1200)):
        for i in range(0, WW, step):
            s.patch(f0 + start + i // step * 2, X + i, Y, s.patch_data(new[:, i:i + min(step, WW - i)]))
    words = ["To everyone who ever typed RUN,", "to those who carried a computer home through the snow,", "to those who typed in listings until bedtime,",
             "to those who put the box away with care,", "and to those who went back up for it:", "a very merry Christmas.",
             "Eight SIDs, twenty-four voices, seven channels of samples,", "sixteen colours, chosen again fifty times a second,", "and one 6502, a little faster than you remember.",
             "Carols by Gruber, Leontovych, Pierpont, Mason, and that great composer, Traditional.", "Made with Claude, for Christmas 2026.", "Keep something in the attic."]
    a = f0 + 130
    L = (f1 - 130 - a) // len(words)
    for w_ in words:
        say(w_, a, a + L - 14)
        a += L
    END["bursts"] = [(f0 + at, i) for at, i in bursts]


# ================================================================ and READY.
def coda():
    f0, f1 = C["wish"] + 1860 + 340, N
    im = basic.boot(2, 1)
    s.part(N - 1, "part_scene.asm", s.scene(s.picture(im)))
    screen_colours(f0, f1)
    stage[f0:f1] = window(f0 + 8, f1 - 12, 60, 70)[f0:f1]
    blinker(im, f0 + 12, f1 - 8, 0, 6, 2)


# ================================================================ the lights in the case
def lights():
    """84 lamps: 0-29 the lower front, 30-59 the upper front, 60-83 under the keys."""
    M = N // 4 + 1
    f = np.arange(M) * 4.0
    pos = np.concatenate([np.linspace(0, 1, 30), np.linspace(0, 1, 30), np.linspace(0, 1, 24)])
    bank = np.repeat([0, 1, 2], [30, 30, 24])
    L = np.zeros((M, 84, 3))
    sec = lambda a, b: slice(int(np.ceil(a / 4)), int(np.ceil(b / 4)))
    hsv = lambda h, sa, v: np.stack(np.broadcast_arrays(*[np.asarray(q, float) for q in _hsv(h, sa, v)]), -1)

    def _hsv(h, sa, v):
        h = np.asarray(h, float) % 1 * 6
        i = np.floor(h); g = h - i
        a, b, c = v * (1 - sa), v * (1 - sa * g), v * (1 - sa * (1 - g))
        i = i.astype(int) % 6
        ch = lambda *o: np.choose(i, [np.broadcast_to(q, np.broadcast(h, v).shape) for q in o])
        return ch(v, b, a, a, c, v), ch(c, v, v, b, a, a), ch(a, a, c, v, v, b)
    r = np.random.default_rng(11)
    ph = r.uniform(0, 6.28, 84); sp = r.uniform(.02, .07, 84)
    twinkle = (.5 + .5 * np.sin(f[:, None] * sp[None] + ph[None])) ** 4
    col = lambda c: np.array(c, float)[None, None]
    q = sec(C["prologue"], C["house"]); L[q] = col((0, 6, 30)) + twinkle[q][..., None] * col((130, 160, 255))
    q = sec(C["house"], C["room"])
    x = twinkle[q][..., None] * col((90, 110, 170)) + col((0, 6, 26))
    w = np.exp(-((pos - .72) / .10) ** 2)[None, :, None] * (bank == 1)[None, :, None]
    L[q] = x * .7 + w * col((255, 150, 30))
    q = sec(C["room"], C["tv"])
    fl = np.stack([flicker(M, 40 + i, .9, .5) for i in range(6)], 1)[:, (pos * 5.99).astype(int)]
    kk = np.array([(255, 30, 10), (20, 200, 30), (20, 60, 255), (255, 140, 20)], float)[np.arange(84) % 4]
    on = .5 + .5 * np.sin(f[:, None] * .065 + np.arange(84)[None] % 4 * 1.57)
    L[q] = np.where((bank == 1)[None, :, None], kk[None] * on[q][..., None], fl[q][..., None] * col((210, 70, 8)))
    q = sec(C["tv"], C["tv"] + 296); L[q] = col((36, 40, 150)) * (.4 + .6 * ramp(C["tv"] + 26, C["tv"] + 90, f[q]))[:, None, None] * (f[q] > C["tv"] + 26)[:, None, None]
    q = sec(C["tv"] + 296, C["tunnel"]); sw = ramp(C["tunnel"] - 170, C["tunnel"], f[q])[:, None]
    L[q] = col((50, 48, 190)) * (1 - sw[..., None]) + hsv(pos[None] + f[q][:, None] * .01, .9, 255.0 * sw) * 1.0
    q = sec(C["tunnel"], C["years"])
    b = (f[q] - C["tunnel"]) / 20.0
    head = ((b[:, None] * .5 + np.where(bank == 1, .5, 0)[None] - np.where(bank == 2, 1 - pos, pos)[None]) % 1)
    L[q] = hsv(pos[None] * .5 + b[:, None] * .06 + bank[None] * .2, .92, 40 + 215 * np.exp(-head * 5) * (.6 + .4 * np.exp(-(b % 1) * 4))[:, None])
    q = sec(C["years"], C["attic"])
    y0, ws, nt, late = END["year"]
    i = np.clip((f[q] - y0).astype(int), 0, len(ws) - 1)
    pc = np.array([(120, 150, 255), (255, 90, 150), (70, 220, 40), (255, 90, 10)], float)
    L[q] = ((ws[i] @ pc) * (1 - nt[i])[:, None] + np.array([40, 60, 160]) * (nt[i] * (1 - .9 * late[i]))[:, None])[:, None] * (.55 + .45 * np.sin(pos[None] * 9 - f[q][:, None] * .10))[..., None]
    q = sec(C["attic"], C["flight"])
    moon = np.exp(-((pos - .5) / .22) ** 2)[None, :, None]
    L[q] = moon * col((16, 26, 66)) * (.7 + .3 * np.sin(f[q] * .012))[:, None, None]
    u = (f[q] - C["star"]) / 50.0
    streak = np.exp(-np.maximum((1 - pos)[None] * -1 + u[:, None], 0) * 4) * (u[:, None] > (1 - pos)[None]) * (u < 3)[:, None]
    L[q] += streak[..., None] * col((220, 235, 255))
    q = sec(C["flight"], C["door"])
    z = f[q][:, None]
    au = .5 + .5 * np.sin(pos[None] * 7 + z * .021 + bank[None]) * np.sin(pos[None] * 3 - z * .013)
    L[q] = hsv(.40 + .14 * np.sin(z * .004 + pos[None] * 2) + np.where(z > C["flight"] + 1728, .35, 0) * ramp(C["flight"] + 1728, C["flight"] + 1850, z), .85, 210 * au ** 1.6)
    pu = END["pulse"][np.clip((f[q] - C["flight"]).astype(int), 0, len(END["pulse"]) - 1)]
    L[q] += pu[:, None, None] * twinkle[q][..., None] * col((255, 240, 200)) * .8
    q = sec(C["door"], C["type"])
    h = END["hall"][np.clip((f[q] - C["door"]).astype(int), 0, len(END["hall"]) - 1)][:, None]
    L[q] = (np.clip(h * 1.6 - pos[None], 0, 1) * (.92 + .08 * np.sin(f[q][:, None] * .1)))[..., None] * col((255, 140, 36)) + moon * col((12, 20, 50))
    q = sec(C["type"], C["run"]); L[q] = col((44, 44, 175)) * (.15 + .85 * ramp(C["type"] + 26, C["type"] + 90, f[q]))[:, None, None]
    q = sec(C["run"], C["joy"]); u = ramp(C["run"], C["run"] + 90, f[q])[:, None, None]
    L[q] = col((44, 44, 175)) * (1 - u) + hsv(-pos[None] * 1.2 + bank[None] * .15 + (f[q][:, None] - C["run"]) / 96, .85, 255.0) * u
    q = sec(C["joy"], N)
    e = C["wish"] + 1860
    b = np.where(f[q] < C["wish"], (f[q] - C["joy"]) / 24, (f[q] - C["wish"]) / 20)
    k = (np.arange(84)[None] + np.floor(b)[:, None].astype(int)) % 4
    fest = np.array([(255, 24, 10), (10, 210, 30), (255, 150, 20), (240, 240, 255)], float)[k]
    L[q] = fest * (.35 + .65 * np.exp(-(b % 1) * 2.2))[:, None, None]
    for at, i in END["bursts"]:
        g = (f - at) / 50.0
        c = np.array([(255, 60, 40), (60, 230, 90), (80, 120, 255), (255, 190, 70)], float)[(i * 3 + i // 4) % 4]
        cx = r.uniform(.15, .85)
        ring = np.exp(-((np.abs(pos[None] - cx) - g[:, None] * .5) / .09) ** 2) * np.exp(-np.maximum(g, 0) * 2.2)[:, None] * ((g >= 0) & (g < 3))[:, None]
        L += ring[..., None] * c[None, None] * .9
    q = sec(e, N); L[q] *= (1 - ramp(e + 60, e + 330, f[q]))[:, None, None]
    L[q] += col((44, 44, 170)) * (window(e + 340, N - 12, 60, 70)[np.minimum(f[q].astype(int), N - 1)])[:, None, None] * .7
    s.led[:] = np.clip(L, 0, 255)


for part in (prologue, house86, livingroom, tv86, dream, years, attic, dreamflight, door, ready, celebration, coda):
    part()
lights()
# captions, flash, fades
s.pal *= stage[:, None, None]
op, w = END["flash"]
s.pal[:] = s.pal * (1 - w[:, None, None]) + 255 * w[:, None, None]
mine = np.ones(N, bool)
for a, b in ((C["tv"] + 296, C["tunnel"]), (C["type"] + 296, C["joy"]), (C["wish"] + 1860 + 340, N)):
    mine[a:b] = False                                      # full BASIC screens use 14 and 15 themselves, or not at all
s.pal[mine, 14] = (capc * capa[:, None] * .46)[mine]
s.pal[mine, 15] = (capc * capa[:, None])[mine]
s.lines[mine & (capa <= .001)] = 168
s.lines[~mine] = 200

a = p.sid_frames()
b, played = p.sampler_frames(s)
# What does not fit into one frame's list is played one frame (20 ms) later: whole voices only, the
# pads first. Samples, volumes and filters always go in time.
CAP, late = 127, 0                                       # the engine fetches one page: count + 127 pairs
carry = []


def voice(r_):
    return -1 if r_ & 31 >= 21 else r_ >> 5 << 2 | (r_ & 31) // 7


for i in range(N):
    ev, rest = list(carry), []
    ev += b[i] + [q for q in a[i] if voice(q[0]) < 0]
    waits = {voice(q[0]) for q in carry}
    groups = {}
    for q in a[i]:
        if voice(q[0]) >= 0:
            groups.setdefault(voice(q[0]), []).append(q)
    for k, g in sorted(groups.items(), key=lambda q: (q[0] not in waits, q[0])):
        if len(ev) + len(g) > CAP:
            rest += g
        else:
            ev += g
    assert len(ev) <= CAP, (i, len(ev))
    carry = rest; late += bool(rest)
    s.ev[i] = [(r_, v & 255) for r_, v in ev]
assert not carry
print("frames with sound put off:", late)
first = int(sys.argv[1]) if len(sys.argv) > 1 else 0
s.build(first)
with open(B("events.bin"), "wb") as f:
    for i, l in enumerate(s.ev):
        for r_, v in l:
            f.write(struct.pack("<IBB", i, r_, v))
with open(B("samples.bin"), "wb") as f:
    f.write(struct.pack("<I", len(s.samples)))
    for r_, rate, d, loop in s.samples:
        f.write(r_ + struct.pack("<I", len(d)) + d.tobytes())
print({k: v for k, v in C.items()})
if not first:                                              # a build that starts in the middle is for development only
    from release import release
    print("release in", release(N))
