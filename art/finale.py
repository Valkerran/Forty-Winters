"""Scene 9: the big tree in the village, before its lights go on (the C64 adds those)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
R = random.Random(8)
s = reset(192)
snow = mat("snow", (0.82, 0.86, 0.93), 0.75, bump=0.25, bump_scale=3)
treesnow = mat("treesnow", (0.80, 0.85, 0.92), 0.8)
green = mat("green", (0.012, 0.050, 0.030), 0.9, color2=(0.02, 0.07, 0.04))
wall, wall2 = mat("wall", (.30, .12, .08), .8), mat("wall2", (.34, .26, .16), .8)
bark, dark = mat("bark", (.07, .05, .035), .9), mat("dark", (.02, .02, .02), .8)
win = mat("win", (1, .58, .20), .3, emit=.001, base=(.03, .04, .06))
jumper, dress, jeans = mat("coat", (.42, .04, .05), .95), mat("dress", (.70, .46, .10), .9), mat("jeans", (.05, .08, .17), .9)
hairm, hair3, skin = mat("hair2", (.20, .16, .13), .7), mat("hair3", (.34, .16, .05), .7), mat("skin", (.62, .36, .24), .6)
hillm = mat("hill", (.60, .66, .76), .9)

def gz(x, y):
    return .22 * noise.noise(Vector((x * .16, y * .16, 4))) + max(0, y - 9) ** 1.2 * .05 + .10 * noise.noise(Vector((x * .6, y * .6, 8)))
nx = ny = 130
vs = [((i / nx - .5) * 90, -14 + (j / ny) ** 1.5 * 80) for j in range(ny + 1) for i in range(nx + 1)]
mesh("ground", [(x, y, gz(x, y)) for x, y in vs], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], snow, True)
for k, (y, h, sd) in enumerate([(75, 9, 13), (105, 17, 18)]):
    v = []
    for i in range(91):
        x = (i / 90 - .5) * 230
        z = h * (.55 + .55 * noise.noise(Vector((x * .02, sd, 0))) + .1 * noise.noise(Vector((x * .09, sd, 3))))
        v += [(x, y - 22, 0), (x, y, z), (x, y + 25, 0)]
    mesh("hill", v, [(i * 3 + a, i * 3 + 3 + a, i * 3 + 4 + a, i * 3 + 1 + a) for i in range(90) for a in (0, 1)], hillm, True)

TX, TY, TH = 3.05, 2.0, 7.0
pine((TX, TY, gz(TX, TY) - .15), TH, green, None, 12, 11, density=1.5, r=TH * .30, trunk=bark)
cyl(.45, .5, (TX, TY, .15), dark, r2=.55)
def hut(x, y, sc, r=0.0, m=wall):
    z = gz(x, y) - .1
    box((3 * sc, 2.4 * sc, 2 * sc), (x, y, z + sc), m, (0, 0, r))
    vv = [(-1.75, -1.5, 2), (1.75, -1.5, 2), (1.75, 1.5, 2), (-1.75, 1.5, 2), (-1.75, 0, 3.7), (1.75, 0, 3.7)]
    o = mesh("hutroof", [(a * sc, b * sc, c * sc) for a, b, c in vv], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], treesnow)
    o.location, o.rotation_euler = (x, y, z), (0, 0, r)
    c, sn = math.cos(r), math.sin(r)
    for k in (-.8, 0, .8):
        lx, ly = k * sc, -1.23 * sc
        if k == 0:
            box((.5 * sc, .1, 1.1 * sc), (x - ly * sn, y + ly * c, z + .55 * sc), dark, (0, 0, r)); continue
        box((.62 * sc, .1, .7 * sc), (x + lx * c - ly * sn, y + lx * sn + ly * c, z + 1.05 * sc), win, (0, 0, r))
    box((.4 * sc, .4 * sc, 1.0 * sc), (x + 1.0 * sc, y + .4 * sc, z + 3.4 * sc), dark)
hut(-8.2, 13, 1.15, .22); hut(-13.5, 16, 1.2, .3, wall2); hut(-3.6, 17, 1.1, -.05, wall2); hut(9.5, 15, 1.1, -.25); hut(14.5, 17, 1.2, -.3, wall2); hut(1.2, 21, 1.1, .1)
for i in range(46):
    x, y = R.uniform(-42, 42), R.uniform(24, 46)
    pine((x, y, gz(x, y) - .2), R.uniform(4, 7.5), green, treesnow, i + 5, 5)
for i in range(8):
    x = (-11 - i * 1.7) if i % 2 else (9 + i * 1.5)
    pine((x, R.uniform(5, 9), 0), R.uniform(4, 6), green, treesnow, i + 90, 6, trunk=bark)

fx, fy = -1.75, -3.6
person((fx, fy, gz(fx, fy)), 1.78, jumper, jeans, hairm, skin, "stand", -.55, arms=(((-.17, .02, .62), (-.16, .08, .50)), ((.17, .02, .63), (.185, .03, .505))))
person((fx + .66, fy + .06, gz(fx + .66, fy)), 1.16, dress, jeans, hair3, skin, "stand", -.50, arms=(((-.18, .02, .66), (-.25, .02, .76)), ((.17, .10, .70), (.20, .24, .86))), long_hair=True)

moon = light("SUN", (0, 0, 20), .42, (.50, .66, 1.0), .02, name="LGT_Key_Moon"); moon.rotation_euler = (math.radians(52), 0, math.radians(48))
tl = [light("POINT", (TX + dx, TY - 2.3 + z * .28, z), e, (1, .80, .55), .5) for dx, z, e in ((-1.5, .9, 60), (1.5, .9, 60), (-.9, 2.8, 35), (.9, 2.8, 35), (0, 4.9, 25))]
star = light("POINT", (TX, TY - .8, TH + .4), 45, (1, .85, .6), .1)
wl = [light("AREA", (x, y - 2.2, 1.2), 40, (1, .52, .18), 1.6, (x, y - 6, 0)) for x, y in ((-8.2, 13), (-3.6, 17), (9.5, 15), (-13.5, 16))]
fwl = light("AREA", (-3, 4, 16), 1500, (1, .9, .85), 8, (-1, 0, 0), "LGT_Key_Fireworks")
camera((-.35, -12.6, 2.55), (-.35, 2, 3.05), 34.5, shift=(0, .02))
z0 = gz(TX, TY)
json.dump(dict(top=pixel((TX, TY, TH * 1.0)), foot=pixel((TX, TY, z0 + .45)), edge=pixel((TX + TH * .30, TY, z0 + TH * .10))), open(os.path.join(OUT, "finale.json"), "w"))
passes("finale", {
    "night": dict(lights=[moon], world=lambda: world((.006, .012, .045), (.035, .055, .13))),
    "windows": dict(lights=wl, emit={win: 1.7}),
    "tree": dict(lights=tl + [star]),
    "fire": dict(lights=[fwl]),
})
