"""Takes points out of a grid of points where they carry nothing: flat plates of clay become large squares, cracks and edges keep every point.
Only four-cornered faces come out, and no open seams. Cells are 1, 3 or 9 points wide; where a coarse cell meets finer ones it is cut so that all corners meet.
light.squares(P, at, px, limit) -> dict(co, at..., quad)      P (rows, cols, 3); at: name -> (rows, cols[, 3]); px: picture pixels per metre at every point, 0 where the film never looks"""
import numpy as np
A, B, C, D, E, F_, G, H, I, J, K, L, E2, F2 = (0, 0), (3, 0), (3, 3), (0, 3), (1, 0), (2, 0), (1, 1), (2, 1), (3, 1), (3, 2), (2, 2), (1, 2), (1, 3), (2, 3)      # (column, row) in a cell of three by three
FULL = [((u, v), (u + 1, v), (u + 1, v + 1), (u, v + 1)) for v in range(3) for u in range(3)]
BASE = {0: [(A, B, C, D)], 1: [(A, E, G, D), (E, F_, H, G), (F_, B, C, H), (G, H, C, D)], 3: [(A, E, G, D), (E, F_, H, G), (F_, B, I, H), (H, I, J, K), (G, H, K, D), (K, J, C, D)], 5: [(A, E, E2, D), (E, F_, F2, E2), (F_, B, C, F2)], 7: [(A, E, E2, D), (F_, B, I, H), (H, I, J, K), (K, J, C, F2), (E, F_, H, K), (E, K, F2, E2)], 15: FULL}      # which sides are split: 1 lower row, 2 right, 4 upper row, 8 left
def turned(q, n):
    for _ in range(n): q = [tuple((3 - v, u) for u, v in f) for f in q]
    return q
def table():
    o = {}
    for p in range(16):
        for n in range(4):
            b = ((p >> n) | (p << (4 - n))) & 15                    # the pattern before n quarter turns
            if b in BASE: o[p] = turned(BASE[b], n); break
    return o
def block(M, n, how): r, c = M.shape[0] // n, M.shape[1] // n; return how(M[:r * n, :c * n].reshape(r, n, c, n), axis=(1, 3))
def misfit(V, n, w):
    """How far the points inside every n-wide cell lie from the flat square between its corners, times w; the largest per cell."""
    R, Q = (V.shape[0] - 1) // n, (V.shape[1] - 1) // n; t = (np.arange(n + 1) / n).astype("f4"); m = np.zeros((R, Q), "f4"); c = V[::n, ::n]; a, b, d, e = c[:-1, :-1], c[:-1, 1:], c[1:, :-1], c[1:, 1:]; ww = np.maximum.reduce([w[i:R * n + i:n, j:Q * n + j:n] for i in (0, n // 2, n) for j in (0, n // 2, n)])
    for i in range(n + 1):
        for j in range(n + 1):
            if i % n == 0 and j % n == 0: continue
            f = (a * (1 - t[j]) + b * t[j]) * (1 - t[i]) + (d * (1 - t[j]) + e * t[j]) * t[i]; g = np.abs(V[i:R * n + i:n, j:Q * n + j:n] - f); m = np.maximum(m, np.sqrt((g ** 2).sum(-1)) if g.ndim == 3 else g)
    return m * ww
def grow(m, n=1):
    for _ in range(n): q = m.copy(); q[1:] |= m[:-1]; q[:-1] |= m[1:]; q[:, 1:] |= m[:, :-1]; q[:, :-1] |= m[:, 1:]; m = q
    return m
