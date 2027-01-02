"""Draw one friend's parts once, as see-through pictures that the video maker can move and mix:

    python studio3d/library.py OUT_DIR gapu,pinku [--spp 16]

Every part is lit together with the rest of the friend, but photographed alone: body, tail, legs, arms (at several
angles), ears and heads (every feeling and mouth). OUT_DIR/<friend>.webp-files + <friend>.json say where each part goes.
Units in the json: pictures are PX pixels per 3D unit; (x, y) = the picture's top left corner from the feet, y down.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cast3d  # noqa: E402
import toon3d as T  # noqa: E402

PX = 330                 # pixels per 3D unit (a friend is about 2 units tall)
SIDE, TOP, LOW = 1.9, 3.0, .35     # the photographed area, in units around the feet
TURN = .34               # everybody is photographed turned a little to the right
TURNS = ("front", "turn1", "turn2", "turn3", "turn4", "turn5")     # from the front towards the usual side view
ANGLES = (-45, 0, 45, 90, 135, 180)   # arm directions: 0 = hanging down, 90 = straight out to its own side
HEADS = {      # feeling + mouth: how the face is posed
    "happy0": {}, "happy1": dict(talk=.35), "happy2": dict(talk=.7), "happy3": dict(talk=1.),
    "blink0": dict(blink=1.), "blink2": dict(blink=1., talk=.6), "drowsy": dict(blink=.42, brow=.7),
    "joy": dict(talk=.85, brow=.8), "joyblink": dict(talk=.85, brow=.8, blink=1.),
    "wow0": dict(brow=1.6, blink=-.12), "wow1": dict(brow=1.6, talk=.5, blink=-.12), "wow2": dict(brow=1.6, talk=1., blink=-.12),
    "sad0": dict(sad=1., blink=.12), "sad1": dict(sad=1., talk=.4, blink=.12), "sad2": dict(sad=1., talk=.8, blink=.12),
    "yawn": dict(blink=1., talk=1.35, brow=.8),
}


def light():
    """Soft daylight without a strong colour, so the same pictures fit a sunny garden, a room and (tinted) the night."""
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*T.lin("#D9E6FF"), 1)
    bg.inputs[1].default_value = .42 if T.REAL else .62

    def area(loc, target, size, power, col, seen=True):
        li = bpy.data.lights.new("a", "AREA")
        li.size, li.energy, li.color = size, power, col
        ob = T.link(bpy.data.objects.new("a", li))
        ob.location = loc
        ob.visible_glossy = seen      # (a big lamp would show as a grey window in the eyes)
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if T.REAL:      # one main side and a weaker other side: this is what shows the fur and the folds
        area((-4.2, -4.2, 4.6), (0, 0, 1), 1.8, 560, (1, .95, .86))
        area((4.0, -4.0, 2.4), (0, 0, 1), 3.5, 85, (.84, .90, 1), seen=False)
    else:
        area((-3.0, -5.0, 5.0), (0, 0, 1), 2.6, 400, (1, .93, .84), seen=False)
        area((4.0, -4.0, 2.4), (0, 0, 1), 3.5, 130, (.84, .90, 1), seen=False)
    area((2.6, 3.6, 4.6), (0, 0, 1.2), 1.6, 420, (1, .86, .68))
    area((-3.0, 3.4, 3.8), (0, 0, 1.2), 1.6, 300, (.90, .92, 1))


def tree(ob):
    out = [ob]
    for ch in ob.children:
        out += tree(ch)
    return out


def groups(a):
    """Sort all the pieces of a friend into the parts that move on their own."""
    g = {"tail": tree(a.tail)}
    for i, sh in enumerate(a.arms):
        g["arm%d" % i] = tree(sh)
    for i, (e, sx) in enumerate(a.ears):
        g["ear%d" % i] = tree(e)
    for i, side in enumerate((-1, 1)):
        w = [q for q in getattr(a, "wings", []) if q[1] == side]
        if w:
            g["wing%d" % i] = [o for q in w for o in tree(q[0])]
    if a.s["ears"] == "elephant":
        g["trunk"] = tree(a.trunk) + tree(a.tip)
    done = {o.name for v in g.values() for o in v}
    g["head"] = [o for o in tree(a.head) if o.name not in done]
    done |= {o.name for o in g["head"]}
    g["body"] = [o for o in tree(a.hips) if o.name not in done]
    done |= {o.name for o in g["body"]}
    rest = [o for o in tree(a.root) if o.name not in done and o.type != "EMPTY"]
    base = [o for o in rest if o.parent == a.root]

    def cx(o):
        return sum((o.matrix_local @ Vector(c)).x for c in o.bound_box)
    g["leg0"] = [q for o in base if cx(o) < 0 for q in tree(o)]
    g["leg1"] = [q for o in base if cx(o) >= 0 for q in tree(o)]
    return {k: [o for o in v if o.type != "EMPTY"] for k, v in g.items()}


def beside(a, i, r, long=1.):
    """r (how an arm is turned, seen from the hips), with the arm lifted away to its own side just as far as it needs to lie
    on the round body, not inside it."""
    down, out = r @ Vector((0, 0, -1)), Vector(((-1, 1)[i], 0, 0))
    axis = down.cross(out)
    if not a.belly or axis.length < .05:      # (it points straight out already)
        return r
    shoulder, axis = Vector(a.arms[i].location), axis.normalized()

    def free(lift):
        d = Matrix.Rotation(lift, 3, axis) @ down
        return all(sum(((shoulder[n] + d[n] * at * long - c[n] * T.BODY[n]) / ((e[n] + .05) * T.BODY[n])) ** 2 for n in range(3)) >= 1
                   for c, e in a.belly for at in (.30, .42))
    if free(0.):
        return r
    lo, hi = 0., min(1.2, down.angle(out))
    for _ in range(10):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if free(m) else (m, hi)
    return Matrix.Rotation(hi, 3, axis) @ r


class Studio:
    def __init__(self, fid, out, spp, turn=TURN):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        T_cache = getattr(T, "_MATS", None)
        if T_cache is not None:
            T_cache.clear()
        self.fid, self.out = fid, out
        sc = self.sc = bpy.context.scene
        light()
        self.a = cast3d.Friend(fid, (0, 0, 0), turn)
        cam = T.link(bpy.data.objects.new("c", bpy.data.cameras.new("c")))
        self.w, self.h = int(2 * SIDE * PX), int((TOP + LOW) * PX)
        mid = (TOP - LOW) / 2
        cam.location = (0, -20, mid)
        cam.rotation_euler = (math.pi / 2, 0, 0)
        cam.data.type, cam.data.ortho_scale = "ORTHO", max(2 * SIDE, TOP + LOW)
        self.cam = sc.camera = cam
        sc.render.engine = "CYCLES"
        c = sc.cycles
        c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = spp, True, 4, 2
        c.use_adaptive_sampling = False
        sc.render.film_transparent = True
        sc.render.use_persistent_data = True
        sc.render.use_border = sc.render.use_crop_to_border = True
        sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
        sc.render.resolution_x, sc.render.resolution_y = self.w, self.h
        sc.render.image_settings.color_mode = "RGBA"
        sc.view_settings.view_transform, sc.view_settings.exposure = "Khronos PBR Neutral", .3
        self.pose()
        self.g = groups(self.a)
        # an unseen ball where the head is, so the chest still has a soft shadow under the chin
        self.shade = T.blob("shade", [((0, -.03, .53), (.44, .42, .42))], self.a.solid(self.a.body_c), None, self.a.head)
        self.shade.visible_camera = False
        self.meta = dict({"px": PX, "parts": {}, "points": {}}, **({"real": True} if T.REAL else {}), **({"limb": True} if self.a.s.get("limb") else {}))

    def pose(self, **kw):
        kw.setdefault("blink", 0.)
        # t = 0 with the natural sway taken out, so that every picture lines up with the others
        self.a.pose(0., look=(-.30, 0), arms=((.0, .0), (.0, .0)), **kw)
        a = self.a
        a.root.scale = (a.size,) * 3
        a.hips.scale, a.hips.rotation_euler, a.head.rotation_euler = (1, 1, 1), (0, 0, 0), (0, 0, .12)
        for sh in a.arms:
            sh.rotation_euler = (0, 0, 0)

    def arm(self, i, deg, real=False):
        """Turn an arm in the picture's own plane, so that a flat turn afterwards still looks right. real: beside the body."""
        sh = self.a.arms[i]
        bpy.context.view_layer.update()
        w = (self.a.hips.matrix_world).to_3x3().normalized()
        sgn = -1 if i == 0 else 1
        r = Matrix.Rotation(-sgn * math.radians(deg), 3, "Y")
        r = w.inverted() @ r @ w
        sh.rotation_euler = (beside(self.a, i, r) if real else r).to_euler()

    def spot(self, p):
        """World point -> units from the feet (x right, y down)."""
        return [round(p.x, 4), round(-p.z, 4)]

    def shoot(self, name, show):
        """Photograph the parts in `show` alone (a part inside another one would come out black)."""
        objs = []
        for k, v in self.g.items():
            for o in v:
                o.hide_render = k not in show
            if k in show:
                objs += v
        if self.a.mouth is not None:      # (the closed mouth is a line, the open one a shape: only one of them)
            op = self.op
            for o in tree(self.a.mouth):
                o.hide_render = "head" not in show or op < .08
            self.a.smile.hide_render = "head" not in show or op >= .08
        if not objs:        # (a butterfly has no legs)
            return
        self.shade.hide_render = "body" not in show
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [world_to_camera_view(self.sc, self.cam, o.evaluated_get(dg).matrix_world @ Vector(c)) for o in objs for c in o.evaluated_get(dg).bound_box]
        m = .10 / (2 * SIDE)
        x0, x1 = max(0, min(p.x for p in pts) - m), min(1, max(p.x for p in pts) + m)
        y0, y1 = max(0, min(p.y for p in pts) - m), min(1, max(p.y for p in pts) + m)
        r = self.sc.render
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
        path = os.path.join(self.out, "_%s_%s.png" % (self.fid, name))
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        im = Image.open(path).convert("RGBA")
        ox, oy = round(x0 * self.w), self.h - round(y1 * self.h)
        al = np.asarray(im)[..., 3]
        ys, xs = np.nonzero(al.max(1) > 3)[0], np.nonzero(al.max(0) > 3)[0]
        os.remove(path)
        if not len(ys):
            return
        box = (int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1)
        im.crop(box).save(os.path.join(self.out, "%s_%s.webp" % (self.fid, name)), quality=90, method=4)
        self.meta["parts"][name] = [round((ox + box[0]) / PX - SIDE, 4), round((oy + box[1]) / PX - TOP, 4)]

    def front(self):
        """The whole friend from the front and at the steps of a turn: what is shown while somebody turns round."""
        self.op = 0
        a = self.a
        for step, name in enumerate(TURNS):
            k = step / len(TURNS)
            a.turn = TURN * k
            self.pose()
            a.pose(0., look=(-.30 * k, 0), arms=((.0, .0), (.0, .0)), blink=0.)
            a.root.scale = (a.size,) * 3
            a.hips.scale, a.hips.rotation_euler, a.head.rotation_euler = (1, 1, 1), (0, 0, 0), (0, 0, .12 * k)
            for i in (0, 1):
                self.arm(i, 22, real=True)
            self.shoot(name, tuple(g for g in self.g if g != "trunk"))      # (the video maker adds the moving trunk)
        with open(os.path.join(self.out, self.fid + "_front.json"), "w") as f:
            json.dump({n: self.meta["parts"][n] for n in TURNS}, f)

    def clothes(self):
        """What an outfit changes: body, arms, legs and the pictures of a turn. Head, ears and tail stay the friend's own."""
        self.op = 0
        for name in ("body", "leg0", "leg1"):
            self.shoot(name, (name,))
        for i in (0, 1):
            for d in ANGLES:
                self.pose()
                self.arm(i, d)
                self.shoot("arm%d_%d" % (i, d), ("arm%d" % i,))
        self.a.root.rotation_euler.z = 0
        self.front()
        os.remove(os.path.join(self.out, self.fid + "_front.json"))
        with open(os.path.join(self.out, self.fid + ".json"), "w") as f:
            json.dump({"px": PX, "parts": self.meta["parts"]}, f)

    def heads(self, names):
        """Only these heads again, for a friend that is finished."""
        path = os.path.join(self.out, self.fid + ".json")
        for name in names:
            self.op = max(0, HEADS[name].get("talk", 0))
            self.pose(**HEADS[name])
            self.shoot("head_" + name, ("head",))
        meta = json.load(open(path))
        meta["parts"].update(self.meta["parts"])
        with open(path, "w") as f:
            json.dump(meta, f)

    def run(self):
        a, g = self.a, self.g
        self.op = 0
        P = self.meta["points"]
        bpy.context.view_layer.update()
        at = lambda o, p=(0, 0, 0): self.spot(o.matrix_world @ Vector(p))
        for i in (0, 1):
            P["arm%d" % i] = at(a.arms[i])
            P["leg%d" % i] = at(a.root, ((-1, 1)[i] * .21 * T.BODY.x, 0, .36 * T.BODY.z))
        P["hand"] = .46 if a.s.get("bird") is None else .56     # how far the hand is from the shoulder
        if a.s.get("wings4"):
            P["hand"] = .26
        P["neck"], P["tail"] = at(a.head), at(a.tail)
        for i, (e, _) in enumerate(a.ears):
            P["ear%d" % i] = at(e)
        P["mouth"] = at(a.beak, (0, -.12, 0)) if a.s.get("beak") else at(a.head, a.surf(0, a.s.get("mouth_z", -.285))[0])
        P["trunk"] = at(a.head, (0, -.42, .40))
        P["top"] = -max((o.matrix_world @ Vector(c)).z for k in ("head", "ear0") for o in g.get(k, []) for c in o.bound_box if o.type == "MESH")
        self.shoot("body", ("body",))
        if g["tail"]:
            self.shoot("tail", ("tail",))
        for i in (0, 1):
            self.shoot("leg%d" % i, ("leg%d" % i,))
            if g.get("wing%d" % i):
                self.shoot("wing%d" % i, ("wing%d" % i,))
            if g.get("ear%d" % i):
                self.shoot("ear%d" % i, ("ear%d" % i,))
        for i in (0, 1):
            for d in ANGLES:
                self.pose()
                self.arm(i, d)
                self.shoot("arm%d_%d" % (i, d), ("arm%d" % i,))
        for name, kw in HEADS.items():
            self.op = max(0, kw.get("talk", 0))
            self.pose(**kw)
            self.shoot("head_" + name, ("head",))
        if g.get("trunk"):      # a ball of the same skin: the video maker rolls it out into a trunk that can reach anywhere
            self.pose()
            ob = T.blob("roll", [((0, 0, 0), .5)], a.solid(a.body_c), None, None, voxel=.03)
            ob.location = (0, 0, 1.2)
            for v in g.values():
                for o in v:
                    o.hide_render = True
            for o in tree(a.mouth) + [a.smile]:
                o.hide_render = True
            self.g = g = {"roll": [ob]}
            a.mouth = None
            self.shoot("roll", ("roll",))
        with open(os.path.join(self.out, self.fid + ".json"), "w") as f:
            json.dump(self.meta, f)


if __name__ == "__main__":
    out, ids = os.path.abspath(sys.argv[1]), sys.argv[2].split(",")
    spp = int(sys.argv[sys.argv.index("--spp") + 1]) if "--spp" in sys.argv else 10
    os.makedirs(out, exist_ok=True)
    if "--front" in sys.argv:       # only the picture from the front
        for f in ids:
            Studio(f, out, spp, turn=0.).front()
            print("FRONT", f, flush=True)
        ids = []
    if "--heads" in sys.argv:       # e.g. --heads sad0,sad1,sad2
        for f in ids:
            Studio(f, out, spp).heads(sys.argv[sys.argv.index("--heads") + 1].split(","))
            print("HEADS", f, flush=True)
        ids = []
    for f in ids:
        if os.path.exists(os.path.join(out, f + ".json")) and "--again" not in sys.argv:
            continue
        t0 = time.time()
        studio = Studio(f, out, spp)
        studio.clothes() if cast3d.split(f)[1] else studio.run()      # ("gapu-pyjamas": only what the outfit changes)
        print("DONE", f, round(time.time() - t0), "s", flush=True)
