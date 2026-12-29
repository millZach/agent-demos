"""Targeted pose audit. Check cuff contact through the lift, pour and recoil."""

import argparse
from pathlib import Path

import cv2 as cv
import numpy as np
from cues import Cues
from puppet import Alchemist
from stage import Stage


def contact_sheet(hero, path):
    edge = 850
    pictures = []
    for t in (1.6, 2.55, 2.767, 2.8, 2.833, 2.91, 3.15, 4.4, 5.6, 7.1, 9.7, 10.5):
        st = Stage(edge, **Cues(t).view)
        hero.play(st, Cues(t))
        joint = st.project(hero.right_wrist[12]).astype(int)
        cx, cy = joint[:2]
        region = st.frame[cy - 109 : cy + 81, cx - 88 : cx + 127].clip(0, 255).astype("uint8")
        cv.putText(
            region, f"{t:.3f}", (5, 180), cv.FONT_HERSHEY_SIMPLEX, 0.42, (255, 237, 158), 1, cv.LINE_AA
        )
        pictures.append(region)
    sheet = np.vstack([np.hstack(pictures[i : i + 4]) for i in range(0, len(pictures), 4)])
    cv.imwrite(str(path), sheet[:, :, ::-1])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("painting", type=Path)
    p.add_argument("plates", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    contact_sheet(
        Alchemist(a.painting, a.plates / "underpaint.png", a.plates / "shop.png", 2508), a.output
    )
