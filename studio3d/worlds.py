"""More places for the stories, so that not every video looks the same (Sandeep, 2026-12-27: "the background remains the same in most
of the videos"): python studio3d/worlds.py OUT_DIR beach,farm day,night [--px 2560] [--spp 48]

Outdoors: beach, farm, forest, pond, camp, market, snow. Indoors: lounge (living room), library, treehouse, artroom.
They are built from the same blocks and for the same camera as places.py, and importing this file adds them to its lists.
The friends play between x = -2 and 2 and up to y = 2, so that part stays free. The ground there is at the height P.gz."""
import math
import os
import random
import sys

import bpy  # noqa: F401  (before mathutils, which comes with it)
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import places as P  # noqa: E402
import realworld as R  # noqa: E402
from places import WALL, ball, box, frame, hanging_lamp, heart, lamp, lathe, mat, plant, put, rod, rug, sheet, shell, star_art, window, wood_floor  # noqa: E402
from toon3d import blob, empty, lin, material, mesh_from, mix, paint, smooth  # noqa: E402

rng = P.rng


# ---------------------------------------------------------------- building blocks
def land(colfun, zfun=None, y1=22.5, rough=.95, N=190):
    """The ground, coloured by colfun(x, y, p). zfun: its height, when it is not the usual one."""
    v = [Vector(((j / N - .5) * 34, -7.0 + (i / N) ** 1.3 * (y1 + 7), 0)) for i in range(N + 1) for j in range(N + 1)]
    for q in v:
        q.z = (zfun or P.gz)(q.x, q.y)
    me = mesh_from(v, [[i * (N + 1) + j, i * (N + 1) + j + 1, (i + 1) * (N + 1) + j + 1, (i + 1) * (N + 1) + j] for i in range(N) for j in range(N)])
    paint(me, lambda p, n: colfun(p.x, p.y, p))
    return put(me, R.surface("landskin%.2f" % rough, ("#C4C4C4", "#FFFFFF"), 1.2, rough, .5, fine=14, attr=True))


def flat(x0, x1, y0, y1, z, colfun, nx=160, ny=120, rough=.1, coat=.8, wave=0.):
    """Water, or a wooden deck: a level sheet with little waves."""
    v = [Vector((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0)) for j in range(ny + 1) for i in range(nx + 1)]
    for q in v:
        q.z = z + wave * (noise.noise(Vector((q.x * .9, q.y * 2.6, 1))) + .4 * math.sin(q.y * 5 + q.x * .6))
    me = mesh_from(v, [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)])
    paint(me, lambda p, n: colfun(p.x, p.y))
    return put(me, material("flat%.2f" % z, attr=True, rough=rough, coat=coat))


def near(y):
    """The ground close to the friends, and level behind them (no hills at the sea)."""
    return lambda x, q: .05 * noise.noise(Vector((x * .5, q * .5, 0))) * smooth(.5, 3, q)


def stones(spots, cols=("#C9CDD8", "#B4B9C8", "#DAD6CF")):
    for i, (x, y, r) in enumerate(spots):
        blob("stone", [((x, y, P.gz(x, y) + r * .25), (r, r * .8, r * .62)), ((x + r * .5, y - r * .1, P.gz(x, y) + r * .12), (r * .6, r * .6, r * .42))],
             mat(cols[i % len(cols)], rough=.9), voxel=.05)


def pine(x, y, s, seed=1, snow=0., z=None):
    R.tree("fir", x, y, 4.6 * s, (P.gz(x, y) if z is None else z) - .1, seed, ("#8FA79C", "#F6FAFF") if snow else None)


def lights(y, z, night, x0=-8.4, x1=8.4, span=4.2, sag=.55, cols=("#FFD98A",)):
    """A string of round bulbs from pole to pole."""
    pts = [(x, y, z - sag * (1 - (((x - x0) % span - span / 2) / (span / 2)) ** 2)) for x in np.arange(x0, x1 + .01, .21)]
    rod(pts, .014, "#5B4A3C")
    for i, (x, yy, zz) in enumerate(pts[1::2]):
        c = cols[i % len(cols)]
        ball((x, yy, zz - .10), .075, material("bulb" + c, lin(c), emit=6. if night else 1.0, rough=.2))


def books(x0, x1, y, z, tall, depth=.42, parent=None, seed=1):
    """A row of books on a shelf."""
    r, x, cols = random.Random(seed), x0, ["#FF6B6B", "#4FA3FF", "#FFC93C", "#5CC96B", "#B58CFF", "#FF9F43", "#5CC7B8", "#FF8FB8"]
    while x < x1 - .08:
        w = r.uniform(.07, .14)
        if r.random() < .08:      # a gap, with one book leaning
            box((x + .12, y, z), (.07, depth, tall * .72), r.choice(cols), .012, (0, .26, 0), parent)
            x += .32
            continue
        h, c = tall * r.uniform(.70, .96), r.choice(cols)
        box((x + w / 2, y, z), (w * .94, depth, h), c, .012, parent=parent)
        box((x + w / 2, y - depth / 2 - .004, z + h * .72), (w * .95, .01, .05), "#FFF3D6", .003, parent=parent)
        x += w


def night_or_day(a, b, night):
    return lin(b if night else a)


# ---------------------------------------------------------------- outdoors
def beach(night):
    sand = near(0)
    edge = lambda x: 3.5 + .35 * math.sin(x * .55 + .6) + .12 * math.sin(x * 1.7)

    def col(x, y, p):
        c = mix(lin("#D9BC8C"), lin("#EEDBB6"), .5 + .5 * noise.noise(p * .8)) * (1 + .05 * noise.noise(p * 14))
        return mix(c, lin("#D2A66B"), smooth(edge(x) - .9, edge(x), y))
    land(col, lambda x, y: sand(x, y) - .35 * smooth(3.0, 5.0, y), y1=8)
    foam = lambda x, y: max(smooth(.16, .05, abs(y - edge(x) - d + .10 * noise.noise(Vector((x * 1.3, d, 0))))) * k for d, k in ((.10, 1.), (.95, .75), (2.1, .5)))
    flat(-20, 20, 3.2, 25.6, -.10, lambda x, y: mix(mix(lin("#6FBFBC"), lin("#2B7396"), smooth(3.5, 11, y)), lin("#FFFFFF"), foam(x, y)), 260, 260, wave=.022)
    # palm trees
    for i, (x, y, s) in enumerate(((-3.35, 2.9, 1.15), (3.75, 3.1, 1.25), (-5.6, 3.0, 1.0), (6.4, 2.7, 1.05), (-8.5, 3.0, 1.2))):
        R.palm(x, y, 4.1 * s, -.08, i)
    # sunshade and towel
    e = empty("shade", (2.35, 2.75, 0))
    e.rotation_euler = (0, -.13, 0)
    rod([(0, 0, 0), (0, 0, 2.25)], .04, "#FFFFFF", e)
    M, K = 72, 10
    v = [Vector((math.cos(a) * 1.25 * math.sin(k * 1.25) / math.sin(1.25), math.sin(a) * 1.25 * math.sin(k * 1.25) / math.sin(1.25), 1.62 + .72 * math.cos(k * 1.45)))
         for k in np.linspace(0, 1, K) for a in np.linspace(0, 2 * math.pi, M, False)]
    me = mesh_from(v, [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(K - 1) for j in range(M)])
    paint(me, lambda p, n: lin("#FF5D6E") if int((math.atan2(p.y, p.x) / (2 * math.pi) % 1) * 12) % 2 else lin("#FFFFFF"))
    put(me, material("shade", attr=True, rough=.7), parent=e)
    ball((0, 0, 2.38), .07, "#FFC93C", e)
    towel = box((2.45, 1.95, .03), (1.1, .75, .035), "#4FC0E8", .015, (0, 0, .15))
    for d in (-.36, 0, .36):
        box((d, 0, .036), (.13, .75, .004), "#FFFFFF", .001, parent=towel)
    # a sand castle with a bucket
    wet = mat("#E2B06C", rough=.95)
    for x, y, r, h in ((-2.45, 2.35, .30, .62), (-1.93, 2.35, .30, .62), (-2.19, 2.62, .33, .95)):
        lathe([(r * 1.1, 0), (r, h), (r * 1.12, h + .02), (r * 1.12, h + .12), (r * .8, h + .12), (r * .8, h + .04), (0, h + .04)], wet, (x, y, 0), seg=32)
        for a in np.arange(6) * math.pi / 3:
            box((x + math.cos(a) * r * .95, y + math.sin(a) * r * .95, h + .10), (.10, .10, .10), wet, .02, (0, 0, a))
    box((-2.19, 2.15, 0), (.55, .22, .42), wet, .03)
    ball((-2.19, 2.05, .15), (.11, .05, .16), "#8E6233")
    rod([(-2.19, 2.62, 1.0), (-2.19, 2.62, 1.5)], .016, "#FFFFFF")
    put(mesh_from([Vector(q) for q in ((0, 0, 0), (0, 0, .24), (.34, 0, .12))], [[0, 1, 2]]), mat("#FF5D6E"), (-2.19, 2.62, 1.25)).modifiers.new("t", "SOLIDIFY").thickness = .02
    lathe([(0, 0), (.17, 0), (.23, .36), (.25, .37), (.20, .36), (.15, .04)], mat("#4FA3FF", rough=.3, coat=.4), (-1.45, 2.2, 0))
    # shells, starfish, stones, and a little sail boat far out
    for x, y, c in ((1.35, 2.5, "#FF9FB4"), (-3.1, 1.5, "#FFFFFF"), (3.3, 1.7, "#FFC93C"), (.55, 2.95, "#FFD9C2")):
        for a in np.linspace(-.9, .9, 7):
            ball((x + math.sin(a) * .09, y, .06 + math.cos(a) * .05), (.035, .05, .09), c, None, (0, a, 0))
    for x, y, c in ((1.75, 1.55, "#FF8A4F"), (-1.2, 2.9, "#FF6B8F")):
        for a in np.arange(5) * 2 * math.pi / 5:
            ball((x + math.cos(a) * .10, y + math.sin(a) * .10, .05), (.12, .05, .04), c, None, (0, 0, a))
    e = empty("boat", (-.9, 15, .0))
    e.scale = (1.15,) * 3
    blob("hull", [((dx, 0, .22 + .10 * abs(dx)), (.36, .30, .22)) for dx in (-.7, -.35, 0, .35, .7)], mat("#FF6B5D", rough=.4), None, e, voxel=.06)
    rod([(0, 0, .3), (0, 0, 2.6)], .04, "#B9753F", e)
    for pts, c in ((((.08, 0, .65), (1.05, 0, .65), (.08, 0, 2.5)), "#FFFFFF"), (((-.08, 0, .65), (-.75, 0, .65), (-.08, 0, 2.2)), "#FFD84F")):
        put(mesh_from([Vector(q) for q in pts], [[0, 1, 2]]), mat(c), parent=e).modifiers.new("t", "SOLIDIFY").thickness = .03
    for x, y, r in ((6.5, 16, 2.3), (9.5, 17, 3.0)):      # an island
        ball((x, y, -.2), (r * 1.2, r * .7, r * .55), "#55804A")


