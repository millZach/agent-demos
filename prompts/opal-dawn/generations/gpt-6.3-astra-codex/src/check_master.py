"""Independently resample the saved film and compare it to the pose and score sources."""

import argparse
import json
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
import soundfile as sf
from scipy import signal

from film import Camera


def decode(movie, stream, options):
    return subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "2",
            "-i",
            str(movie),
            "-map",
            "0:" + stream + ":0",
            *options,
            "pipe:1",
        ]
    )


def confirm(movie, painting, score):
    stamps = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_packets",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "json",
            str(movie),
        ]
    )
    pts = np.sort([float(p["pts_time"]) for p in json.loads(stamps)["packets"]])
    assert len(pts) == 900
    error = max(abs(pts - np.arange(900) / 60))
    assert error < 1.0e-6
    frames = [0, 35, 86, 267, 307, 436, 451, 482, 568, 685, 798, 899]
    select = "+".join(f"eq(n\\,{i})" for i in frames)
    buf = decode(
        movie,
        "v",
        [
            "-vf",
            "select="
            + select
            + ",scale=in_color_matrix=bt709:out_range=pc,format=rgb24",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
        ],
    )
    decoded = np.frombuffer(buf, np.uint8).reshape((len(frames), 1920, 1080, 3))
    cam = Camera(painting, 1920, 1.5)
    matches = []
    for k, num in enumerate(frames):
        expected = cam.expose(num / 60.0, 60, 0.48)
        if num == 0:
            assert np.array_equal(expected, cam.expose(15, 60, 0.48))
        psnr = cv.PSNR(decoded[k], expected)
        matches.append(round(psnr, 3))
    assert min(matches) > 31, matches
    ribbon = cam.scene.arms
    deviations = []
    for beat, side in ((2, 0), (6, 1), (10, 0), (14, 1), (22, 0), (26, 1), (30, 0)):
        second = 15 * beat / 32
        gap = ribbon.light.path(second)[:2] - ribbon.history(second)[side, 1, :2]
        deviations.append(round(float(np.linalg.norm(gap)), 6))
    assert max(deviations) < 0.001
    del cam, buf, decoded
    pcm = np.frombuffer(
        decode(movie, "a", ["-f", "f32le", "-c:a", "pcm_f32le"]), "<f4"
    ).reshape(-1, 2)
    reference, rate = sf.read(score, always_2d=True)
    assert reference.shape == (720000, 2) and rate == 48000
    target = signal.resample_poly(reference, 147, 160, axis=0, padtype="wrap")
    pcm = pcm[: len(target)]
    assert pcm.shape == target.shape
    peaks = np.max(abs(signal.resample_poly(pcm, 4, 1, axis=0, padtype="wrap")))
    match = [np.corrcoef(pcm[:, i], target[:, i])[0, 1] for i in range(2)]
    assert min(match) > 0.985 and peaks < 1.0
    return {
        "max_pts_error_s": round(float(error), 8),
        "matching_frame_count": len(frames),
        "sampled_rgb_psnr_db": dict(zip(frames, matches)),
        "first_pose_equals_exposure_at_15s": True,
        "index_catch_offsets": deviations,
        "score_reference": score.name,
        "score_correlation_per_channel": np.round(match, 6).tolist(),
        "audio_true_peak_db": round(float(20 * np.log10(peaks)), 3),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("movie", "painting", "score"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    print(json.dumps(confirm(a.movie, a.painting, a.score), indent=2))
