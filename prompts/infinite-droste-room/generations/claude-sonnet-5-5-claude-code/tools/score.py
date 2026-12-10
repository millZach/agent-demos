"""The film's music: one waltz that each reality plays again on its own instruments.

  python tools/score.py        writes film/audio/waltz.m4a

Synthesised from scratch (no samples, no services). The loop is circular, and the file carries
PAD seconds of wrap-around on both ends, so the player loops [PAD, PAD + 45] with no gap.
"""
from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, sosfilt

SR, DUR = 48000, 45
L = SR * DUR
# film seconds at which the camera passes through each glass (window.__film.switches)
P = [1.7168, 10.3015, 19.4341, 28.9509, 38.2814]
# section s starts at pass s, and plays inside reality (s + 1) % 5
WALNUT, BLUEPRINT, MARBLE, GREENHOUSE, PRISM = range(5)
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(7)

SEMI = {"C": 0, "C#": 1, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def hz(name: str, up: int = 0) -> float:
    m = 12 * (int(name[-1]) + 1 + up) + SEMI[name[:-1]]
    return 440 * 2 ** ((m - 69) / 12)


class Grid:
    """Beats that stretch with the camera, so that every pass lands on a downbeat."""

    def __init__(self, per: int):
        i = np.arange(-6, 12)
        self.per = per
        self.beats = i * per
        self.times = np.array([P[k % 5] + DUR * (k // 5) for k in i])
        self.f = PchipInterpolator(self.beats, self.times)

    def t(self, sec: int, beat: float) -> float:
        return float(self.f(sec * self.per + beat))

    def span(self, sec: int, beat: float, beats: float) -> float:
        return self.t(sec, beat + beats) - self.t(sec, beat)


# ---------------------------------------------------------------------------- mixing
class Mix:
    """A circular 45 s stereo buffer: tails that run past the end land at the start."""

    def __init__(self):
        self.dry = np.zeros((2, L))
        self.room = np.zeros((2, L))
        self.hall = np.zeros((2, L))

    def add(self, sig, t, gain=1.0, pan=0.0, room=0.0, hall=0.0):
        if sig.ndim == 1:
            a = (pan + 1) * np.pi / 4
            sig = np.stack([sig * np.cos(a), sig * np.sin(a)]) * np.sqrt(2)
        idx = (int(round(t * SR)) + np.arange(sig.shape[1])) % L
        sig = sig * gain
        self.dry[:, idx] += sig
        if room:
            self.room[:, idx] += sig * room
        if hall:
            self.hall[:, idx] += sig * hall

    def render(self):
        return self.dry + wet(self.room, ROOM) + wet(self.hall, HALL)


def sos(kind, freq, order=2):
    return butter(order, freq, kind, fs=SR, output="sos")


def circular_filter(x, s):
    pre = SR
    return sosfilt(s, np.concatenate([x[..., -pre:], x], axis=-1))[..., pre:]


def impulse(rt, bright, predelay):
    n = int(rt * 1.2 * SR)
    t = np.arange(n) / SR
    out = []
    for _ in range(2):
        noise = rng.standard_normal(n)
        low = sosfilt(sos("low", 1800), noise)
        y = low * 10 ** (-3 * t / rt) + (noise - low) * bright * 10 ** (-3 * t / (rt * 0.45))
        y[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        y = np.concatenate([np.zeros(int(predelay * SR)), y])
        out.append(y / np.sqrt(np.sum(y**2)))
    return np.stack(out)


ROOM = impulse(1.1, 0.5, 0.008)
HALL = impulse(3.2, 0.35, 0.028)


def wet(bus, ir):
    if not bus.any():
        return bus
    return np.fft.irfft(np.fft.rfft(bus, L) * np.fft.rfft(ir, L), L)


# ---------------------------------------------------------------------------- instruments
def clock(seconds):
    return np.arange(int(seconds * SR)) / SR


def attack(y, seconds):
    n = max(1, int(seconds * SR))
    y[..., :n] *= np.linspace(0, 1, n)
    return y


def fade_out(y, seconds):
    n = min(y.shape[-1], int(seconds * SR))
    y[..., -n:] *= np.linspace(1, 0, n)
    return y


def noise(seconds):
    return rng.standard_normal(int(seconds * SR))


def partials(t, f, spec):
    """spec: (ratio, amplitude, decay seconds)."""
    y = np.zeros_like(t)
    for ratio, amp, dec in spec:
        if f * ratio < 15000:
            y += amp * np.sin(2 * np.pi * f * ratio * t + rng.uniform(0, 0.4)) * np.exp(-t / dec)
    return y


def musicbox(f):
    t = clock(2.4)
    y = partials(t, f, [(1, 1, 0.85), (1.003, 0.35, 0.7), (2, 0.2, 0.35), (3.0, 0.06, 0.2), (6.27, 0.16, 0.06)])
    click = sosfilt(sos("band", [2500, 7000]), noise(0.004))
    y[: len(click)] += click * 0.12
    return fade_out(attack(y, 0.0015), 0.3) * 0.55


def piano(f, held, soft=1.0):
    t = clock(held + 0.7)
    y = np.zeros_like(t)
    for k in range(1, 12):
        fk = k * f * np.sqrt(1 + 3e-4 * k * k)
        if fk > 7000:
            break
        amp = k**-1.9 * soft ** (k - 1)
        dec = 2.4 / k**0.8 * (220 / f) ** 0.3
        for cents in (-0.7, 0.6):
            y += amp * 0.5 * np.sin(2 * np.pi * fk * 2 ** (cents / 1200) * t + rng.uniform(0, 6.28)) * (
                0.7 * np.exp(-t / (dec * 0.35)) + 0.3 * np.exp(-t / (dec * 1.8))
            )
    thud = sosfilt(sos("low", 900), noise(0.02)) * np.linspace(1, 0, int(0.02 * SR))
    y[: len(thud)] += thud * 0.12
    off = t > held
    y[off] *= np.exp(-(t[off] - held) / 0.14)
    return fade_out(attack(y, 0.006), 0.1) * 0.7


def pluck(f, held, bright=1.0):
    t = clock(held + 0.35)
    y = np.zeros_like(t)
    for k in range(1, 20):
        if k * f > 9000:
            break
        y += np.sin(2 * np.pi * k * f * t) / k**1.15 * np.exp(-t * (2.2 + 2.6 * (k - 1) / bright))
    off = t > held
    y[off] *= np.exp(-(t[off] - held) / 0.08)
    return fade_out(attack(y, 0.003), 0.05) * 0.5


def harp(f, ring=2.6):
    t = clock(ring)
    y = np.zeros_like(t)
    for k in range(1, 14):
        if k * f > 9000:
            break
        amp = abs(np.sin(np.pi * k * 0.19)) / k**1.5
        y += amp * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (0.9 + 0.65 * (k - 1)) * (f / 440) ** 0.25)
    return fade_out(attack(y, 0.004), 0.4) * 0.85


def marimba(f):
    t = clock(1.4)
    d = (330 / f) ** 0.4
    y = partials(t, f, [(1, 1, 0.42 * d), (3.93, 0.22, 0.07), (9.2, 0.07, 0.025)])
    knock = sosfilt(sos("band", [500, 2500]), noise(0.012))
    y[: len(knock)] += knock * 0.1
    return fade_out(attack(y, 0.004), 0.2) * 0.62


def kalimba(f):
    t = clock(2.0)
    y = partials(t, f, [(1, 1, 0.75), (2.0, 0.12, 0.3), (5.4, 0.26, 0.05), (8.9, 0.07, 0.03)])
    nail = sosfilt(sos("band", [1500, 5000]), noise(0.006))
    y[: len(nail)] += nail * 0.09
    return fade_out(attack(y, 0.002), 0.3) * 0.58


def glass(f, ring=3.4):
    t = clock(ring)
    y = partials(t, f, [(1, 0.8, 1.5), (1.0045, 0.35, 1.3), (2.01, 0.22, 0.8), (3.0, 0.1, 0.5), (4.17, 0.09, 0.28), (5.43, 0.05, 0.18)])
    return fade_out(attack(y, 0.008), 0.8) * 0.5


def swellenv(t, held, rise, fall):
    env = np.minimum(1, t / rise)
    env = 0.5 - 0.5 * np.cos(np.pi * env)
    off = t > held
    env[off] *= 0.5 + 0.5 * np.cos(np.pi * np.minimum(1, (t[off] - held) / fall))
    return env


def strings(f, held, rise=0.5, fall=0.9, cutoff=2000, formants=None):
    """Stereo detuned section. With formants it turns into a small wordless choir."""
    t = clock(held + fall)
    out = np.zeros((2, len(t)))
    for voice, cents in enumerate((-8, -2, 3, 9)):
        vib = 1 + 0.0032 * np.sin(2 * np.pi * (4.6 + voice * 0.37) * t + voice) * np.minimum(1, t / 0.8)
        phase = 2 * np.pi * np.cumsum(f * 2 ** (cents / 1200) * vib) / SR
        y = np.zeros_like(t)
        for k in range(1, 18):
            fk = k * f
            if fk > 7000:
                break
            amp = 1 / k / np.sqrt(1 + (fk / cutoff) ** 4)
            if formants:
                amp *= 0.15 + sum(g * np.exp(-(((fk - c) / w) ** 2)) for c, w, g in formants)
            y += amp * np.sin(k * phase + rng.uniform(0, 6.28))
        out[voice % 2] += y
    return out * swellenv(t, held, rise, fall) * 0.22


AH = [(650, 180, 1.6), (1080, 200, 0.9), (2650, 400, 0.35)]
OO = [(380, 150, 2.0), (800, 220, 0.8)]


def bass(f, held):
    t = clock(held + 0.3)
    y = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.3) + 0.1 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.15)
    y *= np.exp(-t / 1.4)
    off = t > held
    y[off] *= np.exp(-(t[off] - held) / 0.09)
    return fade_out(attack(y, 0.012), 0.08) * 0.55


def hiss(seconds, band, decay, rise=0.001):
    t = clock(seconds)
    y = sosfilt(sos("band", band), noise(seconds)) * np.exp(-t / decay)
    return fade_out(attack(y, rise), seconds * 0.2)


# ---------------------------------------------------------------- direction 1: nesting waltz
# One 6-bar waltz in D minor. Each reality plays it again on new instruments, and the
# dominant at the end of each phrase resolves exactly as the camera goes through the glass.
THEME = [
    (0, "A4", 1), (1, "D5", 1), (2, "F5", 1),
    (3, "G5", 1.5), (4.5, "F5", 0.5), (5, "D5", 1),
    (6, "E5", 2), (8, "C#5", 1),
    (9, "D5", 1), (10, "A4", 2),
    (12, "F5", 1), (13, "A5", 1), (14, "G5", 1),
    (15, "E5", 1), (16, "C#5", 1), (17, "G#4", 1),
]
BARS = [
    ("D2", ["F3", "A3", "D4"]),
    ("G2", ["G3", "Bb3", "D4"]),
    ("A2", ["G3", "C#4", "E4"]),
    ("D2", ["F3", "A3", "D4"]),
    ("Bb1", ["F3", "Bb3", "D4"]),
    ("A1", ["G3", "C#4", "E4"]),
]


def waltz():
    g = Grid(18)
    m = Mix()
    for sec in range(5):
        reality = (sec + 1) % 5
        human = lambda: rng.uniform(-0.006, 0.006)
        for beat, note, length in THEME:
            t, held = g.t(sec, beat) + human(), g.span(sec, beat, length)
            accent = 1.0 if beat % 3 == 0 else 0.82
            if reality == WALNUT:
                m.add(musicbox(hz(note, 1)), t, 0.5 * accent, -0.08, room=0.35, hall=0.12)
            elif reality == BLUEPRINT:
                m.add(pluck(hz(note), held * 0.8, 1.6), t, 0.62 * accent, -0.15, room=0.3)
                m.add(pluck(hz(note, 1), held * 0.4, 0.8), t + g.span(sec, beat, 0.5), 0.13, 0.4, hall=0.4)
            elif reality == MARBLE:
                m.add(strings(hz(note), held * 0.96, 0.09, 0.28, 3200), t, 0.8 * accent, 0, hall=0.55)
                m.add(strings(hz(note, -1), held * 0.96, 0.12, 0.28, 1800), t, 0.35, 0, hall=0.4)
            elif reality == GREENHOUSE:
                m.add(kalimba(hz(note, 1)), t, 0.56 * accent, 0.12, room=0.35, hall=0.2)
                if length >= 1.5:
                    m.add(strings(hz(note), held * 0.9, 0.2, 0.3, 1500, OO), t, 0.55, -0.2, hall=0.5)
            else:
                m.add(glass(hz(note, 1)), t, 0.55 * accent, 0.1, hall=0.6)
                m.add(strings(hz(note), held, 0.15, 0.5, 3000, AH), t, 0.55, 0, hall=0.7)
        for bar, (low, chord) in enumerate(BARS):
            b = bar * 3
            beat_s = g.span(sec, b, 1)
            if reality == WALNUT:
                m.add(piano(hz(low), beat_s * 1.4, 0.7), g.t(sec, b), 0.5, -0.2, room=0.2)
                for k in (1, 2):
                    for i, n in enumerate(chord):
                        m.add(piano(hz(n), beat_s * 0.55, 0.62), g.t(sec, b + k) + i * 0.012, 0.27, 0.05 + i * 0.1, room=0.25)
                for n in chord:
                    m.add(strings(hz(n), beat_s * 2.9, 0.5, 0.7, 900), g.t(sec, b), 0.09, 0, hall=0.35)
            elif reality == BLUEPRINT:
                m.add(bass(hz(low), beat_s * 0.9), g.t(sec, b), 0.55)
                for k in (1, 2):
                    for i, n in enumerate(chord):
                        m.add(pluck(hz(n), beat_s * 0.22, 0.9), g.t(sec, b + k), 0.26, (i - 1) * 0.5, room=0.3)
                for n in chord:
                    m.add(strings(hz(n), beat_s * 2.9, 0.3, 0.5, 1300), g.t(sec, b), 0.12, 0, hall=0.35)
                for e in range(6):  # drafting-pencil ticks in eighths
                    m.add(hiss(0.05, [5000, 9500], 0.008), g.t(sec, b + e / 2), 0.09 if e % 2 else 0.15, 0.35 if e % 2 else -0.35, room=0.2)
            elif reality == MARBLE:
                tones = [hz(chord[0]), hz(chord[1]), hz(chord[2]), hz(chord[0], 1), hz(chord[2]), hz(chord[1])]
                m.add(bass(hz(low), beat_s * 2.6), g.t(sec, b), 0.42, hall=0.2)
                for e, f in enumerate(tones):
                    m.add(harp(f), g.t(sec, b + e / 2), 0.3, -0.45 + 0.18 * e, hall=0.4)
                for n in chord:
                    m.add(strings(hz(n), beat_s * 2.9, 0.35, 0.6, 1400), g.t(sec, b), 0.2, 0, hall=0.45)
            elif reality == GREENHOUSE:
                m.add(marimba(hz(low, 1)), g.t(sec, b), 0.6, -0.15, room=0.3)
                for k in (1, 2):
                    for i, n in enumerate(chord[1:]):
                        m.add(marimba(hz(n)), g.t(sec, b + k) + i * 0.01, 0.24, 0.3 - 0.5 * i, room=0.4)
                for e in range(6):
                    m.add(hiss(0.09, [3500, 8000], 0.022, 0.012), g.t(sec, b + e / 2), 0.05 if e % 2 else 0.085, 0.45, room=0.3)
                for n in chord:
                    m.add(strings(hz(n), beat_s * 2.8, 0.5, 0.7, 1100), g.t(sec, b), 0.14, 0, hall=0.4)
            else:
                m.add(bass(hz(low), beat_s * 2.8), g.t(sec, b), 0.6, hall=0.15)
                for n in chord:
                    m.add(strings(hz(n), beat_s * 2.9, 0.4, 0.9, 2400, AH), g.t(sec, b), 0.34, 0, hall=0.7)
                for e, n in enumerate([chord[0], chord[1], chord[2], chord[1], chord[2], chord[0]]):
                    m.add(glass(hz(n, 1 if e < 3 else 2), 1.6), g.t(sec, b + e / 2), 0.1, 0.7 if e % 2 else -0.7, hall=0.6)
    return m.render()


PAD = 0.5


def master(y, gain):
    y = circular_filter(y, sos("high", 32)) * gain
    over = np.abs(y) > 0.7
    y[over] = np.sign(y[over]) * (0.7 + 0.25 * np.tanh((np.abs(y[over]) - 0.7) / 0.25))
    return y


def write_wav(path, y):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1).T * 32767).astype("<i2").tobytes())


def loudness(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    summary = out[out.rindex("Summary:"):]
    pick = lambda key: float(summary.split(key)[1].split()[0])
    return pick("I:"), pick("Peak:")


def main(target=-17.0):
    y = waltz()
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "waltz.wav"
        write_wav(wav, master(y, 0.5 / np.abs(y).max()))
        gain = 0.5 / np.abs(y).max() * 10 ** ((target - loudness(wav)[0]) / 20)
        done = master(y, gain)
        write_wav(wav, done)
        got, peak = loudness(wav)
        pad = int(PAD * SR)
        write_wav(wav, np.concatenate([done[:, -pad:], done, done[:, :pad]], axis=1))
        out = ROOT / "film" / "audio" / "waltz.m4a"
        out.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", str(out)], check=True)
    print(f"{out.name}: {got:.1f} LUFS, peak {peak:.1f} dBFS, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
