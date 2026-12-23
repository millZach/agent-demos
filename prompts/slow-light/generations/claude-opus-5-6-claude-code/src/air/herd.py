"""Places on the giants (the reachers) for whatever lives with them, read from their baked movement (giant/cache/calm/<name>.npz, else designb/moves/<name>.npz; giant/RIG.md). Plain numpy.
Everything here is given on my own time table TT (60 a second of the giant's own time). ON says whether the film has these bodies: without them nothing of mine may hover there."""
import json, math
import numpy as np
import flight as L
from flight import TT, smooth, blur
TOSUN = -L.SUN
try: from giant import cast_new as cast
except Exception as x: cast = None; print("air: giant/cast_new.py cannot be read:", repr(x)[:120])
ON = True                                                                      # False takes the company, the breath and the foot dust of the giants out of the film (the lead's go: 22 Dec, 16:24)
# places of the standing pose, for what flies round them or starts there: place, which way is out, bones and weights
SEATS = dict(
    rump=((0, -1.54, 4.407), (0, -.15, .99), {"loin": 1.0}), loin=((0, -.94, 4.397), (0, 0, 1.0), {"loin": .9, "root": .1}), middle=((0, -.05, 4.563), (0, -.52, .86), {"root": .75, "loin": .15, "chest": .10}),
    withers=((0, .55, 5.007), (0, -.48, .88), {"chest": .51, "root": .34, "bladeL": .075, "bladeR": .075}), mouth=((0, 4.72, 7.30), (0, .89, -.45), {"head": 1.0}))
# where one can sit: single points of the finished hide, relief included, on the side we see (hero its right, under its left), clear of the mane, which begins at y .79 (air/tests/seats.py finds them)
HIDE = dict(
    hero=dict(withers=((.0458, .4743, 4.955), (.084, -.583, .808), {"chest": .477, "root": .436, "bladeR": .058, "bladeL": .029}), back=((.0808, .1195, 4.6211), (.15, -.468, .871), {"root": .737, "chest": .205, "loin": .058}), rump=((.1866, -1.2399, 4.3742), (.326, .101, .94), {"loin": 1.0})),
    under=dict(withers=((-.0376, .4748, 4.9552), (-.068, -.585, .809), {"chest": .477, "root": .436, "bladeL": .056, "bladeR": .031}), rump=((-.1801, -1.2402, 4.3753), (-.316, .102, .943), {"loin": 1.0})))
FEET = dict(FL=(-.80, 1.66), FR=(.80, 1.66), HL=(-.76, -1.64), HR=(.76, -1.64))      # middle of the ball of each foot, standing
def level(x, y):
    """Height of the clay a giant stands on, as giant/ sees it; without its file my own baked ground."""
    try: return float(cast.ground(x, y))
    except Exception: from crew import ground; return float(ground(x, y))
