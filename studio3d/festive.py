"""Christmas, New Year and birthdays in 3D: python studio3d/festive.py OUT_DIR tree,star,hat,... | places

Props go into assets/toys like the ones of props3d.py; places are festive versions of the room and the meadow
(place_room_christmas_day.jpg ...), which agent/anim/festive.py shows when a story says "festive": "christmas" / "newyear" / "birthday"."""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import places as PL  # noqa: E402
import props3d as P3  # noqa: E402
from places import ball, box, lathe, mat, put, rod, star_art  # noqa: E402
from props3d import painted, shiny  # noqa: E402
from toon3d import blob, empty, fur, lin, material, mesh_from, mix, paint, smooth  # noqa: E402

BULBS = ["#FF4F5E", "#FFD23F", "#4FA3FF", "#FF8FD0", "#7BE08A"]
TIERS = [(1.62, .55, 1.75), (1.32, 1.35, 1.55), (1.00, 2.10, 1.35), (.66, 2.80, 1.15)]  # radius, bottom, height
TREE_TOP = 3.92


def _tier(r, z0, h, snow):
    n, m = 26, 96
    v = []
    for i in range(n + 1):
        k = i / n
        for a in np.linspace(0, 2 * math.pi, m, False):
            wave = 1 + .055 * math.sin(a * 9 + z0 * 3) * (1 - k)
            rr = r * (1 - k) ** .86 * wave + .02
            v.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z0 + h * k - .10 * math.cos(a * 9 + z0 * 3) * (1 - k) ** 3)))
    f = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n) for j in range(m)]
    me = mesh_from(v, f + [list(range(m))[::-1]])

    def col(p, q):
        k = (p.z - z0) / h
        c = mix(lin("#1F7A46"), lin("#46B865"), .35 + .65 * max(0, 1 - k) * (.5 + .5 * noise.noise(p * 3)))
        return mix(c, np.ones(3), snow * smooth(.16, .02, k + .05 * noise.noise(p * 7)))
    paint(me, col)
    ob = put(me, material("tree", attr=True, rough=.8))
    fur(ob, col, 26000, .10, comb=(0, 0, -.55), radius=.0065)


def tree():
    lathe([(0, 0), (.44, 0), (.56, .50), (.62, .52), (.62, .66), (.50, .68), (0, .60)], shiny("#E8434F"))
    star_art(0, -.60, .30, .17, "#FFFFFF")
    rod([(0, 0, .5), (0, 0, 1.2)], .17, "#7A4E30")
    for r, z0, h in TIERS:
        _tier(r, z0, h, .9)
    for i, (r, z0, h) in enumerate(TIERS):       # round baubles on the front
        for j, a in enumerate(np.linspace(-.95, .95, 4 - (i > 1) - (i > 2)) + (.18 if i % 2 else 0)):
            k = .22
            rr = r * (1 - k) ** .86 + .05
            ball((math.sin(a) * rr, -math.cos(a) * rr, z0 + h * k), .125, mat(["#E8434F", "#FFC93C", "#5FA8FF"][(i + j) % 3], rough=.1, coat=1.))


def star(col="#FFC72E"):
    n, v = 5, []
    for y, s in ((-.17, 0), (0, 1), (.17, 0)):
        if s:
            v += [Vector((math.sin(i * math.pi / n) * (.62 if i % 2 == 0 else .30), 0, math.cos(i * math.pi / n) * (.62 if i % 2 == 0 else .30))) for i in range(2 * n)]
        else:
            v.append(Vector((0, y, 0)))
    f = [[0, 1 + (i + 1) % 10, 1 + i] for i in range(10)] + [[11, 1 + i, 1 + (i + 1) % 10] for i in range(10)]
    me = mesh_from(v, f)
    for q in me.polygons:
        q.use_smooth = False
    ob = put(me, mat(col, rough=.15, coat=1., emit=.35))
    md = ob.modifiers.new("b", "BEVEL")
    md.width, md.segments = .035, 4


