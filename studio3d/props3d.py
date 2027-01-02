"""The things the friends hold and play with, in 3D: python studio3d/props3d.py OUT_DIR [apple,ball,...]

Every prop is one see-through picture with the same middle and size as the flat drawing it replaces (draw.prop,
draw.set_piece and the acts), so nothing in the stories has to change. 1 unit here = 100 pixels there."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library  # noqa: E402
import places as P  # noqa: E402
from places import ball, box, lathe, mat, put, rod  # noqa: E402
from toon3d import blob, empty, fur, lin, link, material, mesh_from, mix, paint, smooth, sphere_arrays  # noqa: E402

PXU = 200                # pixels per unit: twice the size on the screen
ONE = np.ones(3)
LEAF, STALK = "#4CB85A", "#7A5230"


def shiny(col):
    return mat(col, rough=.22, coat=.6, sss=.12)


def painted(name, balls, colfun, voxel=.02, rough=.3, coat=.4, loc=(0, 0, 0), parent=None, iters=6):
    ob = blob(name, balls, material("p" + name, attr=True, rough=rough, coat=coat, sss=.1), colfun, parent, voxel=voxel, iters=iters)
    ob.location = loc
    return ob


def curve(profile, n=48):
    """A smooth line through a few (radius, height) points."""
    p = np.array(profile, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(profile) - 1.001, n):
        i, u = int(t), t % 1
        a, b, c, d = p[i:i + 4]
        q = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
        out.append((max(0., q[0]), q[1]))
    return out


def leaf(x, z, r=.2, turn=0., col=LEAF):
    ball((x, -.02, z), (r, .05, r * .45), mat(col, rough=.4, coat=.2), None, (0, turn, 0))


def stalk(x0, z0, x1, z1, r=.035):
    rod([(x0, 0, z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2 + .02), (x1, 0, z1)], r, STALK)


def apple(col="#EE3B3F"):
    c = lin(col)
    lathe(curve([(0, -.27), (.10, -.33), (.22, -.32), (.33, -.19), (.385, .02), (.36, .19), (.26, .31), (.14, .32), (.05, .26), (0, .23)]), shiny(col))
    stalk(0, .24, .06, .56)
    leaf(.24, .50, .19, -.3)


def orange():
    painted("orange", [((0, 0, 0), .40)], lambda p, n: lin("#FF9A24") * (1 - .10 * max(0, math.sin(p.x * 70) * math.sin(p.z * 70) * math.sin(p.y * 70))), rough=.4)
    leaf(.12, .42, .19, -.2)
    ball((0, -.02, .40), .04, STALK)


def mango():
    painted("mango", [((.02, 0, -.05), (.37, .34, .42)), ((-.10, 0, .16), (.27, .26, .26)), ((.14, 0, -.16), (.30, .28, .28))],
            lambda p, n: mix(lin("#FFB627"), lin("#F4603A"), smooth(-.05, .45, p.x * -.5 + p.z)))
    stalk(-.06, .36, -.02, .56)
    leaf(.16, .54, .2, -.15)


def strawberry():
    ob = painted("straw", [((0, 0, .08), (.35, .33, .27)), ((0, 0, -.12), (.26, .25, .28)), ((0, 0, -.32), (.12, .12, .14))], lambda p, n: lin("#EF3346"), voxel=.018)
    for i in range(46):
        a, z = i * 2.4, .28 - i * .0145
        d = Vector((math.cos(a), math.sin(a), 0))
        hit, loc, n, _ = ob.ray_cast(Vector((d.x * 2, d.y * 2, z)), -d)
        if hit:
            ball(loc, (.020, .012, .030), "#FFE79A", None, (0, 0, a + 1.57))
    for i in range(7):
        a = i * .9
        ball((math.cos(a) * .15, math.sin(a) * .15, .33), (.15, .055, .025), LEAF, None, (0, .35, a))
    stalk(0, .33, .03, .47)


def grapes():
    for i, (x, y, z) in enumerate(((-.28, 0, .24), (0, .05, .28), (.28, 0, .24), (-.15, -.10, .10), (.15, -.10, .10), (-.15, 0, -.03), (.15, 0, -.03), (0, -.13, -.05), (0, -.02, -.24), (0, -.2, .22))):
        ball((x, y, z), .175, shiny(["#8E5BD0", "#9D6CE0", "#7F4CC4"][i % 3]))
    stalk(0, .3, .04, .56)
    leaf(.2, .46, .18, -.2)


def banana():
    pts = [(-.40, 0, .27), (-.30, 0, .02), (-.05, 0, -.20), (.25, 0, -.18), (.50, 0, .06)]
    from toon3d import tube
    tube("ban", pts, [.05, .13, .155, .14, .05], shiny("#FFD52E"))
    ball((-.41, 0, .32), (.045, .045, .08), "#8A6A2C", None, (0, -.2, 0))
    ball((.51, 0, .08), .04, "#6B4A22")


def carrot():
    lathe([(0, -.58), (.05, -.50), (.12, -.20), (.20, .12), (.24, .28), (.20, .36), (0, .38)], mat("#FF8A2A", rough=.4, coat=.2))
    for z, a in ((.18, .3), (-.02, 1.2), (-.22, .2)):
        rod([(-.16 + .02 * a, -.13 - .03 * z, z), (0, -.20 - .08 * z, z - .01), (.10, -.17 - .05 * z, z)], .008, "#D96A14")
    for dx, h in ((-.16, .30), (0, .38), (.16, .30)):
        for k in range(5):
            ball((dx * (.5 + .14 * k), .03 * (k % 2), .38 + h * k / 4.5), (.075, .05, .075), "#4CB85A")


def broccoli():
    lathe([(0, -.5), (.12, -.5), (.10, -.25), (.13, 0), (.2, .1)], mat("#A6DC82", rough=.5))
    r = np.random.default_rng(2)
    c = [((-.24, 0, .22), .2), ((0, .05, .38), .24), ((.24, 0, .22), .2), ((0, -.10, .18), .2)]
    bs = [((np.array(p) + (lambda d: d / np.linalg.norm(d))(r.normal(size=3)) * q * .92).tolist(), .055) for p, q in c for _ in range(60)] + [(p, q * .95) for p, q in c]
    painted("broc", bs, lambda p, n: mix(lin("#2C8A3E"), lin("#5BC45C"), smooth(.05, .5, p.z)), voxel=.018, iters=2, rough=.8, coat=0)


def candy():
    painted("candy", [((0, 0, 0), .34)], lambda p, n: mix(lin("#FF4F8B"), ONE, smooth(-.2, .2, math.sin(math.atan2(p.z, p.x) * 5 + math.hypot(p.x, p.z) * 9))), rough=.12, coat=.9)
    for s in (-1, 1):
        for a in (-.5, -.17, .17, .5):
            ball((s * .46, 0, a * .42), (.16, .03, .06), shiny("#FF8FB6"), None, (0, -s * a * 1.1, 0))


def ball_():
    cs = [lin(c) for c in ("#FFD52E", "#FF5D5D", "#FFFFFF", "#3FA0FF", "#FFFFFF", "#5CC96B")]
    v, f = sphere_arrays(120, 80)
    me = mesh_from([q * .46 for q in v], f)
    paint(me, lambda p, n: cs[int((math.atan2(p.x, -p.y + .001) + math.pi) / (2 * math.pi) * 6) % 6] if abs(p.z) < .43 else ONE)
    e = empty("b", (0, 0, 0))
    e.rotation_euler = (.5, .35, .4)
    put(me, material("beach", attr=True, rough=.15, coat=.8), parent=e)


def book():
    box((.0, .02, -.40), (1.06, .16, .80), "#FFF6E2", .02)
    for y in (-.10, .13):
        box((0, y, -.42), (1.12, .05, .84), shiny("#FF8F3C"), .03)
    ball((-.55, .02, 0), (.05, .14, .42), shiny("#E5752A"))
    from places import star_art
    star_art(.03, -.15, .02, .23, "#FFE15A")


def block(col="#FF6262", size=.8, art=True):
    box((0, 0, -size / 2), (size, size, size), shiny(col), .09)
    e = size * .36
    for sx, sz, w, h in ((0, 1, e * 2, .05), (0, -1, e * 2, .05), (1, 0, .05, e * 2), (-1, 0, .05, e * 2)):
        box((sx * e, -size / 2, sz * e - h / 2), (w, .04, h), "#FFF3D6", .018)


def cookie():
    c = lin("#E3A95C")
    v, f = sphere_arrays(80, 50)
    me = mesh_from([Vector((q.x * .42 * (1 + .02 * math.sin(math.atan2(q.z, q.x) * 9)), max(-.75, min(.75, q.y)) * .14, q.z * .42)) for q in v], f)
    paint(me, lambda p, n: mix(c, lin("#C4833A"), smooth(.30, .42, math.hypot(p.x, p.z))))
    put(me, material("dough", attr=True, rough=.85))
    for x, z, r in ((-.14, .10, .065), (.12, .17, .07), (.04, -.12, .07), (-.2, -.14, .06), (.22, -.06, .06), (-.04, .27, .05), (.10, -.28, .055), (-.28, .02, .045)):
        ball((x, -.10, z), (r, r * .7, r * .9), mat("#5A3018", rough=.35, coat=.3))


def melon():
    v, f = sphere_arrays(140, 90)
    me = mesh_from([q * .5 for q in v], f)

    def col(p, n):
        a = math.atan2(p.x, -p.y) * 9 + 1.1 * math.sin(p.z * 26)
        return mix(lin("#79CF62"), lin("#1F7A3A"), smooth(.1, .5, math.sin(a)))
    paint(me, col)
    e = empty("m")
    e.rotation_euler = (.25, .25, 0)
    put(me, material("rind", attr=True, rough=.25, coat=.5), parent=e)
    stalk(.12, .46, .20, .60)


def melon_slice():
    v, f, N = [], [], 48
    for y in (-.13, .13):
        v += [Vector((-.22, y, 0))] + [Vector((-.22 + math.cos(a) * r, y, math.sin(a) * r)) for r in (.2, .37, .38, .44, .455, .56) for a in np.linspace(-math.pi / 2, math.pi / 2, N)]
    K = 1 + 6 * N
    for s in (0, 1):
        o = s * K
        f += [[o, o + 1 + i, o + 2 + i][::(1 if s == 0 else -1)] for i in range(N - 1)]
        f += [[o + 1 + k * N + i, o + 1 + (k + 1) * N + i, o + 2 + (k + 1) * N + i, o + 2 + k * N + i][::(1 if s == 0 else -1)] for k in range(5) for i in range(N - 1)]
    o = 1 + 5 * N
    f += [[o + i, K + o + i, K + o + i + 1, o + i + 1] for i in range(N - 1)]
    for i in (0, N - 1):
        f += [[1 + k * N + i, 1 + (k + 1) * N + i, K + 1 + (k + 1) * N + i, K + 1 + k * N + i] for k in range(5)] + [[0, 1 + i, K + 1 + i, K]]
    me = mesh_from(v, f)
    for q in me.polygons:
        q.use_smooth = False

    def col(p, n):
        d = math.hypot(p.x + .22, p.z)
        return lin("#FF4F62") if d < .375 else lin("#F0F9D8") if d < .45 else lin("#3FA24F")
    paint(me, col)
    put(me, material("slice", attr=True, rough=.3, coat=.4), rot=(0, 0, .18))
    for x, z in ((-.12, .22), (-.10, -.02), (-.13, -.24), (.03, .10), (.02, -.14)):
        ball((x, -.15, z), (.028, .02, .045), mat("#3A1C16", rough=.2, coat=.6))


def flower():
    rod([(0, 0, -.6), (.04, 0, -.3), (0, 0, .15)], .04, "#4FAE4C")
    leaf(.15, -.32, .17, -.5)
    leaf(-.13, -.42, .15, .5)
    for i in range(8):
        a = i * math.pi / 4
        ball((math.cos(a) * .25, 0, .24 + math.sin(a) * .25), (.17, .05, .11), mat("#FF77A8", rough=.5, sss=.4), None, (0, -a, 0))
    ball((0, -.06, .24), (.15, .09, .15), "#FFC72E")


def teddy():
    f, b = lin("#D79A5E"), lin("#FFF0D6")

    def col(p, n):
        return mix(f, b, max(smooth(.15, .11, math.hypot(p.x, (p.z - .17) * 1.2)), smooth(.21, .16, math.hypot(p.x, p.z + .16))) * smooth(0, -.12, p.y))
    ob = painted("teddy", [((0, 0, -.14), (.31, .27, .34)), ((0, -.02, .28), (.32, .29, .30)), ((-.24, 0, .52), (.12, .07, .12)), ((.24, 0, .52), (.12, .07, .12)),
                           ((0, -.26, .18), (.13, .10, .10)), ((-.33, -.04, -.06), (.11, .11, .2), (0, .5, 0)), ((.33, -.04, -.06), (.11, .11, .2), (0, -.5, 0)),
                           ((-.20, -.18, -.44), (.14, .19, .13)), ((.20, -.18, -.44), (.14, .19, .13))], col, voxel=.022, rough=.9, coat=0)
    fur(ob, col, 26000, .035, comb=(0, 0, -.5), radius=.003)
    for x in (-.115, .115):
        ball((x, -.30, .35), .038, mat("#1C120C", rough=.1, coat=1.))
    ball((0, -.36, .22), (.05, .03, .035), mat("#3A2418", rough=.2, coat=.6))
    for s in (-1, 1):
        ball((s * .10, -.24, .02), (.10, .05, .07), shiny("#F2444F"), None, (0, s * .3, 0))
    ball((0, -.27, .02), .045, shiny("#F2444F"))


def paper():
    from mathutils import noise
    v, f = sphere_arrays(26, 18)
    me = mesh_from([q * (.36 + .13 * noise.noise(q * 2.7) + .05 * noise.noise(q * 7)) for q in v], f)
    for q in me.polygons:
        q.use_smooth = False
    put(me, mat("#F7F6F0", rough=.9))


def toothbrush():
    e = empty("tb")
    e.rotation_euler = (0, .3, 0)
    b = box((.65, 0, -.06), (1.5, .16, .20), shiny("#3D9BFF"), .08, parent=e)
    box((.35, -.01, -.03), (.45, .17, .14), shiny("#FFFFFF"), .06, parent=e)
    for i in range(7):
        for y in (-.05, .05):
            ball((1.0 + i * .062, y, .25), (.035, .035, .16), "#FFFFFF" if i % 3 else "#8FD6FF", e)


# ---- scenery pieces: (0, 0) is on the ground
def stump():
    from mathutils import noise
    M, prof = 90, [(.98, 0), (.86, .10), (.80, .35), (.79, .9), (.84, 1.12), (.80, 1.20), (.70, 1.215), (.45, 1.2), (.0, 1.2)]
    prof = [(np.interp(t, np.linspace(0, 1, 9), [q[0] for q in prof]), np.interp(t, np.linspace(0, 1, 9), [q[1] for q in prof])) for t in np.linspace(0, 1, 65)]
    v = [Vector((math.cos(a) * r * (1 + (.05 * math.sin(a * 13) if z < 1.1 else 0)), math.sin(a) * r * .8 * (1 + (.05 * math.sin(a * 13) if z < 1.1 else 0)), z)) for r, z in prof for a in np.linspace(0, 2 * math.pi, M, False)]
    me = mesh_from(v, [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(64) for j in range(M)])

    def col(p, n):
        if p.z > 1.17:
            r = math.hypot(p.x, p.y / .8)
            return mix(lin("#F0CC97"), lin("#C98F55"), smooth(.3, .9, math.sin(r * 46 + noise.noise(p * 3)))) if r < .78 else lin("#8A5A36")
        return mix(lin("#74482A"), lin("#B07C4E"), .5 + .5 * math.sin(math.atan2(p.y, p.x) * 13 + noise.noise(p * 4) * 2))
    paint(me, col)
    put(me, material("stump", attr=True, rough=.85))


def crate(front, side, name):      # open box: back and front are two pictures, so things can go in between
    def back():
        box((0, .42, .0), (2.0, .08, 1.66), mat(side), .04)
        box((0, .1, 1.55), (1.96, .7, .02), mat("#4A3424" if name == "box" else "#1F4633", rough=1), .01)

    def fr():
        box((0, -.36, .0), (2.12, .12, 1.62), shiny(front), .05)
        box((0, -.38, 1.5), (2.24, .16, .16), side, .06)
        from places import star_art
        if name == "box":
            star_art(0, -.46, .8, .40, "#FFE15A")
        else:
            ball((0, -.44, .78), (.36, .05, .20), "#D8F5C8", None, (0, -.8, 0))
            rod([(-.26, -.50, .52), (.24, -.50, 1.02)], .022, "#4CB87A")
    return back, fr


def flowerpot():
    pot()
    e = empty("e", (0, 0, 1.6))
    for i, x in enumerate((0,)):
        rod([(0, 0, 1.0), (.03, 0, 1.6), (0, 0, 2.1)], .05, "#4FAE4C")
    leaf(.2, 1.45, .2, -.5)
    leaf(-.2, 1.60, .2, .5)
    for i in range(9):
        a = i * 2 * math.pi / 9
        ball((math.cos(a) * .28, -.05, 2.2 + math.sin(a) * .28), (.18, .05, .11), mat("#FF77A8", rough=.5, sss=.4), None, (0, -a, 0))
    ball((0, -.12, 2.2), (.17, .09, .17), "#FFC72E")


def pot():
    lathe([(0, 0), (.42, 0), (.55, .84), (.64, .86), (.64, 1.06), (.56, 1.08), (.52, .98)], mat("#E57A50", rough=.55, coat=.15))
    lathe([(.53, .98), (0, 1.02)], mat("#6B4128", rough=1))


def toys():
    box((.75, 0, 0), (1.9, 1.1, 1.42), shiny("#FF9F43"), .08)
    box((.75, 0, 1.36), (2.05, 1.2, .24), shiny("#FFC93C"), .09)
    from places import star_art
    star_art(.75, -.60, .68, .34, "#FFFFFF")
    for x, z, s, c, r in ((-.9, 0, .7, "#4FA3FF", .2), (.6, 1.62, .6, "#7BD389", -.25)):
        b = box((x, -.1, z), (s, s, s), shiny(c), .08, (0, 0, r))


def cookie_jar():
    for x, z, y in ((-.28, .5, -.1), (.24, .6, 0), (0, 1.05, -.1), (-.3, .95, .1), (.32, 1.2, 0), (0, .3, 0), (-.2, 1.4, 0)):
        ball((x, y, z), (.26, .12, .26), mat("#DB9C4C", rough=.85), None, (.2, x, 0))
        for d in (-.09, .08):
            ball((x + d, y - .12, z + d * .8), .035, "#5A3018")
    g = mat("#CFEAFB", rough=.03, coat=1.)
    p = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Alpha"].default_value = .28
    lathe([(0, 0), (.62, 0), (.72, .12), (.72, 1.5), (.60, 1.80), (.56, 1.86)], g)
    lathe([(.60, 1.84), (.62, 1.90), (.60, 2.08), (.2, 2.16), (0, 2.16)], shiny("#FF7BA8"))
    ball((0, 0, 2.22), .11, shiny("#FFC93C"))


def broccoli_bowl():
    r = np.random.default_rng(2)
    c = [((x, y, 1.5 + z), .30) for x, y, z in ((-.55, 0, 0), (0, .1, .22), (.55, 0, 0), (-.25, -.25, .05), (.28, -.25, .05))]
    bs = [((np.array(p) + (lambda d: d / np.linalg.norm(d))(r.normal(size=3)) * q * .92).tolist(), .075) for p, q in c for _ in range(50)] + [(p, q * .95) for p, q in c]
    painted("bb", bs, lambda p, n: mix(lin("#2C8A3E"), lin("#5BC45C"), smooth(1.3, 1.9, p.z)), voxel=.03, iters=2, rough=.8, coat=0)
    lathe([(0, .5), (.35, .5), (.40, .56), (.85, 1.05), (1.0, 1.42), (.94, 1.42), (.8, 1.1), (0, .8)], shiny("#FFE08A"))


def slide():
    y, red = shiny("#FFD52E"), shiny("#F2545B")
    for x in (-.4, 2.0):
        for d in (-.35, .35):
            rod([(x, d, 0), (x + .1, d, 4.25), (x + .1, d, 5.0)], .07, red)
    for k in range(6):
        for d in ((-.35,) if k < 0 else (0,)):
            rod([(1.95 + .02 * k, -.38, .55 + k * .68), (1.95 + .02 * k, .38, .55 + k * .68)], .05, "#4FA3FF")
    box((.82, 0, 4.15), (2.6, .85, .10), shiny("#4FA3FF"), .04)
    pts = [(-.3, 4.22), (-.8, 4.05), (-1.5, 3.1), (-2.1, 1.9), (-2.7, .85), (-3.2, .42), (-3.75, .34)]
    t = np.linspace(0, 1, 7)
    P = [(np.interp(u, t, [p[0] for p in pts]), np.interp(u, t, [p[1] for p in pts])) for u in np.linspace(0, 1, 60)]
    P = np.array(P)
    for _ in range(12):
        P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
    sec = [(-.46, .26), (-.42, .28), (-.36, .02), (.36, .02), (.42, .28), (.46, .26), (.42, -.05), (-.42, -.05)]
    v = [Vector((x, a, z + b)) for x, z in P for a, b in sec]
    put(mesh_from(v, [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j] for i in range(59) for j in range(8)]), y)
    rod([(-.3, -.38, 5.0), (2.1, -.38, 5.0)], .06, red)
    rod([(-.3, .38, 5.0), (2.1, .38, 5.0)], .06, red)


def boot():
    painted("boot", [((-.06, 0, .82), (.29, .26, .40)), ((-.06, 0, .45), (.29, .26, .36)), ((-.06, 0, .64), (.28, .26, .40)), ((.16, 0, .22), (.44, .27, .21)), ((-.06, 0, .25), (.29, .26, .25))], lambda p, n: lin("#FFD02E"), rough=.12, coat=.9, iters=16)
    lathe([(.30, 0), (.35, .05), (.35, .22), (.30, .26), (.22, .20)], shiny("#FF9F43"), (-.06, 0, 1.08))
    box((.12, 0, 0), (1.0, .52, .09), "#E58A2C", .04)
    from places import star_art
    star_art(-.04, -.30, .72, .15, "#FFFFFF")


def cup():
    lathe([(0, 0), (.34, 0), (.38, .05), (.39, .90), (.36, .93), (.34, .88), (.32, .1)], shiny("#FF9F43"))
    rod([(.36, 0, .72), (.62, 0, .72), (.66, 0, .30), (.36, 0, .20)], .055, shiny("#F28A2C"))
    from places import star_art
    star_art(0, -.40, .46, .18, "#FFFFFF")


def basin():
    white = mat("#FFFFFF", rough=.12, coat=.7)
    lathe([(.42, 0), (.36, .1), (.25, .3), (.22, 1.3), (.5, 1.62), (1.05, 1.85), (1.30, 2.10), (1.26, 2.13), (1.0, 1.95), (0, 1.8)], white)
    rod([(.86, .3, 2.0), (.88, .3, 3.0), (.80, .1, 3.35), (.40, -.05, 3.35), (.12, -.1, 3.2), (.10, -.1, 2.95)], .10, mat("#C9D3E0", rough=.12, coat=1.))
    ball((.88, .3, 2.45), (.2, .08, .08), "#4FA3FF")


def bed_blanket():
    q = [((x, 0, .30 + .16 * math.sin(x * 2.2 + 1)), (.36, .4, .40)) for x in np.linspace(-.95, .95, 25)]
    painted("blk", q, lambda p, n: mix(lin("#8492F2"), lin("#FFF3B0"), smooth(.13, .09, math.hypot((p.x / .42) % 1 - .5, ((p.z + .1) / .42) % 1 - .5))), rough=.95, coat=0, voxel=.03)


def cloth():
    painted("clo", [((x, 0, .05 * math.sin(x * 9)), (.2, .16, .13)) for x in np.linspace(-.32, .32, 15)], lambda p, n: mix(lin("#FF8FB1"), ONE, smooth(.6, .8, math.sin(p.x * 22))), rough=.95, coat=0)


def wing():       # one wing of a little butterfly, standing on its right-hand side (it flaps by getting narrower)
    for z, r, w in ((.30, .34, .30), (-.20, .25, .22)):
        ball((w + .02, 0, z), (w, .02, r), mat("#FFFFFF", rough=.5, sss=.3), None, (0, .45 if z > 0 else -.35, 0))
        ball((w + .05, -.03, z), (w * .55, .02, r * .55), mat("#E9E2FF", rough=.5), None, (0, .45 if z > 0 else -.35, 0))


# ---- the little secret (agent/anim/mystery.py): egg, box or basket in six colours, and the baby inside
SECRET = {"pink": "#FF8FB8", "blue": "#5FA8FF", "yellow": "#FFD449", "green": "#6CCB6A", "purple": "#A98BF0", "orange": "#FF9F43"}
EGG = curve([(0, 0), (.42, .06), (.74, .38), (.85, .90), (.74, 1.45), (.52, 1.86), (.27, 2.07), (0, 2.12)], 60)


def _pale(col):
    return tuple(v + (1 - v) * .45 for v in (int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def _on_egg(x, z, r):
    from places import star_art
    R = float(np.interp(z, [q[1] for q in EGG], [q[0] for q in EGG]))
    star_art(x, -math.sqrt(max(0, R * R - x * x)) - .02, z, r, "#FFFFFF")


def egg(col, part):
    """part: whole, low (only the front half, so the baby can stand in it) or top; they meet in a zigzag crack."""
    n = 84
    turn = np.linspace(math.pi, 2 * math.pi, n + 1) if part == "low" else np.linspace(0, 2 * math.pi, n + 1)
    rows = np.linspace(0, 1, 40)
    v = []
    for u in rows:
        for a in turn:
            w = (a / (2 * math.pi) * 12) % 1
            crack = .96 + .22 * abs(2 * w - 1)
            z = 2.12 * u if part == "whole" else crack * u if part == "low" else crack + (2.12 - crack) * u
            r = float(np.interp(z, [q[1] for q in EGG], [q[0] for q in EGG]))
            v.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
    m = n + 1
    ob = put(mesh_from(v, [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(39) for j in range(n)]), shiny(col))
    if part != "whole":
        ob.modifiers.new("t", "SOLIDIFY").thickness = .05
    if part != "top":
        for x, z, r in ((-.42, .52, .13), (.04, .34, .13), (.46, .58, .13)):
            _on_egg(x, z, r)
    if part != "low":
        for x, z, r in ((-.30, 1.50, .13), (.26, 1.68, .13), (.34, 1.28, .12)):
            _on_egg(x, z, r)
    if part == "whole":
        _on_egg(0, 1.0, .13)


def gift(col, part):
    from places import star_art
    if part == "low":
        box((0, -.5, 0), (1.68, .3, 1.04), shiny(col), .08)
        box((0, -.655, .01), (.28, .03, 1.02), shiny("#FFFFFF"), .012)
        for x in (-.5, .5):
            star_art(x, -.67, .52, .14, "#FFFFFF")
        return
    box((0, 0, -.04), (1.92, 1.5, .38), shiny(col), .10)
    box((0, -.755, -.03), (.28, .03, .36), shiny("#FFFFFF"), .012)
    box((0, 0, .335), (.28, 1.44, .03), shiny("#FFFFFF"), .012)
    for s in (-1, 1):
        e = empty("bow", (s * .27, -.35, .50))
        e.rotation_euler = (0, -s * .25, 0)
        lathe([(.10, -.09), (.20, -.07), (.24, 0), (.20, .07), (.10, .09), (.07, 0), (.10, -.09)], shiny("#FFFFFF"), rot=(math.pi / 2, 0, 0), parent=e).scale = (1.25, .8, 1)
    ball((0, -.42, .46), .10, shiny("#FFFFFF"))


def basket(col, part):
    from places import star_art
    if part == "low":
        n, m = 40, 121
        v = []
        for i in range(n + 1):
            z = 1.05 * i / n
            r0 = .54 + .34 * (i / n) ** .6
            for a in np.linspace(math.pi, 2 * math.pi, m):
                row = int(i / n * 7.99)
                r = r0 + .035 * math.sin(a * 26 + math.pi * (row % 2)) * math.sin(math.pi * ((i / n * 8) % 1)) + .02 * math.sin(math.pi * ((i / n * 8) % 1))
                v.append(Vector((math.cos(a) * r, math.sin(a) * r * .8, z)))
        me = mesh_from(v, [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n) for j in range(m - 1)])
        paint(me, lambda p, q: mix(lin("#A66B30"), lin("#E8B878"), smooth(-.02, .045, math.hypot(p.x, p.y / .8) - (.54 + .34 * (p.z / 1.05) ** .6))))
        put(me, material("wicker", attr=True, rough=.7))
        rod([(math.cos(a) * .90, math.sin(a) * .74, 1.05) for a in np.linspace(math.pi, 2 * math.pi, 40)], .11, shiny(col))
        return
    m, n = 160, 40
    v = []
    for i in range(n + 1):
        u = i / n * math.pi / 2
        for a in np.linspace(0, 2 * math.pi, m, False):
            f = (i / n) ** 3
            r = math.sin(u) * (.88 + .05 * f * math.sin(a * 9))
            v.append(Vector((math.cos(a) * r, math.sin(a) * r * .85, .68 * math.cos(u) - f * (.06 + .06 * math.sin(a * 9 + 1)))))
    me = mesh_from(v, [[i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)])
    light = "#%02X%02X%02X" % tuple(round(255 * q) for q in _pale(col))
    put(me, mat(light, rough=.9, sss=.1)).modifiers.new("t", "SOLIDIFY").thickness = .03
    for x, z in ((-.40, .26), (.04, .40), (.44, .24)):
        star_art(x, -.85 * math.sqrt(max(0, .88 ** 2 * (1 - (z / .68) ** 2) - x * x)) - .05, z, .11, "#FFFFFF")


BABY = {"duck": ("#FFD94A", "#FFF0A8"), "owl": ("#B79CF2", "#EFE6FF"), "bunny": ("#FFF6F2", "#FFFFFF"),
        "kitten": ("#FFB066", "#FFF1DE"), "puppy": ("#D9A877", "#FFF4E4")}


def baby(kind, blink=False):
    body, belly = (lin(v) for v in BABY[kind])
    muzzle = kind in ("bunny", "kitten", "puppy")

    def col(p, n):
        front = smooth(0, -.15, p.y)
        k = smooth(.36, .26, math.hypot(p.x, p.z - .36)) if p.z < .72 else smooth(.31, .22, math.hypot(p.x, (p.z - .93) * 1.3)) if muzzle else 0
        cheek = smooth(.14, .05, math.hypot(abs(p.x) - .42, p.z - .99)) * .6 * front
        return mix(mix(body, belly, k * front), lin("#FF7E96"), cheek)
    q = [((0, 0, .44), (.50, .44, .46)), ((0, -.02, 1.14), (.63, .54, .54))]
    for s in (-1, 1):
        if kind == "bunny":
            q.append(((s * .28, .05, 1.92), (.15, .09, .46), (0, s * .18, 0)))
        if kind in ("kitten", "owl"):
            q += [((s * .40, .02, 1.56), (.15, .10, .14)), ((s * .44, .02, 1.68), (.08, .06, .10))]
    painted_ = painted("baby", q, col, voxel=.02, rough=.85, coat=0, iters=8)
    fur(painted_, col, 30000, .035, comb=(0, 0, -.4), radius=.004,
        skip=lambda p, n: p.y < -.2 and (math.hypot(abs(p.x) - .24, p.z - 1.18) < .19 or math.hypot(p.x, p.z - .98) < .16))
    for s in (-1, 1):
        if kind == "bunny":
            ball((s * .285, -.045, 1.92), (.075, .02, .33), mat("#FFB3C6", rough=.8), None, (0, s * .18, 0))
        if kind == "puppy":
            ob = painted("ear%d" % s, [((0, 0, 0), (.17, .08, .37))], lambda p, n: lin("#A8744A"), rough=.85, coat=0, loc=(s * .58, -.02, 1.14))
            ob.rotation_euler = (0, -s * .22, 0)
            fur(ob, lambda p, n: lin("#A8744A"), 7000, .035, comb=(0, 0, -.5), radius=.004)
        r = .16 if kind != "owl" else .20
        if blink:
            rod([(s * .24 + r * .8 * math.cos(a), -.56 + .03 * abs(math.cos(a)), 1.19 - r * .55 * math.sin(a)) for a in np.linspace(.15, math.pi - .15, 14)], .022, "#2A1A18")
        else:
            ball((s * .24, -.44, 1.18), (r, .10, r), mat("#FFFFFF", rough=.1, coat=1.))
            ball((s * .23, -.485, 1.18), (r * .74, .09, r * .76), mat("#1A1220", rough=.06, coat=1.))
            ball((s * .23 - r * .25, -.58, 1.18 + r * .32), (r * .24, .02, r * .24), mat("#FFFFFF", emit=1.))
    if kind in ("duck", "owl"):
        w = .22 if kind == "duck" else .11
        ball((0, -.58, 1.0), (w, .15, .055), shiny("#FF9A2E"))
        ball((0, -.55, .93), (w * .8, .11, .045), shiny("#F2851C"))
        if kind == "duck":
            for k in (-1, 0, 1):
                rod([(k * .04, 0, 1.64), (k * .09, 0, 1.76), (k * .15 + .06, 0, 1.86)], .025, "#F2BE36")
    else:
        ball((0, -.56, 1.02), (.075, .05, .055), mat("#E8708F" if kind != "puppy" else "#4A2E22", rough=.15, coat=.8))
        for s in (-1, 1):
            rod([(s * .075 - .075 * math.cos(a), -.565, .95 - .055 * math.sin(a)) for a in np.linspace(0, math.pi * .85, 12)][:: s or 1], .014, "#4A2A2A")


def baby_arm(kind):
    c = lin(BABY[kind][0])
    ob = painted("arm", [((.16, 0, 0), (.25, .10, .13))], lambda p, n: c, rough=.85, coat=0)
    fur(ob, lambda p, n: c, 5000, .03, comb=(.4, 0, -.2), radius=.004)


# ---- everyday things: bed, school bag, sports (the bed and the screen stand round a friend: one picture behind, one in front)
QUILT = ["#FFD86B", "#FF9DB5", "#8EDCC4", "#C9B0F5", "#FFB27A"]


def bed_back():
    wood, dark = mat("#A07BE6", rough=.4, coat=.3), mat("#8560D0", rough=.4, coat=.3)
    n = 40
    top = [(-3.15 + 6.3 * i / n, 3.9 + 1.15 * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    for y0, y1, grow, m in ((.75, 1.05, 0., wood), (.68, .80, -.32, dark)):
        v = [Vector((x * (1 + grow / 3.15), y, z)) for y in (y0, y1) for x, z in [(q[0], .1) for q in top] + [(q[0], q[1] + grow) for q in top]]
        k = n + 1
        f = [[i, i + 1, k + i + 1, k + i] for i in range(n)] + [[2 * k + i + 1, 2 * k + i, 3 * k + i, 3 * k + i + 1] for i in range(n)] + [[k + i, k + i + 1, 3 * k + i + 1, 3 * k + i] for i in range(n)]
        me = mesh_from(v, f + [[0, k, 3 * k, 2 * k], [n, 2 * k + n, 3 * k + n, k + n]])
        for q in me.polygons:
            q.use_smooth = False
        put(me, m)
    for sx in (-1, 1):
        lathe([(.0, 0), (.24, 0), (.24, 4.0), (.17, 4.08), (.17, 4.18), (0, 4.2)], wood, (sx * 3.15, .85, 0))
        ball((sx * 3.15, .85, 4.38), .30, shiny("#FFC93C"))
    from places import star_art
    for x, z, r in ((0, 4.42, .26), (-1.15, 4.18, .17), (1.15, 4.18, .17)):
        star_art(x, .62, z, r, "#FFE27A")
    blob("pillow", [((x, .25, z), (.95, .42, .85)) for x in (-1.45, -.5, .5, 1.45) for z in (2.25, 3.0)] + [((sx * 2.05, .25, z), (.40, .30, .40)) for sx in (-1, 1) for z in (1.85, 3.45)],
         mat("#F4F8FF", rough=.95, sheen=.5), None, None, voxel=.07, iters=8)
    box((0, .55, .3), (6.0, 1.0, 1.2), wood, .1)


def bed_front():
    def quilt(p, n):
        u, w = p.x / .92, (p.z + .55 * p.y) / .92
        i, j = math.floor(u + .5), math.floor(w)
        e = min((u + .5) % 1, 1 - (u + .5) % 1, w % 1, 1 - w % 1) * .92
        c = lin(QUILT[(i * 2 + j) % 5])
        d = math.hypot((u + .5) % 1 - .5, w % 1 - .5) * .92
        c = mix(c, ONE, .85 * smooth(.17, .13, d) if (i + j) % 2 else 0)
        return mix(lin("#FFF6E4"), c, smooth(.02, .05, e))
    r = np.random.default_rng(5)
    q = [((x, .75 + .25 * math.cos(x), z), (.78, .95, .72 + .05 * r.random())) for x in np.linspace(-2.55, 2.55, 8) for z in (.62, 1.15, 1.62)]
    painted("quilt", q, quilt, rough=.95, coat=0, voxel=.045, iters=10)
    # the white sheet turned over at the top
    blob("sheet", [((x, .72 + .25 * math.cos(x), 2.18 + .03 * math.sin(x * 5)), (.52, .92, .24)) for x in np.linspace(-2.75, 2.75, 13)], mat("#FFFFFF", rough=.95, sheen=.4), None, None, voxel=.045, iters=8)
    for sx in (-1, 1):
        ball((sx * 2.75, .35, .10), (.24, .24, .16), shiny("#8560D0"))


def bag():
    import outfits
    e = empty("bag", (0, .2, -.02))
    e.rotation_euler, e.scale = (.06, 0, math.pi + .22), (1.45,) * 3
    outfits.bag_shape("#E8432F", "#FFC92E", e)
    from places import star_art
    star_art(-.08, -.42, -.22, .13, "#FFFFFF")
    for sx in (-1, 1):
        rod([(sx * .34, .16, .40), (sx * .74, .10, .20), (sx * .70, .08, -.30), (sx * .36, .12, -.46)], .05, shiny("#C9331F"))


def pajama_top():
    """The top of Gapu's nightsuit: blue with white polka dots."""
    import outfits
    c, d, t = outfits.PYJAMAS["gapu"]
    f = outfits.dots(c, d, .42, step=.22, size=.062)
    flat = lambda p, n: f(Vector((math.sin(p.x / .42) * .42, -math.cos(p.x / .42) * .42 * (1 if n.y < .3 else -1), p.z)), n)
    painted("top", [((0, 0, z), (.40 + .03 * k, .17, .22)) for k, z in enumerate((.26, .08, -.10, -.28))] +
            [((sx * (.36 + .16 * i), 0, .28 - .17 * i), (.17, .13, .15)) for sx in (-1, 1) for i in range(4)], flat, voxel=.012, rough=.9, coat=0, iters=10)
    w = mat(t, rough=.9, sheen=.4)
    for sx in (-1, 1):
        ball((sx * .13, -.13, .43), (.16, .06, .085), w, None, (0, sx * .45, 0))
        ball((sx * .90, 0, -.29), (.13, .15, .07), w, None, (0, -sx * .8, 0))
    for z in (.20, 0, -.20):
        ball((0, -.185, z), (.045, .025, .045), shiny("#FFD23F"))


