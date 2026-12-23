"""approved.py [A] [B] [JOBS]      the finished final (out/final_done) against the approved film (out/rough2_done, even pictures, 1280 x 720, no motion blur), small: is something missing, shifted, brighter? Both to 160 x 90. Prints for every second the mean difference and the largest field of 16 x 9 (of 255), and the 25 worst pictures."""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
A, B, J = (int(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((1, 0), (2, 6441), (3, 12))); cv2.setNumThreads(1)


def one(f):
    a, b = f"out/rough2_done/{f:04d}.jpg", f"out/final_done/{f:04d}.png"
    if not (os.path.exists(a) and os.path.exists(b)): return None
    x, y = (cv2.resize(cv2.GaussianBlur(cv2.resize(cv2.imread(p), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 6), (160, 90), interpolation=cv2.INTER_AREA) for p in (a, b)); d = y - x
    (dx, dy), r = cv2.phaseCorrelate(*(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY) for z in (x, y)), np.outer(np.hanning(90), np.hanning(160)).astype(np.float32)); g = np.abs(cv2.resize(d, (16, 9), interpolation=cv2.INTER_AREA)).max(2); k = np.unravel_index(g.argmax(), g.shape); return f, np.abs(d).mean(), g.max(), (k[1] + .5) / 16, (k[0] + .5) / 9, d.mean(), dx * 16, dy * 16


if __name__ == "__main__":
    with ProcessPoolExecutor(J) as ex: R = [r for r in ex.map(one, range(A - A % 2, B + 1, 2), chunksize=16) if r]
    R = np.array(R); print(len(R), "pairs; mean difference %.2f, brightness %.2f, largest field %.1f" % (R[:, 1].mean(), R[:, 5].mean(), R[:, 2].max()))
    print("by 3 seconds (mean difference / largest field):", "  ".join(f"{int(s) * 3}s {R[k, 1].mean():.1f}/{R[k, 2].max():.0f}" for s in np.unique(R[:, 0] // 180) for k in [R[:, 0] // 180 == s]))
    for r in R[np.argsort(-R[:, 2])][:25]: print("%5d = %6.2f s   mean %.1f   field %.0f at %.2f, %.2f   brightness %+.1f   shift %.1f, %.1f" % (r[0], r[0] / 60, *r[1:]))
