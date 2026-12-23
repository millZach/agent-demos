"""Once: unpack the piano samples (trimmed to the hammer, 48 kHz) and measure how loud each one is."""
import json, sys, numpy as np, soundfile as sf
from multiprocessing import Pool
from scipy.signal import resample_poly
from piano import HERE, SAL, NM, ROOTS, WORK, SR
D = HERE / "lib/npy"; D.mkdir(exist_ok=True)
def one(a):
    r, l = a; x, sr = sf.read(SAL / f"{NM[r % 12]}{r // 12 - 1}v{l}.flac", dtype="float32", always_2d=True, stop=20 * 48000)
    if sr != SR: x = resample_poly(x, SR, sr).astype("float32")
    e = np.abs(x).max(1); on = int(np.argmax(e > .10 * e[:SR // 2].max())); x = x[max(0, on - 96):].copy(); x[:48] *= np.linspace(0, 1, 48)[:, None]; np.save(D / f"{r}_{l}.npy", x)
    return r, l, float(20 * np.log10(np.sqrt((x[:SR // 2] ** 2).mean()) + 1e-9)), sr, on
if __name__ == "__main__":
    with Pool(14) as p: res = p.map(one, [(r, l) for r in ROOTS for l in range(1, 13)], chunksize=4)
    a = np.zeros((30, 12)); [a.__setitem__(((r - 21) // 3, l - 1), v) for r, l, v, _, _ in res]; (WORK / "levels.json").write_text(json.dumps(a.tolist())); print({s for *_, s, _ in res}, "onset", max(o for *_, o in res)); print(np.round(a[::3], 0))
