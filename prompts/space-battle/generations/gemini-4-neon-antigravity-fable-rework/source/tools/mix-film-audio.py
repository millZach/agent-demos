#!/usr/bin/env python3
"""Build the highlight film's soundtrack from the cue list the film emitted.

    python3 tools/mix-film-audio.py --events exports/v4/events.json --out exports/v4/mix.wav

`tools/record-film.mjs --events` writes every sound cue with its film time, so the mix is locked to
the picture by construction: re-time a shot, re-render, re-run this, and the sound follows.

The score is a slice of public/audio/score_battle.mp3 chosen so its final hit lands on the
Citadel's detonation. Every effect is cut from the game's own sound stems in public/audio; only
the sub-bass under the explosions and the title thump are synthesised here.
The mix is levelled to a loudness target with one static gain and a look-ahead true-peak limiter,
so its dynamics survive; nothing is compressed to reach the number.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile

SR = 48000
ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "public" / "audio"
rng = np.random.default_rng(20261207)


# ----------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------
def db(x):
    return 10.0 ** (x / 20.0)


def load(path, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.6f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.6f}"]
    cmd += ["-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def secs(n):
    return np.arange(int(round(n * SR))) / SR


def sweep(f0, f1, dur, curve=1.0):
    """Phase of a tone gliding f0 -> f1 (exponential glide; curve bends it early or late)."""
    t = secs(dur)
    u = (t / max(dur, 1e-9)) ** curve
    f = f0 * (f1 / f0) ** u
    return 2 * np.pi * np.cumsum(f) / SR


def ar(n, attack, tau):
    """Attack then exponential decay envelope, n samples."""
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-5)) * np.exp(-np.maximum(0, t - attack) / tau)


def bell(n, centre=0.5, width=0.2):
    u = np.arange(n) / max(n - 1, 1)
    return np.exp(-0.5 * ((u - centre) / width) ** 2)


def fade(x, a=0.004, r=0.01):
    """Linear fade in over `a` seconds and out over `r`; mono or stereo."""
    n = len(x)
    na, nr = min(n // 2, int(a * SR)), min(n // 2, int(r * SR))
    y = x.copy()
    shape = (-1,) + (1,) * (x.ndim - 1)
    if na > 0:
        y[:na] *= np.linspace(0, 1, na).reshape(shape)
    if nr > 0:
        y[-nr:] *= np.linspace(1, 0, nr).reshape(shape)
    return y


def filt(x, kind, freq, order=2):
    sos = signal.butter(order, freq, btype=kind, fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def noise(n):
    return rng.standard_normal(n)


def pan(mono, p):
    """Constant-power pan, p in [-1, 1]."""
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([mono * np.cos(a), mono * np.sin(a)], axis=1)


def pan_sweep(mono, p0, p1):
    a = (np.linspace(p0, p1, len(mono)) + 1) * np.pi / 4
    return np.stack([mono * np.cos(a), mono * np.sin(a)], axis=1)


def norm(x, peak=1.0):
    return x * (peak / (np.max(np.abs(x)) + 1e-9))


def repitch(x, ratio):
    """Play a sample slower (ratio < 1) or faster: bigger or smaller."""
    n = int(len(x) / ratio)
    return signal.resample(x, n, axis=0)


class Bus:
    def __init__(self, dur):
        self.buf = np.zeros((int(round(dur * SR)), 2))

    def add(self, sound, t, gain_db=0.0, p=None):
        if sound.ndim == 1:
            sound = pan(sound, 0.0 if p is None else p)
        elif p is not None:
            # Stereo sources keep their own image and lean left or right.
            sound = sound * np.array([min(1.0, 1.0 - p), min(1.0, 1.0 + p)])
        i = int(round(t * SR))
        if i < 0:
            sound = sound[-i:]
            i = 0
        m = min(len(sound), len(self.buf) - i)
        if m > 0:
            self.buf[i : i + m] += sound[:m] * db(gain_db)


# ----------------------------------------------------------------------------------------------
# Voices. Every effect is cut from the game's own sound stems (public/audio): those hold up where
# tones made in code sound thin. Only the sub-bass under the explosions and the title thump are
# synthesised (see the end of this section).
# ----------------------------------------------------------------------------------------------
STEMS = {}


def stem(name):
    if name not in STEMS:
        STEMS[name] = load(AUDIO / f"{name}.mp3")
    return STEMS[name]


def power(x):
    return (x**2).sum(axis=1) if x.ndim == 2 else x**2


def loud(x, win=0.15):
    """Level of the loudest `win` seconds, in dB, both channels summed."""
    p = power(x)
    w = max(1, min(len(p), int(win * SR)))
    c = np.cumsum(np.concatenate([[0.0], p]))
    return 10 * np.log10((c[w:] - c[:-w]).max() / w + 1e-12)


def level(x, target_db, win=0.15):
    return x * db(target_db - loud(x, win))


def envelope(x):
    w = int(0.01 * SR)
    return np.convolve(power(x), np.ones(w) / w, mode="same")


def peak_index(x):
    return int(envelope(x).argmax())


def end_index(x, floor_db=-40):
    env = envelope(x)
    return int(np.nonzero(env > env.max() * 10 ** (floor_db / 10))[0][-1])


def cut(x, start, dur, a=0.003, r=0.04):
    i = max(0, int(start * SR))
    return fade(x[i : i + int(dur * SR)], a, r)


def rev(x):
    return x[::-1].copy()


def stretch(x, dur):
    return signal.resample(x, int(dur * SR), axis=0)


def shaped(x, env):
    return x * (env[:, None] if x.ndim == 2 else env)


def to_mono(x):
    return x.mean(axis=1) if x.ndim == 2 else x


def passby(x, t_in, t_out):
    """A sound's decay played backwards, then forwards: it swells, peaks and falls away.
    Returns the sound and the time of its peak."""
    i = peak_index(x)
    out = fade(x[i : i + int(t_out * SR)], 0.0, t_out * 0.6)
    into = fade(rev(x[i : i + int(t_in * SR)]), t_in * 0.7, 0.0)
    return np.concatenate([into, out]), len(into) / SR


def swell_in(name, dur):
    """A stem's decay played backwards: a swell that arrives at its own attack."""
    x = stem(name)
    return rev(cut(x, peak_index(x) / SR, dur, 0.0, dur * 0.8))


