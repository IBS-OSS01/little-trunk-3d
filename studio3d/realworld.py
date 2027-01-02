"""Famous places of the real world as backgrounds (Sandeep, 2026-12-28: "the background make it real world, choose background of
different place or famous place"): python studio3d/realworld.py OUT_DIR taj,fuji day,night [--px 2560] [--spp 64]

Everything is built and lit here, no photo of anybody is used. Stone, sand, grass and water get their structure from noise, far things
melt into the haze, the skies come from skies.py. The friends play between x = -2 and 2 and up to y = 2 on level ground (z = 0).
Only places that everybody may show: very old buildings and nature. The Eiffel Tower's lights at night are protected, so it has none."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import places as P  # noqa: E402
from toon3d import lin, link, mesh_from, mix, smooth  # noqa: E402

OPEN = .030       # how wide the lens is open in full 3D: the famous building stays easy to recognise
MOOD = {
    #          haze       sun: colour, power, height, side          sky light: above, at the horizon, power     exposure
    "day": ("#C4D9EA", ("#FFF1DC", 4.3, 42, -128), ("#8FB9EA", "#E6EEF5", .95), .10),
    "golden": ("#EFC79C", ("#FFC48A", 3.9, 24, -118), ("#93A4CE", "#F6CFA4", .85), .16),
    "night": ("#202C58", ("#9DB4FF", 1.5, 38, -140), ("#20305F", "#323F70", 1.0), .95)}
NOW = {"mood": "day", "haze": 420.}
_leafy = {}


# ---------------------------------------------------------------- surfaces
def _node(nt, kind, **kw):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _calc(nt, op, a, b=None, clamp=False):
    n = _node(nt, "Math", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is not None:
            n.inputs[i].default_value = v if isinstance(v, (int, float)) else 0
            if not isinstance(v, (int, float)):
                nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def surface(name, cols, scale=1., rough=.8, bump=.0, fine=6., stretch=(1, 1, 1), bricks=None, attr=False, sub=0., emit=0., metal=0., coat=0.):
    """A real-looking surface: colours that change with the noise, a rough skin, joints between stones (bricks = width, height,
    joint, colour, "xz" or "xy"), and haze in front of far things."""
    m = bpy.data.materials.get("R" + name)
    if m:
        return m
    m = bpy.data.materials.new("R" + name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    geo = _node(nt, "TexCoord")
    mp = _node(nt, "Mapping")
    mp.inputs["Scale"].default_value = stretch
    L(geo.outputs["Object"], mp.inputs[0])
    big, small = _node(nt, "TexNoise"), _node(nt, "TexNoise")
    for n, s, d, r in ((big, scale, 5, .6), (small, scale * fine, 6, .65)):
        L(mp.outputs[0], n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = s, d, r
    k = _calc(nt, "ADD", _calc(nt, "MULTIPLY", big.outputs[0], .62), _calc(nt, "MULTIPLY", small.outputs[0], .38))
    ramp = _node(nt, "ValToRGB")
    L(k, ramp.inputs[0])
    el = ramp.color_ramp.elements
    while len(el) < len(cols):
        el.new(.5)
    for i, c in enumerate(cols):
        el[i].position = .34 + .32 * i / max(1, len(cols) - 1)
        el[i].color = (*lin(c), 1)
    col = ramp.outputs[0]
    height = small.outputs[0]
    if attr:
        a = _node(nt, "Attribute", attribute_name="col")
        mx = _node(nt, "Mix", data_type="RGBA", blend_type="MULTIPLY")
        mx.inputs[0].default_value = 1
        L(a.outputs["Color"], mx.inputs[6])
        L(col, mx.inputs[7])
        col = mx.outputs[2]
    if bricks:
        w, h, joint, jc, how = bricks
        sep, com = _node(nt, "SeparateXYZ"), _node(nt, "CombineXYZ")
        L(geo.outputs["Object"], sep.inputs[0])
        if how == "xy":
            L(sep.outputs[0], com.inputs[0]), L(sep.outputs[1], com.inputs[1])
        else:
            L(_calc(nt, "ADD", sep.outputs[0], sep.outputs[1]), com.inputs[0]), L(sep.outputs[2], com.inputs[1])
        b = _node(nt, "TexBrick")
        L(com.outputs[0], b.inputs["Vector"])
        b.inputs["Scale"].default_value, b.inputs["Mortar Size"].default_value, b.inputs["Mortar Smooth"].default_value = 1, joint, .3
        b.inputs["Brick Width"].default_value, b.inputs["Row Height"].default_value = w, h
        b.inputs["Color1"].default_value, b.inputs["Color2"].default_value, b.inputs["Mortar"].default_value = (1, 1, 1, 1), (.78, .78, .78, 1), (0, 0, 0, 1)
        mx = _node(nt, "Mix", data_type="RGBA", blend_type="MULTIPLY")
        mx.inputs[0].default_value = .8
        L(col, mx.inputs[6]), L(b.outputs["Color"], mx.inputs[7])
        m2 = _node(nt, "Mix", data_type="RGBA")
        L(b.outputs["Fac"], m2.inputs[0]), L(mx.outputs[2], m2.inputs[6])
        m2.inputs[7].default_value = (*lin(jc), 1)
        col = m2.outputs[2]
        height = _calc(nt, "SUBTRACT", _calc(nt, "MULTIPLY", small.outputs[0], .5), b.outputs["Fac"])
    L(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value, p.inputs["Metallic"].default_value = rough, metal
    p.inputs["Specular IOR Level"].default_value = .35
    if coat:
        p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value = coat, .12
    if sub:
        p.inputs["Subsurface Weight"].default_value, p.inputs["Subsurface Scale"].default_value = sub, .3
    if emit:
        L(col, p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emit
    if bump:
        bp = _node(nt, "Bump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = min(1., bump), .06 / scale if bump <= 1 else .06 * bump / scale
        L(height, bp.inputs["Height"])
        L(bp.outputs[0], p.inputs["Normal"])
    _air(nt, p.outputs[0], out)
    return m


def _air(nt, shader, out):
    """What is far away melts into the haze of the day."""
    cam, em, ms = _node(nt, "CameraData"), _node(nt, "Emission"), _node(nt, "MixShader")
    em.inputs[0].default_value = (*lin(MOOD[NOW["mood"]][0]), 1)
    em.inputs[1].default_value = .92 if NOW["mood"] != "night" else .8
    far = _calc(nt, "SUBTRACT", 1., _calc(nt, "POWER", 2.71828, _calc(nt, "DIVIDE", _calc(nt, "MULTIPLY", cam.outputs["View Distance"], -1.), NOW["haze"])))
    path = _node(nt, "LightPath")
    nt.links.new(_calc(nt, "MULTIPLY", far, path.outputs["Is Camera Ray"]), ms.inputs[0])
    nt.links.new(shader, ms.inputs[1])
    nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])


def glow(name, col, power):
    m = bpy.data.materials.get("G" + name) or bpy.data.materials.new("G" + name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = p.inputs["Emission Color"].default_value = (*lin(col), 1)
    p.inputs["Emission Strength"].default_value = power
    return m


def water(name, deep, shallow, ripple=.12, scale=2.2, stretch=(1, 2.6, 1)):
    """Water that mirrors what stands behind it."""
    m = surface(name, (deep, shallow), .25, .05, 0)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Specular IOR Level"].default_value = 1.
    geo, mp, n1, bp = _node(nt, "TexCoord"), _node(nt, "Mapping"), _node(nt, "TexNoise"), _node(nt, "Bump")
    nt.links.new(geo.outputs["Object"], mp.inputs[0])
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(mp.outputs[0], n1.inputs["Vector"])
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = scale, 4
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = ripple, .1
    nt.links.new(n1.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], p.inputs["Normal"])
    return m


# ---------------------------------------------------------------- shapes
def put(me, m, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, flat=False):
    if flat:
        me.shade_flat()
    return P.put(me, m, loc, rot, parent)


def block(loc, size, m, parent=None, rot=(0, 0, 0), top=1., bevel=0.):
    """A box; loc = the middle of its bottom, top = how wide it still is up there."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    v = [(sx * x * k, sy * y * k, h) for h, k in ((0, 1), (z, top)) for sy in (-1, 1) for sx in (-1, 1)]
    ob = put(mesh_from([Vector(q) for q in v], [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]), m, loc, rot, parent, True)
    if bevel:
        md = ob.modifiers.new("b", "BEVEL")
        md.width, md.segments = bevel, 2
    return ob


def turned(profile, m, loc=(0, 0, 0), parent=None, seg=48, flat=False, rot=(0, 0, 0)):
    ob = P.lathe(profile, m, loc, rot, parent, seg)
    if flat:
        ob.data.shade_flat()
    return ob


def curve(aw, ah, point=.32, n=14):
    """An arch: points from the left foot over the top to the right foot. point = how sharp it is (0 = round)."""
    r = aw / 2 * (1 + point)
    a0 = math.acos(min(1, (r - aw / 2) / r))
    rise = r * math.sin(a0)
    spring = max(.02, ah - rise)
    left = [(-aw / 2 + r - r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(0, a0, n)]
    return [(-aw / 2, 0.)] + left + [(-x, z) for x, z in left[::-1][1:]] + [(aw / 2, 0.)]


def arch_wall(w, h, aw, ah, deep, m, inner=None, loc=(0, 0, 0), turn=0., parent=None, point=.32, sill=0.):
    """A wall (seen from -y) with one real arched niche or gate in it. inner = what its back wall is made of (None: open)."""
    pts = [(x, z + sill) for x, z in curve(aw, ah, point)]
    n = len(pts)
    v = [Vector((x, 0, z)) for x, z in pts] + [Vector((x, 0, h)) for x, z in pts] + [Vector((x, deep, z)) for x, z in pts]
    f = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1) if abs(pts[i][0] - pts[i + 1][0]) > 1e-6]
    f += [[i, 2 * n + i, 2 * n + i + 1, i + 1] for i in range(n - 1)]
    k = len(v)
    v += [Vector(q) for q in ((-w / 2, 0, 0), (-aw / 2, 0, 0), (-aw / 2, 0, h), (-w / 2, 0, h), (aw / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (aw / 2, 0, h))]
    f += [[k, k + 1, k + 2, k + 3], [k + 4, k + 5, k + 6, k + 7]]
    if sill:
        v += [Vector(q) for q in ((-aw / 2, 0, 0), (aw / 2, 0, 0), (aw / 2, 0, sill), (-aw / 2, 0, sill))]
        f += [[k + 8, k + 9, k + 10, k + 11]]
    ob = put(mesh_from(v, f), m, loc, (0, 0, turn), parent, True)
    if inner:
        put(mesh_from([Vector((x, deep, z)) for x, z in pts], [list(range(n))]), inner, loc, (0, 0, turn), parent, True)
    return ob


def ground(colfun, m, y0=-8., y1=60., wide=1.1, zfun=None, nx=200, ny=220, x0=9.):
    """The land from the camera to far away, finer near the camera. colfun(x, y) tints it."""
    v = []
    for i in range(ny + 1):
        y = y0 + (y1 - y0) * (i / ny) ** 2.4
        for j in range(nx + 1):
            x = (j / nx - .5) * 2 * (x0 + wide * (y - y0))
            v.append(Vector((x, y, zfun(x, y) if zfun else 0.)))
    me = mesh_from(v, [[i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j] for i in range(ny) for j in range(nx)])
    if colfun:
        tint(me, colfun)
    return put(me, m)


def tint(me, colfun):
    c = np.ones((len(me.vertices), 4), np.float32)
    for i, q in enumerate(me.vertices):
        c[i, :3] = colfun(q.co.x, q.co.y, q.co.z) if colfun.__code__.co_argcount == 3 else colfun(q.co.x, q.co.y)
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())


def trail(m, y0=-8., y1=2.7, wide=60., seed=0., rough=.22):
    """The bare ground where the friends stand; its far edge is uneven like a real path."""
    n = 420
    xs = np.linspace(-wide / 2, wide / 2, n)
    v = [Vector((x, y0, .008)) for x in xs] + [Vector((x, edge(x, y1, seed, rough), .008)) for x in xs] + [Vector((x, edge(x, y1, seed, rough) + .1, -.03)) for x in xs]
    return put(mesh_from(v, [[k * n + i, k * n + i + 1, k * n + n + i + 1, k * n + n + i] for k in range(2) for i in range(n - 1)]), m)


