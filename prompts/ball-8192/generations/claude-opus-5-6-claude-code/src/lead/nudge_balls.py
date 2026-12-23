"""nudge_balls.py <data set> : two of the 8,192 balls get out of the lens's way in the ending of burst L12 (2026-12-23; Astra 6.3 had seen such a streak in the first version).
4632 would flash past 56 mm from the lens at 54.18 s, one picture long: it flies 24 mm further out for half a second. 7264 would lie as a big white blur in front of the last scene (60.5 to 61.6 s): it comes to rest a few centimetres away. Searches the nearest free place on the floor and prints it. The old files stay untouched (they are shared)."""
import sys, os, numpy as np
run = sys.argv[1]; C = f'/root/work/ball/cache/{run}/'; z = np.load(C + 'cam.npz'); P, Q, L = z['pos'].astype(float), z['rot'].astype(float), z['lens'].astype(float); sm = lambda x: (lambda y: y * y * (3 - 2 * y))(np.clip(x, 0, 1))
def M(q): q = q / np.linalg.norm(q); w, x, y, s = q; return np.array([[1 - 2 * (y * y + s * s), 2 * (x * y - s * w), 2 * (x * s + y * w)], [2 * (x * y + s * w), 1 - 2 * (x * x + s * s), 2 * (y * s - x * w)], [2 * (x * s - y * w), 2 * (y * s + x * w), 1 - 2 * (x * x + y * y)]])
def load(f): return np.load(C + f'balls/{f:05d}.npy')
def store(f, d): np.save(C + 'balls/tmp_n.npy', d); os.replace(C + 'balls/tmp_n.npy', C + f'balls/{f:05d}.npy')
if os.path.exists(C + 'nudged.txt'): sys.exit('already done: ' + open(C + 'nudged.txt').read())
# 1: the flash
out = M(Q[3251]) @ np.array([-.024, 0, 0]); n = 0
for f in range(3236, 3268):
    d = load(f)
    for k in range(3): t = f + k * .25; d[4632, k * 8:k * 8 + 3] += (out * sm((t - 3236) / 11) * sm((3268 - t) / 11)).astype(np.float32)
    store(f, d); n += 1
print('ball 4632: moved', np.round(out * 1000), 'mm at most, in', n, 'pictures')
# 2: the blur in the foreground
i = 7264; rest = load(3500)[i, 8:11].astype(float); FR = list(range(3380, 3720, 6)); cams = [(P[f], M(Q[f]), L[f] / 36 * 16 / 9) for f in FR]; others = []
for f in (3440, 3520, 3600, 3660, 3719): d = load(f); o = d[(d[:, 29] > .5) & (d[:, 10] < .03)][:, 8:11].astype(float); others.append(o[np.linalg.norm(o[:, :2] - rest[:2], axis=1) < .6])
O = np.concatenate(others); O = O[np.linalg.norm(O - rest, axis=1) > .0005]; red = np.array([load(f)[0, 8:11] for f in range(3440, 3720, 8)], float); pz = np.load(C + 'pieces.npz'); X = pz['x'][3600 - 2340]; best = None
for r in np.arange(.03, .5, .01):
    for a in np.arange(0, 2 * np.pi, .15):
        p = rest + [r * np.cos(a), r * np.sin(a), 0]
        if np.linalg.norm(O[:, :2] - p[:2], axis=1).min() < .016 or np.linalg.norm(red[:, :2] - p[:2], axis=1).min() < .05 or np.linalg.norm(X[:, :2] - p[:2], axis=1).min() < .12: continue
        ok = True
        for c, R, k in cams:
            v = (p - c) @ R; l = np.linalg.norm(v)
            if l < .07: ok = False; break
            if v[2] < 0:
                s = -v[2]; q = .006 / s * k
                if l < .24 and abs(v[0]) / s * k < .92 + q and abs(v[1]) / s * k < .53 + q: ok = False; break
        if ok: best = (r, a, p); break
    if best: break
r, a, p = best; off = p - rest; print('ball 7264: rests at', np.round(rest, 3), '-> moved %.0f mm to' % (r * 1000), np.round(p, 3))
h = [load(f)[i, 10] for f in range(3150, 3400, 5)]; print('its height from picture 3150 on, every 5th:', np.round(h[:40], 2)); f0, f1 = 3170, 3300
for f in range(f0, 3720):
    d = load(f)
    for k in range(3): d[i, k * 8:k * 8 + 3] += (off * sm((f + k * .25 - f0) / (f1 - f0))).astype(np.float32)
    store(f, d)
open(C + 'nudged.txt', 'w').write(f'4632 {np.round(out, 4)}; 7264 {np.round(off, 4)}\n'); print('DONE')
