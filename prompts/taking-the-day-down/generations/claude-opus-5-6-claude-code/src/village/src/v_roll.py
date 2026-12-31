"""As roll.py, for the village: with the real houses, their lit windows and the turning weathercock, and with the fine piece of cloth (drape.py) in place of the big net where it lies.
python v_roll.py <big movement> fine=<name> [w=960] [every=1] [times=14.2,14.5 out=...]     writes <out>.mp4 and <out>_strip.png"""
import glob, os, subprocess, sys, time
import numpy as np, cv2, warp as wp
from layout import *
import vane as VN
from village import NAMES
from land import *
from sheet import faces

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); W = g('w', 960); Hh = W * 9 // 16; every = g('every', 1); out = kv.get('out', f'{OUT}/roll/{tag}'); os.makedirs(os.path.dirname(out), exist_ok=True); t0 = time.time()


@wp.kernel
def norms(x: wp.array(dtype=wp.vec3), n0: int, n1: int, o: wp.array(dtype=wp.vec3)):
    k = wp.tid(); j = k // n1; i = k % n1; a = x[j * n1 + wp.min(i + 1, n1 - 1)] - x[j * n1 + wp.max(i - 1, 0)]; b = x[wp.min(j + 1, n0 - 1) * n1 + i] - x[wp.max(j - 1, 0) * n1 + i]; o[k] = wp.normalize(wp.cross(a, b))


