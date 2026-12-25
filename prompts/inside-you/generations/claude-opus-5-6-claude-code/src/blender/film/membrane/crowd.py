"""crowd.py: proteins under the spine membrane (scaffold) and above the membrane of the ending; those in the cut plane are cut and capped, each its own small mesh. Out: tmp/crowd.npz (whole ones as rows), tmp/cut/<n>.npz + tmp/cut.json"""
import sys, os, json, shutil; from place import *; import manifold3d as m3; from collections import defaultdict
def load(p): d = np.load(p); return d['v'].astype(float), d['t'].astype(int), d['n'].astype(float)
KIND = dict(large=(f'{M}/cytosol_large', .0405), camkii=(f'{SP}/mol/camkii', .052), small=(f'{M}/cytosol_small', .0205), rod=(f'{M}/spectrin', .0135))
def trim(v, t, n, x0=PX):
    R = m3.Manifold(m3.Mesh(vert_properties=np.c_[v * 100, n].astype(np.float32), tri_verts=t.astype(np.uint32))).trim_by_plane((-1, 0, 0), -x0 * 100).to_mesh(); V = np.array(R.vert_properties, float); F = np.array(R.tri_verts).astype(np.int64)
    if len(F) == 0: return None
    x = V[:, :3] / 100; cap = (np.abs(x[F][:, :, 0] - x0) < 1e-5).all(1); u, i = np.unique(F[cap], return_inverse=True); F = np.vstack([F[~cap], i.reshape(-1, 3) + len(x)]); return np.vstack([x, x[u]]), F
