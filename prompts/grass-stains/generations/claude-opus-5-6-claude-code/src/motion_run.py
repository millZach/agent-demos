"""Grass Stains: 0 s to the trip (edge, careful, too fast) as one continuous piece. build() -> controls C (120 Hz, 0..19.2 s), gait info."""
import numpy as np
from motion_lib import *
from motion_gait import *

TRIP = T["trip"]; T1 = TRIP + 0.40
def arm_controls(C, s, cp, CR, u, w, flex):
    """u, w in the chest frame: upper arm direction and the direction the forearm bends to"""
    u = nrm(u); w = nrm(w - dot(w, u)[..., None] * u); la, lb = ARM[s]["la"], ARM[s]["lb"]; n = len(u)
    h = la * u + lb * (np.cos(flex)[:, None] * u + np.sin(flex)[:, None] * w); sh = cp + ap(CR, np.broadcast_to(PV["upperarm_" + s] - PV["chest"], (n, 3)))
    C["hand_p_" + s] = sh + ap(CR, h); C["elbow_" + s] = -ap(CR, w)

def steady_twist(u, w, sig):
    """keeps the bend direction w calm where the arm is almost straight: its turning angle about the arm is averaged, weighted with how much the arm is bent"""
    n = len(u); u = nrm(u); wt = np.linalg.norm(w, axis=1) ** 2 + 1e-3; e = np.zeros((n, 3)); e[0] = nrm(np.cross(u[0], [0, 0, 1.]) + 1e-6)
    for i in range(1, n): x = e[i - 1] - (e[i - 1] @ u[i]) * u[i]; e[i] = x / np.linalg.norm(x)
    g = np.cross(u, e); a = np.unwrap(np.arctan2(dot(w, g), dot(w, e))); a = smooth(a * wt, sig) / smooth(wt, sig); return np.cos(a)[:, None] * e + np.sin(a)[:, None] * g
# style of the captured running over time: (from, to) seconds of the cross-fades
LAYERS = [("Elated", 20, None), ("Flapping", 26, (10.6, 12.2)), ("WildArms", 24, (12.2, 12.8)), ("Elated", 47, (13.5, 14.5)), ("Flapping", 60, (14.6, 15.6)), ("WildArms", 50, (16.0, 16.7))]
_mo = {}
def capture(t, L, sd, first):
    """captured arms and trunk, step for step on our own landings"""
    import motion_mocap as MO
    n = len(t); i0 = int(np.argmin(abs(L - first))); acc = None
    for st, k0, fade in LAYERS:
        if st not in _mo: _mo[st] = MO.load(st)
        d = _mo[st]; r = max(d["runs"], key=len); k0 = k0 + (r[k0][1] != sd[i0]); m = min(len(L) - i0, len(r) - k0); src = PchipInterpolator(np.concatenate([[L[i0] - .4], L[i0:i0 + m], [L[i0 + m - 1] + .4]]), np.concatenate([[r[k0][0] / HZ - .4], [x / HZ for x, _ in r[k0:k0 + m]], [r[k0 + m - 1][0] / HZ + .4]]))(np.clip(t, L[i0] - .4, L[i0 + m - 1] + .4)) * HZ
        g = lambda a: np.stack([np.interp(src, np.arange(len(a)), a[:, c]) for c in range(a.shape[1])], -1) if a.ndim == 2 else np.interp(src, np.arange(len(a)), a)
        a, b = r[k0][0], r[k0 + m - 1][0]; o = {}
        for s in "RL": o["u_" + s], o["w_" + s], o["fl_" + s] = g(d["u_" + s]), g(d["w_" + s]), g(d["fl_" + s])
        for nm, q in (("trunk", "chest"), ("hips", "pelvis")):
            E = np.stack([np.arctan2(-d[q][:, 0, 1], d[q][:, 1, 1]), np.arcsin(np.clip(d[q][:, 2, 1], -1, 1)), np.arctan2(-d[q][:, 2, 0], d[q][:, 2, 2])], -1); E = E - smooth(E, .8); o[nm] = g(np.clip(E, -.45, .45))
        if acc is None: acc = o
        else: w = ramp(t, *fade); acc = {k: lerp(acc[k], o[k], w) for k in acc}
    return acc
