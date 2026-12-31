"""Mirrored rolls, wrist orbits and the reach toward the lens, in 32-beat time."""

from __future__ import annotations

import math

import numpy as np

from cues import curve
from stage import TAU, V, bump, cos, gate, sin, smooth

# Recorded in beats. Each wrist has a three-dimensional target, followed by
# heading in the picture plane, tilt toward the viewer, palm roll and splay.
# Two even, overlapping ellipses trade places every four beats. The accents
# at the crown and the final return are longer so the hands can express them.
LEFT = curve(
    [
        (0, 60.36, 506.44, 177.45, 0.53, 0.322, -0.22, 0.84),
        (1.9, 179, 424, 329, 0.38, 0.27, -0.44, 0.99),
        (3.85, 282, 592, 407, 0.91, 0.35, 0.01, 0.81),
        (5.04, 324, 786, 415, 1.32, 0.28, 0.06, 0.79),
        (6.09, 305, 888, 370, 1.65, 0.25, 0.31, 0.94),
        (7.9, 184, 693, 328, 0.92, 0.34, -0.39, 0.80),
        (9.93, 175, 435, 317, 0.46, 0.29, -0.48, 0.90),
        (11.92, 280, 617, 405, 0.91, 0.36, 0.02, 0.84),
        (13.55, 313, 865, 392, 1.60, 0.23, 0.36, 0.95),
        (14.75, 269, 772, 437, 1.20, 0.35, 0.12, 0.75),
        (15.45, 274, 694, 466, 0.88, 0.28, -0.35, 0.62),
        (16.32, 222, 497, 418, 0.52, 0.34, -0.33, 0.93),
        (17.85, 133, 327, 323, 0.16, 0.26, -0.14, 1),
        (19.66, 207, 213, 291, 0.58, 0.22, -0.24, 0.92),
        (21.18, 227, 387, 356, 0.54, 0.29, -0.52, 0.89),
        (22.66, 188, 541, 359, 0.74, 0.30, -0.46, 0.89),
        (24.17, 254, 769, 423, 1.18, 0.33, 0.04, 0.70),
        (25.66, 335, 895, 400, 1.62, 0.22, 0.22, 0.97),
        (27.65, 205, 687, 344, 0.92, 0.24, -0.41, 0.77),
        (29.6, 180, 460, 316, 0.52, 0.30, -0.41, 0.91),
        (31, 91, 536, 222, 0.64, 0.22, -0.10, 0.91),
    ]
)
RIGHT = curve(
    [
        (0, 800.68, 1004.42, 396.98, 2.84, 0.68, -0.48, 0.70),
        (1.12, 742, 1002, 378, 3.89, 0.37, -0.24, 0.83),
        (2.24, 612, 900, 362, 4.61, 0.28, -0.26, 0.87),
        (3.83, 678, 701, 377, 5.18, 0.26, 0.10, 0.81),
        (5.96, 754, 449, 339, 5.88, 0.31, 0.47, 0.97),
        (7.98, 619, 641, 441, 5.12, 0.32, -0.02, 0.84),
        (9.92, 605, 891, 386, 4.64, 0.29, -0.18, 0.92),
        (12.14, 697, 664, 370, 5.23, 0.28, 0.21, 0.88),
        (13.48, 757, 486, 362, 5.79, 0.31, 0.50, 0.97),
        (14.63, 705, 570, 423, 5.47, 0.35, 0.28, 0.78),
        (15.50, 655, 707, 466, 5.35, 0.26, -0.15, 0.66),
        (16.36, 731, 517, 427, 5.91, 0.37, 0.31, 0.91),
        (17.85, 798, 284, 309, 6.14, 0.29, 0.52, 1),
        (19.35, 700, 217, 288, 5.75, 0.31, 0.09, 0.87),
        (21.07, 699, 400, 321, 5.91, 0.27, 0.34, 0.86),
        (22.27, 661, 671, 406, 5.10, 0.36, 0.16, 0.83),
        (23.89, 663, 881, 403, 4.75, 0.27, -0.26, 0.93),
        (25.96, 739, 497, 364, 5.83, 0.28, 0.43, 0.96),
        (27.93, 631, 693, 434, 5.01, 0.30, 0.14, 0.84),
        (29.56, 609, 906, 397, 4.69, 0.32, -0.25, 0.73),
        (30.76, 749, 988, 365, 3.88, 0.43, -0.17, 0.81),
    ]
)


def unit(v):
    return v / max(1e-6, float(np.linalg.norm(v)))


def cross(x, y):
    return V(
        x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]
    )


def wrist_target(c, side):
    row = (LEFT if side < 0 else RIGHT)(c.b)
    goal = V(*row[:3])
    phase = c.phase
    # The wrist orbits are half a cycle apart. Fingertips take turns
    # receiving the leading glint every two beats, with a pause for the fan.
    wave = gate(c.b, 2.25, 3.98, 13.55, 15.38) + gate(c.b, 20.98, 22.65, 28.77, 30.65)
    beat = TAU * c.b / 4
    gather = bump(c.b, 15.45, 0.85)
    goal[0] += side * 29 * bump(c.b, 24.37, 0.86)
    goal[0] += wave * (13 * cos(beat) + 4 * sin(beat * 2 + 0.41))
    goal[1] += side * wave * (15 * sin(beat) + 3 * cos(beat * 2 - 0.41))
    goal[2] += side * (14 * wave * cos(beat) + 32 * gather)
    ang, tilt, spin, spread = map(float, row[3:])
    ang += 0.090 * wave * cos(beat + 0.35) + 0.045 * sin(phase * 8 + side * 0.7)
    spin += 0.31 * wave * sin(beat + side * 0.69) + 0.10 * sin(phase * 6 + side * 0.82)
    target = V(sin(ang) * cos(tilt), -cos(ang) * cos(tilt), sin(tilt))
    return goal, target, spin, spread, wave