def football():
    g = (1 + 5 ** .5) / 2
    spots = [Vector(q).normalized() for a in (-1, 1) for b in (-g, g) for q in ((0, a, b), (a, b, 0), (b, 0, a))]
    v, f = sphere_arrays(160, 110)
    me = mesh_from([q * .46 for q in v], f)

    def col(p, n):
        d = sorted((p.normalized().angle(s) for s in spots))
        seam = min(1., abs(d[1] - d[0]) / .035) if d[0] > .36 else 1.
        return mix(lin("#25304A"), mix(lin("#B9C3D3"), ONE, seam), smooth(.31, .34, d[0]))
    paint(me, col)
    e = empty("fb")
    e.rotation_euler = (.35, .25, .2)
    put(me, material("football", attr=True, rough=.3, coat=.4), parent=e)


def toy_bus():
    """A little yellow toy bus that rolls to the right; its middle is (0, 0)."""
    yellow, dark, glass = shiny("#FFC72E"), mat("#39405A", rough=.5), mat("#BFE9FF", rough=.08, coat=1.)
    box((0, 0, -.34), (1.36, .62, .74), yellow, .16)
    box((0, 0, -.24), (1.40, .65, .09), shiny("#F2545B"), .03)
    box((0, 0, .37), (1.12, .50, .07), shiny("#FFF3D0"), .03)
    for x in (-.45, -.12, .21):
        box((x, -.30, .02), (.25, .06, .25), glass, .05)
    box((.52, -.30, -.18), (.20, .06, .45), glass, .05)       # the door
    ball((.69, -.16, -.12), (.05, .09, .09), mat("#FFFBE0", rough=.1, coat=1.))
    for x in (-.40, .36):
        ball((x, -.29, -.36), (.20, .11, .20), dark)
        ball((x, -.38, -.36), (.09, .05, .09), shiny("#FFFFFF"))


