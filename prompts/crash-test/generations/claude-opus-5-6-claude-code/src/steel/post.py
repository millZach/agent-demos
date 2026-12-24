"""raw solver run -> final cache: panels with real thickness, fine meshes of bumpers, grille, wheels bound to the solver mesh, small rigid pieces, paint chips.
nice py/bin/python steel/post.py <run> <proxy|real> [nolink] [out=<other name>]      writes cache_final/steel_<run>/ and then turns the link cache/steel to it in one step"""
import sys, os, pickle, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/pkgs', H + '/../src', H]
import clock as ck
from scipy.spatial import cKDTree
from concurrent.futures import ProcessPoolExecutor
from prep import normals, compact
run, name = sys.argv[1:3]; SAVE = next((k[4:] for k in sys.argv if k.startswith('out=')), run); C = H + '/../cache/steel'; OUT = os.path.realpath(H + '/..') + f'/cache_final/steel_{SAVE}'; LINK = 'nolink' not in sys.argv; os.makedirs(OUT, exist_ok=True); R = f'{C}_raw/raw_{run}'
d = np.load(f'{R}/sim.npz'); I = pickle.load(open(f'{R}/sim.pkl', 'rb')); info, tiny = I['info'], I['tiny']; V, F, vp, tp = d['V'], d['F'], d['vp'], d['tp']; X = np.load(R + '/x.npy', mmap_mode='r')
DM = np.load(R + '/dmg.npy'); T = np.load(R + '/t.npy'); NF = len(T); hold = 40.0; rng = np.random.default_rng(11)        # a last frame at 40 s: the wreck stands still until then
def nrm(x, f):
    fn = np.cross(x[f[:, 1]] - x[f[:, 0]], x[f[:, 2]] - x[f[:, 0]]); n = np.stack([sum(np.bincount(f[:, j], fn[:, c], len(x)) for j in range(3)) for c in range(3)], 1); return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
def split(v, f, fm, L):
    """cut edges longer than L in half, neighbours stay joined"""
    for _ in range(6):
        e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1); long = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > L
        if not long.any(): break
        k = e[:, 0].astype(np.int64) * len(v) + e[:, 1]; u, iu, inv = np.unique(k[long], return_index=True, return_inverse=True); mid = np.full(len(e), -1); mid[long] = inv + len(v); v = np.vstack([v, v[e[long][iu]].mean(1)]); M = mid.reshape(-1, 3); c = (M >= 0).sum(1); nf, nm = [f[c == 0]], [fm[c == 0]]
        for r in range(3):
            a, b, q = [f[:, (r + j) % 3] for j in range(3)]; m0, m1, m2 = [M[:, (r + j) % 3] for j in range(3)]
            s = (c == 1) & (m0 >= 0); nf += [np.stack([a, m0, q], 1)[s], np.stack([m0, b, q], 1)[s]]; nm += [fm[s]] * 2
            s = (c == 2) & (m2 < 0); nf += [np.stack([a, m0, m1], 1)[s], np.stack([a, m1, q], 1)[s], np.stack([m0, b, m1], 1)[s]]; nm += [fm[s]] * 3
        s = c == 3; a, b, q = f[s].T; m0, m1, m2 = M[s].T; nf += [np.stack(k, 1) for k in ((a, m0, m2), (m0, b, m1), (m2, m1, q), (m0, m1, m2))]; nm += [fm[s]] * 4; f, fm = np.vstack(nf), np.concatenate(nm)
    return v, f, fm
def closest(p, a, b, c):
    """barycentric coordinates of the point of triangle abc closest to p (many)"""
    best = np.full(len(p), 9e9); B = np.zeros((len(p), 3)); ab, ac, ap = b - a, c - a, p - a; d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); a11, a12, a22 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1); de = np.maximum(a11 * a22 - a12 ** 2, 1e-20); s, t = (a22 * d1 - a12 * d2) / de, (a11 * d2 - a12 * d1) / de; ins = (s >= 0) & (t >= 0) & (s + t <= 1); B[ins] = np.stack([1 - s - t, s, t], 1)[ins]; best[ins] = -1
    for i, j, u, w in ((0, 1, a, b), (1, 2, b, c), (2, 0, c, a)):
        k = np.clip(((p - u) * (w - u)).sum(1) / np.maximum(((w - u) ** 2).sum(1), 1e-20), 0, 1); q = ((p - u - k[:, None] * (w - u)) ** 2).sum(1); m = q < best; best[m] = q[m]; B[m] = 0; B[m, i] = 1 - k[m]; B[m, j] += k[m]
    return B
