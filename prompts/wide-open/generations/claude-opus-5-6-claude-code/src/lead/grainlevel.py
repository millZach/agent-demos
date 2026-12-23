"""grainlevel.py PART A B [step]      fine grain of the raw light and of the finished picture, frame by frame (16 x 9 fields, median), with the time it was drawn. Shows whether pictures drawn at different times differ in noise."""
import sys, os, time, cv2, numpy as np
sys.path[:0] = ["src", "."]
import finish
from concurrent.futures import ProcessPoolExecutor
part, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 1


def lev(x):
    n = x - cv2.GaussianBlur(x, (0, 0), 1); return float(np.median(np.sqrt(cv2.resize((n ** 2).mean(2), (16, 9), interpolation=cv2.INTER_AREA))))


def one(f):
    cv2.setNumThreads(1); q = f"out/final/{part}/{f:04d}.exr"; p = f"out/final_done/{f:04d}.png"
    if not (os.path.exists(q) and os.path.exists(p)): return None
    r = finish.read(q).astype(np.float32); r = np.log2(np.clip(r, 1e-4, None) + .02); x = cv2.imread(p).astype(np.float32); return f, lev(r), lev(x), float(x.mean()), time.strftime("%H:%M", time.gmtime(os.path.getmtime(q))), time.strftime("%H:%M", time.gmtime(os.path.getmtime(p))), os.path.getsize(q) / 1e6


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as x:
        for r in x.map(one, range(a, b + 1, st)):
            if r: print("%d  raw %.4f  finished %.3f  mean %.2f  drawn %s  finished %s  %.1f MB" % r)
