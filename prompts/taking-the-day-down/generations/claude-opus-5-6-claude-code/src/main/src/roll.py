"""Fast film of the moving silk, without Blender: land with forest, day and night asked straight from the cloth, shadows, haze.
python roll.py <tag> [w=960] [every=1] [out=out/roll/<tag>]     writes <out>.mp4, <out>_strip.png (12 moments) and <out>_slit.png (columns of the picture over time)"""
import glob, os, subprocess, sys, time
import numpy as np, cv2, warp as wp
from layout import *
from land import *
from sheet import faces

wp.config.quiet = True; wp.init(); dev = 'cuda:0'; tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); W = g('w', 960); Hh = W * 9 // 16; every = g('every', 1); out = kv.get('out', f'{OUT}/roll/{tag}'); os.makedirs(os.path.dirname(out), exist_ok=True); t0 = time.time()


@wp.kernel
def norms(x: wp.array(dtype=wp.vec3), n0: int, n1: int, o: wp.array(dtype=wp.vec3)):
    k = wp.tid(); j = k // n1; i = k % n1; a = x[j * n1 + wp.min(i + 1, n1 - 1)] - x[j * n1 + wp.max(i - 1, 0)]; b = x[wp.min(j + 1, n0 - 1) * n1 + i] - x[wp.max(j - 1, 0) * n1 + i]; o[k] = wp.normalize(wp.cross(a, b))


@wp.kernel
def shoot(img: wp.array2d(dtype=wp.vec3), L: Land, C: Land, cloth: wp.uint64, nrm: wp.array(dtype=wp.vec3), eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, sun: wp.vec3, back: wp.array(dtype=float), lk: Lev, hm: wp.uint64, hn: int, lx: float, ly: float, fy: float):
    j, i = wp.tid(); H = img.shape[0]; W = img.shape[1]; q = wp.normalize(F + R * ((float(i) + .5) / float(W) * 2. - 1.) * tx + U * (1. - (float(j) + .5) / float(H) * 2.) * ty); t = float(60.); hit = int(0)
    for n in range(1200):
        p = eye + q * t; h = p[2] - height(C, p[0], p[1])
        if h < .0005 * t: hit = 1; break
        t = t + wp.max(.34 * h, .0006 * t)
        if t > 90000. or p[2] > 3000.: break
    az = wp.atan2(q[0], q[1]); dw = wp.smoothstep(.50, -.45, az); el = wp.max(q[2], 0.); sky = wp.lerp(wp.vec3(.016, .026, .060), wp.lerp(wp.vec3(.90, .55, .30), wp.vec3(.05, .09, .22), wp.smoothstep(0., .22, el)), dw * wp.smoothstep(.75, .0, el)); col = sky
    horn = int(0); hq = wp.vec3(0., 0., 1.)
    if hn == 1:
        hr = wp.mesh_query_ray(hm, eye, q, t)
        if hr.result: t = hr.t; horn = 1; hit = 1; hq = hr.normal
        if wp.dot(hq, q) > 0.: hq = -hq
    if hit == 1:
        p = eye + q * t; e = wp.max(.4, .0012 * t); x = p[0]; y = p[1]; z = height(C, x, y); bare = height(L, x, y); nn = wp.normalize(wp.vec3(height(C, x - e, y) - height(C, x + e, y), height(C, x, y - e) - height(C, x, y + e), 2. * e)); m = float(0.)
        if horn == 1: nn = hq; z = p[2]; bare = z
        see = wp.mesh_query_ray(cloth, p + q * 3., -q, 1200.)          # day is whatever is seen through the silk: so hem and light are one line in every picture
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
        day = wp.vec3(3.3, 2.1, 1.05) * lit * wp.max(0., wp.dot(nn, sun)) + wp.vec3(.26, .26, .32) * (.5 + .5 * nn[2]); night = wp.vec3(.040, .062, .125) * (.35 + .65 * nn[2]) + wp.vec3(.03, .04, .065) * wp.max(0., nn[0] * .5 - nn[1] * .3 + nn[2] * .4)
        col = wp.cw_mul(alb, wp.lerp(night, day, m)); wa = bil(lk, x, y) * inside(lk, x, y); fr = .06 + .8 * wp.pow(1. + q[2], 5.); col = wp.lerp(col, wp.lerp(wp.vec3(.010, .020, .045) + wp.vec3(.03, .05, .10) * fr, wp.vec3(.16, .09, .03) + wp.vec3(1.3, .78, .36) * fr, m), wa); f = 1. - wp.exp(-t / 17000.); col = wp.lerp(col, wp.lerp(wp.vec3(.03, .05, .10), wp.vec3(.78, .52, .33), m), f)
    r = wp.mesh_query_ray(cloth, eye, q, t + 4.)
    if r.result:
        ms = wp.mesh_get(cloth); a0 = ms.indices[r.face * 3]; b0 = ms.indices[r.face * 3 + 1]; c0 = ms.indices[r.face * 3 + 2]; cn = wp.normalize(nrm[a0] * r.u + nrm[b0] * r.v + nrm[c0] * (1. - r.u - r.v)); bk = back[a0] * r.u + back[b0] * r.v + back[c0] * (1. - r.u - r.v)
        if wp.dot(cn, q) > 0.: cn = -cn
        cp = eye + q * r.t; sh = wp.mesh_query_ray(cloth, cp + sun * 1.6 + cn * .4, sun, 700.); li = 1.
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


