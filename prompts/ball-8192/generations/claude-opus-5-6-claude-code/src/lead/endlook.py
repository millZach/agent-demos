"""how the ending went: endlook.py <run> : spike piece, red ball, stool piece, stool, counter piece over time (drum-local)"""
import numpy as np, json, sys
R = f'/root/work/ball/cache/{sys.argv[1]}/'; P = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; nb = len(P); N = [p['name'] for p in P]; S = nb * 21
a = np.fromfile(R + 'pieces2.bin', np.float32); a = a[:len(a) // S * S].reshape(-1, 3, nb, 7)[:, 1]; r = np.fromfile(R + 'rigid2.bin', np.float32); r = r[:len(r) // 156 * 156].reshape(-1, 3, 52)[:, 1]
def q2m(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def ball(f, i=0): d = np.fromfile(R + f'balls/{f:05d}.bin', np.float32, offset=4).reshape(3, -1, 14)[1]; return d[i, :3], d[:, 13].sum()
i = N.index('R3'); c = np.array(P[i]['com']); s = np.array([.183 * np.cos(np.radians(-78)), .183 * np.sin(np.radians(-78)), 0]) - c; print('frames', len(a), 'com', np.round(c, 3))
for f in list(range(2400, 3150, 250)) + list(range(3150, 3400, 20)) + list(range(3400, 3720, 40)) + [3719]:
    if f - 2340 >= len(a): break
    p = a[f - 2340, i]; M = q2m(p[3:]); b, n = ball(f); sp = p[:3] + M @ s
    print('%.2f' % (f / 60), 'spike', np.round(sp, 3), 'up %.2f yaw %4.0f' % (M[2, 2], np.degrees(np.arctan2(M[1, 0], M[0, 0]))), '| red', np.round(b, 3), 'to spike %.3f' % np.linalg.norm((b - sp)[:2]), '| R2', np.round(a[f - 2340, N.index('R2'), :3], 2), '| stool', np.round(r[f - 2340, 36:39], 2), 'up %.2f' % q2m(r[f - 2340, 39:43])[2, 2], '| bucket', np.round(r[f - 2340, 43:46], 2), 'n %d' % n)
f = min(3719, 2339 + len(a)); d = np.fromfile(R + f'balls/{f:05d}.bin', np.float32, offset=4).reshape(3, -1, 14)[1]; d = d[d[:, 13] > .5]; h = np.hypot(d[:, 0], d[:, 1]); print('balls by distance m', {k: int(((h >= k) & (h < k + 1)).sum()) for k in range(0, 9)}, 'below floor', int((d[:, 2] < -.96).sum()), 'above floor .1', int((d[:, 2] > -.85).sum()))
