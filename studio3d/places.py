"""The places of the stories in 3D, drawn once each: python studio3d/places.py OUT_DIR room,park day,night [--px 3200] [--spp 48]

Every place is a 2560 x 1920 picture: a tall Short shows its middle 1080, a wide video all of it. The friends' ground line (GY = 1600
in the video maker) is y = 0 here, and one unit there is 260 pixels, the size of a friend who leads the story."""
import math
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon3d as T  # noqa: E402
from toon3d import blob, empty, lin, link, material, mesh_from, mix, paint, smooth, sphere_arrays, strands, tube  # noqa: E402

ONE = np.ones(3)
DIST, EYE, UNIT, WIDE, SIZE, GROUND = 9.0, 2.6, 260.0, 2560, 1920, 1600
rng = random.Random(7)


# ---------------------------------------------------------------- building blocks
def mat(col, **kw):
    kw.setdefault("rough", .55)
    return material("m%s%s" % (col, sorted(kw.items())), lin(col), **kw)


def put(me, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    if isinstance(m, str):
        m = mat(m)
    me.materials.append(m)
    ob = link(bpy.data.objects.new("o", me), parent)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def box(loc, size, col, round_=.05, rot=(0, 0, 0), parent=None):
    """A box with soft edges; loc = the middle of its bottom."""
    x, y, z = (s / 2 for s in size)
    v = [Vector((sx * x, sy * y, z + sz * z)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    me = mesh_from(v, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]])
    ob = put(me, col, loc, rot, parent)
    md = ob.modifiers.new("b", "BEVEL")
    md.width, md.segments = min(round_, min(size) * .49), 5
    return ob


def lathe(profile, col, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, seg=64):
    """Turned shapes (pots, lamps, plates): profile = (radius, height) from the bottom up."""
    n = len(profile)
    v = [Vector((math.cos(a) * r, math.sin(a) * r, z)) for r, z in profile for a in np.linspace(0, 2 * math.pi, seg, False)]
    f = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(n - 1) for j in range(seg)]
    return put(mesh_from(v, f), col, loc, rot, parent)


def ball(loc, rad, col, parent=None, rot=(0, 0, 0)):
    r = rad if hasattr(rad, "__len__") else (rad,) * 3
    me = mesh_from([Vector((v.x * r[0], v.y * r[1], v.z * r[2])) for v in sphere_arrays()[0]], sphere_arrays()[1])
    return put(me, col, loc, rot, parent)


def rod(pts, r, col, parent=None):
    return tube("r", pts, [r] * len(pts), mat(col) if isinstance(col, str) else col, parent)


def sheet(x0, x1, z0, z1, y, col, nx=2, nz=2, bend=None, colfun=None, thick=0.):
    v = [Vector((x0 + (x1 - x0) * i / nx, y + (bend(i / nx, j / nz) if bend else 0), z0 + (z1 - z0) * j / nz)) for j in range(nz + 1) for i in range(nx + 1)]
    f = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(nz) for i in range(nx)]
    me = mesh_from(v, f)
    if colfun:
        paint(me, colfun)
        col = material("sheet%d" % id(colfun), attr=True, rough=.8)
    ob = put(me, col)
    if thick:
        ob.modifiers.new("t", "SOLIDIFY").thickness = thick
    return ob


def sky_material(top, mid, low, night, power=1.):
    """Sky as a glowing backdrop with its own colours."""
    m = material("sky", ONE, rough=1)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    p.inputs["Base Color"].default_value = (0, 0, 0, 1)
    p.inputs["Specular IOR Level"].default_value = 0
    nt.links.new(a.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = power
    return m


def sky(night, y=26.):
    lo, mid, hi = ("#6A5FB5", "#37408F", "#151C52") if night else ("#E4F6FF", "#A9DCFF", "#5DB2F7")
    stars = [(rng.uniform(-14, 14), rng.uniform(4, 15), rng.uniform(.03, .07)) for _ in range(120)] if night else []

    def col(p, n):
        k = p.z / 14
        c = mix(lin(lo), lin(mid), smooth(.0, .45, k)) if k < .45 else mix(lin(mid), lin(hi), smooth(.45, 1., k))
        return c if night else mix(c, lin("#FFF3D0"), .75 * math.exp(-(math.hypot(p.x - 4.6, p.z - 12.4) / 3.2) ** 1.3))
    v, f, nx, nz = [], [], 40, 90
    for j in range(nz + 1):
        for i in range(nx + 1):
            v.append(Vector(((i / nx - .5) * 44, y, -3 + j / nz * 32)))
    f = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(nz) for i in range(nx)]
    me = mesh_from(v, f)
    paint(me, col)
    ob = put(me, sky_material(hi, mid, lo, night))
    ob.visible_diffuse = ob.visible_shadow = False
    glow = material("star", lin("#FFF7D0"), emit=3.)
    for x, z, r in stars:
        ball((x, y - .3, z), r, glow)
    if night:
        ball((3.6, y - 1, 11.2), 1.35, material("moon", lin("#FFF1BE"), emit=1.3))
    else:
        sun = ball((4.6, y - 1, 12.4), .8, material("sun", lin("#FFF0B8"), emit=6.))
        sun.visible_diffuse = False
    white = material("cloud", lin("#FFFFFF" if not night else "#8C92D8"), rough=1, emit=.55 if not night else .10)
    for x, z, s in ((-4.2, 10.6, 1.0), (.2, 8.2, .8), (5.6, 7.6, .9), (-8.2, 8.4, 1.1), (9.5, 10.4, 1.0), (-2.8, 13.4, .8)):
        blob("cl", [((x + dx * s, y - 3 + dy * s, z + dz * s), (r * s,) * 3) for dx, dy, dz, r in
                    ((-1.3, 0, 0, .62), (-.6, -.2, .35, .82), (.25, 0, .55, .95), (1.0, -.1, .2, .78), (1.7, 0, -.02, .55), (.2, -.3, -.05, .8))], white, voxel=.12)


def world(top, low, power):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lin(low), 1), (*lin(top), 1)
    bg.inputs[1].default_value = power


def lamp(kind, loc, target, size, power, col):
    li = bpy.data.lights.new("l", kind)
    li.energy, li.color = power, lin(col)
    if kind == "AREA":
        li.size = size
    elif kind == "SUN":
        li.angle = size
    else:
        li.shadow_soft_size = size
    ob = link(bpy.data.objects.new("l", li))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- outdoors
def gz(x, y):
    far = smooth(4, 16, y)
    return .05 * noise.noise(Vector((x * .5, y * .5, 0))) * smooth(.5, 3, y) + far * (1.0 + .9 * math.sin(x * .33 + 1) + .5 * noise.noise(Vector((x * .2, y * .2, 5))))


def ground(night, path=None):
    N = 170
    v = [Vector(((j / N - .5) * 34, -7.0 + (i / N) ** 1.3 * 29.5)) .to_3d() for i in range(N + 1) for j in range(N + 1)]
    for q in v:
        q.z = gz(q.x, q.y)
    f = [[i * (N + 1) + j, i * (N + 1) + j + 1, (i + 1) * (N + 1) + j + 1, (i + 1) * (N + 1) + j] for i in range(N) for j in range(N)]
    me = mesh_from(v, f)

    def col(p, n):
        c = mix(lin("#4E9A35"), lin("#8CC84B"), .5 + .5 * noise.noise(p * .7))
        c = mix(c, lin("#A6DB7E"), smooth(7, 20, p.y))
        return mix(c, lin("#E9C88F") * (.92 + .1 * noise.noise(p * 6)), path(p.x, p.y)) if path else c
    paint(me, col)
    put(me, material("ground", attr=True, rough=.95))


def meadow_grass(count, skip=None):
    pts, cols = [], []
    for _ in range(count):
        y = -5.4 + 16.8 * rng.random() ** 1.7
        x = rng.uniform(-1, 1) * (3.4 + (y + 3.6) * .52)
        if skip and skip(x, y) > rng.random():
            continue
        z = gz(x, y)
        h = (.07 + .09 * rng.random()) * (1 + .7 * max(0, noise.noise(Vector((x, y, 3)) * 1.1))) * (1 + .06 * max(0, y))
        a, b = rng.uniform(-.5, .5) * h, rng.uniform(-.5, .5) * h
        pts += [(x, y, z - .01), (x + a * .4, y + b * .4, z + h * .6), (x + a * 1.2, y + b * 1.2, z + h)]
        cols.append(mix(lin("#4B9A33"), lin("#B4D850"), rng.random() * .85) * rng.uniform(.85, 1.15))
    strands("grass", pts, 3, [.0095, .0072, .001], cols, material("grass", attr=True, rough=.6, sheen=.1))


