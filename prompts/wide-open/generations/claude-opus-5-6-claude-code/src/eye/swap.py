"""python eye/swap.py <folder> a b ...   how much each picture differs from the one before it (mean, 0 to 255), and by how many pixels the picture has moved"""
import sys, cv2, numpy as np
r = lambda f: cv2.imread(f"{sys.argv[1]}/{f}.jpg").astype(np.float32); F = [int(x) for x in sys.argv[2:]]
for a, b in zip(F, F[1:]):
    A, B = r(a), r(b); g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (A, B)]; (dx, dy), q = cv2.phaseCorrelate(g[0], g[1], cv2.createHanningWindow(g[0].shape[::-1], cv2.CV_32F)); s = [cv2.Laplacian(x, cv2.CV_32F).std() for x in g]
    print(f"{a}/{b}  difference {np.abs(A - B).mean():5.2f}   moved {dx:+.1f} {dy:+.1f}   sharpness {s[0]:.2f} -> {s[1]:.2f}")
