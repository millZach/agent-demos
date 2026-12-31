"""Finishes moving pictures: the same air, sky, stars and film tones as comp.py gives the first still, picture after picture, with grain that is new in each.
python filmcomp.py <movement> [from=1] [to=..] [dir=out/film_<movement>] [stop=540] [keep=1]     reads e_0001.exr ..., writes p_0001.png ...; keep=0 removes each .exr once its picture is written"""
import glob, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, OpenEXR, warp as wp
from layout import *
from land import *
from sky import sky, sky_at, ss

wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0'); tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); t0 = time.time(); B = f'{DATA}/film_{tag}'; OUT_ = kv.get('dir', f'{OUT}/film_{tag}'); [kv.setdefault(k_, v_) for k_, v_ in dict(starpow=1.1, starlow=.030, starknee=1.2, hook=.04, ruffle=.05).items() if SHOT == 'lake']; SHOOT = dict(np.load(f'{B}/film.npz')); LIT, SHADE = wp.vec3(1.18, .76, .42), wp.vec3(.25, .27, .34) if SHOT == 'ridge' else wp.vec3(.38, .285, .185); SUN = sun_dir(); many = ThreadPoolExecutor(12)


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


@wp.func
def map4(m: wp.array2d(dtype=wp.vec4), x: float, y: float):
    i = int(wp.clamp(wp.floor(x), 0., float(m.shape[1] - 2))); j = int(wp.clamp(wp.floor(y), 0., float(m.shape[0] - 2))); a = wp.clamp(x - float(i), 0., 1.); b = wp.clamp(y - float(j), 0., 1.)
    return (m[j, i] * (1. - a) + m[j, i + 1] * a) * (1. - b) + (m[j + 1, i] * (1. - a) + m[j + 1, i + 1] * a) * b


@wp.func
def map3(m: wp.array2d(dtype=wp.vec3), x: float, y: float):
    if x < 0. or y < 0. or x >= float(m.shape[1] - 1) or y >= float(m.shape[0] - 1): return wp.vec3(0., 0., 0.)
    i = int(x); j = int(y); a = x - float(i); b = y - float(j)
    return (m[j, i] * (1. - a) + m[j, i + 1] * a) * (1. - b) + (m[j + 1, i] * (1. - a) + m[j + 1, i + 1] * a) * b


@wp.func
def tilt(p: wp.vec3, one: wp.array2d(dtype=wp.vec4), two: wp.array2d(dtype=wp.vec4), area: wp.vec4, waves: wp.array(dtype=wp.vec4), speed: float, now: float, fine: float):
    """The slope of the water behind the hem, the same waves as in scene.py. fine: waves shorter than this many metres no longer move a star."""
    x = (p[0] - area[0]) / area[2] * float(one.shape[1]) - .5; y = (p[1] - area[1]) / area[3] * float(one.shape[0]) - .5; a = map4(one, x, y); b = map4(two, x, y); age = now - a[0]
    if age <= 0.: return wp.vec3(0., 0., 1.)
    s = float(0.)
    for i in range(waves.shape[0]):
        w = waves[i]; e = b[0]; f = b[2]
        if i % 4 == 1: e = b[1]; f = b[3]
        if i % 4 == 2: e = b[0] * b[1]; f = b[2] + b[3]
        if i % 4 == 3: e = b[1]; f = b[3] - b[2]
        q = w[0] * fine; s = s + wp.cos(a[0] * speed * w[0] + age * w[1] + f) * wp.exp(-age / w[3]) * e * w[2] * wp.exp(-.5 * q * q)
    s = -s * a[1] * wp.smoothstep(0., .035, age); return wp.normalize(wp.vec3(s * a[2], s * a[3], 1.))


