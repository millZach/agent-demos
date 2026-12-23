"""Bare arms, hands, feet, neck and shoulders in the pose they are first seen in, and the weights of everything.
py/bin/python people/skins.py seat sit|late   ->  people/cache/body_<seat>_<phase>.npz  (room coordinates)"""
import sys, time
import numpy as np
import core, cloth, cast, skin, wardrobe
from body import IX, BONES, pose_parts, solve, matrices
REF = dict(sit=4.0, late=60.0); CLOTHREF = dict(sit=4.0, late=66.0)


def carried(Q, X, allowed, soft, F=None, it=2):
    d = core.bonedist(Q, X, len(BONES)); no = np.ones(len(BONES), bool); no[[IX[a] for a in allowed]] = False; d[:, no] = 9; m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (soft + .2 * np.maximum(0, m))); w[:, no] = 0; k = np.sort(w, 1)[:, -4][:, None]; w[w < k] = 0; w /= w.sum(1, keepdims=True)
    return cloth.smooth_weights(w, F, len(X), it) if F is not None else w


def unpose(X, w, W):
    I = np.linalg.inv(W); return np.einsum("nb,bij,nj->ni", w, I[:, :3, :3], X) + w @ I[:, :3, 3]


def pieces(k, phase):
    p = cast.person(k); W = cast.ref(k, REF[phase]); P, G = p.parts(head=True, fine=False, hands="full"); b = P[:, 21].astype(int); u = p.u; wear = dict((n, a) for n, a, _ in wardrobe.WEAR[k]); top = [a for a in wear.values() if a["kind"] == "top"][0]; leg = [a for a in wear.values() if a["kind"] != "top"][0]; out = []; nohead = b != IX["head"]
    Q, H = pose_parts(P, G, W); isin = lambda *n: np.isin(b, [IX[x] for x in n])
    def put(name, sel, h, lo, hi, allowed, soft, keep, relief=True, it=2, under=None, deep=None, atrest=False):
        if atrest:                                                         # made with the arms away from the body, then posed: a hand on the heart must not fuse the elbow to the side
            q = P[sel]; lo, hi = core.bounds(q, .012); R, F = core.mesh(q, G, lo, hi, h, 2); w = carried(q, R, allowed, soft); V = np.einsum("nb,bij,nj->ni", w, W[:, :3, :3], R) + w @ W[:, :3, 3]
        else:
            q = Q[sel]; V, F = core.mesh(q, H, lo, hi, h, 2); w = carried(q, V, allowed, soft); R = unpose(V, w, W)
        V, F, m = core.keep(V, F, keep(R, V)); R = R[m]; w = cloth.smooth_weights(w[m], F, len(V), it); N = core.normals(V, F)
        if name[:3] in ("arm", "bus"):                                    # one even taper, no rings where the parts of the arm meet
            st, l = core.near(F, len(V)); fix = core.border(F, len(V)).astype(bool)
            for _ in range(26 if name[:3] == "arm" else 8):
                Y = core.average(V, st, l); Y[fix] = V[fix]; V = V + (Y - V) * .7
            N = core.normals(V, F)
        if relief:
            V = V + N * skin.relief(R, N, p)[:, None]
        if under is not None:                                             # what the cloth covers draws back a little, so it never comes through
            q = np.clip(under(R) if deep is None else np.maximum(under(R), deep(R)), 0, 1); V = V - N * (q * q * (3 - 2 * q) * .013 * u)[:, None]
        out.append(dict(name=name, v=V, f=F, rest=R, cd=skin.limb(R, p), w=w))
    for S, gi, f0, s in (("R", 1, 5, 1), ("L", 2, 10, -1)):
        d = p.J["hand" + S] - p.J["arm" + S]; L = np.linalg.norm(d); d = d / L; arms = ["clav" + S, "arm" + S, "fore" + S, "twist" + S, "hand" + S]; fing = [f"f{i}{j}{S}" for i in range(5) for j in "abc"]; al = lambda R: (R - p.J["arm" + S]) @ d
        if top["sleeve"] > 0:
            sel = (P[:, 19] == gi); lo, hi = core.bounds(Q[sel], .012); late = phase == "late"; c = -.03 if late else max(.12, top["sleeve"] - .28) * L; put("arm" + S, sel, .0042 * max(.9, u), lo, hi, arms, .016 * u, lambda R, V: (al(R) > c) & (al(R) < L + .004), under=(lambda R: .32 * np.clip((top["sleeve"] * L + .06 - al(R)) / .12, 0, 1)) if late else (lambda R: (top["sleeve"] * L - .025 - al(R)) / .04))   # late: raised arms slide out of the sleeve, so the whole arm is there
        sel = ((P[:, 19] == gi) & isin("twist" + S, "hand" + S, "fore" + S)) | ((P[:, 19] >= f0) & (P[:, 19] < f0 + 5)); lo, hi = core.bounds(Q[sel & ~isin("fore" + S)], .012); put("hand" + S, sel, .0024 * p.hand, lo, hi, ["fore" + S, "twist" + S, "hand" + S] + fing, .0055, lambda R, V: al(R) > L - .012, it=1)
        gl = 3 if S == "R" else 4; sel = P[:, 19] == gl; lo, hi = core.bounds(Q[sel], .012); zc = p.J["foot" + S][2]; top_ = zc + (1 - (leg["leg"] - .53) / .47) * (p.J["shank" + S][2] - zc) + .16 * u
        if k == 5:
            top_ = zc + .20
        sf = isin("foot" + S, "toe" + S, "shank" + S) & (P[:, 19] == gl); lo, hi = core.bounds(Q[sf], .012); put("foot" + S, sf, .0046 * max(.9, u), lo, hi, ["shank" + S, "foot" + S, "toe" + S], .012, lambda R, V: R[:, 2] < top_, under=lambda R: (R[:, 2] - (top_ - .150 * u if k != 5 else top_ - .06)) / .035)
    sel = isin("spine2", "chest", "clavR", "clavL", "neck", "armR", "armL", *((["foreR", "foreL", "twistR", "twistL"]) if top["sleeve"] <= 0 else [])) & (P[:, 19] <= 2); lo, hi = core.bounds(Q[sel], .012); nb = p.J["neck"]
    if top["sleeve"] > 0:
        r = (.17 + top["scoop"] * .9) * u; keep = lambda R, V: ((np.linalg.norm((R - nb - (0, .02, 0)) * (1, 1, .8), axis=1) < r) | ((phase == "late") & (np.min([np.linalg.norm(R - p.J["arm" + S], axis=1) for S in "RL"], 0) < .125 * u))) & (R[:, 2] < p.hc[2] - .150 * p.hs)
    else:
        L = np.linalg.norm(p.J["handR"] - p.J["armR"]); keep = lambda R, V: (R[:, 2] > p.Z(1.20)) & (R[:, 2] < p.hc[2] - .150 * p.hs) & (np.max([(R - p.J["arm" + S]) @ ((p.J["hand" + S] - p.J["arm" + S]) / L) for S in "RL"], 0) < L + .004) | ((np.abs(R[:, 0]) > .15) & (np.max([(R - p.J["arm" + S]) @ ((p.J["hand" + S] - p.J["arm" + S]) / L) for S in "RL"], 0) < L + .004))
    put("bust", sel, .0060 * max(.9, u), lo, hi, ["spine2", "chest", "clavR", "clavL", "neck"] + (["armR", "armL", "foreR", "foreL", "twistR", "twistL"] if top["sleeve"] <= 0 else ["armR", "armL"]), .022 * u, keep, relief=False, it=4, atrest=top["sleeve"] <= 0 and phase == "late", under=(lambda R: (np.max([(R - p.J["arm" + S]) @ (p.J["hand" + S] - p.J["arm" + S]) / np.linalg.norm(p.J["hand" + S] - p.J["arm" + S]) for S in "RL"], 0) - .035 * u) / (.05 * u)) if phase == "late" and top["sleeve"] > 0 else (lambda R: 0 * R[:, 0]), deep=(lambda R: (np.linalg.norm((R - nb - (0, .02, 0)) * (1, 1, .8), axis=1) - (r - .090 * u)) / (.035 * u)) if top["sleeve"] > 0 else None)      # its ends sink into the arms
    return p, W, out


