"""The whole film from its parts: takes every picture from the part it belongs to and lets the parts melt into each other where they overlap (mixed as light, not as pixel values).
python tools/join_film.py <out folder> <part>:<folder>:<first film second>:<from>:<to> ...      from/to: the seconds this part covers; where two parts cover the same time they dissolve
wipe=<part>:<from>:<to>[:<metres>]     this part does not dissolve into the next one everywhere at once: the next one comes from near to far, up to the horizon, as if the edge of the silk ran away over the land (needs its pictures d_*.png with distances). With <metres>: up to that distance the silk of this part has done it itself
front=<part>:<second>=<km>,<second>=<km>,...     for wipe with <metres>: how far away the hem of the silk is at which second; the night follows it over the land
late=<part>:<x0>:<x1>:<y0>:<y1>:<from>:<to>     inside this box (points of 1920x1080, soft edge) the next part comes in at another time than everywhere else: something that differs there can leave the picture first
gold=<part>:<from>:<to>     what is golden in the next part (the strip that hangs on the summit) comes in first, at these seconds: while the big silk still sweeps over the summit, so one sees it get caught
slide=<part>,<part>     when these parts go over into the next one the edge of the silk slides from its old place to its new one; without it the old edge fades like a ghost
spray=<folder>     layers s_*.png (src/spray.py: loose snow that the silk tears off the crests) are laid over the finished pictures
only=106-506     only these pictures of the film (parts that are not there yet do not matter then)
Writes f_0001.png ... at 30 a second. Pictures in a part are called p_0001.png ... counted from its first film second; a part with first=film counts in film pictures already."""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

cv2.setNumThreads(1); FPS = float(os.environ.get('FPS', 30)); out = sys.argv[1]; os.makedirs(out, exist_ok=True); parts = []
WIPE = {q[5:].split(':')[0]: tuple(float(v) for v in q[5:].split(':')[1:]) for q in sys.argv[2:] if q.startswith('wipe=')}
for a in [q for q in sys.argv[2:] if '=' not in q]: name, folder, first, a0, a1 = a.rsplit(':', 4) if a.count(':') > 4 else a.split(':'); parts.append((name, folder, first, float(a0), float(a1)))
GOLD = {q[5:].split(':')[0]: tuple(float(v) for v in q[5:].split(':')[1:]) for q in sys.argv[2:] if q.startswith('gold=')}
LATE = {q[5:].split(':')[0]: tuple(float(v) for v in q[5:].split(':')[1:]) for q in sys.argv[2:] if q.startswith('late=')}
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055)**2.4); back = lambda v: np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055); TAB = lin(np.arange(256) / 255.).astype(np.float32)


odd = lambda v: int(round((v - 1) / 2)) * 2 + 1          # an odd number of points near v
block = lambda v: np.ones((odd(v), odd(v)), np.uint8)


def silk(im):
    """Where the silk is: gold against the blue of the night. Small specks (lit windows) do not count."""
    v = im.astype(np.float32); z = im.shape[1] / 1920; m = ((v[..., 2] - v[..., 0] > 14) & (v[..., 2] > 38)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, block(9 * z)); return cv2.morphologyEx(m, cv2.MORPH_CLOSE, block(9 * z))


