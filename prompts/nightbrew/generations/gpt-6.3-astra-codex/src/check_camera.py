"""Measure the projected shop's overscan along its four outside edges."""

import argparse
from pathlib import Path

import numpy as np
from cues import LENGTH, Cues
from puppet import Alchemist
from stage import Stage


def clearance(room, n, hz):
    grid = room.stage_rest.reshape(-1, room.cols, 3)
    edges = np.concatenate([grid[:, 0], grid[:, -1], grid[0], grid[-1]])
    h, w = grid.shape[:2]
    worst = (np.inf, 0)
    # Project only the outside vertices. The camera rasterizer interpolates
    # linearly between them, so testing endpoints covers the complete edge.
    for i in range(round(hz * LENGTH)):
        camera = Stage(1, **Cues(i / hz).view)
        pts = (camera.project(edges)[:, :2] + 0.5) * n - 0.5
        clearance = min(
            -pts[:h, 0].max(),
            pts[h : 2 * h, 0].min() - (n - 1),
            -pts[2 * h : 2 * h + w, 1].max(),
            pts[2 * h + w :, 1].min() - (n - 1),
        )
        worst = min(worst, (float(clearance), i / hz))
    return worst


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("painting", type=Path)
    p.add_argument("plates", type=Path)
    p.add_argument("--size", type=int, default=1440)
    p.add_argument("--hz", type=int, default=240)
    a = p.parse_args()
    actor = Alchemist(a.painting, a.plates / "underpaint.png", a.plates / "shop.png", 2508)
    margin, moment = clearance(actor.room, a.size, a.hz)
    print(f"{margin:.2f} px minimum at {moment:.5f} s, {int(a.hz * LENGTH)} samples")
    if margin < 0:
        raise ValueError("Part of the frame may be uncovered.")
