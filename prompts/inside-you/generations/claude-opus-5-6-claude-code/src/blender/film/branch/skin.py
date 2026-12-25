"""The cut edge of the crista close up: two rows of heads, upright tails, the thin line between the leaflets. python skin.py -> out/cut/lipids.png (colour), lipids_h.png (height), lipids.json (place in frame G)"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, '/root/work/insideyou/film', '/root/work/insideyou/mito', '/root/work/insideyou/mito/pylib']
import numpy as np; from scipy import ndimage as ndi; from scipy.spatial import cKDTree; from skimage.measure import find_contours; from PIL import Image
G, OUT = HERE + '/out/g', HERE + '/out/cut'; CEN = np.array([800., 60, 20]); M = json.load(open(G + '/meta.json')); h, lo, T = M['h'], np.array(M['lo']), M['t_im']; X0, Z0, W, H = -3.72, .02, 2.8, 1.7; N = 8192; px = W * 100 / N; NZ = int(round(H * 100 / px))
j = (CEN[1] - lo[1]) / h; a = int(j); w = j - a; F = np.load(G + '/inner.npy', mmap_mode='r'); s = ndi.spline_filter(np.array(F[:, a]) * (1 - w) + np.array(F[:, a + 1]) * w, 3, output=np.float32)
def grid(n, m, p): return (((np.arange(n) + .5) * p - W * 50 + X0 * 100 + CEN[0] - lo[0]) / h), (((np.arange(m) + .5) * p - H * 50 + Z0 * 100 + CEN[2] - lo[2]) / h)
def field(x, z): return ndi.map_coordinates(s, np.stack([np.repeat(x[None], len(z), 0), np.repeat(z[:, None], len(x), 1)]), order=3, prefilter=False, mode='nearest', output=np.float32) / T
P = .25; n2, m2 = int(W * 100 / P), int(H * 100 / P); C = find_contours(field(*grid(n2, m2, P)), .5); pts, tan, arc, off = [], [], [], 0.
for c in C:                                                         # c: rows z, x of the middle line, in nm
    c = (c + .5) * P; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    if L[-1] < 5: continue
    q = np.arange(0, L[-1], .12); c = np.stack([np.interp(q, L, ndi.gaussian_filter1d(c[:, i], 1.5)) for i in (0, 1)], 1); t = np.gradient(c, axis=0); pts.append(c); tan.append(t / np.linalg.norm(t, axis=1)[:, None]); arc.append(q + off); off += L[-1] + 50
pts, tan, arc = map(np.concatenate, (pts, tan, arc)); tree = cKDTree(pts); print('thickness nm', T, 'middle line nm', round(len(pts) * .12), 'pixel nm', round(px, 4))
R = np.random.default_rng(5); HEAD = np.array([(.86, .30, .08), (.74, .19, .05), (.95, .42, .14), (.76, .15, .10), (.66, .12, .07)]); TAIL = np.array([(.84, .52, .11), (.72, .42, .08), (.90, .62, .20), (.80, .70, .46), (.62, .34, .07)]); K = 40000
ih, it, br, ph = R.integers(0, 5, K), R.choice(5, K, p=[.3, .25, .2, .15, .1]), R.uniform(.72, 1.06, K), R.uniform(0, 6.28, K); up = R.normal(0, .10, K); wid = R.uniform(-.05, .05, K)
rgb = np.zeros((NZ, N, 3), np.uint8); hgt = np.zeros((NZ, N), np.uint8); x, z = grid(N, NZ, px); enc = lambda c: np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
rgb[:] = (enc(np.array([.60, .30, .08])) * 255).astype('u1')
for r in range(0, NZ, 512):
    d = field(x, z[r:r + 512]); iz, ix = np.nonzero((d > -.12) & (d < 1.12))
    if not len(iz): continue
    e = d[iz, ix]; p = np.stack([(iz + r + .5) * px, (ix + .5) * px], 1); _, k = tree.query(p, workers=8); S = arc[k] + ((p - pts[k]) * tan[k]).sum(1); side = e > .5; v = np.where(side, 1 - e, e) * T                                # v: nm from the water into the membrane
    S = S + side * 1e4 + .11 * np.sin(S * 1.13 + side) + .05 * np.sin(S * 2.9 + 2 * side); i = np.floor(S / .80).astype(int); u = (S / .80 - i - .5) * .80; i = i % K; v = v + up[i]
    hd = 1 - (u / (.42 + wid[i])) ** 2 - ((v - .42) / .50) ** 2; top = np.sqrt(np.clip(hd, 0, 1)); half = T / 2; f = (v - .85) / (half - .85); q = .20 + .035 * np.sin(v * 3.1 + ph[i]); lean = .10 * np.sin(v * 1.3 + ph[i] * 2)
    leg = np.minimum(np.abs(u - lean - q), np.abs(u - lean + q)); tl = np.sqrt(np.clip(1 - (leg / .165) ** 2, 0, 1)) * (f > -.12) * np.clip((half - .13 - v) / .22, 0, 1)
    is_h = hd > 0; hh = np.where(is_h, .55 + .45 * top, .62 * tl); c = np.where(is_h[:, None], HEAD[ih[i]] * br[i, None] * (.45 + .55 * top)[:, None], (TAIL[it[i]] * br[i, None]) * (.16 + .84 * tl ** .7)[:, None]); c = np.where(((~is_h) & (v < .62))[:, None], HEAD[ih[i]] * .30, c)
    rgb[iz + r, ix] = (np.clip(enc(np.clip(c, 0, 1)), 0, 1) * 255).astype('u1'); hgt[iz + r, ix] = (np.clip(hh, 0, 1) * 255).astype('u1')
Image.fromarray(rgb[::-1]).save(OUT + '/lipids.png', compress_level=3); Image.fromarray(hgt[::-1]).save(OUT + '/lipids_h.png', compress_level=3); json.dump(dict(x=X0, z=Z0, width=W, height=NZ * px / 100), open(OUT + '/lipids.json', 'w'))
i = int((M.get('_', 0)) or 0); q = np.argmin(np.abs(pts - [(.21 - Z0 + H / 2) * 100, (-3.75 - X0 + W / 2) * 100]).sum(1)); a, b = (pts[q] / px).astype(int); Image.fromarray(rgb[max(0, a - 300):a + 300, max(0, b - 450):b + 450][::-1]).save(HERE + '/tmp/skin.png')
