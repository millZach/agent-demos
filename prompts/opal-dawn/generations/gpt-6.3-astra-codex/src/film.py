"""Render Opal Dawn with a portable CPU rasterizer and pipe ordered RGB frames to FFmpeg."""

import os

for variable in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OMP_NUM_THREADS",
    "NUMBA_NUM_THREADS",
):
    os.environ[variable] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

import argparse
import math
import subprocess
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

LENGTH = 15.0
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


class Camera:
    def __init__(self, painting, size, oversample=1.0):
        from dance import Opal

        self.scene = Opal(painting, round(size * oversample / 16) * 16)
        self.output = (size * 9 // 16, size)

    def draw(self, t, sample=(0.0, 0.0)):
        image = self.scene.render(t % LENGTH, sample)
        if image.shape[1::-1] != self.output:
            image = cv.resize(image, self.output, interpolation=cv.INTER_AREA)
        if image.dtype != np.uint8 or image.shape != (*self.output[::-1], 3):
            raise ValueError("Unexpected film frame format")
        return image

    def expose(self, moment, fps, shutter):
        """Integrate actual poses over a short, centered camera exposure."""
        if shutter == 0:
            return self.draw(moment)
        # The wing unfurl gets extra temporal samples. All
        # poses, including the negative sample at the opening, use cyclic time.
        t = moment % LENGTH
        samples = 5 if 7.22 < t < 8.33 else 3
        increment = shutter / (fps * samples)
        weighted = None
        for k in range(-(samples // 2), samples // 2 + 1):
            # A centered, deterministic sub-pixel pattern removes stair steps
            # on the fine gold seams and nail edges without per-frame noise.
            theta = 2 * math.pi * k / samples + 0.21
            sample = (0.32 * math.cos(theta), 0.32 * math.sin(theta))
            frame = self.draw(t + increment * k, sample)
            # Accumulate in approximately linear light. Blending sRGB directly
            # would dim the fine highlights on a plume as it crosses a shadow.
            exposure = cv.multiply(frame, frame, dtype=cv.CV_32F)
            if weighted is None:
                weighted = exposure
            else:
                cv.add(weighted, exposure, dst=weighted)
        weighted *= 1.0 / samples
        cv.sqrt(weighted, dst=weighted)
        return cv.convertScaleAbs(weighted)


def initialize(painting, size, oversample, fps, shutter):
    global stage, rate, angle
    np.seterr(invalid="raise", divide="raise", over="raise", under="ignore")
    stage = Camera(painting, size, oversample)
    rate = fps
    angle = shutter


def frame(i):
    return stage.expose(i / rate, rate, angle).tobytes()


def packets(workers, initargs, count):
    # One process can pass RGB buffers straight to the CPU encoder, without
    # serialising a full-resolution frame through a multiprocessing queue.
    if workers == 1:
        initialize(*initargs)
        for i in range(count):
            yield frame(i)
        return
    with ProcessPoolExecutor(
        workers, initializer=initialize, initargs=initargs
    ) as pool:
        window = min(count, workers * 2)
        q = deque(pool.submit(frame, i) for i in range(window))
        for i in range(count):
            yield q.popleft().result()
            if i + window < count:
                q.append(pool.submit(frame, i + window))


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
        f"{a.size * 9 // 16}x{a.size}",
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
    initargs = (a.painting, a.size, a.oversample, a.fps, a.shutter)
    with subprocess.Popen(options, stdin=subprocess.PIPE) as encoder:
        try:
            for i, packet in enumerate(packets(a.workers, initargs, count)):
                encoder.stdin.write(packet)
                if i == 0 or (i + 1) % a.fps == 0:
                    print(
                        f"{i + 1}/{count} frames in {time.monotonic() - start:.1f}s",
                        flush=True,
                    )
        finally:
            encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg failed to encode the video")
    partial.rename(a.output)


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "painting", type=Path, help="directory of 3344 px Moonbloom portrait replays"
    )
    p.add_argument("output", type=Path)
    p.add_argument("--size", type=int, default=1920)
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--codec-threads", type=int, default=2)
    p.add_argument("--crf", type=int, default=15)
    p.add_argument("--preset", default="medium")
    p.add_argument("--oversample", type=float, default=1.5)
    p.add_argument(
        "--shutter",
        type=float,
        default=0.48,
        help="Fraction of a frame to expose (0 for a single sample)",
    )
    p.add_argument("--stills", type=float, nargs="+")
    a = p.parse_args()
    if (
        not 320 <= a.size <= 4096
        or a.size % 32
        or a.workers < 1
        or not 1 <= a.oversample <= 3
    ):
        p.error("Check size, number of workers and oversampling")
    if not (0 <= a.shutter <= 1 and 1 <= a.fps <= 240 and a.codec_threads >= 1):
        p.error("Check exposure, frame rate and encoder threads")
    return a


if __name__ == "__main__":
    cfg = arguments()
    if cfg.stills:
        initialize(cfg.painting, cfg.size, cfg.oversample, cfg.fps, cfg.shutter)
        cfg.output.mkdir(exist_ok=True, parents=True)
        for moment in cfg.stills:
            im = stage.expose(moment, cfg.fps, cfg.shutter)
            out = cfg.output / f"{moment:06.3f}.png"
            cv.imwrite(str(out), cv.cvtColor(im, cv.COLOR_RGB2BGR))
            print(out, flush=True)
    else:
        render(cfg)
