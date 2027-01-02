"""Film light, film lens and life in the air for the stories in full 3D (story3d.py), and the last polish of each picture (join.py).

light(out, night)   one warm sun or window that shapes the friends, a golden edge from behind, soft light everywhere else
lens(cam, far)      the friends are sharp, what is far behind them melts away softly
Air(kind, night)    petals outdoors, little golden lights indoors, fireflies at night: they float while the story goes on
polish(picture)     deeper colours, warm highlights with a soft glow, a slightly darker rim (needs OpenCV only)
"""
import math
import random

OPEN = .038          # how wide the lens is open, in metres: more = the background gets softer


def light(out, night):
    from places import lamp, world
    if out and night:
        world("#5064C4", "#6858A6", .62)
        lamp("SUN", (6, 5, 8), (0, 0, 0), .10, 2.6, "#A9BCFF")
        lamp("SUN", (-3, -9, 5), (0, 0, .5), .5, 1.2, "#FFD9A8")
    elif out:
        world("#A9D3FF", "#FFE7C2", .62)
        lamp("SUN", (-6.5, -5.5, 6.0), (0, 0, .4), .05, 3.9, "#FFDFAE")
        lamp("SUN", (5.5, 7.0, 5.0), (0, 0, .6), .06, 3.6, "#FFC98A")
        lamp("SUN", (3.0, -9, 2.4), (0, 0, 1), .9, 1.25, "#FFF4E8")      # from our side, so the faces are never dark
    elif night:
        world("#4C4F9C", "#5A4A7C", .26)
        lamp("AREA", (-3.8, -4.2, 5.4), (0, 0, 1.1), 2.2, 210, "#FFC58A")
        lamp("AREA", (4.2, -4.6, 3.4), (0, .5, .9), 3.5, 160, "#C9BEFF")
        lamp("AREA", (3.0, 2.7, 4.6), (0, 0, 1.3), 1.0, 260, "#FFC27A")
        lamp("AREA", (-3.2, 2.7, 4.2), (0, 0, 1.3), 1.0, 130, "#B9B4FF")
        lamp("SUN", (-1.0, -9, 2.2), (0, 0, 1.2), .9, .40, "#FFE3C8")
    else:
        world("#CFE0FF", "#F3EDFF", .34)
        lamp("AREA", (-4.4, -3.2, 5.6), (0, .3, 1.0), 1.3, 560, "#FFF2E0")
        lamp("AREA", (4.2, -4.6, 3.4), (0, .5, .9), 3.0, 230, "#F1F0FF")
        lamp("AREA", (3.0, 2.6, 4.8), (0, 0, 1.3), 1.1, 300, "#FFD09A")
        lamp("AREA", (-3.2, 2.7, 4.2), (0, 0, 1.3), 1.0, 260, "#FFDDB0")
        lamp("SUN", (-1.0, -9, 2.2), (0, 0, 1.2), .9, 1.45, "#FFF8F2")      # from our side, so no face is ever grey


def lens(cam, far, wide=OPEN):
    d = cam.data
    d.dof.use_dof = True
    d.dof.focus_distance = far
    d.dof.aperture_fstop = d.lens / 1000 / wide
    d.dof.aperture_blades = 0


