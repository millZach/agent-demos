"""What lies on the ground between the plants: dry leaf scrolls, snapped stalks, husks, horn shards. Everything rests on z = 0.
litter(i, q)   piece i of len(PIECES). Materials: 0 dry leaf, 1 stalk, 2 husk, 3 horn outside, 4 horn inside"""
import numpy as np
from .geo import *
from . import sail, horn
NEAR, MID, FAR = dict(name="near"), dict(name="mid"), dict(name="far")
PIECES = ["scroll_a", "scroll_b", "scroll_c", "scroll_d", "scroll_big", "stalk_a", "stalk_b", "stalk_c", "log_a", "log_b", "husk_a", "husk_b", "husk_c", "shard_a", "shard_b", "shard_c"]

def lay(m, seed, sink=.12):
    """Turn a piece so that its long side lies flat and let it sink a little into the clay."""
    c = m.v.mean(0); w, V = np.linalg.eigh(np.cov((m.v - c).T)); R = np.stack([V[:, 2], V[:, 1], np.cross(V[:, 2], V[:, 1])]); m = m.at(R, -R @ c); lo = np.percentile(m.v[:, 2], 2); hi = np.percentile(m.v[:, 2], 98); m.v[:, 2] -= lo + sink * (hi - lo); return m

def snapped(L, r0, r1, ribs, seed, nodes=3, n=70, splint=.16):
    """A piece of ribbed stalk broken at both ends, the ends torn into splinters, hollow inside."""
    r = np.random.default_rng(seed); nu = ribs * 6; s = .5 - .5 * np.cos(np.pi * np.linspace(0, 1, n)); C = np.stack([L * s, .03 * L * n1(s * 1.6, seed), .02 * L * n1(s * 1.4, seed + 1)], -1); a = np.arange(nu) * 2 * np.pi / nu; g = 1 + .13 * (np.abs(np.cos(a * ribs / 2)) ** .7 - .5)[None] + .05 * around(a, s[:, None] * L / r0 * .3, seed, 3)
    for h in np.linspace(.12, .88, nodes) + r.uniform(-.05, .05, nodes): g = g + .09 * np.exp(-((s[:, None] - h) * L / (r0 * .4)) ** 2)
    R = lerp(r0, r1, s)[:, None] * g; fr = frames(C, (0, 0, 1)); P = C[:, None] + R[..., None] * (np.cos(a)[None, :, None] * fr[1][:, None] + np.sin(a)[None, :, None] * fr[2][:, None]); spike = lambda k: splint * L * (np.interp((a * ribs * 2 / (2 * np.pi)) % (2 * ribs), np.arange(2 * ribs + 1), np.append(q := np.random.default_rng(seed + k).random(2 * ribs) ** 1.7 * np.tile([1, .12], ribs), q[0])) + .10 * np.abs(around(a, np.array([[k * 1.7]]), seed + k, 2, 9)[0]) + .35 * (.5 + .5 * np.cos(a - k))); d, e = spike(5), spike(6); keep = np.minimum(s[:, None] * L - d - .004 * L, (1 - s[:, None]) * L - e - .004 * L); return sheet(P[:, :], .22 * r0, np.minimum(keep, 1), dict(up=s[:, None] * np.ones((1, nu))), wrap=True, mats=(1, 1, 1), rnd=.1)

def litter(i, q=NEAR):
    k = PIECES[i]; r = np.random.default_rng(900 + i); near = q["name"] == "near"
    if not near:                                            # a bent flat strip is enough at a distance
        L = dict(scroll_big=2.4, log_a=2.2, log_b=1.3).get(k, .45 if k.startswith("scroll") else .25); w = L * (.10 if "log" not in k else .07); n = 4 if q["name"] == "mid" else 2; s = np.linspace(-.5, .5, n); return tube(np.stack([s * L, .05 * L * s * s * 4, 0 * s + w * .35], -1), np.interp(s, [-.5, 0, .5], [.5, 1, .3]) * w, 4 if q["name"] == "mid" else 3, up=(0, 0, 1), mat=dict(sc=0, st=1, lo=1, hu=2, sh=3)[k[:2]], caps=(False, False), a=dict(up=s + .5))
    if k.startswith("scroll"):
        p = sail.TALL[1] if k == "scroll_big" else sail.KNEE[[0, 2, 4, 5][i]]; m = sail.dead_leaf(p, r.uniform(.7, 1.0), [.06, .20, .34, .12, .16][i], 500 + i); m.mat[:] = 0; return lay(m, i, .10)
    if k.startswith("stalk"): return lay(snapped([.34, .21, .28][i - 5], .0115, .0088, 7, 40 + i), i)
    if k.startswith("log"): return lay(snapped([2.3, 1.25][i - 8], .098, .072, 11, 50 + i, nodes=4, n=110, splint=.17), i, .10)
    if k.startswith("husk"):
        L, W = [(.16, .055), (.11, .07), (.21, .05)][i - 10]; u, v = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 1, 30)); an = u * r.uniform(1.0, 2.1) * (.6 + .5 * v); rad = W * .6 * np.interp(v, [0, .3, 1], [.5, 1, .7]); P = np.stack([rad * np.sin(an), L * (v - .5), -rad * np.cos(an) + .16 * L * np.sin(v * 2.6)], -1) + .006 * fbm(np.stack([u * 2, v * 4, 0 * u + i], -1), i, 3)[..., None]; keep = np.minimum(np.minimum((1 - v) * L, v * L) - .22 * L * np.abs(n1(u * 5 + i, 31 + i, 2)), (1 - np.abs(u)) * W - .012 * np.abs(n1(v * 9 + i, 41 + i, 2))); return lay(sheet(P, .0011, keep, dict(up=v, side=np.abs(u)), mats=(2, 2, 2)), i, .15)
    h = dict(horn.HORNS[[0, 2, 1][i - 13]], seed=60 + i); C = horn.axis(h); h["fr"] = frames(C, (0, 1, 0)); ends = np.linspace(0, 1, h["k"] + 1)[1:] ** .92; m = horn.funnel(h, C, h["k"] - 1, ends, dict(horn.NEAR)); return shard(m, r, i)

def shard(m, r, i):
    """Break a piece the size of a dinner plate out of a horn's mouth."""
    c = m.v[int(r.integers(len(m.v)))]; f = [.20, .32, .13][i - 13] * (1 + .28 * noise((m.v - c) * 5, i)) - np.linalg.norm((m.v - c) * [1, 1, 1], axis=1); from .geo import clip as cl
    names = list(m.a); t, arr = cl(m.t, np.where(np.abs(f) < 1e-9, 1e-9, f), [m.v] + [m.a[k] for k in names]); o = M(arr[0], t, None, 3, dict(zip(names, arr[1:]))).drop(); mid = o.v[o.t].mean(1); return lay(o, i, .12)
