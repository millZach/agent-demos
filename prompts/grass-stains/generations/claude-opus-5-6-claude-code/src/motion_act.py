"""Grass Stains: 22.6 s to the end. Lying, sitting up, the stain, scrambling up, running back up the hill. All in "sit" coordinates: r = robot's right, f = forwards (up the hill), h = above the soil."""
import numpy as np
from motion_lib import *
from motion_gait import *
from motion_run import arm_controls
from motion_hand import tips, GRIPS

SMEAR = np.array([0.006, 0.042, -0.030])          # on the knee cap of the right shin part (part-local, measured on the model): where the finger touches
D = np.radians
def blend(A, B, w):
    """two sets of controls -> one; hands are blended relative to the chest"""
    C = {}
    for k in A:
        a, b = A[k], B[k]
        if k.endswith("_R") and a.ndim == 3 or "_R_" in k: C[k] = slerp(a, b, w)
        elif k.startswith("hand_p") or k.startswith("elbow"): continue
        else: C[k] = lerp(a, b, w)
    for s in "RL":
        for k in ("hand_p_", "elbow_"):
            o = (lambda X: X["pel_p"] + ap(X["pel_R"], np.broadcast_to(PV["chest"] - PV["pelvis"], X["pel_p"].shape))) if k == "hand_p_" else (lambda X: 0)
            C[k + s] = ap(C["chest_R"], lerp(ap(tr(A["chest_R"]), A[k + s] - o(A)), ap(tr(B["chest_R"]), B[k + s] - o(B)), w)) + o(C)
    return C

class Sit:
    def __init__(s, x, y): s.x, s.y = x, y
    def p(s, r, f, h): x, y = s.x - np.asarray(r, float), s.y - np.asarray(f, float); return np.stack(np.broadcast_arrays(x, y, TR.height(x, y) + h), -1)
    def d(s, v): return np.asarray(v, float) * [-1, -1, 1]

def ground(p, h): p = np.array(p, float); p[2] = TR.height(p[0], p[1]) + h; return p
def rest_foot(s, xy, R, dz=-.003):
    """ankle position that lays the foot, turned as R, on the soil (deepest skin at dz)"""
    h = .06
    for _ in range(4):
        p = ground(xy, h); g = [((p + R @ (a + (b - a) * u)), r) for a, b, r in CAPS["foot_" + s] for u in (0, .5, 1)]; h -= min(q[2] - TR.height(q[0], q[1]) - r for q, r in g) - dz
    return ground(xy, h)
