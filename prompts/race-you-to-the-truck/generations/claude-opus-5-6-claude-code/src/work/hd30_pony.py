"""hd30_pony.py: the ponytail's swing along the whole ride, with rd30_kin's head and chest -> lib/hd30_woman_pony.npz (p: places in the head frame at every step k, wind 0..1). venv python; physics in real seconds tau"""
import numpy as np, sys, time; sys.path.insert(0, "/root/collie/work"); import ride, rd30_kin as K
import os; DR, KR, SX = [float(a) for a in os.environ.get("PONY", ".09,75,.35").split(",")]; OUTP = os.environ.get("OUTP", "/root/collie/lib/hd30_woman_pony.npz"); L = "/root/collie/lib/"; t0 = time.time(); B = K.Body("woman"); n = ride.N; h = np.load(L + "hd30_woman_hair.npz"); TIE = h["tie"].astype(float); NN, LEN = 19, .45; seg = LEN / (NN - 1); Hs, Ns, Cs, tau, ts = [], [], [], [], []; sp = B.ix["spine01"]
for k in range(n): a = ride.args("woman", k); P = B.solve(a); M = a["M"]; Hs.append(M @ P["H"]); Ns.append(M @ P["N"]); c = np.eye(4); c[:3, :3] = M[:3, :3] @ P["R"][sp]; c[:3, 3] = (M @ P["N"])[:3, 3]; Cs.append(c); tau.append(a["tau"]); ts.append(a["t"])
Hs, Ns, Cs, tau, ts = map(np.array, (Hs, Ns, Cs, tau, ts)); dp = np.diff(Hs[:, :3, 3], axis=0); 
for k in range(1, n - 1):
    if np.linalg.norm(dp[k] - dp[k - 1]) > .08:          # the path itself jumps here: carry on without the jump
        off_ = dp[k] - dp[k - 1]; print("path jumps at step", k + 1, np.round(off_, 3)); dp[k] = dp[k - 1]
        for A in (Hs, Ns, Cs): A[k + 1:, :3, 3] -= off_
print("poses %.0f s" % (time.time() - t0)); rng = np.random.default_rng(3); ph = rng.uniform(0, 6.28, (6, 3)); fq = np.array([.7, 1.3, 2.1, 3.4, 5.2, 7.9]); am = np.array([.5, .5, .45, .35, .25, .15])
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); s = np.linspace(0, LEN, NN)
W = np.array([[0, -.105, .030], [.050, -.088, .040], [.088, -.035, .042], [.103, .045, .020], [.104, .100, -.045], [.098, .128, -.130], [.094, .135, -.230], [.092, .135, -.330]]); ws = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]); TG = np.stack([np.interp(s, ws, W[:, i]) for i in range(3)], 1)          # over the right shoulder, chest frame
# the real jacket as distance fields in the chest frame, one for every 60th step
from scipy import ndimage as nd
JK = np.load("/root/collie/cache/hd30_jacket.npz"); GO = np.array([-.25, -.27, -.50]); GS = .008; GN = (63, 65, 82); GX = [np.arange(m) * GS + o for m, o in zip(GN, GO)]; FD = np.empty((len(JK["ks"]), *GN, 4), np.float32); NA = 60; zb = GX[2]
for g_ in range(len(FD)):          # solid body: inside = nearer to the axis of the trunk than the outermost cloth in that direction (the lining and the collar's opening do not matter)
    v_ = JK["v"][g_]; iz = np.round((v_[:, 2] - GO[2]) / GS).astype(int); mid_ = np.abs(v_[:, 0]) < .04; lo = np.full(GN[2], np.nan); hi = lo.copy()
    for z_ in range(GN[2]):
        q_ = v_[mid_ & (np.abs(iz - z_) <= 1), 1]
        if len(q_) > 3: lo[z_], hi[z_] = q_.min(), q_.max()
    ok_ = ~np.isnan(lo); yc = np.interp(np.arange(GN[2]), np.flatnonzero(ok_), nd.gaussian_filter1d(((lo + hi) / 2)[ok_], 2)); top_ = np.flatnonzero(ok_).max(); m_ = (iz >= 0) & (iz <= top_) & (np.hypot(v_[:, 0], v_[:, 1] - yc[np.clip(iz, 0, GN[2] - 1)]) < .205); w_ = v_[m_]; iw = iz[m_]; dy_ = w_[:, 1] - yc[iw]; ia = np.round((np.arctan2(dy_, w_[:, 0]) / 6.28319 + .5) * NA).astype(int) % NA; R_ = np.zeros((NA, GN[2])); np.maximum.at(R_, (ia, iw), np.hypot(w_[:, 0], dy_)); R_ = np.where(R_ > 0, R_, nd.maximum_filter(R_, 5, mode=("wrap", "nearest"))); R_[:, top_ + 1:] = 0
    X_, Y_, Z_ = np.meshgrid(np.arange(GN[0]), np.arange(GN[1]), np.arange(GN[2]), indexing="ij"); px, py = GX[0][X_], GX[1][Y_] - yc[Z_]; an = ((np.arctan2(py, px) / 6.28319 + .5) * NA) % NA; S_ = np.hypot(px, py) < nd.map_coordinates(R_, [an, Z_], order=1, mode="grid-wrap"); D_ = (nd.distance_transform_edt(~S_) - nd.distance_transform_edt(S_)) * GS; FD[g_, ..., 0] = nd.gaussian_filter(D_, .9); FD[g_, ..., 1:] = np.stack(np.gradient(FD[g_, ..., 0], GS), -1)
