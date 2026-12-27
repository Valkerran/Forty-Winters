"""The child in front of the television, 1986 (scene 3) and, with --attic, 2026 (scene 8)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
ATTIC = "--attic" in sys.argv
R = random.Random(7)
s = reset(256)
case = wood("tvcase", (0.16, 0.075, 0.035), (0.24, 0.12, 0.055), (1, 8, 8), .4)
dark = mat("dark", (0.018, 0.017, 0.018), .5)
knob = mat("knob", (0.55, 0.55, 0.56), .3, .8)
scr = mat("scr", (.42, .40, 1.0), .3, emit=.001, base=(.02, .025, .03))
table = wood("table", (0.20, 0.10, 0.05), (0.32, 0.17, 0.08), (1, 9, 9), .4)
pyj = mat("pyj", (0.13, 0.27, 0.55), 0.9, color2=(0.16, 0.32, 0.62), nscale=3)
hairm = mat("hair", (0.12, 0.055, 0.025), 0.7, bump=.8, bump_scale=30)
hair2 = mat("hair2", (0.24, 0.20, 0.17), 0.7, bump=.8, bump_scale=30)
hair3 = mat("hair3", (0.30, 0.14, 0.05), 0.7, bump=.8, bump_scale=30)
skin = mat("skin", (0.62, 0.36, 0.24), 0.6)
jumper = mat("jumper", (0.36, 0.05, 0.05), 0.95, bump=.5, bump_scale=60)
dress = mat("dress", (0.60, 0.42, 0.12), 0.9)
jeans = mat("jeans", (0.05, 0.08, 0.17), 0.9)
cord = mat("cord", (.015, .015, .015), .6)
floor = wood("floor", (0.17, 0.085, 0.04), (0.28, 0.145, 0.07), (1, 9, 1), 0.45)

box((8, 6, .1), (0, 0, -.05), floor)
# the television on its table, the computer in front of it
if ATTIC:
    trunkm = wood("trunk", (0.09, 0.05, 0.03), (0.16, 0.09, 0.05), (1, 8, 8), .6)
    box((1.75, .80, .50), (0, 1.02, .25), trunkm, bevel=.03)
    for x in (-.80, -.30, .30, .80):
        box((.07, .82, .52), (x, 1.02, .25), dark)
    T0 = .50
else:
    box((1.8, .82, .06), (0, 1.02, .47), table, bevel=.012)
    for x in (-.8, .8):
        for y in (.70, 1.34):
            cyl(.035, .46, (x, y, .22), table)
    T0 = .50
c0, (sw, sh_) = oldtv((0.06, 1.20, T0), 1.80, case, dark, knob, scr)
breadbin((-.05, .73, T0), 0, 1.12, breadbin_mats())
# datasette, tapes, cable
grey = mat("grey", (.42, .34, .25), .55)
box((.17, .15, .045), (.42, .80, T0 + .025), grey, (0, 0, -.12), .008)
box((.09, .05, .012), (.42, .81, T0 + .052), dark, (0, 0, -.12))
for i, c in enumerate(((.5, .06, .05), (.75, .6, .15), (.1, .3, .5))):
    box((.11, .07, .017), (-.52 + .01 * i, .78, T0 + .01 + .018 * i), mat(f"tape{i}", c, .5), (0, 0, .3 * i - .2), .002)
tube([(.33, .84, T0 + .02), (.28, .95, T0 + .03), (.18, .92, T0 + .02), (.12, .90, T0 + .03)], .005, cord)

if not ATTIC:
    wallm = mat("wall", (0.13, 0.17, 0.27), .9, color2=(0.115, 0.15, 0.245), nscale=2)
    box((8, .1, 4), (0, 1.95, 2), wallm)
    box((8, .06, .14), (0, 1.88, .07), table)
    # posters, shelf, window
    def poster(x, z, w, h, bg, fn, r=0.0):
        box((w, .01, h), (x, 1.89, z), bg, (0, r, 0)); fn(x, z)
    red, gold, white = mat("pr", (.5, .05, .04), .6), mat("pg", (.75, .5, .12), .6), mat("pw", (.7, .7, .66), .6)
    navy, green = mat("pn", (.02, .03, .12), .6), mat("pgr", (.05, .22, .08), .7)
    def space(x, z):
        ball(.13, (x + .05, 1.89, z + .08), red, (1, .05, 1)); torus(.19, .012, (x + .05, 1.88, z + .08), gold, (1.35, .35, 0))
        for i in range(14):
            ball(.008, (x + R.uniform(-.22, .22), 1.88, z + R.uniform(-.32, .32)), white, sub=1)
    poster(-1.22, 1.42, .56, .76, navy, space, .03)
    def tree(x, z):
        for i in range(3):
            mesh("t", [(x - .17 + .035 * i, 1.88, z - .16 + .13 * i), (x + .17 - .035 * i, 1.88, z - .16 + .13 * i), (x, 1.88, z + .05 + .13 * i)], [(0, 1, 2)], green)
        ball(.022, (x, 1.88, z + .33), gold, (1, .3, 1))
    poster(1.05, 1.62, .48, .66, white, tree, -.04)
    box((.75, .22, .035), (1.18, 1.80, 1.07), table)
    x = .86
    for i in range(11):
        w, h = R.uniform(.025, .05), R.uniform(.16, .25)
        box((w, .15, h), (x + w / 2, 1.80, 1.09 + h / 2), (red, gold, navy, green, white)[i % 5]); x += w + .004
    ball(.075, (1.44, 1.80, 1.165), gold)
    # paper chains and lights along the top
    bulbs = [mat(f"bulb{i}", c, 0.4, emit=0.001) for i, c in enumerate([(1, .05, .03), (.05, .9, .1), (.08, .25, 1), (1, .55, .05)])]
    for i in range(34):
        t = i / 33
        x = -2.3 + 4.6 * t
        z = 2.08 - .16 * abs(math.sin(t * math.pi * 4)) ** .8
        ball(.022, (x, 1.84, z), bulbs[i % 4], sub=2)
    child = person((-.47, -.20, 0), 1.22, pyj, pyj, hairm, skin, "sit", -.30, arms=(((-.16, .10, .20), (-.07, .30, .215)), ((.16, .12, .20), (.10, .32, .215))))
else:
    rafter = wood("rafter", (0.13, 0.07, 0.04), (0.21, 0.12, 0.065), (8, 8, 1), .8)
    plank = wood("plank", (0.10, 0.06, 0.04), (0.16, 0.10, 0.06), (1, 1, 9), .85)
    card = mat("card", (.36, .23, .12), .85, color2=(.32, .20, .10), nscale=3)
    tape = mat("ptape", (.55, .42, .25), .5)
    nightm = mat("night", (0.10, 0.18, 0.42), 0.2, emit=0.001, base=(.01, .015, .03))
    box((8, .1, 4), (0, 2.75, 2), plank)
    for sg in (-1, 1):
        box((.1, 6, 4), (sg * 1.95, .5, 1.35), plank, (0, -sg * .62, 0))
        for y in (.3, 1.3, 2.3):
            box((.12, .12, 4), (sg * 1.86, y, 1.35), rafter, (0, -sg * .62, 0))
    box((8, .12, .14), (0, 2.6, 2.05), rafter)
    # round window
    torus(.40, .06, (-1.0, 2.66, 1.55), rafter, (math.pi/2, 0, 0)); cyl(.40, .02, (-1.0, 2.67, 1.55), nightm, (math.pi/2, 0, 0))
    box((.03, .04, .8), (-1.0, 2.64, 1.55), rafter); box((.8, .04, .03), (-1.0, 2.64, 1.55), rafter)
    def carton(x, y, z, w, d, h, r):
        box((w, d, h), (x, y, z + h / 2), card, (0, 0, r), .01); box((.06, d * 1.01, h * 1.004), (x, y, z + h / 2), tape, (0, 0, r))
    carton(1.35, 2.15, 0, .7, .6, .55, .1); carton(1.30, 2.18, .55, .55, .5, .40, -.15); carton(1.0, 2.3, 0, .5, .5, .4, .3)
    carton(-1.45, 1.9, 0, .6, .6, .5, -.2); carton(-1.25, 2.2, .5, .45, .4, .3, .2)
    star = mat("star", (1, .72, .22), .3, base=(.8, .55, .15))
    ball(.09, (1.32, 2.0, 1.04), mat("bauble", (.55, .03, .03), .2, .3)); ball(.07, (1.16, 2.02, 1.02), star)
    # the one who had never quite forgotten, and the child
    person((-.62, -.42, 0), 1.80, jumper, jeans, hair2, skin, "sit", -.42, arms=(((-.17, .08, .23), (-.12, .24, .10)), ((.20, .05, .26), (.30, .06, .20))))
    person((.40, -.28, 0), 1.20, dress, jeans, hair3, skin, "sit", .26, arms=(((-.15, .12, .20), (-.09, .34, .225)), ((.15, .12, .20), (.07, .34, .225))), long_hair=True)

tvl = light("AREA", (c0[0], c0[1] - .07, c0[2]), 95, (.42, .45, 1), .42, (c0[0], -3, .7), "LGT_Key_Television")
tvl.data.shape, tvl.data.size, tvl.data.size_y = "RECTANGLE", sw * .95, sh_ * .95
moon = light("AREA", (-3.0, -1.2, 3.0) if not ATTIC else (-.9, 1.9, 1.7), 14 if not ATTIC else 9, (.30, .45, 1), 1.2 if not ATTIC else .5, (0, 1.2, .8), "LGT_Fill_Moon")
lamp = light("AREA", (2.6, -1.6, 1.5) if not ATTIC else (1.15, -2.2, 1.5), 34 if not ATTIC else 24, (1, .55, .22), .7, (0, .9, .7), "LGT_Rim_Lamp")
fill = light("AREA", (0, -3.2, 2.9 if not ATTIC else 1.6), 8 if not ATTIC else 14, (.42, .45, .8), 3, (0, 1, .6), "LGT_Fill_Soft")
wash = light("AREA", (c0[0], 1.0 if not ATTIC else 1.75, 1.75 if not ATTIC else 1.6), 5 if not ATTIC else 9, (.42, .45, 1), 1.6 if not ATTIC else 1.0, (c0[0], 2.6, 1.7), "LGT_Kick_Television")
cam = camera((.02, -2.50, 1.16), (.02, 1.0, .92), 38)
a = pixel((c0[0] - sw / 2, c0[1], c0[2] + sh_ / 2)); b = pixel((c0[0] + sw / 2, c0[1], c0[2] - sh_ / 2))
json.dump([*a, *b], open(os.path.join(OUT, ("atv" if ATTIC else "tv") + ".json"), "w"))
print("screen at", a, b)
if not ATTIC:
    ps = {"fairy": dict(lights=[], emit={b: 2.8 for b in bulbs})}
else:
    ps = {"sky": dict(lights=[], emit={nightm: 1.0})}
passes("atv" if ATTIC else "tv", {
    "tv": dict(lights=[tvl, wash]),
    "fill": dict(lights=[moon, fill], world=lambda: world((.006, .008, .02))),
    "lamp": dict(lights=[lamp]),
    **ps})
