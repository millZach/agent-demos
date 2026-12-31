"""gives the rough film the light of the approved look test: deep shadows, dim middle, white sky, more colour, and slow auto exposure like a phone.
grade.py IN_DIR OUT_DIR FIRST LAST      (files are numbered from 1)"""
import sys, os, numpy as np
from multiprocessing import Pool
from PIL import Image
a, b, f, l = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(b, exist_ok=True)
X = [0, .040, .073, .117, .178, .250, .310, .380, .470, .60, 1.0]; Y = [0, .009, .028, .090, .175, .285, .430, .640, .86, .97, 1.0]; SAT = float(os.environ.get("SAT", 2.0)); LUT = np.interp(np.linspace(0, 1, 1025), X, Y); LY = np.array([.2126, .7152, .0722], np.float32)
def meter(i):
    p = "%s/%04d.jpg" % (a, i)
    if not os.path.exists(p): return np.nan
    y = np.asarray(Image.open(p).convert("RGB").resize((160, 88), Image.BOX)).astype(np.float32) @ LY / 255; return float(np.exp(np.mean(np.log(np.clip(y, .02, .5)))))
def one(t):
    i, g, e = t; p = "%s/%04d.jpg" % (a, i)
    if not os.path.exists(p): return 0
    x = (np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255) ; x = 1 - (1 - np.clip(x, 0, 1)) ** g if g > 1 else x * g; y = x @ LY; z = np.interp(y, np.linspace(0, 1, 1025), LUT); z = z + (np.maximum(z, y * .92) - z) * e; c = x - y[..., None]; m = np.abs(c).max(-1); k = np.maximum(SAT / (1 + 3.2 * m), 1.0) * np.clip(z / np.maximum(y, .02), .55, 1.25)
    o = z[..., None] + c * k[..., None]; w = (1 - np.clip((z - .55) / .35, 0, 1))[..., None]; o = o * (1 + (np.array([1.07, .985, .83], np.float32) - 1) * w); Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save("%s/%04d.jpg" % (b, i), quality=95, subsampling=0); return 1
if __name__ == "__main__":
    r = list(range(f, l + 1))
    with Pool(12) as p:
        M = np.array(p.map(meter, r, chunksize=8)); ok = np.isfinite(M); L = np.interp(r, np.array(r)[ok], np.log(M[ok])); w = np.hanning(43); w /= w.sum(); L = np.convolve(np.pad(L, 21, mode="edge"), w, "valid") if ok.sum() > 100 else L; u_ = os.environ.get('LIFT'); T_ = np.full(len(r), float(os.environ.get('MID', .185))); E_ = np.zeros(len(r))
        for w3 in (u_.split(';') if u_ else []): a0, b0, f0 = map(float, w3.split(',')); q_ = np.array(r, float); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); E_ += (f0 > 1) * .75 * (sm((q_ - a0) / 50 + .5) * sm((b0 - q_) / 50 + .5)); T_ *= f0 ** (sm((q_ - a0) / 50 + .5) * sm((b0 - q_) / 50 + .5))
        g = np.exp((np.log(T_) - L) * .75).clip(.7, 3.2); print("graded", sum(p.map(one, list(zip(r, g, E_)), chunksize=4)), "exposure %.2f to %.2f" % (g.min(), g.max()))
