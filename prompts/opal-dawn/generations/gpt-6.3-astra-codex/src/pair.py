"""Attach either score to the same silent frames. Keep exactly 15 s on both tracks."""

import argparse
import json
import subprocess
from pathlib import Path

import soundfile as sf
from scipy import signal


def attach(movie, score, dest):
    if dest.exists():
        raise FileExistsError(dest)
    a, rate = sf.read(score, always_2d=True)
    if rate != 48000 or a.shape != (720000, 2):
        raise ValueError("Need the finished 15.000 s stereo score")
    # 15 s at 44.1 kHz fits 646 AAC packets to within four samples. The MP4
    # edit list discards priming, and the encoder sees a periodic signal.
    stereo = signal.resample_poly(a, 147, 160, axis=0, padtype="wrap")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if len(stereo) != 661500:
        raise ValueError("Rate conversion truncated the mix")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-n",
        "-i",
        str(movie),
        "-f",
        "f32le",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-i",
        "pipe:0",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "288k",
        "-movflags",
        "+faststart",
        "-t",
        "15",
        "-metadata",
        "title=Opal Dawn",
        "-metadata",
        "comment=Golden wings and silk, an eight-bar Gaussian ellipse dance",
        str(dest),
    ]
    subprocess.run(cmd, input=stereo.astype("<f4").tobytes(), check=True)
    metadata = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-of",
            "json",
            "-show_entries",
            "stream=codec_name,width,height,avg_frame_rate,nb_frames,sample_rate,channels,duration:format=duration",
            str(dest),
        ]
    )
    audit = json.loads(metadata)
    if any(abs(float(s["duration"]) - 15.0) > 0.001 for s in audit["streams"]):
        raise ValueError("A stream did not have a 15-second timeline")
    print(dest, audit)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("movie", "score", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    attach(a.movie, a.score, a.out)
