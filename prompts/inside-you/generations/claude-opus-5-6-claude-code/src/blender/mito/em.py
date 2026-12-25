"""Thin-section electron micrograph, computed: stain summed through a real slab of the model.
   python em.py <field dir> <place dir> <prot dir> <out.png> <json {point, normal, up, width (units), thick_nm, w, h, seed}>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')
import numpy as np, numba as nb; from scipy import ndimage as ndi; from skimage.io import imsave
nb.set_num_threads(min(12, nb.config.NUMBA_NUM_THREADS)); FD, PL, PD, OUT = sys.argv[1:5]; C = json.loads(sys.argv[5]); M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); CEN = np.array([800., 60, 20]); rng = np.random.default_rng(C.get('seed', 1))
D = np.load(FD + '/inner.npy'); B = np.load(FD + '/body.npy'); W, Hh, th = C.get('w', 1600), C.get('h', 1000), C.get('thick_nm', 50); px = C['width'] * 100 / W
N = np.array(C['normal'], float); N /= np.linalg.norm(N); U = np.array(C.get('up', [0, 1, 0]), float); U -= U @ N * N; U /= np.linalg.norm(U); X = np.cross(U, N); P0 = np.array(C['point'], float) * 100 + CEN
def field(shape, s, seed): n = ndi.gaussian_filter(np.random.default_rng(seed).normal(size=shape).astype(np.float32), s, mode='wrap'); return (n / n.std()).astype(np.float32)
nz = max(6, int(th / 2.5)); dz = th / nz; T3 = [field((192, 192, 192), s, 20 + i) for i, s in enumerate((1.1, 2.3, 5.0))]          # grain in space, one cell is 2 nm
@nb.njit(parallel=True, fastmath=True)
def stain(D, B, T1, T2, T3, W, Hh, nz, px, dz, P0, X, U, N, lo, h, TO, TI):
    I = np.zeros((Hh, W), np.float32); A, Bq, Cq = D.shape
    for r in nb.prange(Hh):
        for c in range(W):
            s = 0.
            for k in range(nz):
                a = (c-W/2+.5)*px; b = (Hh/2-r-.5)*px; e = -(k+.5)*dz; x = P0[0]+a*X[0]+b*U[0]+e*N[0]; y = P0[1]+a*X[1]+b*U[1]+e*N[1]; z = P0[2]+a*X[2]+b*U[2]+e*N[2]
                fx, fy, fz = (x-lo[0])/h, (y-lo[1])/h, (z-lo[2])/h; o = not (0 <= fx < A-1.01 and 0 <= fy < Bq-1.01 and 0 <= fz < Cq-1.01)
                u, v, w = int(np.floor(x/2))%192, int(np.floor(y/2))%192, int(np.floor(z/2))%192; g1, g2, g3 = T1[u,v,w], T2[u,v,w], T3[u,v,w]
                if o: d = -99.; bb = 99.
                else:
                    i, j, l = int(fx), int(fy), int(fz); p, q, t = fx-i, fy-j, fz-l
                    f = D; d = ((f[i,j,l]*(1-t)+f[i,j,l+1]*t)*(1-q)+(f[i,j+1,l]*(1-t)+f[i,j+1,l+1]*t)*q)*(1-p)+((f[i+1,j,l]*(1-t)+f[i+1,j,l+1]*t)*(1-q)+(f[i+1,j+1,l]*(1-t)+f[i+1,j+1,l+1]*t)*q)*p
                    f = B; bb = ((f[i,j,l]*(1-t)+f[i,j,l+1]*t)*(1-q)+(f[i,j+1,l]*(1-t)+f[i,j+1,l+1]*t)*q)*(1-p)+((f[i+1,j,l]*(1-t)+f[i+1,j,l+1]*t)*(1-q)+(f[i+1,j+1,l]*(1-t)+f[i+1,j+1,l+1]*t)*q)*p
                if bb > 0: rho = .21+.085*g2+.045*g3+.05*g1
                elif bb > -TO: m = -bb; rho = 1.15-.62*np.exp(-((m-TO/2)/1.3)**2)+.12*g1
                elif d <= 0: rho = .12+.05*g2+.04*g1
                elif d < TI: rho = 1.20-.62*np.exp(-((d-TI/2)/1.3)**2)+.14*g1
                else: rho = .50+.11*g1+.13*g2+.07*g3
                s += max(rho, .02)*dz
            I[r,c] = s
    return I
I = stain(D, B, *T3, W, Hh, nz, px, dz, P0, X, U, N, lo, H, M['t_om'], M['t_im'])
def dots(name, r, w, sq=1.):
    """molecules in the slab as soft lumps"""
    a = np.load(PL + '/%s.npy' % name)[:, :3].astype(float) * 100 + CEN - P0; z = -(a @ N); k = (z > -r) & (z < th + r); a = a[k]; z = z[k]; q = np.stack([a @ X / px + W / 2, Hh / 2 - a @ U / px], 1); part = np.clip(np.minimum(z + r, th + r - z) / (2 * r), 0, 1); m = np.zeros((Hh, W), np.float32); i = np.round(q).astype(int); g = (i[:, 0] >= 0) & (i[:, 0] < W) & (i[:, 1] >= 0) & (i[:, 1] < Hh); np.add.at(m, (i[g, 1], i[g, 0]), part[g] * rng.uniform(.6, 1.3, g.sum()))
    s = r / px / 1.9; return ndi.gaussian_filter(m, s) * 2 * np.pi * s * s * w
I += dots('ribosome', 12, 15) + dots('gdh', 5, 4.0) + dots('fumarase', 4.5, 3.2) + dots('citsyn', 3.8, 2.4) + dots('pdc', 11.5, 9) + dots('hsp60', 8, 7) + dots('respirasome', 9, 5)
I += dots('cyto_a', 5.2, 6.5) + dots('cyto_b', 4, 4.0) + dots('cyto_r', 13, 26)
if C.get('cell', 1):
    # what lies around it in a dendrite, drawn for the micrograph only: microtubules along the axis and flat sacks of smooth ER
    yy, xx = np.mgrid[:Hh, :W].astype(np.float32); gx, gy = (xx - W / 2) * px, (Hh / 2 - yy) * px; Pn = lambda f: f; ij = [((P0[k] + gx * X[k] + gy * U[k] - lo[k]) / H) for k in range(3)]; bb = ndi.map_coordinates(B, ij, order=1, mode='constant', cval=400.); free = np.clip((bb - 14) / 10, 0, 1); wob = field((Hh, W), 90 / px, 31)
    for y0, sl, th0 in C.get('tubules', [(690, -.10, 1), (560, -.07, 1), (520, -.08, .8), (-560, .05, 1), (-600, .06, .9), (-655, .04, .7)]):
        d = np.abs(gy - y0 - sl * gx - 12 * np.sin(gx / 420 + y0)); fade = np.clip(.62 + .42 * field((Hh, W), 60 / px, 40 + abs(int(y0))), .1, 1); I += free * fade * th0 * (8 * np.exp(-((d - 10.5) / 3.4) ** 2) - 2.2 * np.exp(-(d / 7) ** 2))
    for x0, y0, a_, L_, w0 in C.get('sacks', [(-620, 420, .12, 330, 17), (330, 610, -.35, 210, 14), (-420, -560, .05, 420, 16), (900, -520, .3, 200, 19)]):
        c_, s_ = np.cos(a_), np.sin(a_); u_, v_ = (gx - x0) * c_ + (gy - y0) * s_, -(gx - x0) * s_ + (gy - y0) * c_ + 14 * wob; q_ = np.maximum(np.abs(u_) - L_, 0); d = np.hypot(q_, v_) - w0 * (1 + .35 * np.sin(u_ / 95 + x0)); soft = 3.4 + 4.5 * np.clip(field((Hh, W), 55 / px, 50 + abs(int(x0))), 0, 1.6); fade = np.clip(.75 + .3 * field((Hh, W), 45 / px, 60 + abs(int(x0))), .3, 1.1); d = d + 3 * field((Hh, W), 16 / px, 70 + abs(int(x0))); I += free * (72 / soft * fade * np.exp(-((d - 3) / soft) ** 2) - 3.5 * np.clip(-d / 6, 0, 1))
I = np.maximum(I, .5)
a = np.load(PL + '/atp.npy'); from scipy.spatial.transform import Rotation as Ro; h0 = a[:, :3] + Ro.from_quat(a[:, 3:7]).apply([0, 0, .105]); np.save('/tmp/_mito_atp.npy', h0) if 0 else None
z = -((h0 * 100 + CEN - P0) @ N); k = (z > 0) & (z < th); q = (h0[k] * 100 + CEN - P0); m = np.zeros((Hh, W), np.float32); i = np.round(np.stack([q @ X / px + W / 2, Hh / 2 - q @ U / px], 1)).astype(int); g = (i[:, 0] >= 0) & (i[:, 0] < W) & (i[:, 1] >= 0) & (i[:, 1] < Hh); np.add.at(m, (i[g, 1], i[g, 0]), 1); s = 4.6 / px / 1.7; I += ndi.gaussian_filter(m, s) * 2 * np.pi * s * s * 6
gr = np.load(PL + '/granule.npy')[:, :3].astype(float) * 100 + CEN - P0; yy, xx = np.mgrid[:Hh, :W]; lump = field((Hh, W), 5 / px, 77)
for t in gr:
    zz = -(t @ N); r = np.sqrt(max(0, 17.5 ** 2 - max(0, -zz, zz - th) ** 2))
    if zz < -17 or zz > th + 17 or r < 3: continue
    e = np.hypot((xx - W / 2) * px - t @ X, (Hh / 2 - yy) * px - t @ U) + 2.2 * lump; I += 48 * np.clip((r - e) / 5, 0, 1) ** .7
# stain unevenness, chromatic blur, film grain
I = ndi.gaussian_filter(I, .9 / px) * (1 + .035 * field((Hh, W), 160, 5)); T = np.exp(-I / th * 1.75); T = T + .020 * field((Hh, W), .8, 6) + .012 * field((Hh, W), 2.2, 8); lo_, hi_ = np.percentile(T, [.3, 99.7]); T = np.clip((T - lo_) / (hi_ - lo_), 0, 1) ** .92; T = .05 + .90 * T
g = (T * 255).astype(np.uint8); L = C.get('bar', 200); n = int(L / px); g[Hh - 46:Hh - 38, W - 40 - n:W - 40] = 8; imsave(OUT, g); print('picture', OUT, 'nm per pixel %.2f' % px, 'bar', L, 'nm')