mats, parts = [], []; idx = lambda L, k: L.index(k) if k in L else (L.append(k) or len(L) - 1)
RI, RB, RO, RV, TR, TM, TP, nv = [], [], [], [], [], [], [], 0      # render point = sum b * (x + n * o)
def put(ii, bb, oo, rest, f, m, p):
    global nv
    RI.append(ii); RB.append(bb); RO.append(oo); RV.append(rest); TR.append(f + nv); TM.append(m); TP.append(np.full(len(f), idx(parts, p))); nv += len(rest)
N0 = nrm(V, F); t0 = time.time()
for i, q in enumerate(info):
    ids = np.flatnonzero(vp == i); f = F[tp == i]; lo = ids[0]; g = f - lo; n = len(ids)
    if q['kind'] == 'sheet':
        o = q['th'] / 2; e = np.vstack([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]); s = set(map(tuple, e)); be = np.array([(a, b) for a, b in e if (b, a) not in s], int).reshape(-1, 2); one = lambda k: (np.stack([k, k, k], 1), np.tile([1., 0, 0], (len(k), 1)))
        a, b = be[:, 0] + lo, be[:, 1] + lo; ii = np.concatenate([ids, ids, a, b, a, b]); oo = np.concatenate([np.full(n, o), np.full(n, -o), np.full(2 * len(a), o), np.full(2 * len(a), -o)]); I3, B3 = one(ii); k = len(a); r = 2 * n + np.arange(k)
        ff = np.vstack([g, g[:, ::-1] + n, np.stack([r, r + 2 * k, r + k], 1), np.stack([r + k, r + 2 * k, r + 3 * k], 1)]); m = np.full(len(ff), idx(mats, q['mat'])); inner = {'paint_red': 'chassis'}.get(q['mat'])
        if inner and 'hood' in q['name'].lower(): inner = None
        if inner: m[len(g):2 * len(g)] = idx(mats, inner)
        put(I3, B3, oo, V[ii] + N0[ii] * oo[:, None], ff, m, q['name'])
    else:
        a, b = q['fine']; a, b, fm = split(a, b, q['fm'], .06 if q['group'] in ('radiator', 'frame', 'suspension_front', 'inner_fender') else .030 if q['mover'] != 'body' else .022); tr = cKDTree(V[f].mean(1)); k = min(10, len(f)); cand = tr.query(a, k)[1].reshape(len(a), -1); best = np.full(len(a), 9e9); bt = np.zeros(len(a), int); bb = np.zeros((len(a), 3))
        for j in range(cand.shape[1]): c = f[cand[:, j]]; B = closest(a, V[c[:, 0]], V[c[:, 1]], V[c[:, 2]]); dd = ((np.einsum('nk,nkc->nc', B, V[c]) - a) ** 2).sum(1); w = dd < best - 1e-12; best[w] = dd[w]; bt[w] = cand[w, j]; bb[w] = B[w]
        c = f[bt]; base = np.einsum('nk,nkc->nc', bb, V[c]); nn = np.einsum('nk,nkc->nc', bb, N0[c]); o = ((a - base) * nn).sum(1) / np.maximum((nn ** 2).sum(1), .2); put(c, bb, np.clip(o, -.03, .03), a, b, np.array([idx(mats, k) for k in q['mat']])[fm], q['name'])
nb = nv; RI, RB, RO = np.vstack(RI), np.vstack(RB), np.concatenate(RO)
# ---- small rigid pieces: carried by the 14 nearest solver points; some tear off and drift away
tree = cKDTree(V); G = []; SL = ck.SLOW; slow = lambda t: np.interp(t, TS, DR)
TS = np.linspace(1, 13, 2401); DR = np.cumsum(1 - ck.smooth((TS - 10.4) / 2.0)) * (TS[1] - TS[0])       # flying things come to rest with the wreck
def rigid(P, Q):
    a, b = P.mean(0), Q.mean(0); u, s, w = np.linalg.svd((P - a).T @ (Q - b)); D = np.diag([1, 1, np.sign(np.linalg.det(w.T @ u.T))]); return w.T @ D @ u.T, a, b
