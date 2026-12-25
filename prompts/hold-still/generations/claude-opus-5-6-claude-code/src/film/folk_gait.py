"""walking and running for dressed people: folk_past.one() calls bake() for everybody with q["gait"]; src/folk.py plays the table.
bake(W, out, kind, stride, hold): 16 poses of one stride (two steps) on the spot -> npz: A[phase, bone, 3, 4] moves a point of the standing person (world) to where it is in that phase; w_<object> = its four strongest bones and shares"""
import numpy as np, math
from folk_human import unit, axang
N = 16


def leg(p, S, duty, lift):
    """one foot over the stride p = 0..1: (place along the way, + = behind; height; heel up in degrees)"""
    if p < duty: q = p / duty; return S * duty * (q - .5), 0., 38. * max(0., (q - .62) / .38) ** 1.6 - 12. * max(0., 1 - q / .12)
    q = (p - duty) / (1 - duty); s = q * q * (3 - 2 * q); return S * duty * (.5 - s), lift * math.sin(math.pi * q ** .80) ** 1.1, 38. * (1 - q) ** .7 * (1 if q < .6 else (1 - (q - .6) / .4)) - 12. * max(0., (q - .8) / .2)


def bake(W, out, kind="walk", stride=1.42, hold="", objects=()):
    h, k, I = W.h, W.s, W.h.I; L0, r0 = list(h.L), h.root.copy(); bind = h.mats(); run = kind == "run"; duty, lift, lean = (.36, .30, 9.) if run else (.60, .115, 1.5); S = stride; inv = [np.linalg.inv(np.r_[a, [[0, 0, 0, 1.]]]) for a in bind]
    T = np.eye(4); T[:3, :3] = W.M; T[:3, 3] = [*W.at, W.z0]; Ti = np.linalg.inv(T); A = np.zeros((N, len(h.N), 3, 4), np.float32); ln = {q: np.linalg.norm(h.J[I["calf_" + q]] - h.J[I["thigh_" + q]]) + np.linalg.norm(h.J[I["foot_" + q]] - h.J[I["calf_" + q]]) for q in "lr"}; an = {q: h.J[I["foot_" + q]] for q in "lr"}; ba = {q: h.J[I["ball_" + q]] for q in "lr"}; miss = 0
    for n in range(N):
        u = n / N; c = math.cos(2 * math.pi * u); h.L = list(L0); h.root = r0.copy(); h.fk(); yaw = (9. if run else 5.) * c; pel = h.G[I["pelvis"]].copy()
        rot = lambda a: axang(np.array([0, 0, 1.]), math.radians(a)); tilt = axang(np.array([1., 0, 0]), math.radians(lean)); h.glob("pelvis", rot(yaw) @ tilt @ pel); sp = h.G[I["spine_03"]].copy(); h.glob("spine_03", rot(-yaw * 1.7) @ sp)
        for b in ("head",): g = h.G[I[b]].copy(); h.glob(b, rot(yaw * .7) @ tilt.T @ g)
        F = {}
        for q, ph in (("l", 0.), ("r", .5)):
            y, z, heel = leg((u + ph) % 1., S, duty, lift * ln[q]); x = math.radians(heel); R = axang(np.array([1., 0, 0]), x); b = ba[q] - an[q]; low = ba[q][2] + W.sole if heel > 0 else an[q][2] + W.sole          # toes stay while the heel lifts
            an_ = (np.array([ba[q][0] * .62, y + b[1], ba[q][2] + W.sole + z]) - R @ b) if heel > 0 else np.array([ba[q][0] * .62, y, an[q][2] + W.sole + z]); F[q] = an_, R
        hip = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; up = an["l"][2] + W.sole + .985 * ln["l"] - hip[2]; h.root = h.root + np.array([0, 0, up]); bob = (.030 * math.sin(4 * math.pi * (u - duty / 2 + .125 + .25)) if run else .016 * math.cos(4 * math.pi * (u - .30))) * k; h.root = h.root + np.array([0, -(.05 if run else 0) * k, 0]) - np.array([hip[0], hip[1], 0]) + np.array([0, 0, -(.055 if run else .022) * k + bob]) ; h.fk(); need = 0.
        base = h.root.copy(); st = {q: (u + ph) % 1. < duty for q, ph in (("l", 0.), ("r", .5))}
        for q in "lr":                                                   # hips sink until the standing foot can be reached
            if st[q]: d = F[q][0] - h.P[I["thigh_" + q]]; L_ = .985 * ln[q]; e = math.hypot(d[0], d[1]); need = max(need, -d[2] - math.sqrt(max(L_ * L_ - e * e, .01)))
        h.root = base - np.array([0, 0, need]); h.fk()
        for q, sg in (("l", 1), ("r", -1)): h.limb("thigh_" + q, "calf_" + q, "foot_" + q, F[q][0], np.array([sg * .10, -1., .1]), .9995); miss = max(miss, h.reach); h.glob("foot_" + q, F[q][1])
        for q, sg, s_ in (("l", 1, -1), ("r", -1, 1)):
            if q in hold: continue
            sh = h.P[I["upperarm_" + q]]; a = c * s_; at = np.array([sg * .03, -.20 + .24 * a, -.30 - .10 * a]) if run else np.array([sg * .075, -.07 + .21 * a, -.52 + .035 * abs(a)]); h.limb("upperarm_" + q, "lowerarm_" + q, "hand_" + q, sh + at * k, np.array([sg * .35, 1., -.2])); d = unit(h.P[I["hand_" + q]] - h.P[I["lowerarm_" + q]]); h.hand(q, d + np.array([0, 0, -.1]), (-sg, .10, .05), .6)
        for i, m in enumerate(h.mats()): A[n, i] = (T @ np.r_[m, [[0, 0, 0, 1.]]] @ inv[i] @ Ti)[:3]
    h.L, h.root = L0, r0; h.fk(); d = dict(A=A, stride=S, kind=kind); bw = h.b["W"][:13380]; pts, wts = [], []
    for n, v, F_, *_ in W.P:                                             # shares of the bones: own ones for body and clothes, the nearest cloth or skin for everything else
        w = h.sewn_t.W if n == "trousers" else h.sewn.W if n == "shirt" else W.sho.W if n == "shoes" else None
        if n == "skin" and len(h.skin_u) == len(v) and h.skin_u.max() < len(bw): w = bw[h.skin_u]
        if w is not None: m = min(len(w), len(v)); pts.append(np.asarray(v)[:m]); wts.append(w[:m])
    pts, wts = np.concatenate(pts), np.concatenate(wts)
    from mathutils.kdtree import KDTree
    tr = KDTree(len(pts)); [tr.insert(p, i) for i, p in enumerate(pts)]; tr.balance(); own = {n: (np.asarray(v), None) for n, v, *_ in W.P}
    for o in objects:
        p = W.own(np.array([x.co for x in o.data.vertices]) if o.type == "MESH" else np.array([x.vector for x in o.data.position_data])); n = o.name.split("_", 2)[-1]; w = None
        if n == "trousers" and len(h.sewn_t.W) == len(p): w = h.sewn_t.W
        elif n == "shoes" and len(W.sho.W) == len(p): w = W.sho.W
        elif n == "skin" and len(h.skin_u) == len(p) and h.skin_u.max() < len(bw): w = bw[h.skin_u]
        elif n == "shirt" and len(h.sewn.W) == len(p): w = h.sewn.W
        elif n in ("hat", "eyes") or n.startswith("man_") or n == "long": w = np.zeros((len(p), bw.shape[1]), np.float32); t = np.clip((h.P[I["neck_01"]][2] - .02 * k - p[:, 2]) / (.10 * k), 0, 1) if n == "long" else np.zeros(len(p)); w[:, I["head"]] = 1 - t; w[:, I["spine_03"]] = t
        elif n in ("can", "handle", "spout", "stick"): w = np.zeros((len(p), bw.shape[1]), np.float32); w[:, I["hand_r"]] = 1
        if w is None: w = np.stack([np.mean([wts[i] for _, i, _ in tr.find_n(q, 3)], 0) for q in p])
        top = np.argsort(-w, 1)[:, :4]; w4 = np.take_along_axis(w, top, 1); w4 = w4 / np.maximum(w4.sum(1, keepdims=True), 1e-6); d["i_" + o.name], d["w_" + o.name] = top.astype(np.int16), w4.astype(np.float32)
    np.savez_compressed(out, **d); W.say.append("%s reach %.2f" % (kind, miss))
