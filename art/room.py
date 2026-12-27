"""Scene 2: the living room on Christmas Eve 1986. --box: the present is open."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
OPEN = "--open" in sys.argv
R = random.Random(11)
s = reset(256)
wallm = mat("wall", (0.30, 0.17, 0.12), 0.85, color2=(0.27, 0.15, 0.105), nscale=2)
wains = wood("wains", (0.16, 0.08, 0.045), (0.22, 0.115, 0.065), (6, 6, 1))
floor = wood("floor", (0.17, 0.085, 0.04), (0.28, 0.145, 0.07), (1, 9, 1), 0.35)
rug = mat("rug", (0.32, 0.035, 0.03), 0.95, color2=(0.24, 0.025, 0.03), nscale=6)
rug2 = mat("rug2", (0.55, 0.42, 0.22), 0.95)
brick = mat("brick", (0.30, 0.11, 0.075), 0.9, color2=(0.20, 0.075, 0.055), nscale=5, bump=.4, bump_scale=30)
mortar = mat("mortar", (0.12, 0.10, 0.09), 0.95)
dark = mat("dark", (0.012, 0.010, 0.009), 0.95)
mantel = wood("mantel", (0.20, 0.10, 0.05), (0.30, 0.16, 0.08), (1, 10, 10), .4)
green = mat("green", (0.03, 0.12, 0.05), 0.8, color2=(0.05, 0.17, 0.07), nscale=8)
white = mat("white", (0.75, 0.73, 0.68), 0.6)
gold = mat("gold", (0.85, 0.52, 0.13), 0.25, 0.9)
red = mat("red", (0.50, 0.02, 0.02), 0.35)
blue = mat("blue", (0.03, 0.10, 0.42), 0.4)
teal = mat("teal", (0.03, 0.28, 0.26), 0.5)
cream = mat("cream", (0.75, 0.62, 0.42), 0.6)
night = mat("night", (0.10, 0.18, 0.42), 0.2, emit=0.001, base=(.01, .015, .03))
flame = mat("flame", (1.0, 0.36, 0.05), 0.5, emit=0.001, base=(.02, .01, .01))
ember = mat("ember", (1.0, 0.16, 0.02), 0.8, emit=0.001, base=(.03, .02, .02))
candle = mat("candle", (1.0, 0.62, 0.22), 0.5, emit=0.001, base=(.5, .4, .3))
bulbs = [mat(f"bulb{i}", c, 0.4, emit=0.001) for i, c in enumerate([(1, .05, .03), (.05, .9, .1), (.08, .25, 1), (1, .55, .05)])]
star = mat("star", (1, .72, .22), .3, emit=0.001, base=(.8, .55, .15))
pyj = mat("pyj", (0.13, 0.27, 0.55), 0.9, color2=(0.16, 0.32, 0.62), nscale=3)
hairm = mat("hair", (0.12, 0.055, 0.025), 0.7, bump=.8, bump_scale=30)
skin = mat("skin", (0.62, 0.36, 0.24), 0.6)
sofa = mat("sofa", (0.10, 0.16, 0.11), 0.95, bump=.3, bump_scale=40)
glow = mat("glow", (0.45, 0.70, 1.0), .5, emit=0.001, base=(.5, .5, .5))
leaf = mat("print", (0.45, 0.5, 0.55), .5)

box((9, 7, .1), (0, 0, -.05), floor)
box((9, .1, 4), (0, 3, 2), wallm)
box((.1, 7, 4), (-4.3, 0, 2), wallm)
box((.1, 7, 4), (4.3, 0, 2), wallm)
box((9, .06, .95), (0, 2.94, .47), wains)
box((9, .10, .06), (0, 2.92, .97), wains)
for i in range(30):
    box((.03, .05, .85), (-4.3 + i * .3, 2.90, .46), wains)
box((9, .12, .14), (0, 2.92, .07), wains)
# rug: rings
for i, (r, m) in enumerate(((1.75, rug), (1.60, rug2), (1.52, rug), (1.05, rug2), (0.99, rug))):
    o = cyl(r, .012, (-.05, .55, .006 + i * .004), m, verts=64); o.scale = (1.25, .8, 1)

# fireplace, left of the middle
fx = -1.75
box((2.0, .55, 2.6 + 1.6), (fx, 2.72, 2.1), mortar)
def bricks(x0, x1, z0, z1, y, skipx=None, skipz=0):
    r = 0
    z = z0
    while z < z1:
        x = x0 - (.13 if r % 2 else 0)
        while x < x1:
            xa, xb = max(x, x0), min(x + .25, x1)
            if xb - xa > .04 and not (skipx and z < skipz and xb > skipx[0] and xa < skipx[1]):
                box((xb - xa - .018, .05, .082), ((xa + xb) / 2, y + R.uniform(-.008, .008), z + .045), brick, bevel=.006)
            x += .25
        z += .10; r += 1
bricks(fx - 1.0, fx + 1.0, 0, 1.36, 2.43, (fx - .62, fx + .62), .95)
soot = mat("soot", (0.05, 0.03, 0.022), 0.95, bump=.3, bump_scale=30)
box((1.24, .04, .95), (fx, 2.94, .475), soot)
box((1.24, .5, .04), (fx, 2.70, .08), soot)
# arch lining and hearth
box((2.3, .9, .07), (fx, 2.15, .035), mortar)
box((2.35, .62, .10), (fx, 2.40, 1.42), mantel, bevel=.02)
box((2.15, .50, .08), (fx, 2.45, 1.33), mantel, bevel=.02)
# cut the firebox open: build it as dark walls instead of a solid block
for o in list(bpy.data.objects):
    if o.name.startswith("Cube") and o.dimensions.x > 1.9 and o.dimensions.z > 4 and abs(o.location.x - fx) < .01:
        bpy.data.objects.remove(o)
for x in (-.81, .81):
    box((.38, .55, 1.36), (fx + x, 2.72, .68), mortar)
box((2.0, .55, .42), (fx, 2.72, 1.16), mortar)
box((1.7, .45, 2.6), (fx, 2.78, 2.7), mortar)
bricks(fx - .85, fx + .85, 1.5, 4.0, 2.55)
for i, (x, a, z) in enumerate(((-.12, .15, .14), (.14, -.2, .15), (0, .5, .27))):
    cyl(.065, .75, (fx + x * .3, 2.52 + .10 * i, z), ember if i == 2 else dark, (math.pi / 2, 0, 1.57 + a), verts=14)
fl = []
for i in range(9):
    x = -.30 + .075 * i
    h_ = .30 + .28 * math.exp(-(x / .17) ** 2) * R.uniform(.8, 1.2)
    fl.append(cyl(.075, h_, (fx + x, 2.60 + R.uniform(-.05, .05), .20 + h_ / 2), flame, (R.uniform(-.1, .1), R.uniform(-.18, .18), 0), r2=.0, verts=12))
for x in (-.35, .35):
    cyl(.018, .34, (fx + x, 2.36, .20), gold); ball(.035, (fx + x, 2.36, .39), gold)
# mantelpiece: candles, garland, stockings, clock
for x, h_ in ((-.95, .26), (-.80, .17), (.92, .22)):
    cyl(.035, h_, (fx + x, 2.38, 1.47 + h_ / 2), cream)
    ball(.022, (fx + x, 2.38, 1.51 + h_), candle, (1, 1, 1.9))
cyl(.17, .08, (fx, 2.42, 1.68), mantel, (math.pi/2, 0, 0)); cyl(.135, .09, (fx, 2.41, 1.68), white, (math.pi/2, 0, 0))
box((.42, .10, .08), (fx, 2.42, 1.51), mantel)
for a, l_ in ((-.35, .09), (-2.6, .07)):
    box((.014, .012, l_), (fx + math.sin(a) * l_ / 2, 2.355, 1.68 + math.cos(a) * l_ / 2), dark, (0, a, 0))
gp_ = []
for i in range(60):
    t = i / 59
    x = fx - 1.15 + 2.3 * t
    z = 1.38 - .13 * abs(math.sin(t * math.pi * 3))
    for _ in range(3):
        ball(.055, (x + R.uniform(-.03, .03), 2.10 + R.uniform(-.03, .03), z + R.uniform(-.03, .03)), green, (1, 1, .7), sub=1)
    if i % 5 == 2:
        ball(.026, (x, 2.03, z), bulbs[(i // 5) % 4], sub=2)
for x, m in ((-.55, red), (0, teal), (.55, red)):
    blob([("c", (fx + x, 2.08, 1.20), (fx + x, 2.08, .92), .075, .07), ("c", (fx + x, 2.08, .92), (fx + x + .13, 2.06, .87), .07, .055)], m, "stocking", .012, 4)
    cyl(.088, .085, (fx + x, 2.08, 1.22), white)

# window, right of the tree
wx = .55
box((1.15, .10, 1.45), (wx, 2.93, 1.95), white)
box((.98, .06, 1.28), (wx, 2.89, 1.95), night)
for x in (-.165, .165):
    box((.035, .06, 1.28), (wx + x, 2.86, 1.95), white)
for z in (1.72, 2.16):
    box((.98, .06, .035), (wx, 2.86, z), white)
box((1.3, .22, .06), (wx, 2.84, 1.22), white)
def curtain(x0, x1):
    v, f = [], []
    n = 40
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = 2.80 + .045 * math.sin(t * 26)
        v += [(x, y, 2.85), (x + (.05 if x0 < wx else -.05) * 0, y, 1.0)]
    mesh("curtain", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], red, True)
curtain(wx - .88, wx - .50); curtain(wx + .50, wx + .88)
cyl(.025, 2.0, (wx, 2.80, 2.87), gold, (0, math.pi/2, 0))

# the tree
tx, ty = 2.35, 1.75
pts = pine((tx, ty, .10), 2.75, green, None, 5, 9, density=1.25, r=1.02, trunk=mantel)
cyl(.20, .30, (tx, ty, .15), red, r2=.25)
k = 0
for i, (p, a, l) in enumerate(pts):
    if math.sin(a) > .35: continue
    q = (p[0] - math.cos(a) * .02, p[1] - math.sin(a) * .02, p[2] - .02)
    if (i * 5) % 7 < 3:
        ball(.030, q, bulbs[k % 4], sub=2); k += 1
    elif (i * 5) % 7 == 4:
        ball(.055, (q[0], q[1], q[2] - .06), (gold, red, blue)[i % 3], sub=3)
# star
v = []
for i in range(10):
    a = math.pi / 2 + i * math.pi / 5
    r_ = .17 if i % 2 == 0 else .07
    v.append((tx + math.cos(a) * r_, ty, 2.93 + math.sin(a) * r_))
v += [(tx, ty - .05, 2.93), (tx, ty + .05, 2.93)]
mesh("star", v, [(i, (i + 1) % 10, 10) for i in range(10)] + [((i + 1) % 10, i, 11) for i in range(10)], star)
# presents
gift((.55, .40, .32), (1.65, 1.05, .16), blue, gold, .25)
gift((.36, .36, .24), (1.72, 1.08, .44), cream, red, -.2)
gift((.42, .34, .42), (2.75, .95, .21), red, white, -.3)
gift((.60, .42, .22), (3.35, 1.15, .11), teal, gold, .5)
gift((.26, .26, .20), (2.22, .80, .10), gold, red, .7)

# the child, from behind, kneeling on the rug
cx, cy = -.10, -.15
kids0 = set(bpy.data.objects)
lean = .10 if not OPEN else .16
body = [("s", (cx, cy, .30), (.155, .14, .17)), ("c", (cx, cy + .01, .32), (cx, cy + .06 + lean, .60), .15, .135),
        ("c", (cx - .09, cy, .20), (cx - .15, cy + .34, .11), .095, .075), ("c", (cx + .09, cy, .20), (cx + .15, cy + .34, .11), .095, .075),
        ("c", (cx - .15, cy + .34, .09), (cx - .10, cy - .10, .07), .065, .055), ("c", (cx + .15, cy + .34, .09), (cx + .10, cy - .10, .07), .065, .055)]
sh = cy + .07 + lean
reach = .50 if not OPEN else .56
rz = .40 if not OPEN else .30
body += [("c", (cx - .13, sh, .60), (cx - .24, sh + .22, .44), .062, .052), ("c", (cx - .24, sh + .22, .44), (cx - .17, sh + reach, rz), .052, .043),
         ("c", (cx + .13, sh, .60), (cx + .24, sh + .22, .44), .062, .052), ("c", (cx + .24, sh + .22, .44), (cx + .17, sh + reach, rz), .052, .043)]
blob(body, pyj, "child", .014, 6)
for sg in (-1, 1):
    ball(.045, (cx + sg * .16, sh + reach + .03, rz), skin)
    blob([("c", (cx + sg * .10, cy - .10, .05), (cx + sg * .09, cy - .22, .045), .045, .038)], skin, "foot", .01, 3)
hz = .86
hy = sh + .05
ball(.125, (cx, hy, hz), skin, (1, 1.05, 1.12))
cyl(.05, .12, (cx, hy - .02, hz - .15), skin)
for sg in (-1, 1):
    ball(.030, (cx + sg * .125, hy + .005, hz - .01), skin, (.5, 1, 1.4))
blob([("s", (cx, hy - .025, hz + .035), (.140, .142, .135)), ("s", (cx + .03, hy - .07, hz - .03), (.11, .09, .10)), ("s", (cx - .05, hy + .03, hz + .12), (.075, .09, .05), (0, .4, 0)), ("s", (cx + .06, hy + .0, hz + .13), (.06, .08, .05), (0, -.5, 0))], hairm, "hair", .009, 2, .012)

cat0 = set(bpy.data.objects)
# a cat asleep by the fire
kx, ky = -2.55, 1.35
catm = mat("cat", (0.42, 0.20, 0.07), .9, color2=(.32, .14, .045), nscale=7)
blob([("s", (kx, ky, .11), (.20, .15, .11)), ("s", (kx + .15, ky - .10, .10), (.075, .07, .065)), ("c", (kx - .17, ky - .05, .06), (kx + .05, ky - .19, .045), .035, .022)], catm, "cat", .011, 3)
for e in (-.035, .035):
    cyl(.022, .05, (kx + .15 + e, ky - .10, .175), catm, r2=0, verts=8)

cats = set(bpy.data.objects) - cat0
# the present
bx, by = cx + .02, cy + 1.0
if not OPEN:
    gift((.62, .42, .26), (bx, by - .12, .15), cream, red, .08)
else:
    # torn paper, the open box and the computer in its light
    lidm = mat("card", (.50, .52, .58), .7)
    box((.60, .02, .24), (bx, by + .27, .13), lidm); box((.60, .02, .24), (bx, by - .03, .06), lidm).scale = (1, 1, .45)
    box((.02, .30, .24), (bx - .30, by + .12, .13), lidm); box((.02, .30, .24), (bx + .30, by + .12, .13), lidm)
    box((.60, .24, .015), (bx, by + .38, .27), lidm, (.7, 0, 0))
    ms = breadbin_mats()
    breadbin((bx, by + .06, .27), 0, 1.28, ms).rotation_euler = (.42, 0, .05)
    for i in range(12):
        a = R.uniform(0, 6.28)
        r_ = R.uniform(.45, .75)
        n = 6
        v = [(bx + math.cos(a) * r_ * 1.2 + R.uniform(-.13, .13), by - .1 + math.sin(a) * r_ * .7 + R.uniform(-.1, .1), .04 + R.uniform(0, .07)) for _ in range(n)]
        mesh("paper", v, [(0, 1, 2), (0, 2, 3), (2, 3, 4), (3, 4, 5)], red if i % 3 else gold)
    tube([(bx - .5, by - .25, .03), (bx - .3, by - .35, .06), (bx - .1, by - .28, .03), (bx + .2, by - .38, .05), (bx + .45, by - .22, .03)], .014, gold)

# turn the child and the present towards the tree, and nearer
grp = [o for o in bpy.data.objects if o not in kids0 and o not in cats and o.parent is None]
bpy.context.view_layer.update()
T = Matrix.Translation((-.34, -.62, 0)) @ Matrix.Rotation(math.radians(-58), 4, "Z") @ Matrix.Scale(1.22, 4) @ Matrix.Translation((-cx, -cy, 0))
for o in grp:
    o.matrix_world = T @ o.matrix_world
Tp = lambda *v: tuple(T @ Vector(v))
C64 = Tp(bx, by, .3)
fl_ = [o for o in fl]

# lights
fire = light("AREA", (fx, 2.30, .50), 46, (1, .36, .09), .55, (fx + .55, -1.5, .35), "LGT_Key_Fire")
fire2 = light("POINT", (fx, 2.42, .40), 9, (1, .34, .08), .12)
can = [light("POINT", (fx + x, 2.25, 1.80), 1.6, (1, .55, .2), .05) for x in (-.88, .92)]
tl = [light("POINT", (tx + x, ty - .95 + z * .22, z), e, c, .25) for x, z, e, c in ((-.8, .7, 7, (1, .30, .15)), (.75, 1.0, 6, (.25, 1, .35)), (-.45, 1.6, 6, (.25, .45, 1)), (.35, 2.2, 5, (1, .55, .15)))]
st = light("POINT", (tx, ty - .35, 2.9), 7, (1, .7, .3), .1)
moon = light("AREA", (wx, 2.70, 2.0), 26, (.35, .55, 1), 1.0, (wx - .5, -1.0, 0), "LGT_Fill_Window")
fill = light("AREA", (0, -3.3, 3.4), 14, (.32, .40, .85), 4, (0, 2, .5), "LGT_Fill_Night")
back = light("AREA", (2.6, -1.9, 2.2), 26, (1, .62, .30), 1.0, (-.2, -.3, .4), "LGT_Rim_Lamp")
glowl = light("AREA", Tp(bx, by - .02, .34), 9 if OPEN else .1, (.45, .70, 1), .40, Tp(cx, cy + .1, 1.0), "LGT_Glow_Box")
glowp = light("POINT", Tp(bx, by - .25, .60), 5 if OPEN else .1, (.50, .72, 1), .12)

camera((.42, -3.75, 1.40), (.16, 1.2, .98), 25.5)
passes("open" if OPEN else "gift", {
    "fire": dict(lights=[fire, fire2], emit={flame: 3.2, ember: 2.2}),
    "fill": dict(lights=[fill, moon], world=lambda: world((.006, .008, .02)), emit={night: 1.0}),
    "lamp": dict(lights=[back] + can, emit={candle: 4}),
    "tree": dict(lights=tl + [st], emit={**{b: 2.8 for b in bulbs}, star: 2.4}),
    "glow": dict(lights=[glowl, glowp]),
})