def spin(ax, an): K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(an) * K + (1 - np.cos(an)) * K @ K
for q, v, f in tiny:
    c = v.mean(0); wheel = q['mover'].startswith('wheel_F'); nb_ = tree.query(c, 14)[1]; w0 = np.flatnonzero(vp == vp[nb_[0]]); k = w0[cKDTree(V[w0]).query(c, min(14, len(w0)))[1]]; dm = DM[:, k].max(1); lim = rng.uniform(60, 200); hit = np.flatnonzero(dm > lim); fb = hit[0] + int(rng.integers(0, 12)) if len(hit) and not wheel and rng.random() < .5 else NF + 9
    if fb > NF - 60: fb = NF + 9
    ax, r = rng.normal(size=3), rng.random(); vel = np.zeros(3)
    if fb < NF:      # a piece only tears off where its way out along the wall is free, and never backwards into the engine
        x = np.asarray(X[fb]); p = x[k].mean(0); sd = np.sign(c[1]); tr = cKDTree(x[::3]); ok = False
        for g in ((0.05, sd, .1), (.1, sd * .8, .6), (.1, sd * .5, 1.), (.05, sd * .8, -.5)):
            g = np.array(g) / np.linalg.norm(g)
            if min(tr.query(p + g * z)[0] for z in (.05, .08, .12, .17, .23, .30, .40)) > .03: ok = True; vel = g * (.025 + .05 * r) + ax * .004; vel[0] = np.clip(vel[0], 0, .01); break
        if not ok: fb = NF + 9
    m = np.array([idx(mats, z) for z in ([q['mat']] if isinstance(q['mat'], str) else q['mat'])])[q['fm'] if q.get('fm') is not None else np.zeros(len(f), int)]; G.append((nv, len(v), v, k, fb, ax, r, vel)); RV.append(v); TR.append(f + nv); TM.append(m); TP.append(np.full(len(f), idx(parts, 'loose_' + q['group']))); nv += len(v)
# ---- paint chips: sit inside the panel until the metal under them has bent, then fly off
red = np.flatnonzero(np.array([q['kind'] == 'sheet' and q['mat'] == 'paint_red' for q in info])[vp]); chips = []; pick = rng.permutation(red)[:16000]; dm = np.asarray(DM[:, pick]); thr = rng.uniform(70, 230, len(pick)); on = dm > thr; first = np.where(on.any(0), on.argmax(0), NF)
for s, k0 in sorted(zip(first, pick)):
    if s >= NF - 80 or len(chips) >= 3200: continue
    chips.append((k0, s + int(rng.integers(0, 4))))
xs = {}
for k0, s in chips: xs.setdefault(s, []).append(k0)
good = []; cm = idx(mats, 'paint_red'); cp = idx(parts, 'paint_chips')
last = -1
for s, ks in sorted(xs.items()):
    x = np.asarray(X[s]); n = nrm(x, F); ks = np.array(ks); s8 = s // 8 * 8
    if s8 != last: last = s8; tr = cKDTree(np.asarray(X[s8])[::2])
    p = x[ks]; free = np.ones(len(ks), bool)
    for r in (.022, .045, .08, .13): free &= tr.query(p + n[ks] * r)[0] > .012 + .04 * r
    vel = (np.asarray(X[min(s + 1, NF - 1)])[ks] - np.asarray(X[max(s - 2, 0)])[ks]) / (T[min(s + 1, NF - 1)] - T[max(s - 2, 0)])
    for j in np.flatnonzero(free): good.append((ks[j], s, p[j], n[ks[j]], np.clip(vel[j], -.12, .12)))
good = good[:2600] if len(good) <= 2600 else [good[i] for i in rng.permutation(len(good))[:2600]]; CH = []
for k0, s, p, n, vel in good:
    z = int(rng.integers(5, 8)); an = np.sort(rng.uniform(0, 6.28, z)); r = .0012 * np.exp(rng.exponential(.55)) ; r = min(r, .007); u = np.cross(n, [.3, .5, .8]); u /= np.linalg.norm(u); w = np.cross(n, u); ra = r * rng.uniform(.55, 1.2, z); L = np.cos(an)[:, None] * ra[:, None] * [1, 0, 0] + np.sin(an)[:, None] * ra[:, None] * [0, 1, 0]; L = np.vstack([L + [0, 0, .00025], L - [0, 0, .00025]]); f = [(0, j, j + 1) for j in range(1, z - 1)] + [(z, z + j + 1, z + j) for j in range(1, z - 1)] + [k for j in range(z) for k in ((j, z + j, (j + 1) % z), ((j + 1) % z, z + j, z + (j + 1) % z))]
    sp = .012 + .085 * rng.random() ** 2; v = n * sp + .75 * vel + rng.normal(size=3) * .010; v[0] = max(v[0], -.02) + .008; CH.append((nv, 2 * z, L, np.stack([u, w, n], 1), k0, s, p, v, rng.normal(size=3), rng.uniform(.5, 5))); RV.append(V[k0] + L @ np.stack([u, w, n], 1).T); TR.append(np.array(f) + nv); TM.append(np.full(len(f), cm)); TP.append(np.full(len(f), cp)); nv += 2 * z
