"""Hinged, swept wings and a suspended ponytail. Surface paint is replayed from ellipse tables."""

import cv2 as cv
import numpy as np

from stage import V, sin, uv_grid


class Skin:
    def __init__(self, path, cols, rows):
        im = cv.imread(str(path), cv.IMREAD_UNCHANGED)
        if im is None or im.shape[2] != 4:
            raise ValueError(f"Expected a transparent material {path.name}")
        self.tex = cv.cvtColor(im, cv.COLOR_BGRA2RGBA)
        self.cols = cols
        self.rows = rows
        self.st = uv_grid(cols, rows) / V(cols - 1, rows - 1)
        self.uv = self.st * V(im.shape[1] - 1, im.shape[0] - 1)
        self.shade = np.zeros((len(self.st), 6), dtype="f")
        self.shade[:, :3] = 1


class Flight:
    """Surface parameterized in a shoulder / carpal / primary-feather frame."""

    def __init__(self, plates):
        self.skin = Skin(plates / "wing.png", 76, 79)
        u, v = self.skin.st.T
        self.x = x = (u * 1189 - 76) * 0.695
        self.y = y = (v * 1323 - 1084) * 0.695
        self.reach = r = np.clip((0.60 * x - 0.40 * y) / 710, 0, 1)
        self.bend = w = np.clip((r - 0.19) / 0.59, 0, 1)
        self.bend = w * w * (3 - 2 * w)
        # Radial vanes have different load according to their angle to the leading edge.
        self.ray = np.arctan2(y - 25, x + 40)
        self.camber = np.maximum(0, 1 - ((self.ray + 0.31) / 0.99) ** 2) * r
        self.row = np.sin(self.ray * 42 + 2.3 * r) * r**2

    def draw(self, stage, cue, sign, root):
        s = self.skin
        a = cue.phase
        fan = cue.wing(0.03 + 0.035 * sign)
        delayed = cue.wing(0.46 + 0.045 * sign)
        follow = self.bend
        opening = fan + 0.33 * (delayed - fan) * follow
        angle = (
            1.61
            - 1.922 * opening
            + (0.066 + 0.065 * fan) * sin(4 * a - 0.28 + sign * 0.23)
            + 0.048 * sin(2 * a + sign * 0.76)
            + sign * 0.045 * cue.ribs
        )
        angle += follow * (
            0.22 * (1 - opening)
            + 0.094 * np.sin(5 * a - 4 * self.reach + sign * 0.49)
            + 0.021 * self.row
        )
        # Local rotations about the elbow fold the primaries into the wing.
        x, y = self.x, self.y
        bent = follow * (
            0.17 * (1 - opening) + 0.037 * np.sin(6 * a - 6 * self.reach + sign * 0.32)
        )
        c, sn = np.cos(bent), np.sin(bent)
        u = 194 + (x - 194) * c - (y + 121) * sn
        v = -121 + (x - 194) * sn + (y + 121) * c
        local_x = u * np.cos(angle) - v * np.sin(angle)
        local_y = u * np.sin(angle) + v * np.cos(angle)
        fold = (
            1.352
            - 0.825 * opening
            + 0.05 * sin(3 * a + sign * 0.34)
            + 0.12 * self.camber
        )
        arch = (
            33 * self.camber
            + 14 * self.row
            + 13 * np.sin(4 * a - 3 * self.reach) * self.reach
        )
        world_x = sign * (local_x * np.cos(fold) + arch * np.sin(fold))
        z = -local_x * np.sin(fold) + arch * np.cos(fold)
        pos = np.column_stack((world_x, local_y, np.minimum(z, 67))) + root
        # A band of reflected light travels from the shoulder to the tips of the vanes.
        spec = np.exp(-(((self.reach - (cue.b - 15.92) / 1.8) / 0.145) ** 2))
        ripple = (
            0.5 + 0.5 * np.cos(self.reach * 15 - 6 * a + 1.6 * self.ray + sign * 0.6)
        ) ** 5
        level = (
            0.455
            + 0.475 * opening
            + 0.044 * cue.beat
            + 0.07 * ripple
            + 0.18 * spec
            + 0.075 * cue.dawn
        )
        s.shade[:, :3] = level[:, None] * V(1.03, 0.955, 0.92)
        s.shade[:, 3:] = (
            (1 - opening)[:, None] * V(6, 0, 25)
            + (spec + 0.20 * cue.wave)[:, None] * V(68, 79, 58)
            + ripple[:, None] * V(8, 6, 2)
        )
        stage.paint(s, pos.astype("f", copy=False))


class Ponytail:
    def __init__(self, plates):
        self.skin = Skin(plates / "tail.png", 66, 111)
        u, v = self.skin.st.T
        self.f = f = np.clip((v - 0.069) / 0.931, 0, 1)
        self.x = (u * 941 - 761) * 0.635
        self.y = (v * 1672 - 127) * 0.723
        self.bands = np.sin(7.6 * u + 5.8 * v)
        self.depth = (np.cos(u * 10.6 + f * 5.2) * 0.75 + 0.25 * np.sin(f * 13)) * 35

    def draw(self, stage, cue, root):
        a = cue.phase
        f = self.f
        # Traveling bend from the hair tie; light tips have a slower settling time.
        gust = np.exp(-(((cue.b - 16.4 - f * 1.8) / 1.5) ** 2))
        theta = (0.007 + 0.038 * cue.ribs) * np.exp(-f * 3) + f * (
            0.078 * np.sin(4 * a - 4.2 * f + 0.2)
            + 0.078 * np.sin(2 * a - 2.8 * f + 0.75)
            + 0.046 * np.sin(6 * a - 7 * f + self.bands * 0.24)
            + 0.168 * gust
        )
        dx = self.x * (1 - 0.14 * f + 0.048 * self.bands * f) + f * (45 + 18 * cue.hip)
        dy = self.y - 32 * gust * f
        x = np.cos(theta) * dx - np.sin(theta) * dy
        y = np.sin(theta) * dx + np.cos(theta) * dy
        z = self.depth + f * (40 * np.sin(a * 3 - 7 * f) - 18) + 9 * self.bands
        xyz = np.column_stack((x, y, z)).astype("f", copy=False) + root
        # The back locks are shadowed by the skull and rim-lit by the wings.
        weight = 0.86 + 0.048 * np.cos(9 * f - a * 4 + 2 * self.bands) + 0.11 * cue.open
        self.skin.shade[:, :3] = weight[:, None] * V(1, 0.976, 1.04)
        self.skin.shade[:, 3:] = V(6, 2, 9) + gust[:, None] * V(20, 18, 7)
        stage.paint(self.skin, xyz)