def build(lie, x, y, phone):
    """lie: controls of the last simulated pose (one row). Returns times (from T0) and controls"""
    T0 = 23.2; t = TT[TT >= T0 - 1e-6]; n = len(t); S_ = Sit(x, y); kp = lambda ks, m="m": keys(t, ks, m); rep = lambda k: np.repeat(lie[k][:1], n, 0); one = lambda v: np.broadcast_to(np.asarray(v, float), (n,) + np.shape(v)); g0 = 41.10
    cam0 = np.array([phone[0], phone[1], TR.height(phone[0], phone[1]) + phone[2]]); pp_ = phone_path(.22); cam = one(cam0) if pp_ is None else lerp(pp_[-n:], one(cam0), ramp(t, 40.4, 40.8));          # looks at the phone where it really is
    up3 = lambda h: np.stack([0 * t, 0 * t, h], -1)
    bp, bR = lie["pel_p"][0], lie["pel_R"][0]; feetw = -bR[:, 2]; left_ = -bR[:, 0]; cR = lie["chest_R"][0]; chest0 = bp + bR @ (PV["chest"] - PV["pelvis"]) + cR @ np.array([0, 0, .12])
    # ---- trunk: lying -> first push (on the elbows, half turned) -> second push -> sitting
    on_ = ramp(t, 23.2, 24.4); al = noise3(t, 11, .22) * on_[:, None]; al2 = noise3(t, 12, .5) * on_[:, None]; br = np.sin(2 * np.pi * (t - 23.2) / 3.1) * (1 + .3 * noise(t, 13, .2)) * on_
    w1 = kp([(T0, 0), (28.10, 0), (28.88, .46), (29.22, .49), (30.12, 1.05), (30.62, 1), (99, 1)]); w1p = kp([(T0, 0), (28.35, 0), (29.0, .14), (29.25, .17), (30.05, 1.02), (30.55, 1), (99, 1)])
    lean = kp([(T0, 0), (30.5, 0), (31.4, 5), (32.5, 9), (34.9, 9), (35.6, 4), (36.5, 3), (37.4, -1), (38.75, -1), (39.18, -9), (39.5, -8), (39.85, 1), (40.1, 13), (40.5, 37), (40.9, 48), (41.15, 47), (41.5, 38), (99, 36)], "p")
    twist = kp([(T0, 0), (31.2, 0), (32.4, 9), (34.8, 10), (35.6, 4), (36.8, -3), (38.6, -5), (39.2, 2), (39.7, -2), (40.3, -11), (41.0, 4), (41.4, 0), (99, 0)], "p")
    rs = ramp(t, 40.0, 41.0); PRs = eul(np.pi + D(2 + .8 * al[:, 0] - .2 * twist), D(-14 + .35 * lean * (1 - rs) + rs * (lean * .6 + 12)), D(1.0 * al[:, 1] - 2)); CRs = eul(np.pi + D(-twist + 1.2 * al[:, 2]), D(-3 + lean + 12 * rs + .8 * br + .8 * al2[:, 0]), D(1.2 * al2[:, 1] + 4 - .3 * twist))
    calm = 1 - ramp(t, 28, 29); PR = slerp(rep("pel_R"), PRs, w1p); CL = rep("chest_R") @ rx(-D(1.0 * br + 20 * ramp(t, 25.9, 27.1)) * calm) @ rz(D(1.2 * al[:, 0] + 3 * bump(t, 23.4, 23.95, 24.7)) * calm); CR = slerp(CL, CRs, w1)
    seat = S_.p(0, 0, .067); pp = lerp(one(bp), seat, w1p) + up3(.0012 * br + .012 * np.sin(np.pi * np.clip(w1p, 0, 1)))
    rise = np.stack([kp([(T0, 0), (40.1, 0), (40.45, -.02), (40.8, -.07), (41.1, -.15), (41.5, -.30), (99, -.3)], "p"), kp([(T0, 0), (39.95, 0), (40.2, -.012), (40.5, .015), (40.75, .07), (41.0, .20), (41.3, .42), (41.6, .80), (99, .8)], "p"), kp([(T0, .064), (40.1, .064), (40.4, .088), (40.65, .175), (40.9, .33), (41.1, .44), (41.45, .60), (99, .6)], "p")], -1)
    pp = np.where((t > 39.8)[:, None], S_.p(rise[:, 0], rise[:, 1], rise[:, 2]), pp); pp = np.where((t > 30.8)[:, None], smooth(pp, .03), pp)
    C = dict(pel_p=pp, pel_R=PR, chest_R=CR); cp = pp + ap(PR, np.broadcast_to(PV["chest"] - PV["pelvis"], (n, 3))); head = cp + ap(CR, np.broadcast_to(PV["head"] - PV["chest"], (n, 3)))
    # ---- feet
    Rr, pr_ = plant("R", x - .17, y - .590, np.pi - .16); R2, p2 = plant("L", x + .16, y - .30, np.pi + .10); hl = S_.p(-.125, .620, .086); Rl = eul(np.pi + .16, D(-73), 0); R2b, p2b = foot_pose("L", R2, p2, np.array([.45]), np.array([0.]))
    # the bent left leg flops down late: falls faster and faster, bounces once
    fl = np.clip((t - 23.30) / .46, 0, 1) ** 2.2 - .05 * np.sin(np.pi * np.clip((t - 23.76) / .18, 0, 1)); fl = smooth(fl, .022)
    def move(k, ks):
        P, R = rep(k[0]).copy(), rep(k[1]).copy()
        for u, Rn, pn, arc in ks: P = lerp(P, one(pn), u) + up3(arc * np.sin(np.pi * np.clip(u, 0, 1))); R = slerp(R, one(Rn), u)
        return P, R
    footlie = look(nrm(bR[:, 1] * .55 + feetw * .35 + left_ * .75)); flopf = rest_foot("L", bp + feetw * .66 + left_ * .20, footlie.reshape(3, 3)); C["foot_p_R"], C["foot_R_R"] = move(("foot_p_R", "foot_R_R"), [(ramp(t, 29.15, 29.98), Rr, pr_, .12)]); C["foot_p_L"], C["foot_R_L"] = move(("foot_p_L", "foot_R_L"), [(fl, footlie, flopf, 0.0), (ramp(t, 28.9, 29.9), Rl, hl, .05), (ramp(t, 40.02, 40.50), R2b[0], p2b[0], .10)])
    rk = nrm(S_.d([.34, .55, 1.0])); lk = nrm(S_.d([-.30, .3, 1.0])); C["knee_R"] = nrm(lerp(lie["knee_R"], one(rk), ramp(t, 28.9, 29.8))); C["knee_L"] = nrm(lerp(nrm(lerp(lie["knee_L"], one(.45 * bR[:, 1] + left_), fl)), one(lk), ramp(t, 28.8, 29.8))); C["knee_R"] = nrm(lerp(C["knee_R"], one(S_.d([.14, 1, .5])), ramp(t, 40.5, 41.05))); C["knee_L"] = nrm(lerp(C["knee_L"], one(S_.d([-.22, 1, .55])), ramp(t, 40.55, 41.05)))
    C["toe_R"] = lerp(lie["toe_R"], one(0.), ramp(t, 29.3, 30.0)) - .12 * bump(t, 37.3, 37.7, 38.6); C["toe_L"] = lerp(lerp(lie["toe_L"], one(.08), ramp(t, 29, 29.8)) + .22 * bump(t, 33.6, 34.0, 34.7) - .25 * bump(t, 37.2, 37.7, 38.4), one(.45), ramp(t, 40.1, 40.50))
    # ---- the knee with the smear
    hip = pp + ap(PR, np.broadcast_to(PV["thigh_R"] - PV["pelvis"], (n, 3))); Rt, th, _ = hinge_ik(LEG["R"], hip, C["foot_p_R"], np.cross(C["foot_p_R"] - hip, C["knee_R"])); Rs = Rt @ rx(-th); kn = hip + ap(Rt, np.broadcast_to(PV["shin_R"] - PV["thigh_R"], (n, 3))); sm = kn + ap(Rs, one(SMEAR)); smn = ap(Rs, one(nrm(np.array([.05, .96, .10]))))
    def frame3(fing, palm): z = -nrm(fing); xx = -nrm(palm - dot(palm, z)[..., None] * z); return np.stack([xx, np.cross(z, xx), z], -1)          # right hand: fingers along -z, palm towards -x
    def frame3L(fing, palm): z = -nrm(fing); xx = nrm(palm - dot(palm, z)[..., None] * z); return np.stack([xx, np.cross(z, xx), z], -1)
    rubk = np.sin(2 * np.pi * 1.55 * (t - 34.2)) * ramp(t, 34.05, 34.4) * (1 - ramp(t, 34.8, 35.05)); down = nrm(ap(Rs, one([0, .10, -1.])))
    Rtouch = frame3(nrm(S_.d(one([-.42, .62, -.62]))), nrm(-smn)); press = kp([(T0, .05), (32.15, .05), (32.6, 0), (32.9, 0), (33.3, .012), (33.7, .012), (34.0, 0), (35.0, 0), (35.3, .05), (99, .05)], "p")
    pt = sm + down * (.018 * rubk + .012 * ramp(t, 32.7, 33.1) - .02 * ramp(t, 33.3, 33.9))[:, None] + smn * press[:, None]; _ti = 0; wT = pt - ap(Rtouch, one(tips("R", "touch")["index"]))
    eye = head + ap(CR, one([0, .10, .07])); lookp = eye + .215 * nrm(cam0 - eye) + S_.d(one([.045, 0, 0])) + up3(-.022 - .075 * ramp(t, 36.35, 36.95)) + .004 * noise3(t, 31, .5); Rlook = frame3(nrm(S_.d(one([-.38, .10, .92]))), nrm(S_.d(one([-.45, -.80, .15])))); wL = lookp - ap(Rlook, one(tips("R", "rub")["index"]))
    RH = slerp(Rtouch, Rlook, ramp(t, 34.95, 35.6)); right = lerp(wT, wL, ramp(t, 34.9, 35.65)) + up3(.03 * np.sin(np.pi * ramp(t, 34.9, 35.65)))
    # ---- hands. planted hands stay where they are in the world
    onknee = kn + S_.d(one([-.085, .020, .052])); restR = onknee; armside = lambda k: ground(chest0 + bR[:, 0] * k * .285 + feetw * .13, .050); sR, sL = armside(1), armside(-1); propL = S_.p(-.255, -.085, .052); fL = S_.p(-.36, .43, .052); fR_ = S_.p(.34, .47, .052)
    def seq(k0, ks):
        P = rep(k0).copy()
        for a, b, q, arc in ks: u = ramp(t, a, b); P = lerp(P, q if np.ndim(q) == 2 else one(q), u) + up3(arc * np.sin(np.pi * u))
        return P
    wob = .006 * noise3(t, 33, .35) * (ramp(t, 23.4, 24) * (1 - ramp(t, 27, 27.5)))[:, None]
    C["hand_p_R"] = seq("hand_p_R", [(27.45, 28.15, sR, .10), (29.40, 30.22, restR, .07), (31.75, 32.35, right, .02), (37.9, 38.7, restR, .02), (40.12, 40.50, fR_, .10), (40.86, 41.24, S_.p(.13, .66, .40), 0)]) + wob; C["hand_p_L"] = seq("hand_p_L", [(27.15, 27.95, sL, .10), (28.96, 29.60, propL, .07), (39.93, 40.30, fL, .13), (40.98, 41.32, S_.p(-.32, .62, .38), 0)]) - wob; tuck_ = ramp(t, 24.0, 25.0) * (1 - ramp(t, 27.2, 27.9)); hL_ = C["hand_p_L"]; gapL = hL_[:, 2] - TR.height(hL_[:, 0], hL_[:, 1]); C["hand_p_L"] = hL_ + up3(np.maximum(.042 + .026 * ramp(t, 25.9, 26.6) - gapL, 0) * tuck_)
    out = lambda k: nrm(cR[:, 0] * k + cR[:, 2] * .35 - cR[:, 1] * .25)
    C["elbow_R"] = nrm(lerp(lerp(rep("elbow_R"), one(out(1)), ramp(t, 27.3, 28.1)), S_.d(one([.80, -.35, -.55])), ramp(t, 29.3, 30.2))); C["elbow_R"] = nrm(lerp(C["elbow_R"], S_.d(one([.45, -.25, -1.0])), ramp(t, 31.6, 32.3) * (1 - ramp(t, 37.8, 38.6)))); C["elbow_L"] = nrm(lerp(lerp(rep("elbow_L"), one(out(-1)), ramp(t, 26.95, 28.05)), S_.d(one([-.80, -.55, .05])), ramp(t, 28.9, 29.65)))
    flat = lambda s, fi: (frame3 if s == "R" else frame3L)(nrm(S_.d(one(fi))), S_.d(one([0, .42, -.9])))
    C["hand_W_L"] = slerp(slerp(flat("L", [-.35, .8, .35]), flat("L", [-1., .08, .10]), ramp(t, 28.94, 29.34)), flat("L", [-.62, -.62, -.28]), ramp(t, 29.14, 29.62)); C["hand_W_L"] = slerp(C["hand_W_L"], flat("L", [-.30, .85, .4]), ramp(t, 39.93, 40.30)); C["hand_ww_L"] = ramp(t, 27.30, 28.05) * (1 - ramp(t, 40.98, 41.30))
    onk = frame3(nrm(S_.d(one([-.62, .42, -.66]))), nrm(S_.d(one([-.35, -.55, -.75])))); C["hand_W_R"] = slerp(slerp(flat("R", [.35, .8, .35]), onk, ramp(t, 29.40, 30.15)), RH, ramp(t, 31.75, 32.3)); C["hand_W_R"] = slerp(C["hand_W_R"], onk, ramp(t, 37.9, 38.6)); C["hand_W_R"] = slerp(C["hand_W_R"], flat("R", [.30, .85, .4]), ramp(t, 40.12, 40.50)); C["hand_ww_R"] = ramp(t, 27.55, 28.3) * (1 - ramp(t, 40.86, 41.22))
    for s, a_ in (("R", 27.30), ("L", 27.02)): C["hand_R_" + s] = slerp(rep("hand_R_" + s), rx(np.full(n, .15)), ramp(t, a_, a_ + .55))                    # the wrist relaxes first, then the hand goes flat
    G_ = GRIPS; feel = lambda ph: .13 * np.sin(2 * np.pi * .7 * t + ph) * (bump(t, 24.9, 25.3, 26.2) + .5 * bump(t, 23.5, 23.8, 24.3)); gr = lambda a, nm, u: lerp(a, np.tile(G_[nm], (n, 1)), u)
    for s in "RL":
        a = np.tile(G_["relax"], (n, 1)); a[:, :4] += np.stack([feel(-j * .7 + (s == "R")) * (1 if s == "R" else .6) for j in range(4)], -1); a = gr(a, "flat", ramp(t, 27.7, 28.2))
        if s == "R":
            a = gr(a, "knee", ramp(t, 29.5, 30.2)); a = gr(a, "touch", ramp(t, 31.7, 32.2)); a = gr(a, "rub", ramp(t, 35.0, 35.5)); ro = np.sin(2 * np.pi * 1.7 * (t - 35.5)) * ramp(t, 35.5, 35.8) * (1 - ramp(t, 36.7, 37.1)); a[:, [0, 6]] += np.stack([.10 * ro, -.10 * ro], -1); a = gr(a, "knee", ramp(t, 37.8, 38.5))
        a = gr(a, "flat", ramp(t, 40.10, 40.45)) if s == "R" else a; a = gr(a, "run", ramp(t, 41.0, 41.4)); C["grip_" + s] = a
    C["rub_R"] = np.stack([ramp(t, 35.0, 35.55) * (1 - ramp(t, 37.6, 38.2)), 2 * np.pi * 1.45 * np.clip(smooth(np.clip(t - 35.6, 0, 1.45), .10), 0, None)], -1)
    # ---- head: lying, it comes up out of the grass with the ears; then it looks where the story needs it
    dn = lambda a: nrm(a - head); d = lerp(dn(cam), dn(sm + S_.d([0, .0, .02])), ramp(t, 31.15, 31.65)); d = lerp(d, dn(lookp), ramp(t, 35.0, 35.45)); d = lerp(d, dn(cam), ramp(t, 36.45, 36.95)); dc = dn(cam); ec = np.arcsin(dc[:, 2]) + D(16); hill = S_.d(np.stack([-np.sin(D(23)) * np.cos(ec), np.cos(D(23)) * np.cos(ec), np.sin(ec)], -1))          # past the phone, up to the top of the hill
    d = lerp(d, hill, ramp(t, 38.68, 39.06)); d = lerp(d, dn(cam), ramp(t, 39.40, 39.60)); d = lerp(d, nrm(lerp(hill, dn(S_.p(-.35, 1.5, .1)), .45)), ramp(t, 39.80, 40.10))
    roll = D(kp([(T0, 0), (30.2, 0), (30.7, -8), (31.4, 4), (32.8, 9), (34.2, 3), (35.6, -10), (36.6, -6), (37.3, 13), (38.5, 12), (38.98, 0), (39.38, 0), (39.62, -11), (39.78, -11), (40.15, 0), (99, 0)])); hs = look(nrm(d), roll + D(1.0) * al2[:, 2])
    nod = D(kp([(T0, 0), (25.9, 0), (26.5, 22), (27.15, 25), (27.75, 41), (28.2, 42), (99, 42)])); hl_ = CL @ (cR.T @ lie["head_R"][0]) @ rx(-nod + D(2.0) * al2[:, 0]) @ rz(D(3) * al[:, 1] + D(27) * ramp(t, 23.35, 24.15) * (1 - ramp(t, 27.30, 27.85))); C["head_R"] = slerp(hl_, hs, ramp(t, 28.2, 29.3))
    clear_elbows(C, (t > T0) & (t < 41.0)); clear_knees(C, (t > T0) & (t < 41.05)); return t, C, dict(cam=cam0, smear=sm, sit=S_, plants=dict(R=(Rr, pr_), L=(R2, p2)), g0=g0)

