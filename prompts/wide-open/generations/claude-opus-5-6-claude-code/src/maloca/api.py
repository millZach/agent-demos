"""The maloca.
  import parts; maloca = parts.get("maloca")
  h = maloca.load("final", parts=("roof", "frame", "mats", "things", "growth"))
  maloca.animate(h, f0, f1)
The roof is an ordinary roof before 20.6 s and from 58.2 s on. It turns from 20.6 s, works like an iris up to 27.5 s (climb, rings.py), opens wide 27.5 to 29.5 s, evenly, and stays open."""
import math, os, sys
import bpy
import numpy as np
from mathutils import Quaternion, Vector
import eyes, look, rings

N = 28; D = 2 * math.pi / N; TURN0 = math.radians(4.0)                       # the rafters' first angle
B = math.atan2(6.2, 7.45); CB, SB = math.cos(B), math.sin(B); HINGE = (6.8, 0.0, 8.4 - 6.05 / CB * SB)
T0, T1, OPEN0, OPEN1, HOME = 20.6, 27.6, 27.45, 29.50, 45.0; TOP = math.radians(150); BEAT = 60 / 137
KEYS = ("bend", "lag", "twist"); KINDS = 7


def load(q="final", parts=("roof", "frame", "mats", "things", "growth"), **_):
    f = f"{look.HERE}/assets/maloca{'_rough' if q == 'rough' else ''}.blend"; f = f if os.path.exists(f) else f"{look.HERE}/assets/maloca.blend"; names = [f"maloca_{p}" for p in parts]
    with bpy.data.libraries.load(f, link=False) as (a, b):
        b.collections = [n for n in names if n in a.collections]
    for c in b.collections:
        bpy.context.scene.collection.children.link(c)
    if "roof" in parts: _lamp()
    return {"parts": tuple(parts), "collections": {c.name.split(".")[0][7:]: c for c in b.collections}}


def _s(a, b, t):
    x = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


JUMP = 18.5; V0 = 20.0                                                       # the roof is out of our sight from 17.8 to 19.6 s: there it steps on by six blades, so that it turns more and still stands as before at 27.9 s
_wt = None


def _wheeltable():
    """Degrees still to turn until T1. The speed goes from nothing at 20.6 s to 25 degrees a second at 21.3, 60 at 23.5, 150 at 27.6."""
    global _wt
    if _wt is None:
        t = np.linspace(T0, T1, 2801); x = (t - T0) / (T1 - T0); e = np.clip((t - T0) / .8, 0, 1); e = e * e * (3 - 2 * e); top = math.degrees(TOP); want = top * 8.0 / 2.7 + 6 * 360 / N; lo, hi = .3, 6.0
        for _ in range(50):
            p = (lo + hi) / 2; v = e * (V0 + (top - V0) * x ** p); a = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))]); lo, hi = (p, hi) if a[-1] > want else (lo, p)
        _wt = (t, a * want / a[-1] - 6 * 360 / N)
    return _wt


def wheel(t):
    """Angle of the whole roof in radians. Starts softly; a small push on every beat."""
    if t < JUMP or t > HOME:
        return 0.0
    T, A = _wheeltable(); x = min(1.0, max(0.0, (t - T0) / (T1 - T0))); a = math.radians(float(np.interp(t, T, A)))
    if t > T1:
        a += TOP * (t - T1)
    return -(a + .035 * x * x * math.sin(2 * math.pi * t / BEAT) * TOP * BEAT / (2 * math.pi) * 6)


def speed(t):
    return (wheel(t + .01) - wheel(t - .01)) / .02


SWING, FOLD = -74.0, 66.0         # the tips go round the same way for all, each rafter on the edge that faces the hole
_tab = None


def _open(p, r=None):
    """Three angles of a blade that is opened by p (0 to 1)."""
    f = float(_s(.18, 1.05, p)); return math.radians(SWING) * p, math.radians(FOLD) * f, math.radians(13) * math.sin(math.pi * min(1, max(0, p))) ** 1.2


