"""venv/bin/python v4/smooth.py DIR DIGITS FROM TO : neighbouring pictures. Finds jumps (one step far bigger than the steps around it) and flicker from picture to picture (whole frame and fields of the picture)."""
import sys, os, numpy as np, cv2
from multiprocessing import Pool
D, Z, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); cv2.setNumThreads(1)
def one(i):
    f = f"{D}/{i:0{Z}d}.jpg"; m = cv2.imread(f) if os.path.exists(f) and os.path.getsize(f) else None; return None if m is None else cv2.resize(m, (320, 180), interpolation=cv2.INTER_AREA).mean(2).astype(np.float32)
if __name__ == "__main__":
    os.nice(5)
    with Pool(16) as p: a = p.map(one, range(A, B + 1), chunksize=4)
    runs = []; r = []
    for k, x in enumerate(a):
        if x is None: r = []
        else:
            if not r: runs.append(r)
            r.append(k)
    print("missing", sum(x is None for x in a), "runs", [(A + r[0], A + r[-1]) for r in runs if r])
    for r in [r for r in runs if len(r) > 5]:
        s = np.stack([a[k] for k in r]); m = s.mean((1, 2)); f = s.reshape(len(s), 18, 10, 32, 10).mean((2, 4))
        d2 = np.abs(m[1:-1] - (m[:-2] + m[2:]) / 2); st = np.abs(np.diff(s, axis=0)).mean((1, 2)); med = np.array([np.median(st[max(0, i - 4):i + 5]) for i in range(len(st))])
        j = [(A + r[i + 1], round(float(st[i] / med[i]), 2)) for i in np.where(st > 1.5 * med + .3)[0]]
        t = np.abs(f[1:-1] - (f[:-2] + f[2:]) / 2); w = np.unravel_index(t.argmax(), t.shape)
        print(f"{A + r[0]}-{A + r[-1]}: light {m[0]:.1f}..{m[-1]:.1f}, whole-frame flicker max {d2.max():.2f} at {A + r[1 + int(d2.argmax())]}, field max {t.max():.1f} at picture {A + r[1 + w[0]]} row {w[1]} col {w[2]}, jumps {j}")
