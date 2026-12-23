"""Paints the sky all round us among the stars: glowing clouds of gas (violet, teal, rose, gold) lit from inside by young stars, the soft light of the river of stars, dark blue between them, and small far galaxies.
  py/bin/python space/spdome.py 6144          -> space/tex/dome.png   (equirectangular, 16 bit, light = 4 * value squared; the live stars are added by the shader, see spsky.dome)"""
import math, os, sys, time
import cv2
import numpy as np
from numba import njit, prange, set_num_threads
from sppaint import nz
import sppath as P
set_num_threads(4); HERE = os.path.dirname(os.path.abspath(__file__)); g = np.random.default_rng(2026)
R = P.R; _u = P.unit(R.p[int(R.fly) + 200::50] - R.p[int(R.fly)]); POLE = np.linalg.svd(_u)[2][2]

ROSE, TEAL, GOLD, VIOLET, BLUE = (1.0, .16, .34), (.05, .80, .78), (1.0, .58, .16), (.46, .18, 1.0), (.10, .34, 1.0)
MOODS = [(TEAL, ROSE, VIOLET), (GOLD, ROSE, VIOLET), (TEAL, BLUE, VIOLET), (GOLD, TEAL, BLUE), (ROSE, VIOLET, BLUE), (TEAL, GOLD, ROSE)]       # heart, body, rim


@njit(fastmath=True)
def fbm(x, y, z, s, o, g):
    """Every octave is turned, so that no straight edge of the noise lattice ever shows."""
    r = 0.0; a = 1.0; n = 0.0
    for q in range(o):
        x, y, z = .36 * x + .48 * y - .80 * z, -.80 * x + .60 * y, .48 * x + .64 * y + .60 * z; r += a * nz(x, y, z, s + q); n += a; a *= g; x, y, z = x * 2.03 + 7.1, y * 2.03 + 3.7, z * 2.03 + 1.9
    return r / n


@njit(fastmath=True)
def ridge(x, y, z, s, o, g):
    r = 0.0; a = 1.0; n = 0.0; w = 1.0
    for q in range(o):
        x, y, z = .36 * x + .48 * y - .80 * z, -.80 * x + .60 * y, .48 * x + .64 * y + .60 * z; v = 1 - abs(nz(x, y, z, s + q)); v = v * v * w; w = min(1.0, max(0.0, v * 1.6)); r += a * v; n += a; a *= g; x, y, z = x * 2.07 + 5.1, y * 2.07 + 2.7, z * 2.07 + 8.9
    return r / n


def places():
    """Middle, width, colours, inner stars of every cloud. Most lie along the river of stars, evenly spread, a few off it."""
    a = P.unit(np.cross(POLE, [0, 0, 1.])); b = np.cross(POLE, a); out = []; k = 0
    for i in range(15):
        w = (i + g.uniform(-.25, .25)) / 15 * 2 * math.pi; h = g.normal(0, .16); out.append((P.unit(a * math.cos(w) + b * math.sin(w) + POLE * h), g.uniform(.34, .60), i % 6))
    while k < 11:
        d = P.unit(g.normal(0, 1, 3))
        if min(math.acos(min(1, float(d @ c[0]))) / (c[1] + .2) for c in out) > .70: out.append((d, g.uniform(.26, .52), int(g.integers(0, 6)))); k += 1
    return out


@njit(fastmath=True)
def gas(x, y, z, s):
    wx = fbm(x * 1.4, y * 1.4, z * 1.4, s + 50, 3, .5); wy = fbm(x * 1.4 + 9, y * 1.4, z * 1.4, s + 60, 3, .5); wz = fbm(x * 1.4, y * 1.4 + 9, z * 1.4, s + 70, 3, .5); X, Y, Z = x + .50 * wx, y + .50 * wy, z + .50 * wz
    return max(0.0, ridge(X * 2.0, Y * 2.0, Z * 2.0, s + 10, 7, .56) * 1.15 + .55 * (fbm(X * 3.4, Y * 3.4, Z * 3.4, s + 20, 5, .6) * .5 + .5) - .62)


