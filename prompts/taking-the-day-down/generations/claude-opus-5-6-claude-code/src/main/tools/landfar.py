"""How far away the bare land is in film pictures (no silk, no strip in front of it), for the way over into the ending while the camera flies on (join_film.py: LAND). Written like the distances d_*.png: log2 of metres / 17 as 16 bits, half as wide as the picture.
.venv/bin/python tools/landfar.py <folder> <first film second of its picture 1> <from picture> <to picture> [w=960]     writes l_XXXX.png there"""
import os, sys, time
sys.path.insert(0, 'src'); os.environ.setdefault('SHOT', 'race'); os.environ.setdefault('FLY', 'whole'); os.environ['CUDA_VISIBLE_DEVICES'] = ''
import numpy as np, cv2, warp as wp
from layout import *
wp.config.quiet = True; wp.init()
from land import Land, land, height


@wp.kernel
def far(L: Land, e: wp.vec3, r: wp.vec3, u: wp.vec3, f: wp.vec3, tx: float, ty: float, W: int, H: int, o: wp.array2d(dtype=float)):
    j, i = wp.tid(); q = wp.normalize(f + r * ((float(i) + .5) / float(W) * 2. - 1.) * tx + u * (1. - (float(j) + .5) / float(H) * 2.) * ty); t = float(8.); a = float(8.); hit = int(0)
    for n in range(2600):
        p = e + q * t; h = p[2] - height(L, p[0], p[1])
        if h < 0.: hit = 1; break
        a = t; t = t + wp.clamp(.35 * h, .0006 * t + .1, .02 * t + 6.)
        if t > 1.3e5 or p[2] > 3600.: break
    if hit == 0: o[j, i] = 1.3e5; return
    b = t
    for n in range(12):
        m = .5 * (a + b); p = e + q * m
        if p[2] - height(L, p[0], p[1]) < 0.: b = m
        else: a = m
    o[j, i] = .5 * (a + b)


if __name__ == '__main__':
    d, first, a, b = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); W = int(next((v[2:] for v in sys.argv[5:] if v.startswith('w=')), 960)); H = W * 9 // 16; FPS = float(os.environ.get('FPS', 30)); L = land('cpu'); o = wp.zeros((H, W), dtype=float, device='cpu'); t0 = time.time(); os.makedirs(d, exist_ok=True)
    for k in range(a, b + 1):
        c = flight(first + (k - 1) / FPS); r, u, f = cam_axes(c); tx = 18 / c['lens']; wp.launch(far, (H, W), [L, wp.vec3(*c['pos']), wp.vec3(*r), wp.vec3(*u), wp.vec3(*f), tx, tx * 9 / 16, W, H, o], device='cpu'); cv2.imwrite(f'{d}/l_{k:04d}.png', np.round(np.log2(np.clip(o.numpy(), 8, 1.3e5)) / 17 * 65535).astype(np.uint16))
    print(f'{b - a + 1} pictures of the bare land, {time.time() - t0:.0f} s')