def potty():
    """A clean little potty with a star and a soft seat, seen from the front; its middle is (0, 0)."""
    blue, white = shiny("#6EC1F5"), shiny("#FFFFFF")
    painted("back", [((x, .26, z), (.30, .10, .24)) for x in (-.12, .12) for z in (-.02, .26)], lambda p, n: lin("#6EC1F5"), rough=.22, coat=.6)
    lathe([(0, -.48), (.40, -.48), (.45, -.43), (.38, -.20), (.42, .02), (.36, .02), (.30, -.2), (0, -.3)], blue)
    rod([(.38 * math.cos(a), .38 * math.sin(a), .03) for a in np.linspace(0, 2 * math.pi, 40)], .075, white)
    for sx in (-1, 1):
        rod([(sx * .43, .05, .0), (sx * .56, 0, -.02), (sx * .43, -.12, -.10)], .045, white)
    from places import star_art
    star_art(0, -.43, -.20, .12, "#FFD93B")


def goal():
    white, net = shiny("#FFFFFF"), mat("#EAF2FF", rough=.8)
    W, H, D_ = 2.6, 3.9, 1.5
    for sx in (-1, 1):
        rod([(sx * W, 0, 0), (sx * W, 0, H)], .11, white)
        rod([(sx * W, 0, H), (sx * W, D_ * .45, H), (sx * W, D_, .08)], .06, white)
        rod([(sx * W, 0, .06), (sx * W, D_, .06)], .06, white)
        ball((sx * W, 0, H), .13, white)
    rod([(-W, 0, H), (W, 0, H)], .11, white)
    rod([(-W, D_, .06), (W, D_, .06)], .06, white)
    back = lambda k: (0, D_ * .45 + D_ * .55 * k, H - (H - .06) * k)      # the net falls from the top bar to the ground
    for i in range(1, 14):
        x = -W + 2 * W * i / 14
        rod([(x, 0, H), (x, *back(0)[1:]), (x, *back(.5)[1:]), (x, *back(1)[1:])], .016, net)
    for k in np.linspace(0, 1, 10):
        rod([(-W, *back(k)[1:]), (W, *back(k)[1:])], .016, net)
    for sx in (-1, 1):
        for k in np.linspace(.1, .9, 7):
            rod([(sx * W, 0, back(k)[2]), (sx * W, *back(k)[1:])], .014, net)


