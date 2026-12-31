"""Render one still, a short proof or the complete Opal Dawn loop from the studio cache."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
CHOSEN = "velvet-orbit"


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "task", choices=("still", "preview", "master", "score", "dance", "check")
    )
    p.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Studio directory containing paint and sources",
    )
    p.add_argument(
        "--out", type=Path, help="Fresh output folder, defaults to build/<task>"
    )
    p.add_argument(
        "--at", type=float, nargs="+", default=[5.1], help="Still times in seconds"
    )
    p.add_argument("--score", choices=(CHOSEN, "first-light"), default=CHOSEN)
    p.add_argument(
        "--blender", default="blender", help="Blender 5.2 executable for the dance task"
    )
    p.add_argument(
        "--silent",
        action="store_true",
        help="Leave music out of an editable Blender action",
    )
    a = p.parse_args()
    if a.silent and a.task != "dance":
        p.error("--silent applies to the dance task")
    if a.task == "still" and (
        not all(0 <= t < 15 for t in a.at)
        or len({f"{t:.3f}" for t in a.at}) != len(a.at)
    ):
        p.error("Use unique times in the interval from 0 to just under 15 seconds")
    return a


def run(*items):
    print("+", subprocess.list2cmdline([str(i) for i in items]), flush=True)
    subprocess.run([str(i) for i in items], check=True)


def script(name, *args):
    run(sys.executable, SRC / (name + ".py"), *args)


def build(a):
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["OPENCV_OPENCL_RUNTIME"] = "disabled"
    for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[name] = "1"
    root = a.root.resolve()
    paint = root / "paint"
    sources = root / "sources"
    out = (a.out or root / "build" / a.task).resolve()
    main = a.task == "master"
    movie = a.task in ("preview", "master")
    needed = []
    if a.task not in ("score", "dance"):
        needed.extend(
            paint / f
            for f in ("portrait.png", "tail.png", "wing.png", "pool.png", "arms.npz")
        )
    if movie or a.task == "score" or (a.task == "dance" and not a.silent):
        needed.append(sources / (a.score + ".wav"))
    model = root / "blender" / "output" / "Opal-Dawn.blend"
    if a.task == "dance":
        if not shutil.which(a.blender):
            raise FileNotFoundError("Pass the Blender executable using --blender")
        needed += [
            model,
            paint / "arms.npz",
            root / "blender" / "src" / "performance.py",
        ]
    missing = [str(p) for p in needed if not p.is_file()]
    if missing:
        raise FileNotFoundError(
            "Studio inputs missing. See README.md.\n" + "\n".join(missing)
        )
    if movie and not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise FileNotFoundError("Put ffmpeg and ffprobe on PATH before encoding")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(
            f"Refusing to overwrite a previous take. Choose a fresh --out folder. {out}"
        )
    out.mkdir(parents=True, exist_ok=True)
    if a.task == "still":
        script(
            "film",
            paint,
            out,
            "--size",
            1280,
            "--fps",
            60,
            "--oversample",
            1.0,
            "--shutter",
            0,
            "--stills",
            *a.at,
        )
        return
    if a.task == "check":
        script("check_dance", paint, "--samples", 3600)
        script("check_visibility", paint, "--samples", 900, "--height", 1088)
        return
    mix = out / "music" / (a.score + "-mix.wav")
    if not a.silent:
        script("score", sources, mix.parent, "--music", a.score)
    if a.task == "score":
        return
    if a.task == "dance":
        cache = out / "motion.npz"
        dest = out / "Opal-Dawn-Dance.blend"
        script("export_motion", paint, cache)

        def blender(scene, job, *params):
            run(
                a.blender,
                "--factory-startup",
                "-b",
                scene,
                "-t",
                "2",
                "--python-exit-code",
                "2",
                "-P",
                SRC / (job + ".py"),
                "--",
                *params,
            )

        sound = [] if a.silent else ["--score", mix]
        blender(model, "blender_action", root / "blender" / "src", cache, dest, *sound)
        blender(dest, "check_action", out / "checks.json", "--geometry", 1, "--soft", 1)
        return
    size, fps = (1920, 60) if main else (1280, 30)
    silent = out / "picture.mp4"
    dest = out / "Opal-Dawn.mp4"
    script(
        "film",
        paint,
        silent,
        "--size",
        size,
        "--fps",
        fps,
        "--workers",
        1,
        "--codec-threads",
        2,
        "--oversample",
        1.5 if main else 1.1,
        "--shutter",
        0.48 if main else 0,
        "--preset",
        "medium" if main else "veryfast",
        "--crf",
        14 if main else 15,
    )
    script("pair", silent, mix, dest)
    script("check_loop", dest, "--size", size, "--frames", fps * 15)
    if main:
        script("check_master", dest, paint, mix)


if __name__ == "__main__":
    build(cli())