def edge(x, y1=2.7, seed=0., rough=.22):
    return y1 + rough * (noise.noise(Vector((x * .55, seed, 0))) * 1.6 + .5 * noise.noise(Vector((x * 2.7, seed, 1))) + .2 * noise.noise(Vector((x * 9, seed, 2))))


def beyond(y1=2.7, seed=0.):
    """For lawn(): grass only behind the edge of the trail."""
    return lambda x, y: np.array([b > edge(a, y1, seed) - .03 * math.sin(a * 40) for a, b in zip(x, y)])


def ridge(x, y, seed=0., octaves=6):
    """Height of real-looking mountains, 0 to about 1."""
    return noise.ridged_multi_fractal(Vector((x, y, seed)), 1., 2.05, octaves, 1., 2.) / 2.6


# ---------------------------------------------------------------- plants
def grass(n, where, tall=.12, cols=("#3E6B23", "#7E9A3E"), dry="#B9AE62", dryness=.12, seed=5, zfun=None):
    """Fine blades of real grass. where(rnd) -> x, y or None."""
    r = np.random.default_rng(seed)
    xy = where(r, n)
    n = len(xy)
    z = np.zeros(n) if zfun is None else np.array([zfun(a, b) for a, b in xy])
    clump = np.array([.65 + .7 * (.5 + .5 * noise.noise(Vector((a * 1.7, b * 1.7, 3)))) for a, b in xy])
    h = tall * r.uniform(.5, 1.25, n) * clump * (1 + .035 * np.clip(xy[:, 1], 0, 60))
    lean = r.normal(0, .42, (n, 2)) * h[:, None]
    p = np.zeros((n, 4, 3), np.float32)
    for i, (k, b) in enumerate(((0, 0), (.4, .16), (.75, .52), (1., 1.))):
        p[:, i, 0], p[:, i, 1], p[:, i, 2] = xy[:, 0] + lean[:, 0] * b, xy[:, 1] + lean[:, 1] * b, z - .01 + h * k * (1 - .12 * b)
    a, b, d = lin(cols[0]), lin(cols[1]), lin(dry)
    k = r.random(n)[:, None]
    c = a * (1 - k) + b * k
    c = np.where((r.random(n) < dryness)[:, None], d, c) * r.uniform(.75, 1.2, n)[:, None]
    cu = bpy.data.hair_curves.new("grass")
    cu.add_curves([4] * n)
    cu.points.foreach_set("position", p.ravel())
    w = (.0042 + .0016 * np.clip(xy[:, 1] + 3, 0, 30) ** .5)[:, None] * np.array([1, .9, .6, .1])
    (cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", w.astype(np.float32).ravel())
    cu.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[c, np.ones(n)].astype(np.float32).ravel())
    cu.materials.append(surface("blade", ("#FFFFFF", "#FFFFFF"), 1, .55, attr=True))
    return link(bpy.data.objects.new("grass", cu))


def lawn(y0, y1, keep=None, power=1.8):
    """Where the grass of a lawn stands: thick in front, thinner far away. keep(x, y) -> True where grass may be (arrays)."""
    def where(r, n):
        y = y0 + (y1 - y0) * r.random(n) ** power
        x = r.uniform(-1, 1, n) * (3.2 + (y + 9) * .60)
        ok = keep(x, y) if keep else np.ones(n, bool)
        return np.c_[x, y][ok]
    return where


def _tree(kind, seed):
    """One tree of a kind, about 1 high: (mesh of wood, mesh of leaves). Made once and used many times."""
    r = np.random.default_rng(seed)
    wood, leaf = [], []       # (a, b, ra, rb); (point, size)

    def grow(a, d, long, rad, level):
        n = 4 if level < 2 else 3
        for i in range(n):
            b = a + d * long / n
            wood.append((a, b, rad * (1 - .5 * i / n), rad * (1 - .5 * (i + 1) / n)))
            a = b
            d = d + r.normal(0, bend, 3) + np.array([0, 0, up])
            d /= np.linalg.norm(d)
            if level < deep and i >= first[min(level, 1)]:
                for _ in range(many[level]):
                    s = np.cross(d, r.normal(size=3))
                    s /= np.linalg.norm(s) + 1e-9
                    e = d * math.cos(fork) + s * math.sin(fork)
                    grow(b, e / np.linalg.norm(e), long * r.uniform(.52, .74), rad * .5, level + 1)
        if level >= deep - 1:
            leaf.append(a)

    if kind == "broad":
        bend, up, deep, first, many, fork, count, size, puff = .13, .05, 4, (1, 0), (3, 2, 2, 1), .82, 60000, .0100, .040
        grow(np.zeros(3), np.array([.03, 0, 1.]), .52, .040, 0)
    elif kind == "blossom":
        bend, up, deep, first, many, fork, count, size, puff = .16, .03, 4, (2, 0), (4, 3, 2, 1), .90, 90000, .0062, .026
        grow(np.zeros(3), np.array([.10, 0, 1.]), .50, .042, 0)
    elif kind == "acacia":
        bend, up, deep, first, many, fork, count, size, puff = .13, .02, 3, (3, 1), (5, 2, 2), .80, 42000, .0075, .045
        grow(np.zeros(3), np.array([.05, 0, 1.]), .62, .034, 0)
        leaf = [np.array([q[0] * 1.15, q[1] * 1.15, .86 * q[2] + .13]) for q in leaf if q[2] > .5]
    elif kind == "cypress":
        wood.append((np.zeros(3), np.array([0, 0, .9]), .016, .004))
        k = r.random(700) ** .8
        a = r.random(700) * 2 * math.pi
        w = .085 * np.sin(math.pi * np.clip(k * .93 + .06, 0, 1) ** .62) ** .8
        leaf, count, size, puff = [np.array([math.cos(b) * c, math.sin(b) * c, .05 + .95 * q]) for q, b, c in zip(k, a, w * r.uniform(.6, 1, 700))], 24000, .0085, .012
    elif kind == "fir":
        wood.append((np.zeros(3), np.array([0, 0, .98]), .020, .003))
        for z in np.linspace(.13, .97, 19):
            m = int(5 + 9 * (1 - z))
            for a in np.arange(m) * 2 * math.pi / m + r.random() * 6:
                long = (.21 * (1 - z) ** .9 + .012) * r.uniform(.72, 1.12)
                e = np.array([math.cos(a) * long, math.sin(a) * long, z - .25 * long + .02])
                wood.append((np.array([0, 0, z + .02]), e, .004, .001))
                leaf += [np.array([0, 0, z + .02]) * (1 - q) + e * q for q in np.linspace(.2, 1, 7)]
        count, size, puff = 42000, .0072, .009
    v, f = [], []
    for a, b, ra, rb in wood:
        d = b - a
        s = np.cross(d, (.3, .9, .1))
        s /= np.linalg.norm(s) + 1e-9
        t = np.cross(d, s)
        t /= np.linalg.norm(t) + 1e-9
        o, m = len(v), 8 if ra > .008 else 4
        for q, rad in ((a, ra), (b, rb)):
            v += [tuple(q + (s * math.cos(j * 2 * math.pi / m) + t * math.sin(j * 2 * math.pi / m)) * rad) for j in range(m)]
        f += [[o + j, o + (j + 1) % m, o + m + (j + 1) % m, o + m + j] for j in range(m)]
    bark = mesh_from([Vector(q) for q in v], f)
    cen = np.array(leaf)[r.integers(len(leaf), size=count)] + r.normal(0, puff, (count, 3)) * (1, 1, .75 if kind != "acacia" else .28)
    d = r.normal(size=(count, 3)) + (0, 0, .5)
    d /= np.linalg.norm(d, axis=1)[:, None]
    u = np.cross(d, r.normal(size=(count, 3)))
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(d, u)
    s = (size * r.uniform(.6, 1.35, count))[:, None]
    q = np.stack([cen - u * s, cen - w * s * .55 + d * s * .2, cen + u * s, cen + w * s * .55 + d * s * .2], 1).reshape(-1, 3)
    me = bpy.data.meshes.new("leaves")
    o = np.arange(count)[:, None] * 4
    me.from_pydata(q.tolist(), [], (o + [0, 1, 2, 3]).tolist())
    c = np.repeat(np.c_[np.repeat(r.uniform(.62, 1.25, count)[:, None], 3, 1) * (1 + r.normal(0, .06, (count, 3))), np.ones(count)], 4, 0).astype(np.float32)
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    return bark, me


GREEN = {"broad": ("#426A26", "#86A944"), "blossom": ("#E9A9BC", "#FBE3EA"), "acacia": ("#4B5E26", "#8A8F45"), "cypress": ("#22401F", "#44632D"), "fir": ("#27482B", "#547A45")}


def tree(kind, x, y, tall, z=0., seed=1, cols=None):
    k = kind, seed % 3, cols
    if k not in _leafy:
        bark, me = _tree(kind, seed % 3 + 11)
        bark.materials.append(surface("bark", ("#4A3526", "#84684C"), 9, .95, .6))
        me.materials.append(surface("leaf" + kind + str(cols), cols or GREEN[kind], 2.2, .5, attr=True, sub=.25))
        _leafy[k] = bark, me
    for me in _leafy[k]:
        ob = link(bpy.data.objects.new("tree", me))
        ob.location, ob.scale, ob.rotation_euler = (x, y, z), (tall,) * 3, (0, 0, seed * 2.4)


