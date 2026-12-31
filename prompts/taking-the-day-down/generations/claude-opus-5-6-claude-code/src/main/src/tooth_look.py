"""How the silk lies over the tooth on the summit (rocks_horn.npz), moment by moment: height of the cloth above every part of the tooth.   SHOT=race FLY=whole python tooth_look.py <movement>[,<movement>...] [from=17] [to=20.6]"""
import sys, glob, os, numpy as np
from layout import DATA
a = sys.argv[1]; kv = dict(q.split('=') for q in sys.argv[2:]); f0, f1 = float(kv.get('from', 17)), float(kv.get('to', 20.6))
V = np.load(f'{DATA}/rocks_horn.npz')['V']; top = V[V[:, 2].argmax()]; f = {}
for m in a.split(','): f.update({int(os.path.basename(p)[2:-4]): p for p in glob.glob(f'{DATA}/pull/{m}/x_*.npy')})
print('tooth: top', top.round(1), 'low', V[:, 2].min().round(1)); bins = [(z, V[np.abs(V[:, 2] - z) < .6]) for z in (1112, 1118, 1122, 1126, 1130, 1133, 1135.2)]
print('      ' + ''.join(f'{z:>9}' for z, _ in bins) + '    width of the tooth: ' + ' '.join(f'{np.ptp(b[:, 0]):.1f}x{np.ptp(b[:, 1]):.1f}' for _, b in bins))
def over(X, p):
    """Cloth height straight above point p (highest sheet), None where there is no cloth."""
    A, B, C, D = X[:-1, :-1], X[:-1, 1:], X[1:, :-1], X[1:, 1:]; best = None
    for T in ((A, B, C), (D, C, B)):
        P = [t[..., :2] - p[:2] for t in T]; c = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]; w = [c(P[1], P[2]), c(P[2], P[0]), c(P[0], P[1])]; s = sum(w); ok = ((np.minimum(np.minimum(w[0], w[1]), w[2]) >= 0) | (np.maximum(np.maximum(w[0], w[1]), w[2]) <= 0)) & (np.abs(s) > 1e-9)
        if ok.any(): z = sum(w[i][ok] / s[ok] * T[i][..., 2][ok] for i in range(3)); best = max(z.max(), best if best is not None else -1e9)
    return best
for n in sorted(f):
    t = n / 60
    if f0 - 1e-6 <= t <= f1 + 1e-6 and (n % 6 == 0 or t > 18.9):
        X = np.load(f[n]).astype(np.float64); k = np.hypot(X[..., 0] - top[0], X[..., 1] - top[1]) < 400; row = np.nonzero(k.any(1))[0]; col = np.nonzero(k.any(0))[0]
        if not len(row): print(f'{t:6.2f}  no cloth within 400 m'); continue
        Y = X[max(row[0] - 2, 0):row[-1] + 3, max(col[0] - 2, 0):col[-1] + 3]; z = over(Y, top); print(f'{t:6.2f}  above the top of the tooth: ' + (f'{z - top[2]:7.1f} m' if z is not None else '   no cloth'))