def doppler(x, amount, sharp, centre=0.5):
    """Replay a mono sound with its pitch falling through the middle, as a passing craft's does."""
    n = len(x)
    u = np.arange(n) / n
    pos = np.cumsum(1.0 + amount * np.tanh((centre - u) * sharp))
    return np.interp(pos[pos < n - 1], np.arange(n), x)


def v_laser(kind, k):
    if kind == "aurora":
        x = filt(cut(stem(("laser_aurora_1", "laser_aurora_2")[k % 2]), 0, 0.3, r=0.12), "highpass", 150)
        target = -24.0
    elif kind == "obsidian":
        x = filt(cut(stem(("laser_obsidian_1", "laser_obsidian_2")[k % 2]), 0, 0.32, r=0.12), "highpass", 120)
        target = -25.0
    elif kind == "turret":
        x = filt(cut(repitch(stem("laser_heavy"), 1.3), 0, 0.42, r=0.16), "highpass", 240)
        target = -22.5
    else:  # heavy capital-ship battery: keep some weight, but lead with what small speakers play
        x = cut(repitch(stem("laser_heavy"), 0.92), 0, 0.7, r=0.3)
        x = 0.35 * filt(x, "highpass", 45) + filt(x, "highpass", 200)
        target = -21.0
    x = repitch(x, 1 + 0.05 * rng.standard_normal())
    return level(fade(x, 0.001, 0.02), target, 0.05)


