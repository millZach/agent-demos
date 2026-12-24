"""Her hands. The left one holds the twisted handle between thumb, forefinger and middle finger; the right one floats, half open.
Solved with our own hand skeleton (handkit/skel.py) for a right hand in a mirrored world, then mirrored back. -> out/girl/hand.npz (points in world metres) and out/girl/arms.npz (wrist, elbow, shoulder for the sleeves)
  bash girl/py.sh girl/grip.py"""
import os, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + "/handkit"]
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
import skel, wire, dims
skel.UPPER, skel.FORE = dims.UPPER, dims.FORE
ROOT = os.environ.get("PLANCK", "."); SIZE = (.785, 1.10); MX = np.array([-1., 1, 1]); unit = skel.unit
J = [("pp2", 0), ("pp2", 1), ("mp2", 0), ("dp2", 0), ("pp3", 0), ("pp3", 1), ("mp3", 0), ("dp3", 0), ("mc1", 0), ("mc1", 1), ("mc1", 2), ("pp1", 0), ("dp1", 0)]
LO = np.array([0, -8, 5, 0, 0, -8, 5, 0, -25, -30, -45, -5, -10.]); HI = np.array([85, 14, 95, 45, 90, 8, 100, 50, 30, 35, 45, 50, 55.])
SHOULDER = {k: np.array(q) for k, q in dims.SHOULDER.items()}; POLE = dict(L=(.55, .30, -.78), R=(-.62, .42, -.60))


TURN = -50.                                                                                    # the accepted hand of real_3 and real_4. Another angle turns her whole hand round the wire


def solve(turn=TURN, show=True):
    H = skel.Hand(*SIZE); g = SIZE[0] * SIZE[1]; W = wire.GRIP * MX; ax = wire.DOWN * MX; r = .0021                                                      # the twisted handle is about 3.4 mm thick
    b_ = np.radians(turn); n = unit(np.array([-np.sin(b_), -np.cos(b_), .05])); n = unit(n - ax * (n @ ax))                                       # from the wire to the forefinger: away from her, a little outwards
    depth = dict(dp1=10.4 * g * 1e-3, dp2=8.1 * .965 * g * 1e-3, dp3=8.1 * .98 * g * 1e-3); squash = .0012; along = {"dp1": .50, "dp2": .50, "dp3": .55}
    base = {k: list(v) for k, v in skel.REST.items()}; base.update(pp2=[48, 2, 0], mp2=[42, 0, 0], dp2=[14, 0, 0], pp3=[52, 0, 0], mp3=[46, 0, 0], dp3=[16, 0, 0], pp4=[60, -2, 0], mp4=[62, 0, 0], dp4=[28, 0, 0], pp5=[62, -8, 0], mp5=[60, 0, 0], dp5=[26, 0, 0], mc1=[4, 0, 10], pp1=[16, 0, 0], dp1=[22, 0, 0], mc4=[3, 0, 0], mc5=[7, 0, 0])
    y0 = unit(np.array([.42, -.30, .86])); h0 = skel.mat(skel.frame(y0, (-.72, -.66, .10)), W - y0 * .088 + np.array([-.012, .012, 0])); x0 = np.zeros(6 + len(J)); mid = np.array([base[j][a] for j, a in J])

    def unpack(x):
        hand = skel.mat(h0[:3, :3] @ Ro.from_rotvec(x[3:6]).as_matrix(), h0[:3, 3] + x[:3] * .01); p = {k: list(v) for k, v in base.items()}
        for (j, a), v in zip(J, x[6:]): p[j][a] += v * 10
        for a, b in (("pp4", "pp3"), ("mp4", "mp3")): p[a][0] = max(p[a][0], p[b][0] + 6)
        return hand, p

    def res(x):
        hand, p = unpack(x); B = H.fingers(p, hand); o = []
        for b, side, drop in (("dp1", -1, .004), ("dp2", 1, -.001), ("dp3", 1, .0125)):
            m = B[b]; pad = (m @ [0, along[b] * H.length[b], -(depth[b] - squash), 1])[:3]; o += list((pad - (W + ax * drop + n * side * r)) * 1e3 * (1. if b != "dp3" else .8)); o += list((-m[:3, 2] + n * side)[:3] * (3.0 if b != "dp1" else 2.2))
        want = unit(np.array([.60, -.05, .80])); o += [2.0 * (1 - B["dp2"][:3, 1] @ want), 1.5 * (1 - B["dp1"][:3, 1] @ unit(np.array([.30, -.10, .95])))]
        o += list((hand[:3, 3] - np.array([-.050, .092, -.152])) * 1e3 * .10); a = mid + x[6:] * 10; o += list(np.maximum(LO - a, 0) * .5) + list(np.maximum(a - HI, 0) * .5); o += list(x[6:] * .22) + list(x[3:6] * .8) + list(x[:3] * .15); return np.array(o)
    s = least_squares(res, x0, max_nfev=300); hand, p = unpack(s.x); B = H.fingers(p, hand); print("turn", turn, "grip: cost", round(s.cost, 2), "wrist", (hand[:3, 3] * MX).round(3), {f"{j}{a}": round(float(mid[i] + s.x[6 + i] * 10)) for i, (j, a) in enumerate(J)})
    for b in ("dp1", "dp2", "dp3") if show else (): print("  pad", b, "from the wire (mm)", ((((B[b] @ [0, along[b] * H.length[b], -depth[b], 1])[:3] - W) * 1e3)).round(1))
    return H, hand, p, s.cost


