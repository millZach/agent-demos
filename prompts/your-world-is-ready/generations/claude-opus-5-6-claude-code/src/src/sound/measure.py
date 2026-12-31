"""measure.py file.wav...   tempo, where the beats lie, loudness per bar, how well second 40.5 joins second 0"""
import sys
import wave

import numpy as np


def load(p):
    w = wave.open(p, "rb")
    n, c, b, r = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    d = w.readframes(n)
    if b == 2:
        a = np.frombuffer(d, "<i2").astype(np.float32) / 32768
    elif b == 3:
        q = np.frombuffer(d, np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((q[:, 0] | q[:, 1] << 8 | q[:, 2] << 16) ^ 0x800000) - 0x800000
        a = a.astype(np.float32) / 2 ** 23
    else:
        a = np.frombuffer(d, "<f4" if b == 4 else "<f8").astype(np.float32)
    return a.reshape(-1, c), r


def onset(m, r, hop=480, win=2048):
    n = (len(m) - win) // hop
    f = np.lib.stride_tricks.sliding_window_view(m, win)[::hop][:n] * np.hanning(win)
    S = np.log1p(50 * np.abs(np.fft.rfft(f, axis=1)))
    d = np.clip(np.diff(S, axis=0), 0, None).sum(1)
    k = np.hanning(9)
    d = d - np.convolve(d, np.ones(81) / 81, "same")
    return np.convolve(np.clip(d, 0, None), k / k.sum(), "same"), hop / r, win / 2 / r


if __name__ == "__main__":
    for p in sys.argv[1:]:
        a, r = load(p)
        m = a.mean(1)
        o, dt, lag = onset(m, r)
        t = np.arange(len(o)) * dt + lag
        best = []
        for bpm in np.arange(70, 91, .1):                             # how well a steady grid of this tempo fits
            T = 60 / bpm
            z = np.abs(np.sum(o * np.exp(-2j * np.pi * t / T))) / o.sum()
            best.append((z, bpm))
        z, bpm = max(best)
        T = .75
        q = np.sum(o * np.exp(-2j * np.pi * t / T))
        ph = (np.angle(q) * -T / 2 / np.pi) % T
        bar = [np.sum(o * np.exp(-2j * np.pi * t / 2.25))]
        pb = (np.angle(bar[0]) * -2.25 / 2 / np.pi) % 2.25
        # drift of the beat inside the piece
        dr = []
        for s in np.arange(0, len(a) / r - 9, 4.5):
            k = (t >= s) & (t < s + 9)
            qq = np.sum(o[k] * np.exp(-2j * np.pi * t[k] / T))
            dr.append(((np.angle(qq) * -T / 2 / np.pi) + T / 2) % T - T / 2)
        rms = [20 * np.log10(np.sqrt(np.mean(m[int(s * r):int((s + 2.25) * r)] ** 2)) + 1e-9) for s in np.arange(0, len(a) / r - 2, 2.25)]
        first = np.argmax(np.abs(m) > .02 * np.abs(m).max()) / r
        print(f"{p.split('/')[-1]}: {len(a) / r:.2f} s, {r} Hz, {a.shape[1]} ch, peak {np.abs(a).max():.2f}, first sound {first:.2f} s")
        print(f"   best steady tempo {bpm:.1f} (fit {z:.2f}), fit at 80: {np.abs(q) / o.sum():.2f}, beat lies at {ph:.3f} s, bar at {pb:.2f} s; beat place along the piece:", " ".join(f"{x * 1000:+.0f}" for x in dr), "ms")
        print("   loudness per bar:", " ".join(f"{x:.0f}" for x in rms))
