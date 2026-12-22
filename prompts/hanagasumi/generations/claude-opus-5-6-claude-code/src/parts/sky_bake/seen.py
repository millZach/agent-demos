"""Which ground squares does the camera of each shot see? seen.py <out>: writes <out>_<shot>.npy, 40 m squares over 14 km, true where any frame of that shot looks (with room for the drift of the clouds)."""
import sys, os, numpy as np
sys.path.insert(0, 'src'); import layout as L
n, h, o = 350, 40.0, -7000.0; x = o + (np.arange(n) + .5) * h; X, Y = np.meshgrid(x, x, indexing='ij')
for name, a, b, *_ in L.SHOTS:
    if name not in ('fly_in', 'street', 'pagoda', 'finale'): continue
    S = np.zeros((n, n), bool)
    for f in range(a, b, 3):
        c = L.camera(f) if hasattr(L, 'camera') else None; p, t = np.array(c['pos'], float), np.array(c['target'], float); d = (t - p)[:2]; el = np.arctan2(t[2] - p[2], np.hypot(*d)); d /= np.hypot(*d); hw = 18 / c['lens'] / max(np.cos(abs(el) + .32), .3) * 1.02
        rx, ry = X - p[0], Y - p[1]; z = rx * d[0] + ry * d[1]; s = np.abs(rx * d[1] - ry * d[0]); S |= (z > -90) & (s < np.maximum(z, 0) * hw + 90)
    np.save(f'{sys.argv[1]}_{name}.npy', S); r = np.hypot(X, Y); print(f'{name}: {S.mean():.2f} of all, {S[(abs(X) < 6000) & (abs(Y) < 6000)].mean():.2f} of the coarse grid, {S[(X > -1250) & (X < 700) & (Y > -700) & (Y < 1250)].mean():.2f} of the fine grid')
