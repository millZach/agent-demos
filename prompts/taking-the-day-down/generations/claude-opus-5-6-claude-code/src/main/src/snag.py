"""The ridge once more, from the movement that is there, with three things put right (the lake takes over at 9.9 s from the same cloth as before):
1. The snag. The tail of the hem had flown over the needle, 27 m above its tip, and hung on its shaft a moment later: it did not look caught on anything. Now the tip comes out through the cloth just inside the hem while the tail is
   drawn up past it, holds that spot, and the cloth slides down the shaft until it is stuck. All the rest keeps its own movement, less and less changed the farther it is from the hole (counted in the cloth).
2. Pleats as even as corduroy on the tent at the start: they lose most of their height, here more, there less.
3. A row of equal teeth along the right hem while it hangs over the plain: the same.
.venv/bin/python src/snag.py g4 g5 [only=4.9,6.0]     reads data/pull/g4, writes data/pull/g5 (pictures that do not change are the same files)"""
import glob, json, os, sys, time
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]
import numpy as np, cv2
from multiprocessing import get_context
from layout import *
from silk import ramp
import thorns

MODE = int(os.environ.get('SNAG', 6)); UV = (10, 509); TIP = thorns.tip(0); Z0 = thorns.horn(0)[0][2]; HT = thorns.horn(0)[1]          # the spot that hangs from the needle; its tip; the top of its tower; how far it rises above that
CATCH, FULL, SLIDE, STUCK, STUCK_H = 5.08, 5.17, 5.21, 5.90, 47.          # film seconds: the tip begins to hold it, holds it fully, it begins to slide, it is stuck this high above the tower
KEEP = (5.1333, 5.6667)          # the cloth right round the hole goes from the shape it has at the one moment (hanging down) to the one it has at the other (drawn round the shaft), instead of whipping over the tip


def held(t, p):
    """Where the spot is held at film second t; p: where it would be."""
    a = float(ramp(np.float64(t), CATCH, FULL)); u = float(np.clip((t - SLIDE) / (STUCK - SLIDE), 0, 1)); n = 2.5; h = HT + .4 - (HT + .4 - STUCK_H) * (1 - (1 - u)**n * (1 + n * u)); q = thorns.axis(0, min(h, HT)); q = np.array([q[0], q[1], Z0 + h]); return (1 - a) * p + a * q, h


def snag(X, t, r, near):
    """r: metres from the hole, in the cloth."""
    p = X[UV].astype(np.float64); q, h = held(t, p); w = 1 - ramp(r, 22., 135.); Y = X + (w[..., None] * (q - p)).astype(np.float32)
    e = float(ramp(np.float64(t), CATCH, FULL) * (1 - ramp(np.float64(t), 5.62, STUCK)))
    if e > 0:
        a, b = near; k = float(ramp(np.float64(t), 5.22, 5.62)); s = float(thorns.thick(0, min(h, HT)) / thorns.thick(0, STUCK_H)); B = b.copy(); B[..., :2] *= s + (1 - s) * ramp(np.hypot(b[..., 0], b[..., 1]), 6., 24.)[..., None]; c = ((1 - ramp(r[BOX], 16., 52.)) * e)[..., None]; Y[BOX] = (Y[BOX] * (1 - c) + (q + (1 - k) * a + k * B) * c).astype(np.float32)
    if t > CATCH - .02 and t < STUCK + .05:          # nothing but the hole itself goes through the rock
        v = Y[BOX].astype(np.float64); hh = v[..., 2] - Z0; c = thorns.axis(0, np.clip(hh, -20, HT)); d = v[..., :2] - c[..., :2]; l = np.hypot(d[..., 0], d[..., 1]); th = np.where((hh > -20) & (hh < HT), thorns.thick(0, np.clip(hh, -20, HT)) + .3, 0); out = np.maximum(th - l, 0) * ramp(r[BOX], .8, 3.) * min(1., (t - CATCH + .02) / .06); v[..., :2] += d / np.maximum(l, .05)[..., None] * out[..., None]; Y[BOX] = v.astype(np.float32)
    return Y