def split(P, at, px, tol, tone):
    """Which 9-cells are cut into 3-cells and which of those into single ones."""
    R, Q = (P.shape[0] - 1) // 9 * 9, (P.shape[1] - 1) // 9 * 9; one = np.ones(P.shape[:2], "f4"); seen = (px > 0).astype("f4"); lum = at["col"].mean(-1); rest = [k for k in at if k != "col"]
    need = lambda n: (misfit(P, n, px) > tol) | (misfit(np.log(np.maximum(lum, .02)), n, seen) > tone) | np.any([misfit(at[k], n, seen) > 1.6 * tone for k in rest], axis=0)
    s3 = need(3)[:R // 3, :Q // 3]; s9 = need(9)[:R // 9, :Q // 9] | block(s3, 3, np.any); far3 = grow(s3); s9 |= block(far3, 3, np.any); return s9, s3 & np.kron(s9, np.ones((3, 3), bool))      # next to single cells there are never cells of nine
def faces(s9, s3, cols):
    T = table(); out = []
    def lay(cells, size, near):
        """cells: where a cell of this size stands; near: the cells of the same size that are cut finer."""
        n = np.zeros(cells.shape, "u1"); n[1:] |= near[:-1] * np.uint8(1); n[:, :-1] |= near[:, 1:] * np.uint8(2); n[:-1] |= near[1:] * np.uint8(4); n[:, 1:] |= near[:, :-1] * np.uint8(8); t = size // 3
        for p in range(16):
            i, j = np.nonzero(cells & (n == p))
            for f in T[p] if len(i) else (): out.append(np.stack([(i * size + v * t) * cols + j * size + u * t for u, v in f], 1))
    ex3 = np.kron(s9, np.ones((3, 3), bool)); lay(~s9, 9, s9); lay(ex3 & ~s3, 3, s3); i, j = np.nonzero(np.kron(s3, np.ones((3, 3), bool))); v = i * cols + j; out.append(np.stack([v, v + 1, v + cols + 1, v + cols], 1)); return np.concatenate(out)
def squares(P, at, px, limit=1_450_000, tone=.10, tol=.30):
    """Loosens the tolerance step by step until no more than limit points are left."""
    while True:
        s9, s3 = split(P, at, px, tol, tone); q = faces(s9, s3, P.shape[1]); use = np.zeros(P.shape[0] * P.shape[1], bool); use[q.ravel()] = True; n = int(use.sum()); print(f"   tolerance {tol:.2f} pixels, tone {tone:.2f}: {n} of {use.size} points, {len(q)} faces", flush=True)
        if n <= limit or tol > 3: break
        tol *= 1.25; tone *= 1.10
    new = np.cumsum(use) - 1; return dict(co=P.reshape(-1, 3)[use].astype("f4"), quad=new[q].astype("i4"), **{k: v.reshape((-1,) + v.shape[2:])[use].astype("f4") for k, v in at.items()})
if __name__ == "__main__":                                         # a test on a made-up surface: every edge must belong to exactly two faces, except at the rim
    from collections import Counter
    r = np.random.default_rng(1); y, x = np.mgrid[0:91, 0:127].astype(float); z = np.where(np.abs((x * .8 + y * .5) % 37 - 18) < 1.2, -1.0, 0) + np.where(np.hypot(x - 60, y - 40) < 9, .5, 0); P = np.stack([x, y, z], -1); d = squares(P, dict(col=np.ones(P.shape)), np.ones(z.shape), 10 ** 9, tol=.05); q = d["quad"]; e = Counter(tuple(sorted((int(f[i]), int(f[(i + 1) % 4])))) for f in q for i in range(4)); rim = lambda a: any(np.all(np.isclose(d["co"][list(a)][:, k], v)) for k, v in ((0, 0), (0, 126), (1, 0), (1, 90))); bad = [a for a, n in e.items() if n != 2 and not (n == 1 and rim(a))]
    v = d["co"][q][..., :2]; area = .5 * ((v[:, 2] - v[:, 0])[:, 0] * (v[:, 3] - v[:, 1])[:, 1] - (v[:, 2] - v[:, 0])[:, 1] * (v[:, 3] - v[:, 1])[:, 0]); print("edges that do not meet:", len(bad), " area", area.sum(), "of", 126 * 90, " faces turned over", int((area <= 0).sum()), " faces", len(q)); assert not bad and (area > 0).all() and abs(area.sum() - 126 * 90) < 1e-3