print("jacket fields %.0f s" % (time.time() - t0)); RAD = np.interp(s, [0, .03, .08, .2, .45], [.006, .009, .012, .014, .010]); JKS = JK["ks"].astype(float)
def field(q, g):
    x = np.clip((q - GO) / GS, 0, np.array(GN) - 1.001); i = x.astype(int); f = x - i; o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + FD[g, i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * ((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]))[:, None]
    return o
KS = [0.]
def collide(p, C, H, N):
    q = (p - C[:3, 3]) @ C[:3, :3]; z = float(np.interp(KS[0], JKS, np.arange(len(JKS)))); g = min(int(z), len(JKS) - 2); z -= g; o = field(q, g) * (1 - z) + field(q, g + 1) * z; n = o[:, 1:]; n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-6); push = np.clip(RAD - o[:, 0], 0, .02); push[:2] = 0; hit = push > 0; q = q + n * push[:, None]; return q @ C[:3, :3].T + C[:3, 3], hit
def at(A, i, f): return A[i] * (1 - f) + A[i + 1] * f
def ends(H): return H[:3, :3] @ TIE + H[:3, 3], H[:3, :3] @ (TIE + np.array([0, -.97, -.22]) * seg) + H[:3, 3]
H = Hs[0]; p0, p1 = ends(H); p = p0 + (H[:3, :3] @ np.array([0, -.5, -.85]))[None] * s[:, None]; dt = 1 / 480.; v = np.tile((Hs[1][:3, 3] - Hs[0][:3, 3]) / (tau[1] - tau[0]), (NN, 1)); T = tau[0] - 1.2; vel0 = v[0].copy(); out = np.zeros((n, NN, 3), np.float32); wind = np.zeros(n, np.float32); ko = 0; prev = p.copy(); w = np.ones(NN); w[:2] = 0; w[2] = .6; wi = w[:-1] + w[1:]; wi[0] = 1; ev, od = np.arange(0, NN - 1, 2), np.arange(1, NN - 1, 2)
while ko < n:
    T += dt; i = int(np.clip(np.searchsorted(tau, T) - 1, 0, n - 2)); f = float(np.clip((T - tau[i]) / (tau[i + 1] - tau[i]), 0, 1)); sh = min(T - tau[0], 0) * vel0; H, C, N = [at(A, i, f).copy() for A in (Hs, Cs, Ns)]; KS[0] = i + f
    for A in (H, C, N): A[:3, 3] += sh
    tf = at(ts, i, f); spd = np.linalg.norm(v[1]); g = (am[:, None] * np.sin(6.283 * fq[:, None] * T + ph)).sum(0); u = -v + g * .10 * np.minimum(spd, 10)          # still air, gusts behind the head
    ex = np.interp(s, [0, .06, .2, .45], [.35, .7, .95, 1.0])[:, None]; acc = np.array([0, 0, -9.81]) + DR * ex * np.linalg.norm(u, axis=1)[:, None] * u + g[None] * ex * spd * np.sin(s * 5 + T * 9)[:, None] * .13
    kk = 260 * ss((tf - 40.25) / .35) * (1 - .82 * ss((tf - 41.1) / .5))
    kr = KR * (1 - ss((tf - 40.2) / .3)); tr = np.stack([SX * s * ss(s / .16), -.155 - .03 * min(spd / 10, 1) * (s / LEN) ** 1.5, .03 - .90 * s], 1) @ C[:3, :3].T + C[:3, 3]; acc = acc + kr * (tr - p) * ss((s - .03) / .10)[:, None]
    if kk > 0: tg = TG @ C[:3, :3].T + C[:3, 3]; acc = acc + kk * (tg - p) * ss((s - .04) / .08)[:, None]; v = v + (np.linalg.norm(v, axis=1)[:, None] * 0 + (vel_c - v)) * min(1, dt * 9 * min(kk / 60, 1))
    old = p; v = v + acc * dt; p = p + v * dt; e0, e1 = ends(H); p[0], p[1] = e0, e1
    for it in range(14):
        for st in (ev, od): d = p[st + 1] - p[st]; r = np.linalg.norm(d, axis=1); c = (d * ((r - seg) / (r * wi[st]))[:, None]); p[st] += c * w[st][:, None]; p[st + 1] -= c * w[st + 1][:, None]
        if it % 4 == 3: p, hit = collide(p, C, H, N); p[0], p[1] = e0, e1
        if it % 7 == 2: d = p[2:] - p[:-2]; r = np.linalg.norm(d, axis=1); sf = np.maximum(1.985 * seg - r, 0) * .42; q = d / r[:, None] * sf[:, None] * .5; p[2:] += q * w[2:, None]; p[:-2] -= q * w[:-2, None]; d = p[4:] - p[:-4]; r = np.linalg.norm(d, axis=1); sf = np.maximum(3.86 * seg - r, 0) * .25; q = d / r[:, None] * sf[:, None] * .5; p[4:] += q * w[4:, None]; p[:-4] -= q * w[:-4, None]; m_ = .5 * (p[:-2] + p[2:]) - p[1:-1]; p[1:-1] += .22 * m_ * w[1:-1, None]
    vn = (p - old) / dt; vel_c = (e0 - prev[0]) / dt if ko or T > tau[0] - 1.1 else v[0]; prev = p.copy(); rel = vn - vel_c; rel *= 1 - dt * 4.5; rel[hit] *= 1 - dt * 14; v = vel_c + rel; m = np.linalg.norm(rel, axis=1); v = np.where((m > 5)[:, None], vel_c + rel * (5 / np.maximum(m, 1e-6))[:, None], v)
    while ko < n and tau[ko] <= T: a = (T - tau[ko]) / dt; q = p * (1 - a) + old * a; Hk = Hs[ko]; hk = at(Hs, i, f); out[ko] = ((q - (H[:3, 3])) @ H[:3, :3]) if a < .5 else ((q - Hk[:3, 3]) @ Hk[:3, :3]); wind[ko] = min(spd / 11, 1); ko += 1