def _hole(p, eye):
    """Half the angle of open sky, in degrees, seen from a height of eye metres in the middle, when all blades are open by p."""
    d = np.linspace(0, 7.98, 60)[:, None]; V = np.concatenate([d * np.array([-CB, 0, SB]) - np.array([0, .06, 0]), d * np.array([-CB, 0, SB]) + np.array([0, .224, 0]) * (6.8 - d * CB)]); s, f, r = _open(p); y, n, e = np.array([0, 1.0, 0]), np.array([SB, 0, CB]), np.array([CB, 0, -SB])
    for ax, a in ((e, r), (n, s), (y, f)):
        V = V * math.cos(a) + np.cross(ax, V) * math.sin(a) + (V @ ax)[:, None] * ax * (1 - math.cos(a))
    V = V + np.array(HINGE); z = V[:, 2] - eye; return float(np.degrees(np.arctan2(np.hypot(V[:, 0], V[:, 1]), z)).min())


def _want(t):
    """Log of the hole's half angle. The lead's timing, eyes.HOLE_T and HOLE_A (since 18:15, 22 December: slower and even, 27.45 to 29.5 s)."""
    T, A = eyes.HOLE_T, np.log(eyes.HOLE_A); d = np.diff(A) / np.diff(T); m = np.r_[0, (d[1:] + d[:-1]) / 2, d[-1]]
    i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); h = T[i + 1] - T[i]; u = (t - T[i]) / h; return (2 * u**3 - 3 * u**2 + 1) * A[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (3 * u**2 - 2 * u**3) * A[i + 1] + (u**3 - u**2) * h * m[i + 1]


def _table():
    """p over time so that the hole of sky widens evenly, like a pupil in the dark: see _want."""
    global _tab
    if _tab is None:
        T = np.arange(OPEN0, 29.7, 1 / 120); P = []; grid = np.linspace(0, 1, 161)
        for t in T:
            want = float(np.exp(_want(t))); eye = .845 + eyes.LIFT[1] * max(0, t - eyes.LIFT[0]) ** 3
            if len(P) and P[-1] >= .999: P.append(1.0); continue
            H = np.array([_hole(p, min(eye, 6.0)) for p in grid]); H = np.maximum.accumulate(H); P.append(max(P[-1] if P else 0, float(np.interp(want, H + np.arange(161) * 1e-6, grid))))
        P = np.minimum(np.array(P), 1) * _s(OPEN0 - .06, OPEN0 + .32, T); P[0] = 0; k = np.array([1, 2, 3, 2, 1.0]) / 9; Q = np.convolve(np.pad(P, 2, mode="edge"), k, "valid"); Q[0] = 0; _tab = (T, Q)
    return _tab


def opened(k, t):
    """0 closed to 1 open, for blade k: nearly together, so that the tips make one round hole."""
    a = k * D; T, P = _table(); return float(np.interp(t - .004 * math.sin(3 * a + 1), T, P))


def blade(k, t):
    if t < OPEN0 or t > HOME:
        return 0.0, 0.0, 0.0
    return _open(opened(k, t))


def flex(v, t):
    """Bend, lag and twist of lower kind v in metres at the blade's tip: the wood gives as it is flung, and rings a little afterwards."""
    if t < T0 or t > HOME:
        return 0.0, 0.0, 0.0
    w = -speed(t) / TOP; b = .05 * w * math.sin(2 * math.pi * t / BEAT + v) + .10 * w; lag = .22 * w ** 2; tw = .03 * w * math.sin(5.1 * t + v * 2)
    u = (t - OPEN0) / (OPEN1 - OPEN0); calm = 1 - float(_s(OPEN0 - .5, OPEN0 + .1, t)); b, tw = b * calm + .10 * w * (1 - calm), tw * calm          # all alike while the iris opens: a clean round hole
    if t > OPEN0:                                        # the tips trail behind while the blade is flung, then swing past and settle
        T, P = _table(); r = np.convolve(np.pad(np.gradient(P, T), 6, mode="edge"), np.ones(13) / 13, "valid"); p = float(np.interp(t - .03, T, r) / r.max()); u = max(0.0, t - OPEN1 - .2)
        k = min(1, u / .08); b += -.62 * p + .20 * k * math.sin(17 * u + v * .4) * math.exp(-5 * u); lag += -.75 * p + .18 * k * math.sin(15 * u) * math.exp(-5 * u); tw += .12 * p
    return b, lag, tw


def _late(t):
    """How far the rim has come loose: a jolt more on each beat from 26.28 s."""
    b = t / BEAT; L = sum(g * (1 - math.exp(-6 * (b - n)) * math.cos(15 * (b - n))) for n, g in ((59.4, .12), (60, .18), (61, .28), (62, .42)) if b > n); return L


_odd = np.random.default_rng(61).uniform(-1, 1, (N, 4))


KIND = np.array([0, 3, 5, 1, 6, 2, 4, 5, 0, 2, 6, 3, 1, 4, 2, 5, 3, 0, 4, 6, 1, 3, 6, 4, 1, 2, 0, 5])       # which lower slice each blade carries: the same row as in build.py
LONG = (HINGE[0] - .75) / CB; _climbed = {}


def _spin(V, ax, a):
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]; return V * c + np.cross(ax, V) * s + (V @ ax)[:, None] * ax * (1 - c)


