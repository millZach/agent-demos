"""Which small animals the film has, where each one is and what it does (bodies: beasts.py). Plain numpy tables over own time, the same every time.
Few and well placed. Each has a reason to be there: the flyers hunt the gnats round the giants and drink at the pool, the hoppers feed at the rim and listen for steps, the walkers clear away what is dry."""
import math
import numpy as np
import flight as L, beasts as B, herd as H
from flight import TT, FS, smooth, blur, wobble, spline
from crew import ground, seat, rng, M, TAU
G = 9.8
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def way(deg): a = np.radians(deg); return np.stack([np.sin(a), np.cos(a), 0 * a], -1)
def glances(r, amp, every, quick=.13, first=None):
    """A head that is still, then turned at once to somewhere else: (M,)."""
    o, now, t = np.zeros(M), 0.0, L.T0 + r.uniform(0, every)
    while t < L.T1: new = r.normal(0, amp); o += (new - now) * smooth(TT, t, t + quick * r.uniform(.8, 1.4)); now = new; t += r.uniform(.4, 1.6) * every
    return o
# ------------------------------------------------------------------------------------------------ flyers
# Knots as in flight.path_of: ("d", film second, degrees right, degrees up, metres) as seen from our eye; ("w", own second, x, y, z). train: so many more follow, whiskers on the tail of the one in front.
FLYERS = [
    # the opening: one comes in over the rim, low over the clay, its shadow running after it, and lands near the hoppers. It sits and listens, and is off with them when it feels our weight shift
    dict(size=1.15, open=2.5, knots=[("w", -3.6, 5.2, 13.0, .7), ("w", -2.5, 3.6, 10.3, 1.05), ("w", -1.5, 2.2, 8.0, .95), ("w", -.6, 1.15, 6.1, .66), ("w", .30, .15, 4.95, .52), ("w", 1.15, -.70, 4.52, .46), ("w", 1.75, -1.22, 4.68, .38)],
         sit=dict(at=(-1.62, 5.26), turn=-32, down=2.40, up=5.00, out=[("w", 5.55, -2.25, 6.15, .80), ("w", 6.2, -3.2, 7.4, 1.5), ("w", 7.4, -5.4, 9.7, 2.6), ("w", 9.5, -9.5, 13.5, 3.6)])),
    # two high up against the dark mountains, nose to tail, on their way to the giants
    dict(size=1.2, train=1, open=2.5, knots=[("d", -2.2, 62, 5.5, 9.0), ("d", -.6, 43, 7.4, 7.2), ("d", 1.1, 19, 9.4, 6.0), ("d", 2.6, -2.8, 9.8, 5.7), ("d", 3.8, -19, 8.0, 6.5), ("d", 5.0, -29, 5.4, 8.6), ("d", 6.6, -35, 4.6, 11.5), ("d", 9.0, -40, 5.5, 15)]),
    # one flies along the ledge in our direction, slower than we run: we overtake it on our left at 7.9 s and see its back and wings close by
    dict(size=1.0, knots=[("w", 1.6, -5.6, .2, 2.5), ("w", 3.0, -3.9, 1.6, 2.35), ("w", 4.2, -2.7, 2.7, 2.35), ("w", 5.2, -1.85, 3.65, 2.38), ("w", 6.0, -1.32, 4.55, 2.42), ("w", 6.8, -1.02, 5.5, 2.45), ("w", 7.6, -1.15, 6.5, 2.5), ("w", 8.6, -1.9, 7.6, 2.55), ("w", 10, -3.8, 8.8, 2.3)]),
    # in the gap, past us on the right
    dict(size=.95, knots=[("w", 6.2, 6.4, 16.8, -1.6), ("w", 7.6, 4.3, 14.6, -2.0), ("w", 8.8, 2.95, 12.9, -2.3), ("w", 9.8, 2.25, 11.2, -2.45), ("w", 10.6, 2.15, 9.6, -2.35), ("w", 11.6, 2.6, 7.6, -1.7), ("w", 13, 4.2, 5.2, -.4)]),
    # low over the floor where the runner will pass; it feels the ground shake and is gone before we know why
    dict(size=1.05, knots=[("w", 8.8, 4.2, 25.5, -3.2), ("w", 10.2, 2.4, 23.4, -4.1), ("w", 11.4, .9, 22.6, -4.5), ("w", 12.4, .2, 22.2, -4.45), ("w", 13.0, .55, 21.7, -4.2), ("w", 13.6, 2.1, 21.2, -3.5), ("w", 14.3, 4.9, 20.5, -2.3), ("w", 16, 12.5, 18.5, .6)]),
    # after the runner: two come through its dust and hang over the torn clay, picking up what its feet have thrown out; by on our right at 18.2 s
    dict(size=1.05, train=1, knots=[("w", 11.4, 9.6, 36.0, -1.6), ("w", 12.9, 7.4, 32.0, -2.2), ("w", 14.2, 5.2, 28.8, -2.5), ("w", 15.3, 3.5, 26.5, -2.75), ("w", 16.3, 2.45, 25.1, -2.85), ("w", 17.2, 2.35, 24.6, -2.85), ("w", 18.1, 3.05, 25.0, -2.7), ("w", 19.4, 4.9, 25.4, -2.2), ("w", 21.6, 9.2, 25.0, -1.0)]),
    # at the pool: it dips to drink on the far side and goes away over the water
    dict(size=1.0, knots=[("w", 14.6, 11.5, 38.0, -2.6), ("w", 16.2, 8.6, 36.2, -4.1), ("w", 17.4, 6.5, 35.2, -5.2), ("w", 18.3, 5.0, 34.6, -5.3), ("w", 19.3, 3.2, 34.9, -4.6), ("w", 20.6, .6, 36.2, -3.4), ("w", 23, -4.8, 39.6, -1.8)]),
]
class Thrower:
    """Anything whose late shadow falls on the ground. Needs s.t (its table)."""
    def pos(s, tau): return s.t.at(tau)[:, :3]
    def shadows(s):
        """Where the shadow lies that it throws at each own moment, and how far the light goes on from the animal to there."""
        P = s.t.P[..., :3].astype(float); G = P.copy()
        for _ in range(4): s.sunway = np.maximum(P[..., 2] - ground(G[..., 0], G[..., 1]), 0) / -L.SUN[2]; G = P + L.SUN * s.sunway[..., None]
        s.fall = G; s.edge = np.linalg.norm(np.diff(G, axis=1), axis=2) >= .8
    def past(s, n, k, t, eye, more=.45):
        """The shadow of animal n is just over an edge (between its own moments k and k + 1). For a moment it goes on as if the ground did, so that it slides off the edge by itself instead of being gone from one picture to the next, and it comes in the same way from the foot of the edge. The double throws its real shadow on the real ground all the time."""
        m = int(more * FS)
        for own, z, i in ((np.arange(k, min(k + m, M - 1) + 1), s.fall[n, k, 2], 0), (np.arange(max(k + 1 - m, 0), k + 2), s.fall[n, k + 1, 2], -1)):
            P = s.t.P[n, own, :3].astype(float); w = np.maximum(P[:, 2] - z, 0) / -L.SUN[2]; f = TT[own] + (w + np.linalg.norm(P + L.SUN * w[:, None] - eye, axis=1)) / L.C - t; j = np.flatnonzero((f[1:] > 0) & (f[:-1] <= 0))
            if len(j): j = j[i]; return TT[own[j]] - f[j] / (f[j + 1] - f[j]) / FS, True
        return 0.0, False
    line = None
    def follow(s, rate=60, span=.2):
        """The own time of every shadow along the whole film. Where a younger shadow takes over from an old one, and at a low edge like the shore of the pool, it jumps by up to .4 s and the shadow with it by a metre, from one picture to the next. Here the shadow hurries there within a fifth of a second instead. Longer jumps are other shadows far away: those stay as they are."""
        ts = np.arange(-.2, 25.3, 1 / rate); A = [s.young(t, L.eye_at(t)[0]) for t in ts]; tau, on = np.array([a for a, _ in A]), np.array([b for _, b in A]); m = int(span * rate / 2); w = np.hanning(2 * m + 3)[1:-1]; w /= w.sum()
        for n in range(s.n):
            q = tau[:, n].copy(); cut = np.flatnonzero((on[1:, n] != on[:-1, n]) | (np.abs(np.diff(q)) > .6)) + 1
            for a, b in zip(np.r_[0, cut], np.r_[cut, len(ts)]):
                if on[a, n] and b - a > m + 1: tau[a:b, n] = np.convolve(np.pad(q[a:b], m, mode="reflect", reflect_type="odd"), w, "valid")
        s.line = ts, tau, on, rate
    def shade_time(s, t, eye):
        """Own time of each shadow we see now, and whether there is one: along the film from its table (see follow), for any other eye straight from the light."""
        if not -.2 < t < 25.2 or np.linalg.norm(np.asarray(eye, float) - L.eye_at(t)[0]) > .02: return s.young(t, eye)
        if s.line is None: s.follow()
        ts, tau, on, rate = s.line; j = (t - ts[0]) * rate; k = min(int(j), len(ts) - 2); u = j - k; a, b = on[k], on[k + 1]; same = a & b & (np.abs(tau[k + 1] - tau[k]) < .3)
        return np.where(same, tau[k] * (1 - u) + tau[k + 1] * u, tau[k] if u < .5 else tau[k + 1]), a if u < .5 else b
    def young(s, t, eye):
        """Own time of the shadow we see now. Light this slow can bring two shadows of one animal at once, an old one from the deep floor and a young one from the ledge: this gives the young one, and whether there is one: a shadow that has slid off the edge of the ledge is gone until its light comes back from the floor."""
        f = TT + (s.sunway + np.linalg.norm(s.fall - eye, axis=2)) / L.C - t; c = (f[:, 1:] > 0) & (f[:, :-1] <= 0); k = c.shape[1] - 1 - np.argmax(c[:, ::-1], 1); i = np.arange(s.n); a, b = f[i, k], f[i, k + 1]; tau, on = TT[k] - a / np.where(b == a, 1, b - a) / FS, c.any(1) & ~s.edge[i, k]
        for n in np.flatnonzero(c.any(1) & s.edge[i, k]): tau[n], on[n] = s.past(n, k[n], t, np.asarray(eye, float))
        return tau, on
