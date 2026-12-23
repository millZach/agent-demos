"""no pictures: how smooth the camera is. nice -n 10 blender -b --factory-startup -t 2 -P lead/smooth.py -- [from to step]
speed (m/s), acceleration (in g), how fast the direction of travel turns (deg/s), how fast the view turns (deg/s) and how suddenly (deg/s2), zoom (deg/s)"""
import sys; sys.path[:0] = ['src']
from common import *; import timeline as tl, cam
tl.JOLTS = []                                                    # the shudder of the building is wanted; look at the move alone
H = 1 / 120; N = int(60 / H) + 1; T = np.arange(N) * H
S = [cam.state(min(max(t, 0), 60)) for t in T]; P = np.array([list(s[0]) for s in S]); Q = np.array([[s[1].w, s[1].x, s[1].y, s[1].z] for s in S]); F = np.array([s[2] for s in S])
for i in range(1, N):
    if (Q[i] * Q[i - 1]).sum() < 0: Q[i] = -Q[i]
def mul(a, b): w, x, y, z = a.T; W, X, Y, Z = b.T; return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], 1)
V = np.gradient(P, H, axis=0); A = np.gradient(V, H, axis=0); J = np.gradient(A, H, axis=0); D = np.gradient(Q, H, axis=0); W = np.degrees(2 * mul(D, Q * [1, -1, -1, -1])[:, 1:]); AL = np.gradient(W, H, axis=0); AJ = np.gradient(AL, H, axis=0)
sp = np.linalg.norm(V, axis=1); ac = np.linalg.norm(A, axis=1) / 9.81; jk = np.linalg.norm(J, axis=1) / 9.81; w = np.linalg.norm(W, axis=1); al = np.linalg.norm(AL, axis=1); aj = np.linalg.norm(AJ, axis=1); dv = V / np.maximum(sp, 1e-6)[:, None]; tv = np.degrees(np.linalg.norm(np.gradient(dv, H, axis=0), axis=1)); z = np.gradient(F, H)
if __name__ == '__main__':
    a, b, st = (float(x) for x in ((sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or (0, 60, .5)))
    print('   t   speed   accel  jerk g/s  path turns  view turns  suddenness  jerk/1000  zoom')
    t = a
    while t <= b + 1e-9: i = int(round(t / H)); s = slice(max(0, i - int(st / H / 2)), i + int(st / H / 2) + 1); print(f'{t:5.2f} {sp[i]:7.1f} {ac[s].max():7.2f} {jk[s].max():7.1f} {tv[i]:8.0f} {w[i]:9.0f} {al[s].max():11.0f} {aj[s].max() / 1000:10.1f} {z[i]:7.0f}'); t += st
