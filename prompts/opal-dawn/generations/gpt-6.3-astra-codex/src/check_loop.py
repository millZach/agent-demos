"""Decode every frame and the two-channel audio, measuring the real loop boundary."""

import argparse
import json
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np


def probe(path, frames, size):
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-of",
                "json",
                "-show_entries",
                "stream=codec_name,width,height,avg_frame_rate,nb_frames,sample_rate,channels,duration:format=duration",
                str(path),
            ]
        )
    )
    v, a = meta["streams"]
    if (
        v["codec_name"] != "h264"
        or v["width"] * 16 != 9 * size
        or v["height"] != size
        or int(v["nb_frames"]) != frames
        or v["avg_frame_rate"] != f"{frames // 15}/1"
    ):
        raise ValueError("Image format or frame count changed")
    if a["channels"] != 2 or a["codec_name"] != "aac":
        raise ValueError("Expected stereo AAC")
    if not all(abs(float(s["duration"]) - 15) < 0.001 for s in (v, a, meta["format"])):
        raise ValueError("Incorrect duration")
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    if not cap.isOpened():
        raise RuntimeError("OpenCV could not open the movie")
    cv.ocl.setUseOpenCL(False)
    cv.setNumThreads(1)
    n = 0
    first = last = None
    changes = []
    levels = []
    highlights = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv.resize(frame, (216, 384), interpolation=cv.INTER_AREA)
        if n == 0:
            first = frame.copy()
        else:
            changes.append(float(cv.absdiff(frame, last).mean()))
        levels.append(float(frame.mean()))
        highlights.append(float(np.mean(np.min(frame, 2) > 248)))
        n += 1
        last = frame
    cap.release()
    if n != frames or first is None or last is None or min(levels) < 12:
        raise ValueError("A frame was missing or dark")
    jump = float(cv.absdiff(last, first).mean())
    neighbors = changes[:10] + changes[-10:]
    # A cut would be a large, isolated excess over the same motion next to it.
    if jump > max(2.0, 2 * np.median(neighbors)):
        raise ValueError("A possible cut at the loop boundary")
    if min(changes) == 0 or jump == 0:
        raise ValueError("Unexpected duplicate frame")
    rate = int(a["sample_rate"])
    samples = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-f",
            "f32le",
            "-c:a",
            "pcm_f32le",
            "pipe:1",
        ]
    )
    pair = np.frombuffer(samples, dtype="<f4").reshape(-1, 2)
    padding = len(pair) - rate * 15
    if not 0 <= padding <= 4:
        raise ValueError("Unexpected audio length")
    pair = pair[: 15 * rate]
    windows = pair.reshape(150, -1, 2)
    minband = float(np.sqrt(np.mean(windows**2, axis=(1, 2))).min())
    excess = np.max(abs(pair))
    if not np.isfinite(pair).all() or minband < 0.001 or excess >= 1:
        raise ValueError("Clipped, silent or invalid audio")
    join = float(np.max(abs(pair[0] - pair[-1])))
    close = np.vstack((pair[-4410:], pair[:4410]))
    normal = float(np.percentile(abs(np.diff(close, axis=0)), 99.9))
    return {
        "name": path.name,
        "streams": meta["streams"],
        "decoded_frames": n,
        "join_mean_pixel_change": round(jump, 3),
        "local_mean_pixel_change": round(float(np.mean(neighbors)), 3),
        "largest_frame_change": [
            round(float(max(changes)), 3),
            round((np.argmax(changes) + 1) * 15 / frames, 4),
        ],
        "brightest_frame_white_fraction": round(max(highlights), 5),
        "audio_peak_dbfs": round(float(20 * np.log10(excess)), 3),
        "audio_join_change": round(join, 5),
        "local_p999_change": round(normal, 5),
        "aac_pad_samples_before_trim": padding,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--size", type=int, default=1920)
    p.add_argument("--frames", type=int, default=900)
    a = p.parse_args()
    print(json.dumps(probe(a.movie, a.frames, a.size), indent=2))