def _tip(s, f, r, be, la):
    """Half the angle, in degrees and seen from our eyes, at which the end of each blade stands from the middle of the hole."""
    n, y, e = np.array([SB, 0, CB]), np.array([0, 1.0, 0]), np.array([CB, 0, -SB]); V = LONG * np.array([-CB, 0, SB]) + be[:, None] * n + la[:, None] * y
    P = _spin(_spin(_spin(V, e, r), n, s), y, f) + np.array(HINGE); return np.degrees(np.arctan2(np.hypot(P[:, 0], P[:, 1]), P[:, 2] - .845))


def _beat(x):
    """The pupil on one beat (x from 0 to 1): opens, springs back a little too far, rests. Highest value 1."""
    return float(_s(0, .24, x)) * math.exp(-3.6 * max(0, x - .16)) * math.cos(6.5 * max(0, x - .16)) * (1 - float(_s(.8, 1, x))) / .8277


def _climb(t):
    """All blades at once: swing, fold, roll (radians), bend, lag, twist (metres at the tip). The wood bows in waves that run round the wheel, but the end of every blade is brought
    back to one circle, which widens by 8 % on each beat: the fold is worked out for that. Only the loosening after 26.28 s takes single ends off the circle, by less than 3 %."""
    e = float(_s(20.7, 21.4, t) * (1 - _s(27.42, 27.84, t))); hold = float(t > 20.7) * float(1 - _s(27.80, 27.90, t)); z = np.zeros(N)
    if hold <= 0:
        return z, z, z, z, z, z
    b = t / BEAT; bar = b / 4; g = e * float(np.interp(bar, [12, 13, 14, 15, 15.7], [.75, 1.05, 1.5, 2.0, 2.3])); br = math.sin(math.pi * (bar % 1) ** .7) ** 2; ph = 2 * math.pi * (bar + max(0, bar - 14) ** 2 * .35)
    a = np.arange(N) * D; w2, w3, c2 = np.sin(2 * a + ph), np.sin(3 * a + 1.3 * ph + 1), np.cos(2 * a + ph); L = _late(t) * e; o = _odd
    shake = sum(q * math.exp(-4.5 * (b - n)) for n, q in ((60, .5), (61, .75), (62, 1.0)) if b > n) * e * np.sin(2 * math.pi * (7.5 + 1.5 * o[:, 0]) * t + 9 * o[:, 1])      # after each jolt the loose ends tremble
    lag = .15 * g * w2 + .04 * g * w3; bend = .065 * g * w3 + .10 * g * br; swing = lag / LONG; lag = lag + .016 * L * o[:, 3]; roll = np.radians(1.0 * g * w3 + 4.5 * L * o[:, 2] + 2.0 * shake); twist = .05 * g * c2
    F = np.array([flex(v, t) for v in range(KINDS)]); f0 = F.mean(0); T, P = _table(); one = lambda v: np.array([v], float); S = np.array([blade(k, t) for k in range(N)]); m = _open(float(np.interp(t, T, P))) if t >= OPEN0 else (0.0, 0.0, 0.0)
    want = _tip(one(m[0]), one(m[1]), one(m[2]), one(f0[0]), one(f0[1]))[0] * (1 + e * .08 * _beat(b % 1) + .02 * L + .016 * L * o[:, 1] + .008 * shake); be, la = F[KIND, 0] + bend, F[KIND, 1] + lag; x = np.zeros(N)
    at = lambda x: _tip(S[:, 0] + swing, S[:, 1] + x, S[:, 2] + roll, be, la)
    for _ in range(5):
        y = at(x); x = x - np.clip((y - want) / ((at(x + 1e-3) - y) / 1e-3), -.05, .05)
    return swing, x * hold, roll, bend, lag, twist