@wp.kernel
def shoot(img: wp.array2d(dtype=wp.vec3), L: Land, C: Land, cloth: wp.uint64, nrm: wp.array(dtype=wp.vec3), eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, sun: wp.vec3, back: wp.array(dtype=float), lk: Lev, hm: wp.uint64, hcol: wp.array(dtype=wp.vec4), hn: int, lx: float, ly: float, fy: float):
    j, i = wp.tid(); H = img.shape[0]; W = img.shape[1]; q = wp.normalize(F + R * ((float(i) + .5) / float(W) * 2. - 1.) * tx + U * (1. - (float(j) + .5) / float(H) * 2.) * ty); t = float(60.); hit = int(0)
    for n in range(1200):
        p = eye + q * t; h = p[2] - height(C, p[0], p[1])
        if h < .0005 * t: hit = 1; break
        t = t + wp.max(.34 * h, .0006 * t)
        if t > 90000. or p[2] > 3000.: break
    az = wp.atan2(q[0], q[1]); dw = wp.smoothstep(.50, -.45, az); el = wp.max(q[2], 0.); sky = wp.lerp(wp.vec3(.016, .026, .060), wp.lerp(wp.vec3(.90, .55, .30), wp.vec3(.05, .09, .22), wp.smoothstep(0., .22, el)), dw * wp.smoothstep(.75, .0, el)); col = sky
    horn = int(0); hq = wp.vec3(0., 0., 1.); hc = wp.vec4(0., 0., 0., 0.)
    if hn == 1:
        hr = wp.mesh_query_ray(hm, eye, q, t)
        if hr.result: t = hr.t; horn = 1; hit = 1; hq = hr.normal; hc = hcol[hr.face]
        if wp.dot(hq, q) > 0.: hq = -hq
    if hit == 1:
        p = eye + q * t; e = wp.max(.4, .0012 * t); x = p[0]; y = p[1]; z = height(C, x, y); bare = height(L, x, y); nn = wp.normalize(wp.vec3(height(C, x - e, y) - height(C, x + e, y), height(C, x, y - e) - height(C, x, y + e), 2. * e)); m = float(0.)
        if horn == 1: nn = hq; z = p[2]; bare = z
        see = wp.mesh_query_ray(cloth, p - q * .05, -q, 1200.)          # day is whatever is seen through the silk: so hem and light are one line in every picture
        if see.result: m = 1.
        elif x < lx - (y - ly) * .58 and y > ly - .5 * (lx - x) or y > fy and x < 1100.: m = 1.
        s = float(14.); lit = float(1.)
        if m > 0.:
            for n in range(120):
                o = p + sun * s; h = o[2] - height(L, o[0], o[1]); lit = wp.min(lit, .5 + h / (.012 * s))
                if lit <= 0. or o[2] > 1400.: break
                s = s + wp.max(7., .34 * wp.abs(h))
        lit = wp.clamp(lit, 0., 1.); snow = wp.smoothstep(.56, .74, nn[2]) * wp.smoothstep(1.6, .4, z - bare); alb = wp.lerp(wp.vec3(.10, .09, .08), wp.vec3(.78, .80, .84), snow)
        if z - bare > 1.: alb = wp.vec3(.035, .045, .030)
        if horn == 1: alb = wp.vec3(hc[0], hc[1], hc[2])
        day = wp.vec3(3.3, 2.1, 1.05) * lit * wp.max(0., wp.dot(nn, sun)) + wp.vec3(.26, .26, .32) * (.5 + .5 * nn[2]); night = wp.vec3(.040, .062, .125) * (.35 + .65 * nn[2]) + wp.vec3(.03, .04, .065) * wp.max(0., nn[0] * .5 - nn[1] * .3 + nn[2] * .4)
        col = wp.cw_mul(alb, wp.lerp(night, day, m)) + wp.vec3(1.1, .72, .30) * (hc[3] if horn == 1 else 0.); wa = bil(lk, x, y) * inside(lk, x, y); fr = .06 + .8 * wp.pow(1. + q[2], 5.); col = wp.lerp(col, wp.lerp(wp.vec3(.010, .020, .045) + wp.vec3(.03, .05, .10) * fr, wp.vec3(.16, .09, .03) + wp.vec3(1.3, .78, .36) * fr, m), wa); f = 1. - wp.exp(-t / 17000.); col = wp.lerp(col, wp.lerp(wp.vec3(.03, .05, .10), wp.vec3(.78, .52, .33), m), f)
    r = wp.mesh_query_ray(cloth, eye, q, t + .05)
    if r.result:
        ms = wp.mesh_get(cloth); a0 = ms.indices[r.face * 3]; b0 = ms.indices[r.face * 3 + 1]; c0 = ms.indices[r.face * 3 + 2]; cn = wp.normalize(wp.normalize(nrm[a0]) * r.u + wp.normalize(nrm[b0]) * r.v + wp.normalize(nrm[c0]) * (1. - r.u - r.v)); bk = back[a0] * r.u + back[b0] * r.v + back[c0] * (1. - r.u - r.v)
        if wp.dot(cn, q) > 0.: cn = -cn
        cp = eye + q * r.t; sh = wp.mesh_query_ray(cloth, cp + sun * .5 + cn * .15, sun, 700.); li = 1.
        if sh.result: li = .45
        s2 = float(12.)
        for n in range(90):
            o = cp + sun * s2; h = o[2] - height(L, o[0], o[1])
            if h < 0.: li = 0.; break
            if o[2] > 1400.: break
            s2 = s2 + wp.max(7., .36 * h)
        c1 = wp.abs(wp.dot(cn, q)); base = wp.lerp(.40, .66, wp.smoothstep(60., 420., bk)); op = 1. - wp.pow(base, 1. / wp.max(c1, .12)); f1 = wp.dot(cn, sun); hv = wp.normalize(sun - q); sc = wp.cw_mul(wp.vec3(.93, .76, .50), wp.vec3(3.3, 2.1, 1.05) * li * (.62 * wp.max(f1, 0.) + .46 * wp.max(-f1, 0.)) + wp.vec3(.26, .26, .32) * (.5 + .5 * wp.abs(cn[2]))) + wp.vec3(3., 2., 1.1) * li * .30 * wp.pow(wp.max(0., wp.dot(cn, hv)), 22.)
        fs = 1. - wp.exp(-r.t / 17000.); sc = wp.lerp(sc, wp.vec3(.78, .52, .33), fs); col = wp.lerp(col, sc, op)
    img[j, i] = col


