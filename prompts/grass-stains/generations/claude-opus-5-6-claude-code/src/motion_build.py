"""Grass Stains: puts the whole movement together, checks it and writes the cache files.
python motion_build.py [version]   (version given: also publishes to /work/grass/cache)"""
import numpy as np, sys, json, os, time
from motion_lib import *
import motion_run as RU, motion_act as AC, motion_hand as HA, motion_fall as FA, motion_ears as EA, motion_check as CK, motion_marks as MK
SEED = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_pick.json")))
def grips(C):
    for s in "RL":
        if "curl_" + s in C: C["grip_" + s] = np.concatenate([C.pop("curl_" + s), C.pop("spread_" + s)[:, None], C.pop("thumb_" + s), np.zeros((len(C["pel_p"]), 1))], 1)
    return C
def locals_of(M):
    L = {}
    for p in BIG: R = M[:, S.INDEX[p], :, :3]; q = S.PARENT[p]; L[p] = R.copy() if q is None else tr(M[:, S.INDEX[q], :, :3]) @ R
    return L
def assemble(verbose=True):
    t, C, g, inf = RU.build(verbose); grips(C); root1, L1, miss1 = solve(C)
    # the last 0.6 s of the run ends exactly in the kept pose from which the tumble was chosen
    i = int(round(FA.START * HZ)); fz = FA.frozen(); j = int(fz["i0"]); sl = slice(j, j + len(fz["root"])); w = mj(np.arange(len(fz["root"])) / 54.); off = float(np.abs(root1[sl][-8:] - fz["root"][-8:]).max()); root1[sl] = lerp(root1[sl], fz["root"], w)
    for p in L1:
        if "L_" + p in fz: L1[p] = np.array(L1[p]); L1[p][sl] = slerp(L1[p][sl], fz["L_" + p], w)
    m = FA.model(); d = FA.mjc.MjData(m); print("run end differs from the kept fall start by", round(off, 4), "m")
    FA.BASE = SEED.get("base"); FA.BALL = bool(SEED.get("ball", 0)); FA.AMP = SEED.get("amp", .05); FA.LOOSE = bool(SEED.get("loose", 0)); FA.CHAIN = [tuple(c) for c in SEED.get("chain", [])]; pr = FA.pick(SEED["seed"]); sim = FA.simulate(m, d, fz["q0"], fz["v0"], pr, FA.START, FA.DUR); FM = FA.world(m, d, sim["q"]); i1 = i + len(FM)
    if verbose: print("fall", FA.score(m, sim))
    # hands and feet that dig more than 1.2 cm into the soil are lifted out by bending the arm or leg
    CF = extract(FM); ft = np.arange(len(FM)) / HZ
    for s in "RL":
        for k, ps in (("foot_p_", ("foot_", "toes_")), ("hand_p_", ("hand_",))):
            dp = np.max([-soil_gap(FM, p + s, 5).min(1) for p in ps], 0); nd = np.clip(dp - .011, 0, .08); nd = np.maximum(nd, smooth(nd, .012)); nd = np.maximum(nd, smooth(nd, .02)) * ramp(ft, .05, .11); CF[k + s] = CF[k + s] + nd[:, None] * TR.normal(CF[k + s][:, 0], CF[k + s][:, 1])
    L0 = locals_of(FM); no = {**{"curl_" + s: np.zeros((len(FM), 4)) for s in "RL"}, **{"thumb_" + s: np.zeros((len(FM), 2)) for s in "RL"}}
    for q in range(3):
        rt, L2, mf = solve({**CF, **no}); L2 = {p: L2[p] for p in BIG}
        for s in "RL": L2["hand_" + s] = L0["hand_" + s]
        FM2 = fk(rt, L2)
        if q < 2: nd = np.clip(np.max([-soil_gap(FM2, p, 5).min(1) for p in BIG], 0) - .012, 0, .08); nd = np.maximum(nd, smooth(nd, .02)); nd = np.maximum(nd, smooth(nd, .03)) * ramp(ft, .03, .07); CF["pel_p"] = CF["pel_p"] + nd[:, None] * [0, 0, 1.]
    print("fall clean-up moves a part at most", round(float(np.abs(FM2[:, [S.INDEX[p] for p in BIG], :, 3] - FM[:, [S.INDEX[p] for p in BIG], :, 3]).max()), 3), "m, at", round(FA.START + float(np.abs(FM2[:, [S.INDEX[p] for p in BIG], :, 3] - FM[:, [S.INDEX[p] for p in BIG], :, 3]).max((1, 2)).argmax()) / HZ, 2), "; at the start", round(float(np.abs(FM2[0][[S.INDEX[p] for p in BIG]] - FM[0][[S.INDEX[p] for p in BIG]]).max()), 4)); FM = FM2
    for p, lo_, hi_ in (("shin_R", -2.7, -.02), ("shin_L", -2.7, -.02), ("forearm_R", .02, 2.6), ("forearm_L", .02, 2.6)): a = np.arctan2(L2[p][:, 2, 1], L2[p][:, 1, 1]); L2[p] = rx(np.clip(a, lo_, hi_))          # knees and elbows never past straight
    g0 = C["grip_R"][i]; tt = np.arange(len(FM)) / HZ
    for s in "RL":
        go = np.tile(C["grip_" + s][i], (len(FM), 1)); go = lerp(go, np.tile(HA.GRIPS["flat"], (len(FM), 1)), ramp(tt, .05, .3)); go = lerp(go, np.tile(HA.GRIPS["relax"], (len(FM), 1)), ramp(tt, .5, 1.2)); go[:, :4] += (.12 * np.stack([noise(tt, 300 + j + 7 * (s == "R"), 1.6) for j in range(4)], -1)) * (1 - ramp(tt, 2.6, 3.4))[:, None]; HA.apply(L2, s, go)
    ia = np.searchsorted(TT, 23.2 - 1e-6); row = FM[ia - i:ia - i + 1]; lie = extract(row); sx, sy = SEED["sit"]
    t3, C3, inf3 = AC.build(lie, sx, sy, SEED["phone"]); C3, g3 = AC.climb(t3, C3, inf3, sx, sy); root3, L3, miss3 = solve(C3)
    # joins
    n = NT; root = np.zeros((n, 3)); L = {p: np.broadcast_to(np.eye(3), (n, 3, 3)).copy() for p in S.PARTS}
    root[:i] = root1[:i]; root[i:min(i1, n)] = FM[:, 0, :, 3]
    for p in S.PARTS: L[p][:i] = L1[p][:i] if p in L1 else np.eye(3); L[p][i:i1] = L2[p] if p in L2 else np.eye(3)
    w = ramp(TT[ia:], 23.2, 23.2 + .22); k = i1 - ia; m2 = np.arange(len(w)) < k; rf = np.concatenate([root[ia:i1], np.repeat(root[i1 - 1:i1], len(w) - k, 0)]); root[ia:] = lerp(rf, root3, w)
    for p in S.PARTS: a = L3.get(p); a = np.broadcast_to(np.eye(3), (len(w), 3, 3)) if a is None else a; b = np.concatenate([L[p][ia:i1], np.repeat(L[p][i1 - 1:i1], len(w) - k, 0)]); L[p][ia:] = slerp(b, a, w)
    if verbose:
        for nm, ms, tt_ in (("run", miss1, t), ("act", miss3, t3)):
            for kk, x in ms.items():
                lim = (tt_ < FA.START) if nm == "run" else (tt_ > 0); print(nm, kk, "reach miss max", round(float(x[lim].max()), 3), "at", round(float(tt_[lim][x[lim].argmax()]), 2))
    # last clean-up: nothing big deeper than 1 cm in the soil while lying or sitting (lift the whole body a little)
    M = fk(root, L); a, b = int(19.6 * HZ), int(40.7 * HZ); gap = np.min([soil_gap(M[a:b], p, 4).min(1) for p in ("pelvis", "chest", "head")], 0); need = np.clip(-.008 - gap, 0, .2); need = np.maximum(need, smooth(need, .06)); M[a:b, :, 2, 3] += need[:, None]
    if verbose: print("lifted at most", round(float(need.max()), 3), "at", round(a / HZ + need.argmax() / HZ, 2))
    plants = [dict(s=k["s"], on=k["on"], off=min(k["off"], FA.START + pr["pin"]) , R0=k["R0"], p0=k["p0"]) for k in g["plants"] if k["on"] < FA.START] + [dict(s=k["s"], on=k["on"], off=k["off"], R0=k["R0"], p0=k["p0"]) for k in g3["plants"] if k["on"] < 48.2]
    for k in plants:
        if k["on"] > 30 and k["on"] < 41.3: k["on"] = 29.98 if k["s"] == "R" else 40.50
        if k["on"] < 0: k["on"] = 0.0
    return M, dict(plants=plants, sim=sim, simM=FM, simstart=i, model=m, act=inf3, cam=inf3["cam"], g1=g, g3=g3)
