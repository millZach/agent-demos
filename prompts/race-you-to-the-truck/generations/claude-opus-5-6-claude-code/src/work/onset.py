"""where the paws hit in the recorded gallops: stride length and clear hits"""
import numpy as np, wave, sys
from scipy.signal import butter, sosfiltfilt, find_peaks
SR = 48000
for n in sys.argv[1:]:
    w = wave.open("/root/collie/sound/" + n + ".wav"); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float).mean(1) / 32768; y = sosfiltfilt(butter(2, (60, 900), "band", fs=SR, output="sos"), x); e = np.abs(y); k = int(.006 * SR); e = np.convolve(e, np.ones(k) / k, "same")[::48]; d = np.maximum(np.diff(np.log(e + 1e-4), prepend=0), 0); f = np.convolve(d * e, np.ones(5) / 5, "same"); f -= f.mean(); ac = np.correlate(f, f, "full")[len(f) - 1:]; ac /= ac[0]; p, _ = find_peaks(ac[150:700], prominence=.05); p += 150; top = sorted(p, key=lambda q: -ac[q])[:4]; pk, pr = find_peaks(e, height=np.percentile(e, 88), distance=35); print(n, "%.1f s" % (len(x) / SR), "periods ms", [(int(q), round(float(ac[q]), 2)) for q in top], "| hits (s):", " ".join("%.2f" % (q / 1000) for q in pk[:36]))