@njit(parallel=True, fastmath=True)
def paint(W, H, C, rad, col, heart, power, pole, steps):
    out = np.zeros((H, W, 3), np.float32); n = len(C)
    for iy in prange(H):
        th = (.5 - (iy + .5) / H) * math.pi; ct, sz = math.cos(th), math.sin(th); near = np.empty(n, np.int64); en = np.empty(n)
        for ix in range(W):
            ph = (.5 - (ix + .5) / W) * 2 * math.pi; dx, dy, dz = math.cos(ph) * ct, math.sin(ph) * ct, sz; h = dx * pole[0] + dy * pole[1] + dz * pole[2]
            # dark blue with a breath of violet and teal, and the light of stars too small to see along the river
            v = fbm(dx * 1.7, dy * 1.7, dz * 1.7, 7, 4, .5); q = fbm(dx * 1.3 + 5, dy * 1.3, dz * 1.3, 17, 4, .5); L0, L1, L2 = .0045 + .008 * max(0, v), .0110 + .010 * max(0, -v) + .004 * max(0, q), .036 + .022 * max(0, v) + .010 * max(0, q)
            hh = h + .10 * fbm(dx * 2.2, dy * 2.2, dz * 2.2, 27, 4, .55); b = math.exp(-hh * hh * 16); m = .5 + .5 * fbm(dx * 6, dy * 6, dz * 6, 37, 7, .62); rift = ridge(dx * 2.6, dy * 2.6, dz * 2.6, 47, 7, .58); m = b * max(0.0, m * 1.5 - .28) * (1 - .80 * min(1.0, max(0.0, (rift - .58) * 4.5)) * math.exp(-hh * hh * 60)); c = .5 + 1.1 * fbm(dx * 1.9, dy * 1.9 + 3, dz * 1.9, 57, 3, .5); c = min(1.0, max(0.0, c)); L0 += m * (.030 + .250 * c * c); L1 += m * (.115 - .060 * c); L2 += m * (.250 - .070 * c); w0 = gas(dx * 2.0, dy * 2.0, dz * 2.0, 300) * (.30 + b) * .16; cc = min(1.0, max(0.0, .5 + 1.4 * fbm(dx * 1.6 + 8, dy * 1.6, dz * 1.6, 77, 3, .5))); L0 += w0 * (.10 + .75 * cc); L1 += w0 * (.62 - .45 * cc); L2 += w0 * (.75 + .1 * cc)
            k = 0
            for i in range(n):
                a = math.acos(min(1.0, max(-1.0, dx * C[i, 0] + dy * C[i, 1] + dz * C[i, 2]))) / rad[i]
                if a < 1.7: near[k] = i; en[k] = a; k += 1; a = math.exp(-a * a * 2.4) * .055 * power[i] / 9; L0 += a * col[i, 2, 0]; L1 += a * col[i, 2, 1]; L2 += a * col[i, 2, 2]
            if k:
                T0 = T1 = T2 = 1.0; G0 = G1 = G2 = 0.0; dr = 1.0 / steps; jit = (nz(ix * .73, iy * .71, 3.3, 5) * .5 + .5) * .9; ragged = fbm(dx * 4.2, dy * 4.2, dz * 4.2, 67, 5, .6)
                for j in range(steps):
                    r = 1.5 + (j + jit) * dr; x, y, z = dx * r, dy * r, dz * r; f = -1.0; mid = (r - 2.0) * 2
                    for u in range(k):
                        i = near[u]; e = 1 - en[u] - .95 * ragged - .35 * mid * mid
                        if e <= 0: continue
                        e = min(1.0, e * 1.25); e = e * e
                        if f < 0: f = gas(x, y, z, 100)
                        if f <= 0: break
                        d = f * e; lit0 = 0.0; hot = 0.0
                        for s in range(3):
                            vx, vy, vz = heart[i, s, 0] - x, heart[i, s, 1] - y, heart[i, s, 2] - z; D = math.sqrt(vx * vx + vy * vy + vz * vz) / rad[i]; w = heart[i, s, 3] / (.05 + D * D); lit0 += w; hot = max(hot, math.exp(-D * D * 2.6))
                        body = min(1.0, max(0.0, 1.25 - en[u] * 1.25 + .5 * ragged)); amp = power[i] * d * d * (.42 + lit0 * .55)
                        for q_ in range(3):
                            w3 = (hot * col[i, 0, q_] + (1 - hot) * (body * col[i, 1, q_] + (1 - body) * col[i, 2, q_])) * amp
                            if q_ == 0: G0 += T0 * w3 * dr
                            elif q_ == 1: G1 += T1 * w3 * dr
                            else: G2 += T2 * w3 * dr
                        kk = d * dr; T0 *= math.exp(-kk * 5.2); T1 *= math.exp(-kk * 5.8); T2 *= math.exp(-kk * 3.6)          # what hides is deep blue, never brown
                # dense light goes over into its own paler colour
                mx = max(G0, G1, G2); w = .20 * min(1.0, mx * .8); mean = (G0 + G1 + G2) / 3 + mx * .3; L0 = L0 * T0 + G0 * (1 - w) + mean * w; L1 = L1 * T1 + G1 * (1 - w) + mean * w; L2 = L2 * T2 + G2 * (1 - w) + mean * w
            out[iy, ix, 0] = L2; out[iy, ix, 1] = L1; out[iy, ix, 2] = L0
    return out


