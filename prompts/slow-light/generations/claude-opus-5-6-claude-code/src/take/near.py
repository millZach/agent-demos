"""Is anything of our own body in finished pictures? Counts the points of the picture that lie nearer than 1.4 m to our eye (the places are saved next to each picture).   python take/near.py out/prev1/D/png [metres]"""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
D = pathlib.Path(sys.argv[1]); far = float((sys.argv[2:] or [1.4])[0])
def one(f):
    try: z = np.load(f); d = np.linalg.norm(z["pos"] - z["eye"], axis=2); k = (d < far) & (d > .02) & (np.abs(z["pos"]).sum(2) > 1e-6); y, x = np.nonzero(k); s = 1920 / k.shape[1]; return int(f.stem), int(k.sum()), (round(float(d[k].min()), 2), int(x.min() * s), int(x.max() * s), int(y.min() * s), int(y.max() * s)) if k.any() else None
    except Exception as e: return int(f.stem), -1, str(e)[:60]
if __name__ == "__main__":
    F = sorted(D.glob("[0-9]*.npz"))
    with ProcessPoolExecutor(24) as ex: R = list(ex.map(one, F, chunksize=2))
    hit = [r for r in R if r[1]]; print(f"{D}: {len(R)} pictures, {R[0][0]} to {R[-1][0]}; something within {far} m in {len(hit)}"); [print("  frame", n, f"({(n - 1) / 30:.2f} s): {k} points of 518400, nearest {q[0]} m, x {q[1]} to {q[2]}, y {q[3]} to {q[4]}" if k > 0 else q) for n, k, q in hit[::max(1, len(hit) // 14)]]
