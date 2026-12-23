"""The ten clear people of the row: bodies of people/body.py in our poses, loose shirts and trousers hung on them and blown by their own movement (people/cloth.py), the laughing heads of bake_heads.py set on.
  python tools/farm.py --who time -- py/bin/python time/bake_people.py part parts [only,these]      writes assets/time/person_<n>.npz (metres, faces +y, feet near z = 0)"""
import os, sys, time, math
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/people"]
import numpy as np
import core, cloth, figure as fg
from body import solve, matrices, pose_parts, IX
sys.path.append(f"{HERE}/time")
import bake_us_plan as plan
from us_pose import person, pose

# how the wind of the movement goes through the clothes: back and up, metres a second a second, and how light the cloth hangs
WIND = [(-1.5, 1, .9), (-13, 5, .5), (-9, 7, .45), (-9, 5, .5), (-8, 3, .6), (-8, 3, .6), (-10, 3, .6), (-7, 3, .7), (-5, 2, .8), (-6, 4, .6)]
WEAR = [dict(ease=.030, sleeve=.80, hem=.10, leg=.86), dict(ease=.030, sleeve=.50, hem=.12, leg=.80), dict(ease=.030, sleeve=.45, hem=.13, leg=.82), dict(ease=.034, sleeve=.60, hem=.13, leg=.92), dict(ease=.032, sleeve=.70, hem=.14, leg=.92),
        dict(ease=.032, sleeve=.72, hem=.15, leg=.90), dict(ease=.032, sleeve=.66, hem=.14, leg=.93), dict(ease=.032, sleeve=.74, hem=.20, leg=.93), dict(ease=.030, sleeve=.80, hem=.20, leg=.93), dict(ease=.034, sleeve=.78, hem=.24, leg=.93)]


def skin(p, q, W, keep_head, bare=False):
    """Hands, feet, forearms, shins, neck. Returns points, faces."""
    P, Gr = p.parts(fine=True, hands="full"); Q, H = pose_parts(P, Gr, W); out = []; base = lambda B: W[IX[B]]; inv = lambda V, B: (V - base(B)[:3, 3]) @ base(B)[:3, :3]
    def cut(V, F, m): V, F, u = core.keep(V, F, m); out.append((V, F))
    for S in "RL":
        lo, hi = core.bounds(Q, .02, lambda q: np.isin(q[:, 21], [IX[f"f{i}{j}{S}"] for i in range(5) for j in "abc"] + [IX["hand" + S]])); V, F = core.mesh(Q, H, lo, hi, .0042 * max(.55, p.hand), 2); r = inv(V, "hand" + S); d = p.J["hand" + S] - p.J["fore" + S]; d = d / np.linalg.norm(d); w = np.linalg.norm(r - p.J["hand" + S], axis=1); cut(V, F, ((r - p.J["hand" + S]) @ d > -.024 * p.u) & (w < .24 * p.al))
        lo, hi = core.bounds(Q, .02, lambda q: np.isin(q[:, 21], [IX["foot" + S], IX["toe" + S]])); V, F = core.mesh(Q, H, lo, hi + (0, 0, .05 * p.u), .0062 * max(.6, p.u), 2); r = inv(V, "foot" + S); cut(V, F, (r[:, 2] < p.J["foot" + S][2] + .055 * p.u) & (np.abs(r[:, 0] - p.J["foot" + S][0]) < .09 * p.u) & (np.abs(r[:, 1] - p.J["foot" + S][1]) < .25 * p.u))
    lo, hi = core.bounds(Q, .03); V, F = core.mesh(Q, H, lo, hi, .0085 * max(.7, p.u), 2); ok = np.zeros(len(V), bool)
    for S in "RL":
        f = inv(V, "fore" + S); d = p.J["hand" + S] - p.J["fore" + S]; L = np.linalg.norm(d); t = (f - p.J["fore" + S]) @ d / L; ok |= (np.linalg.norm(f - p.J["fore" + S] - np.outer(t, d / L), axis=1) < .08 * p.g) & (t > -L * .75) & (t < L * 1.07)
        f = inv(V, "arm" + S); d = p.J["fore" + S] - p.J["arm" + S]; L = np.linalg.norm(d); t = (f - p.J["arm" + S]) @ d / L; ok |= (np.linalg.norm(f - p.J["arm" + S] - np.outer(t, d / L), axis=1) < .08 * p.g) & (t > L * .35) & (t < L * 1.05)
        f = inv(V, "shank" + S); near = np.linalg.norm((f - p.J["foot" + S]) * (1, 1, .36), axis=1) < .12 * p.u; ok |= near & (f[:, 2] > p.J["foot" + S][2] + .03 * p.u)
    if bare:
        hid = np.zeros(len(V), bool); at = lambda B: base(B)[:3, :3] @ np.asarray(p.J[B], float) + base(B)[:3, 3]
        for A, B, R in (("hips", "chest", .21), ("thighR", "shankR", .12), ("thighL", "shankL", .12), ("shankR", "footR", .09), ("shankL", "footL", .09)):
            a, b = at(A), at(B); L = np.linalg.norm(b - a); d = (b - a) / L; t = (V - a) @ d; hid |= (np.linalg.norm(V - a - np.outer(t, d), axis=1) < R * p.u) & (t > -.10 * p.u) & (t < L * 1.03)
        hid &= ~ok; g_ = core.grad(Q, H, V[hid], .004); V[hid] -= g_[:, :3] * (np.clip(g_[:, 3], -.03, .03) + .007 * p.u)[:, None]; ok |= hid
    ch = inv(V, "chest"); ok |= (np.linalg.norm(ch - (p.J["neck"] + (0, .015 * p.u, .02 * p.u)), axis=1) < .13 * p.u) & keep_head(V); cut(V, F, ok); n = np.cumsum([0] + [len(o[0]) for o in out]); return np.concatenate([o[0] for o in out]), np.concatenate([o[1] + n[i] for i, o in enumerate(out)]), Q, H


