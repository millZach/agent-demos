"""Finishes moving pictures: the same air, sky, stars and film tones as comp.py gives the first still, picture after picture, with grain that is new in each.
python filmcomp.py <movement> [from=1] [to=..] [dir=out/film_<movement>] [stop=540] [keep=1]     reads e_0001.exr ..., writes p_0001.png ...; keep=0 removes each .exr once its picture is written"""
import glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, OpenEXR, warp as wp
from layout import *
from land import *
from sky import sky, ss

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); t0 = time.time(); B = f'{DATA}/film_{tag}'; OUT_ = kv.get('dir', f'{OUT}/film_{tag}'); SHOOT = np.load(f'{B}/film.npz'); LIT, SHADE = wp.vec3(1.18, .76, .42), wp.vec3(.25, .27, .34); SUN = sun_dir(); many = ThreadPoolExecutor(12)


def rows(f, *a):
    """Work on a picture in strips, many at once."""
    H = len(a[0]); cut = np.linspace(0, H, 25).astype(int); return np.concatenate(list(many.map(lambda q: f(*(v[q[0]:q[1]] for v in a)), zip(cut[:-1], cut[1:]))))


def shadow_top(n):
    """Up to which height a spot lies in the shadow of the mountains towards the sun."""
    x0, y0, d, nx, ny = grid(n); z = np.load(f'{DATA}/{n}.npy').astype(np.float32); a = SUN[:2] / np.linalg.norm(SUN[:2]); t = SUN[2] / np.linalg.norm(SUN[:2]); k = 1.
    while k * d < 14000: M = np.float32([[1, 0, a[0] * k], [0, 1, a[1] * k]]); z = np.maximum(z, cv2.warpAffine(z, M, (nx, ny), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=-1e4) - k * d * t); k *= 2
    return z


