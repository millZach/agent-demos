"""shake30.py DIR A B "x y w h" "x y w h" ...: how does each box move from picture to picture against the forest behind it?  (points of 2560; optical flow, median over the box; first box = background)"""
import sys, cv2, numpy as np
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); BX = [tuple(map(int, q.split())) for q in sys.argv[4:]]; R = "/root/collie/raw/"
def rd(n): return cv2.resize(cv2.imread(R + "%s/%04d.jpg" % (D, n), 0), (1280, 720), interpolation=cv2.INTER_AREA)
cv2.setNumThreads(6); F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); p = rd(A); O = []; pos = np.zeros((len(BX), 2)); P = [pos.copy()]
for n in range(A + 1, B + 1):
    q = rd(n); f = F.calc(p, q, None) * 2; v = [np.median(f[y // 2:(y + h) // 2, x // 2:(x + w) // 2].reshape(-1, 2), 0) for x, y, w, h in BX]; v = np.array(v); O.append(v - v[0]); pos = pos + v - v[0]; P.append(pos.copy()); p = q
P = np.array(P); O = np.array(O)
for i in range(1, len(BX)):
    y = P[:, i, 1]; x = P[:, i, 0]; k = np.ones(21) / 21; ys = y - np.convolve(np.pad(y, 10, mode="edge"), k, "valid"); xs = x - np.convolve(np.pad(x, 10, mode="edge"), k, "valid"); s = np.sign(ys); z = int((np.diff(s) != 0).sum())
    print("box %d: travel x %.1f y %.1f; quick part rms x %.2f y %.2f, largest step from picture to picture %.2f, changes of direction about %.1f a second" % (i, np.ptp(x), np.ptp(y), xs.std(), ys.std(), np.abs(O[:, i]).max(), z / 2 / (len(y) / 60)))
    print("   y:", " ".join("%.1f" % q for q in y[::3]))
