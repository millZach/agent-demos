"""check.py [from to]: contact, crossing, joints and jerks of the moth for every one of the 60 pictures a second, from the same functions that move the real meshes. Prints the worst of each"""
import sys, time
from stage import *
from multiprocessing import Pool
import motion as mo, wingdef as WD, animal as an
from kit import unit, smooth
from common import post
np.set_printoptions(precision=3, suppress=True, linewidth=170)
C, U, V, N, _ = post.frame("moth"); LEG = list(an.LEGS)
G = {}
for w in "FH":
    x0, x1, y0, y1 = WD.BOX[w]; X, Y = np.meshgrid(np.arange(.02, x1, .03), np.arange(y0, y1, .03), indexing="ij"); P = np.stack([X.ravel(), Y.ravel()], 1); G[w] = P[WD.inside(P, WD.outline(w))]
Zs = {(w, s): an.wing_shape(w, *G[w].T, s) for w in "FH" for s in (1, -1)}
def boxdepth(P, lo, hi):
    """>0: how deep inside the box"""
    return np.minimum(P - lo, hi - P).min(1)
def in_lid(P, t):
    M = mo.lid_frame(t); Q = (P - M[:3, 3]) @ M[:3, :3] - C
    return boxdepth(np.stack([Q @ U, Q @ V, Q @ N], 1), np.array([-.225, -.147, -.0105]), np.array([.225, .147, .0048]))
def loft_depth(L, P):
    """>0: how deep inside chest or hind body"""
    i = np.arange(2, L.n - 2, 2); d = P[:, None] - L.c[i]; al = (d * L.T[i]).sum(2); k = np.abs(al).argmin(1); r = np.arange(len(P))
    x, y = (d[r, k] * L.X).sum(1), (d[r, k] * L.D[i][k]).sum(1); q = np.hypot(x / L.a[i][k], y / L.b[i][k])
    return np.where(np.abs(al[r, k]) < .012, (1 - q) * np.minimum(L.a[i][k], L.b[i][k]), -1)
def seg(line, r, m=30):
    i = np.linspace(0, len(line) - 1, m).astype(int); return line[i], r[i]
def way(t):
    t = float(t); b = an.state(t); W = b["W"]; Mh, ch = an.head_at(t); pt = {}
    for k in LEG[:4]: g_ = an.leg_at(k, t); pt["toe " + k] = g_["toe"]; pt["knee " + k] = g_["knee"]
    pt["head"] = ch; pt["face"] = ch + Mh[:, 1] * .3; pt["feeler tip"] = an.feeler(-1, t)[0][-1]; pt["chest"] = W(b["thorax"].at(np.array([.6]), np.array([0.]))[0])[0]; pt["hind end"] = W(b["abd"].at(np.array([.98]), np.array([0.]))[0])[0]
    for g in b["wings"]: q = np.array([[1.70, -.02]]) if g.w == "F" else np.array([[1.05, -.20]]); pt[f"wing {g.w}{g.s:+d} tip"] = W(g.put(*q.T))[0]
    pt["lid edge"] = mo.on_lid(t, 0, .146, 0)
    return pt