def screen():
    """A folding screen to change clothes behind."""
    from places import heart, star_art
    wood = mat("#F6C58A", rough=.45, coat=.2)
    for i, (x, turn, col) in enumerate(((-1.98, .30, "#FFB3C6"), (0, -.30, "#BFE8FF"), (1.98, .30, "#FFE59A"))):
        e = empty("panel", (x, .30, 0))
        e.rotation_euler = (0, 0, turn)
        box((0, .02, .35), (1.85, .06, 4.0), mat(col, rough=.9, sheen=.3), .02, parent=e)
        for sx in (-1, 1):
            box((sx * .97, 0, 0), (.16, .18, 4.6), wood, .05, parent=e)
            ball((sx * .97, 0, 4.66), .13, shiny("#FFC93C"), e)
        for z in (.22, 4.30):
            box((0, 0, z), (1.9, .15, .16), wood, .04, parent=e)
        before = set(bpy.data.objects)
        for j, (dx, dz) in enumerate(((-.42, 3.6), (.40, 2.9), (-.38, 2.2), (.42, 1.5), (-.40, .85))):
            if (i + j) % 2:
                star_art(dx, -.05, dz, .21, "#FFFFFF")
            else:
                heart(dx, -.03, dz, .24, "#FFFFFF")
        for o in set(bpy.data.objects) - before:
            o.parent = e


