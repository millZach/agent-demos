"""Is the final the film that Zach has seen?  py/bin/python tools/same.py [folder out/final_done] [rough out/rough2_done] [jobs 6]     compares every finished picture with the same picture of the rough film (small, softened): colour of the whole and of 16 x 9 fields. Says LOOK where they differ more than blur and grain explain."""
import glob, os, sys, cv2, numpy as np
from multiprocessing import Pool
A = sys.argv[1] if len(sys.argv) > 1 else "out/final_done"; B = sys.argv[2] if len(sys.argv) > 2 else "out/rough2_done"; J = int(sys.argv[3]) if len(sys.argv) > 3 else 6
def get(p, k):
    x = cv2.imread(p, k); return None if x is None else cv2.GaussianBlur(cv2.resize(x, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 2)
def one(f):
    a = get(f"{A}/{f:04d}.png", cv2.IMREAD_REDUCED_COLOR_4); b = get(f"{B}/{f:04d}.jpg", cv2.IMREAD_REDUCED_COLOR_2)
    if a is None or b is None: return None
    m = (a - b).mean((0, 1)); d = cv2.resize(a - b, (16, 9), interpolation=cv2.INTER_AREA); c = np.abs(d).max(2); y, x = np.unravel_index(np.argmax(c), c.shape); return f, m, c.max(), (x + .5) / 16, (y + .5) / 9, np.abs(a - b).mean()
if __name__ == "__main__":
    cv2.setNumThreads(1); fs = sorted(int(os.path.basename(p)[:4]) for p in glob.glob(f"{A}/[0-9]*.png")); fs = [f for f in fs if os.path.exists(f"{B}/{f:04d}.jpg")]
    with Pool(J) as pool: R = [r for r in pool.map(one, fs, chunksize=8) if r]
    bad = [r for r in R if np.abs(r[1]).max() > 1.5 or r[2] > 18]; print(f"{len(R)} pictures compared, mean difference {np.mean([r[5] for r in R]):.2f}, colour of the whole at most {max(np.abs(r[1]).max() for r in R):.1f}, {len(bad)} to look at"); last = -99
    for f, m, c, x, y, d in bad:
        if f - last > 12 or c > 40: print(f"   {f} ({f / 60:.2f} s): colour {m.round(1)} (blue green red), largest field {c:.0f} at {x:.2f} {y:.2f}")
        last = f
