"""What hops, creeps, drips, flies as grit and drifts as dust, breath and vapour. Plain numpy, seeded, pure functions of each thing's own time.
Light is slow here, and it shows: grit thrown at 18 m/s outruns its own picture. We feel it first; then we see it from close by, going backwards to where it was torn loose, and it gets there when the runner itself comes into sight."""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flight as L, crew as W
from flight import TT, FS, WIND, smooth, C
from crew import ground, seat, rng, TAU, M
import herd as H, plan
G = 9.8; PASS = plan.RUNNER["passes"]; TRACK_Y, RUN_V = plan.RUNNER["y"], plan.RUNNER["v"]
LIP = lambda x: np.interp(x, [-20, -9, -3, 0, 4, 8.4, 12.5], [-4.5, 2.2, 5.7, 7.3, 9.4, 11.2, 12.2])
def steps():
    """Our footfalls: time, x, y."""
    plan.eye(0.0); p = plan._path
    if not p: return np.array([(t, 0, 0) for t in (6.7, 7.1, 7.6, 8.0)], float)
    return np.array([(t, *p.on_line(float(p.at(p.S, t)))) for t in p.LAND], float)
def way_x(y): return float(np.interp(y, [q[1] for q in plan.WAY], [q[0] for q in plan.WAY]))
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)

# ------------------------------------------------------------------------------------------------ the one that outruns its light
def roots(P, t, eye, tt=TT, most=3):
    """All own moments of one path whose light is here now, oldest first."""
    f = tt + np.linalg.norm(P - eye, axis=1) / C - t; i = np.flatnonzero((f[1:] > 0) != (f[:-1] > 0))[:most]; return [float(tt[k] + (tt[k + 1] - tt[k]) * f[k] / (f[k] - f[k + 1])) for k in i]
class Fast:
    """It hangs in the air ahead of us, then comes at 6.8 m/s and is past our right ear before any of its light. For half a second we see it twice: still waiting out there, and close by, going away backwards until the two meet."""
    N = 2
    def __init__(s, at=12.35, v=6.8, far=8.4, size=1.25):
        e, yaw, _ = L.ref_at(at); s.size = np.full(2, size); y = math.radians(yaw + 4); f = np.array([math.sin(y), math.cos(y), 0]); r = np.array([math.cos(y), -math.sin(y), 0]); near = e + r * .52 + np.array([0, 0, .16]); a = f * 1.0 + np.array([0, 0, .035]); t0 = at - far / v; w = L.wobble(rng(22), (.05, .05, .04), .35, 2.2)
        u = np.clip(TT - t0, 0, None); run = v * (u - .16 * (1 - np.exp(-u / .16))); run = np.where(TT > at + .9, v * (at + .9 - t0) + (TT - at - .9) * v * .4, run); start = near + a * (run[np.searchsorted(TT, at)]); s.P = start - a * run[:, None] + w * np.exp(-u * 3)[:, None]; import life; s.T = life.fly(rng(23), s.P, size); s.tab = L.Table(s.T[None]); s.met = at + .02
    def images(s, t, eye):
        """Own moments of the two copies (nan where there is none)."""
        r = [q for q in roots(s.P, t, eye) if q < s.met]; r = (r + [np.nan] * 2)[:2]; return np.array(r)

