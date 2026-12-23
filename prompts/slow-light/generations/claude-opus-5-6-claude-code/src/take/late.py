"""When did the light leave? For things that move: at what moment of its own time do we see a thing, its shadow, its mirror image. Plain numpy.

    tr = Track(T, P)                 T (m,) times, P (m, n, 3) where n points were at those times
    te = tr.seen(t, eye)             (n,) moments at which the light that reaches the eye now left each point
    te = tr.shadow(t, eye, ground)   (n,) moments at which each point cast the shadow we see now. ground(x, y) -> height
    te = tr.mirror(t, eye, water)    (n,) moments for the image in level water at height `water`
    tr.at(te)                        (n, 3) places, every point at its own moment"""
import math, pathlib, sys
import numpy as np
sys.path[:0] = [p for p in (str(pathlib.Path(__file__).resolve().parent.parent / "src"),) if p not in sys.path]
import world
C = world.C; TRAVEL = world.sun_travel(world.SUN_NOW); DROP = -float(TRAVEL[2])
def shadow_place(P, ground, rounds=5):
    """Where the shadow of points P falls on uneven ground, and how far the light goes from P down to it."""
    P = np.asarray(P, float); g = ground(P[..., 0], P[..., 1])
    for _ in range(rounds): k = np.maximum((P[..., 2] - g) / DROP, 0); S = P + TRAVEL * k[..., None]; g = .5 * g + .5 * ground(S[..., 0], S[..., 1])
    return S, k
class Track:
    def __init__(s, T, P): s.T, s.P = np.asarray(T, float), np.asarray(P, float); s.dt = s.T[1] - s.T[0]
    def _last(s, t, way, back):
        """The latest moment te with te + way(te) / C = t. Before the table starts, its first row holds."""
        a, b = np.searchsorted(s.T, t - back), min(np.searchsorted(s.T, t, side="right") + 1, len(s.T)); a = max(min(a, b - 2), 0); T, P = s.T[a:b], s.P[a:b]; f = T[:, None] + way(P) / C - t; neg = f < 0; j = np.where(neg.any(0), len(T) - 1 - np.argmax(neg[::-1], 0), 0); j = np.minimum(j, len(T) - 2); n = np.arange(P.shape[1]); f0, f1 = f[j, n], f[j + 1, n]; u = np.clip(-f0 / np.where(np.abs(f1 - f0) < 1e-9, 1e-9, f1 - f0), 0, 1); return T[j] + u * (T[j + 1] - T[j])
    def seen(s, t, eye, back=16.0): return s._last(t, lambda P: np.linalg.norm(P - eye, axis=-1), back)
    def shadow(s, t, eye, ground, back=16.0):
        def way(P): S, k = shadow_place(P, ground); return np.linalg.norm(S - eye, axis=-1) + k
        return s._last(t, way, back)
    def mirror(s, t, eye, water, back=8.0): return s._last(t, lambda P: np.linalg.norm(P * (1, 1, -1) + (0, 0, 2 * water) - eye, axis=-1), back)
    def index(s, te): i = np.clip((np.asarray(te, float) - s.T[0]) / s.dt, 0, len(s.T) - 1.001); a = i.astype(int); return a, i - a
    def at(s, te): a, u = s.index(te); n = np.arange(s.P.shape[1]); return s.P[a, n] * (1 - u)[:, None] + s.P[a + 1, n] * u[:, None]