def hat():
    """Red hat, white rim: (0, 0) is the middle of the rim. It leans to the right with a pompom."""
    red = lin("#E8323F")
    pts = [((.02, 0, .10), .50), ((.03, 0, .28), .45), ((.07, 0, .46), .37), ((.15, 0, .62), .28), ((.27, 0, .74), .21), ((.40, 0, .78), .16), ((.52, 0, .72), .12)]
    ob = painted("cap", [(p, (r, r * .9, r * .62)) for p, r in pts], lambda p, n: red, rough=.9, coat=0, voxel=.025)
    fur(ob, lambda p, n: red, 9000, .03, comb=(0, 0, -.2), radius=.004)
    w = np.ones(3) * .97
    for name, balls in (("rim", [((math.cos(a) * .47, math.sin(a) * .42, .02 + .02 * math.sin(a * 5)), .135) for a in np.arange(22) * math.pi / 11]),
                        ("pom", [((.60, -.02, .60), .155)])):
        ob = painted(name, balls, lambda p, n: w, rough=.95, coat=0, voxel=.025)
        fur(ob, lambda p, n: w, 16000 if name == "rim" else 6000, .06, comb=(0, 0, -.1), radius=.004, jitter=.6)


def party_hat():
    a, b = lin("#4FA3FF"), lin("#FFD23F")
    v, n, m = [], 40, 72
    for i in range(n + 1):
        for t in np.linspace(0, 2 * math.pi, m, False):
            v.append(Vector((math.cos(t) * .42 * (1 - i / n), math.sin(t) * .40 * (1 - i / n), 1.0 * i / n)))
    me = mesh_from(v, [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n) for j in range(m)])
    paint(me, lambda p, q: mix(a, b, smooth(-.12, .12, math.sin(p.z * 16 + 1.4 * math.atan2(p.x, -p.y)))))
    put(me, material("party", attr=True, rough=.3, coat=.4))
    pk = lin("#FF6FA8")
    ob = painted("pom", [((0, 0, 1.02), .13)], lambda p, q: pk, rough=.95, coat=0)
    fur(ob, lambda p, q: pk, 6000, .07, radius=.004, jitter=.8)


def present(col, ribbon):
    box((0, 0, 0), (1.30, 1.0, .98), shiny(col), .07)
    box((0, 0, .92), (1.42, 1.1, .26), shiny(col), .07)
    for y, w, h in ((-.51, .20, .93), (-.56, .20, .27)):
        box((0, y, 0 if h > .5 else .92), (w, .03, h), shiny(ribbon), .01)
    box((0, 0, 1.17), (.20, 1.08, .03), shiny(ribbon), .01)
    for s in (-1, 1):
        ob = lathe([(.10, -.09), (.20, -.07), (.25, 0), (.20, .07), (.10, .09), (.06, 0), (.10, -.09)], shiny(ribbon), (s * .24, -.2, 1.34), (math.pi / 2, -s * .25, 0))
        ob.scale = (1.15, .85, 1)
    ball((0, -.26, 1.31), .10, shiny(ribbon))


def balloon(col="#FFFFFF"):
    """White, so agent/anim/festive.py can tint it in any colour."""
    lathe(P3.curve([(0, -.60), (.10, -.56), (.34, -.30), (.47, .06), (.42, .36), (.24, .55), (0, .61)], 50), mat(col, rough=.12, coat=.8, sss=.2))
    lathe([(.0, -.58), (.05, -.60), (.09, -.68), (0, -.69)], mat("#F4F4F4", rough=.2))