def farm(night):
    beds = lambda x, y: smooth(.55, .42, abs(((y - 3.0) % 1.05) - .5)) * smooth(2.4, 2.7, y) * smooth(5.6, 5.3, y) * smooth(-.4, -.9, x)
    P.ground(night, lambda x, y: max(.9 * beds(x, y), smooth(1.0, .7, abs(x - 1.2 - .18 * y)) * smooth(9, 7, y)))
    P.meadow_grass(150000, lambda x, y: max(beds(x, y), smooth(1.0, .7, abs(x - 1.2 - .18 * y)) * smooth(9, 7, y)))
    # the red barn
    e = empty("barn", (2.55, 7.4, P.gz(2.5, 7.4) - .1))
    e.scale = (1.12,) * 3
    red, white = mat("#D9453F", rough=.7), "#FFF7EC"
    prof = [(-1.9, 0), (1.9, 0), (1.9, 2.1), (1.25, 3.05), (0, 3.6), (-1.25, 3.05), (-1.9, 2.1)]
    v = [Vector((x, y, z)) for y in (0, 3.2) for x, z in prof]
    me = mesh_from(v, [list(range(7))[::-1], list(range(7, 14))] + [[i, (i + 1) % 7, (i + 1) % 7 + 7, i + 7] for i in range(7)])
    for q in me.polygons:
        q.use_smooth = False
    put(me, red, parent=e)
    roof = [(-2.1, 2.0), (-1.33, 3.16), (0, 3.78), (1.33, 3.16), (2.1, 2.0)]
    for (x0, z0), (x1, z1) in zip(roof, roof[1:]):
        a = math.atan2(z1 - z0, x1 - x0)
        box(((x0 + x1) / 2, 1.5, (z0 + z1) / 2 - .06), (math.hypot(x1 - x0, z1 - z0) + .1, 3.7, .12), "#7D4A3A", .03, (0, -a, 0), e)
    for x in (-1.85, 1.85):
        box((x, -.03, 0), (.14, .08, 2.1), white, .01, parent=e)
    for x0 in np.arange(-1.6, 1.7, .4):
        box((x0, -.02, .05), (.025, .05, 2.5), "#B93732", .005, parent=e)
    box((0, -.06, 0), (1.7, .08, 1.9), white, .02, parent=e)
    box((0, -.10, .08), (1.5, .08, 1.72), "#C23B36", .02, parent=e)
    for s in (-1, 1):
        box((0, -.16, .86), (2.15, .05, .12), white, .01, (0, s * .86, 0), e)
    ball((0, -.05, 2.75), (.38, .06, .38), white, e)
    ball((0, -.09, 2.75), (.29, .05, .29), "#6B3B32" if not night else material("lit", lin("#FFD88A"), emit=3.), e)
    # silo and windmill
    lathe([(.75, 0), (.75, 3.4), (.80, 3.42), (.72, 3.75), (.45, 4.1), (0, 4.22)], mat("#C9D6E6", rough=.35, coat=.3), (5.3, 8.4, P.gz(5.3, 8.4)))
    for h in (.9, 1.8, 2.7):
        lathe([(.765, 0), (.785, .04), (.765, .08)], "#9FB2C9", (5.3, 8.4, P.gz(5.3, 8.4) + h))
    e = empty("mill", (-3.35, 8.6, P.gz(-3.3, 8.6)))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        rod([(sx * .55, sy * .4, 0), (sx * .12, sy * .1, 3.6)], .05, "#FFFFFF", e)
    for h in (.9, 1.8, 2.7):
        w = .55 - .43 * h / 3.6
        rod([(-w, -.38, h), (w, -.38, h)], .035, "#FFFFFF", e)
    for a in np.arange(8) * math.pi / 4 + .2:
        box((math.sin(a) * .16, -.25, 3.72 + math.cos(a) * .16), (.30, .04, .84), ["#FF6B5D", "#FFD84F"][round((a - .2) / (math.pi / 4)) % 2], .02, (0, a, 0), e)
    ball((0, -.32, 3.72), .13, "#4FA3FF", e)
    # hay bales, pumpkins and lettuces, a wooden fence
    hay = material("hay", attr=True, rough=1)
    for x, y, r, turn in ((3.15, 3.1, .62, .5), (4.4, 3.4, .66, -.2), (-5.0, 6.0, .7, .3)):
        me = mesh_from([Vector((math.cos(a) * r * k, d, math.sin(a) * r * k)) for d, k in ((-.42, 0), (-.42, .55), (-.42, .96), (-.36, 1), (.36, 1), (.42, .96), (.42, 0)) for a in np.linspace(0, 2 * math.pi, 48, False)],
                       [[i * 48 + j, (i + 1) * 48 + j, (i + 1) * 48 + (j + 1) % 48, i * 48 + (j + 1) % 48] for i in range(6) for j in range(48)])
        paint(me, lambda p, n: mix(lin("#D9A63C"), lin("#FFE08A"), .5 + .5 * math.sin(math.hypot(p.x, p.z) * 46 + 2 * noise.noise(p * 9))))
        put(me, hay, (x, y, P.gz(x, y) + r * .95), (0, 0, turn))
    for k, (x, y) in enumerate([(-1.5 - .85 * i, 3.5 + 1.05 * j) for j in range(2) for i in range(7)]):
        z = P.gz(x, y)
        if k % 2:
            for a in np.arange(9) * 2 * math.pi / 9:
                ball((x + math.cos(a) * .15, y + math.sin(a) * .15, z + .22), (.16, .16, .21), mat("#FF8F2E", rough=.4, coat=.3))
            rod([(x, y, z + .38), (x + .04, y, z + .55)], .035, "#5C8F3A")
        else:
            for i in range(14):
                a, r = i * 2.4, .06 + .015 * i
                ball((x + math.cos(a) * r, y + math.sin(a) * r, z + .18 - .006 * i), (.15, .05, .17), ["#8FD36A", "#6FBF55", "#A9E27E"][i % 3], None, (.5 - .02 * i, 0, a - 1.57))
    for x in np.arange(-8.4, 8.5, 1.4):
        z = P.gz(x, 6.2)
        box((x, 6.2, z), (.15, .15, .95), "#B07A4A", .03)
        for h in (.35, .70):
            rod([(x, 6.12, z + h), (x + 1.4, 6.12, P.gz(x + 1.4, 6.2) + h)], .045, "#C98F5C")
    # a scarecrow with a big smile
    e = empty("scare", (-2.75, 5.35, P.gz(-2.7, 5.3)))
    rod([(0, 0, 0), (0, 0, 1.7)], .05, "#A06A3C", e)
    rod([(-.75, 0, 1.30), (.75, 0, 1.30)], .045, "#A06A3C", e)
    blob("shirt", [((0, 0, 1.12), (.28, .17, .30)), ((-.35, 0, 1.30), (.28, .12, .12)), ((.35, 0, 1.30), (.28, .12, .12))], mat("#4F8FE0", rough=.9), None, e, voxel=.04)
    ball((0, 0, 1.78), (.27, .25, .27), "#F7D59B", e)
    for s in (-1, 1):
        ball((s * .09, -.24, 1.83), .035, "#3A2A20", e)
        ball((s * .16, -.21, 1.73), (.05, .03, .035), "#FF9F8A", e)
    rod([(-.10, -.245, 1.72), (0, -.26, 1.68), (.10, -.245, 1.72)], .015, "#B5483B", e)
    lathe([(.46, 0), (.44, .04), (.24, .06), (.17, .34), (0, .38)], "#E8B84C", (0, 0, 1.95), parent=e)
    P.flowers(60, lambda x, y: y < 2.2 and abs(x) > 1.9)
    for i, (x, y, s) in enumerate(((-6.4, 9.5, 1.3), (8.2, 9.5, 1.3), (-9.2, 9, 1.35), (.0, 12, 1.0))):
        P.tree(x, y, s, i + 31)
    P.hills_of_trees(night)


