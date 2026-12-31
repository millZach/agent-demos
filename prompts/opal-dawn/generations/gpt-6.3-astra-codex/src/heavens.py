"""Celestial pool, distant prisms, orbit reflections, and gold dust at the wingbeat."""

import cv2 as cv
import numpy as np

from light import gold_ring, points
from stage import CX, HALF, TAU, Relief, V, cos, sin, smooth


class Pool:
    def __init__(self, path):
        im = cv.imread(str(path / "pool.png"))
        if im is None:
            raise FileNotFoundError("Missing pool pigment")
        self.dome = Relief(cv.cvtColor(im, cv.COLOR_BGR2RGB), -2200, step=12)
        x, y, _ = self.dome.rest.T
        self.stars = np.exp(-(((y - 90) / 253) ** 2))
        self.haze = np.exp(-(((y - 1090) / 233) ** 2))
        self.ripples = np.clip((y - 1341) / 64, 0, 1)
        self.cover = (1 - 0.155 * ((x - CX) / CX) ** 2) * (
            1 - 0.068 * ((y - HALF) / HALF) ** 2
        )
        rng = np.random.default_rng(78231)
        self.sparks = rng.uniform(0, 1, (309, 6)).astype("f")
        self.fall = rng.uniform(0, 1, (117, 5)).astype("f")
        self.angle = rng.integers(0, 5, len(self.sparks))

    def backdrop(self, st, c):
        a = c.phase
        s = self.dome
        x, y, _z = s.rest.T
        # Position the sky on a distant shell and move it at a fraction of the lens travel.
        xy = s.rest.copy()
        field = (1.063 + 0.11 * (c.zoom - 0.97)) / c.zoom
        xx, yy = x - CX, y - HALF
        moves = 15 * np.cos(0.009 * x + 2 * a) * self.stars
        waves = self.ripples * (
            3 * np.sin(0.17 * y + 8 * a + 0.003 * x)
            + 1.9 * np.cos(0.09 * y - 0.016 * x - 6 * a)
        )
        xy[:, 0] = CX + (xx - 0.79 * c.pan[0] + moves + waves) * field
        xy[:, 1] = HALF + (yy - 0.65 * c.pan[1] + 1.2 * waves + 2 * sin(a * 2)) * field
        xy[:, 2] += 0.00031 * xx**2 + 0.00010 * yy**2
        aurora = 0.5 + 0.49 * np.sin(0.012 * x + 0.005 * y + 3 * a)
        gain = self.cover * (
            0.79 + 0.06 * c.dawn - 0.208 * c.tuck + 0.16 * c.flash - 0.148 * c.spell
        )
        s.shade[:, :3] = gain[:, None] * V(0.95, 0.968, 1.02)
        s.shade[:, 3:] = (
            (self.stars * aurora)[:, None] * V(0, 36, 41)
            + (self.haze * (0.24 + c.flare))[:, None] * V(33, 13, 3)
            + (self.ripples * (0.55 + 0.44 * np.cos(0.2 * y + 5 * a + 0.005 * x)))[
                :, None
            ]
            * V(14, 7, 23)
        )
        st.paint(s, xy)
        mist = 0.66 + (0.18 * c.open + 0.13 * c.beat) - 0.24 * c.spell
        # Orbit parallax. Oblique rings precess at different integer cycle counts.
        gold_ring(
            st,
            (466, 203, -1610),
            (446, 193, 211),
            -0.24 + 0.24 * sin(a),
            3 * a,
            mist,
            1.96,
        )
        gold_ring(
            st,
            (488, 208, -1570),
            (537, 185, 268),
            0.284 - 0.19 * sin(a - 0.6),
            -3 * a + 0.44,
            mist * 0.75,
            1.45,
        )
        gold_ring(
            st,
            (488, 1533, -1720),
            (621, 168, 374),
            0.045 * sin(a * 2),
            3 * a,
            mist,
            2.6,
        )
        gold_ring(
            st,
            (474, 1513, -1670),
            (548, 133, 347),
            -0.073 * cos(a * 2),
            -6 * a,
            mist * 0.67,
            1.6,
        )
        if c.wave > 0.003:
            r = 165 + 760 * smooth(15.88, 19.9, c.b)
            gold_ring(
                st, (465, 600, -1410), (r, r, 63), 0.04, -3 * a, c.wave * 0.74, 5.1
            )
        # A little prismatic depth with light-catching facets and distinct near and far planes.
        for i, (px, py, sz) in enumerate(
            [
                (103, 176, 19),
                (765, 127, 12),
                (823, 423, 22),
                (127, 812, 14),
                (720, 1113, 18),
                (71, 1258, 11),
                (865, 1300, 24),
                (187, 1390, 16),
                (573, 113, 9),
                (347, 931, 10),
                (920, 592, 10),
            ]
        ):
            ang = i * 2.314 + a
            pos = V(
                px + 36 * sin(ang),
                py + 52 * cos(ang * 2) + 14 * cos(ang * 3),
                -1230 + 230 * sin(ang),
            )
            self.prism(
                st,
                pos,
                sz * (1 + 0.09 * sin(2 * ang)),
                a * (2 + i % 3) + i,
                0.81 + 0.19 * cos(ang),
            )
        self.dust(st, c, False)

    def prism(self, st, p, r, ang, amp):
        q = np.linspace(ang, ang + TAU, 7, dtype="f")
        g = np.column_stack((np.sin(q) * r, np.full(7, 0.25 * r), np.cos(q) * r))
        tip = V(0, -2.9 * r, 0)
        bot = V(0, 2.3 * r, 0)
        palette = np.asarray(
            [
                [255, 227, 255],
                [160, 82, 222],
                [235, 162, 255],
                [117, 56, 198],
                [247, 205, 250],
                [155, 108, 246],
            ],
            "f",
        )
        for side, cap in enumerate([tip, bot]):
            # Duplicate edge vertices so the crystal normals remain faceted.
            a = np.repeat(g, 2, axis=0)[1:-1]
            xyz = np.stack([a, np.broadcast_to(cap, a.shape)]) + p
            rgba = np.empty((2, len(a), 4), "f")
            rgba[0, :, :3] = np.repeat(palette, 2, axis=0) * (1 if side else 0.87)
            rgba[1, :, :3] = V(255, 238, 255)
            rgba[:, :, 3] = 0.86 * amp
            st.mesh(xyz, rgba)
        points(
            st,
            [p + tip, p + V(0, 0, r + 3)],
            V(208, 139, 255) * amp,
            [r * 0.29, r * 0.28],
            1,
        )

    def dust(self, st, c, front):
        u, v, q, p, j, h = self.sparks.T
        a = c.phase
        x = CX + (u - 0.5) * 1290 + 31 * np.cos(3 * a + j * TAU)
        y = ((v - c.t / 15) % 1) * 2072 - 200
        z = -1540 + 1960 * q
        keep = (z > 0) if front else (z <= 0)
        keep = keep & ((np.abs(x - 475) > 164) | (y > 515) | (z < 0))
        vel = 0.38 + 0.61 * np.cos(h * TAU + (3 + self.angle) * a) ** 4
        band = 0.55 + 0.5 * c.open + 0.19 * c.beat
        color = (V(115, 43, 160) + (V(238, 166, 73) - V(115, 43, 160)) * j[:, None]) * (
            vel * band
        )[:, None]
        points(
            st,
            np.column_stack((x, y, z))[keep],
            color[keep],
            (1.25 + 2.1 * p**3)[keep],
            1,
        )
        if front and 15.77 < c.b < 25.25:
            u, v, w, f, g = self.fall.T
            t = np.clip((c.b - 15.77 - 0.65 * w) / 8.83, 0, 1)
            power = np.sin(t * np.pi) * np.maximum(0, 1 - t)
            side = (u > 0.5) * 2 - 1
            dx = (45 + 130 * f) + (1070 * g + 219) * (1 - (1 - t) ** 4)
            dy = 600 + 146 * v - 1420 * t * w + 1530 * t**2
            pos = np.column_stack((478 + side * dx, dy, -309 + u * 690))
            points(st, pos, power[:, None] * V(365, 230, 69), 1.5 + 4.2 * f, 1)
