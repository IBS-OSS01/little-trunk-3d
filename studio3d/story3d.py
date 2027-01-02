"""Draw a whole story in real 3D, every frame by Blender, from the scene file that agent/anim/stage.py writes:

    python studio3d/story3d.py scene.json OUT_DIR [--part 0/8] [--w 720] [--spp 8] [--frames 30,60]

One picture per frame and layer: f00123_0.jpg (two layers while one place melts into the next). The scene file has numbers
only, so this program needs no story, no voice and no keys. The parts are cut so that each computer draws few places.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acting  # noqa: E402
import cinema  # noqa: E402
import festive as F3  # noqa: E402
import library  # noqa: E402
import places as P  # noqa: E402
import realworld as RW  # noqa: E402
import worlds  # noqa: E402,F401  (its places join the lists of places.py)
import props3d as P3  # noqa: E402
import toon3d  # noqa: E402
from cast3d import Friend  # noqa: E402
from toon3d import BODY, empty, link, lin, material, set_tube  # noqa: E402

toon3d.GLOW[0], toon3d.IRIS[0], toon3d.FILM[0] = 1.45, 2.1, .45
toon3d.SKIN.update(sheen=.45, rough=.55)      # soft down on the skin catches the light from behind
LENS, EYE, DIST = 2340.0, 2.6, 9.0
SOFT = .12              # how much a full squash or stretch (1 or -1) changes the height: soft like the drawings, never a flat head
P3.PROPS.update(F3.PROPS)
FESTIVE = {"room_christmas": F3.room_christmas, "room_newyear": F3.room_newyear, "room_birthday": F3.room_birthday, "meadow_christmas": F3.meadow_christmas}


def at(x, y, d):
    """Canvas point at depth d -> point in the room."""
    k = (DIST + d) / LENS
    return Vector(((x - 540) * k, d, EYE - (y - 924) * k))


def key(ly):
    return ly["place"], ly["night"], ly["festive"] or ""


class Actor:
    """A friend that takes the poses of the scene file."""

    def __init__(self, fid):
        self.a = a = Friend(fid, (0, 0, 0), 0.)
        g = library.groups(a)
        self.legs = []
        for i, sx in enumerate((-1, 1)):
            e = empty("hip", (sx * .21 * BODY.x, 0, .36 * BODY.z), a.root)
            for o in g["leg%d" % i]:
                if o.parent == a.root:
                    m = o.matrix_local.copy()
                    o.parent = e
                    o.matrix_local = Matrix.Translation(-e.location) @ m
            self.legs.append(e)
        self.parts = [o for o in library.tree(a.root)]
        self.root_y = Vector((0, -.42, .40))
        self.hat, self.seen = None, True
        self.normal = {o.name: o.hide_render for o in self.parts}

    def show(self, on):
        if on != self.seen:
            self.seen = on
            for o in self.parts:
                o.hide_render = not on or self.normal[o.name]

    def put_hat(self, name):
        if self.hat is not None:
            for o in self.hat_parts:      # (a lost hat is off until it is found)
                self.normal[o.name] = o.hide_render = not name
            return
        if not name:
            return
        before = set(bpy.data.objects)
        P3.PROPS[name]()
        new = [o for o in bpy.data.objects if o not in before]
        self.hat = empty("hat", (0, .02, .0), self.a.head)
        top = max((Vector(c).z for c in self.a.skull.bound_box))
        for o in new:
            if o.parent is None:
                o.parent = self.hat
        self.hat.location.z, self.hat.scale = top - .10, (.62,) * 3
        self.hat.rotation_euler = (-.10, .12, 0)
        self.parts += new
        self.hat_parts = new
        self.normal.update({o.name: o.hide_render for o in new})

    def pose(self, f, t, out):
        a = self.a
        self.show(True)
        self.put_hat(f.get("hat"))
        per = (DIST + f["d"]) / LENS
        size = f["k"] * per
        p = at(f["x"], f["y"], f["d"])
        if not f["flying"]:
            p.z = P.gz(p.x, p.y) if out else 0.
        a.size, a.home = size, p
        mix = {}
        for name, w in f["head"]:
            for k, v in library.HEADS[name].items():
                mix[k] = mix.get(k, 0.) + w * v
        s, w = f["side"], f["walk"]
        up = f["up"] * per
        ex, ey, lift = f.get("look") or (0, 0, 0)
        a.pose(t, look=(-.30 * s * (1 - abs(ex)) + 1.1 * ex, -.9 * ey), blink=mix.get("blink", 0.), talk=mix.get("talk", 0.), brow=mix.get("brow", 0.) + .8 * lift, sad=mix.get("sad", 0.),
               hop=0., squash=SOFT * max(-1., min(1., f["squash"])), turn=s * (.46 + .50 * w), yaw=s * (.14 - .30 * w), nod=f["nod"], ear=f["swing"] + f["flop"], arms=((0, 0), (0, 0)))
        a.root.location.z += up
        a.root.rotation_euler.y = f["lean"] + f["rock"]
        st = f["st"]      # long and thin or short and round (acting.py); the head keeps more of its shape than the body
        a.root.scale = Vector((a.root.scale.x * (1 - st / 2), a.root.scale.y * (1 - st / 2), a.root.scale.z * (1 + st)))
        a.head.scale = (1 + .28 * st, 1 + .28 * st, 1 - .55 * st)
        a.head.rotation_euler.y += f["tilt"] + f["cock"]
        a.tail.rotation_euler.z = 2.2 * f["tail"] + .8 * f["flop"]
        for e, (r, lift) in zip(self.legs, f["legs"]):
            e.rotation_euler.x = r * (1.25 if w > .3 else .8)
            e.location.z = .36 * BODY.z + lift
        sd, stoop, down = 1 if s >= 0 else -1, f.get("bend", 0.), f.get("down", 0.)
        if down:
            for e in self.legs:      # the knees give a little
                e.location.z -= down * .9
                e.scale.z = 1 - down / .36
        else:
            for e in self.legs:
                e.scale.z = 1
        # the body bends forward at the hips, to the side the friend looks at (seen from the camera), the head stays up a bit
        a.hips.location, a.hips.rotation_mode = (0, 0, 0), "XYZ"
        bpy.context.view_layer.update()
        if stoop > .001:
            base = a.root.matrix_world.to_3x3().normalized()
            r = base.inverted() @ Matrix.Rotation(sd * stoop, 3, "Y") @ base
            pivot = Vector((0, 0, .30))
            a.hips.rotation_euler = r.to_euler()
            a.hips.location = pivot - r @ pivot - Vector((0, 0, down))
            bpy.context.view_layer.update()
        a.hips.location += a.root.matrix_world.to_3x3().inverted() @ Vector((f["sway"] * per, 0, 0))      # the weight goes over one foot
        bpy.context.view_layer.update()
        inv = a.hips.matrix_world.to_3x3().normalized().inverted()
        for i, sh in enumerate(a.arms):
            deg, long = f["arms"][i]
            r = Matrix.Rotation((1 if i == 0 else -1) * math.radians(deg) + sd * stoop, 3, "Y")
            sh.rotation_euler = library.beside(a, i, inv @ r @ inv.inverted(), long).to_euler()
            sh.scale = (1, 1, long)
        if f.get("trunk"):
            self.trunk(f, per)
        for o in library.tree(a.mouth) + [a.smile] if a.mouth is not None else []:
            self.normal[o.name] = o.hide_render

    def trunk(self, f, per):
        """The trunk follows the drawn curve, a little in front of the face."""
        a, pts = self.a, f["trunk"]
        inv = a.head.matrix_world.to_3x3().inverted()
        q, rad = [Vector((0, -.30, .44))], [.19]
        b = [Vector(((x - pts[0][0]) * per, 0, -(y - pts[0][1]) * per)) for x, y in pts]
        for i in range(8):
            u = i / 7
            v = b[1] * (3 * u * (1 - u) ** 2) + b[2] * (3 * u * u * (1 - u)) + b[3] * u ** 3
            v.y = -a.size * (.16 * math.sin(math.pi * min(1, u * 1.2) / 1.2) + .05 * u)
            q.append(self.root_y + inv @ v)
            rad.append(.165 - .085 * u)
        rad[-1] = .088
        set_tube(a.trunk, q, rad)
        d = (q[8] - q[7]).normalized()
        a.tip.location, a.tip.rotation_euler = q[8], d.to_track_quat("Z", "Y").to_euler()


class Things:
    """Every prop is built once and copied when a frame needs it twice."""

    def __init__(self):
        self.pool, self.used, self.low = {}, {}, {}      # (low: how far a prop goes down below its middle)

    def get(self, name, tint):
        k = name, tint
        pool, n = self.pool.setdefault(k, []), self.used.get(k, 0)
        self.used[k] = n + 1
        if n == len(pool):
            e = empty("thing")
            if not pool:
                before = set(bpy.data.objects)
                if name == "balloon" and tint:
                    F3.balloon(tint)
                else:
                    P3.PROPS[name]()
                new = [o for o in bpy.data.objects if o not in before and o != e]
                for o in new:
                    if o.parent is None:
                        o.parent = e
            else:
                twin = {pool[0][0]: e}
                new = []
                for o in pool[0][1]:
                    c = link(o.copy())
                    twin[o] = c
                    new.append(c)
                for o in pool[0][1]:
                    twin[o].parent = twin[o.parent]
            if not pool:
                bpy.context.view_layer.update()
                self.low[k] = min(((o.matrix_world @ Vector(c)).z for o in new if o.type != "EMPTY" for c in o.bound_box), default=0.)
            pool.append((e, new))
        return pool[n]

    def put(self, things, out):
        self.used = {}
        for q in things:
            e, obs = self.get(q["n"], q.get("tint"))
            per = (DIST + q["d"]) / LENS
            e.location = at(q["x"], q["y"], q["d"])
            if out and not q["held"]:
                e.location.z += P.gz(e.location.x, e.location.y)
            sy = 100 * q["sy"] * per
            e.scale = (100 * q["sx"] * per or 1e-4, sy, sy)
            e.rotation_euler = (0, q["rot"], 0)
            under = e.location.z + self.low[q["n"], q.get("tint")] * sy - (P.gz(e.location.x, e.location.y) if out else 0.)
            if -.35 < under < 0 and not q["held"]:      # nothing sinks into the floor
                e.location.z -= under
            for o in obs:
                o.hide_render = False
        for k, pool in self.pool.items():
            for e, obs in pool[self.used.get(k, 0):]:
                for o in obs:
                    o.hide_render = True


class Set:
    """One place with everybody who plays in it."""

    def __init__(self, k, layers, a):
        kind, night, fest = k
        bpy.ops.wm.read_factory_settings(use_empty=True)
        P._FL.clear()
        P.rng.seed(sum(map(ord, kind)))
        real = kind in RW.PLACES
        P.LEVEL[0] = real
        self.out = real or kind in P.OUT
        build = None if real else FESTIVE.get("%s_%s" % (kind, fest)) or P.OUT.get(kind) or P.IN[kind]
        if real:
            RW.build(kind, night)
        elif self.out:
            P.sky(night, P.FAR.get("snow" if fest == "christmas" else kind, "#5E7F45"))
            build(night)
            if night:
                glow = material("fly", lin("#FFE98A"), emit=14.)
                for _ in range(26):
                    x, y = P.rng.uniform(-6, 6), P.rng.uniform(1.5, 9)
                    P.ball((x, y, P.gz(x, y) + P.rng.uniform(.5, 2.6)), .028, glow)
        else:
            build(night)
        exposure = RW.light(RW.NOW["mood"], True) if real else cinema.light(self.out, night)
        self.air = cinema.Air(self.out, night, snow=kind == "snow", some=.25 if real else 1.)
        self.soft = RW.OPEN if real else cinema.OPEN
        self.cast = {}
        for ly in layers:
            for f in ly["friends"]:
                if f["id"] not in self.cast:
                    self.cast[f["id"]] = Actor(f["id"])
        self.things = Things()
        sc = bpy.context.scene
        cam = self.cam = sc.camera = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
        cam.data.sensor_fit, cam.data.sensor_height, cam.data.lens = "VERTICAL", 24, 24 * LENS / 1920
        cam.rotation_euler = (math.pi / 2, 0, 0)
        sc.render.engine = "CYCLES"
        cy = sc.cycles
        cy.device, cy.samples, cy.use_adaptive_sampling = "CPU", a.spp, False
        cy.use_denoising, cy.denoiser, cy.denoising_prefilter = True, "OPENIMAGEDENOISE", "FAST"
        cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 4, 2, 2, 1
        cy.sample_clamp_indirect, cy.filter_width = 3, 1.05
        cy.caustics_reflective = cy.caustics_refractive = False
        r = sc.render
        r.use_persistent_data = True
        r.threads_mode, r.threads = "FIXED", int(os.environ.get("THREADS", os.cpu_count() or 4))
        r.resolution_x, r.resolution_y = a.w, a.w * 16 // 9
        sc.view_settings.view_transform = "Khronos PBR Neutral"
        if self.out:
            RW.camera(cam)
        sc.view_settings.exposure = exposure if real else (.55 if night and kind != "snow" else .12) if self.out else 0. if night else {"bathroom": -.75, "school": -.38, "kitchen": -.25, "artroom": -.32, "lounge": -.22}.get(kind, -.10)
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 95

    def draw(self, ly, t, path):
        s, tx, ty = ly["cam"]
        here = {f["id"]: f for f in ly["friends"]}
        for fid, who in self.cast.items():
            who.pose(here[fid], t, self.out) if fid in here else who.show(False)
        self.things.put(ly["things"], self.out)
        drift, far = .16 * math.sin(t * .42), DIST / s       # the camera floats a little: near and far things slide past each other
        self.cam.location = ((540 - tx - 540 * s) / (260 * s) + drift, -far, (1600 * s + ty - 960) / (260 * s))
        cinema.lens(self.cam, far, self.soft)
        self.air.move(t)
        self.cam.data.shift_x = -drift * LENS / far / 1920
        bpy.context.scene.render.filepath = path
        bpy.context.scene.cycles.seed = 7      # always the same, or grass and leaves shimmer from picture to picture
        bpy.ops.render.render(write_still=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("out")
    ap.add_argument("--part", default="0/1")
    ap.add_argument("--frames", default="")
    ap.add_argument("--w", type=int, default=720)
    ap.add_argument("--spp", type=int, default=8)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    with open(a.scene) as f:
        sc = acting.play(json.load(f))
    jobs = [(key(ly), i, j) for i, fr in enumerate(sc["frames"]) for j, ly in enumerate(fr["layers"])]
    if a.frames:
        want = set(map(int, a.frames.split(",")))
        jobs = [q for q in jobs if q[1] in want]
    order = {}
    for q in jobs:
        order.setdefault(q[0], len(order))
    jobs.sort(key=lambda q: (order[q[0]], q[1], q[2]))
    i, n = map(int, a.part.split("/"))
    jobs = jobs[len(jobs) * i // n:len(jobs) * (i + 1) // n]
    now, stage = None, None
    for k, i, j in jobs:
        path = os.path.join(out, "f%05d_%d.jpg" % (i, j))
        if os.path.exists(path) and not a.frames:
            continue
        t0 = time.time()
        if k != now:
            stage, now = Set(k, [sc["frames"][q[1]]["layers"][q[2]] for q in jobs if q[0] == k], a), k
            print("built %s in %.0fs" % (k[0], time.time() - t0), flush=True)
            t0 = time.time()
        stage.draw(sc["frames"][i]["layers"][j], sc["frames"][i]["t"], path)
        print("frame %d.%d %.1fs" % (i, j, time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
