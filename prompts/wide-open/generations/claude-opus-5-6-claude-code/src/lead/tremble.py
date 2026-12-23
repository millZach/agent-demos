"""tremble.py FOLDER EXT A B STEP x,y,w,h     How much does a thing tremble: movement from picture to picture (points at 2560 wide) that does not go on in the next picture. Dense flow inside the window; prints per step the middle movement, the unsteady part (middle and top tenth), and the medians."""
import sys, os, cv2, numpy as np
cv2.setNumThreads(4); D, E, A, B, st = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); X, Y, W, H = map(float, sys.argv[6].split(","))
def get(f):
    p = f"{D}/{f:04d}.{E}"
    if not os.path.exists(p): return None
    m = cv2.imread(p, cv2.IMREAD_GRAYSCALE); m = cv2.resize(m, (1280, 720), interpolation=cv2.INTER_AREA); return np.ascontiguousarray(m[int(Y * 720):int((Y + H) * 720), int(X * 1280):int((X + W) * 1280)])
F = list(range(A, B + 1, st)); P = [get(f) for f in F]; dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); U = [cv2.GaussianBlur(dis.calc(a, b, None), (0, 0), 3) * 2 if a is not None and b is not None else None for a, b in zip(P, P[1:])]; R = []
for i in range(1, len(U) - 1):
    if any(u is None for u in U[i - 1:i + 2]): continue
    j = np.linalg.norm(U[i] - (U[i - 1] + U[i + 1]) / 2, axis=2); R.append((F[i], np.median(np.linalg.norm(U[i], axis=2)), np.median(j), np.percentile(j, 90)))
R = np.array(R); print("\n".join("%5d: moves %5.2f, unsteady %5.2f, top tenth %5.2f" % tuple(r) for r in R[:: max(1, len(R) // 12)])); print("ALL %d to %d: moves %.2f, unsteady %.2f, top tenth %.2f points at 2560" % (A, B, *np.median(R[:, 1:], 0)))
