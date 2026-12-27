"""Scene 1 and 4: the house in the snow, by night, and its seasons through forty years."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
R = random.Random(4)
s = reset()
snow = mat("snow", (0.82, 0.86, 0.93), 0.75, bump=0.25, bump_scale=3)
roofsnow = mat("roofsnow", (0.84, 0.87, 0.94), 0.7, bump=0.2, bump_scale=4)
treesnow = mat("treesnow", (0.80, 0.85, 0.92), 0.8)
green = mat("green", (0.025, 0.065, 0.035), 0.85, color2=(0.045, 0.095, 0.05))
hillm = mat("hill", (0.60, 0.66, 0.76), 0.9, bump=0.5, bump_scale=0.7)
wall = wood("wall", (0.30, 0.10, 0.07), (0.40, 0.15, 0.10), (1, 1, 14), 0.7)
trim = mat("trim", (0.75, 0.72, 0.65), 0.6)
roof = mat("roof", (0.07, 0.06, 0.07), 0.8)
stone = mat("stone", (0.22, 0.20, 0.19), 0.9, bump=0.6, bump_scale=14, color2=(0.13, 0.12, 0.12), nscale=9)
bark = mat("bark", (0.07, 0.05, 0.035), 0.9)
door = mat("door", (0.05, 0.12, 0.08), 0.5)
DG = (.03, .04, .06)
glass = mat("glass", (1.0, 0.62, 0.22), 0.12, emit=0.001, base=DG)
glass2 = mat("glass2", (1.0, 0.70, 0.35), 0.12, emit=0.001, base=DG)       # the child's window
far = mat("far", (1.0, 0.58, 0.20), 0.3, emit=0.001, base=DG)
bulbs = [mat(f"bulb{i}", c, 0.4, emit=0.001) for i, c in enumerate([(1, .05, .03), (.05, .9, .1), (.08, .25, 1), (1, .55, .05)])]
coal = mat("coal", (0.02, 0.02, 0.02), 0.6)
carrot = mat("carrot", (0.8, 0.25, 0.03), 0.6)
scarf = mat("scarf", (0.55, 0.03, 0.03), 0.8)
moonm = mat("moon", (1, 0.97, 0.86), 1, emit=0.001)

# ground: gentle drifts, a path to the door
def gz(x, y):
    z = 0.35 * noise.noise(Vector((x * 0.13, y * 0.13, 1.7))) + 0.10 * noise.noise(Vector((x * 0.5, y * 0.5, 5)))
    z += max(0, y - 12) ** 1.35 * 0.030
    px = 2.6 + math.sin((y + 5) * 0.35) * 1.3 * min(1, max(0, -(y + 4) / 4))
    d = abs(x - px)
    if y < -3.2 and d < 1.1:
        z -= 0.16 * (1 - (d / 1.1) ** 4)
    return z
nx, ny = 170, 170
vs = [((i / nx - .5) * 110, -18 + (j / ny) ** 1.5 * 95, 0) for j in range(ny + 1) for i in range(nx + 1)]
vs = [(x, y, gz(x, y)) for x, y, _ in vs]
mesh("ground", vs, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], snow, True)
# hills behind
for k, (y, h, sd) in enumerate([(85, 13, 3), (120, 25, 8)]):
    n = 90
    v = []
    for i in range(n + 1):
        x = (i / n - .5) * 260
        z = h * (0.55 + 0.55 * noise.noise(Vector((x * 0.017, sd, 0))) + 0.10 * noise.noise(Vector((x * 0.08, sd, 3))))
        v += [(x, y - 25, 0), (x, y, z), (x, y + 30, 0)]
    mesh("hill", v, [(i * 3 + a, i * 3 + 3 + a, i * 3 + 4 + a, i * 3 + 1 + a) for i in range(n) for a in (0, 1)], hillm, True)

# the house
hx, w, d, h = 3.6, 7.2, 5.6, 4.6
def H(x, y, z): return (hx + x, y, z)
box((w, d, h), H(0, 0, h / 2), wall)
pitch = 3.3
v = [H(-w/2, -d/2, h), H(w/2, -d/2, h), H(w/2, d/2, h), H(-w/2, d/2, h), H(-w/2, 0, h + pitch - .3), H(w/2, 0, h + pitch - .3)]
mesh("gable", v, [(0, 3, 4), (1, 5, 2)], wall)
def roofpiece(cx, cy, cz, lx, ly, ang, m, th):
    box((lx, ly, th), H(cx, cy, cz), m, (ang, 0, 0), 0.05)
ang = math.atan2(pitch, d / 2 + 0.0)
L = math.hypot(pitch, d / 2) + 0.75
for sg in (-1, 1):
    cy, cz = sg * (d / 4 + 0.22), h + pitch / 2 - 0.22
    roofpiece(0, cy, cz, w + 1.0, L, -sg * ang, roof, 0.14)
    n = (0, sg * math.sin(ang) * 0.19, math.cos(ang) * 0.19)
    roofpiece(0, cy + n[1], cz + n[2], w + 1.06, L + 0.02, -sg * ang, roofsnow, 0.24)
# front gable with the child's window
gw, gd, gp = 2.7, 2.0, 1.65
gx, gz0 = -1.1, h - 0.1
box((gw, gd, 1.7), H(gx, -d/2 + gd/2 - 0.35, gz0 + 0.75), wall)
v = [H(gx - gw/2, -d/2 - .35, gz0 + 1.6), H(gx + gw/2, -d/2 - .35, gz0 + 1.6), H(gx, -d/2 - .35, gz0 + 1.6 + gp)]
mesh("gablef", v, [(0, 1, 2)], wall)
a2 = math.atan2(gp, gw / 2)
for sg in (-1, 1):
    LL = math.hypot(gp, gw / 2) + 0.42
    c = H(gx + sg * (gw / 4 + 0.10), -d/2 + 0.62, gz0 + 1.6 + gp / 2 - 0.10)
    box((LL, 2.9, 0.12), c, roof, (0, sg * a2, 0))
    box((LL + .03, 2.95, 0.22), (c[0] + sg * math.sin(a2) * 0.17, c[1], c[2] + math.cos(a2) * 0.17), roofsnow, (0, sg * a2, 0), 0.06)
# chimney
box((0.85, 0.85, 2.3), H(2.35, 0.35, h + pitch + 0.1), stone)
box((1.05, 1.05, 0.18), H(2.35, 0.35, h + pitch + 1.25), stone)
box((1.0, 1.0, 0.22), H(2.35, 0.35, h + pitch + 1.42), roofsnow, bevel=0.08)
# windows
def window(x, z, ww, wh, g, y=-d/2, bars=(1, 1)):
    box((ww + .30, .10, wh + .30), H(x, y - .03, z), trim)
    box((ww, .06, wh), H(x, y - .08, z), g)
    for i in range(1, bars[0] + 1):
        box((.06, .08, wh), H(x - ww/2 + ww * i / (bars[0] + 1), y - .11, z), trim)
    for i in range(1, bars[1] + 1):
        box((ww, .08, .06), H(x, y - .11, z - wh/2 + wh * i / (bars[1] + 1)), trim)
    box((ww + .5, .32, .10), H(x, y - .18, z - wh/2 - .20), trim)
    box((ww + .46, .30, .10), H(x, y - .18, z - wh/2 - .11), roofsnow, bevel=.04)
window(-2.2, 1.95, 1.7, 1.5, glass, bars=(2, 1))
window(1.9, 1.95, 1.7, 1.5, glass, bars=(2, 1))
window(gx, gz0 + 1.0, 1.05, 1.15, glass2, y=-d/2 - .35)
# door with a wreath and a porch
dx = -0.15
box((1.25, .12, 2.5), H(dx, -d/2 - .02, 1.3), trim)
box((1.0, .10, 2.25), H(dx, -d/2 - .07, 1.2), door)
torus(.27, .085, H(dx, -d/2 - .16, 1.72), green, (math.pi/2, 0, 0))
for i in range(5):
    a = i * 1.256
    ball(.045, H(dx + math.cos(a) * .27, -d/2 - .25, 1.72 + math.sin(a) * .27), scarf, sub=2)
box((1.9, 1.3, .10), H(dx, -d/2 - .60, 2.85), roof, (.16, 0, 0))
box((1.95, 1.32, .18), H(dx, -d/2 - .61, 2.98), roofsnow, (.16, 0, 0), .06)
for sg in (-1, 1):
    cyl(.07, 2.75, H(dx + sg * .82, -d/2 - 1.1, 1.42), trim)
box((2.0, 1.4, .22), H(dx, -d/2 - .7, .10), stone)
lampp = H(dx + .75, -d/2 - .25, 2.25)
# string of lights along the eave and the front gable
line_ = [H(-w/2 - .45 + (w + .9) * i / 26, -d/2 - .55, h - .42 - .10 * math.sin(math.pi * ((i % 4) / 4))) for i in range(27)]
sl = []
for i, p in enumerate(line_):
    if abs(p[0] - (hx + gx)) < gw / 2 - .0:
        continue
    ball(.085, p, bulbs[i % 4], sub=2); sl.append((p, i % 4))
for sg in (-1, 1):
    for i in range(7):
        t = i / 6.5
        p = H(gx + sg * (gw/2 + .28) * (1 - t), -d/2 - .88, gz0 + 1.42 + gp * t * 1.12)
        ball(.075, p, bulbs[(i + (sg > 0) * 2) % 4], sub=2)

# trees
yard = (-3.6, -1.2, gz(-3.6, -1.2) - .1)
pts = pine(yard, 5.4, green, treesnow, 3, 7, trunk=bark)
for i, (p, a, l) in enumerate(pts):
    if (i * 7) % 5 < 2:
        ball(.085, (p[0] * 1.0, p[1], p[2] - .02), bulbs[(i * 3 + l) % 4], sub=2)
for i in range(26):
    side = -1 if i % 2 else 1
    x = side * R.uniform(9.5, 24) + (3 if side > 0 else -2)
    y = R.uniform(3, 30)
    pine((x, y, gz(x, y) - .2), R.uniform(5, 9.5), green, treesnow, i + 20, 6, trunk=bark)
for i in range(46):
    x, y = R.uniform(-45, 45), R.uniform(36, 60)
    pine((x, y, gz(x, y) - .2), R.uniform(5, 9), green, treesnow, i + 70, 5)
# framing tree on the right, close to the camera
pine((10.6, -7.6, -.4), 9.5, green, treesnow, 9, 8, trunk=bark)

# a village with a church, far left
def hut(x, y, sc, r=0.0, church=False):
    z = gz(x, y) - .1
    e = []
    e.append(box((3 * sc, 2.4 * sc, 2 * sc), (x, y, z + sc), wall if not church else trim, (0, 0, r)))
    vv = [(-1.75, -1.5, 2), (1.75, -1.5, 2), (1.75, 1.5, 2), (-1.75, 1.5, 2), (-1.75, 0, 3.7), (1.75, 0, 3.7)]
    o = mesh("hutroof", [(a * sc, b * sc, c * sc) for a, b, c in vv], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], roofsnow)
    o.location, o.rotation_euler = (x, y, z), (0, 0, r)
    c, sn = math.cos(r), math.sin(r)
    for k in (-.8, .8):
        lx, ly = k * sc, -1.23 * sc
        box((.62 * sc, .1, .7 * sc), (x + lx * c - ly * sn, y + lx * sn + ly * c, z + 1.05 * sc), far, (0, 0, r))
    if church:
        tx = x - 2.1 * sc
        box((1.5 * sc, 1.5 * sc, 5 * sc), (tx, y, z + 2.5 * sc), trim)
        cyl(1.25 * sc, 4.2 * sc, (tx, y, z + 7.1 * sc), roofsnow, r2=0, verts=4, rot=(0, 0, math.pi/4), smooth=False)
        box((.45 * sc, .1, .9 * sc), (tx, y - .78 * sc, z + 3.7 * sc), far)
hut(-13.5, 31, 1.15, .1, True)
hut(-20.5, 27, 1.0, -.15); hut(-7.4, 29, 1.0, .2); hut(-17, 22, .9, .35); hut(-26, 33, 1.1, 0)
hut(-10.6, 23.5, .8, -.2)
# snowman and fence
before = set(bpy.data.objects)
mx, my = -0.9, -5.6
mz = gz(mx, my)
for r_, z_ in ((.52, .40), (.37, 1.08), (.26, 1.60)):
    ball(r_, (mx, my, mz + z_), snow, sub=4)
cyl(.035, .34, (mx + .05, my - .38, mz + 1.60), carrot, (math.pi/2, 0, .2), 0.0)
for e in (-.09, .11):
    ball(.032, (mx + e, my - .24, mz + 1.70), coal, sub=2)
for k in range(3):
    ball(.036, (mx, my - .36 + .02 * k, mz + .92 + .14 * k), coal, sub=2)
torus(.27, .07, (mx, my, mz + 1.38), scarf)
box((.13, .07, .5), (mx + .2, my - .28, mz + 1.12), scarf, (.1, .15, 0), .02)
cyl(.30, .04, (mx, my, mz + 1.82), coal); cyl(.19, .32, (mx, my, mz + 1.98), coal)
for a, b in (((mx - .35, my, mz + 1.15), (mx - .95, my - .1, mz + 1.55)), ((mx + .35, my, mz + 1.15), (mx + .95, my - .1, mz + 1.45))):
    tube([a, b], .025, bark)
man = [o for o in bpy.data.objects if o not in before]
for i in range(15):
    x = -13.5 + i * .95
    if x > 1.0: break
    y = -3.6 + .1 * math.sin(i)
    z = gz(x, y)
    box((.13, .07, 1.0), (x, y, z + .42), trim, (0, R.uniform(-.05, .05), 0))
    box((.17, .11, .07), (x, y, z + .95), roofsnow, bevel=.02)
for zz in (.35, .72):
    box((14.0, .05, .08), (-6.6, -3.55, .1 + zz), trim)

# lights
moon = light("SUN", (0, 0, 20), 0.55, (0.50, 0.66, 1.0), .02, name="LGT_Key_Moon"); moon.rotation_euler = (math.radians(50), 0, math.radians(-62))
sun = light("SUN", (0, 0, 20), 3.2, (1.0, 0.93, 0.80), .02, name="LGT_Key_Sun"); sun.rotation_euler = (math.radians(48), 0, math.radians(-40))
low = light("SUN", (0, 0, 20), 2.6, (1.0, 0.42, 0.20), .03, name="LGT_Key_LowSun"); low.rotation_euler = (math.radians(77), 0, math.radians(-68))
wl = [light("AREA", H(x, -d/2 - .5, 1.95), 75, (1, .50, .16), 1.5, H(x, -d/2 - 4.0, 0)) for x in (-2.2, 1.9)]
porch = light("POINT", lampp, 28, (1, .55, .2), .08)
cw = light("AREA", H(gx, -d/2 - .75, gz0 + 1.0), 26, (1, .62, .28), .9, H(gx, -d/2 - 5, 1.5))
strings = [light("POINT", p, 1.7, (1, .35, .25) if k in (0, 3) else (.3, .6, 1), .05) for p, k in sl[::3]]
trl = [light("POINT", (yard[0] + dx_, yard[1] - 1.7, yard[2] + z_), 9, c, .5) for dx_, z_, c in ((-.9, 1.4, (1, .35, .2)), (.9, 2.0, (.3, 1, .4)), (0, 3.4, (1, .5, .2)))]
ball(2.5, (-31, 100, 41), moonm, sub=4, name="moon")

camera((-0.6, -19.6, 2.6), (0.15, 0, 3.75), 31.5, shift=(0, .035))
grass = {snow: (.10, .20, .035), hillm: (.09, .17, .05), roofsnow: (.20, .10, .07), treesnow: (.05, .13, .04)}
spring = {snow: (.16, .27, .06), hillm: (.13, .22, .07), roofsnow: (.20, .10, .07), treesnow: (.50, .33, .38)}
autumn = {snow: (.30, .17, .05), hillm: (.26, .13, .05), roofsnow: (.20, .10, .07), treesnow: (.55, .20, .03)}
sky = lambda top, hor, st=1.0: (lambda: world(top, hor, st))
P = {
    "night": dict(lights=[moon], world=sky((.006, .012, .045), (.035, .055, .13), 1.0), emit={moonm: 1.2}),
    "window": dict(lights=wl + [porch], emit={glass: 1.7, far: 1.3}),
    "child": dict(lights=[cw], emit={glass2: 1.9}),
    "xmas": dict(lights=strings + trl, emit={b: 2.6 for b in bulbs}),
    "dawn": dict(lights=[low], world=sky((.10, .13, .34), (.95, .42, .30), .9)),
    "day": dict(lights=[sun], world=sky((.10, .24, .62), (.55, .70, .92), .9)),
    "summer": dict(lights=[sun], world=sky((.08, .25, .72), (.55, .74, .95), 1.0), swap=grass),
    "spring": dict(lights=[sun], world=sky((.16, .32, .68), (.72, .78, .92), 1.0), swap=spring),
    "autumn": dict(lights=[low], world=sky((.16, .15, .32), (1.0, .50, .22), .9), swap=autumn),
}
for d in P.values():
    d["hide"] = man
passes("house", P)
for d in P.values():
    d["hide"] = []
for k in ("summer", "spring", "autumn"):
    P.pop(k)
passes("houseman", P)
