"""The sleigh for the flight, from behind and above: 8 pictures of a gallop, with transparency."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import numpy as np
s = reset(96)
s.render.film_transparent = True
s.render.resolution_x, s.render.resolution_y = 512, 448
s.render.pixel_aspect_x, s.render.pixel_aspect_y = 1.0, 1.0678
s.render.image_settings.color_mode = "RGBA"
red = mat("red", (.62, .03, .03), .35); gold = mat("gold", (.95, .60, .14), .25, .6)
fur = mat("fur", (.34, .17, .07), .8); light_ = mat("light", (.78, .66, .50), .8); horn = mat("horn", (.55, .40, .24), .6)
dark = mat("dark", (.03, .025, .02), .6); white = mat("white", (.85, .85, .88), .8); sack = mat("sack", (.40, .25, .12), .9)
green, blue = mat("green", (.05, .32, .10), .5), mat("blue", (.05, .15, .55), .5)
lamp = mat("lamp", (1, .62, .2), .4, emit=9); nose = mat("nose", (1, .05, .03), .4, emit=6)

# the sleigh
prof = [(-.95, .95), (-.80, .42), (-.45, .22), (.45, .22), (.80, .40), (.98, .85)]
v = [(x, y, z) for x in (-.46, .46) for y, z in prof] + [(x * 1.12, -.98, 1.18) for x in (-.46, .46)]
n = len(prof)
mesh("body", v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(0, n, 2 * n + 1, 2 * n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))], red)
for sg in (-1, 1):
    tube([(sg * .47, y, z + .02) for y, z in prof], .035, gold)
    tube([(sg * .52, -.98, 1.18), (sg * .47, -.95, .95)], .035, gold)
    tube([(sg * .42, -1.15, .06), (sg * .42, -.4, .0), (sg * .42, .6, .0), (sg * .42, 1.15, .10), (sg * .42, 1.42, .38), (sg * .42, 1.32, .62)], .035, gold)
    for y in (-.55, .1, .6):
        tube([(sg * .42, y, .0), (sg * .42, y, .26)], .024, gold)
tube([(-.52, -.98, 1.18), (.52, -.98, 1.18)], .045, gold)
ball(.06, (-.50, -1.0, 1.22), lamp); ball(.06, (.50, -1.0, 1.22), lamp)
ball(.46, (.02, -.42, .88), sack, (1, .8, 1.05)); gift((.24, .24, .22), (-.24, -.50, 1.28), green, gold, .3); gift((.22, .22, .26), (.20, -.42, 1.33), blue, white, -.4)
# the driver
ball(.28, (0, .32, .82), red, (1, .85, 1.2)); torus(.17, .05, (0, .32, 1.12), white); ball(.155, (0, .34, 1.24), mat("skin", (.7, .42, .3), .6))
cyl(.17, .34, (0, .32, 1.44), red, (.25, 0, 0), r2=.02); torus(.16, .045, (0, .33, 1.31), white, (.1, 0, 0)); ball(.055, (0, .26, 1.62), white)
for sg in (-1, 1):
    tube([(sg * .22, .36, .98), (sg * .30, .62, .86), (sg * .16, .88, .92)], .075, red); ball(.065, (sg * .16, .90, .92), dark)

legs = []
def deer(x, y, z, ph, lead=False):
    ball(1, (x, y, z), fur, (.19, .46, .21), sub=4)
    ball(1, (x, y - .38, z + .03), light_, (.13, .12, .13)); ball(.05, (x, y - .50, z + .12), white, (.8, 1, 1.3))
    tube([(x, y + .34, z + .08), (x, y + .54, z + .42)], .085, fur)
    ball(1, (x, y + .66, z + .50), fur, (.085, .17, .09), rot=(-.35, 0, 0))
    ball(.035 if not lead else .05, (x, y + .83, z + .44), nose if lead else dark)
    for sg in (-1, 1):
        ball(1, (x + sg * .11, y + .54, z + .55), fur, (.07, .025, .04))
        tube([(x + sg * .05, y + .56, z + .58), (x + sg * .17, y + .50, z + .76), (x + sg * .20, y + .56, z + .98)], .020, horn)
        tube([(x + sg * .16, y + .50, z + .74), (x + sg * .27, y + .58, z + .86)], .016, horn)
        tube([(x + sg * .19, y + .53, z + .88), (x + sg * .11, y + .62, z + .98)], .014, horn)
    torus(.20, .022, (x, y + .10, z), red, (math.pi / 2, 0, 0))
    ball(.032, (x, y + .10, z + .22), gold)
    for front in (0, 1):
        for sg in (-1, 1):
            legs.append((x + sg * .11, y + (.30 if front else -.32), z - .10, ph + front * 3.4 + sg * .35, front))
for i, y in enumerate((2.05, 3.55)):
    for sg in (-1, 1):
        deer(sg * .38, y, .95 + .34 * i, i * 1.1 + sg * .3, i == 1 and sg > 0)
    tube([(0, y - .9 - (0 if i else .15), .55 + .34 * i - .1), (0, y + .6, .95 + .34 * i)], .02, gold)
for sg in (-1, 1):
    tube([(sg * .16, .90, .93), (sg * .22, 1.6, 1.15), (sg * .38, 2.45, 1.28), (sg * .38, 3.9, 1.66)], .010, gold)

k = light("SUN", (0, 0, 9), 2.4, (.62, .74, 1.0), .05); k.rotation_euler = (math.radians(38), 0, math.radians(-50))
light("SUN", (0, 0, 9), .55, (.45, .55, 1.0), .5).rotation_euler = (math.radians(-35), 0, .5)
light("POINT", (.9, -1.9, 1.7), 40, (1, .58, .22), .2)
camera((4.3, -5.0, 4.3), (-.06, 1.42, .98), 55)
world((.05, .07, .16))
out = []
for f in range(8):
    tmp = []
    for x, y, z, ph, front in legs:
        a = math.sin(f / 8 * 2 * math.pi + ph)
        b = math.cos(f / 8 * 2 * math.pi + ph)
        knee = (x, y + a * .20, z - .27)
        foot = (x, knee[1] + (a * .18 - (.12 if not front else -.02) - max(0, b) * .16), z - .52 + max(0, b) * .12)
        tmp.append(tube([(x, y, z), knee], .055, fur)); tmp.append(tube([knee, foot], .036, fur)); tmp.append(ball(.042, foot, dark, sub=2))
    pth = os.path.join(OUT, "sl.exr"); s.render.filepath = pth
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(pth); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); out.append(a.reshape(h, w, 4)[::-1].astype(np.float16))
    bpy.data.images.remove(im); os.remove(pth)
    for o in tmp:
        bpy.data.objects.remove(o)
np.save(os.path.join(OUT, "sleigh.npy"), np.array(out))
print("sleigh", np.array(out).shape)
