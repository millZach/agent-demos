"""rd30_tsm.py : the shorts calmed in time (stage -> lib); hers cling to the skin and get a wider mean, his only the change from picture to picture taken out"""
import numpy as np; from scipy.ndimage import convolve1d
S, L = "/root/collie/cache/rd30/stage3/rd30_cloth_%s_shorts_raw.npy", "/root/collie/cache/rd30/stage3/rd30_cloth_%s_shorts.npy"
for w, s in (("woman", 2.2), ("man", .85)):
    q = np.load(S % w).astype(np.float32); n = int(np.ceil(3 * s)); k = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum(); o = convolve1d(q, k, axis=0, mode="nearest"); print(w, "kernel", k.round(3), "moved mm: mean %.2f, 99 %% %.2f, most %.1f" % tuple(f(np.abs(o - q)[::7]) / 200 for f in (np.mean, lambda a: np.percentile(a, 99), np.max))); np.save(L % w, np.round(o).astype(np.int16))
