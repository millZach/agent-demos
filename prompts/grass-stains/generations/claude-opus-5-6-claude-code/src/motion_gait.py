"""Grass Stains: walking and running. Footsteps are planned on the soil, the pelvis is carried by one push per foot contact (free flight between them), legs by IK."""
import numpy as np
from scipy.optimize import lsq_linear
from motion_lib import *

class Steps(list):
    pass

def plan_steps(t0, t1, stepT, contact, first, keep=()):
    """landing times from t0: list of dict(s, on, off)"""
    out = []; t = t0; s = first
    while t < t1:
        out.append(dict(s=s, on=t, off=t + contact(t))); t += stepT(t); s = "L" if s == "R" else "R"
    return out

def carry(t, steps, ref, w_ref, acc0=0., x0=None, v0=None, pos=False, reg=0.02, w0=20., skew=None):
    """double integral of one early and one late push per contact, fitted to ref(t). pos: pushes only upwards (vertical, with gravity acc0)"""
    dt = t[1] - t[0]; cols = []; own = []
    for k, st in enumerate(steps):
        a, b = max(st["on"], t[0] - 0.3), min(st["off"], t[-1] + 0.4); L = b - a
        if L <= 0: continue
        m = int(np.clip(np.ceil(L / 0.13), 2, 12)); h = L / (m + 1)
        for j in range(m): c = a + (j + 1) * h; q = np.abs(t - c) / h; cols.append(np.where(q < 1, 0.5 + 0.5 * np.cos(np.pi * q), 0)); own.append(k)
    A = np.array(cols).T; V = np.cumsum(A, 0) * dt; X = np.cumsum(V, 0) * dt
    tt = t - t[0]; X = np.column_stack([X, np.ones_like(t), tt]); base = 0.5 * acc0 * tt ** 2
    W = np.sqrt(w_ref)[:, None]; n = X.shape[1]
    rows = [X * W]; rhs = [(ref - base) * W[:, 0]]
    pr = [j for j in range(len(own) - 1) if own[j] == own[j + 1]]; R = np.zeros((len(pr), n))
    for i, j in enumerate(pr): R[i, j] = 1; R[i, j + 1] = -1
    rows.append(R * reg * 0.05); rhs.append(np.zeros(len(pr)))
    I = np.zeros((2, n)); I[0, -2] = 1; I[1, -1] = 1; q = np.zeros(2)
    if x0 is not None: rows.append(I[:1] * w0 * 10); rhs.append(np.array([x0]) * w0 * 10)
    if v0 is not None: rows.append(I[1:] * w0); rhs.append(np.array([v0]) * w0)
    lo = np.full(n, -np.inf)
    if pos: lo[:-2] = 0.0
    s = lsq_linear(np.vstack(rows), np.concatenate(rhs), (lo, np.full(n, np.inf)), max_iter=200)
    c = s.x; x = X @ c + base; a = A @ c[:-2] + acc0
    return x, V @ c[:-2] + c[-1] + acc0 * tt, a

