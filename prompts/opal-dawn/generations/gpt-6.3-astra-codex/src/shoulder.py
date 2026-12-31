"""Right shoulder. The painted arm ends at the joint, exposing a posed rib surface."""

import cv2 as cv
import numpy as np

from pose import ease
from stage import V, radial, smooth


def extension(hand):
    v = hand.elbow - hand.shoulder
    return smooth(0.77, -0.185, float(v[1]) / np.linalg.norm(v))


def mantle(upper, distance, hand):
    """A deltoid bunches over the upper humerus as the arm turns up and forward."""
    t = extension(hand)
    factor = ease(63, 304, distance)
    upper += (factor * t)[:, None, None] * V(0.0, -15, 0.85)


def fill_light(tone, normals, hand, cue, distance, count):
    """Use a broad fill from the gold fans on the foreshortened arm."""
    lift = extension(hand)
    if not lift:
        return
    limb = hand.elbow - hand.shoulder
    lower = V(limb[1], -limb[0], 0)
    lower /= np.linalg.norm(lower)
    k = count * len(distance)
    n = normals[-k:]
    y = n @ lower
    level = ease(-0.88, 0.99, y)
    target = V(255, 217, 201) - level[:, None] * V(28, 69, 71)
    target -= (ease(0.54, 1.0, y) ** 2)[:, None] * V(38, 33, 25)
    target += (ease(0.60, 1.0, -y) ** 3)[:, None] * V(7, 26, 36)
    target *= 0.994 - 0.082 * cue.tuck + 0.016 * cue.dawn + 0.075 * cue.flash
    weight = lift * 0.79 * np.repeat(ease(-13, 54, distance), count)
    tone[-k:] += weight[:, None] * (target - tone[-k:])


def join(amount, depth, ids, overlap, scale):
    """Keep the original shoulder's light on its upper plane and fade under the joint."""
    chest = cv.distanceTransform(np.uint8(depth > -73), cv.DIST_L2, 5)[overlap] / scale
    shaft = cv.distanceTransform(np.uint8(ids == -1), cv.DIST_L2, 5)[overlap] / scale
    # The inside edge of the mesh vanishes into the receiving surface.
    base = ease(0.0, 0.97, amount[:, 0])
    a = ease(1.45, 23.0, chest)
    b = ease(0.1, 13.0, shaft)
    frac = base + (1 - base) * ease(0, 0.12, amount[:, 0]) * (1 - b)
    lip = (
        ease(4.1, 0.65, shaft) * ease(0.78, 2.54, chest) * ease(0.0, 0.15, amount[:, 0])
    )
    return (frac * a + (1.0 - frac * a) * lip)[:, None]