bin_back, bin_front = crate("#4CB87A", "#3BA06A", "bin")
box_back, box_front = crate("#FF9F43", "#FFC93C", "box")
# ---- the little problems that came later (agent/anim/trouble.py), so that not every story has a boot, a tower or a box
def _face(x, y, z, r, asleep=False, d=.15):
    """Two eyes and a smile on something round."""
    for s in (-1, 1):
        if asleep:
            rod([(x + s * d + r * math.cos(a), y, z - r * .7 * math.sin(a)) for a in np.linspace(.1, math.pi - .1, 12)], r * .2, "#4A2A2A")
        else:
            ball((x + s * d, y, z), (r, r * .6, r * 1.15), mat("#1A1220", rough=.06, coat=1.))
            ball((x + s * d - r * .3, y - r * .55, z + r * .4), (r * .3, r * .15, r * .3), mat("#FFFFFF", emit=1.))
    rod([(x + d * .75 * math.cos(a), y - .01, z - r * 1.3 - d * .55 * math.sin(a)) for a in np.linspace(.15, math.pi - .15, 12)], r * .2, "#4A2A2A")


def kite():
    """A kite with a tail; the middle of the kite is (0, 0)."""
    cols = ("#FF6B6B", "#FFC93C", "#4FA3FF", "#5CC96B")
    pts = [Vector(q) for q in ((0, 0, .56), (.42, 0, .10), (0, 0, -.60), (-.42, 0, .10))]
    for i, c in enumerate(cols):
        me = mesh_from([Vector((0, -.05, .10)), pts[i], pts[(i + 1) % 4]], [[0, 1, 2]])
        put(me, mat(c, rough=.6, sheen=.2)).modifiers.new("t", "SOLIDIFY").thickness = .03
    rod([(0, -.07, .56), (0, -.07, -.60)], .02, "#8A5A34")
    rod([(-.42, -.06, .10), (0, -.08, .13), (.42, -.06, .10)], .02, "#8A5A34")
    tail = [(.10 * math.sin(k * 9), 0, -.60 - .62 * k) for k in np.linspace(0, 1, 16)]
    rod(tail, .014, "#FFFFFF")
    for k, c in ((5, cols[0]), (9, cols[1]), (13, cols[2])):
        x, _, z = tail[k]
        for s in (-1, 1):
            ball((x + s * .075, -.02, z), (.085, .035, .05), mat(c, rough=.6), None, (0, s * .35, 0))


