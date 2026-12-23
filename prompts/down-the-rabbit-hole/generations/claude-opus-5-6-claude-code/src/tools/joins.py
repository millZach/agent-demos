"""joins.py <graded dir> [step 2] : is there a step in light or colour where one section file ends and the next begins? the change across the join against the changes just before and after it, in a 16 x 9 grid"""
import sys, os, numpy as np; from PIL import Image
d = sys.argv[1]; s = int(sys.argv[2]) if len(sys.argv) > 2 else 2; ext = 'png' if any(x.endswith('.png') for x in os.listdir(d)) else 'jpg'
def g(f): return np.asarray(Image.open(f'{d}/{f:05d}.{ext}').convert('RGB').resize((16, 9), Image.BOX), np.float32)
for b in (276, 726, 960, 1200, 1350, 1620, 1980, 2160):
    try: F = {k: g(b + k * s) for k in range(-7, 7)}
    except FileNotFoundError as e: print(b, 'not all there'); continue
    D = {k: F[k] - F[k - 1] for k in range(-6, 7)}; bend = {k: np.abs(D[k] - .5 * (D[k - 1] + D[k + 1])) for k in range(-5, 6)}      # bend at k: the step from k-1 to k against its neighbours
    j = bend[0]; o = np.stack([bend[k] for k in bend if abs(k) > 1]); print(f'join {b - s}/{b}: step mean {j.mean():.2f} (around it {o.mean():.2f}, highest {o.mean((1, 2, 3)).max():.2f}), worst cell {j.max():.1f} (around it {o.max():.1f})', 'LOOK' if j.mean() > 1.3 * o.mean((1, 2, 3)).max() + .1 else 'ok')
