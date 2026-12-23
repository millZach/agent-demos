"""slats_wide.py <run> <new run> [T1 T2 T3 T4] : the slats of the curved guide sink earlier and rise later, so that everyone sees the guide get out of the arm's way.
Zach, 2026-12-23 11:45: "It goes through the metal guide impossibly". In the simulation a slat was down only 3 cm before and behind the arm (a tenth of a second), which looked as if the arm cut through solid metal.
Every slat now starts to sink T1 seconds before the arm crosses it, is down T2 before, stays down until T3 after and is up again T4 after. It is never higher than in the simulation, so no ball can touch it. Balls and everything else stay the same.
LAST=<frame>: from this frame on everything stays as in the simulation (2240 = the last pass, buried under 4,096 balls, stays as it was; 2384 = the last pass too, all slats are up again long before the drum bursts). Writes cache/<new run> (links to <run>, own rigid.npz) and lists the frames that change."""
import sys, os, math, numpy as np
sys.path.insert(0, '/root/work/ball'); import geo
run, new = sys.argv[1], sys.argv[2]; T1, T2, T3, T4 = (float(x) for x in (sys.argv[3:7] or (.30, .12, .14, .36))); C = '/root/work/ball/cache/'; LAST = int(os.environ.get('LAST', 2240))
z = dict(np.load(C + f'{run}/rigid.npz')); src = C + f'{run}/rigid_sim.npz'
if os.path.exists(src): z = dict(np.load(src))          # always start from what the simulation wrote
old = z['slats'].astype(float); A = z['arm'].astype(float); F = len(A); t = (np.arange(F)[:, None] + np.array([-.25, 0, .25])) / 60; ta, a = t.ravel(), np.maximum.accumulate(A.ravel()); sm = lambda x: (lambda y: y * y * (3 - 2 * y))(np.clip(x, 0, 1))
new_h = np.ones_like(old); cross = []
for i in range(geo.N_SLATS):
    (x, y), _ = geo.slat(i); phi = (geo.THETA_GATE - math.atan2(y, x)) % (2 * math.pi); k = 0
    while phi + 2 * math.pi * k < a[min(LAST * 3, len(a) - 1)]:
        w = phi + 2 * math.pi * k; k += 1
        if w <= a[0]: continue
        j = int(np.searchsorted(a, w)); c = ta[j - 1] + (ta[j] - ta[j - 1]) * (w - a[j - 1]) / max(a[j] - a[j - 1], 1e-9); s = t - c; new_h[:, :, i] = np.minimum(new_h[:, :, i], np.where(s < 0, sm((-s - T2) / (T1 - T2)), sm((s - T3) / (T4 - T3)))); cross.append((k - 1, i, c))
h = np.minimum(old, new_h); h[LAST:] = old[LAST:]; b = np.clip((LAST - np.arange(F)) / 20., 0, 1)[:, None, None]; h = np.where(np.arange(F)[:, None, None] < LAST, np.minimum(old, 1 - (1 - h) * b + 0 * h) if False else h, old)
ch = np.nonzero((np.abs(h - old) > .002).any((1, 2)))[0]; g = np.split(ch, np.nonzero(np.diff(ch) > 1)[0] + 1); print('frames that change', len(ch), [(int(q[0]), int(q[-1])) for q in g if len(q)])
print('most slats fully down at once, per pass:', [int((h[q[0]:q[-1] + 1, 1] < .02).sum(1).max()) for q in g if len(q)], 'before:', [int((old[q[0]:q[-1] + 1, 1] < .02).sum(1).max()) for q in g if len(q)]); v = np.abs(np.diff(h[:LAST].reshape(-1, geo.N_SLATS), axis=0)).max() * 240 * geo.DROP / 1; print('fastest slat %.2f m/s' % v, '| jump at the seam', float(np.abs(h[LAST] - h[LAST - 1]).max()))
P = np.array([c for c in cross]); k = P[:, 0]; print('arm over the guide, seconds:', [(round(float(P[k == j, 2].min()), 2), round(float(P[k == j, 2].max()), 2)) for j in np.unique(k)])
z['slats'] = h.astype(z['slats'].dtype); O = C + new; os.makedirs(O, exist_ok=True)
if new != run:
    for n in os.listdir(C + run):
        if n != 'rigid.npz' and not os.path.lexists(f'{O}/{n}'): os.symlink(C + f'{run}/{n}', f'{O}/{n}')
np.savez(O + '/rigid_tmp.npz', **z); os.replace(O + '/rigid_tmp.npz', O + '/rigid.npz'); np.save(O + '/changed.npy' if new != run else C + f'{run}/changed.npy', ch)
