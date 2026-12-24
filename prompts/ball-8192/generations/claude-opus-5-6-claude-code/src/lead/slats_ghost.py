"""slats_ghost.py <run> <new run> : how often a ball leans on a slat that stood in the simulation but is already (or still) down in the new pictures: balls that would seem to be held by nothing. Per pass: ball-pictures, longest time of one ball, and the hardest bounce off nothing (change of speed in one picture, m/s)"""
import sys, math, numpy as np
sys.path.insert(0, '/root/work/ball'); import geo
C = '/root/work/ball/cache/'; run, new = sys.argv[1:3]; o = np.load(C + f'{run}/rigid_sim.npz' if __import__('os').path.exists(C + f'{run}/rigid_sim.npz') else C + f'{run}/rigid.npz')['slats'][:, 1]; n = np.load(C + f'{new}/rigid.npz')['slats'][:, 1]; ch = np.nonzero((np.abs(o - n) > .3).any(1))[0]; g = np.split(ch, np.nonzero(np.diff(ch) > 1)[0] + 1)
P = np.array([geo.slat(i)[0] for i in range(geo.N_SLATS)]); T = np.array([geo.slat(i)[1] for i in range(geo.N_SLATS)])
def load(f): d = np.load(C + f'{run}/balls/{f:05d}.npy'); return d[:, 8:11] - [0, 0, geo.Z0], d[:, 29] > .5
for q in g:
    touch = {}; hard = (0, 0, 0); tot = 0; alive = 0
    for f in q:
        p, a = load(f); alive = int(a.sum()); r = p[:, None, :2] - P[None]; along = np.clip((r * T).sum(2), -geo.SLAT_W / 2, geo.SLAT_W / 2); d = np.linalg.norm(r - along[..., None] * T, axis=2); near = (d < geo.BALL_R + .001 + .0006) & a[:, None] & (p[:, 2:3] < geo.SLAT_H + .003); gh = near & (o[f] > .4)[None] & (n[f] < o[f] - .3)[None] & (n[f][None] * geo.DROP - geo.DROP + geo.SLAT_H < p[:, 2:3] - .002); ids = np.nonzero(gh.any(1))[0]; tot += len(ids)
        if len(ids):
            p0, p1 = load(f - 1)[0], load(f + 1)[0]; m = [i for i in ids if i < len(p0)]
            if m: dv = np.linalg.norm((p1[m] - p[m]) - (p[m] - p0[m]), axis=1) * 60; j = int(dv.argmax()); hard = max(hard, (round(float(dv[j]), 2), int(f), int(m[j])))
        for i in ids: touch[i] = touch.get(i, 0) + 1
    print(f'{q[0]}-{q[-1]}: {alive} balls | {len(touch)} balls lean on nothing, {tot} ball-pictures, longest {max(touch.values()) if touch else 0} pictures | hardest bounce {hard}')