def over(B, X, F, gap=.0075):
    """Strings of beads lie on the cloth, not under it."""
    from scipy.spatial import cKDTree
    N = core.normals(X, F); B = B.copy()
    for _ in range(3):
        d, i = cKDTree(X).query(B, k=6); w = 1 / (d + .002); w /= w.sum(1, keepdims=True); c = (X[i] * w[..., None]).sum(1); n = (N[i] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; q = B - c; s = (q * n).sum(1); lat = np.linalg.norm(q - n * s[:, None], axis=1); m = np.maximum(0, gap - s) * np.clip(1.6 - lat / .009, 0, 1) * (s > -.05); m = np.maximum(m, .5 * (np.roll(m, 1) + np.roll(m, -1)) * .9); B = B + n * m[:, None]
    return B


def longest(B, V, F, n=112, drop=.085, fwd=(0, -1., 0)):
    """The third string: hangs lower than the second, lies on the blouse. Returns cloth points and their shares for every bead."""
    from scipy.spatial import cKDTree
    m = len(B); u = np.arange(n) * m / n; i = u.astype(int); a = (u - i)[:, None]; P = B[i] * (1 - a) + B[(i + 1) % m] * a; fwd = np.asarray(fwd); f = P @ fwd; f = np.clip((f - np.percentile(f, 35)) / (np.percentile(f, 92) - np.percentile(f, 35)), 0, 1); f = f * f * (3 - 2 * f); P = P.copy(); P[:, 2] -= drop * f; P[:, 0] = P[:, 0].mean() + (P[:, 0] - P[:, 0].mean()) * (1 + .16 * f)
    N = core.normals(V, F); ok = np.flatnonzero(N @ fwd > .05); Q = V[ok] - np.outer(V[ok] @ fwd, fwd); d, j = cKDTree(Q).query(P - np.outer(P @ fwd, fwd), k=5); w = 1 / (d + .003) ** 2; w /= w.sum(1, keepdims=True); return ok[j], w, P, f


def clothes(k, phase):
    """The hung clothes in the room with their weights and rest places (for weave and patterns)."""
    d = np.load(f"people/cache/cloth_{k}_{phase}.npz"); p = cast.person(k); W = cast.ref(k, CLOTHREF[phase]); P, G = p.parts(head=False, fine=False, hands="simple"); P = cloth.simplify_body(P); P = P if k != 2 else P[~np.isin(P[:, 21].astype(int), [IX[b + S] for b in ("arm", "fore", "twist", "hand") for S in "RL"])]; Q, _ = pose_parts(P, G, W); out = []; M = cast.place(k, CLOTHREF[phase]); n = sum(q.startswith("v") for q in d.files); a = 0
    for i in range(n):
        name, V, F = str(d[f"n{i}"]), d[f"v{i}"], d[f"f{i}"]; b = a + len(V); V = V @ M[:3, :3].T + M[:3, 3] if phase == "sit" else V; w = cloth.weights(Q, V, .035)
        if name in ("blanket", "shawl"):
            w = cloth.weights(Q, V, .06)
        w = cloth.smooth_weights(w, F, len(V), 10) if len(F) else w
        if name in ("trousers", "skirt"):
            z = d[f"r{i}"][:, 2]; hold = z > z.max() - .028; w[hold] = 0; w[hold, IX["hips"]] = .75; w[hold, IX["spine"]] = .25
        out.append(dict(name=name, v=V, f=F, rest=d[f"r{i}"], w=w, X=d["X"][:, a:b] if "X" in d.files else None)); a = b
    top = next((q for q in out if q["name"] in ("blouse", "top")), None)
    two, three = (next((q for q in out if q["name"] == n), None) for n in ("beads1", "beads2"))
    if three and top:
        j, w, P, f = longest(two["v"], top["v"], top["f"]); f = np.clip(f * 6, 0, 1)[:, None]
        def lie(b, X):
            Y = longest(b, X, top["f"])[2]; N = core.normals(X, top["f"]); c = (X[j] * w[..., None]).sum(1); e = (N[j] * w[..., None]).sum(1); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; Z = Y * (1 - f) + (c + e * .0060) * f
            for _ in range(6):
                Z = Z * .5 + .25 * (np.roll(Z, 1, 0) + np.roll(Z, -1, 0))
            return Z
        three["w"] = top["w"][j[:, 0]]; three["v"] = lie(two["v"], top["v"])
        if three["X"] is not None:
            three["X"] = np.stack([lie(b.astype(float), x.astype(float)) for b, x in zip(two["X"], top["X"])]).astype(np.float32)
    for q in out:
        if q["name"].startswith("beads") and top:
            q["v"] = over(q["v"], top["v"], top["f"])
            if q["X"] is not None:
                q["X"] = np.stack([over(b, x.astype(float), top["f"]) for b, x in zip(q["X"], top["X"])]).astype(np.float32)
    return out, (d["T"] if "T" in d.files else None)


def hem(V, F, X=None, deep=.009, thick=.0016):
    """Gives every open edge a fold inwards, so cloth has a thickness. Returns more points as (from, towards, offset) so that it follows movement."""
    n = len(V); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); s = np.sort(e, 1); key = s[:, 0] * n + s[:, 1]; u, idx, c = np.unique(key, return_index=True, return_counts=True); b = e[idx[c == 1]]; rim = np.unique(b); new = -np.ones(n, int); new[rim] = np.arange(len(rim)); st, l = core.near(F, n); isr = np.zeros(n, bool); isr[rim] = True; inn = np.array([next((q for q in l[st[i]:st[i + 1]] if not isr[q]), l[st[i]]) for i in rim]); F2 = np.stack([b[:, 1], b[:, 0], new[b[:, 0]] + n, new[b[:, 1]] + n], 1); m = len(rim); F3 = np.stack([new[b[:, 1]] + n, new[b[:, 0]] + n, new[b[:, 0]] + n + m, new[b[:, 1]] + n + m], 1); return rim, inn, np.concatenate([F, F2, F3])


