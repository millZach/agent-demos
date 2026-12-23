"""qc.py <graded dir> [ext] [first last step]: every frame there, right size, not black, no sudden jump in brightness or sharpness, no two frames the same"""
import sys, os, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
d = sys.argv[1]; ext = sys.argv[2] if len(sys.argv) > 2 else 'png'; a, b, s = map(int, sys.argv[3:6]) if len(sys.argv) > 5 else (0, 2399, 1); F = list(range(a, b + 1, s))
miss = [f for f in F if not os.path.exists(f'{d}/{f:05d}.{ext}')]; print('MISSING', len(miss), miss[:20]); F = [f for f in F if f not in set(miss)]
def one(f):
    im = Image.open(f'{d}/{f:05d}.{ext}'); im.load(); g = np.asarray(im.convert('L').resize((320, 180), Image.BOX), np.float32); full = np.asarray(im.convert('L'), np.float32)
    lap = np.abs(full[1:-1, 1:-1] * 4 - full[:-2, 1:-1] - full[2:, 1:-1] - full[1:-1, :-2] - full[1:-1, 2:]); return f, im.size, g, float(full.mean()), float((full > 252).mean()), float(lap.mean()), float((full < 2).mean())
with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, F))
sizes = {r[1] for r in R}; print('SIZES', sizes); M = np.array([r[3] for r in R]); print('MEAN BRIGHTNESS min %.1f at %d, max %.1f at %d' % (M.min(), F[int(M.argmin())], M.max(), F[int(M.argmax())]))
dark = [r[0] for r in R if r[3] < 2]; print('NEARLY BLACK', dark)
D = np.array([np.abs(R[i + 1][2] - R[i][2]).mean() for i in range(len(R) - 1)]); med = np.array([np.median(D[max(0, i - 6):i + 7]) for i in range(len(D))])
print('SAME AS NEXT', [F[i] for i in range(len(D)) if D[i] < 1e-3]); print('JUMPS', [(F[i], round(float(D[i]), 1), round(float(med[i]), 1)) for i in np.where((D > 2.2 * med + 1.0))[0]])
L = np.array([r[5] for r in R]); ml = np.array([np.median(L[max(0, i - 6):i + 7]) for i in range(len(L))]); print('SHARPNESS JUMPS', [(F[i], round(float(L[i]), 2), round(float(ml[i]), 2)) for i in np.where(np.abs(L - ml) > 0.35 * ml + 0.3)[0]])
dm = np.abs(np.diff(M)); print('BRIGHTNESS STEPS', [(F[i], round(float(M[i]), 1), round(float(M[i + 1]), 1)) for i in np.where(dm > 0.10 * M[:-1] + 1.0)[0]])