def climb(k, t):
    """What blade k does from 20.7 to 27.84 s like a fibre of an iris, on top of everything else: (swing, fold, roll), (bend, lag, twist)."""
    q = round(float(t), 6)
    if q not in _climbed:
        if len(_climbed) > 6000: _climbed.clear()
        _climbed[q] = np.array(_climb(q)).T.tolist()
    v = _climbed[q][k]; return tuple(v[:3]), tuple(v[3:])


def _quat(k, t):
    s, f, r = blade(k, t); (a, b, c), _ = climb(k, t); s, f, r = s + a, f + b, r + c; n, y, e = Vector((SB, 0, CB)), Vector((0, 1, 0)), Vector((CB, 0, -SB))
    return Quaternion((0, 0, 1), TURN0 + k * D) @ Quaternion(y, f) @ Quaternion(n, s) @ Quaternion(e, r)


def rest():
    """Everything in its place, roof closed."""
    w = bpy.data.objects.get("maloca_wheel")
    if w:
        w.rotation_euler = (0, 0, 0)
        for k in range(N):
            o = bpy.data.objects[f"maloca_blade_{k:02d}"]; a = TURN0 + k * D; o.location = (HINGE[0] * math.cos(a), HINGE[0] * math.sin(a), HINGE[2]); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = _quat(k, 0)


BITS = 170