def build(verbose=False):
    t = TT[TT <= T1]; n = len(t); e = lambda ks, m="p": keys(t, ks, m)
    # ---- wished speed across the ground (m/s, horizontal)
    v = e([(0, 0), (3.62, 0), (4.05, .34), (4.5, .88), (5.0, 1.0), (7.6, 1.0), (8.25, 1.02), (8.6, 1.24), (9.0, 1.95), (9.8, 3.15), (11, 4.35), (12.3, 5.2), (13.1, 5.35), (14, 5.75), (15.6, 6.5), (16.6, 6.6), (17.4, 7.05), (19, 7.55), (20, 7.7)])
    # ---- step rhythm
    stepT = lambda x: float(np.interp(x, [4, 8.1, 8.5, 9.0, 9.6, 11, 12.25, 12.3, 12.95, 13.0, 14, 16.0, 16.05, 16.35, 16.4, 16.8, 17.4, 19], [.38, .38, .40, .37, .355, .345, .345, .255, .255, .34, .345, .365, .46, .46, .31, .35, .375, .385]))
    first = 4.42; warp = 1.0
    def times(w):
        L = [first]; s = ["R"]
        while L[-1] < T1 + 0.6: x = L[-1]; k = stepT(8.9 + (x - 8.9) / w) if x > 8.9 else stepT(x); L.append(x + k * (w if x > 8.9 else 1)); s.append("L" if s[-1] == "R" else "R")
        return np.array(L), s
    best = min(((abs(np.log(w)) + 50 * min(abs(l - TRIP) for l, q in zip(*times(w)) if q == "R"), w) for w in np.linspace(0.9, 1.1, 401)))[1]; L, sd = times(best); iT = min((i for i in range(len(L)) if sd[i] == "R"), key=lambda i: abs(L[i] - TRIP)); L = L + ramp(L, 9, TRIP) * (TRIP - L[iT])
    # ---- path; the fast part is scaled so that the right foot lands in the hollow
    d_on = e([(0, .125), (8.3, .125), (9.2, .19), (12.0, .19), (12.4, .06), (13.0, .19), (15, .19), (18, .17), (19, .14)])
    y0 = 0.47; hx, hy = TR.HOLLOW[:2]; fast = ramp(t, 8.6, 10.5)
    def Yof(k): return y0 + np.cumsum(v * (1 + (k - 1) * fast)) / HZ
    lo, hi = 0.7, 1.4
    for _ in range(40):
        m = (lo + hi) / 2; yy = np.interp(TRIP, t, Yof(m)) + np.interp(TRIP, t, d_on)
        lo, hi = (m, hi) if yy < hy - 0.03 else (lo, m)
    Y = Yof(m); v = v * (1 + (m - 1) * fast)
    if verbose: print("speed scale", m, "step warp", best, "y at 9 s", np.interp(9, t, Y), "steps", len(L))
    X = e([(0, .35), (4, .35), (6, .34), (8.5, .30), (10, .22), (11.6, .10), (12.6, .16), (14.2, .40), (15.6, .30), (16.3, .12), (17.1, .42), (18.2, .56), (19, .50), (19.5, .49)]) ; X = smooth(X, 0.12)
    yaw = -np.arctan2(np.gradient(X), np.maximum(np.gradient(Y), 0.8 / HZ)) * 0.9; yaw = smooth(yaw, 0.12)
    q = e([(0, 0), (8.2, 0), (8.8, .10), (10, .48), (12, .75), (15, .92), (17, 1), (20, 1)])
    H = e([(0, .815), (3.3, .815), (4.0, .745), (4.42, .742), (8.3, .742), (9.3, .738), (12, .742), (20, .738)])
    comp = e([(0, 0), (3.9, 0), (4.7, -.045), (8.25, -.045), (8.9, .0), (10, .035), (13, .05), (19, .055), (20, .055)])
    st = dict(q=q, H=H, comp=comp, d_on=d_on, width=e([(0, .085), (8, .085), (10, .07), (13, .055), (20, .05)]), splay=np.radians(e([(0, 3), (8, 3), (11, 7), (20, 7)])), toeup=e([(0, -7), (8.3, -7), (9.0, 0), (9.8, 6), (12, 11), (20, 10)]))
    con = lambda x: float(min(1.12 * stepT(x), 1 / ((1 / 0.62) ** 3 + (np.interp(x, t, v) / 0.80) ** 3) ** (1 / 3) if x > 8.7 else 9))
    r = np.random.default_rng(5); steps = []
    for i, (l, s) in enumerate(zip(L, sd)):
        if l > T1 + 0.5: break
        fq = np.interp(l, t, q); k = dict(s=s, on=l, off=l + con(l)); m_ = ss((fq - 0.25) / 0.6)
        k["dl"] = m_ * r.normal(0, 0.030); k["df"] = m_ * r.normal(0, 0.03); k["yaw"] = m_ * r.normal(0, 0.09); k["dip"] = m_ * abs(r.normal(0, 0.022)); k["up"] = m_ * r.normal(0.0, 0.035); k["wide"] = m_ * abs(r.normal(0, 0.05))
        if i == iT: k["xy"] = (hx + 0.0, hy - 0.03); k["off"] = l + 0.40; k["yaw"] = -0.05; k["toeup"] = -22; k["df"] = 0; k["drop"] = .19
        steps.append(k)
    steps[iT - 1]["drop"] = .07; steps[iT - 1]["dip"] = .02
    near = lambda x: min(range(len(steps)), key=lambda i: abs(steps[i]["on"] - x))
    i1 = near(12.35); steps[i1]["dip"] = .07; steps[i1]["dl"] = 0.05 * KS[steps[i1]["s"]] * -1; steps[i1 + 1]["dip"] = .05; steps[i1 + 3]["dip"] = .06        # nearly lost, first time
    i2 = near(16.25); steps[i2]["dl"] = -0.12 * KS[steps[i2]["s"]]; steps[i2]["dip"] = .03; steps[i2 + 1]["dip"] = .085; steps[i2 + 1]["wide"] = .12                    # nearly lost, second time: crossed feet, big leap, heavy landing
    # ---- the edge: standing
    fx = 0.35; RF, LF = plant("R", fx + .098, 0.475, -.07), plant("L", fx - .088, 0.445, .09)
    start = dict(order=["L", "R"] if sd[0] == "R" else ["R", "L"], R=RF, L=LF, off=dict(R=3.94, L=4.50) if sd[0] == "R" else dict(L=3.94, R=4.50))
    i0 = np.searchsorted(t, 3.40)
    te = t[:i0 + 1]; gu = lambda a, b, c: bump(t, a, b, c)
    sway = noise3(t, 3, 0.23); sw2 = noise3(t, 5, 0.6)
    ex = fx + 0.006 * sway[:, 0] + 0.002 * sw2[:, 0] + e([(0, -.012), (.8, -.014), (1.9, .012), (2.6, .010), (3.2, -.018), (3.8, -.030), (5, -.03)])
    ey = 0.437 + 0.004 * sway[:, 1] + 0.002 * sw2[:, 1] + e([(0, 0), (2.15, 0), (2.42, -.018), (2.8, .022), (3.2, .020), (3.4, .026), (3.7, .055), (4, .135), (4.4, .40), (5, .9)])
    ez = TR.height(fx, 0.44) + 0.822 + 0.0015 * sway[:, 2] + 0.003 * np.sin(2 * np.pi * t / 3.4) + e([(0, 0), (2.15, 0), (2.45, -.006), (2.9, -.016), (3.2, -.012), (3.5, -.026), (4, -.075), (5, -.08)])
    epos = np.stack([ex, ey, ez], -1); epos = smooth(epos, 0.05)
    Y2 = np.where(t < 4.6, lerp(epos[:, 1], Y, ramp(t, 3.5, 4.6)), Y); X2 = np.where(t < 5.2, lerp(epos[:, 0], X, ramp(t, 3.9, 5.2)), X)
    sl = slice(i0, n); tg = t[sl]; cut = lambda d: {k: (a[sl] if isinstance(a, np.ndarray) else a) for k, a in d.items()}
    v0 = (epos[i0 + 1] - epos[i0 - 1]) * HZ / 2
    g = gait(tg, dict(x=X2[sl], y=Y2[sl], yaw=yaw[sl], p0=epos[i0], v0=v0, regz=0.02), steps, cut(st), start=start)
    # one continuous record over 0..T1
    P = np.concatenate([epos[:i0], g["p"]]); 
    for kk in ("v", "a"): g[kk] = np.concatenate([np.zeros((i0, 3)), g[kk]])
    g["phi"] = np.concatenate([np.full(i0, g["phi"][0]), g["phi"]]); g["p"] = P; g["t"] = t; g["st"] = st; g["yaw"] = yaw; g["f"] = np.stack([-np.sin(yaw), np.cos(yaw)], -1); g["lat"] = np.stack([np.cos(yaw), np.sin(yaw)], -1)
    for k in g["plants"]:
        if k.get("first"): k["on"] = -1.0
    phi = g["phi"]; go = ramp(t, 4.0, 4.7); D = np.radians
    # ---- trunk
    A = e([(0, 3), (8, 3.0), (10, 9), (13, 14), (20, 15)]) * go; cy = np.cos(phi - 0.15); half2 = np.cos(2 * phi - 1.0)
    plat = lambda a, b, c, d: ramp(t, a, b) * (1 - ramp(t, c, d)); joy = plat(13.1, 14.0, 15.75, 16.3) + plat(16.95, 17.6, 18.45, 18.9)
    lost1 = bump(t, 12.25, 12.75, 13.7); lost2 = bump(t, 16.1, 16.65, 17.6)
    pit = e([(0, 2), (2.15, 2), (2.42, -1), (2.8, 6), (3.3, 5), (3.8, 9), (4.4, 6), (5, 3), (7.8, 3), (8.25, 0), (8.75, 7), (9.6, 11), (11, 13), (12.2, 16), (12.75, 31), (13.35, 12), (13.9, 3), (14.8, 14), (16.0, 20), (16.6, 22), (17.1, 9), (17.8, 19), (18.5, 27), (19.0, 32), (19.6, 34)])
    pit = smooth(pit, 0.06); nq = q[:, None] * np.stack([noise(t, 40 + i, 0.8) for i in range(6)], -1)
    acc = smooth(g["a"], 0.012); af = dot(acc[:, :2], g["f"]); al = dot(acc[:, :2], g["lat"]); dyn = spring(np.clip(-af, -25, 25) * 0.35 + np.clip(acc[:, 2] , -10, 45) * 0.10, 3.2, 0.45) * ss((t - 4) / 3)
    side = spring(-al * 0.35, 2.4, 0.4)
    pyaw = yaw + D(A * cy * 0.9) + D(3) * nq[:, 0]; ppit = D(pit * 0.75 + 2 + dyn * 0.5 + 2.0 * nq[:, 1]); prol = D(-A * 0.38 * np.cos(phi - 0.3 * np.pi) + 1.5 * nq[:, 2] + side * 0.3 + 7 * lost2 * np.sin(6.5 * (t - 16.1)))
    cyaw = yaw - D(A * 1.05 * np.cos(phi - 0.45)) + D(5) * nq[:, 3] + D(10) * lost2 * np.sin(5 * (t - 16.2)); cpit = D(pit + 1.0 + dyn + 3.0 * nq[:, 4]); crol = D(A * 0.22 * np.cos(phi - 0.5 * np.pi) + 3.0 * nq[:, 5] + side * 0.8 + 13 * lost2 * np.sin(6.5 * (t - 16.25)) - 7 * lost1 * np.sin(6 * (t - 12.3)))
    edge = 1 - go; prol += D(1.6) * edge * noise(t, 60, .2) + D(-1.5) * bump(t, 1.2, 2.0, 3.6); cyaw += D(9) * bump(t, 1.2, 1.75, 2.6) + D(1.5) * edge * noise(t, 61, .25) + D(-7) * bump(t, 2.6, 3.1, 3.75); cpit += D(0.8) * np.sin(2 * np.pi * t / 3.4 + 1) * edge + D(3) * bump(t, 2.7, 3.1, 3.7); crol += D(1.2) * edge * noise(t, 62, .3)
    cap = capture(t, L, sd, first=8.6); cw_ = ramp(t, 8.6, 10.6); cy_, cp_, cr_ = [spring(a, 6, .8) for a in cap["trunk"].T]; py_, pp_, pr_ = [spring(a, 6, .8) for a in cap["hips"].T]
    cyaw = cyaw + cw_ * .75 * cy_; cpit = cpit - cw_ * .8 * cp_; crol = crol + cw_ * .8 * cr_; pyaw = pyaw + cw_ * .5 * py_; ppit = ppit - cw_ * .4 * pp_; prol = prol + cw_ * .5 * pr_
    cpit = cpit - D(12) * joy; ppit = ppit - D(3) * joy; cyaw = cyaw + D(7) * joy * np.sin(2 * np.pi * .75 * t + .6)
    PR = eul(pyaw, ppit, prol); lag = lambda a: spring(a, 4.5, 0.75); CR = eul(lag(cyaw), lag(cpit), lag(crol))
    C = dict(pel_p=P, pel_R=PR, chest_R=CR); cp = P + ap(PR, np.broadcast_to(PV["chest"] - PV["pelvis"], (n, 3)))
    legs(g, C, PR)
    # ---- arms: upper arm direction, bend direction, flex (chest frame)
    panic = np.clip(e([(0, 0), (8.45, 0), (9.6, .28), (11.5, .62), (12.3, .75), (12.8, 1.0), (13.6, .9), (14.6, .60), (15.9, .75), (16.6, 1.05), (17.4, .85), (18.2, .85), (19, 1.0), (20, 1.0)]), 0, 1.1); up = ramp(t, 8.45, 10.1)
    rate = {"R": e([(0, .9), (9, .95), (11, 1.25), (12.3, 1.5), (13, 1.9), (13.8, 1.3), (15, 1.3), (16.5, 1.85), (17.5, 1.4), (19, 1.6), (20, 1.6)]), "L": e([(0, .9), (9, .9), (11, 1.35), (12.3, 1.45), (13.1, 1.75), (13.9, 1.2), (15, 1.45), (16.4, 1.7), (17.4, 1.5), (19, 1.5), (20, 1.5)])}
    for s in "RL":
        k = KS[s]; nn = np.stack([noise(t, 70 + 10 * (k > 0) + i, 0.9) for i in range(4)], -1)
        th = 2 * np.pi * np.cumsum(rate[s] * ramp(t, 8.6, 10)) / HZ + (2.6 if s == "R" else -0.4)
        be = lerp(D(66) * np.minimum(panic, 1), D(52), joy) * (1 + 0.16 * nn[:, 0]); lift = D(8 + 18 * nn[:, 1])                                      # cone around the sideways axis
        axis = np.stack([k * np.cos(lift), 0.12 + 0 * t, np.sin(lift)], -1); axis = nrm(axis); fw = nrm(np.array([0, 1., 0]) - axis[:, 1:2] * axis); uu = np.cross(axis, fw) * k
        c_, s_ = np.cos(th)[:, None], np.sin(th)[:, None]; rad = c_ * uu + s_ * fw; tan = -s_ * uu + c_ * fw
        ufly = np.cos(be)[:, None] * axis + np.sin(be)[:, None] * rad; wfly = -tan * 0.8 + np.array([0, .55, .35]); ffly = D((38 + 22 * nn[:, 2] - 10 * np.minimum(panic, 1)) * (1 - .45 * joy))
        opp = -np.cos(phi - 0.2) * k * go                                                                                                          # arm swings against the leg
        ucar = np.stack([k * (0.20 + 0 * t), -0.16 + 0.10 * opp, -1 + 0 * t], -1); wcar = np.stack([-k * 0.12 + 0 * t, 1 + 0 * t, 0.12 + 0 * t], -1); fcar = D(62 + 5 * opp)
        ust = np.stack([k * 0.12 + 0.012 * nn[:, 0], -0.02 + 0.015 * nn[:, 1] + 0.05 * bump(t, 2.2, 2.5, 3.2), -1 + 0 * t], -1); wst = np.stack([-k * 0.25 + 0 * t, 1 + 0 * t, 0 * t], -1); fst = D(17 + 2.0 * nn[:, 2] + 8 * bump(t, 2.2, 2.6, 3.4))
        g1 = ramp(t, 3.55, 4.5)[:, None]; u = lerp(nrm(ust), nrm(ucar), g1[:, 0]); w = lerp(nrm(wst), nrm(wcar), g1[:, 0]); fl = lerp(fst, fcar, g1[:, 0])
        if s == "R":
            a = ramp(t, 2.62, 3.12) * (1 - ramp(t, 3.42, 4.0)); u = lerp(u, nrm(np.array([.20, .42, -.88])), a); w = lerp(w, nrm(np.array([-.42, .80, .42])), ramp(t, 2.58, 3.08) * (1 - ramp(t, 3.42, 4.0))); fl = lerp(fl, D(88), ramp(t, 2.58, 3.10) * (1 - ramp(t, 3.40, 3.95)))
        cu, cw, cf = cap["u_" + s], cap["w_" + s], cap["fl_" + s]; pz = np.maximum(np.clip((panic - .80) / .25, 0, 1) * .45, .72 * joy); cu = lerp(cu, ufly, pz); cw = lerp(cw, wfly * np.sin(ffly)[:, None], pz); cf = lerp(cf, ffly, pz)      # hands go highest when it is nearly lost
        u = lerp(u, cu, up); sm_ = np.linalg.norm(cw, axis=1, keepdims=True); cw = smooth(cw, .035) + np.array([0, .9, .5]) * np.clip(.42 - smooth(sm_, .035), .06, 1) * .55; w = lerp(nrm(w), cw, up); fl = lerp(fl, cf, up); u = spring(nrm(u), 7.0, 0.75); w = steady_twist(u, spring(w * (.15 + np.sin(np.clip(fl, .1, 2.4)))[:, None], 7.0, 0.8), .075); fl = np.clip(spring(fl, 7.0, 0.7), 0.10, 2.4)
        arm_controls(C, s, cp, CR, u, w, fl)
        hv = np.gradient(smooth(u, .02), axis=0) * HZ; flop = spring(np.clip(-dot(hv, nrm(w)), -9, 9) * 0.07, 5, .35) * up
        tw = np.zeros(n); wr = D(8 + 4 * nn[:, 3]) * 1.0 + flop
        if s == "R": tw = D(-55) * a; wr = wr - D(18) * a
        C["hand_R_" + s] = rx(np.clip(wr, -1, 1)) @ rz(k * tw * -1)
        cb = lerp(0.42 + 0.05 * nn[:, 0], 0.30 + 0.05 * nn[:, 1], g1[:, 0]); cb = lerp(cb, 0.22 + 0.13 * nn[:, 1], up)
        if s == "R": cb = lerp(cb, 0.22, a)
        C["curl_" + s] = np.clip(np.stack([cb * (0.75 + 0.12 * j) + 0.05 * noise(t, 90 + j, .8) * up for j in range(4)], -1), 0, 1.4); C["thumb_" + s] = np.stack([0.35 - 0.2 * up, 0.35 - 0.15 * up], -1); C["spread_" + s] = up * 1.0
    # ---- head: where it looks (world points), steadied against the trunk
    P_ = lambda dy, h=0.0, dx=0: np.stack([X + dx, Y + dy, TR.height(X, Y + dy) + h], -1); hp = cp + ap(CR, np.broadcast_to(PV["head"] - PV["chest"], (n, 3)))
    far = P_(26., 1.0); near_ = np.stack([X, Y + 1.9, TR.height(X, Y + 1.9)], -1); mid = np.stack([X, Y + 5.5, TR.height(X, Y + 5.5) + .3], -1); fa = C["hand_p_R"] * 0.55 + (cp + ap(CR, np.broadcast_to(PV["upperarm_R"] - PV["chest"] + np.array([0.03, .1, -.2]), (n, 3)))) * 0.45
    dn = lambda a: nrm(a - hp); d = dn(far)
    d = lerp(d, dn(P_(8.0, 0)), 0.8 * bump(t, .3, .8, 1.3)); d = lerp(d, dn(fa), ramp(t, 2.72, 3.02) * (1 - ramp(t, 3.36, 3.66))); d = lerp(d, dn(near_), ramp(t, 3.8, 4.25) * (1 - ramp(t, 8.0, 8.35))); d = lerp(d, dn(mid), ramp(t, 8.75, 9.4) * 0.85); d = lerp(d, dn(P_(14., 1.6, .4 * np.sin(2 * np.pi * .4 * t) * 4)), .9 * joy); d = lerp(d, dn(near_), 0.7 * lost1 + 0.4 * lost2 * (t > 16.5))
    hr = D(6) * joy * np.sin(2 * np.pi * .75 * t + 1.4) + D(4) * noise(t, 81, .35) * edge + D(-6) * bump(t, 1.12, 1.6, 2.35) + D(8) * bump(t, 2.7, 3.05, 3.6) + spring(crol, 3, .6) * 0.35
    d = nrm(d); hy_ = np.arctan2(-d[:, 0], d[:, 1]) + D(34) * bump(t, 1.12, 1.62, 2.42) + 0.18 * (cyaw - yaw) + D(4) * nq[:, 0]; he = np.arcsin(d[:, 2]) - 0.22 * (lag(cpit) - smooth(cpit, .35)) + D(2.5) * nq[:, 3] + D(6) * joy
    C["head_R"] = rz(spring(hy_, 4.2, .85)) @ rx(spring(he, 4.2, .8)) @ ry(spring(hr, 3.5, .8))
    return t, C, g, dict(phi=phi, panic=panic, q=q, lost1=lost1, lost2=lost2, iT=iT, v=v)

