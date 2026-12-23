"""flickq.py <graded dir> <first> <how many> <out.jpg> : does anything shimmer? for every small tile the picture is followed from frame to frame (best shift within 14 pixels) and what is still different
is kept: grain is the same everywhere, flicker shows as tiles far above their neighbours. prints the worst tiles and writes them enlarged, frame beside frame"""
import sys, os, numpy as np; from PIL import Image, ImageDraw
import numba as nb
d, a, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; F = []
for f in range(a, a + n):
    p = next(x for x in (f'{d}/{f:05d}.png', f'{d}/{f:05d}.jpg') if os.path.exists(x)); F.append(np.asarray(Image.open(p).convert('RGB'), np.float32))
B = 32
@nb.njit(parallel=True, fastmath=True, cache=True)
def match(p, q, B, R):
    H, W = p.shape[0] // B, p.shape[1] // B; o = np.zeros((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            best = 1e18; y0, x0 = y * B, x * B
            for dy in range(-R, R + 1):
                for dx in range(-R, R + 1):
                    if y0 + dy < 0 or x0 + dx < 0 or y0 + dy + B > p.shape[0] or x0 + dx + B > p.shape[1]: continue
                    s = 0.0
                    for j in range(0, B, 2):
                        for i in range(0, B, 2): e = p[y0 + j, x0 + i] - q[y0 + dy + j, x0 + dx + i]; s += e * e
                    if s < best: best = s
            o[y, x] = np.sqrt(best / (B * B / 4))
    return o
@nb.njit(parallel=True, fastmath=True, cache=True)
def soft(p):
    H, W, _ = p.shape; o = np.zeros((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            s = 0.0; k = 0
            for j in range(max(y - 1, 0), min(y + 2, H)):
                for i in range(max(x - 1, 0), min(x + 2, W)): s += .3 * p[j, i, 0] + .59 * p[j, i, 1] + .11 * p[j, i, 2]; k += 1
            o[y, x] = s / k
    return o
L = [soft(x) for x in F]; M = np.stack([match(L[i], L[i + 1], B, 14) for i in range(n - 1)]); T = np.median(M, 0); print('left over after following the motion, of 255: median tile', round(float(np.median(T)), 2), '95 %', round(float(np.percentile(T, 95)), 2), '99.5 %', round(float(np.percentile(T, 99.5)), 2), 'worst', round(float(T.max()), 2))
k = []; Q = T.copy()
while len(k) < 6:
    y, x = np.unravel_index(int(Q.argmax()), Q.shape); k.append((y, x)); Q[max(y - 4, 0):y + 5, max(x - 4, 0):x + 5] = -1
S = 200; m = min(n, 6); o = Image.new('RGB', (m * (S + 4), 6 * (S + 4))); H, W = L[0].shape
for r, (y, x) in enumerate(k):
    cy, cx = min(max(y * B + B // 2, S // 2), H - S // 2), min(max(x * B + B // 2, S // 2), W - S // 2); print('tile', x * B, y * B, 'left over', round(float(T[y, x]), 2))
    for i in range(m): o.paste(Image.fromarray(F[i][cy - S // 2:cy + S // 2, cx - S // 2:cx + S // 2].astype(np.uint8)), (i * (S + 4), r * (S + 4)))
o.save(out, quality=93)