def slide(a, b, w, reach=420.):
    """A dissolve in which the hem of the silk moves from its place in one picture to its place in the other: both pictures are shifted along the distance to their own hem until the two hems lie on each other, then mixed. So the hem keeps its seam and its shine. w: how far (picture or number)."""
    z = a.shape[1] / 1920; reach = reach * z; W2 = np.asarray(w, np.float32); W2 = W2[..., 0] if W2.ndim == 3 else W2 + np.zeros(a.shape[:2], np.float32); far = lambda m: cv2.GaussianBlur(cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) - cv2.distanceTransform(m, cv2.DIST_L2, 5), (0, 0), 5 * z); ma, mb = silk(a), silk(b); fa, fb = far(ma), far(mb); fs = fa * (1 - W2) + fb * W2; y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    def moved(im, f, m):
        gx, gy = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=5, scale=1 / 128.), cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=5, scale=1 / 128.); n = np.maximum(np.hypot(gx, gy), .35); d = cv2.GaussianBlur((f - fs) * np.exp(-(fs / reach)**2), (0, 0), 4 * z); X, Y = x - d * gx / n, y - d * gy / n; left = cv2.remap(cv2.dilate(m, block(5 * z)).astype(np.float32), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * np.clip((fs - 5 * z) / (8 * z), 0, 1); return cv2.remap(TAB[im], X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), cv2.GaussianBlur(1 - .9995 * cv2.dilate(left, block(11 * z)), (0, 0), 1.5 * z)[..., None]          # left: threads of silk that stay outside the new hem, along the middle of a long tail; there the other picture counts
    (A, oa), (B, ob) = moved(a, fa, ma), moved(b, fb, mb); q = W2[..., None]; u, v = (1 - q) * oa, q * ob; return (A * u + B * v) / np.maximum(u + v, 1e-5)


def combed(im, m, much):
    """The strip on the summit is so crumpled there that its creases look like grain: it is smoothed along its length, and long folds are left. The last piece, wound around the needle, stays as it is, and only silk changes: what lies between silk and rock is still seen."""
    z = im.shape[1] / 1920; y, x = np.nonzero(m[:, :]); up = y < 590 * z
    if up.sum() < 800 * z * z: return im
    x, y = x[up].astype(np.float64), y[up].astype(np.float64); c = np.cov(x, y); w, v = np.linalg.eigh(c); d = v[:, 1] if v[1, 1] < 0 else -v[:, 1]; n = odd(45 * z); ker = np.zeros((n, n), np.float32); cv2.line(ker, tuple(int(round(n / 2 - .5 - q * n / 2)) for q in d), tuple(int(round(n / 2 - .5 + q * n / 2)) for q in d), 1., 1, cv2.LINE_AA); ker /= ker.sum(); M = m.astype(np.float32); M[int(600 * z):] = 0; L = TAB[im]; blur = cv2.filter2D(L * M[..., None], -1, ker) / np.maximum(cv2.filter2D(M, -1, ker), 1e-3)[..., None]
    end = np.quantile(x * d[0] + y * d[1], .9995); Y, X = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32); near = np.clip((end - X * d[0] - Y * d[1] - 34 * z) / (70 * z), 0, 1).astype(np.float32); near = near * near * (3 - 2 * near)          # d points up to the needle
    warm = cv2.morphologyEx((im[..., 2].astype(np.int16) > im[..., 0].astype(np.int16) + 6).astype(np.uint8), cv2.MORPH_CLOSE, block(3 * z)); inside = cv2.GaussianBlur(cv2.erode(M * warm, block(4 * z)), (0, 0), 1.1 * z)
    k = (inside * near * np.clip((600 - np.arange(im.shape[0], dtype=np.float32) / z) / 60, 0, 1)[:, None] * .85 * much)[..., None]; return (back(L * (1 - k) + blur * k) * 255).clip(0, 255).round().astype(np.uint8)


FRONT = {q[6:].split(':')[0]: (lambda t: (t[:, 0], np.log2(t[:, 1] * 1000)))(np.array([[float(v) for v in e.split('=')] for e in q[6:].split(':')[1].split(',')])) for q in sys.argv[2:] if q.startswith('front=')}; _land = {}


