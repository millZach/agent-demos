"""Flicker in parts of the picture that should not move, on consecutive frames. python tools/flicker.py <folder> <first> <last> <x0,y0,x1,y1 as shares of the picture> ...
Prints how much the soft brightness of each box jumps from frame to frame (levels of 255) after taking out slow changes. Under about 0.3 is not visible."""
import sys, cv2, numpy as np
D, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); P = np.stack([cv2.imread(f'{D}/f{i:04d}.png').astype('f4').mean(2) for i in range(a, b + 1)]); H, W = P.shape[1:]
for q in sys.argv[4:]:
    x0, y0, x1, y1 = [float(v) for v in q.split(',')]; R = P[:, int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]; S = np.stack([cv2.GaussianBlur(r, (0, 0), W / 90) for r in R]); h = S[1:-1] - (S[:-2] + S[2:]) / 2
    print(f'{q}: brightness {R.mean():.1f}, soft flicker {np.sqrt((h ** 2).mean()):.2f}, worst spot {np.sqrt((h ** 2).mean(0)).max():.2f}, whole box {np.sqrt((h.mean((1, 2)) ** 2).mean()):.3f}')
