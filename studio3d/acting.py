"""The old rules of hand-drawn cartoons, laid over the poses of a scene file before it is drawn (story3d.py).

The stories say where a friend stands and what the arms do. A living cartoon needs more, and it all follows from the movement
itself, so nothing here knows the story:

    wind up          before a jump the friend goes down a little, and the higher the jump, the deeper
    stretch, squash  long and thin in the air, short and round on landing, always the same amount of friend
    drag             head, ears and tail come a moment later than the body and swing on when it stops
    lean             into a run, and back when stopping
    take             a surprise goes down first and then shoots up
    talking          the whole body speaks along with the mouth, not only the lips
    moving holds     nobody stands like a doll: weight goes from one foot to the other, from pose to pose, never in step with others

Every friend gets extra numbers in each frame: st (stretch), rock (lean of the whole body), nod, cock (head to the side), flop (ears)
and sway (hips to the side, in canvas points). What a friend holds goes along. Numbers only, and the same on every computer.
"""
import math

FULL = 200.0      # canvas points of one friend of size 1
MOST = .15        # the most a friend may be stretched or squashed
LEAN = .16        # the most the whole body leans


def _clip(v, m):
    return m * math.tanh(v / m)


def _spring(goal, dt, hz, damp, start=None):
    """goal, followed by something soft that hangs on it: late, and swinging over when it stops."""
    w, x, v, out = 2 * math.pi * hz, goal[0] if start is None else start, 0.0, []
    for g in goal:
        for _ in range(4):
            v += (w * w * (g - x) - 2 * damp * w * v) * dt / 4
            x += v * dt / 4
        out.append(x)
    return out


def _smooth(v, n):
    out = []
    for i in range(len(v)):
        part = v[max(0, i - n):i + n + 1]
        out.append(sum(part) / len(part))
    return out


def _speed(v, dt):
    n = len(v)
    return [(v[min(n - 1, i + 1)] - v[max(0, i - 1)]) / dt / max(1, min(n - 1, i + 1) - max(0, i - 1)) for i in range(n)]


def _noise(seed, k):
    v = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453
    return 2 * (v - math.floor(v)) - 1


def _jumps(up, dt):
    """[(first frame, last frame, height)] of every hop; a hop that starts before the last one has landed is one of its own."""
    out, i, n = [], 1, len(up)
    while i < n:
        if up[i] > .03 and up[i] > up[i - 1]:
            a = i - 1
            while i + 1 < n and up[i + 1] >= up[i]:
                i += 1
            top = i
            while i + 1 < n and up[i + 1] < up[i]:
                i += 1
            high = up[top] - max(up[a], up[i] if i > top else 0.0)
            if high > .10 and up[a] < .5 * up[top]:
                out.append((a, i, high))
        i += 1
    return out


def _bump(v, at, rise, fall, high, dt):
    """A soft bump: up to `high` at frame `at`, `rise` seconds before it and `fall` after it."""
    for i in range(max(0, int(at - rise / dt)), min(len(v), int(at + fall / dt) + 2)):
        u = (i - at) * dt / (rise if i < at else fall)
        if abs(u) < 1:
            v[i] += high * .5 * (1 + math.cos(math.pi * u))


