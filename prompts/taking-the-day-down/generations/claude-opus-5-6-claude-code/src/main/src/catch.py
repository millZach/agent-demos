"""The hem catches on the tip of the summit. It passes that tip at 19.20 s of the film; from there on this one spot of the net stays on it. The cloth around gathers in folds that run to the tip and is drawn out into a strip that goes straight and tight from
the tip to the silk that is leaving, and opens there like a trumpet. The silk itself runs on over the plain, faster and faster, up to the horizon, with the night right behind its hem. At the end the strip lies exactly where the band of the ending lies
(ribbon.npz, written by finale/src/fin_ribbon.py), so the two can be dissolved into one another.
python catch.py <movement>[,<movement>...] <new name> [key=value ...]     writes data/pull/<new name>, the coarse net, for quick films; filmprep.py does the same to the fine net when data/pull/<movement>/catch.json exists"""
import glob, json, os, shutil, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from layout import DATA

KEYS = dict(spot=[3, 848], at=19.20, gather=[19.20, 19.46], pleats=.20, folds=13,
            far=[[19.2, 130], [19.3, 210], [19.4, 300], [19.5, 380], [19.6, 450], [19.8, 540], [20.0, 600], [20.7, 700]],          # so many metres of cloth round the spot are drawn into the strip and its mouth
            open=[[19.2, .3], [19.4, .45], [19.6, .8], [19.8, 1.5], [20.0, 2.6], [20.2, 4.], [20.7, 6.]],          # how late the strip widens towards the silk: .4 is a plain cone
            even=[[19.2, 0], [19.8, 0], [19.9, .7], [20.0, 1.5], [20.1, 2.3], [20.2, 3.], [20.4, 4.2], [20.7, 5.2]],          # how much finer the net lies near the tip than at the far end of the strip
            long=[[19.2, 6], [19.3, 75], [19.4, 160], [19.5, 240], [19.6, 325], [19.7, 430], [19.8, 610], [19.9, 1050], [20.0, 1750], [20.1, 2500], [20.2, 3400], [20.3, 4800], [20.4, 6800], [20.5, 9800], [20.6, 13800], [20.7, 19000]],          # length of the strip
            bear=[[19.2, -4], [19.3, -10], [19.4, -15], [19.5, -18], [19.6, -20], [19.7, -21], [20.7, -21]],          # where it goes, seen from the tip: degrees from north ...
            pitch=[[19.2, 18], [19.3, 17], [19.4, 12], [19.5, 5], [19.6, -1], [19.7, -5], [19.8, -7.5], [19.9, -8.5], [20.0, -8.3], [20.1, -7.6], [20.2, -6.8], [20.3, -5.6], [20.4, -4.4], [20.5, -3.2], [20.7, -1.6]],          # ... and up or down
            down=[30., 31.], lift=[20.34, 20.52],          # from when on its far end lies on the land (never: it hangs in the air, and its mouth comes down to the silk); when it rises into the line of the finished band
            run=[[19.76, 0], [19.82, 60], [19.88, 220], [19.94, 520], [20.0, 860], [20.1, 1300], [20.2, 1850], [20.3, 2900], [20.4, 4500], [20.5, 7150], [20.6, 10850], [20.7, 15500]], way=-12., cone=1.7)          # so much farther than in the movement the silk has run, and in which direction
ease = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(x, 0, 1)); soft = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


