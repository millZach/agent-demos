"""While the silk hangs from one point it is drawn tight: every line that runs from that point through the cloth lies straight, all the way out, and the hem on both sides is a straight edge. The net of the movement leaves big slack lumps there instead,
because its steps are too few to pull the last few metres out of the threads. This puts the cloth near the hold where a tight one would lie, and lets it go again when it slips off.
python taut.py <movement> [r0=260]     changes data/pull/<movement>/x_*.npy between the catch and the slip (once only), writes fan.npz: how far every spot is from the hold, and in which direction (for creases.py)"""
import glob, json, os, sys, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import map_coordinates, gaussian_filter1d
from layout import *
from silk import ramp, PULL

tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); g = lambda k, d: type(d)(kv.get(k, d)); P = f'{DATA}/pull/{tag}'; R0 = g('r0', 260.); W, A = np.array(PULL, float), np.array([PULL[1], -PULL[0]], float)


def polar(plan, uv, far):
    """For every spot of the cloth: metres to the hold, and where it lies between the hem on the left (0) and on the right (1)."""
    n = plan.shape[0]; at = np.array([map_coordinates(plan[..., k], np.array(uv)[:, None], order=1)[0] for k in (0, 1)]); q = plan - at; r = np.linalg.norm(q, axis=2); th = np.arctan2(q @ A, q @ W); j0, i0 = int(round(uv[0])), int(round(uv[1])); edge = []
    for s in (-1, 1): i = np.arange(i0 + s, 0 if s < 0 else n - 1, s); rr = np.maximum.accumulate(r[j0, i]); k = np.r_[True, np.diff(rr) > 1e-4] & (rr > 5.); edge.append((rr[k], np.unwrap(th[j0, i[k]]), i[k]))
    lo, hi = (np.interp(r, e[0], e[1]) for e in edge); return at, r, np.clip((th - lo) / np.maximum(hi - lo, .05), 0, 1), edge, j0, i0


def main():
    t0 = time.time(); Q = np.load(f'{P}/meta.npz'); h = next(h for h in json.loads(str(Q['hold'])) if h.get('horn') and h.get('uv')); uv, T0, T1 = h['uv'], h['film'], h['film_off']; plan = Q['plan'].astype(np.float64); at, r, ph, edge, j0, i0 = polar(plan, uv, R0); n = len(r)
    F = np.array(ph, np.float32); F[:j0] = F[j0]; np.savez(f'{P}/fan.npz', r=r.astype(np.float32), p=F)
    if os.path.exists(f'{P}/taut.txt'): print('already done'); return
    a, b = max(0, int(edge[0][2][np.searchsorted(edge[0][0], 1.2 * R0)])), min(n, int(edge[1][2][min(len(edge[1][2]) - 1, np.searchsorted(edge[1][0], 1.2 * R0))]) + 1); c = int(np.argmax(r[:, i0] > 1.2 * R0)); box = (slice(0, c), slice(a, b)); rb, pb = r[box], ph[box]; J, I = np.meshgrid(np.arange(c), np.arange(a, b), indexing='ij')
    K = 257; u = np.linspace(0, 1, K); th = np.interp(R0, *edge[0][:2]) * (1 - u) + np.interp(R0, *edge[1][:2]) * u; goal = at + R0 * (np.cos(th)[:, None] * W + np.sin(th)[:, None] * A); k = (rb > .85 * R0) & (rb < 1.15 * R0) & (J >= j0); pts, val = plan[box][k], np.c_[J[k], I[k]].astype(float); ring = LinearNDInterpolator(pts, val)(goal); bad = ~np.isfinite(ring[:, 0]); ring[bad] = NearestNDInterpolator(pts, val)(goal[bad]); ring[0], ring[-1] = (j0, np.interp(R0, edge[0][0], edge[0][2])), (j0, np.interp(R0, edge[1][0], edge[1][2]))
    m = ramp(rb, 8, 24) * (1 - ramp(rb, .56 * R0, R0)); m[:j0] = 0; kk = pb * (K - 1); k0 = np.clip(kk.astype(int), 0, K - 2); kf = (kk - k0)[..., None]; s = np.minimum(rb / R0, 1.)[..., None]; files = [f for f in sorted(glob.glob(f'{P}/x_*.npy')) if T0 < int(f[-8:-4]) / 60 < T1 + g('out', .40)]

    def one(f):
        T = int(f[-8:-4]) / 60; w = float(ramp(T, T0 + g('start', .12), T0 + g('full', .85)) * (1 - ramp(T, T1, T1 + g('out', .40)))); X = np.load(f); B = X[box].astype(np.float64); o = np.array([map_coordinates(X[:, :, q], np.array(uv)[:, None], order=1)[0] for q in range(3)], float); E = gaussian_filter1d(np.stack([map_coordinates(X[:, :, q], ring.T, order=1) for q in range(3)], 1).astype(np.float64), g('calm', 8.), axis=0, mode='nearest')
        line = E[k0] * (1 - kf) + E[k0 + 1] * kf; pull = float(ramp(T, T0 + .3, T1)); goal_ = o + s * (line - o); goal_[..., 2] -= (4 * s * (1 - s))[..., 0] * g('sag', 9.) * (1 - .75 * pull); D = (goal_ - B) * (m * w)[..., None]; D[:j0] = D[j0]
        if w > 0: X[box] = (B + D).astype(np.float32); np.save(f, X)
        return T, w, float(np.linalg.norm(D, axis=2).max()), float(np.linalg.norm(E - o, axis=1).mean() / R0), float(np.degrees(np.arccos(np.clip(np.dot((E[0] - o)[:2], (E[-1] - o)[:2]) / np.linalg.norm((E[0] - o)[:2]) / np.linalg.norm((E[-1] - o)[:2]), -1, 1))))
    with ThreadPoolExecutor(4) as pool: rows = list(pool.map(one, files))
    open(f'{P}/taut.txt', 'w').write('done'); print('\n'.join(f'{T:.2f} s: share {w:.2f}, moved up to {d:.0f} m, ring at {q:.2f} of its reach, the hem stands open {v:.0f} degrees' for T, w, d, q, v in rows[::max(1, len(rows) // 12)])); print(f'{len(files)} pictures {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main()