def forest(night):
    path = lambda x, y: smooth(.80, .55, abs(x + .2 - .9 * math.sin(max(0, y) * .42))) * smooth(12, 8, y)

    def col(x, y, p):
        c = mix(lin("#3D5F2A"), lin("#6C8A3C"), .5 + .5 * noise.noise(p * .8))
        c = mix(c, lin("#9B6B3E"), .35 * smooth(.1, .5, noise.noise(p * 1.7 + Vector((4, 0, 0)))))
        return mix(c, lin("#C99C67") * (.92 + .1 * noise.noise(p * 6)), path(x, y))
    land(col)
    P.meadow_grass(80000, lambda x, y: max(path(x, y), .35))
    greens = (("#24501F", "#6F9240"), ("#2C5A24", "#86A54A"), ("#285526", "#6A9145"))
    for i, (x, y, r) in enumerate(((-3.0, 3.3, .46), (3.25, 3.7, .50), (-4.9, 4.6, .5), (5.2, 5.0, .5), (-1.55, 7.2, .40), (2.1, 8.0, .42), (-6.8, 6.5, .5), (7.4, 6.6, .5), (.45, 11, .4), (-3.6, 9.2, .42), (4.4, 10, .42))):
        z, M, K, h = P.gz(x, y), 46, 48, 13.     # tall, old trees: we only see the trunks and the lowest leaves
        v = [Vector((x + .16 * math.sin(k * 3 + i) + math.cos(a) * q, y + math.sin(a) * q, z - .1 + k * h)) for k in np.linspace(0, 1, K) for a in np.linspace(0, 2 * math.pi, M, False)
             for q in [r * (1 - .3 * k + 1.1 * math.exp(-k * 30) * (1 + .55 * math.sin(a * 5 + i))) * (1 + .06 * math.sin(a * 9 + 5 * k))]]
        me = mesh_from(v, [[b * M + j, b * M + (j + 1) % M, (b + 1) * M + (j + 1) % M, (b + 1) * M + j] for b in range(K - 1) for j in range(M)])
        paint(me, lambda p, n: mix(mix(lin("#5E3E27"), lin("#A97B50"), .5 + .5 * math.sin(math.atan2(p.y - y, p.x - x) * 12 + 3 * noise.noise(p * 1.5))),
                                   lin("#6C8A3C"), .75 * smooth(1.3, .1, p.z - z) * smooth(-.2, .4, noise.noise(p * 2.2))))
        put(me, material("bark", attr=True, rough=.9))
        top = 5.4 if y < 6 else 4.9
        P.leaves([(x + math.cos(a) * 1.25, y + math.sin(a) * .7, z + top + .55 * math.sin(a * 2 + i), .82) for a in np.arange(7) * .9] + [(x, y, z + top + .9, 1.1)], 9000, .10, *greens[i % 3], i + 3)
    # a little door in the biggest tree
    ball((-2.98, 2.86, .42), (.24, .10, .44), "#8A5230")
    ball((-2.98, 2.80, .40), (.18, .09, .37), "#E0703F")
    ball((-2.88, 2.70, .40), .03, "#FFD84F")
    ball((-2.98, 2.76, .98), (.13, .10, .13), material("tiny", lin("#FFE9A0"), emit=2.5 if night else .8))
    for m in ((-2.15, 2.25, .75, "#F0506E"), (-1.75, 2.6, .5, "#F0506E"), (2.35, 2.2, .85, "#FF9D4D"), (2.85, 2.5, .55, "#9B6BFF"), (3.5, 2.3, .6, "#F0506E"), (-3.9, 2.4, .7, "#FF9D4D")):
        P.mushroom(*m)
    # a mossy log, ferns and bushes
    lathe([(0, 0), (.36, 0), (.38, .05), (.36, 1.7), (.30, 1.72), (.28, 1.6), (0, 1.6)], "#8D603C", (1.45, 4.6, P.gz(1.4, 4.6) + .32), (0, math.pi / 2, .25))
    blob("moss", [((1.6 + .28 * i, 4.55 + .07 * i, P.gz(1.6, 4.5) + .62), (.22, .2, .09)) for i in range(5)], mat("#7FB94C", rough=1), voxel=.05)
    for x, y, s in ((-2.3, 3.6, .8), (2.4, 3.1, .75), (-1.1, 5.6, .7), (4.2, 2.9, .9), (-4.6, 3.2, .9), (3.3, 6.0, .8)):
        z = P.gz(x, y)
        for a in np.arange(9) * 2 * math.pi / 9:
            pts = [Vector((x + math.cos(a) * .75 * s * k, y + math.sin(a) * .5 * s * k, z + (1.25 * k - 1.0 * k * k) * s)) for k in np.linspace(.05, 1, 9)]
            for k, q in enumerate(pts):
                ball(q, (.17 * s * (1.05 - k / 9), .05 * s, .018), ("#5DB04E", "#3F9A45")[k % 2], None, (0, .5 * k / 9, a + math.pi / 2))
    P.bushes([(-5.8, 5.4, .8), (.9, 9.0, .6), (-2.6, 8.4, .6), (6.0, 4.3, .8)], 5, ("#24501F", "#9BCB4E"))
    P.leaves([(x, 14 + (i % 3), 1.5 + (i % 4) * 1.3 + P.gz(x, 13), 1.7) for i, x in enumerate(np.linspace(-14, 14, 26))], 30000, .24, "#2F7F52", "#A7D67A", 2)
    P.flowers(34, lambda x, y: path(x, y) < .02 and abs(x) > 1.8)


def pond(night):
    shore = lambda x, y: ((x - .3) / 4.3) ** 2 + ((y - 5.0) / 2.15) ** 2 + .10 * noise.noise(Vector((x * .8, y * .8, 2)))
    level, old = .02, P.gz
    z = lambda x, y: old(x, y) if shore(x, y) > 1.15 else min(old(x, y), level + .10 - .5 * smooth(1.15, .8, shore(x, y)))

    def col(x, y, p):
        c = mix(lin("#466F2A"), lin("#7E9E42"), .5 + .5 * noise.noise(p * .7))
        c = mix(c, lin("#8FAE63"), smooth(8, 20, y))
        return mix(c, lin("#E3C48C"), smooth(1.22, 1.06, shore(x, y)))
    P.gz = z
    try:
        land(col, z)
        flat(-4.6, 5.2, 2.5, 7.4, level, lambda x, y: mix(mix(lin("#8FE6E8"), lin("#3FA9DD"), smooth(1.1, .3, shore(x, y))), lin("#FFFFFF"), .55 * smooth(.05, .02, abs(shore(x, y) - 1.0))), wave=.010)
        P.meadow_grass(190000, lambda x, y: float(shore(x, y) < 1.2))
        # lily pads with flowers
        for i, (x, y, r) in enumerate(((-1.7, 4.3, .36), (-1.0, 5.0, .30), (1.6, 4.2, .40), (2.35, 4.9, .32), (.5, 5.8, .30), (-2.4, 5.4, .34), (3.1, 5.8, .30), (-.1, 4.1, .26))):
            me = mesh_from([Vector((0, 0, 0))] + [Vector((math.cos(a) * r, math.sin(a) * r, .012)) for a in np.linspace(.25 + i, 2 * math.pi - .15 + i, 30)], [[0, k, k + 1] for k in range(1, 30)])
            put(me, mat(("#4FAF55", "#6CC25C")[i % 2], rough=.35, coat=.3), (x, y, level + .02)).modifiers.new("t", "SOLIDIFY").thickness = .025
            if i % 2 == 0:
                for ring, n, up, l in ((.10, 8, .35, .15), (.05, 6, .85, .13)):
                    for a in np.arange(n) * 2 * math.pi / n:
                        ob = ball((x + math.cos(a) * ring, y + math.sin(a) * ring, level + .09), (l, .05, .022), "#FF9CC6" if ring > .07 else "#FFD3E6")
                        ob.rotation_euler = (0, -up, a)
                ball((x, y, level + .12), .045, "#FFC93C")
        # reeds
        for x0, y0 in ((-3.1, 3.4), (3.6, 3.5), (-3.9, 4.6), (4.4, 5.0), (1.2, 7.1)):
            for i in range(9):
                x, y, h = x0 + rng.uniform(-.35, .35), y0 + rng.uniform(-.25, .25), rng.uniform(1.0, 1.75)
                b = rng.uniform(-.18, .18)
                rod([(x, y, 0), (x + b * .4, y, h * .6), (x + b, y, h)], .016, "#5BA045")
                if i % 2:
                    ball((x + b, y, h), (.055, .055, .19), "#8A5631")
                else:
                    ball((x + b, y, h * .8), (.03, .02, h * .3), "#7CC05A", None, (0, b, 0))
        # the little red bridge
        arc = lambda k: (-3.0 + 6.9 * k, 7.0, .25 + 1.05 * math.sin(math.pi * k))
        for k in np.linspace(0, 1, 27):
            x, y, h = arc(k)
            box((x, y, h), (.24, 1.0, .07), "#C98A4F", .02, (0, -math.atan(1.05 * math.pi * math.cos(math.pi * k) / 6.9), 0))
        for side in (-.5, .5):
            for up in (.72, .40):
                rod([(arc(k)[0], 7.0 + side, arc(k)[2] + up) for k in np.linspace(0, 1, 24)], .045, "#E8505B")
            for k in np.linspace(.02, .98, 9):
                rod([(arc(k)[0], 7.0 + side, arc(k)[2]), (arc(k)[0], 7.0 + side, arc(k)[2] + .78)], .05, "#E8505B")
        # a rubber-yellow paper boat, stones, trees
        e = empty("pb", (-.35, 4.75, level))
        e.rotation_euler.z = .4
        for a in ([(-.42, 0, .24), (0, -.17, .0), (.42, 0, .24), (0, -.20, .20)], [(-.42, 0, .24), (0, .17, 0), (.42, 0, .24), (0, .20, .20)], [(-.20, 0, .10), (.20, 0, .10), (0, 0, .46)]):
            put(mesh_from([Vector(q) for q in a], [list(range(len(a)))]), mat("#FFF6DF"), parent=e).modifiers.new("t", "SOLIDIFY").thickness = .015
        stones([(-2.6, 2.75, .30), (-2.1, 2.6, .20), (2.9, 2.75, .34), (3.4, 2.65, .22), (4.7, 3.4, .4)])
        for i, (x, y, s) in enumerate(((-4.7, 7.8, 1.35), (5.4, 8.6, 1.4), (-8.4, 8.0, 1.3), (9.4, 8.5, 1.35), (.6, 12.2, 1.1))):
            P.tree(x, y, s, i + 41, "broad")
        P.bushes([(-5.4, 4.4, .7), (6.0, 4.6, .7), (-3.4, 9.6, .6), (3.4, 9.8, .6)])
        P.flowers(110, lambda x, y: shore(x, y) > 1.3 and not (abs(x) < 2.0 and -1.4 < y < 1.2))
        P.hills_of_trees(night)
    finally:
        P.gz = old


