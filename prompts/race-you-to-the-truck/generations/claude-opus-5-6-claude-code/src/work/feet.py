"""single paw hits cut from the recorded gallops and laid exactly on the footfalls of the film"""
import numpy as np, wave
from scipy.signal import butter, sosfiltfilt, find_peaks
SR = 48000; S = "/root/collie/sound/"
def rd(n): w = wave.open(S + n + ".wav"); return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768
def hits(name, pre=.010, post=.150):
    x = rd(name); m = x.mean(1); y = np.abs(sosfiltfilt(butter(2, (60, 900), "band", fs=SR, output="sos"), m)); k = int(.006 * SR); e = np.convolve(y, np.ones(k) / k, "same")[::48]; pk, _ = find_peaks(e, height=np.percentile(e, 86), distance=60); out = []
    for q in pk:
        a, b = int((q / 1000 - pre) * SR), int((q / 1000 + post) * SR)
        if a < 0 or b > len(x) or e[max(q - 60, 0):max(q - 18, 1)].max(initial=0) > .55 * e[q]: continue          # a clean start
        nx = e[q + 45:q + 150]; cut = np.argmax(nx > .75 * e[q]) + 45 if (nx > .75 * e[q]).any() else 150; n = int((pre + min(cut - 8, 150) / 1000) * SR); s = x[a:a + n].copy(); f = int(.006 * SR); s[:f] *= np.linspace(0, 1, f)[:, None]; f = min(int(.045 * SR), n // 2); s[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5; out.append(s / (np.abs(s).max() + 1e-6))
    return out
def lay(C, dur, kinds, seed=2):
    """kinds: list of (first second, last second, recording, dB)"""
    r = np.random.default_rng(seed); M = np.zeros((int(dur * SR) + SR, 2)); bank = {k: hits(k) for _, _, k, _ in kinds}; ph, t, g = C.PH, C.t, C.gal
    for d, db, pn in ((.095, 0, .14), (.205, .8, -.14), (.470, -5.5, .06), (.565, -4.5, -.06)):
        k = np.where((np.floor(ph[1:] - d) > np.floor(ph[:-1] - d)) & (ph[1:] > ph[:-1]))[0]
        for i in k:
            u = (np.floor(ph[i + 1] - d) + d - ph[i]) / (ph[i + 1] - ph[i]); q = t[i] + u * (t[i + 1] - t[i])
            if g[i] < .35: continue
            for a, b, name, lv in kinds:
                if a <= q < b:
                    x = bank[name][r.integers(len(bank[name]))]; rr = r.uniform(.90, 1.07) * (1.0 if db > -2 else 1.10); n = int(len(x) / rr); x = np.stack([np.interp(np.arange(n) * rr, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1); j = int((q - .010 / rr) * SR); A = 10 ** ((lv + db + r.normal(0, 1.1)) / 20); y = x * A * np.array([1 - pn, 1 + pn])
                    if j < 0: y = y[-j:]; j = 0
                    M[j:j + len(y)] += y[:len(M) - j]
    return M[:int(dur * SR)]
if __name__ == "__main__":
    for n in ("gallop_dirt", "gallop_dirt_alt", "gallop_ferns", "gallop_gravel"): h = hits(n); print(n, len(h), "clean hits, lengths ms", [int(len(x) / 48) for x in h[:12]])