# the head moved between the moment of the physics step and the step of the film: smooth away the small jitter, keep the root exact
g = np.exp(-(np.arange(-6, 7) / 2.4) ** 2); g /= g.sum(); o = np.pad(out, ((6, 6), (0, 0), (0, 0)), mode="edge"); out = sum(w_ * o[i:i + n] for i, w_ in enumerate(g)); wd = np.convolve(np.pad(wind, 30, mode="edge"), np.ones(61) / 61, "valid"); out += TIE - out[:, :1]
np.savez("/root/collie/cache/hd30_ponyfield.npz", FD=FD[..., 0], GO=GO, GS=GS, ks=JK["ks"], C=Cs[JK["ks"]], H=Hs[JK["ks"]]); np.savez(OUTP, p=out.astype(np.float32), wind=wd.astype(np.float32)); ln = np.linalg.norm(np.diff(out, axis=1), axis=2).sum(1); print("done %.0f s, length %.3f..%.3f, step max %.4f" % (time.time() - t0, ln.min(), ln.max(), np.linalg.norm(np.diff(out, axis=0), axis=2).max())); 
for k in (300, 1100, 2300, 4000, 4800, 4860, 4900, 4950, 5100, 5390): C, H = Cs[k], Hs[k]; q = (out[k] @ H[:3, :3].T + H[:3, 3] - C[:3, 3]) @ C[:3, :3]; print(k, "tip in chest frame", np.round(q[-1], 2), "middle", np.round(q[9], 2), "tip in head frame", np.round(out[k, -1], 2))