def birthday_cake():
    """Two soft layers with cream, strawberries and a star on top, on a little round table. No candles: nothing hot near children."""
    lathe([(0, 0), (.62, 0), (.62, .07), (.16, .14), (.13, .80), (0, .80)], shiny("#FFFFFF"))
    lathe([(0, .80), (1.26, .80), (1.32, .85), (1.32, .92), (1.26, .97), (0, .97)], shiny("#7FD6C2"))
    lathe([(0, .97), (1.08, .97), (1.14, 1.01), (1.08, 1.05), (0, 1.05)], shiny("#FFFFFF"))
    for r, z, h, col, cream in ((.92, 1.05, .62, "#FFB3CC", "#FFFFFF"), (.60, 1.67, .52, "#8FCBFF", "#FFF3D6")):
        lathe([(0, z), (r, z), (r + .02, z + .05), (r + .02, z + h - .08), (r - .05, z + h), (0, z + h)], mat(col, rough=.5, sss=.2))
        white = mat(cream, rough=.35, sss=.3, coat=.3)
        lathe([(0, z + h - .06), (r + .05, z + h - .06), (r + .07, z + h), (r, z + h + .06), (0, z + h + .06)], white)
        n = int(r * 24)
        for i in range(n):          # the cream runs down a little, and a row of pearls stands at the foot
            a = i * 2 * math.pi / n
            d = .10 + .09 * math.sin(i * 2.4)
            ball((math.cos(a) * (r + .02), math.sin(a) * (r + .02), z + h - .07 - d / 2), (.075, .075, .09 + d / 2), white)
            ball((math.cos(a) * (r + .03), math.sin(a) * (r + .03), z + .05), .065, white)
        for i in range(n):          # coloured sugar dots
            a = -math.pi + (i + .5) * math.pi / n
            ball((math.cos(a) * (r + .03), math.sin(a) * (r + .03), z + .20 + .09 * (i % 2)), .035, shiny(BULBS[i % 5]))
    for i in range(9):              # strawberries around the upper layer
        a = i * 2 * math.pi / 9 + .17
        ball((math.cos(a) * .77, math.sin(a) * .77, 1.81), (.095, .095, .12), shiny("#F0364A"))
    star_art(0, -.05, 2.52, .30, "#FFC72E")
    rod([(0, 0, 2.2), (0, 0, 2.4)], .03, "#FFFFFF")


PROPS = {"birthday_cake": birthday_cake, "xmas_tree": tree, "xmas_star": star, "santa_hat": hat, "party_hat": party_hat, "balloon": balloon,
         "present": lambda: present("#E8434F", "#FFD76A"), "present_green": lambda: present("#3DAA62", "#FFFFFF"),
         "present_blue": lambda: present("#4C8FE8", "#FFFFFF")}


# ---------------------------------------------------------------- places
def bulb_string(y, z, night, sag=.45, step=.42, cols=BULBS):
    pts = [(x, y, z - sag * (1 - ((x % 5.6 - 2.8) / 2.8) ** 2)) for x in np.arange(-8.4, 8.41, step / 2)]
    rod(pts, .018, "#2F6B45")
    for i, (x, yy, zz) in enumerate(pts[1::2]):
        c = cols[i % len(cols)]
        ball((x, yy - .02, zz - .13), (.075, .075, .115), material("b" + c, lin(c), emit=2.2 if night else 1.1, rough=.2))
        ball((x, yy - .02, zz - .02), (.045, .045, .05), "#2F6B45")


def garland(y, z):
    pts = [((x, y, z - .42 * (1 - ((x % 5.6 - 2.8) / 2.8) ** 2)), .11) for x in np.arange(-8.4, 8.41, .10)]
    g = lin("#2E8F52")
    ob = painted("gar", pts, lambda p, n: g, rough=.9, coat=0, voxel=.05)
    fur(ob, lambda p, n: mix(lin("#1F7A46"), lin("#58C878"), .5 + .5 * noise.noise(p * 6)), 60000, .13, comb=(0, 0, 0), radius=.008, jitter=.9)


