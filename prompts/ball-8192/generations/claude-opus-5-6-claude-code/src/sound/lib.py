"""Shared tools: reading recordings, filters, varispeed, rooms, levels. 48 kHz stereo float everywhere."""
import os, re, subprocess, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve
from scipy.ndimage import uniform_filter1d, maximum_filter1d, minimum_filter1d
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); DUR = 62.0; N = int(DUR * SR); TT = np.arange(N) / SR
db = lambda x: 10 ** (np.asarray(x, float) / 20)
ldb = lambda x: 20 * np.log10(np.maximum(np.asarray(x, float), 1e-9))
def path(f):
    for p in (f, f"{HERE}/raw/{f}", f"{HERE}/raw/fs/{f}.mp3", f"{HERE}/raw/usc/{f}.wav"):
        if os.path.isfile(p): return p
    raise FileNotFoundError(f)
def load(f, a=0, d=None):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a)] + (["-t", str(d)] if d else []) + ["-i", path(f), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(r, "f4").reshape(-1, 2).astype("f4").copy()
def save(p, x, bits=24):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", f"pcm_s{bits}le", p + ".part.wav"], input=np.asarray(x, "f4").tobytes(), capture_output=True)
    assert r.returncode == 0, r.stderr.decode()[-400:]; os.replace(p + ".part.wav", p)      # a file is there whole or not at all
def filt(x, lo=None, hi=None, order=2, zero=False):
    f = sosfiltfilt if zero else sosfilt
    if lo: x = f(butter(order, lo / (SR / 2), "high", output="sos"), x, axis=0)
    if hi and hi < SR / 2 * .98: x = f(butter(order, hi / (SR / 2), "low", output="sos"), x, axis=0)
    return x.astype("f4")
def speed(x, r):
    """Varispeed like a tape: r = .5 plays half as fast and an octave lower."""
    if abs(r - 1) < 1e-4: return x
    if r > 1: x = filt(x, hi=SR / 2 / r * .9, order=6, zero=len(x) > 200)
    n = int((len(x) - 1) / r); i = np.arange(n) * r; k = i.astype(int); f = (i - k)[:, None].astype("f4"); m = len(x) - 1
    a, b, c, d = x[np.maximum(k - 1, 0)], x[k], x[np.minimum(k + 1, m)], x[np.minimum(k + 2, m)]      # four-point curve, no dull or gritty steps
    y = (b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))).astype("f4")
    return filt(y, hi=SR / 2 * r * .9, order=6) if r < .7 and len(y) > 200 else y      # nothing above what the slowed recording really holds (no gritty mirror tones)
def ease(x, i=.001, o=.01):
    x = np.array(x, "f4"); a, b = min(len(x), max(1, int(i * SR))), min(len(x), max(1, int(o * SR)))
    x[:a] *= (.5 - .5 * np.cos(np.linspace(0, np.pi, a)))[:, None]; x[-b:] *= (.5 + .5 * np.cos(np.linspace(0, np.pi, b)))[:, None]; return x
def pan(x, p, width=None):
    """Position p -1 .. 1. Narrow the take to its middle and place it (equal power)."""
    m = x.mean(1); s = (x[:, 0] - x[:, 1]) / 2; w = (1 - abs(p)) * .7 if width is None else width; a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([m * np.cos(a) * 1.414 + s * w, m * np.sin(a) * 1.414 - s * w], 1).astype("f4")
def put(bus, x, t, g=1.0):
    a = int(round(t * SR)); s = max(0, -a); a = max(a, 0); b = min(a + len(x) - s, len(bus))
    if b > a: bus[a:b] += x[s:s + b - a] * g
def curve(pts, t=None):
    """Smooth line through (second, value) points; flat outside."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(sorted(pts), float); t = TT if t is None else t
    if len(p) == 1: return np.full(len(t), p[0, 1])
    keep = np.r_[True, np.diff(p[:, 0]) > 1e-6]; p = p[keep]
    return PchipInterpolator(p[:, 0], p[:, 1])(np.clip(t, p[0, 0], p[-1, 0]))
def rms(x): return float(np.sqrt((np.asarray(x, float) ** 2).mean()) + 1e-12)
def conv(x, h):
    return np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1).astype("f4")
def env(x, ms=5): return np.sqrt(np.maximum(uniform_filter1d((x.astype(float) ** 2).mean(1) if x.ndim == 2 else x.astype(float) ** 2, max(1, int(ms * SR / 1000))), 0))
def ir(f, a=None, d=2.5, cut=0.0, lo=None, hi=None):
    """Room answer from a real balloon burst or clap: starts at the bang, clean tail, unit energy."""
    x = load(f); e = np.abs(x).max(1); on = int(np.argmax(e > .4 * e.max())) if a is None else int(a * SR); x = x[on:on + int(d * SR)].copy()
    n = len(x); x *= (np.cos(np.linspace(0, np.pi / 2, n)) ** 1.2)[:, None]
    if cut: x[:int(cut * SR)] = 0
    x = filt(x, lo, hi, 1); return (x / np.sqrt((x ** 2).sum(0)).mean()).astype("f4")
def loudness(p):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", o)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", o)[-1]), float(re.findall(r"LRA:\s+(-?[\d.]+) LU", o)[-1])
