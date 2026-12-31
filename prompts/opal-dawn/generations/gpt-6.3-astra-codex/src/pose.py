"""An articulated spine, ribcage, pelvis and skull, plus sockets in model coordinates."""

from functools import cached_property

import numpy as np

from stage import V, cos, rot, sin


def ease(lo, hi, y):
    u = np.clip((y - lo) / (hi - lo), 0, 1)
    return u * u * (3 - 2 * u)


class Joint:
    def __init__(self, base, pose, angles):
        self.matrix = rot(*angles).T
        self.offset = V(*pose) - V(*base) @ self.matrix

    def __call__(self, p):
        return p @ self.matrix + self.offset


class Pose:
    def __init__(self, c):
        a = c.phase
        t = c.tuck
        rise = c.rise
        hip = c.hip
        ribs = c.ribs
        self.c = c
        self.sway = hip
        self.twist = 0.135 * sin(4 * a + 0.52) - 0.048 * c.dawn
        self.waist = Joint(
            (421, 1125, 0),
            (
                470 + 78 * hip,
                1123 - 12 * rise + 9 * sin(8 * a + 0.73) + 0.67 * c.bounce + 26 * t,
                23 * sin(a * 4 - 1.2),
            ),
            (0.024 * sin(a * 8), self.twist, -0.123 * hip - 0.029 * sin(8 * a + 0.3)),
        )
        self.chest = Joint(
            (527, 610, 0),
            (
                488 + 39 * ribs,
                614 - 23 * rise + 17 * t + c.bounce + 4 * sin(8 * a - 0.85),
                16 * sin(4 * a + 0.5) + 21 * t,
            ),
            (
                0.064 * sin(4 * a - 0.8) + 0.055 * t,
                -0.173 * sin(4 * a - 0.3) + 0.065 * sin(2 * a),
                -0.134 + 0.102 * ribs + 0.042 * sin(8 * a - 0.16),
            ),
        )
        base = V(518, 419, 40)
        neck = self.chest(base)
        self.head = Joint(
            base,
            neck + V(7 * sin(4 * a - 0.85), 3 * cos(4 * a - 0.54) + 13 * t, 9 + 15 * t),
            (
                0.068 * cos(4 * a + 0.3) - 0.158 * t,
                -0.162 * sin(4 * a - 0.85) - 0.044 * cos(2 * a),
                c.tilt + 0.036 * sin(6 * a - 0.45),
            ),
        )
        self.tail = self.head(V(411, 147, -67))
        self.tail[2] = -139
        self.breath = sin(a * 4 - 0.31)
        self.rise = rise

    def shoulder(self, side):
        # The light shoulder lift goes into the clavicle and upper arm together.
        s = self.chest(V(354, 514, 29) if side < 0 else V(692, 595, 84))
        return s + V(3 * side, 0, 0)

    @cached_property
    def right_arm(self):
        # The ribcage and the skinned arm need the same elbow direction.
        from gestures import Hand

        return Hand(self.shoulder(-1), self.c, -1)

    def wing(self, side):
        root = self.chest(V(512 + 104 * side, 578 + 32 * side, -60))
        root[2] = -294
        return root

    def deform(self, p, weights, cloth=False):
        h, waist, knee = weights
        x, y, _z = p.T
        # Blend on the spine, with rigid head above the cervical transition.
        upper = self.chest(p)
        upper += h * (self.head(p) - upper)
        m = upper + waist * (self.waist(p) - upper)
        c = self.c
        a = c.phase
        if cloth:
            r = (y - 651) / 484
            fl = np.sin(r * 7.4 + 3.8 + x * 0.009 - 8 * a) + 0.63 * np.sin(
                x * 0.019 - 4.6 * r - 4 * a
            )
            sway = ease(775, 1154, y)
            fall = ease(930, 1180, y)
            offset = sway * fl
            m[:, 2] += sway * 6.4 * fl
            m[:, 0] += offset * 3.6 + fall * 6.3 * sin(4 * a - 1.15)
            m[:, 1] += offset * 3.0
        # The stance supports the hip shift. Thigh trajectories meet below frame.
        lower = p.copy()
        lower[:, 0] += 9 + 23 * sin(4 * a - 1.5)
        lower[:, 1] += 7 * sin(8 * a + 0.38)
        lower[:, 2] += 18 * cos(4 * a - 0.91)
        m += knee * (lower - m)
        return m.astype("f", copy=False)


def spine_weights(p):
    _x, y, _z = p.T
    h = ease(482, 368, y)
    hip = ease(616, 1071, y)
    knee = ease(1235, 1960, y)
    return h[:, None], hip[:, None], knee[:, None]
