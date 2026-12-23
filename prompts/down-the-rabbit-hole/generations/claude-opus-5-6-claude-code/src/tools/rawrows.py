"""rawrows.py <exr dir> <first> <last> [step] : light in the raw pictures, 4 x 3 regions, change from frame to frame in per cent"""
import sys, os, numpy as np, OpenImageIO as oiio
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 1; prev = None
for f in range(a, b + 1, st):
    p = f'{d}/{f:05d}.exr'
    if not os.path.exists(p): print(f, 'missing'); prev = None; continue
    ib = oiio.ImageBuf(p); n = list(ib.spec().channelnames); x = np.nan_to_num(ib.get_pixels(oiio.FLOAT)); g = lambda e: next(i for i, q in enumerate(n) if q.endswith('Combined.' + e)); c = np.minimum(x[..., [g('R'), g('G'), g('B')]], .5) @ np.array([.3, .59, .11]); h, w = c.shape; m = np.array([[c[h * i // 3:h * (i + 1) // 3, w * j // 4:w * (j + 1) // 4].mean() for j in range(4)] for i in range(3)])
    print(f, ' | '.join(' '.join('%7.2f' % (1000 * v) for v in r) for r in m), '' if prev is None else '   change % ' + ' | '.join(' '.join('%+5.1f' % (100 * (v / u - 1)) for u, v in zip(p_, r)) for p_, r in zip(prev, m)), flush=True); prev = m