def guest(d, r):
    """One that lives with a giant: its path, and its seat on the living skin (own times it comes down and leaves, up there, ahead there). On its seat it goes with every step and breath of the giant."""
    g = H.giant(d["giant"]); ring = H.round_(g, d["ring"], r) if "ring" in d else None
    if "seat" not in d: return ring, None
    S, n, f = g.seat(d["seat"], d.get("turn", 0.0)); on = (d["stay"], n, f)
    if ring is None: return S, on
    off, hop = np.ones(M), np.zeros(M)
    for down, up in d["stay"]:
        u, v = TT - up, down - TT; off = off * np.where(TT < (down + up) / 2, smooth(v, 0, 2.3), smooth(u, 0, 1.9)); hop = np.maximum(hop, np.maximum(.17 * smooth(u, 0, .20) * (1 - smooth(u, .5, 1.7)), .13 * smooth(v, 0, .40) * (1 - smooth(v, .6, 1.8))))
    return S + (ring - S) * off[:, None] + n * hop[:, None], on
class Flyers(Thrower):
    """P 0:3, up 3:6, ahead 6:9, beat 9 (turns), strength 10, shut 11, look 12, ears 13, legs out 14."""
    def __init__(s, more=None):
        T, Z = [], []; more = [d for d in H.GUESTS if H.ON and H.giant(d["giant"])] if more is None else more
        for i, d in enumerate([*FLYERS, *more]):
            r = rng(31, i); k = d.get("size", 1.0); on = None
            if "giant" in d: P, on = guest(d, r)
            else: q = L.path_of(d["knots"]); air = np.ones((M, 1))
            if "sit" in d:
                a = d["sit"]; z, up = seat(*a["at"], .03 * k); at = np.array([*a["at"], z]); h = way(a["turn"]); on = ([(a["down"], a["up"])], up[None], unit(h - (h @ up) * up)[None]); q = np.vstack([q, [[a["down"] - .30, *(at - .17 * h + (0, 0, .11))], [a["down"], *at]]]); air = (1 - smooth(TT, a["down"] - .7, a["down"] - .05) * (1 - smooth(TT, a["up"] + .05, a["up"] + .8)))[:, None]; P = np.where((TT < a["down"])[:, None], spline(q[:, 0], q[:, 1:], TT), at); q = np.vstack([[[a["up"], *at], [a["up"] + .20, *(at + .09 * h + (0, 0, .17))]], L.path_of(a["out"])]); P = np.where((TT > a["up"])[:, None], spline(q[:, 0], q[:, 1:], TT), P)
            elif "giant" not in d: P = spline(q[:, 0], q[:, 1:], TT)
            if "giant" not in d: P = P + wobble(r, np.array([.045, .045, .035]) * k, .30, 1.4, 6) * air
            for j in range(1 + d.get("train", 0)):
                r = rng(32, i, j); Q = P
                if j: S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; Q = np.stack([np.interp(S - .236 * k * j, S, P[:, c]) for c in range(3)], 1) + wobble(r, (.010, .010, .010), .5, 2.0, 5) - np.array([0, 0, .016 * j])
                q_ = fly(r, Q, k); q_ = perch(q_, on[0], k, r, *on[1:]) if on else q_; T.append(q_); Z.append(k * (1 - .06 * j))
                if "open" in d: t = d["open"]; e = L.eye_at(t)[0]; ta = L.seen(lambda x: np.stack([np.interp(x, TT, Q[:, c]) for c in range(3)], 1), t, e, 1)[0]; q_[:, 9] += .62 - .10 * j - np.interp(ta, TT, q_[:, 9])          # wings spread on the way down at that moment of the film
        s.flying = len(T); s.t, s.size, s.n = L.Table(np.array(T)), np.array(Z), len(Z); s.shadows()
