"""Fit a 9:16 Opal Dawn painting and export a stand-alone Moonbloom portrait."""

import argparse
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np

STUDY_W, STUDY_H = 941, 1672
SIZE = 7680


def extent(edge):
    if edge % 16 or edge < 16:
        raise ValueError("Portrait height must be a positive multiple of 16")
    return edge * 9 // 16, edge


def resize(field, edge):
    return cv.resize(field, extent(edge), interpolation=cv.INTER_LANCZOS4)


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), s)


def glow(field, amount):
    """Add soft color-specific light around the brightest reflections and wings."""
    probe = cv.resize(field, (648, 1152), interpolation=cv.INTER_AREA)
    # Tight glow on the gold and silk. The large aura needs much brighter sources.
    sources = np.clip((probe - 0.46) / 0.54, 0, 1) ** 2.4
    near = blur(sources, 3.2)
    coarse = cv.resize(sources, (162, 288), interpolation=cv.INTER_AREA)
    cloud = blur(coarse, 3.9) * 0.20 + blur(coarse, 10.1) * 0.09
    illumination = 0.115 * near + cv.resize(
        cloud, (648, 1152), interpolation=cv.INTER_CUBIC
    )
    for j in range(3):
        lamp = cv.resize(
            illumination[..., j], field.shape[1::-1], interpolation=cv.INTER_CUBIC
        )
        f = field[..., j]
        f += amount * lamp * (1 - f) * (1 - 0.55 * f)
    return field


def target(ew, study, cache, edge, amount):
    """Use color from the painting, fine contours from the texture model and calmer shadows."""
    source = ew.read_image(study, (0, 0, 0))
    if abs(source.width / source.height - 9 / 16) > 0.002:
        raise ValueError("The input must be the 9:16 painting.")
    ref = np.asarray(source, np.float32) / 255
    weight, context = ew.texture_masks(ref, extent(edge))
    base = resize(ref, edge)

    def layer(name, base):
        raw = np.load(cache / (name + ".npy"), mmap_mode="r", allow_pickle=False)
        if (
            raw.shape != (source.height * 4, source.width * 4, 3)
            or raw.dtype != np.float32
        ):
            raise ValueError("Unexpected SR cache dimensions or dtype")
        plate = resize(raw, edge)
        # Reconcile low and high frequencies separately to retain the original palette.
        sigma = max(1.0, 6.5 * edge / SIZE)
        for ch in range(3):
            delta = plate[..., ch] - base[..., ch]
            plate[..., ch] -= 0.785 * blur(delta, sigma) + 0.12 * delta
        return plate

    calm = layer("clean", base)
    for ch in range(3):
        band = calm[..., ch]
        soft = blur(band, 1.24)
        band[:] = soft + (0.21 + 0.79 * context[..., 0]) * (band - soft)
    del context
    fine = layer("detail", base)
    del base
    lightness = cv.cvtColor(fine, cv.COLOR_RGB2GRAY)
    contrast = np.clip(
        0.091 * (lightness - blur(lightness, 1.05))
        + 0.045 * (lightness - blur(lightness, 5.8)),
        -0.016,
        0.016,
    )
    for ch in range(3):
        # Favor defined brush tips, leave pure shadows and bright cores smooth.
        calm[..., ch] += (0.78 * weight[..., 0]) * (
            fine[..., ch] + contrast - calm[..., ch]
        )
    del fine, contrast, weight, lightness
    np.clip(calm, 0, 1, out=calm)
    glow(calm, amount)
    return np.clip(calm, 0, 1, out=calm)