@wp.kernel
def looks_up(P: wp.array2d(dtype=wp.vec3), R: wp.array2d(dtype=wp.vec3), open_: wp.array2d(dtype=float), wet: wp.array2d(dtype=float), D: wp.array2d(dtype=wp.vec3), eye: wp.vec3, L: Land, silk: wp.uint64, one: wp.array2d(dtype=wp.vec4), two: wp.array2d(dtype=wp.vec4), area: wp.vec4, waves: wp.array(dtype=wp.vec4), speed: float, now: float, fine: float):
    """Which way every point of the water looks, and whether that way ends in the open sky."""
    j, i = wp.tid(); v = D[j, i]; t = eye[2] / wp.max(-v[2], 1e-4); p = eye + v * t; N = tilt(p, one, two, area, waves, speed, now, fine); q = v - N * (2. * wp.dot(v, N)); P[j, i] = p; R[j, i] = q; open_[j, i] = 0.
    if wet[j, i] < .01 or q[2] < .01: return
    p = wp.vec3(p[0], p[1], .1)
    if wp.mesh_query_ray(silk, p, q, 9000.).result: return
    t = float(20.)
    for k in range(260):
        a = p + q * t; h = a[2] - height(L, a[0], a[1])
        if h < 0.: return
        if a[2] > 1500. or t > 14000.: break
        t = t + wp.max(.35 * h, 6.)
    open_[j, i] = 1.


@wp.kernel
def star_light(o: wp.array2d(dtype=wp.vec3), wet: wp.array2d(dtype=float), calm: wp.array2d(dtype=float), M: wp.array2d(dtype=wp.vec3), az: float, st: float, f: wp.vec3, r: wp.vec3, u: wp.vec3, tx: float, ty: float, eye: wp.vec3, one: wp.array2d(dtype=wp.vec4), two: wp.array2d(dtype=wp.vec4), area: wp.vec4, waves: wp.array(dtype=wp.vec4), speed: float, now: float, fine: float, glass: float):
    j, i = wp.tid(); s = wp.vec3(0., 0., 0.); W = float(o.shape[1]); H = float(o.shape[0])
    if wet[j, i] < .01: return
    for a in range(4):
        for b in range(2):
            U = (float(i) + .5 + (float(b) - .5) * .5) / W * 2. - 1.; V = 1. - (float(j) + .5 - (-.36 + .24 * float(a))) / H * 2.; v = wp.normalize(f + r * (U * tx) + u * (V * ty)); p = eye + v * (eye[2] / wp.max(-v[2], 1e-4)); N = tilt(p, one, two, area, waves, speed, now, fine); c = -wp.dot(v, N); q = v + N * (2. * c)
            e = wp.degrees(wp.asin(wp.clamp(q[2], -1., 1.))); s = s + map3(M, (wp.degrees(wp.atan2(q[0], q[1])) - az) / st, e / st) * wp.max(.02 + .98 * wp.pow(1. - wp.clamp(c, 0., 1.), 5.), glass)
    o[j, i] = s * (calm[j, i] / 8.)


def star_map(yaw, st=.02):
    """The sky as the water sees it: every star a small round spot on a map of directions."""
    el, az = np.degrees(np.arcsin(STAR[:, 2])), np.degrees(np.arctan2(STAR[:, 0], STAR[:, 1])); A0 = yaw - 62; M = np.zeros((int(56 / st), int(124 / st), 3), np.float32); col = np.array([1., .80, .62]) * (1 - KELVIN[:, None]) + np.array([.70, .82, 1.15]) * KELVIN[:, None]
    for a_, e_, b_, c_ in zip(az, el, BRIGHT, col):
        i, j = int((a_ - A0) / st), int(e_ / st); w = max(1, int(round(4 / max(np.cos(np.radians(e_)), .3))))
        if w + 3 < i < M.shape[1] - w - 3 and 5 < j < M.shape[0] - 5: yy, xx = np.mgrid[-4:5, -w - 2:w + 3]; M[j - 4:j + 5, i - w - 2:i + w + 3] += (np.exp(-(yy**2 / 3.6 + (xx * np.cos(np.radians(e_)))**2 / 3.6)) * b_**g('starpow', .9) * g('starlow', .092))[..., None] * c_
    return wp.array(M, dtype=wp.vec3, device=dev), A0, st


MIRROR = None


