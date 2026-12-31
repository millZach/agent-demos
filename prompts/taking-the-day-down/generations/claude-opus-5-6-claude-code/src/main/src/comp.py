"""Finishes a drawing: air between us and the mountains, sky with stars, film tones.
python comp.py in.exr out.png [silk=_t] [ev=0] [haze=1] [camera keys as in scene.py] [crop=x0,x1,y0,y1]"""
import os, sys, time
import numpy as np, cv2, OpenEXR, warp as wp
from scipy.ndimage import gaussian_filter
from layout import *
from land import *
from sky import sky, ss

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; src, dst = sys.argv[1:3]; kv = dict(a.split('=', 1) for a in sys.argv[3:]); g = lambda k, d: type(d)(kv.get(k, d)); t0 = time.time(); kv.setdefault('elev', {'band': 9., 'moon': MOON['elev']}.get(SHOT, SUN_ELEV)); kv.setdefault('az', {'moon': MOON['az'], 'band': -60.}.get(SHOT, 0.)); kv.setdefault('mist', {'moon': 24.}.get(SHOT, 5.))
ch = {k: v for q in OpenEXR.File(src, separate_channels=True).parts for k, v in q.channels.items()}; find = lambda end: next(ch[k].pixels for k in ch if k.endswith(end)).astype(np.float32)
A = find('Combined.A'); rgb = np.dstack([find('Combined.' + c) for c in 'RGB']); Z = find('Depth.Z'); H, W = A.shape; Z = np.where((A > .02) & (Z > 6e4), cv2.erode(Z, np.ones((11, 11), np.uint8)), Z)          # sky seen through thin silk: the depth jumps from point to point there, take that of the cloth
c = dict(CAM); c['pos'] = (g('x', c['pos'][0]), g('y', c['pos'][1]), g('z', c['pos'][2])); c['yaw'] = g('yaw', c['yaw']); c['pitch'] = g('pitch', c['pitch']); c['lens'] = g('lens', c['lens']); r, u, f = cam_axes(c); tx = 18 / c['lens']; ty = tx * 9 / 16
x0, x1, y0, y1 = [float(v) for v in kv.get('crop', '0,1,0,1').split(',')]; U = x0 + (np.arange(W) + .5) / W * (x1 - x0); V = y0 + (np.arange(H) + .5) / H * (y1 - y0); U, V = np.meshgrid(U * 2 - 1, 1 - V * 2)
D = f + U[..., None] * tx * r + V[..., None] * ty * u; dl = np.linalg.norm(D, axis=2); dist = np.where(A > .02, np.minimum(Z, 1.6e5) * dl, 1.6e5).astype(np.float32); D = (D / dl[..., None]).astype(np.float32)


# ---------- the air ----------
def shadow_top(n):
    """Up to which height a spot lies in the shadow of the mountains towards the sun."""
    x0, y0, d, nx, ny = grid(n); z = np.load(f'{DATA}/{n}.npy').astype(np.float32); s = sun_dir(g('elev', SUN_ELEV), g('az', 0.)); a = s[:2] / np.linalg.norm(s[:2]); t = s[2] / np.linalg.norm(s[:2]); k = 1.
    while k * d < 14000: M = np.float32([[1, 0, a[0] * k], [0, 1, a[1] * k]]); z = np.maximum(z, cv2.warpAffine(z, M, (nx, ny), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=-1e4) - k * d * t); k *= 2
    return z


tag = kv.get('silk', TAG); day = {n: np.load(f'{DATA}/day{tag}_{n}.npy') for n in ('mid', 'far')}; day = {n: np.ones_like(a) for n, a in day.items()} if SHOT == 'moon' else day          # moonlight is everywhere
day = {n: cv2.GaussianBlur(a, (0, 0), 1100. / LEVELS[n][4]) * .9 for n, a in day.items()} if SHOT == 'band' else day          # one narrow band lights little air, and we look along it: a sharp edge would stand there like a beam
LIT, SHADE = (wp.vec3(.062, .073, .094), wp.vec3(.013, .021, .043)) if SHOT == 'moon' else (wp.vec3(1.18, .76, .42), wp.vec3(.25, .27, .34) if SHOT == 'ridge' else wp.vec3(.38, .285, .185)); soft = {n: [day[n]] + [cv2.GaussianBlur(day[n], (0, 0), max(.6, s / LEVELS[n][4])) for s in (30, 110, 420, 1500)] for n in day}
def pack(n, a): L = Lev(); x0, y0, d, *_ = grid(n); L.h = wp.array(a.astype(np.float32), dtype=float, device=dev); L.x0, L.y0, L.d, L.on = x0, y0, d, 1; return L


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