_FL = {}


def flower(x, y, h, s, col, z=None, tilt=None):
    z = gz(x, y) if z is None else z
    if col not in _FL:
        v, f = [], []
        sv, sf = sphere_arrays(14, 10)
        for i in range(7):
            a, o = i / 7 * 2 * math.pi, len(v)
            for q in sv:
                q = Vector((q.x * .075 + .085, q.y * .045, q.z * .012 + .035 * (q.x + 1)))
                v.append(Vector((q.x * math.cos(a) - q.y * math.sin(a), q.x * math.sin(a) + q.y * math.cos(a), q.z)))
            f += [[o + k for k in g] for g in sf]
        me = mesh_from(v, f)
        me.materials.append(mat(col, sss=.4))
        _FL[col] = me
    e = empty("fl", (x, y, z + h))
    e.scale = (s,) * 3
    e.rotation_euler = tilt or (rng.uniform(.6, 1.2), rng.uniform(-.3, .3), rng.uniform(-.5, .5))
    link(bpy.data.objects.new("p", _FL[col]), e)
    ball((0, 0, .02), .045, "#FFB91F" if col != "#FFC93C" else "#B8622A", e)
    rod([(x, y, z), (x + .02, y + .03, z + h * .5), (x, y + .01, z + h)], .011, "#4F9A38")


def flowers(n, keep):
    k = 0
    while k < n:
        y = -3.2 + 10 * rng.random() ** 1.4
        x = rng.uniform(-1, 1) * (3.2 + (y + 3.2) * .5)
        if keep(x, y):
            k += 1
            flower(x, y, rng.uniform(.14, .34), rng.uniform(.8, 1.5), rng.choice(["#FF7BAC", "#FFFFFF", "#FFC93C", "#B58CFF", "#FF8F6B"]))


def leaves(centres, count, size, c0, c1, seed):
    r2 = np.random.default_rng(seed)
    cen = np.array(centres)[r2.integers(len(centres), size=count)]
    d = r2.normal(size=(count, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    p = cen[:, :3] + d * cen[:, 3:4] * (r2.random(count) ** .3)[:, None]
    u = np.cross(d, r2.normal(size=(count, 3)))
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(d, u)
    u = u + d * .3
    s = (size * r2.uniform(.6, 1.3, count))[:, None]
    v = np.stack([p - u * s, p - w * s * .5 + d * .02, p + u * s, p + w * s * .5 + d * .02, p - d * s * .12], 1).reshape(-1, 3)
    o = np.arange(count)[:, None] * 5
    f = np.concatenate([o + [0, 1, 4], o + [1, 2, 4], o + [2, 3, 4], o + [3, 0, 4]])
    k = (r2.random(count) * (.4 + .6 * np.maximum(0, d[:, 2])))[:, None]
    c = np.repeat(lin(c0) * (1 - k) + lin(c1) * k, 5, 0)
    me = bpy.data.meshes.new("lv")
    me.from_pydata(v.tolist(), [], f.tolist())
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel())
    put(me, material("leaf", attr=True, rough=.5, sss=.2))
    for x, y, z, r in centres:      # a dark heart, so no light shines through a crown
        ball((x, y, z), r * .72, mat(c0, rough=1))


BLOSSOM = ("#F58FB0", "#FFE3EC")


def tree(x, y, s=1., seed=1, col=("#2F7F33", "#B5DD55")):
    z = gz(x, y)
    M, K, h, r = 50, 40, 2.3 * s, .26 * s
    v = []
    for i in range(K + 1):
        k = i / K
        for j in range(M):
            a = 2 * math.pi * j / M
            rr = r * (1 - .35 * k + .9 * math.exp(-k * 9) * (1 + .5 * math.sin(a * 5 + 1))) * (1 + .05 * math.sin(a * 11 + 3 * k))
            v.append(Vector((x + .08 * s * math.sin(k * 2 + seed) + math.cos(a) * rr, y + math.sin(a) * rr, z - .1 + k * h)))
    f = [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(K) for j in range(M)]
    me = mesh_from(v, f)
    paint(me, lambda p, n: mix(lin("#6A4429"), lin("#B58457"), .5 + .5 * math.sin(math.atan2(p.y - y, p.x - x) * 11 + 3 * noise.noise(p * 2))))
    put(me, material("bark", attr=True, rough=.9))
    r2 = random.Random(seed)
    cs = [(x, y, z + 3.1 * s, 1.0 * s)] + [(x + math.cos(a) * .85 * s, y + math.sin(a) * .5 * s, z + (2.65 + .5 * r2.random()) * s, (.62 + .2 * r2.random()) * s)
                                          for a in np.arange(7) * .9] + [(x + .3 * s, y, z + 3.8 * s, .7 * s)]
    leaves(cs, int(20000 * s), .078 * s ** .5, *col, seed)


def bushes(spots, seed=3, col=("#2B7A33", "#BFE05A")):
    leaves([(x, y, gz(x, y) + r * .55, r) for x, y, r in spots], 5200 * len(spots), .055, *col, seed)


def hills_of_trees(night):
    c = [(x, 13 + (i % 3) * 1.5, 1.6 + (i % 4) * .45 + gz(x, 13), 1.35) for i, x in enumerate(np.linspace(-13, 13, 24))]
    leaves(c, 26000, .22, "#4C9A6A", "#C2E58A", 2)


def mushroom(x, y, s, col):
    e = empty("m", (x, y, gz(x, y)))
    e.scale = (s,) * 3
    blob("ml", [((0, 0, .25), (.13, .13, .32))], mat("#FFF1DC", sss=.4), None, e)
    lathe([(0, .5), (.42, .46), (.5, .52), (.48, .64), (.38, .80), (.22, .90), (0, .93)], mat(col, rough=.35, coat=.3), parent=e)
    for a, r, z in ((-1.5, .44, .70), (-.6, .42, .74), (-2.4, .42, .74), (-1.2, .22, .89), (-2.2, .18, .90)):
        ball((math.cos(a) * r, math.sin(a) * r, z), (.075, .075, .05), "#FFFFFF", e)


def fence(y, x0=-9, x1=9):
    for x in np.arange(x0, x1, .52):
        z = gz(x, y)
        v = [Vector((sx * w, sy, zz)) for sy in (-.04, .04) for sx, w, zz in ((-1, .17, 0), (1, .17, 0), (1, .17, 1.05), (0, 0, 1.30), (-1, .17, 1.05))]
        me = mesh_from(v, [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]] + [[i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5] for i in range(5)])
        for q in me.polygons:
            q.use_smooth = False
        ob = put(me, mat("#FFFDF6", rough=.5), (x, y, z - .02), (0, rng.uniform(-.02, .02), 0))
        ob.modifiers.new("b", "BEVEL").width = .02
    for h in (.35, .85):
        box(((x0 + x1) / 2, y + .08, h), (x1 - x0, .06, .13), "#F4F0E4", .02)


def meadow(night):
    ground(night)
    meadow_grass(230000)
    flowers(150, lambda x, y: not (abs(x) < 2.1 and -1.4 < y < 1.2))
    for i, (x, y, s) in enumerate(((-3.1, 4.2, 1.25), (3.6, 5.2, 1.35), (-6.0, 6.5, 1.3), (6.8, 6.8, 1.3), (.6, 10.5, 1.1), (-9, 9, 1.4), (10, 9.5, 1.3))):
        tree(x, y, s, i + 1, *([BLOSSOM] if i in (0, 3, 4) else []))
    bushes([(-2.5, 2.9, .55), (-1.9, 3.5, .45), (2.6, 3.4, .55), (3.4, 3.0, .6), (-4.6, 3.0, .7), (5.0, 3.6, .7)])
    for m in ((-2.05, 1.5, .55, "#F0506E"), (-2.4, 1.9, .38, "#FF9D4D"), (2.15, 1.7, .5, "#9B6BFF"), (3.4, 1.4, .6, "#F0506E")):
        mushroom(*m)
    hills_of_trees(night)


