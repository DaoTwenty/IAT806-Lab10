"""Builds and renders the furry creatures with Blender (pip install bpy==4.5.*).

  python creature.py test  OUT           one big frame per creature
  python creature.py sheet OUT KIND      every direction and expression of one creature
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

DIRS = 16
EXPRESSIONS = ["calm", "strain", "panic"]

KINDS = {
    # fur: bottom colour, top colour
    "brave": dict(fur=[(0.60, 0.10, 0.005), (0.95, 0.42, 0.01)], iris=(0.10, 0.42, 0.08), skin=(0.80, 0.22, 0.12),
                  length=0.20, horns=True),
    "timid": dict(fur=[(0.01, 0.06, 0.42), (0.04, 0.33, 0.85)], iris=(0.55, 0.26, 0.04), skin=(0.80, 0.22, 0.24),
                  length=0.34, ears=True),
    "fiber": dict(fur=[(0.09, 0.01, 0.20), (0.36, 0.06, 0.50)], iris=(0.75, 0.45, 0.02), skin=(0.86, 0.20, 0.18),
                  length=0.26, butt=1.28, teeth=True),
    "unicorn": dict(fur=[(0.95, 0.45, 0.70), (0.95, 0.90, 0.95)], iris=(0.12, 0.35, 0.80), skin=(0.92, 0.28, 0.36),
                    length=0.30, unicorn=True, rainbow=True),
}


def mat_principled(name, color, rough=0.5, sss=0.0, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (0.25, 0.09, 0.05)
    b.inputs["Subsurface Scale"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = coat
    return m


def sphere(name, loc, scale, mat, parent, seg=48, ring=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    o.location = loc
    o.parent = parent
    if mat:
        o.data.materials.append(mat)
    return o


def eye_material(iris):
    m = bpy.data.materials.new("eye")
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02

    def math_(op, a, c=None):
        x = n.new("ShaderNodeMath")
        x.operation = op
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                l.new(v, x.inputs[i])
        return x.outputs[0]

    tc = n.new("ShaderNodeTexCoord")
    norm = n.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    l.new(tc.outputs["Object"], norm.inputs[0])
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(norm.outputs[0], sep.inputs[0])
    ang = math_("ARCCOSINE", sep.outputs[0])            # 0 at the centre of the pupil
    r = math_("SQRT", math_("ADD", math_("POWER", sep.outputs[1], 2), math_("POWER", sep.outputs[2], 2)))
    comb = n.new("ShaderNodeCombineXYZ")                # same value along each spoke
    l.new(math_("DIVIDE", sep.outputs[1], math_("ADD", r, 0.001)), comb.inputs[0])
    l.new(math_("DIVIDE", sep.outputs[2], math_("ADD", r, 0.001)), comb.inputs[1])
    l.new(math_("MULTIPLY", ang, 0.5), comb.inputs[2])
    streak = n.new("ShaderNodeTexNoise")
    streak.inputs["Scale"].default_value = 9
    streak.inputs["Detail"].default_value = 6
    l.new(comb.outputs[0], streak.inputs["Vector"])

    iris_ramp = n.new("ShaderNodeValToRGB")
    e = iris_ramp.color_ramp.elements
    e[0].position, e[0].color = 0.30, (*[c * 0.25 for c in iris], 1)
    e[1].position, e[1].color = 0.70, (*[min(1, c * 1.6 + 0.12) for c in iris], 1)
    l.new(streak.outputs[0], iris_ramp.inputs[0])

    veins = n.new("ShaderNodeTexNoise")
    veins.inputs["Scale"].default_value = 5
    veins.inputs["Detail"].default_value = 8
    veins.inputs["Distortion"].default_value = 1.6
    l.new(norm.outputs[0], veins.inputs["Vector"])
    vein_amt = math_("MULTIPLY", math_("LESS_THAN", math_("ABSOLUTE", math_("SUBTRACT", veins.outputs[0], 0.5)), 0.009),
                     0.75)
    white = n.new("ShaderNodeMixRGB")
    white.inputs[1].default_value = (0.92, 0.89, 0.84, 1)
    white.inputs[2].default_value = (0.75, 0.10, 0.08, 1)
    l.new(vein_amt, white.inputs[0])

    def ring(edge, soft, inner, outer):
        mr = n.new("ShaderNodeMapRange")
        l.new(ang, mr.inputs[0])
        l.new(math_("SUBTRACT", edge, soft), mr.inputs[1])
        l.new(math_("ADD", edge, soft), mr.inputs[2])
        mix = n.new("ShaderNodeMixRGB")
        l.new(mr.outputs[0], mix.inputs[0])
        for s, v in ((1, inner), (2, outer)):
            if isinstance(v, tuple):
                mix.inputs[s].default_value = (*v, 1)
            else:
                l.new(v, mix.inputs[s])
        return mix.outputs[0]

    pupil = n.new("ShaderNodeValue")
    pupil.name = "pupil"
    pupil.outputs[0].default_value = 0.30
    col = ring(0.74, 0.05, (0.01, 0.01, 0.01), white.outputs[0])          # dark rim around the iris
    col = ring(0.64, 0.06, iris_ramp.outputs[0], col)
    col = ring(pupil.outputs[0], 0.02, (0.002, 0.002, 0.002), col)
    l.new(col, b.inputs["Base Color"])
    return m


def fur_material(lo, hi, rainbow):
    m = bpy.data.materials.new("fur")
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.remove(n["Principled BSDF"])
    h = n.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "COLOR"
    h.inputs["Roughness"].default_value = 0.35
    h.inputs["Radial Roughness"].default_value = 0.5
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs[0])
    mr = n.new("ShaderNodeMapRange")
    mr.inputs[1].default_value, mr.inputs[2].default_value = -0.9, 1.0
    l.new(sep.outputs[2], mr.inputs[0])
    ramp = n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (*lo, 1), (*hi, 1)
    if rainbow:
        e[0].position, e[0].color = 0.0, (0.35, 0.08, 0.75, 1)
        for p, c in ((0.22, (0.05, 0.40, 0.90)), (0.42, (0.05, 0.75, 0.40)), (0.60, (0.95, 0.75, 0.05)),
                     (0.78, (0.95, 0.28, 0.08))):
            x = e.new(p)
            x.color = (*c, 1)
        e[len(e) - 1].color = (0.95, 0.12, 0.45, 1)
    l.new(mr.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[0], h.inputs["Color"])
    l.new(h.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def add_fur(o, mat, length, density, count=5200):
    o.data.materials.append(mat)
    md = o.modifiers.new("fur", "PARTICLE_SYSTEM")
    ps = md.particle_system
    s = ps.settings
    s.type = "HAIR"
    s.count = count
    s.hair_length = length
    s.hair_step = 4
    s.render_step = 4
    s.display_step = 3
    s.child_type = "INTERPOLATED"
    s.rendered_child_count = 9
    s.clump_factor = 0.45
    s.roughness_1 = 0.03
    s.roughness_2 = 0.06
    s.roughness_endpoint = 0.05
    s.brownian_factor = 0.03
    s.length_random = 0.45
    s.child_length = 1.0
    s.root_radius = 1.0
    s.tip_radius = 0.1
    s.radius_scale = 0.011
    s.material = len(o.data.materials)
    s.tangent_factor = 0.0
    s.object_align_factor = (-0.02, 0, -0.035)          # combed back and down
    ps.vertex_group_density = density.name
    ps.vertex_group_length = density.name


def lid(name, upper, r, mat, parent):
    o = sphere(name, (0, 0, 0), r, mat, parent)
    me = o.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < -1e-4 if upper else v.co.z > 1e-4)], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    sol = o.modifiers.new("s", "SOLIDIFY")
    sol.thickness = 0.05
    sol.offset = 1
    bev = o.modifiers.new("b", "BEVEL")
    bev.width, bev.segments = 0.02, 3
    return o


def build(kind):
    k = KINDS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    skin = mat_principled("skin", k["skin"], 0.42, sss=0.6, coat=0.25)
    dark = mat_principled("dark", tuple(c * 0.55 for c in k["fur"][0]), 0.6, sss=0.2)
    C = Vector((0, 0, 0.98))
    body = sphere("body", C, (1.0, 1.0, 0.92), dark, root, 64, 48)

    eye_dir = Vector((0.80, 0, 0.60)).normalized()
    mouth_dir = Vector((0.985, 0, -0.06)).normalized()
    bs = k.get("butt", 1.08)
    butts = [Vector((-0.80, s * 0.36 * bs, -0.22)) for s in (-1, 1)]

    g = body.vertex_groups.new(name="fur")
    for v in body.data.vertices:
        p = v.co.normalized()
        w = 1.0
        w *= min(1, max(0, (p.angle(eye_dir) - 0.50) / 0.22))
        d = math.hypot((p - mouth_dir).y / 1.5, (p - mouth_dir).z) if p.x > 0 else 1
        w *= min(1, max(0, (d - 0.13) / 0.14))
        for q in butts:
            w *= min(1, max(0.0, (p.angle(q.normalized()) - 0.38 * bs) / 0.2))
        if p.z < -0.85:
            w = 0
        g.add([v.index], w, "REPLACE")
    add_fur(body, fur_material(*k["fur"], k.get("rainbow")), k["length"], g)

    for q in butts:
        sphere("butt", C + q, 0.43 * bs, skin, root)

    # the eye looks along its own +X
    pivot = bpy.data.objects.new("eyepivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.parent = root
    pivot.location = C + eye_dir * 0.66
    pivot.rotation_euler = (0, -math.radians(30), 0)
    em = eye_material(k["iris"])
    sphere("eye", (0, 0, 0), 0.50, em, pivot, 64, 48)
    up = lid("lid_up", True, 0.515, skin, pivot)
    lo = lid("lid_lo", False, 0.515, skin, pivot)

    inside = mat_principled("mouth", (0.12, 0.005, 0.01), 0.3)
    tooth = mat_principled("tooth", (0.90, 0.84, 0.66), 0.25, coat=0.6)
    mouth = sphere("mouth", C + Vector((0.93, 0, -0.10)), (0.10, 0.22, 0.10), inside, root)
    teeth = []
    for i in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1)
        t = bpy.context.object
        t.scale = (0.05, 0.085, 0.12)
        bpy.ops.object.transform_apply(scale=True)
        bv = t.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = 0.02, 3
        t.location = C + Vector((1.01, (i - 1.5) * 0.095, -0.10))
        t.parent = root
        t.data.materials.append(tooth)
        teeth.append(t)

    for s in (-1, 1):
        sphere("foot", (0.42, s * 0.50, 0.08), (0.48, 0.30, 0.17), skin, root)
        for j in (-1, 0, 1):
            sphere("toe", (0.86, s * 0.50 + j * 0.18, 0.07), 0.115, skin, root, 20, 14)

    if k.get("horns"):
        hm = mat_principled("horn", (0.80, 0.70, 0.48), 0.35, coat=0.5)
        for s in (-1, 1):
            for j in range(9):
                t = j / 8
                a = t * 1.0
                sphere("horn", C + Vector((0.05 - 0.10 * t, s * (0.52 + 0.30 * math.sin(a)), 0.78 + 0.46 * t)),
                       0.14 * (1 - t * 0.85), hm, root, 24, 16)
    if k.get("ears"):
        for s in (-1, 1):
            e = sphere("ear", C + Vector((-0.10, s * 0.98, 0.34)), (0.13, 0.22, 0.58), dark, root)
            e.rotation_euler = (s * 0.50, 0.1, 0)
            eg = e.vertex_groups.new(name="fur")
            eg.add([v.index for v in e.data.vertices], 1.0, "REPLACE")
            add_fur(e, bpy.data.materials["fur"], 0.16, eg, 1200)
    if k.get("unicorn"):
        gold = mat_principled("gold", (1.0, 0.62, 0.14), 0.16, metal=1.0)
        ax = Vector((0.20, 0, 1)).normalized()
        for j in range(46):
            t = j / 45
            a = t * 22
            rr = 0.085 * (1 - t)
            c = C + Vector((0.10, 0, 0.86)) + ax * (t * 0.98) + Vector((math.cos(a) * rr, math.sin(a) * rr, 0))
            sphere("horn", c, 0.115 * (1 - t) + 0.012, gold, root, 18, 12)

    def express(name):
        pup = em.node_tree.nodes["pupil"].outputs[0]
        u, d, p = {"calm": (38, 46, 0.34), "strain": (3, 10, 0.20), "panic": (74, 74, 0.13)}[name]
        up.rotation_euler = (0, -math.radians(u), 0)
        lo.rotation_euler = (0, math.radians(d), 0)
        pup.default_value = p
        mouth.scale = {"calm": (1, 0.8, 0.45), "strain": (1, 1.15, 0.95), "panic": (1.1, 0.95, 2.1)}[name]
        for i, t in enumerate(teeth):
            t.hide_render = name == "panic" or (name == "calm" and not (i in (1, 2) if k.get("teeth") else i == 1))
            t.scale = (1, 1, 0.9) if name == "strain" else (1, 0.9, 0.75)
    return root, express


def stage(px, samples, span=3.5):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Filmic"
    sc.view_settings.look = "High Contrast"
    sc.view_settings.exposure = 0.0
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span
    el = math.radians(42)
    cam.location = Vector((0, -math.cos(el) * 12, math.sin(el) * 12)) + Vector((0, 0, 1.05))
    cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def light(kind, loc, energy, color, size):
        d = bpy.data.lights.new(kind, kind)
        d.energy, d.color = energy, color
        if kind == "SUN":
            d.angle = size
        else:
            d.size = size
        o = bpy.data.objects.new(kind, d)
        o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)

    light("SUN", (-5, -2.5, 6), 4.2, (1.0, 0.90, 0.74), 0.12)
    light("AREA", (5, 5, 3.5), 420, (0.60, 0.78, 1.0), 4)
    light("AREA", (2, -8, 3), 130, (1.0, 0.92, 0.85), 5)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.55, 0.62, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55


def heading(root, i):
    # direction i on screen, clockwise from "right", the same as atan2 with y pointing down
    root.rotation_euler = (0, 0, -i * 2 * math.pi / DIRS)


if __name__ == "__main__":
    mode, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    if mode == "test":
        for kind, d, ex in (("brave", 3, "calm"), ("timid", 5, "panic"), ("fiber", 13, "strain"), ("unicorn", 2, "calm"),
                            ("fiber", 4, "strain")):
            root, express = build(kind)
            stage(360, 48)
            heading(root, d)
            express(ex)
            bpy.context.scene.render.filepath = f"{out}/{kind}-{d}-{ex}.png"
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print("TIME", kind, round(time.time() - t, 1), flush=True)
    else:
        kind = sys.argv[3]
        root, express = build(kind)
        stage(232, 56)
        for ex in EXPRESSIONS:
            express(ex)
            for i in range(DIRS):
                f = f"{out}/{kind}-{ex}-{i:02d}.png"
                if os.path.exists(f):
                    continue
                heading(root, i)
                bpy.context.scene.render.filepath = f
                t = time.time()
                bpy.ops.render.render(write_still=True)
                print("TIME", kind, ex, i, round(time.time() - t, 1), flush=True)
