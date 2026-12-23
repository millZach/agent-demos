"""steps.py <graded dir> <first> <last> [threads 4] [top 40] : finds light that jumps from one frame to the next, movement taken out.
Every picture is cut into 16 x 9 fields. Each field is looked up in the frame before (best match of the pattern, whatever its brightness) and the brightness of the pair compared.
A field that is suddenly lighter or darker than its own trend over the neighbouring frames counts; a jump of light shows in many fields at the same frame."""
import sys, os, numpy as np; from PIL import Image; from fieldmatch import match; from concurrent.futures import ThreadPoolExecutor
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = int(sys.argv[4]) if len(sys.argv) > 4 else 4; top = int(sys.argv[5]) if len(sys.argv) > 5 else 40; W, H, B = 640, 360, 40
def load(f):
    p = f'{d}/{f:05d}.png'
    if not os.path.exists(p): return None
    i = Image.open(p).convert('RGB').resize((W, H), Image.BOX); x = np.asarray(i, np.float32) / 255; return ((x ** 2.2) @ np.array([.21, .72, .07], np.float32)).astype(np.float32)
# STEP=2 in the environment: only every second frame is there yet
ST = int(os.environ.get('STEP', 1)); F = list(range(a, b + 1, ST)); n = len(F); R = np.zeros((n, H // B, W // B, 4), np.float32); ok = np.zeros(n, bool)
def pair(k):
    x, y = load(F[k] - ST), load(F[k])
    if x is None or y is None: return
    match(x, y, B, 6, R[k]); ok[k] = True
pair(0)
with ThreadPoolExecutor(T) as ex: list(ex.map(pair, range(n)))
L, Q = R[..., 0], R[..., 1]; res = []
for k in range(2, n - 2):
    if not ok[k - 2:k + 3].all(): continue
    s = L[k] - np.median(L[[k - 2, k - 1, k + 1, k + 2]], axis=0); g = (Q[k - 2:k + 3].min(0) > .80); m = g.sum()
    if m < 12: continue
    v = s[g]; up, dn = (v > .05).sum(), (v < -.05).sum(); one = v[v > .05] if up >= dn else v[v < -.05]
    net = abs(int(up) - int(dn)) / m; res.append((net * float(np.median(np.abs(one))) if len(one) else 0.0, F[k], int(max(up, dn)), int(min(up, dn)), int(m), float(np.median(v)), float(np.median(one)) if len(one) else 0.0, [tuple(int(z) for z in q) for q in np.argwhere(g & (np.abs(s) > .07))[:6]]))
res.sort(reverse=True); print(f'{d} frames {a} to {b}: {sum(ok)} pairs, {len(res)} judged; ordinary value (median) {np.median([r[0] for r in res]):.4f}, highest tenth {np.percentile([r[0] for r in res], 90):.4f}')
for r in res[:top]: print('  %4d (%.2f s) score %.4f  %d fields one way, %d the other, of %d; middle of all %+.3f stops, of those that jump %+.2f; for example (row, column) %s' % (r[1], r[1] / 60, r[0], r[2], r[3], r[4], r[5], r[6], r[7]))