def park(night):
    path = lambda x, y: smooth(.95, .75, abs(x - (.25 + 1.4 * math.sin(max(0, y) * .32) + .05 * y)) / (1 + .02 * y)) * smooth(14, 9, y)
    ground(night, path)
    meadow_grass(200000, path)
    flowers(70, lambda x, y: path(x, y) < .02 and abs(x) > 1.6)
    for i, (x, y, s) in enumerate(((3.9, 6.0, 1.3), (-5.4, 6.8, 1.3), (6.6, 5.6, 1.2), (-8.8, 8, 1.3), (-1.7, 10.5, 1.1), (10, 9, 1.3))):
        tree(x, y, s, i + 11, *([BLOSSOM] if i in (1, 3) else []))
    # swings
    red, y = "#F2545B", 3.9
    for x in (-3.55, -1.15):
        for d in (-.62, .62):
            rod([(x + (d * .25), y + d, gz(x, y + d) - .1), (x, y, 2.45)], .065, red)
    rod([(-3.65, y, 2.45), (-1.05, y, 2.45)], .07, red)
    for x, c in ((-2.85, "#FFC93C"), (-1.85, "#4FA3FF")):
        for d in (-.22, .22):
            rod([(x + d, y, 2.45), (x + d, y, .62)], .016, "#8D95A8")
        box((x, y, .58), (.58, .24, .07), c, .03)
    # bench and lamp
    for h, yy in ((.52, 3.3), (.86, 3.52), (1.08, 3.56)):
        box((2.35, yy, h), (1.55, .36 if h < .6 else .07, .07 if h < .6 else .16), "#B9753F", .03)
    for x in (1.75, 2.95):
        rod([(x, 3.2, 0), (x, 3.2, .5)], .04, "#3E4A66")
        rod([(x, 3.55, 0), (x, 3.62, 1.2)], .04, "#3E4A66")
    lathe([(.16, 0), (.16, .1), (.06, .2), (.05, 2.7), (.10, 2.75), (.14, 2.8)], "#3E4A66", (3.35, 3.9, 0))
    ball((3.35, 3.9, 3.02), .25, material("bulb", lin("#FFF3C4"), emit=5. if night else .35))
    if night:
        lamp("POINT", (3.35, 3.7, 3.0), (0, 0, 0), .3, 260, "#FFD58A")
    bushes([(-4.6, 4.4, .6), (-.4, 5.2, .5), (1.3, 5.2, .5), (4.6, 4.2, .7), (5.6, 3.6, .6), (-6, 3.6, .7)])
    hills_of_trees(night)


def garden(night):
    beds = lambda x, y: max(smooth(.62, .5, abs(y - c)) for c in (2.35, 3.95))
    ground(night)
    meadow_grass(190000, beds)
    for c in (2.35, 3.95):
        v, N, M = [], 160, 14
        for j in range(M + 1):
            for i in range(N + 1):
                x, q = (i / N - .5) * 18, (j / M - .5) * 2
                v.append(Vector((x, c + q * .58, .02 + .20 * (1 - q ** 4) + .03 * noise.noise(Vector((x * 5, q * 4, c))))))
        me = mesh_from(v, [[j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i] for j in range(M) for i in range(N)])
        paint(me, lambda p, n: mix(lin("#6B4128"), lin("#94603A"), .5 + .5 * noise.noise(p * 7)))
        put(me, material("soil", attr=True, rough=1))
    k = 0
    for x in np.arange(-7.6, 7.7, .74):     # front row: cabbages, carrots and strawberries take turns
        z, k = .20, k + 1
        if k % 3 == 0:
            for i in range(16):
                a, r = i * 2.4, .06 + .012 * i
                ball((x + math.cos(a) * r, 2.3 + math.sin(a) * r, z + .16 - .006 * i), (.13, .05, .15), ["#8FD36A", "#6FBF55", "#A9E27E"][i % 3], None, (.5 - .02 * i, 0, a - 1.57))
        elif k % 3 == 1:
            ball((x, 2.3, z + .02), (.09, .09, .09), "#FF8A2E")
            for i in range(9):
                a = i * .7
                rod([(x, 2.3, z + .08), (x + math.cos(a) * .07, 2.3 + math.sin(a) * .07, z + .28), (x + math.cos(a) * .17, 2.3 + math.sin(a) * .17, z + .40)], .016, "#5CBF4A")
        else:
            leaves([(x, 2.3, z + .1, .17)], 130, .07, "#2F8A3A", "#8BD05A", k)
            for a in (-.7, .1, .9):
                ball((x + math.sin(a) * .18, 2.3 - .15, z + .06), (.055, .05, .075), "#F23B4E")
    for i, x in enumerate(np.arange(-7.4, 7.6, 1.05)):      # back row: tomatoes and sunflowers
        if i % 2:
            leaves([(x, 3.95, .55, .26), (x, 3.95, .9, .2)], 260, .09, "#2F8A3A", "#8BD05A", i)
            rod([(x, 3.95, .1), (x, 3.95, 1.25)], .02, "#C79A62")
            for a, h in ((-.6, .5), (.5, .62), (-.1, .85), (.6, .95)):
                ball((x + math.sin(a) * .24, 3.70, h), .085, mat("#F23B3B", rough=.25, coat=.5))
        else:
            h = 1.55 + .25 * math.sin(i)
            rod([(x, 3.95, .1), (x + .04, 3.95, h * .6), (x, 3.9, h)], .03, "#4F9A38")
            e = empty("sf", (x, 3.84, h))
            e.rotation_euler = (1.35, 0, rng.uniform(-.2, .2))
            for a in np.arange(16) * math.pi / 8:
                ball((math.cos(a) * .27, math.sin(a) * .27, 0), (.13, .055, .02), "#FFC61F", e, (0, -.2, a))
            ball((0, 0, .01), (.18, .18, .06), "#7A4522", e)
            for sx in (-1, 1):
                ball((x + sx * .17, 3.93, h * .5), (.18, .02, .09), "#5CAF45", None, (0, -sx * .5, 0))
    fence(5.3)
    can = empty("can", (2.95, 1.45, 0))
    lathe([(0, 0), (.30, 0), (.32, .04), (.30, .5), (.26, .52), (.24, .5)], mat("#3D9BFF", rough=.3, coat=.4), parent=can)
    rod([(-.26, 0, .12), (-.5, 0, .35), (-.66, 0, .62)], .055, mat("#3D9BFF", rough=.3, coat=.4), can)
    lathe([(.05, 0), (.13, .10), (0, .12)], mat("#FFC93C", rough=.3), (-.66, 0, .60), (0, -.7, 0), can)
    rod([(.27, 0, .42), (.5, 0, .5), (.52, 0, .25), (.29, 0, .12)], .035, "#2C7FDB", can)
    for i, (x, y, s) in enumerate(((-4.2, 8.0, 1.35), (4.0, 8.2, 1.35), (0, 10.5, 1.2), (-8.5, 8.5, 1.3), (8.4, 8.6, 1.3))):
        tree(x, y, s, i + 21, *([BLOSSOM] if i in (0, 3) else []))
    flowers(60, lambda x, y: y < 1.6 and abs(x) > 1.9)
    hills_of_trees(night)


# ---------------------------------------------------------------- indoors (back wall at y = 4)
WALL = 4.0


