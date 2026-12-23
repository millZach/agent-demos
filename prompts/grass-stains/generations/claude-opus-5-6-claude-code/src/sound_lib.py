"""Grass Stains sound: small shared tools. Only numpy, scipy, pillow and ffmpeg."""
import numpy as np, subprocess, os, re
from scipy import signal as sg
SR = 48000; N = 48 * SR; HOME = "/work/grass/sound/"; RAW = HOME + "raw/"; CACHE = "/work/grass/cache/"

def read(path, mono=True):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR), "-ac", "1" if mono else "2", "-"], capture_output=True).stdout
    x = np.frombuffer(p, "f4").astype(np.float64); return x if mono else x.reshape(-1, 2)
def write(path, x, bits=24):
    x = np.asarray(x, "f4"); ch = 1 if x.ndim == 1 else x.shape[1]; tmp = path[:-4] + ".tmp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-c:a", "pcm_s24le" if bits == 24 else "pcm_s16le", tmp], input=x.tobytes(), check=True); os.replace(tmp, path)
def db(x): return 20 * np.log10(np.maximum(np.abs(x), 1e-9))
def lin(d): return 10 ** (np.asarray(d) / 20)
def rms(x, sec=0.02): n = max(1, int(sec * SR)); return np.sqrt(np.maximum(np.convolve(x * x, np.ones(n) / n, "same"), 1e-18))
def sos(x, kind, f, order=2): return sg.sosfiltfilt(sg.butter(order, f, kind, fs=SR, output="sos"), x, axis=0)
def hp(x, f, o=2): return sos(x, "highpass", f, o)
def lp(x, f, o=2): return sos(x, "lowpass", f, o)
def bp(x, a, b, o=2): return sos(x, "bandpass", (a, b), o)
def onsets(x, gap=0.12, over=9, lo=80):
    """times (s) of sudden rises: short level above the level just before it"""
    y = hp(x, lo); h = SR // 200; m = len(y) // h; e = db(np.sqrt((y[:m * h].reshape(m, h) ** 2).mean(1)) + 1e-7); b = np.array([np.median(e[max(0, i - 24):max(1, i - 1)]) for i in range(m)]); r = e - b; out = []
    for i in range(1, m - 1):
        if r[i] > over and r[i] >= r[max(0, i - 6):i + 7].max() and (not out or i * h / SR - out[-1][0] > gap): out.append((round(i * h / SR, 3), round(e[i], 1)))
    return out
def picture(x, w=460, h=150, fmax=16000, dur=None):
    """log-frequency spectrogram with a level line, for looking at"""
    n = 2048; hop = max(1, len(x) // w); f, t, S = sg.stft(np.pad(x, n // 2), SR, nperseg=n, noverlap=n - min(hop, n), boundary=None); S = db(S); fy = np.geomspace(60, fmax, h)[::-1]; k = np.clip((fy / SR * n).round().astype(int), 0, n // 2); I = S[k]
    I = I[:, np.linspace(0, I.shape[1] - 1, w).astype(int)]; I = np.clip((I + 105) / 75, 0, 1); im = np.stack([np.clip(I * 2.2 - .5, 0, 1), np.clip(I * 1.6 - .25, 0, 1) ** 1.2, np.clip(np.sin(I * np.pi) * .75 + (I > .8) * (I - .8) * 5, 0, 1)], -1); return (im * 255).astype("u1")
