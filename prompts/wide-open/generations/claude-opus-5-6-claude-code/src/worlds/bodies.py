"""Bakes the greeters of all worlds: real bodies from the `people` kit, heads from the `face` kit with a wide open laugh, light enough to stand in a crowd.
py/bin/python worlds/bodies.py 2 3 4 5 6 8 9      (processor, about 30 s each)  ->  worlds/people/cache/folk<seat>.npz, worlds/people/tex/face<seat>_colour.png
Rest pose: standing, arms 40 degrees down, metres, faces +y, right hand at +x, floor z = 0. The other folders are only read."""
import os, sys, time
R = "/root/work/wideopen"; sys.path = [f"{R}/people", f"{R}/src"] + [p for p in sys.path if not p.rstrip("/").endswith("worlds")]      # (my own paint.py must not hide the kit's)
import numpy as np
import core, cast, figure, hair, kithead
from body import IX
OUT = f"{R}/worlds/people"; os.makedirs(OUT + "/cache", exist_ok=True); os.makedirs(OUT + "/tex", exist_ok=True); kithead.HERE = f"{R}/worlds"; kithead.T = OUT + "/tex"
STYLE = {5: "long", 4: "coil", 6: "bun", 3: "bob", 7: "old", 2: "crop", 8: "messy", 9: "grey bob"}
LAUGH = dict(smile_r=.85, smile_l=.80, teeth=1.35, jaw=.72, wide=.45, brow_r=.6, brow_l=.65)


def moved(v, k, keys):
    return v + sum(LAUGH.get(str(n), 0) * k[i] for i, n in enumerate(keys))


