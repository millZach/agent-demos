"""Pictures on the processor in a second or two, no graphics card: soft daylight, a sun with shadow, grey or coloured points, hair as lines. For judging pose, cloth and form.
sheet(out, items, cols, w, h): items = list of dict(V, F, C (n, 3) or None, hair = [(S (n, m, 3), colour)], yaw, box = (x0, z0, x1, z1) seen from the front in metres)"""
import math
import numpy as np
from numba import njit, prange
from PIL import Image


@njit(fastmath=True, cache=True)
def tris(P, N, C, F, img, nor, zb):
    h, w = zb.shape
    for q in range(len(F)):
        f = F[q]
        for s in range(2):
            a, b, c = (f[0], f[1], f[2]) if s == 0 else (f[0], f[2], f[3]); x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]; A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if A == 0 or not (A == A):
                continue
            for j in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
                for i in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                    u = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / A; v = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / A
                    if u < 0 or v < 0 or u + v > 1:
                        continue
                    z = P[a, 2] * (1 - u - v) + P[b, 2] * u + P[c, 2] * v
                    if z < zb[j, i]:
                        zb[j, i] = z
                        for k in range(3):
                            img[j, i, k] = C[a, k] * (1 - u - v) + C[b, k] * u + C[c, k] * v; nor[j, i, k] = N[a, k] * (1 - u - v) + N[b, k] * u + N[c, k] * v


@njit(fastmath=True, cache=True)
def lines(P, T, col, img, nor, zb, L):
    h, w = zb.shape
    for q in range(P.shape[0]):
        for i in range(P.shape[1] - 1):
            a, b = P[q, i], P[q, i + 1]; n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            if n > 300:
                continue
            c = T[q, i, 0] * L[0] + T[q, i, 1] * L[1] + T[q, i, 2] * L[2]; s = .35 + 1.3 * max(0.0, 1 - c * c) ** 2
            for k in range(n):
                t = k / n; x, y, z = int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), a[2] + (b[2] - a[2]) * t
                if 0 <= x < w and 0 <= y < h and z < zb[y, x] + .0005:
                    zb[y, x] = min(zb[y, x], z + .003)
                    for e in range(3):
                        img[y, x, e] = img[y, x, e] * .45 + col[e] * s * .55; nor[y, x, e] = 9.0


