"""Does a part of the picture change its brightness or colour from one picture to the next, too small for tools/check.py (which looks at the whole picture)? Found the haze that went out in the corners at 1961.
  cd /root/work/beats && py/bin/python tools/steps.py [out/final/done] [1880 1980] [--jobs 40] [--all]
Works on strongly softened pictures, so only broad areas count, no detail. step: how far a picture leaves the line through its neighbours, mean of the picture and strongest spot in levels of 255; area: percent of the picture more than 2 levels off.
STEP: the mean or the area lies far above what the 8 pictures before and after have (so a fast stretch is judged by itself)."""
import argparse, os, sys
from multiprocessing import Pool
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR"); import cv2
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
p = argparse.ArgumentParser(); p.add_argument("dir", nargs="?", default="out/final/done"); p.add_argument("a", type=int, nargs="?", default=0); p.add_argument("b", type=int, nargs="?", default=2999); p.add_argument("--jobs", type=int, default=40); p.add_argument("--all", action="store_true"); a = p.parse_args(); W, H, CHUNK = 320, 180, 20


def soft(f):
    x = cv2.imread(f"{a.dir}/{f:04d}.png")
    return None if x is None else cv2.GaussianBlur(cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 2.5)


def part(fs):
    cv2.setNumThreads(1); P = {f: soft(f) for f in range(fs[0] - 2, fs[-1] + 2)}; R = []
    for f in fs:
        q = [P.get(k) for k in (f - 2, f - 1, f, f + 1)]
        if any(x is None for x in q):
            continue
        s = (q[2] - q[1]) - ((q[1] - q[0]) + (q[3] - q[2])) / 2; m = np.abs(s).max(-1); y, x = np.unravel_index(m.argmax(), m.shape); R.append((f, float(m.mean()), float(m.max()), float((m > 2).mean() * 100), x * 8, y * 8))
    return R


if __name__ == "__main__":
    fs = list(range(a.a, a.b + 1))
    with Pool(a.jobs) as pool:
        R = sorted(r for q in pool.imap_unordered(part, [fs[i:i + CHUNK] for i in range(0, len(fs), CHUNK)]) for r in q)
    D = {r[0]: r for r in R}; odd = []
    for f, mean, top, area, x, y in R:
        n = [D[k] for k in range(f - 8, f + 9) if k in D and abs(k - f) > 2]; m0, a0 = (float(np.median([r[i] for r in n])) if n else 0. for i in (1, 3)); bad = mean > .25 + 2.2 * m0 or area > 3 + 3 * a0
        if bad or a.all:
            print(f"{f} ({f / 60:.2f} s) step {mean:.2f} (around it {m0:.2f}), strongest {top:.1f} at {x},{y}, area {area:.1f} % (around it {a0:.1f})" + ("   STEP" if bad else ""))
        odd += [f] * bad
    print(f"{len(R)} pictures looked at, steps: {odd or 'none'}")
