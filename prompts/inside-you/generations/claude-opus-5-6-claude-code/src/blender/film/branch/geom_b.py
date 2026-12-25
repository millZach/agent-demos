"""Mitochondrion of a Purkinje dendrite as distance fields. All lengths in nm.
   python geom.py <voxel nm> <out dir>      writes body.npy (distance to the outside, <0 inside),
   inner.npy (depth into the inner membrane from its cytosolic face), meta.json"""
import sys, os, json, time
sys.path.insert(0, '/root/work/insideyou/mito/pylib')
import numpy as np, numba as nb
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
H = float(sys.argv[1]); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
nb.set_num_threads(min(24, nb.config.NUMBA_NUM_THREADS)); rng = np.random.default_rng(41); T0 = time.time()
def say(*a): print('%5.1f s' % (time.time() - T0), *a, flush=True)
T_OM, GAP, T_IM = 7.0, 8.0, 7.0                 # Perkins 1997: 7 + 8 + 7 = 22 nm
LUM, RIM = 5.2, 8.6                             # half height of the crista lumen on the flat and at the rim
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)

# ---- axis of the tube and of its branch
main = np.array([[-20, 44, 2], [330, 74, 32], [760, 62, 44], [1180, 40, 14], [1620, 66, 0]], float)
br = np.array([[1010, 48, 30], [1035, 70, 55], [1062, 96, 84], [1090, 118, 108]], float)
def axis(c, step=4.0):
    k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; s = CubicSpline(k, c)
    t = np.linspace(0, k[-1], 4000); p = s(t); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.arange(0, L[-1], step); p = np.stack([np.interp(u, L, p[:, i]) for i in range(3)], 1)
    g = np.gradient(p, axis=0); return u, p, g / np.linalg.norm(g, axis=1)[:, None]
S1, P1, G1 = axis(main); S2, P2, G2 = axis(br); L1, L2 = S1[-1], S2[-1]
r1 = 203 + 11 * np.sin(S1 / 173 + 0.6) + 6 * np.sin(S1 / 71 + 2) - 66 * np.exp(-((S1 - 668) / 88) ** 2)
r2 = 138 + 0 * S2
pad = 262; lo = np.min(np.r_[P1, P2], 0) - pad; hi = np.max(np.r_[P1, P2], 0) + pad
dim = np.ceil((hi - lo) / H).astype(int); say('grid', dim, dim.prod() / 1e6, 'M')

# ---- noise: random values on a coarse grid, cubic between them
def basis(n, wave):
    x = np.arange(n) * H / wave + 1; i = np.floor(x).astype(int); f = x - i; M = np.zeros((n, int(np.ceil(n * H / wave)) + 5), np.float32); k = np.arange(n)
    for j, w in enumerate([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6]): np.add.at(M, (k, np.clip(i - 1 + j, 0, M.shape[1] - 1)), w)
    return M
def up(c, wave):
    """coarse grid with spacing wave nm to the full grid: cubic spline, one direction after the other"""
    a = ndi.spline_filter(c, 3, output=np.float32)
    for k in range(3): a = np.moveaxis(np.tensordot(basis(dim[k], wave)[:, :c.shape[k]], a, (1, k)), 0, k)
    return a
def cgrid(wave): return np.ceil(dim * H / wave).astype(int) + 4
def noise(wave, seed): return up(np.random.default_rng(seed).normal(size=cgrid(wave)).astype(np.float32), wave)

# ---- body, on a coarse grid because it is smooth
W = 10.0; n = cgrid(W); q = np.stack(np.meshgrid(*[(np.arange(k) - 1) * W + l for k, l in zip(n, lo)], indexing='ij'), -1).reshape(-1, 3)
def tube(P, r):
    t = cKDTree(P); d, i = t.query(q, k=6, workers=16); w = 1 / (d + 1e-3) ** 6; w /= w.sum(1)[:, None]
    return d[:, 0] - (r[i] * w).sum(1), i[:, 0]
