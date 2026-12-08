"""Renders the meadow (day and night) and the props with Blender.

  python world.py props OUT
  python world.py scene OUT day|night WIDTH SAMPLES
"""
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creature import mat_principled, sphere, stage  # noqa: E402

EL = math.radians(42)
W, H = 15.0, 9.375 / math.sin(EL)      # metres of ground in view: 80 px per metre on a 1200 x 750 canvas


def at(px, py):
    """Canvas position (1200 x 750) to a point on the ground."""
    return Vector(((px - 600) / 80, (375 - py) / 80 / math.sin(EL), 0))


def emission(name, color, strength):
    m = mat_principled(name, color, 0.5, sss=0.3)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def empty(loc=(0, 0, 0), s=1.0, rot=0.0):
    e = bpy.data.objects.new("e", None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.scale, e.rotation_euler = loc, (s, s, s), (0, 0, rot)
    return e


def tube(points, radii, mat, parent, name="tube", res=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, c, r in zip(sp.points, points, radii):
        p.co = (*c, 1)
        p.radius = r
    sp.use_smooth = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    cu.materials.append(mat)
    return o


def box(loc, size, mat, parent, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = bevel, 2
    o.data.materials.append(mat)
    return o


def lathe(profile, mat, parent, seg=48):
    """Spin a list of (radius, z) around Z."""
    vs, fs = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            fs.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new("lathe")
    me.from_pydata(vs, [], fs)
    o = bpy.data.objects.new("lathe", me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o.parent = parent
    return o


# ---------- props ----------

def bumpy(mat, scale, strength):
    nt = mat.node_tree
    t = nt.nodes.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = scale
    t.inputs["Detail"].default_value = 8
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = 0.05
    nt.links.new(t.outputs[0], b.inputs["Height"])
    nt.links.new(b.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])
    return mat


def poop(parent, kind="brown"):
    """One long coil that gets thinner towards a curled tip."""
    if kind == "gold":
        m = mat_principled("gold", (1.0, 0.60, 0.12), 0.15, metal=1.0)
    else:
        m = bumpy(mat_principled("poop", (0.13, 0.045, 0.012), 0.30, sss=0.15, coat=0.8), 7, 0.5)
    pts, rad = [], []
    n = 150
    for i in range(n):
        t = i / (n - 1)
        a = t * 2 * math.pi * 3.4
        R = 0.62 * (1 - t) ** 0.9
        pts.append((math.cos(a) * R, math.sin(a) * R, 0.24 + 1.42 * t ** 0.92))
        end = min(1, i / 8) ** 0.5
        rad.append(end * (0.285 * (1 - t) ** 0.72 + 0.018))
    pts.append((0.12, -0.05, 1.80))
    rad.append(0.006)
    tube(pts, rad, m, parent)
    sphere("core", (0, 0, 0.35), (0.50, 0.50, 0.42), m, parent)
    if kind != "gold":
        corn = mat_principled("corn", (0.95, 0.60, 0.03), 0.25, sss=0.3, coat=0.6)
        for a, z, r in ((-1.9, 0.30, 0.78), (-2.3, 0.62, 0.60), (-0.6, 0.78, 0.50)):
            sphere("corn", (math.cos(a) * r, math.sin(a) * r, z), 0.075, corn, parent, 16, 12)


def mushroom(parent, color=(0.72, 0.02, 0.015), glow=0.0, dots=True, seed=1):
    rnd = random.Random(seed)
    cap = emission("cap", color, glow) if glow else mat_principled("cap", color, 0.28, sss=0.2, coat=0.7)
    stem = emission("stem", (0.55, 0.75, 0.65), glow * 0.3) if glow else mat_principled("stem", (0.85, 0.78, 0.62), 0.6, sss=0.3)
    white = mat_principled("white", (0.92, 0.90, 0.82), 0.6, sss=0.2)
    lathe([(0.0, 0), (0.24, 0), (0.22, 0.10), (0.15, 0.40), (0.14, 0.85), (0.0, 0.88)], stem, parent)
    lathe([(0.0, 0.74), (0.30, 0.72), (0.62, 0.64), (0.70, 0.70), (0.66, 0.86), (0.52, 1.06), (0.30, 1.19), (0.0, 1.24)],
          cap, parent)
    if dots:
        for _ in range(15):
            a, t = rnd.uniform(0, 6.28), rnd.uniform(0.05, 0.95)
            r, z = 0.64 * math.sqrt(t), 1.24 - 0.40 * t ** 1.6
            sphere("dot", (r * math.cos(a), r * math.sin(a), z), (rnd.uniform(0.04, 0.09),) * 2 + (0.035,), white, parent, 14, 10)


def flower(parent, color, seed=0):
    rnd = random.Random(seed)
    green = mat_principled("green", (0.06, 0.28, 0.03), 0.5, sss=0.2)
    petal = mat_principled("petal", color, 0.45, sss=0.3)
    mid = mat_principled("mid", (0.95, 0.52, 0.02), 0.7)
    tube([(0, 0, 0), (0.05, 0, 0.5), (0, -0.06, 1.05)], [0.04, 0.035, 0.03], green, parent)
    head = empty((0, -0.08, 1.08))
    head.parent = parent
    head.rotation_euler = (math.radians(38), 0, rnd.uniform(-0.3, 0.3))
    for i in range(9):
        a = i * 2 * math.pi / 9
        p = sphere("petal", (math.cos(a) * 0.30, math.sin(a) * 0.30, 0), (0.24, 0.105, 0.03), petal, head, 20, 12)
        p.rotation_euler = (0, -0.25, a)
    sphere("mid", (0, 0, 0.03), (0.15, 0.15, 0.09), mid, head)
    for s in (-1, 1):
        lf = sphere("leaf", (s * 0.22, 0, 0.30), (0.24, 0.09, 0.02), green, parent, 16, 10)
        lf.rotation_euler = (0, -s * 0.6, 0)


def beans(parent):
    tin = mat_principled("tin", (0.75, 0.76, 0.78), 0.25, metal=1.0)
    label = mat_principled("label", (0.70, 0.03, 0.02), 0.4, coat=0.5)
    bean = mat_principled("bean", (0.48, 0.10, 0.02), 0.2, sss=0.2, coat=1.0)
    sauce = mat_principled("sauce", (0.55, 0.09, 0.01), 0.12, coat=1.0)
    cream = mat_principled("cream", (0.95, 0.85, 0.60), 0.5)
    lathe([(0.0, 0), (0.58, 0), (0.60, 0.04), (0.57, 0.08), (0.57, 1.24), (0.60, 1.28), (0.58, 1.33), (0.53, 1.30), (0.53, 1.1)], tin, parent)
    lathe([(0.580, 0.16), (0.582, 1.16)], label, parent)
    lathe([(0.586, 0.40), (0.588, 0.92)], cream, parent)
    lathe([(0.0, 1.17), (0.54, 1.17)], sauce, parent)
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = "BEANS", 0.34, 0.012, "CENTER", "CENTER"
    cu.materials.append(label)
    tx = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(tx)
    tx.location, tx.rotation_euler, tx.parent = (0, -0.64, 0.66), (math.pi / 2, 0, 0), parent
    rnd = random.Random(4)
    for i in range(34):
        a, r = rnd.uniform(0, 6.28), 0.45 * math.sqrt(rnd.random())
        b = sphere("bean", (r * math.cos(a), r * math.sin(a), 1.19 + rnd.uniform(0, 0.05)), (0.11, 0.07, 0.06), bean, parent, 16, 10)
        b.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, 6.28))
    lidm = sphere("lid", (0.30, 0.52, 1.58), (0.52, 0.52, 0.02), tin, parent)
    lidm.rotation_euler = (math.radians(72), 0, math.radians(-25))


def rock(parent, seed, mat):
    o = sphere("rock", (0, 0, 0.2), (1, 0.8, 0.62), mat, parent, 48, 32)
    for v in o.data.vertices:
        v.co *= 1 + 0.34 * noise.noise(v.co * 1.5 + Vector((seed * 7.1, 0, 0))) + 0.08 * noise.noise(v.co * 5 + Vector((seed, 3, 0)))
    return o


def toilet(parent):
    """The golden throne."""
    gold = mat_principled("gold", (1.0, 0.58, 0.12), 0.14, metal=1.0)
    water = mat_principled("water", (0.02, 0.22, 0.30), 0.03, coat=1.0)
    b = lathe([(0.0, 0), (0.42, 0), (0.40, 0.08), (0.27, 0.25), (0.28, 0.45), (0.52, 0.72), (0.60, 0.84), (0.60, 0.92),
               (0.50, 0.95), (0.40, 0.90), (0.30, 0.62), (0.0, 0.55)], gold, parent)
    b.scale = (1, 1.22, 1)
    w = lathe([(0.0, 0.72), (0.35, 0.72)], water, parent)
    w.scale = (1, 1.22, 1)
    box((0, 0.98, 1.25), (1.15, 0.42, 0.85), gold, parent, bevel=0.09)
    box((0, 0.98, 1.72), (1.25, 0.50, 0.10), gold, parent, bevel=0.04)
    s = sphere("seat", (0, 0.66, 1.42), (0.54, 0.07, 0.60), gold, parent)
    s.rotation_euler = (math.radians(-8), 0, 0)
    sphere("flush", (0.36, 0.74, 1.50), (0.12, 0.05, 0.04), gold, parent)


def outhouse(parent):
    wood = mat_principled("wood", (0.22, 0.10, 0.04), 0.75)
    nt = wood.node_tree
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (9, 9, 0.7)
    nz, rp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 3, 8
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.3, (0.08, 0.035, 0.014, 1)
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.72, (0.42, 0.22, 0.09, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    nt.links.new(nz.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    roof = bumpy(mat_principled("roof", (0.13, 0.16, 0.07), 0.9), 14, 1.0)
    glow = emission("moon", (1.0, 0.62, 0.18), 5)
    rnd = random.Random(2)
    for i in range(7):
        x = -0.78 + i * 0.26
        box((x, -0.8, 1.25 + rnd.uniform(-.03, .03)), (0.245, 0.07, 2.5), wood, parent, (0, rnd.uniform(-.012, .012), 0), 0.015)
    for s in (-1, 1):
        for i in range(6):
            box((s * 0.9, -0.67 + i * 0.26, 1.25), (0.07, 0.245, 2.5), wood, parent, bevel=0.015)
    for s in (-1, 1):
        box((s * 0.55, 0, 2.75), (1.30, 2.0, 0.08), roof, parent, (0, s * 0.52, 0))
    for z in (0.55, 1.6):
        box((0, -0.86, z), (1.35, 0.06, 0.14), wood, parent, bevel=0.015)
    # crescent moon in the door
    seg, pts = 24, []
    for i in range(seg + 1):
        a = math.radians(60 + 240 * i / seg)
        pts.append((math.cos(a) * 0.19, math.sin(a) * 0.19))
    for i in range(seg + 1):
        a = math.radians(300 - 240 * i / seg)
        pts.append((math.cos(a) * 0.15 + 0.085 + 0.02 * math.cos(a), math.sin(a) * 0.19))
    me = bpy.data.meshes.new("moon")
    me.from_pydata([(x, 0, z) for x, z in pts], [], [(i, i + 1, 2 * seg + 1 - i - 1 + 1 - 1, 2 * seg + 1 - i) for i in range(seg)])
    o = bpy.data.objects.new("moon", me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.parent = (0.02, -0.90, 2.05), parent
    me.materials.append(glow)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.018)
    k = bpy.context.object
    k.location, k.rotation_euler, k.parent = (0.5, -0.90, 1.2), (math.pi / 2, 0, 0), parent
    k.data.materials.append(mat_principled("iron", (0.05, 0.05, 0.05), 0.4, metal=1))


# ---------- the meadow ----------

def clearing(x, y):
    """0 in the middle of the clearing, 1 out in the long grass."""
    d = math.hypot(x / 6.3, (y + 0.1) / 5.5)
    d += 0.16 * noise.noise(Vector((x * 0.45, y * 0.45, 0))) + 0.06 * noise.noise(Vector((x * 1.5, y * 1.5, 4)))
    return min(1, max(0, (d - 0.72) / 0.30))


def ground():
    n = 150
    sx, sy = W * 1.25, H * 1.35
    vs = [((i / n - 0.5) * sx, (j / n - 0.5) * sy) for j in range(n + 1) for i in range(n + 1)]
    me = bpy.data.meshes.new("g")
    me.from_pydata([(x, y, 0.06 * noise.noise(Vector((x * .7, y * .7, 1))) + 0.02 * noise.noise(Vector((x * 4, y * 4, 1)))) for x, y in vs], [],
                   [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    o = bpy.data.objects.new("ground", me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    m = bumpy(mat_principled("soil", (0.07, 0.08, 0.02), 0.95), 6, 0.9)
    nt = m.node_tree
    nz, rp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 2.6, 15, 0.72
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.36, (0.055, 0.032, 0.012, 1)
    e[1].position, e[1].color = 0.64, (0.075, 0.085, 0.022, 1)
    x = e.new(0.48)
    x.color = (0.10, 0.065, 0.025, 1)
    nt.links.new(nz.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(m)

    blade = bpy.data.materials.new("blade")
    blade.use_nodes = True
    nt = blade.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Transmission Weight"].default_value = 0.0
    hi, gp, rnd = nt.nodes.new("ShaderNodeHairInfo"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeValToRGB")
    gp.color_ramp.elements[0].color = (0.012, 0.05, 0.006, 1)
    gp.color_ramp.elements[1].color = (0.20, 0.36, 0.035, 1)
    e = rnd.color_ramp.elements
    e[0].color, e[1].color = (0.65, 0.95, 0.55, 1), (1.5, 1.15, 0.45, 1)
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1
    nt.links.new(hi.outputs["Intercept"], gp.inputs[0])
    nt.links.new(hi.outputs["Random"], rnd.inputs[0])
    nt.links.new(gp.outputs[0], mul.inputs[1])
    nt.links.new(rnd.outputs[0], mul.inputs[2])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    me.materials.append(blade)

    long_, short, dens = (o.vertex_groups.new(name=x) for x in ("long", "short", "dens"))
    for i, (x, y) in enumerate(vs):
        c = clearing(x, y)
        long_.add([i], c, "REPLACE")
        patch = min(1, max(0, 0.72 + 1.5 * noise.noise(Vector((x * 0.55, y * 0.55, 9)))))
        short.add([i], (1 - 0.6 * c) * patch, "REPLACE")

    def grass(name, count, length, children, dens_group, radius):
        md = o.modifiers.new(name, "PARTICLE_SYSTEM")
        ps = md.particle_system
        s = ps.settings
        s.type = "HAIR"
        s.count, s.hair_length, s.hair_step, s.render_step = count, length, 4, 4
        s.child_type = "INTERPOLATED"
        s.rendered_child_count = children
        s.clump_factor, s.length_random, s.brownian_factor = 0.15, 0.6, 0.06 * length / 0.3
        s.roughness_1, s.roughness_2, s.roughness_endpoint = 0.02, 0.08, 0.06
        s.object_align_factor = (0.012, 0.004, 0)
        s.radius_scale, s.root_radius, s.tip_radius = radius, 1, 0.1
        s.material = 2
        ps.vertex_group_density = dens_group
        ps.vertex_group_length = dens_group
        ps.seed = count
    grass("long", 15000, 0.62, 10, "long", 0.016)
    grass("short", 30000, 0.12, 10, "short", 0.010)


def scene(out, mode, width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    night = mode == "night"
    ground()
    rnd = random.Random(11)
    stone = bumpy(mat_principled("stone", (0.20, 0.20, 0.18), 0.85), 4, 0.9)
    for px, py, s in ((95, 560, .62), (150, 610, .34), (1095, 130, .70), (1150, 190, .42), (1120, 640, .8), (1050, 690, .4),
                      (420, 45, .42), (60, 330, .38), (700, 725, .36)):
        rock(empty(at(px, py), s, rnd.uniform(0, 6)), px, stone)
    for i, (px, py, s) in enumerate(((190, 520, .52), (232, 560, .34), (130, 470, .40), (1010, 100, .55), (975, 62, .34),
                                     (1140, 520, .60), (1100, 480, .36), (560, 715, .42), (520, 735, .28), (860, 715, .50),
                                     (330, 70, .48), (60, 700, .70), (1165, 360, .42))):
        if i % 3 == 1:
            mushroom(empty(at(px, py), s), (0.05, 0.75, 0.62), 3.2 if night else 0.25, False, i)
        else:
            mushroom(empty(at(px, py), s, i), (0.72, 0.02, 0.015) if i % 2 else (0.75, 0.22, 0.01), 0.0, True, i)
        if night and i % 3 == 1:
            d = bpy.data.lights.new("m", "POINT")
            d.energy, d.color, d.shadow_soft_size = 26 * s, (0.10, 0.95, 0.75), 0.2
            lo = bpy.data.objects.new("m", d)
            lo.location = at(px, py) + Vector((0, -0.25, 0.55 * s))
            bpy.context.scene.collection.objects.link(lo)
    for i in range(70):
        px, py = rnd.uniform(-20, 1220), rnd.uniform(-10, 790)
        p = at(px, py)
        if clearing(p.x, p.y) < 0.45:
            continue
        flower(empty(p, rnd.uniform(.42, .66), rnd.uniform(-.7, .7)),
               rnd.choice([(0.9, 0.85, 0.9), (0.85, 0.10, 0.35), (0.35, 0.10, 0.75), (0.95, 0.55, 0.03)]), i)
    for i in range(90):
        p = at(rnd.uniform(120, 1080), rnd.uniform(170, 690))
        s = rnd.uniform(0.02, 0.075)
        o = sphere("pebble", p + Vector((0, 0, s * 0.3)), (s * 1.3, s, s * 0.7), stone, None, 12, 8)
        o.rotation_euler = (0, 0, rnd.uniform(0, 6))
    outhouse(empty(at(150, 235), 1.0, 0.35))
    toilet(empty(at(640, 150), 0.82, 0.0))

    stage(64, samples)
    sc = bpy.context.scene
    sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y = width, round(width * 750 / 1200)
    cam = sc.camera
    cam.data.ortho_scale = W
    cam.location = Vector((0, -math.cos(EL) * 30, math.sin(EL) * 30))
    cam.data.clip_end = 100
    for o in list(sc.objects):
        if o.type == "LIGHT" and o.data.type == "AREA":
            bpy.data.objects.remove(o)
    sun = next(o for o in sc.objects if o.type == "LIGHT" and o.data.type == "SUN")
    bg = sc.world.node_tree.nodes["Background"]
    if night:
        sun.data.energy, sun.data.color = 1.9, (0.45, 0.62, 1.0)
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.06, 0.11, 0.26, 1), 1.5
        d = bpy.data.lights.new("holy", "SPOT")
        d.energy, d.color, d.spot_size, d.spot_blend = 900, (1.0, 0.80, 0.42), 0.42, 0.9
        o = bpy.data.objects.new("holy", d)
        o.location = at(640, 150) + Vector((0, -1.0, 7))
        o.rotation_euler = (at(640, 150) + Vector((0, 0.3, 0.8)) - o.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
        d = bpy.data.lights.new("lamp", "POINT")
        d.energy, d.color = 22, (1.0, 0.60, 0.20)
        o = bpy.data.objects.new("lamp", d)
        o.location = at(150, 235) + Vector((0.45, -1.35, 2.0))
        sc.collection.objects.link(o)
    else:
        sun.data.energy = 4.6
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.45, 0.62, 0.75, 1), 0.65
    sc.render.filepath = f"{out}/{mode}.png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("TIME", mode, round(time.time() - t), flush=True)


PROPS = {
    "poop": (lambda e: poop(e), 2.3),
    "poop-gold": (lambda e: poop(e, "gold"), 2.3),
    "mushroom": (lambda e: mushroom(e), 2.0),
    "mushroom-blue": (lambda e: mushroom(e, (0.03, 0.30, 0.80), 0.35, True, 5), 2.0),
    "flower-pink": (lambda e: flower(e, (0.90, 0.08, 0.32), 1), 1.9),
    "flower-white": (lambda e: flower(e, (0.92, 0.88, 0.92), 2), 1.9),
    "flower-purple": (lambda e: flower(e, (0.35, 0.08, 0.80), 3), 1.9),
    "beans": (beans, 3.0),
}

if __name__ == "__main__":
    mode, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    if mode == "props":
        for name, (fn, span) in PROPS.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            fn(empty())
            stage(200, 96, span)
            cam = bpy.context.scene.camera
            cam.location.z += -1.05 + span * 0.27
            bpy.context.scene.render.filepath = f"{out}/{name}.png"
            bpy.ops.render.render(write_still=True)
            print("TIME", name, flush=True)
    else:
        scene(out, sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