def gait(t, path, steps, st, start=None, end=None):
    """t: 120 Hz times. path: dict of arrays x, y (wished pelvis track), yaw. steps from plan_steps, each may get dx, dy, yaw offsets.
    st: dict of arrays over t: q fastness, H pelvis height at landing, comp compression, d_on landing distance in front of the pelvis, width, toeup, liftoff...
    start: {side: (R0, p0)} feet planted before the first step, with off times in start['off']"""
    n = len(t); at = lambda a, x: np.interp(x, t, a)
    X, Y, yaw = path["x"], path["y"], path["yaw"]
    f = np.stack([-np.sin(yaw), np.cos(yaw)], -1); lat = np.stack([np.cos(yaw), np.sin(yaw)], -1)
    plants = []
    if start:
        for s in start["order"]: plants.append(dict(s=s, on=t[0] - 1.0, off=start["off"][s], R0=start[s][0], p0=start[s][1], first=True))
    for i, k in enumerate(steps):
        s = k["s"]; o = k["on"]; c = np.array([at(X, o), at(Y, o)]) if o <= t[-1] else np.array([X[-1], Y[-1]]) + np.array([X[-1] - X[-13], Y[-1] - Y[-13]]) / 12 * HZ * (o - t[-1])
        fo, la = np.array([at(f[:, 0], o), at(f[:, 1], o)]), np.array([at(lat[:, 0], o), at(lat[:, 1], o)])
        p = c + fo * (at(st["d_on"], o) - 0.045 + k.get("df", 0)) + la * (KS[s] * at(st["width"], o) + k.get("dl", 0))
        if "xy" in k: p = np.array(k["xy"], float)
        yw = at(yaw, o) - KS[s] * at(st["splay"], o) + k.get("yaw", 0)
        R0, p0 = plant(s, p[0], p[1], yw); plants.append(dict(k, R0=R0, p0=p0, xy=p, yaw_=yw))
    # --- pelvis track carried by the contacts
    loads = plants
    wr = np.zeros(n) + 0.02; ref = TR.height(X, Y); ref = smooth(ref, 0.05); H = np.zeros(n); cnt = np.zeros(n)
    for k in loads:
        u = (t - k["on"]) / (k["off"] - k["on"]); m = (u >= 0) & (u <= 1); H += m * (st["H"] - k.get("drop", 0) - st["comp"] * np.sin(np.pi * np.clip(u, 0, 1)) - k.get("dip", 0) * np.sin(np.pi * np.clip(u, 0, 1))); cnt += m
    H = np.where(cnt > 0, H / np.maximum(cnt, 1), st["H"]); wr = np.where(cnt > 0, 1.0, 0.01)
    x0 = path.get("p0"); v0 = path.get("v0")
    z, vz, az = carry(t, loads, ref + H, wr, acc0=-G, pos=True, reg=path.get("regz", 0.02), x0=None if x0 is None else x0[2], v0=None if v0 is None else v0[2], w0=path.get("w0", 20.))
    px, vx, ax = carry(t, loads, X, wr + 0.05, reg=0.01, x0=None if x0 is None else x0[0], v0=None if v0 is None else v0[0], w0=path.get("w0", 20.))
    py, vy, ay = carry(t, loads, Y, wr + 0.05, reg=0.01, x0=None if x0 is None else x0[1], v0=None if v0 is None else v0[1], w0=path.get("w0", 20.))
    pp = np.stack([px, py, z], -1); vel = np.stack([vx, vy, vz], -1); acc = np.stack([ax, ay, az], -1)
    # --- phase: pi per step, 0 when the right foot lands
    on = np.array([k["on"] for k in steps]); ph0 = np.array([0. if k["s"] == "R" else np.pi for k in steps]); ph = np.pi * np.arange(len(on)) + ph0[0]
    d0, d1 = on[1] - on[0], on[-1] - on[-2]; on2 = np.concatenate([[on[0] - 3 * d0, on[0] - 2 * d0, on[0] - d0], on, [on[-1] + d1, on[-1] + 2 * d1]]); ph2 = np.concatenate([ph[0] - np.pi * np.array([3, 2, 1]), ph, ph[-1] + np.pi * np.array([1, 2])])
    phi = PchipInterpolator(on2, ph2)(np.clip(t, on2[0], on2[-1])); stp = (on2, ph2)
    return dict(t=t, f=f, lat=lat, yaw=yaw, p=pp, v=vel, a=acc, phi=phi, plants=plants, st=st)