def baked(name, colfun, lo, hi, up, **kw):
    """A material with the colours of colfun in a fine picture, so that lines between tiles stay sharp.
    lo, hi: the corners in the wall (x, z) or on the floor (x, y); up: which axis goes up in the picture."""
    step = .01
    w, h = round((hi[0] - lo[0]) / step), round((hi[1] - lo[1]) / step)
    a, n = np.ones((h, w, 4), np.float32), Vector((0, 0, 1))
    for j in range(h):
        v = lo[1] + (j + .5) * step
        for i in range(w):
            u = lo[0] + (i + .5) * step
            a[j, i, :3] = colfun(Vector((u, WALL, v) if up == "Z" else (u, v, 0)), n)
    im = bpy.data.images.new(name, w, h, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"      # (the numbers are light already, not screen colours)
    im.pixels.foreach_set(a.ravel())
    im.pack()
    m = material(name, ONE, **kw)
    nt = m.node_tree
    pos, sep, com = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "CombineXYZ"))
    nt.links.new(pos.outputs["Position"], sep.inputs[0])
    for axis, to, k in (("X", "X", 0), (up, "Y", 1)):
        q = nt.nodes.new("ShaderNodeMapRange")
        q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = lo[k], hi[k]
        nt.links.new(sep.outputs[axis], q.inputs["Value"])
        nt.links.new(q.outputs["Result"], com.inputs[to])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.extension = im, "EXTEND"
    nt.links.new(com.outputs[0], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def shell(wall, floor, night):
    sheet(-9, 9, 0, 12, WALL, baked("wall", wall, (-8, 0), (8, 12), "Z", rough=.8))
    v = [Vector((x, y, 0)) for y in (-7.0, WALL) for x in (-9, 9)]
    put(mesh_from(v, [[0, 1, 3, 2]]), baked("floor", floor, (-8, -3.5), (8, WALL), "Y", rough=.35, coat=.25))
    box((0, WALL - .05, 0), (18, .10, .30), "#FFFFFF", .03)


def wood_floor(p, n):
    k = math.floor(p.x / .55)
    c = mix(lin("#C98A4F"), lin("#E3AE72"), .5 + .5 * math.sin(k * 7.3))
    c = c * (1 + .08 * noise.noise(Vector((p.x * 9, p.y * .8, k))))
    edge = min(p.x / .55 - k, 1 - (p.x / .55 - k)) * .55
    return mix(lin("#8E5B30"), c, smooth(.0, .035, edge))


def tiles(a, b, size, line=None):
    def f(p, n):
        u, w = p.x / size, p.y / size
        c = lin(a if (math.floor(u) + math.floor(w)) % 2 else b)
        e = min(u % 1, 1 - u % 1, w % 1, 1 - w % 1) * size
        return mix(lin(line or "#FFFFFF") * .9, c, smooth(.006, .018, e))
    return f


def window(x, z, w, h, night, curtain="#FF8FA8"):
    glass = sheet(x - w / 2, x + w / 2, z, z + h, WALL - .03, None, 30, 30,
                  colfun=lambda p, n: mix(lin("#E6F6FF" if not night else "#4B4FA8"), lin("#7CC6FF" if not night else "#1B2466"), (p.z - z) / h))
    m = sky_material(None, None, None, night, 1.0 if not night else .8)
    glass.data.materials.clear()
    glass.data.materials.append(m)
    if night:
        ball((x + w * .22, WALL - .07, z + h * .72), (.24, .02, .24), material("moon", lin("#FFF1BE"), emit=1.5))
        for i in range(9):
            ball((x + rng.uniform(-.45, .45) * w, WALL - .06, z + rng.uniform(.3, .95) * h), (.02, .01, .02), material("star", lin("#FFF7D0"), emit=2.5))
    else:
        for dx, dz, s in ((-.25, .70, .5), (.2, .52, .42)):
            for q, r in ((-.3, .16), (0, .24), (.3, .17)):
                ball((x + dx * w + q * s, WALL - .07, z + dz * h), (r * s * 1.4, .02, r * s * 1.2), material("cloudw", lin("#FFFFFF"), emit=1.))
        for q in np.linspace(-.5, .5, 7):
            ball((x + q * w * .96, WALL - .06, z + .24), (.28, .03, .26 + .08 * math.sin(q * 9)), "#7CC95C")
    for a, b, c_, d in ((-w / 2, 0, .14, h + .14), (w / 2, 0, .14, h + .14), (0, 0, .08, h)):
        box((x + a, WALL - .10, z - (.07 if d > h else 0)), (c_, .14, d), "#FFFFFF", .03)
    for zz in (z - .07, z + h - .07, z + h / 2):
        box((x, WALL - .10, zz), (w, .13, .13 if zz != z + h / 2 else .08), "#FFFFFF", .03)
    box((x, WALL - .2, z - .2), (w + .5, .4, .12), "#FFFFFF", .04)
    rod([(x - w / 2 - .5, WALL - .3, z + h + .28), (x + w / 2 + .5, WALL - .3, z + h + .28)], .045, "#C98A4F")
    for sx in (-1, 1):
        ball((x + sx * (w / 2 + .5), WALL - .3, z + h + .28), .09, "#C98A4F")
        a, b = sorted((x + sx * (w / 2 + .42), x + sx * (w / 2 - .18)))
        ob = sheet(a, b, z - .45, z + h + .28, WALL - .28, mat(curtain, rough=.9, sheen=.6), 60, 30,
                   bend=lambda u, k: .07 * math.sin(u * 6 * math.pi * 1.5))
        for v in ob.data.vertices:      # gathered in the middle
            mid, k = x + sx * (w / 2 + .32), (v.co.z - z + .45) / (h + .73)
            v.co.x = mid + (v.co.x - mid) * (1 - .55 * math.exp(-((k - .38) / .16) ** 2))
        ob.modifiers.new("t", "SOLIDIFY").thickness = .02
        ball((x + sx * (w / 2 + .32), WALL - .30, z - .45 + .38 * (h + .73)), (.17, .10, .06), "#FFD43B")


def frame(x, z, w, h, col, art):
    box((x, WALL - .06, z), (w, .10, h), col, .03)
    box((x, WALL - .10, z + .09), (w - .18, .06, h - .18), "#FFF9EC", .01)
    art(x, WALL - .15, z + h / 2)


def heart(x, y, z, s=.16, col="#FF6B8F"):
    for d in (-1, 1):
        ball((x + d * s * .5, y, z + s * .35), (s * .62, .03, s * .62), col)
    ball((x, y, z - s * .1), (s * .62, .03, s * .62), col, None, (0, math.pi / 4, 0))
    ball((x, y, z - s * .55), (s * .3, .03, s * .42), col)


def star_art(x, y, z, s=.2, col="#FFC93C"):
    v = [Vector((math.sin(a) * r, 0, math.cos(a) * r)) for a, r in ((i * math.pi / 5, s if i % 2 == 0 else s * .5) for i in range(10))]
    me = mesh_from([Vector((0, -.05, 0))] + v, [[0, (i + 1) % 10 + 1, i + 1] for i in range(10)])
    ob = put(me, mat(col, rough=.4), (x, y, z))
    ob.modifiers.new("t", "SOLIDIFY").thickness = .05


def bunting(z, cols, night):
    pts = [(x, WALL - .16, z - .35 * (1 - ((x % 5.6 - 2.8) / 2.8) ** 2)) for x in np.linspace(-8.4, 8.4, 37)]
    rod(pts, .015, "#FFFFFF")
    for i, (x, y, zz) in enumerate(pts[1:-1]):
        me = mesh_from([Vector(q) for q in ((-.19, 0, 0), (.19, 0, 0), (0, -.03, -.42))], [[0, 2, 1]])
        ob = put(me, mat(cols[i % len(cols)], rough=.9), (x, y - .01, zz))
        ob.modifiers.new("t", "SOLIDIFY").thickness = .02


def hanging_lamp(x, z, col, night):
    rod([(x, 2.3, 9), (x, 2.3, z + .5)], .02, "#6B7288")
    lathe([(.05, .5), (.12, .48), (.34, .25), (.5, .0), (.47, .0), (.31, .24), (.1, .42)], mat(col, rough=.35, coat=.4), (x, 2.3, z))
    ball((x, 2.3, z + .05), .15, material("bulb", lin("#FFF0C0"), emit=9. if night else 2.))
    lamp("POINT", (x, 2.3, z - .15), (0, 0, 0), .25, 240 if night else 60, "#FFD79A")


def rug(cols, rx=2.35, ry=1.15, y=-.1):
    n = len(cols)
    v = [Vector((math.cos(a) * r * rx, math.sin(a) * r * ry, .035 + .012 * math.sin(r * 60))) for r in np.linspace(0, 1, 50) for a in np.linspace(0, 2 * math.pi, 160, False)]
    me = mesh_from(v, [[i * 160 + j, i * 160 + (j + 1) % 160, (i + 1) * 160 + (j + 1) % 160, (i + 1) * 160 + j] for i in range(49) for j in range(160)])
    paint(me, lambda p, q: lin(cols[min(n - 1, int(math.hypot(p.x / rx, p.y / ry) * n * .999))]))
    pts, cs = [], []
    for _ in range(60000):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        x, yy, c = math.cos(a) * r * rx, math.sin(a) * r * ry, lin(cols[min(n - 1, int(r * n * .999))])
        pts += [(x, yy + y, .03), (x + rng.uniform(-.02, .02), yy + y - .01, .07), (x + rng.uniform(-.03, .03), yy + y - .02, .10)]
        cs.append(c * rng.uniform(.85, 1.1))
    strands("rug", pts, 3, [.010, .010, .004], cs, material("rug", attr=True, rough=.9, sheen=.4))
    put(me, material("rugb", attr=True, rough=1), (0, y, 0))


def plant(x, y, s, pot="#FF8F6B", z=0.):
    lathe([(0, 0), (.20 * s, 0), (.28 * s, .42 * s), (.31 * s, .44 * s), (.30 * s, .50 * s), (.25 * s, .48 * s), (0, .44 * s)], mat(pot, rough=.4, coat=.3), (x, y, z))
    for i in range(16):
        a, l = i * 2.4, (.55 + .35 * rng.random()) * s
        ob = ball((x + math.cos(a) * .2 * s, y + math.sin(a) * .2 * s, z + .5 * s + l * .45), (.11 * s, .025, l * .55), ["#4FB155", "#7BD06A", "#359A48"][i % 3])
        ob.rotation_euler = (0, .55 + .15 * (i % 3), 0)
        ob.rotation_euler.rotate_axis("X", 0)
        ob.rotation_euler = (Vector((math.cos(a), math.sin(a), 1.5 - .05 * i))).to_track_quat("Z", "Y").to_euler()


def indoor_light(night):
    if night:
        world("#5F62B8", "#5A4A7C", .40)
        lamp("AREA", (-3.5, -5, 6.5), (0, 2, 1.5), 4, 260, "#C9BEFF")
        lamp("AREA", (3.5, -4, 5), (0, 3, 1), 3, 170, "#FFC98F")
    else:
        world("#EAF3FF", "#FFE6CC", .75)
        lamp("AREA", (-4.0, -5, 7), (0, 2, 1.5), 3.2, 760, "#FFF0D8")
        lamp("AREA", (4.5, -4, 4.5), (0, 3, 1), 4, 260, "#DCE9FF")


def room(night):
    a, b = (lin("#FFE9C9"), lin("#FFD59A")) if not night else (lin("#C3B4EE"), lin("#A996E0"))

    def wall(p, n):
        if p.z < 1.25:
            return mix(lin("#FFFFFF"), lin("#F1E6D6"), smooth(.05, .02, abs((p.x * 2.2) % 1 - .5) * .45)) * (.97 if not night else .9)
        u, w = p.x / .8, p.z / .8
        u += .5 * (math.floor(w) % 2)
        d = math.hypot(u % 1 - .5, w % 1 - .5)
        return mix(a, b, smooth(.157, .145, d))
    shell(wall, wood_floor, night)
    box((0, WALL - .05, 1.2), (18, .12, .12), "#FFFFFF", .03)
    window(-1.15, 3.1, 1.9, 2.2, night)
    rug(["#FFF3D6", "#5CC7B8", "#FFF3D6", "#FF9FB4", "#5CC7B8"])
    # bed on the right
    e = empty("bed", (2.65, 2.75, 0))
    box((0, .95, 0), (2.1, .16, 1.75), "#8E6BD8", .07, parent=e)
    for sx in (-1, 1):
        ball((sx * 1.0, .95, 1.8), .13, "#FFC93C", e)
    box((0, 0, .12), (2.0, 1.9, .42), "#8E6BD8", .06, parent=e)
    blob("mat", [((x, y, .66), (.36, .36, .17)) for x in (-.65, -.2, .2, .65) for y in (-.62, -.1, .4, .62)], mat("#FFFFFF", rough=.9, sheen=.4), None, e, voxel=.05)
    q = blob("quilt", [((x, y, .73), (.40, .36, .18)) for x in (-.68, -.22, .22, .68) for y in (-.66, -.25, .1)], material("quilt", attr=True, rough=.95, sheen=.5), None, e, voxel=.045)
    paint(q.data, lambda p, n: mix(lin("#FFD84F"), ONE, smooth(.17, .13, math.hypot((p.x / .42) % 1 - .5, ((p.y + p.z) / .42) % 1 - .5))))
    blob("pil", [((-.2, .55, .92), (.42, .24, .17)), ((.3, .55, .92), (.42, .24, .17))], mat("#BFE4FF", rough=.9, sheen=.4), None, e)
    # toy shelf on the left
    s = empty("shelf", (-2.75, 3.45, 0))
    for z in (0, .72, 1.44):
        box((0, 0, z), (1.6, .62, .08), "#F6C58A", .02, parent=s)
    for x in (-.8, 0, .8):
        box((x, 0, 0), (.08, .62, 1.52), "#F6C58A", .02, parent=s)
    x = -.70
    for i, c in enumerate(["#FF6B6B", "#4FA3FF", "#FFC93C", "#5CC96B", "#B58CFF", "#FF9F43"]):
        box((x + i * .115, -.02, .80), (.10, .42, .42 + .1 * (i % 3) * .8), c, .015, parent=s)
    for i, (xx, z, c) in enumerate(((.25, .08, "#4FA3FF"), (.55, .08, "#FF6B6B"), (.40, .33, "#FFC93C"))):
        box((xx, -.08, z), (.25, .25, .25), c, .035, (0, 0, .2 * i), s)
    ball((-.42, -.1, .33), .25, mat("#FF7BAC", rough=.3, coat=.4), s)
    lathe([(.0, 0), (.26, 0), (.20, .14), (.10, .18), (.10, .3), (.16, .34), (.0, .50)], "#5CC96B", (.42, -.05, .80), parent=s)
    # a teddy on top
    fur = mat("#D9A066", rough=.95, sheen=.6)
    blob("ted", [((-.35, 0, 1.76), (.17, .15, .2)), ((-.35, -.02, 2.08), (.17, .16, .16)), ((-.48, 0, 2.21), .065), ((-.22, 0, 2.21), .065), ((-.52, -.08, 1.76), (.06, .1, .1)),
                 ((-.18, -.08, 1.76), (.06, .1, .1)), ((-.46, -.2, 1.62), (.08, .14, .08)), ((-.24, -.2, 1.62), (.08, .14, .08))], fur, None, s, voxel=.025)
    for d in (-.06, .06):
        ball((-.35 + d, -.17, 2.11), .02, "#2A1C14", s)
    ball((-.35, -.18, 2.03), (.07, .04, .05), "#FFF0D6", s)
    ball((-.35, -.22, 2.05), .02, "#2A1C14", s)
    plant(.55 - 2.75, 3.4, .55, z=1.52)
    frame(1.35, 3.6, 1.0, 1.2, "#5CC7B8", lambda x, y, z: heart(x, y, z, .24))
    frame(2.65, 3.2, 1.15, 1.0, "#FF9FB4", lambda x, y, z: star_art(x, y, z, .30))
    frame(2.35, 4.6, 1.0, .9, "#FFC93C", lambda x, y, z: [ball((x + math.cos(a) * .15, y, z + math.sin(a) * .15), (.09, .03, .09), "#7CC6FF") for a in np.arange(6) * 1.047] + [ball((x, y - .02, z), (.08, .03, .08), "#FFD43B")])
    bunting(7.0, ["#FF6B8F", "#FFC93C", "#5CC7B8", "#7CB8FF"], night)
    hanging_lamp(.75, 6.0, "#FFC93C", night)
    ball((-1.75, 2.3, .22), .22, mat("#4FA3FF", rough=.3, coat=.5))


def bathroom(night):
    def wall(p, n):
        s = .62 if p.z < 3.0 else .62
        u, w = p.x / s, p.z / s
        e = min(u % 1, 1 - u % 1, w % 1, 1 - w % 1) * s
        k = math.sin(math.floor(u) * 12.9 + math.floor(w) * 78.2) * .5 + .5
        c = mix(lin("#8FDCEB"), lin("#B9ECF4"), k) if p.z < 3.1 else mix(lin("#E6FAFD"), lin("#D5F4FA"), k)
        if 3.1 <= p.z < 3.72:
            c = lin("#FF9FB4" if math.floor(u) % 2 else "#FFE27A")
        return mix(lin("#FFFFFF"), c * (1 if not night else .85), smooth(.006, .020, e))
    shell(wall, tiles("#F2FBFF", "#A9DDF2", .8), night)
    tub = empty("tub", (-2.55, 2.55, 0))
    white = mat("#FFFFFF", rough=.15, coat=.6)
    N = 72
    prof = [(.62, .12), (.86, .3), (.98, .7), (1.0, 1.02), (1.06, 1.08), (1.02, 1.14), (.93, 1.10), (.88, .8), (.7, .4)]
    v = [Vector((math.copysign(abs(math.cos(a)) ** .7, math.cos(a)) * r * 1.32, math.copysign(abs(math.sin(a)) ** .8, math.sin(a)) * r * .80, z)) for r, z in prof for a in np.linspace(0, 2 * math.pi, N, False)]
    put(mesh_from(v, [[i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j] for i in range(len(prof) - 1) for j in range(N)]), white, parent=tub)
    for sx in (-.8, .8):
        for sy in (-.35, .35):
            ball((sx, sy, .09), (.12, .12, .11), "#FFC93C", tub)
    foam = [((rng.uniform(-1.1, 1.1), rng.uniform(-.55, .55), 1.05 + rng.uniform(0, .16)), rng.uniform(.14, .27)) for _ in range(46)]
    blob("foam", foam, mat("#FFFFFF", rough=.6, sss=.5), None, tub, voxel=.04, iters=3)
    for _ in range(26):
        ball((rng.uniform(-1.2, 1.2), rng.uniform(-.7, .3), 1.3 + rng.random() * .25), rng.uniform(.04, .1), mat("#F4FBFF", rough=.05, coat=1.), tub)
    y = mat("#FFD43B", rough=.3, coat=.4)
    blob("duck", [((.45, -.42, 1.42), (.24, .18, .15)), ((.62, -.42, 1.65), .14), ((.22, -.42, 1.5), (.08, .07, .07))], y, None, tub, voxel=.02)
    ball((.77, -.44, 1.63), (.08, .06, .03), "#FF8A2E", tub)
    ball((.67, -.55, 1.69), .02, "#1E1410", tub)
    rod([(-1.25, .35, 1.0), (-1.25, .35, 1.75), (-1.05, .3, 1.85), (-.85, .2, 1.72)], .055, mat("#D7DEE8", rough=.15, coat=1.), tub)
    # washbasin, mirror and shelf
    bx = 2.55
    lathe([(.30, 0), (.26, .1), (.17, .3), (.15, 1.0), (.3, 1.18), (.62, 1.35), (.70, 1.50), (.66, 1.52), (.52, 1.42), (0, 1.32)], white, (bx, 3.3, 0))
    rod([(bx, 3.75, 1.5), (bx, 3.75, 1.85), (bx, 3.55, 1.92), (bx, 3.38, 1.8)], .05, mat("#D7DEE8", rough=.15, coat=1.))
    lathe([(0, 0), (.09, 0), (.10, .22), (.05, .26), (.03, .34)], mat("#FF7BAC", rough=.3), (bx + .48, 3.35, 1.5))
    lathe([(0, 0), (.10, 0), (.11, .26), (.09, .26), (.08, .03)], mat("#7CD6C6", rough=.3), (bx - .48, 3.35, 1.5))
    for a, c in ((-.2, "#4FA3FF"), (.22, "#FF6B6B")):
        rod([(bx - .48, 3.35, 1.55), (bx - .48 + a, 3.33, 2.05)], .022, c)
        ball((bx - .48 + a * 1.05, 3.31, 2.06), (.035, .05, .08), "#FFFFFF")
    ball((bx, WALL - .06, 3.1), (.82, .06, .98), "#FFC93C")
    ball((bx, WALL - .10, 3.1), (.70, .05, .86), material("mirror", lin("#DDF3FF"), rough=.03, coat=1., emit=.25))
    box((-.2, WALL - .22, 2.45), (1.7, .40, .07), "#FFFFFF", .03)
    plant(-.75, WALL - .24, .48, "#FFC93C", 2.52)
    for i, c in enumerate(["#B58CFF", "#FF9F43", "#5CC96B"]):
        lathe([(0, 0), (.11, 0), (.12, .28 + .06 * i), (.05, .36 + .06 * i), (.05, .44 + .06 * i), (0, .45 + .06 * i)], mat(c, rough=.25, coat=.4), (-.15 + i * .30, WALL - .24, 2.52))
    rod([(-.75, WALL - .12, 2.1), (.35, WALL - .12, 2.1)], .035, mat("#D7DEE8", rough=.15, coat=1.))
    for x, c in ((-.48, "#FF8FA8"), (.10, "#FFE27A")):
        sheet(x - .23, x + .23, 1.05, 2.13, WALL - .17, mat(c, rough=1., sheen=.6), 24, 10, bend=lambda u, k: .02 * math.sin(u * 12), thick=.05)
    window(-1.2, 4.5, 1.7, 1.7, night, "#FFFFFF")
    for i, (x, z) in enumerate(((1.1, 5.1), (2.6, 5.4), (1.9, 6.3))):      # a wooden fish, a star and a boat
        c = ("#FF9F43", "#FFC93C", "#FF6B8F")[i]
        if i == 1:
            star_art(x, WALL - .06, z, .36, c)
        else:
            ball((x, WALL - .06, z), (.40, .06, .26), c)
            me = mesh_from([Vector(q) for q in ((.3, 0, 0), (.68, 0, .24), (.68, 0, -.24))], [[0, 1, 2]])
            put(me, mat(c), (x, WALL - .06, z)).modifiers.new("t", "SOLIDIFY").thickness = .06
            ball((x - .2, WALL - .13, z + .06), .04, "#1E1410")
    rug(["#FFFFFF", "#FFB3C6", "#FFFFFF"], 1.9, .95)
    lathe([(0, 0), (.34, 0), (.40, .75), (.37, .75), (.32, .1)], mat("#F6C58A", rough=.9), (1.35, 3.25, 0))
    blob("tow", [((1.25, 3.2, .78), (.2, .2, .12)), ((1.48, 3.3, .80), (.18, .18, .12))], mat("#B58CFF", rough=1., sheen=.5))
    hanging_lamp(.75, 6.8, "#5CC7B8", night)


def kitchen(night):
    def wall(p, n):
        if 1.6 < p.z < 3.0:
            u, w = p.x / .47, (p.z - 1.6) / .467
            e = min(u % 1, 1 - u % 1, w % 1, 1 - w % 1) * .47
            c = mix(lin("#FFFFFF"), lin("#FFE08A"), smooth(.218, .20, abs(u % 1 - .5) + abs(w % 1 - .5)))
            return mix(lin("#E5D9C4"), c, smooth(.004, .016, e))
        k = smooth(.208, .222, abs((p.x / .9) % 1 - .5))
        return mix(lin("#FFF0C2"), lin("#FFE3A0"), k) if not night else mix(lin("#CDBBF0"), lin("#B9A4E6"), k)
    shell(wall, tiles("#FFF6E6", "#F2A98A", .8), night)
    teal, top = mat("#4FC0AE", rough=.4, coat=.2), "#FFF9F0"
    for x0, w in ((3.05, 3.1), (-5.6, 2.4), (6.0, 2.6), (-7.9, 2.0), (8.3, 1.9)):
        box((x0, 3.4, .1), (w, 1.1, 1.38), teal, .04)
        box((x0, 3.36, 1.48), (w + .1, 1.24, .12), top, .04)
        for i in range(round(w / .78)):
            x = x0 - w / 2 + (i + .5) * w / round(w / .78)
            box((x, 2.83, .22), (w / round(w / .78) - .10, .06, 1.12), "#6AD3C2", .03)
            ball((x + .22, 2.77, 1.12), .05, "#FFC93C")
    # stove with a pot
    box((2.0, 3.35, .1), (1.05, 1.2, 1.40), "#FF8F6B", .05)
    box((2.0, 2.74, .35), (.8, .05, .62), "#5A3A4A", .04)
    rod([(1.65, 2.66, 1.1), (2.35, 2.66, 1.1)], .03, "#FFFFFF")
    for i in range(4):
        ball((1.64 + i * .24, 2.74, 1.30), .055, "#FFFFFF")
    lathe([(0, 0), (.36, 0), (.40, .08), (.40, .46), (.43, .48), (.40, .5)], mat("#F2444F", rough=.2, coat=.7), (2.0, 3.3, 1.60))
    lathe([(.42, 0), (.36, .10), (.12, .17), (0, .18)], mat("#F2444F", rough=.2, coat=.7), (2.0, 3.3, 2.1))
    ball((2.0, 3.3, 2.33), .07, "#FFC93C")
    for d in (-.47, .47):
        ball((2.0 + d, 3.3, 1.98), (.09, .06, .04), "#FFC93C")
    # fruit bowl, jars, board
    lathe([(0, 0), (.18, 0), (.42, .22), (.46, .26), (.40, .24), (.15, .06)], mat("#7CB8FF", rough=.25, coat=.5), (3.35, 3.2, 1.6))
    for x, y, z, r, c in ((-.18, 0, .28, .15, "#F23B3B"), (.14, -.08, .28, .15, "#FF9F2E"), (.02, .1, .36, .15, "#7CC95C"), (-.02, -.14, .36, .13, "#FFD43B"), (.26, .08, .33, .12, "#F23B3B")):
        ball((3.35 + x, 3.2 + y, 1.6 + z), r, mat(c, rough=.25, coat=.5))
    # fridge
    f = empty("fr", (-2.65, 3.2, 0))
    ice = mat("#BFE4FF", rough=.25, coat=.5)
    box((0, 0, .08), (1.5, 1.3, 2.25), ice, .14, parent=f)
    box((0, 0, 2.37), (1.5, 1.3, 1.05), ice, .14, parent=f)
    for z, l in ((1.35, .7), (2.55, .5)):
        rod([(.52, -.76, z), (.52, -.76, z + l)], .045, "#FFFFFF", f)
    heart(-2.95, 2.50, 2.95, .13)
    star_art(-2.45, 2.52, 2.9, .13)
    star_art(-3.0, 2.52, 1.7, .15, "#5CC96B")
    sheet(-2.85, -2.35, 1.35, 1.95, 2.53, "#FFFFFF", thick=.01)
    heart(-2.6, 2.50, 1.66, .11, "#FF9F43")
    # wall cupboards, clock, shelf with jars, pans
    for i, x in enumerate((1.75, 2.62, 3.49)):
        box((x, 3.65, 3.55), (.84, .7, 1.35), teal, .04)
        box((x, 3.28, 3.65), (.70, .05, 1.15), "#6AD3C2", .03)
        ball((x + (.26 if i % 2 == 0 else -.26), 3.24, 3.8), .05, "#FFC93C")
    lathe([(0, 0), (.44, 0), (.50, .05), (.44, .10), (0, .08)], "#FF8F6B", (.55, WALL, 4.35), (math.pi / 2, 0, 0))
    ball((.55, WALL - .09, 4.35), (.39, .02, .39), "#FFFFFF")
    for a in np.arange(12) * math.pi / 6:
        ball((.55 + math.sin(a) * .32, WALL - .12, 4.35 + math.cos(a) * .32), .022, "#5A3A4A")
    rod([(.55, WALL - .13, 4.35), (.55, WALL - .13, 4.60)], .018, "#5A3A4A")
    rod([(.55, WALL - .13, 4.35), (.72, WALL - .13, 4.28)], .022, "#5A3A4A")
    window(-1.45, 4.75, 1.75, 1.75, night, "#FF8F6B")
    box((-.35, WALL - .22, 3.15), (1.9, .42, .07), "#C98A4F", .02)
    for i, c in enumerate(["#FF6B6B", "#FFC93C", "#7CC95C", "#B58CFF"]):
        lathe([(0, 0), (.15, 0), (.16, .05), (.16, .32), (.12, .36)], mat(c, rough=.1, coat=.8), (-1.0 + i * .42, WALL - .24, 3.22))
        lathe([(.14, 0), (.14, .08), (0, .09)], "#FFF9F0", (-1.0 + i * .42, WALL - .24, 3.57))
    box((-.35, 3.45, 0), (1.5, .7, .08), "#C98A4F", .02)
    rod([(-1.0, WALL - .1, 2.75), (.35, WALL - .1, 2.75)], .025, "#8D95A8")
    for x, r, c in ((-.8, .20, "#F2444F"), (-.25, .16, "#4FA3FF"), (.18, .13, "#FFC93C")):
        rod([(x, WALL - .13, 2.75), (x, WALL - .13, 2.35)], .02, "#8D95A8")
        ball((x, WALL - .16, 2.35 - r), (r, .05, r), mat(c, rough=.2, coat=.6))
    # small table with stools at the back
    lathe([(.30, 0), (.10, .06), (.08, .95), (.2, 1.02), (.72, 1.04), (.74, 1.10), (0, 1.12)], "#F6C58A", (-.35, 3.0, 0))
    lathe([(0, 0), (.12, 0), (.14, .28), (.10, .34)], mat("#7CB8FF", rough=.3, coat=.5), (-.35, 2.95, 1.12))
    for i in range(5):
        a = i * 1.25
        rod([(-.35, 2.95, 1.3), (-.35 + .1 * math.cos(a), 2.95 + .1 * math.sin(a), 1.75)], .012, "#4F9A38")
        ball((-.35 + .15 * math.cos(a), 2.93 + .12 * math.sin(a), 1.80 + .06 * (i % 2)), .09, ["#FF7BAC", "#FFC93C", "#FFFFFF"][i % 3])
    rug(["#FFF3D6", "#FFC93C", "#FFF3D6"], 1.9, .9)
    hanging_lamp(1.15, 6.6, "#F2444F", night)


def chalk(text, x, y, z, size, col):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.extrude, cu.bevel_depth, cu.offset = text, size, "CENTER", .006, .004, .012
    cu.materials.append(mat(col, rough=.9))
    ob = link(bpy.data.objects.new("t", cu))
    ob.location, ob.rotation_euler = (x, y, z), (math.pi / 2, 0, 0)


def little_chair(x, y, turn, col):
    e = empty("ch", (x, y, 0))
    e.rotation_euler.z = turn
    c = mat(col, rough=.35, coat=.3)
    box((0, 0, .46), (.56, .52, .08), c, .04, parent=e)
    box((0, .25, .72), (.56, .07, .40), c, .06, parent=e)
    for sx in (-.22, .22):
        rod([(sx, -.2, .46), (sx * 1.1, -.24, 0)], .035, "#F6C58A", e)
        rod([(sx, .24, .9), (sx, .24, .46), (sx * 1.1, .28, 0)], .035, "#F6C58A", e)


def school(night):
    """A play school classroom."""
    a, b = (lin("#CFF0E6"), lin("#BCE7DA")) if not night else (lin("#B9C0EC"), lin("#A7AFE2"))

    def wall(p, n):
        if p.z < 1.45:
            return mix(lin("#FFE3A6"), lin("#FFD585"), smooth(.02, .04, abs((p.x / .7) % 1 - .5) * .7)) * (1 if not night else .85)
        return mix(a, b, smooth(.34, .36, abs((p.x / 1.1) % 1 - .5) * 1.1))
    shell(wall, wood_floor, night)
    box((0, WALL - .05, 1.40), (18, .12, .13), "#FFFFFF", .03)
    # the green board with chalk drawings
    box((-.55, WALL - .06, 2.35), (3.9, .10, 2.35), "#F0B878", .05)
    box((-.55, WALL - .11, 2.48), (3.66, .06, 2.09), mat("#3E8F6E", rough=.85), .01)
    y = WALL - .15
    chalk("A B C", -1.05, y, 3.78, .62, "#FFFFFF")
    chalk("1 2 3", -1.05, y, 2.75, .55, "#FFE27A")
    for r, col in ((.30, "#FFE27A"),):
        rod([(.65 + math.cos(q) * r, y, 3.80 + math.sin(q) * r) for q in np.linspace(0, 2 * math.pi, 25)], .022, col)
        for q in np.arange(8) * math.pi / 4:
            rod([(.65 + math.cos(q) * .38, y, 3.80 + math.sin(q) * .38), (.65 + math.cos(q) * .52, y, 3.80 + math.sin(q) * .52)], .02, col)
    house = [(.30, 2.70), (.30, 3.02), (.65, 3.30), (1.0, 3.02), (1.0, 2.70), (.30, 2.70)]
    for p, q in zip(house, house[1:]):
        rod([(p[0], y, p[1]), ((p[0] + q[0]) / 2, y, (p[1] + q[1]) / 2), (q[0], y, q[1])], .022, "#FFB3C6")
    box((-.55, WALL - .2, 2.27), (3.9, .22, .07), "#F0B878", .02)
    for x, c in ((-1.6, "#FFFFFF"), (-1.35, "#FF9FB4"), (-.2, "#FFE27A")):
        box((x, WALL - .24, 2.34), (.16, .05, .05), c, .02)
    window(2.75, 3.0, 1.7, 2.1, night, "#FFC46B")
    # low shelf with boxes, books and toys on the left
    s = empty("shelf", (-2.95, 3.35, 0))
    for z in (0, .66, 1.32):
        box((0, 0, z), (1.75, .7, .08), "#F6C58A", .02, parent=s)
    for x in (-.87, -.29, .29, .87):
        box((x, 0, 0), (.07, .7, 1.38), "#F6C58A", .02, parent=s)
    for i, c in enumerate(["#FF6B6B", "#FFC93C", "#4FA3FF"]):
        box((-.58 + i * .58, -.06, .10), (.42, .56, .38), c, .05, parent=s)
        star_art(-2.95 - .58 + i * .58, 3.35 - .36, .30, .10, "#FFFFFF")
    for i, c in enumerate(["#5CC96B", "#B58CFF", "#FF9F43", "#4FA3FF"]):
        box((-.76 + i * .115, -.02, .74), (.10, .46, .36 + .05 * (i % 2)), c, .015, parent=s)
    ball((0, -.1, .94), .20, mat("#FF7BAC", rough=.3, coat=.4), s)
    for i, (xx, z, c) in enumerate(((.46, .74, "#4FA3FF"), (.70, .74, "#FFC93C"), (.58, .96, "#5CC96B"))):
        box((xx, -.08, z), (.22, .22, .22), c, .03, parent=s)
    plant(-3.5, 3.35, .55, "#FF8F6B", 1.40)
    ball((-2.55, 3.3, 1.78), .27, mat("#6EC1FF", rough=.3, coat=.4))      # a globe
    for q, r in (((-2.62, 3.08, 1.86), (.13, .05, .10)), ((-2.44, 3.08, 1.70), (.09, .05, .11))):
        ball(q, r, "#6CCB6A")
    lathe([(.0, 0), (.18, 0), (.05, .06), (.03, .14)], "#C98A4F", (-2.55, 3.3, 1.40))
    # hooks with little bags
    box((-3.45, WALL - .08, 3.45), (1.6, .08, .16), "#F0B878", .03)
    for i, c in enumerate(["#FF8FB8", "#4FA3FF", "#6CCB6A"]):
        x = -3.95 + i * .50
        ball((x, WALL - .18, 3.52), .05, "#FFC93C")
        rod([(x - .09, WALL - .2, 3.18), (x, WALL - .2, 3.50), (x + .09, WALL - .2, 3.18)], .02, c)
        blob("hb", [((x, WALL - .24, 2.98), (.20, .12, .22)), ((x, WALL - .26, 2.88), (.21, .13, .14))], mat(c, rough=.6), None, None, voxel=.03)
    # a round table with paper and pencils, and chairs
    for tx, ty in ((2.35, 2.55),):
        lathe([(.42, 0), (.12, .06), (.10, .72), (.25, .78), (.95, .80), (.97, .87), (0, .88)], mat("#FFFFFF", rough=.3, coat=.3), (tx, ty, 0))
        lathe([(.96, .79), (1.0, .82), (.96, .885)], mat("#FF9F43", rough=.35, coat=.3), (tx, ty, 0))
        sheet_ = box((tx - .35, ty - .30, .885), (.48, .36, .012), "#FFF9EC", .004, (0, 0, .25))
        heart(tx - .35, ty - .30, .91, .01)
        lathe([(0, 0), (.12, 0), (.13, .24), (.11, .24), (.10, .04)], mat("#4FA3FF", rough=.3, coat=.4), (tx + .25, ty, .88))
        for i, c in enumerate(["#FF6B6B", "#FFC93C", "#5CC96B", "#B58CFF"]):
            q = i * 1.6
            rod([(tx + .25, ty, .95), (tx + .25 + math.cos(q) * .12, ty + math.sin(q) * .08, 1.34)], .022, c)
    little_chair(1.30, 2.75, 1.35, "#FF8FA8")
    little_chair(3.35, 2.35, -1.2, "#6EC1FF")
    frame(1.75, 5.6, .95, .95, "#FF9FB4", lambda x, y, z: star_art(x, y, z, .28))
    frame(-2.55, 5.0, 1.05, 1.0, "#FFC93C", lambda x, y, z: heart(x, y, z, .24))
    frame(-3.65, 5.3, .9, 1.0, "#5CC7B8", lambda x, y, z: [ball((x + math.cos(q) * .15, y, z + math.sin(q) * .15), (.09, .03, .09), "#FF9F43") for q in np.arange(6) * 1.047] + [ball((x, y - .02, z), (.08, .03, .08), "#FFD43B")])
    bunting(7.1, ["#FFC93C", "#FF6B8F", "#7CB8FF", "#6CCB6A", "#B58CFF"], night)
    hanging_lamp(.75, 6.3, "#FF8F6B", night)
    rug(["#FFF3D6", "#7CC6FF", "#FFF3D6", "#FFC93C", "#FF9FB4"], 2.4, 1.15)


OUT = {"meadow": meadow, "park": park, "garden": garden}
IN = {"room": room, "bathroom": bathroom, "kitchen": kitchen, "school": school}


def shoot(kind, night, out, px, spp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _FL.clear()
    rng.seed(sum(map(ord, kind)))
    sc = bpy.context.scene
    if kind in OUT:
        sky(night)
        OUT[kind](night)
        if night:
            world("#4A5FC0", "#5B4B9A", .42)
            lamp("SUN", (6, -4, 9), (0, 0, 0), .15, 1.5, "#A9BCFF")
            glow = material("fly", lin("#FFE98A"), emit=14.)
            for _ in range(26):
                x, y = rng.uniform(-6, 6), rng.uniform(1.5, 9)
                ball((x, y, gz(x, y) + rng.uniform(.5, 2.6)), .028, glow)
        else:
            world("#BFE0FF", "#FFF0D0", .75)
            lamp("SUN", (-5, -6, 9), (0, 0, 0), .10, 3.6, "#FFEBC4")
    else:
        indoor_light(night)
        IN[kind](night)
    cam = link(bpy.data.objects.new("c", bpy.data.cameras.new("c")))
    cam.location, cam.rotation_euler = (0, -DIST, EYE), (math.pi / 2, 0, 0)
    cam.data.sensor_width = 36
    cam.data.lens = 36 * DIST / (WIDE / UNIT)
    cam.data.shift_y = -((SIZE / 2) - (GROUND - EYE * UNIT)) / WIDE
    sc.camera = cam
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = spp, True, 5, 3
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
    sc.render.resolution_x, sc.render.resolution_y = px, px * SIZE // WIDE
    sc.view_settings.view_transform, sc.view_settings.exposure = "Khronos PBR Neutral", -.10 if kind == "bathroom" else .15
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 93
    sc.render.filepath = os.path.join(out, "%s_%s.jpg" % (kind, "night" if night else "day"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    arg = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    for kind in sys.argv[2].split(","):
        for when in sys.argv[3].split(","):
            t0 = time.time()
            shoot(kind, when == "night", out, arg("--px", 3200), arg("--spp", 48))
            print("DONE", kind, when, round(time.time() - t0), "s", flush=True)