# From the physical thumb toward the pinky. Index, middle and ring fingers lead
# on successive sixteenths, reverse midway and pass the ripple to the other hand.
LENGTHS = np.asarray(
    [[33, 27, 21], [46, 30, 24], [49, 32, 24], [45, 30, 23], [35, 24, 20]], "f"
)
BASES = np.asarray(
    [[21, 23, -7], [27.5, 85, 0], [9.2, 90, 2], [-9.5, 85, 1], [-27.4, 76, -3]], "f"
)


# The hero pose uses measurements on the four exposed nails on either side.
# Finger order is thumb to little. The columns are spread, MCP, PIP and DIP.
KEY = np.deg2rad(
    np.array(
        [
            [
                [54.6, 2.1, 14.88, 9.62],
                [14.14, -9.41, 17.58, 10.46],
                [1.57, 8.95, 30.33, 17.45],
                [-6.78, 25.35, 34.53, 19.81],
                [-16.32, 28.82, 43.30, 25.22],
            ],
            [
                [23.32, -0.15, 2.83, 2.38],
                [2.0, -4.58, 11.48, 6.75],
                [3.82, 19.71, 31.81, 17.90],
                [-3.71, 37.22, 44.89, 25.29],
                [-11.51, 38.41, 44.82, 25.92],
            ],
        ],
        "f",
    )
)


def home_pose(beat):
    return smooth(1.97, 0.14, min(beat, 32 - beat))


class Hand:
    def __init__(self, shoulder, c, side):
        b = c.b
        phase = c.phase
        from kinematics import drive

        self.shoulder = np.asarray(shoulder, dtype="f")
        self.side = side
        goal, _, _, spread, wave = wrist_target(c, side)
        self.controls, solution = drive(self.shoulder, goal, c, side)
        self.elbow, self.wrist, direction, axis, back = solution
        self.direction, self.axis, self.back = direction, axis, back
        self.reach = float(np.linalg.norm(goal - self.wrist))
        hero = home_pose(b)
        # Gentle long-axis bias through the digit chain when presenting the nails.
        self.display = hero
        size = 1.025 + 0.00042 * (float(self.wrist[2]) - 190.0)
        self.scale = scale = size + hero * ((1.08 if side < 0 else 1.11) - size)
        self.joints = np.empty((5, 4, 3), "f")
        self.phase = np.empty(5, "f")
        self.strength = np.empty(5, "f")
        self.curls = np.empty(5, "f")
        self.flourish = wave
        for j in range(5):
            # Individual finger phasing is referenced to the score, not to frame number.
            # Interpolate between rolls in opposite directions, and use the thumbs last.
            lag = j - 1 if j else 3.88
            k = b / 2 + 0.143 * side
            forward = cos(TAU * (k - 0.123 * lag))
            reverse = cos(TAU * (k + 0.123 * lag))
            swap = 0.5 + 0.5 * math.tanh(3.0 * sin(phase * 2 + side * 0.42))
            pulse = 0.5 + 0.5 * ((1 - swap) * forward + swap * reverse)
            fold = 0.12 + 0.515 * pulse * (0.76 + 0.22 * wave) + 0.085 * c.tuck
            if j == 1:
                # The open index guides a light between hands. It extends
                # on the hand-off and relaxes as the far hand takes the lead.
                receipt = 0.5 - 0.5 * side * cos(TAU * b / 4)
                fold -= wave * receipt * fold * 0.60
            beckon = gate(b, 2, 3.0, 4.68, 5.34) + gate(b, 22.67, 23.7, 25.1, 25.76)
            if j == 1:
                fold += 0.14 * beckon * (0.5 + 0.5 * cos(phase * 32))
            if j == 4:
                fold += 0.075
            fold = min(0.96, fold)
            self.phase[j] = lag
            self.strength[j] = max(
                0.10, 0.41 + 0.48 * (1 - pulse) + 0.18 * c.beat + 0.12 * wave
            )
            self.curls[j] = fold
            x, y, z = BASES[j]
            root = self.wrist + scale * (x * axis + y * direction + z * back)
            self.joints[j, 0] = root
            splay = [0.702, 0.197, 0.048, -0.105, -0.274][j] * (0.51 + 0.70 * spread)
            if j == 0:
                bend = V(0.082 + 0.23 * fold, 0.132 + 0.52 * fold, 0.052 + 0.42 * fold)
            else:
                bend = V(-0.20 + 0.97 * fold, 0.074 + 1.45 * fold, 0.045 + 0.89 * fold)
            if hero > 0:
                key = KEY[int(side > 0), j]
                splay += hero * (key[0] - splay)
                bend += hero * (key[1:] - bend)
            if j == 0:
                base = unit(direction * cos(splay) + axis * sin(splay) - back * 0.18)
                flex = unit(-back - 0.10 * direction - 0.34 * axis)
            else:
                base = direction * cos(splay) + axis * sin(splay)
                flex = -back
            a = 0.0
            for segment in range(3):
                a += bend[segment]
                tangent = unit(base * cos(a) + flex * sin(a))
                root = root + tangent * (LENGTHS[j, segment] * scale)
                self.joints[j, segment + 1] = root
        self.tips = self.joints[:, -1].copy()