def camp(night):
    clear = lambda x, y: smooth(1.15, .85, math.hypot(x / 3.4, (y - 1.4) / 2.7))

    def col(x, y, p):
        c = mix(lin("#42652B"), lin("#7A9640"), .5 + .5 * noise.noise(p * .8))
        return mix(c, lin("#DDB57C") * (.94 + .08 * noise.noise(p * 6)), clear(x, y))
    land(col)
    P.meadow_grass(120000, lambda x, y: clear(x, y))
    for i, (x, y, s) in enumerate(((-4.3, 5.6, 1.35), (4.6, 5.8, 1.45), (-1.9, 8.6, 1.4), (1.7, 9.4, 1.5), (-6.8, 6.8, 1.5), (7.2, 7.2, 1.5), (-4.6, 10.5, 1.7), (4.5, 11.5, 1.7), (-9.5, 9, 1.6), (10, 9.6, 1.6), (0, 13, 1.6))):
        pine(x, y, s, i)
    # the big tent
    e = empty("tent", (-2.05, 3.95, 0))
    e.scale = (1.15,) * 3
    e.rotation_euler.z = .16
    v = [Vector(q) for q in ((-1.35, 0, 0), (1.35, 0, 0), (0, 0, 2.05), (-1.35, 2.2, 0), (1.35, 2.2, 0), (0, 2.2, 2.05))]
    me = mesh_from(v, [[0, 2, 5, 3], [1, 4, 5, 2], [3, 5, 4]])
    for q in me.polygons:
        q.use_smooth = False
    put(me, mat("#FF8A3D", rough=.8, sheen=.3), parent=e).modifiers.new("t", "SOLIDIFY").thickness = .05
    put(mesh_from([Vector(q) for q in ((-1.25, .25, 0), (1.25, .25, 0), (0, .25, 1.92))], [[0, 1, 2]]), mat("#7A4A2E") if not night else material("glowin", lin("#FFC26B"), emit=.9), parent=e)
    for s in (-1, 1):      # the two halves of the door are pulled aside
        me = mesh_from([Vector(q) for q in ((s * 1.35, -.02, 0), (s * .62, -.10, 0), (s * .50, -.08, .85), (0, -.02, 2.05))], [[0, 1, 2, 3]])
        put(me, mat("#FFC45C", rough=.8), parent=e).modifiers.new("t", "SOLIDIFY").thickness = .03
        ball((s * .58, -.12, .80), .07, "#FF5D6E", e)
        rod([(s * 1.35, 0, .1), (s * 1.75, -.25, 0)], .012, "#FFFFFF", e)
    blob("bag", [((.35 * k, .15, .16), (.24, .30, .13)) for k in (-1.3, -.4, .4)], mat("#5FA8F0", rough=.9), None, e, voxel=.05)
    # log seats around a ring of stones with a lantern in its middle (no fire)
    for x, y, a in ((1.55, 3.2, .1), (3.15, 2.55, 1.0)):
        lathe([(0, 0), (.24, 0), (.26, .05), (.26, 1.15), (.24, 1.2), (0, 1.2)], "#A06F45", (x, y, .24), (0, math.pi / 2, a), seg=36)
    stones([(2.35 + math.cos(a) * .48, 2.35 + math.sin(a) * .34, .13) for a in np.arange(9) * 2 * math.pi / 9])
    lathe([(0, 0), (.20, 0), (.20, .06), (.16, .08), (0, .08)], "#3F6FB5", (2.35, 2.35, .02))
    lathe([(.14, 0), (.16, .16), (.14, .34)], material("lantern", lin("#FFE3A0"), emit=5. if night else 1.0), (2.35, 2.35, .10))
    lathe([(.18, 0), (.14, .08), (.04, .14), (0, .15)], "#3F6FB5", (2.35, 2.35, .44))
    rod([(2.20, 2.35, .5), (2.24, 2.35, .72), (2.46, 2.35, .72), (2.50, 2.35, .5)], .014, "#3F6FB5")
    if night:
        lamp("POINT", (2.35, 2.2, .7), (0, 0, 0), .2, 90, "#FFC97A")
        lamp("POINT", (-2.0, 4.6, 1.0), (0, 0, 0), .4, 70, "#FFB45C")
    # poles with a string of lights, a rucksack, a kettle
    for x in (-4.2, 0, 4.2):
        rod([(x, 4.9, 0), (x, 4.9, 3.75)], .06, "#8A5F3C")
    lights(4.85, 3.7, night, cols=("#FFD98A", "#FFB0C4", "#A8E3FF"))
    blob("ruck", [((-.05, 3.35, .32), (.30, .20, .34)), ((-.05, 3.15, .22), (.21, .12, .16))], mat("#3DAE8B", rough=.8), voxel=.04)
    box((-.05, 3.18, .54), (.46, .20, .09), "#2C8F70", .03)
    ball((-.05, 3.02, .30), .035, "#FFD84F")
    P.flowers(60, lambda x, y: clear(x, y) < .05 and abs(x) > 1.8)
    P.bushes([(-5.6, 4.0, .6), (5.8, 4.0, .7), (.2, 7.0, .5)])


