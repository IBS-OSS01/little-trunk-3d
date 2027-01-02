"""Real 3D cast for Little Trunk Tales, built from code with Blender (the `bpy` Python package).

Every shape here is our own: the characters follow the descriptions in agent/anim/cast.py.
A character is a set of soft parts (head, body, arms, ears, tail) hung on empties, so a pose is
just a few angles. Colours come from a Python function per character, used for skin and fur alike.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lifelike  # noqa: E402

REAL = os.environ.get("REAL") == "1"      # lifelike coat, skin and eyes (for scenes drawn fully in 3D)


def lin(hexcol):
    """#RRGGBB to linear RGB."""
    v = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v])


def mix(a, b, k):
    return a * (1 - k) + b * k


def smooth(a, b, x):
    x = min(1, max(0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def star_edge(a, r):
    """Distance from the centre to the edge of a five-pointed star at angle a."""
    k = abs((a + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5) / (math.pi / 5)
    inner = r * .46
    x0, y0, x1, y1 = r, 0, inner * math.cos(math.pi / 5), inner * math.sin(math.pi / 5)
    th = k * math.pi / 5
    return (x0 * y1 - x1 * y0) / ((y1 - y0) * math.cos(th) - (x1 - x0) * math.sin(th))


# ---------------------------------------------------------------- materials
def material(name, color=None, rough=.55, sss=0., sheen=0., coat=0., emit=0., attr=False, hair=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Roughness"].default_value = rough
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (.12, .06, .05)
        p.inputs["Subsurface Scale"].default_value = .6
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = .4
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = .03
    if hair:
        p.inputs["Specular IOR Level"].default_value = .25
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "col"
        nt.links.new(a.outputs["Color"], p.inputs["Base Color"])
    elif color is not None:
        p.inputs["Base Color"].default_value = (*color, 1)
    if emit:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


# ---------------------------------------------------------------- geometry
def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None), parent)
    e.location = loc
    return e


_SPHERE = {}


def sphere_arrays(seg=32, rings=20):
    if (seg, rings) not in _SPHERE:
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1)
        bm.verts.ensure_lookup_table()
        _SPHERE[seg, rings] = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    return _SPHERE[seg, rings]


def mesh_from(verts, faces, name="m"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.shade_smooth()
    return me


def paint(me, colfun):
    n = len(me.vertices)
    out = np.ones((n, 4), np.float32)
    for i, v in enumerate(me.vertices):
        out[i, :3] = colfun(v.co, v.normal)
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", out.ravel())


def blob(name, balls, mat, colfun=None, parent=None, voxel=.035, iters=6):
    """Fuse ellipsoids into one smooth shape. balls: (centre, radii[, euler])."""
    vs, fs = [], []
    sv, sf = sphere_arrays()
    for b in balls:
        rot = Matrix.Rotation(0, 3, "X") if len(b) < 3 else (
            Matrix.Rotation(b[2][2], 3, "Z") @ Matrix.Rotation(b[2][1], 3, "Y") @ Matrix.Rotation(b[2][0], 3, "X"))
        o = len(vs)
        r = b[1] if hasattr(b[1], "__len__") else (b[1],) * 3
        vs += [rot @ Vector((v.x * r[0], v.y * r[1], v.z * r[2])) + Vector(b[0]) for v in sv]
        fs += [[o + i for i in f] for f in sf]
    ob = link(bpy.data.objects.new(name, mesh_from(vs, fs, name)))
    if len(balls) > 1:
        md = ob.modifiers.new("r", "REMESH")
        md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
        md = ob.modifiers.new("s", "SMOOTH")
        md.factor, md.iterations = .5, iters
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        ob.data = me
        me.shade_smooth()
    if colfun:
        paint(ob.data, colfun)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.parent = parent
    return ob


def fur(ob, colfun, count, length, comb=(0, .15, -.45), radius=.0032, skip=None, seed=1, clump=.14, jitter=.22):
    """Real hair strands on a part, coloured like the skin under them."""
    rng = random.Random(seed)
    me = ob.data
    me.calc_loop_triangles()
    tris = me.loop_triangles
    areas = np.array([t.area for t in tris])
    pick = np.random.default_rng(seed).choice(len(tris), count, p=areas / areas.sum())
    pts, cols = [], []
    comb = Vector(comb)
    for k in pick:
        t = tris[k]
        a, b, c = (me.vertices[i] for i in t.vertices)
        r1, r2 = math.sqrt(rng.random()), rng.random()
        w = (1 - r1, r1 * (1 - r2), r1 * r2)
        p = a.co * w[0] + b.co * w[1] + c.co * w[2]
        n = (a.normal * w[0] + b.normal * w[1] + c.normal * w[2]).normalized()
        if skip and skip(p, n):
            continue
        L = (length(p, n) if callable(length) else length) * (.7 + .5 * rng.random())
        if L <= .002:
            continue
        swirl = noise.noise_vector(p * 5) * clump
        lay = comb + swirl + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter
        lay -= n * min(0, lay.dot(n)) * .8
        d1 = (n + lay * .5).normalized()
        d2 = (n * .6 + lay * 1.1).normalized()
        q = p - n * .004
        pts += [q, q + d1 * L * .5, q + d1 * L * .5 + d2 * L * .5]
        base = np.asarray(colfun(p, n)) * (.95 + .11 * rng.random())
        cols.append(base)
    n = len(cols)
    cu = bpy.data.hair_curves.new(ob.name + "_fur")
    cu.add_curves([3] * n)
    cu.points.foreach_set("position", np.array([tuple(p) for p in pts], np.float32).ravel())
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", np.tile(np.array([radius, radius * .75, radius * .12], np.float32), n))
    ca = cu.attributes.new("col", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", np.c_[np.array(cols, np.float32), np.ones(n, np.float32)].ravel())
    cu.materials.append(material("fur", rough=.62, attr=True, hair=True, sheen=.25))
    return link(bpy.data.objects.new(ob.name + "_fur", cu), ob)


def strands(name, pts, npt, radii, cols, mat):
    cu = bpy.data.hair_curves.new(name)
    n = len(cols)
    cu.add_curves([npt] * n)
    cu.points.foreach_set("position", np.asarray(pts, np.float32).ravel())
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", np.tile(np.array(radii, np.float32), n))
    ca = cu.attributes.new("col", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", np.c_[np.asarray(cols, np.float32), np.ones(n, np.float32)].ravel())
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu))


def tube(name, pts, radii, mat, parent=None, res=6):
    """Smooth tube through points (trunk, tails, smiles). Move it later with set_tube()."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", 1, res, 6
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    sp.order_u, sp.use_endpoint_u = 4, True
    cu.materials.append(mat)
    ob = link(bpy.data.objects.new(name, cu), parent)
    set_tube(ob, pts, radii)
    return ob


def set_tube(ob, pts, radii):
    for p, q, r in zip(ob.data.splines[0].points, pts, radii):
        p.co, p.radius = (*q, 1), r
    ob.data.update_tag()


# ---------------------------------------------------------------- a character
PLUSH = .55 if REAL else .34      # how long the fur is
# A baby's shape is what makes a face cute: a big head on a short round body. The rest is copied from the first picture of
# Gapu, the cutest one: soft matt skin, dark eyes with some white round them and one bright glint, big rosy
# cheeks, short thick brows.
SHOULDER = (.31, -.02, .71)      # low and wide enough to be seen under the big head (at .86 the arms came out of the cheeks)
BODY, HEAD, EYES = Vector((1.10, 1.08, .84)), 1.15, 1.24 if REAL else 1.06
SKIN = dict(rough=.5, sss=.25, sheen=.15) if REAL else dict(rough=.62, sss=.35, sheen=.10)
FILM = [0.]             # story3d.py: how much of the lifelike skin, longer down and lashes the cute friends get
IRIS = [.55]            # how much of the eye's own colour shows (story3d.py: more, like light falling into it)
GLOW = [1.]              # story3d.py makes the friends a little lighter than a room or a garden lets them look
ROSY = lin("#FF7F96") if REAL else lin("#F2707F")


def glow(hexcol):
    """A friend's colour, lighter by GLOW, but never so light that it turns pale."""
    c = lin(hexcol)
    return c * max(1., min(GLOW[0], .80 / max(c)))


class Toon:
    """One friend. Feet at z=0, looking along -Y (towards the camera)."""

    def __init__(self, name, spec, loc=(0, 0, 0), turn=0, size=1.):
        self.name, self.s = name, spec
        self.home = Vector(loc)
        self.turn = turn
        self.root = empty(name, loc)
        self.root.scale = (size,) * 3
        self.root.rotation_euler.z = turn
        self.size = size
        self.body_c, self.belly_c = (glow(spec[q]) for q in ("body", "belly"))
        self.skin = material("skin_" + name, attr=True, **SKIN)
        self.furry = spec.get("fur", 0)
        if REAL and not self.furry:
            lifelike.living_skin(self.skin, wet=bool(spec.get("frog")))
        elif FILM[0] and not self.furry:
            lifelike.living_skin(self.skin, wet=bool(spec.get("frog")), k=FILM[0])
        self.mouth, self.toothy = None, ()
        self.belly = ()      # the round shapes of the body (centre, radius): arms lie on them
        self.ears, self.arms, self.lids, self.brows, self.eyes = [], [], [], [], []
        self.closed = []
        self.limb_c = glow(spec.get("limb", spec["body"]))
        self._build()

    def baby(self):
        """Give the finished friend a baby's shape: everything below the head shorter and rounder, the head bigger."""
        whole = [self.head, self.tail] + self.arms      # (these only move along)
        for o in list(self.root.children) + list(self.hips.children):
            if o == self.hips:
                continue
            o.location = Vector(a * b for a, b in zip(o.location, BODY))
            if o not in whole:
                o.scale = Vector(a * b for a, b in zip(o.scale, BODY))
        self.head.scale = (HEAD,) * 3

    def _build(self):
        self._body()
        self._head()
        self._tail()
        self._outfit()

    # colours -------------------------------------------------------
    def body_col(self, p, n):
        k = smooth(.40, .28, math.hypot(p.x * 1.05, (p.z - .5) * .8)) * smooth(-.05, -.25, p.y)
        return mix(self.body_c, self.belly_c, k)

    def head_col(self, p, n):
        s, c = self.s, self.body_c
        front = smooth(.1, -.3, p.y)
        if s.get("muzzle"):
            c = mix(c, self.belly_c, front * smooth(.36, .24, math.hypot(p.x * .85, (p.z + .22))))
        if s.get("patch") and p.x > 0:
            c = mix(c, lin(s["patch"]), front * smooth(.30, .22, math.hypot(p.x - .27, p.z - .12)))
        return self.cheeks(c, p, front)

    def cheeks(self, c, p, front, low=.21):
        """Rosy cheeks."""
        x, z = self.s.get("cheek", (.42, -low) if REAL else (.43, .03 - low))
        d = math.hypot(abs(p.x) - x, (p.z - z) * 1.15)
        if REAL:
            return mix(c, ROSY, front * smooth(.17, .02, d) * self.s.get("blush", .55))
        return mix(c, ROSY, front * smooth(.185, .07, d) * self.s.get("blush", .70))

    def limb_col(self, p, n):
        return self.limb_c

    # parts ---------------------------------------------------------
    def _fur(self, ob, colfun, area_count, length, **kw):
        if self.furry:      # short, thick and all lying the same way: plush, not spikes
            plush = PLUSH + .16 * bool(FILM[0])
            ln = (lambda p, n: plush * length(p, n)) if callable(length) else plush * length
            if REAL:      # a thick soft undercoat, and longer fine hairs over it
                sd, comb, skip = len(ob.name) * 7 + area_count % 13, kw.get("comb", (0, .15, -.45)), kw.get("skip")
                k = kw.get("radius", .004) / .004
                # shorter in the face, so the smile stays clear; fluffy everywhere else
                puff = lambda p, n: (.85 + .85 * smooth(-.38, -.05, p.y)) if ob.name.endswith("_skull") else 1.55
                size = ln if callable(ln) else (lambda p, n: ln)
                under = lambda p, n: puff(p, n) * size(p, n)
                over = lambda p, n: 1.6 * puff(p, n) * size(p, n)
                lifelike.coat(ob, colfun, int(area_count * 4.2 * self.furry), under, comb, .0026 * k, skip, sd)
                lifelike.coat(ob, colfun, int(area_count * 1.3 * self.furry), over, comb, .0017 * k, skip, sd + 50, stray=.12)
                return
            kw = dict(dict(radius=.0034, clump=.07, jitter=.12), **kw)      # (velvet: very short and very thick)
            fur(ob, colfun, int(area_count * 9 * self.furry), ln, seed=len(ob.name) * 7 + area_count % 13, **kw)

    def _body(self):
        g = self.hips = empty(self.name + "_hips", (0, 0, 0), self.root)
        self.belly = [((0, .02, .52), (.40, .35, .42)), ((0, .01, .82), (.29, .26, .26))]
        b = blob(self.name + "_body", self.belly,
                 self.skin, self.body_col, g)
        self._fur(b, self.body_col, 26000, .05, comb=(0, 0, -.7))
        for sx in (-1, 1):
            leg = blob(f"{self.name}_leg{sx}", [((sx * .21, 0, .20), (.165, .17, .22)),
                                                ((sx * .23, -.10, .085), (.17, .24, .10))],
                       self.skin, self.limb_col, self.root, voxel=.03)
            self._fur(leg, self.limb_col, 8000, .035, comb=(0, -.2, -.5))
            if self.s.get("toenails"):
                for i in (-1, 0, 1):
                    blob("nail", [((sx * .23 + i * .085, -.325 + abs(i) * .03, .075), (.036, .02, .036))],
                         material("nail", lin("#FFF3E6"), rough=.25, coat=.4), None, self.root)
            sh = empty(f"{self.name}_sh{sx}", (sx * SHOULDER[0], SHOULDER[1], SHOULDER[2]), g)
            arm = blob(f"{self.name}_arm{sx}", [((0, 0, -.06), (.115, .115, .15)), ((0, 0, -.24), (.112, .112, .24)),
                                                ((0, -.01, -.42), (.115, .115, .115)),
                                                ((-sx * .08, -.05, -.38), (.045, .05, .075))],
                       self.skin, self.limb_col, sh, voxel=.025)
            self._fur(arm, self.limb_col, 7000, .032, comb=(0, 0, -.6))
            if self.s.get("toenails") and not REAL:
                for i in (-1, 0, 1):
                    blob("nail", [((i * .062, -.085 + abs(i) * .022, -.485), (.030, .022, .030))], material("nail", lin("#FFF3E6"), rough=.25, coat=.4), None, sh)
            self.arms.append(sh)

    def _head(self):
        s = self.s
        h = self.head = empty(self.name + "_head", (0, -.02, 1.02 + self.s.get("neck3d", 0)), self.hips)
        balls = [((0, 0, .02), (.60, .53, .53)), ((-.27, -.13, -.15), (.31, .33, .28)), ((.27, -.13, -.15), (.31, .33, .28))]
        if s.get("muzzle"):
            balls += [((-.10, -.47, -.17), (.17, .15, .13)), ((.10, -.47, -.17), (.17, .15, .13)),
                      ((0, -.44, -.27), (.15, .13, .10))]
        balls += s.get("skull", [])
        hd = self.skull = blob(self.name + "_skull", [((b[0][0], b[0][1], b[0][2] + .42), *b[1:]) for b in balls],
                               self.skin, lambda p, n: self.head_col(p - Vector((0, 0, .42)), n), h, iters=10)
        up = Vector((0, 0, .42))
        bvh = BVHTree.FromObject(hd, bpy.context.evaluated_depsgraph_get())

        def surf(x, z):
            hit = bvh.ray_cast(Vector((x, -3, z + .42)), Vector((0, 1, 0)))
            return hit[0], hit[1]
        self.surf = surf
        ex, ez = s.get("eye", (.245, .07))
        er = s["eye_r"] = max(s.get("eye_r", .155), min(.195, s.get("eye_r", .155) * EYES))

        def bare(p, n):      # no hair over eyes, mouth and nose
            q = p - up
            if q.y > -.2:
                return False
            return math.hypot(abs(q.x) - ex, (q.z - ez) * .85) < er * .98 or (s.get("muzzle") and math.hypot(q.x, (q.z + .095) * 1.3) < .07)
        self._fur(hd, lambda p, n: self.head_col(p - up, n), 48000,
                  lambda p, n: .052 - .012 * smooth(.1, -.35, p.y) - (.022 * smooth(.26, .16, math.hypot(p.x * .8, p.z - .42 + .325)) if s.get("mouth", True) and p.y < 0 else 0), comb=(0, .25, -.25), skip=bare)
        for sx in (-1, 1):
            self._eye(sx * ex, ez, er, sx)
        if s.get("mouth", True):
            self._mouth()
        if s.get("nose"):
            p, _ = surf(0, s.get("nose_z", -.095))
            blob("nose", [(p + Vector((0, -.012, 0)), (.066, .045, .045))],
                 material("nose" + s["nose"], lin(s["nose"]), rough=.25, coat=.6), None, h)
        self._ears()
        if s.get("tuft") and REAL:      # a baby elephant's downy hair, and a real tuft
            pale = mix(self.body_c, np.ones(3), .35)
            lifelike.coat(hd, lambda p, n: pale, 9000, lambda p, n: .05 * smooth(.45, .85, p.z), (0, .1, .2), .0011, None, 3, stray=.35)
            lifelike.coat(hd, lambda p, n: self.body_c * .75, 60000, lambda p, n: .24 * smooth(.15, .02, math.hypot(p.x, p.y + .02)) if p.z > .8 else 0,
                          (0, -.35, .2), .0030, None, 4, stray=.16)
        elif s.get("tuft"):
            for dx, ln in ((-.06, .11), (.05, .19)):      # two little leaves of hair
                tube("tuft", [(dx * .2, 0, .92), (dx * .5, -.01, .93 + ln * .5), (dx * 1.4, -.02, .93 + ln * .9), (dx * 2.6, -.03, .93 + ln)],
                     [.018, .030, .034, .012], self.solid(self.body_c * .85), h)

    def solid(self, c):
        return material("solid%.3f%.3f%.3f" % tuple(c), c, rough=.6, sss=.15)

    def _eye(self, x, z, r, sx):
        p, n = self.surf(x, z)
        e = empty("eye", p + Vector((0, r * .50, 0)), self.head)
        e.rotation_euler.z = sx * .20
        e.scale = (1, .82, 1.15)
        e["r"] = r
        iris, dark = lin(self.s.get("iris", "#6B3E1E")), lin("#0B0705")

        def col(q, n):
            a = math.atan2(math.hypot(q.x, q.z), -q.y)
            if not REAL:      # a very dark brown eye, a little lighter at the bottom, with white round it
                c = mix(dark, mix(dark, iris, .55) if IRIS[0] < 1 else iris * IRIS[0], smooth(.35, .85, a) * smooth(.25, -.6, q.z / r))
                return mix(c, lin("#FFFDFB"), smooth(self.s.get("white", .86), self.s.get("white", .86) + .05, a))
            if a < .64:
                return dark
            if a < 1.0:
                return mix(iris * .8, iris * 2.4, smooth(.15, -.65, q.z / r))
            return mix(dark, lin("#FFFFFF"), smooth(1.0, 1.06, a))
        ball = empty("ball", (0, 0, 0), e)
        vs, fs = sphere_arrays(*((400, 260) if REAL else (160, 110)))
        if REAL:
            col = lifelike.iris_colour(iris, dark, r)
        rot = Matrix.Rotation(math.pi / 2, 3, "X")
        ob = link(bpy.data.objects.new("eyeball", mesh_from([rot @ v * r for v in vs], fs)), ball)
        paint(ob.data, col)
        ob.data.materials.append(material("eye", attr=True, rough=.12, coat=1))
        self.eyes.append(ball)
        glint = material("glint", np.ones(3), emit=2.2)
        glints = []
        for (gx, gz, gr) in ((-.34, .42, .23), (.34, -.30, .11), (.16, .52, .06)) if REAL else ((.16, .40, .185), (-.34, -.30, .07)):
            d = Vector((gx, -1, gz)).normalized()
            g = blob("glint", [((0, 0, 0), (r * gr, r * gr * .3, r * gr))], glint, None, e)
            g.location = d * r * 1.0
            glints.append(g)
        if True:      # the moist dark rim of the eyelids, so the eye sits in the face
            ring = [Vector((math.cos(a) * r * .995, -r * .10, math.sin(a) * r * .995)) for a in np.linspace(0, 2 * math.pi, 25)]
            tube("rim", ring, [.0105 if REAL else .0075] * 25, material("rim", lin("#3A2226"), rough=.25, coat=.7), e, res=4)
        # upper lid: a skin-coloured shell that turns down over the eye
        lid = empty("lid", (0, 0, 0), e)
        cut = [v for v in sphere_arrays(48, 32)[0]]
        keep = [i for i, v in enumerate(cut) if v.z > -.02]
        ix = {i: j for j, i in enumerate(keep)}
        fs = [[ix[i] for i in f] for f in sphere_arrays(48, 32)[1] if all(i in ix for i in f)]
        shell = link(bpy.data.objects.new("lidm", mesh_from([cut[i] * r * 1.07 for i in keep], fs)), lid)
        shell.data.materials.append(self.solid(self.body_c * .82 if not self.s.get("panda") else lin(self.s["limb"]) * 1.6))
        md = shell.modifiers.new("t", "SOLIDIFY")
        md.thickness = r * .08
        self.lids.append(lid)
        # the soft curved line of a closed eye
        pts = []
        for i in range(9):
            u = (i / 8 - .5) * 2
            q = Vector((u * .74 * r, 0, (u * u - .5) * .42 * r))
            pts.append(Vector((q.x, -math.sqrt((r * 1.13) ** 2 - q.x ** 2 - q.z ** 2), q.z)))
        shut = tube("shut", pts, [.006] + [.0125] * 7 + [.006], material("shut", lin("#3A2226"), rough=.5), e, res=3)
        self.closed.append((e, shut, glints))
        q = next(h for h in (self.surf(x * 1.02, z + r * k)[0] for k in (1.42, 1.25, 1.0, .7, .3)) if h)
        b = tube("brow", [(x * self.s.get("brow_k", 1.), y, z * self.s.get("brow_k", 1.)) for x, y, z in ((-.085, .012, -.014), (0, -.012, .018), (.085, .012, -.012))], [.010, .021, .008] if REAL else [.014, .030, .011],
                 self.solid(lin(self.s.get("brow", "#5A3A28"))), self.head)
        b.location = q + Vector((0, -.045 if self.furry else -.012, 0))
        self.brows.append((b, b.location.copy(), sx))
        if FILM[0]:      # a soft dark line of lashes along the upper lid, with a little flick at the outer end
            arc = [(math.sin(u) * sx, math.cos(u)) for u in np.linspace(-1.15, 1.25, 13)]
            pts = [Vector((x * r * 1.035, -r * .30, z * r * 1.035)) for x, z in arc] + [Vector((sx * r * 1.17, -r * .28, .46 * r))]
            tube("lashes", pts, [.003] + list(np.linspace(.006, .0125, 12)) + [.003], material("lash", lin("#1A1010")), e, res=4)
        if self.s.get("lashes"):
            for k in (.35, .75, 1.1):
                a = Vector((sx * math.sin(k), -.45, math.cos(k))).normalized() * r * 1.05
                tube("lash", [a, a * 1.18 + Vector((0, -.01, .0)), a * 1.34 + Vector((sx * .01, -.02, .02))],
                     [.007, .005, .001], material("lash", lin("#1A1010")), lid)

    def _closed_lips(self, sad):
        """The line of the closed mouth, a smile (0) to a sad mouth (1): every point lies on the face, whatever its shape."""
        grin = self.s.get("grin")
        w = self.s.get("mouth_w", .17) * 1.08 * (1 - (.42 if grin else 0.) * sad)
        pts = []
        for i in range(9):
            x = (i / 8 - .5) * 2 * w
            up = (abs(x) / w) ** 2 * .085 * min(1.4, grin or 1.)
            p, n = self.surf(x, self.mz + mix(up, .04 - up * (.7 if grin else 1.), sad))
            pts.append(p + Vector((0, -.004 - (.02 if self.furry else 0), 0)))
        return pts

    def _mouth(self):
        z0 = self.s.get("mouth_z", -.285)
        self.mz, w = z0, self.s.get("mouth_w", .17) * 1.08
        line = material("mouthline", lin("#4A1F22"), rough=.5)
        self.smile = tube("smile", self._closed_lips(0.), [.006] + [.0125] * 7 + [.006], line, self.head, res=3)
        self.sad = 0.
        p, n = self.surf(0, z0 - .01)
        self.mouth = empty("mouth", p + Vector((0, -.016 if self.furry else .008, .035)), self.head)
        self.mouth.rotation_euler.x = math.atan2(-n.z, -n.y) * .7
        k = w / .17
        vs, fs = sphere_arrays(40, 28)
        up = .06 * k ** 1.3      # how far the corners of the mouth go up
        lip = [self.surf(j / 10 * .18 * k, z0 + up * (j / 10) ** 2)[0] for j in range(11)]

        def top(v):      # a laughing mouth: flat above, round below, with the corners up and lying on the face
            i = min(9, int(abs(v.x) * 10))
            y0, y1 = (q.y - lip[0].y if q else .12 for q in lip[i:i + 2])
            return Vector((v.x * .18 * k, v.y * .05 + mix(y0, y1, abs(v.x) * 10 - i), (v.z if v.z < 0 else v.z * .12) * .165 * (.75 + .25 * k) + v.x * v.x * up))
        ob = link(bpy.data.objects.new("mouthin", mesh_from([top(v) for v in vs], fs)), self.mouth)
        if self.s.get("grin"):      # a white row of teeth along the top
            red, white = lin("#6B1420"), lin("#FFFDF5")
            at = {tuple(round(q, 5) for q in top(v)): v for v in vs}
            paint(ob.data, lambda p, n: mix(red, white, smooth(-.20, -.14, at[tuple(round(q, 5) for q in p)].z)))
            ob.data.materials.append(material("mouthteeth", attr=True, rough=.4))
            sad = link(bpy.data.objects.new("mouthsad", mesh_from([top(v) for v in vs], fs)), self.mouth)      # (upside down, the teeth would look like a white lip)
            sad.data.materials.append(material("mouthin", lin("#6B1420"), rough=.4))
            self.toothy = ob, sad
        else:
            ob.data.materials.append(material("mouthin", lin("#6B1420"), rough=.4))
        self.tongue = blob("tongue", [((0, -.030, -.098), (.075 * k, .036, .042))], material("tongue", lin("#FF6F7F"), rough=.3, coat=.3), None, self.mouth)
        if self.s.get("teeth"):
            blob("teeth", [((-.026, -.046, -.004), (.026, .014, .034)), ((.026, -.046, -.004), (.026, .014, .034))],
                 material("teeth", lin("#FFFDF5"), rough=.2, coat=.6), None, self.mouth, voxel=.006, iters=2)

    def _ears(self):
        s, kind = self.s, self.s["ears"]
        pink = lin(s.get("ear_in", "#FF9DB0"))
        ec = lin(s["ear_col"]) if s.get("ear_col") else self.body_c
        for sx in (-1, 1):
            if kind == "elephant":
                e = empty("ear", (sx * .50, .06, .50), self.head)
                e.scale = (s.get("ear_size", 1.),) * 3

                def col(p, n, sx=sx):
                    d = math.hypot((p.x - sx * .30) / .27, (p.z + .01) / .33)
                    return mix(ec, pink, smooth(1.0, .82, d) * smooth(0, -.2, n.y))
                ob = blob("ear", [((sx * .30, 0, .04), (.34, .075, .36)), ((sx * .26, 0, -.16), (.25, .075, .26)),
                                  ((sx * .04, 0, .0), (.14, .07, .20))], self.skin, col, e, voxel=.015, iters=60)
                me = ob.data       # cup the ear towards the viewer
                for v in me.vertices:
                    d = math.hypot(v.co.x - sx * .28, v.co.z)
                    v.co.y -= .75 * d * d - .03
                me.update()
            elif kind == "long":
                e = empty("ear", (sx * .20, .03, .88), self.head)

                def col(p, n):
                    return mix(ec, pink, smooth(1, .75, math.hypot(p.x / .085, (p.z - .32) / .30)) * smooth(0, -.3, n.y))
                ob = blob("ear", [((0, 0, .30), (.125, .06, .38)), ((0, 0, .04), (.10, .07, .13))], self.skin, col, e, voxel=.022)
                for v in ob.data.vertices:
                    v.co.y += -.9 * v.co.x ** 2 * 6 + .10 * v.co.z ** 2
                self._fur(ob, col, 9000, .028, comb=(0, 0, .7))
            elif kind == "floppy":
                e = empty("ear", (sx * .44, .02, .80), self.head)
                col = lambda p, n: ec
                ob = blob("ear", [((sx * .08, 0, -.02), (.16, .08, .12)), ((sx * .17, -.02, -.22), (.145, .07, .27))],
                          self.skin, col, e, voxel=.025)
                self._fur(ob, col, 12000, .065, comb=(0, 0, -.8))
            elif kind != "pointy":
                e = self.other_ear(kind, sx, ec, pink)
                if e is None:
                    continue
            else:
                e = empty("ear", (sx * .33, .04, .80), self.head)
                col = lambda p, n: mix(ec, pink, smooth(1, .6, math.hypot(p.x / .10, (p.z - .10) / .14)) * smooth(0, -.3, n.y))
                ob = blob("ear", [((0, 0, .06), (.15, .07, .15)), ((sx * .02, 0, .19), (.10, .055, .13)),
                                  ((sx * .035, 0, .30), (.045, .04, .09))], self.skin, col, e, voxel=.02)
                self._fur(ob, col, 7000, lambda p, n: .035 + (.065 if REAL else .025) * smooth(.22, .36, p.z), comb=(0, 0, .8))
            self.ears.append((e, sx))
        if kind == "elephant":
            m = self.trunk_mat = material("trunk_" + self.name, self.body_c, **SKIN)
            if REAL:
                lifelike.living_skin(m, trunk=True)
            elif FILM[0]:
                lifelike.living_skin(m, trunk=True, k=FILM[0])
            self.trunk = tube("trunk", [(0, 0, 0)] * 9, [.1] * 9, m, self.head, res=10)
            self.tip = empty("tip", (0, 0, 0), self.head)
            blob("tipm", [((0, 0, -.012), (.089, .089, .045))], m, None, self.tip)
            for x in (-.03, .03):
                blob("nostril", [((x, 0, .030), (.014, .022, .006))], material("nostril", lin("#2B5F86"), rough=.7), None, self.tip)
            self.set_trunk(0, 0)

    def set_trunk(self, lift, sway):
        """lift 0 = hanging with a small curl, 1 = raised happily."""
        p = Vector((0, -.42, .40))
        pts, rad = [Vector((0, -.30, .44))], [.19]
        ang = -.35
        for i in range(8):
            k = i / 7
            pts.append(p.copy())
            rad.append(.165 - .085 * k)
            hang = -1.25 + 1.9 * max(0, k - .45) * 1.5
            up = -.75 + 1.75 * k
            ang = hang * (1 - lift) + up * lift
            p += Vector((math.sin(sway * k * 1.6) * .11, -math.cos(ang) * .115, math.sin(ang) * .115))
        rad[-1] = .088
        set_tube(self.trunk, pts[:9], rad[:9])
        d = (pts[8] - pts[7]).normalized()      # soft round tip with two nostrils
        self.tip.location = pts[8]
        self.tip.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    def other_ear(self, kind, sx, ec, pink):
        return None

    def _tail(self):
        t = self.s["tail"]
        self.tail = empty("tail", (0, .32, .32), self.hips)
        if t == "puff":
            ob = blob("tailm", [((0, .08, .02), .13)], self.skin, lambda p, n: self.belly_c, self.tail)
            self._fur(ob, lambda p, n: self.belly_c, 6000, .08, comb=(0, 0, 0))
        elif t == "bushy":
            pts = [((0, .10, .02), .13), ((0, .26, .20), .19), ((0, .33, .46), .235), ((0, .30, .74), .25),
                   ((0, .20, .98), .22), ((0, .06, 1.10), .14)]
            tip = lin("#FFE2B8")
            col = lambda p, n: mix(self.body_c, tip, smooth(.85, 1.1, p.z))
            ob = blob("tailm", pts, self.skin, col, self.tail, voxel=.04)
            self._fur(ob, col, 30000, .15, comb=(0, 0, .8), radius=.0055)
        elif t == "wag":
            pts = [((0, .06, .03), .075), ((0, .16, .11), .075), ((0, .22, .22), .07), ((0, .22, .33), .05)]
            ob = blob("tailm", pts, self.skin, lambda p, n: self.body_c, self.tail, voxel=.02)
            self._fur(ob, lambda p, n: self.body_c, 7000, .07, comb=(0, 0, .5))
        else:
            tube("tailm", [(0, 0, 0), (0, .12, -.03), (0, .2, -.12), (0, .24, -.2)], [.035, .028, .022, .03], self.solid(self.body_c * .9), self.tail)

    def _outfit(self):
        acc, c = self.s.get("acc"), lin(self.s.get("acc_col", "#FF0000"))
        dot = lin(self.s.get("acc_dot") or "#FFD23F")
        cloth = material("cloth_" + self.name, attr=True, rough=.85, sheen=.6)

        def pattern(scale, size):
            if not self.s.get("acc_dot"):
                return lambda p, n: c
            star = self.s.get("acc_star")

            def f(p, n):
                a = math.atan2(p.x, -p.y)
                u, v = a * scale, p.z * scale * 2.6
                row = math.floor(v)
                u += .5 * (row % 2)
                du, dv = (u % 1) - .5, (v % 1) - .5
                du *= .9
                rr = math.hypot(du, dv)
                lim = size
                if star:
                    lim = star_edge(math.atan2(du, dv), size * 1.15)
                return mix(c, dot, smooth(lim + .03, lim - .03, rr))
            return f
        if acc in ("scarf", "bandana", "collar"):
            fat = {"scarf": .088 if REAL else .105, "bandana": .06, "collar": .04}[acc]
            vs, fs = [], []
            N, M = 220, 36
            for i in range(N):
                a = 2 * math.pi * i / N
                wob = .012 * math.sin(5 * a) if acc != "collar" else 0
                for j in range(M):
                    b = 2 * math.pi * j / M
                    r = .285 + (fat + wob) * math.cos(b) * .75
                    vs.append(Vector((math.sin(a) * r * 1.08, -math.cos(a) * r, 1.0 + .02 * math.cos(a) * -1 + (fat + wob) * math.sin(b))))
                    fs.append([i * M + j, ((i + 1) % N) * M + j, ((i + 1) % N) * M + (j + 1) % M, i * M + (j + 1) % M])
            ob = link(bpy.data.objects.new("wrap", mesh_from(vs, fs)), self.hips)
            paint(ob.data, pattern(2.2, .30))
            ob.data.materials.append(cloth)
            if acc != "collar":     # hanging end or pointed front of the bandana
                W, H = 60, 90
                vs, fs = [], []
                e = self.scarf_end = empty("end", (.10 if acc == "scarf" else 0, -.33, .97), self.hips)
                for i in range(H + 1):
                    k = i / H
                    w = .095 + .02 * k if acc == "scarf" else .20 * (1 - k) + .004
                    ln = .40 if acc == "scarf" else .24
                    for j in range(W + 1):
                        x = (j / W - .5) * 2 * w
                        vs.append(Vector((x, -.075 * math.sin(min(1, k * 1.6) * 1.57) - .012 * math.cos(x * 40), -k * ln)))
                fs = [[i * (W + 1) + j, i * (W + 1) + j + 1, (i + 1) * (W + 1) + j + 1, (i + 1) * (W + 1) + j] for i in range(H) for j in range(W)]
                ob = link(bpy.data.objects.new("endm", mesh_from(vs, fs)), e)

                def flat(p, n):
                    if not self.s.get("acc_dot"):
                        return c
                    u, v = p.x / .105, p.z / .105
                    u += .5 * (math.floor(v) % 2)
                    du, dv = (u % 1) - .5, (v % 1) - .5
                    lim = star_edge(math.atan2(du, dv), .40)
                    return mix(c, dot, smooth(lim + .04, lim - .04, math.hypot(du, dv)))
                paint(ob.data, flat)
                ob.data.materials.append(cloth)
                md = ob.modifiers.new("t", "SOLIDIFY")
                md.thickness = .022
            elif not getattr(self, "notag", False):
                blob("tag", [((0, -.335, .93), (.045, .018, .045))], material("gold", lin("#FFC93C"), rough=.2, coat=.6), None, self.hips)
        elif acc == "bow":
            e = empty("bow", (.17, -.20, .93), self.head)
            e.rotation_euler = (.15, -.30, 0)
            f = lambda p, n: mix(c, np.ones(3), smooth(.026, .018, min(math.hypot(p.x - x, p.z - z) for x in (-.2, -.1, .1, .2) for z in (-.07, .0, .07))))
            blob("bowm", [((-.13, 0, .02), (.13, .055, .10), (0, .35, 0)), ((.13, 0, .02), (.13, .055, .10), (0, -.35, 0)),
                          ((0, -.02, 0), (.05, .06, .055))], cloth, f, e, voxel=.014, iters=4)

    # posing ----------------------------------------------------------
    def pose(self, t, talk=0., blink=None, look=(0, 0), nod=0., tilt=0., yaw=0., arms=((.25, .1), (.25, .1)), hop=0.,
             squash=0., brow=0., lift=0., happy=0., step=0., wag=0., turn=0., ear=0., sad=0.):
        """arms: (forward swing, sideways raise) for left and right; angles in radians."""
        ph = sum(map(ord, self.name)) % 7
        br = math.sin(t * 2.4 + ph) * .012
        self.root.location = self.home + Vector((0, 0, hop))
        self.root.rotation_euler.z = self.turn + turn
        self.root.scale = Vector((1 + squash * .5, 1 + squash * .5, 1 - squash)) * self.size
        self.hips.scale = (1 + br, 1 + br, 1 - br * .5)
        self.hips.rotation_euler = (0, step * .06, step * .05)
        self.head.rotation_euler = (nod + math.sin(t * 1.7 + ph) * .02, tilt + math.sin(t * 1.3 + ph) * .025, yaw)
        for i, sh in enumerate(self.arms):
            sx = (-1, 1)[i]
            fwd, side = arms[i]
            sh.rotation_euler = (-fwd - math.sin(t * 2.4 + ph + 1) * .03, -sx * side, 0)
        if blink is None:
            c = (t + ph * .61) % 3.4
            blink = max(0, 1 - abs(c - .09) / .09)
        cl = max(blink, happy)
        for lid in self.lids:
            lid.rotation_euler.x = -1.22 + cl * 2.69 - .12 * brow
        for e, line, glints in self.closed:
            shut = cl > .9
            e.scale.y = .66 if shut else .82
            joy = -1 if brow > .5 and talk < 1.2 else 1       # laughing eyes curve up, resting eyes curve down
            line.scale = (1, 1, joy) if shut else (1e-4,) * 3
            line.location.z = -.12 * e["r"] * joy
            for i, g in enumerate(glints):      # (no shine on an eyelid)
                g.scale = (1e-4,) * 3 if shut or cl > .3 and i != 1 else (1,) * 3
        for ball in self.eyes:
            ball.rotation_euler = (look[1] * -.45, 0, look[0] * .45)
        for b, loc, sx in self.brows:
            b.location = loc + Vector((0, 0, brow * .05))
            b.rotation_euler.y = sx * (.12 + brow * .10 + .42 * sad)      # sad: the inner ends go up
        if self.mouth is None:
            pass
        else:
            self._lips(max(0, talk))
            if sad > .5 and talk > .05:      # a sad mouth is the laughing one upside down, and smaller
                self.mouth.scale = Vector((.68, 1, -.55 * self.mouth.scale.z))
            self.tongue.scale = (1e-4,) * 3 if sad > .5 else (1,) * 3
            for o, on in zip(self.toothy, (sad <= .5, sad > .5)):
                o.scale = (1,) * 3 if on else (1e-4,) * 3
            if abs(sad - self.sad) > .01:      # the smile turns over when somebody is sad
                self.sad = sad
                set_tube(self.smile, self._closed_lips(sad), [.006] + [.0125] * 7 + [.006])
        self.pose_ears(t, ph, ear, hop)
        self.tail.rotation_euler = (math.sin(t * 2 + ph) * .04, 0, math.sin(t * (6 + 9 * wag) + ph) * (.06 + .5 * wag))
        if self.s["ears"] == "elephant":
            self.set_trunk(lift, -.72 - .25 * lift + math.sin(t * 1.9) * .25)

    def _lips(self, op):
        self.mouth.scale = (.80 + .2 * op, 1, max(.02, .30 + .75 * op) if op > .05 else .02)
        low = .20 if self.s.get("grin") else .08      # (teeth in a nearly closed mouth would look like a grey lip)
        self.mouth.hide_render = op < low
        self.smile.hide_render = op >= low
        for o in self.mouth.children:
            o.hide_render = op < low

    def pose_ears(self, t, ph, ear, hop):
        for e, sx in self.ears:
            kind = self.s["ears"]
            flap = math.sin(t * 3.1 + ph) * .05 + ear + hop * .5
            if kind == "elephant":
                e.rotation_euler = (0, 0, sx * (.42 - flap * 1.3))
            elif kind == "long":
                e.rotation_euler = (-.05 + hop * .6, sx * (.16 + flap * .5), sx * -.12)
            elif kind == "floppy":
                e.rotation_euler = (0, -sx * (hop * 1.6 + abs(flap) * .6), 0)
            else:
                e.rotation_euler = (0, sx * (.22 + flap * .4), 0)


FRIENDS = {
    "gapu": dict(body="#5FB4E8" if REAL else "#4B90AB", belly="#BFE6FA" if REAL else "#98BFD2", ears="elephant", ear_in="#FF9DB4" if REAL else "#EC909B", tail="rope", acc="scarf",
                 acc_col="#D3202F", acc_dot="#FFD23F", acc_star=True, toenails=True, tuft=True, brow="#2B5F86" if REAL else "#2A4C6B",
                 mouth_z=-.33, mouth_w=.24 if REAL else .31, **(dict(eye=(.262, .115), eye_r=.158, blush=.75) if REAL else dict(
                     eye=(.282, .09), eye_r=.136, blush=.85, white=.78, brow_k=1.25, grin=1.4, cheek=(.44, -.17), iris="#3B2A2C", ear_size=1.16,
                     skull=[((0, -.44, .06), (.150, .17, .19)), ((0, -.49, -.06), (.160, .17, .17))]))),
    "pinku": dict(body="#FFB3CF", belly="#FFF3F7", ears="long", tail="puff", acc="bow", acc_col="#FFC81F", fur=1.,
                  muzzle=True, nose="#F0587E", teeth=True, brow="#C2607F", lashes=True, iris="#7A3B8F"),
    "chiku": dict(body="#F0842A", belly="#FFE9C9", ears="pointy", tail="bushy", acc="bandana", acc_col="#2FA84F", fur=1.,
                  muzzle=True, nose="#6B3420", teeth=True, brow="#8A4414", iris="#3F7A35"),
    "moti": dict(body="#F6DDAE", belly="#FFF8EA", ears="floppy", ear_col="#A2673C", patch="#D9A566", tail="wag", fur=1.,
                 acc="collar", acc_col="#E23B3B", muzzle=True, nose="#3A2622", brow="#8A5A36", iris="#6B3E1E"),
}