class Catch:
    def __init__(s, Q, n, ground, keys=None):
        """ground(x, y): how high the land with its treetops is."""
        s.k = {**KEYS, **(keys or {})}; R = np.load(f'{DATA}/ribbon.npz'); s.rt, s.rs, s.P = R['t'].astype(float), R['s'].astype(float), R['P'].astype(float); s.mid = s.P.mean(2); m = Q['plan'].shape[0]; f = (n - 1) // (m - 1); P = Q['plan'].astype(np.float32); s.ground = ground
        if f > 1: import cv2; g = np.linspace(0, m - 1, n, dtype=np.float32); P = cv2.remap(P, *np.meshgrid(g, g), cv2.INTER_LINEAR)
        s.j, s.i = s.k['spot'][0] * f, s.k['spot'][1] * f; way = np.array([.150, .989]); acr = np.array([.989, -.150]); e = P - P[s.j, s.i]; a, b = e @ way, e @ acr; s.r = np.hypot(a, b); s.th = np.where(a < 0, np.sign(b) * np.pi / 2, np.arctan2(b, np.maximum(a, 1e-6))); s.n = n
        s.key = {q: PchipInterpolator(*np.array(v, float).T, extrapolate=False) for q, v in s.k.items() if isinstance(v, list) and isinstance(v[0], list)}

    def val(s, q, t): v = s.k[q]; return float(s.key[q](np.clip(t, v[0][0], v[-1][0])))

    def band(s, t, d, q):
        """The finished band at film second t, d metres from the tip, q 0 (upper hem) to 1 (lower hem) across; and its middle."""
        i = np.clip((t - s.rt[0]) / (s.rt[1] - s.rt[0]), 0, len(s.rt) - 1.001); k = int(i); f = i - k; P, M = s.P[k] * (1 - f) + s.P[k + 1] * f, s.mid[k] * (1 - f) + s.mid[k + 1] * f; u = np.interp(d, s.rs, np.arange(len(s.rs))); over = np.maximum(d - s.rs[-1], 0)[:, None] * np.array([-.3578, .9320, .0217])
        return np.stack([map_coordinates(P[..., c], [u, q * (P.shape[1] - 1)], order=1, mode='nearest') for c in range(3)], -1) + over, np.stack([np.interp(u, np.arange(len(M)), M[:, c]) for c in range(3)], -1) + over

    def along(s, r, far, t):
        """How far along the strip (0 at the tip, 1 where it is silk like all the rest) the cloth r metres from the caught spot comes to lie."""
        u = np.clip(r / far, 0, 1); b = s.val('even', t); v = u if b < 1e-3 else np.expm1(b * u) / np.expm1(b); return 1 - (1 - v)**2.3

    def at(s, X, t):
        if t <= s.k['at'] + 1e-6: return X
        film, t = t, s.val('clock', t) if 'clock' in s.key else t          # the way over the plain on a slower clock (tools/slow.py); the finished band keeps the time of the film
        dt_ = X.dtype; X = X.astype(np.float64); kv = s.k; tip = s.band(film, np.zeros(1), np.full(1, .5))[1][0]; g = float(ease((t - kv['gather'][0]) / (kv['gather'][1] - kv['gather'][0]))); far, k_, L = s.val('far', t), s.val('open', t), s.val('long', t); X0 = X
        E = s.val('run', t)
        if E > 0:          # the silk runs on over the plain and keeps its height above the land
            w_ = np.radians(kv['way']); x, y = X[..., 0], X[..., 1]; X = X.copy(); h = X[..., 2] - s.ground(x, y); X[..., 0] += E * np.sin(w_); X[..., 1] += E * np.cos(w_); X[..., 2] = s.ground(X[..., 0], X[..., 1]) + h
        spot = X[s.j, s.i].copy()
        # where the strip meets the silk
        b_, p_ = np.radians(s.val('bear', t)), np.radians(s.val('pitch', t)); air = tip + L * np.array([np.sin(b_) * np.cos(p_), np.cos(b_) * np.cos(p_), np.sin(p_)]); dn = float(soft((t - kv['down'][0]) / (kv['down'][1] - kv['down'][0]))); A = air
        if dn > 0: G = air.copy(); G[:2] = tip[:2] + L * np.array([np.sin(b_), np.cos(b_)]); G[2] = s.ground(G[None, :1], G[None, 1:2])[0, 0] + 14.; A = air * (1 - dn) + G * dn
        end = s.band(film, np.full(1, L), np.full(1, .5))[1][0]; up = float(soft((t - kv['lift'][0]) / (kv['lift'][1] - kv['lift'][0]))); A2 = A * (1 - up) + end * up; s.A = A2
        shift = A - spot; Rc = max(far * 1.2, kv['cone'] * np.linalg.norm(shift)); m = np.nonzero(s.r < Rc); r, th = s.r[m], s.th[m]; q = .5 + th / np.pi; c = 1 - ease(r / Rc); x1 = X[m] + c[:, None] * shift
        if dn > 0: hh = X[m][:, 2] - s.ground(X[m][:, 0], X[m][:, 1]); z = s.ground(x1[:, 0], x1[:, 1]) + hh * (1 - c) + np.minimum(hh, 14.) * c; x1[:, 2] = x1[:, 2] * (1 - dn) + z * dn
        # the strip: the band of the ending, turned so that it goes to that place, and out of it the mouth
        sig = s.along(r, far, t); op = sig**k_; B, M = s.band(film, sig * L - 6.8 * np.exp(-r / 3.), q); a0, a1 = end - tip, A2 - tip; e0, e1 = a0 / np.linalg.norm(a0), a1 / np.linalg.norm(a1); v = np.cross(e0, e1); cc = float(e0 @ e1); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); T = np.eye(3) + K + K @ K / (1 + cc)
        mid = tip + (M - tip) @ T.T * (np.linalg.norm(a1) / np.linalg.norm(a0)); y = mid + (B - M) @ T.T * (1 - sig**3)[:, None] + op[:, None] * (x1 - A); y = np.where((r < far)[:, None], y, x1 + (A2 - A) * (c**2)[:, None])
        o = X.copy(); o[m] = y
        if g < 1: Rs = max(110., 1.15 * np.linalg.norm(tip - X0[s.j, s.i])); near = X0 + ((1 - ease(s.r / Rs))[..., None]) * (tip - X0[s.j, s.i]); o = near * (1 - g) + o * g
        # folds: they all run to the tip, close and sharp there, wide and soft farther out
        if kv['pleats'] > 0:
            m = np.nonzero(s.r < 2.4 * far); r, q = s.r[m], .5 + s.th[m] / np.pi; nn = np.cross(np.gradient(o, axis=1), np.gradient(o, axis=0))[m]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); sig = s.along(r, far, t); op = sig**(k_ * g); wide = np.pi * r * op / kv['folds']; n_ = kv['folds']
            p = q * n_ + .55 * np.sin(q * 9.1 + 1.) + .35 * np.sin(r / 90. + q * 6); h = np.abs(np.sin(np.pi * p)) - .6 + .3 * np.sin(2 * np.pi * (p * 2.3 + .4)); amp = kv['pleats'] * np.minimum(wide, 45.) * np.sqrt(np.clip(1 / np.maximum(op, .06) - 1, .25, 6.)) * (1 - ease((r - .7 * far) / (1.7 * far))) * soft(wide / 2.5) * soft((t - kv['at']) / .12); edge = soft(np.minimum(q, 1 - q) / .05); o[m] = o[m] + nn * (amp * h * edge)[:, None]
        return o.astype(dt_)