def flyby_mono(side, fast, dur=None):
    """Engine roar with a real pitch fall, and a hiss of air. Returns the sound and its peak time."""
    dur = dur or (0.5 if fast else 0.72)
    ratio = (1.25 if side == "aurora" else 0.82) * (1 + 0.07 * rng.standard_normal())
    roar = filt(cut(stem("engine_ignite"), 1.1 + 1.5 * rng.random(), dur * ratio + 0.05), "highpass", 110)
    roar = to_mono(repitch(roar, ratio))[: int(dur * SR)]
    roar = doppler(roar * bell(len(roar), 0.45, 0.15 if fast else 0.18), 0.24, 14 if fast else 9, 0.45)
    air, lead = passby(stem("bolt_whiz"), dur * 0.42, dur * 0.5)
    air = to_mono(air)
    air *= bell(len(air), lead * SR / len(air), 0.2)
    at = max(0, int((0.45 * dur - lead) * SR))
    out = np.zeros(max(len(roar), at + len(air)))
    out[: len(roar)] += level(roar, -3.0)
    out[at : at + len(air)] += level(air, -7.0)
    return fade(out, 0.02, 0.05), 0.45 * dur


def v_flyby(side, fast):
    """A fly-by swept across the stereo field."""
    out, lead = flyby_mono(side, fast)
    d = 1 if rng.random() < 0.5 else -1
    return pan_sweep(out, -0.85 * d, 0.85 * d), lead


def v_charge(dur):
    """The siege weapon winding up: the stem's own rise, ending as the beam fires."""
    x = stem("warp_charge")
    j = end_index(x)
    return fade(x[max(0, j - int(dur * SR)) : j], min(0.3, dur * 0.4), 0.004)


def v_beam(dur):
    n = int((dur + 0.3) * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.012) * (1 - np.clip((t - 0.55 * dur) / (0.45 * dur + 0.3), 0, 1) ** 2)
    i = int(1.0 * SR)
    out = level(shaped(filt(stem("engine_ignite"), "highpass", 70)[i : i + n], env), -13.5)
    crack = level(cut(repitch(stem("laser_heavy"), 0.72), 0, min(1.0, dur + 0.3), r=0.3), -12.0)
    out[: len(crack)] += crack[:n]
    return out


def v_mine():
    """The mine leaves its rack: one heavy brick clack, then two light ones as it arms."""
    c = stem("brick_clatter")
    i = peak_index(c)
    click = c[max(0, i - int(0.01 * SR)) : i + int(0.16 * SR)]
    out = np.zeros((int(0.7 * SR), 2))
    for at, ratio, lv in ((0.0, 0.55, -24.0), (0.2, 0.9, -29.0), (0.29, 0.9, -29.0)):
        s = level(fade(repitch(click, ratio), 0.002, 0.05), lv, 0.05)
        j = int(at * SR)
        out[j : j + len(s)] += s
    return out


def v_implode(dur):
    """Everything is drawn in: two blasts played backwards, swelling to a dead stop."""
    out = level(swell_in("shield_burst", dur), -3.0)
    low = level(rev(cut(filt(stem("explosion_1"), "highpass", 45), peak_index(stem("explosion_1")) / SR, dur, 0.0, dur * 0.8)), -5.0)
    m = min(len(out), len(low))
    return fade(out[:m] + low[:m], 0.0, 0.003)


def v_rift_burst():
    n = int(3.0 * SR)
    out = np.zeros((n, 2))
    burst = stem("shield_burst")[:n]
    out[: len(burst)] += level(burst, -11.5)
    shimmer = fade(repitch(stem("warp"), 0.9)[:n], 0.002, 0.6)
    out[: len(shimmer)] += level(shimmer, -17.0)
    return out


def v_lance_release():
    return level(cut(repitch(stem("laser_heavy"), 1.12), 0, 0.9, r=0.4), -15.0)


def v_lance_flight(dur):
    """The lance in flight, heard in slow motion: a rise that arrives exactly at the strike."""
    src = stem("warp_charge")
    rise = fade(stretch(src[: end_index(src)], dur), min(0.4, dur * 0.3), 0.004)
    out = level(rise, -18.0)
    shimmer = fade(repitch(stem("warp"), 0.8)[: len(rise)], 0.05, 0.25)
    out[: len(shimmer)] += level(shimmer, -22.0)
    return out


