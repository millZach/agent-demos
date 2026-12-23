"""How the giants move. Every pose is a pure function of the animal's own time te: any te, in any order, backwards too, always the same answer. Plain numpy.
This file: how such a body moves (walks, stops, stands, grazes, feeds, listens). Who does what and when: moves.py.

    M = gait.mover(R, seed)                      R: any body with R.rig on the bone names of giant/rig.py
    a state  = M.grazing(te), M.feeding(te), M.listening(te, ...), walk.state(te): a dict of plain numbers, so two states can be blended: M.blend(a, b, te, t0, t1)
    P = M.pose(te, state, stands)                stands: gait.Stand (stays in a place, lifts a foot now and then) or gait.Stroll (walks along a gait.Way, may stop)
    P.D[bone]    4x4 that carries points of the standing pose to now, in animal space          P.place, P.size: where that space is in the world: x, y, z, heading (clockwise from +Y)
    P.soft       what is not bone: breath 0..1, belly (dx, dy, dz), gulp (place on the neck, 1 skull .. 0 chest, and height), load and spread per foot, fan L/R, grip, pull (metres the stalk leans to the animal at the lips), strip
Feet that carry do not move: they stand on places that are worked out before (Track), so nothing can slide. The old short calls feed(R, te), walk(R, te, way), graze, lift are for the clay films."""
import functools, math, sys
import numpy as np
X, Y, Z = np.eye(3); FEET = ("HL", "FL", "HR", "FR")                      # in the order in which they come down
def unit(v): v = np.asarray(v, float); return v / max(float(np.linalg.norm(v)), 1e-12)
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)
def hill(x): x = min(max(x, 0.0), 1.0); return 16 * x * x * (1 - x) * (1 - x)          # 0 at both ends, 1 in the middle, flat at both ends
def glide(x, w=.24):
    """From 0 to 1 at an even speed, with soft ends of length w: its top speed is only 1 / (1 - w) times the mean one (ease: 1.9 times). Light goes 4 m/s in this film, so nothing near us may dart."""
    x = min(max(x, 0.0), 1.0); y = min(x, 1 - x); u = min(y / w, 1.0); v = (w * (u ** 3 - u ** 4 / 2) + max(y - w, 0)) / (1 - w); return v if x <= .5 else 1 - v
def rot(axis, deg):
    a = unit(axis); c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def turn(yaw=0.0, pitch=0.0, roll=0.0): return rot(Z, -yaw) @ rot(X, pitch) @ rot(Y, roll)           # yaw to its right, nose up, right side down
def about(R, h, shift=(0, 0, 0)): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(h) - R @ np.asarray(h) + np.asarray(shift); return M
def frame(d, pole): d = unit(d); p = np.asarray(pole, float); p = unit(p - (p @ d) * d); return np.stack([d, p, np.cross(d, p)], 1)
def part(R, k):
    """The rotation R done to the share k."""
    a = math.acos(min(max((np.trace(R) - 1) / 2, -1.0), 1.0)); return np.eye(3) if a < 1e-7 else rot((R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]), math.degrees(a) * k)
@functools.lru_cache(maxsize=None)
def _chance(seed, i, n): return np.random.default_rng((seed & 0xffff, i + 100000)).random(n)
def chance(seed, i, n=1): return _chance(int(seed), int(i), n)                                    # the same numbers for the same question, always

class Keys:
    """Straight lines between keys, heard through a soft ear: at(t, wide) is the exact average around t with a triangle of half width `wide`. Two times smooth, and it only knows its own neighbourhood."""
    def __init__(s, T, V):
        s.T = np.asarray(T, float); V = np.asarray(V, float); s.one = V.ndim == 1; s.V = V[:, None] if s.one else V; d = np.diff(s.T)[:, None]; s.m = np.diff(s.V, axis=0) / d
        s.F = np.vstack([0 * s.V[:1], np.cumsum(s.V[:-1] * d + s.m * d * d / 2, 0)]); s.G = np.vstack([0 * s.V[:1], np.cumsum(s.F[:-1] * d + s.V[:-1] * d * d / 2 + s.m * d ** 3 / 6, 0)])
    def _g(s, t):
        if t <= s.T[0]: d = t - s.T[0]; return s.V[0] * d * d / 2
        if t >= s.T[-1]: d = t - s.T[-1]; return s.G[-1] + s.F[-1] * d + s.V[-1] * d * d / 2
        i = int(np.searchsorted(s.T, t, side="right")) - 1; d = t - s.T[i]; return s.G[i] + s.F[i] * d + s.V[i] * d * d / 2 + s.m[i] * d ** 3 / 6
    def at(s, t, wide=.2, late=0.0): t = t - late; v = (s._g(t + wide) - 2 * s._g(t) + s._g(t - wide)) / (wide * wide); return float(v[0]) if s.one else v
class Round(Keys):
    """Keys over one round, 0 to 1, that repeats."""
    def __init__(s, T, V): T, V = np.asarray(T, float), np.asarray(V, float); super().__init__(np.r_[T - 1, T, T + 1], np.concatenate([V, V, V]))
def wander(te, every, seed, move=.5, n=1):
    """Looks somewhere, stays, looks somewhere else: n numbers between -1 and 1, one new target about every `every` seconds."""
    i0 = math.floor(te / every); T, V = [], []
    for i in range(i0 - 2, i0 + 4): r = chance(seed, i, n + 1); t = (i + .55 * r[0]) * every; T += [t, t + move]; V += [2 * chance(seed, i - 1, n + 1)[1:] - 1, 2 * r[1:] - 1]
    return Keys(T, np.array(V)).at(te, move * .55)
def flick(te, every, seed, long=.62):
    """Now and then one or two short flaps, 0 to 1."""
    o = 0.0; i0 = math.floor(te / every)
    for i in range(i0 - 1, i0 + 2):
        r = chance(seed + 77, i, 3); t = (i + .8 * r[0]) * every; o += (.55 + .45 * r[1]) * hill((te - t) / long) + (r[2] > .45) * .7 * hill((te - t - long * .8) / long)
    return o
def breath(te, seed=0):
    """Chest, 0 empty to 1 full: 9 to 12 seconds a breath, no two alike; in quicker than out, then a rest."""
    L = 9.9 + 1.2 * chance(seed, 3)[0]; i0 = math.floor(te / L); at = lambda i: (i + .17 * (chance(seed + 5, i)[0] - .5)) * L; T, V = [], []
    for i in range(i0 - 2, i0 + 3): a, d, h = at(i), at(i + 1) - at(i), .74 + .26 * chance(seed + 6, i)[0]; T += [a, a + .33 * d, a + .41 * d, a + .80 * d]; V += [0, h, h * .97, .02]
    return Keys(T, V).at(te, .75)
class Pose:
    """The same handling as rig.Pose, without its solvers."""
    def __init__(s, rig): s.rig, s.D, s.thick, s.soft, s.place, s.size = rig, {}, 1.0, {}, (0.0, 0.0, 0.0, 0.0), 1.0
    def turn(s, name, R=None, shift=(0, 0, 0)): b = s.rig.b[name]; P = s.D[b["parent"]] if b["parent"] else np.eye(4); s.D[name] = P @ about(np.eye(3) if R is None else R, b["head"], shift); return s
    def rest(s): [s.turn(n) for n in s.rig.b if n not in s.D]; return s
    def M(s, b):
        if isinstance(b, str): return s.D[b]
        w = sum(x for _, x in b); return sum(s.D[n] * (x / w) for n, x in b)
    def at(s, b, p): M = s.M(b); return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
    def vec(s, b, *v): return unit(s.M(b)[:3, :3] @ np.asarray(v[0] if len(v) == 1 else v, float))
    def world(s, V): x, y, z, h = s.place; return np.asarray(V) * s.size @ rot(Z, -h).T + (x, y, z)
    def matrices(s, names, world=True):
        """(bones, 3, 4): standing-pose points to the world, or to animal space."""
        D = np.array([s.D[n][:3] for n in names]); x, y, z, h = s.place; A = rot(Z, -h) * s.size
        if world: D = np.einsum("ij,njk->nik", A, D); D[:, :, 3] += (x, y, z)
        return D