CLOTH, OVER, TOUCH, TAUT, THRU, STUCK6, R0 = 4.74, 5.06, 5.12, 5.30, 5.31, 5.95, float(os.environ.get("RING", 115.))          # movement g6, film seconds: the tail is drawn over the needle, is above its tip, lies on it, hangs from it like a tent whose slack runs out (TAUT), the tip comes through (THRU), stuck; so far round the spot (m, in the cloth) it is a tent


def held6(t, p):
    """The spot for g6: over the tip, down onto it, there until the pull is at its strongest, then down the shaft: quickly at first, then slower and slower."""
    a = float(ramp(np.float64(t), CLOTH, OVER)); u = float(np.clip((t - THRU) / (STUCK6 - THRU), 0, 1)); h = HT + .5 - (HT + .5 - STUCK_H) * (1 - (1 - u)**2.6 * (1 + .9 * u)); q = thorns.axis(0, min(h, HT)); q = np.array([q[0], q[1], Z0 + h + 5. * (1 - float(ramp(np.float64(t), OVER - .04, TOUCH)))]); return (1 - a) * p + a * q, h


def tent(X, t, r):
    """g6: the tail does not hang on the tip like a sock, it lies over it like a cloth over the pole of a tent. Straight lines run from the spot to a ring in the cloth, its slack sags and is then pulled out, the seam hangs down in front."""
    p = X[UV].astype(np.float64); q, h = held6(t, p); w = 1 - ramp(r, 22., 135.); Y = X + (w[..., None] * (q - p)).astype(np.float32); e = float(ramp(np.float64(t), CLOTH + .14, TOUCH - .02) * (1 - ramp(np.float64(t), 5.62, STUCK6)))
    low = float(ramp(np.float64(t), 4.90, 5.14) * (1 - ramp(np.float64(t), 5.66, 6.12)))          # no crest stands above the tip with nothing under it: the air presses it down
    if low > 0: z = Y[:260, :, 2]; o = np.maximum(z - (TIP[2] + 3.), 0); m = low * (1 - ramp(r[:260], 150., 330.)); z -= (m * (o - 9. * np.tanh(o / 26.))).astype(np.float32)
    if e > 0:
        b = WIDE; rr = np.maximum(r[b], .3); J, I = np.mgrid[b].astype(np.float32); f = R0 / rr; gj, gi = UV[0] + (J - UV[0]) * f, UV[1] + (I - UV[1]) * f; ev = (J - UV[0]) * 1.70; eu = (I - UV[1]) * np.where(I < UV[1], 1.50, 1.93); n_ = np.maximum(np.hypot(eu, ev), 1e-3); eu, ev = eu / n_, ev / n_; P = np.dstack([cv2.remap(Y[:240, :, c], gi.astype(np.float32), np.maximum(gj, 0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for c in range(3)]).astype(np.float64) - q
        l = np.maximum(np.linalg.norm(P, axis=2, keepdims=True), 1e-3); down = np.stack([.42 * eu, -.34 * np.ones_like(eu), -.86 * np.ones_like(eu)], -1); down /= np.linalg.norm(down, axis=2, keepdims=True); k = ramp(-ev, .16, .80)[..., None]; D = P / l * (1 - k) + down * k; D = D / np.maximum(np.linalg.norm(D, axis=2, keepdims=True), 1e-6) * (np.minimum(l, R0 * 1.02) * (1 - k) + R0 * .97 * k)          # where the cloth ends before the ring (its seam), it hangs
        s = (r[b] / R0)[..., None]; slack = np.clip(1 - np.linalg.norm(D, axis=2, keepdims=True) / R0, 0, .35); sag = np.sqrt(slack * .55) * R0 * .52; S = np.sin(np.pi * np.clip(s, 0, 1)**.72) * sag; ph = np.arctan2(eu, ev); a_ = ph + .07 * np.sin(rr / 19. + 1.) + .05 * np.sin(rr / 11. + 3 * ph); wav = np.interp(a_, FOLDS[0], FOLDS[1]) + np.interp(a_, FOLDS[0], FOLDS[2]) * ramp(rr, 18., 46.); side = np.stack([-D[..., 1], D[..., 0], 0 * D[..., 0]], -1); side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-6); nrm = np.cross(side, D / np.maximum(np.linalg.norm(D, axis=2, keepdims=True), 1e-6)); fold = (r[b] * .055 * (1 - ramp(r[b], .5 * R0, R0)) * ramp(r[b], .5, 6.))[..., None] * wav[..., None]
        L = q + s * D + nrm * fold; L[..., 2] -= S[..., 0]; c = ((1 - ramp(r[b], .50 * R0, R0)) * e)[..., None]; Y[b] = (Y[b] * (1 - c) + L * c).astype(np.float32)
    if t > CLOTH + .1 and t < STUCK6 + .05:          # nothing but the spot itself goes through the rock
        v = Y[BOX].astype(np.float64); hh = v[..., 2] - Z0; c = thorns.axis(0, np.clip(hh, -20, HT)); d = v[..., :2] - c[..., :2]; l = np.hypot(d[..., 0], d[..., 1]); th = np.where((hh > -20) & (hh < HT), thorns.thick(0, np.clip(hh, -20, HT)) + .3, 0); out = np.maximum(th - l, 0) * ramp(r[BOX], .8, 3.) * min(1., (t - CLOTH - .1) / .1); v[..., :2] += d / np.maximum(l, .05)[..., None] * out[..., None]; Y[BOX] = v.astype(np.float32)
    return Y


def pleated(seed):
    """Folds that run out from one point: where they lie (angle), and how high they are; broad ones, and narrow ones for farther out. None like the next."""
    g = np.random.default_rng(seed); a = np.linspace(-np.pi, np.pi, 1441); out = [a]
    for n, lo, hi in ((15, .10, .24), (30, .045, .11)):
        v = 0 * a; c = -np.pi
        while c < np.pi: w = g.uniform(lo, hi); v += g.uniform(.45, 1.15) * g.choice([1., 1., -.7]) * np.exp(-((np.angle(np.exp(1j * (a - c)))) / w)**2); c += w * g.uniform(1.5, 2.6)
        v -= v.mean(); out.append(v / v.std())
    return out


def padded(A, k):
    """Continued beyond its edges as if turned round the edge point, so a smoothed edge does not creep inwards."""
    A = np.concatenate([2 * A[:1] - A[k:0:-1], A, 2 * A[-1:] - A[-2:-k - 2:-1]], 0); return np.concatenate([2 * A[:, :1] - A[:, k:0:-1], A, 2 * A[:, -1:] - A[:, -2:-k - 2:-1]], 1)


def folds(A, sj, si):
    """What is finer than about four times these widths (rows, columns)."""
    k = int(3 * max(sj, si)) + 1; P = padded(A.astype(np.float32), k); b = lambda v: cv2.GaussianBlur(v, (0, 0), sigmaX=si, sigmaY=sj, borderType=cv2.BORDER_REPLICATE); G = b(P); return (P - 2 * G + b(G))[k:-k, k:-k]


def cloud(n, wide, seed):
    q = np.random.default_rng(seed).standard_normal((n // wide + 4, n // wide + 4)).astype(np.float32); q = cv2.resize(q, (n, n), interpolation=cv2.INTER_CUBIC); return (q - q.mean()) / q.std()


def pleats(X, t):
    on = float(1 - .65 * ramp(np.float64(t), 2.4, 3.5) - .35 * ramp(np.float64(t), 3.5, 4.5))
    if on <= 0: return X, 0.
    g = np.hypot(X[..., 0] - TIP[0], X[..., 1] - TIP[1]); w = ramp(g, 14., 48.) * (1 - ramp(g, 560., 820.)); j, i = np.nonzero(w > 0); b = (slice(max(j.min() - 12, 0), j.max() + 13), slice(max(i.min() - 12, 0), i.max() + 13)); w = w[b] * np.clip(.88 + .16 * CLOUD[b], .55, 1.) * on; D = folds(X[b], 3.2, 3.2) * w[..., None].astype(np.float32); X = X.copy(); X[b] -= D; return X, float(np.linalg.norm(D, axis=2).max())


def teeth(X, t):
    on = float(ramp(np.float64(t), 5.4, 6.3) * (1 - ramp(np.float64(t), 9.35, 9.9)))
    if on <= 0: return X, 0.
    b = (slice(0, 420), slice(1025 - 170, 1025)); J, I = np.mgrid[b]; w = ramp(I.astype(float), 1025 - 125., 1025 - 60.) * (1 - ramp(J.astype(float), 280., 370.)) * np.clip(.74 + .22 * CLOUD2[b], .25, .95) * on; D = folds(X[b], 13., 3.) * w[..., None].astype(np.float32); X = X.copy(); X[b] -= D; return X, float(np.linalg.norm(D, axis=2).max())


def load(P, t): return np.load(f'{P}/x_{int(round(t * 60)):04d}.npy')


def start(P):
    global R_, NEAR, CLOUD, CLOUD2, BOX, WIDE, FOLDS
    R_ = np.load(f'{P}/fan.npz')['r'].astype(np.float64); j, i = np.nonzero(R_ < 60.); BOX = (slice(j.min(), j.max() + 1), slice(i.min(), i.max() + 1)); j, i = np.nonzero(R_ < R0 + 2); WIDE = (slice(j.min(), j.max() + 1), slice(i.min(), i.max() + 1)); NEAR = []
    for t in KEEP: X = load(P, t).astype(np.float64); NEAR.append(X[BOX] - X[UV])
    CLOUD, CLOUD2 = cloud(1025, 46, 5), cloud(1025, 34, 8); FOLDS = pleated(6)


def one(job):
    f, dst = job; t = int(os.path.basename(f)[2:-4]) / 60; X = np.load(f); Y, a = pleats(X, t); Y, c = teeth(Y, t); s = 0.
    if MODE == 6 and CLOTH - .02 < t < STUCK6 + .06: Z = tent(Y, t, R_); s = float(np.linalg.norm(Z - Y, axis=2).max()); Y = Z
    if MODE == 5 and CATCH - .04 < t < STUCK + .06: Z = snag(Y, t, R_, NEAR); s = float(np.linalg.norm(Z - Y, axis=2).max()); Y = Z
    if os.path.lexists(dst): os.remove(dst)
    if Y is X: os.link(f, dst)
    else: assert np.isfinite(Y).all(), f'{t:.3f} s: a point without a place'; np.save(dst, Y.astype(np.float32))          # one bad point becomes a hole of 80,000 when the net is refined
    return t, a, c, s


if __name__ == '__main__':
    a, b = sys.argv[1:3]; kv = dict(v.split('=', 1) for v in sys.argv[3:]); P, Q = f'{DATA}/pull/{a}', f'{DATA}/pull/{b}'; os.makedirs(Q, exist_ok=True); t0 = time.time(); lo, hi = (float(v) for v in kv.get('only', '-1,99').split(','))
    jobs = [(f, f'{Q}/{os.path.basename(f)}') for f in sorted(glob.glob(f'{P}/x_*.npy')) if lo - 1e-6 <= int(os.path.basename(f)[2:-4]) / 60 <= hi + 1e-6]
    with get_context('spawn').Pool(int(kv.get('n', 16)), start, (P,)) as pool: rows = pool.map(one, jobs, chunksize=2)
    m = dict(np.load(f'{P}/meta.npz')); hold = json.loads(str(m['hold']))
    for h in hold:
        if h.get('horn'): h['film'] = (CATCH if MODE == 5 else TOUCH) + .01
    m['hold'] = np.array(json.dumps(hold)); os.path.lexists(f'{Q}/meta.npz') and os.remove(f'{Q}/meta.npz'); np.savez(f'{Q}/meta.npz', **m); [os.path.lexists(f'{Q}/{n}') or os.link(f'{P}/{n}', f'{Q}/{n}') for n in ('fan.npz', 'taut.txt')]
    print('\n'.join(f'{t:5.2f} s: pleats {p:.1f} m, teeth {c:.1f} m, snag {s:.1f} m' for t, p, c, s in rows[::max(1, len(rows) // 24)])); print(f'{len(rows)} pictures, {time.time() - t0:.0f} s')
