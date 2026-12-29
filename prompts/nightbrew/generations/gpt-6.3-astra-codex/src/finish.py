"""Atmosphere and photographic response of the CPU animation camera."""

import math

import cv2 as cv
import numpy as np
from numba import njit
from stage import PI, TAU, V, cos, f32, rgb_alpha, sin


def steam(st, c, fx):
    # Tangent sheets twist in the rising hot current. Three slow harmonic
    # motions keep the turbulence continuous at 0 and 15 seconds.
    for k in range(4):
        u = np.linspace(0.0, 1.0, 68, dtype="f")
        v = np.linspace(-1.0, 1.0, 15, dtype="f")
        a = TAU * k / 4 + c.loop * 3
        phi = 15 * u - 6 * c.loop - 1.65 * k
        rank = 1 if k % 2 else -1
        # Use strictly periodic wind terms independent of the sampling rate.
        x = (
            624
            + rank * (125 + 34 * cos(a))
            + 19 * np.sin(phi)
            + 19 * np.sin(22 * u - 8 * c.loop - 1.4 * k) * u
        )
        y = 782 - 22 * cos(a + 1.4) - u * (154 + 40 * sin(a)) - 0.5
        z = 468 + 70 * np.cos(a + 9 * u) + 15 * u
        r = (6 + 18 * u) * (1.0 + 0.32 * np.sin(14 * u - c.bar))
        pos = np.stack(
            [
                x[:, None] + r[:, None] * v[None, :],
                y[:, None] + 2.5 * np.sin(phi)[:, None] * v[None, :],
                z[:, None] + 9 * np.sin(phi * 2.0)[:, None] * v[None, :],
            ],
            -1,
        )
        edge = np.exp(-v * v * 4.8)
        bright = (
            0.65 + 0.28 * np.sin(phi * 2 + u * 8)[:, None] + 0.34 * np.cos(v[None, :] * 11 + phi[:, None])
        )
        band = (np.sin(PI * np.clip(u, 0, 1)) ** 2)[:, None]
        strength = 0.19 * (1.0 - 0.65 * c.trip)
        transparency = band * edge[None, :] * strength * bright
        color = V(32, 126, 172) + c.neon * V(32, 89, 83)
        rgba = rgb_alpha(np.broadcast_to(color, pos.shape), transparency)
        st.mesh(pos, rgba, additive=True)
    for j in range(68):
        u = (c.loop * (1 + j % 3) / TAU + j * 0.618033989) % 1.0
        a = TAU * u + 4.1 * j + c.loop
        x = 625 + sin(68.1 * j) * 563 + 22 * cos(a)
        y = 1066 - 994 * u + 37 * sin(TAU * u + 1.1 * j)
        z = -273 + 338 * cos(7.3 * j)
        col = V(255, 183, 69) if j % 4 != 1 else V(57, 183, 255)
        radius = (0.91 + 0.66 * sin(7 * j)) * 1.27
        fx.light(
            V(x, y, z),
            radius,
            col,
            (0.65 + 0.34 * cos(9 * a)) * sin(u * PI) ** 2,
            3.3 if j % 9 == 1 else 0.0,
            a,
        )
    fx.flush()


@njit(cache=True, fastmath=True)
def _print(raw, light, noise, power, dim):
    h, w, _ = raw.shape
    output = np.empty((h, w, 3), np.uint8)
    for j in range(h):
        y = 2 * j / h - 1
        for i in range(w):
            x = 2 * i / w - 1
            r = x * x + y * y
            fall = (1.0 - 0.058 * r * r) * dim
            grain = noise[j % noise.shape[0], i % noise.shape[1]]
            for ch in range(3):
                p = max(0.0, raw[j, i, ch]) * fall
                v = light[j, i, ch]
                p = p + v * power * (1 - 0.57 * min(1.0, p / 255.0))
                if p > 212:
                    p = 212 + 43 * (1 - math.exp((212.0 - p) / 45.0))
                p += grain * (0.54 + 0.62 * min(1.0, p / 114))
                output[j, i, ch] = min(255, max(0, int(p + 0.5)))
    return output


class Lens:
    def __init__(self):
        self.noise = np.random.default_rng(271).normal(0, 0.86, (512, 512)).astype("f")

    def develop(self, st, c):
        n = st.n
        half = max(128, n // 2)
        seed = cv.resize(st.frame, (half, half), interpolation=cv.INTER_AREA)
        seed = np.clip((seed - 131) * 0.00808, 0, 1.6) ** 2
        mid = cv.resize(seed, (208, 208), interpolation=cv.INTER_AREA)
        tight = cv.GaussianBlur(seed, (0, 0), max(0.68, 0.0027 * n))
        soft = cv.GaussianBlur(mid, (0, 0), 2.39)
        broad = cv.GaussianBlur(mid, (0, 0), 7.25)
        light = cv.resize(tight * 21.0, (n, n), interpolation=cv.INTER_LINEAR)
        light += cv.resize(soft * 37.0 + broad * 34.0, (n, n), interpolation=cv.INTER_CUBIC)
        return _print(
            st.frame,
            light,
            self.noise,
            f32(0.89 + 0.39 * c.trip + 0.44 * c.impact + 0.12 * c.casting),
            f32(1.009 - 0.13 * c.collapse),
        )