def pack(n, a, step=1): L = Lev(); x0, y0, d, *_ = grid(n); L.h = wp.array(np.ascontiguousarray(a, np.float32), dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d * step, 1; return L


@wp.struct
class Air:
    s0: Lev
    s1: Lev
    m0: Lev
    m1: Lev
    m2: Lev
    m3: Lev
    m4: Lev
    f0: Lev
    f3: Lev


@wp.func
def hash3(i: int, j: int, k: int):
    n = i * 374761393 + j * 668265263 + k * 1440662683; n = (n ^ (n >> 13)) * 1274126177; return float((n ^ (n >> 16)) & 0xffff) / 65535.


@wp.func
def puff(p: wp.vec3):
    i = int(wp.floor(p[0])); j = int(wp.floor(p[1])); k = int(wp.floor(p[2])); a = wp.vec3(p[0] - float(i), p[1] - float(j), p[2] - float(k)); u = wp.vec3(a[0] * a[0] * (3. - 2. * a[0]), a[1] * a[1] * (3. - 2. * a[1]), a[2] * a[2] * (3. - 2. * a[2])); s = float(0.)
    for q in range(8):
        x = q & 1; y = (q >> 1) & 1; z = q >> 2
        s = s + hash3(i + x, j + y, k + z) * (u[0] if x == 1 else 1. - u[0]) * (u[1] if y == 1 else 1. - u[1]) * (u[2] if z == 1 else 1. - u[2])
    return s


@wp.kernel
def march(o: wp.array2d(dtype=wp.vec4), D: wp.array2d(dtype=wp.vec3), dist: wp.array2d(dtype=float), eye: wp.vec3, L: Land, a: Air, sun: wp.vec3, dens: float, mist: float, n: int, cl: wp.vec3, cs: wp.vec3):
    j, i = wp.tid(); q = D[j, i]; T = float(1.); C = wp.vec3(0., 0., 0.); tm = wp.min(dist[j, i], 90000.); mu = wp.dot(q, sun); g = .55; ph = .32 + .68 * (1. - g * g) / wp.pow(1. + g * g - 2. * g * mu, 1.5) * .5; t0 = float(0.)
    for s in range(n):
        w = (float(s) + 1.) / float(n); t1 = tm * w * w; dt = t1 - t0; t = .5 * (t0 + t1); t0 = t1; p = eye + q * t
        inm = inside(a.m0, p[0], p[1]) > .5; gz = height(L, p[0], p[1]); up = wp.max(p[2] - gz, 0.)
        rho = dens * wp.exp(-wp.max(p[2] + 60., 0.) / 950.)
        if mist > 0. and up < 260. and t < 16000.: v = puff(p * (1. / 260.)) * .6 + puff(p * (1. / 95.)) * .4; rho = rho + mist * dens * wp.smoothstep(.46, .78, v) * wp.exp(-up / 38.) * wp.smoothstep(170., -40., p[2])
        if inm:
            sh = bil(a.s0, p[0], p[1]); b = up * .30; m = float(0.)
            if b < 30.: m = wp.lerp(bil(a.m0, p[0], p[1]), bil(a.m1, p[0], p[1]), b / 30.)
            elif b < 110.: m = wp.lerp(bil(a.m1, p[0], p[1]), bil(a.m2, p[0], p[1]), (b - 30.) / 80.)
            elif b < 420.: m = wp.lerp(bil(a.m2, p[0], p[1]), bil(a.m3, p[0], p[1]), (b - 110.) / 310.)
            else: m = wp.lerp(bil(a.m3, p[0], p[1]), bil(a.m4, p[0], p[1]), wp.clamp((b - 420.) / 1000., 0., 1.))
        else: sh = bil(a.s1, p[0], p[1]); m = wp.lerp(bil(a.f0, p[0], p[1]), bil(a.f3, p[0], p[1]), wp.clamp(up / 900., 0., 1.))
        lit = wp.smoothstep(-25., 45., p[2] - sh)
        J = (cl * (lit * ph) + cs) * m + wp.vec3(.017, .027, .054) * (1. - m); k = wp.exp(-rho * dt); C = C + J * (T * (1. - k)); T = T * k
    o[j, i] = wp.vec4(C[0], C[1], C[2], T)


r_ = np.random.default_rng(8); STAR = r_.normal(size=(90000, 3)); STAR /= np.linalg.norm(STAR, axis=1, keepdims=True); BRIGHT = np.minimum(r_.random(90000)**(-1 / 1.45), 70.); KELVIN = r_.random(90000); TINT = np.where(KELVIN[:, None] < .9, np.array([1., .80, .62]) * (1 - KELVIN[:, None]) + np.array([.70, .82, 1.15]) * KELVIN[:, None], np.array([.62, .76, 1.2]))


def stars(H, W, r, u, f, tx, ty, R=5, path=()):
    """The stars of the first still, at their places for this look of the camera. path: the looks (r, u, f) while the shutter is open: when the camera turns, a star smears just as far as the hills do. As sharp points they stuttered across the sky."""
    s = np.zeros((H, W, 3), np.float32); size = max(.5, .62 * W / 2560); looks = list(path) or [(r, u, f)]
    for r, u, f in looks:
        z = STAR @ f; k = z > .05; X, Y = ((STAR[k] @ r) / z[k] / tx + 1) / 2 * W, (1 - (STAR[k] @ u) / z[k] / ty) / 2 * H; b, c = BRIGHT[k] / len(looks)**.8, TINT[k]; ok = (X > R) & (X < W - R) & (Y > R) & (Y < H - R); X, Y, b, c = X[ok], Y[ok], b[ok], c[ok]; i, j = X.astype(int), Y.astype(int)
        for dy in range(-3, 4):
            for dx in range(-3, 4): w = np.exp(-((i + dx + .5 - X)**2 + (j + dy + .5 - Y)**2) / (2 * size**2)) * b * .038; np.add.at(s, (j + dy, i + dx), (w[:, None] * c).astype(np.float32))
    return s


def turning(cam_at, t, W, tx, ty, shutter=.5 / float(os.environ.get('FPS', 30)), step=.9):
    """The looks of the camera while the shutter is open, one for every pixel or so that a star runs."""
    a, b = (cam_axes(cam_at(t + q * shutter / 2)) for q in (-1, 1)); far = 0.
    for x, y in ((0., .3), (-.7, .3), (.7, .3)): d = a[2] + a[0] * x * tx + a[1] * y * ty; z = d @ b[2]; far = max(far, float(np.hypot((d @ b[0] / z / tx - x) * W / 2, (d @ b[1] / z / ty - y) * W * 9 / 32)))
    n = max(1, int(np.ceil(far / step))); return () if n < 2 else [cam_axes(cam_at(t + ((i + .5) / n - .5) * shutter)) for i in range(n)]


def aces(x, power=1., sat=1.10):
    """The curve of cinema film (Hill's fit): keeps the warmth of late light in the bright parts."""
    A_ = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]], np.float32); B_ = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]], np.float32)
    v = np.maximum(x, 0) @ A_.T; v = (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081); v = np.clip(v @ B_.T, 0, 1); l = v @ np.array([.2126, .7152, .0722], np.float32); v = np.clip(l[..., None] + sat * (v - l[..., None]), 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055)**power


