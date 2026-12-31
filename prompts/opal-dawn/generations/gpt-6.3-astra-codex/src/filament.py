"""A single moving glint leaves the index, loops, then lands on the other hand.

All curves live in world space. There is no frame feedback or overlay movie.
The same continuous paths can be sampled at any rate, across the cut included.
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline

from cues import BEAT, LENGTH
from light import points, ribbon
from orbit import active, blend, ease, path_at
from stage import TAU, V, cos, gate, sin


class Thread:
    def __init__(self, nails):
        times = np.linspace(0, LENGTH, 1921)
        nails_at = nails(times)
        self.path = CubicSpline(
            times, path_at(times, nails_at), axis=0, bc_type="periodic"
        )
        self.ages = np.linspace(0, 3.92, 228, dtype="f")
        self.ages = self.ages**1.17 / (3.92**0.17)
        self.orbit = np.linspace(0, TAU, 48, dtype="f")
        rng = np.random.default_rng(24041)
        self.seeds = rng.random((46, 4), dtype="f")

    def trace(self, st, c):
        b, a = c.b, c.phase
        ages = self.ages
        t = c.t - ages
        time = np.mod(t, LENGTH) / BEAT
        xyz = self.path(t).astype("f")
        # When the filament is caught, the last loops decay into the nail.
        lit = active(time) * (
            0.36 + 0.64 * (ease(0.9, 2.1, time) * ease(31.47, 29.88, time))
        )
        # Let each drawn arc decay into the wing flash before the next roll.
        weight = (
            (1 - ages / 3.92) ** 1.20
            * lit
            * (1.0 - 0.9 * gate(b, 15.90, 16.62, 20.14, 21.32))
        )
        weight *= 1.0 - ease(15.46, 16.41, time) * ease(20.99, 20.08, time)
        weight *= 1.0 - ease(16.31, 16.91, b) * ease(22.0, 20.02, b) * (ages > 1.2)
        if weight.max() < 0.001:
            return
        arc = TAU * (time * 0.125)
        bias = 0.5 + 0.5 * np.sin(arc - 0.39)
        tone = blend(V(105, 32, 255), V(255, 39, 161), bias)
        pearl = blend(V(187, 144, 255), V(255, 200, 226), bias)
        motion = np.diff(xyz, axis=0, prepend=xyz[:1])
        motion[0] = motion[1]
        tangent = motion[:, :2] / np.maximum(
            0.01, np.linalg.norm(motion[:, :2], axis=1, keepdims=True)
        )
        normal = np.column_stack((-tangent[:, 1], tangent[:, 0], np.zeros_like(ages)))
        # Violet airbrush stroke, a thin filament of pearl, and two fine
        # strands orbiting it. Keep the core legible over pale lavender silk.
        gain = 0.82 + 0.13 * c.beat + 0.19 * c.dawn
        power = weight * gain
        width = 2.9 + 5.2 * power
        ribbon(st, xyz, tone * 0.48, 1.93 * width, power * 0.69, additive=False)
        ribbon(st, xyz, tone, 4.2 * width, power * 0.174)
        ribbon(st, xyz, tone, width, power * 0.58)
        ribbon(st, xyz, pearl, 0.88 + 2.48 * power, power * 0.94)
        for k in (-1, 1):
            cycle = 7.5 * ages + 3 * a - 0.4
            w = (1 - np.exp(-ages * 7)) * (12.1 + 3.5 * np.sin(3 * ages - a * 4))
            p = xyz + k * normal * (w * np.sin(cycle))[:, None]
            p[:, 2] += np.cos(cycle) * w * k
            glow = V(255, 174, 94) if k == -1 else V(175, 72, 255)
            ribbon(st, p, glow, 0.85 + 1.36 * power, power * (0.59 if k < 0 else 0.81))
            ribbon(st, p, glow, 4 + 4.3 * power, power * 0.092)
        # Glints peel away at different velocities along the moving trail.
        age, alpha, distance, rotation = self.seeds.T
        life = (age + 4 * c.phase / TAU) % 1.0
        ids = np.minimum(len(ages) - 1, (life * (len(ages) - 1)).astype(int))
        motes = xyz[ids].copy()
        motes += normal[ids] * ((distance - 0.5) * np.sqrt(life) * 101)[:, None]
        motes[:, 1] -= life**2 * 44
        dust = (
            power[ids]
            * np.sin(np.pi * life) ** 0.8
            * (0.42 + 0.55 * np.cos(a * 6 + rotation * TAU) ** 2)
        )
        points(st, motes, pearl[ids] * dust[:, None], 1.26 + 2.18 * alpha**2, 1)
        if power[0] > 0.001:
            self.jewel(st, c, xyz[0], tone[0], float(power[0]))

    def jewel(self, st, c, center, tone, gain):
        # A faceted, turning point of focus small enough to rest on a nail.
        pulse = 0.92 + 0.13 * c.beat + 0.55 * c.tuck
        a = c.phase
        size = (0.67 + 0.38 * gain) * pulse
        power = np.sqrt(gain)
        front = center + V(0, 0, 4)
        points(
            st,
            [front, front, front],
            np.stack([tone * 0.26, tone * 0.58, V(214, 214, 255)]) * power,
            V(47.0, 19.0, 8.2) * size,
            2,
        )
        turn = self.orbit
        # The pearl has an amethyst edge on both pale silk and dark sky.
        # Its central white point remains visible through the crossing.
        axis = turn + 3 * a
        radius = size * (11.5 + 1.9 * np.cos(4 * axis - 8 * a))
        rim = (
            np.column_stack(
                [radius * np.cos(turn), radius * np.sin(turn), np.full_like(turn, 1.0)]
            )
            + front
        )
        ribbon(st, rim, V(86, 25, 142), 2.6, min(1.0, 0.94 * power), additive=False)
        ribbon(st, rim, V(237, 146, 236), 1.02, 0.71 * power)
        for k in (-1, 1):
            angle = 5 * a + 0.88 * k
            u = 20.8 * size * np.cos(turn)
            v = (7.8 + 1.7 * cos(6 * a)) * size * np.sin(turn)
            pos = (
                np.column_stack(
                    (
                        cos(angle) * u - sin(angle) * v,
                        sin(angle) * u + cos(angle) * v,
                        6 * np.sin(turn),
                    )
                )
                + front
            )
            ribbon(
                st,
                pos,
                V(246, 183, 123) if k < 0 else V(244, 230, 255),
                1.61,
                gain * 0.82,
            )
        points(st, front, V(245, 233, 255) * power, 5.15 * size, 1)
        points(st, front + V(0, -0.9, 3), V(227, 235, 254) * power, 2.72 * size, 0)