# ------------------------------------------------------------------------------------------------ drops off the beards
class Drops:
    """They fall from the hanging threads as our face pushes through (9.1 to 10 s). Three run down right in front of the eye."""
    NEAR = [(9.34, -.055, .235), (9.57, .075, .28), (9.82, -.015, .21)]          # film second, metres to the right, metres in front
    def __init__(s, n=64):
        r = rng(23); P0, t0, R = [], [], []; f = L.ROOT / "tex" / "walk_gap.npz"; at = np.load(f)["beard/at"][:, :3].astype(float) if f.exists() else np.array([[1.5, 7.6, -.4], [1.4, 8.0, -.4], [1.3, 8.8, -.45]]); tries = 0; fell = lambda u: 6.5 * math.log(math.cosh(u * G / 8.0))
        while len(R) < n and tries < 6000:                                        # each comes off a thread that our head is touching or has just let go
            tries += 1; t = 9.02 + 1.02 * r.beta(1.6, 1.5); e = L.eye_at(t)[0]; w = np.exp(-((at[:, 0] - e[0]) ** 2 + (at[:, 1] - e[1] - .30) ** 2) / (2 * .42 ** 2)) + 1e-9; Q = at[r.choice(len(at), p=w / w.sum())] + [r.normal(0, .08), r.normal(0, .08), -.12 - 1.25 * r.random() ** .7]; (x,), (y,), (z,) = L.screen(Q[None], t)
            if not (z > .30 and -120 < x < 2040 and -120 < y < 1200) or Q[2] < float(ground(Q[0], Q[1])) + .4: continue
            u = r.uniform(.05, .30); P0.append(Q + [0, 0, fell(u)]); t0.append(t - np.linalg.norm(Q - e) / C - u); R.append(.0011 * math.exp(r.normal(0, .28)))
        while len(R) < n: P0.append(np.array([0, 0, -60.0])); t0.append(0.0); R.append(.001)
        s.V0 = np.zeros((n + 3, 3))
        for k, (t, x, d) in enumerate(s.NEAR): e, y, a = L.eye_at(t); ri, u, fo = L.axes(y, a); q = e + ri * x + fo * d; P0.append(q + [0, 0, .34]); t0.append(t - d / C - .245); R.append(.0017); s.V0[n + k] = [.05, -.05, -.18]
        s.P0, s.t0, s.R = np.array(P0), np.array(t0), np.array(R); s.n = len(s.R); s.zg = ground(s.P0[:, 0], s.P0[:, 1])
    def pos(s, tau): u = np.clip(np.asarray(tau, float) - s.t0, 0, 1.4)[:, None]; return s.P0 + s.V0 * u - np.array([0, 0, 6.5]) * np.log(np.cosh(u * G / 8.0))
    def there(s, tau, P): return smooth(tau - s.t0, 0, .02) * (P[:, 2] > s.zg + .02)

# ------------------------------------------------------------------------------------------------ grit
class Grit:
    """Torn loose by the runner's feet and thrown at us faster than light. Each grain is seen only after it has gone by, and backwards."""
    def __init__(s, n=420):
        r = rng(24); s.n = n; s.t1 = PASS + .02 + .34 * r.beta(1.15, 2.6, n); T = r.uniform(.27, .52, n); s.t0 = s.t1 - T; x0 = plan.RUNNER["x"] + RUN_V * (s.t0 - PASS) + r.normal(0, .5, n); s.P0 = np.stack([x0, TRACK_Y - r.uniform(.2, 1.2, n), np.full(n, -5.86)], 1); E = np.array([L.eye_at(t)[0] for t in s.t1]); a, q = r.uniform(0, TAU, n), .10 + 1.9 * r.random(n) ** 1.2; aim = E + np.stack([q * np.cos(a), .25 + 0 * a, .75 * q * np.sin(a) + .10], 1); s.T = T; s.V = (aim - s.P0) / T[:, None]; s.V[:, 2] += G / 2 * T; s.R = np.clip(.0019 * np.exp(r.normal(0, .60, n)), .0006, .0085); s.tone = r.uniform(.5, 1.25, n)
    def at(s, u): u = u[:, None]; return s.P0 + s.V * u - np.array([0, 0, G / 2]) * u * u
    def now(s, t, eye):
        """Places seen now, and which grains show at all."""
        f = lambda u: s.t0 + u + np.linalg.norm(s.at(u) - eye, axis=1) / C - t; lo, hi = np.zeros(s.n), s.T.copy(); a, b = f(lo), f(hi); on = (a > 0) & (b < 0)
        for _ in range(26): m = (lo + hi) / 2; g = f(m) > 0; lo, hi = np.where(g, m, lo), np.where(g, hi, m)
        u = (lo + hi) / 2; return s.at(u), on * smooth(b, 0, -.02) * smooth(a, 0, .06)
