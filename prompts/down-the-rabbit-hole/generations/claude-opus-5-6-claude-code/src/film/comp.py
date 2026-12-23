"""Turns rendered frames (linear EXR with mist pass) into finished pictures.
bl comp.py -- <exr dir> <glow.npz> <out dir> <frames: 12,40-60x2,all> [--ext png|jpg] [--size 1920x1080] [--keep] [--nohaze]

Order: dust-laden air (noise free, computed from the lamp positions and the distance of every pixel), lens bloom, motes, exposure and
white balance, AgX, vignette, grain. Runs in Blender's own Python because it ships numpy, OpenImageIO and OpenColorIO.
"""
import sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as tl

FPS, N = tl.FPS, tl.N
S = lambda keys, sig=0.35: tl.smooth(keys, sig)

# ---------------------------------------------------------------- the grade, second by second
EV = S([(0, -0.6), (0.9, -0.2), (1.6, 0.1), (2.8, 0.8), (3.6, 1.2), (4.6, 1.25), (6.3, 1.35), (7.6, 1.6), (9.6, 1.7), (11.0, 1.7), (12.2, 1.4), (13.5, 1.35), (16.5, 1.3), (19.5, 1.3), (21.5, 1.4), (23, 1.2), (28.5, 1.2), (30.8, 1.25), (33.0, 1.3), (33.8, 1.6), (35.0, 1.75), (36.4, 1.65), (38, 1.7), (40, 1.6)])
KELVIN = S([(0, 6500), (1.1, 6150), (1.8, 5150), (2.6, 4350), (3.3, 3950), (5.2, 3850), (12, 3700), (19, 3650), (22, 3700), (29.3, 3800), (30.8, 5300), (33.0, 5200), (33.8, 3900), (40, 3850)])
HAZE = S([(0, .0040), (3, .0030), (5, .0014), (12, .0010), (14.5, .0006), (20, .0006), (22.5, .0012), (25, .0016), (30, .0022), (33, .0022), (35, .0024), (37, .0036), (40, .0040)])     # scattering per metre
FOG = {k: S(v) for k, v in dict(                                                                                                       # colour of the unlit air
    r=[(0, .55), (2.4, .35), (4.6, .010), (12, .004), (20, .003), (29, .003), (31, .002), (33, .001), (36, .002), (40, .004)],
    g=[(0, .66), (2.4, .42), (4.6, .008), (12, .0024), (20, .0018), (29, .0018), (31, .004), (33, .002), (36, .0012), (40, .0024)],
    b=[(0, .84), (2.4, .52), (4.6, .008), (12, .0014), (20, .0010), (29, .0011), (31, .009), (33, .004), (36, .0008), (40, .0013)]).items()}
BLOOM = S([(0, .10), (3, .08), (6, .055), (12, .06), (30, .08), (33, .08), (36, .08), (40, .10)])
MOTES = S([(0, .8), (3, .7), (6, .5), (12, .35), (20, .30), (22, .35), (28, .7), (33, .9), (34, .5), (35.4, .6), (35.6, 1.7), (38, 1.2), (40, .9)])
SEE = S([(0, 8), (3.4, 8), (5.0, 70), (40, 70)])      # furthest distance the haze counts: the sky has its own air already
FADE = S([(0, 1), (39.2, 1), (39.9, 0), (40, 0)]) ** 2.6      # the light leaves at the end, lamps last
FADE = FADE * 2.0 ** (-6 * np.clip((np.arange(len(FADE)) - 2372) / 24, 0, None) ** 2)      # the lamp shades are so bright that the curve above leaves them in the last picture: this takes them down to real black
SKIN = S([(0, 0), (0.7, 0), (1.3, 1), (3.0, 1), (4.4, 0), (40, 0)], .2)      # how far the orange of her hands is led back while she falls out of the daylight (see tame() in grade.py)
GRAIN, VIGNETTE = 0.0075, 0.20
LENS = 27.0 / 36.0


