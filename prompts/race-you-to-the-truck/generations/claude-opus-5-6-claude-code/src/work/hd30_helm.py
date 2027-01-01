"""hd30_helm.py who : helmet (shell + foam in one mesh with a layer value), visor -> lib/hd30_{who}_helm.npz. Distances in mm on a grid, surface by surface nets. venv python."""
import numpy as np, sys, time
WHO = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0; L = "/root/collie/lib/"; B = np.load(L + "hd30_%s_base.npz" % WHO); V = B["skin_v"] * 1000; t0 = time.time()
sk = V[V[:, 2] > 45]; hx = np.abs(sk[:, 0]).max(); yf, yb = sk[:, 1].max(), sk[:, 1].min(); zt = sk[:, 2].max(); print(WHO, "skull half width %.0f front %.0f back %.0f top %.0f" % (hx, yf, yb, zt))
eye = (B["eyes_v"].min(0) + B["eyes_v"].max(0)) * 500; ear = V[B["skin_ears"] > .5]; print("eye z %.0f  ear top %.0f y %.0f..%.0f" % (eye[2], ear[:, 2].max(), ear[:, 1].min(), ear[:, 1].max()))
CY, CZ = (yf + yb) / 2 - 2, 48.; a, bf, bb, c = hx + 29, yf - CY + 34, CY - yb + 37, zt - CZ + 30            # outer half axes
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); smin = lambda p, q, k: np.minimum(p, q) - np.maximum(k - np.abs(p - q), 0) ** 2 / (4 * k); smax = lambda p, q, k: -smin(-p, -q, k)
def surfnet(f, org, h):
    s = f < 0; nx, ny, nz = f.shape; c0 = s[:-1, :-1, :-1]; allin = c0.copy(); anyin = c0.copy()
    for i in range(2):
        for j in range(2):
            for k in range(2): q = s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]; allin &= q; anyin |= q
    act = anyin & ~allin; I = np.argwhere(act).astype(np.int32); n = len(I); idx = np.full(act.shape, -1, np.int32); idx[act] = np.arange(n); P = np.zeros((n, 3), np.float32); C = np.zeros(n, np.float32)
    off = [(i, j, k) for i in range(2) for j in range(2) for k in range(2)]
    for p in off:
        for ax in range(3):
            if p[ax]: continue
            q = list(p); q[ax] = 1; fa = f[I[:, 0] + p[0], I[:, 1] + p[1], I[:, 2] + p[2]]; fb = f[I[:, 0] + q[0], I[:, 1] + q[1], I[:, 2] + q[2]]; m = (fa < 0) != (fb < 0); t = fa[m] / (fa[m] - fb[m]); e = np.tile(np.array(p, np.float32), (m.sum(), 1)); e[:, ax] += t; P[m] += e; C[m] += 1
    P = P / C[:, None] + I; Q = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; sl = [slice(1, -1)] * 3; sl[ax] = slice(0, -1); sh = list(sl); sh[ax] = slice(1, None); d = s[tuple(sl)] != s[tuple(sh)]; E = np.argwhere(d); E[:, u] += 1; E[:, v] += 1; ins = s[E[:, 0], E[:, 1], E[:, 2]]
        def cell(du, dv): e = E.copy(); e[:, u] -= du; e[:, v] -= dv; return idx[e[:, 0], e[:, 1], e[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1); q[~ins] = q[~ins][:, ::-1]; Q.append(q)
    return P * h + org, np.concatenate(Q)
org = np.array([-a - 8, CY - bb - 12, -45.]); top = np.array([a + 8, CY + bf + 12, CZ + c + 10]); N = np.ceil((top - org) / H).astype(int); x, y, z = [org[i] + H * np.arange(N[i], dtype=np.float32) for i in range(3)]; X, Y, Z = np.meshgrid(x, y, z, indexing="ij"); print("grid", X.shape)
Yc = Y - CY; Zc = Z - CZ; b = np.where(Yc > 0, bf, bb); lowc = np.where(Zc > 0, c, c * 1.35)            # below the widest line the sides fall nearly straight
def ell(a_, b_, c_, n): q = (np.abs(X / a_) ** n + np.abs(Yc / b_) ** n + np.abs(Zc / c_) ** n) ** (1 / n); r = np.sqrt(X * X + Yc * Yc + Zc * Zc) + 1e-3; return (q - 1) * r / np.maximum(q, 1e-3), r
U = np.arctan2(np.abs(X), Zc); R = np.sqrt(X * X + Yc * Yc + Zc * Zc) + 1e-3; VV = np.arccos(np.clip(Yc / R, -1, 1)); SV = np.sqrt(X * X + Zc * Zc); deg = np.pi / 180          # U: 0 top, 90 side; VV: 0 front, 180 back
do, _ = ell(a, b, lowc, 2.25)
# sculpted ridges between the vent rows, a tail edge at the back, a step around the sides
P = dict(woman=dict(rows=[(0, 56, 86, 8.5, .25, 0), (0, 97, 121, 9, -.1, 0), (0, 133, 157, 13, .30, 0), (25, 44, 73, 8.5, .2, 8), (26, 84, 116, 9.5, -.2, -4), (30, 127, 153, 10.5, .2, -10), (50, 52, 82, 9, .15, 14), (51, 94, 124, 9.5, -.25, -8), (56, 133, 151, 7.5, .1, -16), (72, 70, 95, 6.5, .1, 12), (74, 108, 128, 6, -.1, -10)], ridge=[(13, 2.6, 6), (38, 3.2, 6.5), (63, 2.4, 6)], step=66),
         man=dict(rows=[(0, 60, 98, 7.5, .2, 0), (0, 111, 141, 11, .3, 0), (20, 42, 78, 8, .15, 6), (22, 90, 124, 8.5, .15, -5), (24, 136, 158, 10, .2, -14), (44, 46, 70, 9, .2, 16), (43, 82, 110, 10, -.15, 6), (47, 122, 148, 11, .2, -12), (65, 60, 92, 8, .2, 16), (68, 104, 132, 8, -.2, -12)], ridge=[(11, 3.0, 5), (33, 3.4, 6), (55, 3.0, 6)], step=60))[WHO]
env = ss((VV / deg - 38) / 25) * ss((172 - VV / deg) / 20); Ud = U / deg; e = 0
for u0, am, wd in P["ridge"]: e = e + am * np.exp(-((Ud - u0 - 4 * np.sin((VV - 1.2) * 1.3)) / wd) ** 2) * env
e = e - 2.2 * (1 - ss((Ud - 8) / 8)) * env          # spine lies a little lower
e = e + 5.5 * np.exp(-((VV / deg - 158) / 9) ** 2) * ss((62 - Ud) / 18)          # tail edge
e = e - 3.0 * ss((Ud - P["step"] - 6 * np.cos(VV * 2)) / 3.5) * ss((VV / deg - 25) / 20)          # side panel set back
do = do - e
di, _ = ell(a - 22, b - 23, lowc - 24, 2.2); di = -di
back = V[(np.abs(V[:, 0]) < 20) & (V[:, 1] < yb + 40)]
def rim(yy): return np.interp(yy, [yb - 45, yb - 5, yb + 28, ear[:, 1].min() - 6, ear[:, 1].min() + 8, ear[:, 1].max() + 10, yf - 18, yf + 40], [-8., -6., 4, 24, ear[:, 2].max() + 3, ear[:, 2].max() + 10, eye[2] + 38, eye[2] + 42]).astype(np.float32)
yk = np.linspace(yb - 60, yf + 60, 241); rk = rim(yk); g = np.exp(-(np.arange(-20, 21) / 9.) ** 2); rk = np.convolve(np.pad(rk, 20, mode="edge"), g / g.sum(), "valid"); dr = np.interp(Y, yk, rk) - Z
body = smax(do, di, 3.0); body = smax(body, dr, 5.0)
Rm = 118.; vent = np.full(X.shape, 1e3, np.float32); depth = np.clip(-do / 24, 0, 1)
for u0, v0, v1, w, tp, sl in P["rows"]:
    t = (VV / deg - (v0 + v1) / 2) * deg * Rm; h = (v1 - v0) / 2 * deg * Rm; s = ((U if u0 else np.arctan2(X, Zc)) - u0 * deg) * np.maximum(SV, 20) - np.tan(sl * deg) * t; hw = np.maximum(w * (1 + tp * t / h) - 2.5 * depth, 2.5); r = 4.5
    qx = np.abs(s) - hw + r; qy = np.abs(t) - h + r + 3 * depth; d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r; vent = np.minimum(vent, d)
for x0, z0, w, h, sl in dict(woman=[(16, 22, 8.5, 13, .22), (47, 24, 8, 11, .50)], man=[(0, 24, 9, 12, 0), (30, 21, 8.5, 13, .30), (58, 26, 6, 9, .55)])[WHO]:          # exhaust openings low at the back
    s = (np.abs(X) if x0 else X) - x0 - sl * (Z - z0); t = Z - z0; hw = np.maximum(w * (1 + .22 * t / h) - 2 * depth, 2.); qx = np.abs(s) - hw + 4; qy = np.abs(t) - h + 4 + 2 * depth; d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - 4; vent = np.minimum(vent, np.where(Yc < -30, d, 1e3))
body = smax(body, -vent, 3.0); gz = Z - (4 if WHO == "woman" else 2) - .0022 * X * X; body = body + 1.1 * np.exp(-(gz / 1.1) ** 2) * ss((do + 5) / 3) * (Yc < -10)          # a joint line across the back
lowe = -dr          # height above the rim
lay = lowe - 9 - 3 * np.sin(Y / 40.)          # shell above, bare foam / lower shell below
body = body + 1.3 * ss(-lay / 1.4 + .5) * ss((do + 6) / 4); body = np.maximum(body, 0 * body - 1e3)
v, q = surfnet(body, org, H); ix = lambda F, p: F[tuple(np.clip(np.round((p - org) / H).astype(int), 0, N - 1).T)]; vo = ix(do, v); vl = ix(lay, v); vv = ix(vent, v); shell = ss((vo + 3.0) / 1.0) * ss(vl / .8 + .5); print("helmet", v.shape, q.shape, "%.0f s" % (time.time() - t0))
# clearance to the head
from scipy.spatial import cKDTree
d, _ = cKDTree(v).query(V[V[:, 2] > rk.min()]); print("closest helmet to skin %.1f mm" % d.min())
# visor: thin curved plate with ribs and slots, held by two side arms
Hv = .8; vo0 = np.array([-a - 6, CY + bf * .30, 55.]); v1 = np.array([a + 6, CY + bf + 62, CZ + c + 6]); Nv = np.ceil((v1 - vo0) / Hv).astype(int); xx, yy, zz = [vo0[i] + Hv * np.arange(Nv[i], dtype=np.float32) for i in range(3)]; X, Y, Z = np.meshgrid(xx, yy, zz, indexing="ij"); Yc = Y - CY; Zc = Z - CZ
rimf = eye[2] + 40; y0 = CY + bf * .66; zb = rimf + 33; tilt = .20 if WHO == "woman" else .13; ax_ = np.abs(X); yy_ = Y - y0
zs = zb + tilt * yy_ - 27 * (ax_ / 92) ** 2.3 - np.maximum(yy_ - 45, 0) ** 2 * .008 + (1.5 * np.exp(-((ax_ - 24 - .10 * yy_) / 6) ** 2) + 1.1 * np.exp(-((ax_ - 57 + .1 * yy_) / 7) ** 2)) * ss(yy_ / 25) * ss((52 - yy_ - 30 * (ax_ / 88) ** 2.6) / 22)
pl = np.abs(Z - zs) / np.sqrt(1 + tilt ** 2 + (.67 * (ax_ / 92) ** 1.3) ** 2) - 1.3
q_ = (np.abs(X / (a + 2)) ** 2.25 + np.abs(Yc / bf) ** 2.25 + np.abs(Zc / c) ** 2.25) ** (1 / 2.25); R = np.sqrt(X * X + Yc * Yc + Zc * Zc); dh = (q_ - 1) * R / q_; bk = -(dh - 2.0)
frt = Y - (CY + bf + 50 - 46 * (ax_ / 88) ** 2.6); lat = (ax_ - 94 + .30 * np.maximum(yy_, 0)) / 1.04; edge = smax(frt, lat, 16.); vis = smax(smax(pl, edge, 1.6), bk, 1.2)
for x0, w, y1, y2 in ((0, 9, 14, 30), (38, 8, 12, 27)):
    qx = np.abs(ax_ - x0 - .12 * (Y - y0)) - w + 3; qy = np.abs(Y - y0 - (y1 + y2) / 2 + (ax_ / 100) ** 2 * 45) - (y2 - y1) / 2 + 3; sl = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - 3; vis = smax(vis, -sl, 1.2)
# arm: band on the helmet side from the visor corner to the screw
uu = np.arctan2(ax_, Zc) / deg; vv_ = np.arccos(np.clip(Yc / np.maximum(R, 1), -1, 1)) / deg; UA = np.degrees(np.arccos(np.clip((zb - 27 * (76 / 92) ** 2.3 - 1.5 - CZ) / (c * .766), -1, 1))); print('arm at', UA); arm = np.maximum(np.abs(dh - 1.6) - 1.3, np.sqrt(((uu - UA - .25 * (vv_ - 50)) / 4.6) ** 2 + (np.maximum(np.abs(vv_ - 53) - 12, 0) / 4.6) ** 2) * 9 - 9); vis = smin(vis, arm, 6.)
vv2, qv = surfnet(vis, vo0, Hv); print("visor", vv2.shape, "%.0f s" % (time.time() - t0))
sv = 63 * deg; su = (UA + .25 * 13) * deg; screw = np.array([a * np.sin(su) * np.sin(sv), CY + bf * np.cos(sv), CZ + c * np.cos(su) * np.sin(sv)])
np.savez(L + "hd30_%s_helm.npz" % WHO, v=(v / 1000).astype(np.float32), q=q, shell=shell.astype(np.float32), vent=vv.astype(np.float32), low=vl.astype(np.float32), out=vo.astype(np.float32), vis_v=(vv2 / 1000).astype(np.float32), vis_q=qv, rim_y=yk / 1000, rim_z=rk / 1000, ax=np.array([a, bf, bb, c, CY, CZ]) / 1000, screw=screw / 1000); print("done %.0f s" % (time.time() - t0))
