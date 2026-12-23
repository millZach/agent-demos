"""How the camera moves: metres and degrees a second, and how hard each changes, over the whole film. No Blender."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import stage
FPS = 60
def view(f, seg):
    p, q, lens = stage.camera(f / FPS, seg)[:3]
    d = np.subtract(q, p); return np.array(p, float), d / np.linalg.norm(d), float(lens)
rows = []
for what in 'ABC':
    fs = [f for f in range(3600) if any(w == what for w, _ in stage.passes(f))]
    v = {f: view(f, what) for f in fs}
    for f in fs:
        if f - 1 in v and f + 1 in v:
            a, b, c = v[f - 1], v[f], v[f + 1]
            speed = np.linalg.norm(c[0] - a[0]) * FPS / 2
            turn = np.degrees(np.arccos(np.clip(a[1] @ c[1], -1, 1))) * FPS / 2
            fov = 2 * np.degrees(np.arctan(18 / b[2]))
            rows.append((f, what, speed, turn, 100 * turn / fov, b[2]))
R = np.array([(r[0], r[2], r[3], r[4]) for r in rows])
print('second by quarter: metres/s, degrees/s, share of the picture width that passes in a second, biggest change of turning in deg/s per 1/60 s')
for q in range(240):
    s = R[(R[:, 0] >= q * 15) & (R[:, 0] < q * 15 + 15)]
    if len(s):
        j = np.abs(np.diff(s[:, 2])).max() if len(s) > 1 else 0
        flag = '  <-- fast' if s[:, 3].max() > 150 else '  <- brisk' if s[:, 3].max() > 80 else ''
        if s[:, 3].max() > 45 or j > 4: print('%5.2f  %6.1f m/s  %6.1f deg/s  %5.0f %%/s  change %5.1f%s' % (q / 4, s[:, 1].max(), s[:, 2].max(), s[:, 3].max(), j, flag))
