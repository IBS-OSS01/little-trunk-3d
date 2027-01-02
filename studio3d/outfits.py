"""Clothes for the friends: a friend called "gapu-pyjamas" is Gapu in his nightsuit (cast3d.py takes the name apart).

pyjamas   a nightsuit: top with collar and buttons, long sleeves, long legs, soft cuffs
sport     a shirt with short sleeves and a star, and shorts
school    the friend's own clothes with a school bag on the back

The clothes are real, slightly wider shapes round the body, the arms and the legs, so they move with them."""
import math

import bpy
import numpy as np
from mathutils import Vector

from toon3d import blob, empty, lin, link, material, mesh_from, mix, paint, smooth, tube

KINDS = ("pyjamas", "sport", "school")
ONE = np.ones(3)
# (cloth, dots, collar and cuffs). Gapu's nightsuit is blue with white polka dots: Sandeep's choice, so keep it
PYJAMAS = {"gapu": ("#2459D6", "#FFFFFF", "#FFFFFF"), "pinku": ("#9B7BE8", "#FFF3B0", "#FFF3B0"), "moti": ("#3FAE8C", "#FFFFFF", "#FFFFFF"),
           "chiku": ("#F2C230", "#FFFFFF", "#FFFFFF"), "mikku": ("#F0728F", "#FFFFFF", "#FFFFFF")}
SPORT = {"gapu": ("#FFC92E", "#E8432F"), "pinku": ("#5CC7F2", "#FFFFFF"), "moti": ("#E8432F", "#2F62C9"), "chiku": ("#3D8BFF", "#FFFFFF"),
         "mikku": ("#6CCB6A", "#2F62C9")}
BAG = {"gapu": ("#E8432F", "#FFC92E"), "pinku": ("#9B7BE8", "#FFD449"), "moti": ("#3D8BFF", "#FFC92E"), "chiku": ("#2FA84F", "#FFC92E"),
       "mikku": ("#FF9F43", "#5FA8FF")}


def _of(table, name):
    return table.get(name) or list(table.values())[sum(map(ord, name)) % len(table)]


def dots(cloth, dot, r, step=.17, size=.046, y0=0.):
    """Even polka dots round a body, an arm or a leg that is about r thick."""
    c, d = lin(cloth), lin(dot)
    n = max(3, round(2 * math.pi * r / step))

    def f(p, _):
        v = p.z / (step * .87)
        row = math.floor(v + .5)
        u = (math.atan2(p.x, -(p.y - y0)) / (2 * math.pi) + .5) * n + .5 * (row % 2)
        dx = (u - math.floor(u) - .5) * 2 * math.pi * r / n
        return mix(c, d, smooth(size + .007, size - .007, math.hypot(dx, (v - row) * step * .87)))
    return f


def ring(name, r, z, fat, col, parent, sy=1., at=(0, 0), tip=0.):
    """A soft cuff or collar."""
    n = 40
    pts = [(at[0] + math.sin(a) * r, at[1] - math.cos(a) * r * sy, z + tip * math.cos(a)) for a in np.linspace(0, 2 * math.pi, n + 1)]
    return tube(name, pts, [fat] * (n + 1), col, parent, res=5)


def cloth(friend, name):
    return material("wear_%s" % name, attr=True, rough=.88, sheen=.45)


def _suit(a, top, bottom, long_, trim):
    """top, bottom: colour functions for the shirt and the trousers; long_: sleeves and legs down to the hands and feet."""
    m, fuzz = cloth(a, "suit"), .016 if a.furry else 0.
    k = .026 + fuzz
    split = .40      # where the trousers begin
    body = lambda p, n: bottom(p, n) if p.z < split else top(p, n) * (1 - .35 * smooth(.035, .0, p.z - split))
    blob("w_body", [((0, .02, .52), (.40 + k, .35 + k, .42 + k)), ((0, .01, .80), (.29 + k, .26 + k, .26 + k * .6))], m, body, a.hips, voxel=.0095, iters=14)
    for i, sx in enumerate((-1, 1)):
        if long_:
            leg = [((sx * .21, 0, .235), (.165 + k, .17 + k, .185 + k)), ((sx * .218, -.02, .15), (.165 + k * .8, .175 + k * .8, .05 + k))]
            arm = [((0, 0, -.06), (.115 + k, .115 + k, .15 + k)), ((0, 0, -.22), (.118 + k, .118 + k, .17 + k)), ((0, 0, -.33), (.122 + k, .122 + k, .05 + k))]
        else:
            leg = [((sx * .21, 0, .285), (.165 + k, .17 + k, .15 + k)), ((sx * .213, 0, .23), (.172 + k, .177 + k, .03 + k))]
            arm = [((0, 0, -.06), (.115 + k, .115 + k, .15 + k)), ((0, 0, -.14), (.125 + k, .125 + k, .08 + k))]
        shift = lambda f, x: (lambda p, n: f(Vector((p.x - x, p.y, p.z)), n))
        blob("w_leg", leg, m, shift(a._w_leg, sx * .21), a.root, voxel=.0095, iters=8)
        blob("w_arm", arm, m, a._w_arm, a.arms[i], voxel=.0085, iters=8)
        if trim is not None:
            t = material("wear_trim%s" % trim, lin(trim), rough=.85, sheen=.45)
            ring("w_cuff", .118 + k, -.375 if long_ else -.205, .022, t, a.arms[i])
            if long_:
                ring("w_hem", .168 + k * .9, .125, .022, t, a.root, 1.03, (sx * .218, -.02))