def climb(t, C, inf, x, y):
    """from the scramble into the run up the hill; same controls from g0 to the end"""
    g0 = inf["g0"]; i0 = np.searchsorted(t, g0); tg = np.concatenate([t[i0:], t[-1] + np.arange(1, 25) / HZ]); n = len(tg); e = lambda ks, m="p": keys(tg, ks, m); p = C["pel_p"]
    v = e([(41.1, .78), (41.35, 1.05), (41.6, 1.45), (42.0, 1.92), (42.6, 2.1), (43.2, 1.94), (44.5, 1.74), (46.5, 1.62), (49, 1.62)]); xs, ys = p[i0, 0], p[i0, 1]
    Y = ys - np.concatenate([[0], np.cumsum(v)[:-1]]) / HZ; y_cam = inf["cam"][1]; X = np.interp(-Y, -np.array([ys, ys - .35, y_cam, y_cam - .8, y_cam - 2.0, y_cam - 4.0, y_cam - 7, y_cam - 10, y_cam - 20]), [xs, xs + .22, inf["cam"][0] + .405, inf["cam"][0] + .48, .75, 1.30, 1.42, 1.34, 1.38]); X = smooth(X, .16)
    X = X + (xs - X[0]) * np.exp(-(tg - tg[0]) / .15)
    yaw = np.pi + np.arctan2(np.gradient(X), -np.gradient(Y)) * .9; yaw = smooth(yaw, .1)
    L, sd = [41.46], ["L"]
    while L[-1] < tg[-1] + .5: L.append(L[-1] + float(np.interp(L[-1], [41, 42, 43, 48], [.36, .38, .40, .425]))); sd.append("R" if sd[-1] == "L" else "L")
    con = lambda q: float(np.interp(q, [41, 42, 43, 48], [.38, .325, .315, .34])); r = np.random.default_rng(9)
    steps = [dict(s=s, on=l, off=l + con(l), dl=r.normal(0, .02), df=r.normal(0, .03), yaw=r.normal(0, .06), up=r.normal(0, .02), dip=abs(r.normal(0, .012))) for l, s in zip(L, sd)]
    st = dict(q=e([(40.6, .25), (42, .45), (43, .6), (49, .65)]), H=e([(41.1, .445), (41.3, .535), (41.55, .655), (41.8, .705), (42.0, .71), (42.5, .697), (49, .69)]), comp=e([(41.1, 0), (41.6, .02), (42.5, .03), (49, .03)]), d_on=e([(40.6, .36), (42, .45), (49, .46)]), width=e([(40.6, .085), (42, .065), (49, .06)]), splay=np.radians(e([(40.6, 5), (49, 5)])), toeup=e([(40.6, -4), (49, -6)]) * 0, uphill=True, slopefollow=.35, reach=.972)
    start = dict(order=["R", "L"], off=dict(L=41.13, R=41.43), **inf["plants"]); v0 = (p[i0 + 1] - p[i0 - 1]) * HZ / 2
    g = gait(tg, dict(x=X, y=Y, yaw=yaw, p0=p[i0], v0=v0, w0=200., regz=.10), steps, st, start=start); print("climb start speed", np.round(v0, 2), "->", np.round(g["v"][:20:4], 2).tolist()); phi = g["phi"]; q = st["q"]; nq = np.stack([noise(tg, 140 + i, .8) for i in range(6)], -1); go = ramp(tg, 41.1, 41.85)
    acc = smooth(g["a"], .012); af = dot(acc[:, :2], g["f"]); dyn = spring(np.clip(-af, -20, 20) * .3 + np.clip(acc[:, 2], -10, 40) * .08, 3.2, .45); A = 11 * go
    pit = e([(41.1, 47), (41.4, 39), (41.8, 24.5), (42.0, 24.5), (42.7, 27), (44, 25), (49, 28)]); PR = eul(yaw + D(A * np.cos(phi - .15)), D(pit * .72 + dyn * .5 + 2 * nq[:, 1]), D(-A * .4 * np.cos(phi - .3 * np.pi) + nq[:, 2]))
    CR = eul(yaw - D(A * 1.2 * np.cos(phi - .45)) + D(3) * nq[:, 3], D(pit + dyn + 2 * nq[:, 4]), D(A * .25 * np.cos(phi - .5 * np.pi) + 2 * nq[:, 5]) - D(17) * bump(tg, 41.18, 41.74, 42.35)); K = dict(pel_p=g["p"], pel_R=PR, chest_R=CR); cp = g["p"] + ap(PR, np.broadcast_to(PV["chest"] - PV["pelvis"], (n, 3))); legs(g, K, PR)
    for s in "RL":
        k = KS[s]; sw = -np.cos(phi - .2) * k; nn = np.stack([noise(tg, 170 + 10 * (k > 0) + i, .9) for i in range(4)], -1)
        near_ = bump(tg, 41.0, 41.45, 42.0) * (s == "R"); u = np.stack([k * (.24 + .05 * nn[:, 0] - .20 * near_), -.18 + .80 * sw, -.95 + .10 * sw], -1); w = np.stack([-k * .25 + 0 * tg, .75 + 0 * tg, .55 + .3 * sw], -1); fl = D(82 + 20 * sw + 5 * nn[:, 1]); arm_controls(K, s, cp, CR, spring(nrm(u), 5, .8), spring(nrm(w), 5, .8), spring(fl, 5, .7))
        K["hand_R_" + s] = rx(D(6 + 6 * nn[:, 2])) @ rz(-k * D(12) * np.ones(n)); K["hand_W_" + s] = np.broadcast_to(np.eye(3), (n, 3, 3)).copy(); K["hand_ww_" + s] = np.zeros(n); K["grip_" + s] = np.tile(GRIPS["run"], (n, 1)) + .05 * noise(tg, 190 + (k > 0), .7)[:, None]
    hp = cp + ap(CR, np.broadcast_to(PV["head"] - PV["chest"], (n, 3))); tgt = np.stack([X, Y - 7, TR.height(X, Y - 7) + .9], -1); d = nrm(tgt - hp); K["head_R"] = look(d, D(2) * nq[:, 0]) @ rx(-.2 * (D(dyn))) ; K["head_R"] = rz(D(3) * nq[:, 3]) @ K["head_R"]
    print("climb: heel lift at lift-off (deg)", [round(float(np.degrees(k["al"]))) for k in g["plants"]][:14], "heights over soil", [round(float(np.interp(k["on"] + .15, tg, g["p"][:, 2]) - TR.height(np.interp(k["on"] + .15, tg, g["p"][:, 0]), np.interp(k["on"] + .15, tg, g["p"][:, 1]))), 2) for k in g["plants"][2:14]])
    m = len(t) - i0; cutK = {k: v_[:m] for k, v_ in K.items()}; w = ramp(t[i0:], g0, g0 + .45); A_ = {k: C[k][i0:].copy() for k in K}
    for k in ("foot_p_", "foot_R_", "toe_", "knee_"):
        for s in "RL": A_[k + s] = np.where(True, cutK[k + s], 0) if not k == "knee_" else A_[k + s]
    A_["pel_p"] = cutK["pel_p"].copy(); A_["hand_W_R"], A_["hand_W_L"] = C["hand_W_R"][i0:], C["hand_W_L"][i0:]
    for s in "RL": cutK["hand_W_" + s] = A_["hand_W_" + s]
    cutK["rub_R"] = np.zeros((m, 2)); A_["rub_R"] = C["rub_R"][i0:]; B = blend(A_, cutK, w)
    u = ramp(t[:i0], g0 - .32, g0)                                                     # the feet arrive exactly in the pose the first step starts from
    for q in "RL": C["foot_p_" + q][:i0] = lerp(C["foot_p_" + q][:i0], np.broadcast_to(B["foot_p_" + q][0], (i0, 3)), u); C["foot_R_" + q][:i0] = slerp(C["foot_R_" + q][:i0], B["foot_R_" + q][0], u); C["toe_" + q][:i0] = lerp(C["toe_" + q][:i0], np.full(i0, B["toe_" + q][0]), u)
    for k in B: C[k] = np.concatenate([C[k][:i0], B[k]])
    g["i0"] = i0; return C, g
