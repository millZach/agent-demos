"""Fit the three disocclusion materials with Moonbloom, preserving edge coverage."""

import argparse
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

MATERIALS = {
    "pool": (1440, 2560, 650_000),
    "wing": (1546, 1720, 615_000),
    "tail": (1152, 2048, 435_000),
}


def extend_color(rgb, alpha):
    """Dilate visible color across transparent texels to keep fine silhouettes clean."""
    mask = (alpha < 36).astype("uint8")
    _, near = cv.distanceTransformWithLabels(
        mask, cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL
    )
    palette = np.zeros((near.max() + 1, 3), np.uint8)
    palette[near[mask == 0]] = rgb[mask == 0]
    extended = palette[near]
    weight = np.clip((alpha.astype("f") - 2) / 34, 0, 1)[..., None]
    return np.uint8(extended + (rgb.astype("f") - extended) * weight)


def material(ew, root, cache, name, passes):
    w, h, n = MATERIALS[name]
    scene = cache / (name + ".npz")
    target = cache / (name + ".png")
    im = cv.imread(str(root / (name + ".png")), cv.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(name)
    color = cv.cvtColor(im[:, :, :3], cv.COLOR_BGR2RGB)
    edge = None
    priority = None
    if im.shape[2] == 4:
        color = extend_color(color, im[..., 3])
        edge = cv.resize(im[..., 3], (w, h), interpolation=cv.INTER_LINEAR)
        priority = 0.08 + 0.92 * (cv.GaussianBlur(edge, (0, 0), 4).astype("f") / 255)
    if not scene.exists():
        paint = np.clip(
            cv.resize(color.astype("f") / 255, (w, h), interpolation=cv.INTER_LANCZOS4),
            0,
            1,
        )
        ellipses = ew.fit(paint, n, passes, priority=priority)
        ew.atomic_write(scene, ew.save_scene, ellipses, (w, h))
        del ellipses
    e, size = ew.open_scene(scene)
    assert len(e) == n and size == (w, h)
    rgb = ew.render(e, size, size)
    assert np.isfinite(rgb).all()
    bgr = cv.cvtColor(np.rint(rgb * 255).astype("uint8"), cv.COLOR_RGB2BGR)
    data = bgr if edge is None else np.dstack((bgr, edge))
    if not cv.imwrite(str(target), data):
        raise OSError(target)
    print(name, len(e), size, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("module", "sources", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--threads", type=int, default=6)
    p.add_argument("--passes", type=int, default=64)
    args = p.parse_args()
    sys.path.insert(0, str(args.module.resolve()))
    import ellipse_wallpaper as ew

    cv.ocl.setUseOpenCL(False)
    cv.setNumThreads(2)
    ew.set_num_threads(min(args.threads, ew.get_num_threads()))
    args.out.mkdir(parents=True, exist_ok=True)
    for name in MATERIALS:
        material(ew, args.sources, args.out, name, args.passes)