class Giant:
    def __init__(s, name):
        f = L.ROOT / "giant" / "cache" / "calm" / f"{name}.npz"; f = f if f.exists() else L.ROOT / "designb" / "moves" / f"{name}.npz"          # the movement the film shows (giant/calm.py), taken as giant/api.py takes it
        with np.load(f, allow_pickle=True) as z: s.te = z["te"].astype(float); s.bones = [str(b) for b in z["bones"]]; s.M = z["M"].astype(float); s.size = float(z["size"]); p0 = z["place"][0].astype(float); s.D = {str(k): z["drive"][:, i].astype(float) for i, k in enumerate(z["drive_names"])}
        s.name = name; at = cast.GIANTS.get(name, {}).get("at") if cast else None
        if at is not None and np.abs(np.subtract(at, p0[[0, 1, 3]])).max() > .02:      # its place was changed after the movement was made: carried over there, exactly as giant/api.py does it
            a = math.radians(at[2] - p0[3]); c, n = math.cos(a), math.sin(a); R = np.array([[c, n, 0], [-n, c, 0], [0, 0, 1.0]]); s.M = np.einsum("ij,tbjk->tbik", R, s.M); s.M[..., 3] += np.array([at[0], at[1], level(at[0], at[1]) - cast.PRESS * s.size]) - R @ p0[:3]
    def carry(s, p, bones, t=TT, turn=False):
        """Where a point (or, with turn, a direction) of the standing pose is at own times t: (len(t), 3)."""
        x = np.clip((np.asarray(t, float) - s.te[0]) * 30, 0, len(s.te) - 1.001); i = x.astype(int); f = (x - i)[:, None]; o = 0
        for b, w in bones.items(): m = s.M[:, s.bones.index(b)]; q = m[:, :, :3] @ np.asarray(p, float) + (0 if turn else m[:, :, 3]); o = o + w * (q[i] * (1 - f) + q[i + 1] * f)
        return o
    def seat(s, where, turn=0.0):
        """A place to sit on the hide: the point, which way is up there and which way the guest looks (turn degrees from the giant's own front), over TT."""
        p, n, b = HIDE.get(s.name, {}).get(where) or SEATS[where]; p, n = np.array(p, float), np.array(n, float); n /= np.linalg.norm(n); a = math.radians(turn); f = np.array([math.sin(a), math.cos(a), 0]); f = f - (f @ n) * n; unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9); return s.carry(p, b), unit(s.carry(n, b, turn=True)), unit(s.carry(f, b, turn=True))
    def lit(s, P, t, R):
        """How much of the sun gets past its own head, neck and trunk to soft things of radius R at places P at own times t: 0..1."""
        k = np.ones(len(P))
        for b in balls(): v = s.carry(b["at"], b["bones"], t) - P; u = v @ TOSUN; d = np.linalg.norm(v - u[:, None] * TOSUN, axis=1); r = b["r"] * s.size; k = np.minimum(k, np.where(u > 0, smooth(d, .75 * r, 1.15 * r + .35 * R), 1))
        return k
    def out(s):
        """Its breaths out: own times from .. to, of those that are more than a sigh."""
        b = s.D["breath"]; d = np.diff(b) < 0; e = np.diff(np.r_[0, d.astype(int), 0]); return [(s.te[i], s.te[min(j, len(b) - 1)]) for i, j in zip(np.flatnonzero(e > 0), np.flatnonzero(e < 0)) if b[i] - b[min(j, len(b) - 1)] > .25]
    def lands(s):
        """Where and when a foot comes down: own time, x, y, z."""
        o = []
        for q, (x, y) in FEET.items(): l = s.D["load" + q]; t = s.te[1:][(l[1:] > 0) & (l[:-1] <= 0)]; P = s.carry((x, y, .03), {"foot" + q: 1.0}, t) if len(t) else np.zeros((0, 3)); o += [(a, *p) for a, p in zip(t, P)]
        return o
_b = []
def balls():
    """Head, neck and trunk as a few balls (air/tests/balls.py)."""
    if not _b:
        f = L.ROOT / "air" / "cache" / "giant_balls.json"; _b.append(json.loads(f.read_text()) if f.exists() else [])
    return _b[0]
_g = {}
def giant(name):
    """None where its movement is not there yet."""
    if name not in _g:
        try: _g[name] = Giant(name)
        except (OSError, KeyError, ValueError) as x: _g[name] = None; print("air: no movement for", name, repr(x)[:80])
    return _g[name]