def bush():
    """A round, leafy bush, 2.3 wide; it stands on the ground."""
    P.leaves([(-.62, 0, .52, .50), (0, .05, .78, .66), (.62, 0, .52, .50), (-.30, -.15, .42, .46), (.32, -.15, .42, .46)], 5200, .085, "#2F8A3A", "#B5DD55", 4)
    for x, z, c in ((-.66, .62, "#FF8FB8"), (.10, .95, "#FFFFFF"), (.70, .50, "#FFC93C"), (-.14, .38, "#FF8FB8"), (.36, .70, "#FFFFFF")):
        for a in np.arange(5) * 2 * math.pi / 5:
            ball((x + math.cos(a) * .06, -.62, z + math.sin(a) * .06), (.05, .03, .05), mat(c, rough=.5))
        ball((x, -.65, z), .035, "#FFB02E")


def sprout():
    """A thirsty flower in a pot: its head hangs down."""
    pot()
    rod([(0, 0, 1.0), (-.03, 0, 1.45), (.08, 0, 1.78), (.32, 0, 1.80), (.46, -.02, 1.56)], .05, "#A9B45A")
    for x, z, turn in ((-.20, 1.28, -.9), (.24, 1.30, .9)):
        ball((x, -.02, z), (.24, .05, .10), mat("#B9BE62", rough=.6), None, (0, turn, 0))
    for i in range(7):
        a = -.2 + i * (math.pi + .4) / 6
        ball((.48 + math.cos(a) * .14, -.05, 1.44 - math.sin(a) * .17), (.12, .05, .075), mat("#D98FA8", rough=.6), None, (0, a, 0))
    ball((.48, -.10, 1.44), (.13, .10, .13), "#E2B84C")
    _face(.48, -.20, 1.45, .026, True, .055)


