"""Paints the gas clouds, dust and unresolved star light of the river of stars: a light ray is walked through a cloud we invent, lit by the young stars inside it,
and the result is kept as a soft picture (light + how much it hides). Many of them at different depths make the clouds in the film.
  py/bin/python space/sppaint.py gas 0-13 [size]        rose and teal clouds with dust      -> space/tex/gas_00.png (16 bit, light = 4 * rgb squared, a = cover)
  py/bin/python space/sppaint.py haze 0-5 [size]        star dust: the warm glow of stars too small to see, with dust rifts"""
import os, sys, time
import cv2, math
import numpy as np
from numba import njit, prange, set_num_threads
set_num_threads(4)
HERE = os.path.dirname(os.path.abspath(__file__))


@njit(fastmath=True, inline="always")
def h3(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return ((h ^ (h >> 16)) & 0xFFFFFF) / 8388607.5 - 1.0


@njit(fastmath=True)
def nz(x, y, z, s):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); a, b, c = x - i, y - j, z - k; i, j, k = int(i), int(j), int(k)
    a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10); c = c * c * c * (c * (c * 6 - 15) + 10); r = 0.0
    for di in range(2):
        wa = a if di else 1 - a
        for dj in range(2):
            wb = b if dj else 1 - b
            r += wa * wb * ((1 - c) * h3(i + di, j + dj, k, s) + c * h3(i + di, j + dj, k + 1, s))
    return r


@njit(fastmath=True)
def fbm(x, y, z, s, o, g):
    r = 0.0; a = 1.0; n = 0.0
    for q in range(o):
        x, y, z = .36 * x + .48 * y - .80 * z, -.80 * x + .60 * y, .48 * x + .64 * y + .60 * z          # turned, so that no straight edge of the lattice shows
        r += a * nz(x, y, z, s + q); n += a; a *= g; x, y, z = x * 2.03 + 7.1, y * 2.03 + 3.7, z * 2.03 + 1.9
    return r / n


@njit(fastmath=True)
def ridge(x, y, z, s, o, g):
    r = 0.0; a = 1.0; n = 0.0; w = 1.0
    for q in range(o):
        x, y, z = .36 * x + .48 * y - .80 * z, -.80 * x + .60 * y, .48 * x + .64 * y + .60 * z
        v = 1 - abs(nz(x, y, z, s + q)); v = v * v * w; w = min(1.0, max(0.0, v * 1.6)); r += a * v; n += a; a *= g; x, y, z = x * 2.07 + 5.1, y * 2.07 + 2.7, z * 2.07 + 8.9
    return r / n


@njit(fastmath=True)
def field(x, y, z, s, fx, fy, thin, dusty):
    """Gas and dust at a point of the cloud (about -1..1)."""
    wx = fbm(x * 1.3, y * 1.3, z * 1.3, s + 50, 3, .5); wy = fbm(x * 1.3 + 9, y * 1.3, z * 1.3, s + 60, 3, .5); wz = fbm(x * 1.3, y * 1.3 + 9, z * 1.3, s + 70, 3, .5)
    X, Y, Z = x + .55 * wx, y + .55 * wy, z + .55 * wz; e = math.sqrt((x * fx) ** 2 + (y * fy) ** 2 + (z * 1.25) ** 2); edge = 1 - e - .42 * fbm(x * 2.1, y * 2.1, z * 2.1, s + 90, 4, .55) - .1
    if edge <= -.06: return 0.0, 0.0
    env = min(1.0, max(0.0, (edge + .06) * 2.0)); env = env * env * (3 - 2 * env)
    r = ridge(X * 1.7, Y * 1.7, Z * 1.7, s + 10, 6, .56); f = fbm(X * 3.0, Y * 3.0, Z * 3.0, s + 20, 5, .6) * .5 + .5; g = env * max(0.0, r * 1.25 + f * .45 - thin) ** 1.6
    d = ridge(X * 1.25 + 4, Y * 1.25, Z * 1.25, s + 30, 6, .58) * 1.15 + .5 * fbm(X * 4.5, Y * 4.5, Z * 4.5, s + 40, 4, .6) - dusty; d = env * max(0.0, d) ** 1.25
    return g, d