RV, TR, TM, TP = np.vstack(RV), np.vstack(TR), np.concatenate(TM), np.concatenate(TP); print(f'{nv} points, {len(TR)} triangles, {len(tiny)} small pieces ({sum(g[4] < NF for g in G)} fly), {len(CH)} chips, {time.time() - t0:.0f} s', flush=True)
def frame(i):
    x = np.asarray(X[i]).astype(float); n = nrm(x, F); o = np.zeros((nv, 3), np.float32); st = np.zeros(nv, np.uint8); q = x[RI] + n[RI] * RO[:, None, None]; o[:nb] = np.einsum('nk,nkc->nc', RB, q); o[:nb, 0] = np.maximum(o[:nb, 0], .0006); dm = np.asarray(DM[i]).astype(float); st[:nb] = (RB * dm[RI]).sum(1)
    for a, c, v, k, fb, ax, r, vel in G:
        j = min(i, fb); xj = x if j == i else np.asarray(X[j]).astype(float); M, p, e = rigid(V[k], xj[k])
        if i <= fb: q = (v - p) @ M.T + e; q[:, 0] += max(0, .001 - q[:, 0].min()); o[a:a + c] = q
        else:
            c0 = v.mean(0); w = (c0 - p) @ M.T + e; dt = slow(T[i]) - slow(T[fb]); u = ax / np.linalg.norm(ax); q = (v - c0) @ (spin(u, (.4 + 2 * r) * dt) @ M).T + w + vel * dt; q[:, 0] += max(0, .002 - q[:, 0].min()); q[:, 2] += max(0, .002 - q[:, 2].min()); o[a:a + c] = q
        st[a:a + c] = dm[k].mean()
    for a, c, L, B, k0, s, p, v, ax, w in CH:
        if i <= s: nn = n[k0]; u = np.cross(nn, [.3, .5, .8]); u /= np.linalg.norm(u) + 1e-9; q = L @ np.stack([u, np.cross(nn, u), nn], 1).T + x[k0]
        else: dt = slow(T[i]) - slow(T[s]); q = L @ (spin(ax / np.linalg.norm(ax), w * dt) @ B).T + p + v * dt * (1 - .06 * min(dt, 5)); q[:, 0] += max(0, .001 - q[:, 0].min()); q[:, 2] += max(0, .001 - q[:, 2].min())
        o[a:a + c] = q
    return i, o, st
if __name__ == '__main__':
    P = np.lib.format.open_memmap(OUT + '/pos.tmp', 'w+', np.float32, (NF + 1, nv, 3)); S = np.lib.format.open_memmap(OUT + '/strain.tmp', 'w+', np.uint8, (NF + 1, nv)); ch = list(range(NF)); np.random.default_rng(0).shuffle(ch)
    def work(js):
        for j in js: _, a, b = frame(j); P[j] = a; S[j] = b
    import multiprocessing as mp; ps = [mp.get_context('fork').Process(target=work, args=(ch[k::12],)) for k in range(12)]; [p.start() for p in ps]; [p.join() for p in ps]; bad = [p.exitcode for p in ps if p.exitcode]
    if bad: sys.exit(f'frames failed {bad}')
    P[NF] = P[NF - 1]; S[NF] = S[NF - 1]; T = np.r_[T, hold]
    np.savez(OUT + '/mesh.tmp.npz', rest=RV.astype(np.float32), tris=TR.astype(np.int32), mat=TM.astype(np.int32), mats=np.array(mats), part=TP.astype(np.int32), parts=np.array(parts)); np.save(OUT + '/t.tmp.npy', T)
    for a, b in (('mesh.tmp.npz', 'mesh.npz'), ('t.tmp.npy', 't.npy'), ('strain.tmp', 'strain.npy'), ('pos.tmp', 'pos.npy')): os.replace(f'{OUT}/{a}', f'{OUT}/{b}')
    if LINK: os.path.lexists(C + '.new') and os.remove(C + '.new'); os.symlink(OUT, C + '.new'); os.replace(C + '.new', C)
    r = np.abs(np.asarray(P[0]) - RV - [float(ck.D(T[0])), 0, 0]).max(1); print(f'done {time.time() - t0:.0f} s, rest error 99 % {np.percentile(r, 99) * 1000:.2f} mm, max {r.max() * 1000:.1f} mm, min X {P[:].min(0)[:, 0].min() * 1000:.1f} mm, finite {np.isfinite(P[-1]).all()}, mats {mats}')