def bloom():
    """The same flower after the water."""
    pot()
    rod([(0, 0, 1.0), (.03, 0, 1.5), (0, 0, 2.0)], .055, "#4FAE4C")
    leaf(.25, 1.38, .25, -.5)
    leaf(-.25, 1.55, .25, .5)
    for i in range(10):
        a = i * 2 * math.pi / 10
        ball((math.cos(a) * .33, -.05, 2.12 + math.sin(a) * .33), (.21, .05, .12), mat("#FF77A8", rough=.5, sss=.4), None, (0, -a, 0))
    ball((0, -.12, 2.12), (.23, .12, .23), "#FFC72E")
    _face(0, -.235, 2.15, .04, False, .085)


def watering_can():
    """It pours to the left; its middle is (0, 0)."""
    m, d = shiny("#4FA3FF"), shiny("#2F86E8")
    lathe([(0, -.40), (.36, -.40), (.38, -.36), (.32, .30), (.35, .34), (.31, .35), (.28, .28), (0, .24)], m)
    rod([(-.32, 0, -.16), (-.58, 0, .02), (-.78, 0, .30)], .065, d)
    ob = lathe([(0, 0), (.07, 0), (.17, .13), (.17, .16), (0, .17)], d, (-.76, 0, .27), (0, -.62, 0))
    ob.name = "rose"
    rod([(.33, 0, .22), (.62, 0, .24), (.66, 0, -.10), (.36, 0, -.24)], .05, d)
    from places import star_art
    star_art(0, -.37, -.05, .15, "#FFFFFF")


def tub():
    """A low round tub of water; it stands on the ground."""
    lathe([(0, 0), (.98, 0), (1.06, .05), (1.20, .52), (1.26, .56), (1.22, .61), (1.12, .58), (1.08, .46)], mat("#FFC93C", rough=.3, coat=.5))
    lathe([(1.12, .47), (.6, .485), (0, .47)], mat("#7FD3F7", rough=.04, coat=1.))
    for a in np.linspace(-1.2, 1.2, 5):
        x, y = 1.14 * math.sin(a), -1.14 * math.cos(a)
        ball((x, y, .30), (.10, .05, .10), mat("#FFFFFF", rough=.4), None, (0, 0, a))


def sailboat():
    """A little toy boat; its deck is at z = 0."""
    blob("hull", [((x, 0, -.02 + .10 * abs(x) ** 2), (.24, .20, .17)) for x in np.linspace(-.40, .40, 9)], shiny("#FF6B5D"), voxel=.025)
    box((0, 0, .08), (.86, .26, .05), shiny("#FFF3D6"), .02)
    rod([(0, 0, .1), (0, 0, 1.12)], .03, "#B9753F")
    for pts, c in ((((.05, 0, .24), (.58, 0, .24), (.05, 0, 1.06)), "#FFFFFF"), (((-.05, 0, .24), (-.40, 0, .24), (-.05, 0, .92)), "#4FA3FF")):
        put(mesh_from([Vector(q) for q in pts], [[0, 1, 2]]), mat(c, rough=.7)).modifiers.new("t", "SOLIDIFY").thickness = .025
    ball((0, 0, 1.14), .05, shiny("#FFC93C"))


def _star_shape(r, z=0., n=10, inner=.55):
    return [Vector(((r if i % 2 == 0 else r * inner) * math.sin(i * 2 * math.pi / n), 0, z + (r if i % 2 == 0 else r * inner) * math.cos(i * 2 * math.pi / n))) for i in range(n)]


def _plate(pts, y, thick, m):
    ob = put(mesh_from([Vector((sum(p.x for p in pts) / len(pts), y, sum(p.z for p in pts) / len(pts)))] + [Vector((p.x, y, p.z)) for p in pts],
                       [[0, i + 1, (i + 1) % len(pts) + 1] for i in range(len(pts))]), m)
    t = ob.modifiers.new("t", "SOLIDIFY")
    t.thickness = thick
    b = ob.modifiers.new("b", "BEVEL")
    b.width, b.segments = .025, 3
    return ob


