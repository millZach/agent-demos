"""Number checks on the finished movement (120 Hz matrices)."""
import numpy as np
from motion_lib import *
FA_START = 19.0 + 3 / 120
SECT = [("edge", 0, 3.9), ("careful", 3.9, 8.6), ("too fast", 8.6, 19.0), ("fall", 19.0, 22.6), ("lying", 22.6, 28.2), ("sit up", 28.2, 30.6), ("stain", 30.6, 39.5), ("scramble", 39.5, 41.2), ("climb", 41.2, 48)]
LIM = dict(shin=(-2.70, .02), forearm=(-.02, 2.60))
def hinge(M, p): R = tr(M[:, S.INDEX[S.PARENT[p]], :, :3]) @ M[:, S.INDEX[p], :, :3]; off = np.linalg.norm(R[:, :, 0] - [1, 0, 0], axis=1); return np.arctan2(R[:, 2, 1], R[:, 1, 1]), off
def slide(M, plants):
    out = []
    for k in plants:
        s = k["s"]; a, b = int(np.ceil(max(k["on"], 0) * HZ)), int(min(k["off"], 48) * HZ) - 1; a = a + 1
        if b - a < 3: continue
        # the point that carries the foot: ball of the toes while the heel lifts, heel while the toes are up
        A = M[a:b, S.INDEX["toes_" + s]]; w = A[:, :, 3]; h = M[a:b, S.INDEX["foot_" + s]]; hh = ap(h[:, :, :3], np.broadcast_to(HP, (len(h), 3))) + h[:, :, 3]; e = min(np.linalg.norm(w - np.median(w, 0), axis=1).max(), 9); u = int(min(.06 * HZ, len(w) // 3)); e2 = np.linalg.norm(w[u:] - np.median(w[u:], 0), axis=1).max(); out.append((e2, k["on"], s))
    return out
def report(M, inf):
    print("--- checks"); sl = sorted(slide(M, inf["plants"]), reverse=True); print("feet: worst slide mm", [(round(1000 * a, 1), round(b, 2), c) for a, b, c in sl[:5]], "of", len(sl), "plants")
    deep = {p: soil_gap(M[::2], p, 4) for p in BIG}; tt = TT[::2]
    I = S.INDEX; hd = {p: hinge(M, p) for p in ("shin_R", "shin_L", "forearm_R", "forearm_L")}
    c = com(M); v = np.gradient(smooth(c, .008), axis=0) * HZ; a = np.gradient(v, axis=0) * HZ; f = v[:, None]
    for nm, a0, b0 in SECT:
        i = (TT >= a0) & (TT < b0); j = (tt >= a0) & (tt < b0); g = {p: float(-x[j].min()) for p, x in deep.items()}; w = max(g, key=g.get)
        ang = {p: (round(float(np.degrees(x[i].min()))), round(float(np.degrees(x[i].max())))) for p, (x, o) in hd.items()}; an = np.linalg.norm(a[i], axis=1)
        jerk = max((float(np.linalg.norm(np.diff(M[i][:, I[p], :, 3], 3, axis=0), axis=1).max() * HZ ** 3 / 1e3), p) for p in ("head", "hand_R", "hand_L", "chest"))
        w1 = max((float(np.degrees(np.linalg.norm(rotvec(tr(M[i][:-1, I[p], :, :3]) @ M[i][1:, I[p], :, :3]), axis=1).max()) * HZ), p) for p in BIG)
        print(f"{nm:9s} soil depth max {100*g[w]:.1f} cm ({w}); body acc max {an.max()/G:.1f} g; speed {np.linalg.norm(v[i],axis=1).max():.2f} m/s; fastest turn {w1[0]:.0f} deg/s {w1[1]}; jerk {jerk[0]:.0f} {jerk[1]}; hinges {ang}")
    w = np.stack([np.degrees(np.linalg.norm(rotvec(tr(M[:-1, I[p], :, :3]) @ M[1:, I[p], :, :3]), axis=1)) * HZ for p in BIG], 1); w[int(19.0 * HZ):int(22.6 * HZ)] = 0; o = np.argsort(-w.max(1)); seen = []
    for k in o[:3000]:
        if all(abs(k - s) > 15 for s in seen): seen.append(k)
        if len(seen) >= 9: break
    print("fastest turns outside the fall (deg/s):", [(round(float(TT[k]), 2), int(w[k].max()), BIG[int(w[k].argmax())]) for k in seen])
    k = int(FA_START * HZ); print("gap under the right foot at the trip, cm:", round(100 * float(soil_gap(M[k:k + 1], "toes_R")[0].min()), 1), round(100 * float(soil_gap(M[k:k + 1], "foot_R")[0].min()), 1))
    t1, t2 = int(33.1 * HZ), int(36.2 * HZ); ix = M[:, I["index3_R"]]; tip = ap(ix[:, :, :3], np.broadcast_to([-.0066, 0, -.014], (len(M), 3))) + ix[:, :, 3]; sh = M[:, I["shin_R"]]; sm = ap(sh[:, :, :3], np.broadcast_to([.006, .042, -.030], (len(M), 3))) + sh[:, :, 3]; lo = ap(tr(sh[:, :, :3]), tip - sh[:, :, 3])
    print("finger pad to smear point mm at 32.8, 33.2, 34.4, 34.7 s:", [round(1000 * float(np.linalg.norm(tip[int(x * HZ)] - sm[int(x * HZ)])), 1) for x in (32.8, 33.2, 34.4, 34.7)], "height over the knee cap front (y local - 0.042) mm:", [round(1000 * float(lo[int(x * HZ), 1] - .042), 1) for x in (32.8, 33.2, 34.4, 34.7)])
    for p in BIG:
        q = -deep[p].min(1); m = (tt > 19.05) & (tt < 41.4) & (q > .015)
        if m.any(): b = np.where(np.diff(np.concatenate([[0], m.astype(int), [0]])))[0].reshape(-1, 2); print("  deeper than 1.5 cm:", p, [(round(float(tt[a]), 2), round(float(tt[c - 1]), 2), round(100 * float(q[a:c].max()), 1)) for a, c in b][:6])
    pp = phone_path(.02)
    if pp is not None:
        k = (TT > 41.0) & (TT < 42.2); J = {p: np.linalg.norm(M[k, I[p], :, 3] - pp[k], axis=1) for p in BIG}; p = min(J, key=lambda p: J[p].min()); q = np.concatenate([np.linalg.norm(cap_points(M[k], p)[0] - pp[k][:, None], axis=2) - cap_points(M[:1], p)[1] for p in BIG], 1); print("pass, real phone path: nearest joint", p, round(float(J[p].min()), 3), "m at", round(float(TT[k][J[p].argmin()]), 2), "; nearest skin", round(float(q.min()), 3), "at", round(float(TT[k][q.min(1).argmin()]), 2), "; shoulder R", round(float(J["upperarm_R"].min()), 3), "elbow R", round(float(J["forearm_R"].min()), 3))
    print("hinge axis error max", {p: round(float(o.max()), 4) for p, (x, o) in hd.items()})
    d = np.abs(np.diff(M[:, :, :, 3], 2, axis=0)).max((1, 2)) * HZ ** 2; o = np.argsort(-d)[:400]; seen = []
    for k in o:
        if all(abs(k - s) > 20 for s in seen): seen.append(k)
        if len(seen) >= 8: break
    print("largest single-sample jumps (m/s2):", [(round(TT[k + 1], 2), int(d[k]), S.PARTS[int(np.abs(np.diff(M[k:k + 3, :, :, 3], 2, axis=0)).max((0, 2)).argmax())]) for k in seen])
    cam = inf["cam"]; k = int(41.6 * HZ); q = np.concatenate([cap_points(M[k - 60:k + 60:4], p)[0] - np.zeros(3) for p in BIG], 1); r = np.concatenate([cap_points(M[:1], p)[1] for p in BIG]); dd = np.linalg.norm(q - cam, axis=2) - r; i, jx = np.unravel_index(dd.argmin(), dd.shape); nm_ = np.concatenate([[p] * len(cap_points(M[:1], p)[1]) for p in BIG]); print("closest to the phone point", np.round(cam, 2), "=", round(float(dd.min()), 3), "m at", round((k - 60 + 4 * i) / HZ, 2), nm_[jx]); a_ = M[int(43 * HZ), 0, :, 3] - cam; b_ = M[-1, 0, :, 3] - cam; print("distance from the phone point at 43 s", round(float(np.linalg.norm(a_)), 1), "at 48 s", round(float(np.linalg.norm(b_)), 1))
