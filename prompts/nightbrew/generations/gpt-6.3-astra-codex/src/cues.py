"""Continuous choreography. Every displacement and its derivative loop after 15 s."""

import numpy as np
from stage import TAU, V, bump, cos, gate, hue, sin, smooth

BPM = 96
BEAT = 60.0 / BPM
BAR = BEAT * 4
HIT = BEAT * 15
LENGTH = BAR * 6


class Cues:
    def __init__(self, t):
        self.t = t = t % LENGTH
        self.loop = p = t * TAU / LENGTH
        # Six bars of Syrup. Key light lands on the drums, with a second
        # little accent on the syncopated bass response in every bar.
        self.bar = b = t * (TAU / BAR)
        beat = (0.5 + 0.5 * cos(4 * b)) ** 5
        answer = (0.5 + 0.5 * cos(b - 1.5 * TAU / 4)) ** 111
        self.pulse = (beat + 0.47 * answer) * (1.0 - 0.80 * gate(t, 8.13, 8.52, 9.31, 9.39))
        self.groove = sin(2 * b - 0.6) + 0.49 * sin(4 * b - 0.25) + 0.21 * answer
        self.conjure = gate(t, 0.3, 1.6, 5.8, 6.7)
        self.pour = gate(t, 3.2, 3.92, 5.48, 6.18)
        self.infuse = gate(t, 3.95, 5.93, 11.95, 14.2)
        self.charge = gate(t, 5.65, 8.97, 9.36, 9.72)
        self.gather = gate(t, 7.0, 8.86, 9.36, 9.65)
        self.collapse = gate(t, 8.80, 9.31, 9.37, 9.59)
        self.hit = hit = max(0.0, t - HIT)
        self.impact = gate(t, 9.34, 9.43, 9.50, 10.32)
        self.wham = gate(t, 9.337, 9.41, 9.425, 9.64)
        self.trip = gate(t, 9.36, 9.85, 11.73, 13.69)
        self.after = gate(t, 10.45, 11.12, 12.68, 14.67)
        self.spin = (
            TAU * (t * 0.40 + 2.0 * smooth(3.60, 9.9, t) + smooth(9.44, 12.9, t)) + 0.12 * sin(b) - 0.32
        )
        self.focus = gate(t, 0.73, 1.55, 5.20, 6.56)
        self.look = gate(t, 0.58, 1.04, 4.16, 4.81)
        self.toss = gate(t, 1.92, 2.75, 3.05, 4.21)
        self.dip = gate(t, 4.66, 5.3, 5.67, 6.26)
        self.casting = gate(t, 5.4, 7.3, 8.7, 9.6)
        self.recoil = gate(t, 9.335, 9.67, 9.87, 11.06)
        self.laugh = gate(t, 10.75, 11.57, 13.94, 14.78)
        self.blink = max(
            gate(t, s, s + 0.085, s + 0.127, s + 0.245) for s in (1.20, 4.96, 7.15, 9.31, 11.79, 13.50)
        )
        self.shut = max(self.blink, gate(t, 8.73, 9.20, 9.46, 9.68), gate(t, 11.76, 11.94, 12.28, 12.55))
        # Camera at a small physical yaw and pitch. Pull away as the spell hits.
        size = (
            1.055 + 0.033 * (1 - cos(p)) + 0.046 * self.focus + 0.113 * self.gather - 0.036 * self.impact
        )
        kick = (sin(44 * hit) + sin(29 * hit) * 0.5) * self.impact
        self.view = {
            "zoom": size,
            "pan": (
                5 * sin(p) - 34 * self.focus + 6 * self.casting + kick * 4,
                4 * sin(2 * p)
                - 7 * self.gather
                + 20 * self.focus
                + 21 * self.trip
                + 7 * self.impact * cos(35 * hit),
            ),
            "angles": (
                0.007 * sin(2 * p + 0.6),
                0.014 * sin(p) + 0.017 * self.look - 0.012 * self.trip,
                0.005 * sin(2 * p) + 0.012 * self.focus + 0.018 * sin(b) * self.trip + 0.004 * kick,
            ),
        }
        # Luminous pigment changes only while the infusion is present.
        self.tint = (1 - self.infuse) * V(0.05, 0.86, 1.0) + self.infuse * hue(
            0.84 + 0.074 * t + 0.16 * sin(1.32 * t)
        )
        self.chroma = 0.65 * self.infuse + 0.6 * self.impact + 0.45 * self.trip
        self.neon = V(0.08, 0.68, 1.0) * (1 - self.trip) + self.trip * hue(0.24 + 0.72 * hit)
        self.palm_light = gate(t, 0.68, 1.41, 5.95, 6.58)
        self.flash = bump(t, 2.8125, 0.115) + 0.65 * bump(t, 7.5, 0.13) + self.wham
        self.gaze = V(
            0.20 * sin(p)
            + 0.9 * self.look
            - 0.72 * gate(t, 6.04, 6.41, 7.22, 7.73)
            + 0.3 * sin(b) * self.trip,
            0.65 - 0.69 * self.look - 0.86 * self.trip + 0.25 * self.charge,
        )
        self.jolt = sin(14 * hit) * np.exp(-hit * 2.5) * self.recoil
