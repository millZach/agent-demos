"""Cyclic movement phrases for Opal Dawn. Seconds are absolute on the stereo score."""

import math

import numpy as np
from scipy.interpolate import CubicSpline

from stage import TAU, bump, sin, smooth

LENGTH = 15.0
BEAT = LENGTH / 32.0
OPEN = 16 * BEAT


def curve(points):
    """Seamless spline, including matched velocity and acceleration at beat 32."""
    x = np.asarray([k[0] for k in points] + [32.0], dtype="d")
    y = np.asarray([k[1:] for k in points] + [points[0][1:]], dtype="d")
    return CubicSpline(x, y, axis=0, bc_type="periodic")


# Exposure of the gold fans, torso tuck, camera magnification and elevation.
# The downbeat initiates the fan; the primaries trail the shoulder and wrist.
FANS = curve(
    [
        (0, 0.29, 0, 0.971, 33),
        (3.8, 0.42, 0.01, 0.987, 32),
        (7, 0.21, 0.06, 0.954, 48),
        (10.2, 0.53, 0.05, 0.866, 62),
        (12.6, 0.30, 0.19, 0.923, 47),
        (14.8, 0.064, 0.89, 1.035, 29),
        (15.55, 0.033, 1, 1.046, 28),
        (16, 0.40, 0.55, 0.962, 47),
        (16.85, 0.947, 0.07, 0.820, 55),
        (17.8, 1, 0, 0.805, 52),
        (19.5, 0.89, 0.03, 0.86, 46),
        (21, 0.96, 0, 0.864, 47),
        (23.2, 0.76, 0, 0.903, 48),
        (25.5, 0.88, 0.04, 0.89, 56),
        (28.4, 0.45, 0.10, 0.956, 36),
        (30.5, 0.27, 0.03, 0.967, 30),
    ]
)
# Weight transfer, shoulder counter-turn, lift through the ribs, head angle.
BODY = curve(
    [
        (0, -0.81, 0.70, 0.18, -0.015),
        (2, 0.17, 0.30, -0.12, 0.062),
        (3.75, 1, -0.80, 0.37, 0.19),
        (5.9, 0.07, -0.36, -0.03, 0.135),
        (7.85, -0.95, 0.89, 0.37, 0.012),
        (10.1, 0.04, 0.08, 0.94, 0.061),
        (11.8, 0.88, -0.84, 0.55, 0.195),
        (13.68, -0.11, -0.27, 0.04, 0.09),
        (15.45, -0.63, 0.35, -0.56, 0.065),
        (16.6, -0.20, 0.29, 0.58, 0.045),
        (18, 0.71, -0.44, 0.90, 0.14),
        (19.75, 1, -0.9, 0.22, 0.21),
        (21.8, 0.04, -0.21, 0.07, 0.10),
        (23.7, -0.98, 0.71, 0.44, -0.02),
        (25.65, -0.15, 0.49, 0.04, 0.017),
        (27.65, 0.94, -0.7, 0.37, 0.19),
        (29.85, 0.03, -0.31, -0.02, 0.13),
    ]
)


def envelope(t):
    # A clean impulse with a rounded attack, no flickering at 128 BPM.
    return math.exp(-6.5 * math.sin(math.pi * (t - 0.087)) ** 2)


class Cue:
    def __init__(self, seconds):
        t = self.t = seconds % LENGTH
        b = self.b = t / BEAT
        a = self.phase = TAU * t / LENGTH
        fan, tuck, scale, elevation = FANS(b)
        self.open = max(0.01, min(1.0, float(fan)))
        self.tuck = max(0.0, min(1.0, float(tuck)))
        self.zoom = float(scale)
        self.beat = envelope(b)
        self.flash = bump(b, 16.32, 0.62)
        self.wave = bump(b, 17.04, 1.42)
        self.flare = 0.55 * self.flash + 0.42 * self.wave
        self.dawn = smooth(15.55, 16.8, b) * smooth(29.2, 24.8, b)
        self.pan = (
            -5.2 * sin(a * 2 + 0.4) - 6.1 * sin(a),
            float(elevation) + 4 * sin(a * 4 - 0.7),
        )
        self.roll = 0.011 * sin(a * 2) - 0.008 * sin(a * 3 + 0.61)
        self.hip, self.ribs, self.rise, self.tilt = map(float, BODY(b))
        self.bounce = 3.4 * sin(a * 16 - 0.5) + 2.3 * sin(a * 8 - 0.6)
        self.breathe = sin(a * 4 - 0.48)
        self.side = sin(a * 4 - 0.87)
        self.blink = max(
            bump(b, p, w)
            for p, w in [
                (2.88, 0.16),
                (8.81, 0.225),
                (15.38, 0.59),
                (23.34, 0.19),
                (29.72, 0.225),
            ]
        )
        self.closed = max(self.blink, smooth(14.85, 15.43, b) * smooth(16.36, 15.69, b))
        self.look = sin(a * 3 - 0.95)
        self.spell = smooth(0.03, 2.48, b) * smooth(16.66, 15.28, b) + smooth(
            20.56, 22.54, b
        ) * smooth(31.77, 29.34, b)

    def trailing(self, beats):
        return (self.b - beats) % 32

    def wing(self, delay):
        return float(np.clip(FANS(self.trailing(delay))[0], 0, 1))

    def lean(self, delay):
        return BODY(self.trailing(delay))