def market(night):
    def col(x, y, p):
        row = math.floor(y / .42)
        u, w = (x + .35 * (row % 2)) / .70, y / .42
        e = min(u % 1 * .70, (1 - u % 1) * .70, w % 1 * .42, (1 - w % 1) * .42)
        k = .5 + .5 * math.sin(math.floor(u) * 12.9 + row * 78.2)
        return mix(lin("#D9B48A"), mix(lin("#F4DDB8"), lin("#EBC9A0"), k), smooth(.01, .035, e))
    land(col, lambda x, y: 0., y1=9, rough=.8, N=420)
    # houses in soft colours behind the stalls
    for i, (x, w, h, c, roof) in enumerate(((-7.6, 2.6, 4.2, "#FFD27A", "#D9694A"), (-4.75, 2.9, 5.0, "#9FD8E8", "#E0785A"), (-1.75, 2.9, 4.4, "#FFB3A7", "#C95B4B"), (1.35, 3.1, 5.3, "#FFF0C4", "#E0785A"), (4.45, 2.9, 4.6, "#B9E2A6", "#D9694A"), (7.5, 3.0, 5.0, "#E3C3F0", "#C95B4B"))):
        box((x, 8.6, 0), (w, 2, h), c, .04)
        me = mesh_from([Vector(q) for q in ((x - w / 2 - .15, 7.45, h), (x + w / 2 + .15, 7.45, h), (x, 7.6, h + 1.25), (x - w / 2 - .15, 9.7, h), (x + w / 2 + .15, 9.7, h), (x, 9.7, h + 1.25))],
                       [[0, 1, 2], [1, 4, 5, 2], [0, 2, 5, 3], [0, 3, 4, 1]])
        for q in me.polygons:
            q.use_smooth = False
        put(me, mat(roof, rough=.8))
        lit = material("pane%d" % (i % 2), lin("#FFE3A0" if night else "#CFEBFF"), emit=1.6 if night and i % 3 else .15, rough=.1)
        for sx in (-.27, .27):
            for z in (h - 1.35,):
                box((x + sx * w, 7.57, z), (.66, .08, .86), "#FFFFFF", .02)
                box((x + sx * w, 7.52, z + .07), (.50, .06, .72), lit, .01)
                for s in (-1, 1):
                    box((x + sx * w + s * .44, 7.54, z), (.20, .06, .86), roof, .02)
                box((x + sx * w, 7.42, z - .16), (.72, .22, .16), "#B9753F", .02)
                P.leaves([(x + sx * w + d, 7.38, z + .06, .13) for d in (-.22, 0, .22)], 160, .05, "#3E9A48", "#8BD05A", i)
                for d in (-.24, -.05, .15, .28):
                    ball((x + sx * w + d, 7.26, z + .11), .05, ("#FF6B8F", "#FFFFFF", "#FFC93C")[i % 3])
    # three stalls with striped roofs
    fruits = (("#F23B3B", "#FF9F2E", "#7CC95C"), ("#FFD43B", "#8E5BD0", "#F23B3B"), ("#FF8A2E", "#6FBF55", "#EF3346"))
    for i, (x, y, c) in enumerate(((-2.75, 3.9, "#FF5D6E"), (2.85, 4.1, "#3FA9DD"), (.05, 5.6, "#5CB85C"), (-6.0, 4.3, "#FFB03A"), (6.1, 4.4, "#B58CFF"))):
        e = empty("stall", (x, y, 0))
        for sx in (-1.05, 1.05):
            for sy, h in ((-.62, 2.05), (.5, 2.45)):
                rod([(sx, sy, 0), (sx, sy, h)], .045, "#B9753F", e)
        n = 40
        v = [Vector((-1.25 + 2.5 * q / n, yy, zz + .03 * math.cos(q * math.pi / 2.0) * k)) for yy, zz, k in ((.62, 2.55, 0), (-.80, 2.10, 0), (-.86, 1.86, 1)) for q in range(n + 1)]
        me = mesh_from(v, [[r * (n + 1) + q, r * (n + 1) + q + 1, (r + 1) * (n + 1) + q + 1, (r + 1) * (n + 1) + q] for r in range(2) for q in range(n)])
        me.materials.append(mat(c, rough=.8))
        me.materials.append(mat("#FFFFFF", rough=.8))
        for q in me.polygons:
            q.material_index = (q.index % n) // 5 % 2
        P.link(P.bpy.data.objects.new("roof", me), e).modifiers.new("t", "SOLIDIFY").thickness = .04
        box((0, 0, 0), (2.2, .95, .78), "#D99A5E", .03, parent=e)
        for q in range(7):
            box((-.95 + q * .317, -.49, .06), (.28, .03, .66), "#E8B47C", .01, parent=e)
        for k in range(3):
            cx = -.72 + k * .72
            box((cx, -.12, .80), (.64, .74, .16), "#B9753F", .02, (.28, 0, 0), e)
            for a in range(4):
                for b in range(3):
                    ball((cx - .22 + a * .148, -.36 + b * .22, 1.00 + b * .065), .098, mat(fruits[i % 3][k], rough=.25, coat=.5), e)
    # crates, a bicycle-red barrow with flowers, bunting between the houses
    for x, y, c in ((-1.15, 3.2, "#FF9F2E"), (1.35, 3.35, "#F23B3B")):
        box((x, y, 0), (.62, .5, .34), "#C98A4F", .02, (0, 0, .15))
        for a in range(4):
            for b in range(3):
                ball((x - .20 + a * .135, y - .15 + b * .15, .37), .085, mat(c, rough=.25, coat=.5))
    for x, y in ((-4.35, 3.3), (4.45, 3.3)):
        lathe([(0, 0), (.30, 0), (.38, .5), (.41, .52), (.36, .54), (.0, .5)], mat("#FF8F6B", rough=.6), (x, y, 0))
        P.leaves([(x, y, .85, .42), (x, y, 1.25, .30)], 700, .07, "#2F8A3A", "#8BD05A", 3)
        for a in np.arange(11) * 2.4:
            ball((x + math.cos(a) * .33, y - .30 + .1 * math.sin(a), .72 + .045 * a), .06, "#FF7BAC")
    for z, y in ((5.2, 6.7), (4.55, 5.0)):
        pts = [(x, y, z - .55 * (1 - ((x % 5.6 - 2.8) / 2.8) ** 2)) for x in np.linspace(-9.5, 9.5, 43)]
        rod(pts, .014, "#FFFFFF")
        for i, (x, yy, zz) in enumerate(pts[1:-1]):
            put(mesh_from([Vector(q) for q in ((-.17, 0, 0), (.17, 0, 0), (0, -.03, -.38))], [[0, 2, 1]]), mat(("#FF6B8F", "#FFC93C", "#5CC7B8", "#7CB8FF")[i % 4], rough=.9), (x, yy, zz)).modifiers.new("t", "SOLIDIFY").thickness = .02
    if night:
        lights(4.4, 3.4, night)
        for x in (-2.7, 2.8):
            lamp("POINT", (x, 3.2, 1.9), (0, 0, 0), .3, 130, "#FFC97A")


def snow(night):
    land(lambda x, y, p: mix(lin("#F4F9FF"), lin("#D3E5FA"), .5 + .5 * noise.noise(p * .6)), lambda x, y: P.gz(x, y) + .06 * noise.noise(Vector((x, y, 0)) * .9) * smooth(.4, 1.2, y), rough=.75)
    for i, (x, y, s) in enumerate(((-4.0, 5.6, 1.2), (4.7, 6.4, 1.35), (-6.4, 7, 1.4), (7.0, 7.2, 1.4), (-1.4, 10.5, 1.2), (1.4, 12, 1.4), (-9, 9, 1.5), (10, 9.5, 1.5))):
        pine(x, y, s, i, 1.)
    white = material("sn", lin("#FAFDFF"), rough=.8, sss=.3)
    # an igloo
    e = empty("igloo", (-2.2, 4.1, P.gz(-2.2, 4.1) - .05))
    N, M, R = 26, 90, 1.5
    v = [Vector((math.cos(a) * math.cos(k) * R, math.sin(a) * math.cos(k) * R * .95, math.sin(k) * R * .92)) for k in np.linspace(0, math.pi / 2, N) for a in np.linspace(0, 2 * math.pi, M, False)]
    me = mesh_from(v, [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(N - 1) for j in range(M)])

    def brick(p, n):
        h = math.asin(max(0, min(1, p.z / (R * .92)))) / .235
        row = math.floor(h)
        u = (math.atan2(p.y, p.x) / (2 * math.pi) * max(4, round(18 * math.cos(row * .235))) + .5 * (row % 2)) % 1
        w = min(h % 1, 1 - h % 1) * .35, min(u, 1 - u) * .55
        return mix(lin("#9CC7EE"), lin("#F4FAFF"), smooth(.015, .05, min(w)))
    paint(me, brick)
    put(me, material("ice", attr=True, rough=.6, sss=.2), parent=e)
    lathe([(.62, 0), (.66, .04), (.66, .55), (.60, .58), (.44, .56), (.44, 0)], mat("#E3F1FF", rough=.6), (.25, -1.18, .0), (math.pi / 2, 0, 0), e)
    ball((.25, -1.55, .0), (.44, .06, .44), "#4F79B5" if not night else material("warm", lin("#FFC27A"), emit=2.), e)
    # a snowman with a green scarf and a blue hat
    e = empty("man", (2.7, 3.1, P.gz(2.7, 3.1)))
    e.scale = (.78,) * 3
    for z, r in ((.62, .72), (1.62, .52), (2.40, .40)):
        ball((0, 0, z), (r, r, r * .94), white, e)
    for s in (-1, 1):
        ball((s * .14, -.36, 2.50), .05, "#20242E", e)
        rod([(s * .45, 0, 1.75), (s * .85, -.05, 2.05), (s * 1.05, -.05, 2.02)], .035, "#7A4E30", e)
    lathe([(.075, 0), (.05, .22), (0, .42)], "#FF8A2A", (0, -.36, 2.40), (math.pi / 2, 0, 0), e)
    for a in np.linspace(-.7, .7, 6):
        ball((math.sin(a) * .2, -.35, 2.27 - .05 * math.cos(a * 2)), .025, "#20242E", e)
    rod([(math.cos(a) * .42, math.sin(a) * .42, 2.05) for a in np.linspace(0, 2 * math.pi, 30)], .10, "#3DAA62", e)
    box((.22, -.42, 1.55), (.18, .08, .5), "#3DAA62", .03, (0, -.15, 0), e)
    lathe([(.42, 0), (.43, .12), (.36, .14), (.30, .42), (.14, .60), (0, .64)], mat("#4F8FE0", rough=.9), (0, 0, 2.66), parent=e)
    ball((0, 0, 3.36), .12, "#FFFFFF", e)
    # a wooden sledge, a frozen puddle, snow heaps
    e = empty("sledge", (.55, 3.6, P.gz(.5, 3.6)))
    e.rotation_euler.z = -.25
    for y in (-.28, .28):
        rod([(-.75, y, .06), (.55, y, .06), (.78, y, .16), (.84, y, .38)], .035, "#E8434F", e)
        for x in (-.5, .3):
            rod([(x, y, .06), (x, y, .32)], .028, "#E8434F", e)
    for y in (-.24, -.08, .08, .24):
        box((-.08, y, .32), (1.35, .13, .05), "#D99A5E", .02, parent=e)
    for x, y, r in ((-3.6, 2.7, .5), (3.9, 2.6, .5), (-4.9, 3.4, .7), (5.2, 3.8, .7), (-.6, 5.6, .5)):
        ball((x, y, P.gz(x, y) + r * .15), (r, r * .8, r * .55), white)
    for i, x in enumerate(np.linspace(-14, 14, 15)):      # white mountains
        h = 3.2 + 1.7 * math.sin(i * 2.1) ** 2
        lathe([(3.2, 0), (1.9, h * .4), (.8, h * .78), (.25, h * .97), (0, h)], mat("#C3D9F2" if i % 2 else "#D9E8FA", rough=.9), (x, 18 + i % 3, P.gz(x, 16) - .8), seg=7)
    # (the falling flakes move, so they are drawn over the picture: agent/anim/festive.py)


