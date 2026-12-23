"""Small audio kit: open real recordings, shape them, and put them in space. numpy + scipy + numba; ffmpeg only opens files.
Everything is 48 kHz float, shape (n,) or (n, 2). Nothing in here makes a sound of its own."""
import json, os, pathlib, subprocess
from fractions import Fraction
from functools import lru_cache
import numpy as np
from numba import njit
from scipy import fft, signal
from scipy.ndimage import maximum_filter1d, median_filter, uniform_filter, uniform_filter1d
SR = 48000; ROOT = pathlib.Path(__file__).resolve().parent.parent; RAW = ROOT / "sound" / "raw"; CLIPS = ROOT / "sound" / "clips"; C = 335.0      # cold air
CACHE = pathlib.Path("/tmp/slowlight-pcm")                    # decoded pieces, kept only while this folder is there (on the farm)
USED = {}                                                     # key -> [first second, last second] that was opened, for SOURCES.md and the trimmed copies
_i = CLIPS / "index.json"; INDEX = json.loads(_i.read_text()) if _i.exists() else {}      # where a trimmed copy starts in its original, and how long it is
def file_of(key, start=0.0, dur=None):
    """The trimmed copy when it holds the whole stretch, else the original. Says also where the file starts."""
    a, n = INDEX.get(key, (0, -1)); c = CLIPS / f"{key}.flac"; f = sorted(RAW.glob(key + ".*"))
    if c.exists() and n > 0 and ((start >= a - 1e-3 and dur and start + dur <= a + n + 1e-3) or not f): return c, a
    if not f: raise FileNotFoundError(f"{key}: run python -I sound/fetch.py {key}")
    return f[0], 0.0
@lru_cache(400)
def load(key, start=0.0, dur=None, ch=None):
    """A piece of a recording, times as in the original file. ch: None keeps left and right, 1 mixes them, 'L' / 'R' picks one side."""
    start = max(start, 0.0); f, zero = file_of(key, start, dur); u = USED.setdefault(key, [start, start]); u[0] = min(u[0], start); u[1] = max(u[1], start + (dur or 1e4)); at = start - zero
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(at, 0)}"] + (["-t", f"{dur}"] if dur else []) + ["-i", str(f), "-map", "a:0", "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "-af", "aresample=resampler=swr:filter_size=64:cutoff=0.97", "-"]
    kept = CACHE / f"{key}_{start:.3f}_{dur}_{f.stat().st_size}.npy"
    if kept.exists(): x = np.load(kept).astype("f8")
    else:
        x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, "f4").reshape(-1, 2)
        if CACHE.exists(): t = kept.with_suffix(f".{os.getpid()}.tmp.npy"); np.save(t, x); os.replace(t, kept)
        x = x.astype("f8")
    if not len(x): raise ValueError(f"nothing in {key} at {start}")
    return x if ch is None else x.mean(1) if ch == 1 else x[:, "LR".index(ch)]
db = lambda v: 10 ** (np.asarray(v, float) / 20)
def rms(x): return float(np.sqrt(np.mean(np.square(x)) + 1e-20))
def env(x, ms=5.0):
    """How strong it is from moment to moment."""
    return np.sqrt(np.maximum(uniform_filter1d(np.square(x if x.ndim == 1 else x.mean(1)), max(3, int(ms * SR / 1000)), mode="constant"), 0) + 1e-20)
def level(x):
    """How loud its loud parts are, as an ear weighs them."""
    return float(np.percentile(env(kweight(x), 50.0), 95))
def norm(x, crest=3.8):
    """0 dB = how loud its loud parts are. A single snap far above that is bent down softly."""
    y = x / max(level(x), 1e-9); a = np.abs(y); return np.where(a > crest, np.sign(y) * (crest + 1.6 * np.tanh((a - crest) / 1.6)), y)
def knock(x, crest=3.6):
    """A short sound brought to one loudness: its loudest 30 ms are 0 dB. A bare click stays smaller, so that nothing jumps out."""
    return x / max(env(kweight(np.pad(x, (720, 720))), 30.0).max(), np.abs(x).max() / crest, 1e-9)
def expand(x, k=1.0, ms=30.0):
    """Push down what is quiet in it (hiss between the bites), leave the loud parts alone."""
    e = env(x, ms); g = np.clip(e / np.percentile(e, 93), 0, 1) ** k; return x * uniform_filter1d(g, int(.012 * SR))
