"""How far are our pictures from older ones, frame by frame (mean and largest difference of 255 in 40 x 23 patches)?  On the farm:  py/bin/python space/against.py OLD_DIR NEW_DIR FROM TO"""
import os, sys, numpy as np, cv2
o, n, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); L = lambda p: cv2.resize(cv2.imread(p), (40, 23), interpolation=cv2.INTER_AREA).astype(float)
for f in range(a, b + 1):
    p, q = f"{o}/{f:04d}.jpg", f"{n}/{f:04d}.jpg"
    if os.path.exists(p) and os.path.exists(q): d = np.abs(L(p) - L(q)).max(-1); print(f"{f}: {d.mean():.1f} {d.max():.0f}", end=" | ")
print()
