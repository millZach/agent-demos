"""near_cam.py <run> <from s> <to s> [n] : which pieces come close to the camera and where they are seen from it (distance of the solid itself, mm)"""
import sys, json, math, numpy as np
sys.path.insert(0, '/root/work/ball'); import geo
run, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); k = int(sys.argv[4]) if len(sys.argv) > 4 else 8; C = f'/root/work/ball/cache/{run}/'
c = np.load(C + 'cam.npz'); z = np.load(C + 'pieces.npz'); X, Q = z['x'], z['q']; S = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; best = {}
def rot(q, v): w, u = q[0], q[1:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
for f in range(int(a * 60), int(b * 60)):
    p = c['pos'][f]; q = Q[f - 2340]; x = X[f - 2340]; d = p - x
    for i in np.flatnonzero((d ** 2).sum(1) < .16):
        l = rot(np.r_[q[i, 0], -q[i, 1:]], d[i]); com = np.array(S[i]['com'])
        for pr in S[i]['prisms']:
            pl = np.array(pr['poly']) - com[:2]; nx = np.roll(pl, -1, 0) - pl; nn = np.stack([nx[:, 1], -nx[:, 0]], 1) / np.linalg.norm(nx, axis=1)[:, None]; e = ((l[:2] - pl) * nn).sum(1).max(); dz = max(pr['z0'] - com[2] - l[2], l[2] - pr['z1'] + com[2]); m = math.hypot(max(e, 0), max(dz, 0))
            if m < best.get(S[i]['name'], (9,))[0]: best[S[i]['name']] = (m, f / 60, float(np.degrees(np.arccos(np.clip(np.dot(c['fwd'][f], (x[i] - p) / np.linalg.norm(x[i] - p)), -1, 1)))))
for n, (m, t, g) in sorted(best.items(), key=lambda v: v[1][0])[:k]: print(f'{n:6s} {m * 1000:6.1f} mm at {t:.2f} s, centre {g:.0f} deg off the view')
