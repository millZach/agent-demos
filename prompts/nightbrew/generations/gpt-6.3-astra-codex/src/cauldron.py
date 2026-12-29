"""Animated liquid free surface over a circular bowl and a lathed walnut stirring pestle."""

import numpy as np
from matter import metal, surface_of_revolution, unit
from stage import TAU, V, cos, gate, hue, rgb_alpha, sin

C = V(624, 782, 444)
SIGHT = V(0.0, 0.251, 0.968)
UP = V(0.0, -0.968, 0.251)
RIGHT = V(1.0, 0.0, 0.0)


def spoon(c):
    # The lower and upper ends orbit with a phase lag. A small outward lean
    # keeps the handle following a wider circle than the submerged tip.
    a = c.spin + 0.32
    r = 88 + 12 * sin(c.bar) + 9 * c.charge
    x = r * sin(a)
    z = r * cos(a)
    p = C + RIGHT * x + SIGHT * z
    tilt = V(0.315 * sin(a - 0.32), 0.0, 0.32 * cos(a - 0.32))
    h = 1 - 0.59 * c.gather - 0.28 * c.trip + 0.057 * sin(2 * c.bar) + 0.24 * c.recoil
    return p, x, z, unit(UP + tilt), h


def paddle(st, c):
    p, _x, _z, d, h = spoon(c)
    # A smooth blackened walnut knob, two electrum bands and a teal cabochon.
    profile = [
        (-46, 7),
        (-35, 15),
        (-15, 16),
        (0, 16),
        (30, 15.5),
        (72, 14.1),
        (102, 15.6),
        (114, 17.8),
        (115, 20.7),
        (118, 21),
        (120, 18.1),
        (123, 18.5),
        (125, 22.2),
        (128, 22.7),
        (129.5, 19.4),
        (134, 21),
        (139, 24),
        (146, 28),
        (154, 31.9),
        (163, 33.6),
        (171, 33.0),
        (180, 29),
        (187, 23),
        (191, 15),
        (192, 13),
        (193, 12.7),
        (195, 12.5),
        (195.2, 10.3),
        (196, 9.7),
        (199, 7.4),
        (201, 3),
        (201.2, 0.1),
    ]
    # Vertical change is displacement in the fluid, never scaling the paddle.
    foot = p + d * ((h - 1) * 147)
    xyz, n, y, theta = surface_of_revolution(foot, d, profile, 96)
    ink = metal(n, "wood", c.tint * (11 + 32 * c.infuse))
    fiber = np.sin(27 * theta + 0.016 * y + np.sin(0.05 * y + 7 * theta) * 0.91 + 0.51 * sin(c.bar))
    ink += V(6.8, 4.7, 3.9) * fiber[..., None]
    ink += V(12, 4, 0) * (np.maximum(0.0, np.cos(7 * theta + y * 0.053)) ** 4)[..., None]
    brass = metal(n, "gold", c.tint * 25)
    inlay = metal(n, "teal") + V(11, 57, 63)
    ring = ((y >= 115) & (y < 120)) | ((y >= 125) & (y < 129.5)) | ((y >= 192) & (y < 196))
    ink = np.where(ring[..., None], brass, ink)
    ink = np.where((y >= 196)[..., None], inlay, ink)
    # A tiny diamond inlaid into the turning handle.
    diamond = np.abs(y - 163) / 15 + np.abs(np.sin(3 * theta + c.loop * 3)) / 0.83
    ink = np.where((diamond < 1.0)[..., None], brass, ink)
    ink = np.where((diamond < 0.53)[..., None], inlay, ink)
    st.mesh(xyz, rgb_alpha(ink))