def pyjamas(a):
    c, d, t = _of(PYJAMAS, a.name)
    a._w_leg, a._w_arm = dots(c, d, .19), dots(c, d, .14, step=.155, size=.042)
    f = dots(c, d, .41)
    _suit(a, f, f, True, t)
    white = material("wear_trim%s" % t, lin(t), rough=.85, sheen=.45)
    # a round collar with two soft points, and three buttons
    y = -.27 - (.03 if a.furry else 0)
    ring("w_collar", .265, .955, .035, white, a.hips, .93)
    for sx in (-1, 1):
        ob = blob("w_point", [((sx * .085, y - .035, .895), (.095, .028, .058), (0, sx * .45, 0))], white, None, a.hips)
        ob.rotation_euler.x = 0
    for z in (.76, .62, .48):
        r = .365 + .045 * math.sin((z - .30) * 3.4) - .10 * max(0, z - .70) / .2
        blob("w_button", [((0, -r - (.03 if a.furry else 0), z), (.030, .016, .030))], material("w_button", lin("#FFD23F"), rough=.25, coat=.6), None, a.hips)


def sport(a):
    c, d = _of(SPORT, a.name)
    top, low = lin(c), lin(d)
    from toon3d import star_edge

    def shirt(p, n):      # a big star on the chest
        if p.y > 0:
            return top
        q = math.hypot(p.x, p.z - .64)
        lim = star_edge(math.atan2(p.x, p.z - .64), .13)
        return mix(top, ONE, smooth(lim + .01, lim - .01, q))
    a._w_leg = lambda p, n: mix(low, ONE, smooth(.022, .012, abs(math.atan2(abs(p.x), abs(p.y) + 1e-6) - 1.57) * .19)) if abs(p.x) > .05 else low
    a._w_arm = lambda p, n: top
    _suit(a, shirt, lambda p, n: low, False, "#FFFFFF")
    ring("w_neck", .262, .955, .024, material("wear_trim#FFFFFF", ONE, rough=.85, sheen=.45), a.hips, .93)


def pillow(name, at, r, mat, parent, p=.62):
    """A soft box: a ball blown up towards its corners."""
    rows, cols = 24, 48
    pw = lambda v: math.copysign(abs(v) ** p, v)
    vs, fs = [], []
    for i in range(rows + 1):
        th = math.pi * i / rows
        for j in range(cols):
            ph = 2 * math.pi * j / cols
            vs.append(Vector((at[0] + r[0] * pw(math.sin(th)) * pw(math.cos(ph)), at[1] + r[1] * pw(math.sin(th)) * pw(math.sin(ph)), at[2] + r[2] * pw(math.cos(th)))))
    for i in range(rows):
        for j in range(cols):
            k = (j + 1) % cols
            fs.append([i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j][::-1])
    ob = link(bpy.data.objects.new(name, mesh_from(vs, fs, name)))
    ob.data.shade_smooth()
    ob.data.materials.append(mat)
    ob.parent = parent
    return ob


def bag_shape(col, trim, parent):
    """A round school bag; its back lies at y = 0 and it sticks out towards +y."""
    m = material("bag" + col, lin(col), rough=.55, coat=.15, sheen=.2)
    t = material("bag" + trim, lin(trim), rough=.55, coat=.2)
    pillow("bag", (0, .15, .04), (.36, .17, .42), m, parent)
    pillow("flap", (0, .17, .27), (.375, .175, .20), m, parent)
    pillow("pocket", (0, .29, -.16), (.25, .09, .15), t, parent)
    pillow("clip", (0, .345, .10), (.045, .03, .055), t, parent)
    tube("loop", [(-.08, .12, .42), (-.07, .12, .53), (.07, .12, .53), (.08, .12, .42)], [.022] * 4, t, parent)


def school(a):
    c, t = _of(BAG, a.name)
    e = empty("w_bag", (0, .33, .60), a.hips)
    e.scale = (1.12, 1., 1.05)
    bag_shape(c, t, e)
    m = material("bag" + c, lin(c), rough=.55, coat=.15, sheen=.2)
    f = .03 if a.furry else 0.
    for sx in (-1, 1):      # straps over the shoulders and down the chest
        x = sx * .205
        pts = [(x, .30, .90), (x, .12, 1.055), (x, -.10, 1.05 + f), (x * 1.02, -.262 - f, .92), (x * 1.12, -.345 - f, .74), (x * 1.25, -.335 - f, .55), (x * 1.62, -.16, .42), (x * 1.75, .10, .42)]
        ob = tube("w_strap", pts, [.034] * 8, m, a.hips)
        blob("w_clip", [((x * 1.12, -.372 - f, .74), (.045, .018, .034))], material("gold", lin("#FFC93C"), rough=.2, coat=.6), None, a.hips)
        ob.data.bevel_resolution = 6


WEAR = {"pyjamas": pyjamas, "sport": sport, "school": school}