def priorities(edge, rear):
    """Concentrate the ellipse budget on eyes, fingertips and silk embroidery."""
    y, x = np.mgrid[:STUDY_H, :STUDY_W].astype("f")
    attention = np.zeros_like(x)
    front_features = [
        (447, 298, 51, 36, 1.25),
        (547, 270, 52, 38, 1.25),
        (512, 325, 100, 93, 0.66),
        (417, 142, 96, 71, 0.64),
        (576, 565, 30, 53, 0.75),
        (82, 413, 86, 114, 1.15),
        (850, 989, 92, 134, 1.09),
        (546, 1135, 163, 171, 0.44),
        (135, 382, 39, 61, 1.40),
        (876, 1048, 64, 46, 1.36),
    ]
    rear_features = [
        (375, 318, 70, 66, 1.0),
        (570, 296, 77, 69, 1.0),
        (464, 154, 160, 77, 0.66),
        (92, 464, 90, 112, 0.65),
        (854, 492, 85, 114, 0.59),
        (855, 1014, 90, 148, 0.45),
        (91, 931, 96, 96, 0.5),
    ]
    shared = [
        (166, 303, 138, 244, 0.32),
        (806, 335, 140, 272, 0.32),
        (449, 1270, 298, 104, 0.43),
        (290, 1110, 113, 106, 0.38),
        (657, 1095, 109, 108, 0.38),
    ]
    for cx, cy, rx, ry, gain in (rear_features if rear else front_features) + shared:
        q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        a = np.clip(1.55 - q, 0.0, 1.0)
        np.maximum(attention, gain * a * a * (3 - 2 * a), out=attention)
    return cv.resize(1.0 + attention, extent(edge), interpolation=cv.INTER_LINEAR)


def build(a):
    sys.path.insert(0, str(a.module.resolve()))
    import ellipse_wallpaper as ew

    cv.ocl.setUseOpenCL(False)
    cv.setNumThreads(min(6, a.threads))
    ew.set_num_threads(min(ew.get_num_threads(), a.threads))
    edge = a.edge
    out = a.out
    out.mkdir(exist_ok=True, parents=True)
    prepared = out / "field.npy"
    scene = out / "Opal-Dawn.npz"
    png = out / "Opal-Dawn.png"
    bundle = out / "Opal-Dawn.zip"
    if a.step in ("prepare", "all"):
        if prepared.exists():
            raise FileExistsError(prepared)
        t0 = time.monotonic()
        plate = target(ew, a.study, a.cache, edge, a.glow)
        ew.atomic_write(prepared, np.save, plate)
        ew.atomic_write(
            out / "proof.png",
            ew.save_png,
            cv.resize(plate, (720, 1280), interpolation=cv.INTER_AREA),
            8,
            0,
        )
        del plate
        print(f"Preparation took {time.monotonic() - t0:.1f} s", flush=True)
    if a.step == "prepare":
        return
    if any(p.exists() for p in (scene, png, bundle)):
        raise FileExistsError("Use a fresh output folder for each fit.")
    if not 1 <= a.count <= min(np.prod(extent(edge)), ew.MAX_N):
        raise ValueError("Invalid count for this canvas.")
    ew.check_size(extent(edge))
    field = np.load(prepared, mmap_mode="c", allow_pickle=False)
    if field.shape != (*extent(edge)[::-1], 3) or not np.isfinite(field).all():
        raise ValueError("Invalid fitting target.")
    e = ew.fit(field, a.count, a.passes, priority=priorities(edge, a.rear))
    del field
    ew.atomic_write(scene, ew.save_scene, e, extent(edge))
    del e
    # Reload the serialized numbers, never use the target to repair the output.
    table, size = ew.open_scene(scene)
    assert size == extent(edge) and len(table) == a.count
    rgb = ew.render(table, size, size)
    ew.atomic_write(png, ew.save_png, rgb, 8, len(table))
    if a.master:
        ew.atomic_write(out / "Opal-Dawn-16bit.png", ew.save_png, rgb, 16, len(table))
    del rgb, table
    ew.atomic_write(bundle, ew.save_bundle, scene)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("module", "study", "cache", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--step", choices=("all", "prepare", "fit"), default="all")
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--edge", type=int, default=SIZE)
    p.add_argument("--count", type=int, default=10_000_000)
    p.add_argument("--passes", type=int, default=128)
    p.add_argument("--glow", type=float, default=0.35)
    p.add_argument("--master", action="store_true")
    p.add_argument("--rear", action="store_true")
    build(p.parse_args())