def bake(k):
    t0 = time.time(); p = cast.person(k); u = p.u; out = {}; kithead.build(k, 2.3, 1024); d = np.load(f"{OUT}/cache/fullhead{k}.npz"); hs, hc = float(d["hs"]), d["hc"]; up = lambda q: q * hs + hc
    V, F = up(moved(d["v"], d["k"], d["keys"])), d["f"]; low = hc[2] - .150 * hs; on = V[:, 2] > low; out["head_uv"] = d["uv"][on[F].all(1)]; V, F, use = core.keep(V, F, on); out["head_s"] = d["scalp"][use]; out.update(head_v=V, head_f=F)
    n = len(d["ev"][0]); out.update(eye_v=up(np.concatenate([d["ev"][0], d["ev"][1]])), eye_f=np.concatenate([d["ef"], d["ef"] + n]), eye_a=np.concatenate([d["ea"], d["ea"]])); out.update(teeth_v=up(d["tv"] + LAUGH["jaw"] * d["dt"]), teeth_f=d["tf"], teeth_k=d["tk"]); vv, ff, m = [], [], 0
    for b in ("brows", "lashes", "beard"):
        if f"b_{b}_v" in d.files:
            q = up(moved(d[f"b_{b}_v"], d[f"b_{b}_k"], d["keys"])); vv.append(q); ff.append(d[f"b_{b}_f"] + m); m += len(q)
    out.update(brow_v=np.concatenate(vv), brow_f=np.concatenate(ff))
    S = hair.grow(p, STYLE[k]); r = np.random.default_rng(k); P, w = [], []                                       # fewer, thicker strands
    want = {"coil": 3000, "crop": 3000, "messy": 2300}.get(STYLE[k], 1900)
    for name, (q, rad, tone) in S.items():
        if name in ("beard", "moustache", "brows"):
            continue
        j = r.random(len(q)) < want / 8500; i = np.unique(np.linspace(0, q.shape[1] - 1, 7 if want > 2500 else 9).astype(int)); q = q[j][:, i]; x = np.linspace(0, 1, 9); y = np.linspace(0, 1, len(i)); q = np.stack([np.stack([np.interp(x, y, s[:, a]) for a in range(3)], 1) for s in q]); P.append(q); w.append(np.full(len(q), float(np.mean(rad)) * (8500 / want) ** .72))
    out.update(hair_p=np.concatenate(P).astype("f4"), hair_r=np.concatenate(w).astype("f4"))
    P, G = p.parts(head=False, fine=False, hands="simple"); lo, hi = core.bounds(P, .02); V, F = core.mesh(P, G, lo, hi, .0095 * u, 2); hand = np.zeros(len(V), bool)
    for s in "RL":
        a, e = p.J["fore" + s], p.J["hand" + s]; ax = (e - a) / np.linalg.norm(e - a); hand |= ((V - e) @ ax > -.012 * u) & (np.linalg.norm(V - e, axis=1) < .26 * u)
    neck = (V[:, 2] > low + .004) & (np.hypot(V[:, 0], V[:, 1]) < .12 * u); V, F, _ = core.keep(V, F, ~hand & ~neck); out.update(body_v=V, body_f=F); tz = np.linspace(.40 * u, p.J["neck"][2], 40); tor = np.abs(V[:, 0]) < .235 * u; tab = []
    for z in tz:
        q = V[tor & (np.abs(V[:, 2] - z) < .02 * u) & (V[:, 2] < p.J["armR"][2] + .5) & ~((np.abs(V[:, 0]) > .17 * u) & (z > .95 * u))]; tab.append((z, *(np.abs(q[:, 0]).max(), q[:, 1].min(), q[:, 1].max())) if len(q) else (z, .1, -.1, .1))
    out["torso"] = np.array(tab); hv, hf, hw, m = [], [], [], 0
    for s in "RL":
        lo, hi = core.bounds(P, .012, lambda q: np.isin(q[:, 21], [IX[f"f{i}{j}{s}"] for i in range(5) for j in "abc"] + [IX["hand" + s]])); v, f = core.mesh(P, G, lo, hi, .0052 * u, 1); a, e = p.J["fore" + s], p.J["hand" + s]; ax = (e - a) / np.linalg.norm(e - a); v, f, _ = core.keep(v, f, (v - e) @ ax > -.024 * u); hv.append(v); hf.append(f + m); hw.append(np.full(len(v), s == "R")); m += len(v)
    out.update(hand_v=np.concatenate(hv), hand_f=np.concatenate(hf), hand_r=np.concatenate(hw))
    full, G = p.parts(head=True, fine=False, hands="simple"); sh, tr = figure.dress(p, full); lo, hi = core.bounds(full, .05); G2 = G.copy(); G2[1:5, 0] = .06 * u; V, F = core.mesh(sh, G2, lo, hi, .0125 * u, 2); out.update(shirt_v=V, shirt_f=F); V, F = core.mesh(tr, G2, lo - (0, 0, .02), hi, .0125 * u, 2); V, F, _ = core.keep(V, F, V[:, 2] < p.J["thighR"][2] + .04 * p.st); out.update(trous_v=V, trous_f=F)
    J = {n: p.J[q] for n, q in dict(pelvis="hips", spine="spine2", chest="chest", neck="neck", head="head").items()}; J["crown"] = hc + np.array([0, 0, .13 * hs])
    for s, n in (("R", "r"), ("L", "l")):
        J.update({"sh_" + n: p.J["arm" + s], "el_" + n: p.J["fore" + s], "wr_" + n: p.J["hand" + s], "ha_" + n: p.J["f2b" + s], "hi_" + n: p.J["thigh" + s], "kn_" + n: p.J["shank" + s], "an_" + n: p.J["foot" + s], "to_" + n: p.J["toe" + s]})
    out.update({"J_" + a: b for a, b in J.items()}); out.update(u=u, hc=hc, hs=hs, H=p.H); np.savez(f"{OUT}/cache/.new{k}.npz", **{a: (np.asarray(b, "f4") if np.asarray(b).dtype.kind == "f" else np.asarray(b)) for a, b in out.items()}); os.replace(f"{OUT}/cache/.new{k}.npz", f"{OUT}/cache/folk{k}.npz"); print("BAKED", k, {a[:-2]: len(b) for a, b in out.items() if a.endswith("_v")}, "hair", len(out["hair_p"]), "%.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:]:
        bake(int(k))
