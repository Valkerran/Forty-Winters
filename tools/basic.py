"""The computer's own screen: letters, the start-up text, and pushing in to it."""
import numpy as np

# 5 x 7 skeletons, drawn for this demo; every stroke is made two pixels wide
SK = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110", "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110", "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10011 10001 10001 01110", "H": "10001 10001 10001 11111 10001 10001 10001", "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100", "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001", "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000", "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01110 10001 10000 01110 00001 10001 01110", "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100", "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 11111", "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "01110 10001 00001 00110 00001 10001 01110", "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10001 10000 11110 10001 10001 01110", "7": "11111 10001 00010 00100 00100 00100 00100", "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 10001 01110", "*": "00000 01010 00100 11111 00100 01010 00000", ".": "00000 00000 00000 00000 00000 00100 00100",
    ",": "00000 00000 00000 00000 00100 00100 01000", ";": "00000 00000 00100 00000 00100 00100 01000", ":": "00000 00100 00000 00000 00000 00100 00000",
    '"': "01010 01010 01010 00000 00000 00000 00000", "'": "00100 00100 01000 00000 00000 00000 00000", "=": "00000 00000 11111 00000 11111 00000 00000",
    "(": "00010 00100 01000 01000 01000 00100 00010", ")": "01000 00100 00010 00010 00010 00100 01000", "!": "00100 00100 00100 00100 00000 00000 00100",
    "?": "01110 10001 00001 00110 00100 00000 00100", "-": "00000 00000 00000 11111 00000 00000 00000", " ": "00000 " * 7,
}


def glyph(c):
    g = np.zeros((8, 8), np.uint8)
    if c == "\x7f":                                        # the cursor
        return g + 1
    for y, r in enumerate(SK[c].split()):
        for x, b in enumerate(r):
            if b == "1":
                g[y, x + 1:x + 3] = 1
    return g


FONT = {c: glyph(c) for c in list(SK) + ["\x7f"]}


def X(col):
    """Where a letter cell begins in the picture. The 320 pixels of a picture are 325 wide on the
    screen and centred on the window, so the first and last 2.5 are hidden. Letters placed here
    come out where the real screen has them; every eighth cell is 7 pixels wide instead of 8
    (letters are 6 wide, so nothing of them is lost)."""
    return int(round(2.54 + 7.875 * col))


def put(img, col, row, text, fg, bg=None):
    for i, c in enumerate(text):
        y, x, w = row * 8, X(col + i), X(col + i + 1) - X(col + i)
        g = FONT[c][:, :w]
        img[y:y + 8, x:x + w] = np.where(g, fg, img[y:y + 8, x:x + w] if bg is None else bg)


def strip(img, col, n, row, cursor=None, fg=0):
    """Cells col to col+n of a row as a patch: (x, y, pixels), even columns. With a cursor in cell `cursor`."""
    im = img[row * 8:row * 8 + 8].copy()
    if cursor is not None and cursor < 40:
        im[:, X(cursor):X(cursor + 1)] = fg
    a, b = X(col) // 2 * 2, min(320, (X(min(col + n, 40)) + 1) // 2 * 2)
    return a, row * 8, im[:, a:b]


def boot(fg, bg, ready=True):
    im = np.full((200, 320), bg, np.uint8)
    put(im, 4, 1, "**** COMMODORE 64 BASIC V2 ****", fg)
    put(im, 1, 3, "64K RAM SYSTEM  38911 BASIC BYTES FREE", fg)
    if ready:
        put(im, 0, 5, "READY.", fg)
    return im


BX, BY = 5, 4                                              # the frame of the screen on the tube, in pixels


def ontube(basic, box, fg, bg, frame, under):
    """The BASIC screen as small as the television shows it: a patch for `box`."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    out = np.full((h, w), frame, np.uint8)
    iw, ih = w - 2 * BX, h - 2 * BY
    f = (basic > 0).astype(float)                          # here a screen is 0 and 1
    ys, xs = np.linspace(0, 200, ih + 1).astype(int), np.linspace(0, 320, iw + 1).astype(int)
    for y in range(ih):
        for x in range(iw):
            m = f[ys[y]:ys[y + 1], xs[x]:xs[x + 1]].mean()
            out[BY + y, BX + x] = fg if m > .20 else bg
    # round corners show what is behind them
    yy, xx = np.mgrid[0:h, 0:w] + .5
    r = 7
    dx, dy = np.maximum(r - np.minimum(xx, w - xx), 0), np.maximum(r - np.minimum(yy, h - yy), 0)
    return np.where(np.hypot(dx, dy) > r, under[y0:y1, x0:x1], out).astype(np.uint8)


def push_in(still, box, basic, fg, bg, frame, steps):
    """Pictures of the camera going to the television until its screen is everything."""
    x0, y0, x1, y1 = box
    inner = (x0 + BX, y0 + BY, x1 - BX, y1 - BY)
    out = []
    tube = ontube(basic, box, fg, bg, frame, still)
    base = still.copy(); base[y0:y1, x0:x1] = tube
    yy, xx = np.mgrid[0:200, 0:320] + .5
    for i in range(1, steps + 1):
        t = i / steps
        t = t * t * (3 - 2 * t)
        s = ((inner[2] - inner[0]) / 320) ** t                    # width of the window, evenly in ratio
        k = (1 - s) / (1 - (inner[2] - inner[0]) / 320)
        wx0, wy0 = inner[0] * k, inner[1] * k
        ww, wh = 320 + (inner[2] - inner[0] - 320) * k, 200 + (inner[3] - inner[1] - 200) * k
        sx, sy = wx0 + xx / 320 * ww, wy0 + yy / 200 * wh
        im = base[np.clip(sy, 0, 199).astype(int), np.clip(sx, 0, 319).astype(int)].copy()
        u = (sx - inner[0]) / (inner[2] - inner[0]) * 320; v = (sy - inner[1]) / (inner[3] - inner[1]) * 200
        on = (u >= 0) & (u < 320) & (v >= 0) & (v < 200)
        if ww < 200:                                       # near enough to read the letters themselves
            im[on] = np.where(basic[v[on].astype(int), u[on].astype(int)] > 0, fg, bg)
        out.append(im)
    return out


def fall_in(basic, bg, steps, dark=0):
    """The screen turns, twists and falls away from us, towards the cursor."""
    yy, xx = np.mgrid[0:200, 0:320] + .5
    cx, cy = 160, 84
    x, y = (xx - cx) * .9365, yy - cy
    r, a = np.hypot(x, y), np.arctan2(y, x)
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        z = (1 + 5 * t ** 2.2)
        tw = 2.6 * t ** 1.5 * np.exp(-r / 95) + 1.3 * t ** 2
        sr, sa = r * z ** (1 - .35 * np.exp(-r / 60)), a + tw
        sx, sy = cx + sr * np.cos(sa) / .9365, cy + sr * np.sin(sa)
        inside = (sx >= -160) & (sx < 480) & (sy >= -100) & (sy < 300)
        im = basic[sy.astype(int) % 200, sx.astype(int) % 320]
        im = np.where((sx >= 0) & (sx < 320) & (sy >= 0) & (sy < 200), im, np.where(((sx // 40 + sy // 40) % 2 == 0) & inside, bg, dark))
        im = np.where(r < 46 * t ** 2 * (1 + .2 * np.sin(a * 8 + t * 9)), dark, im)
        out.append(im.astype(np.uint8))
    return out
