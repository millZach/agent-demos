"""Finishes the pictures of the ending: air, sky, stars, film tones as comp.py gives them to the two stills, going over from the evening of the one to the moonlight of the other.
python fin_comp.py [dir=out/finale] [from= to=] [keep=1] [w=1920] [crop=x0,x1,y0,y1]     reads e_0602.exr, writes p_0602.png; keep=0 throws the raw picture away"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, OpenEXR, warp as wp
import sky as sky_
sky_.SHOT = 'band'          # the evening of the band; its night part is the night of the moon. Never switched: many threads read it
from layout import *
from land import *
from fin_time import *

HERE = os.path.dirname(os.path.abspath(__file__)); args = dict(a.split('=', 1) for a in sys.argv[1:]); g = lambda k, d: type(d)(args.get(k, d)); t0 = time.time(); src = open(f'{HERE}/filmcomp.py', encoding='utf8').read(); com = open(f'{HERE}/comp.py', encoding='utf8').read()
wp.config.quiet = True; wp.init(); dev = os.environ.get('DEV', 'cuda:0'); many = ThreadPoolExecutor(12); OUT_ = g('dir', 'out/finale'); NAME = 'p' if g('air', 1) else 'q';          # air=0: a quick look without haze, needs no card
cut = lambda s, a, b: s[s.index(a):s.index(b)]
exec(compile(cut(src, 'def rows(', 'def shadow_top('), 'filmcomp.py', 'exec')); exec(compile(cut(src, 'def pack(', '@wp.struct\nclass Air'), 'filmcomp.py', 'exec')); exec(compile(cut(src, 'r_ = np.random.default_rng(8)', 'L = land(dev); a = Air()'), 'filmcomp.py', 'exec'))


def shadow_top(n, s):
    """Up to which height a spot lies in the shadow of the mountains, seen from the light s."""
    x0, y0, d, nx, ny = grid(n); z = np.load(f'{DATA}/{n}.npy').astype(np.float32); a = s[:2] / np.linalg.norm(s[:2]); t = s[2] / np.linalg.norm(s[:2]); k = 1.
    while k * d < 14000: M = np.float32([[1, 0, a[0] * k], [0, 1, a[1] * k]]); z = np.maximum(z, cv2.warpAffine(z, M, (nx, ny), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=-1e4) - k * d * t); k *= 2
    return z


@wp.struct
class Air:
    e0: Lev          # shadows of the evening, near and far
    e1: Lev
    n0: Lev          # shadows of the moon
    n1: Lev
    m0: Lev          # the light of the band in the air, near and far
    f0: Lev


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
def march(o: wp.array2d(dtype=wp.vec4), D: wp.array2d(dtype=wp.vec3), dist: wp.array2d(dtype=float), eye: wp.vec3, L: Land, a: Air, s1: wp.vec3, s2: wp.vec3, evening: float, moon: float, mist: float, dens: float, n: int):
    j, i = wp.tid(); q = D[j, i]; T = float(1.); C = wp.vec3(0., 0., 0.); tm = wp.min(dist[j, i], 90000.); g = .55; t0 = float(0.)
    p1 = .32 + .68 * (1. - g * g) / wp.pow(1. + g * g - 2. * g * wp.dot(q, s1), 1.5) * .5; p2 = .32 + .68 * (1. - g * g) / wp.pow(1. + g * g - 2. * g * wp.dot(q, s2), 1.5) * .5
    for s in range(n):
        w = (float(s) + 1.) / float(n); t1 = tm * w * w; dt = t1 - t0; t = .5 * (t0 + t1); t0 = t1; p = eye + q * t; near = inside(a.m0, p[0], p[1]) > .5; gz = height(L, p[0], p[1]); up = wp.max(p[2] - gz, 0.); rho = dens * wp.exp(-wp.max(p[2] + 60., 0.) / 950.)
        if up < 260. and t < 16000.: v = puff(p * (1. / 260.)) * .6 + puff(p * (1. / 95.)) * .4; rho = rho + mist * dens * wp.smoothstep(.46, .78, v) * wp.exp(-up / 38.) * wp.smoothstep(170., -40., p[2])
        e = float(0.); h1 = float(0.); h2 = float(0.)
        if near: e = bil(a.m0, p[0], p[1]); h1 = bil(a.e0, p[0], p[1]); h2 = bil(a.n0, p[0], p[1])
        else: e = bil(a.f0, p[0], p[1]); h1 = bil(a.e1, p[0], p[1]); h2 = bil(a.n1, p[0], p[1])
        e = e * evening; J1 = wp.vec3(1.18, .76, .42) * (wp.smoothstep(-25., 45., p[2] - h1) * p1) + wp.vec3(.38, .285, .185); J2 = wp.vec3(.062, .073, .094) * (wp.smoothstep(-25., 45., p[2] - h2) * p2) + wp.vec3(.013, .021, .043)
        J = J1 * e + (J2 * moon + wp.vec3(.017, .027, .054) * (1. - moon)) * (1. - e); k = wp.exp(-rho * dt); C = C + J * (T * (1. - k)); T = T * k
    o[j, i] = wp.vec4(C[0], C[1], C[2], T)


AIR = g('air', 1); a = Air(); E, M_ = sun_dir(9., -60.), sun_dir(MOON['elev'], MOON['az'])
if AIR: L = land(dev); a.e0, a.e1, a.n0, a.n1 = (pack(n, shadow_top(n, s)) for s in (E, M_) for n in ('mid', 'far')); a.m0, a.f0 = (pack(n, cv2.GaussianBlur(np.load(f'{DATA}/day_band_{n}.npy').astype(np.float32), (0, 0), 1100. / LEVELS[n][4]) * .9) for n in ('mid', 'far'))


def both(d):
    """The sky of the night, and what the evening adds to it."""
    D, N, w, b = sky_.parts(d); return (N * b).astype(np.float32), ((D - N) * w * b).astype(np.float32)


smoke_src = cut(com, 'def smoke(img):', "if SHOT in ('village', 'moon')").replace("mk = f'{DATA}/build{tag}/vil_mask.npy'; mask = np.load(mk) if os.path.exists(mk) else None", "mask = None").replace("up = np.log(hh + 1.6) * 3.4", "up = np.log(hh + 1.6) * 3.4 - 1.15 * now")


def read(k): ch = {n: v for q in OpenEXR.File(f'{OUT_}/e_{k:04d}.exr', separate_channels=True).parts for n, v in q.channels.items()}; find = lambda end: next(ch[n].pixels for n in ch if n.endswith(end)).astype(np.float32); aov = lambda k_: next(ch[n].pixels for n in ch if k_ in n.split('.')).astype(np.float32); return find('Combined.A'), np.dstack([find('Combined.' + c) for c in 'RGB']), np.where((h := aov('hit')) > .01, aov('far') / np.maximum(h, .01) * 1e5, 1.6e5).astype(np.float32)


def finish(k, A, rgb, away):
    now = (k - 1) / FPS; H, W = A.shape; c = cam(now); v = values(now); r, u, f = cam_axes(c); tx = 18 / c['lens']; ty = tx * 9 / 16; x0, x1, y0, y1 = [float(q) for q in args.get('crop', '0,1,0,1').split(',')]; U, V = np.meshgrid(((x0 + (np.arange(W) + .5) / W * (x1 - x0)) * 2 - 1).astype(np.float32), (1 - (y0 + (np.arange(H) + .5) / H * (y1 - y0)) * 2).astype(np.float32))
    D = f.astype(np.float32) + U[..., None] * (tx * r).astype(np.float32) + V[..., None] * (ty * u).astype(np.float32); dl = np.linalg.norm(D, axis=2); D = D / dl[..., None]; dist = np.minimum(away, 1.6e5).astype(np.float32); ev, mo = v['evening'], v['moon']; turned = float(ss(now, 22.4, 25.4)); md = v['moon_from'].astype(np.float32)
    o = np.zeros((H, W, 4), np.float32); o[..., 3] = 1
    if AIR: o = wp.zeros((H, W), dtype=wp.vec4, device=dev); wp.launch(march, (H, W), [o, wp.array(D, dtype=wp.vec3, device=dev), wp.array(dist, dtype=float, device=dev), wp.vec3(*[float(q) for q in c['pos']]), L, a, wp.vec3(*[float(q) for q in E]), wp.vec3(*[float(q) for q in md]), ev, mo, 5. + 19. * turned, 3.2e-5, 110], device=dev); o = o.numpy()
    air, T = o[..., :3], np.clip(o[..., 3:], 0, 1)
    d2 = D.copy(); d2[..., 2] = np.where(D[..., 2] < 0, D[..., 2] * (1 - turned), D[..., 2]); q = rows(lambda d: np.concatenate(both(d.astype(np.float64)), -1), d2); bg = q[..., :3] + q[..., 3:] * ev; ang = np.degrees(np.arccos(np.clip(D @ md, -1, 1))); a3 = np.clip(A, 0, 1)[..., None]
    if mo > 0 or v['ball'] > 0:
        off = np.maximum(ang - MOON['size'] / 2, 0); ring = (.022 * np.exp(-off / .9) + .011 * np.exp(-off / 4.5) + .007 * np.exp(-off / 17.))[..., None] * np.float32([.82, .90, 1.]); bg = bg + ring * mo
        lost = (.62 * ss(dist, 8500, 19000) * (A > .02) * ss(ang, MOON['size'] / 2 + .2, MOON['size'] / 2 + .6) * mo * (dist < 6e4 * 1.2))[..., None].astype(np.float32); lost = lost * (1 - veil(k, dist, ang)[..., None]); rgb = rgb * (1 - lost) + bg * np.float32([.80, .95, 1.10]) * a3 * lost
    lum = bg @ np.float32([.21, .72, .07]); st = stars_(H, W, r, u, f, tx, ty, (x0, x1, y0, y1), turning(cam, now, W / (x1 - x0), tx, ty, .5 / FPS)) * ((1 - np.clip(A, 0, 1))**(2 - turned))[..., None].astype(np.float32); bg = bg + st * ss(D[..., 2], .015, .12)[..., None].astype(np.float32) * np.exp(-lum / .055)[..., None].astype(np.float32); img = rgb * T + air * a3 + bg * (1 - a3)
    if now > 24.2 and os.path.exists(f'{DATA}/village_lights.npz'):
        ns = dict(globals(), c=c, U=U, V=V, W=W * (1 / (x1 - x0)), tx=tx, ty=ty, r=r, u=u, f=f, dist=dist, now=now, g=lambda k_, d_: d_); exec(compile(smoke_src, 'comp.py', 'exec'), ns); img = ns['smoke'](img.astype(np.float32).copy())
    rr = np.hypot(U, V * 9 / 16) / 1.147; img = (img * (1 - .16 * rr**3)[..., None] * 2**.75).astype(np.float32); out = rows(aces, img); rng = np.random.default_rng(1000 + k); gr = cv2.GaussianBlur(rng.standard_normal((H, W), np.float32), (0, 0), .7); out = np.clip(out + (gr / gr.std() * .0045)[..., None] * (1 - .5 * out), 0, 1)
    cv2.imwrite(f'{OUT_}/part_{k:04d}.png', (out[..., ::-1] * 255 + rng.random((H, W, 1), np.float32) - .5).clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(f'{OUT_}/part_{k:04d}.png', f'{OUT_}/{NAME}_{k:04d}.png')
    if not g('keep', 1): os.remove(f'{OUT_}/e_{k:04d}.exr')
    return out


def veil(k, dist, ang): return 0. * dist          # nothing of the scrap itself lies where the farthest hills sink away
def stars_(H, W, r, u, f, tx, ty, c, path=()):
    if tuple(c) == (0., 1., 0., 1.): return stars(H, W, r, u, f, tx, ty, path=path)
    x0, x1, y0, y1 = c; fw, fh = int(round(W / (x1 - x0))), int(round(H / (y1 - y0))); i, j = int(round(x0 * fw)), int(round(y0 * fh)); return np.pad(stars(fh, fw, r, u, f, tx, ty, path=path), ((0, H), (0, W), (0, 0)))[j:j + H, i:i + W]


if g('loop', 0):          # beside the drawing, without the card: takes every picture whose turn it is (slot of slots) until the file `enough` lies there
    mine = lambda: [k for k in range(g('from', 1), g('to', 9999) + 1) if k % g('slots', 1) == g('slot', 0) and os.path.exists(f'{OUT_}/e_{k:04d}.exr') and not os.path.exists(f'{OUT_}/{NAME}_{k:04d}.png')]; print('ready', flush=True)
    while True:
        over = os.path.exists(f'{OUT_}/enough'); now_ = mine()
        if now_:
            k = now_[0]; t2 = time.time()
            try: finish(k, *read(k)); print(f'{k} finished in {time.time() - t2:.0f} s', flush=True)
            except FileNotFoundError: print(f'{k} was finished by another one', flush=True); time.sleep(1)
        elif over: break
        else: time.sleep(3)
    sys.exit()
todo = [k for k in range(g('from', 1), g('to', 9999) + 1) if os.path.exists(f'{OUT_}/e_{k:04d}.exr') and not os.path.exists(f'{OUT_}/{NAME}_{k:04d}.png')]; io = ThreadPoolExecutor(3); ahead = {}; n = 0; t1 = time.time(); print(f'ready {t1-t0:.1f} s, {len(todo)} pictures', flush=True)
for q_, k in enumerate(todo):
    if n and time.time() - t1 + (time.time() - t1) / n > g('stop', 540): print('time is up', flush=True); break
    for j in todo[q_:q_ + 4]: ahead.setdefault(j, io.submit(read, j))
    A, rgb, away = ahead.pop(k).result(); out = finish(k, A, rgb, away); n += 1; print(f'{k} ({(k - 1) / FPS:.2f} s) mean {out.mean():.4f} middle {np.median(out):.4f}', flush=True)
print(f'{n} pictures finished, {(time.time()-t1)/max(n,1):.2f} s each', flush=True)
