"""Loose snow that the silk tears off the crests of the big mountain, as a layer of its own over the finished pictures (half size, 16 bit, colour already multiplied with its cover). No card.
python spray.py <film> <dir with e_*.exr> <out dir> [from=] [to=] [n=14000] [lift=7] [gain=1] [end=19.75,20.18] [then=<film>:<dir>]      pictures count as in the film: s_0525.png belongs to f_0525.png; tools/join_film.py lays it over with spray=<dir>
Where the silk lifts off a place for good, the loose snow there goes up behind the hem, takes the way of the pull, thins out and drifts off."""
import glob, os, sys, time
os.environ['CUDA_VISIBLE_DEVICES'] = ''
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, OpenEXR, warp as wp
from layout import *
from land import land, heights

cv2.setNumThreads(1); a = [v for v in sys.argv[1:] if '=' not in v]; kv = dict(v.split('=', 1) for v in sys.argv[1:] if '=' in v); g = lambda k, d: type(d)(kv.get(k, d)); film, src, out = a; B = f'{DATA}/film_{film}'; os.makedirs(out, exist_ok=True); wp.config.quiet = True; wp.init(); t0 = time.time(); W, H = 960, 540
Q = {n: v for n, v in np.load(f'{B}/film.npz', allow_pickle=True).items()}; WHEN = Q['times']; RATE = round(1 / float(WHEN[1] - WHEN[0])); AT = [(B, src, k + 1) for k in range(len(WHEN))]
if 'then' in kv:          # from its first second on another film goes on (the same way on another clock)
    f2, d2 = kv['then'].split(':'); B2 = f'{DATA}/film_{f2}'; Q2 = {n: v for n, v in np.load(f'{B2}/film.npz', allow_pickle=True).items()}; m = int((WHEN < Q2['times'][0] - 1e-3).sum()); AT = AT[:m] + [(B2, d2, k + 1) for k in range(len(Q2['times']))]; [Q.__setitem__(n, np.concatenate([Q[n][:m], Q2[n]])) for n in ('times', 'pos', 'yaw', 'pitch', 'lens')]; WHEN = Q['times']
x0, y0, wx, wy, cell = [float(v) for v in Q['near']]; nx, ny = int(round(wx / cell)), int(round(wy / cell)); say = lambda *q: print(*q, f'{time.time()-t0:.0f} s', flush=True); ss = lambda v, p, q: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - p) / (q - p), 0, 1))


def sources():
    """Places with loose snow on the upper mountain, more of them on the crests, and the moment when the silk lifts off each of them."""
    from scipy.spatial import cKDTree
    import packed
    rng = np.random.default_rng(17); X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * cell, y0 + (np.arange(ny) + .5) * cell); Z = heights(land('cpu'), X.ravel().astype(np.float32), Y.ravel().astype(np.float32), 'cpu').reshape(X.shape).astype(np.float32); V = np.load(f'{DATA}/rocks_peak.npz')['V']; i, j = ((V[:, 0] - x0) / cell).astype(int), ((V[:, 1] - y0) / cell).astype(int); ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny); np.maximum.at(Z, (j[ok], i[ok]), V[ok, 2]); c = Z - cv2.GaussianBlur(Z, (0, 0), 14 / cell)
    p = (ss(c, .8, 6.) + .10 * ss(c, -2, 1)) * ss(Z, 640, 860); p[:2] = p[-2:] = 0; p /= p.sum(); k = rng.choice(p.size, 3 * g('n', 14000), p=p.ravel()); P = np.c_[X.ravel()[k] + rng.uniform(-.7, .7, len(k)), Y.ravel()[k] + rng.uniform(-.7, .7, len(k)), Z.ravel()[k] + .4]; lo, hi = P.min(0) - 25, P.max(0) + 25
    def gap(n):
        q = packed.load(f'{AT[n - 1][0]}/x_{AT[n - 1][2]:04d}.npy')[::2, ::2].reshape(-1, 3); q = q[np.all((q > lo) & (q < hi), axis=1)]; return cKDTree(q).query(P, distance_upper_bound=60., workers=2)[0] if len(q) else np.full(len(P), 60.)
    with ThreadPoolExecutor(4) as io: D = np.minimum(np.array(list(io.map(gap, range(1, len(WHEN) + 1)))), 60.)
    near_ = D < g('lift', 7.); last = len(WHEN) - 1 - near_[::-1].argmax(0); go_ = near_.any(0) & (last < len(WHEN) - 1); keep = np.nonzero(go_)[0][:g('n', 14000)]; P, last = P[keep], last[keep]; m = len(keep); d = np.array([np.sin(np.radians(-21.)), np.cos(np.radians(-21.))]); go = rng.uniform(7, 20, m); s = np.clip(rng.lognormal(0, .45, m), .4, 2.4)
    out_ = dict(t=WHEN[last] + rng.exponential(.12, m), p=P, v=np.c_[d[0] * go + rng.normal(0, 1.8, m), d[1] * go + rng.normal(0, 1.8, m), rng.uniform(2., 9., m)], drift=(q := rng.uniform(5., 12., m), np.c_[d[0] * q + rng.normal(0, 1.3, m), d[1] * q + rng.normal(0, 1.3, m), rng.normal(-.6, .5, m)])[1], s=2.4 * s, grow=rng.uniform(5., 11., m) * s, a=rng.uniform(.05, .15, m), last=rng.uniform(1.0, 2.0, m), kind=rng.integers(0, 8, m)); say(m, 'clouds of snow; the silk lifts off between', out_['t'].min().round(2), 'and', out_['t'].max().round(2), '; per half second', np.histogram(out_['t'], np.arange(16.4, 21., .5))[0].tolist()); return out_