def one(t):
    t = float(t); r = {}; b = an.state(t); W = b["W"]; Mh, ch = an.head_at(t)
    P1 = {}
    for k in LEG:
        g = an.leg_at(k, t); rf, rt, rr = an._radii(g["th"]); P1[k] = [seg(g["fem"], rf), seg(g["tib"], rt), seg(g["tar"], rr, 40)]
        bg, _ = an._bags(k, t); Vv = np.vstack(bg.V); claws = np.vstack(bg.V[-2:]); foot = np.vstack(bg.V[-10:])
        F = mo.foot(k, t) if k[0] != "h" else None; air = g["air"]
        # what it stands on
        h = None
        if k[0] == "h": h = Vv[:, 2].min() - .0
        elif not air:
            for a, b_, f, _h in mo.PLAN[k]:
                if a <= t <= (1e9 if b_ is None else b_):
                    if f is mo.at_lid or f.__qualname__.startswith("on_back"):
                        M = mo.lid_frame(t); Q = ((foot - M[:3, 3]) @ M[:3, :3] - C); near = (Q @ N < 0) & (Q @ V < .1455); Q = Q @ N; h = (-.0105 - Q[near]).min(); fr = (M[:3, :3].T @ (g["toe"] - M[:3, 3]))
                    elif f.__qualname__.startswith("on_key"): 
                        q = f.__closure__; cell = [c.cell_contents for c in q if isinstance(c.cell_contents, tuple)][0]; h = foot[:, 2].min() - (mo.TOP - mo.DOWN * sum(mo.press(t, i) for i, (l, qq) in enumerate(mo.TAPS) if qq == cell)); fr = g["toe"] - (0, 0, h)
                    elif f is mo.on_pad: h = foot[:, 2].min() - (mo.PAD - .0009 * mo.click(t))
                    elif f.__qualname__.startswith("at_rim"): z = mo.BASE if k != "ml" else .8003; c2 = foot[foot[:, 1] > -.3498]; h = (c2[:, 2].min() - z) if len(c2) else 9.
                    else: h = None
        r["contact", k] = h if h is not None else np.nan
        r["reach", k] = g["reach"]
        kn = np.degrees(np.arccos(np.clip(-g["a1"] @ g["a2"], -1, 1))); r["knee", k] = kn
        T = unit(np.gradient(g["tar"], axis=0)); r["ankle", k] = np.degrees(np.arccos(np.clip(g["a2"] @ T[6], -1, 1)))
        c = [14, 38, 53, 65, 74]; r["links", k] = max(np.degrees(np.arccos(np.clip(T[c[i]] @ T[c[i + 1]], -1, 1))) for i in range(4))
        r["twist", k] = g["twist"]; r["len", k] = np.linalg.norm(np.diff(g["tar"], axis=0), axis=1).sum()
        # crossing
        d = in_lid(Vv, t); r["leg in lid", k] = d.max()
        if k[0] != "h":
            r["leg in base", k] = boxdepth(Vv, np.array([-.225, -.3498, .7990]), np.array([.225, -.0498, .8150])).max()
            r["leg in desk", k] = boxdepth(Vv, np.array([-.66, -.340, .745]), np.array([.66, .39, .7990])).max()
            kd = (Vv[:, 0] > -.21) & (Vv[:, 0] < .21) & (Vv[:, 1] > -.193) & (Vv[:, 1] < -.064); r["leg in keys", k] = (mo.TOP - .0002 - mo.DOWN * 1.0 * (t < 11.05) - Vv[kd, 2]).max() if kd.any() else -1
        Q = (Vv - ch) @ np.linalg.inv(Mh).T / an.HS
        e = -1
        for s in (-1, 1): e = max(e, (1 - np.linalg.norm((Q - np.array([.044 * s, .019, -.004])) / np.array([.0455, .0565, .0605]), axis=1)).max() * .05)
        r["leg in head", k] = max(e, (1 - np.linalg.norm(Q / np.array([.060, .058, .058]), axis=1)).max() * .058)
        Vb = W.back(np.vstack([g["fem"][12:], g["tib"], g["tar"]])); r["leg in body", k] = max(loft_depth(b["thorax"], Vb).max(), loft_depth(b["abd"], Vb).max())
    for i, k in enumerate(LEG):
        for j in LEG[i + 1:]:
            m = 9.
            for A, ra in [(P1[k][0][0][11:], P1[k][0][1][11:])] + P1[k][1:]:              # without the first third of the thigh, that lies in the fur
                for B, rb in [(P1[j][0][0][11:], P1[j][0][1][11:])] + P1[j][1:]:
                    m = min(m, (np.linalg.norm(A[:, None] - B[None], axis=2) - ra[:, None] - rb[None]).min())
            r["leg-leg", k + " " + j] = -m
    # head, mouth and feelers against the lid
    pal = np.array([(.018 * s, .040, -.040) for s in (-1, 1)] + [(.021 * s, .072, -.056) for s in (-1, 1)] + [(.019 * s, .096, -.046) for s in (-1, 1)] + [(.017 * s, .115, -.032) for s in (-1, 1)]) * an.HS
    a, b_ = np.meshgrid(np.linspace(0, np.pi, 12), np.linspace(0, 6.28, 20)); S = np.stack([np.sin(a) * np.cos(b_), np.sin(a) * np.sin(b_), np.cos(a)], -1).reshape(-1, 3)
    H = np.vstack([S * (.060, .058, .058)] + [S * (.0455, .0565, .0605) + (.044 * s, .019, -.004) for s in (-1, 1)]) * an.HS
    r["head in lid", ""] = in_lid(np.vstack([H, pal]) @ Mh.T + ch, t).max() + .0
    M = mo.lid_frame(t); Q = (np.vstack([H, pal]) @ Mh.T + ch - M[:3, 3]) @ M[:3, :3] - C; q = np.stack([Q @ U, Q @ V, Q @ N], 1); q = np.maximum(np.maximum(np.array([-.225, -.147, -.0105]) - q, q - np.array([.225, .147, .0048])), 0); r["head to lid", ""] = -np.linalg.norm(q, axis=1).min()
    fe = np.vstack([an.feeler(s, t)[0] for s in (-1, 1)]); r["feeler in lid", ""] = in_lid(fe, t).max(); r["feeler in desk", ""] = .82 - fe[(np.abs(fe[:, 0]) < .66) & (fe[:, 1] > -.35)][:, 2].min() if ((np.abs(fe[:, 0]) < .66) & (fe[:, 1] > -.35)).any() else -1
    # wings
    Wg = {}
    for g in b["wings"]: Wg[g.w, g.s] = (g, g.put(*G[g.w].T, Zs[g.w, g.s]))
    for s in (1, -1):
        g, PF = Wg["F", s]; h, PH = Wg["H", s]
        for nm, P in (("own", PH),):
            d = P - g.root; x, y = d @ g.U / WD.SCALE["F"], d @ g.V / WD.SCALE["F"]
            ok = WD.inside(np.stack([x, y], 1), WD.outline("F")) & (x > .16)
            if ok.any():
                zF = (g.put(x[ok], y[ok]) - g.root) @ g.N; gap = zF - d[ok] @ g.N; r["hind through front wing", s] = -gap.min()
        for w in "FH":
            Pb = Wg[w, s][1]; k = np.linalg.norm(G[w], axis=1) > .22
            r["wing in body", w + str(s)] = max(loft_depth(b["thorax"], Pb[k]).max(), loft_depth(b["abd"], Pb[k]).max())
            Pw = W(Pb); r["wing in desk", w + str(s)] = boxdepth(Pw, np.array([-.67, -.36, .74]), np.array([.67, .40, .81])).max(); r["wing under floor", w + str(s)] = -Pw[:, 2].min()
            r["tip", w + str(s)] = 0
    g, PF = Wg["F", 1]; q = Wg["F", -1][1]; d = q - g.root; x, y = d @ g.U / WD.SCALE["F"], d @ g.V / WD.SCALE["F"]; ok = WD.inside(np.stack([x, y], 1), WD.outline("F")) & (x > .16)
    r["left over right front wing, gap", ""] = -(np.abs(d[ok] @ g.N - (g.put(x[ok], y[ok]) - g.root) @ g.N)).min() if ok.any() else -9
    return t, r, None
