"""Looks for faults across film frames, on the farm:  py/bin/python tools/check.py out/done [--ext png] [--step 1] [--jobs 12]
Missing or broken files, black or blown frames, jumps in brightness or colour, single frames that differ from both neighbours (pops), frames that do not change (stalls)."""
import argparse, os, sys
import cv2
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")); import film
p = argparse.ArgumentParser(); p.add_argument("dir"); p.add_argument("--ext", default="png"); p.add_argument("--step", type=int, default=1); p.add_argument("--jobs", type=int, default=12); p.add_argument("--from", dest="a", type=int, default=0); p.add_argument("--to", dest="b", type=int, default=film.LAST); a = p.parse_args()
fr = list(range(a.a, a.b + 1, a.step))


def small(f):
    q = f"{a.dir}/{f:04d}.{a.ext}"
    if not os.path.exists(q):
        return f, "missing", None
    x = cv2.imread(q)
    if x is None or x.std() == 0:
        return f, "broken or empty", None
    return f, x.shape[:2], cv2.resize(x, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)


if __name__ == "__main__":
    cv2.setNumThreads(1)
    with Pool(a.jobs) as pool:
        r = pool.map(small, fr, chunksize=8)
    bad = [(f, s) for f, s, x in r if x is None]; ok = [(f, s, x) for f, s, x in r if x is not None]; sizes = {s for _, s, _ in ok}; print(f"{len(ok)} of {len(fr)} frames there, sizes {sizes}")
    for f, s in bad[:20]:
        print("  ", f, s)
    m = np.array([x.mean() for _, _, x in ok]); n = [f for f, _, _ in ok]; d = np.array([np.abs(ok[i + 1][2] - ok[i][2]).mean() for i in range(len(ok) - 1)]); med = np.array([np.median(d[max(0, i - 8):i + 9]) for i in range(len(d))])
    for i in range(1, len(ok) - 1):
        around = np.abs(ok[i + 1][2] - ok[i - 1][2]).mean()
        if min(d[i - 1], d[i]) > 3 * around + 1.2:
            print(f"   POP {n[i]}: differs from both neighbours by {d[i - 1]:.1f} and {d[i]:.1f}, they from each other by {around:.1f}")
        if d[i] > 5 * med[i] + 3:
            print(f"   JUMP {n[i]} to {n[i + 1]}: {d[i]:.1f}, usual here {med[i]:.1f}")
    still = [n[i + 1] for i in range(len(d)) if d[i] < max(.06, .12 * med[i])]; print(f"   frames that hardly change: {len(still)} {still[:12]}")
    print("   mean brightness by second:", " ".join(f"{int(f / 60)}:{v:.0f}" for f, v in list(zip(n, m))[::max(1, 120 // a.step)]))