def legs(g, C, PR, swing=None):
    """fills foot, toe and knee controls; g from gait(), PR = pelvis orientation"""
    t, st = g["t"], g["st"]; n = len(t); at = lambda a, x: np.interp(x, t, a); q = st["q"]; f3 = np.concatenate([g["f"], np.zeros((n, 1))], -1); l3 = np.concatenate([g["lat"], np.zeros((n, 1))], -1)
    # slope in the direction of travel (smoothed)
    e = 0.5; pos = g["p"]; sl = (TR.height(pos[:, 0] + e * g["f"][:, 0], pos[:, 1] + e * g["f"][:, 1]) - TR.height(pos[:, 0] - e * g["f"][:, 0], pos[:, 1] - e * g["f"][:, 1])) / (2 * e); th = np.arctan(smooth(sl, 0.12)) * st.get("slopefollow", 0.75)
    fs = f3 * np.cos(th)[:, None] + np.array([0, 0, 1.]) * np.sin(th)[:, None]; ns = -f3 * np.sin(th)[:, None] + np.array([0, 0, 1.]) * np.cos(th)[:, None]
    g["contact"] = {}
    for s in "RL":
        k_ = KS[s]; P = [k for k in g["plants"] if k["s"] == s]; hip = pos + ap(PR, np.broadcast_to(PV["thigh_" + s] - PV["pelvis"], (n, 3)))
        fp = np.full((n, 3), np.nan); fR = np.zeros((n, 3, 3)); toe = np.zeros(n); con = np.zeros(n, int) - 1
        al_end = {}; al_all = np.radians(np.arange(0, 84, 1.0)); lmax = LEGMAX * st.get("reach", 0.98)
        for j, k in enumerate(P):
            i = np.where((t >= k["on"]) & (t < k["off"]))[0]
            if len(i) == 0:
                k["al"] = np.radians(30); k["al0"] = 0.; continue
            u = (t[i] - k["on"]) / (k["off"] - k["on"]); qq = at(q, k["on"] if k["on"] > t[0] else t[0])
            sched = np.radians(k.get("lift", 14 + 38 * qq)) * ss((u - (0.66 - 0.16 * qq)) / (0.34 + 0.16 * qq))
            need = np.zeros(len(i))
            hw = k["p0"] + ap(k["R0"], TP[s])
            for m, ii in enumerate(i):
                pa = hw - ap(k["R0"] @ rx(-al_all), np.broadcast_to(TP[s], (len(al_all), 3))); d = np.linalg.norm(pa - hip[ii], axis=-1); ok = np.where(d <= lmax)[0]
                need[m] = al_all[ok[0]] if len(ok) else al_all[np.argmin(d)]
            soft = not k.get("first") and k.get("toeup", at(st["toeup"], k["on"])) <= 0
            need = np.where((u > 0.25) | soft, need, 0); al = np.maximum(sched, need); h_ = 0 if not soft else int((u < .5).sum()); al = np.concatenate([al[:h_], np.maximum.accumulate(al[h_:])]) if not k.get("first") else al         # after a toe-first landing the heel sinks as the body comes over it
            al = np.maximum(al, smooth(al, 0.018)); k["al"] = al[-1]; k["al0"] = al[0] if soft else 0.; k["dal"] = (al[-1] - al[-2]) * HZ if len(al) > 1 else 4.0
            tu = np.radians(0 if k.get("first") else k.get("toeup", at(st["toeup"], k["on"]))); land = min(0.055, 0.3 * (k["off"] - k["on"])); be = tu * (1 - ss((t[i] - k["on"]) / land)); al = np.where(be > 1e-4, 0, al)
            R, p = foot_pose(s, k["R0"], k["p0"], al, be); fR[i] = R; fp[i] = p; con[i] = [g["plants"].index(k)] * len(i); toe[i] = al - be * 0.2 + 0.0; k["tu"] = tu
        # swings
        for a, b in zip(P[:-1], P[1:]):
            i = np.where((t >= a["off"]) & (t < b["on"]))[0]
            if len(i) == 0: continue
            T0, T1 = a["off"], b["on"]; D = T1 - T0; mid = 0.5 * (T0 + T1); qq = at(q, min(mid, t[-1])); sw = dict(b.get("swing", {}))
            tu = np.radians(b.get("toeup", at(st["toeup"], min(T1, t[-1])))); b["tu"] = tu
            Ra, pa = foot_pose(s, a["R0"], a["p0"], np.array([a["al"]]), np.array([0.])); a0 = b["al0"]; Rb, pb = foot_pose(s, b["R0"], b["p0"], np.array([a0]), np.array([tu]))
            da = min(a.get("dal", 6.0), 14.0); _, pa2 = foot_pose(s, a["R0"], a["p0"], np.array([a["al"] + da * 0.004]), np.array([0.])); va = (pa2 - pa)[0] / 0.004
            def hipat(x):
                if x <= t[-1]: return np.array([at(hip[:, c], x) for c in range(3)])
                return hip[-1] + g["v"][-1] * (x - t[-1]) + np.array([0, 0, -0.0])
            def fr(x): return np.array([[at(v[:, c], min(x, t[-1])) for c in range(3)] for v in (fs, l3, ns)])
            r0 = fr(T0) @ (pa[0] - hipat(T0)); r1 = fr(T1) @ (pb[0] - hipat(T1)); vel = lambda x: np.array([at(g["v"][:, c], min(x, t[-1])) for c in range(3)])
            dv0 = fr(T0) @ (va - vel(T0)); nb = b["R0"][:, 2]; dv1 = fr(T1) @ (-nb * (0.25 + 1.2 * qq) - vel(T1) * (0.94 - 0.26 * qq))
            K = sw.get("keys")
            if K is None:
                w = k_ * (0.015 + 0.05 * qq) + b.get("wide", 0) * k_; up = b.get("up", 0)
                z0 = st.get("ankle0", -0.60); K = [(0.24, -0.09 - 0.32 * min(qq * 1.5, 1), w * 0.8, z0 + 0.03 + 0.155 * min(qq * 1.6, 1) + 0.5 * up), (0.50, 0.05 + 0.0 * qq, w, z0 + 0.035 + 0.19 * min(qq * 1.4, 1) + up), (0.76, 0.17 + 0.24 * qq, w * 0.6, z0 + 0.012 + 0.078 * qq + 0.6 * up)]
                if st.get("uphill"): K = [(0.24, -0.27, w * 0.8, -0.50), (0.50, 0.10, w, -0.42 + up), (0.76, 0.36, w * 0.6, -0.44 + 0.6 * up)]
            ts = np.array([0] + [c[0] for c in K] + [1.0]); vs = np.array([r0] + [np.array(c[1:]) for c in K] + [r1])
            cs = CubicSpline(ts, vs, bc_type=((1, dv0 * D), (1, dv1 * D))); u = (t[i] - T0) / D; r = cs(u)
            ln = np.linalg.norm(r, axis=1); lim = LEGMAX * 0.993; cl = ss(np.minimum(u, 1 - u) * D / .02); r = r * lerp(1., np.where(ln > lim - .02, lim - .02 + .02 * np.tanh((ln - lim + .02) / .02), ln) / ln, cl)[:, None]        # the leg never asks for more than its length
            Fi = np.stack([fs[i], l3[i], ns[i]], 1); fp[i] = hip[i] + np.einsum("nji,nj->ni", Fi, r)
            # pitch of the foot against the soil
            pk = PchipInterpolator([0, 0.22, 0.5, 0.78, 1.0], [-a["al"], -max(a["al"] + 0.15 * min(4 * qq, 1), np.radians(16 + 60 * qq)), -np.radians(9 + 37 * qq), np.radians(-3 + 13 * qq) - .5 * a0, tu - a0])(u)
            R0 = slerp(a["R0"], b["R0"], mj(u)); fR[i] = R0 @ rx(pk); toe[i] = lerp(a["al"], -0.12, ss(u / 0.35)) * (1 - ss((u - 0.75) / 0.25)) + a0 * ss((u - 0.75) / 0.25) - 0.2 * tu * ss((u - 0.75) / 0.25)
            # keep it over the soil
            sole = np.array([[0, -0.05, -0.075], [0, 0.115, -0.075], [0, 0.19, -0.070]]); w3 = fp[i][:, None] + np.einsum("nij,mj->nmi", fR[i], sole); gap = (w3[..., 2] - TR.height(w3[..., 0], w3[..., 1])).min(1)
            want = 0.022 * np.minimum(1, np.minimum(u, 1 - u) * D / 0.05); push = np.maximum(want - gap, 0); fp[i, 2] += np.minimum(smooth(push, 0.012) * 1.15, push + 0.02) if len(i) > 4 else push
        # before the first / after the last plant
        bad = np.isnan(fp[:, 0]); assert not bad.any(), (s, t[bad][:3], t[bad][-3:])
        C["foot_p_" + s] = fp; C["foot_R_" + s] = fR; C["toe_" + s] = toe; g["contact"][s] = con
        fx = smooth(nrm(fR[:, :, 0] * [1, 1, 0] + 1e-6), .03); hx = nrm(fx * 0.40 + PR[:, :, 0] * 0.75 - PR[:, :, 1] * (k_ * (0.10 + 0.16 * q))[:, None])          # wished hinge axis: sideways, turned a little so that the knees point outwards
        C["knee_" + s] = nrm(np.cross(hx, fp - hip))
    return C