b1, i1 = tube(P1, np.minimum(r1, 1e9)); b2, i2 = tube(P2, r2)
b = ndi.gaussian_filter(smin(b1, b2, 110).reshape(n), 1.6)            # evens out the steps between neighbouring axis points
rough = lambda wv, s: ndi.zoom(np.random.default_rng(s).normal(size=np.ceil(n * W / wv).astype(int) + 3), wv / W, order=3)[:n[0], :n[1], :n[2]]
b = b + 5.0 * rough(190, 5) + 2.6 * rough(80, 6)
# trim the round ends a little so that the tube is not a perfect capsule
body = up(b.astype(np.float32), W)
g = np.gradient(b, W); body /= up(np.clip(ndi.gaussian_filter(np.sqrt(sum(x * x for x in g)), 1), .7, 1.3).astype(np.float32), W)
say('body', 'volume um3', float((body < 0).sum() * H ** 3 / 1e9))
def pack(a, k): return np.round(a * k).astype(np.int16)          # 16 bit is enough and halves the memory
Sg = pack(up(S1[i1].reshape(n).astype(np.float32), W), 16)          # position along the main axis
n1, n2, n3, n4 = [pack(noise(a, b_), 4096) for a, b_ in ((140, 11), (70, 12), (230, 13), (45, 14))]; say('noise')

L = np.full(dim, 60, np.float32); E = np.full(dim, 60, np.float32)       # lumen distance, rim coordinate
ax = [np.arange(d, dtype=np.float32) * H + l for d, l in zip(dim, lo)]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hook
nuc = np.r_[np.c_[np.array([[70, 60, 20], [930, 70, 50]], float), [60, 60]], hook.pocket()]     # room left for two DNA nucleoids and for the view of the hook
def box(p0, p1):
    a = np.clip(((np.minimum(p0, p1) - lo) / H).astype(int), 0, dim); c = np.clip(((np.maximum(p0, p1) - lo) / H).astype(int) + 1, 0, dim)
    return tuple(slice(i, j) for i, j in zip(a, c))
@nb.njit(fastmath=True, inline='always')
def sx(a, b, k):
    h = min(max(.5 - .5 * (b - a) / k, 0.), 1.); return b + (a - b) * h + k * h * (1 - h)
@nb.njit(parallel=True, fastmath=True)
def carve(q0, q1, mode, geo, holes, P1, S0, sg, amp, gap, body, L, E, n1, n2, n3, n4, Sg, nuc, lo, h, LUM, RIM):
    """one lamella. First its middle surface w and outline e (negative inside), then the distance to its lumen."""
    X, Y, Z = q1[0]-q0[0], q1[1]-q0[1], q1[2]-q0[2]; w = np.empty((X, Y, Z), np.float32); e = np.empty((X, Y, Z), np.float32)
    c0, c1, c2, na, nb_, nc, ua, ub, uc, va, vb, vc, o1, o2, R = geo
    for x in nb.prange(X):
        px = (x+q0[0])*h+lo[0]
        for y in range(Y):
            py = (y+q0[1])*h+lo[1]
            for z in range(Z):
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; pz = k*h+lo[2]; b = body[i,j,k]
                if mode == 0:
                    a, b_, c = px-c0, py-c1, pz-c2; ww = a*na+b_*nb_+c*nc; uu = a*ua+b_*ub+c*uc-o1; vv = a*va+b_*vb+c*vc-o2
                    ee = np.sqrt(uu*uu+vv*vv)-R
                    for m in range(holes.shape[0]): ee = sx(ee, holes[m,2]-np.sqrt((uu-holes[m,0])**2+(vv-holes[m,1])**2), 10.)
                    ee = max(ee, abs(ww)-40)
                else:
                    t = Sg[i,j,k]/16/S0; m = min(max(int(t), 0), P1.shape[0]-2); t -= m
                    a, b_, c = px-(P1[m,0]*(1-t)+P1[m+1,0]*t), py-(P1[m,1]*(1-t)+P1[m+1,1]*t), pz-(P1[m,2]*(1-t)+P1[m+1,2]*t)
                    ww = a*na+b_*nb_+c*nc-o1; ee = abs(Sg[i,j,k]/16-o2)-R
                N1, N2, N3, N4 = n1[i,j,k]/4096, n2[i,j,k]/4096, n3[i,j,k]/4096, n4[i,j,k]/4096
                w[x,y,z] = ww+sg[0]*amp*N1+sg[1]*amp*.42*N2
                ee = sx(22+gap+4*N2+5*sg[2]*N3+b, ee+16*sg[3]*N2+6*N4, 30.)
                ee = sx(ee, 29+3*N4-L[i,j,k], 14.)
                for m in range(nuc.shape[0]): ee = sx(ee, nuc[m,3]-np.sqrt((px-nuc[m,0])**2+(py-nuc[m,1])**2+(pz-nuc[m,2])**2), 12.)
                e[x,y,z] = ee
    for x in nb.prange(1, X-1):
        for y in range(1, Y-1):
            for z in range(1, Z-1):
                if abs(w[x,y,z]) > 60 or e[x,y,z] > 60: continue
                a, b, c = w[x+1,y,z]-w[x-1,y,z], w[x,y+1,z]-w[x,y-1,z], w[x,y,z+1]-w[x,y,z-1]; g = np.sqrt(a*a+b*b+c*c)+1e-6; a/=g; b/=g; c/=g; ww = abs(w[x,y,z])*2*h/g
                p, q, r = e[x+1,y,z]-e[x-1,y,z], e[x,y+1,z]-e[x,y-1,z], e[x,y,z+1]-e[x,y,z-1]; t = p*a+q*b+r*c; g = np.sqrt(max(p*p+q*q+r*r-t*t, 0.))/(2*h)
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; ee = e[x,y,z]/min(max(g, .45), 3.); e1 = ee+RIM
                s = sx(ww-LUM-.9*sg[2]*n2[i,j,k]/4096, e1, 5.); d = -sx(-s, -(np.sqrt(e1*e1+ww*ww)-RIM-.6*n4[i,j,k]/4096), 6.)
                if d < L[i,j,k]: L[i,j,k] = d; E[i,j,k] = ee