def v_core_hit():
    """Short, so the held breath before the detonation stays clear."""
    n = int(0.45 * SR)
    out = level(fade(repitch(stem("shield_burst"), 0.85)[:n], 0.001, 0.25), -11.5)
    blast = fade(repitch(filt(stem("explosion_1"), "highpass", 40), 0.9)[:n], 0.001, 0.25)
    out[: len(blast)] += level(blast, -11.5)
    return out


def v_breach(dur):
    """The core failing: a deep indrawn swell under a rising roar."""
    low = repitch(filt(stem("explosion_2"), "highpass", 35), 0.8)
    out = level(rev(cut(low, peak_index(low) / SR, dur, 0.0, dur * 0.8)), -3.0)
    n = len(out)
    i = int(1.2 * SR)
    out += level(shaped(filt(stem("engine_ignite"), "highpass", 50)[i : i + n], 0.3 + 0.7 * np.arange(n) / n), -5.0)
    hiss = swell_in("shield_burst", dur)[:n]
    out[: len(hiss)] += level(hiss, -7.0)
    # A breath of near-silence before the detonation makes it land harder.
    gap = int(0.035 * SR)
    out[-gap:] *= np.linspace(1, 0.05, gap)[:, None]
    return fade(out, 0.01, 0.002)


# ---- Synthesised: sub-bass that the stems lack, and the title's thump.
def boom(f0, f1, dur, tau, crack=0.6, rumble=0.5):
    n = int(dur * SR)
    sub = np.sin(sweep(f0, f1, dur, 0.6)) * ar(n, 0.004, tau)
    sub = np.tanh(1.6 * sub)
    rum = filt(noise(n), "lowpass", 260) * ar(n, 0.01, tau * 0.8)
    crk = filt(noise(n), "highpass", 1800) * ar(n, 0.0006, 0.016)
    mid = filt(noise(n), "bandpass", [180, 1400]) * ar(n, 0.002, tau * 0.3)
    return fade(sub + rumble * norm(rum) + crack * crk * 0.5 + 0.45 * norm(mid), 0.001, 0.08)


def citadel_boom():
    n = int(3.6 * SR)
    out = np.zeros(n)
    main = boom(95, 23, 3.0, 0.85, crack=1.4, rumble=0.9)
    out[: len(main)] += main
    second = boom(64, 21, 2.4, 0.7, crack=0.4, rumble=0.8)
    at = int(0.09 * SR)
    out[at : at + len(second)] += second * 0.7
    tail = norm(filt(np.cumsum(noise(n)) * 0.01, "bandpass", [28, 210])) * ar(n, 0.05, 1.25)
    out += tail * 0.55
    return fade(out, 0.001, 0.4)


def title_hit():
    n = int(1.6 * SR)
    sub = np.sin(2 * np.pi * 52 * secs(1.6)) * ar(n, 0.01, 0.45)
    air = norm(filt(noise(n), "bandpass", [5200, 11000])) * ar(n, 0.02, 0.5)
    return fade(sub * 0.9 + air * 0.16, 0.002, 0.2)