def fly(r, P, k):
    """How a flyer holds itself along a path (M, 3): beats, short glides, leaning into every turn, nose up when slow."""
    v = blur(np.gradient(P, 1 / FS, axis=0), .34); a = blur(np.gradient(v, 1 / FS, axis=0), .34); sp = np.linalg.norm(v, axis=1, keepdims=True); f = v / np.maximum(sp, .2); f = unit(f * (1, 1, .75)); lat = a - (a * f).sum(1, keepdims=True) * f; up = unit(np.array([0, 0, 9.8]) + 1.7 * lat); slow = 1 - smooth(sp, .8, 3.5); nose = unit(f + up * (.05 + .24 * slow)); up = unit(up - (up * nose).sum(1, keepdims=True) * nose); w = wobble(r, (1, 1, 1), .16, .9, 6); beat = np.maximum(smooth(w[:, 0], -1.25, -.75), smooth(v[:, 2], .10, .45)); hz = 8.6 / math.sqrt(k) * (1 + .05 * w[:, 1]); return np.concatenate([P, up, nose, np.cumsum(hz * (.25 + .75 * beat))[:, None] / FS + r.uniform(), beat[:, None], np.zeros((M, 1)), .16 * w[:, 2:], .10 * np.sin(1.3 * TT + r.uniform(0, 6))[:, None], np.zeros((M, 1))], 1)