# ---------------------------------------------------------------- indoors
def lounge(night):
    """The living room: a big sofa, a lamp, a wide window."""
    a, b = (lin("#CFE8D5"), lin("#BFDFC8")) if not night else (lin("#A7B4E0"), lin("#98A5D6"))

    def wall(p, n):      # soft leaves
        u, w = p.x / 1.0 + .5 * (math.floor(p.z / .9) % 2), p.z / .9
        d = math.hypot((u % 1 - .5) * 2.4, (w % 1 - .5))
        return mix(b * .96, a, smooth(.20, .235, d)) if p.z > 1.0 else lin("#FFFFFF") * (.95 if not night else .85)
    shell(wall, lambda p, n: P.tiles("#D9A877", "#E6BD90", .9, "#B98552")(p, n), night)
    box((0, WALL - .05, .98), (18, .12, .10), "#FFFFFF", .03)
    window(2.55, 2.55, 2.1, 2.5, night, "#FFC46B")
    # sofa
    e = empty("sofa", (-1.75, 3.05, 0))
    blue = mat("#4F8FD9", rough=.9, sheen=.5)
    soft = lambda q, s, m=blue: blob("so", [((q[0] + dx * s[0], q[1], q[2] + dz * s[2]), (s[0] * .42, s[1], s[2] * .52)) for dx in (-.62, -.2, .2, .62) for dz in (-.45, .45)], m, None, e, voxel=.055)
    soft((0, .35, 1.05), (1.45, .24, .52))
    for x in (-.70, .70):
        soft((x, -.12, .60), (.68, .55, .20), mat("#6BA6EA", rough=.9, sheen=.5))
    box((0, 0, .12), (2.9, 1.15, .36), blue, .1, parent=e)
    for x in (-1.6, 1.6):
        soft((x, -.05, .62), (.26, .62, .42))
        for y in (-.4, .4):
            ball((x * .95, y, .07), .08, "#8A5A34", e)
    for x, c, r in ((-1.05, "#FFC93C", .3), (1.02, "#FF7F8E", -.3)):
        box((x, -.12, .78), (.52, .20, .52), mat(c, rough=.9, sheen=.4), .09, (-.25, r, 0), e)
    # floor lamp
    rod([(.55, 3.4, 0), (.55, 3.4, 2.9)], .035, "#C98A4F")
    lathe([(0, 0), (.28, 0), (.26, .06), (0, .08)], "#C98A4F", (.55, 3.4, 0))
    lathe([(.46, 0), (.28, .55), (.26, .55), (.44, .0)], material("shadeL", lin("#FFE2A8"), emit=2.6 if night else .7), (.55, 3.4, 2.75))
    lamp("POINT", (.55, 3.2, 2.7), (0, 0, 0), .3, 170 if night else 40, "#FFD08A")
    # low table with a bowl, a big plant, pictures, a clock
    lathe([(0, 0), (.30, 0), (.10, .06), (.09, .42), (.6, .46), (.62, .53), (0, .55)], "#D99A5E", (2.7, 2.7, 0))
    lathe([(0, 0), (.14, 0), (.30, .16), (.33, .20), (.28, .18), (0, .05)], mat("#FF9FB4", rough=.25, coat=.5), (2.7, 2.65, .55))
    for x, y, c in ((-.10, 0, "#F23B3B"), (.10, .03, "#FFD43B"), (0, -.10, "#7CC95C")):
        ball((2.7 + x, 2.65 + y, .74), .11, mat(c, rough=.25, coat=.5))
    plant(3.95, 3.2, 1.5, "#FFFFFF")
    plant(-3.75, 3.4, 1.3, "#FFC93C")
    frame(-2.55, 2.75, 1.25, 1.1, "#FFFFFF", lambda x, y, z: [ball((x + d, y, z - .18 + .1 * i), (.42, .02, .22), c) for i, (d, c) in enumerate(((-.2, "#7CC95C"), (.2, "#4FB06A")))] + [ball((x + .25, y, z + .26), (.12, .02, .12), "#FFC93C")])
    frame(-1.15, 2.95, .95, 1.2, "#FFC93C", lambda x, y, z: heart(x, y, z, .24))
    frame(-1.9, 4.35, 1.3, .95, "#FF9FB4", lambda x, y, z: [star_art(x + d, y, z + .06 * k, .15, c) for d, k, c in ((-.33, 0, "#4FA3FF"), (0, 1, "#FFC93C"), (.33, 0, "#5CC96B"))])
    lathe([(0, 0), (.40, 0), (.45, .05), (.40, .10), (0, .08)], "#FFFFFF", (.45, WALL, 4.6), (math.pi / 2, 0, 0))
    ball((.45, WALL - .09, 4.6), (.35, .02, .35), "#FFF3D6")
    rod([(.45, WALL - .13, 4.6), (.45, WALL - .13, 4.86)], .018, "#5A3A4A")
    rod([(.45, WALL - .13, 4.6), (.62, WALL - .13, 4.52)], .022, "#5A3A4A")
    rug(["#FFF3D6", "#FF9F6B", "#FFF3D6", "#FFC93C"], 2.5, 1.15)
    ball((-3.3, 2.0, .24), .24, mat("#FF7BAC", rough=.3, coat=.5))


