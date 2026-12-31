"""Bake the film's skeletal directions in Blender's world axes, independent of bone lengths."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from anatomy import Armature, chain_frames
from cues import Cue
from gestures import Hand
from kinematics import unit
from pose import Pose


def xyz(v):
    """Study X right, Y down, Z towards lens -> Blender X right, -Y towards lens, Z up."""
    return v[..., (0, 2, 1)] * np.array([1, -1, -1], dtype="f")


def arm(rig, p, side):
    h = Hand(p.shoulder(side), p.c, side)
    m, _ = chain_frames(h, rig.rest)
    fingers = unit(np.diff(h.pins, axis=1).reshape(15, 3))
    pads = unit(np.einsum("bi,bij->bj", rig.rest[2:17, 2], m[2:17]))
    body = [unit(h.elbow - h.shoulder), unit(h.wrist - h.elbow), h.direction, h.back]
    return xyz(np.concatenate((body, fingers, pads)))


def bake(data, dest, hz=30):
    rig = Armature(data)
    body = []
    arms = []
    lights = []
    time = np.arange(hz * 15 + 1) / hz
    for t in time:
        c = Cue(t)
        p = Pose(c)
        body.append(
            [
                c.phase,
                c.hip,
                c.ribs,
                c.rise,
                c.tilt,
                c.breathe,
                c.bounce,
                c.tuck,
                c.open,
                c.closed,
                c.look,
                c.beat,
                c.wave,
                c.dawn,
                c.zoom,
                *c.pan,
                c.roll,
            ]
        )
        arms.append([arm(rig, p, -1), arm(rig, p, 1)])
        hands = (Hand(p.shoulder(s), c, s) for s in (-1, 1))
        lights.append(
            [0.90 + (0.70 + 0.30 * c.beat + 0.32 * c.wave) * h.strength for h in hands]
        )
    b = np.asarray(body, dtype="f")
    a = np.asarray(arms, dtype="f")
    assert b.shape == (len(time), 18) and a.shape == (len(time), 2, 34, 3)
    assert np.array_equal(a[0], a[-1]) and np.array_equal(b[0], b[-1])
    assert np.max(abs(np.linalg.norm(a, axis=-1) - 1)) < 0.0001
    dest.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        dest, times=time, body=b, arms=a, emission=np.asarray(lights, dtype="f")
    )
    print(dest, len(time), "poses; two 15-bone finger chains per pose")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("paint", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    bake(args.paint, args.output)
