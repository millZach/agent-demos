"""Assemble the articulated portrait, volumetric hands and celestial set."""

from __future__ import annotations

import cv2 as cv
import numpy as np

from cues import Cue
from figure import Figure
from hands import Arms
from heavens import Pool
from plumage import Flight, Ponytail
from pose import Pose
from stage import Stage, V


def develop(st, c):
    w, h = st.width, st.n
    # A small diffusion pass in two bands. Keep the detail in pale skin tones.
    small = cv.resize(st.frame, (w // 4, h // 4), interpolation=cv.INTER_AREA)
    seeds = np.maximum(small - V(208, 196, 208), 0)
    tight = cv.GaussianBlur(seeds, (0, 0), max(0.72, 3.2 * st.scale))
    wide = cv.GaussianBlur(seeds, (0, 0), max(2.0, 10.8 * st.scale))
    glow = tight * 0.165 + wide * (0.186 + 0.37 * c.flare)
    cv.add(
        st.frame, cv.resize(glow, (w, h), interpolation=cv.INTER_LINEAR), dst=st.frame
    )
    return np.clip(st.frame, 0, 255).astype("uint8")


class Opal:
    def __init__(self, painting, n):
        self.n = n
        self.set = Pool(painting)
        self.wing = Flight(painting)
        self.hair = Ponytail(painting)
        self.actor = Figure(painting)
        self.arms = Arms(painting)

    def render(self, t, sample=(0.0, 0.0)):
        cue = Cue(t)
        pose = Pose(cue)
        st = Stage(self.n, cue.zoom, cue.pan, (0, 0, cue.roll))
        st.offset[:2] += sample
        self.set.backdrop(st, cue)
        for side in (-1, 1):
            self.wing.draw(st, cue, side, pose.wing(side))
        self.hair.draw(st, cue, pose.tail)
        self.actor.draw(st, pose, self.arms.light.path(cue.t).astype("f"))
        self.arms.draw(st, pose)
        self.set.dust(st, cue, True)
        return develop(st, cue)
