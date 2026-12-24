"""what lies near a ball: near.py <run> <frame> [ball] [radius m]"""
import numpy as np, json, sys
R = f'/root/work/ball/cache/{sys.argv[1]}/'; f = int(sys.argv[2]); i = int(sys.argv[3]) if len(sys.argv) > 3 else 0; rad = float(sys.argv[4]) if len(sys.argv) > 4 else .06; P = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; nb = len(P); S = nb * 21
a = np.memmap(R + 'pieces2.bin', np.float32, 'r'); a = a[:len(a) // S * S].reshape(-1, 3, nb, 7)[f - 2340, 1]; d = np.fromfile(R + f'balls/{f:05d}.bin', np.float32, offset=4).reshape(3, -1, 14)[1]; b = d[i, :3]; print('ball', i, np.round(b, 4))
def loc(q, v): w, u = q[0], -q[1:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
out = []
for k, p in enumerate(P):
    if np.linalg.norm(a[k, :3] - b) > .4: continue
    l = loc(a[k, 3:].astype(float), (b - a[k, :3]).astype(float)) + p['com']; e = 9
    for r in p['prisms']:
        pl = np.array(r['poly']); n = np.roll(pl, -1, 0) - pl; nn = np.stack([n[:, 1], -n[:, 0]], 1) / np.linalg.norm(n, axis=1)[:, None]; s = ((l[:2] - pl) * nn).sum(1).max(); z = max(r['z0'] - l[2], l[2] - r['z1']); e = min(e, np.hypot(max(s, 0), max(z, 0)) if max(s, z) > 0 else max(s, z))
    if e < rad: out.append((round(e * 1000, 1), p['name'], round(p['mass'] * 1000, 1), np.round(a[k, :3], 3).tolist()))
print('pieces (mm from the centre, grams):', sorted(out, key=lambda x: x[0])[:12]); D = np.linalg.norm(d[:, :3] - b, axis=1); j = np.flatnonzero((D < rad) & (d[:, 13] > .5) & (D > 0)); print('balls:', [(int(k), round(D[k] * 1000, 1), np.round(d[k, :3] - b, 3).tolist()) for k in j[np.argsort(D[j])][:14]])