L = land(dev); a = Air(); a.s0, a.s1 = pack('mid', shadow_top('mid')), pack('far', shadow_top('far')); far = np.load(f'{B}/day_far.npy').astype(np.float32); a.f0, a.f3 = pack('far', far), pack('far', cv2.GaussianBlur(far, (0, 0), 420 / 60.)); STEP = 2; print(f'ready {time.time()-t0:.1f} s', flush=True)


def read(k):
    ch = {n: v for q in OpenEXR.File(f'{OUT_}/e_{k:04d}.exr', separate_channels=True).parts for n, v in q.channels.items()}; find = lambda end: next(ch[n].pixels for n in ch if n.endswith(end)).astype(np.float32); aov = lambda k_: next(ch[n].pixels for n in ch if k_ in n.split('.')).astype(np.float32); return find('Combined.A'), np.dstack([find('Combined.' + c) for c in 'RGB']), np.where((h := aov('hit')) > .01, aov('far') / np.maximum(h, .01) * 1e5, 1.6e5).astype(np.float32)


def finish(k, A, rgb, away):
    H, W = A.shape; i = k - 1; c = dict(pos=SHOOT['pos'][i], yaw=float(SHOOT['yaw'][i]), pitch=float(SHOOT['pitch'][i])); r, u, f = cam_axes(c); tx = 18 / float(SHOOT['lens']); ty = tx * 9 / 16; U, V = np.meshgrid(((np.arange(W) + .5) / W * 2 - 1).astype(np.float32), (1 - (np.arange(H) + .5) / H * 2).astype(np.float32))
    D = f.astype(np.float32) + U[..., None] * (tx * r).astype(np.float32) + V[..., None] * (ty * u).astype(np.float32); dl = np.linalg.norm(D, axis=2); dist = np.minimum(away, 1.6e5).astype(np.float32); D = D / dl[..., None]
    m = cv2.imread(f'{B}/mid_{k:04d}.png', 0)[::-1].astype(np.float32) / 255; a.m0, a.m1, a.m2, a.m3, a.m4 = (pack('mid', q, STEP) for q in [m] + [cv2.GaussianBlur(m, (0, 0), max(.6, s / (9. * STEP))) for s in (30, 110, 420, 1500)])
    o = wp.zeros((H, W), dtype=wp.vec4, device=dev); wp.launch(march, (H, W), [o, wp.array(D, dtype=wp.vec3, device=dev), wp.array(dist, dtype=float, device=dev), wp.vec3(*c['pos']), L, a, wp.vec3(*SUN), g('haze', 1.) * 3.2e-5, g('mist', 5.), 110, LIT, SHADE], device=dev); o = o.numpy(); air, T = o[..., :3], np.clip(o[..., 3:], 0, 1)
    bg = rows(lambda d: sky(d.astype(np.float64)).astype(np.float32), D); lum = bg @ np.float32([.21, .72, .07]); bg = bg + stars(H, W, r, u, f, tx, ty) * ss(D[..., 2], .015, .12)[..., None] * np.exp(-lum / .055)[..., None].astype(np.float32); a3 = np.clip(A, 0, 1)[..., None]; img = rgb * T + air * a3 + bg * (1 - a3)
    rr = np.hypot(U, V * 9 / 16) / 1.147; img = (img * (1 - .16 * rr**3)[..., None] * 2**g('ev', .75)).astype(np.float32); out = rows(aces, img); rng = np.random.default_rng(1000 + k); gr = cv2.GaussianBlur(rng.standard_normal((H, W), np.float32), (0, 0), .7); out = np.clip(out + (gr / gr.std() * g('grain', .0045))[..., None] * (1 - .5 * out), 0, 1)
    cv2.imwrite(f'{OUT_}/part_{k:04d}.png', (out[..., ::-1] * 255 + rng.random((H, W, 1), np.float32) - .5).clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(f'{OUT_}/part_{k:04d}.png', f'{OUT_}/p_{k:04d}.png')
    if not g('keep', 1): os.remove(f'{OUT_}/e_{k:04d}.exr')


todo = [k for k in range(g('from', 1), g('to', 9999) + 1) if os.path.exists(f'{OUT_}/e_{k:04d}.exr') and not os.path.exists(f'{OUT_}/p_{k:04d}.png')]; io = ThreadPoolExecutor(2); ahead = {}; n = 0; t1 = time.time()
for q, k in enumerate(todo):
    if n and time.time() - t1 + (time.time() - t1) / n > g('stop', 540): print('time is up', flush=True); break
    for j in todo[q:q + 3]: ahead.setdefault(j, io.submit(read, j))
    finish(k, *ahead.pop(k).result()); n += 1
print(f'{n} pictures finished, {(time.time()-t1)/max(n,1):.2f} s each', flush=True)