# ------------------------------------------------------------------------------------------------ flyers that live with them
# seat: where it sits; stay: own times it comes down and leaves (nothing: always in the air); ring: how it goes round when it flies: radii, height over the shoulders, seconds for one round, where it begins. train: so many more follow
GUESTS = [
    # three sit on the hero's back. When the leaf tears off (own .46) the jerk goes through its body: two are up (we see it at 5.3 s), then the third, go round behind the shoulders and come down again
    dict(giant="hero", seat="withers", turn=165, size=1.05, stay=[(-20, .56), (5.0, 40)], ring=dict(over="middle", r=(2.0, 1.6), up=1.7, per=6.1, at=.15)),
    dict(giant="hero", seat="back", turn=40, size=.95, stay=[(-20, .50), (6.4, 40)], ring=dict(over="middle", r=(2.3, 1.7), up=2.3, per=6.6, at=.42)),
    dict(giant="hero", seat="rump", turn=-150, size=1.0, stay=[(-20, .74), (4.2, 40)], ring=dict(over="rump", r=(1.9, 1.6), up=1.3, per=5.8, at=.80)),
    # two hunt the gnats over its back
    dict(giant="hero", train=1, size=1.05, ring=dict(over="loin", r=(2.6, 2.0), up=3.0, per=8.2, at=.65)),
    # the one we overtake: two ride on it, one goes round
    dict(giant="under", seat="withers", turn=20, size=1.05, stay=[(-20, 40)]), dict(giant="under", seat="rump", turn=185, size=.95, stay=[(-20, 40)]),
    dict(giant="under", size=1.0, ring=dict(over="middle", r=(2.5, 1.8), up=2.0, per=6.8, at=.55)),
    # far off on the river's bank: a pair goes round, two specks that give the animal its size
    dict(giant="bank", train=1, size=1.1, ring=dict(r=(3.6, 2.6), up=2.4, per=8.6, at=.10)),
]
def round_(g, ring, r):
    """Its way round a place on the back, half a second or so behind the giant's own movement. Neck and ears must stay clear of it (air/tests/clash.py)."""
    C = blur(g.carry(*SEATS[ring.get("over", "withers")][::2]), 1.6); a = 2 * math.pi * (TT / ring["per"] + ring["at"]); w = L.wobble(r, (.5, .5, .38), .10, .55, 5); k = 1 + .16 * np.sin(.53 * TT + r.uniform(0, 6)); return C + np.stack([ring["r"][0] * k * np.cos(a), ring["r"][1] * k * np.sin(a), ring["up"] + .35 * np.sin(2 * a + 1.0)], 1) + w

# ------------------------------------------------------------------------------------------------ gnats over their warm backs
SWARMS = [                                                                     # giant, over which place, how high over the skin, how wide, how many, size
    dict(giant="hero", over="withers", up=1.15, r=.62, n=40, size=1.25), dict(giant="hero", over="rump", up=.85, r=.45, n=18, size=1.15),
    dict(giant="under", over="middle", up=.95, r=.55, n=28, size=1.1)]
class Swarms:
    """A loose ball, thick in the middle. Each gnat dances up quickly and sinks slowly, on a place of its own that drifts about in the ball."""
    def __init__(s):
        P, k, z, C = [], [], [], []; i = 0
        for j, d in enumerate(SWARMS):
            g = giant(d["giant"]) if ON else None; r = np.random.default_rng([2026, 41, j]); C.append(blur(g.carry(*SEATS[d["over"]][::2]), 1.3) + [0, 0, d["up"]] + L.wobble(r, (.22, .22, .12), .07, .4, 5) if g else np.zeros((len(TT), 3)) + (0, 0, -80.0)); n = d["n"]; v = r.normal(0, 1, (n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); P.append(v * (d["r"] * 1.55 * r.random((n, 1)) ** .62) * [1, 1, .8]); k += [j] * n; z.append(d["size"] * r.uniform(.8, 1.2, n))
        s.c = L.Table(np.array(C)); s.b, s.k, s.size = np.concatenate(P), np.array(k), np.concatenate(z); s.n = len(s.k); r = np.random.default_rng([2026, 42]); u = lambda a, b, *m: r.uniform(a, b, (s.n, *m)); s.f, s.p, s.a = u(.10, .26, 3), u(0, 6.283, 3), u(.10, .30, 3); s.f2, s.p2, s.a2 = u(.7, 1.9, 3), u(0, 6.283, 3), u(.012, .040, 3); s.fz, s.pz, s.az = u(.62, 1.05), u(0, 6.283), u(.09, .20)
    def pos(s, tau, who=None):
        w = np.arange(s.n) if who is None else who; t = np.asarray(tau, float); T = t[:, None]; a = 6.283 * s.fz[w] * t + s.pz[w]; P = s.c.at(t, s.k[w]) + s.b[w] + s.a[w] * np.sin(6.283 * s.f[w] * T + s.p[w]) + s.a2[w] * np.sin(6.283 * s.f2[w] * T + s.p2[w]); P[:, 2] += s.az[w] * (np.sin(a) + .28 * np.sin(2 * a + .6)); return P
