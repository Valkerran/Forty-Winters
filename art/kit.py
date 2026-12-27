"""Blender helpers shared by the scenes. Run through blender -b -P art/<scene>.py."""
import bpy, math, os, random, sys
from mathutils import Vector, Matrix, noise

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "render")
os.makedirs(OUT, exist_ok=True)
FAST = "--fast" in sys.argv


def reset(samples=192, exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = t
            p.get_devices()
            for d in p.devices:
                d.use = d.type != "CPU"
            s.cycles.device = "GPU"
            break
        except TypeError:
            continue
    s.cycles.samples = 32 if FAST else samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.resolution_x, s.render.resolution_y = (640, 360) if FAST else (1280, 720)
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_depth = "16"
    s.view_settings.view_transform = "Raw"
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    return s


def mat(name, color, rough=0.7, metal=0.0, emit=0.0, spec=0.3, bump=0.0, bump_scale=20, coat=0.0, color2=None, nscale=4.0, base=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    c = (*color, 1)
    b.inputs["Base Color"].default_value = (*base, 1) if base else c      # base: the colour while a lamp is off
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    if color2 is not None or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = nscale if color2 is not None else bump_scale
        nz.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if color2 is not None:
            r = nt.nodes.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = c, (*color2, 1)
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.62
            nt.links.new(nz.outputs[0], r.inputs[0])
            nt.links.new(r.outputs[0], b.inputs["Base Color"])
        if bump:
            nb = nt.nodes.new("ShaderNodeTexNoise")
            nb.inputs["Scale"].default_value = bump_scale
            nb.inputs["Detail"].default_value = 5
            nt.links.new(tc.outputs["Object"], nb.inputs["Vector"])
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            nt.links.new(nb.outputs[0], bp.inputs["Height"])
            nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def wood(name, c1, c2, scale=(1, 12, 12), rough=0.6):
    m = mat(name, c1, rough)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, mp, nz, r, bp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = scale
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.2, 8
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c1, 1), (*c2, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.68
    bp.inputs["Strength"].default_value = 0.25
    L = nt.links.new
    L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], nz.inputs["Vector"]); L(nz.outputs[0], r.inputs[0])
    L(r.outputs[0], b.inputs["Base Color"]); L(nz.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return m


def _fin(o, m, name=None, smooth=False):
    if m:
        o.data.materials.append(m)
    o["k"] = 1
    if name:
        o.name = name
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(size, loc, m=None, rot=(0, 0, 0), bevel=0.0, name=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    return _fin(o, m, name)


def cyl(r, h, loc, m=None, rot=(0, 0, 0), r2=None, verts=32, name=None, bevel=0.0, smooth=True):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    _fin(o, m, name)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    return o


def ball(r, loc, m=None, scale=(1, 1, 1), name=None, sub=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=sub, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    return _fin(o, m, name, True)


def torus(R, r, loc, m=None, rot=(0, 0, 0), name=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, name, True)


def mesh(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return _fin(o, m, name, smooth)


def tube(points, r, m=None, name="tube", taper=None):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 3
    s = c.splines.new("POLY" if len(points) < 3 else "NURBS")
    s.points.add(len(points) - 1)
    for i, p in enumerate(points):
        s.points[i].co = (*p, 1)
        if taper:
            s.points[i].radius = taper[i]
    if len(points) >= 3:
        s.use_endpoint_u, s.order_u = True, 3
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    if m:
        c.materials.append(m)
    return o


def light(kind, loc, energy, color, size=0.5, target=None, name=None, spot=None, blend=0.4):
    d = bpy.data.lights.new(name or kind, kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    elif kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = spot or 0.8, blend
    o = bpy.data.objects.new(name or kind, d)
    o.location = loc
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return o


def camera(loc, target, lens=35, fstop=None, focus=None, shift=(0, 0)):
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    c.shift_x, c.shift_y = shift
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        c.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    o = bpy.data.objects.new("cam", c)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def world(top, horizon=None, strength=1.0, power=1.0):
    """Sky gradient from the horizon colour to the top colour."""
    nt = bpy.context.scene.world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs[0])
    if horizon is None:
        bg.inputs[0].default_value = (*top, 1)
        return
    tc, sx, r = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    nt.links.new(tc.outputs["Generated"], sx.inputs[0])
    nt.links.new(sx.outputs[2], r.inputs[0])
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*horizon, 1), (*top, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.0, 0.45 * power
    nt.links.new(r.outputs[0], bg.inputs[0])


def emission(m, value):
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Strength"].default_value = value


def recolour(m, c):
    """Another colour for a material (a pair for a two-colour one). Returns what to put back."""
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    inp = b.inputs["Base Color"]
    if inp.links and inp.links[0].from_node.type == "VALTORGB":
        class El:
            def __init__(self, e): self.e = e
            @property
            def default_value(self): return tuple(self.e.color)
            @default_value.setter
            def default_value(self, v): self.e.color = v
        els = [El(e) for e in inp.links[0].from_node.color_ramp.elements]
        cs = c if isinstance(c[0], (tuple, list)) else (c, c)
    else:
        els, cs = [inp], [c]
    old = [(e, tuple(e.default_value)) for e in els]
    for e, v in zip(els, cs):
        e.default_value = (*v, 1)
    return old


def blob(parts, m, name="blob", voxel=0.02, smooth=8, bumpy=0.0):
    """A soft body from overlapping ellipsoids and capsules, joined by a voxel remesh.
    parts: ("s", centre, (rx, ry, rz)[, rotation]) or ("c", from, to, r1, r2)."""
    obs = []
    for p in parts:
        if p[0] == "s":
            o = ball(1, p[1], None, p[2], sub=4, rot=p[3] if len(p) > 3 else (0, 0, 0))
            obs.append(o)
        else:
            a, b = Vector(p[1]), Vector(p[2])
            n = 7
            for i in range(n):
                t = i / (n - 1)
                r = p[3] * (1 - t) + p[4] * t
                obs.append(ball(r, a.lerp(b, t), None, sub=3))
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.object
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
    sm = o.modifiers.new("s", "SMOOTH")
    sm.factor, sm.iterations = 0.6, smooth
    if bumpy:
        t = bpy.data.textures.new(name + "t", "CLOUDS")
        t.noise_scale = voxel * 4
        d = o.modifiers.new("d", "DISPLACE")
        d.texture, d.strength = t, bumpy
    return _fin(o, m, name)


def passes(scene_name, defs, emitters=()):
    """Renders one picture per light set. defs: {pass: dict(lights=[...], world=callable or None,
    emit={material: strength}, hide=[objects])}. Everything else is dark in that pass."""
    s = bpy.context.scene
    lights = [o for o in s.objects if o.type == "LIGHT"]
    allm = set(emitters)
    for d in defs.values():
        allm |= set(d.get("emit", {}))
    only = [a.split("=")[1].split(",") for a in sys.argv if a.startswith("--only=")]
    for name, d in defs.items():
        if only and name not in only[0]:
            continue
        for o in lights:
            o.hide_render = o not in d.get("lights", [])
        for m in allm:
            emission(m, d.get("emit", {}).get(m, 0.0))
        world((0, 0, 0))
        if d.get("world"):
            d["world"]()
        hidden = d.get("hide", [])
        for o in hidden:
            o.hide_render = True
        old = []
        for m, c in d.get("swap", {}).items():
            old += recolour(m, c)
        exr = os.path.join(OUT, f"{scene_name}_{name}.exr")
        s.render.filepath = exr
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(exr)
        w, h = im.size
        import numpy as np
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        np.save(exr[:-4] + ".npy", a.reshape(h, w, 4)[::-1, :, :3].astype(np.float16))
        bpy.data.images.remove(im)
        os.remove(exr)
        for k, v in old:
            k.default_value = v
        for o in hidden:
            o.hide_render = False
        print("rendered", scene_name, name, flush=True)


# --- things that more than one scene needs ---

def pine(loc, h, green, snow=None, seed=0, layers=7, lights=None, trunk=None, density=1.0, r=None):
    """A conifer of drooping branch cones; returns points on its surface for lights."""
    rnd = random.Random(seed)
    r = r or h * 0.34
    pts = []
    x, y, z = loc
    verts, faces, sv, sf = [], [], [], []
    for l in range(layers):
        f = l / (layers - 1)
        zb = z + h * (0.10 + 0.72 * f)
        rad = r * (1 - f) ** 0.85 + h * 0.035
        top = zb + h * (0.26 - 0.10 * f)
        n = max(9, int(26 * (1 - f * 0.6) * density))
        a0 = rnd.random() * 6.28
        ring = []
        for i in range(n * 2):
            a = a0 + math.pi * i / n
            rr = rad * (1.0 if i % 2 == 0 else 0.62) * rnd.uniform(0.85, 1.1)
            dz = -h * 0.045 * (1 if i % 2 == 0 else 0.1) + rnd.uniform(-1, 1) * h * 0.012
            ring.append((x + math.cos(a) * rr, y + math.sin(a) * rr, zb + dz))
        b = len(verts)
        verts += ring + [(x, y, top)]
        faces += [(b + i, b + (i + 1) % (2 * n), b + 2 * n) for i in range(2 * n)]
        if snow:
            b = len(sv)
            up = h * 0.012
            inner = [(x + (p[0] - x) * 0.93, y + (p[1] - y) * 0.93, p[2] + (top - p[2]) * 0.10 + up) for p in ring]
            sv += inner + [(x, y, top + up)]
            sf += [(b + i, b + (i + 1) % (2 * n), b + 2 * n) for i in range(2 * n) if rnd.random() < 0.72]
        for i in range(0, 2 * n, 2):
            p = ring[i]
            pts.append(((p[0], p[1], p[2]), a0 + math.pi * i / n, l))
    mesh("pine", verts, faces, green)
    if snow:
        mesh("pinesnow", sv, sf, snow)
    if trunk:
        cyl(h * 0.03, h * 0.16, (x, y, z + h * 0.06), trunk)
    return pts


def breadbin(loc, rot=0.0, s=1.0, mats=None):
    """The brown wedge-shaped home computer, about 0.40 x 0.21 x 0.07 m. Returns its power light material."""
    case, dark, key, fkey, led, badge = mats
    parts = []
    w, d, h = 0.404, 0.216, 0.071
    v = [(-w/2, -d/2, 0.004), (w/2, -d/2, 0.004), (w/2, d/2, 0.004), (-w/2, d/2, 0.004),
         (-w/2, -d/2, 0.026), (w/2, -d/2, 0.026), (w/2, d*0.12, 0.060), (-w/2, d*0.12, 0.060),
         (w/2, d*0.20, h), (-w/2, d*0.20, h), (w/2, d/2 - 0.012, h), (-w/2, d/2 - 0.012, h), (w/2, d/2, h - 0.016), (-w/2, d/2, h - 0.016)]
    f = [(0, 3, 2, 1), (0, 1, 5, 4), (4, 5, 6, 7), (7, 6, 8, 9), (9, 8, 10, 11), (11, 10, 12, 13), (13, 12, 2, 3), (1, 2, 12, 10, 8, 6, 5), (0, 4, 7, 9, 11, 13, 3)]
    o = mesh("case", v, f, case)
    b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.angle_limit = 0.005, 3, "ANGLE", 0.3
    parts.append(o)
    slope = math.atan2(0.034, d * 0.62)
    n = Vector((0, -math.sin(slope), math.cos(slope)))
    def on(px, along):  # a point on the sloped keyboard plane
        return Vector((px, -d/2 + along * math.cos(slope), 0.026 + along * math.sin(slope)))
    for r in range(5):
        along = 0.022 + r * 0.0212
        cols = [(i, 1) for i in range(16)] if r else [(4, 9)]
        for i, wide in cols:
            px = -0.178 + 0.0193 * (i + (wide - 1) / 2) + (0.004 * (r % 2))
            p = on(px, along) + n * 0.006
            k = box((0.0165 * wide + 0.0028 * (wide - 1), 0.0165, 0.012), p, key, (slope, 0, 0), 0.003)
            parts.append(k)
        if r > 0:
            p = on(0.166, along) + n * 0.006
            parts.append(box((0.026, 0.0165, 0.012), p, fkey, (slope, 0, 0), 0.003))
    parts.append(box((0.09, 0.012, 0.002), (-0.125, d * 0.31, h + 0.0005), badge, (0, 0, 0)))
    parts.append(box((0.010, 0.005, 0.003), (0.158, d * 0.31, h + 0.001), led, (0, 0, 0)))
    e = bpy.data.objects.new("breadbin", None)
    bpy.context.collection.objects.link(e)
    for p in parts:
        p.parent = e
    e.location, e.rotation_euler, e.scale = loc, (0, 0, rot), (s, s, s)
    return e


def breadbin_mats():
    return (mat("bb_case", (0.42, 0.34, 0.25), 0.55), mat("bb_dark", (0.05, 0.04, 0.03), 0.6), mat("bb_key", (0.055, 0.035, 0.028), 0.45),
            mat("bb_fkey", (0.30, 0.25, 0.20), 0.5), mat("bb_led", (1.0, 0.03, 0.01), 0.3, emit=0.001), mat("bb_badge", (0.55, 0.55, 0.57), 0.3, 0.7))


def gift(size, loc, paper, ribbon, rot=0.0):
    o = box(size, loc, paper, (0, 0, rot), 0.008)
    x, y, z = size
    box((x * 1.015, y * 0.14, z * 1.015), loc, ribbon, (0, 0, rot))
    box((x * 0.14, y * 1.015, z * 1.02), loc, ribbon, (0, 0, rot))
    top = loc[2] + z / 2
    for a in (0.6, -0.6, 2.5, -2.5):
        torus(min(x, y) * 0.13, min(x, y) * 0.035, (loc[0] + math.cos(a + rot) * min(x, y) * 0.13, loc[1] + math.sin(a + rot) * min(x, y) * 0.13, top + min(x, y) * 0.07), ribbon, (1.2, 0, a + rot + 1.57))
    return o


def person(at, h, shirt, trousers, hairm, skin, pose="stand", turn=0.0, arms=None, long_hair=False, voxel=None):
    """A simple storybook figure of height h, looking along +y. pose: stand or sit (on the floor).
    arms: ((elbow, hand), (elbow, hand)) in body units for left and right, or None to hang."""
    k = h
    v = voxel or h * 0.011
    small = h < 1.3
    hd = 0.098 if small else 0.072                          # head radius: children have big heads
    base = 0.0 if pose == "stand" else -0.40
    obs = []
    hip, sh = 0.47 + base, (0.755 if small else 0.80) + base
    sw = 0.105 if small else 0.118
    b = [("s", (0, 0, hip + .03), (.088, .075, .09)), ("c", (0, 0, hip + .02), (0, 0, sh - .05), .085, .088), ("c", (-sw + .02, 0, sh - .01), (sw - .02, 0, sh - .01), .045, .045)]
    arms = arms or (((-sw - .045, .01, sh - .17), (-sw - .05, .05, sh - .31)), ((sw + .045, .01, sh - .17), (sw + .05, .05, sh - .31)))
    for sg, (e, w) in zip((-1, 1), arms):
        b += [("c", (sg * sw, 0, sh - .015), e, .040, .034), ("c", e, w, .034, .027)]
    sc = lambda parts: [(q[0], tuple(c * k for c in q[1]), tuple(c * k for c in q[2])) + ((q[3] * k, q[4] * k) if q[0] == "c" else tuple(q[3:])) for q in parts]
    obs.append(blob(sc(b), shirt, "torso", v, 5))
    if pose == "stand":
        l = []
        for sg in (-1, 1):
            l += [("c", (sg * .048, 0, hip + .02), (sg * .055, .01, .26), .060, .046), ("c", (sg * .055, .01, .26), (sg * .058, 0, .05), .046, .036), ("c", (sg * .058, -.01, .025), (sg * .065, .07, .022), .032, .030)]
    else:
        l = []
        for sg in (-1, 1):
            l += [("c", (sg * .05, 0, hip - .01), (sg * .19, .17, .06), .062, .048), ("c", (sg * .19, .17, .05), (sg * -.02, .25, .035), .045, .036)]
    obs.append(blob(sc(l), trousers, "legs", v, 5))
    hz = sh + (.135 if small else .125)
    obs.append(ball(hd * k, (0, .012 * k, hz * k), skin, (.93, 1.0, 1.12), sub=4))
    obs.append(cyl(.036 * k, .10 * k, (0, 0, (hz - .09) * k), skin))
    for sg in (-1, 1):
        obs.append(ball(.020 * k, (sg * hd * .97 * k, .008 * k, (hz - .008) * k), skin, (.5, 1, 1.4)))
    for (e, w) in arms:
        obs.append(ball(.029 * k, tuple(c * k for c in w), skin))
    em = bpy.data.materials.get("eye") or mat("eye", (.012, .008, .006), .3)
    for sg in (-1, 1):
        obs.append(ball(.0125 * k, (sg * .030 * k, (.012 + hd * .96) * k, (hz + .004) * k), em, (1, .6, 1.3), sub=2))
    r = hd * 1.09
    hh = [("s", (0, -.012, hz + .026), (r, r * 1.02, r * 1.0)), ("s", (.02, -.045, hz - .012), (r * .78, r * .68, r * .75)), ("s", (-.035, .03, hz + .09), (.05, .06, .035), (0, .4, 0)), ("s", (.04, .02, hz + .09), (.045, .055, .035), (0, -.5, 0))]
    if long_hair:
        hh += [("s", (0, -.055, hz - .06), (r * .85, r * .55, r * 1.15)), ("s", (0, -.06, hz - .13), (r * .72, r * .42, r * .9))]
    obs.append(blob([(q[0], tuple(c * k for c in q[1]), tuple(c * k for c in q[2])) + tuple(q[3:]) for q in hh], hairm, "hair", v * .8, 2, .008 * k))
    bpy.context.view_layer.update()
    T = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
    for o in obs:
        o.matrix_world = T @ o.matrix_world
    return obs


def oldtv(loc, s=1.0, case=None, dark=None, knob=None, scr=None, rot=0.0):
    """A small 1980s television, screen facing -y. Returns the screen centre and size (w, h)."""
    x, y, z = loc
    e = []
    e.append(box((.62 * s, .40 * s, .48 * s), (x, y, z + .27 * s), case, bevel=.025 * s))
    e.append(box((.44 * s, .26 * s, .34 * s), (x, y + .28 * s, z + .27 * s), dark, bevel=.04 * s))
    cx, cz, w, h = x - .065 * s, z + .275 * s, .40 * s, .30 * s
    fw = .035 * s
    for a, b, c, d in ((cx, cz + h / 2 + fw / 2, w + 2 * fw, fw), (cx, cz - h / 2 - fw / 2, w + 2 * fw, fw), (cx - w / 2 - fw / 2, cz, fw, h), (cx + w / 2 + fw / 2, cz, fw, h)):
        e.append(box((c, .03 * s, d), (a, y - .21 * s, b), dark, bevel=.006 * s))
    e.append(box((w, .012 * s, h), (cx, y - .198 * s, cz), scr))
    px = x + .245 * s
    e.append(box((.085 * s, .012 * s, .40 * s), (px, y - .203 * s, cz), dark))
    for zz in (.13, .04):
        e.append(cyl(.028 * s, .03 * s, (px, y - .215 * s, cz + zz * s), knob, (math.pi / 2, 0, 0)))
    for i in range(6):
        e.append(box((.06 * s, .01 * s, .008 * s), (px, y - .212 * s, cz + (-.05 - i * .02) * s), knob))
    for sg in (-1, 1):
        e.append(cyl(.02 * s, .05 * s, (x + sg * .24 * s, y, z + .02 * s), dark))
    e.append(ball(.035 * s, (x + .05 * s, y + .05 * s, z + .52 * s), dark))
    for a in (-.45, .5):
        tube([(x + .05 * s, y + .05 * s, z + .53 * s), (x + .05 * s + math.sin(a) * .5 * s, y + .05 * s, z + .53 * s + math.cos(a) * .5 * s)], .005 * s, knob)
    return (cx, y - .205 * s, cz), (w, h)


def pixel(p, size=(320, 168)):
    """Where a point lands in the C64 picture."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, Vector(p))
    return v.x * size[0], (1 - v.y) * size[1]
