"""All of Gapu's friends in 3D, following the descriptions in agent/anim/cast.py (colours, ears, clothes...)."""
import importlib.util
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outfits  # noqa: E402
from toon3d import FRIENDS, Toon, blob, empty, fur, lin, link, material, mesh_from, mix, paint, smooth, sphere_arrays, tube  # noqa: E402

WHITE = np.ones(3)
ON_HEAD = ("bow", "cap", "flower", "sailor", "starclip", "crown", "eggshell")


def _cast():
    """The CAST table from the video maker, read without importing its drawing library."""
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agent", "anim", "cast.py"), encoding="utf8").read()
    ns = {}
    exec(re.search(r"^CAST = \{.*?^\}", src, re.S | re.M).group(0), ns)
    return ns["CAST"]


CAST = _cast()
FUZZY = dict(fur=1., muzzle=True, nose="#4A2C22")
SMOOTH = dict(fur=0, mouth_z=-.31, mouth_w=.22)
BIRD = dict(fur=.8, mouth=False, bird=True, ears="none", tail="none")
MORE = {     # what 3D needs on top of the table
    "mitthu": dict(BIRD, body="#35B558", belly="#BFF08A", beak="#F0503C", hook=True, tail="feathers", acc="ring",
                   acc_col="#F0503C", wing="#1E8F45", crest="#7BE07A"),
    "dadi": dict(SMOOTH, ears="none", tail="stub", glasses=True, brow="#EDEDED", brow_r=1.5, eye_r=.13),
    "bhuru": dict(FUZZY, brow="#5E3A20"), "mikku": dict(FUZZY, nose="#F0789A", brow="#6C7686", iris="#3F8F6A"),
    "gullu": dict(BIRD, eye_r=.20, eye=(.235, .08), rings=True, ears="owl", brow="#6F5AA8", iris="#E08A1E"),
    "tinku": dict(SMOOTH, ears="none", frog=True, eye=(.30, .50), eye_r=.165, mouth_w=.33, mouth_z=-.20, brow="#3E9A3C", iris="#C9721E"),
    "banku": dict(FUZZY, muzzle=False, nose="#7A4A2C", nose_z=-.13, brow="#6E4526", tail="curl"),
    "zuzu": dict(FUZZY, muzzle=False, nose=None, brow="#3B4252"),
    "mishti": dict(FUZZY, brow="#3B4252", nose="#2A2F3A"),
    "batu": dict(BIRD, bill=True), "hima": dict(BIRD, face="#FFFFFF"), "peelu": dict(BIRD, brow="#B98412"),
    "neelu": dict(BIRD, crest="#2FA36B", brow="#1E4FA8"),
    "tara": dict(FUZZY, neck3d=.42, brow="#A5682A", lashes=True, nose="#8A5426"),
    "shanu": dict(FUZZY, brow="#A8571A", nose="#7A3B1E"), "baghu": dict(FUZZY, brow="#5A3E2B", nose="#E0607A"),
    "gauri": dict(FUZZY, muzzle=False, nose=None, brow="#8A5A3C", lashes=True),
    "meemi": dict(FUZZY, muzzle=False, nose=None, brow="#A89A82"),
    "kanto": dict(FUZZY, fur=.7, brow="#7A4E33"),
    "titli": dict(SMOOTH, ears="none", tail="none", wings4=True, small=True, brow="#5A3AA0", lashes=True, mouth_z=-.28, mouth_w=.16),
    "lulu": dict(SMOOTH, nose=None, brow="#7A63B8", lashes=True, mouth=False), "nimmi": dict(FUZZY, nose="#F0789A", brow="#6C829A", iris="#5A3A8F"),
    "sona": dict(FUZZY, brow="#8A5A2C", nose="#5A3322"),
}


def split(fid):
    """"gapu-pyjamas" -> ("gapu", "pyjamas"): a friend and the clothes it wears (outfits.py)."""
    return (fid + "-").split("-")[:2]


def spec(fid):
    fid = split(fid)[0]
    if fid in FRIENDS:
        return dict(CAST.get(fid, {}), **FRIENDS[fid])
    return dict(CAST[fid], **MORE[fid])


def ball(name, loc, rad, col, parent, rot=(0, 0, 0), **kw):
    kw.setdefault("rough", .5)
    ob = blob(name, [((0, 0, 0), rad)], material("b%s%s" % (col, sorted(kw.items())), lin(col), **kw), None, parent)
    ob.location, ob.rotation_euler = loc, rot
    return ob