def sheet(sl, mode, geo, holes, seed, amp, gap):
    sg = np.array([1., 1., *np.random.default_rng(seed).choice([-1., 1.], 2)]); q0 = np.array([s_.start for s_ in sl]); q1 = np.array([s_.stop for s_ in sl])
    carve(q0, q1, mode, tuple(float(x) for x in geo), np.array(holes, float).reshape(-1, 3), P1, 4.0, sg, float(amp), float(gap), body, L, E, n1, n2, n3, n4, Sg, nuc, lo, H, LUM, RIM)

def frame(t, tilt, az):
    a = np.cross(t, [0, 0, 1.]); a /= np.linalg.norm(a); b_ = np.cross(t, a); d = np.cos(az) * a + np.sin(az) * b_
    n_ = np.cos(tilt) * t + np.sin(tilt) * d; u = np.cos(tilt) * d - np.sin(tilt) * t; return n_, u, np.cross(n_, u)
def across(P, G, i, tilt, az, off, R, hole, seed, amp, gap, over=0):
    c = P[i] + G[i] * over; n_, u, v = frame(G[i], tilt, az); ex = 250 * np.abs(np.sin(tilt)) + 75
    ext = np.abs(n_) * ex + np.abs(u) * 345 + np.abs(v) * 345; sl = box(c - ext, c + ext)
    sheet(sl, 0, [*c, *n_, *u, *v, off[0], off[1], R], hole, seed, amp, gap)
def along(s0, half, off, ang, seed, amp, gap):
    i = int(s0 / 4); c = P1[i]; ii = slice(max(0, i - int(half / 4) - 15), i + int(half / 4) + 15); sl = box(P1[ii].min(0) - 255, P1[ii].max(0) + 255)
    n_, u, v = frame(G1[i], np.pi / 2, ang); sheet(sl, 1, [*c, *n_, *u, *v, off, s0, half], [], seed, amp, gap)

