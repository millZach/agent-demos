"""Cache Moonbloom's two independent CPU detail passes for the alchemist."""

import argparse
import sys
import time
from pathlib import Path

import numpy as np


def prepare(module, image, directory, threads):
    sys.path.insert(0, str(module.resolve()))
    import ellipse_wallpaper as ew

    im = ew.read_image(image, (0, 0, 0))
    if im.width != im.height:
        raise ValueError("Use a square study with no borders")
    directory.mkdir(parents=True, exist_ok=True)
    for kind in ("clean", "detail"):
        path = directory / (kind + ".npy")
        if path.exists():
            raise FileExistsError(path)
        start = time.monotonic()
        a = ew.super_resolve(im, threads, kind)
        assert a.shape == (im.height * 4, im.width * 4, 3) and np.isfinite(a).all()
        ew.atomic_write(path, np.save, a)
        print(f"{kind} in {time.monotonic() - start:.1f} s", flush=True)
        del a


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path, help="Moonbloom repository directory")
    parser.add_argument("image", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--threads", type=int, default=6)
    a = parser.parse_args()
    prepare(a.module, a.image, a.directory, a.threads)