def _bit(i):
    r = np.random.default_rng([7, i]); late = i % 5 < 2; t = r.uniform(27.45, 28.05) if late else 20.4 + 7.2 * r.random() ** .62; a = r.uniform(0, 2 * math.pi); q = r.uniform(1.0, 5.2) if late else r.uniform(.8, 3.6); 
    if i % 5 == 2: n = (60, 61, 61, 62, 62, 62)[(i // 5) % 6]; t, q = n * BEAT + .02 + .16 * ((i * .618) % 1), .80 + .5 * ((i * .382) % 1)          # shaken out of the rim on the last beats
    return t, a, q, r.uniform(.75, 1.35), r.uniform(.05, .28), r.uniform(.5, 1.3), r.uniform(0, 6.28, 3), r.normal(0, 1, 3), r.uniform(.8, 1.7), r.uniform(-.25, .25)


def _fall(i, T):
    """Place, turn and size of scrap i at the times T. It waits in the thatch, falls, and lies on the floor."""
    t0, a, q, v, amp, hz, ph, ax, size, drift = _bit(i); s = np.maximum(0, T - t0); z0 = 8.38 - (q - .75) * SB / CB; z = np.maximum(.012, z0 - v * (s - .25 * (1 - np.exp(-s / .25))) + .06 * (np.sin(4 * math.pi * hz * s + ph[0]) - math.sin(ph[0])) * np.minimum(1, s)); s = np.minimum(s, z0 / v + .25); rr = np.maximum(q * (1 + drift * np.minimum(s, 5) * .15), .42)
    x = rr * math.cos(a) + amp * np.sin(2 * math.pi * hz * s + ph[1]) * np.minimum(1, s); y = rr * math.sin(a) + amp * np.cos(2 * math.pi * hz * .83 * s + ph[2]) * np.minimum(1, s); ax = Vector(ax).normalized(); return np.stack([x, y, z], 1), [tuple(Quaternion(ax, float(ph[0] + 5.5 * hz * k))) for k in s], size


_stretch = []            # what has been keyed so far: a later stretch must not leave its last pose on an earlier one


def _roof(f0, f1):
    rest(); _stretch.append((f0, f1)); on = lambda a, lo: any((q + 1) / 60 > lo and (p - 1) / 60 < 31 for p, q in a)
    if on(_stretch, JUMP - .1): _turn(_stretch, on(_stretch, T0 - .05))


def _turn(todo, opening):
    w = bpy.data.objects["maloca_wheel"]; done = set(); seen = [bpy.data.objects[f"maloca_blade_{k:02d}"] for k in range(N)]
    for f0, f1 in todo:
        T = np.arange(f0 - 1, f1 + 2) / 60; look.keys(w, "rotation_euler", f0 - 1, [(0, 0, wheel(t)) for t in T])
        for k, o in enumerate(seen):
            if opening:
                q = [_quat(k, t) for t in T]
                for i in range(1, len(q)):
                    if q[i].dot(q[i - 1]) < 0: q[i].negate()
                look.keys(o, "rotation_quaternion", f0 - 1, [tuple(x) for x in q])
            v = int(o["kind"])                               # a blade flexes with the lower slice it carries
            for me, own in ((o.data, 1), (bpy.data.objects[f"maloca_slice_{k:02d}"].data, 0)):
                if (me.name, f0) in done: continue
                done.add((me.name, f0)); X = np.array([np.add(flex(v, t), climb(k, t)[1]) if own else flex(v, t) for t in T])
                for j, n in enumerate(KEYS): look.keys(me.shape_keys, f'key_blocks["{n}"].value', f0 - 1, X[:, j])
        there = ((T >= 20.4) & (T < HOME)).astype(float)     # the scraps have no size at any other time, whatever else the run covers
        for i in range(BITS):
            o = bpy.data.objects[f"maloca_bit_{i:03d}"]
            if not there.any():
                look.keys(o, "scale", f0 - 1, np.zeros((len(T), 3))); continue
            p, q, s = _fall(i, T); o.rotation_mode = "QUATERNION"; look.keys(o, "scale", f0 - 1, np.outer(there * s, (1.0, 1.0, 1.0))); look.keys(o, "location", f0 - 1, p); look.keys(o, "rotation_quaternion", f0 - 1, q)


def _wob(t, seed, hz):
    r = np.random.default_rng([8, seed]); return sum(r.uniform(.4, 1) * np.sin(2 * math.pi * hz * r.uniform(.5, 1.9) * t + r.uniform(0, 6.28)) for _ in range(5)) / 2.6


GLOW = (np.array([0, .65, 1.12, 1.90, 70.17, 70.95, 73]), np.array([1, 1, .6, 0, 0, 1, 1.0])); GLOW_W = 2600.0


def _lamp():
    """Warm light from below that falls on the roof and on nothing else, for the times when the roof is only seen in the brew: a mirror of dark liquid gives back so little. Off whenever we look at the roof itself (it enters our view at 1.95 s and leaves it at 70.1 s)."""
    c = bpy.data.collections.get("maloca_roof"); o = bpy.data.objects.get("maloca_roof_light")
    if o or not c: return o
    l = bpy.data.lights.new("maloca_roof_light", "AREA"); l.shape = "DISK"; l.size = 5.0; l.energy = 0; l.color = (1.0, .66, .36); o = bpy.data.objects.new("maloca_roof_light", l); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 2.6); o.rotation_euler = (math.pi, 0, 0)
    o.visible_camera = o.visible_glossy = o.visible_transmission = False; o.light_linking.receiver_collection = c; return o


def _things(f0, f1):
    T = np.arange(f0 - 1, f1 + 2) / 60
    for i in range(2):
        o = bpy.data.objects.get(f"maloca_flame_{i}")
        if not o: continue
        a, b, c = _wob(T, i * 4, 2.1), _wob(T, i * 4 + 1, 1.2), _wob(T, i * 4 + 2, 1.0); h = .030 + .004 * i; look.keys(o, "scale", f0 - 1, np.stack([.030 - .0016 * a, .030 - .0016 * a, h * (1 + .13 * a)], 1)); base = o.get("yaw", 0.0); look.keys(o, "rotation_euler", f0 - 1, np.stack([.13 * b, .13 * c, 0 * b + base], 1))
        l = bpy.data.objects.get(f"maloca_candle_light_{i}")
        if l: look.keys(l.data, "energy", f0 - 1, .9 * (1 + .12 * a))
    for i in range(9):
        o = bpy.data.objects.get(f"maloca_bundle_{i}")
        if o: look.keys(o, "rotation_euler", f0 - 1, np.stack([.028 * _wob(T, 40 + i, .30), .028 * _wob(T, 60 + i, .27), i * 1.3 + .10 * _wob(T, 80 + i, .12)], 1))


def animate(h, f0, f1):
    """Keys film frames f0 to f1, and one on either side. May be called for several stretches."""
    if "roof" in h["parts"]:
        _roof(f0, f1); o = _lamp()
        rings.animate(f0, f1)
        if o: look.keys(o.data, "energy", f0 - 1, GLOW_W * np.interp(np.arange(f0 - 1, f1 + 2) / 60, *GLOW))
    if "things" in h["parts"]: _things(f0, f1)
