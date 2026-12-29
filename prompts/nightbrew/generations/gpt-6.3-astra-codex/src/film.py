"""Render Nightbrew with a portable CPU rasterizer and pipe ordered RGB frames to FFmpeg."""

import os

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[variable] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

import argparse
import subprocess
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np
from astral import beam, condensate
from cauldron import Whirlpool
from cues import LENGTH, Cues
from elixir import bottle, simmer
from finish import Lens, steam
from fountain import Burst
from optics import Optics
from puppet import Alchemist
from stage import Stage


class Nightbrew:
    def __init__(self, painting, plates, size, oversample=1.0):
        self.n = int(size * oversample)
        self.output = size
        self.actor = Alchemist(
            painting, plates / "underpaint.png", plates / "shop.png", 2508 if self.n > 950 else 1881
        )
        self.potion = Whirlpool(self.n)
        self.burst = Burst()
        self.lens = Lens()

    def draw(self, t, audit=False):
        c = Cues(t)
        st = Stage(self.n, **c.view)
        fx = Optics(st, c)
        self.actor.play(st, c)
        self.potion.play(st, c)
        steam(st, c, fx)
        bottle(st, c, self.actor.spellpoint, fx)
        simmer(st, c, fx)
        beam(st, c, self.actor, fx)
        condensate(st, c, fx)
        fx.flush()
        self.burst.play(st, c, fx)
        if audit and (not np.isfinite(st.frame).all() or st.depth.min() < -1.0e4):
            raise RuntimeError(f"Uncovered or invalid pixel at {t}")
        image = self.lens.develop(st, c)
        if self.n != self.output:
            image = cv.resize(image, (self.output, self.output), interpolation=cv.INTER_AREA)
        return image

    def expose(self, moment, fps, shutter):
        """Integrate actual poses over a short, centered camera exposure."""
        if shutter == 0:
            return self.draw(moment, True)
        # The camera recoil and the fastest jets need more sampling. All
        # poses, including the negative sample at the opening, use cyclic time.
        t = moment % LENGTH
        samples = 5 if 9.23 < t < 11.47 else 3
        increment = shutter / (fps * samples)
        weighted = None
        for k in range(-(samples // 2), samples // 2 + 1):
            frame = self.draw(t + increment * k, True)
            # Accumulate in approximately linear light. Blending sRGB directly
            # would dim the fine highlights on a jet as it crosses a shadow.
            exposure = cv.multiply(frame, frame, dtype=cv.CV_32F)
            if weighted is None:
                weighted = exposure
            else:
                cv.add(weighted, exposure, dst=weighted)
        weighted *= 1.0 / samples
        cv.sqrt(weighted, dst=weighted)
        return cv.convertScaleAbs(weighted)


def initialize(painting, plates, size, oversample, fps, shutter):
    global stage, rate, angle
    np.seterr(invalid="raise", divide="raise", over="raise", under="ignore")
    stage = Nightbrew(painting, plates, size, oversample)
    rate = fps
    angle = shutter


def frame(i):
    return stage.expose(i / rate, rate, angle).tobytes()


def render(a):
    if a.output.exists():
        raise FileExistsError(a.output)
    count = round(LENGTH * a.fps)
    a.output.parent.mkdir(exist_ok=True, parents=True)
    partial = a.output.with_suffix(".partial.mp4")
    options = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s:v",
        f"{a.size}x{a.size}",
        "-r",
        str(a.fps),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        str(a.codec_threads),
        "-preset",
        a.preset,
        "-crf",
        str(a.crf),
        "-g",
        str(2 * a.fps),
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_range",
        "tv",
        "-movflags",
        "+faststart",
        str(partial),
    ]
    start = time.monotonic()
    initargs = (a.painting, a.plates, a.size, a.oversample, a.fps, a.shutter)
    # Keep worker memory bounded. Several independent renderers own separate
    # depth buffers. Only the parent writes frames, strictly in time order.
    with (
        ProcessPoolExecutor(a.workers, initializer=initialize, initargs=initargs) as pool,
        subprocess.Popen(options, stdin=subprocess.PIPE) as encoder,
    ):
        try:
            window = min(count, a.workers * 2)
            q = deque(pool.submit(frame, i) for i in range(window))
            for i in range(count):
                packet = q.popleft().result()
                if i + window < count:
                    q.append(pool.submit(frame, i + window))
                encoder.stdin.write(packet)
                if i == 0 or (i + 1) % a.fps == 0:
                    print(f"{i + 1}/{count} frames in {time.monotonic() - start:.1f}s", flush=True)
        finally:
            encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg failed to encode the video")
    partial.rename(a.output)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("painting", type=Path, help="2508 px replay of Nightbrew.zip")
    p.add_argument("plates", type=Path, help="directory of costume, shop and underpainting")
    p.add_argument("output", type=Path)
    p.add_argument("--size", type=int, default=1440)
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--codec-threads", type=int, default=3)
    p.add_argument("--crf", type=int, default=15)
    p.add_argument("--preset", default="medium")
    p.add_argument("--oversample", type=float, default=1.0)
    p.add_argument(
        "--shutter", type=float, default=0.0, help="Fraction of a frame to expose (0 for a single sample)"
    )
    p.add_argument("--stills", type=float, nargs="+")
    a = p.parse_args()
    if not 320 <= a.size <= 4096 or a.size % 2 or a.workers < 1 or not 1 <= a.oversample <= 3:
        p.error("Check size, number of workers and oversampling")
    if not (0 <= a.shutter <= 1 and 1 <= a.fps <= 240 and a.codec_threads >= 1):
        p.error("Check exposure, frame rate and encoder threads")
    return a


if __name__ == "__main__":
    cfg = arguments()
    if cfg.stills:
        initialize(cfg.painting, cfg.plates, cfg.size, cfg.oversample, cfg.fps, cfg.shutter)
        cfg.output.mkdir(exist_ok=True, parents=True)
        for moment in cfg.stills:
            im = stage.expose(moment, cfg.fps, cfg.shutter)
            out = cfg.output / f"{moment:06.3f}.png"
            cv.imwrite(str(out), cv.cvtColor(im, cv.COLOR_RGB2BGR))
            print(out, flush=True)
    else:
        render(cfg)
