"""finds every field of a picture again in the picture before it, whatever its brightness (used by steps.py and stepmap.py)"""
import numpy as np, numba as nb


@nb.njit(nogil=True, fastmath=True, cache=True)
def match(p, q, B, R1, out):
    """p before, q now (both H x W, linear light). out[j, i] = log2 brightness ratio, quality, dx, dy"""
    H, W = p.shape; s = 4; h, w = H // s, W // s; P = np.zeros((h, w), np.float32); Q = np.zeros((h, w), np.float32)
    for y in range(h):
        for x in range(w):
            u = 0.0; v = 0.0
            for j in range(s):
                for i in range(s): u += p[y * s + j, x * s + i]; v += q[y * s + j, x * s + i]
            P[y, x] = u / 16; Q[y, x] = v / 16
    def_ = B // s
    for by in range(H // B):
        for bx in range(W // B):
            best = -2.0; bdx = 0; bdy = 0
            for pas in range(2):
                if pas == 0: X, Y, n, st, r, cx, cy = P, Q, def_, 1, R1, 0, 0
                else: X, Y, n, st, r, cx, cy = p, q, B, 2, 4, bdx * s, bdy * s
                y0, x0 = by * n, bx * n; best = -2.0; bx_ = 0; by_ = 0; sq = 0.0; sqq = 0.0; c = 0
                for y in range(0, n, st):
                    for x in range(0, n, st): v = Y[y0 + y, x0 + x]; sq += v; sqq += v * v; c += 1
                vq = sqq - sq * sq / c
                for dy in range(cy - r, cy + r + 1):
                    for dx in range(cx - r, cx + r + 1):
                        if y0 + dy < 0 or x0 + dx < 0 or y0 + dy + n > X.shape[0] or x0 + dx + n > X.shape[1]: continue
                        sp = 0.0; spp = 0.0; spq = 0.0
                        for y in range(0, n, st):
                            for x in range(0, n, st): u = X[y0 + dy + y, x0 + dx + x]; v = Y[y0 + y, x0 + x]; sp += u; spp += u * u; spq += u * v
                        vp = spp - sp * sp / c; z = (spq - sp * sq / c) / np.sqrt(max(vp * vq, 1e-20))
                        if z > best: best = z; bx_ = dx; by_ = dy; m = sp
                bdx, bdy = bx_, by_
            out[by, bx, 0] = np.log2((sq / c + 2e-4) / (m / c + 2e-4)); out[by, bx, 1] = best if vq / c > 1e-9 else 0.0; out[by, bx, 2] = bdx; out[by, bx, 3] = bdy