def skinned(H, hand, pose, shoulder, pole):
    z = np.load(f"{ROOT}/out/girl/hand/K.npz"); w, turn = H.arm(hand, shoulder, pole); w.update(H.fingers(pose, hand)); R = H.rest(); M = np.stack([w[b] @ np.linalg.inv(R[b]) for b in skel.BONES]); m = (M[z["wi"]] * z["wv"][..., None, None]).sum(1); v = np.einsum("nij,nj->ni", m[:, :3, :3], z["v"]) + m[:, :3, 3]
    V, F, idx = [v], [z["f"]], [np.zeros(len(z["f"]), "i4")]; A = {k: [z[k]] for k in ("rest", "m1", "m2", "m3", "m4")}; A["thin"] = [z["thin"]]; n = len(v)
    for i in range(5):
        a, b = z[f"nail{i}_v"], z[f"nail{i}_f"]; q = M[skel.BONES.index(f"dp{i + 1}")]; V.append(a @ q[:3, :3].T + q[:3, 3]); F.append(b + n); n += len(a); idx.append(np.ones(len(b), "i4"))
        for k in A: A[k].append(z[f"nail{i}_m"] if k == "m1" else a if k == "rest" else np.full(len(a), 9.) if k == "thin" else np.zeros_like(a))
    return np.concatenate(V), np.concatenate(F), np.concatenate(idx), {k: np.concatenate(v) for k, v in A.items()}, w