ALB = dict(plaster=(.62, .56, .47, 0), wood=(.12, .07, .04, 0), board=(.2, .12, .07, 0), stone=(.3, .28, .25, 0), shingle=(.06, .055, .055, 0), snow=(.8, .82, .86, 0), lit=(.4, .3, .2, 1.), dark=(.02, .02, .03, 0), paint=(.1, .1, .07, 0), iron=(.03, .03, .03, 0), gold=(.95, .62, .20, .10), ice=(.7, .75, .8, 0), white=(.65, .63, .58, 0))
q = np.load(f'{DATA}/village_meshes.npz'); VV, FF, CC, k0 = [], [], [], 0; vane0 = np.load(f'{DATA}/village_lights.npz')['vane']; turns = []
for m in NAMES:
    if m + '_v' not in q or m == 'ice': continue
    v_, f_ = q[m + '_v'], q[m + '_f']; t_ = v_[:, 2] > vane0[2] - .5 if m in ('gold', 'iron') else np.zeros(len(v_), bool); VV.append(v_); turns.append(t_ & (np.hypot(v_[:, 0] - vane0[0], v_[:, 1] - vane0[1]) < 6)); FF += [f_[:, [0, 1, 2]] + k0, f_[:, [0, 2, 3]] + k0]; CC += [np.tile(np.float32(ALB[m]), (2 * len(f_), 1))]; k0 += len(v_)
VV, FF, CC, TURN = np.concatenate(VV).astype(np.float32), np.concatenate(FF).astype(np.int32), np.concatenate(CC), np.concatenate(turns); hpts = wp.array(VV, dtype=wp.vec3, device=dev); HM = wp.Mesh(points=hpts, indices=wp.array(FF.ravel(), dtype=int, device=dev)); HC = wp.array(CC, dtype=wp.vec4, device=dev)


def turned(t):
    a = np.radians(VN.turned(t)); V = VV.copy(); r = V[TURN, :2] - vane0[:2]; V[TURN, :2] = vane0[:2] + np.stack([r[:, 0] * np.cos(a) + r[:, 1] * np.sin(a), -r[:, 0] * np.sin(a) + r[:, 1] * np.cos(a)], 1); return V


Q = np.load(f'{DATA}/pull/{tag}/meta.npz'); fine = kv.get('fine'); L, C = land(dev), land(dev, pre='canopy_')
rf, vl, cn_ = (np.load(f'{DATA}/{n}.npy').astype(np.float32) for n in ('roofs_village', 'village', 'canopy_village')); C.v = level('village', dev, np.where(cv2.dilate((rf > vl + .35).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, vl, cn_))          # houses are there as themselves
want_t = [float(v) for v in kv['times'].split(',')] if 'times' in kv else list(np.arange(g('from', 13.2), g('to', 16.9) + 1e-6, g('every', 1) / 30)); thin = g('thin', 1); W2 = g('sw', 640)
from drape import Big, key
b0 = np.minimum(np.broadcast_to(Q['back'], Q['back'].shape), Q['side']); n0, n1 = b0.shape
if fine:
    Z = np.load(f'{DATA}/pull/{fine}/fine.npz'); i0, cols, rows = (int(Z[k]) for k in ('i0', 'cols', 'rows')); par_ = __import__('json').loads(str(Z['par'])); big = Big(tag, i0, cols, rows, par_['clock']); VN.CATCH, VN.SLIP = float(par_['grab']), float(par_['slip']); m0, m1 = Z['back'].shape
    idx = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]); hole = np.zeros((n0 - 1, n1 - 1), bool); hole[:rows, i0:i0 + cols] = True; a_ = idx[~hole].ravel(); F1 = np.stack([a_, a_ + 1, a_ + n1 + 1, a_, a_ + n1 + 1, a_ + n1], -1).reshape(-1); F2 = faces(m0, m1) + n0 * n1; F_ = np.r_[F1, F2].astype(np.int32); band = Z['band'][..., None]; band = band * band * (3 - 2 * band); bk_ = np.r_[b0.ravel(), np.minimum(Z['back'], Z['side']).ravel()]
else: big = Big(tag, 4, 8, 8, kv.get('clock', '')); F_ = faces(n0, n1); bk_ = b0.ravel()


@wp.kernel
def norm2(x: wp.array(dtype=wp.vec3), f: wp.array(dtype=int), o: wp.array(dtype=wp.vec3)): k = wp.tid(); a = f[3 * k]; b = f[3 * k + 1]; c = f[3 * k + 2]; n = wp.cross(x[b] - x[a], x[c] - x[a]); wp.atomic_add(o, a, n); wp.atomic_add(o, b, n); wp.atomic_add(o, c, n)