a = Air(); a.s0, a.s1 = pack('mid', shadow_top('mid')), pack('far', shadow_top('far')); a.m0, a.m1, a.m2, a.m3, a.m4 = (pack('mid', s) for s in soft['mid']); a.f0, a.f3 = pack('far', soft['far'][0]), pack('far', soft['far'][3]); o = wp.zeros((H, W), dtype=wp.vec4, device=dev)
wp.launch(march, (H, W), [o, wp.array(D, dtype=wp.vec3, device=dev), wp.array(dist, dtype=float, device=dev), wp.vec3(*c['pos']), land(dev), a, wp.vec3(*sun_dir(g('elev', SUN_ELEV), g('az', 0.))), g('haze', 1.) * 3.2e-5, g('mist', 5.), 110, LIT, SHADE], device=dev); o = o.numpy(); air, T = o[..., :3], o[..., 3:]


# ---------- sky and stars ----------
def stars(shape, seed=8, count=90000):
    """Real star proportions: very many faint, few bright. The brighter the sky, the fewer can be seen."""
    r_ = np.random.default_rng(seed); d = r_.normal(size=(count, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); m = np.minimum(r_.random(count)**(-1 / 1.45), 70.); kelvin = r_.random(count); z = d @ f; k = z > .05; X = ((d @ r)[k] / z[k] / tx + 1) / 2; Y = (1 - (d @ u)[k] / z[k] / ty) / 2; m = m[k]; kelvin = kelvin[k]
    X = (X - x0) / (x1 - x0) * W; Y = (Y - y0) / (y1 - y0) * H; s = np.zeros((*shape, 3), np.float32); size = max(.5, .62 * W / (x1 - x0) / 2560); R = 5
    for px, py, b, q in zip(X, Y, m, kelvin):
        if not (R < px < W - R and R < py < H - R): continue
        i, j = int(px), int(py); yy, xx = np.mgrid[j - R:j + R + 1, i - R:i + R + 1]; g2 = np.exp(-((xx + .5 - px)**2 + (yy + .5 - py)**2) / (2 * size**2)); col = np.array([1., .80, .62]) * (1 - q) + np.array([.70, .82, 1.15]) * q if q < .9 else np.array([.62, .76, 1.2])
        s[j - R:j + R + 1, i - R:i + R + 1] += (g2 * b * .038)[..., None] * col
    return s



def star_mirror(seed=8, count=90000):
    """The same stars once more, where the lake shows them: every point of the water looks up along its own slope."""
    m = find('water.V') if any(k.endswith('water.V') for k in ch) else find('water.X'); eta = np.load(f'{DATA}/waves.npy'); X0, Y0, SX, SY, d_ = -640., 1240., 1200., 560., .2; gy, gx = np.gradient(eta, d_); gx, gy = (cv2.GaussianBlur(q.astype(np.float32), (0, 0), g('stillness', 14.)) for q in (gx, gy)); eye = np.array(c['pos'])
    r_ = np.random.default_rng(seed); s = r_.normal(size=(count, 3)); s /= np.linalg.norm(s, axis=1, keepdims=True); b = np.minimum(r_.random(count)**(-1 / 1.45), 70.); kel = r_.random(count); az, el = np.degrees(np.arctan2(s[:, 0], s[:, 1])), np.degrees(np.arcsin(s[:, 2])); st_ = .02; A0, E0, nA, nE = c['yaw'] - 50, 0., int(100 / st_), int(56 / st_); M = np.zeros((nE, nA, 3), np.float32)      # a map of the sky, .02 degrees a point
    for a_, e_, b_, k_ in zip(az, el, b, kel):
        i, j = int((a_ - A0) / st_), int((e_ - E0) / st_); w = max(1, int(round(4 / max(np.cos(np.radians(e_)), .3))))
        if w + 3 < i < nA - w - 3 and 5 < j < nE - 5: col = np.array([1., .80, .62]) * (1 - k_) + np.array([.70, .82, 1.15]) * k_; yy, xx = np.mgrid[-4:5, -w - 2:w + 3]; M[j - 4:j + 5, i - w - 2:i + w + 3] += (np.exp(-(yy**2 / 3.6 + (xx * np.cos(np.radians(e_)))**2 / 3.6)) * b_**.9 * .092)[..., None] * col
    out = np.zeros((H, W, 3), np.float32); n = 0
    for oy in (-.36, -.12, .12, .36):
        for ox in (-.25, .25):
            Dv = f + ((U + ox * 2 / W * (x1 - x0))[..., None] * tx * r) + ((V + oy * 2 / H * (y1 - y0))[..., None] * ty * u); t = eye[2] / np.maximum(-Dv[..., 2], 1e-4); px, py = eye[0] + Dv[..., 0] * t, eye[1] + Dv[..., 1] * t; g1, g2 = (cv2.remap(q, ((px - X0) / d_ - .5).astype(np.float32), ((py - Y0) / d_ - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for q in (gx, gy)); N_ = np.dstack([-g1, -g2, np.ones_like(g1)]); N_ /= np.linalg.norm(N_, axis=2, keepdims=True); Du = Dv / np.linalg.norm(Dv, axis=2, keepdims=True); co = -(Du * N_).sum(2); R_ = Du + 2 * co[..., None] * N_; F_ = .02 + .98 * (1 - np.clip(co, 0, 1))**5
            ea, ee = np.unwrap(np.arctan2(R_[..., 0], R_[..., 1])) * np.cos(np.arcsin(np.clip(R_[..., 2], -1, 1))), np.arcsin(np.clip(R_[..., 2], -1, 1)); spread = np.abs(np.gradient(ea, axis=1) * np.gradient(ee, axis=0) - np.gradient(ea, axis=0) * np.gradient(ee, axis=1)) / ((x1 - x0) * 2 * tx / W)**2; spread = np.clip(cv2.GaussianBlur(spread.astype(np.float32), (0, 0), 1.5) * g('starspread', 1.6), .002, 1.) ** g('stardim', 1.25)          # a wave that draws a star out also dims it
            out += spread[..., None] * cv2.remap(M, ((np.degrees(np.arctan2(R_[..., 0], R_[..., 1])) - A0) / st_).astype(np.float32), ((np.degrees(np.arcsin(np.clip(R_[..., 2], -1, 1))) - E0) / st_).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * np.maximum(F_, g('starglass', .80))[..., None]; n += 1
            if ox > 0 and oy == .12: P_, Rm = np.dstack([px, py, 0 * px + .1]).astype(np.float32), R_.astype(np.float32)
    open_ = wp.zeros((H, W), dtype=float, device=dev); Q_ = np.load(f'{DATA}/silk{tag}.npz')['X'][::2, ::2]; from sheet import cloth_mesh; cm, _ = cloth_mesh(Q_, dev); wp.launch(clear_sky, (H, W), [open_, wp.array(P_, dtype=wp.vec3, device=dev), wp.array(Rm, dtype=wp.vec3, device=dev), wp.array(m, dtype=float, device=dev), land(dev), cm.id], device=dev)
    return out / n * (m * cv2.GaussianBlur(open_.numpy(), (0, 0), .8))[..., None]


@wp.kernel
def clear_sky(o: wp.array2d(dtype=float), P: wp.array2d(dtype=wp.vec3), R: wp.array2d(dtype=wp.vec3), m: wp.array2d(dtype=float), L: Land, silk: wp.uint64):
    """Does the way up from this spot of water end in the open sky?"""
    j, i = wp.tid(); o[j, i] = 0.
    if m[j, i] < .01: return
    p = P[j, i]; q = R[j, i]
    if q[2] < .01: return
    if wp.mesh_query_ray(silk, p, q, 9000.).result: return
    t = float(20.)
    for k in range(260):
        a = p + q * t; h = a[2] - height(L, a[0], a[1])
        if h < 0.: return
        if a[2] > 1500. or t > 14000.: break
        t = t + wp.max(.35 * h, 6.)
    o[j, i] = 1.


bg = sky(D.astype(np.float64)).astype(np.float32)
if SHOT == 'moon':          # the air glows round the moon, and the farthest hills sink into it
    md = sun_dir(MOON['elev'], MOON['az']); off = np.maximum(np.degrees(np.arccos(np.clip(D @ md.astype(np.float32), -1, 1))) - MOON['size'] / 2, 0); ring = (.022 * np.exp(-off / .9) + .011 * np.exp(-off / 4.5) + .007 * np.exp(-off / 17.))[..., None] * np.float32([.82, .90, 1.]); bg = np.where((D[..., 2] < 0)[..., None], sky(np.dstack([D[..., :2], np.zeros_like(U)]).astype(np.float64)).astype(np.float32), bg) + ring * g('halo', 1.); lost = (.62 * ss(dist, 8500, 19000) * (A > .02) * (Z < 6e4) * (np.degrees(np.arccos(np.clip(D @ md.astype(np.float32), -1, 1))) > MOON['size'] / 2 + .3))[..., None].astype(np.float32); rgb = rgb * (1 - lost) + bg * np.float32([.80, .95, 1.10]) * np.clip(A, 0, 1)[..., None] * lost
st = stars((H, W)); st = st * ((1 - np.clip(A, 0, 1))**2)[..., None].astype(np.float32) if SHOT == 'band' else st; lum = bg @ np.float32([.21, .72, .07]); bg = bg + st * ss(D[..., 2], .015, .12)[..., None] * np.exp(-lum / .055)[..., None].astype(np.float32)
Ts = np.clip(T, 0, 1); a3 = np.clip(A, 0, 1)[..., None]; img = rgb * Ts + air * a3 + bg * (1 - a3)
if SHOT == 'lake': sm_ = star_mirror(); sm_ = 1.5 * sm_; sm_ = sm_ / (1 + sm_.max(2, keepdims=True) / .36); near_ = cv2.GaussianBlur(sm_.max(2), (0, 0), 3.5 * W / (x1 - x0) / 2560); print('star light on the water, brightest places', np.percentile(near_, [99, 99.9, 99.99, 100]).round(4), flush=True); sm_ = sm_ / (1 + (near_ / g("hook", .016))**3)[..., None]; img = img + sm_          # a wave that acts as a hollow mirror would draw one star out to a bright hook * np.exp(-(img @ np.float32([.21, .72, .07])) / .055)[..., None] * Ts


def smoke(img):
    """A thread of smoke from every chimney the silk has already left. Each one is drawn at its own distance."""
    from noise import gnoise
    q = np.load(f'{DATA}/village_lights.npz')['smoke']; mk = f'{DATA}/build{tag}/vil_mask.npy'; mask = np.load(mk) if os.path.exists(mk) else None; X0, Y0, SX, SY, _ = LEVELS['village']; n_ = lambda a, b, s: gnoise(np.ascontiguousarray(a, np.float32), np.ascontiguousarray(b, np.float32), s); wind = np.array([.80, .55, 0.]); eye = np.array(c['pos']); behind = cv2.GaussianBlur(np.clip(img, 0, 1.2), (0, 0), W / 40.)          # smoke takes on the light of what glows behind it
    for i in np.argsort([-np.linalg.norm(p[:3] - eye) for p in q]):
        p, s = q[i, :3], q[i, 3]
        if mask is not None and mask[int((p[1] - Y0) / SY * mask.shape[0]), int((p[0] - X0) / SX * mask.shape[1])] > .4: continue
        v = p - eye; zc = v @ f; Hh_ = 10.5 + 8 * s
        if zc < 4: continue
        a, h = U * tx * zc - v @ r, V * ty * zc - v @ u; k = (h > -.1) & (h < Hh_) & (np.abs(a - (wind @ r) * 3.4 * s * (np.maximum(h, 0) / 14)**1.5) < 2.5 + .62 * np.maximum(h, 0))
        if k.sum() < 30: continue
        j0, j1, i0, i1 = *(lambda w: (w.min(), w.max() + 1))(np.nonzero(k.any(1))[0]), *(lambda w: (w.min(), w.max() + 1))(np.nonzero(k.any(0))[0]); a, h = a[j0:j1, i0:i1], h[j0:j1, i0:i1]; hh = np.maximum(h, 0); R = .36 * s + .118 * hh
        cx = (wind @ r) * 3.4 * s * (hh / 14)**1.5 + .55 * n_(hh / 6.5 + 9 * i, 0 * hh, 801) * np.minimum(hh / 4, 1.6); up = np.log(hh + 1.6) * 3.4; b = (a - cx) / R; b = b + .55 * n_(b * .8 + 5 * i, up * 1.2, 802) * np.minimum(hh / 2, 1); pf = n_(b * .9 + 13 * i, up - 3, 803) + .55 * n_(b * 2.1, up * 2.2 + 7 * i, 804) + .3 * n_(b * 4.4, up * 4.6 + 3 * i, 805)
        t = 2.3 * (.36 * s / R)**.72 * np.exp(-b * b * 1.1) * ss(.56 + .72 * pf, .10, .92) * ss(h, -.05, .25) * (1 - ss(h / Hh_, .45, 1.)); see = ss(dist[j0:j1, i0:i1] - np.linalg.norm(v), -1.2, .6); A_ = ((1 - np.exp(-1.5 * t)) * see * g('smoke', .9))[..., None].astype(np.float32); bh = behind[j0:j1, i0:i1]; lit_ = ss(bh.mean(2, keepdims=True), .16, .46); A_ = A_ * (1 - .45 * lit_); C_ = ((np.float32([.150, .136, .142]) * (1 - lit_) + np.float32([.205, .160, .105]) * lit_) + (.46 + .20 * lit_) * bh) * (1 + .30 * np.clip(pf + .5 * b, -1, 1))[..., None]; img[j0:j1, i0:i1] = img[j0:j1, i0:i1] * (1 - A_) + C_ * A_
    return img


if SHOT in ('village', 'moon') and os.path.exists(f'{DATA}/village_lights.npz'): img = smoke(img.astype(np.float32).copy())

# ---------- film ----------
def agx(x, power, sat):
    M = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643], [0.0423282422610123, 0.878468636469772, 0.0791661274605434], [0.0423756549057051, 0.0784336, 0.879142973793104]]); N = np.array([[1.19687900512017, -0.0980208811401368, -0.0990297440797205], [-0.0528968517574562, 1.15190312990417, -0.0989611768448433], [-0.0529716355144438, -0.0980434501171241, 1.15107367264116]])
    v = np.clip((np.log2(np.maximum(x @ M.T, 1e-10)) + 12.47393) / 16.5, 0, 1); v2 = v * v; v4 = v2 * v2; v = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232
    v = np.maximum(v, 0)**power; l = v @ np.array([.2126, .7152, .0722]); v = l[..., None] + sat * (v - l[..., None]); return np.clip(v @ N.T, 0, 1)


def aces(x, power, sat):
    """The curve of cinema film (Hill's fit): keeps the warmth of late light in the bright parts."""
    A_ = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]]); B_ = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
    v = np.maximum(x, 0) @ A_.T; v = (v * (v + .0245786) - .000090537) / (v * (.983729 * v + .4329510) + .238081); v = np.clip(v @ B_.T, 0, 1); l = v @ np.array([.2126, .7152, .0722]); v = np.clip(l[..., None] + sat * (v - l[..., None]), 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055)**power


np.save(dst.rsplit('.', 1)[0] + '_linear.npy', img.astype(np.float16)) if g('keep', 0) else None
rr = np.hypot(U, V * 9 / 16) / 1.147; img = img * (1 - .16 * rr**3)[..., None] * 2**g('ev', .75); out = (agx if g('film', 'aces') == 'agx' else aces)(img, g('contrast', 1.), g('sat', 1.10)); rng = np.random.default_rng(1); gr = cv2.GaussianBlur(rng.normal(size=(H, W)).astype(np.float32), (0, 0), .7); out = np.clip(out + (gr / gr.std() * g('grain', .0045))[..., None] * (1 - .5 * out), 0, 1)
cv2.imwrite(dst, (out[..., ::-1] * 255 + rng.random((H, W, 1)) - .5).clip(0, 255).round().astype(np.uint8)); print(f'{dst} {W}x{H} {time.time()-t0:.1f} s, brightness: day land {np.median(img[(A>.9)&(U<-.2)&(V<.2)&(V>-.4)]):.3f}, night {np.median(img[(A>.9)&(U>.55)&(V<-.1)]):.3f}', flush=True)
