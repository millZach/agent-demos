"""The wire loop: ring of inner radius LOOP_R at LOOP_C, axis y, not quite round; both ends twisted round each other into a handle that goes down and a little towards her left hand. numpy only -> out/girl/wire.npz
GRIP: the piece of the handle her fingers hold (world metres)."""
import os
import numpy as np
ROOT = os.environ.get("PLANCK", "."); LOOP_C, LOOP_R = np.array([0, .0449, 0]), .022
R = .00085                                                                       # half thickness of the wire
DOWN = np.array([.16, .10, -1.0]); DOWN /= np.linalg.norm(DOWN)                       # way of the handle
NECK = LOOP_C + np.array([.0035, .0, -.0236])                                     # where the twist begins
GRIP = NECK + DOWN * .046


def tube(C, r, m=12, up=(.3, .2, .9)):
    C = np.asarray(C, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], up); u /= np.linalg.norm(u); U = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u); U.append(u.copy())
    U = np.array(U); W = np.cross(T, U); a = np.arange(m) * 2 * np.pi / m; P = C[:, None] + (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None]) * np.broadcast_to(np.asarray(r, float).reshape(-1, 1, 1), (len(C), 1, 1)); n = len(C); i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = (j + 1) % m
    return P.reshape(-1, 3), np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def path():
    from scipy.ndimage import gaussian_filter1d as gf
    a = np.linspace(-np.pi / 2 + .10, 1.5 * np.pi - .10, 260); r = LOOP_R + R + .00045 * np.sin(2 * a + .6) + .0003 * np.sin(5 * a + 2) + .0002 * np.sin(9 * a); ring = LOOP_C + np.stack([r * np.cos(a), .0005 * np.sin(3 * a + 1), r * np.sin(a)], 1)
    n = 420; s = np.linspace(0, 1, n); L = .118; ph = s * L / .0100 * 2 * np.pi * (1 - .12 * s); e1 = np.cross(DOWN, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(DOWN, e1); c = NECK + DOWN * (s * L)[:, None] + e1 * (.0012 * np.sin(s * 5.0))[:, None] + e2 * (.0009 * np.sin(s * 7 + 1) - .0008)[:, None]; o = (e1 * np.cos(ph)[:, None] + e2 * np.sin(ph)[:, None]) * R * 1.02
    A = c - o * np.sign((c[0] - o[0] - ring[0])[0] + 1e-9) * 0 + o; B = c - o; first, last = (A, B) if np.linalg.norm(A[0] - ring[-1]) < np.linalg.norm(B[0] - ring[-1]) else (B, A)
    P = np.concatenate([last[int(n * .93)::-1], ring, first]); return gf(P, 1.6, axis=0, mode="nearest")


def soap(seed=9):
    """soapy water that clings to the ring: a thin coat, thicker in beads, most of it where the twist begins. Weightless: it hangs on all sides alike"""
    r = np.random.default_rng(seed); n = 1400; a = np.linspace(-np.pi / 2 + .02, 1.5 * np.pi - .02, n); q = LOOP_R + R + .00045 * np.sin(2 * a + .6) + .0003 * np.sin(5 * a + 2) + .0002 * np.sin(9 * a); C = LOOP_C + np.stack([q * np.cos(a), .0005 * np.sin(3 * a + 1), q * np.sin(a)], 1); th = np.full(n, R + .00013)
    for x, h, w in [(-np.pi / 2, .00125, .075), (1.5 * np.pi, .00125, .075)] + [(r.uniform(-1.4, 4.5), r.uniform(.0002, .00085), r.uniform(.030, .060)) for _ in range(15)]: th = np.maximum(th, R + .00013 + h * np.exp(-((a - x) / w) ** 2))
    v, f = tube(C, th, 20); i = len(v); v = np.concatenate([v, C[[0, -1]] + (C[[0, -1]] - C[[2, -3]])]); m = 20; k = np.arange(m); g = (k + 1) % m; e = (n - 1) * m; return v, np.concatenate([f, np.stack([0 * k + i, g, k, k], 1), np.stack([0 * k + i + 1, e + k, e + g, e + g], 1)])


if __name__ == "__main__":
    os.makedirs(f"{ROOT}/out/girl", exist_ok=True); P = path(); v, f = tube(P, R); sv, sf = soap(); np.savez(f"{ROOT}/out/girl/wire.npz", v=v.astype("f4"), f=f.astype("i4"), c=P, soap_v=sv.astype("f4"), soap_f=sf.astype("i4")); print("wire", len(v), "grip at", GRIP.round(4))
