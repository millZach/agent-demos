"""Do the bodies (skin points) touch the rails, the posts, the wall, the basket or each other?   people/py/bin/python src/people_check.py <A|B> [every n-th picture]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_body as B, people_make as K
from scipy.spatial import cKDTree
OUT = K.OUT; D0 = np.array([0, 0, 7.7])
CAPS = [('west rail', (12.627, -3.75, 8.685), (12.627, -1.35, 8.685), .036), ('west low', (12.627, -3.75, 8.20), (12.627, -1.35, 8.20), .034), ('north rail', (12.45, -1.507, 8.623), (17.1, -1.507, 8.623), .034), ('north low', (12.45, -1.507, 8.138), (17.1, -1.507, 8.138), .03)] + [('bar', (12.665, y, 7.7), (12.665, y, 8.72), .020) for y in (np.arange(9) * .195 - 3.33) if abs(y + 2.52) > .07] + [('post', (x, y, 7.7), (x, y, 8.80), .048) for x, y in ((12.7, -3.48), (12.7, -2.52), (12.7, -1.58), (14.62, -1.565))] + [('basket post', (13.2, -1.565, 7.7), (13.2, -1.565, 9.06), .042), ('jamb w', (15.93, -3.66, 7.7), (15.93, -3.66, 9.56), .06), ('jamb e', (16.87, -3.66, 7.7), (16.87, -3.66, 9.56), .06)]


def cap(p, a, b, r): a, b = np.array(a), np.array(b); u = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - u[:, None] * (b - a), axis=1) - r


def bodies(who, sc, step):
    z = np.load(f'{OUT}/act_{who}_{sc}.npz'); h = B.human(who); K_ = np.arange(0, len(z['t']), step); V = []
    for k in K_: h.L = list(z['L'][k].astype(float)); h.root = z['root'][k]; h.fk(); V.append((h.body()[:13380][::2] + D0).astype('f4'))
    N = np.array(h.N)[h.b['W'][:13380][::2].argmax(1)]; return z['t'][K_], np.array(V), N


if __name__ == '__main__':
    sc = sys.argv[1]; st = int(sys.argv[2]) if len(sys.argv) > 2 else 5; A = {w: bodies(w, sc, st) for w in ('woman', 'child')}; lim = (5.5, 14.05) if sc == 'A' else (52.9, 55.7)
    for w, (t, V, N) in A.items():
        print(w, 'sanity: hips move over x %.2f..%.2f y %.2f..%.2f' % (V.mean(1)[:, 0].min(), V.mean(1)[:, 0].max(), V.mean(1)[:, 1].min(), V.mean(1)[:, 1].max()))
        see = (t > lim[0]) & (t < lim[1])
        for n in dict.fromkeys(c[0] for c in CAPS):
            D = np.min([np.array([cap(v, *c[1:]) for v in V[see]]) for c in CAPS if c[0] == n], 0); m = D.min(1)
            if m.min() < .03: i = np.unravel_index(D.argmin(), D.shape); bad = m < 0; print('%s - %s: nearest %.0f mm at %.2f (%s), touching in %.0f %% of the pictures %s' % (w, n, D.min() * 1000, t[see][i[0]], N[i[1]], bad.mean() * 100, np.round(t[see][bad][[0, -1]], 2) if bad.any() else ''))
        print(w, 'lowest point %.0f mm, at most %.0f mm over the deck' % ((V[see][..., 2].min() - 7.7) * 1000, (V[see][..., 2].min(1).max() - 7.7) * 1000))
    (t, V, _), (_, U, _) = A['woman'], A['child']; see = np.flatnonzero((t > lim[0]) & (t < lim[1])); d = np.array([cKDTree(V[k]).query(U[k][::4])[0].min() for k in see]); print('woman to child: nearest %.0f mm at %.2f' % (d.min() * 1000, t[see][d.argmin()]))
