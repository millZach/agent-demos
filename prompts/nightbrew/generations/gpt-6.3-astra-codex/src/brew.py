"""Build the square wizard master from two Moonbloom detail passes, then fit and pack it."""

import argparse
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np

REFERENCE_EDGE = 1254
SIZE = 5760  # 33,177,600 pixels, the same area as 7680 by 4320.


def resize(field, edge):
    return cv.resize(field, (edge, edge), interpolation=cv.INTER_LANCZOS4)


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), s)


def glow(field, amount):
    """Project soft, color-specific light from the glass and liquid into the dark shop."""
    probe = cv.resize(field, (864, 864), interpolation=cv.INTER_AREA)
    # Tight glow on the enamel and rims. The large aura needs much brighter sources.
    sources = np.clip((probe - 0.46) / 0.54, 0, 1) ** 2.4
    near = blur(sources, 3.2)
    coarse = cv.resize(sources, (216, 216), interpolation=cv.INTER_AREA)
    cloud = blur(coarse, 3.9) * 0.20 + blur(coarse, 10.1) * 0.09
    illumination = 0.115 * near + cv.resize(cloud, (864, 864), interpolation=cv.INTER_CUBIC)
    for j in range(3):
        lamp = cv.resize(illumination[..., j], field.shape[1::-1], interpolation=cv.INTER_CUBIC)
        f = field[..., j]
        f += amount * lamp * (1 - f) * (1 - 0.55 * f)
    return field


def target(ew, study, cache, edge, amount):
    """Use color from the painting, fine contours from the texture model and calmer shadows."""
    source = ew.read_image(study, (0, 0, 0))
    if source.width != source.height:
        raise ValueError("The input must be the square painting.")
    ref = np.asarray(source, np.float32) / 255
    weight, context = ew.texture_masks(ref, (edge, edge))
    base = resize(ref, edge)

    def layer(name, base):
        raw = np.load(cache / (name + ".npy"), mmap_mode="r", allow_pickle=False)
        if raw.shape != (source.height * 4, source.width * 4, 3) or raw.dtype != np.float32:
            raise ValueError("Unexpected SR cache dimensions or dtype")
        plate = resize(raw, edge)
        # Reconcile low and high frequencies separately to retain the neon color keys.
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
        0.091 * (lightness - blur(lightness, 1.05)) + 0.045 * (lightness - blur(lightness, 5.8)),
        -0.016,
        0.016,
    )
    for ch in range(3):
        # Favor defined brush tips, leave pure shadows and bright cores smooth.
        calm[..., ch] += (0.78 * weight[..., 0]) * (fine[..., ch] + contrast - calm[..., ch])
    del fine, contrast, weight, lightness
    np.clip(calm, 0, 1, out=calm)
    glow(calm, amount)
    return np.clip(calm, 0, 1, out=calm)


def priorities(edge):
    """Soft ovals in study coordinates steer the initial tile budget and error split."""
    y, x = np.mgrid[:REFERENCE_EDGE, :REFERENCE_EDGE].astype("f")
    attention = np.zeros_like(x)
    for cx, cy, rx, ry, gain in (
        (583, 395, 65, 64, 1.20),
        (718, 395, 65, 64, 1.20),  # reflections and rims
        (652, 495, 156, 183, 0.52),
        (625, 768, 245, 77, 0.62),  # hair and potion
        (183, 233, 113, 129, 0.48),
        (925, 527, 100, 84, 0.50),
        (295, 645, 75, 75, 0.43),
        (1068, 1055, 105, 79, 0.51),
        (437, 143, 46, 51, 0.76),
        (635, 963, 43, 84, 0.69),
        (145, 946, 110, 130, 0.26),
        (1181, 690, 110, 163, 0.26),
    ):
        q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        a = np.clip(1.55 - q, 0.0, 1.0)
        np.maximum(attention, gain * a * a * (3 - 2 * a), out=attention)
    return cv.resize(1.0 + attention, (edge, edge), interpolation=cv.INTER_LINEAR)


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
    scene = out / "Nightbrew.npz"
    png = out / "Nightbrew.png"
    bundle = out / "Nightbrew.zip"
    if a.step in ("prepare", "all"):
        if prepared.exists():
            raise FileExistsError(prepared)
        t0 = time.monotonic()
        plate = target(ew, a.study, a.cache, edge, a.glow)
        ew.atomic_write(prepared, np.save, plate)
        ew.atomic_write(
            out / "proof.png",
            ew.save_png,
            cv.resize(plate, (1440, 1440), interpolation=cv.INTER_AREA),
            8,
            0,
        )
        del plate
        print(f"Preparation took {time.monotonic() - t0:.1f} s", flush=True)
    if a.step == "prepare":
        return
    if any(p.exists() for p in (scene, png, bundle)):
        raise FileExistsError("Use a fresh output folder for each fit.")
    if not 1 <= a.count <= min(edge**2, ew.MAX_N):
        raise ValueError("Invalid count for this canvas.")
    ew.check_size((edge, edge))
    field = np.load(prepared, mmap_mode="c", allow_pickle=False)
    if field.shape != (edge, edge, 3) or not np.isfinite(field).all():
        raise ValueError("Invalid fitting target.")
    e = ew.fit(field, a.count, a.passes, priority=priorities(edge))
    del field
    ew.atomic_write(scene, ew.save_scene, e, (edge, edge))
    del e
    # Reload the serialized numbers, never use the target to repair the output.
    table, size = ew.open_scene(scene)
    assert size == (edge, edge) and len(table) == a.count
    rgb = ew.render(table, size, size)
    ew.atomic_write(png, ew.save_png, rgb, 8, len(table))
    if a.master:
        ew.atomic_write(out / "Nightbrew-16bit.png", ew.save_png, rgb, 16, len(table))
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
    p.add_argument("--glow", type=float, default=0.82)
    p.add_argument("--master", action="store_true")
    build(p.parse_args())