class EyeGrains:
    """Grit that stuck to the clear film of our own eye. It is far too near to have edges or a shape: a few large, faint, round shades. Each sits for a moment, is pushed down by the tears, stops, goes on. All gone a second and a half after the burst, before anybody can take them for dirt on the ground."""
    NEAR = .30                                                                 # metres in front of the eye where the smudges are drawn
    def __init__(s, n=5):
        r = rng(25); s.n = n; s.t0 = PASS + .03 + .30 * np.sort(r.beta(1.0, 1.8, n)); P = []
        for k in range(n):                                                     # each in a part of the view of its own, few in the middle
            q = np.stack([r.uniform(-.92, .92, 60), r.uniform(-.30, .50, 60)], 1); d = np.min([np.hypot(*(q - p).T) for p in P] + [np.full(60, .55)], 0) * (.55 + .45 * smooth(np.hypot(q[:, 0], 1.4 * q[:, 1]), .10, .45)); P.append(q[int(np.argmax(d * r.uniform(.6, 1, 60)))])
        s.xy = np.array(P); s.r = np.clip(.17 * np.exp(r.normal(0, .35, n)), .10, .28); s.a = np.clip(.13 * (.17 / s.r) ** .7 * r.uniform(.7, 1.2, n), .06, .17); s.seed = r.uniform(0, 60, n); s.end = s.t0 + r.uniform(.85, 1.25, n)
        s.u = np.arange(0, 4, 1 / 60); hold, f, p, v = r.uniform(.08, .50, n), r.uniform(.7, 1.6, n), r.uniform(0, TAU, n), r.uniform(.16, .46, n); w = np.clip(.35 + np.sin(TAU * f[:, None] * s.u + p[:, None]), 0, 1.2) * smooth(s.u - hold[:, None], 0, .14) * v[:, None]; s.down = np.cumsum(w, 1) / 60
    def now(s, t):
        """Place on the film as slopes (right, up), size, strength."""
        u = np.clip(t - s.t0, 0, 3.9); g = np.array([np.interp(q, s.u, d) for q, d in zip(u, s.down)]); return s.xy[:, 0] * (1 + .10 * g), s.xy[:, 1] - g, s.r * (1 + .25 * g), s.a * smooth(t - s.t0, 0, .11) * (1 - smooth(t, s.end - .8, s.end))

# ------------------------------------------------------------------------------------------------ soft things: dust, breath, vapour
CLAY, STEAM = np.array([.40, .33, .26]), np.array([.86, .89, .93])                    # CLAY in the sun: 1.2 times the ledge (measured .39 .29 .20). Dust is never darker than the ground it was thrown up from
def sunny(P, R):
    """How much of the sun gets past the land to each puff, 0..1, from the baked heights (no rays in the picture: a see-through square that asks for the sun hits itself, and all dust came out as if in the shade)."""
    k = np.ones(len(P)); w = .12 + .35 * np.asarray(R)
    for d in (.5, 1, 1.7, 2.6, 3.7, 5, 6.5, 8.2, 10, 12): Q = P - L.SUN * d; k = np.minimum(k, smooth(Q[:, 2] - ground(Q[:, 0], Q[:, 1]), -w, w))
    return k
def rnd(i, k, j):
    """A random number that belongs to thing i in its life k: the same every time."""
    x = np.sin(np.asarray(i) * 127.1 + np.asarray(k) * 311.7 + j * 74.7) * 43758.5453; return x - np.floor(x)