def _act(run, dt, seed):
    """The extra numbers for one friend over one unbroken stretch of frames."""
    n = len(run)
    k = [max(.3, q["k"] / FULL) for q in run]
    x = _smooth([q["x"] / FULL / z for q, z in zip(run, k)], 2)
    up = [q["up"] / FULL / z for q, z in zip(run, k)]
    vx, vup = _speed(x, dt), _smooth(_speed(up, dt), 1)
    ax = _smooth(_speed(vx, dt), 2)
    air = [u > .06 for u in up]
    st = [.030 * abs(v) * a for v, a in zip(vup, air)]
    extra = [0.0] * n
    for a, b, high in _jumps(up, dt):
        deep = min(.13, .05 + .16 * high)
        if not any(air[max(0, a - int(.16 / dt)):a]):      # (no time to wind up between two quick hops)
            _bump(extra, a - .05 / dt, .15, .08, -deep, dt)
        _bump(extra, b + .03 / dt, .06, .12, -.9 * deep, dt)
        _bump(extra, b + .20 / dt, .09, .14, .35 * deep, dt)
    talk, wow = [0.0] * n, [0.0] * n
    for i, q in enumerate(run):
        for name, w in q["head"]:
            talk[i] += w * {"1": .5, "2": 1.0, "3": .8}.get(name[-1], 0.0) * (not name.startswith("blink"))
            wow[i] += w * name.startswith("wow")
    for i in range(3, n):      # a surprise: down, then up
        if wow[i] > .5 >= wow[i - 1] and not any(w > .5 for w in wow[max(0, i - int(.8 / dt)):i]):
            _bump(extra, i - .02 / dt, .12, .10, -.07, dt)
            _bump(extra, i + .17 / dt, .10, .32, .10, dt)
    speaks = _smooth(talk, 3)
    loud = _smooth(talk, 10)
    still = [max(0.0, 1 - 1.6 * abs(v) - 3 * u - q["walk"]) * (not q["flying"]) for v, u, q in zip(vx, up, run)]
    still = _smooth(still, 6)
    # moving holds: every 1.2 to 2.4 seconds the friend settles in another pose
    side, cock, tip = [], [], []
    t, j, now = 0.0, 0, (0.0, 0.0, 0.0)
    until = .5 + .9 * abs(_noise(seed, 99))
    for i in range(n):
        t += dt
        if t > until:
            j += 1
            until = t + (1.2 + 1.2 * abs(_noise(seed, j))) * (.75 if loud[i] > .25 else 1.0)
            s = -1 if now[0] > 0 else 1
            now = s * (.55 + .45 * abs(_noise(seed, j + 40))), .8 * _noise(seed, j + 80), _noise(seed, j + 120)
        for a, v in zip((side, cock, tip), now):
            a.append(v)
    side, cock, tip = _spring(side, dt, 1.25, .62, 0), _spring(cock, dt, 1.7, .55, 0), _spring(tip, dt, 1.5, .6, 0)
    beat = [s * (.5 + .8 * b) for s, b in zip(speaks, loud)]
    st = [s + e + .035 * b * (1 - a) for s, e, b, a in zip(st, extra, beat, air)]
    soft = _smooth(_spring(st, dt, 5.0, .6), 1)
    rock = [.060 * v + .0022 * a + z * .045 * s for v, a, s, z in zip(vx, ax, side, still)]
    rock = _smooth(_spring(rock, dt, 2.8, .6), 2)
    late = _spring(rock, dt, 2.3, .38)      # the head comes after the body
    nod_goal = [.050 * v + .16 * b + .05 * z * q + 1.2 * min(0.0, e) for v, b, q, z, e in zip(vup, beat, tip, still, extra)]
    nod = _smooth(_spring(nod_goal, dt, 3.2, .5), 1)
    flop_goal = [-.10 * v - 1.1 * e for v, e in zip(vup, extra)]
    flop = _smooth(_spring(flop_goal, dt, 2.5, .3), 1)
    out = []
    for i in range(n):
        out.append(dict(st=round(_clip(soft[i], MOST), 4), rock=round(_clip(rock[i], LEAN), 4),
                        cock=round(_clip(.9 * (late[i] - rock[i]) + .085 * cock[i] * still[i], .16), 4), nod=round(_clip(nod[i], .20), 4),
                        flop=round(_clip(flop[i], .42), 4), sway=round(.075 * FULL * k[i] * side[i] * still[i], 2)))
    return out


def _carry(f, q):
    """What a friend holds moves with the friend."""
    fx, fy, e = f["x"], f["y"] - f["up"], f
    dx, h = (q["x"] - fx) * (1 - e["st"] / 2), (fy - q["y"]) * (1 + e["st"])
    c, s = math.cos(e["rock"]), math.sin(e["rock"])
    nx, ny = fx + e["sway"] + dx * c + h * s, fy - (h * c - dx * s)
    q["low"] += ny - q["y"]
    q["top"] += ny - q["y"]
    q["x"], q["y"], q["rot"] = nx, ny, q["rot"] + e["rock"]


def play(sc):
    """Add the acting to a scene, in place."""
    dt = 1.0 / sc["fps"]
    runs, last = {}, {}
    for i, fr in enumerate(sc["frames"]):
        for ly in fr["layers"]:
            k = ly["place"], ly["night"], ly["festive"] or ""
            for f in ly["friends"]:
                w = f["id"], k
                if last.get(w, -9) != i - 1:
                    runs.setdefault(w, []).append([])
                runs[w][-1].append(f)
                last[w] = i
    for (fid, _), parts in runs.items():
        for run in parts:
            for f, e in zip(run, _act(run, dt, sum(map(ord, fid)) % 97 + .37)):
                f.update(e)
    for fr in sc["frames"]:
        for ly in fr["layers"]:
            for q in ly["things"]:
                if q["held"] and ly["friends"]:
                    f = min(ly["friends"], key=lambda f: math.hypot(f["x"] - q["x"], .6 * (f["y"] - f["up"] - .9 * f["k"] - q["y"])))
                    _carry(f, q)
    return sc
