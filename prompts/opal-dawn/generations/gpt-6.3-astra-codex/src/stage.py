"""Small CPU triangle renderer for a portrait dance. Screen x right, y down, z toward us."""

from __future__ import annotations

import math
import re

import cv2 as cv
import numpy as np
from numba import njit

cv.ocl.setUseOpenCL(False)
cv.setNumThreads(1)
PI = math.pi
TAU = 2 * PI
ART = 1672
SPAN = ART * 9 / 16
HALF = ART / 2
CX = SPAN / 2
f32 = np.float32
sin, cos = math.sin, math.cos
V = lambda *x: np.asarray(x, dtype="f")


def sat(x):
    return min(1.0, max(0.0, x))


def smooth(a, b, x):
    u = sat((x - a) / (b - a))
    return u * u * (3 - 2 * u)


def gate(t, a, b, c, d):
    return smooth(a, b, t) * smooth(d, c, t)


def bump(t, c, s):
    return math.exp(-(((t - c) / s) ** 2))


def rot(x=0.0, y=0.0, z=0.0):
    """Pitch, yaw and roll in object space."""
    a, b, c, d, e, f = cos(x), sin(x), cos(y), sin(y), cos(z), sin(z)
    return np.array(
        [
            [e * c, e * d * b - f * a, e * d * a + f * b],
            [f * c, f * d * b + e * a, f * d * a - e * b],
            [-d, c * b, c * a],
        ],
        dtype="f",
    )


def turn(pts, pivot, angles, shift=(0, 0, 0)):
    origin = V(*pivot)
    return (pts - origin) @ rot(*angles).T + (origin + V(*shift))


def uv_grid(across, down):
    xx, yy = np.meshgrid(np.arange(across), np.arange(down))
    return np.stack((xx, yy), -1).reshape(-1, 2).astype("f")


def path(d):
    """Flatten an absolute M/L/Q/C path specified in study coordinates."""
    tokens = re.findall(r"[MLQCZ]|-?(?:[0-9]*\.)?[0-9]+", d)
    pts = []
    i = 0
    while i < len(tokens):
        if tokens[i] in ("M", "L", "Q", "C", "Z"):
            op = tokens[i]
            i += 1
        if op == "Z":
            break
        v = {"M": 1, "L": 1, "Q": 2, "C": 3}[op]
        p = np.asarray(tokens[i : i + v * 2], dtype="f").reshape(-1, 2)
        i += v * 2
        if op in ("L", "M"):
            pts.append(p[0])
            op = "L"
        else:
            a = pts[-1]
            t = np.linspace(0, 1, 22, dtype="f")[1:, None]
            if op == "C":
                pts.extend(
                    (1 - t) ** 3 * a
                    + 3 * t * (1 - t) ** 2 * p[0]
                    + 3 * t * t * (1 - t) * p[1]
                    + t**3 * p[2]
                )
            else:
                pts.extend((1 - t) ** 2 * a + 2 * t * (1 - t) * p[0] + t * t * p[1])
    return np.asarray(pts, dtype="f")


def mask(n, d, feather=0.65):
    paths = d if isinstance(d, list) else [d]
    out = np.zeros((n, round(n * 9 / 16)), "uint8")
    for item in paths:
        cv.fillPoly(
            out,
            [np.rint((path(item) + 0.5) * (n / ART) - 0.5).astype("i")],
            255,
            cv.LINE_AA,
        )
    if feather > 0:
        out = cv.GaussianBlur(out, (0, 0), feather * n / ART)
    return out