@njit(parallel=True, fastmath=True)
def cloud(n, s, fx, fy, thin, dusty, stars, scol, heat, steps, rose, teal, blue):
    out = np.zeros((n, n, 4), np.float32); dz = 2.0 / steps
    for iy in prange(n):
        for ix in range(n):
            x = (ix + .5) / n * 2 - 1; y = 1 - (iy + .5) / n * 2; rr = math.sqrt(x * x + y * y)
            if rr > 1: continue
            T0 = T1 = T2 = 1.0; L0 = L1 = L2 = 0.0; jit = (h3(ix, iy, 3, s) * .5 + .5) * .9
            for iz in range(steps):
                z = 1 - (iz + jit) * dz
                if x * x + y * y + z * z > 1.1: continue
                g, d = field(x, y, z, s, fx, fy, thin, dusty)
                if g <= 0 and d <= 0: continue
                e0 = e1 = e2 = 0.0
                for q in range(len(stars)):
                    vx, vy, vz = stars[q, 0] - x, stars[q, 1] - y, stars[q, 2] - z; D = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-4; tau = 0.0
                    for c in range(4):
                        k = (c + .6) / 4 * min(1.0, .42 / D); gg, dd = field(x + vx * k, y + vy * k, z + vz * k, s, fx, fy, thin, dusty); tau += (gg * .5 + dd * 5.0) * min(D, .42) / 4
                    a = math.exp(-tau * 3.2) * heat[q] / (.030 + D * D); hot = math.exp(-(D / (.42 + .1 * nz(x * 3, y * 3, z * 3, s + 5))) ** 2 * 1.3)
                    # thin gas glows teal close to a hot star and rose further out; dust sends back the star's own light
                    e0 += a * (g * g * (rose[0] * (1 - hot * .8) + teal[0] * hot) + d * .085 * scol[q, 0]); e1 += a * (g * g * (rose[1] * (1 - hot * .8) + teal[1] * hot) + d * .070 * scol[q, 1]); e2 += a * (g * g * (rose[2] * (1 - hot * .8) + teal[2] * hot) + d * .066 * scol[q, 2])
                amb = g * .10
                e0 += amb * blue[0]; e1 += amb * blue[1]; e2 += amb * blue[2]; k0, k1, k2 = d * 11.0 + g * .7, d * 14.0 + g * .7, d * 18.0 + g * .7
                L0 += T0 * e0 * dz; L1 += T1 * e1 * dz; L2 += T2 * e2 * dz; T0 *= math.exp(-k0 * dz); T1 *= math.exp(-k1 * dz); T2 *= math.exp(-k2 * dz)
            w = min(1.0, (1 - rr) * 6); w = w * w * (3 - 2 * w); out[iy, ix, 0] = L2 * w; out[iy, ix, 1] = L1 * w; out[iy, ix, 2] = L0 * w; out[iy, ix, 3] = (1 - (T0 + T1 + T2) / 3) * w      # cv2 order: b g r a
    return out