@wp.kernel
def above(p: wp.array(dtype=wp.vec3), L: Land, gap: float): k = wp.tid(); q = p[k]; p[k] = wp.vec3(q[0], q[1], wp.max(q[2], height(L, q[0], q[1]) + gap))


FLOOR = land(dev, pre='canopy_', dilate=dict(near=1, mid=1))
def sheet_at(t): P, X = sheet_(t); a = wp.array(P, dtype=wp.vec3, device=dev); wp.launch(above, len(P), [a, FLOOR, .25], device=dev); return a.numpy(), X
def sheet_(t):
    X = big.coarse(t)
    if not fine: return X.reshape(-1, 3).astype(np.float32), X
    Y = np.load(f'{DATA}/pull/{fine}/f_{int(round(t * 60 / 2)) * 2:04d}.npy'); S = big.fine(t).numpy(); return np.concatenate([X.reshape(-1, 3), (Y * (1 - band) + S * band).reshape(-1, 3)]).astype(np.float32), X


P0, X0_ = sheet_at(want_t[0]); pts = wp.array(P0, dtype=wp.vec3, device=dev); ia = wp.array(F_, dtype=int, device=dev); mesh = wp.Mesh(points=pts, indices=ia); nr = wp.zeros(len(P0), dtype=wp.vec3, device=dev); back = wp.array(bk_.astype(np.float32), dtype=float, device=dev); img = wp.zeros((Hh, W), dtype=wp.vec3, device=dev); sun = wp.vec3(*sun_dir()); LK = level('lake', dev, np.load(f'{DATA}/cover_lake.npz')['lake']); ks = []
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{Hh}', '-r', f"{30 / g('every', 1):.4f}", '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out + '.mp4'], stdin=subprocess.PIPE) if 'times' not in kv else None; strip = g('strip', 18); pick_ = set(np.round(np.linspace(0, len(want_t) - 1, min(strip, len(want_t)))).astype(int))
for k, t in enumerate(want_t):
    P1, XP = sheet_at(t); pts.assign(P1); mesh.refit(); nr.zero_(); wp.launch(norm2, len(F_) // 3, [pts, ia, nr], device=dev); hpts.assign(turned(t)); HM.refit(); c = flight(t)
    if 'cam' in kv: q_ = [float(v) for v in kv['cam'].split(',')]; v_ = np.array(q_[3:6]) - q_[:3]; c = dict(c, pos=tuple(q_[:3]), yaw=np.degrees(np.arctan2(v_[0], v_[1])), pitch=np.degrees(np.arctan2(v_[2], np.hypot(v_[0], v_[1]))), lens=q_[6])
    r, u, f = cam_axes(c); tx = 18 / c['lens']; wp.launch(shoot, (Hh, W), [img, L, C, mesh.id, nr, wp.vec3(*c['pos']), wp.vec3(*r), wp.vec3(*u), wp.vec3(*f), tx, tx * Hh / W, sun, back, LK, HM.id, HC, 1, float(XP[0, 0, 0]), float(XP[0, 0, 1]), float(XP[-1, 0, 1])], device=dev)
    im = img.numpy(); im = im / (1 + .6 * im); im = (np.clip(im * 1.25, 0, 1)**(1 / 2.2) * 255).astype(np.uint8)[..., ::-1].copy(); ff and ff.stdin.write(im.tobytes())
    if k in pick_ or 'times' in kv: q = cv2.resize(im, (W2, W2 * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(q, f'{t:.2f} s', (14, 32), cv2.FONT_HERSHEY_SIMPLEX, .9, (255, 255, 255), 2); ks.append(q)
if ff: ff.stdin.close(); ff.wait()
C_ = g('columns', 3); ks += [ks[0] * 0] * (-len(ks) % C_); cv2.imwrite(out + '_strip.jpg', np.vstack([np.hstack(ks[a:a + C_]) for a in range(0, len(ks), C_)]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(f'{out} {len(want_t)} pictures, {time.time()-t0:.1f} s', flush=True)