def star_mirror(k, wet, D, c, r, u, f, tx, ty):
    """The same stars once more, where the lake shows them: every point of the water looks up along its own slope, which the waves behind the hem move about."""
    global MIRROR; H, W = wet.shape
    if MIRROR is None: q = np.load(f'{B}/wake.npz'); f_ = np.load(f'{B}/silk_f.npy', mmap_mode='r'); net = SHOOT['net']; n0, n1 = (int(v + 1) // 2 for v in net); i_ = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).ravel(); tri = np.concatenate([np.stack([i_, i_ + 1, i_ + n1 + 1], 1), np.stack([i_, i_ + n1 + 1, i_ + n1], 1)]).astype(np.int32); pts = wp.zeros(n0 * n1, dtype=wp.vec3, device=dev); MIRROR = dict(maps=[wp.array(q[n_], dtype=wp.vec4, device=dev) for n_ in ('one', 'two')], area=wp.vec4(*[float(v) for v in q['area']]), waves=wp.array(q['waves'].astype(np.float32), dtype=wp.vec4, device=dev), speed=float(q['speed']), sky=star_map(float(np.mean(SHOOT['yaw']))), pts=pts, tri=wp.array(tri.ravel(), dtype=int, device=dev))
    m = MIRROR; import packed; m['pts'].assign(packed.load(str(SHOOT['files'][k - 1]))[::2, ::2].reshape(-1, 3)); m['mesh'] = wp.Mesh(points=m['pts'], indices=m['tri']); now = float(SHOOT['times'][k - 1]); w_ = wp.array(wet, dtype=float, device=dev); P, R = (wp.zeros((H, W), dtype=wp.vec3, device=dev) for _ in range(2)); open_, o = wp.zeros((H, W), dtype=float, device=dev), wp.zeros((H, W), dtype=wp.vec3, device=dev); more = [m['maps'][0], m['maps'][1], m['area'], m['waves'], m['speed'], now, g('stillness', 2.4)]
    wp.launch(looks_up, (H, W), [P, R, open_, w_, wp.array(D, dtype=wp.vec3, device=dev), wp.vec3(*c['pos']), L, m['mesh'].id, *more], device=dev); R = R.numpy(); ee = np.arcsin(np.clip(R[..., 2], -1, 1)); ea = np.unwrap(np.arctan2(R[..., 0], R[..., 1])) * np.cos(ee); spread = np.abs(np.gradient(ea, axis=1) * np.gradient(ee, axis=0) - np.gradient(ea, axis=0) * np.gradient(ee, axis=1)) / (2 * tx / W)**2; spread = np.clip(cv2.GaussianBlur(spread.astype(np.float32), (0, 0), 1.5) * g('starspread', 1.6), .002, 1.)**g('stardim', 1.25)          # a wave that draws a star out also dims it
    calm = spread * wet * cv2.GaussianBlur(open_.numpy(), (0, 0), .8); e3 = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); calm = calm * (1 - .75 * e3(-np.hypot(*(P.numpy()[..., q_] - RUFFLE[q_] for q_ in (0, 1))), -RUFFLE[3], -RUFFLE[2]) * e3(now, *RUFFLE[4:6]) * (1 - e3(now, *RUFFLE[6:8]))) if g('ruffle', 0.) else calm; wp.launch(star_light, (H, W), [o, w_, wp.array(calm.astype(np.float32), dtype=float, device=dev), *m['sky'], wp.vec3(*f), wp.vec3(*r), wp.vec3(*u), tx, ty, wp.vec3(*c['pos']), *more, g('starglass', .80)], device=dev)
    s = 1.5 * o.numpy(); s = s / (1 + s.max(2, keepdims=True) / g('starknee', .36)); near_ = cv2.GaussianBlur(s.max(2), (0, 0), 3.5 * W / 2560); return s / (1 + (near_ / g('hook', .016))**3)[..., None]


PUFF = None