def galaxies(a, n=26):
    """Small far spirals and spindles, golden hearts and blue arms."""
    H, W = a.shape[:2]; r = np.random.default_rng(5)
    for i in range(n):
        d = P.unit(r.normal(0, 1, 3)); size = float(r.uniform(.006, .016) if i > 5 else r.uniform(.020, .038)); th, ph = math.asin(d[2]), math.atan2(d[1], d[0])
        if abs(d[2]) > .93: continue
        cx, cy = (.5 - ph / 2 / math.pi) * W, (.5 - th / math.pi) * H; px = size * H / math.pi; e = int(px * 3.4 / math.cos(th)) + 2; ey = int(px * 3.4) + 2; X, Y = np.meshgrid(np.arange(int(cx) - e, int(cx) + e + 1), np.arange(max(0, int(cy) - ey), min(H, int(cy) + ey + 1))); x, y = (X - cx) * math.cos(th) / px, (Y - cy) / px; q = r.uniform(0, 3.14); u, v = x * math.cos(q) + y * math.sin(q), (-x * math.sin(q) + y * math.cos(q)) / r.uniform(.28, .85)
        R_ = np.hypot(u, v) + 1e-6; A = np.arctan2(v, u); arms = .5 + .5 * np.cos(2 * (A - r.choice([-1, 1]) * np.log(R_ + .08) * 2.7)); arms = arms ** 2.2; k = np.array([[nz(a_ * 2.6 + 40 * i, b_ * 2.6, 3.0, 9) for a_, b_ in zip(p, s)] for p, s in zip(u, v)]) if px > 6 else 0 * u; disk = np.exp(-R_ * 1.55) * (.22 + 1.1 * arms * (1 + .7 * k)) * np.clip((3.2 - R_), 0, 1); core = np.exp(-(R_ * 4.2) ** 1.3); pw = r.uniform(.35, .8)
        L = np.stack([disk * 1.0 + core * .75, disk * .62 + core * 1.0, disk * .52 + core * 1.45], -1) * pw; X %= W; np.add.at(a, (Y, X), L.astype(np.float32))
    return a


if __name__ == "__main__":
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 1536; H = W // 2; t = time.time(); L = places(); n = len(L); C = np.array([c[0] for c in L]); rad = np.array([c[1] for c in L]); col = np.array([MOODS[c[2]] for c in L], float); heart = np.zeros((n, 3, 4)); power = g.uniform(.75, 1.25, n)
    for i in range(n):
        for s in range(3): o = P.unit(C[i] + g.normal(0, .28 * rad[i] * (s > 0) + .05 * rad[i], 3)); heart[i, s, :3] = o * g.uniform(1.75, 2.25); heart[i, s, 3] = 1.0 if s == 0 else g.uniform(.2, .6)
    a = paint(W, H, C, rad, col, heart, power * float(os.environ.get("POWER", 9)), POLE, 44 if W > 2000 else 30); print(f"clouds {time.time() - t:.0f} s", np.percentile(a.max(-1), [5, 50, 90, 99, 99.9]).round(3), flush=True); a = galaxies(a); os.makedirs(f"{HERE}/tex", exist_ok=True); name = "dome" if W > 2000 else "dome_small"
    cv2.imwrite(f"{HERE}/tex/{name}.png", (np.sqrt(np.clip(a / 4, 0, 1)) * 65535).astype(np.uint16)); b = np.clip(1 - np.exp(-cv2.resize(a, (1536, 768), interpolation=cv2.INTER_AREA) * 1.9), 0, 1) ** (1 / 2.2); cv2.imwrite(f"{HERE}/../look/space/{name}.jpg", (b * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); print(f"painted {W} x {H}, {time.time() - t:.0f} s")
