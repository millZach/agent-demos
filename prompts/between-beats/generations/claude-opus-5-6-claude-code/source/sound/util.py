import pathlib, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt, fftconvolve
from scipy.interpolate import PchipInterpolator
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "src")); sys.path.append(str(HERE / "pylib"))
import zoom
SR, N = 48000, 50 * 48000
WORK = HERE / "work"; OUT = HERE / "out"; RAW = HERE / "sfx/raw"; WORK.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
db = lambda x: 10 ** (np.asarray(x, float) / 20)
TT = np.arange(N) / SR


def rec(i, a, d, speed=1.0):
    """d seconds (as heard) of recording i from second a, stereo at 48 kHz; speed .5 = half as fast, an octave lower."""
    r = int(round(SR / speed)); f = f"asetrate={SR}*{speed},aresample={SR}:filter_size=64" if speed != 1 else "anull"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(d * speed + .3), "-i", str(RAW / f"{i}.mp3"), "-af", f"aresample={SR},{f}", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "f4").reshape(-1, 2).astype(float); n = int(d * SR); return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def filt(x, lo=None, hi=None, order=2):
    for f, k in ((lo, "high"), (hi, "low")):
        if f: x = sosfiltfilt(butter(order, f / (SR / 2), k, output="sos"), x, axis=0)
    return x


def curve(*pts):
    """Loudness curve in dB through (second, dB) points, smooth; as a gain for all 50 s."""
    t, v = zip(*pts); return db(np.where(TT < t[0], v[0], np.where(TT > t[-1], v[-1], PchipInterpolator(t, v)(np.clip(TT, t[0], t[-1])))))


def rms(x): return 20 * np.log10(np.sqrt((np.asarray(x) ** 2).mean()) + 1e-12)


def norm(x, to): return x * db(to - rms(x))


def ease(x, i=.02, o=.02):
    x = x.copy(); a, b = max(1, int(i * SR)), max(1, int(o * SR)); w = lambda n: .5 - .5 * np.cos(np.linspace(0, np.pi, n)); x[:a] *= w(a)[:, None]; x[-b:] *= w(b)[::-1, None]; return x


def put(bus, x, t, g=0.0):
    a = int(round(t * SR)); b = min(a + len(x), len(bus)); bus[a:b] += x[:b - a] * db(g)


def ir(i, cut=0.0, fade=None):
    x = rec(i, 0, 3.5); e = np.abs(x).max(1); on = int(np.argmax(e > .3 * e.max())); x = x[on:]; x[:int(cut * SR)] = 0
    n = len(x) if fade is None else int(fade * SR); x = x[:n]; x[-n // 3:] *= np.linspace(1, 0, n // 3 if n % 3 == 0 else len(x[-n // 3:]))[:, None] ** 2; return x / np.sqrt((x ** 2).sum(0)).max()


def even(h):
    """A room without a favourite note: its loudness over pitch made level in thirds of an octave, its echoes kept."""
    from scipy.ndimage import gaussian_filter1d
    n = 2 ** int(np.ceil(np.log2(len(h) * 2))); H = np.fft.rfft(h, n, axis=0); f = np.fft.rfftfreq(n, 1 / SR); m = np.sqrt((np.abs(H) ** 2).mean(1)); lg = np.geomspace(40, 20000, 140); v = np.array([np.sqrt((m[max(1, np.searchsorted(f, a / 1.05)):np.searchsorted(f, a * 1.05) + 1] ** 2).mean()) for a in lg]); v = np.exp(gaussian_filter1d(np.log(v), 1.0)); w = np.interp(f, lg, v)
    air = 1 / (1 + (f / 5200) ** 2) ** .5 / (1 + (60 / np.maximum(f, 1)) ** 2); h = np.fft.irfft(H / w[:, None] * air[:, None], n, axis=0)[:len(h)]; return h / np.sqrt((h ** 2).sum(0)).max()


def conv(x, h): return np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1)


def wide(x, w):
    m, s = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2; return m + s * w * np.array([[1, -1]])
