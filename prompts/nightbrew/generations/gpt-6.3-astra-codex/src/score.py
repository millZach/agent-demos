"""Edit the six recorded stereo stems into a gapless 15 s score. No synthesizers."""

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

RATE = 48000
LENGTH = 15 * RATE
HIT = 9.375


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
    out[-window:] = (a * (1 - w) + b * w) / np.sqrt((1 - w) ** 2 + w**2 + 2 * rho * w * (1 - w))
    assert np.allclose(out[-1], rec[start - 1])
    return out


def stamp(track, cue_sec, clip, peak_db, peak_at=0.0, speed=1.0, pan=0.0):
    if speed != 1:
        clip = signal.resample_poly(clip, 1000, round(speed * 1000), axis=0)
    clip = clip.copy() * 10 ** (peak_db / 20) / np.max(abs(clip))
    clip *= np.sqrt(np.array([1 - pan, 1 + pan]))
    fade = min(800, len(clip) // 3)
    ramp = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
    clip[:fade] *= ramp[:, None]
    clip[-fade:] *= ramp[::-1, None]
    idx = (round((cue_sec - peak_at / speed) * RATE) + np.arange(len(clip))) % len(track)
    track[idx] += clip


def design(src):
    fx = np.zeros((LENGTH, 2))
    boiling = read(src, "boil")
    # The bed should suggest liquid close to the camera, not a second bassline.
    wet = signal.sosfilt(signal.butter(2, 135, "highpass", fs=RATE, output="sos"), boiling, axis=0)
    stamp(fx, 0.15, wet, -19.7)
    stamp(fx, 6.35, wet[:, ::-1], -16.8, speed=1.12)
    stamp(fx, 12.35, wet[: round(RATE * 2.1)], -20, speed=0.9)
    pop = read(src, "pop")
    stamp(fx, 2.8125, pop, -13.7, 0.11, 1.0, 0.42)
    stamp(fx, 3.046875, pop, -27, 0.11, 0.88, -0.40)
    stamp(fx, 3.86, read(src, "pour"), -15.7, 0.76, 0.83, 0.17)
    stamp(fx, 5.82, pop, -20, 0.11, 1.23, 0.15)
    stamp(fx, 7.5, pop, -17.8, 0.11, 0.70, -0.16)
    rush = read(src, "rush")
    stamp(fx, HIT, rush, -10.3, 0.81, 0.94)
    stamp(fx, 10.83, rush[round(0.78 * RATE) :], -17.5, 0.03, 1.25, -0.17)
    return fx


def master(src, out, music="syrup"):
    out.mkdir(parents=True, exist_ok=True)
    effects = design(src)
    for name, cut in [("orbit", 1.875), ("syrup", 3.125)]:
        if music not in (name, "both"):
            continue
        bed = cycle(read(src, name), cut, 15)
        # Measured 1.875 s and 2.5 s bar lengths. Align both drops at 9.375 s.
        bed *= 10 ** (-16.6 / 20) / np.sqrt(np.mean(bed * bed))
        mix = bed + effects
        true_peak = np.max(abs(signal.resample_poly(mix, 4, 1, axis=0, padtype="wrap")))
        mix *= min(1.25, 10 ** (-1.6 / 20) / true_peak)
        path = out / (name + "-mix.wav")
        sf.write(path, mix, RATE, subtype="PCM_24")
        delta = abs(mix[0] - mix[-1]).max()
        print(
            name,
            len(mix),
            "samples, jump",
            round(delta, 5),
            "nearby 99th percentile",
            np.percentile(abs(np.diff(np.vstack((mix[-2400:], mix[:2400])), axis=0)), 99).round(5),
            "rms dB",
            round(10 * np.log10(np.mean(mix**2)), 2),
        )
        assert delta < np.percentile(abs(np.diff(mix, axis=0)), 99.99)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stems", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--music", choices=("orbit", "syrup", "both"), default="syrup")
    a = p.parse_args()
    master(a.stems, a.out, a.music)
