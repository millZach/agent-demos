"""The slice as a thin-section electron micrograph, in three sizes that dissolve while the camera comes closer. python em_b.py [level ...]
   Same formulas as mito/em.py: stain summed through a slab right behind the slice (y 0 to THICK), from the same fields and molecules; around it the cut twig from the film's own meshes.
   out/em/<level>.png, frame in G: x centre, z centre, width"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys, json, glob; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, '/root/work/insideyou/mito/pylib', '/root/work/insideyou/mito']
import numpy as np, numba as nb, hook; from scipy import ndimage as ndi; from PIL import Image, ImageDraw; from scipy.spatial.transform import Rotation as Ro
nb.set_num_threads(min(12, nb.config.NUMBA_NUM_THREADS)); G, PL, OUT, CUT = HERE + '/out/g', HERE + '/out/p', HERE + '/out/em', '/root/work/insideyou/film/spine/cut'; os.makedirs(OUT, exist_ok=True); M = json.load(open(G + '/meta.json')); H = M['h']; lo = np.array(M['lo']); CEN = np.array([800., 60, 20]); THICK = 24.
HK = (hook.TIP - CEN) / 100; LEVEL = dict(wide=(-1.0, .3, 24.0), mid=(HK[0] + .5, .15, 12.0), near=(HK[0] - .2, HK[2] - .2, 6.4)); W, Hh = 5600, 3150
D = np.load(G + '/inner.npy', mmap_mode='r'); B = np.load(G + '/body.npy', mmap_mode='r'); j0 = int((CEN[1] - lo[1]) / H) - 3; j1 = j0 + int(THICK / H) + 8; Ds, Bs = np.array(D[:, j0:j1]), np.array(B[:, j0:j1])
def field(shape, s, seed): n = ndi.gaussian_filter(np.random.default_rng(seed).normal(size=shape).astype(np.float32), s, mode='wrap'); return (n / n.std()).astype(np.float32)
T3 = [field((192, 192, 192), s, 20 + i) for i, s in enumerate((1.1, 2.3, 5.0))]; rng = np.random.default_rng(1)
@nb.njit(fastmath=True, inline='always')
def tri(f, x, y, z): i, j, l = int(x), int(y), int(z); p, q, t = x-i, y-j, z-l; return ((f[i,j,l]*(1-t)+f[i,j,l+1]*t)*(1-q)+(f[i,j+1,l]*(1-t)+f[i,j+1,l+1]*t)*q)*(1-p)+((f[i+1,j,l]*(1-t)+f[i+1,j,l+1]*t)*(1-q)+(f[i+1,j+1,l]*(1-t)+f[i+1,j+1,l+1]*t)*q)*p
@nb.njit(fastmath=True, inline='always')
def grain(f, x, y, z):
    x, y, z = x/2+4000, y/2+4000, z/2+4000; i, j, l = int(x), int(y), int(z); p, q, t = x-i, y-j, z-l; i%=192; j%=192; l%=192; a, b, c = (i+1)%192, (j+1)%192, (l+1)%192
    return ((f[i,j,l]*(1-t)+f[i,j,c]*t)*(1-q)+(f[i,b,l]*(1-t)+f[i,b,c]*t)*q)*(1-p)+((f[a,j,l]*(1-t)+f[a,j,c]*t)*(1-q)+(f[a,b,l]*(1-t)+f[a,b,c]*t)*q)*p
@nb.njit(parallel=True, fastmath=True)
def stain(D, B, T1, T2, T3, W, Hh, nz, px, dz, x0, y0, z0, lx, ly, lz, h, TO, TI, env, fine):
    I = np.zeros((Hh, W), np.float32); A, Bq, Cq = D.shape
    for r in nb.prange(Hh):
        for c in range(W):
            s = 0.; x = x0+(c-W/2+.5)*px; z = z0+(Hh/2-r-.5)*px; fx, fz = (x-lx)/h, (z-lz)/h; o = not (0 <= fx < A-1.01 and 0 <= fz < Cq-1.01)
            for k in range(nz):
                y = y0+(k+.5)*dz; fy = (y-ly)/h; g1 = grain(T1,x,y,z); u, v = .8*x+.6*z, .8*z-.6*x; g2 = .7*(grain(T2,x,y,z)+grain(T2,u*.87+91,y,v*.87)); g3 = .7*(grain(T3,x,y,z)+grain(T3,u*.71+47,y,v*.71)); g0 = grain(T1,x*2.6,y*.35,z*2.6)*fine; g1 = g1+g0*.9
                if o: d = -99.; bb = 99.
                else: d = tri(D, fx, fy, fz); bb = tri(B, fx, fy, fz)
                if bb > 0: rho = (.21+.050*g2+.030*g3+.05*g1) if env[r,c] == 0 else (.10+.025*g2+.02*g1)
                elif bb > -TO: m = -bb; rho = 1.15-.62*np.exp(-((m-TO/2)/1.3)**2)+.15*g1
                elif d <= 0: rho = .12+.05*g2+.04*g1
                elif d < TI: rho = 1.20-.62*np.exp(-((d-TI/2)/1.3)**2)+.14*g1
                else: rho = .50+.11*g1+.13*g2+.07*g3
                s += max(rho, .02)*dz
            I[r,c] = s
    return I
def twig(px, x0, z0):
    """what the slice shows of the twig itself: masks of its membrane, ER, microtubules, and the outside"""
    f = sorted(glob.glob(CUT + '/y_*[0-9].npz')); m = {}
    if not f: return m
    C = np.load(min(f, key=lambda p: abs(int(os.path.basename(p)[2:-4])))); k = 1 if W * Hh < 1e6 else 2; w, h = W // k, Hh // k
    for l in ('rest_membrane', 'rest_cytosol', 'rest_er_membrane', 'rest_er_lumen', 'microtubules', 'hero_membrane'):
        if l + '.v' not in C: continue
        v, t = C[l + '.v'], C[l + '.t']; depth = v[:, 1]; flat = np.abs(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])); s = flat[:, 1] > .999 * np.linalg.norm(flat, axis=1); q = t[s & (np.ptp(depth[t], axis=1) < 1e-3) & (depth[t].mean(1) < .32)]; im = Image.new('L', (w, h)); dr = ImageDraw.Draw(im); P = np.stack([(v[:, 0] * 100 - x0) / px / k + w / 2, h / 2 - (v[:, 2] * 100 - z0) / px / k], 1); hit = 0
        for a in P[q]:
            if a[:, 0].max() > 0 and a[:, 0].min() < w and a[:, 1].max() > 0 and a[:, 1].min() < h: dr.polygon([tuple(b) for b in a], fill=255, outline=255); hit += 1
        m[l] = ndi.zoom(np.asarray(im, np.float32) / 255, k, order=1)[:Hh, :W]; print('  twig', l, 'faces', hit, 'share of the picture %.3f' % m[l].mean())
    n = int(Hh / 2 - (545 - z0) / px); n = max(0, n); c = np.abs((np.arange(W) - W / 2 + .5) * px + x0) < 200                # the root of the bump goes on upwards
    for l in ('rest_membrane', 'rest_cytosol', 'rest_er_membrane', 'rest_er_lumen'):
        if l in m and 0 < n < Hh: m[l] = m[l].copy(); m[l][:n, c] = m[l][n, c]
    v = C['microtubules.v']; v = v[(v[:, 1] > -.01) & (v[:, 1] < THICK / 100)]; i = np.round(np.stack([(v[:, 0] * 100 - x0) / px + W / 2, Hh / 2 - (v[:, 2] * 100 - z0) / px], 1)).astype(int); g = (i[:, 0] >= 0) & (i[:, 0] < W) & (i[:, 1] >= 0) & (i[:, 1] < Hh); t = np.zeros((Hh, W), np.float32); np.add.at(t, (i[g, 1], i[g, 0]), 1)
    t = ndi.gaussian_filter(t, (1.1 / px, 9 / px)); m['microtubules'] = t / max(np.percentile(t[t > t.max() * .05], 90) if t.max() > 0 else 1, 1e-9); return m
def lumps(a, r, w, px, x0, z0, over=1.):
    """molecules in the slab as soft lumps; a: places in G"""
    a = a.astype(float) * 100; y = a[:, 1]; k = (y > -r) & (y < THICK + r); a, y = a[k], y[k]; q = np.round(np.stack([(a[:, 0] - x0) / px + W / 2, Hh / 2 - (a[:, 2] - z0) / px], 1)).astype(int); part = np.clip(np.minimum(y + r, THICK + r - y) / (2 * r), 0, 1) * np.random.default_rng(len(a)).uniform(.6, 1.3, len(a)); g = (q[:, 0] >= 0) & (q[:, 0] < W) & (q[:, 1] >= 0) & (q[:, 1] < Hh); m = np.zeros((Hh, W), np.float32); np.add.at(m, (q[g, 1], q[g, 0]), part[g]); s = r / px / 1.9; return ndi.gaussian_filter(m, s) * 2 * np.pi * s * s * w * THICK / 50 * over
def draw(name, norm):
    x0, z0, wide = LEVEL[name]; x0 *= 100; z0 *= 100; px = wide * 100 / W; tw = twig(px, x0, z0); env = np.zeros((Hh, W), np.uint8)
    if 'rest_membrane' in tw:                                          # outside: everything that is neither cytosol nor free tube; found from the membrane outwards
        z = (Hh / 2 - np.arange(Hh)[:, None] - .5) * px + z0; lab, n = ndi.label(~ndi.binary_dilation(tw['rest_membrane'][::4, ::4] > .4)); zz = np.abs(z[::4, 0]) > 610; out = set(np.unique(lab[zz])) - {0, lab[lab.shape[0] // 2, lab.shape[1] // 2]} if zz.any() else set(); xx = np.abs((np.arange(0, W, 4) - W / 2) * px + x0) < 150; out -= set(np.unique(lab[zz][:, xx][z[::4, 0][zz] > 0])); e = np.isin(lab, list(out)).astype(np.uint8); env[:] = np.repeat(np.repeat(e, 4, 0), 4, 1)[:Hh, :W]
    nz = 10; q = (Ds, Bs); ly = lo[1] + j0 * H; ox = lo[0]; oz = lo[2]
    if name != 'wide':                                                 # smoother membranes for the closer sizes
        a = max(0, int((x0 + CEN[0] - wide * 52 - lo[0]) / H)); b = int((x0 + CEN[0] + wide * 52 - lo[0]) / H) + 2; q = [ndi.spline_filter(f[a:b], 3, output=np.float32) for f in q]; k = 2 if name == 'mid' else 3; n = q[0].shape; g = [np.arange((s - 1) * k + 1) / k for s in n]
        def up_(f): return ndi.map_coordinates(f, np.meshgrid(*g, indexing='ij'), order=3, prefilter=False, output=np.float32, mode='nearest')
        q = [up_(f) for f in q]; ox = lo[0] + a * H; h = H / k
    else: h = H
    I = stain(*q, *T3, W, Hh, nz, px, THICK / nz, x0 + CEN[0], CEN[1], z0 + CEN[2], ox, ly, oz, h, M['t_om'], M['t_im'], env, dict(wide=.0, mid=.6, near=1.)[name]); L = lambda n: np.load(f'{PL}/{n}.npy')[:, :3]; F = lambda n, r, w: lumps(L(n), r, w, px, x0, z0)
    I += F('ribosome', 12, 15) + F('gdh', 5, 4.0) + F('fumarase', 4.5, 3.2) + F('citsyn', 3.8, 2.4) + F('pdc', 11.5, 9) + F('hsp60', 8, 7) + F('respirasome', 9, 5)
    a = np.load(PL + '/atp.npy'); R = Ro.from_quat(a[:, 3:7])
    for hgt, r, w in ((.115, 3.4, 8), (.085, 3.8, 8), (.060, 3.2, 6), (.030, 1.5, 9), (.010, 1.8, 8)): I += lumps(a[:, :3] + R.apply([0, 0, hgt]), r, w * 1.7, px, x0, z0)
    if not len(tw): I += F('cyto_a', 5.2, 6.5) + F('cyto_b', 4, 4.0)
    else:
        soft = lambda m, s: ndi.gaussian_filter(m, s / px); t = THICK
        def uneven(seed, a, b):                                          # stain that takes better here and worse there
            q = field((340, 600), 45 / 4, seed) + .8 * field((340, 600), 14 / 4, seed + 1); yy = (680 - ((Hh / 2 - np.arange(Hh)) * px + z0)) / 4; xx = (1300 + (np.arange(W) - W / 2) * px + x0) / 4; f = ndi.map_coordinates(q, np.meshgrid(yy, xx, indexing='ij'), order=1, mode='wrap', output=np.float32); return np.clip(a + b * f, .12, 1.1)          # tied to places, so that all sizes agree
        for l, k, thin in (('rest_membrane', .85, 2.2), ('rest_er_membrane', .62, 3.0)):
            if l in tw: m = tw[l]; m = np.clip(soft(m, thin) * 1.0, 0, 1) if l == 'rest_membrane' else np.clip(soft(m, thin) * 1.05 - .05, 0, 1); I += m * t * k * uneven(31 if l == 'rest_membrane' else 41, .70, .20)
        if 'rest_er_lumen' in tw: I -= soft(tw['rest_er_lumen'], 2.) * t * .10
        if 'microtubules' in tw: I += np.clip(tw['microtubules'], 0, 1.3) * t * .42 * uneven(51, .62, .38)
        r_ = np.random.default_rng(8); n = int(27 * 24 * 13.5 * THICK); a = np.c_[-1 + (r_.random(n) - .5) * 24, r_.random(n) * THICK / 100, .3 + (r_.random(n) - .5) * 13.5]; j = np.random.default_rng(9).random(n) < .2; s_ = (np.abs(a[:, 0] * 100 - x0) < wide * 51) & (np.abs(a[:, 2] * 100 - z0) < wide * 51 * Hh / W); a, j = a[s_], j[s_]; i = [np.clip(((a[:, k] * 100 + CEN[k] - lo[k]) / H).astype(int), 0, B.shape[k] - 1) for k in (0, 2)]; free = Bs[i[0], 3, i[1]] > 5
        hol = soft(tw['rest_er_lumen'] if 'rest_er_lumen' in tw else 0 * env, 1.) + (env > 0); px_ = np.clip(((a[:, 0] * 100 - x0) / px + W / 2).astype(int), 0, W - 1); py_ = np.clip((Hh / 2 - (a[:, 2] * 100 - z0) / px).astype(int), 0, Hh - 1); s_ = free & (hol[py_, px_] < .3); a, b = a[s_], j[s_]; r_ = np.random.default_rng(10); c = r_.random((90, 2)) * [24, 12] + [-13, -6]; c = np.concatenate([c[k] + np.cumsum(r_.normal(0, .19, (r_.integers(3, 9), 2)), 0) for k in range(90)]); c = np.c_[c[:, 0], r_.random(len(c)) * THICK / 100, c[:, 1]]; i = [np.clip(((c[:, k] * 100 + CEN[k] - lo[k]) / H).astype(int), 0, B.shape[k] - 1) for k in (0, 2)]; c = c[Bs[i[0], 3, i[1]] > 16]          # ribosomes, in small strings
        px_ = np.clip(((c[:, 0] * 100 - x0) / px + W / 2).astype(int), 0, W - 1); py_ = np.clip((Hh / 2 - (c[:, 2] * 100 - z0) / px).astype(int), 0, Hh - 1); c = c[(soft(hol + tw['microtubules'], 12)[py_, px_] < .12)]; I += lumps(c, 11, 26, px, x0, z0)
        I += lumps(a[b], 5.2, 7.5, px, x0, z0) + lumps(a[~b], 3.6, 4.2, px, x0, z0)
    gr = np.load(PL + '/granule.npy')[:, :3] * 100; gr = gr[np.linalg.norm(gr / 100 - (HK + [-.35, 0, -.35]), axis=1) > 3.0]; yy, xx = np.mgrid[:Hh, :W].astype(np.float32); lump = field((Hh // 2, W // 2), 2.5 / px, 77)
    for g in gr:
        r = np.sqrt(max(0, 17.5 ** 2 - max(0, -g[1], g[1] - THICK) ** 2)); cx, cz = (g[0] - x0) / px + W / 2, Hh / 2 - (g[2] - z0) / px
        if r < 3 or not (-60 < cx < W + 60 and -60 < cz < Hh + 60): continue
        e = np.hypot(xx - cx, yy - cz) * px + 2.2 * ndi.zoom(lump, 2, order=1); I += 48 * THICK / 50 * np.clip((r - e) / 5, 0, 1) ** .7
    I = np.maximum(I, .5); I = ndi.gaussian_filter(I, (.9 if name != 'near' else .7) / px); T = np.exp(-I / THICK * 1.75); norm = norm or np.percentile(T, [.3, 99.7]); T = (T - norm[0]) / (norm[1] - norm[0])
    T += .034 * field((Hh, W), .8, 6) + .022 * field((Hh, W), 1.8, 8) + .012 * field((Hh, W), 5, 9); T = .05 + .90 * np.clip(T, 0, 1) ** .92; Image.fromarray((T * 255).astype(np.uint8)).save(f'{OUT}/{name}.png', compress_level=3); print(name, 'nm per pixel %.3f' % px, 'mean %.2f' % T.mean(), flush=True); return tuple(float(x) for x in norm)
if __name__ == '__main__':
    n = None
    for k in ('wide', 'mid', 'near'):
        if k == 'wide' or len(sys.argv) < 2 or k in sys.argv[1:]: n = draw(k, n) if k == 'wide' else (draw(k, n), n)[1]
    json.dump({k: dict(x=a, z=b, width=c, height=c * Hh / W) for k, (a, b, c) in LEVEL.items()}, open(OUT + '/levels.json', 'w'))
