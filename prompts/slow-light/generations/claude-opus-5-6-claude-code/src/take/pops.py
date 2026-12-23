"""Finds things that jump in finished pictures: every block is compared with itself one frame earlier. A movement gives a difference that goes on; a jump gives one that is only there once.
  python take/pops.py out/prev1/E/png [look/take/pops_E.jpg]      ->  the worst places with second, place in the picture (1920 wide), and a sheet: frame before, frame, frame after"""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2
D = pathlib.Path(sys.argv[1]); N = sorted(int(f.stem) for f in D.glob("*.png") if f.stem.isdigit()); B = 24
def small(n): im = cv2.imread(str(D / f"{n:04d}.png")); return cv2.GaussianBlur(im, (0, 0), 1.5)[::2, ::2].astype("f4") if im is not None else None
def step(n):
    """Block means of the difference to the frame before, and how far the whole picture moved between them (then taken out)."""
    a, b = small(n - 1), small(n)
    if a is None or b is None: return n, None
    ga, gb = (cv2.cvtColor(x.astype("u1"), cv2.COLOR_BGR2GRAY) for x in (a, b)); fl = cv2.calcOpticalFlowFarneback(gb, ga, None, .5, 5, 31, 3, 7, 1.5, 0); h, w = gb.shape; X, Y = np.meshgrid(np.arange(w, dtype="f4"), np.arange(h, dtype="f4")); q = cv2.remap(a, X + fl[..., 0], Y + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    d = np.abs(b - q).mean(2); U, V = X + fl[..., 0], Y + fl[..., 1]; d[cv2.dilate(((U < 8) | (V < 8) | (U > w - 9) | (V > h - 9)).astype("u1"), np.ones((9, 9), "u1")) > 0] = 0; s = B // 2; H, W = h // s, w // s; return n, d[:H * s, :W * s].reshape(H, s, W, s).mean((1, 3))
if __name__ == "__main__":
    P = [n for n in N if n - 1 in set(N)]
    with ProcessPoolExecutor(24) as ex: R = {n: d for n, d in ex.map(step, P, chunksize=2) if d is not None}
    top = []
    for n, d in R.items():
        near = [R[k] for k in (n - 2, n - 1, n + 1, n + 2) if k in R]
        if len(near) < 2: continue
        s = d - np.max(near, 0); q = s.copy()
        for _ in range(3): i, j = np.unravel_index(q.argmax(), q.shape); top.append((float(q[i, j]), n, int((j + .5) * B), int((i + .5) * B), float(d[i, j]))); q[max(0, i - 4):i + 5, max(0, j - 4):j + 5] = -9
    top.sort(reverse=True); print(f"{len(R)} steps, frames {N[0]} to {N[-1]}, missing {sorted(set(range(N[0], N[-1] + 1)) - set(N))[:20]}; middle of all blocks {np.median([np.median(d) for d in R.values()]):.2f}, of 255"); shown = []
    for v, n, x, y, d in top:
        if any(abs(n - m) < 3 and abs(x - a) < 150 and abs(y - b) < 150 for m, a, b in shown): continue
        shown.append((n, x, y)); print(f"  {(n - 1) / 30:5.2f} s  frame {n}  at ({x}, {y})  jump {v:.1f} of 255, difference {d:.1f}")
        if len(shown) >= 10: break
    if len(sys.argv) > 2:
        rows = []
        for n, x, y in shown[:8]:
            c = []
            for k in (n - 2, n - 1, n, n + 1):
                im = cv2.imread(str(D / f"{k:04d}.png")); im = np.zeros((1080, 1920, 3), "u1") if im is None else im; a, b = int(np.clip(x - 150, 0, 1620)), int(np.clip(y - 90, 0, 900)); q = im[b:b + 180, a:a + 300].copy(); q = np.clip(q.astype("f4") * 1.5, 0, 255).astype("u1"); q = cv2.resize(q, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC); cv2.putText(q, f"{k}", (6, 20), 0, .6, (0, 255, 255), 2, cv2.LINE_AA); c.append(q)
            rows.append(np.hstack(c))
        cv2.imwrite(sys.argv[2], np.vstack(rows), [1, 90])