if __name__ == "__main__":
    import motion_view as V, motion_check as CK, sys, time
    t0 = time.time(); t, C, g, inf = build(True); root, L, miss = solve(C); M = fk(root, L); print("built in", round(time.time() - t0, 1), "s"); M30 = M[::SUB]
    for k, m in miss.items(): print(k, "worst miss", round(float(m.max()), 4), "at", t[m.argmax()])
    np.savez("run_tmp.npz", M=M30.astype(np.float32), ear=np.zeros((len(M30), 2, 3)))
    for a, b, c in ((3.6, 5.6, .1), (6.6, 7.5, .05)):
        for x in np.arange(a, b, c): j = int(x * HZ); p = M[j, 0, :, 3]; k = [CK.hinge(M[j:j + 1], "shin_" + s)[0][0] * -57.3 for s in "RL"]; print("t %.2f y %.2f height %.3f knees %3.0f %3.0f" % (x, p[1], p[2] - TR.height(p[0], p[1]), *k), end=" | " if int(round((x - a) / c)) % 3 < 2 else "\n")
        print()
    V.sheets(M30, None, [(range(100, 164, 2), "run_b.jpg", "side"), (range(196, 260, 2), "run_c.jpg", "side"), (range(258, 354, 3), "run_d.jpg", "side"), (range(100, 260, 5), "run_e.jpg", "qf")], 240, 260)
