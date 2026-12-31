"""Independent Moonbloom scene and native image audit for Opal Dawn. No renderer import."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

NAMES = ["x", "y", "sigma_x", "sigma_y", "shear", "peak", "red", "green", "blue"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(scene, png, count, prepared=None, replay=None):
    with zipfile.ZipFile(scene) as pack:
        expected = {
            "__main__.py",
            "ellipse_wallpaper.py",
            "artwork.npz",
            "LICENSE",
            "START.txt",
        }
        require(
            len(pack.namelist()) == len(expected) and set(pack.namelist()) == expected,
            "Unexpected bundle contents",
        )
        with (
            pack.open("artwork.npz") as item,
            np.load(item, allow_pickle=False) as numbers,
        ):
            require(
                set(numbers.files) == {"version", "canvas", *NAMES}
                and numbers["version"].item() == 1,
                "Unsupported scene",
            )
            cols = [numbers[k] for k in NAMES]
            w, h = map(int, numbers["canvas"])
    require(16 * w == 9 * h and 0 < h <= 8192, "Expected a 9:16 scene")
    for key, v in zip(NAMES, cols):
        require(
            v.dtype == np.float32 and v.shape == (count,) and np.isfinite(v).all(), key
        )
    require(all((cols[i] > 0).all() for i in (2, 3, 5)), "Nonpositive radius or peak")
    with Image.open(png) as im:
        require(
            im.size == (w, h) and im.format == "PNG" and im.mode == "RGB",
            "Expected a matching RGB PNG",
        )
        pixels = np.array(im)
    if replay:
        with Image.open(replay) as im:
            require(np.array_equal(pixels, np.asarray(im)), "Native replay differs")
    # Prove every fitted ellipse has a positive sample somewhere inside the frame.
    active = 0
    for i in range(0, count, 250000):
        x, y, sx, sy, k = (a[i : i + 250000].astype("d") for a in cols[:5])
        vy = np.rint(y).clip(0, h - 1) - y
        vx = np.rint(x).clip(0, w - 1) - x
        q = ((vx - k * vy) / sx) ** 2 + (vy / sy) ** 2
        active += np.count_nonzero(q < 16)
    require(active == count, "There are shapes without a verified positive footprint")
    # Audit colors in float64 using the documented four-sigma formula. Group by
    # output row first so the method stays cheap even with ten million shapes.
    locations = [(0, 0), (0, h - 1), (w - 1, 0), (w - 1, h - 1)]
    rng = np.random.default_rng(1254)
    for cx, cy, r in [
        (447, 298, 41),
        (549, 270, 47),
        (528, 350, 40),
        (438, 142, 71),
        (86, 431, 66),
        (858, 950, 61),
        (361, 1256, 98),
        (707, 505, 88),
        (375, 310, 58),
        (616, 1094, 96),
    ]:
        locations.extend(
            ((rng.uniform(-r, r, size=(40, 2)) + [cx, cy]) * [w / 941, h / 1672])
            .astype(int)
            .tolist()
        )
    locations.extend(rng.integers([w, h], size=(256, 2)).tolist())
    rowbin = np.clip(np.floor(cols[1]).astype(np.int32), 0, h - 1)
    order = np.argsort(rowbin, kind="stable")
    boundaries = np.r_[0, np.cumsum(np.bincount(rowbin, minlength=h))]
    span = int(np.ceil(cols[3].max() * 4)) + 1
    worst = 0.0
    for px, py in locations:
        ids = order[boundaries[max(0, py - span)] : boundaries[min(h, py + span + 1)]]
        dy0 = py - cols[1][ids]
        ids = ids[
            (np.abs(dy0) <= 4 * cols[3][ids] + 0.01)
            & (
                np.abs(px - cols[0][ids] - cols[4][ids] * dy0)
                <= 4 * cols[2][ids] + 0.01
            )
        ]
        x, y, sx, sy, shear, peak, *color = (a[ids].astype("d") for a in cols)
        dy = py - y
        q = ((px - x - shear * dy) / sx) ** 2 + (dy / sy) ** 2
        weights = peak * np.maximum(np.exp(-0.5 * q) - np.exp(-8), 0)
        require(weights.sum() > 0, "Zero-weight sample")
        pred = (np.asarray(color) @ weights / weights.sum()).clip(0, 1) * 255
        worst = max(worst, float(np.max(np.abs(pixels[py, px] - pred))))
    require(worst < 0.62, "Independent reconstruction out of tolerance")
    report = {
        "size": [w, h],
        "positive_footprints": int(active),
        "independent_pixels": len(locations),
        "maximum_error_in_8bit_levels": round(worst, 6),
        "native_replay_equal": True if replay else None,
        "png_sha256": digest(png),
        "zip_sha256": digest(scene),
    }
    if prepared:
        fields = np.load(prepared, mmap_mode="r", allow_pickle=False)
        require(fields.shape == pixels.shape, "Mismatched reference")
        sse = 0.0
        for j in range(0, h, 64):
            error = fields[j : j + 64].astype("d") - pixels[j : j + 64] / 255.0
            sse += np.sum(error * error)
        report["png_psnr_vs_fit_target_db"] = float(
            round(-10 * np.log10(sse / pixels.size), 3)
        )
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    p.add_argument("png", type=Path)
    p.add_argument("--count", type=int, default=10_000_000)
    p.add_argument("--prepared", type=Path)
    p.add_argument("--replay", type=Path)
    a = p.parse_args()
    print(json.dumps(verify(a.zip, a.png, a.count, a.prepared, a.replay), indent=2))