def library(night):
    """Shelves full of books up to the ceiling, a ladder and a reading corner."""
    wood = "#B97B4A" if not night else "#9A6A55"
    shell(lambda p, n: lin("#8E5A38"), wood_floor, night)
    for i, x0 in enumerate((-6.7, -4.3, -1.9, 3.1, 5.5)):
        e = empty("case", (x0, 3.62, 0))
        for x in (0, 2.32):
            box((x, 0, 0), (.13, .62, 6.4), wood, .02, parent=e)
        box((1.16, .28, 0), (2.4, .05, 6.4), "#8E5A38", .01, parent=e)
        for k in range(7):
            z = .10 + k * 1.02
            box((1.16, 0, z), (2.36, .62, .10), "#D29A66", .02, parent=e)
            if k < 6:
                books(.09, 2.2 if (k + i) % 3 else 1.35, .02, z + .10, .80, parent=e, seed=i * 9 + k)
                if (k + i) % 3 == 0:      # something nice beside the books
                    what = (i * 2 + k) % 4
                    if what == 0:
                        ball((1.85, -.05, z + .40), .27, mat("#6EC1FF", rough=.3, coat=.4), e)
                        ball((1.78, -.25, z + .46), (.13, .06, .10), "#6CCB6A", e)
                    elif what == 1:
                        lathe([(0, 0), (.15, 0), (.20, .32), (.12, .5), (.14, .55)], mat("#FF9FB4", rough=.3, coat=.4), (1.85, 0, z + .1), parent=e)
                    elif what == 2:
                        plant(x0 + 1.85, 3.58, .55, "#FFC93C", z + .1)
                    else:
                        for q, c in enumerate(("#4FA3FF", "#FFC93C", "#FF6B6B")):
                            box((1.85, 0, z + .1 + q * .24), (.24, .24, .24), c, .03, (0, 0, .3 * q), e)
    # the reading corner: a round window with a seat under it
    x = 1.72
    ball((x, WALL - .10, 3.25), (1.12, .10, 1.12), "#F0C48C")
    glass = P.sky_material(None, None, None, night, 1.)
    me = mesh_from([Vector((0, 0, 0))] + [Vector((math.sin(a), 0, math.cos(a))) * .95 for a in np.linspace(0, 2 * math.pi, 60, False)], [[0, k, k % 60 + 1] for k in range(1, 61)])
    paint(me, lambda p, n: mix(night_or_day("#E6F6FF", "#5B5FC0", night), night_or_day("#6FBFFF", "#1B2466", night), p.z * .5 + .5))
    put(me, glass, (x, WALL - .24, 3.25))
    if night:
        ball((x + .32, WALL - .27, 3.65), (.2, .02, .2), material("moon", lin("#FFF1BE"), emit=1.5))
    else:
        for dx, dz, s in ((-.3, .25, .9), (.35, -.1, .7)):
            for q, r in ((-.2, .12), (0, .18), (.2, .13)):
                ball((x + dx + q * s, WALL - .27, 3.25 + dz), (r * s * 1.4, .02, r * s * 1.1), material("cloudw", lin("#FFFFFF"), emit=1.))
    for a in (0, math.pi / 2):
        box((x, WALL - .30, 3.25 - (.95 if a == 0 else .035)), (.07 if a == 0 else 1.9, .06, 1.9 if a == 0 else .07), "#F0C48C", .01)
    box((x, 3.45, 0), (2.3, 1.0, .62), "#D29A66", .04)
    blob("seat", [((x + d, 3.4, .74), (.36, .42, .15)) for d in (-.75, -.25, .25, .75)], mat("#FF7F6B", rough=.9, sheen=.5), voxel=.05)
    for d, c, r in ((-.75, "#FFC93C", .2), (.72, "#5CC7B8", -.25)):
        box((x + d, 3.60, .86), (.50, .20, .50), mat(c, rough=.9, sheen=.4), .09, (-.25, r, 0))
    # ladder on a rail
    rod([(-6.5, 3.25, 5.3), (.4, 3.25, 5.3)], .04, "#FFC93C")
    for s in (-.28, .28):
        rod([(-2.55 + s, 2.55, 0), (-2.55 + s, 3.2, 5.35)], .05, "#F0C48C")
    for k in range(1, 11):
        rod([(-2.83, 2.55 + .65 * k * .47 / 5.35, k * .47), (-2.27, 2.55 + .65 * k * .47 / 5.35, k * .47)], .035, "#F0C48C")
    # piles of books on the floor
    for bx, by, n, sd in ((3.15, 2.45, 5, 1), (-3.75, 2.5, 4, 2), (-1.35, 2.85, 3, 5)):
        r, z = random.Random(sd), 0
        for k in range(n):
            h = r.uniform(.10, .16)
            box((bx + r.uniform(-.05, .05), by, z), (r.uniform(.6, .75), .5, h), r.choice(["#FF6B6B", "#4FA3FF", "#FFC93C", "#5CC96B", "#B58CFF"]), .02, (0, 0, r.uniform(-.3, .3)))
            z += h
    rug(["#FFE7B8", "#E8505B", "#FFE7B8", "#4F8FD9"], 2.3, 1.1)
    hanging_lamp(.6, 6.1, "#5CC96B", night)
    lamp("POINT", (x, 2.7, 2.6), (0, 0, 0), .4, 60, "#FFE0B0")


