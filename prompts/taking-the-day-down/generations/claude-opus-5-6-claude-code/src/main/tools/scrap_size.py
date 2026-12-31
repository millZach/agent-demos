"""How large the scrap of silk is in the picture, second by second. python tools/scrap_size.py <folder> <from> <to> [step]   width and height of the smallest box round it, the width of a circle of the same area, its middle (1920 wide)"""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import sys, numpy as np, cv2
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 3
for k in range(a, b + 1, st):
    n = f'{d}/p_{k:04d}.png'; n = n if _o.path.exists(n) else f'{d}/f_{k:04d}.png'
    if not _o.path.exists(n): continue
    v = cv2.imread(n); s = v.shape[1] / 1920; g = cv2.GaussianBlur(v.max(2), (0, 0), 1.5 * s).astype(int); hi = 88 if k < 753 else 130; m = (g > hi).astype(np.uint8); m[int(v.shape[0] * (.60 if k < 753 else .40)):] = 0; c, l, q, mid = cv2.connectedComponentsWithStats(m, connectivity=8)
    if c < 2: print(k, 'nothing'); continue
    i = 1 + int(np.argmax(q[1:, 4])); x, y, w, h, n_ = q[i]; print(f'{(k-1)/30:6.2f} s  wide {w/s:5.0f}  high {h/s:5.0f}  as a circle {np.sqrt(4*n_/np.pi)/s:5.0f}  middle {mid[i][0]/s:5.0f} {mid[i][1]/s:4.0f}')
