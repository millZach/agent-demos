"""The night wind that works the scrap loose, made visible: loose snow blows off the edges of the summit just before the hole slips off the horn. A layer of its own over the finished pictures (half size, 16 bit, colour already multiplied with its cover, like src/spray.py). No card.
python fin_gust.py <out dir> [from=655] [to=732] [only=670,680] [n=34000] [gain=.8] [rock=data/fin/land] [way=scrap_way.txt] [over=<dir with f_*.png>:<new dir>]
Writes s_0680.png for the film picture 680. over= lays it over the pictures at once. way= seconds, place and size of the scrap (one line a picture): what is near it is lit by it."""
import os, sys, time
[os.environ.setdefault(k, '2') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMBA_NUM_THREADS')]
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, numba
from layout import *
from fin_time import *

cv2.setNumThreads(1); a = [v for v in sys.argv[1:] if '=' not in v]; kv = dict(v.split('=', 1) for v in sys.argv[1:] if '=' in v); g = lambda k, d: type(d)(kv.get(k, d)); out = a[0]; os.makedirs(out, exist_ok=True); t0 = time.time(); say = lambda *q: print(*q, f'{time.time()-t0:.0f} s', flush=True)
W, H = 960, 540; rng = np.random.default_rng(23); az = np.radians(112.); WIND = np.array([np.sin(az), np.cos(az), .10]); WIND /= np.linalg.norm(WIND); SPEED = 25.          # the same wind that carries the scrap (fin_sim.py, after the tear)
GUSTS = np.array([(21.99, .09, .25), (22.37, .14, 1.0), (22.66, .10, .62), (23.00, .12, .10)])          # when, how long, how much: it begins with the wind in the sound (21.9 s), the strongest one takes the scrap (free at 22.62 s)
NIGHT, GOLD = np.array([.28, .355, .51]), np.array([.95, .74, .46])          # thick snow in the night, and close to the silk (R G B as seen)
R_ = kv.get('rock') or next(d for d in (f'{DATA}/fin/land', f'{DATA}/fin_rock') if os.path.exists(f'{d}/rock_fine_v.npy')); HORN = next(f'{d}/rock_horn_night_v.npy' for d in (f'{DATA}/build_band', R_) if os.path.exists(f'{d}/rock_horn_night_v.npy') and os.path.getsize(f'{d}/rock_horn_night_v.npy') > 4e6)
way_ = np.loadtxt(kv['way']) if 'way' in kv else None


@numba.njit(cache=True)
def splat(D, P, eye, r, u, f, tx, ty):
    """How far away the rock is, from its points (they lie closer together than the pixels)."""
    h, w = D.shape
    for i in range(len(P)):
        x, y, z = P[i, 0] - eye[0], P[i, 1] - eye[1], P[i, 2] - eye[2]; q = x * f[0] + y * f[1] + z * f[2]
        if q < 4: continue
        X = ((x * r[0] + y * r[1] + z * r[2]) / q / tx + 1) / 2 * w; Y = (1 - (x * u[0] + y * u[1] + z * u[2]) / q / ty) / 2 * h; d = np.sqrt(x * x + y * y + z * z)
        for b in range(int(Y - .6), int(Y + .6) + 1):
            for c in range(int(X - .6), int(X + .6) + 1):
                if 0 <= b < h and 0 <= c < w and d < D[b, c]: D[b, c] = d


V, UP = np.load(f'{R_}/rock_fine_v.npy'), np.load(f'{R_}/rock_fine_up.npy'); e = V - S.astype(np.float32); on = (np.abs(e[:, :2]) < 60).all(1); V, UP = V[on], UP[on]; ROCK = np.concatenate([V, np.load(HORN).astype(np.float32)]); say(f'{len(ROCK)/1e6:.1f} million points of rock')


def sources():
    """Places with snow on edges that stand in the wind and fall away behind it."""
    c = .5; m = int(120 / c); x0, y0 = S[0] - 60, S[1] - 60; I = lambda p: (np.clip(((p[:, 0] - x0) / c).astype(int), 0, m - 1), np.clip(((p[:, 1] - y0) / c).astype(int), 0, m - 1)); Z = np.full((m, m), -1e3, np.float32); i, j = I(ROCK); np.maximum.at(Z, (j, i), ROCK[:, 2]); Z = np.where(Z < -900, cv2.erode(np.where(Z < -900, 1e4, Z).astype(np.float32), np.ones((5, 5))), Z); Z[Z > 5e3] = 900
    k = rng.choice(np.nonzero(UP > .7)[0], 400000); p = V[k]; i, j = I(p); top = p[:, 2] > Z[j, i] - .5; p = p[top]; at = lambda s: (lambda q: Z[q[1], q[0]])(I(p + (WIND * s)[None])); before = np.max([at(-s) - .25 * s for s in (2, 4, 6, 9, 13)], 0); behind = np.mean([at(s) for s in (1.5, 3, 5)], 0); w = (.22 + .78 * np.clip((p[:, 2] - before + 2.) / 4., 0, 1)) * np.clip((p[:, 2] - behind + .3) / 2.6, 0, 1); h = p[:, 2] - S[2]; w *= np.clip((h + 62) / 24, 0, 1)**2 * (1 + 2.2 * np.clip((h + 34) / 12, 0, 1)) + .01; cell_ = ((p - S) // 1.5).astype(np.int64) @ np.array([1, 1000, 1000000]); _, back_, many_ = np.unique(cell_, return_inverse=True, return_counts=True); w /= many_[back_.ravel()]; w *= .5 / np.percentile(w, 99); say(f'{(w > .1).sum()} edges with snow, heights {np.percentile(h[w > .1], [5, 50, 95]).round(1)}'); return p[rng.choice(len(p), g('n', 34000), p=w / w.sum())].astype(float)


P0 = sources(); n = len(P0); q = rng.choice(len(GUSTS), n, p=GUSTS[:, 2] * GUSTS[:, 1] / (GUSTS[:, 2] * GUSTS[:, 1]).sum()); BORN = GUSTS[q, 0] + GUSTS[q, 1] * rng.normal(0, 1, n) + np.clip((P0 - S) @ WIND, -60, 60) / 26.; LIFE = np.clip(rng.lognormal(.52, .34, n), .7, 3.); SIZE = np.clip(rng.lognormal(-1.1, .5, n), .12, 1.1); GROW = rng.uniform(1.4, 3.8, n); ALPHA = rng.uniform(.016, .062, n); KIND = rng.integers(0, 8, n); FAST = np.clip(rng.normal(1., .22, n), .5, 1.6); LIFT = rng.uniform(1.5, 9., n)
KM = rng.normal(0, 1, (14, 3)); KM *= (2 * np.pi / np.geomspace(3.5, 26., 14))[:, None] / np.linalg.norm(KM, axis=1)[:, None]; AM = np.cross(rng.normal(0, 1, (14, 3)), KM); AM *= (np.geomspace(1.2, 4.6, 14))[:, None] / np.linalg.norm(AM, axis=1)[:, None]; PH = rng.uniform(0, 7, 14)          # eddies without sources: the air only turns
ks = [int(v) for v in kv['only'].split(',')] if 'only' in kv else list(range(g('from', 655), g('to', 732) + 1)); at_ = {k: (k - 1) / FPS for k in ks}


def flight_():
    """Where every little cloud is in every picture: blown off, up over the edge, then along with the wind and its eddies."""
    p, v, X, dt = P0.copy(), WIND * 2. + rng.normal(0, .4, (n, 3)), {}, 1 / 120; t = min(BORN.min(), min(at_.values())) - .01; todo = sorted(at_.items(), key=lambda q: q[1])
    while todo:
        while todo and todo[0][1] <= t: k = todo.pop(0)[0]; X[k] = (p.astype(np.float32).copy(), v.astype(np.float32).copy())
        on = np.nonzero((BORN <= t) & (t < BORN + LIFE))[0]
        if len(on): age = t - BORN[on]; r = p[on] - WIND * SPEED * .75 * t; eddy = np.cos(r @ KM.T + PH) @ AM; air = WIND * (SPEED * FAST[on] * (.35 + .65 * np.clip(age / .5, 0, 1)))[:, None] + eddy * np.clip(age / .25, .2, 1)[:, None]; air[:, 2] += LIFT[on] * np.exp(-age / .28) - .7; v[on] += (air - v[on]) * min(dt / .10, 1); p[on] += v[on] * dt
        t += dt
    return X


big = np.random.default_rng(5); yy, xx = np.mgrid[-1:1:64j, -1:1:64j]; rr = np.hypot(xx, yy); LOOKS = [(np.exp(-rr**2 * 2.6) * np.clip(.50 + .45 * cv2.resize(big.standard_normal((w, 2 * w)).astype(np.float32), (64, 64), interpolation=cv2.INTER_CUBIC).T + .30 * cv2.resize(big.standard_normal((2 * w, 3 * w)).astype(np.float32), (64, 64), interpolation=cv2.INTER_CUBIC), 0, 1.6) * np.clip((1 - rr) * 3.5, 0, 1)).astype(np.float32) for w in (4, 5, 6, 7, 5, 6, 4, 8)]


def one(k):
    now = at_[k]; c = cam(now); r, u, f = cam_axes(c); tx = 18 / c['lens']; ty = tx * 9 / 16; eye = np.array(c['pos'], float); D = np.full((H, W), 1e5, np.float32); splat(D, ROCK, eye, r, u, f, tx, ty); C, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); p, v = X[k]; age = now - BORN; on = np.nonzero((age > 0) & (age < LIFE))[0]; p, v, t = p[on].astype(float), v[on].astype(float), age[on]
    q = p - eye; z = q @ f; dist = np.linalg.norm(q, axis=1); R = SIZE[on] + GROW[on] * (1 - np.exp(-t / .9)); px = W / 2 / tx / np.maximum(z, 1); X_, Y_ = ((q @ r) / np.maximum(z, 1) / tx + 1) / 2 * W, (1 - (q @ u) / np.maximum(z, 1) / ty) / 2 * H; vx, vy = v @ r, -(v @ u); sp = np.hypot(vx, vy) + 1e-6; vx, vy = vx / sp, vy / sp; long_ = R * (1.5 + 1.4 * np.exp(-t / .35)) * np.clip(sp / 9., .35, 1.2)
    al = g('gain', .8) * (1 - float(ss(now, 22.95, 23.9))) * ALPHA[on] * np.clip(t / .07, 0, 1) * (SIZE[on] / R)**.45 * np.clip((LIFE[on] - t) / (.75 * LIFE[on]), 0, 1); glow = float(values(now)['glow']) if way_ is not None else 0.
    if glow > 0: w_ = np.array([np.interp(now, way_[:, 0], way_[:, j]) for j in range(1, 5)]); warm = glow * .85 / (1 + (np.linalg.norm(p - w_[:3], axis=1) / 8.)**2)
    else: warm = np.zeros(len(on))
    for i in np.argsort(-dist):
        if z[i] < 12 or al[i] < .003: continue
        a_, b_ = max(long_[i] * px[i], .9), max(R[i] * px[i] * .62, .9); al_ = al[i] * min(R[i] * px[i] * .62 / .9, 1); ex, ey = np.hypot(a_ * vx[i], b_ * vy[i]), np.hypot(a_ * vy[i], b_ * vx[i]); x0, x1, y0, y1 = max(int(X_[i] - ex), 0), min(int(X_[i] + ex) + 2, W), max(int(Y_[i] - ey), 0), min(int(Y_[i] + ey) + 2, H)
        if x1 <= x0 or y1 <= y0: continue
        dx, dy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) + .5 - X_[i], np.arange(y0, y1, dtype=np.float32) + .5 - Y_[i]); e_, h_ = (dx * vx[i] + dy * vy[i]) / a_, (-dx * vy[i] + dy * vx[i]) / b_
        w = cv2.remap(LOOKS[KIND[on[i]]], ((e_ + 1) * 31.5).astype(np.float32), ((h_ + 1) * 31.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * al_ * np.clip((D[y0:y1, x0:x1] - dist[i] + .5) / 1.6, 0, 1); col = (GOLD * warm[i] + NIGHT * (1 - warm[i])).astype(np.float32); C[y0:y1, x0:x1] = C[y0:y1, x0:x1] * (1 - w[..., None]) + w[..., None] * col; A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - w) + w
    lay = np.clip(np.dstack([C[..., 2], C[..., 1], C[..., 0], A]), 0, 1); cv2.imwrite(f'{out}/s_{k:04d}.png', np.round(lay * 65535).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 3])
    if 'over' in kv:
        src, dst = kv['over'].split(':'); v_ = cv2.imread(f'{src}/f_{k:04d}.png', cv2.IMREAD_UNCHANGED); m = 65535. if v_.dtype == np.uint16 else 255.; L_ = cv2.resize(lay.astype(np.float32), (v_.shape[1], v_.shape[0]), interpolation=cv2.INTER_CUBIC); L_ = np.clip(L_, 0, 1); w = v_ / m * (1 - L_[..., 3:]) + L_[..., :3]; noise = np.random.default_rng(k).uniform(-.5, .5, w.shape) if m == 255. else 0; cv2.imwrite(f'{dst}/f_{k:04d}.png', np.clip(np.round(w * m + noise * (L_[..., 3:] > .002)), 0, m).astype(v_.dtype))
    return k, len(on), float(A.max()), float(A.mean())


if __name__ == '__main__':
    if 'over' in kv: os.makedirs(kv['over'].split(':')[1], exist_ok=True)
    X = flight_(); say(n, 'little clouds on their way')
    with ThreadPoolExecutor(g('many', 6)) as io: res = list(io.map(one, ks))
    print('picture: clouds, densest, mean cover  ' + ', '.join(f'{q[0]}: {q[1]}, {q[2]:.2f}, {q[3]:.4f}' for q in res[::max(1, len(res) // 16)])); say(len(res), 'layers; finished')