# ----------------------------------------------------------------------------------------------
# Mastering
# ----------------------------------------------------------------------------------------------
def measure(path):
    """Integrated loudness, loudness range and true peak, as ffmpeg's EBU R128 meter reports them."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    tail = res.stderr[res.stderr.rfind("Summary:") :]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    lra = float(re.search(r"LRA:\s+(-?[\d.]+) LU", tail).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return {"integrated_lufs": i, "lra_lu": lra, "true_peak_dbtp": tp}


def limit(x, ceiling_db):
    """Look-ahead true-peak limiter: gain rides down ahead of each over, and recovers smoothly."""
    c = db(ceiling_db)
    over = signal.resample_poly(x, 4, 1, axis=0)
    peak = np.max(np.abs(over), axis=1)
    peak = peak[: len(x) * 4].reshape(-1, 4).max(axis=1)
    need = np.minimum(1.0, c / np.maximum(peak, 1e-9))
    look = int(0.004 * SR)
    held = ndimage.minimum_filter1d(need, size=2 * look + 1, mode="nearest")
    # Release: recover at a fixed slew so the gain never pumps.
    g = held.copy()
    rel = 1.0 / (0.09 * SR)
    for i in range(1, len(g)):
        up = g[i - 1] + rel * (1 - g[i - 1])
        if g[i] > up:
            g[i] = up
    kernel = np.hanning(look + 1)
    smooth = ndimage.convolve1d(g, kernel / kernel.sum(), mode="nearest")
    g = np.minimum(g, smooth)
    return x * g[:, None], g


def spans(mask, min_len):
    """[start, end] seconds of every run of True longer than min_len seconds."""
    out, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        if not m and start is not None:
            if i - start > min_len * SR:
                out.append([round(start / SR, 3), round(i / SR, 3)])
            start = None
    if start is not None and len(mask) - start > min_len * SR:
        out.append([round(start / SR, 3), round(len(mask) / SR, 3)])
    return out


def write_wav(path, x):
    wavfile.write(str(path), SR, x.astype(np.float32))


# ----------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--score", default=str(AUDIO / "score_battle.mp3"))
    ap.add_argument("--score-start", type=float, default=18.018, help="seconds into the score at film time 0")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--ceiling", type=float, default=-2.6, help="limiter ceiling, dBTP (leave room for the AAC encode)")
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    cue = json.loads(Path(args.events).read_text())
    dur = cue["totalFrames"] / cue["fps"]
    events = sorted(cue["events"], key=lambda e: e["t"])
    scenes = {s["name"]: (s["start"] / cue["fps"], (s["start"] + s["frames"]) / cue["fps"]) for s in cue["scenes"]}
    n = int(round(dur * SR))

    def first(name, default=None):
        for e in events:
            if e["name"] == name:
                return e
        return default

    # ---- Music: one continuous slice, so its bar lines stay where the picture was cut to them.
    music = load(args.score, args.score_start, dur + 0.5)[:n]
    if len(music) < n:
        music = np.pad(music, ((0, n - len(music)), (0, 0)))
    gain = np.ones(n)

    def duck(t0, t1, depth_db, attack=0.06, release=0.08):
        t = np.arange(n) / SR
        shape = np.clip((t - t0) / attack, 0, 1) * np.clip((t1 - t) / release, 0, 1)
        shape = shape * shape * (3 - 2 * shape)
        np.minimum(gain, 1 - (1 - db(depth_db)) * shape, out=gain)

    imp = first("implode")
    if imp:
        duck(imp["t"], imp["t"] + imp["length"] + 0.02, -15, 0.09, 0.03)
    lan = first("lance")
    hit = first("core_hit")
    if lan and hit:
        duck(lan["t"] + 0.05, hit["t"] - 0.3, -6.5, 0.2, 0.3)
    br = first("core_breach")
    if br:
        # The held breath between the strike and the detonation.
        duck(br["t"] + 0.07, br["t"] + br["length"] - 0.01, -7, 0.08, 0.03)
    music_bus = music * gain[:, None] * db(-5.5)
    music_bus[: int(0.008 * SR)] *= np.linspace(0, 1, int(0.008 * SR))[:, None]

    fx = Bus(dur)

    # ---- A bed of room tone so nothing ever falls to digital silence.
    amb = load(AUDIO / "amb_space.mp3")
    reps = int(np.ceil(n / len(amb))) + 1
    fx.add(np.tile(amb, (reps, 1))[:n], 0, -30)

    # ---- Samples: explosions and brick debris.
    ex = [stem("explosion_1"), stem("explosion_2")]
    shatter = [stem("brick_shatter_1"), stem("brick_shatter_2"), stem("fighter_explosion_bricks")]
    clatter = stem("brick_clatter")
    whoosh_src = filt(stem("boost_whoosh"), "highpass", 70)

    hit = first("core_hit")
    last_laser = {}
    shots = {}
    flip = 1
    k_ex = 0
    burst_t0, burst_n = -9.0, 0
    for e in events:
        t, name = e["t"], e["name"]
        if name == "laser":
            side = e.get("side", "aurora")
            # Thin out machine-gun runs: the ear needs gaps to hear the rhythm.
            if t - last_laser.get(side, -1) < 0.05:
                continue
            last_laser[side] = t
            shots[side] = shots.get(side, 0) + 1
            fx.add(v_laser(side, shots[side]), t, rng.uniform(-1.5, 1), rng.uniform(-0.6, 0.6))
        elif name == "flyby":
            fast = bool(e.get("fast"))
            snd, lead = v_flyby(e.get("side", "aurora"), fast)
            fx.add(level(snd, -16.3 if fast else -19.7), t - lead)
        elif name == "explosion":
            size = e.get("size", "fighter")
            near = float(e.get("near", 1.0))
            if size == "fighter":
                # Craft that die in the same instant are heard as a quick run of blasts, each at
                # its own pitch: the same sample twice within a few milliseconds only combs.
                if t - burst_t0 < 0.12:
                    burst_n += 1
                else:
                    burst_t0, burst_n = t, 0
                at = t + 0.075 * burst_n
                ratio = (1.0, 0.88, 1.14, 0.8)[burst_n % 4]
                g = 5 * (near - 1) - 1.8 * burst_n
                if burst_n == 0:
                    fx.add(boom(92, 34, 0.8, 0.2), at, -9 + g, rng.uniform(-0.5, 0.5))
                fx.add(repitch(ex[k_ex % 2], ratio), at, -11 + g)
                fx.add(repitch(shatter[k_ex % 3], ratio), at + 0.04, -9 + g)
                k_ex += 1
            elif size == "capital":
                fx.add(boom(74, 25, 1.9, 0.5, rumble=0.8), t, -6)
                fx.add(repitch(ex[1], 0.72), t, -8)
                fx.add(shatter[0], t + 0.1, -9)
                fx.add(shatter[2], t + 0.34, -10)
                fx.add(clatter, t + 0.62, -11)
                fx.add(repitch(shatter[1], 0.8), t + 0.9, -12)
            else:  # the Citadel
                fx.add(citadel_boom(), t, -5.5)
                fx.add(repitch(ex[0], 0.6), t, -8.5)
                fx.add(repitch(ex[1], 0.5), t + 0.07, -9.5)
                for i, (dt, g) in enumerate([(0.22, -8), (0.4, -8.5), (0.62, -9), (0.85, -9.5), (1.1, -10.5), (1.35, -11.5)]):
                    fx.add(repitch(shatter[i % 3], 0.78 + 0.08 * (i % 3)), t + dt, g)
                fx.add(clatter, t + 0.7, -9.5)
                fx.add(repitch(clatter, 0.8), t + 1.2, -10.5)
        elif name == "charge":
            fx.add(level(v_charge(e["length"]), -15.4), t)
        elif name == "siege_beam":
            fx.add(v_beam(e["length"]), t)
            fx.add(level(boom(120, 40, 0.5, 0.09, crack=1.0, rumble=0.2), -15.0), t)
        elif name == "mine_drop":
            fx.add(v_mine(), t)
        elif name == "implode":
            fx.add(level(v_implode(e["length"]), -18.0), t)
        elif name == "rift_burst":
            fx.add(v_rift_burst(), t)
            fx.add(level(boom(70, 26, 1.3, 0.34, crack=1.2, rumble=0.4), -11.5), t)
            snd, lead = passby(whoosh_src, 0.25, 0.6)
            fx.add(level(snd, -22.0), t + 0.02 - lead)
        elif name == "pylon":
            flip = -flip
            snd, lead = passby(repitch(whoosh_src, 1.5), 0.06, 0.14)
            fx.add(level(snd, -29.0, 0.05), t - lead, 0.0, 0.65 * flip)
        elif name == "seam_enter":
            drone = cut(stem("capital_drone"), 2.0, 0.8)
            fx.add(level(shaped(drone, bell(len(drone), 0.42, 0.22)), -20.0), t - 0.3)
            snd, lead = passby(repitch(whoosh_src, 0.8), 0.3, 0.5)
            fx.add(level(snd, -23.0), t - lead)
        elif name == "lance":
            flight = (hit["t"] - t) if hit else e["length"]
            fx.add(v_lance_release(), t)
            fx.add(level(boom(150, 48, 0.6, 0.2, crack=0.3, rumble=0.2), -16.0), t)
            fx.add(v_lance_flight(flight), t)
        elif name == "core_hit":
            fx.add(v_core_hit(), t)
            fx.add(level(boom(110, 38, 0.5, 0.12, crack=1.3, rumble=0.3), -12.5), t)
        elif name == "core_breach":
            fx.add(level(v_breach(e["length"]), -18.5), t)
        elif name == "shockwave":
            fx.add(boom(58, 22, 1.6, 0.5, crack=0.2, rumble=1.0), t, -9.5)
            snd, lead = passby(repitch(filt(stem("boost_whoosh"), "highpass", 40), 0.6), 0.2, 1.0)
            fx.add(level(snd, -19.0), t - lead)

    # ---- End card: the white-out swells in, the title lands, and a rising swell carries the loop
    # back into the film's first beat. Its pitched part is the opening bar played backwards, so it
    # is in the score's own key.
    if "endcard" in scenes:
        t0, t1 = scenes["endcard"]
        fx.add(level(swell_in("shield_burst", 0.3), -27.0), t0 - 0.3)
        fx.add(title_hit(), t0 + 0.03, -7)
        loop_len = 1.3
        head = load(args.score, args.score_start, loop_len)[::-1].copy()
        u = np.arange(len(head)) / len(head)
        head *= (u**2.2)[:, None]
        fx.add(head, t1 - loop_len, -6.5)
        fx.add(level(swell_in("warp", 1.1), -25.0), t1 - 1.1)

    # Effects bus: take out what no speaker reproduces, then round off the tallest peaks so the
    # master limiter has little left to do.
    fxb = filt(fx.buf, "highpass", 30, order=2)
    knee = db(-7)
    fxb = knee * np.tanh(fxb / knee)
    mix = music_bus + fxb
    # Close the loop: a few milliseconds of fade at each end so the wrap never clicks.
    edge = int(0.004 * SR)
    mix[:edge] *= np.linspace(0, 1, edge)[:, None]
    mix[-edge:] *= np.linspace(1, 0, edge)[:, None]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".premaster.wav")
    write_wav(tmp, mix * db(-6))
    pre = measure(tmp)
    static = args.lufs - pre["integrated_lufs"] - 6
    g = np.ones(n)
    final = None
    for _ in range(6):
        mastered, g = limit(mix * db(static), args.ceiling)
        write_wav(out, mastered)
        final = measure(out)
        err = args.lufs - final["integrated_lufs"]
        if abs(err) < 0.08:
            break
        static += err
    tmp.unlink(missing_ok=True)

    # ---- Checks: clipping, and silences nobody planned.
    mastered = wavfile.read(str(out))[1].astype(np.float64)
    win = int(0.05 * SR)
    mono = mastered.mean(axis=1)
    rms = np.sqrt(np.convolve(mono**2, np.ones(win) / win, mode="same"))
    runs = spans(20 * np.log10(rms + 1e-12) < -50, 0.1)
    per_second = [round(float(20 * np.log10(np.sqrt(np.mean(mono[i * SR : (i + 1) * SR] ** 2)) + 1e-12)), 1) for i in range(int(dur))]
    report = {
        "out": str(out),
        "duration_s": round(len(mastered) / SR, 4),
        "sample_rate": SR,
        "score_start_s": args.score_start,
        "events_used": len(events),
        "static_gain_db": round(static, 2),
        "max_limiter_reduction_db": round(float(20 * np.log10(g.min())), 2),
        "limiter_over_2db": spans(20 * np.log10(g) < -2.0, 0.0),
        "sample_peak_dbfs": round(float(20 * np.log10(np.max(np.abs(mastered)) + 1e-12)), 2),
        "clipped_samples": int(np.sum(np.abs(mastered) >= 0.999)),
        "silences_over_100ms_below_-50dB": runs,
        "rms_dbfs_per_second": per_second,
        **final,
    }
    text = json.dumps(report, indent=1)
    if args.report:
        Path(args.report).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
