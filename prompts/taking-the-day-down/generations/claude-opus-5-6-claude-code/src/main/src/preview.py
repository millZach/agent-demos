"""Fast look from the camera, without Blender: land, day and night, shadows, haze.
python preview.py out.png [width] [key=value ...]   keys: x y z yaw pitch lens elev day(1 = all day, 0 = split)"""
import os, sys, time
import numpy as np, cv2, warp as wp
from layout import *

wp.config.quiet = True; wp.init(); dev = 'cuda:0'
out = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 1280; kv = dict(a.split('=') for a in sys.argv[3:]); g = lambda k, d: float(kv.get(k, d))
c = dict(CAM); c['pos'] = (g('x', c['pos'][0]), g('y', c['pos'][1]), g('z', c['pos'][2])); c['yaw'] = g('yaw', c['yaw']); c['pitch'] = g('pitch', c['pitch']); c['lens'] = g('lens', c['lens'])
Hh = W * 9 // 16; names = [n for n in ('hero', 'near', 'mid', 'far') if os.path.exists(f'{DATA}/{n}.npy')]


from land import *


@wp.kernel
def draw(img: wp.array2d(dtype=wp.vec3), dep: wp.array2d(dtype=float), L: Land, side: wp.array2d(dtype=float), side2: wp.array2d(dtype=float), eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, sun: wp.vec3, allday: int, cloth: wp.uint64, nrm: wp.array(dtype=wp.vec3), mark: wp.array(dtype=float)):
    j, i = wp.tid(); H = img.shape[0]; W = img.shape[1]
    q = wp.normalize(F + R * ((float(i) + .5) / float(W) * 2. - 1.) * tx + U * (1. - (float(j) + .5) / float(H) * 2.) * ty)
    t = float(60.); hit = int(0)
    for n in range(1400):
        p = eye + q * t; h = p[2] - height(L, p[0], p[1])
        if h < .0004 * t: hit = 1; break
        t = t + wp.max(.32 * h, .0005 * t)
        if t > 118000. or p[2] > 3200.: break
    sm = wp.smoothstep(-.02, .16, q[2]); az = wp.atan2(q[0], q[1]); dayw = wp.smoothstep(.55, -.25, az) if allday == 0 else 1.
    sky = wp.lerp(wp.vec3(.95, .62, .34), wp.vec3(.13, .19, .34), sm) * (.25 + .75 * dayw); sky = wp.lerp(sky, wp.vec3(.03, .05, .11), wp.smoothstep(.10, .34, q[2]))
    if hit == 0: img[j, i] = sky; dep[j, i] = 1e6; return
    p = eye + q * t; e = wp.max(.35, .0011 * t); x = p[0]; y = p[1]; z = height(L, x, y)
    nn = wp.normalize(wp.vec3(height(L, x - e, y) - height(L, x + e, y), height(L, x, y - e) - height(L, x, y + e), 2. * e))
    s = float(12.); lit = float(1.)
    for n in range(160):
        o = p + sun * s; h = o[2] - height(L, o[0], o[1])
        lit = wp.min(lit, .5 + h / (.012 * s))
        if lit <= 0. or o[2] > 1500.: break
        s = s + wp.max(6., .3 * wp.abs(h))
    lit = wp.clamp(lit, 0., 1.); snow = wp.smoothstep(.56, .74, nn[2]); alb = wp.lerp(wp.vec3(.13, .115, .10), wp.vec3(.80, .82, .86), snow)
    sx = (x + 9216.) / 18432. * float(side.shape[1]); sy = (y + 3072.) / 18432. * float(side.shape[0]); m = float(0.)
    if sx > 1. and sy > 1. and sx < float(side.shape[1] - 2) and sy < float(side.shape[0] - 2): m = side[int(sy), int(sx)]
    else: m = side2[wp.clamp(int((y + 20480.) / 122880. * float(side2.shape[0])), 0, side2.shape[0] - 1), wp.clamp(int((x + 61440.) / 122880. * float(side2.shape[1])), 0, side2.shape[1] - 1)]
    if allday == 1: m = 1.
    day = wp.vec3(3.3, 2.2, 1.15) * lit * wp.max(0., wp.dot(nn, sun)) + wp.vec3(.24, .27, .36) * (.5 + .5 * nn[2]); night = wp.vec3(.035, .055, .115) * (.35 + .65 * nn[2]) + wp.vec3(.03, .04, .06) * wp.max(0., -nn[1] * .2 + nn[2] * .4)
    col = wp.cw_mul(alb, wp.lerp(night, day, m)); f = 1. - wp.exp(-t / 16000.); col = wp.lerp(col, wp.lerp(wp.vec3(.04, .06, .12), wp.vec3(.80, .55, .36), m), f)
    if cloth != wp.uint64(0):
        k = wp.mesh_query_ray(cloth, eye, q, t + 3.)
        if k.result:
            ms = wp.mesh_get(cloth); a0 = ms.indices[k.face * 3]; b0 = ms.indices[k.face * 3 + 1]; c0 = ms.indices[k.face * 3 + 2]
            cn = wp.normalize(nrm[a0] * k.u + nrm[b0] * k.v + nrm[c0] * (1. - k.u - k.v))
            if wp.dot(cn, q) > 0.: cn = -cn
            cp = eye + q * k.t; sh = wp.mesh_query_ray(cloth, cp + sun * 1.5 + cn * .4, sun, 900.); li = 1.
            if sh.result: li = .35
            s2 = float(10.)
            for n in range(120):
                o = cp + sun * s2; h = o[2] - height(L, o[0], o[1])
                if h < 0.: li = 0.; break
                if o[2] > 1500.: break
                s2 = s2 + wp.max(6., .35 * h)
            c1 = wp.abs(wp.dot(cn, q)); op = 1. - wp.pow(.52, 1. / wp.max(c1, .12)); f1 = wp.dot(cn, sun); hv = wp.normalize(sun - q)
            sc = wp.cw_mul(wp.vec3(.92, .78, .55), wp.vec3(3.3, 2.2, 1.15) * li * (.62 * wp.max(f1, 0.) + .42 * wp.max(-f1, 0.)) + wp.vec3(.24, .27, .36) * (.5 + .5 * cn[2])) + wp.vec3(3., 2.1, 1.2) * li * .35 * wp.pow(wp.max(0., wp.dot(cn, hv)), 24.)
            if mark.shape[0] > 1:                 # show the hem: first 5 m red, next 15 m green, next 20 m blue
                bk = mark[a0] * k.u + mark[b0] * k.v + mark[c0] * (1. - k.u - k.v); op = .92
                if bk < 5.2: sc = wp.vec3(1.6, .1, .1)
                elif bk < 20.: sc = wp.cw_mul(sc, wp.vec3(.3, 1.2, .3))
                elif bk < 40.: sc = wp.cw_mul(sc, wp.vec3(.3, .5, 1.8))
            fs = 1. - wp.exp(-k.t / 16000.); sc = wp.lerp(sc, wp.vec3(.80, .55, .36), fs); col = wp.lerp(col, sc, op)
    img[j, i] = col; dep[j, i] = t