big = np.random.default_rng(5); yy, xx = np.mgrid[-1:1:64j, -1:1:64j]; rr = np.hypot(xx, yy); LOOKS = [(np.exp(-rr**2 * 2.7) * np.clip(.50 + .42 * cv2.resize(big.standard_normal((w, w)).astype(np.float32), (64, 64), interpolation=cv2.INTER_CUBIC) + .25 * cv2.resize(big.standard_normal((2 * w, 2 * w)).astype(np.float32), (64, 64), interpolation=cv2.INTER_CUBIC), 0, 1.5) * np.clip((1 - rr) * 3.5, 0, 1)).astype(np.float32) for w in (5, 6, 7, 8, 9, 10, 6, 8)]
GOLD, NIGHT = np.array([.88, .71, .48]), np.array([.29, .35, .52])          # light of the picture as it is seen (B G R turned round when it is written): snow with silk still near it, snow in the night


def away(k):
    ch = {n: v for q in OpenEXR.File(f'{AT[k - 1][1]}/e_{AT[k - 1][2]:04d}.exr', separate_channels=True).parts for n, v in q.channels.items()}; aov = lambda k_: next(ch[n].pixels for n in ch if k_ in n.split('.')).astype(np.float32); return AWAY(ch, aov)


def one(k, S):
    T = float(WHEN[k - 1]); c = dict(pos=Q['pos'][k - 1], yaw=float(Q['yaw'][k - 1]), pitch=float(Q['pitch'][k - 1])); r, u, f = cam_axes(c); tx = 18 / float(np.ravel(Q['lens'])[min(k - 1, np.size(Q['lens']) - 1)]); ty = tx * 9 / 16; D = cv2.resize(away(k), (W, H), interpolation=cv2.INTER_AREA); C, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); age = T - S['t']; on = np.nonzero((age > 0) & (age < S['last']))[0]
    if len(on):
        t = age[on]; tau = .7; p = S['p'][on] + S['v'][on] * (tau * (1 - np.exp(-t / tau)))[:, None] + S['drift'][on] * (t - tau * (1 - np.exp(-t / tau)))[:, None]; v = p - np.array(c['pos']); z = v @ f; dist = np.linalg.norm(v, axis=1); R = S['s'][on] + S['grow'][on] * (1 - np.exp(-t / 1.1)) * 1.1; alpha = g('gain', 1.) * S['a'][on] * np.clip(t / .16, 0, 1) * np.exp(-t / .8) * np.clip((S['last'][on] - t) / .7, 0, 1); X, Y = ((v @ r) / z / tx + 1) / 2 * W, (1 - (v @ u) / z / ty) / 2 * H; rx = R / np.maximum(z, 1) / tx / 2 * W; small = np.minimum(rx / 1.2, 1); rx = np.maximum(rx, 1.2); alpha = alpha * small**2 * ss(dist, 210., 430.) * (1 - ss(T, *[float(v) for v in kv.get('end', '19.75,20.18').split(',')])); warm = np.exp(-t / .55)
        for i in np.argsort(-dist):
            if not (z[i] > 25 and -40 < X[i] < W + 40 and -40 < Y[i] < H + 40 and alpha[i] > .004): continue
            a0, a1, b0, b1 = max(int(X[i] - rx[i]), 0), min(int(X[i] + rx[i]) + 2, W), max(int(Y[i] - rx[i]), 0), min(int(Y[i] + rx[i]) + 2, H)
            if a1 <= a0 or b1 <= b0: continue
            e, h = np.meshgrid(((np.arange(a0, a1) + .5 - X[i]) / rx[i]).astype(np.float32), ((np.arange(b0, b1) + .5 - Y[i]) / rx[i]).astype(np.float32)); w = cv2.remap(LOOKS[S['kind'][on[i]]], (e + 1) * 31.5, (h + 1) * 31.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * min(alpha[i], .6) * np.clip((D[b0:b1, a0:a1] - dist[i] - 1.) / 26., 0, 1); col = GOLD * warm[i] + NIGHT * (1 - warm[i]); C[b0:b1, a0:a1] = C[b0:b1, a0:a1] * (1 - w[..., None]) + w[..., None] * col.astype(np.float32); A[b0:b1, a0:a1] = A[b0:b1, a0:a1] * (1 - w) + w
    n = round(float(WHEN[k - 1]) * RATE) + 1; cv2.imwrite(f'{out}/s_{n:04d}.png', np.round(np.clip(np.dstack([C[..., 2], C[..., 1], C[..., 0], A]), 0, 1) * 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 3]); return n, len(on), float(A.max()), float(A.mean())


if __name__ == '__main__':
    line = next(l for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'filmcomp.py'), encoding='utf-8') if "find('Combined.A'), soft_top" in l); w_ = line[line.index("for c in 'RGB'])), ") + len("for c in 'RGB'])), "):]; depth = 0
    for e_, ch_ in enumerate(w_):          # the third thing that `read` in filmcomp.py gives back: how far away everything is
        depth += (ch_ in '([') - (ch_ in ')]')
        if ch_ == ',' and depth == 0: break
    AWAY = eval(f'lambda ch, aov: {w_[:e_]}', dict(np=np)); S = sources(); ks = [k for k in ([int(v) for v in kv['only'].split(',')] if 'only' in kv else range(g('from', 1), g('to', len(WHEN)) + 1)) if os.path.exists(f'{AT[k - 1][1]}/e_{AT[k - 1][2]:04d}.exr')]
    with ThreadPoolExecutor(g('many', 10)) as io: R = [v for v in io.map(lambda k: one(k, S), ks)]
    print('film picture: clouds, densest, mean cover  ' + ', '.join(f'{r[0]}: {r[1]}, {r[2]:.2f}, {r[3]:.4f}' for r in R[::max(1, len(R) // 14)])); say(len(R), 'layers; finished')