# ---- lamellae. A few run along the tube, most cut across it at uneven angles and distances.
jobs = []; ZONE = (1255, 1530)
for k, off in enumerate(np.arange(-190, 200, 47)): jobs.append(('along', 1392 + rng.uniform(-22, 22), rng.uniform(88, 135), off + rng.uniform(-4, 4), 0.55))
slow = lambda s, k: np.sin(s / 210 + k) * .6 + np.sin(s / 97 + 2.2 * k) * .4            # tilt drifts along the tube, neighbours stay nearly parallel
s = 34.0
while s < L1 - 22:
    if not ZONE[0] < s < ZONE[1]: jobs.append(('x', 1, s))
    s += rng.uniform(41, 51)
s = 120.0
while s < L2 + 95: jobs.append(('x', 2, s)); s += rng.uniform(41, 51)
@nb.njit(parallel=True, fastmath=True)
def carve2(q0, w, e, L, E, body, n1, n2, n3, n4, h, LUM, RIM):
    """a lamella given by its middle surface w and outline e; same lumen shape as in carve"""
    X, Y, Z = w.shape
    for x in nb.prange(X):
        for y in range(Y):
            for z in range(Z):
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; w[x,y,z] += 3.5*n1[i,j,k]/4096+1.2*n2[i,j,k]/4096; e[x,y,z] = sx(sx(e[x,y,z]+3.*n2[i,j,k]/4096, 44+4*n2[i,j,k]/4096+body[i,j,k], 24.), 29+3*n4[i,j,k]/4096-L[i,j,k], 14.)
    for x in nb.prange(1, X-1):
        for y in range(1, Y-1):
            for z in range(1, Z-1):
                if abs(w[x,y,z]) > 60 or e[x,y,z] > 60: continue
                a, b, c = w[x+1,y,z]-w[x-1,y,z], w[x,y+1,z]-w[x,y-1,z], w[x,y,z+1]-w[x,y,z-1]; g = np.sqrt(a*a+b*b+c*c)+1e-6; a/=g; b/=g; c/=g; ww = abs(w[x,y,z])*2*h/g
                p, q, r = e[x+1,y,z]-e[x-1,y,z], e[x,y+1,z]-e[x,y-1,z], e[x,y,z+1]-e[x,y,z-1]; t = p*a+q*b+r*c; g = np.sqrt(max(p*p+q*q+r*r-t*t, 0.))/(2*h)
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; ee = e[x,y,z]/min(max(g, .45), 3.); e1 = ee+RIM; s = sx(ww-LUM, e1, 5.); d = -sx(-s, -(np.sqrt(e1*e1+ww*ww)-RIM), 6.)
                if d < L[i,j,k]: L[i,j,k] = d; E[i,j,k] = ee
for nm in ('J', 'K'):                                                # the chosen cristae come first, the others keep their distance
    c0, c1 = hook.box(nm); sl = box(np.array(c0, float), np.array(c1, float)); q = [a[s_] for a, s_ in zip(ax, sl)]; w_, e_ = hook.sheet(nm, *np.meshgrid(*q, indexing='ij')); carve2(np.array([s_.start for s_ in sl]), w_.astype(np.float32), e_.astype(np.float32), L, E, body, n1, n2, n3, n4, H, LUM, RIM); say('chosen crista', nm)
order = rng.permutation(len(jobs)); jobs = [jobs[i] for i in order]
for k, j in enumerate(jobs):
    if j[0] == 'along': along(j[1], j[2], j[3], j[4], 100 + k, 10, 25)
    else:
        P, G, S = (P1, G1, S1) if j[1] == 1 else (P2, G2, S2); i = min(int(j[2] / 4), len(P) - 1); over = max(0, j[2] - S[-1])
        hole = [(rng.uniform(-110, 110), rng.uniform(-110, 110), rng.uniform(12, 22)) for _ in range(rng.choice([0, 0, 0, 1, 2]))]
        across(P, G, i, .30 * slow(j[2], 1.0 * j[1]) + rng.normal(0, .035), 1.2 + .9 * slow(j[2], 3.1), rng.normal(0, 40, 2) if rng.random() < .6 else rng.normal(0, 95, 2), rng.uniform(170, 290), hole, 100 + k, 10, rng.uniform(20, 31), over)
