"""Sudden stops anywhere (a sound cut off instead of ringing out): places where the notes (200 to 6000 Hz) fall by more than 9 dB within 12 ms. The silent beat at 27.44 must show up. python tools/stops.py D.wav ..."""
import os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dsp import *; from scipy.signal import butter, sosfiltfilt
S = butter(4, (200, 6000), 'bp', fs=SR, output='sos')
for f in sys.argv[1:]:
    y = sosfiltfilt(S, load(f).mean(1)); n = 480; e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-5; w = lambda a: np.sqrt(np.convolve(e ** 2, np.ones(4) / 4)[a:]); m = np.sqrt(np.convolve(e ** 2, np.ones(4) / 4)); r = 20 * np.log10(m[3:len(e) - 5] / m[8:len(e)]); k = [i for i in np.where((r > 9) & (m[3:len(e) - 5] > 1.5e-3))[0] if r[i] == r[max(0, i - 15):i + 16].max()]; print(f, ' '.join(f'{(i + 4) / 100:.2f}s:-{r[i]:.0f}dB' for i in k) or 'none')