Q = np.load(f'{DATA}/pull/{tag}/meta.npz'); fl = [f for f in sorted(glob.glob(f'{DATA}/pull/{tag}/x_*.npy')) if g('from', -1.) <= int(f[-8:-4]) / 60 <= g('to', 1e9)][::every]; thin = g('thin', 2 if Q['back'].shape[0] < 1500 else 4); L, C = land(dev), land(dev, pre='canopy_'); X = np.load(fl[0])[::thin, ::thin]; n0, n1 = X.shape[:2]; pts = wp.array(X.reshape(-1, 3), dtype=wp.vec3, device=dev); mesh = wp.Mesh(points=pts, indices=wp.array(faces(n0, n1), dtype=int, device=dev)); nr = wp.zeros(n0 * n1, dtype=wp.vec3, device=dev); back = wp.array(np.minimum(Q['back'], Q['side'])[::thin, ::thin].ravel(), dtype=float, device=dev); img = wp.zeros((Hh, W), dtype=wp.vec3, device=dev); sun = wp.vec3(*sun_dir()); LK = level('lake', dev, np.load(f'{DATA}/cover_lake.npz')['lake']); TH = np.load(f'{DATA}/thorns.npz'); HM = wp.Mesh(points=wp.array(TH['V'], dtype=wp.vec3, device=dev), indices=wp.array(TH['F'].ravel(), dtype=int, device=dev))
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{Hh}', '-r', f'{60 / (int(fl[1][-8:-4]) - int(fl[0][-8:-4])) if len(fl) > 1 else 1:.4f}', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out + '.mp4'], stdin=subprocess.PIPE); slits = {.30: [], .47: [], .62: [], .78: []}; keep = {}; want = {fl[int(round(k))] for k in np.linspace(0, len(fl) - 1, g('strip', 12))}
for k, p in enumerate(fl):
    t = int(os.path.basename(p)[2:-4]) / 60; XP = np.load(p); pts.assign(XP[::thin, ::thin].reshape(-1, 3)); mesh.refit(); wp.launch(norms, n0 * n1, [pts, n0, n1, nr], device=dev); c = flight(t)
    if 'cam' in kv: q_ = [float(v) for v in kv['cam'].split(',')]; v_ = np.array(q_[3:6]) - q_[:3]; c = dict(c, pos=tuple(q_[:3]), yaw=np.degrees(np.arctan2(v_[0], v_[1])), pitch=np.degrees(np.arctan2(v_[2], np.hypot(v_[0], v_[1]))), lens=q_[6])          # from one fixed place: x,y,z, looking at x,y,z, lens
    if 'lift' in kv: b_ = float(np.radians(c['yaw'])); q_ = g('behind', 0.); c = dict(c, pos=(c['pos'][0] - q_ * np.sin(b_) + g('dx', 0.), c['pos'][1] - q_ * np.cos(b_), c['pos'][2] + g('lift', 0.)), pitch=c['pitch'] + g('down', 0.), yaw=c['yaw'] + g('dyaw', 0.), lens=g('lens', float(c['lens'])))          # trying out another camera
    if 'aim' in kv: import thorns; m_ = list(thorns.HORNS).index(int(kv['aim'])); v_ = thorns.axis(m_, thorns.horn(m_)[4]) - np.array(c['pos']); c = dict(c, yaw=np.degrees(np.arctan2(v_[0], v_[1])), pitch=np.degrees(np.arctan2(v_[2], np.hypot(v_[0], v_[1]))), lens=g('lens', 150.))          # through a long lens at the place where a horn holds the hem
    r, u, f = cam_axes(c); tx = 18 / c['lens']; wp.launch(shoot, (Hh, W), [img, L, C, mesh.id, nr, wp.vec3(*c['pos']), wp.vec3(*r), wp.vec3(*u), wp.vec3(*f), tx, tx * Hh / W, sun, back, LK, HM.id, int(g('horns', 1)), float(XP[0, 0, 0]), float(XP[0, 0, 1]), float(XP[-1, 0, 1])], device=dev)
    im = img.numpy(); im = im / (1 + .6 * im); im = (np.clip(im * 1.25, 0, 1)**(1 / 2.2) * 255).astype(np.uint8)[..., ::-1].copy(); ff.stdin.write(im.tobytes()); [slits[s].append(im[:, int(s * W)]) for s in slits]
    if p in want: q = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA); cv2.putText(q, f'{t:.2f} s', (14, 32), cv2.FONT_HERSHEY_SIMPLEX, .9, (255, 255, 255), 2); keep[p] = q
ff.stdin.close(); ff.wait(); ks = [keep[p] for p in sorted(keep)]; cv2.imwrite(out + '_strip.png', np.vstack([np.hstack(ks[a:a + 3]) for a in range(0, len(ks) - 2, 3)])); cv2.imwrite(out + '_slit.png', np.hstack([np.pad(np.stack(v, 1), ((0, 0), (0, 8), (0, 0))) for v in slits.values()])); print(f'{out}.mp4 {len(fl)} pictures, {time.time()-t0:.1f} s', flush=True)
