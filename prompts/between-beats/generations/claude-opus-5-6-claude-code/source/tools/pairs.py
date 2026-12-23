"""Two pictures one after the other, and what motion does not explain between them:  py/bin/python tools/pairs.py OUT.jpg [--raw out/final] dna:1698,1700 atom:2068,2070 ..."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE); sys.path.insert(0, "src"); import cv2, numpy as np, film
from multiprocessing import Pool
A = sys.argv[2:]; raw = "out/final"
if "--raw" in A: i = A.index("--raw"); raw = A[i + 1]; del A[i:i + 2]
def P(n, f):
    x = film.read(f"{raw}/{n}/{f:04d}.exr"); y = film.finish(np.ascontiguousarray(x[..., :3].copy()), f); return cv2.resize((np.clip(y, 0, 1) * 255).astype(np.float32)[..., ::-1], (640, 360), interpolation=cv2.INTER_AREA)
def L(x, t): x = np.clip(x, 0, 255).astype(np.uint8).copy(); cv2.putText(x, t, (8, 24), 0, .6, (255, 255, 255), 2); return x
def row(w):
    cv2.setNumThreads(1); n, fr = w.split(":"); a, b = map(int, fr.split(",")); p, q = P(n, a), P(n, b); g = lambda x: np.clip(x.mean(-1), 0, 255).astype(np.uint8); v = cv2.DISOpticalFlow_create(1).calc(g(q), g(p), None); yy, xx = np.mgrid[0:360, 0:640].astype(np.float32)
    d = q - cv2.remap(p, xx + v[..., 0], yy + v[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); s = cv2.GaussianBlur(d, (0, 0), 5); return np.hstack([L(p, f"{n} {a}"), L(q, f"{n} {b}"), L(128 + 10 * s, f"left over x10, mean {d.mean():.2f}, most {np.abs(s).max():.1f} of 255")])
if __name__ == "__main__":
    with Pool(min(len(A), 12)) as p: cv2.imwrite(sys.argv[1], np.vstack(p.map(row, A)), [1, 92])