if __name__ == "__main__":
    t0 = time.time(); M, inf = assemble(); ear, iris, gaze = EA.build(M, inf); print("assembled", round(time.time() - t0, 1), "s")
    M30 = M[::SUB].astype(np.float32); np.savez_compressed("motion_new.npz", M=M30, ear=ear[::SUB].astype(np.float32), iris=iris[::SUB].astype(np.float32), gaze=gaze[::SUB].astype(np.float32)); np.save("M120.npy", M.astype(np.float32))
    CK.report(M, inf); MK.build(M, inf, "."); print("total", round(time.time() - t0, 1), "s")
    if os.environ.get("NOPIC"): sys.exit()
    import motion_view as V
    mm = M30.astype(float); V.sheets(mm, ear[::SUB], [(range(570, 690, 4), "s1.jpg", "uq"), (range(690, 850, 8), "s2.jpg", "uq"), (range(845, 925, 4), "s3.jpg", "uq"), (range(1240, 1440, 10), "s6.jpg", "q")], 170, 150, 10)
    if len(sys.argv) > 1:
        c = "/work/grass/cache"; v = sys.argv[1]
        for f, o in (("motion_new.npz", "motion.npz"), ("stamps_robot.npy",) * 2, ("events.json",) * 2, ("contacts.npz",) * 2): os.system(f"cp {f} {c}/.tmp_{o} && mv {c}/.tmp_{o} {c}/{o}")
        os.system(f"cp motion_new.npz {c}/motion_v{v}.npz; ls -la {c}")