def puzzle():
    """A wooden shape puzzle, standing up; the hole in its middle, 1.0 above the ground, is a star."""
    box((0, 0, .12), (2.0, .16, 1.76), mat("#E8B47C", rough=.5, coat=.2), .08)
    box((0, -.05, .22), (1.8, .12, 1.56), mat("#FFF3D6", rough=.6), .06)
    for s in (-1, 1):
        box((s * .62, .05, 0), (.30, .62, .16), mat("#C98A4F", rough=.5), .05)
    _plate(_star_shape(.52, 1.0), -.125, .02, mat("#6B4128", rough=.9))
    ball((-.66, -.13, 1.52), (.15, .06, .15), shiny("#FF6B6B"))
    box((.66, -.13, 1.38), (.27, .10, .27), shiny("#4FA3FF"), .03)
    _plate([Vector((-.84, 0, .38)), Vector((-.48, 0, .38)), Vector((-.66, 0, .70))], -.16, .08, shiny("#5CC96B"))
    for s in (-1, 1):
        ball((.66 + s * .062, -.13, .60), (.085, .06, .085), shiny("#FF8FB8"))
    _plate([Vector((.525, 0, .575)), Vector((.795, 0, .575)), Vector((.66, 0, .40))], -.16, .08, shiny("#FF8FB8"))


def puzzle_star():
    _plate(_star_shape(.50), -.05, .12, shiny("#FFC93C"))
    _face(0, -.20, .06, .045, False, .11)


def drum():
    """A toy drum; it stands on the ground."""
    red, gold = shiny("#F2545B"), shiny("#FFC93C")
    lathe([(0, .06), (.60, .06), (.62, .10), (.62, .84), (0, .86)], red)
    for z in (.04, .80):
        lathe([(.60, 0), (.68, .02), (.68, .13), (.60, .15)], gold, (0, 0, z))
    lathe([(.62, .93), (.3, .95), (0, .95)], mat("#FFF6E4", rough=.6))
    for i in range(12):
        a = i * math.pi / 6
        b = a + math.pi / 12
        for q, z0, z1 in ((a, .18, .80), (a + math.pi / 6, .18, .80)):
            rod([(.65 * math.sin(q), -.65 * math.cos(q), z0), (.65 * math.sin(b), -.65 * math.cos(b), z1)], .018, "#FFFFFF")


def drumstick():
    rod([(0, 0, .36), (0, 0, -.30)], .035, "#D99A5E")
    ball((0, 0, -.36), .09, shiny("#4FA3FF"))


def snail(asleep=False):
    """A small snail that looks to the left; it stands on the ground."""
    skin = lin("#FFD9A0")
    painted("snail", [((x, 0, .16), (.24, .22, .15)) for x in np.linspace(-.42, .62, 9)] + [((-.56, -.02, .30 + k * (.10 if asleep else .30)), (.20, .19, .20)) for k in np.linspace(0, 1, 5)]
            + [((-.58, -.04, .44 if asleep else .68), (.27, .24, .25))], lambda p, n: mix(skin, lin("#FFB59A"), smooth(.30, .5, p.x)), rough=.4, coat=.3)

    ball((.18, 0, .64), (.50, .34, .50), shiny("#FF8FB8"))
    turns = [(k * 2.4 * 2 * math.pi, .44 * (1 - k) + .02) for k in np.linspace(0, 1, 70)]
    rod([(.18 + r * math.cos(q), -.33 * math.sqrt(max(0, 1 - (r / .5) ** 2)) - .01, .64 + r * math.sin(q)) for q, r in turns], .045, shiny("#FFF0D0"))
    z = .44 if asleep else .68
    if not asleep:
        for s in (-1, 1):
            rod([(-.58 + s * .10, 0, z + .20), (-.58 + s * .17, 0, z + .46)], .03, "#FFD9A0")
            ball((-.58 + s * .17, 0, z + .48), .06, "#FF8FB8")
    for s in (-1, 1):
        ball((-.58 + s * .17, -.23, z - .06), (.05, .02, .035), "#FF9F8A")
    _face(-.58, -.275, z + .02, .04, asleep, .095)


def snail_asleep():
    snail(True)


PROPS = {f.__name__.strip("_"): f for f in (apple, orange, mango, strawberry, grapes, banana, carrot, broccoli, candy, ball_, book, cookie, melon,
                                            melon_slice, flower, teddy, paper, toothbrush, stump, wing, flowerpot, pot, toys, cookie_jar,
                                            broccoli_bowl, slide, boot, cup, basin, cloth)}
PROPS.update({f.__name__: f for f in (bed_back, bed_front, bag, pajama_top, football, toy_bus, potty, goal, screen)})
PROPS.update(block=block, blanket=bed_blanket, bin_back=bin_back, bin_front=bin_front, box_back=box_back, box_front=box_front,
             block_blue=lambda: block("#4FA3FF", .72), block_yellow=lambda: block("#FFD93B", .72), block_pink=lambda: block("#FF7BA8", .72))
for col, hx in (("green", "#7BD389"),):
    PROPS["block_" + col] = lambda hx=hx: block(hx, .72)

for col, hx in SECRET.items():
    PROPS["egg_" + col] = lambda hx=hx: egg(hx, "whole")
    for kind, f in (("egg", egg), ("gift", gift), ("basket", basket)):
        for part in ("low", "top"):
            PROPS["%s_%s_%s" % (kind, part, col)] = lambda f=f, hx=hx, part=part: f(hx, part)
for kind in BABY:
    PROPS["baby_" + kind] = lambda kind=kind: baby(kind)
    PROPS["baby_%s_blink" % kind] = lambda kind=kind: baby(kind, True)
    PROPS["baby_%s_arm" % kind] = lambda kind=kind: baby_arm(kind)
TROUBLES = (kite, bush, sprout, bloom, watering_can, tub, sailboat, puzzle, puzzle_star, drum, drumstick, snail, snail_asleep)
PROPS.update({f.__name__: f for f in TROUBLES})
SETS = {"troubles": [f.__name__ for f in TROUBLES],
        "secrets": [n for n in PROPS if n.split("_")[0] in ("egg", "gift", "basket", "baby")]}


def shoot(name, out, spp=32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    library.light()
    PROPS[name]()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    P = np.array([o.evaluated_get(dg).matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type in ("MESH", "CURVE") for c in o.evaluated_get(dg).bound_box])
    x0, x1, z0, z1 = P[:, 0].min() - .06, P[:, 0].max() + .06, P[:, 2].min() - .06, P[:, 2].max() + .06
    w, h = math.ceil((x1 - x0) * PXU), math.ceil((z1 - z0) * PXU)
    cam = link(bpy.data.objects.new("c", bpy.data.cameras.new("c")))
    d = 14                      # looking slightly from above, straight enough to match the drawing
    cam.location, cam.rotation_euler = ((x0 + x1) / 2, -d, (z0 + z1) / 2 + d * .10), (math.pi / 2 - math.atan(.10), 0, 0)
    cam.data.type, cam.data.ortho_scale = "ORTHO", max(w, h) / PXU
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces = spp, True, 6, 12
    sc.render.film_transparent = True
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("THREADS", 4))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform, sc.view_settings.exposure = "Khronos PBR Neutral", .3
    tmp = sc.render.filepath = os.path.join(out, "_" + name + ".png")
    bpy.ops.render.render(write_still=True)
    im = Image.open(tmp).convert("RGBA")
    box_ = im.getchannel("A").point(lambda v: 255 * (v > 3)).getbbox()
    im.crop(box_).save(os.path.join(out, "prop_" + name + ".webp"), quality=90, method=4)
    os.remove(tmp)
    return [round(float(x0 + box_[0] / PXU) * 100, 1), round(float(-z1 + box_[1] / PXU) * 100, 1)]


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    names = SETS.get(sys.argv[2]) or sys.argv[2].split(",") if len(sys.argv) > 2 else list(PROPS)
    for n in names:
        at = shoot(n, out)
        path = os.path.join(out, "props.json")
        meta = json.load(open(path)) if os.path.exists(path) else {"px": PXU / 100, "parts": {}}
        meta["parts"][n] = at
        json.dump(meta, open(path, "w"))
        print("DONE", n, flush=True)