def puffs(k, img, away, c, r, u, f, tx, ty):
    """Loose snow slides off the branches when the silk has let go of them: small clouds that fall and thin out, golden as long as the silk is near."""
    global PUFF; H, W = away.shape; now = float(SHOOT['times'][k - 1])
    if PUFF is None:
        T_, l = np.load(f'{B}/trees_C.npy'), np.load(f'{B}/trees_C_left.npy'); k_ = l < 1e8; T_, l = np.repeat(T_[k_], 3, 0), np.repeat(l[k_], 3); q = np.random.default_rng(91); m = len(l); k_ = q.random(m) < .42; T_, l = T_[k_], l[k_]; m = len(l); e = q.normal(size=(m, 2)) * (.16 * T_[:, 4:5]); big = np.random.default_rng(92); n_ = [cv2.resize(big.standard_normal((w, w)).astype(np.float32), (48, 48), interpolation=cv2.INTER_CUBIC) for w in (5, 6, 7, 8, 9, 10)]; yy, xx = np.mgrid[-1:1:48j, -1:1:48j]
        PUFF = dict(p=np.c_[T_[:, 0] + e[:, 0], T_[:, 1] + e[:, 1], T_[:, 2] + T_[:, 3] * q.uniform(.45, .92, m)], t=l + q.exponential(.28, m), s=q.uniform(.7, 1.3, m), way=np.c_[q.normal(.5, .6, m), q.normal(2.6, 1., m)], a=q.uniform(.25, .75, m), kind=q.integers(0, 6, m), looks=[(np.exp(-(xx**2 + yy**2) * 3.2) * np.clip(.62 + .55 * v, 0, 1.4) * np.clip((1 - np.hypot(xx, yy)) * 4, 0, 1)).astype(np.float32) for v in n_]); print(f'{m} small falls of snow', flush=True)
    q = PUFF; age = now - q['t']; on = (age > 0) & (age < 1.9)
    if not on.any(): return img
    t = age[on]; p = q['p'][on].copy(); p[:, :2] += q['way'][on] * t[:, None]; p[:, 2] -= 5.2 * (t - .35 * (1 - np.exp(-t / .35))); v = p - np.array(c['pos']); z = v @ f; d = np.linalg.norm(v, axis=1); R = q['s'][on] * (1.2 + 2.4 * t); A_ = q['a'][on] * np.clip(t / .16, 0, 1) * np.exp(-t / .80) * np.clip((1.9 - t) / .6, 0, 1) * .62 * g('puffs', 1.); near_ = np.exp(-t / .50)[:, None]; col = np.array([.072, .094, .150]) * (1 - near_) + np.array([.165, .122, .086]) * near_; X, Y = ((v @ r) / z / tx + 1) / 2 * W, (1 - (v @ u) / z / ty) / 2 * H; rx = R / z / tx / 2 * W; small = np.minimum(rx / 1.3, 1.); rx = np.maximum(rx, 1.3); A_ = A_ * small**2; ry = rx * (1.25 + .5 * np.minimum(t, 1.)); kind = q['kind'][on]          # no brighter than the snow on the ground beside them, and never a single bright point: seen from afar each is a faint breath of white
    for i in np.nonzero((z > 20) & (X > -20) & (X < W + 20) & (Y > -20) & (Y < H + 20) & (A_ > .01))[0]:
        a0, a1, b0, b1 = max(int(X[i] - rx[i]), 0), min(int(X[i] + rx[i]) + 2, W), max(int(Y[i] - ry[i]), 0), min(int(Y[i] + ry[i]) + 2, H)
        if a1 <= a0 or b1 <= b0: continue
        e, h = ((np.arange(a0, a1) + .5 - X[i]) / rx[i]).astype(np.float32), ((np.arange(b0, b1) + .5 - Y[i]) / ry[i]).astype(np.float32); e, h = np.meshgrid(e, h)          # at its true place, also between two points of the picture: otherwise it hops
        w_ = np.exp(-(e * e + h * h) * 3.2) * np.clip((1 - np.hypot(e, h)) * 4, 0, 1) if rx[i] < 4 else cv2.remap(q['looks'][kind[i]], (e + 1) * 23.5, (h + 1) * 23.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        w_ = w_ * A_[i] * (away[b0:b1, a0:a1] > d[i] - 4.); img[b0:b1, a0:a1] = img[b0:b1, a0:a1] * (1 - w_[..., None]) + (w_[..., None] * col[i]).astype(np.float32)
    return img


SLIP = None
def slip_snow(k, img, away, c, r, u, f, tx, ty):
    """When the hem slips off the needle it takes the loose snow of the upper part of the rock along: soft powder that follows it a little, sinks and thins out. A few hundred faint puffs that lie over each other; no single grain is ever seen."""
    global SLIP; H, W = away.shape; now = float(SHOOT['times'][k - 1]); at = g('slip', 7.50); ss = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    if not at < now < at + 3.2: return img
    if SLIP is None:
        q = np.random.default_rng(93); m = 260; w = q.random(m)**.7; go = q.uniform(7., 26., m); yy, xx = np.mgrid[-1:1:96j, -1:1:96j]; far_ = np.hypot(xx, yy); rough = np.random.default_rng(92); looks = []
        for _ in range(8):          # large and small swirls, no hard edge anywhere
            v = sum(a_ * cv2.resize(rough.standard_normal((w_ + 1, w_)).astype(np.float32), (96, 96), interpolation=cv2.INTER_CUBIC) for w_, a_ in ((4, .50), (8, .34), (16, .22), (32, .13))); looks.append((np.exp(-far_**2 * 2.6 * (1 + .30 * v)) * np.clip(.72 + .42 * v, .08, 1.5) * ss(1 - far_, 0., .45)).astype(np.float32))
        SLIP = dict(p=np.array([-64., 572., 243.]) * (1 - w[:, None]) + np.array([-70.5, 558., 289.]) * w[:, None] + q.normal(size=(m, 3)) * (2.2, 2.2, 1.4), t=at + .24 * w + q.exponential(.07, m), s=q.uniform(.9, 2.2, m), v=np.c_[.150 * go + q.normal(0, 2.4, m), .989 * go + q.normal(0, 2.4, m), q.uniform(-1., 8., m)], way=np.c_[q.normal(.8, .7, m), q.normal(3., 1.1, m), -q.uniform(1.6, 5., m)], a=g('tipsnow', 1.) * q.uniform(.03, .09, m), last=q.uniform(1., 2.4, m), kind=q.integers(0, 8, m), looks=looks)
    q = SLIP; age = now - q['t']; on = (age > 0) & (age < q['last'])
    if not on.any(): return img
    t = age[on]; tau = .55; e_ = 1 - np.exp(-t / tau); p = q['p'][on] + q['v'][on] * (tau * e_)[:, None] + q['way'][on] * (t - tau * e_)[:, None]; v = p - np.array(c['pos']); z = v @ f; d = np.linalg.norm(v, axis=1); R = q['s'][on] * (.9 + 3.6 * (1 - np.exp(-t / 1.1))); A_ = q['a'][on] * np.clip(t / .12, 0, 1) * np.exp(-t / 1.15) * np.clip((q['last'][on] - t) / .8, 0, 1); near_ = np.exp(-t / .26)[:, None]; col = np.array([.095, .125, .190]) * (1 - near_) + np.array([.250, .185, .118]) * near_; X, Y = ((v @ r) / z / tx + 1) / 2 * W, (1 - (v @ u) / z / ty) / 2 * H; rx = np.maximum(R / z / tx / 2 * W, 1.5); ry = rx * 1.3; kind = q['kind'][on]          # golden while the silk is close, then as blue as the night
    for i in np.nonzero((z > 20) & (X > -90) & (X < W + 90) & (Y > -90) & (Y < H + 90) & (A_ > .001))[0]:
        a0, a1, b0, b1 = max(int(X[i] - rx[i]), 0), min(int(X[i] + rx[i]) + 2, W), max(int(Y[i] - ry[i]), 0), min(int(Y[i] + ry[i]) + 2, H)
        if a1 <= a0 or b1 <= b0: continue
        e, h = np.meshgrid(((np.arange(a0, a1) + .5 - X[i]) / rx[i]).astype(np.float32), ((np.arange(b0, b1) + .5 - Y[i]) / ry[i]).astype(np.float32)); w_ = cv2.remap(q['looks'][kind[i]], (e + 1) * 47.5, (h + 1) * 47.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); mask = cv2.GaussianBlur(np.clip((away[b0:b1, a0:a1] - d[i] + 5.) / 7., 0, 1), (0, 0), .9 * W / 1920)
        w_ = w_ * A_[i] * mask; img[b0:b1, a0:a1] = img[b0:b1, a0:a1] * (1 - w_[..., None]) + (w_[..., None] * col[i]).astype(np.float32)
    return img


L = land(dev); a = Air(); a.s0, a.s1 = pack('mid', shadow_top('mid')), pack('far', shadow_top('far')); far = np.load(f'{B}/day_far.npy').astype(np.float32); a.f0, a.f3 = pack('far', far), pack('far', cv2.GaussianBlur(far, (0, 0), 420 / 60.)); STEP = 2; print(f'ready {time.time()-t0:.1f} s', flush=True)


def soft_top(a, top=g('top', dict(ridge=.55, lake=.54).get(SHOT, 0.))):
    """Where the sun gets past the silk and falls on a second layer of it, the picture burnt out in small hard patches (they looked like windows). What is brighter than sunlit silk is held back softly."""
    if not top: return a
    l = a @ np.float32([.21, .72, .07]); e = np.maximum(l - top, 0); return a * ((np.minimum(l, top) + e / (1 + e / .16)) / np.maximum(l, 1e-6))[..., None]


def read(k):
    ch = {n: v for q in OpenEXR.File(f'{OUT_}/e_{k:04d}.exr', separate_channels=True).parts for n, v in q.channels.items()}; find = lambda end: next(ch[n].pixels for n in ch if n.endswith(end)).astype(np.float32); aov = lambda k_: next(ch[n].pixels for n in ch if k_ in n.split('.')).astype(np.float32); return find('Combined.A'), soft_top(np.dstack([find('Combined.' + c) for c in 'RGB'])), np.where((h := aov('hit')) > .01, aov('far') / np.maximum(h, .01) * 1e5, 1.6e5).astype(np.float32), aov('water') if SHOT == 'lake' else None


def calm_alpha(A, rgb, r=3, eps=.0012):
    """How much of the sky shows through the cloth is known only roughly in every point of the picture (Blender cleans the colours, not this), so gauze in front of the sky looked grainy. It is evened out along the shapes that the clean colours show; where nothing is half open, nothing changes."""
    a_ = np.clip(A, 0, 1).astype(np.float32); many_ = lambda m: cv2.boxFilter(m.astype(np.float32), -1, (3, 3), normalize=False, borderType=cv2.BORDER_REFLECT); s_, e_ = a_ > .995, a_ < .005; keep = (cv2.dilate((s_ & (many_(s_) > 2.5)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) | e_ & (many_(e_) > 4.5)          # solid rock and empty sky stay as they are and do not mix in
    M = (~keep).astype(np.float32); b0 = lambda a: cv2.boxFilter(a, -1, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT); m_ = b0(M); b = lambda a: b0(a * M) / np.maximum(m_, 1e-4); l = rgb @ np.float32([.21, .72, .07]); I = (l / (l + .06)).astype(np.float32); mi, ma = b(I), b(a_); k = (b(I * a_) - mi * ma) / (b(I * I) - mi * mi + eps); q = np.clip(b(k) * I + b(ma - k * mi), 0, 1)
    w = np.clip((m_ - .25) / .25, 0, 1) * M; return a_ + (q - a_) * w


def finish(k, A, rgb, away, wet):
    A = calm_alpha(A, rgb) if g('calmalpha', 1) else A; H, W = A.shape; i = k - 1; c = dict(pos=SHOOT['pos'][i], yaw=float(SHOOT['yaw'][i]), pitch=float(SHOOT['pitch'][i])); r, u, f = cam_axes(c); tx = 18 / float(np.ravel(SHOOT['lens'])[min(i, np.size(SHOOT['lens']) - 1)]); ty = tx * 9 / 16; U, V = np.meshgrid(((np.arange(W) + .5) / W * 2 - 1).astype(np.float32), (1 - (np.arange(H) + .5) / H * 2).astype(np.float32))
    D = f.astype(np.float32) + U[..., None] * (tx * r).astype(np.float32) + V[..., None] * (ty * u).astype(np.float32); dl = np.linalg.norm(D, axis=2); dist = np.minimum(away, 1.6e5).astype(np.float32); D = D / dl[..., None]
    m = cv2.imread(f'{B}/mid_{k:04d}.png', 0)[::-1].astype(np.float32) / 255; a.m0, a.m1, a.m2, a.m3, a.m4 = (pack('mid', q, STEP) for q in [m] + [cv2.GaussianBlur(m, (0, 0), max(.6, s / (9. * STEP))) for s in (30, 110, 420, 1500)])
    o = wp.zeros((H, W), dtype=wp.vec4, device=dev); wp.launch(march, (H, W), [o, wp.array(D, dtype=wp.vec3, device=dev), wp.array(dist, dtype=float, device=dev), wp.vec3(*c['pos']), L, a, wp.vec3(*SUN), g('haze', 1.) * 3.2e-5, g('mist', 5.), 110, LIT, SHADE], device=dev); o = o.numpy(); air, T = o[..., :3], np.clip(o[..., 3:], 0, 1)
    bg = rows(lambda d: (sky_at(d.astype(np.float64), float(SHOOT['times'][i])) if FLY == 'whole' else sky(d.astype(np.float64))).astype(np.float32), D); lum = bg @ np.float32([.21, .72, .07]); bg = bg + stars(H, W, r, u, f, tx, ty, path=turning(flight, float(SHOOT['times'][i]), W, tx, ty, .5 / float(SHOOT.get('fps', 30))) if FLY == 'whole' else ()) * ss(D[..., 2], .015, .12)[..., None] * np.exp(-lum / .055)[..., None].astype(np.float32); a3 = np.clip(A, 0, 1)[..., None]; img = rgb * T + air * a3 + bg * (1 - a3)
    if os.path.exists(f'{B}/trees_C_left.npy') and g('puffs', 1.) > 0: img = puffs(k, np.ascontiguousarray(img, np.float32), dist, c, r, u, f, tx, ty)
    if SHOT == 'ridge' and g('tipsnow', 1.) > 0: img = slip_snow(k, np.ascontiguousarray(img, np.float32), dist, c, r, u, f, tx, ty)
    if wet is not None and wet.max() > .05: img = img + star_mirror(k, np.ascontiguousarray(wet), D, c, r, u, f, tx, ty)
    rr = np.hypot(U, V * 9 / 16) / 1.147; img = (img * (1 - .16 * rr**3)[..., None] * 2**g('ev', .75)).astype(np.float32); out = rows(aces, img); rng = np.random.default_rng(1000 + k); gr = cv2.GaussianBlur(rng.standard_normal((H, W), np.float32), (0, 0), .7); out = np.clip(out + (gr / gr.std() * g('grain', .0045))[..., None] * (1 - .5 * out), 0, 1)
    part = f'{OUT_}/part{os.getpid()}_{k:04d}.png'; cv2.imwrite(part, (out[..., ::-1] * 255 + rng.random((H, W, 1), np.float32) - .5).clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(part, f'{OUT_}/p_{k:04d}.png')
    if SHOT == 'race' and float(SHOOT['times'][i]) > 18.9: cv2.imwrite(f'{OUT_}/d_{k:04d}.png', np.round(np.log2(np.clip(dist[::2, ::2], 8, 1.3e5)) / 17 * 65535).astype(np.uint16))          # how far away everything is, for the way over into the ending (join_film.py: the last wide silk runs off to the horizon)
    if not g('keep', 1) and os.path.exists(f'{OUT_}/e_{k:04d}.exr'): os.remove(f'{OUT_}/e_{k:04d}.exr')


waiting = lambda: [k for k in range(g('from', 1), g('to', 9999) + 1) if k % g('slots', 1) == g('slot', 0) and os.path.exists(f'{OUT_}/e_{k:04d}.exr') and not os.path.exists(f'{OUT_}/p_{k:04d}.png')]; n = 0; t1 = time.time()
if g('loop', 0):          # without the card, beside the drawing: takes every picture as soon as it is drawn, until the file `enough` lies in the folder. slot=0 slots=4: every fourth picture, so that several can work side by side
    while not (os.path.exists(f'{OUT_}/enough') and not waiting()):
        for k in waiting()[:1]:
            try: finish(k, *read(k)); n += 1
            except FileNotFoundError: pass          # the card was quicker
        if not waiting(): time.sleep(2)
else:
    todo = waiting(); io = ThreadPoolExecutor(2); ahead = {}
    for q, k in enumerate(todo):
        if n and time.time() - t1 + (time.time() - t1) / n > g('stop', 540): print('time is up', flush=True); break
        if not os.path.exists(f'{OUT_}/e_{k:04d}.exr') and k not in ahead: continue
        for j in todo[q:q + 3]: os.path.exists(f'{OUT_}/e_{j:04d}.exr') and ahead.setdefault(j, io.submit(read, j))
        try: finish(k, *ahead.pop(k).result()); n += 1
        except FileNotFoundError: pass
print(f'{n} pictures finished, {(time.time()-t1)/max(n,1):.2f} s each', flush=True)