def texture(path, n):
    im = cv.imread(str(path), cv.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    if abs(im.shape[1] / im.shape[0] - 9 / 16) > 0.002:
        raise ValueError("Expected a 9:16 portrait")
    if (n, round(n * 9 / 16)) != im.shape[:2]:
        im = cv.resize(
            im,
            (round(n * 9 / 16), n),
            interpolation=cv.INTER_AREA if n < im.shape[0] else cv.INTER_CUBIC,
        )
    return cv.cvtColor(im, cv.COLOR_BGR2RGB)


def pigment(a, b, alpha):
    """Blend paint channels in texture coordinates, never screen-space keyframes."""
    return cv.blendLinear(a, b, 1 - alpha, alpha)


@njit(cache=True, fastmath=True)
def _draw_grid(dst, depth, pos, cols, attr, tex, shade, alpha, kind):
    # Coordinates at pixel centers. Two adjacent triangles share exactly the same
    # edge functions. The z-buffer handles crossed layers and self-occlusion.
    H, W = depth.shape
    texH = tex.shape[0]
    texW = tex.shape[1]
    total = len(pos)
    for cell in range(total - cols - 1):
        if (cell + 1) % cols == 0:
            continue
        for side in range(2):
            if side == 0:
                ia = cell
                ib = cell + 1
                ic = cell + cols
            else:
                ia = cell + 1 + cols
                ib = cell + cols
                ic = cell + 1
            x0 = pos[ia, 0]
            y0 = pos[ia, 1]
            z0 = pos[ia, 2]
            x1 = pos[ib, 0]
            y1 = pos[ib, 1]
            z1 = pos[ib, 2]
            x2 = pos[ic, 0]
            y2 = pos[ic, 1]
            z2 = pos[ic, 2]
            lo = max(0, math.ceil(min(x0, x1, x2)))
            hi = min(W - 1, math.floor(max(x0, x1, x2)))
            top = max(0, math.ceil(min(y0, y1, y2)))
            btm = min(H - 1, math.floor(max(y0, y1, y2)))
            if hi < lo or btm < top:
                continue
            dx1 = x1 - x0
            dy1 = y1 - y0
            dx2 = x2 - x0
            dy2 = y2 - y0
            det = dx1 * dy2 - dy1 * dx2
            if abs(det) < 1e-6:
                continue
            inv = f32(1.0) / det
            ux = dy2 * inv
            uy = -dx2 * inv
            vx = -dy1 * inv
            vy = dx1 * inv
            for j in range(top, btm + 1):
                for i in range(lo, hi + 1):
                    xp = f32(i) - x0
                    yp = f32(j) - y0
                    b = xp * ux + yp * uy
                    if b < -1.0e-5:
                        continue
                    c = xp * vx + yp * vy
                    a = f32(1) - b - c
                    if c < -1.0e-5 or a < -1.0e-5:
                        continue
                    z = a * z0 + b * z1 + c * z2
                    if z < depth[j, i] - 0.0005:
                        continue
                    opacity = alpha
                    if kind == 0:
                        tx = a * attr[ia, 0] + b * attr[ib, 0] + c * attr[ic, 0]
                        ty = a * attr[ia, 1] + b * attr[ib, 1] + c * attr[ic, 1]
                        px = max(0, min(texW - 2, int(tx)))
                        py = max(0, min(texH - 2, int(ty)))
                        fx = min(f32(1.0), max(f32(0.0), tx - px))
                        fy = min(f32(1.0), max(f32(0.0), ty - py))
                        aa = f32((1 - fx) * (1 - fy))
                        ab = f32(fx * (1 - fy))
                        ac = f32((1 - fx) * fy)
                        ad = f32(fx * fy)
                        opacity *= (
                            aa * tex[py, px, 3]
                            + ab * tex[py, px + 1, 3]
                            + ac * tex[py + 1, px, 3]
                            + ad * tex[py + 1, px + 1, 3]
                        ) / 255.0
                        if opacity < 0.003:
                            continue
                        for ch in range(3):
                            rgb = (
                                aa * tex[py, px, ch]
                                + ab * tex[py, px + 1, ch]
                                + ac * tex[py + 1, px, ch]
                                + ad * tex[py + 1, px + 1, ch]
                            )
                            k = (
                                a * shade[ia, ch]
                                + b * shade[ib, ch]
                                + c * shade[ic, ch]
                            )
                            lit = rgb * k + (
                                a * shade[ia, ch + 3]
                                + b * shade[ib, ch + 3]
                                + c * shade[ic, ch + 3]
                            )
                            dst[j, i, ch] += opacity * (lit - dst[j, i, ch])
                    else:
                        opacity *= a * attr[ia, 3] + b * attr[ib, 3] + c * attr[ic, 3]
                        if opacity < 0.003:
                            continue
                        for ch in range(3):
                            lit = a * attr[ia, ch] + b * attr[ib, ch] + c * attr[ic, ch]
                            if kind == 2:
                                dst[j, i, ch] += lit * opacity
                            else:
                                dst[j, i, ch] += opacity * (lit - dst[j, i, ch])
                    if opacity > 0.42 and kind != 2:
                        depth[j, i] = z


class Relief:
    """Hand-modelled surface with a projected pigment map and per-vertex light."""

    def __init__(self, data, depths, matte=None, step=10.0, name=""):
        self.name = name
        n = data.shape[0]
        k = n / ART
        if matte is None:
            matte = np.full(data.shape[:2], 255, dtype="uint8")
        if isinstance(matte, (str, list)):
            matte = mask(n, matte)
        x, y, w, h = cv.boundingRect(matte)
        x = max(0, x - 3)
        y = max(0, y - 3)
        w = min(data.shape[1] - x, w + 6)
        h = min(n - y, h + 6)
        self.tex = np.empty((h, w, 4), "uint8")
        self.tex[:, :, :3] = data[y : y + h, x : x + w]
        self.tex[:, :, 3] = matte[y : y + h, x : x + w]
        self.off = (x, y)
        self.k = k
        cols = self.cols = int(max(3, math.ceil(w / (k * step)) + 1))
        rows = self.rows = int(max(3, math.ceil(h / (k * step)) + 1))
        self.uv = uv_grid(cols, rows) * V((w - 1) / (cols - 1), (h - 1) / (rows - 1))
        xy = (self.uv + V(x + 0.5, y + 0.5)) / k - 0.5
        xx, yy = xy.T
        z = depths(xx, yy) if callable(depths) else np.full_like(xx, depths)
        self.rest = np.column_stack((xx, yy, z)).astype("f")
        self.shade = np.zeros((len(xy), 6), "f")
        self.shade[:, :3] = 1.0

    def field(self, x, y, w, h):
        i, j = self.off
        box = np.rint(np.array([x, y, x + w, y + h]) * self.k).astype(int)
        return self.tex[box[1] - j : box[3] - j, box[0] - i : box[2] - i, :3]


class Stage:
    blank = np.zeros((2, 2, 4), dtype="uint8")
    blanklit = np.zeros((1, 6), dtype="f")

    def __init__(self, n, zoom=1.0, pan=(0.0, 0.0), angles=(0.0, 0.0, 0.0)):
        self.n = n
        self.width = round(9 * n / 16)
        self.scale = n / ART * zoom
        self.rot = rot(*angles)
        self.pivot = V(CX, HALF, 0)
        self.offset = V(
            (CX + pan[0]) * n / ART - 0.5, (HALF + pan[1]) * n / ART - 0.5, 0.0
        )
        self.transform = V(self.scale, self.scale, 1.0)[:, None] * self.rot
        self.frame = np.zeros((n, self.width, 3), "f")
        self.depth = np.full((n, self.width), -1.0e5, "f")

    def project(self, xyz):
        return (xyz - self.pivot) @ self.transform.T + self.offset

    def paint(self, layer, xyz=None, opacity=1.0):
        if hasattr(layer, "stage_rest"):
            p = self.project(layer.stage_rest)
            p[:, 2] += layer.rest[:, 2] - layer.stage_rest[:, 2]
        else:
            p = self.project(layer.rest if xyz is None else xyz)
        _draw_grid(
            self.frame,
            self.depth,
            p,
            layer.cols,
            layer.uv,
            layer.tex,
            layer.shade,
            f32(opacity),
            0,
        )

    def mesh(self, xyz, rgba, opacity=1.0, additive=False):
        if opacity <= 0.002:
            return
        p = self.project(np.asarray(xyz, dtype="f").reshape(-1, 3))
        attr = np.ascontiguousarray(rgba, dtype="f").reshape(-1, 4)
        _draw_grid(
            self.frame,
            self.depth,
            p,
            xyz.shape[1],
            attr,
            self.blank,
            self.blanklit,
            f32(opacity),
            2 if additive else 1,
        )


def radial(x, y, cx, cy, rx, ry):
    return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))


def dome(x, y, cx, cy, rx, ry):
    return np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2, 0, 1))


def hue(h):
    """Continuous, ordered spectral palette, h in turns."""
    t = np.asarray(h, dtype="f")[..., None]
    return (0.5 + 0.5 * np.cos(TAU * (t + V(0.0, -0.333333, 0.333333)))) ** 1.5


def rgb_alpha(rgb, alpha=1.0):
    a = np.asarray(rgb, dtype="f")
    dst = np.empty((*a.shape[:-1], 4), "f")
    dst[..., :3] = a
    dst[..., 3] = alpha
    return dst