@njit(parallel=True, fastmath=True)
def dust(n, s, steps):
    """Unresolved stars: a warm glow, grainy, cut by dark rifts with ragged edges."""
    out = np.zeros((n, n, 4), np.float32); dz = 2.0 / steps
    for iy in prange(n):
        for ix in range(n):
            x = (ix + .5) / n * 2 - 1; y = 1 - (iy + .5) / n * 2; rr = math.sqrt(x * x + y * y)
            if rr > 1: continue
            T0 = T1 = T2 = 1.0; L0 = L1 = L2 = 0.0; jit = h3(ix, iy, 3, s) * .45 + .5
            for iz in range(steps):
                z = 1 - (iz + jit) * dz; e = math.sqrt(x * x + y * y + z * z)
                if e > 1.05: continue
                e2 = max(0.0, e + .55 * fbm(x * 1.8, y * 1.8, z * 1.8, s + 90, 5, .6)); b = math.exp(-(e2 * 2.3) ** 2) * (.25 + 1.5 * max(0.0, fbm(x * 2.6 + 3, y * 2.6, z * 2.6, s, 6, .66) + .25)); wx = fbm(x * 1.6, y * 1.6, z * 1.6, s + 50, 4, .55); wy = fbm(x * 1.6 + 9, y * 1.6, z * 1.6, s + 60, 4, .55)
                d = ridge((x + .5 * wx) * 1.5, (y + .5 * wy) * 2.1, z * 1.5, s + 30, 7, .6) * 1.25 - .60; d = 2.6 * max(0.0, d) * max(0.0, 1 - e2) ** .8
                c = .5 + .5 * fbm(x * 1.4, y * 1.4, z * 1.4, s + 80, 3, .5); L0 += T0 * b * (1.0) * dz; L1 += T1 * b * (.92 + .05 * c) * dz; L2 += T2 * b * (.86 + .14 * c) * dz
                T0 *= math.exp(-d * 17 * dz); T1 *= math.exp(-d * 17 * dz); T2 *= math.exp(-d * 13 * dz)
            w = min(1.0, (1 - rr) * 4); w = w * w * (3 - 2 * w); out[iy, ix, 0] = L2 * w; out[iy, ix, 1] = L1 * w; out[iy, ix, 2] = L0 * w; out[iy, ix, 3] = (1 - (T0 + T1 + T2) / 3) * w
    return out


def save(name, a):
    T_ = os.environ.get("TEX", f"{HERE}/tex"); os.makedirs(T_, exist_ok=True); q = a.copy(); q[..., :3] = np.sqrt(np.clip(q[..., :3] / 4, 0, 1)); cv2.imwrite(f"{T_}/{name}.png", (np.clip(q, 0, 1) * 65535).astype(np.uint16))      # 16 bit; light = 4 * value squared
    b = a[..., :3] + (1 - a[..., 3:]) * np.array([.03, .012, .006]); b = np.clip(1 - np.exp(-b * 1.6), 0, 1) ** (1 / 2.2); return (b * 255).astype(np.uint8)


if __name__ == "__main__":
    kind, r = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 384; lo, _, hi = r.partition("-"); tiles = []
    for i in range(int(lo), int(hi or lo) + 1):
        t = time.time(); g = np.random.default_rng(400 + i)
        if kind == "gas":
            k = int(g.integers(2, 5)); st = np.stack([g.normal(0, .30, k), g.normal(0, .30, k), g.normal(.10, .28, k)], 1); hc = np.array([[1.0, .93, .86], [.72, .84, 1.0], [1.0, .82, .62]])[g.integers(0, 3, k)]; heat = g.uniform(.25, 1.0, k); heat[0] = 1.2
            f = g.uniform(1.0, 1.55); fx, fy = (1.0, f) if g.random() < .7 else (f, 1.0); mood = i % 4       # how much rose, teal, gold, blue
            rose = np.array([(1.0, .13, .24), (1.0, .20, .40), (1.0, .36, .17), (.62, .20, .72)][mood]); teal = np.array([(.08, .80, .74), (.10, .62, .95), (.50, .92, .60), (.14, .55, 1.0)][mood]); a = cloud(n, 1000 + 131 * i, fx, fy, g.uniform(.60, .78), g.uniform(.62, .84), st, hc, heat, 72, rose, teal, np.array([.30, .42, .85])); a[..., :3] *= .9 / max(1e-6, np.percentile(a[..., :3].max(-1)[a[..., 3] > .02], 97))
        else:
            a = dust(n, 5000 + 77 * i, 56); a[..., :3] *= .9 / np.percentile(a[..., :3].max(-1), 98)
        b = save(f"{kind}_{i:02d}", a); tiles.append(cv2.resize(b, (320, 320), interpolation=cv2.INTER_AREA)); print(kind, i, f"{time.time() - t:.1f} s", flush=True)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    os.makedirs(f"{HERE}/../look/space", exist_ok=True); cv2.imwrite(f"{HERE}/../look/space/paint_{kind}_{r}.jpg", np.concatenate([np.concatenate(tiles[j:j + 4], 1) for j in range(0, len(tiles), 4)]))