def treehouse(night):
    """A little wooden house high up in a tree."""
    def wall(p, n):
        k = math.floor(p.z / .46)
        c = mix(lin("#C98F58"), lin("#E2B27A"), .5 + .5 * math.sin(k * 5.1)) * (1 + .07 * noise.noise(Vector((p.x * .7, k * 3, p.z * 7))))
        e = min(p.z / .46 - k, 1 - (p.z / .46 - k)) * .46
        return mix(lin("#7C4E2A"), c * (1 if not night else .85), smooth(0, .03, e))
    shell(wall, wood_floor, night)
    # an open side with leaves and sky, framed by branches
    x0, x1, z0, z1 = -1.55, 1.75, 1.35, 4.55
    me = sheet(x0, x1, z0, z1, WALL - .06, None, 20, 30, colfun=lambda p, n: mix(night_or_day("#E9F8FF", "#6A67C4", night), night_or_day("#6CBEFF", "#1B2466", night), (p.z - z0) / (z1 - z0)))
    me.data.materials.clear()
    me.data.materials.append(P.sky_material(None, None, None, night, 1.))
    if night:
        ball((1.05, WALL - .10, 3.95), (.27, .02, .27), material("moon", lin("#FFF1BE"), emit=1.5))
        for _ in range(16):
            ball((rng.uniform(x0 + .1, x1 - .1), WALL - .09, rng.uniform(2.6, 4.4)), (.022, .01, .022), material("star", lin("#FFF7D0"), emit=2.5))
    else:
        for dx, z, s in ((-.7, 3.85, 1.2), (.85, 3.3, .9)):
            for q, r in ((-.3, .16), (0, .24), (.3, .17)):
                ball((dx + q * s, WALL - .10, z), (r * s * 1.4, .02, r * s * 1.1), material("cloudw", lin("#FFFFFF"), emit=1.))
    P.leaves([(x, WALL - .22, z0 + .22 + .16 * math.sin(x * 5), .30) for x in np.arange(x0 + .1, x1, .32)], 2600, .07, "#2F8A3A", "#B5DD55", 4)
    P.leaves([(x, WALL - .30, z1 - .02 + .12 * math.sin(x * 4), .26) for x in np.arange(x0 - .1, x1 + .2, .34)], 1700, .07, "#2F8A3A", "#B5DD55", 6)
    for x in (x0, x1):
        rod([(x, WALL - .15, z0 - .1), (x + .05, WALL - .17, 3.0), (x - .02, WALL - .15, z1 + .1)], .11, "#8A5A34")
    for z in (z0, z1):
        rod([(x0 - .15, WALL - .16, z), (.1, WALL - .18, z + .05), (x1 + .15, WALL - .16, z)], .11, "#8A5A34")
    # the tree itself grows through the room
    N, M = 26, 44
    v = [Vector((3.25 + .10 * math.sin(k * 5) + math.cos(a) * r, 3.2 + math.sin(a) * r, k * 9)) for k in np.linspace(0, 1, N) for a in np.linspace(0, 2 * math.pi, M, False)
         for r in [(.62 + .35 * math.exp(-k * 25)) * (1 + .07 * math.sin(a * 7 + k * 4))]]
    me = mesh_from(v, [[i * M + j, i * M + (j + 1) % M, (i + 1) * M + (j + 1) % M, (i + 1) * M + j] for i in range(N - 1) for j in range(M)])
    paint(me, lambda p, n: mix(lin("#6A4429"), lin("#A9784D"), .5 + .5 * math.sin(math.atan2(p.y - 3.2, p.x - 3.25) * 11 + 3 * noise.noise(p * 1.5))))
    put(me, material("bark", attr=True, rough=.9))
    rod([(3.0, 2.9, 4.4), (2.2, 2.6, 5.1), (1.2, 2.5, 5.5)], .14, "#8A5A34")
    P.leaves([(2.3, 2.6, 5.35, .42), (1.5, 2.5, 5.75, .5), (3.6, 2.6, 5.7, .55), (.8, 2.5, 5.9, .4)], 2600, .09, "#2F8A3A", "#B5DD55", 8)
    # a hammock, a rope ladder, a box of apples, a telescope
    rod([(-4.4, 3.0, 2.9), (-3.95, 3.0, 2.1)], .03, "#F0D9A8")
    rod([(-1.95, 3.0, 2.75), (-2.2, 3.0, 2.1)], .03, "#F0D9A8")
    n = 26
    v = [Vector((-3.95 + 1.75 * i / n, 3.0 + (j - 4) * .115 * math.sin(math.pi * (.12 + .76 * i / n)), 2.1 - 1.15 * math.sin(math.pi * i / n) + .035 * (j - 4) ** 2 * math.sin(math.pi * i / n))) for i in range(n + 1) for j in range(9)]
    me = mesh_from(v, [[i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j] for i in range(n) for j in range(8)])
    paint(me, lambda p, q: lin(("#FF7F6B", "#FFF3D6", "#5CC7B8", "#FFF3D6")[int((p.x + 9) / .16) % 4]))
    put(me, material("hammock", attr=True, rough=.95)).modifiers.new("t", "SOLIDIFY").thickness = .04
    box((2.0, 2.95, 0), (.78, .6, .46), "#C98A4F", .03)
    for i in range(9):
        ball((1.76 + (i % 3) * .24, 2.78 + (i // 3) * .17, .52), .12, mat("#EE3B3F", rough=.22, coat=.6))
    e = empty("scope", (-.95, 3.25, 0))
    for a in (0, 2.1, 4.2):
        rod([(0, 0, 1.05), (math.cos(a) * .38, math.sin(a) * .3, 0)], .03, "#F0C48C", e)
    ob = lathe([(0, 0), (.10, 0), (.10, .45), (.13, .47), (.13, .9), (.17, .92), (.17, 1.0), (0, .98)], mat("#4F8FE0", rough=.25, coat=.6), (-.35, 0, .92), (0, .95, 0), e)
    ob.rotation_mode = "XYZ"
    lights(3.55, 5.0, night, cols=("#FFD98A", "#FFB0C4", "#A8E3FF", "#C7F0A0"))
    rug(["#E9F5D0", "#7CBF5C", "#E9F5D0", "#FFC93C"], 2.2, 1.05)
    frame(-2.75, 3.25, 1.0, 1.1, "#FFC93C", lambda x, y, z: heart(x, y, z, .22))


def artroom(night):
    """The art room: easels, paint pots and pictures on a line."""
    base = lin("#FFFDF6") if not night else lin("#CBC6EE")
    spots = [(rng.uniform(-8, 8), rng.uniform(2.2, 8), rng.uniform(.06, .24), lin(rng.choice(["#FF6B8F", "#FFC93C", "#4FB7F0", "#6CCB6A", "#B58CFF", "#FF9F43"]))) for _ in range(120)]

    def wall(p, n):
        c = base
        for x, z, r, col in spots:
            if abs(p.x - x) < r * 1.4 and abs(p.z - z) < r * 1.4:
                a = math.atan2(p.z - z, p.x - x)
                c = mix(col, c, smooth(r * .95, r, math.hypot(p.x - x, p.z - z) * (1 + .18 * math.sin(a * 5 + x))))
        if p.z < 1.35:
            c = lin(("#FFB3C6", "#FFE08A", "#BDE8A6", "#A8DEF7", "#D9C2F7")[math.floor(p.x / .62) % 5]) * (1 if not night else .85)
        return c
    shell(wall, P.tiles("#F7F1E6", "#E3EEF2", .8, "#C9D3DA"), night)
    box((0, WALL - .05, 1.32), (18, .12, .10), "#FFFFFF", .03)
    window(-2.75, 2.7, 1.6, 2.1, night, "#5CC7B8")
    # pictures on a line
    rod([(x, WALL - .25, 5.35 - .35 * (1 - (x / 4.6) ** 2)) for x in np.linspace(-4.6, 4.6, 24)], .014, "#8D95A8")
    for i, x in enumerate((-1.35, -.35, .65, 1.65, 2.65)):
        z = 5.35 - .35 * (1 - (x / 4.6) ** 2)
        box((x, WALL - .26, z - .98), (.78, .02, .96), "#FFFFFF", .005, (0, .05 * (-1) ** i, 0))
        box((x, WALL - .29, z - .08), (.07, .06, .16), ("#FF6B8F", "#FFC93C", "#5CC96B", "#4FA3FF", "#B58CFF")[i], .01)
        y, m = WALL - .29, z - .50
        if i == 0:
            star_art(x, y, m, .25)
        elif i == 1:
            heart(x, y, m, .2)
        elif i == 2:
            for k, c in enumerate(("#FF6B6B", "#FFC93C", "#5CC96B", "#4FA3FF")):
                rod([(x + math.cos(a) * (.30 - .06 * k), y, m - .14 + math.sin(a) * (.30 - .06 * k)) for a in np.linspace(0, math.pi, 16)], .028, c)
        elif i == 3:
            for a in np.arange(6) * 1.047:
                ball((x + math.cos(a) * .15, y, m + math.sin(a) * .15), (.09, .02, .09), "#FF8FB8")
            ball((x, y - .02, m), (.08, .02, .08), "#FFD43B")
        else:
            box((x, y, m - .22), (.36, .02, .28), "#FF9F43", .01)
            put(mesh_from([Vector(q) for q in ((-.26, 0, 0), (.26, 0, 0), (0, 0, .24))], [[0, 1, 2]]), mat("#E8505B"), (x, y - .01, m + .06)).modifiers.new("t", "SOLIDIFY").thickness = .02
    # two easels
    for x, y, turn, art in ((2.75, 3.0, -.25, 0), (-1.05, 3.35, .15, 1)):
        e = empty("easel", (x, y, 0))
        e.rotation_euler.z = turn
        for s in (-1, 1):
            rod([(s * .55, -.1, 0), (s * .12, .1, 2.65)], .045, "#D99A5E", e)
        rod([(0, .75, 0), (0, .1, 2.5)], .045, "#D99A5E", e)
        box((0, -.10, .92), (1.35, .20, .08), "#D99A5E", .02, parent=e)
        box((0, -.06, 1.0), (1.25, .06, 1.35), "#FFFFFF", .01, (-.08, 0, 0), e)
        if art == 0:      # a sun over a hill
            ball((.28, -.17, 2.0), (.17, .02, .17), "#FFC93C", e)
            ball((-.15, -.15, 1.22), (.42, .02, .20), "#6CCB6A", e)
            ball((.27, -.155, 1.18), (.32, .02, .14), "#4FB06A", e)
        else:
            for k, c in enumerate(("#FF6B6B", "#FFC93C", "#4FA3FF")):
                rod([(-.45, -.15 + .02 * k, 1.45 + k * .22), (-.15, -.15, 1.60 + k * .22), (.15, -.15, 1.42 + k * .22), (.45, -.15, 1.58 + k * .22)], .055, c, e)
    # a low table with paint pots and brushes
    lathe([(0, 0), (.42, 0), (.12, .06), (.10, .62), (.85, .68), (.88, .76), (0, .78)], "#FFFFFF", (.95, 3.05, 0))
    for i, c in enumerate(("#FF5D5D", "#FFD43B", "#3FA0FF", "#5CC96B", "#B58CFF")):
        a = .5 + i * 1.2
        x, y = .95 + math.cos(a) * .48, 3.0 + math.sin(a) * .30
        lathe([(0, 0), (.12, 0), (.13, .22), (.11, .22), (.10, .17), (0, .17)], "#FFFFFF", (x, y, .78))
        ball((x, y, .95), (.10, .10, .03), mat(c, rough=.15, coat=.6))
    lathe([(0, 0), (.12, 0), (.14, .30), (.12, .30), (.11, .04)], mat("#7CB8FF", rough=.3, coat=.4), (.95, 3.05, .78))
    for i, c in enumerate(("#FF6B6B", "#FFC93C", "#5CC96B")):
        a = i * 2.1
        rod([(.95, 3.05, .85), (.95 + math.cos(a) * .15, 3.05 + math.sin(a) * .10, 1.42)], .018, "#E2B27A")
        ball((.95 + math.cos(a) * .155, 3.05 + math.sin(a) * .10, 1.47), (.04, .04, .08), c)
    # shelves with paper rolls and jars on the left, splashes on the floor
    e = empty("rack", (-3.35, 3.45, 0))
    for z in (0, .62, 1.24):
        box((0, 0, z), (1.35, .62, .08), "#F6C58A", .02, parent=e)
    for x in (-.65, .65):
        box((x, 0, 0), (.08, .62, 1.32), "#F6C58A", .02, parent=e)
    for i in range(7):
        lathe([(0, 0), (.085, 0), (.085, .56), (0, .56)], ("#FF8FB8", "#FFC93C", "#7CB8FF", "#6CCB6A")[i % 4], (-.50 + .17 * i, .28, .17 + .02 * (i % 2)), (math.pi / 2, 0, 0), e, 24)
    for i, c in enumerate(("#FF6B6B", "#FFC93C", "#5CC96B", "#4FA3FF")):
        lathe([(0, 0), (.13, 0), (.14, .30), (.10, .34), (.10, .38), (0, .38)], mat(c, rough=.15, coat=.7), (-.48 + .32 * i, -.02, .70), parent=e)
    plant(-3.35, 3.45, .75, "#FF6B8F", 1.32)
    for x, y, r, c in ((-2.4, 2.2, .26, "#FF6B8F"), (-2.05, 2.45, .13, "#FFC93C"), (2.1, 1.9, .22, "#4FB7F0"), (2.45, 2.15, .11, "#6CCB6A"), (.2, 2.55, .15, "#B58CFF")):
        me = mesh_from([Vector((0, 0, 0))] + [Vector((math.cos(a) * r * (1 + .22 * math.sin(a * 5 + x)), math.sin(a) * r * .8 * (1 + .22 * math.sin(a * 5 + x)), 0)) for a in np.linspace(0, 2 * math.pi, 48, False)], [[0, k, k % 48 + 1] for k in range(1, 49)])
        put(me, mat(c, rough=.2, coat=.6), (x, y, .012))
    hanging_lamp(.8, 6.4, "#FF9F43", night)
    rug(["#FFFFFF", "#FF9FB4", "#FFFFFF", "#7CB8FF", "#FFE08A"], 2.0, .95)


OUT = {"beach": beach, "farm": farm, "forest": forest, "pond": pond, "camp": camp, "market": market, "snow": snow}
IN = {"lounge": lounge, "library": library, "treehouse": treehouse, "artroom": artroom}
P.OUT.update(OUT)
P.IN.update(IN)


if __name__ == "__main__":
    arg = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    for kind in list({**OUT, **IN}) if sys.argv[2] == "all" else sys.argv[2].split(","):
        for when in sys.argv[3].split(","):
            P.shoot(kind, when == "night", out, arg("--px", 2560), arg("--spp", 48))
            os.replace(os.path.join(out, "%s_%s.jpg" % (kind, when)), os.path.join(out, "place_%s_%s.jpg" % (kind, when)))
            print("DONE", kind, when, flush=True)