def wreath(x, y, z, r=.5):
    e = [((x + math.cos(a) * r, y, z + math.sin(a) * r), .13) for a in np.linspace(0, 2 * math.pi, 40, False)]
    g = lin("#2E8F52")
    ob = painted("wre", e, lambda p, n: g, rough=.9, coat=0, voxel=.04)
    fur(ob, lambda p, n: mix(lin("#1F7A46"), lin("#58C878"), .5 + .5 * noise.noise(p * 6)), 24000, .13, comb=(0, 0, 0), radius=.008, jitter=.9)
    for i in range(7):
        a = i * 2 * math.pi / 7 + .5
        ball((x + math.cos(a) * r, y - .17, z + math.sin(a) * r), .065, shiny("#E8434F"))
    for s in (-1, 1):
        ball((x + s * .17, y - .22, z - r), (.18, .07, .11), shiny("#E8434F"), None, (0, s * .3, 0))
    ball((x, y - .27, z - r), .075, shiny("#E8434F"))


def stocking(x, z, col):
    y = PL.WALL - .16
    painted("st" + str(x), [((x, y, z - d), (.17, .09, .17)) for d in np.linspace(.1, .62, 8)] + [((x + .14, y, z - .68), (.24, .10, .15))], lambda p, n: lin(col), rough=.9, coat=0)
    ob = painted("sr" + str(x), [((x + d, y, z), (.12, .12, .10)) for d in (-.12, 0, .12)], lambda p, n: np.ones(3), rough=.95, coat=0)
    fur(ob, lambda p, n: np.ones(3), 5000, .05, radius=.005, jitter=.6)


def snowy_window(x, z, w, h, night, curtain="#E8434F"):
    _WINDOW(x, z, w, h, night, curtain)
    snow = material("wsnow", lin("#FFFFFF"), emit=.9 if not night else .45)
    for q in np.linspace(-.5, .5, 9):
        ball((x + q * w * .96, PL.WALL - .075, z + .12), (.26, .035, .22 + .07 * math.sin(q * 11)), snow)
    r = random.Random(4)
    for _ in range(34):
        ball((x + r.uniform(-.47, .47) * w, PL.WALL - .075, z + r.uniform(.2, .97) * h), (.028, .01, .028), snow)


_WINDOW, _BUNTING = PL.window, PL.bunting


def room_christmas(night):
    PL.window = snowy_window
    PL.bunting = lambda z, cols, n: (garland(PL.WALL - .16, z), bulb_string(PL.WALL - .34, z - .06, n))
    frame, n = PL.frame, [0]

    def fr(x, z, w, h, col, art):          # a wreath and stockings hang where the pictures were
        n[0] += 1
        if n[0] == 1:
            wreath(x + .1, PL.WALL - .16, z + 1.15)
        elif n[0] == 2:
            for i, c in enumerate(("#E8434F", "#3DAA62", "#4C8FE8")):
                stocking(x - 1.95 + i * .62, z - .15, c)
    PL.frame = fr
    try:
        PL.room(night)
    finally:
        PL.window, PL.bunting, PL.frame = _WINDOW, _BUNTING, frame


def room_newyear(night):
    def deco(z, cols, n):
        _BUNTING(z, ["#FFC93C", "#FFFFFF", "#4FA3FF", "#FF8FD0"], n)
        for i, x in enumerate(np.arange(-8, 8.1, .8)):      # stars on threads
            d = .55 + .5 * (i % 3)
            rod([(x, PL.WALL - .5, z + 1.6), (x, PL.WALL - .5, z - d + .2)], .008, "#FFFFFF")
            star_art(x, PL.WALL - .5, z - d, .20, ["#FFC93C", "#FFE79A"][i % 2])
    PL.bunting = deco
    try:
        PL.room(night)
    finally:
        PL.bunting = _BUNTING


