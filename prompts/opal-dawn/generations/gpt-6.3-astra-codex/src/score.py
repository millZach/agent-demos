"""Cut two original Astra Sound takes to a continuous eight-bar, 128 BPM loop."""

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

RATE = 48000
LENGTH = 15 * RATE
HIT = 7.5


def read(directory, label):
    a, r = sf.read(directory / (label + ".wav"), always_2d=True)
    if r != RATE or a.shape[1] != 2 or not np.isfinite(a).all():
        raise ValueError("Expected a 48 kHz stereo take")
    return a


def cycle(rec, cue, seconds, overlap=0.34):
    """Use the material before the opening downbeat as the lead-in on repeat."""
    start = round(cue * RATE)
    length = round(seconds * RATE)
    window = round(overlap * RATE)
    if start < window or start + length > len(rec):
        raise ValueError("Not enough material on either side of the loop")
    out = rec[start : start + length].copy()
    a = out[-window:].copy()
    b = rec[start - window : start]
    # Interpolate linearly for nearly identical sounds, with equal power for
    # uncorrelated room, stereo effects and cymbals.
    rho = np.clip((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()), 0, 1)
    w = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, window)))[:, None]
    out[-window:] = (a * (1 - w) + b * w) / np.sqrt(
        (1 - w) ** 2 + w**2 + 2 * rho * w * (1 - w)
    )
    assert np.allclose(out[-1], rec[start - 1])
    return out


CUES = {"velvet-orbit": (1.892, 0.22, -14.7), "first-light": (1.901, 0.33, -16.5)}


def master(src, out, music):
    out.mkdir(exist_ok=True, parents=True)
    for name, (start, overlap, rms_db) in CUES.items():
        if music not in (name, "both"):
            continue
        take = read(src, name)
        mix = cycle(take, start, 15, overlap)
        mix *= 10 ** (rms_db / 20) / np.sqrt(np.mean(mix * mix))
        true_peak = np.max(abs(signal.resample_poly(mix, 4, 1, axis=0, padtype="wrap")))
        mix *= min(1, 10 ** (-1.7 / 20) / true_peak)
        path = out / (name + "-mix.wav")
        sf.write(path, mix, RATE, subtype="PCM_24")
        assert mix.shape == (LENGTH, 2) and np.isfinite(mix).all()
        delta = abs(mix[0] - mix[-1]).max()
        print(
            name,
            len(mix),
            "stereo samples, jump",
            round(delta, 5),
            "nearby 99th percentile",
            np.percentile(
                abs(np.diff(np.vstack((mix[-2400:], mix[:2400])), axis=0)), 99
            ).round(5),
            "rms dB",
            round(10 * np.log10(np.mean(mix**2)), 2),
        )
        assert delta < np.percentile(abs(np.diff(mix, axis=0)), 99.99)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--music", choices=(*CUES, "both"), default="both")
    a = p.parse_args()
    master(a.sources, a.out, a.music)
