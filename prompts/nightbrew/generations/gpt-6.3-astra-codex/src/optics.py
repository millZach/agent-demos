"""Camera-space ray/sphere intersection and optical response for droplets and glass."""

import math

import numpy as np
from numba import njit
from stage import f32


@njit(cache=True, fastmath=True)
def _bubbles(rgb, depth, items, time):
    H, W = depth.shape
    for k in range(len(items)):
        cx, cy, cz, rx, ry, dz = items[k, :6]
        a = items[k, 9]
        kind = int(items[k, 10])
        level = items[k, 11]
        tilt = items[k, 12]
        if rx < 0.22 or ry < 0.22 or a <= 0.003:
            continue
        top = max(0, int(cy - ry - 1))
        end = min(H, int(cy + ry + 2))
        lo = max(0, int(cx - rx - 1))
        hi = min(W, int(cx + rx + 2))
        if top >= end or lo >= hi:
            continue
        plate = rgb[top:end, lo:hi, :].copy()
        for y in range(top, end):
            v = (y - cy) / ry
            for x in range(lo, hi):
                u = (x - cx) / rx
                q = u * u + v * v
                if q > 1.0:
                    continue
                z = math.sqrt(max(0.0, 1.0 - q))
                dist = cz + z * dz
                if dist < depth[y, x]:
                    continue
                # Surface normal, Fresnel falloff and a refracted sample of
                # the shop under this piece of glass. Two focal lengths keep
                # the magnifying vial distinct from the soap films.
                edge = (1 - z) ** 2.4
                factor = 0.85 - 0.65 * z if kind != 1 else 0.78 + 0.36 * z
                if kind == 2:
                    factor = 0.35 - 1.33 * z
                sx = max(0, min(hi - lo - 1, int(cx + rx * u * factor + 0.5) - lo))
                sy = max(0, min(end - top - 1, int(cy + ry * v * factor + 0.5) - top))
                topglint = max(0.0, -0.472 * u - 0.652 * v + 0.595 * z)
                side = max(0.0, 0.84 * u - 0.37 * v + 0.394 * z)
                base = max(0.0, u * 0.20 + v * 0.886 + z * 0.419)
                dot = max(0.0, -0.363 * u - 0.544 * v + 0.755 * z)
                # A curved meniscus with two traveling wave harmonics.
                h = v + u * tilt - 0.08 * (1.0 - u * u) - 0.032 * math.sin(8 * u + time * 9.4)
                line = 1.0 - 2.0 * level
                wet = min(1.0, max(0.0, (h - line) * ry * 0.67 + 0.6)) if level > 0.01 else 0.0
                meniscus = math.exp(-(((h - line) * 28.0) ** 2)) if level > 0.015 else 0.0
                glint = topglint**84 + 0.91 * side**103 + 0.65 * dot**420
                thin = math.exp(-(((z - 0.39) * 22.0) ** 2)) * max(0.0, -v * 0.77 + u * 0.54 + 0.32)
                specular = glint * 355.0 + thin * 204.0 + edge * 148.0 + 100.0 * base**28
                blend = a * min(1.0, (0.998 - q) * min(rx, ry) * 0.67 + 0.48)
                direction = math.atan2(v, u)
                film = time * 3.7 + 2 * direction + z * 6 + items[k, 13]
                for j in range(3):
                    reflect = (0.5 + 0.5 * math.cos(film - 2.094395 * j)) ** 1.65
                    trans = plate[sy, sx, j]
                    tint = items[k, 6 + j]
                    if kind == 1:
                        # Thin-film interference increases toward grazing incidence.
                        smooth = trans * (0.93 - 0.38 * edge) + 9
                        rim = reflect * (18 + 103 * edge + 54 * (1 - z) ** 0.65)
                        l = smooth + rim + specular * 0.84 + tint * 0.08
                    elif kind == 2:
                        # Thick glass, dark violet inner lip and dyed liquid.
                        dry = trans * (0.43 + 0.23 * z) + 0.16 * tint + 22 * edge + reflect * 26 * (1 - z)
                        flow = 0.09 * math.sin(
                            v * 22 + u * 12 + 7 * time + 1.5 * math.sin(u * 7 - 5 * time)
                        )
                        liquor = (
                            tint * (0.76 + 0.27 * z + 0.3 * base + flow)
                            + 0.13 * trans
                            + base**5 * 88
                            + reflect * 18
                        )
                        l = dry + (liquor - dry) * wet + specular + meniscus * (109 + 0.27 * tint)
                        l += max(0.0, 1 - z) ** 0.52 * (0.28 * tint + 38 * reflect)
                        # Long reflected windows across the side of the round flask.
                        band = math.exp(
                            -(((u + 0.73 - 0.16 * v * v) * 17.0) ** 2) - ((v + 0.13) * 2.3) ** 2
                        )
                        l += band * 176
                    else:
                        l = trans * 0.29 + tint * (0.49 + 0.34 * z + 0.44 * edge + 0.36 * base) + specular
                        if rx < 5:
                            l += 56 * z
                    rgb[y, x, j] += (l - rgb[y, x, j]) * blend
                if a > 0.82 and kind != 1:
                    depth[y, x] = dist


