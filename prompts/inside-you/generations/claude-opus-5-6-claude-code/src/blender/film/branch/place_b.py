"""Where every protein sits. python place.py <field dir> <mesh dir> <prot dir> <out dir>
   Writes <name>.npy, rows x y z (100 nm, Blender z up) qx qy qz qw scale, in random order so that the first N are a fair thinner crowd."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, '/root/work/insideyou/mito/pylib']; import hook
import numpy as np, numba as nb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
nb.set_num_threads(min(12, nb.config.NUMBA_NUM_THREADS)); FD, MD, PD, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); T0 = time.time()
CEN = np.array([800.0, 60.0, 20.0]); TI, TO = M['t_im'], M['t_om']; rng = np.random.default_rng(7)
def say(*a): print('%5.1f s' % (time.time() - T0), *a, flush=True)
D = np.load(FD + '/inner.npy'); B = np.load(FD + '/body.npy')
@nb.njit(parallel=True, fastmath=True)
def tri(f, q):
    o = np.empty(q.shape[0], np.float32); X, Y, Z = f.shape
    for a in nb.prange(q.shape[0]):
        x = min(max(q[a,0], 0.), X-1.001); y = min(max(q[a,1], 0.), Y-1.001); z = min(max(q[a,2], 0.), Z-1.001); i, j, k = int(x), int(y), int(z); u, v, w = x-i, y-j, z-k
        o[a] = ((f[i,j,k]*(1-w)+f[i,j,k+1]*w)*(1-v)+(f[i,j+1,k]*(1-w)+f[i,j+1,k+1]*w)*v)*(1-u)+((f[i+1,j,k]*(1-w)+f[i+1,j,k+1]*w)*(1-v)+(f[i+1,j+1,k]*(1-w)+f[i+1,j+1,k+1]*w)*v)*u
    return o
def at(f, p): return tri(f, (np.asarray(p, np.float64) - lo) / H)
def gr(f, p, s=None):
    s = s or H; g = np.stack([at(f, p + d) - at(f, p - d) for d in np.eye(3) * s], 1); return g / (np.linalg.norm(g, axis=1)[:, None] + 1e-9)
prot = {n[:-4]: np.load(PD + '/' + n) for n in os.listdir(PD) if n.endswith('.npz') and not n.endswith(('_far.npz', '_hi.npz'))}
Zm = np.load(MD + '/hi_m.npz'); vm = Zm['v'] * 100 + CEN; nm = Zm['n']        # face of the inner membrane towards the matrix, normals into the matrix? checked below
if np.mean(at(D, vm[:5000] + nm[:5000] * 2) - at(D, vm[:5000])) < 0: nm = -nm
O = np.zeros(D.shape, np.uint8)                                              # taken cells
@nb.njit
def tryput(O, D, B, c, R, vox, lo, h, dmin, dmax, bmax, mark, force):
    """vox: cells of the molecule in nm. Places it if every cell is free and lies where it may."""
    X, Y, Z = O.shape; n = vox.shape[0]; out = 0
    for s in range(2):
        for a in range(n):
            x = c[0]+vox[a,0]*R[0,0]+vox[a,1]*R[0,1]+vox[a,2]*R[0,2]; y = c[1]+vox[a,0]*R[1,0]+vox[a,1]*R[1,1]+vox[a,2]*R[1,2]; z = c[2]+vox[a,0]*R[2,0]+vox[a,1]*R[2,1]+vox[a,2]*R[2,2]
            i = int((x-lo[0])/h+.5); j = int((y-lo[1])/h+.5); k = int((z-lo[2])/h+.5)
            if i < 0 or j < 0 or k < 0 or i >= X or j >= Y or k >= Z: return False
            if s == 0:
                if O[i,j,k]: return False
                if not force and (D[i,j,k] < dmin or D[i,j,k] > dmax or B[i,j,k] > bmax): return False
            else: O[i,j,k] = mark
    return True
@nb.njit
def fill(O, D, B, pts, RR, vox, lo, h, dmin, dmax, bmax, mark, want):
    ok = np.zeros(len(pts), np.bool_); got = 0
    for i in range(len(pts)):
        if got >= want: break
        if tryput(O, D, B, pts[i], RR[i], vox, lo, h, dmin, dmax, bmax, mark, False): ok[i] = True; got += 1
    return ok
@nb.njit
def erase(O, c, R, vox, lo, h, mark):
    for a in range(vox.shape[0]):
        p = c + R @ vox[a]; i = int((p[0]-lo[0])/h+.5); j = int((p[1]-lo[1])/h+.5); k = int((p[2]-lo[2])/h+.5)
        if O[i,j,k] == mark: O[i,j,k] = 0
@nb.njit
def mark9(O, c, R, vox, lo, h):
    for a in range(vox.shape[0]):
        p = c + R @ vox[a]; O[int((p[0]-lo[0])/h+.5), int((p[1]-lo[1])/h+.5), int((p[2]-lo[2])/h+.5)] = 1
rows = {}
def keep(name, p, R, s=1.0):
    q = Ro.from_matrix(R).as_quat(); a = np.c_[(p - CEN) / 100, q, np.full(len(p), s)].astype(np.float32); a = a[rng.permutation(len(a))]; rows[name] = a; np.save(OUT + '/%s.npy' % name, a); say(name, len(a))
def basis(z, x):
    x = x - np.einsum('ij,ij->i', x, z)[:, None] * z; x /= np.linalg.norm(x, axis=1)[:, None] + 1e-9; return np.stack([x, np.cross(z, x), z], 2)

# ---- curvature of the membrane face: how far the normal turns over 5 nm
def bend(p, n):
    a = np.cross(n, [0.31, 0.22, 0.93]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(n, a); e = 4.0
    da = (gr(D, p + e * a, 4) - gr(D, p - e * a, 4)) / (2 * e); db = (gr(D, p + e * b, 4) - gr(D, p - e * b, 4)) / (2 * e)
    xx, yy, xy = np.einsum('ij,ij->i', da, a), np.einsum('ij,ij->i', db, b), (np.einsum('ij,ij->i', da, b) + np.einsum('ij,ij->i', db, a)) / 2
    t = np.sqrt(((xx - yy) / 2) ** 2 + xy ** 2); k1 = (xx + yy) / 2 + t; k2 = (xx + yy) / 2 - t; th = .5 * np.arctan2(2 * xy, xx - yy)
    return k1, k2, np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
# matrix lies on the +n side; a rim bulges into the matrix, so its normals fan out: k1 > 0
pick = rng.permutation(len(vm))[:min(len(vm), 400000)]; p, n = vm[pick], gr(D, vm[pick], 3); k1, k2, e1 = bend(p, n); deep = -at(B, p); say('curvature', np.percentile(k1, [5, 50, 95]).round(3))

# ---- ATP synthase: dimers walked along the crista rims
def snap(q, it=3):
    for _ in range(it): q = q - (at(D, q) - TI)[:, None] * gr(D, q, 2)
    return q
def side(q, n0, e, ang=0.72):
    """walk over the rim from q in direction e until the normal has turned by ang; returns point and normal"""
    x = q.copy(); done = np.zeros(len(q), bool); out = q.copy(); dirv = e.copy()
    for _ in range(16):
        nn = gr(D, x, 2.5); dirv = dirv - np.einsum('ij,ij->i', dirv, nn)[:, None] * nn; dirv /= np.linalg.norm(dirv, axis=1)[:, None] + 1e-9; x = snap(x + dirv * 1.6, 1); nn = gr(D, x, 2.5)
        t = (np.einsum('ij,ij->i', nn, n0) < np.cos(ang)) & ~done; out[t] = x[t]; done |= t
    return out, gr(D, out, 2.5), done
def crest(q):
    """move to the middle of the rim: half way between the places where the normal has turned equally far on both sides"""
    for _ in range(3):
        n0 = gr(D, q, 2.5); k1, k2, e = bend(q, n0); a, _, da = side(q, n0, e, .6); b, _, db = side(q, n0, -e, .6); ok = da & db; q = np.where(ok[:, None], snap((a + b) / 2 + n0 * 2), q)
    return q, ok
cand = p[(k1 > 1 / 24) & (k1 < 1 / 6) & (k2 > -1 / 45) & (deep > 34)]; say('rim points', len(cand)); cand = cand[rng.permutation(len(cand))[:70000]]
q, ok = crest(cand); q = q[ok]; n0 = gr(D, q, 2.5); k1, k2, e = bend(q, n0); g = (k1 > 1 / 26) & (k2 > -1 / 45); q, n0, e = q[g], n0[g], e[g]; along = np.cross(n0, e); say('on the crest', len(q))
PITCH = 13.0
def fixed():
    """the pairs we look at: evenly along the edge of the hook, the first one just behind the slice"""
    global HK
    c, d = hook.ridge(.7, 13.4, 17); c = snap(c, 6); c, ok = crest(c)
    for _ in range(4): c = c + (hook.ridge(.7, 13.4, 17)[0] - c)[:, 1:2] * d / d[:, 1:2]; c = snap(c, 4)
    nn = gr(D, c, 2.5); e = np.cross(d, nn); e /= np.linalg.norm(e, axis=1)[:, None]; e = np.where((e[:, 0] < 0)[:, None], -e, e); a, na, da = side(c, nn, e, .76); b, nb_, db = side(c, nn, -e, .76); 
    for x, k in ((a, na), (b, nb_)): x[0, 1] = CEN[1] + .7; k[0, 1] = 0; k[0] /= np.linalg.norm(k[0])          # the slice opens the first pair along its shafts
    say('chosen pairs', len(c), 'usable', (da & db).sum()); return a, na, b, nb_, e, da & db
FX = fixed(); near_h = lambda x: hook.off_ridge(x, 'J') < 30
tr = cKDTree(q); free = ~near_h(q); chain = []
for s in rng.permutation(len(q)):
    if not free[s]: continue
    for sg in (1, -1):
        c = s; dr = along[s] * sg
        if sg == 1: chain.append((s, along[s]))
        while True:
            t = q[c] + dr * PITCH; j = tr.query_ball_point(t, 5.0); j = [x for x in j if free[x] and abs(np.dot(along[x], dr)) > .55]
            if not j: break
            j = j[int(np.argmin(np.linalg.norm(q[j] - t, axis=1)))]; nd = along[j] if along[j] @ dr > 0 else -along[j]
            free[tr.query_ball_point(q[c], PITCH * .8)] = False
            if not free[j]: break
            chain.append((j, nd)); c = j; dr = nd
        free[tr.query_ball_point(q[c], PITCH * .8)] = False
ci = np.array([c[0] for c in chain]); cd = np.array([c[1] for c in chain]); cc_, nn, ee = q[ci], n0[ci], np.cross(cd, n0[ci]); a, na, da = side(cc_, nn, ee, .76); b, nb_, db = side(cc_, nn, -ee, .76); ok = da & db; say('dimer sites', len(ci), 'usable', ok.sum())
a, na, b, nb_, ee = [np.r_[f[FX[5]], x[ok]] for f, x in zip(FX[:5], (a, na, b, nb_, ee))]; NF = int(FX[5].sum()); vx = np.concatenate([prot['atp_stator']['vox'], prot['atp_rotor']['vox']]).astype(np.float64); vx = vx[vx[:, 2] > 1.5]
RA, RB = basis(na, ee), basis(nb_, -ee); sel = np.zeros(len(a), bool)
for i in range(len(a)):
    za = tryput(O, D, B, a[i], RA[i], vx * [.6, .6, 1], lo, H, TI, 1e9, 0., 9, False)
    if za:
        zb = tryput(O, D, B, b[i], RB[i], vx * [.6, .6, 1], lo, H, TI, 1e9, 0., 1, False); sel[i] = zb
        if not zb: erase(O, a[i], RA[i], vx * [.6, .6, 1], lo, H, 9)          # no partner: give the room back
        else:
            tryput(O, D, B, a[i], RA[i], vx * [.6, .6, 1], lo, H, 0., 0., 0., 1, True) if 0 else mark9(O, a[i], RA[i], vx * [.6, .6, 1], lo, H)
say('chosen pairs placed', sel[:NF]); np.save(OUT + '/hero.npy', np.stack([np.c_[(a[:NF] - CEN) / 100, Ro.from_matrix(RA[:NF]).as_quat()], np.c_[(b[:NF] - CEN) / 100, Ro.from_matrix(RB[:NF]).as_quat()]], 1)[sel[:NF]])
P_ = np.stack([a[sel], b[sel]], 1).reshape(-1, 3); R_ = np.stack([RA[sel], RB[sel]], 1).reshape(-1, 3, 3); keep('atp', P_, R_)
near = np.sort(np.linalg.norm(a[sel][:, None] - a[sel][None], axis=2), 1)[:, 1] if sel.sum() < 6000 else [0]; hd = np.einsum('ij,ij->i', na[sel], nb_[sel]); say('dimer spacing nm', np.median(near).round(1), 'angle deg', np.degrees(np.arccos(hd)).mean().round(0))

# ---- respiratory chain on the flat sides, and complex II between
flat = (np.abs(k1_ := bend(p, n)[0]) < 1 / 55) & (deep > 30); pf, nf = p[flat], n[flat]
def onface(name, pts, nrm, want, zcut=None):
    v = prot[name]['vox'].astype(np.float64); up_ = v[v[:, 2] > 1]; dn = v[v[:, 2] < -TI - 1]; R = basis(nrm, rng.normal(size=nrm.shape)); g = []
    for i in range(len(pts)):
        if len(g) >= want: break
        if not tryput(O, D, B, pts[i], R[i], up_, lo, H, TI - 1.5, 1e9, 0., 0, False): continue
        if len(dn) and not tryput(O, D, B, pts[i], R[i], dn, lo, H, -99., 1.5, 0., 0, False): continue
        tryput(O, D, B, pts[i], R[i], up_, lo, H, 0., 0., 0., 2, True); tryput(O, D, B, pts[i], R[i], dn, lo, H, 0., 0., 0., 2, True); g.append(i)
    keep(name, pts[g], R[g])
o_ = rng.permutation(len(pf)); onface('respirasome', pf[o_], nf[o_], 1500); o_ = rng.permutation(len(pf)); onface('complex2', pf[o_], nf[o_], 900)

# ---- DNA, granules, then the matrix crowd from large to small
nuc = np.array([[70, 60, 20], [930, 70, 50]], float)
z = np.stack(np.meshgrid(*[np.arange(-13, 14)] * 3, indexing='ij'), -1).reshape(-1, 3) * 4.0; z = z[np.linalg.norm(z / [54, 47, 45], axis=1) < 1]
NR = Ro.random(2, random_state=5).as_matrix()
for c, R in zip(nuc, NR): tryput(O, D, B, c, R, z, lo, H, 0., 0., 0., 3, True)
keep('nucleoid', nuc, NR)
X = np.argwhere(D[::3, ::3, ::3] > TI + 1) * 3; X = X[rng.permutation(len(X))]; say('matrix volume um3', ((D > TI).sum() * H ** 3 / 1e9).round(4)); cur = [0]
def matrix(name, want, tries, margin=0.6, vox=None, dmin=None, dmax=1e9):
    v = prot[name]['vox'].astype(np.float64) if vox is None else vox; i = (np.arange(tries) + cur[0]) % len(X); cur[0] += tries
    P = X[i] * H + lo + rng.uniform(-1.5, 1.5, (tries, 3)) * H; R = Ro.random(tries, random_state=len(name) + cur[0] % 1000).as_matrix(); ok = fill(O, D, B, P, R, v, lo, H, TI + margin if dmin is None else dmin, dmax, 0., 4, want); keep(name, P[ok], R[ok]); return ok.sum()
s_ = z[np.linalg.norm(z, axis=1) < 19]; matrix('granule', 30, 60000, 2, s_)
# most ribosomes sit on the inner membrane, their large part towards it
rp = np.concatenate([p[deep > 20], p[deep > 20]]); rn = np.concatenate([n[deep > 20]] * 2); o_ = rng.permutation(len(rp))[:60000]; vr = prot['ribosome']['vox'].astype(np.float64); R = basis(rn[o_], rng.normal(size=(len(o_), 3))); c = rp[o_] + rn[o_] * 12.6
ok = fill(O, D, B, c, R, vr, lo, H, TI, 1e9, 0., 5, 95); keep('ribosome', c[ok], R[ok])
for nme, want, tr_ in (('pdc', 110, 60000), ('hsp60', 420, 90000), ('gdh', 7000, 400000), ('fumarase', 7000, 500000), ('citsyn', 13000, 700000), ('aconitase', 20000, 1500000), ('mdh', 40000, 3000000)): matrix(nme, want, tr_)
X = np.argwhere((D[::2, ::2, ::2] < -1.5) & (B[::2, ::2, ::2] < -TO - 1.5)) * 2; X = X[rng.permutation(len(X))]; matrix('cytc', 9000, 250000, dmin=-1e9, dmax=-1.2)
# ---- outer membrane: pores and import channels
Zo = np.load(MD + '/hi_om_out.npz'); vo = Zo['v'] * 100 + CEN; no = -gr(B, vo, 4) * -1; o_ = rng.permutation(len(vo)); vo, no = vo[o_], no[o_]; O2 = np.zeros(1); tk = np.zeros((0, 3))
def spread(want, d, taken, dt):
    g = []; c = {}
    for i in range(len(vo)):
        if len(g) >= want: break
        k = tuple((vo[i] // d).astype(int)); bad = False
        for x in range(-1, 2):
            for y in range(-1, 2):
                for w in range(-1, 2):
                    for t in c.get((k[0] + x, k[1] + y, k[2] + w), ()):
                        if np.linalg.norm(t - vo[i]) < d: bad = True
        if bad or (len(taken) and np.min(np.linalg.norm(taken - vo[i], axis=1)) < dt): continue
        c.setdefault(k, []).append(vo[i]); g.append(i)
    return np.array(g)
g = spread(900, 17, tk, 0); tk = vo[g]; keep('tom', vo[g], basis(no[g], rng.normal(size=(len(g), 3))))
# pores gather in patches
w = ndi.gaussian_filter(rng.normal(size=(40, 24, 24)), 1.2); sc = ndi.map_coordinates(w, ((vo - lo) / 45).T, order=1, mode='wrap'); m = sc > np.percentile(sc, 30); vo, no = vo[m], no[m]; g = spread(12000, 6.0, tk, 8.5); keep('vdac', vo[g], basis(no[g], rng.normal(size=(len(g), 3))))
# proteins of the cytosol: loosely around it (micrograph) and resting on the outer membrane (Blender pictures). Not in the browser files.
q = rng.uniform(lo - 150, lo + np.array(B.shape) * H + 150, (2600000, 3)); g = ((q - lo) / H); ins = np.all((g > 1) & (g < np.array(B.shape) - 2), 1); d_ = np.full(len(q), 300., np.float32); d_[ins] = at(B, q[ins])
for nme, a_, b_, cnt in (('cyto_a', 9, 420, 26000), ('cyto_b', 7, 420, 60000), ('cyto_r', 17, 420, 1500)): i = np.flatnonzero((d_ > a_) & (d_ < b_)); i = rng.choice(i, min(cnt, len(i)), replace=False); keep(nme, q[i], Ro.random(len(i), random_state=3).as_matrix())
vo, no = Zo['v'][o_] * 100 + CEN, Zo['n'][o_]; tk = rows['tom'][:, :3] * 100 + CEN
for nme, cnt, gap_, hgt in (('near_a', 1500, 12, 6.0), ('near_b', 5200, 7.5, 3.4)): g = spread(cnt, gap_, tk, 11); keep(nme, vo[g] + no[g] * hgt, Ro.random(len(g), random_state=4).as_matrix()); tk = np.r_[tk, vo[g]] if nme == 'near_a' else tk
vol = sum(len(rows[k]) * float(prot[k]['vol']) for k in ('ribosome', 'pdc', 'hsp60', 'gdh', 'fumarase', 'citsyn', 'aconitase', 'mdh')); say('protein share of the matrix %.3f' % (vol / ((D > TI).sum() * H ** 3)), 'cells taken %.3f' % ((O[D > TI] > 0).mean()), 'all', sum(map(len, rows.values())))
json.dump({k: len(v) for k, v in rows.items()}, open(OUT + '/counts.json', 'w'))