@njit(parallel=True, fastmath=True, cache=True)
def shade(img, nor, X, L, up, sm, sx, sy, sk, out):
    h, w, _ = img.shape; n = sm.shape[0]
    for j in prange(h):
        for i in range(w):
            if X[j, i, 2] > 8:
                continue
            if nor[j, i, 0] > 8:
                for k in range(3):
                    out[j, i, k] = img[j, i, k] * 1.6
                continue
            m = math.sqrt(nor[j, i, 0] ** 2 + nor[j, i, 1] ** 2 + nor[j, i, 2] ** 2) + 1e-9; a, b, c = nor[j, i, 0] / m, nor[j, i, 1] / m, nor[j, i, 2] / m
            if c > 0:                                         # seen from behind: a cloth's other side
                a, b, c = -a, -b, -c
            d = max(0.0, a * L[0] + b * L[1] + c * L[2]); px, py, pz = X[j, i]; s = 1.0
            if d > 0:
                u = px * sx[0] + py * sx[1] + pz * sx[2]; v = px * sy[0] + py * sy[1] + pz * sy[2]; e = px * L[0] + py * L[1] + pz * L[2]; iu, iv = int(u * sk + n / 2), int(v * sk + n / 2)
                if 1 <= iu < n - 1 and 1 <= iv < n - 1:
                    t = 0.0
                    for g in (-1, 0, 1):
                        for f in (-1, 0, 1):
                            t += 1.0 if sm[iv + g, iu + f] > e + .012 else 0.0
                    s = 1 - t / 9
            sky = .42 + .30 * (a * up[0] + b * up[1] + c * up[2]) + .10 * max(0.0, -c)
            for k in range(3):
                out[j, i, k] = img[j, i, k] * (2.1 * d * s * (1.0, .96, .88)[k] + sky * (.86, .95, 1.08)[k])


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V)
    for i in range(4):
        for k in range(3):
            N[:, k] += np.bincount(F[:, i], n[:, k], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


@njit(fastmath=True, cache=True)
def depth(P, F, sm):
    n = sm.shape[0]
    for q in range(len(F)):
        f = F[q]
        for s in range(2):
            a, b, c = (f[0], f[1], f[2]) if s == 0 else (f[0], f[2], f[3]); x0, y0, x1, y1, x2, y2 = P[a, 0], P[a, 1], P[b, 0], P[b, 1], P[c, 0], P[c, 1]; A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if A == 0:
                continue
            for j in range(max(0, int(min(y0, y1, y2))), min(n - 1, int(max(y0, y1, y2)) + 1) + 1):
                for i in range(max(0, int(min(x0, x1, x2))), min(n - 1, int(max(x0, x1, x2)) + 1) + 1):
                    u = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / A; v = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / A
                    if u >= 0 and v >= 0 and u + v <= 1:
                        z = P[a, 2] * (1 - u - v) + P[b, 2] * u + P[c, 2] * v
                        if z > sm[j, i]:
                            sm[j, i] = z


def one(it, w, h, ss=2, sun=(35, 48), far=12.0):
    """the camera stands `far` metres in front (+y), looks at the middle of the box"""
    w, h = w * ss, h * ss; x0, z0, x1, z1 = it["box"]; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; k = min(w / (x1 - x0), h / (z1 - z0)); a = math.radians(it.get("yaw", 0)); c, s = math.cos(a), math.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    B = np.array([[-1., 0, 0], [0, 0, 1], [0, -1, 0]])                       # view space: right, up, away
    vw = lambda X: ((X @ R.T) - (cx, 0, cz)) @ B.T
    def pr(E):
        d = far + E[..., 2]; return np.stack([w / 2 + k * E[..., 0] * far / d, h / 2 - k * E[..., 1] * far / d, d], -1)
    V = vw(np.asarray(it["V"], float)); F = np.asarray(it["F"], np.int64); N = normals(V, F); C = np.full((len(V), 3), .5) * (1, .86, .76) if it.get("C") is None else np.asarray(it["C"], float); img = np.zeros((h, w, 3)); nor = np.zeros((h, w, 3)); zb = np.full((h, w), 99.); tris(pr(V), N, C, F, img, nor, zb)
    az, el = map(math.radians, sun); L = np.array([math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)]); sx = np.cross(L, [0, 1, 0]); sx /= np.linalg.norm(sx); sy = np.cross(sx, L); sm = np.full((900, 900), -99.); sk = 900 / 3.2
    ls = lambda E: np.stack([E @ sx * sk + 450, E @ sy * sk + 450, E @ L], -1); depth(ls(V), F, sm)
    for S, col in it.get("hair", []):
        E = vw(np.asarray(S, float)); T = np.gradient(E, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; lines(pr(E), T, np.asarray(col, float), img, nor, zb, L)
    jj, ii = np.mgrid[0:h, 0:w]; d = zb; X = np.stack([(ii - w / 2) / k * d / far, (h / 2 - jj) / k * d / far, d - far], -1); out = np.zeros((h, w, 3)) + np.array([.34, .40, .47]); shade(img, nor, X, L, np.array([0., 1, 0]), sm, sx, sy, sk, out)
    out = out.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3)); return (np.clip(out, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def sheet(path, items, cols, w=300, h=500, **k):
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True); r = (len(items) + cols - 1) // cols; S = Image.new("RGB", (w * cols, h * r))
    for i, it in enumerate(items):
        S.paste(Image.fromarray(one(it, w, h, **k)), (i % cols * w, i // cols * h))
    S.save(path, quality=91); print("PICTURE", path, S.size, flush=True)
