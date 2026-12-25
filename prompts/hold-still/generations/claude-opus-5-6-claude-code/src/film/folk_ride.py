"""One rider of 1913 on one horse, everything in the horse's own frame. rider(horse, spec) -> list of pieces (name, v, F, material key, attrs, uv) and strands"""
import numpy as np, math, bpy
import folk_human as H, folk_dress as DR, folk_wear as FW, folk_shirt as FS, folk_horse as FH, folk_tack as TK, folk_lib as L
from folk_human import unit, E, axang
from folk_tack import tree, near, cast


def inside(T, P, sg):
    """how far each point of a leg lies inside the outermost surface of horse, blanket and saddle, measured sideways"""
    d = np.zeros(len(P))
    for i, p in enumerate(P):
        c, n = cast(T, (sg * 1.2, p[1], p[2]), (-sg, 0, 0), 1.2)
        if c is not None: d[i] = max(0., c[0] * sg - p[0] * sg)
    return d


def within(T, p, sg):
    c, n = cast(T, (sg * 1.2, p[1], p[2]), (-sg, 0, 0), 2.4); return c is not None and c[0] * sg > p[0] * sg


def seat(h, horse, seat_z, spec, T):
    """sit h down on the saddle of the posed horse; T = tree of horse + saddle + blanket in the horse frame"""
    f = lambda p: horse.G[4] @ (np.asarray(p, float) - horse.b["h"][4]) + horse.P[4]; s = h.k / .1; I = h.I; lean, side, twist = spec.get("lean", 4), spec.get("side", 0), spec.get("twist", 0)
    h.L = [np.eye(3)] * len(h.N); S = f([0, TK.SEAT_Y + spec.get("back", .0), seat_z]); hip = S + np.array([side * .0006, .0, .112 * s]); h.root = hip - (h.J[I["thigh_l"]] + h.J[I["thigh_r"]]) / 2; h.set(pelvis=(-10, side * .5, twist * .15), spine_01=(8 + lean * .4, side * .3, twist * .25), spine_02=(1 + lean * .3, side * .1, twist * .25), spine_03=(lean * .3 - 3, -side * .5, twist * .25))
    for q, sg in (("l", 1), ("r", -1)):
        e = spec.get("leg_" + q, (0, 0, 0)); an = f([sg * (.395 + e[0]), TK.SEAT_Y - .15 + e[1], seat_z - .655 * s + e[2]]); best = None
        for out in np.arange(.3, 1.25, .1):                      # open the knee until the thigh clears saddle and horse
            h.limb("thigh_" + q, "calf_" + q, "foot_" + q, an, np.array([sg * out, -1., .25])); m = h.b["W"][:13380][:, [I["thigh_" + q], I["calf_" + q]]].sum(1) > .9; K0, K1, K2 = h.P[I["thigh_" + q]], h.P[I["calf_" + q]], h.P[I["foot_" + q]]; tt = np.linspace(.3, 1, 8)[:, None]; P = np.concatenate([K0 + (K1 - K0) * tt, K1 + (K2 - K1) * np.linspace(.1, .8, 6)[:, None]]); need = np.r_[np.linspace(.052, .046, 8), np.full(6, .046)] * s; g = []
            for p_ in P: g.append(near(T, p_)[2] * (-1 if within(T, p_, sg) else 1))
            d = np.maximum(need - np.array(g), 0); w = d.max() + .1 * d.mean()
            if best is None or w < best[0] - .0015: best = (w, out)
            if w < .001: break
        h.limb("thigh_" + q, "calf_" + q, "foot_" + q, an, np.array([sg * best[1], -1., .25])); spec.setdefault("say", []).append((q, "knee out %.1f" % best[1], "middle of the leg short of %.1f cm" % (best[0] * 100)))
        fo = unit(np.array([sg * (.42 + e[3] if len(e) > 3 else .42), -1., -.05])); i = I["foot_" + q]; r0 = unit((h.J[I["ball_" + q]] - h.J[i]) * [1, 1, 0]); G0 = np.stack([r0, np.cross([0, 0, 1.], r0), [0, 0, 1.]], 1); up = unit(np.array([sg * -.10, .08, 1.])); x = unit(fo - up * (fo @ up)); h.glob("foot_" + q, np.stack([x, np.cross(up, x), up], 1) @ G0.T)
    n = spec.get("neck", (0, 0, 0)); hd = spec.get("head", (0, 0, 0)); h.set(neck_01=(-4 + n[0], n[1], n[2]), head=(hd[0], hd[1], hd[2])); return S


