"""Render a small proof, a 15-second preview or the 60 fps master from the project plates."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent


def run(name, *args):
    subprocess.run([sys.executable, "-u", str(SRC / name), *map(str, args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=["proof", "preview", "master"], nargs="?", default="proof")
    parser.add_argument("--sources", type=Path, default=SRC.parent / "sources")
    parser.add_argument("--out", type=Path, help="Fresh output directory")
    parser.add_argument("--workers", type=int, default=4)
    cfg = parser.parse_args()
    src = cfg.sources.resolve()
    out = (cfg.out or Path("build") / cfg.version).resolve()
    paint = src / "paint.png"
    needs = ["paint.png", "shop.png", "underpaint.png", "robe.png"]
    if cfg.version != "proof":
        needs += ["syrup.wav", "pop.wav", "pour.wav", "boil.wav", "rush.wav"]
        for dependency in ("ffmpeg", "ffprobe"):
            if not shutil.which(dependency):
                parser.error(f"Missing {dependency} on PATH.")
    for plate in needs:
        if not (src / plate).is_file():
            parser.error(f"Missing {plate} in {src}. Use the local project asset folder.")
    if cfg.workers < 1:
        parser.error("Use at least one worker.")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("Choose an empty --out folder to keep existing renders.")
    out.mkdir(parents=True, exist_ok=True)
    run("check_camera.py", paint, src)
    if cfg.version == "proof":
        run("check_rig.py", paint, src, out / "wrist.png")
        run(
            "film.py",
            paint,
            src,
            out,
            "--size",
            800,
            "--fps",
            60,
            "--shutter",
            0.4,
            "--stills",
            0,
            2.8,
            4.75,
            7.88,
            9.75,
            10.25,
            11.262,
            14.983333,
            15,
        )
        if (out / "00.000.png").read_bytes() != (out / "15.000.png").read_bytes():
            raise RuntimeError("Closing exposure differs from the opening.")
        print("Opening matches closing exposure.", out)
        return
    if cfg.version == "preview":
        size, fps, scale, shutter, crf, preset = 800, 30, 1.0, 0.0, 17, "fast"
    else:
        size, fps, scale, shutter, crf, preset = 1440, 60, 1.5, 0.40, 15, "medium"
    silent = out / "picture.mp4"
    film = out / "Nightbrew.mp4"
    run("score.py", src, out, "--music", "syrup")
    run(
        "film.py",
        paint,
        src,
        silent,
        "--size",
        size,
        "--fps",
        fps,
        "--workers",
        cfg.workers,
        "--oversample",
        scale,
        "--shutter",
        shutter,
        "--crf",
        crf,
        "--preset",
        preset,
        "--codec-threads",
        3,
    )
    run("pair.py", silent, out / "syrup-mix.wav", film)
    run("check_loop.py", film, "--size", size, "--frames", 15 * fps)
    print(film)


if __name__ == "__main__":
    main()