# ---------------------------------------------------------------- sky and light
def air(mood, haze, sky=0):
    NOW["mood"], NOW["haze"] = mood, haze
    path = os.path.join(HERE, "skies", "%s%d.jpg" % (mood, sky))
    im = bpy.data.images.load(path)
    w, h = im.size
    far, k = 3000., 3009. / 2340 * 2800 / w
    top, low = P.EYE + (h - 40 * w / 2800) * k, P.EYE - 40 * w / 2800 * k
    x = w / 2 * k
    me = mesh_from([Vector(q) for q in ((-x, far, low), (x, far, low), (x, far, top), (-x, far, top))], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name="uv")
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = q
    m = bpy.data.materials.new("skyplate")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em, tx = _node(nt, "OutputMaterial"), _node(nt, "Emission"), _node(nt, "TexImage")
    tx.image = im
    nt.links.new(tx.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    ob = P.put(me, m)
    ob.visible_diffuse = ob.visible_shadow = False
    return ob


def light(mood, friends=False):
    """friends: with somebody in the picture, a soft light from behind draws a bright edge around them."""
    haze, (col, power, el, az), (up, low, amb), exposure = MOOD[mood]
    P.world(up, low, amb)
    e, a = math.radians(el), math.radians(az)
    P.lamp("SUN", (math.sin(a) * math.cos(e) * 9, math.cos(a) * math.cos(e) * 9, math.sin(e) * 9), (0, 0, 0), .012 if mood != "night" else .04, power, col)
    P.lamp("SUN", (2.5, -9, 2.6), (0, 0, 1), .9, .5 if mood != "night" else .55, "#FFF1E0" if mood != "night" else "#FFD9B0")      # from our side, so no face is dark
    if friends:
        P.lamp("SUN", (5.0, 7.0, 5.0), (0, 0, .6), .2, 1.3 if mood != "night" else .9, "#FFE2BC" if mood != "night" else "#A9BCFF")
    return exposure


# ---------------------------------------------------------------- the places
def taj(night):
    """The Taj Mahal in Agra, India (1653)."""
    air("night" if night else "day", 1100, 0)
    white = surface("marble", ("#D9CDBB", "#F3ECE0", "#FFFBF3"), .35, .42, .15, bricks=(1.5, .8, .012, "#B9AC98", "xz"))
    plain = surface("marble2", ("#E3D9C9", "#F6F0E6", "#FFFCF5"), .5, .38, .1)
    dark = surface("niche", ("#8E8374", "#B9AD9C"), .5, .7, .1)
    inlay = surface("inlay", ("#6F5A48", "#8E7660"), 2, .6)
    U, Y = .68, 150.          # one metre there, and how far away it stands
    e = bpy.data.objects.new("taj", None)
    link(e)
    e.location, e.scale = (0, Y, 0), (U,) * 3
    block((0, 47, 0), (300, 120, 1.2), surface("redstone", ("#8A4A35", "#B26A4C"), .3, .85, .3, bricks=(3, 1, .02, "#6A3A2A", "xz")), e)
    block((0, 47, 1.2), (95, 95, 5.5), white, e, bevel=.25)
    for i in range(23):
        arch_wall(4.1, 5.0, 2.9, 4.1, .35, plain, white, ((i - 11) * 4.1, -.55, 1.3), 0, e)
    z0, half, cut = 6.7, 28.5, 9.
    # the four sides and the four cut corners
    for turn in (0, math.pi / 2, -math.pi / 2):
        s = bpy.data.objects.new("side", None)
        link(s, e)
        s.location, s.rotation_euler = (0, 47, z0), (0, 0, turn)
        arch_wall(20, 29, 12.2, 21.5, 5., white, dark, (0, -half - 1.4, 0), 0, s)      # the great gate
        for x in (-10.2, 10.2):
            turned([(.55, 0), (.55, 31), (.9, 31.3), (.4, 32.2), (.55, 33.4), (.1, 35.4), (0, 36)], plain, (x, -half - 1.4, 0), s, 12)
        block((0, -half - .7, 0), (20.4, 1.4, 1.), plain, s)
        block((0, -half + .6, 28.4), (20.6, 4., 1.2), plain, s)
        arch_wall(7.0, 13., 4.6, 9.6, .8, dark, surface("deep", ("#4A4238", "#6E6354"), .5, .8), (0, -half + 3.4, 0), 0, s)
        for x in (-14.75, 14.75):
            for z in (0, 11.5):
                arch_wall(9.4, 11.3, 6.3, 9.0, 2.6, white, dark, (x, -half, z), 0, s)
        block((0, -half + 1, 22.8), (39, 2.2, 1.5), plain, s)
        for k in (-1, 1):      # lines of dark stone around the great gate
            block((k * 7.7, -half - 1.46, 1), (.35, .1, 24.6), inlay, s)
            block((k * 9.0, -half - 1.46, 1), (.22, .1, 26.6), inlay, s)
        block((0, -half - 1.46, 25.4), (15.8, .1, .35), inlay, s)
        block((0, -half - 1.46, 27.4), (18.2, .1, .22), inlay, s)
    for k in (-1, 1):
        for z in (0, 11.5):
            arch_wall(cut * 1.414, 11.3, 6.3, 9.0, 2.6, white, dark, (k * (half - cut / 2), 47 - half + cut / 2, z0 + z), k * math.pi / 4, e)
        block((k * (half - cut / 2), 47 - half + cut / 2 + .6, z0 + 22.8), (cut * 1.414 + .4, 1.6, 1.5), plain, e, (0, 0, k * math.pi / 4))
    v = [Vector((x, y, h)) for h in (0, 23.4) for x, y in ((-19.5, -28), (19.5, -28), (28, -19.5), (28, 19.5), (19.5, 28), (-19.5, 28), (-28, 19.5), (-28, -19.5))]
    put(mesh_from([q + Vector((0, 47 + .8, z0)) for q in v], [list(range(8, 16))]), plain, parent=e, flat=True)
    # the great dome on its drum, and the four small ones
    bulb = lambda r, h: [(r * .93, 0), (r * 1.0, h * .10), (r * 1.045, h * .24), (r * 1.02, h * .38), (r * .93, h * .52), (r * .78, h * .65), (r * .57, h * .77), (r * .34, h * .87), (r * .14, h * .95), (0, h)]

    def round_(prof, n=40):      # a smooth line through a few points
        p = np.array(prof)
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        q = np.linspace(0, t[-1], n)
        k = np.ones(5) / 5
        a, b = np.interp(q, t, p[:, 0]), np.interp(q, t, p[:, 1])
        a[2:-2], b[2:-2] = np.convolve(a, k, "valid"), np.convolve(b, k, "valid")
        return list(zip(a, b))
    turned([(9.6, 0), (9.6, 11.2), (10.1, 11.4), (10.1, 12.2), (9.4, 12.4)], white, (0, 47, z0 + 23), e, 64)
    turned(round_(bulb(9.9, 22.5)), plain, (0, 47, z0 + 35.2), e, 96)
    turned([(9.95, 0), (10.15, .3), (10.15, 1.1), (9.9, 1.4)], inlay, (0, 47, z0 + 36.3), e, 96)
    gold = surface("gold", ("#B98A3A", "#E8C56A"), 2, .3, metal=.9)
    turned([(3.4, 0), (2.4, .5), (1.1, .8), (.5, 1.5)], plain, (0, 47, z0 + 57), e, 32)
    turned([(.25, 0), (.9, 1.2), (.25, 2.3), (.7, 3.2), (.2, 4), (.35, 4.7), (.08, 5.4), (0, 8.6)], gold, (0, 47, z0 + 58), e, 20)

    def kiosk(x, y, z, r, h):      # a little dome on eight columns
        for a in np.arange(8) * math.pi / 4 + .39:
            turned([(.085 * r, 0), (.07 * r, h)], plain, (x + math.cos(a) * r * .86, y + math.sin(a) * r * .86, z), e, 8)
        turned([(r * .9, 0), (r * 1.32, .02 * h), (r * 1.3, .10 * h), (r * .95, .22 * h)], plain, (x, y, z + h), e, 32)
        turned([(r * 1.05, 0), (r * 1.05, .12 * r), (0, .13 * r)], plain, (x, y, z - .05), e, 24)
        turned(round_(bulb(r * .95, r * 1.75), 24), plain, (x, y, z + h * 1.18), e, 40)
        turned([(.05 * r, 0), (.1 * r, .2 * r), (0, .9 * r)], gold, (x, y, z + h * 1.18 + r * 1.7), e, 10)
    for x in (-15.6, 15.6):
        for y in (-15.6, 15.6):
            kiosk(x, 47 + y, z0 + 23.4, 4.1, 7.2)
    for x in (-45.5, 45.5):
        for y in (2, 92):
            turned([(2.9, 0), (2.5, 11), (3.4, 11.3), (3.4, 12.2), (2.4, 12.3), (2.1, 22), (3.0, 22.3), (3.0, 23.2), (2.05, 23.3), (1.75, 32), (2.7, 32.4), (2.7, 33.2), (1.3, 33.3)], white, (x, y, z0), e, 28)
            kiosk(x, y, z0 + 33.2, 1.75, 3.1)
    # the garden: a long pool, stone paths, lawns and cypresses
    red = surface("path", ("#A86F55", "#C98F70", "#D8A98A"), .9, .8, .35, bricks=(1.1, .55, .018, "#8A5C48", "xy"))
    lawnm = surface("lawn", ("#33501D", "#557A2C", "#6F8F3A"), .6, .95, .4)
    half_ = lambda x: abs(x)
    ground(None, lawnm, -8, 157, .8)
    block((0, 74, -.99), (7.6, 166, 1.0), red)
    block((0, 1.2, -.985), (60, 6.4, 1.0), red)
    block((0, 88, -.96), (60, 5, 1.0), red)
    stone = surface("rim", ("#CDBFA9", "#EADFCB"), 1.2, .6, .2)
    for x in (-1.98, 1.98):
        block((x, 80, 0), (.36, 146, .16), stone)
    block((0, 6.9, 0), (4.3, .36, .16), stone)
    wm = water("pool", "#16323A", "#2B5560", .05, 1.6)
    put(mesh_from([Vector(q) for q in ((-1.8, 7, .07), (1.8, 7, .07), (1.8, 153, .07), (-1.8, 153, .07))], [[0, 1, 2, 3]]), wm)
    for y in np.arange(12, 150, 6.5):
        for x in (-5.4, 5.4):
            tree("cypress", x, y, 3.3 + .3 * math.sin(y), 0, int(y))
    r = np.random.default_rng(4)
    for i in range(46):
        k = -1 if i % 2 else 1
        y = r.uniform(40, 160)
        tree("broad", k * (15 + y * .16 + r.uniform(0, 34)), y, r.uniform(9, 14), 0, i)
    grass(150000, lawn(4.5, 60, lambda x, y: (np.abs(x) > 3.85)), .10, ("#35591E", "#7C9E3C"))
    for x in (-3.86, 3.86):
        block((x, 78, 0), (.12, 148, .06), stone)


# ---------------------------------------------------------------- more parts
def struts(lines, m, parent=None, loc=(0, 0, 0)):
    """Iron bars, all in one mesh: lines = [(a, b, thickness)]."""
    v, f = [], []
    for a, b, r in lines:
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        s = d.cross(Vector((.31, .87, .39))).normalized() * r
        t = d.cross(s).normalized() * r
        o = len(v)
        v += [a + s, a + t, a - s, a - t, b + s, b + t, b - s, b - t]
        f += [[o + i, o + (i + 1) % 4, o + 4 + (i + 1) % 4, o + 4 + i] for i in range(4)]
    return put(mesh_from(v, f), m, loc, parent=parent, flat=True)


def palm(x, y, tall, z=0., seed=1, lean=.12):
    k = "palm", seed % 3
    if k not in _leafy:
        r = np.random.default_rng(seed % 3 + 4)
        v, f, n = [], [], 40
        for i in range(n + 1):
            k_ = i / n
            rad = .030 * (1 - .42 * k_) + .016 * math.exp(-k_ * 14) + .0028 * (i % 2)
            for j in range(12):
                a = j * math.pi / 6
                v.append(Vector((lean * k_ ** 2 + math.cos(a) * rad, math.sin(a) * rad, k_)))
        f = [[i * 12 + j, i * 12 + (j + 1) % 12, i * 12 + 12 + (j + 1) % 12, i * 12 + 12 + j] for i in range(n) for j in range(12)]
        bark = mesh_from(v, f)
        bark.materials.append(surface("palmbark", ("#6E5B46", "#A08A6C"), 14, .95, .6, stretch=(1, 1, 4)))
        v, f, c = [], [], []
        for i in range(26):
            a, up = i * 2.4, r.uniform(-.35, 1.1)
            d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
            p, long, shade = Vector((lean, 0, 1.)), r.uniform(.42, .56), r.uniform(.7, 1.2)
            m = 34
            for q in range(m):
                p = p + d * long / m
                d = (d + Vector((0, 0, -.055 - .02 * q / m))).normalized()
                side = d.cross(Vector((0, 0, 1))).normalized()
                w = .17 * math.sin(math.pi * min(1, .12 + q / m * .88)) ** .6
                for s in (-1, 1):
                    tip = p + side * s * w + d * w * .55 - Vector((0, 0, w * r.uniform(.25, .6)))
                    o = len(v)
                    v += [p - d * .006, p + d * .006, tip]
                    f.append([o, o + 1, o + 2])
                    c += [[shade * r.uniform(.85, 1.15)] * 3 + [1]] * 3
        me = mesh_from(v, f)
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(c, np.float32).ravel())
        me.materials.append(surface("palmleaf", ("#3E5F22", "#7C9640"), 3, .45, attr=True, sub=.2))
        _leafy[k] = bark, me
    for me in _leafy[k]:
        ob = link(bpy.data.objects.new("palm", me))
        ob.location, ob.scale, ob.rotation_euler = (x, y, z), (tall,) * 3, (0, 0, seed * 1.9)


def mountains(height, m, x0, x1, y0, y1, colfun, nx=420, ny=170):
    """A range of mountains: height(x, y) -> z; colfun(z, steep, x, y) -> colour."""
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    z = np.array([[height(x, y) for x in xs] for y in ys])
    gy, gx = np.gradient(z, ys[1] - ys[0], xs[1] - xs[0])
    steep = 1 - 1 / np.sqrt(1 + gx * gx + gy * gy)
    v = [Vector((xs[j], ys[i], z[i, j])) for i in range(ny + 1) for j in range(nx + 1)]
    me = mesh_from(v, [[i * (nx + 1) + j, i * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j + 1, (i + 1) * (nx + 1) + j] for i in range(ny) for j in range(nx)])
    c = np.array([[*colfun(z[i, j], steep[i, j], xs[j], ys[i]), 1] for i in range(ny + 1) for j in range(nx + 1)], np.float32)
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    return put(me, m)