def hemmed(V, F, rim, inn, deep=.009, thick=.0016):
    N = core.normals(V, F); d = V[inn] - V[rim]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; a = V[rim] - N[rim] * thick; return np.concatenate([V, a, a + d * deep - N[rim] * thick * .3])


if __name__ == "__main__":
    k, phase = int(sys.argv[1]), sys.argv[2]; t = time.time(); p, W, S = pieces(k, phase); out = {}
    for q in S:
        n = q["name"]; out.update({f"{n}_v": q["v"].astype(np.float32), f"{n}_f": q["f"], f"{n}_rest": q["rest"].astype(np.float32), f"{n}_cd": q["cd"].astype(np.float32), f"{n}_w": q["w"].astype(np.float32)})
    C, T = clothes(k, phase); names = []; mov = {}
    for q in C:
        n = "c_" + q["name"]; names.append(n)
        if len(q["f"]):
            rim, inn, F2 = hem(q["v"], q["f"]); V = hemmed(q["v"], q["f"], rim, inn); ex = np.concatenate([np.arange(len(q["v"])), rim, rim]); q["w"], q["rest"] = q["w"][ex], q["rest"][ex]; mv = None if q["X"] is None else np.stack([hemmed(x.astype(float), q["f"], rim, inn) for x in q["X"]]).astype(np.float32); q["f"] = F2
        else:
            V = q["v"]; mv = q["X"]
        out.update({f"{n}_v": V.astype(np.float32), f"{n}_f": q["f"], f"{n}_rest": q["rest"].astype(np.float32), f"{n}_w": q["w"].astype(np.float32)})
        if mv is not None:
            mov[n] = mv
    hd = np.load(f"people/cache/fullhead{k}.npz"); hv = hd["v"] * hd["hs"] + hd["hc"]; F = hd["f"]; P, G = p.parts(head=True, fine=False, hands="simple"); w = carried(P, hv, ["chest", "clavR", "clavL", "neck", "head"], .03, F, 0); z = hd["v"][:, 2]; y = hd["v"][:, 1]; hw = np.clip((z + .125 + .25 * np.clip(y, -.05, .04)) / .065, 0, 1); hw = hw * hw * (3 - 2 * hw); w = w * (1 - hw)[:, None]; w[:, IX["head"]] += hw; w /= w.sum(1, keepdims=True); w = cloth.smooth_weights(w, F, len(hv), 12)
    out["head_w"] = w.astype(np.float32); out["names"] = np.array([q["name"] for q in S]); out["clothes"] = np.array(names); np.savez(f"people/cache/body_{k}_{phase}.npz", **out)
    if mov:
        import os; os.makedirs("assets/people_move", exist_ok=True); np.save(f"assets/people_move/{k}_T.npy", T); [np.save(f"assets/people_move/{k}_{n}.npy", m) for n, m in mov.items()]
    print(k, phase, {q["name"]: len(q["v"]) for q in S}, {q["name"]: len(q["v"]) for q in C}, "%.1f s" % (time.time() - t), flush=True)
