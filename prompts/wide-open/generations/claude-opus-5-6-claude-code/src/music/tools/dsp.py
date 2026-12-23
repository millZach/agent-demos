"""Small audio tools: load, save, loudness, filters that move, limiter, exact stretch and pitch. Nothing here makes a sound; it only treats recordings."""
import hashlib, os, subprocess, wave, numpy as np
from scipy.signal import lfilter, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR = 48000; BEAT = 60 / 137; BAR = 4 * BEAT; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True); _src = {}
def load(f, ch=2):
    if (f, ch) not in _src: _src[f, ch] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, ch).astype('f8')
    return _src[f, ch]
def save(f, x, bits=24):
    rng = np.random.default_rng(0); q = 2 ** (bits - 1); v = np.clip(np.round(x * q + (rng.random(x.shape) - rng.random(x.shape)) * .5), -q, q - 1).astype('<i4'); b = v.view('u1').reshape(-1, 4)[:, :bits // 8].tobytes()
    with wave.open(f, 'wb') as w: w.setnchannels(x.shape[1]); w.setsampwidth(bits // 8); w.setframerate(SR); w.writeframes(b)
def kw(x):      # K-weighting, 48 kHz, ITU-R BS.1770
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
def lufs(x):    # integrated, gated
    p = (kw(np.pad(x, ((0, max(0, 19200 - len(x))), (0, 0)))) ** 2).sum(1); n, h = 19200, 4800; c = np.r_[0, np.cumsum(p)]; z = (c[n::h][:(len(p) - n) // h + 1] - c[:-n:h][:(len(p) - n) // h + 1]) / n; L = lambda v: -.691 + 10 * np.log10(v.mean() + 1e-12); g = z[z > 10 ** ((-70 + .691) / 10)]
    if not len(g): return -99.
    g2 = g[g > g.mean() / 10]; return float(L(g2))
def moving(x, hp=None, lp=None, order=4):
    """high and low cut in Hz; each a number or a curve (function of seconds)"""
    if hp is None and lp is None: return x
    n, h = 4096, 1024; w = np.sqrt(np.hanning(n + 1)[:-1]); N = len(x); X = np.pad(x, ((n, n), (0, 0))); y = np.zeros_like(X); f = np.fft.rfftfreq(n, 1 / SR) + 1e-3
    for i in range(0, len(X) - n, h):
        t = min(max((i - n / 2) / SR, 0), N / SR); G = np.ones(len(f))
        if hp is not None: G = G / np.sqrt(1 + ((hp(t) if callable(hp) else hp) / f) ** (2 * order))
        if lp is not None: G = G / np.sqrt(1 + (f / (lp(t) if callable(lp) else lp)) ** (2 * order))
        y[i:i + n] += np.fft.irfft(np.fft.rfft(X[i:i + n] * w[:, None], axis=0) * G[:, None], axis=0) * w[:, None]
    return y[n:n + N] / 2
def bend(x, tempo, semis, how='formant=preserved:pitchq=quality:channels=together'):
    """tempo and pitch by ffmpeg's rubberband; checked to stay within 7 ms of the exact place"""
    if abs(tempo - 1) < 2e-4 and semis == 0: return x
    k = os.path.join(CACHE, hashlib.md5(x.astype('f4').tobytes() + (f'{tempo:.8f}/{semis}' + ('' if how.startswith('formant=preserved:pitchq') else how)).encode()).hexdigest() + '.f32')
    if not os.path.exists(k):
        a = f'rubberband=tempo={tempo:.9f}:pitch={2 ** (semis / 12):.9f}:{how}'; r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', a, '-f', 'f32le', '-'], input=x.astype('<f4').tobytes(), capture_output=True, check=True).stdout; t = k + f'.{os.getpid()}'
        with open(t, 'wb') as h: h.write(r)
        try: os.replace(t, k)
        except PermissionError: os.path.exists(t) and os.remove(t); return np.frombuffer(r, 'f4').reshape(-1, 2).astype('f8')      # another run is reading the same piece
    import time
    for _ in range(50):
        try: return np.frombuffer(open(k, 'rb').read(), 'f4').reshape(-1, 2).astype('f8')
        except PermissionError: time.sleep(.1)      # another run is just putting it there
    raise PermissionError(k)
def split(f, part):
    """only the drum hits ('perc') or only the ringing notes ('harm') of a recording, by median filters on its spectrogram; cached"""
    from scipy.ndimage import median_filter
    k = os.path.join(CACHE, 'split_' + hashlib.md5((f + part).encode()).hexdigest() + '.f32')
    if not os.path.exists(k):
        x = load(f); n, h = 2048, 512; w = np.sqrt(np.hanning(n + 1)[:-1]); X = np.pad(x, ((n, 2 * n), (0, 0))); m = (len(X) - n) // h; F = np.stack([np.fft.rfft(X[i * h:i * h + n] * w[:, None], axis=0) for i in range(m)]); A = np.abs(F).mean(2); H = median_filter(A, (21, 1)); P = median_filter(A, (1, 25)); M = (P if part == 'perc' else H) ** 2 / (P ** 2 + H ** 2 + 1e-12); y = np.zeros_like(X)
        for i in range(m): y[i * h:i * h + n] += np.fft.irfft(F[i] * M[i][:, None], axis=0) * w[:, None]
        t = k + f'.{os.getpid()}'; (y[n:n + len(x)] / 2).astype('f4').tofile(t)
        try: os.replace(t, k)
        except PermissionError: pass
    return np.fromfile(k, 'f4').reshape(-1, 2).astype('f8')
def pan(x, p):  # -1 left, 1 right, the far side only gets quieter
    return x * np.array([min(1, 1 - p), min(1, 1 + p)])
def truepeak(x): return float(20 * np.log10(max(np.abs(resample_poly(x[i:i + 480000], 4, 1, axis=0)).max() for i in range(0, len(x), 480000)) + 1e-9))
def limit(x, ceil=-1.2, look=.004, rel=.09):
    """look-ahead limiter on the true peak; the gain is worked out every 8 samples"""
    c = 10 ** (ceil / 20); Q = 8; u = np.concatenate([np.abs(resample_poly(np.pad(x, ((64, 64), (0, 0)))[max(i, 0):i + 480128], 4, 1, axis=0))[256:256 + 4 * min(480000, len(x) - i)].max(1) for i in range(0, len(x), 480000)])
    p = np.pad(u, (0, -len(u) % (4 * Q))).reshape(-1, 4 * Q).max(1); g = np.minimum(1, c / np.maximum(p, 1e-9)); L = int(look * SR / Q); g = minimum_filter1d(g, 2 * L + 3); r = np.exp(-Q / (rel * SR)); red = 1 - g; o = np.empty_like(red); s = 0.
    for i, v in enumerate(red.tolist()): s = v if v > s else s * r + v * (1 - r); o[i] = s
    g = uniform_filter1d(np.minimum(1 - o, g), L); g = np.interp(np.arange(len(x)), np.arange(len(g)) * Q + (Q - 1) / 2, g); return x * g[:, None], g
def master(x, target=-14., ceil=-1.2):
    g = target - lufs(x)
    for _ in range(3): y, r = limit(x * 10 ** (g / 20), ceil); g += target - lufs(y)
    y, r = limit(x * 10 ** (g / 20), ceil); return y, g, float(-20 * np.log10(r.min())), float((r < .84).mean())
