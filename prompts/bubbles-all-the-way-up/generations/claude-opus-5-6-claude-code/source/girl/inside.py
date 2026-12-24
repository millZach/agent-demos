"""Eyeball, iris and the wet line on the lids. Units of shape.py. From our own head kit (wide-open/face/inside.py). No Blender in here."""
import numpy as np
from shape import EX, EYE_R, XI, XO, grow
import paint

LIMB, CORNEA = 6.05, 7.8


def grid(n, m, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij"); k = (j + 1) % m; return np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def ball(rings=90, seg=128):
    a = np.concatenate([np.linspace(0, .62, 44), np.linspace(.62, np.pi, rings - 43)[1:]]); y0 = np.sqrt(EYE_R ** 2 - LIMB ** 2) - np.sqrt(CORNEA ** 2 - LIMB ** 2) + .12
    s = np.sin(a); c = np.cos(a); rc = y0 * c + np.sqrt(np.maximum(CORNEA ** 2 - (y0 * s) ** 2, 0)); rc = np.where(y0 * s < CORNEA, rc, 0); rc = np.where(a < 1.2, rc, 0); k = .35; h = np.maximum(k - np.abs(rc - EYE_R), 0) / k; r = np.maximum(rc, EYE_R) + h * h * k * .25
    t = np.arange(seg) * 2 * np.pi / seg; P = np.stack([np.outer(r * s, np.cos(t)), np.outer(r * c, np.ones(seg)), np.outer(r * s, np.sin(t))], -1).reshape(-1, 3); f = grid(len(a), seg, True); return P, f                    # faces look outwards, or the clear front bends the light the wrong way (sides.py checks it)


def iris(pupil=2.35, n=56, seg=384, seed=3):
    r = np.random.default_rng(seed); u = np.linspace(0, 1, n); t = np.arange(seg) * 2 * np.pi / seg; U, T = np.meshgrid(u, t, indexing="ij")
    ph = r.uniform(0, 6.28, 40); fr = r.integers(20, 110, 40); wob = sum(np.sin(fr[i] * T + ph[i] + U * r.uniform(-3, 3)) * r.uniform(.4, 1) for i in range(40)) / 5.0
    low = sum(np.sin(k * T + ph[k]) / k for k in range(2, 8)); ring = .30 + .035 * low + .02 * np.sin(23 * T + ph[9]); fib = np.clip(wob, -1.6, 1.6); d = U - ring; bump = .16 * np.exp(-(d / .05) ** 2) + .055 * fib * (.4 + .6 * U) * np.clip(U / .06, 0, 1) * np.clip((1 - U) / .06, 0, 1); pits = np.zeros_like(U)
    for k in range(34):
        a, b, w, l = r.uniform(0, 6.283), r.uniform(.33, .62), r.uniform(.03, .075), r.uniform(.05, .11); q = (T - a + np.pi) % (2 * np.pi) - np.pi; pits += np.exp(-(q / w) ** 2 - ((U - b) / l) ** 2)
    pits = np.clip(pits, 0, 1); furrow = sum(np.exp(-((U - c - .012 * np.sin(3 * T + i)) / .012) ** 2) for i, c in enumerate((.72, .81, .89)))
    R = pupil * (1 + .012 * np.sin(3 * T + 1) + .006 * np.sin(29 * T)) * (1 - U) + 6.15 * LIMB / 5.9 * U; Y = 10.27 - .15 * U + .06 * np.sin(np.pi * U) + bump - .14 * pits - .05 * furrow - .5 * np.exp(-(U / .02) ** 2)
    P = np.stack([R * np.cos(T), Y, R * np.sin(T)], -1).reshape(-1, 3); v = np.clip(.42 + .15 * fib + .30 * np.exp(-((d - .03) / .10) ** 2) - .32 * pits - .18 * furrow, 0, 1) * (1 - .75 * np.clip((U - .80) / .2, 0, 1) ** 1.5); v *= np.clip(U / .035, .05, 1)
    return P, grid(n, seg, True), v.ravel(), U.ravel()


def backing():
    a = np.linspace(.01, 1.0, 10); t = np.arange(48) * 2 * np.pi / 48; R = 6.1 * LIMB / 5.9 * a; P = np.stack([np.outer(R, np.cos(t)), np.outer(9.0 - 0 * a - 1.8 * (1 - a), np.ones(48)), np.outer(R, np.sin(t))], -1).reshape(-1, 3); return P, grid(10, 48, True)[:, ::-1]


def tears(side):
    out, fs, o = [], [], 0
    for low in (True, False):
        xs = np.linspace(EX + XI + 1.3, EX + XO - .9, 90) if low else np.linspace(EX + XI + 3.8, EX + XO - 1.3, 90); u = paint._lids(xs); z = u[:, 1] + .12 if low else u[:, 0] - .06; X = xs - EX; rr = 12.28; y = np.sqrt(np.maximum(rr ** 2 - X ** 2 - z ** 2, .5)); C = np.stack([xs, y, z], 1)
        t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = C - [EX, 0, 0]; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(t, n); k = np.sin(np.linspace(.05, np.pi - .05, 90)) ** .5
        rad = (.36 if low else .16) * k * (1 + .18 * np.sin(xs * 1.9) * (1 if low else 0)); th = np.arange(8) * 2 * np.pi / 8; P = C[:, None] + rad[:, None, None] * (np.cos(th)[None, :, None] * n[:, None] * .8 + np.sin(th)[None, :, None] * b[:, None] * 1.25); out.append(P.reshape(-1, 3)); fs.append(grid(90, 8, True) + o); o += 90 * 8
    P = grow(np.concatenate(out)); P[:, 0] *= side; f = np.concatenate(fs); return P, f if side > 0 else f[:, ::-1]


def lump(c, a, p=2.6, n=26, m=40):
    """a rounded block: middle c, half sizes a, p = 2 is an ellipsoid, more is squarer"""
    th = np.linspace(.02, np.pi - .02, n); ph = np.arange(m) * 2 * np.pi / m; T, F = np.meshgrid(th, ph, indexing="ij"); D = np.stack([np.sin(T) * np.cos(F), np.sin(T) * np.sin(F), np.cos(T)], -1); k = (np.abs(D) ** p).sum(-1) ** (-1 / p); return (D * k[..., None] * np.array(a) + np.array(c)).reshape(-1, 3), grid(n, m, True)[:, ::-1]


def teeth():
    """what is seen in the dark of the opening: the edges of her front teeth, new ones with a gap between them, and the tongue. Two meshes"""
    from shape import LZ, LY
    P, F, o = [], [], 0
    for x, w, y, z, h in ((5.0, 4.15, 0., 1.1, 4.6), (-5.1, 4.15, .3, 1.3, 4.6), (2.8, 2.6, -1.6, -2.3, -3.6), (-2.9, 2.6, -1.4, -2.5, -3.6)):
        v, f = lump((x, LY - 14.6 + y, LZ + z + h), (w, 2.7, abs(h)), 3.6); P.append(v); F.append(f + o); o += len(v)
    t, g = lump((0, LY - 18.0, LZ - 5.2), (12.5, 8.6, 4.4), 2.3, 40, 60); return (np.concatenate(P), np.concatenate(F)), (t, g)
