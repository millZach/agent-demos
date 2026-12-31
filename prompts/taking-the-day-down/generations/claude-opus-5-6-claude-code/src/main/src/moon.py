"""The moon: the last scrap of the silk. Its edge is gathered and curled under, its creases have settled into the grey seas, one thread still hangs from it.
python moon.py [look.png]      writes data/moon.npz: a ball of radius 1 as we see it (x right, y up, z towards us), how bright every point is, and the thread"""
import sys, time
import numpy as np
from scipy.ndimage import gaussian_filter
from layout import *
from noise import gnoise

# The seas: latitude, longitude (east positive), half width and half height in km, tilt, how dark. The moon is 1737 km in radius.
SEAS = [(34, -17, 570, 500, 0, 1.), (28, 17, 335, 315, 0, .96), (8.5, 30, 440, 340, -18, 1.), (17, 58, 225, 175, 0, .98), (-5, 51, 250, 420, 8, .84), (-15, 35, 170, 165, 0, .78), (-20, -16, 350, 290, 8, .80), (-24, -39, 210, 200, 0, .92),
        (-9, -24, 200, 170, 0, .72), (24, -56, 420, 640, -10, .92), (3, -46, 430, 380, 0, .86), (57, -2, 800, 100, 0, .66), (13, 4, 140, 120, 0, .58), (1, 0, 180, 90, 0, .48)]


def ss(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def N(x, y, s, k): return gnoise(np.ascontiguousarray(x / s + 7.3, np.float32), np.ascontiguousarray(y / s + 3.1, np.float32), k)


def seas(D):
    """How much of a sea lies at each direction on the ball, 0 to 1, with ragged shores."""
    x, y = D[..., 0], D[..., 1]; warp = .105 * N(x, y, .34, 11) + .080 * N(x, y, .16, 12) + .050 * N(x, y, .075, 13) + .028 * N(x, y, .034, 14); out = np.ones(x.shape)
    for la, lo, a, b, tilt, dark in SEAS:
        la, lo, t = np.radians([la, lo, tilt]); c = np.array([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)]); e = np.array([np.cos(lo), 0, -np.sin(lo)]); n = np.cross(c, e); u, v, w = D @ e, D @ n, D @ c; g = np.arctan2(np.hypot(u, v), w) / np.maximum(np.hypot(u, v), 1e-6); u, v = u * g, v * g; u, v = u * np.cos(t) + v * np.sin(t), -u * np.sin(t) + v * np.cos(t)
        q = np.hypot(u / (a / 1737), v / (b / 1737)); out *= 1 - dark * (1 - ss(q + warp * (1737 / min(a, b))**.8 * .75, .52, 1.30))
    return (1 - out) * np.clip(.90 + .30 * N(x, y, .21, 15) + .20 * N(x, y, .085, 16), .4, 1.15)


def creases(x, y, seed=5):
    """Creases of a cloth that was gripped and has been smoothed again: soft straight folds that cross and fade out."""
    g = np.random.default_rng(seed); h = np.zeros_like(x)
    for k in range(64):
        big = k < 20; r = np.sqrt(g.random()) * .95; a = g.uniform(0, 2 * np.pi); cx, cy = r * np.cos(a), r * np.sin(a); t = g.uniform(0, np.pi) if k % 3 else .9 + g.normal(0, .3); w = g.uniform(.030, .062) if big else g.uniform(.011, .026); L = g.uniform(.45, 1.0) if big else g.uniform(.16, .50); amp = (g.uniform(.5, 1.) if g.random() < .6 else -g.uniform(.4, .8)) * w * .42
        u, v = (x - cx) * np.cos(t) + (y - cy) * np.sin(t), -(x - cx) * np.sin(t) + (y - cy) * np.cos(t); v = v + .10 * np.sin(u * 2.6 + a) * .6; h += amp / np.cosh(v / w) * np.exp(-(u / L)**4)
    return h