def room_birthday(night):
    """Two strings of bright flags, hanging paper balls, and bunches of balloons in the corners."""
    def deco(z, cols, n):
        _BUNTING(z, ["#FF6B8F", "#FFC93C", "#5CC7B8", "#7CB8FF", "#B58CFF"], n)
        _BUNTING(z - .75, ["#7CB8FF", "#B58CFF", "#FF6B8F", "#FFC93C", "#5CC7B8"], n)
        for i, x in enumerate(np.arange(-7.6, 7.7, 1.9)):
            d = .35 + .35 * (i % 2)
            rod([(x, PL.WALL - .6, z + 1.6), (x, PL.WALL - .6, z - d)], .008, "#FFFFFF")
            ball((x, PL.WALL - .6, z - d - .22), .24, mat(["#FF8FB8", "#FFD84F", "#8FD0FF"][i % 3], rough=.8, sheen=.4))
        for x0, s in ((-3.55, 1), (3.75, -1)):
            for i, (dx, dz) in enumerate(((0, 0), (.62, .28), (.22, .82), (-.45, .62))):
                c = [(x0 + s * dx, PL.WALL - .75 + .05 * i, 4.35 + dz)][0]
                rod([(x0, PL.WALL - .7, 1.6), ((x0 + c[0]) / 2, PL.WALL - .7, 3.0), (c[0], c[1], c[2] - .4)], .008, "#FFFFFF")
                ball(c, (.36, .36, .43), mat(["#FF6B8F", "#FFC93C", "#5FB2FF", "#7BD389"][i], rough=.12, coat=.8, sss=.2))
    PL.bunting = deco
    try:
        PL.room(night)
    finally:
        PL.bunting = _BUNTING


def _snow_ground():
    N = 200
    v = [Vector(((j / N - .5) * 34, -4.5 + (i / N) ** 1.3 * 27, 0)) for i in range(N + 1) for j in range(N + 1)]
    for q in v:
        q.z = PL.gz(q.x, q.y) + (.06 * noise.noise(q * .9) if q.y > .6 else 0)
    me = mesh_from(v, [[i * (N + 1) + j, i * (N + 1) + j + 1, (i + 1) * (N + 1) + j + 1, (i + 1) * (N + 1) + j] for i in range(N) for j in range(N)])
    paint(me, lambda p, n: mix(lin("#F4F9FF"), lin("#D9E8FA"), .5 + .5 * noise.noise(p * .6)))
    put(me, material("snow", attr=True, rough=.75, sss=.25))


def fir(x, y, s, seed):
    z = PL.gz(x, y)
    rod([(x, y, z - .1), (x, y, z + .9 * s)], .16 * s, "#7A4E30")
    for i, (r, z0, h) in enumerate(TIERS):
        n, m, v = 14, 60, []
        for a_ in range(n + 1):
            k = a_ / n
            for a in np.linspace(0, 2 * math.pi, m, False):
                w = 1 + .08 * math.sin(a * 8 + seed + i) * (1 - k)
                rr = (r * (1 - k) ** .86 * w + .02) * s
                v.append(Vector((x + math.cos(a) * rr, y + math.sin(a) * rr, z + (z0 + h * k - .12 * math.cos(a * 8 + seed + i) * (1 - k) ** 3) * s)))
        me = mesh_from(v, [[b * m + j, b * m + (j + 1) % m, (b + 1) * m + (j + 1) % m, (b + 1) * m + j] for b in range(n) for j in range(m)])

        def col(p, q, z0=z0, h=h):
            k = ((p.z - z) / s - z0) / h
            return mix(lin("#2C7F55"), lin("#F6FBFF"), smooth(-.25, .25, noise.noise(p * 2.6 / s ** .5) + .55 * k - .12))
        paint(me, col)
        ob = put(me, material("fir", attr=True, rough=.85))
        fur(ob, col, int(6500 * min(1.4, s)), .13 * s ** .5, comb=(0, 0, -.5), radius=.011)