class Air:
    def __init__(self, out, night, wall=4.0, snow=False, some=1.):
        from places import lamp, rod
        from toon3d import blob, empty, lin, link, material, mesh_from
        from mathutils import Vector
        import bpy
        self.things, self.out = [], out
        rnd = random.Random(8)
        if out and not night:
            mats = [material("petal%d" % i, lin(c), rough=.6, sss=.4, emit=.18) for i, c in enumerate(("#FFFFFF",) * 4 if snow else ("#FF9DBB", "#FFC4D4", "#FFFFFF", "#FF7FA0"))]
            v = [Vector((.055 * math.cos(a) * (1 - .25 * (math.sin(a) > .8)), .034 * math.sin(a), .022 * math.cos(a) ** 2)) for a in [k / 10 * 2 * math.pi for k in range(10)]]
            shapes = []
            for m in mats:
                me = mesh_from(v, [list(range(10))])
                me.materials.append(m)
                shapes.append(me)
            for i in range(int(120 * some)):
                ob = link(bpy.data.objects.new("petal", rnd.choice(shapes)))
                y = rnd.uniform(1.0, 7)      # (behind the friends, never across a face)
                ob.scale = (rnd.uniform(1.2, 2.2),) * 3
                self.things.append((ob, rnd.uniform(-.42, .42) * (y + 11), y, rnd.uniform(0, 7), rnd.uniform(.35, .7), rnd.uniform(0, 6.3)))
        elif not out:      # a string of warm little lights along the wall
            bulb = material("fairy", lin("#FFC66B"), emit=16. if night else 9.)
            pts = [(x / 10, wall - .13, 6.15 - .42 * (1 - ((x / 10 % 3.2 - 1.6) / 1.6) ** 2)) for x in range(-84, 85, 2)]
            rod(pts, .012, "#7A5A3C")
            for x, y, z in pts[::2]:
                b = blob("bulb", [((0, 0, 0), (.045,) * 3)], bulb)
                b.location = (x, y - .05, z - .05)
            for x in (-3.2, 0, 3.2):
                lamp("POINT", (x, wall - .5, 5.6), (0, 0, 0), .3, 60 if night else 34, "#FFC27A")
            mote = material("mote", lin("#FFE2A8"), emit=5.)
            for i in range(16):
                b = blob("mote", [((0, 0, 0), (.012,) * 3)], mote)
                y = rnd.uniform(-1.5, 3)
                self.things.append((b, rnd.uniform(-.3, .3) * (y + 9), y, rnd.uniform(0, 7), -.05, rnd.uniform(0, 6.3)))
        for q in self.things:
            q[0].visible_shadow = q[0].visible_diffuse = False

    def move(self, t):
        for ob, x, y, z, fall, p in self.things:
            h = (z - fall * t) % 7.
            ob.location = (x + .35 * math.sin(t * .9 + p) + (.25 * t % 1.) * 0, y, .1 + h)
            ob.rotation_euler = (t * 1.3 + p, math.sin(t + p), t * .8 + 2 * p)


def polish(im):
    import cv2
    import numpy as np
    h, w = im.shape[:2]
    # glow: lamps and bright edges shine a little into their surroundings (at a quarter of the size, quick)
    small = cv2.resize(im, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    lum = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hot = cv2.merge([cv2.multiply(c, cv2.subtract(lum, 230), scale=1 / 25) for c in cv2.split(small)])
    hot = cv2.addWeighted(cv2.GaussianBlur(hot, (0, 0), w / 260), .22, cv2.GaussianBlur(hot, (0, 0), w / 70), .16, 0)
    im = cv2.add(im, cv2.resize(cv2.multiply(hot, (.6, .85, 1., 0)), (w, h), interpolation=cv2.INTER_LINEAR))
    # richer colours, deeper shadows, warm lights
    k, grey = 1.14, np.array([.114, .587, .299])
    im = cv2.transform(im, np.eye(3) * k + (1 - k) * grey)
    x = np.arange(256) / 255
    s = x + .22 * (x * x * (3 - 2 * x) - x) - .10 * x * (1 - x)
    im = cv2.LUT(im, np.stack([np.clip(255 * (s - g * x * (1 - x)), 0, 255) for g in (.05, .0, -.04)], 1).astype(np.uint8)[None])
    if polish.rim is None or polish.rim.shape[:2] != (h, w):
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.hypot((xx / w - .5) * 1.1, yy / h - .52)
        polish.rim = np.repeat((255 * (1 - .30 * np.clip((r - .36) / .42, 0, 1) ** 1.6)).astype(np.uint8)[..., None], 3, 2)
    return cv2.multiply(im, polish.rim, scale=1 / 255)


polish.rim = None
