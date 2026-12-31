"""Reading the finished silk: mesh for the card, normals, and its edge seen from above."""
import numpy as np
from layout import *


def load_silk(tag): return np.load(f'{DATA}/silk{"" if tag in ("1", "") else tag}.npz')


def faces(n0, n1):
    k = (np.arange(n0 - 1)[:, None] * n1 + np.arange(n1 - 1)[None]).astype(np.int32); return np.stack([k, k + 1, k + n1 + 1, k, k + n1 + 1, k + n1], -1).reshape(-1)


def normals(X):
    a = np.gradient(X, axis=1); b = np.gradient(X, axis=0); n = np.cross(a, b); return (n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)).astype(np.float32)


def cloth_mesh(X, dev, thin=1):
    import warp as wp
    X = X[::thin, ::thin]; n = normals(X); m = wp.Mesh(points=wp.array(X.reshape(-1, 3).astype(np.float32), dtype=wp.vec3, device=dev), indices=wp.array(faces(*X.shape[:2]), dtype=int, device=dev)); return m, wp.array(n.reshape(-1, 3), dtype=wp.vec3, device=dev)


def hem_outline(Q):
    """The free edge from above, from the left end of the ridge to the horizon."""
    X = Q['X']; e = np.vstack([X[0, :, :2], X[1:, -1, :2]]); far = HEM[HEM[:, 1] > e[-1, 1] + 600]; return np.vstack([[(-1500, -420), (-1000, -90)], e[::2], far])
