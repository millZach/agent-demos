"""jumps.py folder first end step : brightness steps and picture changes that stick out from their neighbours, so a jump, a flash or a flicker shows"""
import sys, os, numpy as np; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
d, a, b, st = sys.argv[1], *[int(x) for x in sys.argv[2:5]]; F = [f for f in range(a, b, st) if os.path.exists(f"{d}/film_{f:04d}.png")]
def rd(f): return np.asarray(Image.open(f"{d}/film_{f:04d}.png").convert("L").resize((320, 180), Image.BILINEAR), np.float32)
with ThreadPoolExecutor(12) as ex: I = np.stack(list(ex.map(rd, F)))
m = I.mean((1, 2)); D = np.abs(np.diff(I, axis=0)).mean((1, 2)); acc = np.abs(I[2:] - 2 * I[1:-1] + I[:-2]).mean((1, 2)); med = np.array([np.median(acc[max(0, i - 7):i + 8]) for i in range(len(acc))])
print(len(F), "pictures, missing", (b - a + st - 1) // st - len(F)); bad = [(F[i + 1], round(float(acc[i] / (med[i] + .05)), 1), round(float(acc[i]), 2)) for i in np.where(acc > 2.2 * med + .12)[0]]; print("sticks out (picture, times its neighbours, size):", bad[:40])
dm = np.diff(m); print("largest brightness steps:", [(F[i + 1], round(float(dm[i]), 2)) for i in np.argsort(-np.abs(dm))[:8]]); s = np.sign(dm); fl = np.where((s[1:] * s[:-1] < 0) & (np.abs(dm[1:]) > .25) & (np.abs(dm[:-1]) > .25))[0]; print("up-down flicker at", [F[i + 1] for i in fl][:30])
for q in range(a, b, 240): w = [i for i, f in enumerate(F[:-1]) if q <= f < q + 240]; print(f"{q / 60:4.0f} s: brightness {m[w].mean():5.1f}  change per picture {D[w].mean():5.2f}" if w else "", end=" |")