def perch(q, stays, k, r, n, f):
    """Landing, sitting and leaving, written into the table of a flyer whose path stands still (or goes with its seat) in between: it flares with the nose up and the feet out, touches down, shuts its fans; leaving, it springs, and the first strokes are deep.
    stays: own times it comes down and leaves; n, f: up and ahead at the seat, one or one per moment."""
    shut = leg = hold = flare = kick = np.zeros(M)
    for t0, t1 in stays:
        on = lambda a0, a1, b0, b1: smooth(TT, t0 + a0, t0 + a1) * (1 - smooth(TT, t1 + b0, t1 + b1)); shut, leg, hold = np.maximum(shut, on(.00, .26, -.04, .12)), np.maximum(leg, on(-.36, -.10, .05, .32)), np.maximum(hold, on(-.14, .12, -.02, .18)); flare = np.maximum(flare, smooth(TT, t0 - .46, t0 - .14) * (1 - smooth(TT, t0 - .08, t0 + .12)) + .5 * smooth(TT, t1, t1 + .10) * (1 - smooth(TT, t1 + .15, t1 + .45))); kick = np.maximum(kick, smooth(TT, t1 - .1, t1) * (1 - smooth(TT, t1 + 1.0, t1 + 1.4)))
    up, nose = q[:, 3:6], q[:, 6:9]; nose = unit(nose * (1 - hold[:, None]) + f * hold[:, None] + up * (.85 * flare)[:, None]); up = unit(up * (1 - hold[:, None]) + n * hold[:, None]); up = unit(up - (up * nose).sum(1, keepdims=True) * nose)
    q[:, 3:6], q[:, 6:9] = up, nose; q[:, 2] += .0265 * k * (1 - shut); q[:, 10] = np.maximum(q[:, 10], np.maximum(leg, kick)); q[:, 11] = shut; q[:, 12] = q[:, 12] * (1 - shut) + glances(r, .50, .95) * shut; q[:, 13] = q[:, 13] * (1 - shut) + .35 * glances(r, .6, .7, .09) * shut; q[:, 14] = leg; return q

