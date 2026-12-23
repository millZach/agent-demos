"""The ground under the small ones, single specks and the dust. Plain numpy, seeded, the same every time. (The animals one can recognise are in life.py, whatever lives with the giants in herd.py.)"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flight as L
from flight import TT, FS, T0, WIND, smooth, blur, wobble, spline, own, upright
M = len(TT); TAU = 2 * math.pi
rng = lambda *k: np.random.default_rng([2026, *k])
# ------------------------------------------------------------------------------------------------ the ground under them
_hm = {}
def heights():
    """Baked heights of the real, displaced ground (air/bake.py). Falls back to flat ground before the bake exists."""
    if not _hm:
        d = pathlib.Path(__file__).resolve().parent / "cache"
        for n in ("ledge", "floor", "pool"):
            f = d / f"ground_{n}.npz"
            if f.exists(): z = np.load(f); Z = z["z"].astype("f4") * float(z["scale"]) + float(z["base"]); _hm[n] = (np.where(np.abs(Z) < 1e-4, np.nan, Z), float(z["x0"]), float(z["y0"]), float(z["dx"]))
        _hm.setdefault("none", None)
    return _hm
def ground(x, y, soft=0):
    """Height of the ground at points. soft: mean over about this many metres."""
    x, y = np.asarray(x, float), np.asarray(y, float); z = np.where(y < np.interp(x, [-20, -9, -3, 0, 4, 8.4, 12.5], [-4.5, 2.2, 5.7, 7.3, 9.4, 11.2, 12.2]), 0.0, -6.0)
    for n in ("floor", "pool", "ledge"):
        h = heights().get(n)
        if h is None: continue
        Z, x0, y0, dx = h; k = max(1, int(soft / dx)); i, j = (x - x0) / dx, (y - y0) / dx; ok = (i > 1) & (j > 1) & (i < Z.shape[1] - 3) & (j < Z.shape[0] - 3); a, b = np.clip(i, 0, Z.shape[1] - 2).astype(int), np.clip(j, 0, Z.shape[0] - 2).astype(int); u, v = np.clip(i - a, 0, 1), np.clip(j - b, 0, 1); q = (Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v
        if soft: q = np.mean([Z[np.clip(b + dj, 0, Z.shape[0] - 1), np.clip(a + di, 0, Z.shape[1] - 1)] for dj in (-k, 0, k) for di in (-k, 0, k)], 0)
        z = np.where(ok & np.isfinite(q), q, z)
    return z
def seat(x, y, r=.006):
    """Where a small body of radius r sits on the clay: height of the highest ground under it, and which way is up there."""
    a = np.arange(8) / 8 * TAU; h = np.array([ground(x + r * math.cos(b), y + r * math.sin(b)) for b in a]); c = float(ground(x, y)); gx, gy = float((h * np.cos(a)).sum() / 4 / r), float((h * np.sin(a)).sum() / 4 / r); n = np.array([-gx, -gy, 1.0]); n[:2] *= min(1, .6 / max(math.hypot(gx, gy), 1e-6)); return max(c, float(np.mean(h))), n / np.linalg.norm(n)

# ------------------------------------------------------------------------------------------------ loose specks: single flyers further off, and the dust
class Loose:
    """Single small flyers over the ledge's edge and the floor. Each keeps to its own patch of air."""
    def __init__(s, n=90):
        r = rng(10); s.n = n; d = 5.5 + 26 * r.random(n) ** 1.3; a = np.radians(r.uniform(-46, 46, n)); s.c = np.stack([d * np.sin(a), d * np.cos(a), np.where(d > 9, r.uniform(-5.6, 1.2, n), r.uniform(.3, 3.4, n))], 1); s.f = r.uniform(.05, .22, (n, 3)) * np.array([1, 1, 1.3]); s.p = r.uniform(0, TAU, (n, 3)); s.a = r.uniform(.4, 1.6, (n, 3)) * np.array([1, 1, .45]); s.a = np.minimum(s.a, 1.35 / (TAU * s.f)); s.f2, s.p2, s.a2 = r.uniform(.5, 1.7, (n, 3)), r.uniform(0, TAU, (n, 3)), r.uniform(.03, .10, (n, 3)); s.size = r.uniform(.7, 1.3, n)
    def pos(s, tau): t = np.asarray(tau, float)[:, None]; return s.c + s.a * np.sin(TAU * s.f * t + s.p) + s.a2 * np.sin(TAU * s.f2 * t + s.p2)
class Dust:
    """Fine dust and a little plant down carried by the light wind. The box goes with us; a grain fades out at its walls before it comes back in on the other side."""
    BOX = np.array([9.0, 9.0, 5.0])
    def __init__(s, n=900, down=46):
        r = rng(11); s.n = n + down; s.b = r.uniform(0, 1, (s.n, 3)) * s.BOX; s.f, s.p, s.a = r.uniform(.12, .9, (s.n, 3, 3)), r.uniform(0, TAU, (s.n, 3, 3)), r.uniform(.03, .16, (s.n, 3, 3)); s.w = WIND * r.uniform(.8, 1.1, (s.n, 1)) + np.stack([r.normal(0, .06, s.n), r.normal(0, .05, s.n), r.normal(-.015, .035, s.n)], 1); s.down = np.arange(s.n) >= n; s.size = np.where(s.down, r.uniform(.0022, .0050, s.n), .00016 * np.exp(r.normal(0, .45, s.n))); s.tone = r.uniform(.6, 1.2, s.n); s.c = np.zeros(3)
    def centre(s, eye, fwd): s.c = np.asarray(eye) + np.array([fwd[0], fwd[1], 0]) * 3.4 + np.array([0, 0, -.2])
    def free(s, tau): t = np.asarray(tau, float); return s.b + s.w * t[:, None] + (s.a / s.f * .16 * np.sin(TAU * s.f * t[:, None, None] + s.p)).sum(1)
    def now(s, t, eye):
        """Places seen now, and how much of each grain is there. Which side of the box a grain is on is settled by where it is now, not by where its late light shows it, so it can never flip between the two."""
        q = s.free(np.full(s.n, float(t))); n = np.floor((q - s.c + s.BOX / 2) / s.BOX) * s.BOX; k = smooth(1 - np.abs(q - n - s.c) / (s.BOX / 2), 0, .22).prod(1); dt = np.full(s.n, t - .8)
        for _ in range(7): dt = t - np.linalg.norm(s.free(dt) - n - eye, axis=1) / L.C
        P = s.free(dt) - n; return P, k * smooth(np.linalg.norm(P - eye, axis=1), .35, .85), n                # right in front of the eye a grain would only be a smear
