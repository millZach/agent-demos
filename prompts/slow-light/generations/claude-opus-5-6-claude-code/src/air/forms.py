"""Tools for building small bodies from numpy grids: a Form is a list of grids glued together, always in the same order. The animals themselves are in beasts.py."""
import math
import numpy as np
TAU = 2 * math.pi
def smooth(x, a=0.0, b=1.0): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def mixc(a, b, t): t = np.asarray(t)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
class Form:
    """Collects grids. Every vertex has a colour (r, g, b, how solid), make-up (how thin, how rough, how silky) and pattern coordinates (u, v, kind)."""
    def __init__(s): s.v, s.f, s.c, s.p, s.uv, s.n, s.parts = [], [], [], [], [], 0, {}
    def grid(s, name, P, col, solid=1.0, make=(0, .75, .3), uv=None, wrap=False):
        P = np.asarray(P, float); R, C_ = P.shape[:2]; i = np.arange(R * C_).reshape(R, C_) + s.n; a, b = (i, np.roll(i, -1, 1)) if wrap else (i[:, :-1], i[:, 1:]); s.f.append(np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4)); s.v.append(P.reshape(-1, 3)); k = R * C_
        c = np.zeros((R, C_, 4)); c[..., :3] = col; c[..., 3] = solid; s.c.append(c.reshape(-1, 4)); m = np.zeros((R, C_, 3)); m[:] = np.asarray(make, float); s.p.append(m.reshape(-1, 3)); q = np.zeros((R, C_, 3)); q[:] = 0 if uv is None else uv; s.uv.append(q.reshape(-1, 3)); s.parts[name] = slice(s.n, s.n + k); s.n += k; return s
    def done(s): s.V, s.F, s.Cc, s.Pp, s.U = (np.concatenate(x) for x in (s.v, s.f, s.c, s.p, s.uv)); s.V = s.V.astype("f4"); return s
def ring(n): return np.arange(n) / n * TAU
PLUM, RUST, BONE, SMOKE, SILVER, ASH, DARK = (.044, .029, .030), (.180, .082, .046), (.52, .44, .35), (.215, .160, .125), (.55, .55, .54), (.24, .21, .185), (.018, .014, .014)

def frame(up, fwd):
    """Turning matrices (n,3,3) whose columns are side, forward and up."""
    up = up / np.linalg.norm(up, axis=-1, keepdims=True); f = fwd - (fwd * up).sum(-1, keepdims=True) * up; f = f / np.maximum(np.linalg.norm(f, axis=-1, keepdims=True), 1e-9); return np.stack([np.cross(f, up), f, up], -1)
def place(V, M, at, size=1.0): return np.einsum("nij,nvj->nvi", M, V * np.reshape(size, (-1, 1, 1))) + at[:, None]
