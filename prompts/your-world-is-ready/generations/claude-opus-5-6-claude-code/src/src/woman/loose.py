"""loose hair stays near the head: hair_up.npz (groups knot, stray, wisp, fly) -> hair_loose.npz        ./W -p -m 1 -t 3 src/woman/loose.py        ; again after hair.py
Before this, ends of locks of the knot stood 5 cm clear of it, and the finest hairs began at their tips: pale ends that seemed to hover over her head (8.0 to 9.07).
Dense hair = points with 40 neighbours within 6 mm. Every point of a loose hair is drawn towards the nearest dense hair, softly, so that nothing rises more than TOP; hairs that begin away from it are left out, and part of the highest"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from woman import env
import numpy as np
from scipy.spatial import cKDTree
TOP = dict(knot=.013, stray=.016, wisp=.016, fly=.018); KEEP = dict(knot=1., stray=.6, wisp=.6, fly=.6)


def tame(h, w=3):
    A = np.concatenate([h["scalp"].reshape(-1, 3)[::7], h["knot"].reshape(-1, 3)[::7]]).astype(float); C = A[cKDTree(A).query(A, k=40, workers=w)[0][:, -1] < .006]; T = cKDTree(C); o = {}; r = np.random.default_rng(31)
    for n, top in TOP.items():
        P = h[n].astype(float); d, i = T.query(P.reshape(-1, 3), workers=w); d = d.reshape(P.shape[:2]); far = d.max(1); ok = (d[:, 0] < .006) & ((far < .5 * top) | (r.random(len(P)) < KEEP[n])); m = far > .35 * top
        k = np.minimum(top * np.tanh(d / top) / np.maximum(d, 1e-6), 1.)[..., None]; q = C[i].reshape(P.shape); Q = np.where(m[:, None, None], q + (P - q) * k, P)
        S = Q.copy()
        for _ in range(6): S[:, 1:-1] = .25 * S[:, :-2] + .5 * S[:, 1:-1] + .25 * S[:, 2:]                     # the nearest dense hair jumps now and then: round again
        g = np.clip((d - .4 * top) / (.8 * top), 0, 1)[..., None]; Q = np.where(m[:, None, None], Q + (S - Q) * g, Q)
        ok &= T.query(Q.reshape(-1, 3), workers=w)[0].reshape(d.shape).max(1) < 1.5 * top; o[n] = Q[ok].astype(np.float32); print(n, len(P), "->", len(o[n]), "highest mm, 50/95/100 percent", np.percentile(far * 1000, [50, 95, 100]).round(1), "->", np.percentile(T.query(Q[ok].reshape(-1, 3), workers=w)[0].reshape(-1, P.shape[1]).max(1) * 1000, [50, 95, 100]).round(1))
    return o


if __name__ == "__main__":
    np.savez(f"{env.CACHE}/hair_loose.npz", **tame(np.load(f"{env.CACHE}/hair_up.npz")))