HELD = [(-43., -11., 1., 34, 1.5), (9.6, -20., .42, 15, .42), (8., -38., .30, 11, .30), (24., -47., .26, 9, .22)]          # where fingers of rock held it: the folds still run out from these points, as the rays of the moon do (latitude, longitude, strength, folds, reach)


def rays(D, seed=17):
    """Tension folds from the places where the scrap was caught. Returns their relief and how much brighter they are."""
    g = np.random.default_rng(seed); h = np.zeros(D.shape[:2]); light = np.zeros(D.shape[:2])
    for la, lo, power, n, reach in HELD:
        la, lo = np.radians([la, lo]); c = np.array([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)]); e = np.array([np.cos(lo), 0, -np.sin(lo)]); m = np.cross(c, e); u, v, w = D @ e, D @ m, D @ c; r = np.arctan2(np.hypot(u, v), w); b = np.arctan2(v, u); light += power * .16 * np.exp(-(r / (.085 * reach**.5))**2)
        for k in range(n):
            a = (k + g.uniform(.15, .85)) / n * 2 * np.pi - np.pi; wd = g.uniform(.026, .085); far = reach * g.uniform(.28, 1.); amp = g.uniform(.35, 1.) * (1 if g.random() < .72 else -.6); d = (b - a - .10 * np.sin(r * 5 + g.uniform(0, 6)) * r + np.pi) % (2 * np.pi) - np.pi; f = amp / np.cosh(np.clip(d / wd, -30, 30)) * ss(r, .015, .10) * (1 - ss(r, .35 * far, far)); h += power * f * .30 * wd * np.minimum(r, .5); light += power * .13 * np.maximum(f, 0) * (1 - ss(r, .2 * far, .9 * far))
    return h, light


def crumple(x, y):
    """Where the cloth was bunched up and let go it keeps a net of small sharp creases with flat patches between them. Returns relief and where the creases are."""
    x_, y_ = x + .060 * N(x, y, .30, 51) + .020 * N(x, y, .11, 57), y + .060 * N(x, y, .30, 52); h = np.zeros_like(x); line = np.zeros_like(x)
    for w, a, k, t in ((.250, .0140, 53, .75), (.140, .0085, 54, 1.05), (.140, .0060, 58, -.35), (.070, .0020, 55, .6)): u, v = x_ * np.cos(t) + y_ * np.sin(t), -x_ * np.sin(t) + y_ * np.cos(t); n = np.abs(N(v, u * .42, w, k)); r = np.exp(-(n / .17)**1.6); h += a * (r - .9 * n); line = np.maximum(line, r * (1. if k != 55 else .5))          # long folds, not the short breaks of paper
    return h, line


def gathers(phi, th, seed=9):
    """Where the edge is drawn in behind, the cloth has to fold: narrow pleats that run in from the rim and fade out."""
    g = np.random.default_rng(seed); h = np.zeros_like(phi)
    for k in range(74):
        c = g.uniform(-np.pi, np.pi); w = g.uniform(.012, .036); start = np.radians(g.uniform(38, 76)); amp = g.uniform(.4, 1.) * w * (.62 if g.random() < .7 else -.45); d = (th - c - .10 * (phi - 1.5) * g.normal() + np.pi) % (2 * np.pi) - np.pi; h += amp / np.cosh(d / w) * ss(phi, start, np.radians(98))
    return h