def snowy(line, rock=("#5B5A5C", "#8B8580"), green=None, white="#F4F7FC", top=1.):
    """Colour of a mountain: snow above the line where it is not too steep, rock, and green at its foot."""
    a, b, w = lin(rock[0]), lin(rock[1]), lin(white)

    def col(z, steep, x, y):
        k = .5 + .5 * noise.noise(Vector((x / 9 / top, y / 9 / top, z / 5 / top)))
        c = mix(a, b, k)
        if green:
            c = mix(lin(green), c, smooth(line * .30, line * .62, z + 14 * top * (k - .5)))
        return mix(c, w, smooth(line * .9, line * 1.12, z + 26 * top * (k - .5)) * smooth(.62, .40, steep))
    return col


def rocky(name="rocky"):
    return surface(name, ("#C9C9C9", "#FFFFFF"), .05, .95, .8, fine=9, attr=True)


def lake(y0, y1, z, name="lake", deep="#1D4353", shallow="#3F7783", wide=1.0, ripple=.10, scale=1.5, x=0.):
    return put(mesh_from([Vector(q) for q in ((x - 14 - wide * y0, y0, z), (x + 14 + wide * y0, y0, z), (x + 14 + wide * y1, y1, z), (x - 14 - wide * y1, y1, z))], [[0, 1, 2, 3]]), water(name, deep, shallow, ripple, scale))


def lantern(x, y, night, tall=3.4, col="#2B2F33"):
    m = surface("iron" + col, (col, col), 1, .45, metal=.3)
    turned([(.16, 0), (.16, .12), (.09, .2), (.05, .5), (.04, tall * .78), (.08, tall * .79), (.03, tall * .81), (.03, tall * .84), (.11, tall * .86)], m, (x, y, 0), seg=16)
    turned([(.09, 0), (.14, .34), (0, .35)], glow("lantern%d" % night, "#FFE3A8", 9. if night else .5), (x, y, tall * .86), seg=16)
    turned([(.17, 0), (.10, .10), (.02, .14), (.02, .22), (0, .23)], m, (x, y, tall * .86 + .34), seg=16)
    if night:
        P.lamp("POINT", (x, y - .3, tall * .9), (0, 0, 0), .15, 90, "#FFC98A")


def wild(n, where, cols, tall=.16, seed=3, zfun=None, size=.026):
    """Small wild flowers between the grass: five petals and a yellow heart, all in one mesh."""
    r = np.random.default_rng(seed)
    v, f, c = [], [], []
    for x, y in where(r, n):
        z = (zfun(x, y) if zfun else 0) + tall * r.uniform(.6, 1.2)
        s, a0, col = size * r.uniform(.7, 1.3) * (1 + .03 * max(0, y)), r.random() * 6, lin(cols[r.integers(len(cols))]) * r.uniform(.85, 1.1)
        tip = Vector((r.normal(0, .3), -.45 + r.normal(0, .25), 1)).normalized()
        u = tip.cross(Vector((1, 0, 0))).normalized()
        w = tip.cross(u)
        q0 = Vector((x, y, z))
        for i in range(5):
            a = a0 + i * 1.2566
            d, e = u * math.cos(a) + w * math.sin(a), u * -math.sin(a) + w * math.cos(a)
            o = len(v)
            v += [q0, q0 + d * s * .7 + e * s * .42 + tip * s * .12, q0 + d * s * 1.15 + tip * s * .1, q0 + d * s * .7 - e * s * .42 + tip * s * .12]
            f.append([o, o + 1, o + 2, o + 3])
            c += [[*(col * .8), 1], [*col, 1], [*col, 1], [*col, 1]]
        o = len(v)
        v += [q0 + (u * math.cos(k) + w * math.sin(k)) * s * .24 + tip * s * .15 for k in np.arange(6) * 1.047]
        f.append(list(range(o, o + 6)))
        c += [[*lin("#E8B92E"), 1]] * 6
    me = mesh_from(v, f)
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(c, np.float32).ravel())
    return put(me, surface("petal", ("#F2F2F2", "#FFFFFF"), 3, .6, attr=True, sub=.2))


