"""What each giant does, as pure functions of its own time te (seconds; te = 0 is film time 0 where it stands). Plain numpy, used by the baker and by api.py."""
import math
import numpy as np
ease = lambda x: (lambda q: q * q * q * (q * (6 * q - 15) + 10))(np.clip(x, 0, 1))
LIFT = (-4.45, -1.35); CLOSE = (-2.05, -.75)          # the hero raises its mast, then closes on the stalk. We see it 4.65 s later: 0.2 to 3.3, and 2.6 to 3.9
def hero(te):
    """Parameters of the pose 'lift'."""
    return dict(up=float(ease((te - LIFT[0]) / (LIFT[1] - LIFT[0]))), close=float(ease((te - CLOSE[0]) / (CLOSE[1] - CLOSE[0]))), turn=60.0)
ROUND = 7.2                                            # seconds one round of browsing takes the giant below the ledge
def under(c):
    """Parameters of the pose 'browse'; its keys run over one round, 0 to 1."""
    return dict(c=float(c % 1.0))
POSE = dict(hero="lift", under="browse")
KEYS = dict(hero=np.arange(-4.5, -.7 + 1e-6, 1 / 12), under=np.arange(36) / 36)
def breath(te, period=6.4, at=0.0):
    """Chest: in quicker than out, then a rest. 0 empty .. 1 full."""
    q = ((np.asarray(te, float) - at) / period) % 1.0; return np.where(q < .36, .5 - .5 * np.cos(np.pi * q / .36), np.where(q < .86, .5 + .5 * np.cos(np.pi * (q - .36) / .50), 0.0))
def quiver(te, seed=0):
    """The drum skin: soft bursts, like something heard far off."""
    te = np.asarray(te, float); o = 0 * te; r = np.random.default_rng(seed + 5); t = -60 + r.uniform(0, 3)
    while t < 60: a = r.uniform(.35, 1); f = r.uniform(3.4, 5.2); d = te - t; o = o + np.where(d > 0, a * np.minimum(d / .08, 1) * np.exp(-np.maximum(d, 0) / .42) * np.sin(2 * np.pi * f * d), 0); t += r.uniform(1.6, 4.4)
    return o
def drift(te, seed=0, a=1.0):
    """Slow wandering of something heavy held still: three numbers between about -a and a."""
    r = np.random.default_rng(seed + 11); te = np.asarray(te, float); return np.stack([a * (.6 * np.sin(2 * np.pi * te / p + q) + .4 * np.sin(2 * np.pi * te / (p * .57) + 2.1 * q)) for p, q in zip(r.uniform(6.5, 10.5, 3), r.uniform(0, 6.28, 3))], -1)
# ---------------------------------------------------------------- who they are, and the ones that walk
CAST = dict(hero=("matron", 1), under=("old", 2), left=("matron", 21), bank=("old", 22), calf=("young", 3), over1=("matron", 24), over2=("young", 25), west=("old", 26))      # body, seed of its cracks and scars; the size comes from cast.py
PACE = dict(left=.52, over1=.50, over2=.46, west=.44)                    # metres a second
START = dict(left=-14.0)                                    # metres along the way from the place in cast.py at film time 0: the land has a step right where it would stand
STEP, SWING = 2.3, .21                                                  # length of a full stride in the animal's own units; the share of it a foot spends in the air
def pack(P):
    """Positions as whole numbers around each point's middle: half the memory, finer than a tenth of a millimetre. P = Q * step + mid."""
    mid = ((P.max(0) + P.min(0)) / 2).astype(np.float32); step = float(np.abs(P - mid).max() / 32767); return dict(Q=np.round((P - mid) / step).astype(np.int16), mid=mid, step=np.float32(step))
_ways = {}
def way(name):
    """Where a walker has walked: evenly spaced places, headings and lengths, carried on straight ahead past its last known place."""
    import cast
    q, a, s = cast.along(cast.GIANTS[name]["way"]); h = float(np.mean(a[-12:])); more = np.arange(.1, 40, .1); a = np.r_[np.unwrap(a), np.full(len(more), h)]; k = 41; a = np.convolve(np.pad(a, k // 2, mode="edge"), np.ones(k) / k, "valid"); return np.vstack([q, q[-1] + np.outer(more, (math.sin(h), math.cos(h)))]), a, np.r_[s, s[-1] + more], s[-1]
def walkers(name, te):
    """For its own times te: place x, y, heading in radians, phase of the step, metres walked. At film time 0 we see it at its place."""
    import cast
    if name not in _ways: _ways[name] = way(name)
    q, a, s, L = _ways[name]; k = cast.GIANTS[name]["size"]; L = L + START.get(name, 0.0); x0, y0 = np.interp(L, s, q[:, 0]), np.interp(L, s, q[:, 1]); d = math.dist((x0, y0, -2.0), (0, 0, 2.8)); u = L + PACE[name] * (np.asarray(te, float) + d / 4.0); return np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1]), np.interp(u, s, a), (u / (k * STEP) + .855) % 1.0, u
for _n in PACE: POSE[_n] = "walk"; KEYS[_n] = np.arange(32) / 32
def _walk(ph): return dict(phase=float(ph % 1.0), stride=STEP)
left = over1 = over2 = west = far_a = far_b = far_c = _walk
for _n in ("far_a", "far_b", "far_c"): POSE[_n] = "walk"; KEYS[_n] = np.arange(20) / 20