say(len(jobs), 'lamellae')
# fill what is still empty with smaller ones, away from the DNA
st = max(1, int(round(12 / H))); add = 0; Pa = np.r_[P1, P2]; Sa = np.r_[S1, S2]; Ga = np.r_[G1, G2]; tP = cKDTree(Pa)
for k in range(64):
    m = (L[::st, ::st, ::st] > 0) & (body[::st, ::st, ::st] < -22); f = ndi.distance_transform_edt(m) * st * H
    if k == 0:
        X = np.stack(np.meshgrid(*[a[::st] for a in ax], indexing='ij'), -1); far = np.min([np.linalg.norm(X - p[:3], axis=-1) - p[3] for p in nuc], 0) > 14
    f *= far; i = np.unravel_index(np.argmax(f), f.shape)
    if f[i] < 34: break
    c = X[i]; j = tP.query(c)[1]; n_, u, v = frame(Ga[j], min(abs(rng.normal(0.35, 0.35)), 1.2), rng.uniform(0, 6.28)); Pa_ = Pa.copy(); Pa_[j] = c
    far &= np.linalg.norm(X - c, axis=-1) > 30
    tl = .30 * slow(Sa[j], 1.0 + (j >= len(P1))) + rng.normal(0, .12)
    if j < len(P1) and ZONE[0] - 20 < Sa[j] < ZONE[1] + 20: tl = 1.35
    across(Pa_, Ga, j, tl, 1.2 + .9 * slow(Sa[j], 3.1), rng.normal(0, 18, 2), rng.uniform(90, 200), [], 300 + k, rng.uniform(6, 12), rng.uniform(16, 26)); add += 1
say(add, 'smaller lamellae')

# ---- tubes: every separate lamella joins the boundary through round, narrow junctions
lab, nl = ndi.label(L < 0); vol = np.bincount(lab.ravel())[1:] * H ** 3
idx = ndi.find_objects(lab); inv = lambda p: tuple(np.clip(((p - lo) / H).astype(int), 0, np.array(dim) - 1).T)
gb = lambda p: np.stack([(body[inv(p + d)] - body[inv(p - d)]) for d in np.eye(3) * 2 * H], -1)
tubes = []; dropped = 0; taken = np.zeros((0, 3))
def bez(a, b_, c, d, n=60):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b_ + 3 * (1 - t) * t ** 2 * c + t ** 3 * d
def clear(path, own, need):
    ij = inv(path); far = L[ij]; o = lab[inv(path)] == own
    # distance to other cristae: L away from our own lamella
    return far, o
