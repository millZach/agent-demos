"""The bubble that the sun has blown into the thin gas between the stars, as numbers (pure numpy): a torn, folded skin, pressed flat on the side the wind comes from.
make() -> places, directions n0, q (how thick the skin is there), d (how much gas), h (0 to 1: what goes last), m (0 blue, 1 rust)"""
import os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from light import noise, fbm, up, unit, camera, SUNP

NOSE = unit(np.array([-.73, -.42, -.62]))                                                  # where the wind between the stars comes from
def _ridge(x): return 1 - 1.9 * np.sqrt(x * x + .012)                                      # a crease, a little rounded
def _part(d, seed, folds):
    c = d @ NOSE; front = up(c, -.1, .9); w = d + .16 * np.stack([fbm(d * 2.1 + 9 * k, 3, seed + 20 + k) for k in range(3)], -1)
    m1, m2, m3 = (up(noise(d * f + 5, seed + 30 + i), -.25, .45) for i, f in enumerate((1.3, 1.9, 2.6)))                                # here it is smooth, there it is crumpled
    a = .050 * fbm(d * 1.25 + 2, 2, seed, .5) + folds * (.030 * (.25 + m1) * _ridge(noise(w * 2.3, seed + 3)) + .015 * m2 * _ridge(noise(w * 5.1 + 3, seed + 4)) + .0065 * m1 * m3 * _ridge(noise(w * 11.5 + 1, seed + 5)) + .0022 * m2 * noise(w * 24, seed + 6))
    r = 1.02 - .17 * front * c + .15 * np.clip(-c, 0, 1) ** 2 + a
    q = np.clip(.055 * np.exp(1.0 * fbm(d * 2.2 + 7, 3, seed + 40)) * (1 + .7 * front), .012, .22); n = fbm(w * 2.6 + 4, 4, seed + 45, .6); g = np.exp(1.05 * n) * (.45 + 1.0 * up(c, -.5, .9))
    h = .47 + .34 * fbm(w * 1.9 + 11, 4, seed + 50, .58) + .16 * np.clip(c + .15, -1, 1); return r, q, g, h, up(c + .42 * n, -.55, .55)
def make(axis, nth, nph, seed, folds=1., parts=12):
    """the net is finest round `axis`, where the camera goes through"""
    e1 = unit(np.cross(axis, [0, 0, 1])); e2 = np.cross(axis, e1); th = np.pi * (np.arange(nth) / (nth - 1)) ** 1.7; th[0] = 1e-5; th[-1] = np.pi - 1e-5; ph = np.arange(nph) * 2 * np.pi / nph
    d = np.cos(th)[:, None, None] * axis + np.sin(th)[:, None, None] * (np.cos(ph)[None, :, None] * e1 + np.sin(ph)[None, :, None] * e2)
    with ThreadPoolExecutor(parts) as ex: out = list(ex.map(lambda x: _part(x, seed, folds), np.array_split(d, parts)))
    return [d, *(np.concatenate([o[i] for o in out]) for i in range(5))]
VERSION = 4                                                                                # count up when anything above changes
AXIS = unit(camera(38.36)[0] - SUNP); SKINS = dict(skin=((600, 960), 1, 1.), bow=((400, 640), 90, 1.3)); KEPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "star", "kept")
def get(name):
    """computed once (6 s) and kept in out/star/kept, so that several pieces need not compute it again"""
    f = f"{KEPT}/{name}_v{VERSION}.npz"
    if os.path.exists(f): z = np.load(f); return [z[k] for k in z.files]
    res, seed, folds = SKINS[name]; r = [np.asarray(x, np.float32) for x in make(AXIS, *res, seed, folds)]; os.makedirs(KEPT, exist_ok=True); p = f"{KEPT}/{os.getpid()}_{name}.npz"; np.savez(p, *r); os.replace(p, f); return r
if __name__ == "__main__":
    import time
    for name in SKINS: t = time.time(); d, r, q, g, h, m = get(name); print(name, round(time.time() - t, 1), "s", d.shape, *(f"{n} {np.percentile(x, 1):.3f} {np.median(x):.3f} {np.percentile(x, 99):.3f}" for n, x in zip("rqghm", (r, q, g, h, m))))