class Way:
    """A line over the ground. points: places it walks through (world metres); height(x, y): the ground; size: of the animal; start: metres along the line at te = 0."""
    def __init__(s, points, height=None, size=1.0, start=0.0, step=.25):
        P = np.asarray(points, float); P = np.vstack([P[0] - unit(P[1] - P[0]) * 60, P, P[-1] + unit(P[-1] - P[-2]) * 60]); Q = [P[0]]                      # carried on straight at both ends
        for a, b in zip(P[:-1], P[1:]): n = max(int(np.linalg.norm(b - a) / .05), 1); Q.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
        Q = np.vstack(Q); k = np.hanning(121); k /= k.sum(); Q = np.stack([np.convolve(np.pad(Q[:, c], 60, mode="reflect", reflect_type="odd"), k, "valid") for c in range(2)], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]      # corners walked round over 3 m
        s.u = np.arange(0, L[-1], step); q = np.stack([np.interp(s.u, L, Q[:, c]) for c in range(2)], 1); s.k = Keys(s.u, q); s.size, s.start, s.h = size, start + float(L[int(np.argmin(np.linalg.norm(Q - P[1], axis=1)))]), height or (lambda x, y: 0.0); s.known = {}
    def place(s, u): return s.k.at(u, .6)
    def at(s, u): p = s.place(u); d = s.place(u + .05) - s.place(u - .05); return p[0], p[1], math.degrees(math.atan2(d[0], d[1]))
    def floor(s, u):
        """The ground as the body feels it: evened out over a few steps."""
        if "floor" not in s.known: k = np.hanning(2 * int(round(1.7 * s.size / .1)) + 1); v = np.arange(0, s.u[-1], .1); h = np.array([float(s.h(*s.place(x))) for x in v]); s.known["floor"] = Keys(v, np.convolve(np.pad(h, len(k) // 2, mode="edge"), k / k.sum(), "valid"))
        return s.known["floor"].at(u, .25)
    def tilt(s, x, y, e=.22): return (s.h(x + e, y) - s.h(x - e, y)) / (2 * e), (s.h(x, y + e) - s.h(x, y - e)) / (2 * e)

def _round(keys): return Round(*zip(*keys))
#                 share of a step; 0 = the foot takes weight, .68 = its last toe leaves the ground, 1 = it takes weight again
HEEL = dict(F=_round([(0, 0), (.45, 0), (.60, 13), (.68, 27), (.725, 30), (.80, 19), (.88, 7), (.95, 0)]), H=_round([(0, 0), (.45, 0), (.60, 13), (.68, 30), (.745, 37), (.82, 25), (.89, 9), (.955, 0)]))      # how far the foot is rolled up over its toes
HINGE = dict(F=_round([(0, -7), (.06, 0), (.45, 0), (.60, -13), (.66, -22.5), (.70, -20), (.76, 4), (.82, 17), (.88, 13), (.95, -7)]), H=_round([(0, -7), (.06, 0), (.45, 0), (.60, -13), (.655, -22.5), (.70, -20), (.76, 4), (.82, 16), (.88, 12), (.95, -7)]))                       # toes against the foot: - bent up, + hanging
LIFT = dict(F=.15, H=.145)                                      # metres the ball of the foot is carried over the ground
BEND = 35.0                                                    # so far a lifted foot folds against the shank, not more
SPREAD = _round([(0, .15), (.10, 1), (.52, 1), (.66, .5), (.76, 0), (.93, .05)])

def lie(h, x, y, r):
    """How a sole of radius r lies on the ground there: slope (dx, dy) of the plane under it, and how uneven the rest is."""
    a = np.arange(8) * math.pi / 4; u, v = r * np.cos(a), r * np.sin(a); z = np.array([h(x + i, y + j) for i, j in zip(u, v)]); m = float(z.mean()); g = np.array((float(z @ u), float(z @ v))) * 2 / (8 * r * r); return g, float(np.abs(z - m - g[0] * u - g[1] * v).max()) + abs(h(x, y) - m)
TILT = .27                                                     # the steepest a sole lies: 15 degrees; steeper ground gives way under it
class Track:
    """Where the feet stand. lists: foot -> [(comes down, leaves, x, y, direction of the toes)] in the world; between leaving one place and coming down on the next the foot is in the air."""
    def __init__(s, lists, ground, size, press=0.0):
        s.k, s.press, s.q = size, press, {}
        for q, l in lists.items(): on, off, x, y, a = map(np.array, zip(*sorted(l))); W = np.array([(u, v, ground(u, v)) for u, v in zip(x, y)], float); g = np.array([lie(ground, u, v, .36 * size)[0] for u, v in zip(x, y)]); n = np.linalg.norm(g, axis=1)[:, None]; g = g * TILT * np.tanh(n / TILT) / np.maximum(n, 1e-9); s.q[q] = (on, off, W, np.unwrap(np.radians(a)) * 180 / np.pi, g)
    def at(s, q, te):
        """Place, direction, slope; e: where it is in a step (0 comes down, .68 leaves, 1 comes down); big: how long that step is, 0..1; load: how much it wants to carry."""
        on, off, W, a, g = s.q[q]; n = len(on); i = min(max(int(np.searchsorted(on, te, side="right")) - 1, 0), n - 1); big = lambda j: min(float(np.linalg.norm(W[j + 1, :2] - W[j, :2])) / (2.2 * s.k), 1.0) if 0 <= j < n - 1 else 1.0; T0 = (on[i] - off[i - 1]) / .32 if i else 3.1; T1 = (on[i + 1] - off[i]) / .32 if i < n - 1 else 3.1; deep = np.array((0, 0, s.press * s.k))
        if i == n - 1 or te <= off[i]:
            low = lambda x, top: top - .025 * math.log1p(math.exp((top - x) / .025)); e = max((low((te - on[i]) / T0, .38) if i else .38) + ((.30 - low((off[i] - te) / T1, .30)) if i < n - 1 else 0.0), 0.0); load = ease((te - on[i]) / (.17 * T0)) if i else 1.0          # the first part of a step counts from its landing, the last part from its leaving; however long the foot stands, they meet in the middle
            if i < n - 1: load *= ease((off[i] - te) / (.15 * T1))
            return dict(W=W[i] - deep * (ease((te - on[i]) / (.12 * T0)) if i else 1), a=a[i], g=g[i], e=e, r=0.0, big=(big(i) if i < n - 1 else 1.0) if e > .3 else big(i - 1) if i else 1.0, load=load, down=True)
        r = (te - off[i]) / (on[i + 1] - off[i]); m = glide(r); return dict(W=W[i] + (W[i + 1] - W[i]) * m - deep * (1 - ease(r / .45)), a=a[i] + (a[i + 1] - a[i]) * m, g=g[i] + (g[i + 1] - g[i]) * m, e=.68 + .32 * r, r=r, big=big(i), load=0.0, down=False)
class Stand:
    """Stays at (x, y, heading). steps: single steps [(foot, leaves, comes down, across, forwards, turned)], places measured from the standing pose; goes: the whole body moves on [(from, to, metres forwards)]."""
    walk = 0.0
    def __init__(s, M, at=(0, 0, 0), steps=(), ground=None, size=1.0, press=0.0, goes=()):
        s.M, s.x, s.k, s.goes, s.steps, s.c = M, at, size, goes, sorted(steps, key=lambda v: v[1]), 0.0; ground = ground or (lambda x, y: 0.0); x, y, h = at; A = rot(Z, -h); L = {}
        for q in FEET:
            w = lambda dx, dy, da: (*(A[:2, :2] @ (M.legs[q]["ball"][:2] + (dx, dy)) * size + (x, y)), h + da); l = [[-999.0, 999.0, *w(0, 0, 0)]]
            for f, t0, t1, dx, dy, da in s.steps:
                if f == q: l[-1][1] = t0; l.append([t1, 999.0, *w(dx, dy, da)])
            L[q] = l
        s.lists = L; s.track = Track(L, ground, size, press)
        z = {q: float(v[2][0, 2]) / size for q, v in s.track.q.items()}; s.z0 = float(np.mean(list(z.values()))) * size - press * size; s.slope = (.85 * math.degrees(math.atan2(z["FL"] + z["FR"] - z["HL"] - z["HR"], 2 * 3.3)), .4 * math.degrees(math.atan2(z["FL"] + z["HL"] - z["FR"] - z["HR"], 2 * 1.55)))      # pitch and roll
    def place(s, te): x, y, h = s.x; d = sum(m * ease((te - a) / (b - a)) for a, b, m in s.goes) * s.k; return x + d * math.sin(math.radians(h)), y + d * math.cos(math.radians(h)), s.z0, h
    def lean(s, te):
        """Before a foot leaves, the weight goes to the others: metres to the right and forwards."""
        o = np.zeros(2)
        for q, t0, t1, *_ in s.steps: d = t1 - t0; a = min(.95, .9 * d); o += ease((te - t0 + a) / a) * ease((t1 + .9 * a - te) / (1.2 * a)) * np.array((-s.M.legs[q]["sd"] * .085, -.055 if q[0] == "F" else .055))
        return o
class Stroll:
    """Walks along a way, evenly; stop = (begins to slow down, stands). phase: where in its step it is at te = 0. steps: as in Stand, after it has stopped."""
    def __init__(s, M, way, stop=None, phase=0.0, period=3.1, press=0.0, steps=(), since=-60.0, until=36.0):
        s.M, s.way, s.k, s.T, s.ph, s.stop, s.steps = M, way, way.size, period, phase, stop, sorted(steps, key=lambda v: v[1]); s.S = M.stride * s.k; s.v = s.S / period; s.end = s.v * (stop[0] + stop[1]) / 2 if stop else None; L = {}
        for q in FEET:
            l = []; n = math.floor(since / period + phase)
            while True:
                on = period * (n + M.beat[q] - phase); off = on + M.carry * period; mid = s.v * (on + off) / 2
                if stop and mid - s.end > -.42 * s.k:             # the last place of this foot: beside the others, reached with a shorter step
                    d = mid - s.end; t = stop[1] - .55; on = on if on < t else t + (on - t) * .5; l[-1][1] = min(l[-1][1], on - .80); l.append([on, 999.0, *s.spot(q, n, s.end + .33 * s.k * math.tanh(d / (.8 * s.k)))]); break
                l.append([on, off, *s.spot(q, n, mid)]); n += 1
                if on > until: break
            if stop:
                ux = way.start + s.end
                for f, t0, t1, dx, dy, da in s.steps:
                    if f == q: x, y, h = s.root(ux)[:3]; A = rot(Z, -h); l[-1][1] = t0; l.append([t1, 999.0, *(A[:2, :2] @ (M.legs[q]["ball"][:2] + (dx, dy)) * s.k + (x, y)), h + da])
            L[q] = l
        s.lists = L; s.track = Track(L, way.h, s.k, press); s.press, s.sink, s.since, s.until = press, None, since, until
    def spot(s, q, n, u):
        """The foot's place when the body is u metres past the start: front and hind feet follow the same line."""
        g, k = s.M.legs[q], s.k; r = chance(s.M.seed + ord(q[0]) * 3 + ord(q[1]), n, 3) - .5; x, y, a = s.way.at(s.way.start + u + (g["ball"][1] + (-.05 if q[0] == "F" else -.19)) * k); A = rot(Z, -a); p = A[:2, :2] @ np.array((g["ball"][0] + .05 * r[0] - .05 * g["sd"], .07 * r[1])) * k; x, y = x + p[0], y + p[1]
        if s.way.known.get("flat"): return x, y, a + 4 * g["sd"] + 5 * r[2]
        def bad(d, e): u, v = x + (A[0, 1] * d + A[0, 0] * e) * k, y + (A[1, 1] * d + A[1, 0] * e) * k; sl, un = lie(s.way.h, u, v, .36 * k); return float(sl @ sl) + 6 * (un / k) ** 2 + .22 * (d / .6) ** 2 + .22 * (e / .35) ** 2, u, v
        c = bad(0, 0); c = min([c] + [bad(d, e) for d in np.arange(-.6, .61, .1) for e in (-.2, 0, .2)]) if c[0] > .02 else c; return c[1], c[2], a + 4 * g["sd"] + 5 * r[2]              # where the ground is bad it looks for a better place, a little nearer, further or beside
    def deep(s, te):
        """On uneven ground the body sinks before a leg gets too short: metres for chest and hips, known for the whole way, smooth."""
        if s.sink is None:
            T = np.arange(s.since + 6, s.until, .1); V = np.array([s.M.short(t, s.state(t, .3, True), s) for t in T]); n = 5; V = np.array([V[max(i - n, 0):i + n + 1].max(0) for i in range(len(V))]); s.sink = Keys(T, V)
        return s.sink.at(te, .5)
    def along(s, te):
        """Metres since the start, and the speed as a share of the full one."""
        if not s.stop or te <= s.stop[0]: return s.v * te, 1.0
        D = s.stop[1] - s.stop[0]; x = min((te - s.stop[0]) / D, 1.0); return s.v * (s.stop[0] + D * (x - (x ** 6 - 3 * x ** 5 + 2.5 * x ** 4))), 1 - ease(x)
    def root(s, u):
        """Middle of the body, its heading, and how far chest and hips are turned against it."""
        a, b = s.way.at(u + 1.8 * s.k), s.way.at(u - 1.8 * s.k); h = math.degrees(math.atan2(a[0] - b[0], a[1] - b[1])); w = lambda v: (v - h + 180) % 360 - 180; return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, h, w(a[2]), w(b[2])
    def place(s, te): u = s.way.start + s.along(te)[0]; x, y, h, _, _ = s.root(u); return x, y, (s.way.floor(u + 1.7 * s.k) + s.way.floor(u - 1.9 * s.k)) / 2 - s.press * s.k, h
    walk = property(lambda s: 1.0); c = 0.0; slope = (0.0, 0.0)
    def lean(s, te): return Stand.lean(s, te) if s.stop else np.zeros(2)
    def state(s, te, low=0.0, bare=False):
        """low: how low it carries its head, 0 high .. 1 about three metres above the ground."""
        M = s.M; w = 2 * math.pi; c = te / s.T + s.ph; d, A = s.along(te); u = s.way.start + d; _, _, h, tf, th = s.root(u); f, b = M.bob(c) * A; l, l2 = M.bob(c - .055) * A, M.bob(c - .05) * A; zf, zh = s.way.floor(u + 1.7 * s.k), s.way.floor(u - 1.9 * s.k); surge = .030 * math.sin(2 * w * (c - .10)) * A; g = wander(te, 4.6, M.seed + 5, .9, 2); bend = lambda v: 16 * math.tanh(v / 24); tn = (s.way.at(u + 4.6 * s.k)[2] - h + 180) % 360 - 180; tn = 34 * math.tanh(tn / 50); st = 1 - A; x = st * (.045 * math.sin(te * .66 + M.seed) + .02 * math.sin(te * 1.27)); mean, late = (f + b) / 2, (l2[0] + l2[1]) / 2
        hi = M.poll + (.35 * l[0, 0] - .02 * l[1, 0] + .10 * g[0], .52 * A + .10 * st + .045 * A * math.sin(2 * w * (c - .02)), -.62 * A - .15 * st + .30 * l[0, 1] + .10 * g[1]); lo = np.array((.45 * l[0, 0] + .25 * g[0], 5.45 + .06 * A * math.sin(2 * w * (c - .04)), 3.05 + .4 * l[0, 1] + .16 * g[1])); p = M.swing(hi, lo, low); q = M.J[0]; r = p - q; t = math.radians(tn); p = q + (r[0] * math.cos(t) + r[1] * math.sin(t), r[1] * math.cos(t) - r[0] * math.sin(t), r[2])
        df, dh = (0.0, 0.0) if bare else s.deep(te)
        return dict(body=np.array((mean[0] + x, surge, mean[1] - .12 * A - .03 * st - (df + dh) / 2)), pitch=math.degrees(math.atan2((zf - zh) / s.k, 3.6)) * .85 + math.degrees((f[1] - b[1] + dh - df) / M.long) - 1.2 * low, fore=np.array((f[2] + bend(tf), .5 * A * math.sin(2 * w * (c - .2)) - 1.5 * low, f[3] + 9 * x)), hind=np.array((b[2] + bend(th), -.6 * A * math.sin(2 * w * (c - .2)), b[3] + 7 * x)), hips=.0, poll=p, look=np.array((1.15 * tn + 9 * g[0], (-21 * (1 - low) - 34 * low) + 1.3 * A * math.sin(2 * w * (c - .08)) + 3.5 * g[1], 1.2 * A * math.cos(w * (c - .3)))),
                    jaw=np.array((1.0 + .6 * math.sin(te * .9), 0.0)), lips=np.array((.05 + .04 * math.sin(te * .6), 0.0, .30 * A * math.sin(2 * w * (c - .16)))), blade=0.0, ears=np.zeros(2), eye=np.zeros(2), calm=0.0, chew=0.0, gulp=np.zeros(2), belly=np.array((1.75 * late[0] - mean[0], .6 * surge, 1.9 * late[1] - mean[1])), hold=0.0, pull=0.0, strip=None, step=A, tail=-14 * b[0])

LONG = ((.10, .22, .02), (.55, .75, .03), (1.05, 1.15, .02))                       # how the three parts of a lobe turn when it feels for something: forwards, up, out
HOLD = ((.27, .95, -.08), (.27, .90, -.28), (-.52, .82, -.22))                     # and where they point when they hold: across, forwards, up
class Mover:
    stride, period, carry = 2.85, 3.1, .58                      # metres of its own size, seconds, share of a step a foot stays on the ground: 1.3 footfalls a second. A lifted foot travels at (speed of the body) / (1 - carry): it has to stay well under 4 m/s, the light of this film
    beat = dict(HL=0.0, FL=.23, HR=.5, FR=.73)
    def __init__(s, R, seed=1):
        s.rig = getattr(R, "rig", R); b = s.rig.b; s.seed = seed; s.neck = [n for n in b if n.startswith("neck")]; s.tail = [n for n in b if n.startswith("tail")]; s.legs = {}
        for q in FEET:
            h, k, a = b["up" + q]["head"], b["lo" + q]["head"], b["lo" + q]["tail"]; e = a - h; s.legs[q] = dict(h=h, k=k, a=a, pole=unit((k - h) - e * ((k - h) @ e) / (e @ e)), ball=np.array(b["foot" + q]["tail"], float), tip=float(np.linalg.norm(np.array(b["toes" + q]["tail"]) - b["foot" + q]["tail"])), sd=float(np.sign(h[0])), L=(np.linalg.norm(k - h), np.linalg.norm(a - k)), up="chest" if q[0] == "F" else "loin")
        s.J = np.array([b[n]["head"] for n in s.neck] + [b[s.neck[-1]]["tail"]]); s.seg = np.linalg.norm(np.diff(s.J, axis=0), axis=1); s.t = np.r_[0, np.cumsum(s.seg)] / s.seg.sum(); s.poll = b["head"]["head"]; s.F = unit(b["head"]["tail"] - s.poll); s.U = np.cross(X, s.F); s.long = s.legs["FL"]["h"][1] - s.legs["HL"]["h"][1]
        s.e0, s.e1 = unit(s.J[1] - s.J[0]), unit(s.J[-1] - s.J[-2]); s.own = 0 * s.J; s.own = s.J - s.rod(s.J[0], s.e0, s.J[-1], s.e1)
        g = getattr(sys.modules.get(type(R).__module__), "GRIP", (0, 1.57, -.12)); s.lip = s.poll + X * g[0] + s.F * g[1] + s.U * g[2]      # where the closed lips hold (reacher.GRIP: across, along the muzzle, up)
        lips = [(q, [b[f"lip{q}{i}"]["head"] for i in (1, 2, 3)] + [b[f"lip{q}3"]["tail"]]) for q in "LR"] if "lipL1" in b else []; s.lobes = {q: (np.array(j), np.linalg.norm(np.diff(j, axis=0), axis=1)) for q, j in lips}
    # ------------------------------------------------------------ parts of a pose
    def trunk(s, P, shift, pitch=0.0, fore=(0, 0, 0), hind=(0, 0, 0), hips=0.0):
        """fore and hind: yaw, pitch, roll of chest and hips; the middle of the body goes half way between them. hips: metres the hips alone lean to the right."""
        f, h = np.asarray(fore, float), np.asarray(hind, float) + (-57.3 * hips / s.long, 0, 75 * hips); m = (f + h) / 2; shift = np.asarray(shift, float) + (.55 * hips, 0, -.16 * abs(hips) ** 1.5); P.turn("root", turn(m[0], m[1] + pitch, m[2]), shift); P.turn("loin", turn(*(h - m))); P.turn("chest", turn(*(f - m)))
    def leg(s, P, q, ball, R, heel, toes, blade=(0.0, 0.0), free=0.0):
        """ball: where the ball of the foot is; R: how the ground turns it; heel, toes: degrees; blade: metres the shoulder glides forwards and up; free 0..1: the foot is in the air, there it folds against the shank no more than BEND."""
        g = s.legs[q]; hinge, want = toes - heel, heel; T = np.eye(4); T[:3, 3] = -g["ball"]; put = lambda A: np.block([[A, np.asarray(ball, float)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) @ T; up = P.D[g["up"]]
        if q[0] == "F": c = s.rig.b["blade" + q[1]]["head"]; up = P.D["blade" + q[1]] = up @ about(rot(X, math.degrees(blade[0] / (c[2] - g["h"][2]))), c, (0, 0, blade[1]))
        L1, L2 = g["L"]; h = up[:3, :3] @ g["h"] + up[:3, 3]; far = lambda v: float(np.linalg.norm(np.asarray(ball) + R @ rot(X, -v) @ (g["a"] - g["ball"]) - h)) / (L1 + L2); r = far(heel); P.soft.setdefault("wish", {})[q] = r
        soft = lambda v, top, w: w * math.log1p(math.exp(min((v - top) / w, 60)))              # 0 below top, then more and more
        def shank(a):
            """Turn of the lower leg when the ankle is at a."""
            d = a - h; L = min(float(np.linalg.norm(d)), (L1 + L2) * .985); c = (L1 * L1 + L * L - L2 * L2) / (2 * L1 * L); A = frame(d, up[:3, :3] @ g["pole"]); k = h + L1 * (c * A[:, 0] + math.sqrt(max(1 - c * c, 0)) * A[:, 1]); return frame(a - k, A[:, 1]) @ frame(g["a"] - g["k"], g["pole"]).T
        Q = shank(np.asarray(ball) + R @ (g["a"] - g["ball"])).T @ R; heel -= soft(heel, max(BEND - 3 + math.degrees(math.atan2(-Q[1, 2], Q[2, 2])), 0), 2.0)              # the heel only comes up as far as the ankle can bend
        a0 = np.asarray(ball) + R @ rot(X, -heel) @ (g["a"] - g["ball"]); heel += 190 * soft(r, .95, .012) * min(max(-(unit(a0 - h) @ (R @ rot(X, -heel) @ np.cross(-X, g["a"] - g["ball"]))) / .6, 0), 1.2)              # a leg that would reach too far first rolls its foot up,
        a0 = np.asarray(ball) + R @ rot(X, -heel) @ (g["a"] - g["ball"]); r = float(np.linalg.norm(a0 - h)) / (L1 + L2); h = h + unit(a0 - h) * soft(r, .965, .012) * (L1 + L2)                                              # then the joint above gives way a little
        P.D["foot" + q] = put(R @ rot(X, -heel)); P.D["toes" + q] = put(R @ rot(X, -toes)); a = P.at("foot" + q, g["a"]); d = a - h; L = float(np.linalg.norm(d)); P.soft.setdefault("reach", {})[q] = L / (L1 + L2); L = min(L, (L1 + L2) * .9999); c = (L1 * L1 + L * L - L2 * L2) / (2 * L1 * L); A = frame(d, up[:3, :3] @ g["pole"]); k = h + L1 * (c * A[:, 0] + math.sqrt(max(1 - c * c, 0)) * A[:, 1])
        for n, x0, x1, y0, y1 in (("up" + q, g["h"], g["k"], h, k), ("lo" + q, g["k"], g["a"], k, a)): B = frame(y1 - y0, A[:, 1]) @ frame(x1 - x0, g["pole"]).T; M = np.eye(4); M[:3, :3] = B; M[:3, 3] = y0 - B @ x0; P.D[n] = M
        if free > 0:
            F = R @ rot(X, -heel); Q = B.T @ F; al = -math.degrees(math.atan2(-Q[1, 2], Q[2, 2])); top = BEND - 7; F = F @ rot(X, free * (al - math.copysign(top + 7 * math.tanh((abs(al) - top) / 7), al))) if abs(al) > top else F; M = np.eye(4); M[:3, :3] = F; M[:3, 3] = a - F @ g["a"]; P.D["foot" + q] = M; b = F @ g["ball"] + M[:3, 3]; T = np.eye(4); T[:3, :3] = F @ rot(X, -hinge - (1 - free) * (want - heel)); T[:3, 3] = b - T[:3, :3] @ g["ball"]; P.D["toes" + q] = T
    def rod(s, p0, e0, p1, e1, n=48):
        """The line of the neck from chest to skull: starts between where the chest points and where the skull is, comes in like a bent rod, turned a little by the skull; as long as the neck."""
        d = p1 - p0; D = float(np.linalg.norm(d)); u = d / D; v0 = s.seg.sum() / D - 1; v0 = .5 + .42 * ease((v0 - .02) / .26); a = unit(e0 * v0 + u * (1 - v0)); b = unit((2 * (a @ u) * u - a) * .75 + e1 * .25); L = s.seg.sum(); v = np.linspace(0, 1, n + 1)[:, None]; A = p0 + d * (v * v * (3 - 2 * v)); B = a * (v * (1 - v) ** 2) - b * (v * v * (1 - v)); lo, hi = .02 * D, 6.0 * D
        for _ in range(34):
            m = (lo + hi) / 2; q = A + m * B; g = float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()) / L - 1 + .035 * (m / D - 1); lo, hi = (lo, m) if g > 0 else (m, hi)
        q = A + lo * B; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return np.stack([np.interp(s.t * l[-1], l, q[:, c]) for c in range(3)], 1)
    def look(s, yaw, pitch, roll=0.0):
        """The head's turn for a muzzle that points `yaw` to its right and `pitch` above level."""
        return turn(yaw, pitch - math.degrees(math.asin(s.F[2]))) @ rot(s.F, roll)
    def head(s, P, poll, R, jaw=(0.0, 0.0), lips=(0.0, 0.0), follow=.6):
        """The back of the skull at `poll`, turned by R; the neck follows between chest and skull, its bones keep their length. jaw: degrees open and to the side. lips: stretched out to feel 0..1, closed round a stalk 0..1, working -1..1."""
        C = P.D["chest"]; Rc = C[:3, :3]; Rt = part(R @ Rc.T, follow) @ Rc; w = s.t * s.t * (3 - 2 * s.t); p0 = Rc @ s.J[0] + C[:3, 3]; J = s.rod(p0, Rc @ s.e0, np.asarray(poll, float), R @ s.e1); st = float(np.linalg.norm(np.diff(J, axis=0), axis=1).sum()) / s.seg.sum(); P.thick = st ** -.5; P.soft["stretch"] = st
        J = J + np.array([(Rc @ d) * (1 - v) + (R @ d) * v for d, v in zip(s.own, w)])
        for i, n in enumerate(s.neck):
            x0, d0, d = s.J[i], s.J[i + 1] - s.J[i], J[i + 1] - J[i]; v = (w[i] + w[i + 1]) / 2; B = frame(d, (Rc @ X) * (1 - v) + (Rt @ X) * v) @ np.diag((np.linalg.norm(d) / np.linalg.norm(d0), P.thick, P.thick)) @ frame(d0, X).T; M = np.eye(4); M[:3, :3] = B; M[:3, 3] = J[i] - B @ x0; P.D[n] = M
        M = np.eye(4); M[:3, :3] = R; M[:3, 3] = poll - R @ s.poll; P.D["head"] = M; P.turn("jaw", rot(s.U, jaw[1]) @ rot(X, -jaw[0]))
        rich, grip, wig = min(max(lips[0], -.3), 1.2), min(max(lips[1], 0), 1.1), lips[2] if len(lips) > 2 else 0.0      # stretched out to feel, closed round a stalk, working
        for q, (J, L) in s.lobes.items():
            sd = -1 if q == "L" else 1; at = J[0].copy()
            for i in range(3):
                d = unit(J[i + 1] - J[i]); f = lambda x, a, u: unit(X * sd * x + s.F * a + s.U * u); e = unit(d + rich * (1 - .6 * grip) * (LONG[i][0] * s.F + LONG[i][1] * s.U + LONG[i][2] * sd * X) + grip * 1.6 * f(*HOLD[i]) + wig * (.10 + .10 * i) * (s.U * math.cos(i * .9) + X * sd * .5)); B = frame(e, X) @ frame(d, X).T; T = np.eye(4); T[:3, :3] = B; T[:3, 3] = at - B @ J[i]; P.D[f"lip{q}{i + 1}"] = M @ T; at = at + e * L[i]
    def alive(s, P, te, sway=0.0, ears=(0.0, 0.0), eyes=(0.0, 0.0), calm=0.0):
        """What never stops: ribs, ears, tail."""
        P.soft["breath"] = breath(te, s.seed); P.soft["fan"] = {}; H = P.D["head"]; b = s.rig.b; g = wander(te, 1.9, s.seed + 41, .11, 2) * (1 - .75 * calm)
        for i, q in enumerate("LR"):
            sd = 2 * i - 1; a = wander(te, 2.7 + .5 * i, s.seed * 10 + i, .5, 2); f = flick(te, 5.3 + 1.1 * i, s.seed * 10 + i); f *= 1 - .8 * calm; back = 15 * a[0] * (1 - .6 * calm) + ears[i] + 20 * f + 1.2 * math.sin(te * 2.3 + i); tilt = 8 * a[1] - 14 * f + 1.6 * math.sin(te * 1.9 + 2 * i)      # turned back, and lifted
            P.soft["fan"][q] = .5 + .5 * math.tanh((back - 26) / 16)
            if "ear" + q in b: P.D["ear" + q] = H @ about(rot(s.U, sd * -back) @ rot(s.F, sd * -tilt), b["ear" + q]["head"])
            if "eye" + q in b: P.D["eye" + q] = H @ about(rot(s.U, 7 * g[0] + eyes[0]) @ rot(X, 4 * g[1] + eyes[1]), b["eye" + q]["head"]); w = unit(b["lid" + q]["tail"] - b["lid" + q]["head"]); P.D["lid" + q] = H @ about(rot(w, sd * -(6 + 3 * math.sin(te * .37 + s.seed) - .7 * (4 * g[1] + eyes[1]))), b["lid" + q]["head"])
        w = flick(te, 7.3, s.seed + 31, 1.5)
        for i, n in enumerate(s.tail): l = te - .19 * i; k = .55 + .45 * i; f = flick(l, 7.3, s.seed + 31, 1.5); P.turn(n, turn(k * (6.5 * wander(l, 2.9, s.seed + 33, 1.5)[0] + 1.3 * math.sin(l * 1.93 + 2) + sway * (1.0 + .3 * i)) + 10 * f, 2.4 * k * wander(l, 5.1, s.seed + 36, 2.2)[0]))
    def foothold(s, q, n, way):
        """Where foot q stands in its n-th step of an even walk along `way`: place, direction of the toes."""
        w = Stroll(s, way, since=0, until=-1); x, y, a = w.spot(q, n, w.S * (n + s.beat[q] + s.carry / 2)); return np.array((x, y, way.h(x, y))), a
    def bob(s, c):
        """The body over its feet at step c: chest and hips, each (to the right, up, yaw, roll)."""
        w = 2 * math.pi; f, h = c - s.beat["FL"] - s.carry / 2, c - s.beat["HL"] - s.carry / 2; return np.array([(-.075 * math.cos(w * f), .034 * math.cos(2 * w * f), 2.4 * math.cos(w * (c - s.beat["FL"])), 1.7 * math.cos(w * f)), (-.065 * math.cos(w * h), .040 * math.cos(2 * w * h), 3.0 * math.cos(w * (c - s.beat["HL"])), 2.4 * math.cos(w * h))])
    # ------------------------------------------------------------ states: plain numbers
    def swing(s, p, q, k, short=0.0, aside=None):
        """From skull place p to q round the root of the neck, like an arm. aside: the sideways part of the way, if it runs at another time."""
        c = s.J[0] + (0, .05, -.05); e = lambda v: np.array((math.atan2(v[0], math.hypot(v[1], v[2])), math.atan2(v[2], v[1]), np.linalg.norm(v))); a, b = e(np.asarray(p) - c), e(np.asarray(q) - c); r = a * (1 - k) + b * k
        if aside is not None: r[0] = a[0] * (1 - aside) + b[0] * aside
        r[2] -= short; return c + r[2] * np.array((math.sin(r[0]), math.cos(r[0]) * math.cos(r[1]), math.cos(r[0]) * math.sin(r[1])))
    def blend(s, a, b, te, t0, t1, short=0.0, side=(0, 1.0), curve=ease, rest=("jaw", "lips", "eye", "ears", "calm", "chew", "gulp", "belly", "hips", "tail", "step")):
        """From state a to state b between t0 and t1: the body begins, the neck follows, the nose comes last. short: metres the neck is drawn in on the way. curve: ease, or glide for a long way in a short time."""
        L = t1 - t0; go = lambda x0, x1: curve((te - t0 - x0 * L) / ((x1 - x0) * L)); body, neck, nose, late = go(-.10, .80), go(0, 1.04), go(.08, 1.10), go(.35, .95); o = {}
        for k in ("body", "pitch", "fore", "hind", "blade"): o[k] = a[k] * (1 - body) + b[k] * body
        for k in rest: o[k] = a[k] * (1 - late) + b[k] * late
        o["look"] = a["look"] * (1 - nose) + b["look"] * nose; o["poll"] = s.swing(a["poll"], b["poll"], neck, short * hill((te - t0 - .1 * L) / (.95 * L)), go(*side)); m = b if late > .5 else a; o.update(hold=m["hold"], pull=m["pull"], strip=m["strip"]); return o
    def listening(s, te, poll=(0, 3.45, 7.95), look=(0, -8, 0), alert=0.0, roam=1.0):
        """Stands with its head up, looks round slowly, one ear here, one ear there. alert 0..1: still, both fans open."""
        g = wander(te, 4.3, s.seed + 81, 1.1, 3) * roam * (1 - .7 * alert); d = wander(te, 2.6, s.seed + 83, 1.3, 3); sw = math.sin(te * .59 + s.seed); x = .05 * sw + .02 * math.sin(te * 1.21)
        return dict(body=np.array((x, -.05 * alert + .02 * math.sin(te * .47), -.03 - .010 * math.sin(te * .8))), pitch=.4 * alert, fore=np.array((3.0 * g[0], .8 * alert, 9 * x)), hind=np.array((-.6 * x / .1, 0, 7 * x)), hips=.0, poll=np.asarray(poll, float) + (.55 * g[0] + .04 * d[0], .04 * d[1], .15 * g[1] + .035 * d[2]), look=np.asarray(look, float) + (26 * g[0] + 2 * d[0], 6 * g[1] + 1.5 * d[1], 3 * d[2]), jaw=np.array((.6, 0.0)), lips=np.array((.04, 0.0, .12 * math.sin(te * 1.3))), blade=0.0, ears=np.full(2, -16.0 * alert), eye=np.zeros(2), calm=.5 * alert, chew=0.0,
                    gulp=np.zeros(2), belly=np.array((.9 * .05 * (math.sin((te - .22) * .59 + s.seed) - sw), 0, 0)), hold=0.0, pull=0.0, strip=None, step=0.0, tail=10 * x)
    def chewing(s, te, k=1.0, open=(0.0, 7.2), side=3.0):
        """Jaw (open, sideways), nod and lips while it chews: six or seven strokes, a short rest, again. open: degrees at the closed and at the open end of a stroke, side: degrees to each side."""
        q = (te / 7.4 + .31 * s.seed) % 1.0; k = k * Round((0, .06, .84, .92), (0, 1, 1, 0)).at(q, .05); c = 2 * math.pi * te / 1.04; return np.array((k * (open[0] + (open[1] - open[0]) * (.5 - .5 * math.cos(c))), k * side * math.sin(c - .9))), 1.2 * k * math.cos(c + .3), .8 * k * math.sin(c)
    def swallow(s, te, t):
        """A lump that starts at the skull at time t and runs down in 1.5 s."""
        g = (te - t) / 1.5; return np.array((.97 - .93 * min(max(g, 0), 1), .062 * hill(min(max(g, 0) * 2.4, .5)) * hill(.5 + max(min(g, 1) - .7, 0) / .6)))
    # ------------------------------------------------------------ feeding
    bite, tear = 10.6, 3.06                                     # seconds from one strip to the next; when in this round the strip gives
    def strip_at(s, k): r = chance(s.seed + 9, k, 3); return np.array([.30 * (r[0] - .5) + (.10 if k % 2 else -.10), 5.45, 8.10 + .24 * (r[1] - .5)])          # where its lips find the strip number k
    def feeding(s, te):
        """What it does at the stalk, as plain numbers; put() makes the pose."""
        o = {}; C = s.bite; k0 = math.floor(te / C); T, K = [], []; r = te - k0 * C; r1 = r - s.tear
        for k in range(k0 - 1, k0 + 2):                         # keys: lips x y z, yaw, pitch, jaw, lobes stretched, lobes closed, body forwards, body up, ears back
            x, y, z = s.strip_at(k); sd = 1 if x > 0 else -1
            for t, q in ((0.0, (-.20 * sd, 4.72, 7.62, -9 * sd, -13, 0, .10, 0, .02, 0, -8)), (.45, (-.05 * sd, 4.90, 7.80, -4 * sd, -4, 2, .40, 0, .05, .005, -12)), (1.30, (x, y - .16, z - .06, 3 * sd, 9, 7, 1.0, 0, .11, .02, -14)), (1.75, (x, y + .02, z + .05, 2 * sd, 13, 8, .95, .10, .14, .03, -10)), (2.10, (x, y - .03, z + .02, 1 * sd, 8, 1.0, .25, 1.0, .11, .02, 10)),
                         (s.tear - .08, (x * .7, y - .47, z - .60, -3 * sd, -9, .5, .10, 1.05, -.13, -.055, 26)), (s.tear + .30, (x * .4, y - .84, z - .97, -4 * sd, -21, 1, .15, 1.0, -.12, -.045, 16)), (4.3, (.05 * sd, 4.66, 7.10, -3 * sd, -19, 0, .10, .65, -.01, -.01, 4)), (6.0, (.12 * sd, 4.72, 7.02, 4 * sd, -22, 0, .08, .40, .01, 0, -4)), (7.6, (.02 * sd, 4.70, 7.12, 0, -19, 0, .05, .20, .01, 0, 0)),
                         (8.4, (0, 4.88, 7.70, 0, -3, 0, .03, 0, .02, .01, 5)), (9.1, (.42 * sd, 4.86, 7.45, 17 * sd, -9, 0, .05, 0, .01, 0, -12)), (9.9, (.10 * sd, 4.82, 7.50, 6 * sd, -11, 0, .08, 0, .01, 0, -10))): T.append(k * C + t); K.append(q)
        A = Keys(T, K); g, m, bd = A.at(te, .36), A.at(te, .20), A.at(te, .48, .06); snap = (1 - math.exp(-r1 / .08)) ** 3 * math.exp(-r1 / .58) if r1 > 0 else 0.0; kick = 1.35 * snap * math.sin(2 * math.pi * 1.0 * max(r1, 0)); d1 = wander(te, 3.9, s.seed + 21, 1.6, 3)
        ch = ease((r - 3.75) / .7) * ease((8.15 - r) / .6); cp = 2 * math.pi * (r - 3.75) / 1.04; jaw = (max(m[5], 0) + ch * (3.6 - 3.6 * math.cos(cp)), ch * 3.0 * math.sin(cp - .9))
        drift = np.array((.050 * math.sin(te * .71 + s.seed) + .022 * math.sin(te * 1.31 + 1), .020 * math.sin(te * .53 + 2))); x, y = drift; y += bd[8] - .055 * kick; zb = bd[9] - .030 - .018 * math.sqrt(x * x + .001) / .1
        lip = g[:3] + (.045 * d1[0], .03 * d1[1] - .13 * kick + .020 * math.sin(te * 1.7), .04 * d1[2] - .10 * kick + .012 * ch * math.cos(cp + .4)); look = np.array((g[3] + 2.4 * d1[0] + 1.0 * ch * math.sin(cp), g[4] + 1.8 * d1[2] - 5 * kick + 1.2 * ch * math.cos(cp + .3), 2.0 * d1[1] - .4 * g[3] / 4)); hold = ease((r - 1.80) / .45); lean = lambda v: math.sqrt(max(v, 0) ** 2 + .0004) - .02; bent = lean(float(s.strip_at(k0)[1] - lip[1])); most = lean(float(s.strip_at(k0)[1] - A.at(k0 * C + s.tear, .36)[1])); gp = (r - 8.35) / 1.5
        return dict(body=np.array((x, y, zb)), pitch=.75 * bd[8] / .1 - .5 * kick, fore=np.array((2.2 * g[3] / 10, 2.0 * bd[8] / .1, 9 * x)), hind=np.array((-.6 * x / .1, 0, 7 * x)), hips=.0, poll=lip - s.look(*look) @ (s.lip - s.poll), look=look, jaw=np.array(jaw), lips=np.array((m[6], m[7], .8 * ch * math.sin(cp) + .15 * math.sin(te * 2.1))), blade=.05 * bd[8] / .1, ears=np.full(2, g[10]), eye=np.array((0, 5 * ease((r - .3) / .8) * ease((3.4 - r) / .8))), calm=0.0, chew=0.0, step=0.0, tail=10 * x,
                    hold=hold if r1 <= 0 else 0.0, pull=hold * bent if r1 <= 0 else most * math.exp(-r1 / 1.1) * math.cos(2 * math.pi * .74 * r1), strip=dict(number=k0, hold=hold, torn=max(r1, 0.0), eaten=ease((r - 3.9) / 4.2), place=s.strip_at(k0)), gulp=np.array((.97 - .93 * min(max(gp, 0), 1), .062 * hill(min(max(gp, 0) * 2.4, .5)) * hill(.5 + max(min(gp, 1) - .7, 0) / .6))), belly=np.array((.9 * .050 * (math.sin((te - .22) * .71 + s.seed) - math.sin(te * .71 + s.seed)), -.10 * bd[8] + .05 * kick, .02 * kick)))
    crop = 4.6                                                  # seconds for one small plant near the ground
    def grazing(s, te, y=6.05, side=.85):
        """Head low: closes its lips round a small plant, a short tug, chews while it goes to the next."""
        C = s.crop; k0 = math.floor(te / C); T, K = [], []; r = te - k0 * C
        for k in range(k0 - 2, k0 + 3):
            a = chance(s.seed + 57, k, 4) - .5; b = chance(s.seed + 57, k + 1, 4) - .5; p, n = np.array((side + .8 * a[0], y + .34 * a[1])), np.array((side + .8 * b[0], y + .34 * b[1])); t0 = .35 * a[3]
            for t, q in ((0.0, (*p, .52, 0, -61, 4, .75, 0)), (.55, (*p, .50, 0, -63, 1, .3, 1)), (1.05, (p[0] * .95, p[1] - .10, .60, 2, -60, 0, .1, 1)), (1.40, (p[0] * .85, p[1] - .22, .86, -2, -55, 0, .1, 1)), (2.6, (*(p * .55 + n * .45), .90, 0, -56, 0, .1, .4)), (3.7, (*(p * .12 + n * .88), .74, 0, -59, 1, .5, 0))): T.append(k * C + t + t0); K.append(q)
        A = Keys(T, K); g, m = A.at(te, .34), A.at(te, .20); d = wander(te, 3.1, s.seed + 61, 1.2, 3); ch = ease((r - 1.7) / .5) * ease((4.3 - r) / .5); cp = 2 * math.pi * (r - 1.7) / .98; sw = math.sin(te * .62 + s.seed); x = .045 * sw + .018 * math.sin(te * 1.23)
        look = np.array((14 * g[0] + g[3] + 2 * d[0], g[4] + 1.6 * d[1] + 1.1 * ch * math.cos(cp), 2.0 * d[2] + 5 * g[0])); lip = g[:3] + (.03 * d[0], .03 * d[1], .025 * d[2] + .010 * ch * math.cos(cp))
        return dict(body=np.array((x, .13 + .03 * math.sin(te * .53), -.10 - .012 * math.sin(te * .9))), pitch=-1.6, fore=np.array((3.5 * g[0], -2.6, 9 * x)), hind=np.array((-.6 * x / .1, 0, 7 * x)), hips=.0, poll=lip - s.look(*look) @ (s.lip - s.poll), look=look, jaw=np.array((max(m[5], 0) + ch * (3.4 - 3.4 * math.cos(cp)), ch * 2.8 * math.sin(cp - .9))), lips=np.array((m[6], m[7], .8 * ch * math.sin(cp) + .15 * math.sin(te * 2.1))), blade=.06, ears=np.full(2, 4.0), eye=np.array((0, -6.0)), calm=0.0, chew=0.0, step=0.0, tail=10 * x,
                    hold=0.0, pull=0.0, strip=None, gulp=np.zeros(2), belly=np.array((.9 * .045 * (math.sin((te - .22) * .62 + s.seed) - sw), 0, 0)))
    def foot(s, q, f, A, org, k):
        """Of a foot of a Track: the ball in animal space, how the ground turns it, degrees of heel and toes."""
        g, fo, e, b, r = s.legs[q], q[0], f["e"] % 1.0, f["big"], f["r"]; heel = HEEL[fo].at(e, .045) * (.50 + .50 * b); toes = heel + HINGE[fo].at(e, .035) * (.50 + .50 * b); v = math.radians(.5 * (toes + math.sqrt(toes * toes + 1.4)) - .59) * ease((e - .3) / .15) * ease((1 - e) / .08); c1, s1, z1 = math.cos(v), math.sin(v), g["ball"][2]; roll = np.array((0, g["tip"] * (1 - c1) + z1 * s1, g["tip"] * s1 - z1 * (1 - c1) + z1))      # while its toes are tilted it stands on their tips
        up = 0.0 if f["down"] else LIFT[fo] * (.60 + .40 * b) * hill(r ** .74); G = rot(Z, -f["a"]); G = A.T @ frame(unit((-f["g"][0], -f["g"][1], 1)), G @ X) @ frame(Z, X).T; return A.T @ (f["W"] - org) / k + G @ roll + (0, 0, up), G, heel, toes
    def short(s, te, o, on, top=.945):
        """How many metres chest and hips would have to sink so that no leg has to be longer than `top` of its length."""
        P = Pose(s.rig); k = on.k; x, y, z, h = on.place(te); A = rot(Z, -h); s.trunk(P, o["body"], o["pitch"], o["fore"], o["hind"], o["hips"]); c = te / on.T + on.ph; out = []
        for q in FEET:
            g = s.legs[q]; ball, G, heel, _ = s.foot(q, on.track.at(q, te), A, np.array((x, y, z)), k); a = ball + G @ rot(X, -heel) @ (g["a"] - g["ball"]); w = 2 * math.pi * (c - s.beat[q]); hip = P.at(g["up"], g["h"]) + ((0, .085 * math.cos(w), .040 * math.cos(w - 2 * math.pi * .30)) if q[0] == "F" else (0, 0, 0)); d = hip - a; L = top * sum(g["L"]); out.append(max(d[2] - math.sqrt(max(L * L - d[0] ** 2 - d[1] ** 2, 0)), 0.0))
        return max(out[1], out[3]), max(out[0], out[2])
    def pose(s, te, o, on):
        """The pose for state o of an animal whose feet are kept by `on` (Stand or Stroll)."""
        P = Pose(s.rig); P.size = k = on.k; P.place = on.place(te); A = rot(Z, -P.place[3]); org = np.array(P.place[:3]); so = P.soft; so.update(spread={}, down={}, load={}); st = float(o["step"]); lean = on.lean(te); body = np.asarray(o["body"], float) + (lean[0], lean[1], -.010 * abs(lean[0]) / .085); c = te / getattr(on, "T", 3.1) + getattr(on, "ph", 0.0)
        s.trunk(P, body, o["pitch"] + on.slope[0], o["fore"] + (0, 0, 9 * lean[0] + on.slope[1]), o["hind"] + (-6 * lean[0], 0, 7 * lean[0] + on.slope[1]), o["hips"] + (1 - st) * (.075 * wander(te, 7.7, s.seed + 71, 2.3)[0] + .012 * math.sin(te * .57 + 1)) * (1 - .6 * o["calm"])); F = {q: on.track.at(q, te) for q in FEET}; side = body[0]
        for q in FEET:
            f, g = F[q], s.legs[q]; ball, G, heel, toes = s.foot(q, f, A, org, k); e = f["e"] % 1.0; r = f["r"]; z = 2 * math.pi * (c - s.beat[q])
            s.leg(P, q, ball, G, heel, toes, (st * .085 * math.cos(z) + (1 - st) * (o["blade"] + .002 * o["look"][0] * g["sd"]), st * .040 * math.cos(z - 2 * math.pi * .30) + (1 - st) * (-.022 * side * g["sd"] / .1 + .012 * math.sin(te * .8 + g["sd"]))), 0.0 if f["down"] else ease(r / .15) * ease((1 - r) / .20)); so["spread"][q] = SPREAD.at(e, .05) if e > .38 or e < .12 else 1.0; so["down"][q] = f["down"]
        l = {q: F[q]["load"] * (1 + (.35 if q[0] == "H" else .28) * side * s.legs[q]["sd"] / .1 * (1 - .6 * st)) for q in FEET}; tot = max(sum(l.values()), 1e-6); so["load"] = {q: 1.6 * math.tanh(.7332 * 4 * max(v, 0) / tot) for q, v in l.items()}      # 1 at rest on four feet
        s.head(P, o["poll"], s.look(*o["look"]), o["jaw"], o["lips"]); so.update(hold=o["hold"], pull=o["pull"], strip=o["strip"], gulp=o["gulp"], belly=np.asarray(o["belly"]) + (-.25 * lean[0], 0, 0), grip=min(max(float(o["lips"][1]), 0), 1)); so["lips"] = P.at("head", s.lip); s.alive(P, te, sway=o["tail"], ears=o["ears"], eyes=o["eye"], calm=float(o["calm"])); return P.rest()
    # ------------------------------------------------------------ short calls for the clay films, on flat ground
    def feed_stand(s):
        if not hasattr(s, "_fs"):
            put = lambda q, i: (chance(s.seed + 13 + ord(q[0]) + ord(q[1]), i, 3) - .5) * (.18, .50, 13); L = []
            for q, even, t0 in (("FR", 0, .46), ("FL", 1, .46), ("HL", 0, 5.65), ("HR", 1, 5.65)): L += [(q, t, t + 1.35, *put(q, i)) for i in range(-6 + even, 7, 2) for t in [i * s.bite + t0 + .5 * chance(s.seed + 3 + ord(q[0]), i)[0]]]
            s._fs = Stand(s, steps=L)
        return s._fs
    def feed(s, te): return s.pose(te, s.feeding(te), s.feed_stand())
    def graze(s, te): return s.pose(te, s.grazing(te), Stand(s))
    def lifting(s, te, t0=-4.9, t1=-1.3):
        """Eats low; from t0 to t1 it raises neck, head and shoulders in one long heavy movement; then it feeds at the stalk. The first strip is hooked half a second after t1."""
        a, b = s.grazing(te), s.feeding(te - t1 + 1.30); L = t1 - t0; o = s.blend(a, b, te, t0, t1, .34, (.62, 1.16)); w = hill((te - t0 + .06 * L) / (1.02 * L)); o["body"] = o["body"] + np.array((0, -.20 * w, -.012 * w)); o["fore"] = o["fore"] + np.array((0, 1.2 * w, 0)); o["look"] = o["look"] - np.array((0, 9 * w, 0))
        o["ears"] = o["ears"] + 44 * hill((te - t0 + .02 * L) / (1.05 * L)) ** .7
        if te < t1 - 1.30: o.update(hold=0.0, pull=0.0, strip=None)
        return o
    def lift(s, te, t0=-4.9, t1=-1.3):
        if not hasattr(s, "_ls"): s._ls = Stand(s, steps=[(q, a + t1 - 1.30, b + t1 - 1.30, *v) for q, a, b, *v in s.feed_stand().steps if a > -.5])
        return s.pose(te, s.lifting(te, t0, t1), s._ls)
    def walk(s, te, way):
        if s.seed not in way.known: way.known[s.seed] = Stroll(s, way)
        w = way.known[s.seed]; return s.pose(te, w.state(te), w)
_movers = {}
def mover(R, seed=1): k = (id(getattr(R, "rig", R)), seed); _movers[k] = _movers.get(k) or Mover(R, seed); return _movers[k]
def feed(R, te, seed=1): return mover(R, seed).feed(float(te))
def walk(R, te, way, seed=1): return mover(R, seed).walk(float(te), way)
def graze(R, te, seed=1): return mover(R, seed).graze(float(te))
def lift(R, te, seed=1, **k): return mover(R, seed).lift(float(te), **k)
