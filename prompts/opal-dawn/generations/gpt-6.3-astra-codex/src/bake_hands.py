"""Bake a neutral human hand and forearm from the unmodified Mesh Wizard kit using Blender."""

import importlib.util
import sys
from pathlib import Path

import numpy as np


def build(skill, target):
    file = skill / "hands" / "hands.py"
    spec = importlib.util.spec_from_file_location("wizard_anatomy", file)
    kit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kit)
    h = kit.build(
        side="L",
        wrist=(0, 0, 0),
        fingers=(0, 1, 0),
        palm=(0, 0, -1),
        length=0.187,
        shape=0.045,
        finger_length=1.065,
        finger_width=1.243,
        smooth=True,
        elbow=(0, -0.295, 0),
        arm_width=1.38,
        helpers=True,
    )
    names = list(h["weights"])
    weights = np.stack(list(h["weights"].values()), axis=-1)
    bones = np.stack(
        [h["bones"].get(k, np.zeros((3, 3))) for k in names], axis=0
    ).astype("f")
    bones[:, :2] *= 1000
    verts = h["verts"].astype("f") * 1000
    # Retain the slim wrist and allow a little more room across the metacarpals
    # for the fuller digit pads. Move each pivot together with the skin it drives.
    offsets = np.array([0.64, 3.1, 0.92, -1.68, -3.97], dtype="f")
    shift = np.zeros(len(names), "f")
    shift[2:17] = np.repeat(offsets, 3)
    verts[:, 0] += weights @ shift
    bones[:, :2, 0] += shift[:, None]
    faces = h["faces"].astype("i")
    triangles = faces[:, [0, 1, 2, 2, 3, 0]].reshape(-1, 3)
    assert np.allclose(weights.sum(axis=1), 1) and np.isfinite(verts).all()
    print(
        len(verts),
        "vertices",
        len(triangles),
        "triangles",
        len(h["ring"]),
        "in elbow ring",
    )
    print("bounds", verts.min(0), verts.max(0))
    for n, bone in zip(names, bones):
        print(n, bone[0].round(2), bone[1].round(2), bone[2].round(2))
    target.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(
        target,
        verts=verts,
        triangles=triangles,
        weights=weights.astype("f"),
        bones=bones,
        names=names,
        ring=np.asarray(h["ring"], dtype="i"),
    )


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    build(Path(args[0]).resolve(), Path(args[1]).resolve())