def dress(p, W, n):
    """Cut, hung, then half a second of flying."""
    h = .0125 * max(.60, p.u); w = WEAR[n]; k = p.u if p.u < .8 else 1; V, F = cloth.garment(p, "trousers", h=h, ease=.030 * k ** .3, leg=w["leg"], flare=.020); g = [dict(V=V, F=F, name="trousers", hold=V[:, 2] > V[:, 2].max() - .028 * p.u, bend=2.5e-5, thick=.005)]; V, F = cloth.garment(p, "top", h=h, ease=w["ease"], sleeve=w["sleeve"], hem=w["hem"], neck=.072, scoop=.04, flare=.022); g.append(dict(V=V, F=F, name="shirt", bend=3e-5, thick=.008))
    C, P, G = cloth.hang(p, W, g, h, log=f"person {n}", frames=46, settle=8); Q, H = pose_parts(P, G, W); back, up, grav = WIND[n]; r = np.random.default_rng(n)
    pin = np.flatnonzero(C.pin); 
    for f in range(44):
        t = f / 60; a = np.zeros_like(C.X); a[:, 1] = back * (1 + .55 * np.sin(C.X[:, 0] * 9 / p.u + t * 21) * np.sin(C.X[:, 2] * 7 / p.u - t * 26 + 1)); a[:, 2] = up * (1 + .4 * np.sin(C.X[:, 0] * 8 / p.u + C.X[:, 2] * 5 - t * 17)); a[:, 0] = 2.5 * np.sin(C.X[:, 2] * 8 / p.u + t * 13); C.V += a / 60 * (C.w > 0)[:, None]; C.look(Q, H, W); C.step(Q, H, sub=6, gravity=9.8 * grav, drag=2.2 if f < 34 else 5, floor=-9.)
    return [(C.X[a:b], F, nm) for nm, a, b, F in C.parts]


def head(p, W, d, Q, H):
    """Sets the head on the neck; below the chin its skin runs into the body's own neck."""
    k = .228 * p.hs / float(d["top"] - d["chin"]); import face as FACE
    m = FACE.marks(p.face)["eye"] * p.hs + p.hc; E = np.array([0, m[1], m[2]]); B = W[IX["head"]]; put = lambda X: (np.asarray(X, float).reshape(-1, 3) * k + E) @ B[:3, :3].T + B[:3, 3]
    v = put(d["v"]); z = d["v"][:, 2] - d["chin"]; w = np.clip((-6 - z) / 26, 0, 1); w = w * w * (3 - 2 * w); low = w > 0; g = core.grad(Q, H, v[low], .004); v[low] -= g[:, :3] * (np.clip(g[:, 3], -.03, .03) * w[low])[:, None]; ok = z > -46; f = d["f"][ok[d["f"]].all(1)]; return put, v, f, k, (E + np.array([0, 0, k * (d["chin"] - 30)]), B)


def build(n):
    t0 = time.time(); a = plan.AGE[n]; i = plan.KEY[n]; p = person(a); q = pose(p, i); W = matrices(solve(p, q)); d = np.load(f"{HERE}/assets/time/head_{n}.npz"); P, Gr = p.parts(fine=True, hands="simple"); Q, H = pose_parts(P, Gr, W); put, hv, hf, k, (cut, B) = head(p, W, d, Q, H)
    below = lambda V: ((V - B[:3, 3]) @ B[:3, :3])[:, 2] < cut[2]; sv, sf, Q, H = skin(p, q, W, below, n in (1, 2)); D = dict(skin_v=sv, skin_f=sf, head_v=hv, head_f=hf, head_col=d["col"], head_rough=d["rough"], mouth_v=put(d["mv"]), mouth_f=d["mf"], mouth_k=d["mk"], eye=put(d["eye"]), eye_r=d["eye_r"] * k, look=B[:3, :3] @ np.array([0, 1., 0]), up=B[:3, :3] @ np.array([0, 0, 1.]), H=p.H)
    for s, m in (("h", 1), ("b", 1), ("l", 1)): X = d[s + "p"]; D[s + "p"] = put(X).reshape(X.shape); D[s + "r"] = d[s + "r"] * k; D[s + "g"] = d[s + "g"]
    D["ht"] = d["ht"]
    for V, F, nm in dress(p, W, n): D[nm + "_v"], D[nm + "_f"] = V, F
    if n >= 5:
        from us_pose import thread
        D["thread_v"], D["thread_f"] = thread(p, W, sv)
    np.savez(f"{HERE}/assets/time/person_{n}.npz", **{k_: (np.asarray(x, "f4") if np.asarray(x).dtype.kind == "f" else np.asarray(x)) for k_, x in D.items()}); print(f"person {n}: skin {len(sv)}, head {len(hv)}, clothes {len(D['shirt_v'])} + {len(D['trousers_v'])}, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    for n in ([int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(int(sys.argv[1]), 10, int(sys.argv[2]))): build(n)
