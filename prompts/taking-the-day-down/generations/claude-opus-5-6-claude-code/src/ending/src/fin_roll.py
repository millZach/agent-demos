"""Fast film of the ending without Blender: camera, band, tear, scrap, moon.
python fin_roll.py [w=960] [from=18.6] [to=28] [every=1] [out=out/roll/fin]     writes <out>/p_0559.png ... (numbers as in the film)"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np, cv2, warp as wp
from layout import *
from land import *
from sheet import faces
from fin_time import *
import fin_move as M

kv = dict(a.split('=', 1) for a in sys.argv[1:]); g = lambda k, d_: type(d_)(kv.get(k, d_)); W = g('w', 960); H = W * 9 // 16; out = kv.get('out', f'{OUT}/roll/fin'); dev = 'cuda:0'


@wp.kernel
def norms(x: wp.array(dtype=wp.vec3), n0: int, n1: int, ring: int, o: wp.array(dtype=wp.vec3)):
    k = wp.tid(); j = k // n1; i = k % n1; i2 = (i + 1) % n1 if ring == 1 else wp.min(i + 1, n1 - 1); i1 = (i + n1 - 1) % n1 if ring == 1 else wp.max(i - 1, 0); a = x[j * n1 + i2] - x[j * n1 + i1]; b = x[wp.min(j + 1, n0 - 1) * n1 + i] - x[wp.max(j - 1, 0) * n1 + i]; o[k] = wp.normalize(wp.cross(a, b))


@wp.func
def tri(a: wp.array(dtype=float), m: wp.uint64, q: wp.MeshQueryRay):
    ms = wp.mesh_get(m); return a[ms.indices[q.face * 3]] * q.u + a[ms.indices[q.face * 3 + 1]] * q.v + a[ms.indices[q.face * 3 + 2]] * (1. - q.u - q.v)


@wp.func
def tri3(a: wp.array(dtype=wp.vec3), m: wp.uint64, q: wp.MeshQueryRay):
    ms = wp.mesh_get(m); return wp.normalize(a[ms.indices[q.face * 3]] * q.u + a[ms.indices[q.face * 3 + 1]] * q.v + a[ms.indices[q.face * 3 + 2]] * (1. - q.u - q.v))


@wp.func
def silk(n: wp.vec3, q: wp.vec3, sun: wp.vec3, fade: float):
    """Colour of the cloth and how closed it is."""
    c = wp.max(wp.abs(wp.dot(n, q)), .08); op = (1. - wp.pow(.55, 1. / c)) * fade; m = n
    if wp.dot(m, q) > 0.: m = -m
    f = wp.dot(m, sun); l = .30 + .75 * wp.max(f, 0.) + .55 * wp.max(-f, 0.); return wp.vec4(1.05 * l, .66 * l, .28 * l, op)


@wp.kernel
def shoot(img: wp.array2d(dtype=wp.vec3), L: Land, rock: wp.uint64, band: wp.uint64, bn: wp.array(dtype=wp.vec3), sc: wp.uint64, sn: wp.array(dtype=wp.vec3), sf: wp.array(dtype=float), se: wp.array(dtype=float), eye: wp.vec3, R: wp.vec3, U: wp.vec3, F: wp.vec3, tx: float, ty: float, sun: wp.vec3, lk: Lev, lamp: wp.array(dtype=wp.vec4), evening: float, cool: float, ball: float, moon: float, md: wp.vec3, mfar: float, size: float):
    j, i = wp.tid(); h_ = img.shape[0]; w_ = img.shape[1]; q = wp.normalize(F + R * ((float(i) + .5) / float(w_) * 2. - 1.) * tx + U * (1. - (float(j) + .5) / float(h_) * 2.) * ty); t = float(8.); hit = int(0)
    for n in range(900):
        p = eye + q * t; h = p[2] - height(L, p[0], p[1])
        if h < .0006 * t: hit = 1; break
        t = t + wp.max(.38 * h, .0007 * t)
        if t > 90000. or p[2] > 3200.: break
    el = wp.max(wp.asin(q[2]) * 57.3, 0.); az = wp.atan2(q[0], q[1]) * 57.3; side = .62 * wp.exp(-wp.pow(wp.abs((az + 21.) / (13. + el)), 1.7)) * wp.exp(-el / 4.6) * evening; col = wp.vec3(.012, .022, .055) * (1. + 1.2 * wp.exp(-el / 9.)) + wp.vec3(1.2, .66, .28) * side
    s = q * 260.; cell = wp.vec3(wp.floor(s[0]), wp.floor(s[1]), wp.floor(s[2])); rnd = wp.abs(wp.sin(cell[0] * 12.99 + cell[1] * 78.2 + cell[2] * 37.7) * 43758.5); rnd = rnd - wp.floor(rnd)
    if rnd > .996 and wp.length(s - cell - wp.vec3(.5, .5, .5)) < .32: col = col + wp.vec3(.5, .55, .65) * (rnd - .996) * 250.
    off = wp.acos(wp.clamp(wp.dot(q, md), -1., 1.)) * 57.3; col = col + wp.vec3(.82, .9, 1.) * (.03 * wp.exp(-wp.max(off - size, 0.) / 1.2) + .012 * wp.exp(-wp.max(off - size, 0.) / 6.)) * ball
    k = wp.mesh_query_ray(rock, eye, q, t); nn = wp.vec3(0., 0., 1.); snow = float(1.)
    if k.result: t = k.t; hit = 1; nn = k.normal; nn = -nn if wp.dot(nn, q) > 0. else nn; snow = wp.smoothstep(.55, .75, nn[2])
    if hit == 1:
        p = eye + q * t; x = p[0]; y = p[1]
        if not k.result: e = wp.max(.5, .0015 * t); nn = wp.normalize(wp.vec3(height(L, x - e, y) - height(L, x + e, y), height(L, x, y - e) - height(L, x, y + e), 2. * e)); snow = wp.smoothstep(.52, .70, nn[2])
        alb = wp.lerp(wp.vec3(.10, .09, .085), wp.vec3(.8, .82, .86), snow); lit = wp.vec3(.020, .034, .075) * (.5 + .5 * nn[2]) + wp.vec3(.012, .018, .03) * wp.max(0., nn[0] * .6 - nn[1] * .4 + nn[2] * .6)
        for a in range(lamp.shape[0]):
            v = wp.vec3(lamp[a][0], lamp[a][1], lamp[a][2]) - p; d2 = wp.dot(v, v)
            if d2 < 160000. and lamp[a][3] > 0.:
                l = wp.sqrt(d2); v = v / l
                if wp.dot(v, nn) > 0. and not wp.mesh_query_ray(rock, p + nn * .15, v, l - 1.).result: lit = lit + wp.vec3(1., .56, .24) * (lamp[a][3] * wp.dot(v, nn) / (d2 + 4.))
        if moon > 0.:
            b = wp.max(0., wp.dot(nn, md)); vis = float(1.); st = float(12.)
            if b > 0. and wp.mesh_query_ray(rock, p + nn * .2, md, 700.).result: vis = 0.
            for n in range(70):
                if vis <= 0. or b <= 0.: break
                o = p + md * st; h = o[2] - height(L, o[0], o[1]); vis = wp.min(vis, wp.clamp(.5 + h / (.02 * st), 0., 1.)); st = st + wp.max(9., .35 * wp.abs(h))
                if o[2] > 1500.: break
            lit = lit + wp.vec3(.23, .28, .38) * (b * vis * moon)
        col = wp.cw_mul(alb, lit); wa = bil(lk, x, y) * inside(lk, x, y)
        if wa > .01: rf = q - wp.vec3(0., 0., 2. * q[2]); gl = wp.exp(-wp.pow(wp.acos(wp.clamp(wp.dot(wp.normalize(wp.vec3(rf[0], rf[1], 0.)), wp.normalize(wp.vec3(md[0], md[1], 0.))), -1., 1.)) * 57.3 / 3.4, 2.)); col = wp.lerp(col, wp.vec3(.006, .012, .03) + wp.vec3(.8, .85, .95) * gl * moon, wa)
        f = 1. - wp.exp(-t / 22000.); col = wp.lerp(col, wp.vec3(.02, .032, .07) + wp.vec3(.30, .17, .09) * side + wp.vec3(.03, .035, .045) * moon, f)
    b1 = wp.mesh_query_ray(band, eye, q, t); s1 = wp.mesh_query_ray(sc, eye, q, wp.min(t, 1e6)); first = 0
    if b1.result: c = silk(tri3(bn, band, b1), q, sun, 1.); col = wp.lerp(col, wp.vec3(c[0], c[1], c[2]), c[3])
    if s1.result:
        for layer in range(3):          # the scrap may lie in several folds
            c = silk(tri3(sn, sc, s1), q, sun, tri(sf, sc, s1)); cl = wp.vec3(c[0], c[1], c[2]); gr = .333 * (cl[0] + cl[1] + cl[2]); cl = wp.lerp(cl, wp.vec3(1.0, 1.03, 1.08) * gr * 1.25, cool); e = tri(se, sc, s1); cl = wp.lerp(cl, wp.vec3(.8, .8, .78) * e, ball); col = wp.lerp(col, cl, wp.lerp(c[3], 1., ball)); nx = wp.mesh_query_ray(sc, eye + q * (s1.t + .05 + 1e-4 * s1.t), q, 40.)
            if ball > .5 or not nx.result: break
            dn = s1.t + nx.t; s1 = nx; s1.t = dn
    img[j, i] = col


def shape(t, net, sn): return M.loose(t, net).reshape(-1, 3).astype(np.float32), M.scrap(t, sn).reshape(-1, 3).astype(np.float32), np.clip((sn['h'] + M.hole_closes(t)) / .16 + .5, 0, 1).ravel().astype(np.float32)


def main():
    wp.config.quiet = True; wp.init(); t0 = time.time(); os.makedirs(out, exist_ok=True); L = land(dev); A = lambda a, t=float: wp.array(np.ascontiguousarray(a, np.float32), dtype=t, device=dev); net, sn = M.loose_net(700, 60), M.polar(6); r_ = M.moon(6); M.moon.cache_clear()
    M.moon = lambda step=6: r_
    q = np.load(f'{DATA}/rocks_peak.npz'); h_ = np.load(f'{DATA}/rocks_horn.npz'); V = np.vstack([q['V'], h_['V']]); F = np.vstack([q['F'], h_['F'] + len(q['V'])]); rock = wp.Mesh(points=A(V, wp.vec3), indices=wp.array(F.ravel().astype(np.int32), dtype=int, device=dev))
    n0, n1 = net[0].shape; m0, m1 = sn['T'].shape; i, j = np.meshgrid(np.arange(m1), np.arange(m0 - 1)); a, b = j * m1 + i, j * m1 + (i + 1) % m1; sfc = np.stack([a, a + m1, b + m1, a, b + m1, b], -1).reshape(-1).astype(np.int32)
    zero = lambda n: wp.array(np.random.rand(n, 3).astype(np.float32), dtype=wp.vec3, device=dev); BP, SP = zero(n0 * n1), zero(m0 * m1); bm, sm = wp.Mesh(points=BP, indices=wp.array(faces(n0, n1), dtype=int, device=dev)), wp.Mesh(points=SP, indices=wp.array(sfc, dtype=int, device=dev)); bn, snn = wp.zeros(n0 * n1, dtype=wp.vec3, device=dev), wp.zeros(m0 * m1, dtype=wp.vec3, device=dev); sf = A(M.scrap_attrs(sn)['fade'].ravel() if g('hole', 1) else np.ones(m0 * m1)); e_ = A(np.load(f'{DATA}/moon.npz', allow_pickle=True)['e'].reshape(900, 1800)[::6, ::6].ravel()); LK = level('lake', dev, np.load(f'{DATA}/cover_lake.npz')['lake']); sun = wp.vec3(*sun_dir(9., -60.)); img = wp.zeros((H, W), dtype=wp.vec3, device=dev)
    ks = list(range(int(round(g('from', FIRST) * 30)) + 1, int(round(g('to', LAST) * 30)) + 1, g('every', 1))); M.sim() if g('to', LAST) > T_TEAR else 0; io = ThreadPoolExecutor(16); print(f'ready {time.time()-t0:.1f} s', flush=True); jobs = [io.submit(shape, (k - 1) / 30, net, sn) for k in ks]; saves = []
    for k, job in zip(ks, jobs):
        t = (k - 1) / 30; B, C, ho = job.result(); sf.assign(ho); BP.assign(B); SP.assign(C); bm.refit() if k != ks[0] else (bm.__init__(points=BP, indices=bm.indices)); sm.refit(); [wp.launch(norms, len(x), [x, a, b, z, o], device=dev) for x, a, b, z, o in ((BP, n0, n1, 0, bn), (SP, m0, m1, 1, snn))]; v = values(t); c = cam(t); r, u, f = cam_axes(c); tx = 18 / c['lens']; mid = C.mean(0); w_ = mid - c['pos']; far = np.linalg.norm(w_); md = way(MOON['az'], MOON['elev']) if t < T_FREE else w_ / far; size = np.degrees(np.arctan(np.linalg.norm(C - mid, axis=1).max() / far)) * .9
        bb = B.reshape(n0, n1, 3).mean(1); L_ = net[1][:, 0]; lamp = [(*bb[np.argmin(np.abs(L_ - s_))], p_ * 260 * (1 if t < T_TEAR else float(1 - ss(t, T_TEAR, T_TEAR + .5)))) for s_, p_ in ((4., 1.2), (15., 2.6), (36., 3.4), (70., 4.4))]; CC = C.reshape(m0, m1, 3); lamp += [(*(CC[:, a:b_].reshape(-1, 3).mean(0) + [0, 0, .5]), p_ * 260 * v['glow']) for a, b_, p_ in ((0, m1 // 3, .7), (m1 // 3, 2 * m1 // 3, .7), (2 * m1 // 3, m1, .7))]
        wp.launch(shoot, (H, W), [img, L, rock.id, bm.id, bn, sm.id, snn, sf, e_, wp.vec3(*c['pos']), wp.vec3(*r), wp.vec3(*u), wp.vec3(*f), tx, tx * 9 / 16, sun, LK, A(np.array(lamp), wp.vec4), v['evening'], v['cool'], v['ball'], v['moon'], wp.vec3(*md), far, float(size)], device=dev)
        im = img.numpy(); im = np.clip(im * 1.9, 0, 4); im = im * (1 + im / 6) / (1 + im); im = (np.clip(im, 0, 1)**(1 / 2.2) * 255).astype(np.uint8)[..., ::-1]; saves.append(io.submit(cv2.imwrite, f'{out}/p_{k:04d}.png', im.copy(), [cv2.IMWRITE_PNG_COMPRESSION, 1]))
    [s.result() for s in saves]; print(f'{len(ks)} pictures, {time.time()-t0:.1f} s; finished', flush=True)


if __name__ == '__main__': main()