if __name__ == "__main__":
    a, b = (float(x) for x in (sys.argv[1:3] or (10.75, 15.75))); s = time.time()
    setup("move", 11.0, False)
    T = np.arange(round(a * 240), round(b * 240) + 1) / 240; HZ = int(os.environ.get("HZ", 60))
    with Pool(14) as p: ra, rb = p.map_async(one, np.arange(round(a * HZ), round(b * HZ) + 1) / HZ, 4), p.map_async(way, T, 16); R, Pt = ra.get(), rb.get()
    names = {}
    for t, r, _ in R:
        for (n, k), v in r.items(): names.setdefault(n, []).append((v, t, k))
    print(f"{len(R)} pictures measured, {time.time() - s:.0f} s")
    mm = lambda v: f"{v * 1000:7.1f} mm"
    for n in ("leg in lid", "leg in base", "leg in desk", "leg in keys", "leg in head", "leg in body", "leg-leg", "head in lid", "head to lid", "feeler in lid", "feeler in desk", "hind through front wing", "wing in body", "wing in desk", "wing under floor", "left over right front wing, gap"):
        by = {}
        for v, t, k in names[n]: 
            if k not in by or v > by[k][0]: by[k] = (v, t)
        q = sorted(by.items(), key=lambda x: -x[1][0])[:4]
        bad = sorted({round(t, 2) for v, t, k in names[n] if v > .0005})
        print(f"{n:32s}", "  ".join(f"{k}: {mm(v)} at {t:.2f}" for k, (v, t) in q), "| inside: " + (f"{bad[0]}..{bad[-1]} ({len(bad)})" if bad else "never"))
    print("--- contact (lowest point over what it stands on), joints")
    for k in LEG:
        g = lambda n: np.array([(v, t) for v, t, q in names[n] if q == k])
        c = g("contact"); c = c[np.isfinite(c[:, 0])] if np.isfinite(c[:, 0]).any() else np.zeros((1, 2)); f = lambda A, i: f"{A[i, 0]:.0f} ({A[i, 1]:.2f})"
        kn, an_, li, re = g("knee"), g("ankle"), g("links"), g("reach")
        print(f"{k}: contact {c[:, 0].min() * 1000:5.2f} .. {c[:, 0].max() * 1000:5.2f} mm ({c[c[:,0].argmax(),1]:.2f})  knee {f(kn, kn[:, 0].argmin())} .. {f(kn, kn[:, 0].argmax())}  foot from shin max {f(an_, an_[:, 0].argmax())}  links max {f(li, li[:, 0].argmax())}  reach max {re[:, 0].max():.2f} ({re[re[:, 0].argmax(), 1]:.2f})  frame min {g('twist')[:, 0].min():.2f}  length {g('len')[:,0].min()*1000:.1f}..{g('len')[:,0].max()*1000:.1f}")
    # slide while standing
    for k in LEG[:4]:
        w = 0
        for a_, b_, f, _h in mo.PLAN[k]:
            if f is mo.on_pad or f.__qualname__.startswith("aloft"): continue
            q = [(t, r) for t, r, _ in R if a_ <= t <= (1e9 if b_ is None else b_)]
            if len(q) < 2: continue
            P = []
            for t, r in q:
                M = mo.lid_frame(t) if (f is mo.at_lid or f.__qualname__.startswith("on_back")) else np.eye(4); P.append((M[:3, :3].T @ (mo.foot(k, t).toe - M[:3, 3])) * ((1, 1, 0) if f.__qualname__.startswith("on_key") else 1))
            w = max(w, np.ptp(np.array(P), axis=0).max())
        print(f"slides while standing {k}: {w * 1000:.3f} mm")
    print("--- way of the points: largest speed m/s, acceleration m/s2, largest change of acceleration within 1/240 s (kink) and when")
    P = {k: np.array([p[k] for p in Pt]) for k in Pt[0]}
    for k, p in P.items():
        v = np.gradient(p, 1 / 240, axis=0); ac = np.gradient(v, 1 / 240, axis=0); j = np.linalg.norm(np.diff(ac, axis=0), axis=1); s_, c = np.linalg.norm(v, axis=1), np.linalg.norm(ac, axis=1)
        i, m, n = s_.argmax(), c[3:-3].argmax() + 3, j[3:-3].argmax() + 3
        print(f"{k:14s} speed {s_[i]:5.2f} ({T[i]:.2f})  accel {c[m]:7.1f} ({T[m]:.2f})  kink {j[n]:6.1f} ({T[n]:.2f})  still for {max(np.diff(np.append(np.append(-1, np.nonzero(s_ > .004)[0]), len(s_))) - 1) / 240:.2f} s")
    np.savez(SO + "/way.npz", T=T, **P)
