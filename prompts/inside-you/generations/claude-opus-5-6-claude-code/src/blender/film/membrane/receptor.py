"""receptor.py: the AMPA receptor that opens. Two real poses (5WEO open, 5WEK closed) become ONE surface whose points move, so nothing can jump.
   Local frame: Angstrom, z = channel axis = out of the cell, z 0 = middle of the membrane, x towards the camera. Below z = CUT the half x > 0 is cut away and capped, so that the pore shows.
   Out: tmp/receptor.npz  v (open), d (closed - open), t, m (0,1 subunits, 2 helper proteins, 3 cut face), site (places of messenger), plus atoms_open / atoms_closed in the same frame.
   SIMPLIFIED: the pore is wider than in the real structure (the ions are drawn large) and the shells move STR times as far."""
import sys, numpy as np; sys.path.insert(0, '/root/work/insideyou/spine'); ARG = sys.argv[1:]; sys.argv = ['x']
from molecule import *; from scipy.spatial import cKDTree; import manifold3d as m3
T = '/root/work/insideyou/film/membrane/tmp'; STR, CUT = 1.45, 46.0; TURN = float(ARG[0]) if ARG else None; TRIS = 70000
def table(i, het):
    D, L = {}, {}
    for ch in opm(i)[0]:
        for r in ch:
            for a in r:
                if ch.name not in 'ABCD' or a.element.name == 'H': continue
                if r.name in ('GLU', 'CYZ', 'ZK1') and r.het_flag == 'H':
                    if r.name == het: L.setdefault(ch.name, []).append(a.pos.tolist())
                    continue
                D[(ch.name, r.seqid.num, a.name)] = a.pos.tolist()
    return D, L
O, GL = table('5weo', 'GLU'); C, _ = table('5wek', 'ZK1'); K = list(O); X = np.array([O[k] for k in K]); res = np.array([k[1] for k in K]); chain = np.array(['ABCD'.index(k[0]) for k in K])
have = np.array([k in C and k[1] < 821 for k in K]); Y = X.copy(); Y[have] = [C[k] for k, h in zip(K, have) if h]
tm = have & (np.abs(X[:, 2]) < 16) & np.array([k[2] == 'CA' for k in K]); R, t = fit(Y[tm], X[tm]); D = np.zeros(X.shape); D[have] = Y[have] @ R.T + t - X[have]
far = np.linalg.norm(D, axis=1) > 16; have &= ~far; tr = cKDTree(X[have]); q, i = tr.query(X, 24); w = np.exp(-(q / 3.2) ** 2 / 2) + 1e-9; Ds = (D[have][i] * w[..., None]).sum(1) / w.sum(1)[:, None]                 # smooth: whole pieces move together
helper = res > 1000; ga = np.where(have & (X[:, 2] < 26))[0]; q, i = cKDTree(X[ga]).query(X[helper], 60); Ds[helper] = Ds[ga][i].mean(1) * np.clip(1 - (X[helper][:, 2:] - 20) / 30, 0, 1)
sig = lambda z, a, b: np.clip((z - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((z - a) / (b - a), 0, 1))
Ds *= (1 + (STR - 1) * sig(X[:, 2], 30, 46) * (1 - sig(X[:, 2], 92, 108)))[:, None]
sites = np.array([np.mean(GL[c], 0) for c in 'ABCD'])
def push(P, open_):
    """wider pore: everything near the axis moves outward so that a ball of radius FREE passes"""
    P = P.copy(); r = np.hypot(P[:, 0], P[:, 1]); z = P[:, 2]; FREE = 6.6
    zz = np.arange(-30, 66, 1.0); need = np.array([max(0, FREE + 1.2 - r[np.abs(z - a) < 2.5].min()) if (np.abs(z - a) < 2.5).any() else 0 for a in zz]); need = np.convolve(np.pad(need, 4, mode='edge'), np.ones(9) / 9, 'valid')
    if not open_: need = need * (1 - sig(zz, 11, 17) * (1 - sig(zz, 50, 60)))                                                # the gate stays shut in the closed pose
    s = np.interp(z, zz, need) * np.exp(-(r / 15.0) ** 2); P[:, :2] *= (1 + s / np.maximum(r, 1.0))[:, None]; return P
if TURN is None:                                                             # look for a turn in which the binding places can be seen
    Yc = X + Ds; Tc = cKDTree(Yc); tilt = np.radians(13)
    for az in range(0, 360, 10):
        out = []
        for az_cam in (-14,):
            a = np.radians(az_cam - az); e = np.radians(7); v = np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
            for s in sites: p = s + Tc.data[Tc.query_ball_point(s, 12)].mean(0) * 0; r_ = p + v * np.arange(4, 90, 1.)[:, None]; out.append(Tc.query(r_)[0].min().round(1))
        depth = [(s[0] * np.cos(np.radians(-az)) * 1 + s[1] * np.sin(np.radians(-az))) for s in sites]; print('turn', az, 'clear way to the camera from A B C D', out, 'towards the camera', np.round(depth))
    sys.exit()
g = np.radians(TURN); Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]]); X, Ds, sites = X @ Rz.T, Ds @ Rz.T, sites @ Rz.T
lig = [np.array(GL[c]) @ Rz.T for c in 'ABCD']
Xo, Xc = push(X, True), push(X + Ds, False)
v, f, _ = skin(Xo, 2.1, TRIS); print('surface', v.shape, f.shape, 'closed', solid(v, f))
M = m3.Manifold(m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32))); box = m3.Manifold.cube((200, 400, 200)).translate((0, -200, CUT - 200))
Q = (M - box).to_mesh(); v = np.array(Q.vert_properties, float)[:, :3]; f = np.array(Q.tri_verts).astype(int); top = (np.abs(v[f][:, :, 2] - CUT) < 1e-3).all(1) & (v[f][:, :, 0] >= -1e-3).all(1); cap = (np.abs(v[f][:, :, 0]) < 1e-3).all(1); print('after the cut', v.shape, f.shape, 'cap faces', cap.sum(), top.sum())
q, i = cKDTree(Xo).query(v, 10); w = np.exp(-((q - q[:, :1]) / 2.2) ** 2) ; w /= w.sum(1)[:, None]; d = ((Xc - Xo)[i] * w[..., None]).sum(1); d[np.abs(v[:, 0]) < 1e-3, 0] = 0
c = np.where(helper, 2, chain % 2)[cKDTree(Xo).query(v[f].mean(1))[1]]; 
for F in (cap, top): u, k = np.unique(f[F], return_inverse=True); f[F] = k.reshape(-1, 3) + len(v); v, d = np.vstack([v, v[u]]), np.vstack([d, d[u]])     # own points for the cut faces: sharp edges
np.savez(f'{T}/receptor.npz', v=v.astype('f4'), d=d.astype('f4'), t=f.astype('i4'), m=c.astype('i4'), cap=cap, site=sites, lig=np.array(lig), xo=Xo.astype('f4'), xc=Xc.astype('f4'), chain=chain, helper=helper)
print('move of the points, A: mean', np.linalg.norm(d, axis=1).mean().round(1), 'most', np.linalg.norm(d, axis=1).max().round(1), 'sites', sites.round(1).tolist())