def arms(h, S, spec):
    """hands on the reins in front of the belt"""
    s = h.k / .1
    for q, sg in (("l", 1), ("r", -1)):
        a = spec.get("hand_" + q, (sg * .045, -.30, .20)); wr = S + np.array(a) * s; el = spec.get("elbow_" + q, (sg * .8, .8, -.6)); h.set(**{"clavicle_" + q: (0, spec.get("shrug", -5) * -sg, 0)}); fd, pd = spec.get("point_" + q, ((-sg * .42, -.80, -.30), (-sg * .60, .20, -.45)))
        tw = np.array(fd, float); h.limb("upperarm_" + q, "lowerarm_" + q, "hand_" + q, wr, el); h.hand(q, fd, pd, .6); h.curl(q, spec.get("grip_" + q, (.62, .72, .78, .80)), .55)
    return h


def apart(h, S, spec):
    """the two hands never share the same air: moves the wrists sideways until 1 cm is free between them"""
    W = h.b["W"][:13380]; ids = {}
    for q in "lr": ids[q] = np.flatnonzero(W[:, [i for n, i in h.I.items() if n.endswith("_" + q) and n.split("_")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")]].sum(1) > .5)
    F = {q: [f for f in (h.b["F"][i] for i in h.b["body"]) if np.isin(f, ids[q]).all()] for q in "lr"}
    for k in range(14):
        B = h.body()[:13380]; T = tree(B, F["l"]); g = 1.
        for p in B[ids["r"]][::2]: c, n, d = near(T, p); g = min(g, d if (p - c) @ n > 0 else -d)
        if g > .010: break
        for q, sg in (("l", 1), ("r", -1)): a = list(spec["hand_" + q]); a[0] += sg * .008; spec["hand_" + q] = a
        arms(h, S, spec)
    spec.setdefault("say", []).append("hands %.1f cm apart after %d" % (g * 100, k))


def build(horse, spec, seatz, solids, tag="r"):
    """-> pieces [(name, v, F, material, {attr}, loop uv or None)], strands {name: P}, h"""
    h = H.Human(**spec["body"]); s = h.k / .1; T = tree(np.concatenate([v for v, F in solids]), [[int(i) + o for i in f] for (v, F), o in zip(solids, np.r_[0, np.cumsum([len(v) for v, F in solids])[:-1]]) for f in F]); S = seat(h, horse, seatz, spec, T); arms(h, S, spec); apart(h, S, spec); P = []; B = h.body(); fr = None if spec.get("fringe") else DR.head_box(h)[0][1] - .035 * s; leg = np.flatnonzero(h.b["W"][:13380][:, [h.I[n] for n in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r")]].sum(1) > .6); h.squash = np.zeros((len(B), 3)); mv = 0
    for i in leg:                                                      # flesh gives way: what presses against saddle and horse lies flat on it
        c, n, d = near(T, B[i])
        if d > .13: continue
        w = within(T, B[i], np.sign(B[i][0]) or 1)
        if w or d < .006: u = (c - B[i]) * (1 if w else -1) / max(d, 1e-6); h.squash[i] = c + u * .006 - B[i]; mv = max(mv, np.linalg.norm(h.squash[i]))
    B = B + h.squash; spec["say"].append("flesh pressed %.1f cm" % (mv * 100))
    fl_ = spec.get("flannel", "collar" in spec and "face" not in spec)          # the nine of 1913, new row only: src/folk_shirt.py
    w_ = (FS.flannel if fl_ else FW.shirt_trousers)(h, [], {**dict(folds=spec.get("folds", 2.0), seed=spec.get("seed", 1), loose=spec.get("loose", .036), grow=spec.get("grow", .13), bend=spec.get("bend", .12), **({"collar": spec["collar"]} if "collar" in spec else {}), rolled=spec.get("rolled") or (.72 if spec.get("gloves", 1) > 1 else None), hem=-.165, flare=.004, bag=.003, fine=spec.get("fine", 2), fine2=spec.get("fine", 2), grow2=.03, bend2=.3), **(FS.cut(spec) if fl_ else {})}, tag); pv = w_[1][0]
    sv_ = h.tight if fl_ else h.shirt[0].copy(); w_[0] = FW.hang(h, w_[0], spec.get("blouse", 1.15) * (.35 if fl_ else 1), spec.get("seed", 1))
    if fl_: w_[0] = FS.sew(h, w_[0], spec.get("seed", 1))
    for i in range(len(pv)):                                           # cloth between leg and saddle
        c, n, d = near(T, pv[i])
        if d < .10:
            w = within(T, pv[i], np.sign(pv[i][0]) or 1)
            if w or d < .003: pv[i] = c + (c - pv[i]) * (1 if w else -1) / max(d, 1e-6) * .003
    for q in "lr":                                                     # the ends of the breeches go down inside the leggings
        a, b_ = h.P[h.I["calf_" + q]], h.P[h.I["foot_" + q]]; ax = b_ - a; ln = np.linalg.norm(ax); ax = ax / ln; t = (pv - a) @ ax / ln; o_ = pv - a - (t * ln)[:, None] * ax; r = np.linalg.norm(o_, axis=1); m = (t > .10) & (r < .14); lim = np.interp(t, [.08, .18, .24, .5], [.095, .054, .044, .040]) * s; k = np.where(m & (r > lim), lim / np.maximum(r, 1e-6), 1.); pv += o_ * (k - 1)[:, None]
    P.append(("breeches", *w_[1], "breeches", {}, None)); P.append(("shirt", *w_[0], "shirt", dict(seam=h.seam) if len(getattr(h, "seam", [])) == len(w_[0][0]) else {}, None)); P.append(("button", *h.buttons, "button", {}, None)); (sv, sF), (pv, pF) = h.shirt, h.trousers; skinb = ["head", "neck_01", "spine_03"] + (["lowerarm_l", "lowerarm_r"] if spec.get("rolled") else []) + ([] if spec.get("gloves", 1) else [f"{n}_{q}" for q in "lr" for n in ["hand"] + [f"{f}_0{j}" for f in ("thumb", "index", "middle", "ring", "pinky") for j in (1, 2, 3)]]); u, F, uv = DR.body_part(h, skinb); z = h.v0[u, 2]; ok = (z > h.J[h.I["neck_01"]][2] - .085 * s) | (np.abs(h.v0[u, 0]) > .25 * s); FF = [f for f in F if ok[f].all()]; o = [i for i, f in enumerate(F) if ok[f].all()]; st = np.r_[0, np.cumsum([len(f) for f in F])]; uv = np.concatenate([uv[st[i]:st[i + 1]] for i in o]); h.skin_u = u; P.append(("skin", B[u], FF, "skin", dict(scalp=DR.scalp_mask(h, None, fr)[u], **dict(zip(("flush", "stub"), DR.face_tone(h, u)))), uv)); V, F, ir = DR.eyes(h, spec.get("gaze", (0, 0))); P.append(("eyes", V, F, "eyeball", dict(iris=ir), None))
    bodyF = [h.b["F"][i] for i in h.b["body"]]
    if spec.get("gloves", 1):
        g = DR.Wear("toigo_gloves_short", h, .0012, 1, None, 1); P.append(("gloves", h.skin(g.v, g.W), g.F, "glove", {}, None))
        if spec["gloves"] > 1:                                     # gauntlets: a wide stiff cuff over the sleeve
            if fl_:
                tr = FS.arm_(h.sewn.W, h) < .4; around = [(pv, pF), *solids]
                late = lambda belt: [P.append(("gauntlet", *FS.cuff(h, q, (B, bodyF), [(w_[0][0][:len(sv)], [f for f in sF if tr[f].all()]), *around, belt], spec.get("seed", 1), FS.cut(spec)["gaunt"]), "glove", {}, None)) for q in "lr"]          # after the belt, see below
            for q in ("" if fl_ else "lr"):
                R_, N = DR.limb_ring(h, "lowerarm_" + q, "hand_" + q, 1.10, .62, 11, 36, .003, sv, sF); R0, _ = DR.limb_ring(h, "lowerarm_" + q, "hand_" + q, 1.10, .62, 11, 36, .0045, B, bodyF); c = R_.mean(1, keepdims=True); a, b_ = h.P[h.I["lowerarm_" + q]], h.P[h.I["hand_" + q]]; ln = np.linalg.norm(b_ - a); t = np.linspace(0, 1, 11)[:, None]; cc = (b_ + (a - b_) * (t * .48 - .10))[:, None]; want = (.031 + .032 * t) * s; r0 = np.linalg.norm(R0 - cc, axis=-1); r1_ = np.linalg.norm(R_ - cc, axis=-1); rad = np.maximum(np.maximum(r0 + .006, want), np.where((t > .45) & (r1_ < .074 * s), r1_ + .003, 0)); rad[5:] = rad[5:] * .4 + rad[5:].max(1, keepdims=True) * .6; wq = np.clip(t * 2.6, 0, 1); rad = np.linalg.norm(R0 - cc, axis=-1) * (1 - wq) + rad * wq; X = cc + N * rad[..., None]; V, F = DR.sleeve_mesh(X[::1], .003); P.append(("gauntlet", V, F, "glove", {}, None))
    # leggings of canvas from under the knee to the ankle, laced on the outside
    for q, sg in (("l", 1), ("r", -1)):
        R1, N = DR.limb_ring(h, "calf_" + q, "foot_" + q, .20, 1.0, 22, 40, .007, B, bodyF); R2, _ = DR.limb_ring(h, "calf_" + q, "foot_" + q, .20, 1.0, 22, 40, .006, pv, pF); a, b_ = h.P[h.I["calf_" + q]], h.P[h.I["foot_" + q]]; t = np.linspace(.20, 1.0, 22); cc = a + (b_ - a) * t[:, None]; r1, r2 = np.linalg.norm(R1 - cc[:, None], axis=-1), np.linalg.norm(R2 - cc[:, None], axis=-1); r2 = np.where((t < .40)[:, None] & (r2 < r1 + .035), r2, 0); r = np.maximum(r1, r2 * np.clip((.42 - t) / .1, 0, 1)[:, None] + r1 * (1 - np.clip((.42 - t) / .1, 0, 1)[:, None])); r = np.minimum(r, .080 * s)
        for _ in range(3): r = (np.roll(r, 1, 1) + np.roll(r, -1, 1) + 2 * r) / 4; r[1:-1] = (r[:-2] + r[2:] + 2 * r[1:-1]) / 4
        r += .0012 * np.sin(np.arange(22) * 1.7 + 1)[:, None] * np.cos(np.arange(40) * .32 + np.arange(22)[:, None] * .5); r[-2:] += np.array([.003, .007])[:, None]; X = cc[:, None] + N * r[..., None]; V, F = DR.sleeve_mesh(X, .0028); P.append(("legging", V, F, "canvas", {}, None))
        j = int(np.argmax(N[5] @ np.array([sg, .1, 0]))); edge = X[1:-1, j] + N[1:-1, j] * .002; V, F = TK.ribbon(edge, N[1:-1, j], .022, .0018); P.append(("lace", V, F, "canvas", {}, None)); zig = np.array([X[i, (j + (1 if i % 2 else -1)) % 40] + N[i, j] * .0035 for i in range(2, 21)]); V, F = TK.tube(zig, .0016, 5); P.append(("lace", V, F, "lace", {}, None))
        top = X[1] ; V, F = TK.ribbon(X[1] + N[1] * .002, N[1], .020, .0025, True); P.append(("strap", V, F, "leather", {}, None))
    sho = DR.Wear(spec.get("shoes", "mindfront_shoes_biker_boots_male"), h, .001, 1, lambda v: v[:, 2] < .15 * s, 0); P.append(("shoes", h.skin(sho.v, sho.W), sho.F, "shoe", {}, None))
    # belt round the waistband
    i = h.I["pelvis"]; G, p0 = h.G[i], h.P[i]; wz = h.J[h.I["spine_01"]][2] + .010 * s; c = G @ (np.array([0, h.J[i][1], wz]) - h.J[i]) + p0; T1, T2 = tree(pv, pF), tree(sv_, sF); th = np.arange(72) * 2 * np.pi / 72; R_ = []; N = []
    for t in th:
        d = G @ np.array([math.sin(t), -math.cos(t), 0]); r = 0
        for T_ in (T1, T2):
            for dz in (-.018, 0, .018):                              # from the inside out: arms in front of the belt do not count
                p, n = cast(T_, c + G @ np.array([0, 0, dz]), d, .26)
                if p is not None: r = max(r, (p - c) @ d)
        R_.append(r); N.append(d)
    R_ = np.array(R_); R_ = np.where(R_ < .05, np.median(R_), R_)
    for _ in range(4): R_ = np.maximum(R_, 0) * .5 + (np.roll(R_, 1) + np.roll(R_, -1)) * .25
    N = np.array(N); V, F = TK.ribbon(c + N * (R_ + .0035)[:, None], N, .044, .0035, True); P.append(("belt", V, F, "webbelt", {}, None))
    if fl_:
        FS.over_belt(w_[0][0], c, G, R_ + .0035)                       # the hanging shirt lies on the belt or behind it, never in it
        if spec.get("gloves", 1) > 1: late((V, F))
    b0 = c + N[0] * (R_[0] + .009); V, F = TK.ball(np.zeros(3), 1., 4, 2); q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [.028, .024]; X = G[:, 0]; Z = G[:, 2]; V = np.array([b0 + X * a + Z * b_ + N[0] * d for d in (-.003, .001) for a, b_ in q]); P.append(("buckle", V, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "brass", {}, None))
    hat = DR.hang_on(DR.campaign_hat(h, spec.get("seed", 0), spec.get("hat", 0), sat=spec.get("hatz", .012), peak=spec.get("peak", 0.)), h, "head"); V, F, m, sd = hat.get(); P.append(("hat", V, F, m, dict(shade=sd), None)); ce, _, _, br, _ = DR.head_box(h)
    st = DR.face_strands(h, spec.get("seed", 0), spec.get("mous", 0), spec.get("brow", .5), 1., 0, spec.get("hair", .014), cut=br + (.045 if fr is None else .012) * s, front=fr)
    if "paint" in spec: import folk_face as FC; st.update(FC.brows(h, spec.get("seed", 0) + 5, spec["paint"]))
    return P, st, h, S