# ------------------------------------------------------------------------------------------------ hoppers
# x, y, which way it faces (degrees), size, jumps: (own second it leaves the ground, which way, how far, how high)
HOPPERS = [
    dict(x=-.94, y=4.12, turn=118, size=1.7, go=[(5.04, -20, 1.00, .27), (5.70, -42, 1.05, .30), (6.36, -122, .80, .20)]), dict(x=-1.20, y=3.96, turn=62, size=1.5, go=[(5.13, -34, 1.05, .30), (5.82, -55, 1.00, .25), (6.44, -130, .80, .22)]),      # the pair of the opening: they feel our weight shift before the first step and are off along the rim; we see it 1.2 s later
    # three on the floor. These feel the runner's feet through the ground long before anyone can see it, and make for us, away from its way. Every landing is on an even plate of the baked ground
    dict(x=-.65, y=21.45, turn=40, size=1.6, go=[(13.05, -97, 1.06, .28), (13.62, -88, 1.04, .34), (14.25, -84, 1.01, .30)]), dict(x=1.92, y=21.29, turn=-80, size=1.5, go=[(13.12, 62, 1.17, .30), (13.74, 97, 1.23, .30), (14.38, 84, 1.34, .32)]), dict(x=.55, y=22.6, turn=200, size=1.35, go=[(13.20, 159, .77, .24), (13.70, 132, 1.10, .30), (14.30, 108, 1.22, .30)]),
    dict(x=5.03, y=30.27, turn=-50, size=1.5, go=[(18.62, 102, .79, .24), (19.22, 79, .81, .28)]),                      # listens at the pool's rim until we come
]
class Hoppers(Thrower):
    """P 0:3, up 3:6, ahead 6:9, leap 9, crouch 10, look 11, ears 12, nose up 13 (radians), tail up 14 (radians)."""
    def __init__(s):
        T, Z = [], []
        for i, d in enumerate(HOPPERS):
            r = rng(33, i); k = d["size"]; z, n = seat(d["x"], d["y"], .03 * k); at = np.array([d["x"], d["y"], z]); P = np.tile(at, (M, 1)); U = np.tile(n, (M, 1)); head = np.full(M, float(d["turn"])); leap, crouch, nose = np.zeros(M), np.zeros(M), np.zeros(M); now = float(d["turn"])
            for when, turn, far, high in d["go"]:
                turn = now + (turn - now + 180) % 360 - 180; e = at[:2] + way(turn)[:2] * far; ze, ne = seat(e[0], e[1], .03 * k); vz = math.sqrt(2 * G * (high + max(ze - at[2], 0))); T_ = (vz + math.sqrt(max(vz * vz + 2 * G * (at[2] - ze), .01))) / G; e = np.array([*e, ze]); u = TT - when; m = (u >= 0) & (u < T_); q = u[m][:, None]; P[m] = at + np.concatenate([(e - at)[None, :2] * q / T_, vz * q - G / 2 * q * q], 1); P[u >= T_] = e; U = np.where((u >= T_)[:, None], ne, np.where(m[:, None], [0, 0, 1.0], U)); head += (turn - now) * smooth(u, -.17, -.02); leap = np.maximum(leap, smooth(u, -.03, .07) * smooth(u, T_ + .01, T_ - .10)); crouch = np.maximum(crouch, smooth(u, -.18, -.06) * smooth(u, .02, -.03)); crouch = np.maximum(crouch, .9 * smooth(u, T_ - .02, T_ + .04) * smooth(u, T_ + .22, T_ + .06)); p_ = np.arctan2(vz - G * u, far / T_); nose += np.where(m, np.where(p_ > 0, .80, .30) * p_, 0); at, now = e, turn
            U = unit(blur(U, .10)); nose = blur(nose[:, None], .08)[:, 0]; wag = np.clip(1.25 * (np.interp(TT - .10, TT, nose) - nose), -.7, .9); h = way(head); f = unit(h - (h * U).sum(1, keepdims=True) * U); still = 1 - np.maximum(leap, crouch); T.append(np.concatenate([P, U, f, np.stack([leap, crouch, glances(r, .38, 1.5) * still, .30 * glances(r, .6, 1.1, .09) * still - .25 * crouch, nose, wag], 1)], 1)); Z.append(k)
        s.t, s.size, s.n = L.Table(np.array(T)), np.array(Z), len(Z); s.shadows()