class Whirlpool:
    def __init__(self, n):
        nr, na = (86, 246) if n < 1000 else (136, 412)
        self.radius = np.linspace(0.0001, 1, nr, dtype="f")[:, None]
        self.angle = np.linspace(0, TAU, na + 1, dtype="f")[None, :]
        self.x = 223.5 * self.radius * np.cos(self.angle)
        self.z = 224.0 * self.radius * np.sin(self.angle)

    def play(self, st, c):
        r, a = self.radius, self.angle
        x, z = self.x, self.z
        t = c.t
        _, px, pz, _, _ = spoon(c)
        spin = c.spin
        flow = a + spin - 1.25
        # The lag of the spiral increases toward the wall. Flow travels with
        # the stirring instrument and phase-matches again at the last frame.
        spiral = flow - 5.8 * r + 0.245 * np.sin(3 * flow + 4.2 * r - c.loop * 3.0)
        crest = 3.0 * spiral + 0.8 * np.sin(2 * spiral + r * 8.5) + 0.18 * np.sin(8 * flow - 13 * r)
        waves = (
            0.52 * np.sin(crest)
            + 0.33 * np.sin(5 * spiral - 8 * r + 3 * c.loop)
            + 0.15 * np.cos(7 * flow - 37 * r)
        )
        d = np.hypot(x - px, z - pz)
        pour = gate(t, 3.68, 4.08, 5.91, 6.68)
        d2 = np.hypot(x - 102, z - 11)
        # A pressure dip at center, a raised bow wave, and intersecting circles
        # emitted where the falling stream strikes the surface.
        shore = np.clip((1 - r) * 9.0, 0, 1)
        elevation = shore * (
            waves * (7.0 + 7 * c.charge + 6 * c.trip) * np.minimum(1.0, r * 4)
            - (17 + 36 * c.gather) * np.exp(-12 * r * r)
            + 12 * np.exp(-(((d - 19) * 0.078) ** 2))
            + np.cos(d * 0.17 - c.bar * 3) * 4 * np.exp(-d * 0.013)
            + pour
            * (
                7.4 * np.sin(d2 * 0.20 - 19 * t) * np.exp(-d2 * 0.011)
                + 18 * np.exp(-(((d2 - 29) * 0.08) ** 2))
            )
        )
        elevation += 3.0 * np.sin(2 * flow + 20 * r) * r**6 + 1.8 * cos(c.bar * 4)
        elevation += c.impact * (36 * waves + 27) * shore + c.trip * 6 * shore
        elevation -= c.collapse * 17 * (1 - r * r)
        xyz = C + x[..., None] * RIGHT + z[..., None] * SIGHT + elevation[..., None] * UP
        # Surface normals drive changing specular reflections, including the
        # ring from the cold glass and the warm point source over the cauldron.
        dr, dtheta = np.gradient(xyz, axis=(0, 1))
        norm = unit(np.cross(dr, dtheta))
        glint = np.maximum(0.0, norm @ V(-0.33, -0.80, 0.50))
        glint2 = np.maximum(0.0, norm @ V(0.56, -0.76, 0.325))
        caustic = np.sin(crest * 2.0 + 1.7 * waves - 0.57 * r + np.sin(3 * flow + 11 * r))
        glitter = np.maximum(0.0, caustic) ** 14
        schlieren = 0.45 + 0.22 * np.sin(crest) + 0.13 * np.sin(crest * 3.0 + 3.4 * r - np.sin(a) * 0.3)
        # Cyclic marble colors spreading from the point of impact.
        m = c.infuse
        front = np.clip((t - 3.85) * 0.87 - (1 - r) * 0.5 + 0.12 * np.sin(crest), 0, 1)
        chroma = hue(
            0.858
            + 0.095 * waves
            + 0.045 * np.cos(3 * spiral)
            - 0.127 * (t - 5.15)
            + c.trip * (0.72 * r + 0.23 * np.sin(3 * flow + 5 * r) + 0.45 * t)
        )
        dye = (m * front)[..., None]
        cold = V(0.012, 0.887, 1.0) + V(0.028, 0.08, 0.0) * np.cos(2 * flow + 5 * r)[..., None]
        primary = cold * (1 - dye) + dye * (chroma * 1.04 + 0.025)
        dark = 0.86 - 0.34 * r**3 + 0.17 * waves - 0.29 * np.exp(-(r**2) * 16)
        color = (
            V(0.0, 8.0, 32.0)
            + primary * (205 * dark + 59 * schlieren + 32 * c.pulse + 53 * c.trip)[..., None]
        )
        color += (primary + 0.25) * (18 * glitter + 34 * np.clip(waves, 0, 1) ** 3)[..., None]
        white = (
            0.27 * glint**11
            + 1.34 * glint**87
            + 0.72 * glint2**46
            + 0.22 * glitter**2
            + 0.36 * np.exp(-(((d - 18) / 3.8) ** 2))
            + 0.5 * np.exp(-(((r - 0.972) * 150.0) ** 2))
        )
        # Grazing bright threads in the wake, modulated by finer pigment eddies.
        ridge = (0.5 + 0.5 * np.cos(2 * crest + 1.4 * waves + 0.3 * np.cos(13 * flow + 41 * r))) ** 23
        oil = (0.5 + 0.5 * np.cos(10 * spiral + 28 * r + np.sin(crest) * 2.2)) ** 9
        tap = 0.4 + 0.6 * (0.5 + 0.5 * np.cos(flow * 6 + 4 * r + c.loop * 3))
        color += white[..., None] * V(179, 220, 239)
        color += (tap * ridge + 0.4 * oil)[..., None] * V(136, 158, 145)
        color -= ((1.0 - np.abs(norm[..., 1])) * 0.12)[..., None] * V(61, 115, 80)
        color += np.exp(-(((d2 - 27) / 6) ** 2))[..., None] * V(255, 83, 140) * pour
        color += c.wham * V(137, 95, 99)
        st.mesh(xyz, rgb_alpha(color))
        paddle(st, c)
