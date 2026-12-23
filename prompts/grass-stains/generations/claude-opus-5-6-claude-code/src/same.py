"""Does the final show the same film as the approved preview?  python src/same.py out/final out/p2 <step>   compares the drawn pictures at 480x270"""
import os, sys, cv2, numpy as np, OpenEXR
from multiprocessing import Pool
def rd(p):
    ch = OpenEXR.File(p).channels(); x = np.asarray(next(iter(ch.values())).pixels, np.float32)[..., :3] if len(ch) == 1 else np.stack([np.asarray(ch[k].pixels, np.float32) for k in "RGB"], -1)
    return np.sqrt(np.clip(cv2.resize(x, (480, 270), interpolation=cv2.INTER_AREA), 0, 2))
def one(f):
    a, b = rd(f"{sys.argv[1]}/{f}"), rd(f"{sys.argv[2]}/{f}"); return f, float(np.abs(a - b).mean() / b.mean()), float(a.mean() / b.mean() - 1), float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
if __name__ == "__main__":
    L = sorted(f for f in os.listdir(sys.argv[1]) if f[:4].isdigit() and f.endswith(".exr") and "part" not in f)[::int(sys.argv[3])]
    with Pool(8) as q: R = q.map(one, L)
    w = min(R, key=lambda r: r[3]); print(len(R), "compared; mean difference", f"{100 * np.mean([r[1] for r in R]):.2f} %, brightness differs at most {100 * max(abs(r[2]) for r in R):.2f} %, least alike {w[0]}: {w[3]:.4f}")
