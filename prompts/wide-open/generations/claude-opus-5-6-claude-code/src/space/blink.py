"""Finds things that are in the picture for one to three frames only. On the farm:  py/bin/python space/blink.py DIR FROM TO [step]
A patch counts when it differs from the picture before AND after while these two agree with each other. Prints the strongest patches: frame, place (x, y in 0..1), strength (0..255)."""
import os, sys, cv2, numpy as np
from multiprocessing import Pool
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 2
F = [f for f in range(a, b + 1, st) if os.path.exists(f"{d}/{f:04d}.jpg")]
def load(f): cv2.setNumThreads(1); return cv2.resize(cv2.imread(f"{d}/{f:04d}.jpg"), (40, 23), interpolation=cv2.INTER_AREA).astype(np.float32)
if __name__ == "__main__":
    with Pool(4) as p: X = np.stack(p.map(load, F))
    out = []
    for gap in (1, 2):                                   # there for one picture, or for two
        for i in range(1, len(F) - gap):
            if F[i + gap] - F[i - 1] != (gap + 1) * st: continue
            p, q = X[i - 1], X[i + gap]; mid = X[i:i + gap].mean(0); s = np.abs(mid - (p + q) / 2).max(-1) - 1.2 * np.abs(p - q).max(-1); y, x = np.unravel_index(s.argmax(), s.shape); out.append((float(s.max()), F[i], gap, (x + .5) / 40, (y + .5) / 23, int((s > 8).sum())))
    out.sort(reverse=True); print(len(F), "pictures", F[0], F[-1])
    for s, f, g, x, y, n in out[:14]: print(f"{f}{'' if g == 1 else '-' + str(f + st)}  at {x:.2f} {y:.2f}  strength {s:.0f}  patches {n}")
