"""shimmer.py FOLDER A B [show 20] [ext]      processor only. Even and odd pictures of the final were drawn at different times. If they differ a little (a lamp, a colour, a thing that only one of them has), the film shimmers 30 times a second and no test of neighbours sees it, because every step looks alike.
Every picture becomes 64 x 36 cells. In windows of 24 pictures (N=): how far do the even ones lie above the odd ones, once the smooth change over the window (a curve of fifth order, K=) is taken away? Compared with what is left over without any pattern in the same cell.
Prints windows and cells where that is more than .8 of 255 and more than 5 times the leftover, and both halves of the window say the same (fast petals give chance hits otherwise)."""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); show = int(sys.argv[4]) if len(sys.argv) > 4 else 20; ext = sys.argv[5] if len(sys.argv) > 5 else "png"; W, H = 64, 36; N = int(os.environ.get("N", 24)); K = int(os.environ.get("K", 5))


def cells(f):
    cv2.setNumThreads(1); p = cv2.imread(f"{d}/{f:04d}.{ext}", cv2.IMREAD_REDUCED_COLOR_2); return None if p is None else cv2.resize(p, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)


if __name__ == "__main__":
    F = list(range(a, b + 1))
    with ProcessPoolExecutor(12) as x: C = list(x.map(cells, F, chunksize=8))
    if any(c is None for c in C): print("missing:", [f for f, c in zip(F, C) if c is None][:20]); sys.exit(1)
    C = np.stack(C); u = np.linspace(-1, 1, N); B = np.stack([u**k for k in range(K + 1)], 1); alt = np.array([1. if k % 2 == 0 else -1. for k in range(N)]); P = np.eye(N) - B @ np.linalg.pinv(B); q = P @ alt; q /= q @ q; out = []
    for i in range(0, len(F) - N + 1, 4):
        w = C[i:i + N]; s = np.tensordot(q, w, 1) * (1 if F[i] % 2 == 0 else -1); r = np.tensordot(P, w, 1) - np.tensordot(P @ alt, np.tensordot(q, w, 1), 0); e = np.sqrt((r ** 2).sum(0) / (N - K - 2)) / np.sqrt(N); t = np.abs(s) / (e + .03); h1, h2 = (np.tensordot(q[z], np.tensordot(P, w, 1)[z], 1) * (1 if F[i] % 2 == 0 else -1) * 2 for z in (slice(0, N // 2), slice(N // 2, N))); m = (np.abs(s) > .8) & (t > 5) & (np.minimum(h1 * np.sign(s), h2 * np.sign(s)) > .5 * np.abs(s))
        if m.any(): k = np.unravel_index((np.abs(s) * m).argmax(), s.shape); out.append((float(np.abs(s[k])), F[i], k, int(m.any(-1).sum()), float(np.abs(s.mean((0, 1))).max())))
    whole = max((float(np.abs((np.tensordot(q, C[i:i + N], 1)).mean((0, 1))).max()), F[i]) for i in range(0, len(F) - N + 1, 4)); out.sort(reverse=True); print(f"{len(out)} windows of {len(range(0, len(F) - N + 1, 4))} with cells that shimmer; whole picture at most {whole[0]:.2f} (window from {whole[1]})")
    for s, f, k, n, g in out[:show]: print(f"{f} to {f + N - 1} = {f / 60:.2f} s   even and odd differ by {2 * s:.1f} of 255 at {(k[1] + .5) / W:.2f} from the left, {(k[0] + .5) / H:.2f} from the top, {n} cells, whole picture {2 * g:.2f}")
