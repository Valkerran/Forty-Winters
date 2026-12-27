"""Scene 5: the attic, forty winters later; with --door, scene 7: someone opens it."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
DOOR = "--door" in sys.argv
R = random.Random(21)
s = reset(320)
rafter = wood("rafter", (0.13, 0.07, 0.04), (0.22, 0.13, 0.07), (8, 8, 1), .8)
plank = wood("plank", (0.13, 0.075, 0.045), (0.20, 0.12, 0.07), (9, 1, 9), .85)
floor = wood("floor", (0.14, 0.08, 0.045), (0.24, 0.14, 0.08), (9, 1, 1), 0.6)
card = mat("card", (.42, .27, .14), .85, color2=(.36, .23, .12), nscale=3)
tape = mat("ptape", (.60, .46, .28), .5)
trunkm = wood("trunk", (0.12, 0.06, 0.035), (0.20, 0.10, 0.055), (1, 8, 8), .5)
brass = mat("brass", (.70, .45, .14), .3, .9)
dark = mat("dark", (0.018, 0.017, 0.018), .6)
nightm = mat("night", (0.10, 0.18, 0.42), 0.2, emit=0.001, base=(.01, .015, .03))
sheet = mat("sheet", (.58, .57, .55), .95)
red, green, blue, gold = mat("red", (.48, .03, .03), .6), mat("green", (.05, .20, .08), .7), mat("blue", (.05, .12, .36), .6), mat("gold", (.80, .52, .14), .3, .8)
cream = mat("cream", (.68, .58, .42), .7)
warm = mat("warmsky", (1, .58, .24), .5, emit=.001, base=(.3, .2, .1))
hairm, hair3 = mat("hair2", (.16, .12, .10), .7, bump=.8, bump_scale=30), mat("hair3", (.30, .14, .05), .7, bump=.8, bump_scale=30)
skin = mat("skin", (0.62, 0.36, 0.24), 0.6)
jumper, dress, jeans = mat("jumper", (0.40, 0.05, 0.05), 0.95), mat("dress", (0.62, 0.43, 0.12), 0.9), mat("jeans", (0.05, 0.08, 0.17), 0.9)

# the room: a tent of planks and rafters, the gable wall with a round window at the back
DX = -1.30                                    # door in the gable wall, on the left
wy = 3.2
def wallbox(x0, x1, z0, z1):
    n = max(1, round((x1 - x0) / .24))
    for i in range(n):
        w = (x1 - x0) / n
        box((w + .002, .06, z1 - z0), (x0 + w * (i + .5), wy + .03 + R.uniform(-.010, .010), (z0 + z1) / 2), plank)
        box((.012, .02, z1 - z0), (x0 + w * i, wy - .012, (z0 + z1) / 2), dark)
wx, wz, wr = 1.02, 2.02, .52
# wall with openings
box((9, .02, 5), (0, wy + .12, 2.0), dark) if 0 else None
wallbox(-4, DX - .45, 0, 3.6); wallbox(DX + .45, wx - wr, 0, 3.6); wallbox(wx + wr, 4, 0, 3.6)
wallbox(DX - .45, DX + .45, 1.95, 3.6); wallbox(wx - wr, wx + wr, 0, wz - wr * .92); wallbox(wx - wr, wx + wr, wz + wr * .92, 3.6)
# corners of the round window
for a0 in range(4):
    n = 10
    v = [(wx + (1 if a0 in (0, 3) else -1) * (wr + .02), wy, wz + (1 if a0 < 2 else -1) * (wr + .02))]
    v += [(wx + math.cos(a0 * math.pi/2 + i / n * math.pi/2) * wr, wy, wz + math.sin(a0 * math.pi/2 + i / n * math.pi/2) * wr) for i in range(n + 1)]
    mesh("corner", v, [(0, i + 1, i + 2) for i in range(n)], plank)
torus(wr, .055, (wx, wy - .02, wz), rafter, (math.pi/2, 0, 0))
box((.045, .05, wr * 2), (wx, wy - .01, wz), rafter); box((wr * 2, .05, .045), (wx, wy - .01, wz), rafter)
skyp = box((9, .02, 6), (0, wy + 2.4, 2.4), nightm)
box((9, 9, .1), (0, 0, -.05), floor)
for i in range(40):
    box((.012, 9, .004), (-4.4 + i * .225, 0, .001), dark)
slope = .80
BX, BZ = 3.45, .72
for sg in (-1, 1):
    for i in range(22):
        t = .1 + i * .24
        box((.03 + .012 * (i % 2), 8.6, .245), (sg * (BX - math.sin(slope) * t), .0, BZ + math.cos(slope) * t), plank, (0, -sg * slope, 0))
    for y in (-1.6, -.4, .8, 2.0, 3.05):
        t = 2.4
        box((.14, .13, 5.2), (sg * (BX - .10 - math.sin(slope) * t), y, BZ - .02 + math.cos(slope) * t), rafter, (0, -sg * slope, 0))
for sg in (-1, 1):
    box((.05, 8.6, 1.0), (sg * (BX - .05), 0, .4), plank)
for y in (.8, 3.0):
    box((2.6, .13, .15), (0, y, 3.05), rafter)
torn = cyl(.018, .5, (.0, .8, 2.78), dark); bulb0 = ball(.055, (0, .8, 2.50), mat("deadbulb", (.4, .4, .38), .1, .2), (1, 1, 1.25))
# a cobweb
wb = mat("web", (.55, .58, .65), .9)
for r_ in (.16, .28, .40):
    tube([(-2.30 + r_ * math.cos(a), 1.95, 2.02 - r_ * math.sin(a)) for a in (0, .4, .8, 1.2, 1.57)], .003, wb)

def carton(x, y, z, w, d, h, r, open_=False):
    c, sn = math.cos(r), math.sin(r)
    if not open_:
        box((w, d, h), (x, y, z + h / 2), card, (0, 0, r), .01)
        box((.06, d * 1.01, h * 1.004), (x, y, z + h / 2), tape, (0, 0, r))
        return
    for lx, ly, lw, ld in ((0, d / 2, w, .012), (0, -d / 2, w, .012), (w / 2, 0, .012, d), (-w / 2, 0, .012, d)):
        box((lw, ld, h), (x + lx * c - ly * sn, y + lx * sn + ly * c, z + h / 2), card, (0, 0, r))
    for sg in (-1, 1):
        ly = sg * (d / 2 + .09)
        o = box((w, .20, .010), (x - ly * sn, y + ly * c, z + h - .03), card, (sg * .5 * -1, 0, r))
        lx = sg * (w / 2 + .09)
        box((.20, d, .010), (x + lx * c, y + lx * sn, z + h - .03), card, (0, sg * .5, r))

# the box in the moonlight, and what is in it
bx, by = .50, .55
carton(bx, by, 0, .86, .62, .40, .16, True)
inner = box((.80, .56, .30), (bx, by, .15), cream, (0, 0, .16))
bb = breadbin((bx - .01, by - .06, .40), .16, 1.95, breadbin_mats()); bb.rotation_euler = (.34, .0, .17)
tube([(bx + .30, by - .28, .40), (bx + .47, by - .42, .20), (bx + .60, by - .50, .02), (bx + .85, by - .42, .015), (bx + 1.0, by - .60, .015)], .010, dark)
# old friends: rocking horse, bear, trunk, sheeted chair, boxes, tree in its box, skis
carton(2.10, 1.95, 0, .9, .75, .62, -.15); carton(2.02, 2.05, .62, .66, .6, .42, .12); carton(2.45, 1.2, 0, .6, .6, .46, .35); carton(1.98, 2.0, 1.04, .42, .42, .28, -.3)
box((1.25, .66, .55), (.02, 2.55, .28), trunkm, (0, 0, .06), .02)
o = cyl(.33, 1.25, (.02, 2.55, .55), trunkm, (0, math.pi / 2, .06), verts=40); o.scale = (1, 1, 1)
for x in (-.48, .48):
    c = torus(.335, .018, (.02 + x, 2.55 + x * .06, .55), brass, (0, math.pi / 2, .06))
box((.12, .02, .14), (.02, 2.205, .53), brass)
# bear on the trunk
fur = mat("fur", (.36, .20, .09), .95, bump=.6, bump_scale=60)
bz = .90
bear0 = set(bpy.data.objects)
blob([("s", (-.35, 2.32, bz + .13), (.12, .10, .14)), ("s", (-.35, 2.29, bz + .33), (.10, .09, .095)), ("s", (-.43, 2.30, bz + .41), (.035, .02, .035)), ("s", (-.27, 2.30, bz + .41), (.035, .02, .035)),
      ("s", (-.35, 2.20, bz + .31), (.045, .04, .038)), ("c", (-.45, 2.30, bz + .20), (-.49, 2.20, bz + .08), .038, .035), ("c", (-.25, 2.30, bz + .20), (-.21, 2.20, bz + .08), .038, .035),
      ("c", (-.41, 2.28, bz + .04), (-.45, 2.10, bz + .03), .048, .042), ("c", (-.29, 2.28, bz + .04), (-.25, 2.10, bz + .03), .048, .042)], fur, "bear", .010, 3)
for x in (-.385, -.315):
    ball(.012, (x, 2.205, bz + .355), dark, sub=2)
torus(.075, .018, (-.35, 2.30, bz + .245), red)
for o in [o for o in bpy.data.objects if o not in bear0]:
    o.location.x += .12; o.location.y += .15
# rocking horse on the left
hx, hy = -1.98, 1.35
wd = mat("horse", (.62, .52, .38), .6)
blob([("s", (hx, hy, .62), (.28, .11, .125)), ("c", (hx + .22, hy, .68), (hx + .36, hy, .93), .085, .062), ("c", (hx + .35, hy, .95), (hx + .50, hy, .86), .062, .040),
      ("c", (hx + .20, hy - .07, .58), (hx + .30, hy - .10, .16), .042, .028), ("c", (hx + .20, hy + .07, .58), (hx + .30, hy + .10, .16), .042, .028),
      ("c", (hx - .20, hy - .07, .58), (hx - .30, hy - .10, .16), .042, .028), ("c", (hx - .20, hy + .07, .58), (hx - .30, hy + .10, .16), .042, .028)], wd, "horse", .012, 4)
blob([("c", (hx + .20, hy, .80), (hx + .33, hy, 1.02), .045, .040), ("c", (hx - .27, hy, .66), (hx - .40, hy, .42), .040, .022)], dark, "mane", .010, 2)
for sg in (-1, 1):
    tube([(hx + math.sin(a) * 1.05, hy + sg * .12, 1.17 - math.cos(a) * 1.05) for a in [-.55 + i * .11 for i in range(11)]], .024, red)
box((.20, .24, .05), (hx - .02, hy, .75), red, bevel=.02)
# skis
for x in (2.55, 2.68):
    box((.075, .02, 1.75), (x, 2.75, .90), blue, (0, -.10, 0))
if not DOOR:
    dr = box((.92, .05, 1.99), (DX, wy + .02, .98), plank)
    for z in (.35, 1.55):
        box((.80, .03, .12), (DX, wy - .02, z), rafter)
    ball(.035, (DX + .34, wy - .04, .95), brass)
else:
    o = box((.88, .05, 1.92), (DX - .45 - .30, wy - .38, .97), plank, (0, 0, 1.05))
    # the landing: warm light, and two people in it
    box((3.2, .02, 3.2), (DX + .2, wy + 1.9, 1.2), warm)
    person((DX - .12, wy - .05, 0), 1.74, jumper, jeans, hairm, skin, "stand", math.pi - .5, arms=(((-.17, .02, .60), (-.12, .14, .50)), ((.16, .02, .62), (.18, .04, .47))))
    person((DX + .22, wy - .42, 0), 1.14, dress, jeans, hair3, skin, "stand", math.pi - .95, arms=(((-.16, .05, .60), (-.13, .22, .62)), ((.15, .02, .58), (.16, .05, .45))), long_hair=True)
for x in (-.47, .47):
    box((.09, .10, 2.0), (DX + x, wy - .02, 1.0), rafter)
box((1.04, .10, .09), (DX, wy - .02, 1.99), rafter)

moon = light("SPOT", (wx + .02, wy - .12, wz + .05), 330, (.50, .66, 1), .05, (bx, by - .10, .2), "LGT_Key_Moonbeam", .62, .35)
skl = light("AREA", (wx, wy - .10, wz), 9, (.35, .52, 1), .9, (0, 0, .6), "LGT_Fill_Window")
rim = light("AREA", (-.4, -1.2, 2.2), 5, (.5, .66, 1), .5, (bx, by, .4), "LGT_Kick_Moon")
fill = light("AREA", (.5, -3.4, 2.4), 26, (.34, .42, .85), 3, (0, 1.6, .6), "LGT_Fill_Soft")
hall = light("AREA", (DX, wy + 1.0, 1.25), 190, (1, .56, .22), 1.0, (bx - .1, by - .3, .1), "LGT_Key_Landing")
hall2 = light("POINT", (DX + .1, wy - .9, 1.75), 12, (1, .56, .22), .2)
lamp = light("AREA", (-1.2, -2.6, 2.1), 40, (1, .60, .28), 1.0, (.3, 1.4, .5), "LGT_Kick_Warm")
camera((.10, -3.35, 1.42), (.02, 1.6, 1.06), 26)
json.dump([*pixel((wx - wr, wy, wz + wr)), *pixel((wx + wr, wy, wz - wr)), *pixel((bx, by - .1, .1))], open(os.path.join(OUT, "attic.json"), "w"))
passes("door" if DOOR else "attic", {
    "moon": dict(lights=[moon, skl, rim], hide=[skyp]),
    "sky": dict(lights=[], emit={nightm: 1.0}),
    "fill": dict(lights=[fill], world=lambda: world((.006, .008, .02))),
    **({"hall": dict(lights=[hall, hall2], emit={warm: 1.5}), "lamp": dict(lights=[lamp])} if DOOR else {})})