# ------------------------------------------------------------------------------------------------ walkers and their tracks
WALKERS = [                                                                    # a place it passes, the moment it is there, which way (degrees), speed, size; reach: how far it may go on either side of that place (stones and cracks), marks: whether the ground takes its tracks
    dict(x=.62, y=3.95, t=2.6, turn=-58, v=.050, size=1.5), dict(x=-1.25, y=17.6, t=11.6, turn=35, v=.060, size=1.5), dict(x=1.35, y=21.2, t=14.4, turn=150, v=.055, size=1.6),
    dict(x=4.01, y=30.29, t=20.8, turn=-14, v=.022, size=1.0, reach=.10, marks=False), dict(x=4.72, y=29.32, t=19.0, turn=75, v=.040, size=1.1, reach=.33)]      # on the slab at the pool, to the right of where our hand will come down; on the plate before it
class Walkers:
    """P 0:3, up 3:6, ahead 6:9, walk 9 (turns), feelers 10."""
    def __init__(s):
        T, Z, s.rows = [], [], []
        for i, d in enumerate(WALKERS):
            r = rng(21, i); k = d["size"]; u = np.arange(-1.6, 1.6, .01); a = math.radians(d["turn"]) + .55 * np.sin(2.1 * u + r.uniform(0, 6)) + .30 * np.sin(5.3 * u + r.uniform(0, 6)); a -= a[len(u) // 2] - math.radians(d["turn"]); X = np.stack([np.cumsum(np.sin(a)) * .01, np.cumsum(np.cos(a)) * .01], 1); X += np.array([d["x"], d["y"]]) - X[len(u) // 2]
            gate = smooth(wobble(r, (1, 1, 1), .10, .55, 5)[:, 0], -.75, .05); go = np.cumsum(d["v"] * gate) / FS; go -= np.interp(d["t"], TT, go); far = d.get("reach", 1.5); go = far * np.tanh(go / far) if far < 1 else np.clip(go, -far, far); x, y, h = (np.interp(go, u, q) for q in (X[:, 0], X[:, 1], a)); e = .018 * k; f = np.stack([np.sin(h), np.cos(h)], 1); z = ground(x, y); zf, zb = ground(x + f[:, 0] * e, y + f[:, 1] * e), ground(x - f[:, 0] * e, y - f[:, 1] * e); zr, zl = ground(x + f[:, 1] * e, y - f[:, 0] * e), ground(x - f[:, 1] * e, y + f[:, 0] * e); mid = np.maximum((zf + zb) / 2, z); fw = unit(np.concatenate([f * 2 * e, (zf - zb)[:, None]], 1)); sd = np.stack([f[:, 1] * 2 * e, -f[:, 0] * 2 * e, zr - zl], 1); up = unit(np.cross(sd, fw)); Q = blur(np.concatenate([np.stack([x, y, mid], 1), up, fw], 1), .5)
            T.append(np.concatenate([Q, go[:, None] / (B.STRIDE * k), .35 * wobble(r, (1, 1, 1), .25, 1.3, 4)[:, :1]], 1)); Z.append(k); uu = np.arange(.02 - far, far - .02, .02) if far < 1 else np.arange(u[0] + .12, u[-1] - .12, .02); d.get("marks", True) and s.rows.append((np.interp(uu, u, X[:, 0]), np.interp(uu, u, X[:, 1]), np.interp(uu, u, a), np.interp(uu + .008 * k, np.maximum.accumulate(go) + np.arange(M) * 1e-9, TT, left=-99, right=99), uu / (B.STRIDE * k), k))
        s.t, s.size, s.n = L.Table(np.array(T)), np.array(Z), len(Z)
    def pos(s, tau): return s.t.at(tau)[:, :3]
    def tracks(s):
        """Two edge points per row for a strip lying on the clay, how far along in dents, and when the animal had passed: lists per walker."""
        o = []
        for x, y, h, w, v, k in s.rows: n = np.stack([np.cos(h), -np.sin(h)], 1) * .034 * k; A, C = np.stack([x, y], 1) - n, np.stack([x, y], 1) + n; g = lambda q: np.concatenate([q, (ground(q[:, 0], q[:, 1]) + .0014)[:, None]], 1); o.append((g(A), g(C), v, w))
        return o
