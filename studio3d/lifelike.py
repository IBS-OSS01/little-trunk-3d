"""Lifelike surfaces for the 3D friends: a real coat of hair, living skin and wet eyes (switch: toon3d.REAL).

The shapes and the cute proportions stay exactly as they are in toon3d.py; only what the surfaces are made of changes.
"""
import math

import bpy
import numpy as np


def _tree(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, p


def _node(nt, kind, **inputs):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in inputs.items():
        n.inputs[k.replace("_", " ")].default_value = v
    return n


def hair_material():
    """Light runs along and through every hair, so the coat glows at its edge like a real animal's."""
    m = bpy.data.materials.get("coat")
    if m:
        return m
    m, nt, p = _tree("coat")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    col = nt.nodes.new("ShaderNodeAttribute")
    col.attribute_name = "col"
    info = nt.nodes.new("ShaderNodeHairInfo")
    root = _node(nt, "MapRange", From_Max=.7, To_Min=.68, To_Max=1.18)      # darker near the skin, light at the tips
    nt.links.new(info.outputs["Intercept"], root.inputs["Value"])
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    nt.links.new(col.outputs["Color"], tint.inputs[0])
    nt.links.new(root.outputs["Result"], tint.inputs["Scale"])
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.model, h.parametrization = "CHIANG", "COLOR"
    h.inputs["Roughness"].default_value, h.inputs["Radial Roughness"].default_value = .38, .55
    nt.links.new(tint.outputs[0], h.inputs["Color"])
    p.inputs["Roughness"].default_value = .7
    nt.links.new(tint.outputs[0], p.inputs["Base Color"])
    mixer = _node(nt, "MixShader", Fac=.55)      # part soft wool, part shiny hair: soft but alive
    nt.links.new(p.outputs[0], mixer.inputs[1])
    nt.links.new(h.outputs[0], mixer.inputs[2])
    nt.links.new(mixer.outputs[0], out.inputs["Surface"])
    return m


def coat(ob, colfun, count, length, comb, radius=.0021, skip=None, seed=1, stray=.0, wave=.10):
    """Grow count hairs on a part. Each has a root, a bend and a fine tip, and lies along the coat with its neighbours."""
    from mathutils import Vector
    me = ob.data
    me.calc_loop_triangles()
    nt, nv = len(me.loop_triangles), len(me.vertices)
    tri, area, co, no = np.empty(nt * 3, np.int32), np.empty(nt, np.float32), np.empty(nv * 3, np.float32), np.empty(nv * 3, np.float32)
    me.loop_triangles.foreach_get("vertices", tri)
    me.loop_triangles.foreach_get("area", area)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    tri, co, no = tri.reshape(-1, 3), co.reshape(-1, 3), no.reshape(-1, 3)
    R = np.random.default_rng(seed)
    t = tri[R.choice(nt, count, p=area / area.sum())]
    a, b = np.sqrt(R.random(count)), R.random(count)
    w = np.c_[1 - a, a * (1 - b), a * b][:, :, None]
    p, n = (co[t] * w).sum(1), (no[t] * w).sum(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    L, col = np.zeros(count), np.zeros((count, 3))
    for i in range(count):
        q, m = Vector(p[i]), Vector(n[i])
        if skip and skip(q, m):
            continue
        L[i] = length(q, m) if callable(length) else length
        col[i] = colfun(q, m)
    k = L > .002
    p, n, L, col = p[k], n[k], L[k] * (.62 + .55 * R.random(k.sum())), col[k]
    N = len(p)
    f = lambda s, i: np.sin(p[:, i] * s + 1.7 * np.sin(p[:, (i + 1) % 3] * s * .63 + i) + seed % 7)
    flow = np.c_[f(7, 1), f(8, 2), f(7.5, 0)] * wave + np.c_[f(31, 2), f(28, 0), f(33, 1)] * wave * .8      # broad waves, then small locks
    lay = np.asarray(comb, float) + flow + R.normal(0, .10 + stray, (N, 3))
    lay -= n * (lay * n).sum(1, keepdims=True)      # along the skin
    out = [p - n * .004]
    for lift, along, step in ((1., .35, .34), (.62, .85, .33), (.34, 1.15, .33)):
        d = n * lift + lay * along
        out.append(out[-1] + d / np.linalg.norm(d, axis=1, keepdims=True) * (L * step)[:, None])
    shade = np.clip(R.normal(1, .15, (N, 1)), .6, 1.4) * (1 + .10 * np.sin(p[:, :1] * 19 + p[:, 2:] * 23))
    warm = 1 + R.normal(0, .025, (N, 1)) * np.array([1, 0, -1.])
    cu = bpy.data.hair_curves.new(ob.name + "_coat")
    cu.add_curves([4] * N)
    cu.points.foreach_set("position", np.stack(out, 1).astype(np.float32).ravel())
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", np.tile(np.array([1, .95, .65, .08], np.float32) * radius, N))
    ca = cu.attributes.new("col", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", np.c_[np.clip(col * shade * warm, 0, 1), np.ones(N)].astype(np.float32).ravel())
    cu.materials.append(hair_material())
    o = bpy.data.objects.new(ob.name + "_coat", cu)
    bpy.context.scene.collection.objects.link(o)
    o.parent = ob
    return o


def living_skin(m, wet=False, trunk=False, k=1.):
    """Fine pores and folds, uneven colour and light glowing through, on an existing skin material. k: how strong."""
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    at = nt.nodes.new("ShaderNodeTexCoord")
    pos = at.outputs["Object"]
    cells = _node(nt, "TexVoronoi", Scale=58.)
    cells.feature = "DISTANCE_TO_EDGE"
    warp = _node(nt, "TexNoise", Scale=9., Detail=3.)
    push = nt.nodes.new("ShaderNodeVectorMath")
    push.operation = "MULTIPLY_ADD"
    push.inputs[1].default_value = (.06,) * 3
    nt.links.new(pos, warp.inputs["Vector"])
    nt.links.new(warp.outputs["Color"], push.inputs[0])
    nt.links.new(pos, push.inputs[2])
    nt.links.new(push.outputs[0], cells.inputs["Vector"])
    flat = _node(nt, "MapRange", From_Max=.12)
    nt.links.new(cells.outputs["Distance"], flat.inputs["Value"])
    b1 = _node(nt, "Bump", Strength=(.22 if wet else .38) * k, Distance=.013)
    nt.links.new(flat.outputs["Result"], b1.inputs["Height"])
    fine = _node(nt, "TexNoise", Scale=130., Detail=2.)
    nt.links.new(pos, fine.inputs["Vector"])
    b2 = _node(nt, "Bump", Strength=.22 * k, Distance=.008)
    nt.links.new(fine.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs[0], b2.inputs["Normal"])
    last = b2.outputs[0]
    if trunk:      # rings of soft folds round the trunk, a little uneven
        rings = _node(nt, "TexWave", Scale=11. if k == 1 else 3.6, Distortion=3.2 if k == 1 else 5.5, Detail=2.)
        rings.bands_direction = "X"
        nt.links.new(at.outputs["UV"], rings.inputs["Vector"])
        b3 = _node(nt, "Bump", Strength=.75 if k == 1 else .30, Distance=.018)
        nt.links.new(rings.outputs["Fac"], b3.inputs["Height"])
        nt.links.new(last, b3.inputs["Normal"])
        last = b3.outputs[0]
    nt.links.new(last, p.inputs["Normal"])
    # uneven colour: soft lighter and darker clouds, a touch darker in the folds
    cloud = _node(nt, "TexNoise", Scale=5., Detail=5.)
    nt.links.new(pos, cloud.inputs["Vector"])
    amt = _node(nt, "MapRange", From_Min=.3, From_Max=.7, To_Min=1 - .22 * k, To_Max=1 + .10 * k)
    nt.links.new(cloud.outputs["Fac"], amt.inputs["Value"])
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    src = p.inputs["Base Color"]
    if src.is_linked:
        nt.links.new(src.links[0].from_socket, tint.inputs[0])
    else:
        tint.inputs[0].default_value = src.default_value[:3]
    nt.links.new(amt.outputs["Result"], tint.inputs["Scale"])
    nt.links.new(tint.outputs[0], src)
    p.inputs["Subsurface Weight"].default_value = .35
    p.inputs["Roughness"].default_value = .30 if wet else .48
    p.inputs["Coat Weight"].default_value = .7 if wet else .06
    p.inputs["Coat Roughness"].default_value = .12 if wet else .4


def iris_colour(iris, dark, r):
    """A real iris: fine rays, a light ring round the pupil, a dark rim, and a slightly warm white."""
    white, vein = np.array([.93, .90, .87]), np.array([.80, .52, .48])

    def ramp(a, b, x):
        x = min(1, max(0, (x - a) / (b - a)))
        return x * x * (3 - 2 * x)

    def col(q, n):
        a, t = math.atan2(math.hypot(q.x, q.z), -q.y), math.atan2(q.x, q.z)
        edge = .60 + .008 * math.sin(t * 23)
        k = min(1, max(0, (a - edge) / (1.0 - edge)))
        ray = .5 + .22 * math.sin(t * 61 + 3 * math.sin(k * 5 + t * 7)) + .18 * math.sin(t * 113 + 9 * k) + .10 * math.sin(t * 29)
        c = iris * (.42 + 1.0 * ray * (1 - .35 * k)) * (1 + 1.2 * ramp(.1, -.7, q.z / r))
        c = c + iris * .6 * math.exp(-((k - .16) / .12) ** 2)
        c = c * (1 - .88 * ramp(.72, 1.0, k))
        c = dark * (1 - ramp(edge - .02, edge + .03, a)) + c * ramp(edge - .02, edge + .03, a)
        w = white * (1 - .25 * ramp(1.35, 1.7, a)) + (vein - white) * .10 * ramp(1.2, 1.7, a)
        e = ramp(.985, 1.06, a)
        return np.clip(c * (1 - e) + w * e, 0, 1)
    return col


def window_light():
    """One big soft window and a golden edge from behind, instead of light from everywhere: this shows shape and texture."""
    from places import lamp, world
    world("#E6EEFF", "#FFE6CC", .55)
    lamp("AREA", (-4.2, -3.6, 5.6), (0, .3, 1.2), 2.0, 640, "#FFEBCB")
    lamp("AREA", (4.2, -4.6, 3.4), (0, .5, .9), 3.5, 330, "#FFF1E2")
    lamp("AREA", (3.0, 2.7, 4.6), (0, 0, 1.3), 1.2, 420, "#FFD9A0")
    lamp("AREA", (-3.2, 2.7, 4.2), (0, 0, 1.3), 1.2, 240, "#FFE8CC")