def LAND(folder, k, shape, here=0):
    """How far the land is (log2 of metres), without silk in front of it: from the last picture of the part."""
    if os.path.exists(f'{folder}/l_{here:04d}.png'):          # worked out for this very picture (tools/landfar.py), needed as soon as the camera flies on for a while. The summit there is the bare map of it, so what it hides above the horizon counts as sky
        z = shape[1] / 1920; l = cv2.resize(cv2.imread(f'{folder}/l_{here:04d}.png', cv2.IMREAD_UNCHANGED), (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 65535 * 17; top = np.where((l > 11).all(0) | (l[0] > 16.9), np.argmax(l < 16.9, 0), 0); hor = int(np.median(top[top > 0])) if (top > 0).any() else shape[0] // 2; y = np.arange(shape[0])[:, None]; l = np.where((l < 11) & (y < hor + 14 * z), 17., l).astype(np.float32); return cv2.erode(l, block(13 * z))
    if folder not in _land:
        z = shape[1] / 1920; l = cv2.resize(cv2.imread(f'{folder}/d_{k:04d}.png', cv2.IMREAD_UNCHANGED), (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 65535 * 17; c = cv2.imread(f'{folder}/p_{k:04d}.png').astype(np.float32); m = cv2.dilate(((c[..., 2] > 1.15 * c[..., 0] + 8) & (l < 12.7)).astype(np.uint8), block(15 * z)); m[int(570 * z):] = 0; far = cv2.dilate(l, block(121 * z)); _land[folder] = cv2.erode(np.where(m > 0, far, l), block(13 * z))          # the strip on the summit is in that picture too: there the sky behind it counts
    return _land[folder]


SPRAY = next((q[6:] for q in sys.argv[2:] if q.startswith('spray=')), None)


def snow(v, k):
    """The layer of loose snow over a picture (values 0 to 255)."""
    s = cv2.imread(f'{SPRAY}/s_{k:04d}.png', cv2.IMREAD_UNCHANGED) if SPRAY and os.path.exists(f'{SPRAY}/s_{k:04d}.png') else None
    if s is None or not s.any(): return v
    s = cv2.resize(s.astype(np.float32) / 65535, (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR); f = v.astype(np.float32); near = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 14), (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR); light = near.max(2, keepdims=True); tint = near / np.maximum(light, 1); own = s[..., :3].sum(2, keepdims=True) / 3; k_ = np.clip((light - 60) / 90, 0, 1); col = s[..., :3] * (1 - k_) + own * tint * 1.22 * k_          # snow in the air takes the light that is around it: gold over the bright plain, blue in the night
    o = f * (1 - s[..., 3:]) + col * 255; return o if v.dtype != np.uint8 else (o + np.random.default_rng(k + 7000).random((*o.shape[:2], 1)) - .5).clip(0, 255).round().astype(np.uint8)


def one(k):
    T = (k - 1) / FPS; got = [p for p in parts if p[3] - 1e-6 <= T <= p[4] + 1e-6]; dst = f'{out}/f_{k:04d}.png'
    if not got: return k, 'nothing'
    path = lambda p: f"{p[1]}/p_{(k if p[2] == 'film' else round((T - float(p[2])) * FPS) + 1):04d}.png"
    if len(got) == 1: a = cv2.imread(path(got[0])); (a is not None) and cv2.imwrite(dst, snow(a, k), [cv2.IMWRITE_PNG_COMPRESSION, 2]); return k, None if a is not None else 'missing ' + path(got[0])
    p, q = got[:2]; w = np.clip((T - q[3]) / max(p[4] - q[3], 1e-6), 0, 1); w = w * w * (3 - 2 * w); a, b = cv2.imread(path(p)), cv2.imread(path(q))
    if a is None or b is None: return k, 'missing ' + (path(p) if a is None else path(q))
    if p[0] in WIPE and os.path.exists(path(p).replace('/p_', '/d_')):
        t0, t1, *st = WIPE[p[0]]; st = st[0] if st else None; far = 2 ** (cv2.resize(cv2.imread(path(p).replace('/p_', '/d_'), cv2.IMREAD_UNCHANGED), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 65535 * 17); s_ = np.clip((T - t0) / (t1 - t0), 0, 1); smooth = lambda v: v * v * (3 - 2 * v)
        S = Z = 0.
        if st:          # up to `st` metres the silk of this part has run over the land itself, with the night behind it: what lies nearer only changes its painter, quietly. Beyond, the night follows the hem: front= says how far away the hem is at which second (measured in the distances). The silk itself (what lies clearly in front of the land) stays until it is gone or, the strip on the summit, until it lies where the strip of the next part lies
            z = a.shape[1] / 1920; lg = np.log2(np.minimum(far, 13e4)).astype(np.float32); L = LAND(p[1], round((p[4] - float(p[2])) * FPS) + 1, a.shape, round((T - float(p[2])) * FPS) + 1); f = a.astype(np.float32); S = ((f[..., 2] > 1.15 * f[..., 0] + 8.) & (f[..., 2] > 45) & (lg < L - .28)).astype(np.uint8); S = cv2.morphologyEx(S, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); own = cv2.morphologyEx(S, cv2.MORPH_CLOSE, block(3 * z)); Z = (L > 15.5).astype(np.uint8); S = np.where(Z > 0, cv2.morphologyEx(S, cv2.MORPH_CLOSE, block(9 * z)), cv2.morphologyEx(S, cv2.MORPH_CLOSE, block(27 * z))); n_, lab, stat, _ = cv2.connectedComponentsWithStats(S); S = np.isin(lab, [i for i in range(1, n_) if stat[i, 4] > 700 * z * z]).astype(np.uint8); a = combed(a, S, np.clip((T - t0 + .42) / .16, 0, 1)) if T > t0 - .42 else a; S = np.where(Z > 0, S & own, S).astype(np.uint8); calm = cv2.GaussianBlur(f, (0, 0), z); stone = (lg < L - .28) & (cv2.dilate(own, block(5 * z)) == 0) & (calm[..., 0] - calm[..., 2] < 18)          # stone: rock of the summit close to the strip. It changes its painter with the rest of the rock, not with the silk
            Z = cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 6 * z); thin = cv2.GaussianBlur(cv2.dilate(S, block(7 * z)).astype(np.float32), (0, 0), 1.6 * z); wide = cv2.GaussianBlur(cv2.dilate(S, block(11 * z)).astype(np.float32), (0, 0), 5 * z); drag = np.clip((f[..., 2] - 1.15 * f[..., 0] - 8) / 22, 0, 1) * np.clip((np.log2(1.05 * st) - L) / .1, 0, 1) * (lg > 11) * np.clip((t0 - .01 - T) / .05, 0, 1); S = np.maximum(thin * Z + wide * (1 - Z), cv2.GaussianBlur(drag.astype(np.float32), (0, 0), 1.5 * z))          # drag: the smear of the fast corner, over land that is dark already
            deep = np.minimum(np.where((S > .02) & ~stone, np.maximum(L, lg), lg), np.log2(9e4)); m_ = (deep > np.log2(3000.)).astype(np.float32); deep = np.where(m_ > 0, cv2.GaussianBlur(deep * m_, (0, 0), 9 * z) / np.maximum(cv2.GaussianBlur(m_, (0, 0), 9 * z), 1e-4), deep).astype(np.float32)
            u = smooth(np.clip((np.interp(T, *FRONT[p[0]]) - deep) / .5 + .5, 0, 1)) * smooth(np.clip((T - t0 + .2) / .2, 0, 1))
        else: front = np.log2(260.) + (np.log2(9e4) - np.log2(260.)) * s_ ** 1.3; u = smooth(np.clip((front - np.log2(np.minimum(far, 6e4))) / .9 + .5, 0, 1) if s_ > 0 else far * 0)
        f = b.astype(np.float32); gold = np.clip((f[..., 2] - 1.15 * f[..., 0] - 8) / 22, 0, 1); g0, g1 = GOLD.get(p[0], (t0, t0 + .35 * (t1 - t0))); early = np.clip((T - g0) / (g1 - g0), 0, 1); u = u * (1 - S) + S * (Z * smooth(early) + (1 - Z) * smooth(np.clip((T - t1 + .13) / .08, 0, 1))); u = np.maximum(u, cv2.GaussianBlur(gold, (0, 0), 1.2 * a.shape[1] / 1920) * smooth(early)); w = (np.ones_like(u) if s_ >= 1 else u)[..., None].astype(np.float32)
    if p[0] in LATE:
        x0, x1, y0, y1, t0, t1 = LATE[p[0]]; h, wd = a.shape[:2]; y, x = np.mgrid[0:h, 0:wd].astype(np.float32); ss = lambda v: (lambda t: t * t * (3 - 2 * t))(np.clip(v, 0, 1)); soft = 150.; box = ss((x - x0) / soft + .5 if x0 > 0 else x * 0 + 1) * ss((x1 - x) / soft + .5) * ss((y - y0) / soft + .5) * ss((y1 - y) / soft + .5 if y1 < h else x * 0 + 1); w = (w * (1 - box) + float(ss((T - t0) / (t1 - t0))) * box)[..., None]
    v = back(slide(a, b, w) if p[0] in SLIDE else TAB[a] * (1 - w) + TAB[b] * w) * 255; v = snow(v, k); cv2.imwrite(dst, (v + np.random.default_rng(k).random((*v.shape[:2], 1)) - .5).clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); return k, None


SLIDE = next((q[6:].split(',') for q in sys.argv[2:] if q.startswith('slide=')), []); ONLY = next((q[5:].split('-') for q in sys.argv[2:] if q.startswith('only=')), (1, round(28 * FPS))); TODO = range(int(ONLY[0]), int(ONLY[1]) + 1)
with ThreadPoolExecutor(int(os.environ.get('THREADS', 8))) as pool: bad = [(k, r) for k, r in pool.map(one, TODO) if r]
print(f'{len(TODO) - len(bad)} of {len(TODO)} pictures'); [print(' ', k, r) for k, r in bad[:12]]