def quat_rot(q, v):
    w, u = q[0], np.asarray(q[1:]); return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def rays(w, h, q):
    """unit directions in world space for a w x h picture"""
    x = (np.arange(w) + 0.5) / w - 0.5; y = (0.5 - (np.arange(h) + 0.5) / h) * h / w
    X, Y = np.meshgrid(x, y); d = np.stack([X, Y, np.full_like(X, -LENS)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return quat_rot(q, d).astype(np.float32)


def shrink(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k; a = a[:h, :w]; return a.reshape(h // k, k, w // k, k, *a.shape[2:]).mean((1, 3))


def grow(a, h, w):
    """bilinear resize to h x w"""
    H, W = a.shape[:2]; y = np.clip((np.arange(h) + 0.5) * H / h - 0.5, 0, H - 1); x = np.clip((np.arange(w) + 0.5) * W / w - 0.5, 0, W - 1)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int); y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1); fy, fx = (y - y0).astype(np.float32), (x - x0).astype(np.float32)
    fy = fy.reshape(-1, *([1] * (a.ndim - 1))); fx = fx.reshape(-1, *([1] * (a.ndim - 2)))
    top = a[y0]; bot = a[y1]; r = top * (1 - fy) + bot * fy; return r[:, x0] * (1 - fx) + r[:, x1] * fx


def blur1(a, sig):
    r = max(1, int(3 * sig + 0.5)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2).astype(np.float32); k /= k.sum()
    for ax in (0, 1):
        p = [(0, 0)] * a.ndim; p[ax] = (r, r); b = np.pad(a, p, mode='edge'); c = np.zeros_like(a); n = a.shape[ax]
        for i, w in enumerate(k): c += w * (b[i:i + n] if ax == 0 else b[:, i:i + n])
        a = c
    return a


def hg(c, g): return (1 - g * g) / (4 * np.pi * np.maximum(1 + g * g - 2 * g * c, 1e-4) ** 1.5)


def airlight(dirs, dist, eye, P, E, C, sig):
    """light scattered towards the eye by the air in front of each pixel, all lamps, closed form"""
    out = np.zeros(dirs.shape, np.float32); on = E > 1e-3
    for p, e, c in zip(P[on], E[on], C[on]):
        v = p - eye; D2 = float(v @ v); t0 = dirs @ v.astype(np.float32); h2 = np.maximum(D2 - t0 * t0, 0) + 0.022 ** 2; h = np.sqrt(h2)       # the flame itself is about 2 cm
        a = (np.arctan((dist - t0) / h) + np.arctan(t0 / h)) / h
        ph = 0.55 / (4 * np.pi) + 0.45 * hg(t0 / math.sqrt(D2 + 1e-6), 0.62)                                                                    # a little stronger towards the lamp
        out += (sig * e / (4 * np.pi) * a * ph)[..., None] * c.astype(np.float32)
    return out


def motes(w, h, f, eye, q, eye0, eye1, q0, q1, dist, P, E, C, foc, vel, amount):
    """specks of dust between the lens and the scene, lit by the lamps, blurred by the lens and by motion"""
    out = np.zeros((h, w, 3), np.float32); rng = np.random.default_rng(77); n = 5200; box = 3.2
    base = rng.random((n, 3)) * box; size = rng.gamma(2.0, 0.5, n); drift = rng.normal(0, 0.035, (n, 3)); t = f / FPS
    # specks sink almost as fast as she does (they fall with the air), so they pass slowly
    sink = 0.86 * (EYE_ALL[f, 2] - EYE_ALL[0, 2])

    def where(tt, ff):
        g = 0.86 * (np.interp(ff, np.arange(N + 1), EYE_ALL[:, 2]) - EYE_ALL[0, 2]); p = base + drift * tt + np.array([0, 0, g]); c = eye; return (p - c + box / 2) % box - box / 2 + c
    p = where(t, f); qi = np.array([q[0], -q[1], -q[2], -q[3]]); v = quat_rot(qi, p - eye); z = -v[:, 2]; ok = z > 0.16
    fx = LENS * w; X = w / 2 + v[:, 0] / np.maximum(z, 1e-3) * fx; Y = h / 2 - v[:, 1] / np.maximum(z, 1e-3) * fx; ok &= (X > -20) & (X < w + 20) & (Y > -20) & (Y < h + 20)
    # screen motion over the open shutter
    rel = (where(t + 0.25 / FPS, f + 0.25) - where(t - 0.25 / FPS, f - 0.25)) - (eye1 - eye0); rel = np.where(np.abs(rel) > 1, 0, rel)
    vp = quat_rot(np.array([q1[0], -q1[1], -q1[2], -q1[3]]), p + rel / 2 - eye) - quat_rot(np.array([q0[0], -q0[1], -q0[2], -q0[3]]), p - rel / 2 - eye); MX = vp[:, 0] / np.maximum(z, .1) * fx; MY = -vp[:, 1] / np.maximum(z, .1) * fx
    i = np.nonzero(ok)[0]
    if not len(i): return out
    # light at each speck
    L = np.zeros((len(i), 3)); on = E > 1e-3
    for pp, e, c in zip(P[on], E[on], C[on]):
        d = p[i] - pp; r2 = (d * d).sum(1) + 0.01; L += (e / (4 * np.pi * r2))[:, None] * c
    if f / FPS < 5: L += np.array([.9, 1.05, 1.2]) * 5.0 * max(0, 1 - f / FPS / 5)
    aperture = 27.0 / 2.8 / 1000
    for a, k in enumerate(i):
        dd = z[k]; coc = abs(aperture * (dd - foc) / dd * 0.027 / max(foc - 0.027, .01)) / 0.036 * w / 2; r = math.hypot(max(coc, 0.45), 0.45); bright = L[a] * amount * size[k] * 2.2e-6 * (w / 2560) ** 2 / (dd * dd) * fx * fx / (2 * np.pi * r * r) / 6
        mx, my = MX[k], MY[k]; ln = math.hypot(mx, my); m = int(min(max(1, ln / max(r, .7)), 40)); ext = int(2.5 * r + 1.5)
        if r > 26: continue
        for j in range(m):
            u = (j + 0.5) / m - 0.5; x, y = X[k] + mx * u, Y[k] + my * u; x0, y0 = int(x) - ext, int(y) - ext; x1, y1 = x0 + 2 * ext + 1, y0 + 2 * ext + 1; a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
            if a0 >= a1 or b0 >= b1: continue
            gx = np.exp(-0.5 * ((np.arange(a0, a1) + .5 - x) / r) ** 2); gy = np.exp(-0.5 * ((np.arange(b0, b1) + .5 - y) / r) ** 2); see = dist[b0:b1, a0:a1] > dd
            out[b0:b1, a0:a1] += (gy[:, None] * gx[None] * see)[..., None] * (bright / m).astype(np.float32)
    return out


def bloom(img, k):
    h, w = img.shape[:2]; out = img * (1 - k); src = np.minimum(img, 400.0); lvl = src
    for s, wt in ((1.0, .34), (2.0, .24), (2.6, .18), (3.0, .13), (3.4, .11)):
        lvl = shrink(lvl, 2); b = blur1(lvl, s); out += k * wt * grow(b, h, w); lvl = b
    return out


# ---------------------------------------------------------------- white balance (Bradford)
def planck_xy(T):
    t = 1e3 / T; x = (-0.2661239 * t ** 3 - 0.2343589 * t ** 2 + 0.8776956 * t + 0.179910) if T <= 4000 else (-3.0258469 * t ** 3 + 2.1070379 * t ** 2 + 0.2226347 * t + 0.240390)
    y = (-0.9549476 * x ** 3 - 1.37418593 * x ** 2 + 2.09137015 * x - 0.16748867) if T <= 4000 else (3.0817580 * x ** 3 - 5.87338670 * x ** 2 + 3.75112997 * x - 0.37001483)
    return x, y


def wb_matrix(T):
    M = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]]); B = np.array([[.8951, .2664, -.1614], [-.7502, 1.7135, .0367], [.0389, -.0685, 1.0296]])
    x, y = planck_xy(T); src = np.array([x / y, 1, (1 - x - y) / y]); x, y = planck_xy(6500); dst = np.array([x / y, 1, (1 - x - y) / y])
    return np.linalg.inv(M) @ np.linalg.inv(B) @ np.diag((B @ dst) / (B @ src)) @ B @ M