def fade(x, a=.004, b=.03):
    x = x.copy(); n = len(x); i, j = min(int(a * SR), n // 2), min(int(b * SR), n // 2); w = lambda m: .5 - .5 * np.cos(np.pi * (np.arange(m) + .5) / m)
    if i: x[:i] *= w(i) if x.ndim == 1 else w(i)[:, None]
    if j: x[n - j:] *= w(j)[::-1] if x.ndim == 1 else w(j)[::-1, None]
    return x
def _gain(x, g):
    n = len(x); m = fft.next_fast_len(n + 9600, True); f = np.maximum(np.linspace(0, SR / 2, m // 2 + 1), 4.0); G = np.asarray(g(f), "f4"); return fft.irfft(fft.rfft(np.asarray(x, "f4"), m, axis=0) * (G if x.ndim == 1 else G[:, None]), m, axis=0)[:n].astype("f8")
def eq(x, *pts):
    """Gain curve through (Hz, dB) points, joined on a log scale. No phase shift."""
    F, D = np.log2([p[0] for p in pts]), [p[1] for p in pts]; return _gain(x, lambda f: db(np.interp(np.log2(f), F, D)))
def band(x, lo=None, hi=None, n=2):
    """Keep what lies between lo and hi. n = 2 falls 12 dB an octave."""
    return _gain(x, lambda f: (1 / np.sqrt(1 + (lo / f) ** (2 * n)) if lo else 1.0) * (1 / np.sqrt(1 + (f / hi) ** (2 * n)) if hi else 1.0))
def notch(x, f0, count=6, width=2.5, cut=26):
    """Take mains hum out of an old tape."""
    return _gain(x, lambda f: np.prod([1 - (1 - db(-cut)) * np.exp(-((f - f0 * k) / width) ** 2) for k in range(1, count + 1)], 0))
def vari(x, r):
    """Play it slower (r < 1) or faster, pitch and speed together, as a tape would."""
    if abs(r - 1) < 1e-4: return x
    q = Fraction(1 / float(r)).limit_denominator(240); return signal.resample_poly(x, q.numerator, q.denominator, axis=0, window=("kaiser", 7.0))
def clean(x, cut=12.0, q=.12, k=1.7, nfft=2048):
    """Turn down the steady hiss under a recording: everything near the quietest level of its own pitch goes down by up to cut dB. Gentle, smoothed in time and pitch."""
    if x.ndim == 2: return np.stack([clean(x[:, i], cut, q, k, nfft) for i in range(2)], 1)
    f, t, Z = signal.stft(x, SR, nperseg=nfft, noverlap=nfft * 3 // 4); A = np.abs(Z); S = uniform_filter(A, (3, 5)); N = np.percentile(S, q * 100, axis=1, keepdims=True) * k; g = np.sqrt(np.clip(1 - (N / np.maximum(S, 1e-12)) ** 2, db(-2 * cut), 1)); g = uniform_filter(g, (3, 5)); _, y = signal.istft(Z * g, SR, nperseg=nfft, noverlap=nfft * 3 // 4); return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))
def lean(x, deep=9.0, wide=36.0, top=1600.0, nfft=16384):
    """Lets the tones in a hum stand out, wherever they glide: what does not rise above its neighbours in pitch goes down by up to deep dB. Slow and smooth, nothing is added."""
    f, _, Z = signal.stft(x, SR, nperseg=nfft, noverlap=nfft * 7 // 8); n = int(top * nfft / SR); A = 20 * np.log10(uniform_filter(np.abs(Z[:n]), (1, 5)) + 1e-9); r = A - median_filter(A, (int(wide * nfft / SR) | 1, 1)); g = np.full(Z.shape, -deep); g[:n] = -deep * (1 - np.clip((r - 1.0) / 7.0, 0, 1)); g[:n] = uniform_filter(g[:n], (1, 3)); _, y = signal.istft(Z * db(g), SR, nperseg=nfft, noverlap=nfft * 7 // 8); return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))
def curve(pts, t):
    """dB through (second, dB) points -> gain. Straight in dB, so never a step."""
    return db(np.interp(t, [p[0] for p in pts], [p[1] for p in pts]))
def hit(key, t, dur=.30, pre=.10, tail=.45, ch=1, lo=None, hi=None, r=1.0, look=.12):
    """One knock out of a recording: finds the strongest moment near t, starts just before it rises, dies away by itself."""
    x = load(key, t - pre, pre + dur + look + .05, ch); y = band(x, lo, hi) if lo or hi else x; e = env(y, 4.0); q = int((pre + look) * SR); p = int(np.argmax(e[:q])); up = np.flatnonzero(e[:p + 1] < e[p] * .05); a = max((up[-1] if len(up) else max(p - int(.03 * SR), 0)) - int(.002 * SR), 0); z = y[a:a + int(dur * SR)]; return knock(vari(fade(z, .0015, dur * tail), r))
def calm(x, k=.65, fast=24.0, slow=180.0):
    """Takes most of the flutter out of a breath (a horse's nostrils beat 24 times a second), keeps its slow shape."""
    a, b = env(x, fast), env(x, slow); return x * np.clip(uniform_filter1d((b / np.maximum(a, 1e-3 * a.max())) ** k, int(.006 * SR)), .3, 3.0)
def die(x, ms, top=.012):
    """Lets a blow fall away faster (e-fold in ms after its first top seconds), so that the next one has room."""
    t = np.arange(len(x)) / SR; return x * np.exp(-np.maximum(t - top, 0) / (ms / 1000))
def grains(key, a, b, n, dur=.06, lo=None, hi=None, ch=1, gap=.03, r=1.0):
    """The n clearest little knocks between a and b seconds."""
    x = load(key, a, b - a, ch); y = band(x, lo, hi) if lo or hi else x; e = 20 * np.log10(env(y, 2.0)); p, m = signal.find_peaks(e, distance=int(gap * SR), prominence=5); p = p[np.argsort(-m["prominences"])][:n]; out = []
    for i in np.sort(p):
        s = max(i - int(.004 * SR), 0); z = y[s:s + int(dur * SR)]
        if len(z) > 200: out.append(knock(vari(fade(z, .001, dur * .6), r)))
    return out
# ------------------------------------------------------------------ in space
@njit(cache=True, fastmath=True)
def _read(out, B, i0, step, pos, dly, G):
    """Read bands B (3, m) into out (n, 2) from sample i0 on. pos: which sample of the source reaches us, at every step-th sample; dly (2, k): earlier or later at each ear; G (2, 3, k): strength."""
    m = B.shape[1]; n = (pos.shape[0] - 1) * step
    for i in range(n):
        o = i0 + i
        if o < 0 or o >= out.shape[0]: continue
        k = i // step; f = (i - k * step) / step
        for e in range(2):
            q = pos[k] * (1 - f) + pos[k + 1] * f + dly[e, k] * (1 - f) + dly[e, k + 1] * f; j = int(np.floor(q))
            if j < 1 or j >= m - 3: continue
            w = q - j; s = 0.0
            for b in range(3):
                y0, y1, y2, y3 = B[b, j - 1], B[b, j], B[b, j + 1], B[b, j + 2]; c1 = .5 * (y2 - y0); c2 = y0 - 2.5 * y1 + 2 * y2 - .5 * y3; c3 = .5 * (y3 - y0) + 1.5 * (y1 - y2)
                s += (G[e, b, k] * (1 - f) + G[e, b, k + 1] * f) * (((c3 * w + c2) * w + c1) * w + y1)
            out[o, e] += s
def split(x, f1=450.0, f2=2600.0):
    """Low, middle and high part; together exactly the whole."""
    x = np.pad(x, (4, 8))
    def low(fc): a = float(np.exp(-2 * np.pi * fc / SR)); y = signal.lfilter([1 - a], [1, -a], x); return signal.lfilter([1 - a], [1, -a], y[::-1])[::-1]
    lo, hi = low(f1), x - low(f2); return np.ascontiguousarray(np.stack([lo, x - lo - hi, hi]))
# ------------------------------------------------------------------ how loud (ITU-R BS.1770)
def kweight(x):
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); return signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
def blocks(x, win=.4, hop=.1):
    y = np.sum(kweight(x) ** 2, 1); c = np.r_[0, np.cumsum(y)]; w = int(win * SR); i = np.arange(0, len(x) - w + 1, int(hop * SR)); return (i + w / 2) / SR, (c[i + w] - c[i]) / w
def lufs(x):
    _, p = blocks(x); L = lambda q: -.691 + 10 * np.log10(np.mean(q) + 1e-20); a = p[-.691 + 10 * np.log10(p + 1e-20) > -70]
    if not len(a): return -99.0
    g = L(a) - 10; return L(a[-.691 + 10 * np.log10(a) > g])
THIRD = 1000 * 2 ** (np.arange(-16, 13) / 3)                  # 25 Hz to 16 kHz
def bands(x, n=8192, hop=2400):
    """How strong it is in each third of an octave, every 50 ms, at each ear: (2, 29, frames). heard.py works out from this what an ear can pick out."""
    f = np.fft.rfftfreq(n, 1 / SR); k = np.round(3 * np.log2(np.maximum(f, 1) / 1000)).astype(int) + 16; w = np.hanning(n); M = np.stack([k == b for b in range(29)]).astype("f4"); x = np.pad(x, ((n // 2, n // 2), (0, 0))); i = np.arange(0, len(x) - n + 1, hop); o = []
    for e in (0, 1): X = np.abs(fft.rfft(np.lib.stride_tricks.sliding_window_view(x[:, e].astype("f4"), n)[i] * w.astype("f4"), axis=1)) ** 2; o.append(M @ X.T)
    return (np.stack(o) * 2 / np.sum(w ** 2) / n).astype("f4")
def truepeak(x): return 20 * np.log10(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max() + 1e-12)