def give_way(v, wi, wv, H, w):
    """soft flesh gives way to the wire: where the stem would run through a fingertip it presses a groove into the skin instead, open towards the wire, with sides that rise softly. v: points of her hand in the world, with their bones and weights. The pose stays as it is"""
    P = np.load(f"{ROOT}/out/girl/wire.npz")["c"].astype(float); k = int(420 * .93); A = (P[-420:][:k] + P[:k + 1][::-1][:k]) / 2; t = np.gradient(A, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; r = 2 * wire.R + .00008          # the middle of the two twisted strands
    from scipy.spatial import cKDTree
    d, i = cKDTree(A).query(v, workers=4); n = np.flatnonzero(d < .012); a, T = A[i[n]], t[i[n]]; q = v[n] - a; q -= T * (q * T).sum(1)[:, None]; to = np.zeros_like(q)
    for j in range(wi.shape[1]):                                                  # the way from the wire to the middle of each bone
        S = np.stack([w[b][:3, 3] * MX for b in skel.BONES]); E = np.stack([(w[b] @ [0, H.length.get(b, .02), 0, 1])[:3] * MX for b in skel.BONES]); b = wi[n, j]; s_, e = S[b], E[b] - S[b]; u = np.clip(((a - s_) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1); m = s_ + e * u[:, None] - a; m -= T * (m * T).sum(1)[:, None]; to += wv[n, j][:, None] * m / np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    to /= np.maximum(np.linalg.norm(to, axis=1), 1e-9)[:, None]; deep = (q * to).sum(1); lat = np.linalg.norm(q - to * deep[:, None], axis=1); floor = np.where(lat < r * .92, np.sqrt(np.maximum(r * r - np.minimum(lat, r) ** 2, 0)), r * .39 - (lat - r * .92) * 1.5); push = np.maximum(floor - deep, 0)
    o = v.copy(); o[n] += to * push[:, None]; print(f"the wire presses into her skin: {(push > 5e-5).sum()} points, {push.max() * 1e3:.1f} mm at most"); return o


def cut(v, f, ix, wrist, elbow, reach):
    """her arm ends inside the sleeve: beyond that nobody sees it, and at the bent elbow it would come out through the wool"""
    t = elbow - wrist; keep = ((v - wrist) @ (t / np.linalg.norm(t)) < reach)[f].all(1); return f[keep], ix[keep]


if __name__ == "__main__":
    t0 = time.time(); D, arms = {}, {}
    if sys.argv[1:] == ["scan"]:
        for q in (-60, -45, -30, -15, 0, 15, 30): solve(q, False)
        sys.exit()
    H, hand, pose, _ = solve(float(sys.argv[1]) if len(sys.argv) > 1 else TURN); v, f, ix, A, w = skinned(H, hand, pose, SHOULDER["L"] * MX, np.array(POLE["L"]) * MX); z = np.load(f"{ROOT}/out/girl/hand/K.npz"); k = len(z["v"]); v[:k] = give_way(v[:k] * MX, z["wi"], z["wv"], H, w) * MX; f, ix = cut(v, f, ix, w["hand"][:3, 3], w["fore"][:3, 3], .092); D.update(L_v=(v * MX).astype("f4"), L_f=f[:, ::-1].astype("i4"), L_i=ix, **{"L_" + k: a.astype("f4") for k, a in A.items()}); arms["L"] = np.array([w["hand"][:3, 3] * MX, w["fore"][:3, 3] * MX, w["upper"][:3, 3] * MX])
    y = unit(np.array([.10, -.90, .22])); h2 = skel.mat(skel.frame(y, (-.55, .25, .80)), (-.235, .055, -.275)); p2 = {k: tuple(v) for k, v in skel.REST.items()}; p2.update(pp2=(10, 6, 0), mp2=(20, 0, 0), dp2=(9, 0, 0), pp3=(18, 0, 0), mp3=(26, 0, 0), dp3=(12, 0, 0), pp4=(24, -4, 0), mp4=(32, 0, 0), pp5=(22, -11, 0), mp5=(30, 0, 0))
    v, f, ix, A, w = skinned(H, h2, p2, SHOULDER["R"], POLE["R"]); f, ix = cut(v, f, ix, w["hand"][:3, 3], w["fore"][:3, 3], .060); D.update(R_v=v.astype("f4"), R_f=f.astype("i4"), R_i=ix, **{"R_" + k: a.astype("f4") for k, a in A.items()}); arms["R"] = np.array([w["hand"][:3, 3], w["fore"][:3, 3], w["upper"][:3, 3]])
    np.savez(f"{ROOT}/out/girl/hand_new.npz", **D); os.replace(f"{ROOT}/out/girl/hand_new.npz", f"{ROOT}/out/girl/hand.npz"); np.savez(f"{ROOT}/out/girl/arms_new.npz", **arms); os.replace(f"{ROOT}/out/girl/arms_new.npz", f"{ROOT}/out/girl/arms.npz"); print({k: a.round(3).tolist() for k, a in arms.items()}, f"{time.time() - t0:.1f} s")
