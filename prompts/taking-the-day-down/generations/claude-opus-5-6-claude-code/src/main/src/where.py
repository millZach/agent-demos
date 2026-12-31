"""Which place on the land does a pixel of a film picture look at?   python where.py <picture> <x> <y> [<picture> <x> <y> ...]     (2560 x 1440)"""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from layout import flight, grid, DATA, LEVELS
from filmprep import cam_axes
a = [float(v) for v in sys.argv[1:]]; H = {}
for n in ('hero', 'village', 'lake', 'peak', 'near', 'mid', 'far'):
    try: H[n] = np.load(f'{DATA}/{n}.npy', mmap_mode='r')
    except OSError: pass
def height(x, y):
    for n, h in H.items():
        x0, y0, d, nx, ny = grid(n); i, j = (x - x0) / d - .5, (y - y0) / d - .5
        if 1 <= i < nx - 2 and 1 <= j < ny - 2: i0, j0 = int(i), int(j); u, v = i - i0, j - j0; return n, float((h[j0, i0] * (1 - u) + h[j0, i0 + 1] * u) * (1 - v) + (h[j0 + 1, i0] * (1 - u) + h[j0 + 1, i0 + 1] * u) * v)
    return '-', -1e9
for k, px, py in zip(a[::3], a[1::3], a[2::3]):
    c = flight((k - 1) / 60); r, u, f = cam_axes(c); half = 18 / c['lens']; w = f + r * half * (px - 1280) / 1280 - u * half * (py - 720) / 1280; w = w / np.linalg.norm(w); p = np.array(c['pos'], float); t = 60.
    while t < 30000:
        q = p + w * t; n, h = height(q[0], q[1])
        if q[2] < h: break
        t += max(.5, .15 * (q[2] - h))
    print(f'picture {k:.0f} ({px:.0f}, {py:.0f}): {n} at x {q[0]:.0f}, y {q[1]:.0f}, height {h:.0f}, {t:.0f} m away')