def meadow_christmas(night):
    _snow_ground()
    for i, (x, y, s) in enumerate(((-3.3, 4.2, 1.25), (3.7, 5.0, 1.45), (-6.2, 6.5, 1.5), (6.9, 6.6, 1.4), (-1.0, 9.5, 1.3), (1.6, 11.0, 1.5), (-9, 9, 1.6), (10, 9.5, 1.5), (-4.4, 11.5, 1.6), (5.2, 12, 1.7))):
        fir(x, y, s, i)
    white = material("sn", lin("#FAFDFF"), rough=.8, sss=.3)
    e = empty("man", (2.55, 2.6, PL.gz(2.55, 2.6)))      # a little snowman at the side
    e.scale = (.62,) * 3
    for z, r in ((.62, .72), (1.62, .52), (2.40, .40)):
        ball((0, 0, z), (r, r, r * .94), white, e)
    for s in (-1, 1):
        ball((s * .14, -.36, 2.50), .05, "#20242E", e)
        rod([(s * .45, 0, 1.75), (s * .85, -.05, 2.05), (s * 1.05, -.05, 2.02)], .035, "#7A4E30", e)
    lathe([(.075, 0), (.05, .22), (0, .42)], "#FF8A2A", (0, -.36, 2.40), (math.pi / 2, 0, 0), e)
    for a in np.linspace(-.7, .7, 6):
        ball((math.sin(a) * .2, -.35, 2.27 - .05 * math.cos(a * 2)), .025, "#20242E", e)
    for z in (1.45, 1.70):
        ball((0, -.52, z), .05, "#20242E", e)
    rod([(math.cos(a) * .42, math.sin(a) * .42, 2.05) for a in np.linspace(0, 2 * math.pi, 30)], .10, "#E8434F", e)
    box((.22, -.42, 1.55), (.18, .08, .5), "#E8434F", .03, (0, -.15, 0), e)
    for x, y, r in ((-2.6, 2.6, .55), (-2.0, 3.0, .4), (3.7, 3.2, .5), (-4.8, 3.2, .7), (5.0, 3.6, .7)):
        ball((x, y, PL.gz(x, y) + r * .2), (r, r * .8, r * .6), white)
    for i, x in enumerate(np.linspace(-13, 13, 20)):      # snowy hills behind
        ball((x, 15 + (i % 3), PL.gz(x, 15) - .4), (2.2, 1.4, 1.5 + .5 * (i % 4)), white)


def shoot_place(name, night, out, px, spp):
    kind, fest = name.split("_")
    f = {"room_christmas": room_christmas, "room_newyear": room_newyear, "room_birthday": room_birthday, "meadow_christmas": meadow_christmas}[name]
    where = PL.OUT if kind in PL.OUT else PL.IN
    old, where[kind] = where[kind], f
    PL.FAR.update({kind: PL.FAR["snow"]} if name == "meadow_christmas" else {})
    try:
        PL.shoot(kind, night, out, px, spp)
        d = "night" if night else "day"
        os.replace(os.path.join(out, "%s_%s.jpg" % (kind, d)), os.path.join(out, "place_%s_%s.jpg" % (name, d)))
    finally:
        where[kind] = old


if __name__ == "__main__":
    arg = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    if "_day" in sys.argv[2] or "_night" in sys.argv[2]:
        for n in sys.argv[2].split(","):
            name, when = n.rsplit("_", 1)
            shoot_place(name, when == "night", out, arg("--px", 3200), arg("--spp", 40))
            print("DONE", n, flush=True)
        sys.exit()
    P3.PROPS.update(PROPS)
    for n in PROPS if sys.argv[2] == "all" else sys.argv[2].split(","):
        at = P3.shoot(n, out)
        path = os.path.join(out, "festive.json")
        meta = json.load(open(path)) if os.path.exists(path) else {}
        meta[n] = at
        json.dump(meta, open(path, "w"))
        print("DONE", n, flush=True)
