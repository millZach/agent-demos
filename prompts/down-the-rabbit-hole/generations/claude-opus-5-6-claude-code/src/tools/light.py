"""light.py <graded dir> [step 2] : how bright every frame is and where that changes suddenly (as a share of the picture, on small copies)"""
import sys, os, numpy as np; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
d = sys.argv[1]; st = int(sys.argv[2]) if len(sys.argv) > 2 else 2; F = [f for f in range(0, 2400, st) if os.path.exists(f"{d}/{f:05d}.jpg") or os.path.exists(f"{d}/{f:05d}.png")]
def one(f):
    p = f"{d}/{f:05d}.jpg"; i = Image.open(p if os.path.exists(p) else p[:-3] + "png"); i.draft("RGB", (480, 270)); a = np.asarray(i.convert("RGB").resize((96, 54), Image.BOX), np.float32) / 255; return a
with ThreadPoolExecutor(10) as ex: S = np.stack(list(ex.map(one, F)))
L = (S @ np.array([.3, .59, .11], np.float32)); m = L.mean((1, 2)); c = S.mean((1, 2)); rb = np.log(c[:, 0] + .02) - np.log(c[:, 2] + .02); lm = np.log2(m + .01); n = len(F)
out = []
for i in range(2, n - 2):
    if F[i + 1] - F[i] != st: continue
    dl = lm[i + 1] - lm[i]; around = np.median(np.abs(np.diff(lm[max(i - 12, 0):i + 13]))); dc = rb[i + 1] - rb[i]; out.append((abs(dl) + .5 * abs(dc), F[i], dl, dc, around))
out.sort(reverse=True); print("biggest changes of light from one frame to the next (stops, warm to cold):")
for q in out[:22]: print(f"  {q[1]} -> {q[1] + st}  t {q[1] / 60:.2f}  light {q[2]:+.2f} stops  colour {q[3]:+.2f}  usual nearby {q[4]:.3f}")
print("brightness each second:", " ".join(f"{m[min(range(n), key=lambda k: abs(F[k] - s * 60))]:.2f}" for s in range(40)))