class Axilla:
    def __init__(self, body):
        # This region of the source study contains part of an arm and a long painted
        # crease. Replace them with the unobstructed flank and a pose-dependent fold.
        l, t, w, h = 280, 487, 139, 218
        tex = self.patch = body.field(l, t, w, h)
        y, x = np.indices(tex.shape[:2], dtype="f")
        x = l + (x + 0.5) / body.k - 0.5
        y = t + (y + 0.5) / body.k - 0.5
        self.x, self.y = x, y
        self.src = tex.copy().astype("f")
        border = np.interp(
            y,
            [490, 540, 570, 595, 624, 655, 687, 705],
            [380, 397, 404, 395, 377, 372, 362, 357],
        ).astype("f")
        self.mix = (
            ease(493, 524, y) * ease(696, 674, y) * ease(border + 11, border - 5, x)
        )[..., None]
        blush = radial(x, y, 336, 524, 37, 60)
        warm = radial(x, y, 323, 632, 33, 80)
        self.field = (
            V(240, 182, 167)
            + blush[..., None] * V(8, 13, 16)
            - warm[..., None] * V(17, 28, 27)
        )
        px, py, _ = body.rest.T
        self.side = ease(391, 335, px) * radial(px, py, 328, 571, 61, 42)
        self.crown = radial(px, py, 346, 451, 56, 34)
        self.clavicle = radial(px, py, 407, 478, 37, 53)
        # Follow the new side silhouette all the way down to the existing rim.
        alpha = body.tex[..., 3]
        line = np.argmax(alpha > 127, axis=1)
        iy = np.rint((y[:, 0] + 0.5) * body.k - 0.5 - body.off[1]).astype("i")
        edge = (line[iy] + body.off[0] + 0.5) / body.k - 0.5
        edge = cv.GaussianBlur(edge.astype("f")[:, None], (1, 23), 4).ravel()
        self.d = x - edge[:, None]
        self.rib = np.column_stack((edge, y[:, 0]))
        coord = (self.rib + 0.5) * body.k - 0.5 - V(*body.off)
        grid = coord / body.uv[-1] * V(body.cols - 1, body.rows - 1)
        # Same two triangles per cell as the body rasterizer. Interpolating
        # barycentrically avoids rounding the crease to a texture sample.
        ix, iy = grid.astype("i").T
        u, v = (grid - np.floor(grid)).T
        a = ix + iy * body.cols
        other = u + v > 1
        w = np.where(other, 1 - u, u)
        q = np.where(other, 1 - v, v)
        self.links = np.column_stack(
            (
                a + other * (body.cols + 1),
                np.where(other, a + body.cols, a + 1),
                np.where(other, a + 1, a + body.cols),
            )
        )
        self.weights = np.column_stack((1.0 - w - q, w, q))[:, :, None]
        self.soft = ease(382, 333, px)

    def flank(self, points):
        return (points[self.links] * self.weights).sum(axis=1)

    def attach(self, points, h, lift):
        # Trace the side of the rib cage in the same plane as the arm.
        flank = self.flank(points)[:, :2]
        origin = h.shoulder[:2] - V(0, 15 * lift)
        axis = h.elbow[:2] - origin
        projected = np.linalg.norm(axis)
        axis /= projected
        inward = V(axis[1], -axis[0])
        relative = flank - origin
        # Radius interpolated between the shoulder cap and mid-biceps.
        along = np.clip((relative @ axis) * 318.0 / projected, 0, 218)
        width = 53.65 - 0.056 * along
        gap = relative @ inward - width
        hits = np.flatnonzero((gap[:-1] <= 0) & (gap[1:] > 0))
        if not len(hits):
            raise ValueError("Upper arm misses the right side of the ribcage")
        k = int(hits[-1])
        f = gap[k] / (gap[k] - gap[k + 1])
        return k, f

    def pose(self, body, points, pose):
        lift = extension(pose.right_arm)
        points[:, 0] -= self.side * (6 + 14 * lift)
        points[:, 1] += (self.crown * 14 - self.clavicle * 7 - self.side * 13) * lift
        points[:, 2] += self.side * (2 + 7 * lift)
        x, y = self.x, self.y
        # The anterior fold shortens as the arm lifts and the arm-side insertion
        # travels up and outwards. Its short branch faces the pectoral muscle.
        k, f = self.attach(points, pose.right_arm, lift)
        root = self.rib[k] + f * (self.rib[k + 1] - self.rib[k])
        web = (
            self.soft
            * ease(root[1] + 17, root[1] - 9, body.rest[:, 1])
            * ease(root[1] - 48, root[1] - 11, body.rest[:, 1])
        )
        points[:, 0] -= (6.9 - 2.1 * lift) * web
        self.root = root
        edges = (points[self.links[k : k + 2]] * self.weights[k : k + 2]).sum(axis=1)
        self.world = edges[0] + f * (edges[1] - edges[0])
        start = root + V(-4, 1.0)
        end = V(393, 538) + lift * V(-12, 7)
        vx, vy = end - start
        length = np.hypot(vx, vy)
        u = ((x - start[0]) * vx + (y - start[1]) * vy) / (length * length)
        delta = ((x - start[0]) * (-vy) + (y - start[1]) * vx) / length
        bend = 4 * u * (1 - u)
        z = delta - (2.1 + 4.85 * lift) * bend + (5.2 - 2.2 * lift) * bend * (u - 0.5)
        central = ease(-0.02, 0.42, u) * ease(1.01, 0.60, u)
        opacity = ease(-0.24, 0.22, u) * ease(1.08, 0.64, u)
        flush = np.exp(-(((z - 3) / 19.0) ** 2)) * opacity
        shade = np.exp(-(((z - 3.9) / 7.5) ** 2)) * (0.33 * opacity + 0.69 * central)
        ink = np.exp(-((z / (0.56 + 0.52 * central)) ** 2)) * central
        base = self.field - (
            flush[..., None] * V(27, 40, 38)
            + shade[..., None] * V(34, 41, 37)
            + ink[..., None] * V(56, 50, 44)
        ) * (1.0 - 0.24 * lift)
        # A soft return at the head of the fold picks up the light on the chest.
        slip = z - 20.0 * (u - 0.49)
        secondary = ease(0.46, 0.62, u) * ease(0.87, 0.67, u)
        line = np.exp(-((slip / 1.25) ** 2)) * secondary
        valley = np.exp(-(((slip - 3.0) / 6.7) ** 2)) * secondary
        base -= (
            line[..., None] * V(30, 34, 29) + valley[..., None] * V(13, 20, 16)
        ) * (1 - 0.27 * lift)
        light = ease(1.8, 5.0, self.d) * ease(9.8, 4.4, self.d) * ease(546, 643, y)
        base += light[..., None] * V(22, 38, 47)
        base -= ease(2.1, 0.4, self.d)[..., None] * V(61, 67, 51)
        self.patch[:] = np.clip(self.src + (base - self.src) * self.mix, 0, 255).astype(
            "uint8"
        )