def main():
    t0 = time.time(); n1, n2 = (450, 900) if len(sys.argv) > 1 else (900, 1800); phi = np.radians(np.linspace(0, 124, n1))[:, None] * np.ones(n2); th = np.ones(n1)[:, None] * np.linspace(-np.pi, np.pi, n2, endpoint=False); D = np.dstack([np.sin(phi) * np.cos(th), np.sin(phi) * np.sin(th), np.cos(phi)]); x, y = D[..., 0], D[..., 1]; back = D[..., 2] < 0
    s = seas(D); hr, light = rays(D); hem = gathers(phi, th); bunch, line = crumple(x, y); soft = gaussian_filter(s, (10, 16), mode=('nearest', 'wrap')); h = gaussian_filter(.62 * creases(x, y) - .010 * soft + 1.20 * hr + 1.75 * hem + bunch * (.10 + .86 * np.clip(soft * 1.25, 0, 1)), (2.3 * n1 / 900, 3.3 * n1 / 900), mode=('nearest', 'wrap'))
    P = D * (1 + h)[..., None]; smooth = D.copy(); P[..., 2] *= .62; smooth[..., 2] *= .62; round_ = D * (1 + (h - .74 * hem) * (1 - .93 * ss(phi, .95, 1.42)) + (.0060 * N(np.cos(th), np.sin(th), .55, 22) + .0034 * N(np.cos(th), np.sin(th), .12, 23) + .0022 * N(np.cos(th), np.sin(th), .035, 24)) * ss(phi, .9, 1.5))[..., None]; round_[..., 2] *= .62          # the pleats shade the edge, the outline stays round, but it is cloth: a little uneven, with hairs

    def normals(P): a = np.gradient(P, axis=0); b = np.roll(P, -1, 1) - np.roll(P, 1, 1); n = np.cross(a, b); return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)

    n, n0 = normals(P), normals(smooth); n[0], n0[0] = n[1].mean(0), n0[1].mean(0); L = np.array([-.62, .55, .56]); relief = (n - n0) @ (L / np.linalg.norm(L)); hollow = -(h - gaussian_filter(h, (14 * n1 / 900, 20 * n1 / 900), mode=('nearest', 'wrap')))
    slub = lambda a, b, k: N(a, b * .06, .013, k) * .6 + N(a, b * .05, .034, k + 1) * .5; weave = slub(x * .80 + y * .60, x * -.60 + y * .80, 31) + slub(x * -.60 + y * .80, x * .80 + y * .60, 35)          # the threads of the silk, two ways
    limb = 1 - .20 * (1 - np.clip(D[..., 2], 0, 1))**1.7 - .34 * (1 - ss(D[..., 2], .0, .44)) - .27 * ss(np.hypot(x, y), .66, 1.)**1.4          # the edge curls under and turns away from us
    e = (.95 - .60 * np.clip(1.10 * s, 0, 1)**.9 * (.82 + .30 * line) + light * (.5 + .5 * s) + .05 * N(x, y, .26, 41) * (1 - s)) * limb * np.clip(1 + 2.3 * relief - 8. * np.clip(hollow, -.02, .02), .36, 1.55) * (1 + .055 * weave); e *= np.where(back, .55, 1.); e = np.clip(e, .05, 1.35)
    m, k = P.shape[:2]; i = (np.arange(m - 1)[:, None] * k + np.arange(k)[None]).ravel(); j = (np.arange(m - 1)[:, None] * k + (np.arange(k)[None] + 1) % k).ravel(); F = np.stack([i, i + k, j + k, j], 1).astype(np.int32)

    # the thread: the hem has come undone on the right, it still runs along the edge there in small loops, then lets go and hangs straight down, the last of the wind in its end
    def loose(n=640):
        g = np.random.default_rng(3); q = np.linspace(0, 1, n); u = np.clip(q / .26, 0, 1); a = np.radians(9 - 28 * u); r = .990 + .016 * np.abs(np.sin(np.pi * 1.5 * u**1.15))**.8 * ss(u, 0, .12) * (.45 + .75 * u); p = np.stack([r * np.cos(a), r * np.sin(a)], 1); k = int(.26 * n); d = np.linspace(0, 1, n - k); t = p[k] - p[k - 6]; h0 = np.arctan2(t[0], -t[1]); turn = h0 * np.exp(-d * 8) + np.radians(6) * np.sin(2 * np.pi * .9 * d + .5) * d**.5 + np.radians(38) * ss(d, .58, 1.10); step = 1.08 / (n - k)
        p[k:] = p[k] + np.cumsum(np.stack([np.sin(turn), -np.cos(turn)], 1) * step, 0); s_ = np.cumsum(g.uniform(.6, 1.4, n)) * q[1] * 2 * np.pi * 42; soft = lambda v: gaussian_filter(v, 5) * 3.2; crimp = ss(q, .02, .10) * (.0013 * np.sin(s_) + .0030 * soft(g.normal(0, 1, n))); p = np.stack([gaussian_filter(p[:, 0], 5, mode='nearest'), gaussian_filter(p[:, 1], 5, mode='nearest'), np.full(n, .12)], 1); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); p[:, 0] -= t[:, 1] * crimp; p[:, 1] += t[:, 0] * crimp; return p          # it still remembers the weave: small waves

    def frayed(l, g):          # the end has come apart into a few hairs
        t = l[-1] - l[-9]; t /= np.linalg.norm(t); o = np.array([-t[1], t[0], 0]); q = np.linspace(0, 1, 9)[:, None]; return [l[-1] + (t * k + o * u) * q + np.array([0, -.014, 0]) * q**2 + o * u * .8 * q**2 for k, u in ((.062, -.0045), (.044, .0060))]

    def fibre(a0, l, g):          # a hair of silk that sticks out where the hem came undone: it leaves along the edge and curls
        a = np.radians(a0); q = np.linspace(0, 1, 15); o = np.array([np.cos(a), np.sin(a)]); w = a + np.radians(90 * (1 if g.random() < .3 else -1)) * g.uniform(.55, .92) + np.radians(g.uniform(-75, 75)) * q; p = np.cumsum(np.c_[np.cos(w), np.sin(w) - .45 * q], 0) * l / 15; return np.hstack([o * .992 + p, np.full((15, 1), .10)])

    g = np.random.default_rng(6); one = loose(); lines = [one] + frayed(one, g) + [fibre(g.uniform(-26, 46), g.uniform(.022, .075), g) for _ in range(14)] + [fibre(g.uniform(-180, 180), g.uniform(.014, .046), g) for _ in range(34)]; thick = np.array([.0034] + [.0019] * 2 + [.0014] * (len(lines) - 3)); o = np.empty(len(lines), object); o[:] = lines; np.savez(f'{DATA}/moon.npz', v=round_.reshape(-1, 3).astype(np.float32), f=F, e=e.ravel().astype(np.float32), sea=s.ravel().astype(np.float32), lines=o, thick=thick); print(f'moon {len(F)/1e6:.2f} M faces, {time.time()-t0:.1f} s', flush=True)
    if len(sys.argv) > 1:          # a quick look from the front
        k_ = lambda im, S: [cv2.polylines(im, [np.round(np.c_[(l[:, 0] / 1.12 + 1) / 2 * S, (1 - l[:, 1] / 1.12) / 2 * S] * 16).astype(np.int32)], False, (.8, .85, .85), 1, cv2.LINE_AA, 4) for l in lines]
        import cv2; S = 540; im = np.zeros((S, S, 3), np.float32); f = ~back; P = round_; px, py = ((P[..., 0] / 1.12 + 1) / 2 * S).astype(int)[f], ((1 - P[..., 1] / 1.12) / 2 * S).astype(int)[f]; w = np.zeros((S, S), np.float32); col = np.array([1., .985, .945]) * (1 - s[..., None]) + np.array([.90, .96, 1.06]) * s[..., None]; c = (col * e[..., None])[f]
        for a in range(3): np.add.at(im[..., a], (py, px), c[:, a])
        np.add.at(w, (py, px), 1); im = cv2.GaussianBlur(im, (0, 0), .8) / np.maximum(cv2.GaussianBlur(w, (0, 0), .8), .02)[..., None]; im *= (cv2.GaussianBlur(w, (0, 0), 1.) > .05)[..., None]; im = np.clip(im[..., ::-1] * .80, 0, 1); small = cv2.resize(im, (286, 286), interpolation=cv2.INTER_AREA); page = np.zeros((S + 260, S + 300, 3), np.float32); page[:S, :S] = im; k_(page, S); page[127:413, S + 7:S + 293] = small; cv2.imwrite(sys.argv[1], (page**(1 / 2.2) * 255).astype(np.uint8))


if __name__ == '__main__': main()