def eiffel(night):
    """The Eiffel Tower in Paris, France (1889), from the park in front of it. Never with its lights at night: those are protected."""
    air("night" if night else "day", 2600, 1)
    iron = surface("iron", ("#46362A", "#644E3B", "#775F49"), .2, .6, .1)
    U, Y = .285, 278.
    e = link(bpy.data.objects.new("eiffel", None))
    e.location, e.scale = (0, Y, 0), (U,) * 3
    Z = [0, 57.6, 115.7, 190, 276, 300]
    outer = lambda z: float(np.interp(z, [0, 20, 40, 57.6, 80, 100, 115.7, 140, 165, 190, 220, 250, 276, 300], [62.4, 52.5, 43.6, 36.8, 28.6, 22.8, 19.4, 15.2, 12.2, 10.0, 7.9, 6.2, 5.1, 3.0]))
    inner = lambda z: float(np.interp(z, [0, 20, 40, 57.6, 80, 100, 115.7, 140, 165, 190], [37.4, 31.0, 25.0, 20.4, 14.8, 10.8, 8.4, 5.0, 2.2, 0.]))
    bars = []
    levels = list(np.linspace(0, 53, 9)) + list(np.linspace(62, 111, 9)) + list(np.linspace(120, 190, 13))
    for a, b in zip(levels, levels[1:]):
        if a in (53., 111.):
            a, b = a, b
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = lambda i, j, z: (sx * (outer(z) if i else inner(z)), sy * (outer(z) if j else inner(z)), z)
                for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    bars.append((q(i, j, a), q(i, j, b), .85 - .0022 * a))
                for (i, j), (k, l) in (((0, 0), (0, 1)), ((0, 0), (1, 0)), ((1, 1), (0, 1)), ((1, 1), (1, 0))):
                    t = .42 - .001 * a
                    bars += [(q(i, j, a), q(k, l, b), t), (q(k, l, a), q(i, j, b), t), (q(i, j, b), q(k, l, b), t)]
                    mid = lambda z: tuple((s + r) / 2 for s, r in zip(q(i, j, z), q(k, l, z)))
                    bars.append((mid(a), mid(b), t * .6))
    top = list(np.linspace(190, 274, 19))
    for a, b in zip(top, top[1:]):
        for (i, j), (k, l) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            A, B = outer(a), outer(b)
            bars += [((i * A, j * A, a), (i * B, j * B, b), .52), ((i * A, j * A, a), (k * B, l * B, b), .24), ((k * A, l * A, a), (i * B, j * B, b), .24), ((i * B, j * B, b), (k * B, l * B, b), .24)]
    for turn in range(4):      # the great arches between the feet
        c, s = math.cos(turn * math.pi / 2), math.sin(turn * math.pi / 2)
        w = lambda x, y, z: (c * x - s * y, s * x + c * y, z)
        old = None
        for a in np.linspace(.12, math.pi - .12, 34):
            d = lambda z: -(outer(z) - .5)
            p1, p2 = (37.5 * math.cos(a), 11 + 39 * math.sin(a)), (34.2 * math.cos(a), 10 + 35.4 * math.sin(a))
            now = w(p1[0], d(p1[1]), p1[1]), w(p2[0], d(p2[1]), p2[1])
            if old:
                bars += [(old[0], now[0], .55), (old[1], now[1], .55), (old[0], now[1], .26), (old[1], now[0], .26), (now[0], now[1], .26)]
            old = now
    struts(bars, iron, e)
    for z, h, w in ((53, 9., 38.6), (111, 6.5, 20.8), (272, 6, 8.2)):
        for a in range(4):
            s = link(bpy.data.objects.new("s", None), e)
            s.rotation_euler = (0, 0, a * math.pi / 2)
            block((0, -w + 1.2, z), (2 * w, 2.4, h * .34), iron, s)
            block((0, -w + .8, z + h * .80), (2 * w + 1.6, 3., h * .16), iron, s)
            n = int(w / 1.5)
            struts([((x, -w + .4, z + h * .3), (x, -w + .4, z + h * .82), .24) for x in np.linspace(-w, w, n * 2 + 1)], iron, s)
        block((0, 0, z + h * .3), (2 * w - 3, 2 * w - 3, h * .2), iron, e)
    block((0, 0, 278), (9, 9, 9), iron, e, top=.7)
    turned([(3, 0), (3, 4), (1.6, 7), (.8, 8), (.7, 20), (.35, 21), (.3, 36), (0, 37)], iron, (0, 0, 287), e, 12)
    stone = surface("feet", ("#A99B86", "#CFC2AC"), .5, .8, .2, bricks=(2.4, 1.1, .03, "#857762", "xz"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            block((sx * 50, sy * 50, -4), (29, 29, 7), stone, e, top=.9)
    # the park: lawns, sandy paths, rows of trees and old houses far away
    lawnm = surface("lawn", ("#33501D", "#557A2C", "#6F8F3A"), .6, .95, .4)
    sand = surface("gravel", ("#BBA685", "#D3C1A0", "#E0D1B4"), 1.6, .95, .5, fine=22)
    ground(None, sand, -8, 560, 1.1)
    for x0, x1, y0, y1 in ((-7.0, 7.0, 6.2, 250), (-60, -11.5, 6.2, 250), (11.5, 60, 6.2, 250)):
        block(((x0 + x1) / 2, (y0 + y1) / 2, -.95), (x1 - x0, y1 - y0, 1.0), lawnm)
    r = np.random.default_rng(8)
    for k in (-1, 1):
        for i in range(34):
            tree("broad", k * (15.5 + 3.5 * (i % 2)), 13 + i * 6.6, 7.6 + r.uniform(-.7, .9), 0, i + 3 * k)
        for i in range(40):
            tree("broad", k * r.uniform(30, 120), r.uniform(200, 330), r.uniform(12, 18), 0, i)
    wall, roof = surface("house", ("#C9BCA4", "#E3D8C2"), .3, .8, .1), surface("slate", ("#4B5663", "#6A7684"), .6, .6)
    pane = surface("pane", ("#39424C", "#5B6672"), .4, .2) if not night else glow("pane", "#FFD48A", 1.4)
    for i in range(46):
        x, w, h = (i - 22.5) * 17, 16.4, 17 + 5 * r.random()
        if abs(x) < 34:
            continue
        y = 430 + r.uniform(0, 14)
        block((x, y, 0), (w, 14, h), wall)
        block((x, y, h), (w, 14, 4.6), roof, top=.72)
        for a in np.arange(-3, 4) * 2.2:
            for b in range(5):
                if not night or r.random() < .45:
                    block((x + a, y - 7.05, 2 + b * (h - 3) / 5), (.95, .1, 1.9), pane)
    for x in (-8.9, 8.9):
        for y in (10, 26, 46, 72):
            lantern(x, y, night)
    grass(150000, lawn(6.3, 60, lambda x, y: (np.abs(x) < 6.95) | (np.abs(x) > 11.6)), .10, ("#35591E", "#7C9E3C"))
    wild(900, lawn(6.4, 30, lambda x, y: np.abs(x) < 6.9), ("#FFFFFF", "#FFF4C8"), .10, size=.022)


def pyramids(night):
    """The pyramids of Giza in Egypt (about 2,500 years before our era)."""
    air("night" if night else "golden", 1500, 0)
    st = lambda s: surface("blocks%.2f" % s, ("#A07C50", "#C9A26C", "#DDBA86"), .06 / s, .95, 1., fine=8, bricks=(2.6 * s, 1.5 * s, .10 * s, "#7A5C38", "xz"))
    smoothm = surface("casing", ("#CDB082", "#E8D2A8"), .1, .8, .3)
    r = np.random.default_rng(3)

    def pyramid(x, y, base, h, turn, steps=64, cap=False):
        """Built in steps like the real one, with worn edges."""
        v, f = [], []
        for i in range(steps):
            for z, k in ((i, i), (i + 1, i)):
                w = base / 2 * (1 - k / steps) + .001
                m = 14
                ring = [(-w + 2 * w * j / m, -w) for j in range(m)] + [(w, -w + 2 * w * j / m) for j in range(m)] + [(w - 2 * w * j / m, w) for j in range(m)] + [(-w, w - 2 * w * j / m) for j in range(m)]
                for a, b in ring:
                    q = 1 - .010 * base / max(w, .5) * r.random() * (i < steps - 3)
                    v.append(Vector((a * q, b * q, h * z / steps)))
        n = 56
        for i in range(2 * steps - 1):
            f += [[i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j] for j in range(n)]
        put(mesh_from(v, f), st(base / 160), (x, y, -1.), (0, 0, turn), flat=True)
        if cap:
            block((x, y, h * .76 - 1), (base * .27, base * .27, h * .245), smoothm, rot=(0, 0, turn), top=.01)
    pyramid(-20, 285, 128, 84, .30, 74)
    pyramid(62, 420, 136, 98, .34, 70, True)
    pyramid(-132, 480, 80, 50, .32, 44)
    for i, (x, y) in enumerate(((22, 232), (38, 246), (55, 262))):
        pyramid(x, y, 19, 11, .3, 14)
    dune = lambda x, y: smooth(4, 26, y) * (2.6 * noise.noise(Vector((x / 26, y / 34, 1))) + 1.0 * noise.noise(Vector((x / 9, y / 13, 4)))) - .6 * smooth(4, 30, y)
    sand = surface("sand", ("#C89A60", "#DDB57C", "#EBCB96"), .5, .95, .55, fine=9, stretch=(1, 3.2, 1))
    ground(None, sand, -8, 900, 1.2, dune, 260, 300)
    rock = surface("sandrock", ("#9E7A4E", "#CBA672"), 1.6, .95, 1.)
    for i in range(30):
        x, y, s = r.uniform(-14, 14), r.uniform(4, 30), r.uniform(.08, .38)
        if abs(x) > 1.8:
            boulder(x, y, dune(x, y), s, rock, i)
    for x, y, h, k in ((-7.2, 13, 7.5, 1), (-8.6, 15.5, 6.0, 2), (10.2, 19, 8.2, 0), (12.0, 17.5, 6.4, 1), (-16, 30, 8, 2)):
        palm(x, y, h, dune(x, y) - .1, k)
    grass(5000, lambda r_, n: np.concatenate([r_.normal((x, y), (.75, .75), (n // 5, 2)) for x, y in ((-7.4, 13), (-8.4, 15), (10.2, 19), (11.8, 17.6), (5.2, 6.5))]), .30, ("#7D7A3A", "#A59A55"), "#CDB878", .4, zfun=dune)


def boulder(x, y, z, s, m, seed):
    v, f = P.sphere_arrays(24, 16)
    q = [Vector((p.x * 1.25, p.y, p.z * .72)) * (s * (1 + .38 * noise.noise(p * 1.3 + Vector((seed * 3.1, 0, 0))) + .14 * noise.noise(p * 3.4 + Vector((seed, 5, 0))))) for p in v]
    return put(mesh_from(q, f), m, (x, y, z + s * .25), (0, 0, seed * 1.7))


def fuji(night):
    """Mount Fuji in Japan, behind a lake, when the cherry trees flower."""
    air("night" if night else "day", 2300, 1)
    X, Y, H = -18., 1150., 330.

    def h(x, y):
        d = math.hypot(x - X, (y - Y) * 1.0)
        a = math.atan2(y - Y, x - X)
        k = H * 1.18 * math.exp(-d / 270.) - 34
        groove = 5.5 * noise.noise(Vector((a * 9, d / 160, 0))) + 3.5 * noise.noise(Vector((a * 23, d / 90, 2)))
        z = k - abs(groove) * smooth(8, 90, d) * 1.6
        return min(z, H * 1.02 + 3.0 * noise.noise(Vector((x / 9, y / 9, 0))))

    def col(z, steep, x, y):
        a = math.atan2(y - Y, x - X)
        k = noise.noise(Vector((a * 14, 1, 0))) + .5 * noise.noise(Vector((a * 41, 2, 0)))
        c = mix(lin("#3C4B4A"), lin("#5C5B62"), smooth(30, 170, z))
        return mix(c, lin("#F6F9FF"), smooth(-10, 14, z - 185 + 58 * k))
    mountains(h, rocky("fujirock"), -760, 760, 520, 1300, col, 460, 150)
    hills = lambda x, y: -6 + 30 * smooth(300, 420, y) * (.55 + .9 * noise.noise(Vector((x / 150, y / 200, 7))) + .25 * noise.noise(Vector((x / 40, y / 50, 1))))
    wood = lambda z, s, x, y: mix(lin("#22382A"), lin("#48603C"), .5 + .9 * noise.noise(Vector((x / 7, y / 7, z / 5))))
    mountains(hills, rocky("hills"), -480, 480, 300, 560, wood, 420, 90)
    lake(10.6, 420, -.55, "lake", "#25506A", "#4C86A0", 1.3, .07, .55)
    shore = lambda x, y: -1.4 * smooth(9.2 + .8 * math.sin(x * .5), 12.4, y)
    ground(None, surface("lawn", ("#3A5A22", "#5F8432", "#7C9A44"), .6, .95, .4), -8, 13.5, 1.1, shore, 160, 120)
    path = surface("gravel", ("#A79C8B", "#C6BCAB", "#D9D0C0"), 1.6, .95, .5, fine=22)
    trail(path)
    rock = surface("greyrock", ("#6B6B69", "#A3A29C"), 1.6, .95, 1.)
    r = np.random.default_rng(2)
    for i in range(46):
        x = r.uniform(-15, 15)
        boulder(x, 10.2 + .8 * math.sin(x * .5) + r.uniform(-.3, .8), -.45, r.uniform(.14, .42), rock, i)
    for i, (x, y, s) in enumerate(((-5.6, 7.4, 6.6), (6.0, 6.8, 7.0), (-11.5, 9.0, 7.5), (12.4, 8.6, 7.8), (-17.5, 7.6, 7.4), (18.5, 8.0, 7.2))):
        tree("blossom", x, y, s, shore(x, y) - .05, i + 1)
    grass(140000, lawn(2.3, 11, beyond(), 1.2), .13, ("#3F6A22", "#86AA42"), zfun=shore)
    wild(900, lawn(2.9, 9.4, beyond(2.9), 1.2), ("#FFFFFF", "#F7C9D6", "#FFF0A8"), .13, zfun=shore)
    petals = lambda r_, n: np.c_[r_.normal(0, 5, n), r_.uniform(-3, 8, n)]
    wild(700, petals, ("#F6C6D3", "#FBE0E7"), .012, 9, size=.022)


def greatwall(night):
    """The Great Wall of China, on top of green mountains (about 1570)."""
    air("night" if night else "day", 900, 0)
    base = lambda x, y: ridge(x / 210, y / 210, 3.3, 5)
    away = lambda y: smooth(26, 90, y)

    def h(x, y):
        z = -16 + 66 * base(x, y) * smooth(30, 260, y) + 120 * smooth(200, 600, y) * base(x / 1.5 + 40, y / 1.5) ** 1.3
        return z - 14 * smooth(30, 0, abs(x)) * smooth(150, 40, y) + 3 * noise.noise(Vector((x / 14, y / 14, 0)))
    wood = lambda z, s, x, y: mix(mix(lin("#2C4422"), lin("#6B8440"), .5 + .9 * noise.noise(Vector((x / 5, y / 5, z / 4)))), lin("#8F8570"), smooth(.36, .5, s))
    mountains(h, rocky("greenhills"), -420, 420, 24, 760, wood, 520, 330)
    r = np.random.default_rng(6)
    n = 0
    while n < 900:
        y = 26 + 200 * r.random() ** 1.3
        x = r.uniform(-1, 1) * (14 + y * .62)
        if abs(x) > 5.4 + .02 * y:
            tree("broad" if n % 3 else "fir", x, y, r.uniform(3.4, 6.0), h(x, y) - .3, n)
            n += 1
    brick = surface("wallbrick", ("#857A68", "#A89C86", "#BDB19A"), 1.1, .92, .6, bricks=(.62, .26, .016, "#6B6152", "xz"))
    floor = surface("wallfloor", ("#8E8472", "#ADA28D", "#C2B7A2"), .9, .9, .5, bricks=(.92, .92, .018, "#6F6656", "xy"))
    cap = surface("wallcap", ("#9A8F7C", "#BFB49F"), 1.4, .9, .4)

    def wall(pts, w, k=1., teeth=True):
        """A wall along points (x, y, z): the way on top and a parapet with teeth on both sides."""
        for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
            d = Vector((x1 - x0, y1 - y0, 0))
            long, a, tilt = d.length, math.atan2(d.y, d.x), math.atan2(z1 - z0, d.length)
            e = link(bpy.data.objects.new("w", None))
            e.location, e.rotation_euler = (x0, y0, z0), (0, -tilt, a)
            full = math.hypot(long, z1 - z0) * 1.012
            block((full / 2, 0, -7 * k), (full, w, 7 * k), floor if k == 1 else cap, e)
            for s in (-1, 1):
                block((full / 2, s * (w / 2 + .17 * k), -7 * k), (full, .36 * k, 7.75 * k), brick if k == 1 else cap, e)
                if teeth:
                    m = max(1, int(full / (1.55 * k)))
                    for i in range(m):
                        block(((i + .5) * full / m, s * (w / 2 + .17 * k), .75 * k), (1.0 * k, .36 * k, .62 * k), brick if k == 1 else cap, e)
                        if k == 1:
                            block(((i + .5) * full / m, s * (w / 2 + .17 * k), 1.37), (1.08, .46, .07), cap, e)

    def tower(x, y, z, s, turn=0.):
        e = link(bpy.data.objects.new("t", None))
        e.location, e.rotation_euler, e.scale = (x, y, z), (0, 0, turn), (s,) * 3
        b = brick if s > .8 else cap
        for a in range(4):
            q = link(bpy.data.objects.new("q", None), e)
            q.rotation_euler = (0, 0, a * math.pi / 2)
            arch_wall(3.4, 5.6, 1.8, 3.1, 1.2, b, surface("darkgate", ("#2A2620", "#3B352C"), 1, .9), (0, -4.2, 0), 0, q, 0.)
            for x_ in (-2.95, 2.95):
                arch_wall(2.5, 5.6, .85, 1.5, .9, b, surface("darkgate", ("#2A2620", "#3B352C"), 1, .9), (x_, -4.2, 0), 0, q, 0., 1.9)
            block((0, -4.2, 5.6), (8.7, .6, .35), cap, q)
            for i in range(6):
                block((-3.6 + i * 1.44, -4.2, 5.95), (.95, .4, .85), b, q)
        block((0, 0, -9), (8.4, 8.4, 9), b, e)
        block((0, 0, 5.5), (8.2, 8.2, .3), cap, e)
        block((0, 0, 5.8), (4.6, 4.6, 2.1), b, e)
        tiles_ = surface("rooftiles", ("#4E4A46", "#6E6860"), 2, .8, .4)
        put(mesh_from([Vector(q) for q in ((-3, -3, 7.8), (3, -3, 7.8), (3, 3, 7.8), (-3, 3, 7.8), (-1.6, 0, 9.5), (1.6, 0, 9.5))], [[0, 1, 5, 4], [2, 3, 4, 5], [1, 2, 5], [3, 0, 4], [3, 2, 1, 0]]), tiles_, parent=e, flat=True)
    wall([(0, -9, 0), (0, 13, 0)], 8.4)
    wall([(0, 13, 0), (0, 24, 2.6)], 8.4)
    tower(0, 29, 2.8, 1.05)
    # the wall goes on over the mountains
    way, x, y = [], 8., 36.
    for i in range(46):
        a = 1.15 * math.sin(i * .33 + .5) + .1
        x, y = x + 11.5 * math.sin(a), y + 9.5
        way.append((x, y))
    line = [(x, y, h(x, y) + 3.2) for x, y in way]
    line = [(x, y, sum(q[2] for q in line[max(0, i - 1):i + 2]) / len(line[max(0, i - 1):i + 2])) for i, (x, y, z) in enumerate(line)]
    wall([(0, 33, 2.8)] + line, 4.4, .82)
    for i in (5, 12, 19, 27, 35, 43):
        tower(*line[i], .95 + .01 * i, .4 * i)
    way2 = [(-34 - 9 * i - 14 * math.sin(i * .6), 120 + 11 * i) for i in range(26)]
    line2 = [(x, y, h(x, y) + 3.4) for x, y in way2]
    wall(line2, 4.4, .9)
    for i in (1, 8, 15, 23):
        tower(*line2[i], 1.1, .3 * i)


def london(night):
    """Big Ben and the Houses of Parliament in London (1859), across the river Thames."""
    air("night" if night else "day", 1300, 1)
    stone = surface("goldstone", ("#A98C5E", "#C9AC7A", "#DCC394"), .35, .85, .25, bricks=(1.6, .8, .02, "#8C7147", "xz"))
    trim = surface("goldtrim", ("#C2A673", "#E2CB9C"), .8, .8, .2)
    slate = surface("slate", ("#3D4650", "#5E6A75"), .7, .55, .2)
    gold = surface("gold", ("#B98A3A", "#E8C56A"), 2, .35, metal=.8)
    pane = glow("lit", "#FFCE85", 2.2) if night else surface("glass", ("#2F363C", "#59636B"), .4, .15)
    U = .62
    e = link(bpy.data.objects.new("bigben", None))
    e.location, e.scale = (7.5, 146, 1.2), (.545,) * 3
    w = 6.1
    block((0, 0, 0), (12.2, 12.2, 55), stone, e)
    for a in range(4):
        s = link(bpy.data.objects.new("s", None), e)
        s.rotation_euler = (0, 0, a * math.pi / 2)
        for x in np.linspace(-w + .5, w - .5, 8):
            block((x, -w - .18, 0), (.34, .5, 55), trim, s)
        for z in np.arange(5, 55, 7.):
            block((0, -w - .2, z), (12.4, .55, .5), trim, s)
            for x in (-3.55, -2.0, 2.0, 3.55, 0):
                arch_wall(1.3, 5.4, .62, 4.2, .35, stone, pane if not night else surface("darkpane", ("#20242A", "#30353C"), 1, .3), (x, -w - .1, z + .8), 0, s, None if False else .3)
        # the clock
        block((0, -w - .7, 55), (13.6, 1.4, 13.4), stone, s)
        for q in (-1, 1):
            block((q * 6.4, -w - 1.2, 54), (1.1, 1.1, 17.4), trim, s)
            turned([(.6, 0), (.7, .5), (.12, 4), (0, 4.2)], trim, (q * 6.4, -w - 1.2, 71.4), s, 8)
        c = link(bpy.data.objects.new("clock", None), s)
        c.location, c.rotation_euler = (0, -w - 1.42, 61.8), (math.pi / 2, 0, 0)
        turned([(4.25, 0), (4.25, .22), (3.62, .24), (3.62, .05)], gold, (0, 0, 0), c, 64)
        turned([(3.64, 0), (3.64, .06), (0, .07)], glow("dial", "#FFF3D2", 2.6) if night else surface("dial", ("#EDE8DA", "#F8F5EC"), 1, .5), (0, 0, 0), c, 64)
        ink = surface("ink", ("#1B2333", "#28324A"), 1, .5)
        for i in range(60):
            b, long = i * math.pi / 30, .62 if i % 5 == 0 else .22
            block((math.sin(b) * (3.35 - long / 2), math.cos(b) * (3.35 - long / 2), .07), (.16 if i % 5 == 0 else .06, long, .04), ink, c, (0, 0, -b))
        turned([(2.42, .06), (2.42, .11), (2.34, .11), (2.34, .06)], ink, (0, 0, 0), c, 48)
        for b, long, t in ((-.98, 1.9, .30), (1.05, 3.0, .17)):      # ten past ten
            block((math.sin(b) * long * .42, math.cos(b) * long * .42, .14), (t, long * 1.16, .05), ink, c, (0, 0, -b))
        # the belfry with its tall openings
        for x in np.linspace(-4.8, 4.8, 7):
            arch_wall(1.6, 6.2, .95, 5.2, .7, trim, surface("belfry", ("#2A2520", "#40382E"), 1, .9) if not night else glow("belfry", "#FFD9A0", .7), (x, -w - .1, 68.6), 0, s, .3)
        block((0, -w - .2, 74.6), (13.2, .9, .8), trim, s)
    block((0, 0, 68), (11.6, 11.6, 7), stone, e)
    block((0, 0, 75.2), (13, 13, 9.5), slate, e, top=.56)
    block((0, 0, 84.7), (6.8, 6.8, 3.6), gold, e)
    block((0, 0, 88.3), (7.4, 7.4, 11), slate, e, top=.05)
    turned([(.4, 0), (.5, 1), (.12, 1.6), (.1, 4.6), (0, 4.8)], gold, (0, 0, 98.6), e, 10)
    # the long palace beside the river
    p = link(bpy.data.objects.new("palace", None))
    p.location, p.scale = (0, 138, 1.2), (U,) * 3
    x = 26.
    for side in (1, -1):
        for i in range(24):
            a = side * (x + i * 6.4) if side > 0 else 2 - x * .1 - i * 6.4 - 4
            tall = 23 if i % 6 else 30
            block((a, 4, 0), (6.4, 14, tall), stone, p)
            for z in (1.5, 8.6, 15.6):
                for q in (-1.5, 1.5):
                    arch_wall(3.0, 6.6, 1.7, 5.4, .5, stone, pane if (not night or (i * 7 + int(z) + int(q)) % 3) else surface("darkpane", ("#20242A", "#30353C"), 1, .3), (a + q, -3.3, z), 0, p, .3)
                block((a, -3.4, z + 6.4), (6.4, .5, .45), trim, p)
            for q in (-3.2, 0):
                block((a + q, -3.6, 0), (.7, .9, tall + 1.5), trim, p)
                turned([(.55, 0), (.6, .4), (.1, 4.4), (0, 4.6)], trim, (a + q, -3.6, tall + 1.5), p, 8)
            block((a, 4, tall), (6.4, 13, 5.5), slate, p, top=.45)
    v = link(bpy.data.objects.new("victoria", None), p)      # the big square tower at the other end
    v.location = (-128, 60, 0)
    block((0, 0, 0), (22, 22, 84), stone, v)
    for a, b in ((-11, -11), (11, -11), (11, 11), (-11, 11)):
        turned([(2.4, 0), (2.4, 90), (2.8, 90.5), (2.6, 92), (.3, 101), (0, 102)], trim, (a, b, 0), v, 8)
    # river, far bank with its wall and trees, and the promenade on our side
    lake(9, 131, -1.5, "thames", "#32443F", "#5F7268", 1.5, .16, .9)
    bank = surface("bank", ("#7C7466", "#A49A88"), .6, .9, .4, bricks=(2, .8, .03, "#5D564A", "xz"))
    block((0, 141, -3), (520, 22, 4.2), bank)
    for i in range(16):
        tree("broad", 90 + i * 9, 131.6 + (i % 2), 8 + (i % 3), 1.2, i)
        tree("broad", -100 - i * 9, 131.6 + (i % 2), 8 + (i % 3), 1.2, i)
    r = np.random.default_rng(5)
    far = surface("farhouse", ("#9D9484", "#C4BBAA"), .2, .8)
    for i in range(60):
        block((r.uniform(-330, 330), r.uniform(270, 380), 0), (r.uniform(14, 30), 16, r.uniform(12, 26)), far)
    arch = surface("bridge", ("#4E6B57", "#7E9A82"), .6, .7, .2)
    for i in range(6):      # Westminster Bridge with its green arches
        q = link(bpy.data.objects.new("b", None))
        q.location, q.rotation_euler = (27 + 0 * i, 131 - 11 - i * 20.5, -1.7), (0, 0, -math.pi / 2)
        arch_wall(20.5, 6.2, 17.6, 4.6, 6., arch, None, (0, 0, 0), 0, q, 0.)
        block((0, 3, 6.2), (20.5, 6.4, .5), bank, q)
        block((0, -.1, 6.7), (20.5, .3, .9), arch, q)
        lamp_ = link(bpy.data.objects.new("l", None), q)
        turned([(.12, 0), (.07, 2.4), (.28, 2.5), (.3, 3.0), (0, 3.2)], arch if not night else glow("bridgelamp", "#FFDDA0", 5.), (10.2, 0, 7.4), lamp_, 10)
    pave = surface("pave", ("#8F8C85", "#ACA89F", "#C2BEB4"), .9, .85, .35, bricks=(1.25, .8, .014, "#6E6B64", "xy"))
    block((0, 0, -1), (90, 17, 1.0), pave)
    granite = surface("granite", ("#8B8B88", "#B5B4AF"), 3, .7, .2, fine=12)
    block((0, 8.2, 0), (90, .55, .95), granite, bevel=.04)
    block((0, 8.2, .95), (90, .75, .14), granite, bevel=.03)
    for i in range(-4, 5):
        block((i * 5.2 + 2.6, 8.2, 0), (.9, .9, 1.3), granite, bevel=.04)
        lantern(i * 5.2 + 2.6, 8.2 - .0, night, 2.9 if abs(i * 5.2 + 2.6) > 1 else 2.4) if i % 1 == 0 else None
    for s in (-1, 1):
        tree("broad", s * 11, 6.0, 8.4, 0, 3 + s)


def liberty(night):
    """The Statue of Liberty in New York (1886) on her island."""
    air("night" if night else "day", 2000, 0)
    green = surface("copper", ("#5F9383", "#7DB3A0", "#9CCBB8"), .35, .7, .25)
    U = .60
    e = link(bpy.data.objects.new("liberty", None))
    e.location, e.scale = (0, 150, 2.0), (U,) * 3
    st = surface("pedestal", ("#A8977C", "#C9BA9E", "#DBCDB3"), .4, .85, .35, bricks=(2.4, 1.2, .035, "#887860", "xz"))
    v = [Vector((math.cos(a) * r_, math.sin(a) * r_, 0)) for i in range(22) for a, r_ in [(i * math.pi / 11 + math.pi / 22 * 0, 34 if i % 2 else 25)]]
    top = [q * .96 + Vector((0, 0, 9)) for q in v]
    n = len(v)
    put(mesh_from(v + top, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n, 2 * n))]), st, parent=e, flat=True)
    block((0, 0, 9), (27, 27, 6), st, e, top=.86)
    block((0, 0, 15), (20, 20, 21), st, e, top=.80)
    for a in range(4):
        s = link(bpy.data.objects.new("s", None), e)
        s.rotation_euler = (0, 0, a * math.pi / 2)
        for x in np.linspace(-4.8, 4.8, 5):
            block((x, -8.6, 23), (1.1, 1.1, 9), st, s)
        block((0, -8.5, 23), (12, .6, 9), surface("deepshade", ("#4A4236", "#6A5F4E"), 1, .9), s)
        block((0, -9.2, 19), (16.5, 1.2, 1.2), st, s)
    block((0, 0, 32), (19.5, 19.5, 1.6), st, e)
    block((0, 0, 33.6), (17, 17, 5), st, e, top=.94)
    block((0, 0, 38.6), (18.4, 18.4, 1.4), st, e)
    # the lady: her gown falls in deep folds; one arm up with the torch, a tablet in the other
    f = link(bpy.data.objects.new("lady", None), e)
    f.location, f.rotation_euler = (0, 0, 40), (0, 0, .10)
    M, K = 160, 110
    vs = []
    for i in range(K + 1):
        z = 33.5 * i / K
        rx = float(np.interp(z, [0, 2, 8, 15, 20, 24, 28, 31, 32.6, 33.5], [6.0, 5.7, 5.2, 4.9, 4.7, 4.7, 4.9, 3.9, 1.9, 1.45]))
        ry = float(np.interp(z, [0, 2, 8, 15, 20, 24, 28, 31, 32.6, 33.5], [5.0, 4.8, 4.2, 3.8, 3.6, 3.5, 3.5, 2.8, 1.7, 1.45]))
        for j in range(M):
            a = j * 2 * math.pi / M
            deep = float(np.interp(z, [0, 6, 18, 23, 30, 33.5], [.62, .60, .42, .28, .20, 0.]))
            slant = a + .018 * z * math.sin(a + .6)
            fold = abs(math.sin(slant * 9 + .6 * math.sin(z * .22))) ** .7 * .75 + abs(math.sin(slant * 17 + z * .10)) * .35
            over = .55 * smooth(17.5, 18.4, z + 2.2 * math.sin(a - .5)) * smooth(29, 26, z)
            q = 1 + over / rx
            vs.append(Vector((math.cos(a) * (rx * q - deep * fold), math.sin(a) * (ry * q - deep * fold), z)))
    put(mesh_from(vs, [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(K) for j in range(M)]), green, parent=f)
    B = lambda c, r_, rot=(0, 0, 0): P.ball(c, r_, green, f, rot)
    P.tube("arm", [(-3.4, -.4, 29), (-4.9, -.8, 33.5), (-5.5, -.9, 38), (-5.6, -.9, 43)], [2.1, 1.65, 1.15, .75], green, f)
    for k in range(7):      # the sleeve
        a = k * .9
        P.tube("sl", [(-3.6 + math.cos(a), -.5 + math.sin(a), 28), (-4.6 + 1.1 * math.cos(a), -.8 + 1.1 * math.sin(a), 32), (-5.2 + .9 * math.cos(a), -.9 + .9 * math.sin(a), 35.5)], [.7, .6, .15], green, f)
    B((-5.6, -.95, 43.5), (.85, .85, .95))
    turned([(.35, 0), (.5, 2.2), (1.5, 3.3), (1.75, 3.6), (1.75, 4.2), (1.2, 4.2)], green, (-5.6, -.95, 43.4), f, 24)
    fl = glow("torch", "#FFC95A", 5.) if night else surface("flame", ("#D9A23A", "#F6CF6E"), 1, .25, metal=.7)
    P.ball((-5.6, -.95, 49.2), (1.05, 1.05, 1.9), fl, f)
    P.tube("arm2", [(3.6, -.5, 28.6), (5.2, -1.4, 25), (5.0, -3.2, 22.6), (3.6, -4.4, 22.9)], [1.9, 1.7, 1.2, .7], green, f)
    block((4.6, -3.9, 20.6), (4.3, .9, 7.4), green, f, (.16, -.22, .25), bevel=.12)
    B((0, -.2, 36.3), (1.75, 1.95, 2.45))                     # head
    B((0, -.9, 35.0), (1.15, 1.1, 1.0))
    B((0, -2.12, 36.2), (.26, .42, .62))
    for s in (-1, 1):
        B((s * .72, -1.86, 36.75), (.42, .22, .16))
        B((s * 1.35, .2, 36.2), (.75, 1.5, 1.7))
    B((0, -1.98, 35.2), (.48, .2, .13))
    B((0, .9, 36.4), (1.9, 1.6, 2.0))
    turned([(2.0, 0), (2.25, .1), (2.3, 1.15), (2.0, 1.2)], green, (0, 0, 37.4), f, 48)
    for k in range(7):
        a = math.radians(-66 + 22 * k)
        d = Vector((math.sin(a), -.12, math.cos(a) * .95 + .25)).normalized()
        P.tube("ray", [Vector((0, -.3, 38.0)) + d * 1.6, Vector((0, -.3, 38.0)) + d * 5.4], [.34, .06], green, f)
    # her island, the water of the harbour, the city far away
    lawnm = surface("lawn", ("#33501D", "#557A2C", "#6F8F3A"), .6, .95, .4)
    bank = surface("bank", ("#7C7466", "#A49A88"), .6, .9, .4, bricks=(2, .8, .03, "#5D564A", "xz"))
    turned([(63, -4), (62, 1.6), (60, 1.7), (59, 2.0), (0, 2.05)], bank, (0, 158, 0), seg=96)
    turned([(58, 2.06), (0, 2.1)], lawnm, (0, 158, 0), seg=64)
    r = np.random.default_rng(2)
    for i in range(80):
        a = r.uniform(math.pi, 2 * math.pi) if i % 2 else r.uniform(0, 2 * math.pi)
        d = r.uniform(38, 55)
        x, y = math.cos(a) * d, 158 + math.sin(a) * d
        if abs(x) > 13 or y > 158:
            tree("broad", x, y, r.uniform(6, 9.5), 2, i)
    lake(8, 900, -1.5, "harbour", "#1F4257", "#477488", 1.4, .15, .8)
    tones = [surface("tower%d" % i, c, .05, .5, bricks=(5, 3.4, .5, "#5B6775", "xz")) for i, c in enumerate((("#8796A6", "#A9B6C2"), ("#A79C90", "#C4BAAD"), ("#6F8296", "#8FA3B6")))]
    lit = [glow("w%d" % i, c, 1.6) for i, c in enumerate(("#FFD592", "#FFE8BE"))]
    strand = lambda x, y: -4 + 13 * smooth(770, 800, y) * (.75 + .5 * noise.noise(Vector((x / 16, y / 16, 0))))
    mountains(strand, rocky("strand"), -620, 620, 760, 830, lambda z, s, x, y: mix(lin("#37503A"), lin("#6D8060"), .5 + .8 * noise.noise(Vector((x / 7, y / 7, 0)))), 500, 20)
    for i in range(120):
        x = r.uniform(-1, 1) * 420
        d = abs(abs(x) - 190) / 190
        h, w = r.uniform(24, 60) + 95 * max(0, 1 - d * 1.5) * r.random() ** 1.5, r.uniform(11, 21)
        y = r.uniform(820, 900)
        block((x, y, -2), (w, w, h), tones[i % 3])
        if i % 4 == 0:
            block((x, y, h - 2), (w * .6, w * .6, h * .12), tones[(i + 1) % 3])
        if night:
            for _ in range(int(h / 3)):
                block((x + r.uniform(-.42, .42) * w, y - w / 2 - .2, r.uniform(2, h - 5)), (1.3, .2, 1.5), lit[r.integers(2)])
    pave = surface("pave2", ("#8D8378", "#ABA196", "#C0B6AA"), .9, .85, .35, bricks=(.95, .95, .014, "#6E665C", "xy"))
    block((0, -1, -1), (90, 15.4, 1.0), pave)
    block((0, 6.75, -2.5), (90, .5, 2.62), bank)
    iron = surface("rail", ("#30373C", "#3F474D"), 1, .4, metal=.4)
    bars = [((x, 6.7, 0), (x, 6.7, 1.02), .018) for x in np.arange(-26, 26, .22)] + [((-26, 6.7, z), (26, 6.7, z), .035) for z in (.12, 1.02)]
    bars += [((x, 6.7, 0), (x, 6.7, 1.2), .055) for x in np.arange(-26, 26, 2.6)]
    struts(bars, iron)
    for x in (-8.4, 8.4, -17, 17):
        lantern(x, 6.0, night)


def savanna(night):
    """The savanna of East Africa with Mount Kilimanjaro behind it."""
    air("night" if night else "golden", 4200, 1)
    X, Y, H = -40., 1500., 360.

    def h(x, y):
        d = math.hypot((x - X) * .62, y - Y)
        k = H * 1.32 * math.exp(-(d / 330.) ** 1.15)
        k = min(k, H + 9 * noise.noise(Vector((x / 60, y / 60, 0))))
        a = math.atan2(y - Y, (x - X) * .62)
        return (k + 16 * smooth(20, 200, d) * noise.noise(Vector((a * 9, d / 200, 1))) + 6 * noise.noise(Vector((x / 40, y / 40, 1)))) * smooth(950, 1180, y) - 9

    def col(z, steep, x, y):
        c = mix(lin("#47584F"), lin("#5E5A6C"), smooth(40, 240, z))
        return mix(c, lin("#F5F6FA"), smooth(-14, 16, z - 268 + 55 * noise.noise(Vector((x / 34, y / 34, 3)))))
    mountains(h, rocky("kili"), -1500, 1500, 960, 1600, col, 460, 120)
    land = lambda x, y: smooth(5, 60, y) * 1.6 * noise.noise(Vector((x / 60, y / 80, 2)))
    earth = surface("earth", ("#8A6A3C", "#B08C52", "#C6A668"), .5, .95, .5, fine=14)
    ground(lambda x, y: mix(np.ones(3), lin("#E9DB9E") * 1.05, smooth(8, 60, y)), surface("dryland", ("#A5864D", "#C2A662", "#D3BC7C"), .25, .95, .4, attr=True), -8, 1100, 1.2, land, 220, 260)
    trail(earth, seed=5)
    r = np.random.default_rng(12)
    for i, (x, y, s) in enumerate(((-8.2, 21, 7.4), (13.5, 34, 8.6), (-21, 52, 9), (34, 78, 10), (-46, 96, 10), (20, 128, 10), (64, 140, 11), (-34, 170, 11), (-90, 190, 11))):
        tree("acacia", x, y, s, land(x, y) - .1, i)
    for i in range(60):
        y = r.uniform(180, 700)
        x = r.uniform(-.7, .7) * y
        tree("acacia", x, y, r.uniform(10, 14), land(x, y) - .2, i)
    for i in range(40):
        y = r.uniform(12, 90)
        x = r.uniform(-1, 1) * (6 + y * .7)
        if abs(x) > 3:
            tree("broad", x, y, r.uniform(1.0, 2.0), land(x, y) - .35 * 1, i, ("#6B6A35", "#A39A55"))
    rock = surface("warmrock", ("#8C6E52", "#B7977A"), 1.6, .95, 1.)
    for i in range(16):
        x, y = r.uniform(-9, 9), r.uniform(3.6, 16)
        if abs(x) > 2.2:
            boulder(x, y, land(x, y), r.uniform(.12, .5), rock, i)
    gold = ("#A98B3E", "#D8BE74")
    grass(190000, lawn(2.3, 70, beyond(seed=5), 2.0), .30, gold, "#EAD9A0", .3, zfun=land)


def windmills(night):
    """Old windmills beside a canal in Holland (Kinderdijk, 1740), and fields of tulips."""
    air("night" if night else "day", 1000, 1)
    thatch, brickm = surface("thatch", ("#5B4A38", "#7E6A52"), 1.2, .95, .8, stretch=(1, 1, .3)), surface("millbrick", ("#8A4B38", "#AD6A52"), .8, .9, .4, bricks=(.7, .3, .03, "#C9B7A0", "xz"))
    white, green = surface("whitewood", ("#E6E1D6", "#F7F4EC"), 1.5, .6), surface("greenwood", ("#2F5A46", "#42765C"), 1.2, .55)
    sail, wood = surface("sail", ("#B9583F", "#CC7355"), .8, .8), surface("millwood", ("#5A4635", "#77604A"), 1.5, .8)

    def mill(x, y, s, turn, spin, z=0.):
        e = link(bpy.data.objects.new("mill", None))
        e.location, e.scale, e.rotation_euler = (x, y, z), (s,) * 3, (0, 0, turn)
        turned([(4.9, 0), (4.6, 3.4), (4.75, 3.5)], brickm, (0, 0, 0), e, 8, True)
        turned([(4.8, 3.4), (4.1, 6.6), (3.5, 10.2), (3.05, 14.2), (3.0, 14.4)], thatch, (0, 0, 0), e, 8, True)
        turned([(3.3, 14.2), (3.35, 14.7), (0, 14.7)], white, (0, 0, 0), e, 24)
        c = [(sx * 2.5 * k, y_, 14.7 + h_) for y_, k, h_ in ((-3.6, .9, 0), (3.4, .8, 0)) for sx in (-1, 1)] + [(sx * 1.7 * k, y_, 14.7 + h_) for y_, k, h_ in ((-3.6, .9, 2.7), (3.4, .7, 2.0)) for sx in (-1, 1)] + [(0, -3.6, 18.4), (0, 3.4, 17.5)]
        put(mesh_from([Vector(q) for q in c], [[0, 1, 5, 8, 4], [3, 2, 6, 9, 7], [0, 4, 6, 2], [1, 3, 7, 5], [4, 8, 9, 6], [8, 5, 7, 9]]), thatch, parent=e, flat=True)
        block((0, -3.68, 14.8), (3.6, .12, 2.3), green, e)
        block((0, -4.75, 0), (1.5, .3, 2.5), green, e)
        for q in (-2.5, 2.5):
            block((q, -4.55, 1.2), (1.0, .3, 1.3), white if not night else glow("millwindow", "#FFD48A", 2.), e)
        block((0, -3.72, 8), (.9, .5, 1.3), white if not night else glow("millwindow", "#FFD48A", 2.), e)
        w = link(bpy.data.objects.new("sails", None), e)
        w.location, w.rotation_euler = (0, -4.6, 16.3), (0, spin, 0)
        P.rod([(0, .9, 0), (0, -.35, 0)], .42, wood, w)
        for a in range(4):
            q = link(bpy.data.objects.new("arm", None), w)
            q.rotation_euler = (0, a * math.pi / 2, 0)
            bars = [((0, -.2, 0), (0, -.2, 13.6), .17), ((1.75, -.12, 2.4), (1.75, -.12, 13.4), .06), ((.9, -.16, 2.4), (.9, -.16, 13.4), .045), ((-.55, -.2, 2.4), (-.55, -.2, 13.4), .05)]
            bars += [((-.55, -.2, h), (1.75, -.12, h), .05) for h in np.arange(2.4, 13.6, .55)]
            struts(bars, wood, q)
            if a % 2 == 0:
                block((1.0, -.24, 2.6), (1.45, .03, 10.4), sail, q)
    lawnm = surface("lawn", ("#36551F", "#5A8030", "#76983F"), .6, .95, .4)
    canal = lambda y: 11.5 + .035 * y
    shore = lambda x, y: -1.0 * smooth(7.5, 9.6, x - .02 * y) * smooth(36, 33, x - .10 * y) if y > -20 else 0.
    ground(None, lawnm, -8, 620, 1.1, shore, 260, 220)
    lake(-8, 600, -.55, "canal", "#23424A", "#466B70", .16, .08, 1.0, x=22)
    path = surface("brickpath", ("#8F5B48", "#B07A62", "#C08C72"), .9, .85, .4, bricks=(.62, .30, .016, "#7C6A5A", "xy"))
    block((0, -3, -.992), (60, 10.6, 1.0), path)
    mill(-2.5, 104, 1.72, .28, .62)
    mill(33, 142, 1.9, .34, .2)
    mill(-42, 190, 1.9, .3, .9)
    mill(60, 250, 1.9, .3, .4)
    mill(-6, 320, 1.9, .3, .7)
    # rows of tulips
    r = np.random.default_rng(3)
    cols = ("#D8263A", "#F2C21F", "#F27FA6", "#F3EDE6", "#E8632B", "#8E3FA0")
    v, f, c = [], [], []
    for row in range(34):
        x0 = -30 + row * 1.05
        col = lin(cols[(row // 2) % 6])
        for i in range(760):
            y = 3.6 + 66 * (i / 760) ** 1.55
            x = x0 + .035 * y * (row - 24) * .1 + r.normal(0, .17)
            if x > 6.4 or abs(x) > 4.6 + (y + 9) * .64:
                continue
            s, z = .075 * r.uniform(.85, 1.15), .34 * r.uniform(.8, 1.15)
            k = r.uniform(.78, 1.12)
            m = 6
            o = len(v)
            for h_, rad in ((0, .35), (.55, 1.), (1.25, .92), (1.75, .55)):
                for j in range(m):
                    a = j * 2 * math.pi / m + row
                    v.append(Vector((x + math.cos(a) * s * rad * .62, y + math.sin(a) * s * rad * .62, z + h_ * s + (.25 * s if j % 2 and h_ > 1.5 else 0))))
                    c.append([*(col * k * (.72 + .28 * h_ / 1.75)), 1])
            f += [[o + q * m + j, o + q * m + (j + 1) % m, o + q * m + m + (j + 1) % m, o + q * m + m + j] for q in range(3) for j in range(m)]
            o = len(v)
            for q in range(3):      # stem and two leaves
                a = r.random() * 6
                d = Vector((math.cos(a), math.sin(a), 0)) * (.05 if q else .012)
                t = Vector((-d.y, d.x, 0)) * .5
                v += [Vector((x, y, 0)) - t, Vector((x, y, 0)) + t, Vector((x, y, z * (.85 if q else 1.05))) + d * (2.2 if q else 0)]
                f.append([o + 3 * q, o + 3 * q + 1, o + 3 * q + 2])
                c += [[*(lin("#4F7F3A") * k), 1]] * 3
    me = mesh_from(v, f)
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(c, np.float32).ravel())
    put(me, surface("petal", ("#F2F2F2", "#FFFFFF"), 3, .6, attr=True, sub=.2))
    soil = surface("soil", ("#4A3A2A", "#6B5540"), 1.2, .95, .8)
    block((-28.6, 37, -.985), (69, 67, 1.0), soil)
    far = surface("tulipfar", ("#FFFFFF", "#F0F0F0"), 2, .9, .5, attr=True)
    for i in range(22):
        ob = block((-14 - i * 7, 118 + i * 0, -.4), (6.4, 92, .75), surface("strip%d" % (i % 6), (cols[i % 6], cols[i % 6]), 2, .9, .6))
    for i in range(120):
        y = r.uniform(300, 520)
        tree("broad", r.uniform(-.7, .7) * y, y, r.uniform(9, 15), 0, i)
    grass(120000, lawn(2.3, 60, lambda x, y: (y < 3.5) & (x < 8.6) | (x > 6.2 - .0 * y) & (x < 8.8 + .02 * y) | (x > 6.0) & (y < 4.2) & (x < 8.6), 1.6), .16, ("#3A6420", "#86A842"))
    reed = lambda r_, n: np.c_[8.9 + .02 * (q := r_.uniform(2, 70, n)) + r_.normal(0, .28, n), q]
    grass(16000, reed, .62, ("#5E7431", "#9EA052"), "#C2AE6C", .25, seed=8, zfun=lambda x, y: -.5)


def himalaya(night):
    """A green valley under the snow mountains of the Himalaya."""
    air("night" if night else "day", 4200, 1)

    def h(x, y):
        k = ridge(x / 330, y / 330, 1.7, 8)
        rise = smooth(330, 960, y) * (285 + 85 * math.exp(-((x + 60) / 120.) ** 2) + 50 * math.exp(-((x - 170) / 90.) ** 2))
        return -20 + rise * (.10 + 1.02 * k ** 1.15) + 5 * noise.noise(Vector((x / 22, y / 22, 0)))
    mountains(h, rocky("himal"), -900, 900, 300, 1250, snowy(135, ("#4E5058", "#7F7F84"), "#3F5A33", top=1.), 620, 330)
    side = lambda x, y: -3 + 95 * smooth(26, 300, abs(x) - .10 * y + 12 * noise.noise(Vector((y / 70, 1, 0)))) * (.75 + .5 * noise.noise(Vector((x / 80, y / 80, 5)))) - 3 * smooth(0, 40, y) * 0
    wood = lambda z, s, x, y: mix(mix(lin("#3E5E2A"), lin("#7C9A48"), .5 + .8 * noise.noise(Vector((x / 12, y / 12, z / 9)))), lin("#77736C"), smooth(.30, .44, s))
    mountains(side, rocky("valley"), -420, 420, 46, 640, wood, 380, 240)
    lake(26, 330, -.9, "lake2", "#1E5B66", "#4FA0A2", .5, .05, .5)
    land = lambda x, y: .9 * smooth(5, 22, y) * noise.noise(Vector((x / 11, y / 13, 2))) - 2.2 * smooth(22, 30, y) * smooth(24, 14, abs(x) - .3 * y) + 1.4 * smooth(9, 20, abs(x))
    ground(None, surface("alp", ("#43652A", "#6D9038", "#8CA850"), .5, .95, .4), -8, 60, 1.2, land, 220, 200)
    r = np.random.default_rng(9)
    n = 0
    while n < 520:
        y = 14 + 330 * r.random() ** 1.5
        s = -1 if n % 2 else 1
        x = s * (12.5 + y * .20 + abs(r.normal(0, 1)) * (6 + .30 * y))
        z = land(x, y) if y < 46 else side(x, y)
        if z < 60:
            tree("fir", x, y, r.uniform(5, 10), z - .2, n)
        n += 1
    rock = surface("greyrock", ("#6B6B69", "#A3A29C"), 1.6, .95, 1.)
    for i in range(34):
        x, y = r.uniform(-13, 13), r.uniform(4, 26)
        if abs(x) > 2.4 or y > 8:
            boulder(x, y, land(x, y), r.uniform(.12, .62), rock, i)
    wood_ = surface("fencewood", ("#6E5C4A", "#9A8872"), 2, .9, .6, stretch=(1, 1, .3))
    path = surface("trail", ("#9A8566", "#BBA685", "#CDB999"), 1.3, .95, .55, fine=16)
    trail(path, y1=2.4, seed=8)
    for x in [q for q in np.arange(-15, 16, 2.5) if q]:      # an old wooden fence
        block((x, 5.4, land(x, 5.4) - .1), (.14, .14, 1.15), wood_)
    struts([((x, 5.33, land(x, 5.4) + z), (x + 2.5, 5.33, land(x + 2.5, 5.4) + z + .04), .055) for x in np.arange(-15, 14, 2.5) for z in (.42, .86) if abs(x + 1.25) > 1.6], wood_)
    grass(170000, lawn(2.0, 40, beyond(2.4, 8), 1.7), .15, ("#416B22", "#8DB046"), zfun=land)
    wild(2300, lawn(2.7, 26, beyond(2.6, 8), 1.5), ("#FFFFFF", "#F4D03A", "#7C6FD0", "#E46A9A", "#F7F0FF"), .17, zfun=land, size=.030)


PLACES = {"taj": taj, "eiffel": eiffel, "pyramids": pyramids, "fuji": fuji, "greatwall": greatwall, "london": london, "liberty": liberty,
          "savanna": savanna, "windmills": windmills, "himalaya": himalaya}


def build(kind, night):
    """Everything of the place itself: ground, buildings, plants and sky."""
    _leafy.clear()
    P.LEVEL[0] = True
    PLACES[kind](night)


def camera(cam):
    cam.data.clip_end = 6000


def shoot(kind, night, out, px, spp):
    """The place picture for the cartoon look (2560 x 1920, like places.py)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build(kind, night)
    exposure = light(NOW["mood"])
    cam = link(bpy.data.objects.new("c", bpy.data.cameras.new("c")))
    cam.location, cam.rotation_euler = (0, -P.DIST, P.EYE), (math.pi / 2, 0, 0)
    cam.data.sensor_width = 36
    cam.data.lens = 36 * P.DIST / (P.WIDE / P.UNIT)
    cam.data.shift_y = -((P.SIZE / 2) - (P.GROUND - P.EYE * P.UNIT)) / P.WIDE
    camera(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces, c.glossy_bounces = spp, True, 5, 2, 3
    c.sample_clamp_indirect = 4
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", os.cpu_count() or 4))
    sc.render.resolution_x, sc.render.resolution_y = px, px * P.SIZE // P.WIDE
    sc.view_settings.view_transform, sc.view_settings.exposure = "Khronos PBR Neutral", exposure
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 90
    sc.render.filepath = os.path.join(out, "place_%s_%s.jpg" % (kind, "night" if night else "day"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    import time
    arg = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    out_ = os.path.abspath(sys.argv[1])
    os.makedirs(out_, exist_ok=True)
    for kind_ in list(PLACES) if sys.argv[2] == "all" else sys.argv[2].split(","):
        for when in sys.argv[3].split(","):
            t0 = time.time()
            shoot(kind_, when == "night", out_, arg("--px", 2560), arg("--spp", 64))
            print("DONE", kind_, when, round(time.time() - t0), "s", flush=True)