def agx(want=None):
    import bpy, PyOpenColorIO as ocio
    cfg = ocio.Config.CreateFromFile(os.path.join(bpy.utils.system_resource('DATAFILES'), 'colormanagement', 'config.ocio'))
    lin = next(n for n in ('Linear Rec.709', 'Linear BT.709 I-D65', 'scene_linear') if cfg.getColorSpace(n)); disp = cfg.getDefaultDisplay(); views = list(cfg.getViews(disp)); looks = [l.getName() for l in cfg.getLooks()]
    v = next(x for x in views if x == 'AgX'); look = want or 'AgX - High Contrast'; assert look in looks
    t = ocio.LegacyViewingPipeline(); dv = ocio.DisplayViewTransform(src=lin, display=disp, view=v); t.setDisplayViewTransform(dv)
    if look: t.setLooksOverrideEnabled(True); t.setLooksOverride(look)
    cpu = t.getProcessor(cfg).getDefaultCPUProcessor(); print('AGX', lin, disp, v, look); return cpu


def main():
    import OpenImageIO as oiio
    argv = sys.argv[sys.argv.index('--') + 1:]; src, glow, out, spec = argv[:4]
    opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
    G = np.load(glow); P, E, C = G['P'].astype(np.float64), G['E'].astype(np.float64), G['C'].astype(np.float64); CP, CQ, FOC = G['cam_p'], G['cam_q'], G['focus']; global EYE_ALL; EYE_ALL = CP
    os.makedirs(out, exist_ok=True); ext = opt('--ext', 'png'); size = opt('--size'); cpu = agx(opt('--look')); fr = []; hz, fz, ev, bz = (float(opt(k, d)) for k, d in (('--haze', '1'), ('--fog', '1'), ('--ev', '0'), ('--bloom', '1'))); dk = float(opt('--dk', '0'))
    if spec == 'all': fr = sorted(int(x[:5]) for x in os.listdir(src) if x.endswith('.exr') and '.part' not in x)
    else:
        for part in spec.split(','):
            if part.endswith('s'): fr.append(int(round(float(part[:-1]) * FPS)))
            elif '-' in part:
                a, b = part.split('-'); st = 1
                if 'x' in b: b, st = b.split('x')
                fr += list(range(int(a), int(b) + 1, int(st)))
            else: fr.append(int(part))
    for f in fr:
        dst = f'{out}/{f:05d}.{ext}'; sp = f'{src}/{f:05d}.exr'
        if ('--keep' in argv and os.path.exists(dst)) or not os.path.exists(sp): continue
        t0 = time.time(); ib = oiio.ImageBuf(sp); names = list(ib.spec().channelnames); px = ib.get_pixels(oiio.FLOAT); g = lambda e: next(i for i, n in enumerate(names) if n.endswith(e))
        ci = [g('Combined.R'), g('Combined.G'), g('Combined.B')]; img = np.nan_to_num(px[..., ci], nan=0, posinf=400, neginf=0).clip(0, 2000).astype(np.float32); mi = [i for i, n in enumerate(names) if 'Mist' in n]
        h, w = img.shape[:2]; dist = px[..., mi[0]].astype(np.float32) * 70.0 if mi else np.full((h, w), 5.0, np.float32); eye, q = CP[f], CQ[f]
        if '--nohaze' not in argv:
            k = max(2, round(w / 640)); dlo = shrink(dist, k); dirs = rays(w, h, q) if False else rays(dlo.shape[1], dlo.shape[0], q); sig = float(HAZE[f]) * hz
            # air glow at a quarter of the size, then laid back along the edges of the full picture
            full = airlight(dirs, np.full_like(dlo, 70.0), eye, P[:, f], E[:, f], C[:, f], sig); near = airlight(dirs, dlo, eye, P[:, f], E[:, f], C[:, f], sig)
            bright = grow(near, h, w); lo2 = grow(dlo, h, w); ratio = np.clip(dist / np.maximum(lo2, .05), 0.15, 1.6)[..., None]; bright = bright * np.where(ratio < 0.75, ratio, 1.0)
            tr = np.exp(-sig * 0.85 * np.minimum(dist, 60))[..., None]; fog = np.array([FOG[c][f] for c in 'rgb'], np.float32) * fz; img = img * tr + bright + fog * (1 - np.exp(-sig * 3.0 * np.minimum(dist, 60)))[..., None]
        if MOTES[f] > 0 and '--nomotes' not in argv:
            j0, j1 = max(f - 1, 0), min(f + 1, N); mid = lambda A, a, b, s: A[f] + (A[b] - A[a]) / max(b - a, 1) * s
            e0, e1 = mid(CP, j0, j1, -.25), mid(CP, j0, j1, .25); dq = CQ[j1] * np.sign(CQ[j1] @ q) - CQ[j0] * np.sign(CQ[j0] @ q); q0 = q - dq / max(j1 - j0, 1) * .25; q1 = q + dq / max(j1 - j0, 1) * .25
            m = motes(w // 2, h // 2, f, eye, q, e0, e1, q0 / np.linalg.norm(q0), q1 / np.linalg.norm(q1), shrink(dist, 2), P[:, f], E[:, f], C[:, f], float(FOC[f]), None, float(MOTES[f])); img += grow(m, h, w)
        img = bloom(img, float(BLOOM[f]) * bz); img = img @ (wb_matrix(float(KELVIN[f]) + dk) * 2.0 ** (float(EV[f]) + ev)).T.astype(np.float32)
        yy, xx = np.meshgrid((np.arange(h) + .5 - h / 2) / (w / 2), (np.arange(w) + .5 - w / 2) / (w / 2), indexing='ij'); img *= (1 - VIGNETTE * np.clip((xx ** 2 + yy ** 2) / 1.316, 0, 1.2) ** 1.4)[..., None].astype(np.float32)
        img = np.ascontiguousarray(np.maximum(img, 0), np.float32); cpu.applyRGB(img)
        rng = np.random.default_rng(f + 9000); gr = blur1(rng.standard_normal((h, w)).astype(np.float32), 0.62) * 1.9; lum = img @ np.array([.3, .59, .11], np.float32); img += (GRAIN * gr * (0.45 + 1.1 * np.sqrt(np.clip(lum, 0, 1)) * (1.15 - np.clip(lum, 0, 1))))[..., None]
        img += (rng.random((h, w, 1), dtype=np.float32) - .5) / 255
        if size:
            W, H = map(int, size.split('x')); img = shrink(img, w // W) if w % W == 0 and w // W > 1 else grow(blur1(img, max(.01, .35 * w / W)), H, W); h, w = img.shape[:2]
        o = oiio.ImageBuf(oiio.ImageSpec(w, h, 3, oiio.UINT8)); o.set_pixels(oiio.ROI(0, w, 0, h, 0, 1, 0, 3), np.ascontiguousarray(img.clip(0, 1), np.float32)); tmp = dst.replace(f'.{ext}', f'.part.{ext}')
        if ext == 'jpg': o.specmod().attribute('Compression', 'jpeg:97')
        o.write(tmp); os.replace(tmp, dst); print(f'COMP {f} {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__': main()