def fill(S, k, psd, seed, depth, ylim, xb, mix, other):
    """packs balls and rods without overlap, big ones first; returns rows and kind of each"""
    r = np.random.default_rng(seed); at = cKDTree(np.load(f'{T}/atoms.npy')[::2]); o, a = hero_frame(); ax = np.array([0, -np.sin(a), np.cos(a)]); P, R_, W, K = np.zeros((0, 3)), np.zeros(0), [], []
    for kind, tries in mix:
        R = KIND[kind][1]; c = r.uniform((xb, ylim[0], ylim[2]), (PX + R * .8, ylim[1], ylim[3]), (tries, 3)); d = S.d(c); top = MID + HALF + .0085; m = (d < -(top + R)) & (d > -depth); 
        if psd is not None: m &= psd.d(c) < .07
        if other is not None: m &= other.query(c)[0] > .213 + R
        c = c[m]
        if kind == 'rod': n = S.n(c); q = up(unit(n + r.normal(0, .35, n.shape)), r.uniform(0, 6.28, len(c))); arm = np.linspace(-.066, .066, 8)
        else: q = Ro.random(len(c), random_state=seed + R.__hash__() % 97); arm = np.zeros(1)
        zax = q.apply([0, 0, 1.]); B = c[:, None] + zax[:, None] * arm[None, :, None]; ok = np.ones(len(c), bool)
        if kind == 'rod': dd = S.d(B.reshape(-1, 3)).reshape(len(c), -1); ok &= (dd.max(1) < -(top + R)); 
        ok &= at.query(B.reshape(-1, 3))[0].reshape(len(c), -1).min(1) > R + .004
        w = B - o; h = -(w @ ax); rad = np.linalg.norm(w + h[..., None] * ax, axis=2); ok &= ((rad > R + .008 + .16 * np.clip(h, 0, .3)) | (h < 0)).all(1) if psd is not None else ok      # free way under the channel
        c, B, q = c[ok], B[ok], q[ok]; new, nr = [], []; tP = cKDTree(P) if len(P) else None; got = np.zeros((0, 3)); keep = []
        gr = defaultdict(list); cell = 2 * R + .02
        for i in range(len(c)):
            if tP is not None and any(any(np.linalg.norm(P[j] - b) < R_[j] + R - .001 for j in tP.query_ball_point(b, R + .055)) for b in B[i]): continue
            bad = False
            for b in B[i]:
                g = tuple((b // cell).astype(int))
                for u in range(-1, 2):
                    for v in range(-1, 2):
                        for w_ in range(-1, 2):
                            for z in gr[(g[0] + u, g[1] + v, g[2] + w_)]:
                                if np.linalg.norm(z - b) < 2 * R - .001: bad = True
            if bad: continue
            for b in B[i]: gr[tuple((b // cell).astype(int))].append(b); new.append(b); nr.append(R)
            keep.append(i)
        if new: P = np.vstack([P, new]); R_ = np.r_[R_, nr]
        W.append(np.c_[c[keep], q[keep].as_quat(), np.clip(r.normal(.97, .04, len(keep)), .85, 1.0)]); K += [kind] * len(keep); print(k, kind, len(keep), flush=True)
    return np.vstack(W), np.array(K)
def main():
    shutil.rmtree(f'{T}/cut', ignore_errors=True); os.makedirs(f'{T}/cut'); N, F, D = Surf('neuron'), Surf('fibre'), Surf('psd'); L = []; out = {}; n = 0
    ve = np.load(f'{SP}/inst/vesicles.npy')[:, :3]; VE = cKDTree(ve[np.linalg.norm(ve - (-.129, -1.30, 16.903), axis=1) > .1]); A, KA = fill(N, 'psd', D, 11, .40, (-2.3, 2.4, 15.3, 16.6), -.42, [('camkii', 260), ('rod', 700), ('large', 60000), ('small', 160000)], None)
    B, KB = fill(F, 'zone', None, 12, .36, (-2.1, 1.2, 16.3, 17.25), -.42, [('large', 40000), ('small', 160000)], VE)
    r = np.random.default_rng(3)
    for side, W, K in (('s', A, KA), ('e', B, KB)):
        tone = np.where(r.random(len(K)) < (.22 if side == 's' else .40), 1, 0)
        for k in KIND:
            f = load(KIND[k][0] + '_fine.npz'); g = load(KIND[k][0] + '_web.npz')
            for z in (0, 1):
                w = W[(K == k) & (tone == z)]; Q = Ro.from_quat(w[:, 3:7]) if len(w) else None; keep = []
                for i, x in enumerate(w):
                    near = -1.95 < x[1] < .35; v, t, nn = f if near or k == 'camkii' else g; V = Q[i].apply(v) * x[7] + x[:3]; hi, lo = V[:, 0].max(), V[:, 0].min()
                    if hi < PX: keep.append(x); continue
                    if lo > PX - .002: continue
                    y = trim(V, t, Q[i].apply(nn))
                    if y is None: continue
                    c = x[:3].copy(); c[0] = 0; np.savez(f'{T}/cut/{n}.npz', v=(y[0] - c).astype('f4'), t=y[1].astype('i4')); L.append([n, side, k, int(z), *c.tolist()]); n += 1
                out[f'{side}_{k}_{z}'] = np.array(keep, 'f4').reshape(-1, 8); print(side, k, z, 'whole', len(keep), flush=True)
    # membrane proteins that the plane goes through
    p = np.load(f'{T}/proteins.npz')
    for nm, src in (('cav21_cut', 'cav21'),):
        x = p[nm][0]; v, t, nn = load(f'{M}/{src}_fine.npz'); q = Ro.from_quat(x[3:7]); y = trim(q.apply(v) + x[:3], t, q.apply(nn)); c = x[:3].copy(); c[0] = 0; np.savez(f'{T}/cut/{n}.npz', v=(y[0] - c).astype('f4'), t=y[1].astype('i4')); L.append([n, 'm', nm, 0, *c.tolist()]); n += 1
    np.savez(f'{T}/crowd.npz', **out); json.dump(L, open(f'{T}/cut.json', 'w')); print('cut bodies', n)
if __name__ == '__main__': main()