class Soft:
    """Every emitter gives: places, radii, strength, colour, seed. Each puff as late as its distance."""
    def __init__(s):
        plan.eye(0.0); s.film = EyeGrains()
        s.gust = lambda x, t: np.clip(.45 + .55 * np.sin(.9 * t + .35 * x) + .35 * np.sin(2.1 * t - .8 * x + 1), 0, 1.4)
        s.runner_n = 150; r = rng(26); s.rx = np.linspace(-32, 30, s.runner_n) + r.normal(0, .2, s.runner_n); s.rr = r.random((s.runner_n, 6)); s.feet, s.breath = s._feet(), s._breaths()
    def _feet(s):
        """Where and when the near giants set a foot down, from their baked movement: own second, x, y, height of the clay, size."""
        return np.array([(t, x, y, z, g.size) for g in map(H.giant, ("hero", "under")) if H.ON and g for t, x, y, z in g.lands() if -6 < t < 20]).reshape(-1, 5)
    BREATHE = ("hero", "under", "bank", "calf")
    def _breaths(s, per=10):
        """Every breath the giants let out, in portions of the same amount of air: own second, place of the lips, which way they point, size, how fast the air comes (1: at rest), seed, which giant."""
        o = []
        for i, g in enumerate(map(H.giant, s.BREATHE)):
            if not (H.ON and g): continue
            b = g.D["breath"]
            for a, e in g.out():
                if not -14 < a < 21: continue
                k = np.flatnonzero((g.te >= a) & (g.te <= e)); air = b[k[0]] - b[k]; T = np.interp((np.arange(per) + .5) / per * air[-1], np.maximum.accumulate(air) + np.arange(len(k)) * 1e-9, g.te[k]); p, n, w = H.SEATS["mouth"]; P, F = g.carry(p, w, T), g.carry(n, w, T, turn=True); v = air[-1] / per / np.gradient(T) * 4.0
                o += [(t, *q, *f, g.size, c, i * 31.7 + j * 1.9 + a, i) for j, (t, q, f, c) in enumerate(zip(T, P, F, v))]
        return np.array(o, float).reshape(-1, 11)
    @staticmethod
    def top(x, y):
        """Height of the clay of the ledge, smoothed over a hand's breadth or two. Out past the ragged lip it simply goes on level, so that dust rolling over the lip never drops to the floor below."""
        return np.mean([np.clip(ground(x + a, y + b), .0, .30) for a in (-.22, 0, .22) for b in (-.22, 0, .22)], 0)
    @staticmethod
    def lives(t, eye, n, per, shift, back, place):
        """For puffs that are born again and again. Every life is a puff of its own (thing i, life k), so that none can jump between two lives while its light is under way.
        place(i, k, age) gives where it is. Returns i, k, age in seconds, length of life, places; only those that are there now."""
        i = np.repeat(np.arange(n), back); per, shift = per[i], shift[i]; k = np.floor((t - shift) / per).astype(int) - np.tile(np.arange(back), n); born = shift + k * per; te = np.full(len(i), t - 2.0)
        for _ in range(7): P = place(i, k, te - born); te = t - np.linalg.norm(P - eye, axis=1) / C
        age = te - born; on = (age > 0) & (age < per); P = place(i, k, age); return i[on], k[on], age[on], per[on], P[on]
    def edge(s, t, eye, n=56):
        """The wind comes up the wall and lifts dust off the lip of the ledge; it rolls towards us low over the clay."""
        q = np.arange(n); per = 1.9 + 1.3 * rnd(q, 0, 1)
        def place(i, k, age):
            a = np.clip(age / per[i], 0, 1); x = -6.5 + 12 * rnd(i, k, 3); y = LIP(x) - .10 + .25 * rnd(i, k, 4) + WIND[1] * (.75 + .5 * rnd(i, k, 5)) * age; xx = x + (WIND[0] + .25 * (rnd(i, k, 6) - .5)) * age; return np.stack([xx, y, s.top(xx, y) + .10 + .12 * np.sin(math.pi * a) + .16 * a * rnd(i, k, 7)], 1)
        i, k, age, per_, P = s.lives(t, eye, n, per, rnd(q, 0, 2) * per, 4, place); a = age / per_; A = .135 * s.gust(-6.5 + 12 * rnd(i, k, 3), rnd(q, 0, 2)[i] * per[i] + k * per[i]) * smooth(a, 0, .22) * (1 - smooth(a, .35, 1)) * (.6 + .8 * rnd(i, k, 8)); return P, .14 + .52 * a ** .8 * (.7 + .6 * rnd(i, k, 9)), A, np.tile(CLAY, (len(i), 1)), i * 3.1 + (k % 97) * 7.7
    def runner(s, t, eye):
        """The wall of dust the runner leaves along y = 24. The wind brings it towards us and thins it."""
        i = np.arange(s.runner_n); q = s.rr; born = PASS + (s.rx - plan.RUNNER["x"]) / RUN_V + .03 + .10 * q[:, 0]; te = np.full(s.runner_n, float(t))
        for _ in range(5): u = np.maximum(te - born, 0); slow = 1 - np.exp(-u / .5); P = np.stack([s.rx + 1.9 * slow * (.5 + q[:, 1]) * .8 + .16 * u, TRACK_Y + (q[:, 2] - .5) * 1.5 - (.95 + .35 * q[:, 3]) * (u - .8 * (1 - np.exp(-u / .8))) , -5.75 + .25 * q[:, 4] + (.35 + 1.0 * q[:, 4]) * slow + .05 * u], 1); te = t - np.linalg.norm(P - eye, axis=1) / C
        u = te - born; R = .30 + 1.25 * (1 - np.exp(-np.maximum(u, 0) / 1.7)) * (.7 + .6 * q[:, 5]) + .10 * np.maximum(u, 0); A = .27 * smooth(u, .05, .45) * np.exp(-np.maximum(u - .15, 0) / 1.5) * (1 - smooth(u, 4.5, 7.5)); return P, R, A * (.55 + .7 * q[:, 1]), np.tile(CLAY * (.80, .78, .75), (len(i), 1)), i * 1.7
    def steps(s, t, eye, per=3):
        """A giant sets its foot down: a low ring of dust runs out from under it."""
        if not len(s.feet): return [np.zeros((0, 3))] + [np.zeros(0)] * 2 + [np.zeros((0, 3)), np.zeros(0)]
        f = np.repeat(s.feet, per, 0); j = np.tile(np.arange(per), len(s.feet)); i = np.arange(len(f)); D = np.linalg.norm(f[:, 1:4] - eye, axis=1); u = t - D / C - f[:, 0]; on = (u > 0) & (u < 3.2); f, j, i, u = f[on], j[on], i[on], u[on]; a = TAU * (j / per + rnd(i, 0, 1)); o = (.55 + .75 * (1 - np.exp(-u / .35))) * f[:, 4]; z = f[:, 3]; P = np.stack([f[:, 1] + np.cos(a) * o + WIND[0] * u, f[:, 2] + np.sin(a) * o + .7 * WIND[1] * u, z + .11 + .10 * u], 1); return P, (.26 + .50 * (1 - np.exp(-u / .9))) * f[:, 4], .27 * smooth(u, 0, .42) * np.exp(-u / 1.0) * (1 - smooth(u, 2.2, 3.2)), np.tile(CLAY, (len(f), 1)), i * 2.3
    def giants(s, t, eye):
        """Their slow warm breaths, white in the low sun, taken along by the wind."""
        q = s.breath; te = np.full(len(q), t - 3.0)
        if not len(q): return [np.zeros((0, 3))] + [np.zeros(0)] * 2 + [np.zeros((0, 3)), np.zeros(0)]
        for _ in range(7): u = np.clip(te - q[:, 0], 0, 6); k = q[:, 7]; out = 1 - np.exp(-u / .5); P = q[:, 1:4] + q[:, 4:7] * (.70 * out * k * np.clip(q[:, 8], .5, 1.6))[:, None] + np.stack([(rnd(q[:, 9], 0, j) - .5) * .30 * out for j in (1, 2, 3)], 1) + np.array([WIND[0], .60 * WIND[1], .13]) * (u - .5 * out)[:, None]; te = t - np.linalg.norm(P - eye, axis=1) / C
        u = te - q[:, 0]; on = (u > 0) & (u < 5.5); P, u, k, q, te = P[on], u[on], k[on], q[on], te[on]; R = (.13 + .72 * (1 - np.exp(-u / 1.6)) * (.8 + .5 * rnd(q[:, 9], 0, 4))) * k; s.shade = np.ones(len(u))
        for i, n in enumerate(s.BREATHE):                                      # hardly there in the shade of its own head
            m = q[:, 10] == i
            if m.any(): s.shade[m] = H.giant(n).lit(P[m], te[m], R[m])
        return P, R, .20 * np.clip(q[:, 8], .5, 1.3) * smooth(u, 0, .4) * smooth(np.linalg.norm(P - q[:, 1:4], axis=1), .08, .42) * np.exp(-u / 1.25) * (1 - smooth(u, 3.8, 5.5)), np.tile(STEAM, (len(u), 1)), q[:, 9]
    def pool(s, t, eye, n=34):
        """Thin vapour that lies on the water in the hollow, where the wind does not reach."""
        q = np.arange(n); per = 9 + 6 * rnd(q, 0, 1)
        def place(i, k, age): a = np.clip(age / per[i], 0, 1); r = 6.2 * np.sqrt(rnd(i, k, 3)); b = TAU * rnd(i, k, 4) + .25 * a; return np.stack([4 + r * np.cos(b), 35 + r * np.sin(b), plan.WATER + .05 + .10 * rnd(i, k, 5) + .10 * a], 1)
        i, k, age, per_, P = s.lives(t, eye, n, per, rnd(q, 0, 2) * per, 3, place); a = age / per_; clear = smooth(np.hypot(P[:, 0] - eye[0], P[:, 1] - eye[1]), .7, 1.7); return P, .55 + .75 * rnd(i, k, 6) + .3 * a, .085 * np.sin(math.pi * a) ** 1.2 * clear * (.5 + .8 * rnd(i, k, 7)), np.tile(STEAM * .9, (len(i), 1)), i * 4.1 + (k % 97) * 1.3
    def smudges(s, t, eye, view):
        """The grit on our own eye (EyeGrains), as soft dark patches right in front of it."""
        x, y, R, A = s.film.now(t); r, u, f = view; k = s.film.NEAR; return eye + (f + x[:, None] * r + y[:, None] * u) * k, R * k, A, np.tile((.020, .015, .012), (s.film.n, 1)), s.film.seed
    def all(s, t, eye, view=None):
        """Places, radii, strength, colour, seed, height of the ground under each, how much sun it gets, how much it only adds light (1: takes nothing away from what is behind it).
        Breath and vapour only add light, dust takes away as much as the sun gives it: nothing soft can ever darken what is behind it. Nothing soft within 1.5 m of the eye (it would fill the picture), except the grit on the eye itself."""
        water = lambda x, y: np.full(len(x), plan.WATER); s.shade = None; o = [(s.edge(t, eye), s.top, 0, .25)] + ([(s.giants(t, eye), ground, 1, .04), (s.steps(t, eye), ground, 0, .25)] if H.ON else []) + ([(s.runner(t, eye), ground, 0, .25)] if t > PASS - .2 else []) + [(s.pool(t, eye), water, 1, .25)]; q = []
        for (P, R, A, c, k), base, adds, dark in o:                            # dark: how much of it is left in the shade
            if len(P): sun = np.ones(len(P)) if base is water else sunny(P, R); sun = sun * s.shade if dark == .04 else sun; d = np.linalg.norm(P - eye, axis=1); q.append((P, R, A * smooth(d, 1.5 + .5 * R, 3.2 + R) * (dark + (1 - dark) * sun), c, k, base(P[:, 0], P[:, 1]), sun, np.maximum(adds, 1 - sun)))
        if view is not None and PASS < t < PASS + 1.8: P, R, A, c, k = s.smudges(t, eye, view); q.append((P, R, A, c, k, np.full(len(P), -99.0), np.full(len(P), 9.0), np.zeros(len(P))))                    # sun 9: marks them as smooth
        return [np.concatenate([x[j] for x in q]) for j in range(8)]
