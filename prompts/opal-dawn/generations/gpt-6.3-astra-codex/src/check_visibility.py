"""Test the actual posed arm skin against the rendered depth of the figure."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from anatomy import Armature
from cues import Cue
from figure import Figure
from gestures import Hand
from hands import polish_point
from kinematics import unit
from pose import Pose
from stage import Stage


def check(root, samples=900, size=800):
    cv.setNumThreads(1)
    cv.ocl.setUseOpenCL(False)
    rig = Armature(root)
    figure = Figure(root)
    ring = np.repeat(rig.dist, len(rig.ring))
    primary = len(rig.base)
    zones = np.concatenate(
        (
            np.where(rig.base[:, 1] >= -34, 0, 1),
            np.select([ring < 90, ring < 155, ring < 210], [2, 3, 4], default=5),
        )
    )
    regions = [np.flatnonzero(zones == k) for k in range(6)]
    losses = []
    for f in range(samples):
        c = Cue(15 * f / samples)
        pose = Pose(c)
        st = Stage(size, c.zoom, c.pan, (0, 0, c.roll))
        figure.draw(st, pose)
        row = []
        for side in (-1, 1):
            h = Hand(pose.shoulder(side), c, side)
            skin = rig.pose(h)
            line = (
                h.elbow
                + (h.shoulder - h.elbow)
                * np.linspace(0.0, 0.64, 45, dtype="f")[:, None]
            )
            points = np.concatenate((skin, polish_point(h), line))
            x, y, z = st.project(points).T
            px = np.rint(x).astype(int).clip(0, st.width - 1)
            py = np.rint(y).astype(int).clip(0, st.n - 1)
            distances = z - st.depth[py, px]
            nail = distances[len(skin) : len(skin) + 5].min()
            region = [distances[ids].min() for ids in regions]
            edge = np.minimum.reduce(
                [
                    x[:primary],
                    st.width - 1 - x[:primary],
                    y[:primary],
                    st.n - 1 - y[:primary],
                ]
            ).min()
            fa = h.wrist - h.elbow
            angle = float(
                np.rad2deg(
                    np.arccos(np.clip(unit(fa[:2]) @ unit(h.direction[:2]), -1, 1))
                )
            )
            row.append([*region, nail, distances[-len(line) :].min(), edge, angle])
        losses.append(row)
    data = np.asarray(losses)
    result = {"frames": samples, "raster_height": size}
    names = [
        "hand",
        "forearm",
        "elbow",
        "outer_upper_arm",
        "middle_upper_arm",
        "shoulder_root",
        "nails",
        "upper_arm_axis",
        "edge_px",
        "wrist_projection_deg",
    ]
    for k, side in enumerate(["screen_left", "screen_right"]):
        record = {}
        for j, name in enumerate(names):
            signal = data[:, k, j]
            if j == 9:
                record[name] = {
                    "max": round(float(signal.max()), 2),
                    "time_s": round(float(signal.argmax() * 15 / samples), 3),
                }
                continue
            record[name] = {
                "min": round(float(signal.min()), 2),
                "time_s": round(float(signal.argmin() * 15 / samples), 3),
                "behind": int(np.count_nonzero(signal < 0)),
            }
        result[side] = record
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("paint", type=Path)
    p.add_argument("--samples", type=int, default=900)
    p.add_argument("--height", type=int, default=800)
    a = p.parse_args()
    measurement = check(a.paint, a.samples, a.height)
    print(json.dumps(measurement, indent=2))
    for side in ("screen_left", "screen_right"):
        for region in ("hand", "forearm", "elbow", "nails", "edge_px"):
            if measurement[side][region]["behind"]:
                raise RuntimeError(f"{region} hidden on {side}")