@njit(cache=True, fastmath=True)
def _lights(frame, depth, stars):
    h, w = depth.shape
    for k in range(len(stars)):
        cx, cy, z, r, spike, opacity, angle = stars[k, :7]
        if opacity < 0.002 or r < 0.05:
            continue
        c = math.cos(angle)
        s = math.sin(angle)
        support = r * max(3.5, spike * 1.28)
        for y in range(max(0, math.floor(cy - support)), min(h, math.ceil(cy + support) + 1)):
            dy = y - cy
            for x in range(max(0, math.floor(cx - support)), min(w, math.ceil(cx + support) + 1)):
                dx = x - cx
                if depth[y, x] > z + 2:
                    continue
                d2 = (dx * dx + dy * dy) / (r * r)
                core = math.exp(-d2 * 1.6) + 0.216 * math.exp(-0.28 * d2)
                if spike > 0:
                    u = abs((dx * c + dy * s) / r)
                    v = abs((-dx * s + dy * c) / r)
                    arm = min(u, v)
                    reach = max(0.0, 1.0 - max(u, v) / spike)
                    core += reach * reach * max(0.0, 1.0 - arm * 3.25 / (0.25 + reach))
                level = opacity * core
                for ch in range(3):
                    frame[y, x, ch] += level * stars[k, 7 + ch]


class Optics:
    def __init__(self, st, c):
        self.st = st
        self.t = c.t
        self.spheres = []
        self.points = []

    def glass(self, xyz, radius, color, alpha=1.0, kind=0, aspect=1.0, level=0.0, tilt=0.0, phase=0.0):
        if alpha <= 0.003 or radius <= 0.15:
            return
        self.spheres.append([*xyz, radius, aspect, *color, alpha, kind, level, tilt, phase])

    def light(self, xyz, radius, color, alpha=1.0, spikes=0.0, angle=0.0):
        if alpha <= 0.002 or radius <= 0.01:
            return
        self.points.append([*xyz, radius, spikes, alpha, angle, *color])

    def flush(self):
        st = self.st
        if self.spheres:
            values = np.array(self.spheres, dtype="f")
            ix = np.argsort(values[:, 2])
            values = values[ix]
            p = st.project(values[:, :3])
            r = values[:, 3] * st.scale
            items = np.column_stack((p, r, r * values[:, 4], values[:, 3], values[:, 5:])).astype("f")
            _bubbles(st.frame, st.depth, items, f32(self.t))
            self.spheres.clear()
        if self.points:
            q = np.array(self.points, dtype="f")
            q[:, :3] = st.project(q[:, :3])
            q[:, 3] *= st.scale
            _lights(st.frame, st.depth, q)
            self.points.clear()