Lown = {}
for c in range(1, nl + 1):
    if vol[c - 1] < 1.0e5: L[idx[c - 1]][lab[idx[c - 1]] == c] = 6; dropped += 1; continue
    sl = tuple(slice(max(0, q_.start - int(130 / H)), q_.stop + int(130 / H)) for q_ in idx[c - 1]); o0 = np.array([q_.start for q_ in sl])
    mine = lab[sl] == c; other = (L[sl] < 0) & ~mine
    dist_o = ndi.distance_transform_edt(~other[::2, ::2, ::2]) * 2 * H if other.any() else None
    pts = np.argwhere(mine & (np.abs(E[sl] + RIM) < 2.5)) + o0
    if len(pts) == 0: pts = np.argwhere(mine) + o0
    pts = pts * H + lo; pts_ = pts[hook.off_ridge(pts) > 62]; pts = pts_ if len(pts_) > 20 else pts; want = int(np.clip(round(vol[c - 1] / 1.4e5 * 0.5 + rng.uniform(0, 1.6)), 2, 6)); got = 0
    dp = -body[inv(pts)]
    for k in range(700):
        if got >= want: break
        reach = rng.uniform(15, 60) if rng.random() < 0.62 else rng.uniform(60, 190)
        i = rng.integers(len(pts)) if k > 60 else rng.choice(np.argsort(dp)[:max(40, len(pts) // 3)])
        a = pts[i]; ga = gb(a[None])[0]; ga /= np.linalg.norm(ga) + 1e-9
        tang = rng.normal(size=3); tang -= tang @ ga * ga; tang /= np.linalg.norm(tang)
        z = a + tang * reach
        for _ in range(12):                                       # move the far end onto the boundary membrane
            gz = gb(z[None])[0]; gz /= np.linalg.norm(gz) + 1e-9; z = z - gz * (body[inv(z[None])][0] + 11) * 0.8
        dd = np.linalg.norm(z - a)
        if dd > 230 or dd < 12: continue
        if len(taken) and np.min(np.linalg.norm(taken - z, axis=1)) < 52: continue
        path = bez(a, a + (ga * 0.35 + tang * 0.5) * dd * 0.45, z - gz * min(55, dd * 0.55), z)
        path[1:-1] += (np.sin(np.linspace(0, 3.14, 58))[:, None] * np.sin(np.linspace(0, rng.uniform(3, 9), 58) + rng.uniform(0, 6))[:, None] * rng.normal(size=3) * min(9, dd * .07))
        depth = -body[inv(path)]
        if (depth[:int(60 * max(0.2, 1 - 45 / dd))] < 45).sum() > 6 and dd > 70: continue
        if dist_o is not None:
            ij = np.clip(((path - lo) / H).astype(int) - o0, 0, np.array(mine.shape) - 1) // 2; ij = np.minimum(ij, np.array(dist_o.shape) - 1)
            if dist_o[tuple(ij.T)].min() < 30: continue
        if len(tubes) and min(np.min(np.linalg.norm(tubes_p[:, None] - path[None, ::4], axis=2)) for tubes_p in [np.concatenate([t_[0][::3] for t_ in tubes if t_[2] != c] or [np.full((1, 3), 1e6)])]) < 36: continue
        rad = rng.uniform(6.2, 8.2) + rng.uniform(0, 1.6) * np.sin(np.linspace(0, rng.uniform(2, 9), 60) + rng.uniform(0, 6))
        tubes.append((path, rad, c)); taken = np.r_[taken, z[None]]; got += 1
    if got == 0: L[idx[c - 1]][lab[idx[c - 1]] == c] = 6; dropped += 1
say(nl, 'lamella pieces,', dropped, 'dropped,', len(tubes), 'junction tubes')
for path, rad, c in tubes:
    sl = box(path.min(0) - 34, path.max(0) + 34); Q = np.stack(np.meshgrid(*[a[s_] for a, s_ in zip(ax, sl)], indexing='ij'), -1)
    d, i = cKDTree(path).query(Q.reshape(-1, 3), workers=8, distance_upper_bound=40); i = np.minimum(i, 59)
    d = (np.minimum(d, 40) - rad[i]).reshape(Q.shape[:3]).astype(np.float32); L[sl] = smin(L[sl], d, 7)
say('tubes in')

# ---- cytosolic face of the inner membrane: boundary with the lumens taken out, joints rounded
del E, n1, n3, Sg, lab
@nb.njit(parallel=True, fastmath=True)
def shell(F, body, L, n2, n4, g):
    for x in nb.prange(F.shape[0]):
        for y in range(F.shape[1]):
            for z in range(F.shape[2]): F[x,y,z] = sx(body[x,y,z]+g+.5*n2[x,y,z]/4096+.3*n4[x,y,z]/4096, -L[x,y,z], 9.)
F = np.empty_like(L); shell(F, body, L, n2, n4, T_OM + GAP); del L, n2, n4
lab, nl = ndi.label(F > 0)
for c in range(1, nl + 1):                                         # bubbles cut off from the outside are filled in
    if c == lab[0, 0, 0]: continue
    q_ = ndi.find_objects((lab == c).astype(np.uint8))[0]; q_ = tuple(slice(max(0, x.start - 8), x.stop + 8) for x in q_)
    k_ = ndi.distance_transform_edt(lab[q_] != c) * H < 14; F[q_][k_] = np.maximum(body[q_][k_] + T_OM + GAP, -14)      # never past the boundary itself
del lab; say('closed bubbles removed', nl - 1)
@nb.njit(parallel=True, fastmath=True)
def redist(F, h, n):
    """signed distance near the surface: cells at the surface fixed, upwind steps outside it"""
    X, Y, Z = F.shape; D = np.empty_like(F); fix = np.zeros(F.shape, np.uint8)
    for x in nb.prange(X):
        for y in range(Y):
            for z in range(Z):
                f = F[x, y, z]; v = 3 * h if f > 0 else -3 * h
                if 0 < x < X - 1 and 0 < y < Y - 1 and 0 < z < Z - 1:
                    c = (F[x-1,y,z]*f <= 0) or (F[x+1,y,z]*f <= 0) or (F[x,y-1,z]*f <= 0) or (F[x,y+1,z]*f <= 0) or (F[x,y,z-1]*f <= 0) or (F[x,y,z+1]*f <= 0)
                    if c:
                        gx = F[x+1,y,z]-F[x-1,y,z]; gy = F[x,y+1,z]-F[x,y-1,z]; gz = F[x,y,z+1]-F[x,y,z-1]
                        g = np.sqrt(gx*gx+gy*gy+gz*gz)/(2*h); v = f / max(g, .3); fix[x,y,z] = 1
                        if v > 2*h: v = 2*h
                        if v < -2*h: v = -2*h
                    else: v = 40. if f > 0 else -40.
                D[x, y, z] = v
    N = D.copy()
    for it in range(n):
        for x in nb.prange(1, X - 1):
            for y in range(1, Y - 1):
                for z in range(1, Z - 1):
                    N[x,y,z] = D[x,y,z]
                    if fix[x, y, z]: continue
                    s = 1. if F[x, y, z] > 0 else -1.
                    a = min(s*D[x-1,y,z], s*D[x+1,y,z]); b = min(s*D[x,y-1,z], s*D[x,y+1,z]); c = min(s*D[x,y,z-1], s*D[x,y,z+1])
                    if a > b: a, b = b, a
                    if b > c: b, c = c, b
                    if a > b: a, b = b, a
                    u = a + h
                    if u > b:
                        q = 2*h*h-(a-b)**2; u = .5*(a+b+np.sqrt(max(q, 0.)))
                        if u > c:
                            t = a+b+c; q = t*t-3*(a*a+b*b+c*c-h*h); u = (t+np.sqrt(max(q, 0.)))/3
                    if u < s*D[x,y,z]: N[x,y,z] = s*u
        D, N = N, D
    return D
D = redist(F, np.float32(H), int(24 / H)); del F; np.negative(D, out=D); ndi.gaussian_filter(D, 0.6, output=D); say('distance')
np.save(OUT + '/body.npy', body); np.save(OUT + '/inner.npy', D)
json.dump(dict(h=H, lo=lo.tolist(), t_om=T_OM, t_im=T_IM, axis=P1[::10].tolist(), branch=P2[::10].tolist(), tubes=len(tubes), junctions=[t_[0][-1].tolist() for t_ in tubes]), open(OUT + '/meta.json', 'w'))
m = D > T_IM; lab, nl = ndi.label(m[::2, ::2, ::2]); v = np.bincount(lab.ravel())[1:] * 8; del lab; say('matrix pieces', nl, np.sort(v)[::-1][:5] * H ** 3)
print('fractions: matrix %.2f  inner membrane %.2f  lumen+gap %.2f' % tuple(x / (body < 0).sum() for x in (m.sum(), ((D > 0) & (D <= T_IM)).sum(), ((D <= 0) & (body < -T_OM)).sum())))
# quick look: three slices
from skimage.io import imsave
def pic(a, b): return np.where(b > 0, 235, np.where(b > -T_OM, 40, np.where(a > T_IM, 150, np.where(a > 0, 40, 215)))).astype(np.uint8)
k = int((25 - lo[2]) / H); j = int((0 - lo[1]) / H)
imsave(OUT + '/slice_z.png', pic(D[:, :, k], body[:, :, k]).T[::-1]); imsave(OUT + '/slice_y.png', pic(D[:, j], body[:, j]).T[::-1])
imsave(OUT + '/slice_x.png', np.concatenate([pic(D[int((x - lo[0]) / H)], body[int((x - lo[0]) / H)]).T[::-1] for x in (120, 320, 640, 900, 1150, 1400)], 1)); say('done')