t0 = time.time(); r, u, f = cam_axes(c); tx = 18 / c['lens']; ty = tx * Hh / W; L = land(dev)
closed = False; cid, nrm, hem, mark = wp.uint64(0), wp.zeros(1, dtype=wp.vec3, device=dev), None, wp.zeros(1, dtype=float, device=dev)
if 'silk' in kv:
    from sheet import load_silk, cloth_mesh, hem_outline
    Q = load_silk(kv['silk']); mesh, nrm = cloth_mesh(Q['X'], dev, int(g('thin', 1))); cid = mesh.id; closed = SHOT == 'band'; hem = np.vstack([Q['X'][:, 0, :2], Q['X'][::-1, -1, :2]])[::2] if closed else hem_outline(Q); mark = wp.array(np.minimum(Q['back'], Q['side'])[::int(g('thin', 1)), ::int(g('thin', 1))].ravel().astype(np.float32), dtype=float, device=dev) if g('mark', 0) else mark
S = {k: day_mask(*LEVELS[l][:4], n, hem, closed=closed) for k, l, n in (('a', 'mid', 4096), ('b', 'far', 2048))}; img = wp.zeros((Hh, W), dtype=wp.vec3, device=dev); dep = wp.zeros((Hh, W), dtype=float, device=dev)
wp.launch(draw, (Hh, W), [img, dep, L, wp.array(S['a'], dtype=float, device=dev), wp.array(S['b'], dtype=float, device=dev), wp.vec3(*c['pos']), wp.vec3(*r), wp.vec3(*u), wp.vec3(*f), tx, ty, wp.vec3(*sun_dir(g('elev', SUN_ELEV))), int(g('day', 0)), cid, nrm, mark], device=dev)
im = img.numpy(); im = im / (1 + .55 * im) ; im = np.clip(im, 0, 1)**(1 / 2.2); cv2.imwrite(out, (im[..., ::-1] * 255).astype(np.uint8)); np.save('/tmp/tdd_depth.npy', dep.numpy())
print(f'{out} {W}x{Hh} {time.time()-t0:.1f} s', flush=True)