class Friend(Toon):
    def __init__(self, fid, loc=(0, 0, 0), turn=0, size=1.):
        s = spec(fid)
        fid, s["wear"] = split(fid)
        if s["wear"] in ("pyjamas", "sport") and s.get("acc") not in ON_HEAD:      # (no scarf or shawl over a nightsuit)
            s["acc"] = None
        s.setdefault("ears", "none")
        s.setdefault("tail", "none")
        super().__init__(fid, s, loc, turn, size)
        self.baby()

    # ------------------------------------------------------------ colours
    def marks(self, c, p, where):
        s = self.s
        if s.get("spots"):
            k = lin(s["spots"])
            pts = [(-.30, -.2, .35), (.28, -.25, .55), (-.2, .28, .7), (.33, .1, .3), (-.36, .1, .62), (.1, .33, .4), (.0, .3, .9),
                   (.40, .0, .8), (-.42, -.05, .15)] if where == "body" else \
                [(-.42, -.15, .34), (.48, .0, .26), (-.2, .38, .3), (.22, .3, .42), (.05, -.12, .54), (-.5, .15, .0), (.3, .45, .0), (-.1, .5, -.1)]
            r = .055 if s["spots"] == "#FFFFFF" else .115
            d = min((p - Vector(q)).length - r * (1 + .3 * math.sin(i * 7)) for i, q in enumerate(pts))
            c = mix(c, k, smooth(.02, -.02, d))
        if s.get("stripes"):
            k = lin(s["stripes"])
            if where == "body":
                a = abs(p.x) * 1.0 + .0
                w = math.sin(p.z * 27 + 3 * a) - .05 - (1.2 if p.y < -.1 and a < .20 else 0)
            else:
                a = math.hypot(p.x, p.y + .1)
                front = p.y < -.15
                w = math.sin(abs(p.x) * 33 + 1.57) - .2 - (6 * max(0, .27 - p.z) if front else 0) if p.z > .2 or not front else -1
                if abs(p.x) > .42 and p.z < .2:
                    w = max(w, math.sin(p.z * 24) - .4)
            c = mix(c, k, smooth(-.05, .2, w))
        return c

    def body_col(self, p, n):
        return self.marks(super().body_col(p, n), p, "body") if self.s.get("spots") or self.s.get("stripes") else super().body_col(p, n)

    def head_col(self, p, n):
        s, front = self.s, smooth(.0, -.25, p.y)
        c0 = self.body_c
        c = self.marks(c0, p, "head")
        if s.get("face_col"):
            d = min(math.hypot((abs(p.x) - .20) / .30, (p.z - .10) / .30), math.hypot(p.x / .46, (p.z + .20) / .30))
            c = mix(c, lin(s["face_col"]), front * smooth(1.05, .92, d))
        if s.get("face"):
            d = min(math.hypot((abs(p.x) - .22) / .27, (p.z - .05) / .34), math.hypot(p.x / .42, (p.z + .22) / .28))
            c = mix(c, lin(s["face"]), front * smooth(1.05, .92, d))
        dark, low = 0., .21
        if s.get("panda"):
            d = math.hypot((abs(p.x) - .27) / .225, (p.z - .035 + .45 * (abs(p.x) - .27)) / .245)
            dark, low = front * smooth(1.05, .92, d), .30       # (the cheeks sit under the eye patches)
            c = mix(c, lin(s["limb"]), dark)
        if s.get("rings"):
            c = mix(c, self.belly_c, front * smooth(.30, .27, math.hypot(abs(p.x) - .235, p.z - .08)))
        if s.get("muzzle"):
            c = mix(c, self.belly_c, front * smooth(.36, .24, math.hypot(p.x * .85, p.z + .22)))
        if s.get("patch") and p.x > 0:
            c = mix(c, lin(s["patch"]), front * smooth(.30, .22, math.hypot(p.x - .27, p.z - .12)))
        return mix(self.cheeks(c, p, front, low), c, dark)

    # ------------------------------------------------------------ body
    def _build(self):
        s = self.s
        if s.get("snout"):
            w = 1.25 if s.get("hippo") else 1
            s["skull"] = [((-.13 * w, -.50, -.19), (.20 * w, .20, .17)), ((.13 * w, -.50, -.19), (.20 * w, .20, .17)), ((0, -.5, -.21), (.2 * w, .2, .17))]
            s["mouth_z"], s["mouth_w"] = -.27, .15 * w
        if s.get("frog"):
            s["skull"] = [((x, -.12, .47), (.19, .19, .19)) for x in (-.30, .30)]
        if s.get("bird"):
            self._bird_body()
        elif s.get("wings4"):
            self._small_body()
        else:
            self._body()
            if s.get("neck3d"):
                nk = blob("neck", [((0, .0, .95 + i * .09), (.20 - .006 * i, .19, .12)) for i in range(7)], self.skin,
                          lambda p, n: self.marks(self.body_c, Vector((p.x * 1.6, p.y * 1.6, (p.z - .9) * 1.1 + .25)), "body"), self.hips, voxel=.025)
                self._fur(nk, lambda p, n: self.marks(self.body_c, Vector((p.x * 1.6, p.y * 1.6, (p.z - .9) * 1.1 + .25)), "body"), 9000, .035, comb=(0, 0, -.6))
        self._head()
        self._tail()
        self._outfit()
        for part in ("snout", "beak", "horns", "mane", "beard", "whiskers", "comb", "spikes", "shell", "peacock", "crest", "glasses", "wings4"):
            if s.get(part):
                getattr(self, "add_" + part)(s[part])
        self.dress(s.get("acc"), s.get("acc_col", "#FFFFFF"))
        if s["wear"]:
            outfits.WEAR[s["wear"]](self)

    def _feet(self, col, web=True):
        for sx in (-1, 1):
            blob("foot", [((sx * .17 + dx, -.20, .045), (.05, .15, .045), (0, 0, -dx * 4)) for dx in (-.07, 0, .07)] + [((sx * .17, -.08, .06), (.10, .10, .06))],
                 material("feet" + col, lin(col), rough=.45, sss=.2), None, self.root, voxel=.018, iters=4)

    def _bird_body(self):
        g = self.hips = empty(self.name + "_hips", (0, 0, 0), self.root)
        self.belly = [((0, .02, .50), (.44, .40, .43)), ((0, .01, .85), (.30, .28, .28))]
        b = blob(self.name + "_body", self.belly + [((0, .36, .40), (.17, .22, .13))],
                 self.skin, self.body_col, g)
        self._fur(b, self.body_col, 26000, .045, comb=(0, 0, -.9))
        self._feet("#FF9F2E")
        wc = lin(self.s.get("wing", self.s["body"]))
        col = lambda p, n: mix(wc, wc * .72, smooth(-.25, -.5, p.z))
        for sx in (-1, 1):
            sh = empty("sh", (sx * .34, .0, .73), g)
            w = blob("wing", [((sx * .03, 0, -.13), (.085, .16, .20)), ((sx * .05, .03, -.32), (.07, .15, .20)), ((sx * .05, .07, -.48), (.045, .09, .12))],
                     self.skin, col, sh, voxel=.022)
            self._fur(w, col, 9000, .045, comb=(0, .1, -1))
            self.arms.append(sh)

    def _small_body(self):
        g = self.hips = empty(self.name + "_hips", (0, 0, 0), self.root)
        band = lambda p, n: mix(self.body_c, self.belly_c, smooth(-.2, .2, math.sin(p.z * 24)))
        blob("body", [((0, .02, .92), (.21, .19, .20)), ((0, .02, .68), (.19, .17, .22)), ((0, .03, .45), (.13, .12, .18))], self.skin, band, g)
        for sx in (-1, 1):
            sh = empty("sh", (sx * .15, -.04, .82), g)
            blob("arm", [((0, 0, -.10), (.05, .05, .13)), ((0, 0, -.24), .062)], self.skin, self.limb_col, sh, voxel=.02)
            blob("leg", [((sx * .09, -.02, .30), (.05, .05, .13)), ((sx * .10, -.05, .18), (.065, .09, .05))], self.skin, self.limb_col, g, voxel=.02)
            self.arms.append(sh)

    # ------------------------------------------------------------ ears and tails
    def other_ear(self, kind, sx, ec, pink):
        if kind in ("none", "frog"):
            return None
        if kind in ("round", "mouse", "tiny"):
            r = {"round": .19, "mouse": .30, "tiny": .11}[kind]
            e = empty("ear", (sx * (.42 if kind != "mouse" else .45), .04, .80 if kind != "mouse" else .84), self.head)
            col = lambda p, n: mix(ec if kind != "mouse" else self.body_c, pink if not self.s.get("panda") else ec * 1.8,
                                   smooth(1.0, .8, math.hypot(p.x, p.z - r * .45) / (r * .72)) * smooth(0, -.3, n.y))
            ob = blob("ear", [((0, 0, r * .45), (r, .07, r))], self.skin, col, e)
        elif kind == "side":
            e = empty("ear", (sx * .52, .04, .52), self.head)
            col = lambda p, n: mix(ec, pink, smooth(1, .75, math.hypot((p.x - sx * .19) / .15, p.z / .075)) * smooth(0, -.3, n.y))
            ob = blob("ear", [((sx * .17, 0, 0), (.21, .06, .115)), ((sx * .02, 0, 0), (.09, .06, .07))], self.skin, col, e, voxel=.02)
        else:      # owl tufts
            e = empty("ear", (sx * .33, -.02, .86), self.head)
            col = lambda p, n: ec
            ob = blob("ear", [((0, 0, .02), (.10, .08, .10)), ((sx * .05, 0, .13), (.055, .05, .10))], self.skin, col, e, voxel=.02)
        self._fur(ob, col, 7000, .035, comb=(0, 0, .5))
        return e

    def pose_ears(self, t, ph, ear, hop):
        if self.s["ears"] in ("elephant", "long", "floppy", "pointy"):
            return super().pose_ears(t, ph, ear, hop)
        flap = math.sin(t * 3.1 + ph) * .05 + ear + hop * .5
        for e, sx in self.ears:
            e.rotation_euler = (0, sx * ({"side": .22}.get(self.s["ears"], .30) + flap), 0)

    def _tail(self):
        kind = self.s["tail"]
        if kind in ("puff", "bushy", "wag"):
            return super()._tail()
        self.tail = empty("tail", (0, .32, .32), self.hips)
        c = self.solid(self.limb_c)
        if kind in ("thin", "tuft", "curl"):
            pts = [(0, 0, 0), (.10, .20, .02), (.28, .30, .16), (.42, .28, .40), (.44, .26, .60)] if kind != "curl" else \
                [(0, 0, 0), (.15, .20, -.02), (.42, .26, .10), (.55, .26, .40), (.40, .26, .58), (.26, .26, .44), (.36, .26, .36)]
            tube("t", pts, [.045] * (len(pts) - 1) + [.03], c, self.tail)
            if kind == "tuft":
                col = lin(self.s.get("mane") or self.s.get("spots") or "#8A5A3C")
                ob = blob("tuft", [((.44, .26, .64), (.07, .07, .10))], self.skin, lambda p, n: col, self.tail)
                fur(ob, lambda p, n: col, 4000, .08, comb=(0, 0, .9))
        elif kind == "stub":
            blob("t", [((0, .10, -.12), (.06, .12, .05))], c, None, self.tail)
        elif kind == "feathers":
            for i, (x, col) in enumerate(((-.09, "#2C6FD6"), (.09, "#2C6FD6"), (0, "#3D8BFD"))):
                ball("tf", (x, .26, -.10), (.07, .30, .025), col, self.tail, (.65, 0, -x * 2.4), sheen=.3)
        elif kind == "rope":
            Toon._tail(self)

    # ------------------------------------------------------------ extras
    def on_skull(self, x, z, out=0.):
        p, n = self.surf(x, z)
        return p + n * out

    def add_snout(self, col):
        c = lin(col)
        old = self.head_col
        me = self.skull.data
        at = me.color_attributes["col"].data
        for i, v in enumerate(me.vertices):
            q = v.co - Vector((0, 0, .42))
            k = smooth(-.46, -.53, q.y) * smooth(.08, .0, q.z)
            if k:
                at[i].color = (*mix(np.asarray(old(q, v.normal)), c, k), 1)
        for ch in self.skull.children:
            if ch.name.startswith(self.skull.name + "_fur"):
                cv = ch.data
                pos = np.empty(len(cv.points) * 3, np.float32)
                cv.points.foreach_get("position", pos)
                pos = pos.reshape(-1, 3, 3)[:, 0]
                q = (pos[:, 1] < -.52) & (pos[:, 2] < .46)
                cv.remove_curves(indices=[int(i) for i in np.nonzero(q)[0]])
        w = 1.3 if self.s.get("hippo") else 1
        for sx in (-1, 1):
            p = self.on_skull(sx * .095 * w, -.10, .0)
            ball("nostril", p, (.026 * w, .014, .034), "#8A5A6A", self.head, rough=.6)
        if self.s.get("hippo"):
            self.s["mouth_w"] = .20
            self._mouth()
            for sx in (-1, 1):
                ball("tooth", self.on_skull(sx * .11, -.265, .0) + Vector((0, -.02, -.02)), (.035, .025, .045), "#FFFDF5", self.head, rough=.2, coat=.5)

    def add_beak(self, col):
        s = self.s
        up = self.beak = empty("beak", self.on_skull(0, -.10), self.head)
        low = self.beak_low = empty("beaklow", (0, .02, -.035), up)
        m = material("beak" + col, lin(col), rough=.3, coat=.4, sss=.15)
        if s.get("bill"):
            blob("bu", [((0, -.10, .02), (.15, .16, .045)), ((0, -.02, .045), (.10, .10, .06)), ((0, -.21, .025), (.13, .07, .03))], m, None, up, voxel=.016)
            blob("bl", [((0, -.10, -.02), (.125, .15, .03))], m, None, low)
        elif s.get("hook"):
            blob("bu", [((0, -.04, .04), (.10, .12, .10)), ((0, -.14, .0), (.065, .07, .10)), ((0, -.17, -.08), (.03, .035, .07))], m, None, up, voxel=.014, iters=4)
            blob("bl", [((0, -.05, -.05), (.07, .07, .05))], m, None, low)
        else:
            vs, fs = sphere_arrays()
            for par, k, ln in ((up, 1, .24), (low, -.55, .18)):
                me = mesh_from([Vector((v.x * .105 * (1 - max(0, -v.y)) ** .6 if v.y < 0 else v.x * .105, v.y * (ln if v.y < 0 else .05), (max(0, v.z) if k > 0 else min(0, v.z)) * .10 * abs(k) * (1 - max(0, -v.y) * .8))) for v in vs], fs)
                me.materials.append(m)
                link(bpy.data.objects.new("bk", me), par)

    def _lips(self, op):
        super()._lips(op)

    def pose(self, t, talk=0., **kw):
        super().pose(t, talk=talk, **kw)
        if self.s.get("beak"):
            self.beak_low.rotation_euler.x = .75 * max(0, talk)
            self.beak.rotation_euler.x = -.16 * max(0, talk)
        for w, sx, up in getattr(self, "wings", []):
            w.rotation_euler = (0, 0, sx * (.25 + .55 * math.sin(t * 11)))

    def add_horns(self, col):
        tall = self.s.get("neck3d")
        for sx in (-1, 1):
            if tall:
                tube("horn", [(sx * .14, .0, .88), (sx * .16, .0, 1.02), (sx * .17, .0, 1.14)], [.04, .035, .035], self.solid(self.body_c), self.head)
                ball("hk", (sx * .17, .0, 1.17), (.065,) * 3, col, self.head, sheen=.4, rough=.8)
            else:
                tube("horn", [(sx * .20, .0, .86), (sx * .27, .0, .98), (sx * .25, -.03, 1.09), (sx * .20, -.05, 1.13)], [.06, .05, .032, .01], self.solid(lin(col)), self.head)

    def add_mane(self, col):
        c = lin(col)
        if self.s.get("animal") == "lion cub":
            balls = [((math.cos(a) * .55, .13, .40 + math.sin(a) * .52), (.20, .24, .20)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]] + [((0, .30, .42), (.50, .32, .50))]
            f = lambda p, n: mix(c, c * .62, smooth(.55, .35, math.hypot(p.x, p.z - .4)))
            ob = blob("mane", balls, self.skin, f, self.head, voxel=.04)
            fur(ob, f, 60000, .17, comb=(0, -.1, -.35), radius=.005)
        else:
            f = lambda p, n: c
            ob = blob("mane", [((0, -.30 + i * .12, .90 + .07 * math.sin(i / 7 * math.pi) - max(0, i - 4) ** 2 * .035), (.07, .10, .13)) for i in range(8)], self.skin, f, self.head, voxel=.028)
            fur(ob, f, 16000, .13, comb=(0, .1, .6), radius=.005)

    def add_beard(self, _):
        c = self.body_c
        ob = blob("beard", [((0, -.40, .08), (.09, .07, .09)), ((0, -.42, -.04), (.05, .045, .09))], self.skin, lambda p, n: c, self.head, voxel=.02)
        fur(ob, lambda p, n: c, 6000, .09, comb=(0, 0, -1))

    def add_whiskers(self, _):
        m = material("whisk", lin("#F7F7F7"), rough=.4)
        for sx in (-1, 1):
            for dz in (-.05, 0., .05):
                p = self.on_skull(sx * .20, -.19 + dz * .7, .0)
                tube("w", [p, p + Vector((sx * .17, -.05, dz * .8)), p + Vector((sx * .33, -.02, dz * 1.6 - .02))], [.006, .005, .001], m, self.head, res=2)

    def add_comb(self, _):
        for y, h in ((-.16, .05), (-.05, .08), (.06, .055)):
            ball("comb", (0, y, .96 + h * .4), (.03, .055, h), "#F04848", self.head, sss=.3)

    def add_crest(self, col):
        for i, (dy, r) in enumerate(((-.10, -.2), (.0, .1), (.10, .45))):
            tip = Vector((0, -.02 + dy + r * .1, 1.17 - abs(dy) * .4))
            if self.s.get("peacock"):
                tube("cr", [(0, dy * .5, .92), tip], [.010, .008], self.solid(lin(col)), self.head) if False else None
                x = (i - 1) * .13
                ball("cs", (x * .5, .0, 1.0), (.010, .010, .12), col, self.head, (0, x * 2.2, 0))
                ball("cb", (x * 1.05, .0, 1.13), (.04, .025, .05), "#2F6FE0", self.head, coat=.3)
            else:
                ball("cr", tip - Vector((0, 0, .14)), (.035, .05, .13), col, self.head, (-r * 1.4, 0, 0), sheen=.4)

    def add_spikes(self, col):
        c, tip = lin(col), lin("#E9CFA8")
        old = [((0, .30, .42), (.60, .40, .60))]
        ob = blob("hs", old, self.skin, lambda p, n: c * .8, self.head)
        self._quills(ob, c, tip, lambda p: p.y > -.02)
        ob = blob("bs", [((0, .20, .56), (.44, .32, .44))], self.skin, lambda p, n: c * .8, self.hips)
        self._quills(ob, c, tip, lambda p: p.y > .05)

    def _quills(self, ob, c, tip, keep):
        vs, fs, cs = [], [], []
        rng = np.random.default_rng(3)
        me = ob.data
        for i in rng.permutation(len(me.vertices))[:420]:
            v = me.vertices[int(i)]
            if not keep(v.co):
                continue
            n = (v.normal + Vector((0, .25, .15)) + Vector(rng.normal(size=3)) * .10).normalized()
            u = n.orthogonal().normalized()
            w = n.cross(u)
            o, L = len(vs), rng.uniform(.17, .25)
            vs += [v.co + (u * math.cos(a) + w * math.sin(a)) * .026 for a in (0, 1.57, 3.14, 4.71)] + [v.co + n * L]
            cs += [c] * 4 + [tip]
            fs += [[o + j, o + (j + 1) % 4, o + 4] for j in range(4)]
        q = mesh_from(vs, fs)
        a = q.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[np.array(cs, np.float32), np.ones(len(cs), np.float32)].ravel())
        q.materials.append(material("quill", attr=True, rough=.5))
        link(bpy.data.objects.new("q", q), ob)

    def add_shell(self, col):
        c, line, rim = lin(col), lin("#E9D58F"), lin("#F3E3A6")
        vs, fs = sphere_arrays(120, 80)
        me = mesh_from([Vector((v.x * .60, max(0, v.y) * .44 + .06, v.z * .58 + .66)) for v in vs], fs)
        cells = [(0, 0)] + [(math.cos(a) * .33, math.sin(a) * .32) for a in np.arange(6) * math.pi / 3 + .52] + [(math.cos(a) * .60, math.sin(a) * .58) for a in np.arange(10) * math.pi / 5]

        def col_(p, n):
            d = sorted(math.hypot(p.x - x, p.z - .66 - z) for x, z in cells)
            return mix(line, mix(c, c * 1.35, smooth(.12, .0, d[0])), smooth(.012, .035, d[1] - d[0]))
        paint(me, col_)
        me.materials.append(material("shell", attr=True, rough=.35, coat=.35))
        link(bpy.data.objects.new("shell", me), self.hips)
        pts = [(math.cos(a) * .60, .07, .66 + math.sin(a) * .58) for a in np.linspace(0, 2 * math.pi, 25)]
        tube("rim", pts, [.055] * 25, self.solid(rim), self.hips)

    def add_peacock(self, _):
        fan = empty("fan", (0, .34, .40), self.hips)
        for row, (n, L, sp) in enumerate(((13, 1.50, 1.35), (10, 1.16, 1.15))):
            for a in np.linspace(-sp, sp, n):
                q = empty("pf", (0, .05 * (1 - row), 0), fan)
                q.rotation_euler = (-.12, a, 0)
                ball("st", (0, 0, L * .5), (.045, .012, L * .5), "#2FA36B", q, sheen=.5)
                for r, y, col in ((.135, 0, "#1F8F5F"), (.095, -.012, "#F2C230"), (.060, -.022, "#29B7C9"), (.036, -.032, "#1F3FB0")):
                    ball("eye", (0, y, L), (r * .85, .018, r * 1.05), col, q, coat=.25, sheen=.3)

    def add_glasses(self, _):
        m = material("specs", lin("#C98A2B"), rough=.2, coat=.7)
        ex, ez = self.s.get("eye", (.245, .07))
        for sx in (-1, 1):
            p = self.on_skull(sx * ex, ez, .0) + Vector((0, -.085, .42 * 0))
            tube("rim", [p + Vector((math.cos(a) * .185, -.01 + abs(math.cos(a)) * .02 * 0 + (sx * math.cos(a)) * .035, math.sin(a) * .185)) for a in np.linspace(0, 2 * math.pi, 19)], [.014] * 19, m, self.head)
            tube("arm", [p + Vector((sx * .185, .04, 0)), p + Vector((sx * .30, .35, .02)), p + Vector((sx * .33, .55, .0))], [.012] * 3, m, self.head)
        a, b = (self.on_skull(sx * ex, ez, 0) + Vector((-sx * .175, -.12, .02)) for sx in (-1, 1))
        tube("br", [a, (a + b) / 2 + Vector((0, -.02, .03)), b], [.013] * 3, m, self.head)

    def add_wings4(self, _):
        self.wings = []
        for sx in (-1, 1):
            for up, loc, rad, cols in ((1, (.44, 0, .22), (.42, .02, .40), ("#FF5C6C", "#FFB03B", "#FFE45C")), (0, (.34, 0, -.34), (.32, .02, .33), ("#3CC777", "#3D8BFD", "#A6DBFF"))):
                w = empty("w", (sx * .05, .16, .85), self.hips)
                vs, fs = sphere_arrays(72, 48)
                L = Vector((loc[0] * sx, 0, loc[2]))
                me = mesh_from([Vector((v.x * rad[0], v.y * .02 - .16 * v.x * v.x, v.z * rad[2])) + L for v in vs], fs)
                a, b, c = map(lin, cols)

                def col(p, n, L=L, rad=rad, a=a, b=b, c=c):
                    d = math.hypot((p.x - L.x) / rad[0], (p.z - L.z) / rad[2])
                    k = mix(mix(c, b, smooth(.32, .42, d)), a, smooth(.62, .72, d))
                    return mix(k, WHITE, smooth(.05, .03, min(math.hypot(p.x - L.x - math.cos(q) * rad[0] * .84, p.z - L.z - math.sin(q) * rad[2] * .84) for q in np.arange(10) * .628)))
                paint(me, col)
                me.materials.append(material("wing", attr=True, rough=.4, sss=.3, coat=.2))
                link(bpy.data.objects.new("wm", me), w)
                self.wings.append((w, sx, up))
            tube("ant", [(sx * .12, -.05, .92), (sx * .20, -.08, 1.10), (sx * .34, -.10, 1.22)], [.014, .012, .010], self.solid(self.body_c * .7), self.head)
            ball("ab", (sx * .35, -.10, 1.23), (.05,) * 3, "#FFB3C6", self.head, coat=.4)

    # ------------------------------------------------------------ clothes
    def flower(self, parent, loc, col, r=.075, rot=(0, 0, 0)):
        e = empty("fl", loc, parent)
        e.rotation_euler = rot
        for i in range(5):
            a = i * 2 * math.pi / 5
            ball("pt", (math.cos(a) * r, 0, math.sin(a) * r), (r * .72, r * .32, r * .72), col, e, sss=.3)
        ball("pc", (0, -r * .3, 0), (r * .5,) * 3, "#FFC93C" if col != "#FFD43B" else "#FF9F43", e)
        return e

    def ring(self, col, fat=.045, z=1.0):
        keep = self.s.get("acc"), self.s.get("acc_col"), self.s.get("acc_dot")
        self.notag = keep[0] == "ring"
        self.s.update(acc="collar", acc_col=col, acc_dot=None)
        Toon._outfit(self)
        self.s.update(acc=keep[0], acc_col=keep[1], acc_dot=keep[2])

    def _outfit(self):
        acc = self.s.get("acc")
        if acc in ("scarf", "bandana", "collar", "bow"):
            if acc == "bow" and not self.s.get("acc_dot"):
                self.s["acc_dot"] = None
            super()._outfit()
        elif acc in ("bell", "ring"):
            self.ring("#E23B3B" if acc == "bell" else self.s["acc_col"])

    def dress(self, acc, col):
        h, b = self.head, self.hips
        side = Vector((-.34, -.26, .80))
        if acc == "bell" or acc == "collar":
            pass
        if acc == "flower":
            self.flower(h, side, col, .085, (.3, 0, -.5))
        elif acc == "bowtie":
            for sx in (-1, 1):
                ball("bt", (sx * .10, -.36, .97), (.10, .045, .075), col, b, (0, sx * .25, 0), sheen=.5, rough=.8)
            ball("bk", (0, -.38, .97), (.04, .04, .045), col, b, sheen=.5, rough=.8)
        elif acc in ("cap", "sailor"):
            e = empty("cap", (0, -.04, .84), h)
            e.rotation_euler = (.10, 0, 0)
            vs, fs = sphere_arrays(48, 32)
            if acc == "cap":
                me = mesh_from([Vector((v.x * .47, v.y * .45, max(-.02, v.z) * .30)) for v in vs], fs)
                me.materials.append(material("cap" + col, lin(col), rough=.8, sheen=.5))
                link(bpy.data.objects.new("cp", me), e)
                if self.s.get("animal") == "playful monkey":
                    ball("pk", (0, -.46, .02), (.30, .24, .028), col, e, (.12, 0, 0), rough=.8, sheen=.5)
                    ball("bn", (0, 0, .30), (.045, .045, .03), "#FFFFFF", e)
                else:
                    pom = blob("pom", [((0, 0, .35), .11)], self.skin, lambda p, n: WHITE, e)
                    fur(pom, lambda p, n: WHITE, 6000, .06, comb=(0, 0, 0))
                    tube("rb", [(math.cos(a) * .46, math.sin(a) * .44, .02) for a in np.linspace(0, 2 * math.pi, 25)], [.05] * 25, self.solid(WHITE * .92), e)
            else:
                blob("sl", [((0, 0, .20), (.36, .34, .11)), ((0, 0, .10), (.28, .27, .12))], self.solid(WHITE * .95), None, e)
                tube("rb", [(math.cos(a) * .29, math.sin(a) * .28, .07) for a in np.linspace(0, 2 * math.pi, 25)], [.05] * 25, self.solid(lin(col)), e)
        elif acc == "starclip":
            for sx in (-1, 1):
                p = Vector((sx * .30, -.33, .76))
                for i in range(5):
                    a = i * 2 * math.pi / 5 + math.pi / 2
                    ball("sc", p + Vector((math.cos(a) * .035, -.02, math.sin(a) * .035)), (.022, .018, .055), col, h, (0, math.pi / 2 - a, 0), coat=.5)
                ball("sc", p + Vector((0, -.02, 0)), (.035, .025, .035), col, h, coat=.5)
        elif acc == "badge":
            ball("lf", (.20, -.35, .72), (.05, .02, .10), col, b, (.2, .5, .3), coat=.3)
        elif acc == "shoes":
            for sx in (-1, 1):
                ball("sh", (sx * .23, -.10, .085), (.185, .26, .115), col, self.root, coat=.5, rough=.35)
                ball("so", (sx * .23, -.10, .025), (.195, .27, .035), "#FFFFFF", self.root)
        elif acc == "eggshell":
            vs, fs = sphere_arrays(60, 40)
            keep = [i for i, v in enumerate(vs) if v.z > .30 + .13 * abs(((math.atan2(v.y, v.x) * 9 / math.pi) % 2) - 1)]
            ix = {i: j for j, i in enumerate(keep)}
            me = mesh_from([vs[i] * .56 for i in keep], [[ix[i] for i in f] for f in fs if all(i in ix for i in f)])
            me.materials.append(material("egg", lin("#FFF9EE"), rough=.5, sss=.2))
            ob = link(bpy.data.objects.new("egg", me), h)
            ob.location = (0, 0, .54)
            md = ob.modifiers.new("t", "SOLIDIFY")
            md.thickness = .03
        elif acc == "skirt":
            vs, fs, N, K = [], [], 120, 12
            for k in range(K + 1):
                for i in range(N):
                    a = 2 * math.pi * i / N
                    r = .39 + .20 * (k / K) + .025 * math.sin(a * 14) * k / K
                    vs.append(Vector((math.cos(a) * r * 1.03, math.sin(a) * r * .95 + .02, .62 - .30 * k / K)))
            fs = [[k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i] for k in range(K) for i in range(N)]
            me = mesh_from(vs, fs)
            me.materials.append(material("skirt" + col, lin(col), rough=.85, sheen=.6))
            ob = link(bpy.data.objects.new("skirt", me), b)
            self.belly = self.belly + [((0, .02, .40), (.56, .53, .28))]      # (the arms stay outside)
            ob.modifiers.new("t", "SOLIDIFY").thickness = .02
        elif acc == "crown":
            cols = ["#FF8FB8", "#FFD43B", "#FFFFFF", "#C79BFF"]
            for i in range(9):
                a = math.pi * (1.06 + .88 * i / 8)
                self.flower(h, (math.cos(a) * .50, math.sin(a) * .42 + .02, .80 + .03 * math.sin(i)), cols[i % 4], .062, (.35, 0, a + math.pi / 2))
        elif acc == "shawl":
            c, dot = lin(col), WHITE
            vs, fs, N, K = [], [], 100, 16
            for k in range(K + 1):
                for i in range(N):
                    a = 2 * math.pi * i / N
                    drop = .20 + .12 * abs(math.sin(a))
                    r = .27 + .24 * (k / K) ** .7
                    vs.append(Vector((math.sin(a) * r * 1.05, -math.cos(a) * r * (1.0 if math.cos(a) > 0 else 1.25), 1.06 - drop * (k / K) ** 1.6)))
            fs = [[k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i] for k in range(K) for i in range(N)]
            me = mesh_from(vs, fs)
            paint(me, lambda p, n: mix(c, dot, smooth(.20, .12, math.hypot(((math.atan2(p.x, -p.y) * 3.5) % 1) - .5, ((p.z * 9) % 1) - .5))))
            me.materials.append(material("shawl", attr=True, rough=.9, sheen=.8))
            ob = link(bpy.data.objects.new("shawl", me), b)
            ob.modifiers.new("t", "SOLIDIFY").thickness = .025
            ball("pin", (0, -.44, .90), (.04, .025, .04), "#FFC93C", b, coat=.6, rough=.2)


ALL = ["gapu"] + list(CAST)
