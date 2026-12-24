"""python3 scarfwing.py [t0 t1] [folder with pts_body.npz] : the two tails of the scarf against the wings, picture by picture, as the camera sees them.
Every letter is one place along a tail from the neck to the end: . no wing there, f in front of the wing, B hidden behind it; the number is how often the tail goes through a feather. python3 src/scarfwing.py 23 24.5"""
import sys, types, numpy as np
from unittest.mock import MagicMock
for m in ('bpy', 'look', 'faces', 'mathutils'): sys.modules[m] = MagicMock()
import fight, fx
T0, T1 = (float(x) for x in (sys.argv[1:3] if len(sys.argv) > 2 else (22.9, 26.4))); D = sys.argv[3] if len(sys.argv) > 3 else fx.SH
z = np.load(D + '/pts_body.npz'); X = z['pts'].astype(float); H = fx.Body('hero'); T = fight.takes(fight.hero()); N = 4
def cross(o, d, A, E1, E2):
    """rays o + s d against triangles -> s (inf where none), shape [rays, triangles]"""
    p = np.cross(d[:, None], E2[None]); det = (E1[None] * p).sum(-1); det = np.where(np.abs(det) < 1e-12, 1e-12, det); t = o[:, None] - A[None]
    u = (t * p).sum(-1) / det; q = np.cross(t, E1[None]); v = (d[:, None] * q).sum(-1) / det; s = (E2[None] * q).sum(-1) / det
    return np.where((u >= 0) & (v >= 0) & (u + v <= 1), s, np.inf)
for f in range(int(round(T0 * 24)), int(round(T1 * 24))):
    t = f / 24; o, W = H.at('spine_03', t), H.rot('spine_03', t); tri = []
    for side in (1, -1):
        for V, F, uv, k in fx.wing_shape(t, side):
            V = o + V @ W.T; tri += [V[F[:, [0, 1, 2]]], V[F[:, [0, 2, 3]]]]
    if not tri: continue
    tri = np.concatenate(tri); A, E1, E2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    c = np.asarray(next((c for x, y, c in T if x - 1e-6 <= t < y), T[-1][2]).at(t)[0], float); out = []
    for k in (0, 1):
        x = X[f, k]; p = np.concatenate([x[i] + (x[i + 1] - x[i]) * (np.arange(N) / N)[:, None] for i in range(len(x) - 1)] + [x[-1:]])[2:]
        s = cross(np.repeat(c[None], len(p), 0), p - c, A, E1, E2); s = np.where(s > 0, s, np.inf); near = s.min(1)
        w = cross(p[:-1], p[1:] - p[:-1], A, E1, E2); n = int(((w >= 0) & (w <= 1)).sum())
        out.append(''.join('.' if not np.isfinite(a) else 'B' if a < 1 else 'f' for a in near) + f' {n:2d}')
    print(f'{t:.2f} #{f}', *out, 'yaw', round(float(np.degrees(np.arctan2(*W[:2, 1]))), 0), 'cam', c.round(1), 'end0', (X[f, 0, -1] - X[f, 0, 0]).round(2), '', (X[f, 1, -1] - X[f, 1, 0]).round(2))