def ground_of(dev='cpu'):
    """The land under the silk without its small bumps: what rests on this keeps its folds and gets no spikes when it is moved on."""
    import cv2; from land import land, heights
    L = land(dev, pre='canopy_'); c = 30.; x0, y0, nx, ny = -9000., 2500., 500, 640; x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * c, y0 + (np.arange(ny) + .5) * c); z = heights(L, x.ravel().astype(np.float32), y.ravel().astype(np.float32), dev).reshape(ny, nx).astype(np.float32); z = cv2.GaussianBlur(cv2.dilate(z, np.ones((3, 3), np.uint8)), (0, 0), 4., borderType=cv2.BORDER_REPLICATE)
    def g(x, y):
        s = np.shape(x); u, v = ((np.ravel(q) - o) / c - .5 for q, o in ((x, x0), (y, y0))); return map_coordinates(z, [v, u], order=1, mode='nearest').reshape(s).astype(np.float64)
    return g


def main():
    a, b = sys.argv[1:3]; kv = dict(q.split('=', 1) for q in sys.argv[3:]); since, until = float(kv.pop('since', 18.9)), float(kv.pop('until', 20.6)); keys = {k: json.loads(v) for k, v in kv.items()}; Q_ = f'{DATA}/pull/{b}'; shutil.rmtree(Q_, ignore_errors=True); os.makedirs(Q_); f = {}
    from concurrent.futures import ThreadPoolExecutor
    for d in a.split(','): f.update({int(os.path.basename(p)[2:-4]): p for p in glob.glob(f'{DATA}/pull/{d}/x_*.npy')})
    d = a.split(',')[-1]; Q = dict(np.load(f'{DATA}/pull/{d}/meta.npz')); ns = [n for n in sorted(f) if since - 1e-6 <= n / 60 <= until + 1e-6]; C = Catch(Q, np.load(f[ns[0]]).shape[0], ground_of(), keys)

    def one(n): Y = C.at(np.load(f[n]), n / 60); np.save(f'{Q_}/x_{n:04d}.npy', Y); return n
    with ThreadPoolExecutor(6) as io: print(len(list(io.map(one, ns))), 'pictures', flush=True)
    [shutil.copyfile(f'{DATA}/pull/{d}/{q}', f'{Q_}/{q}') for q in ('meta.npz', 'fan.npz') if os.path.exists(f'{DATA}/pull/{d}/{q}')]; json.dump(C.k, open(f'{Q_}/catch.json', 'w'))


if __name__ == '__main__': import warp as wp; wp.config.quiet = True; wp.init(); main()
