"""Difference of two folders of pictures.   py/bin/python time/cmp.py folderA folderB frame frame ...      mean difference, mean colour (the final wants under .3), largest field"""
import sys, cv2, numpy as np
A, B = sys.argv[1:3]
for f in sys.argv[3:]:
    a, b = (cv2.imread(f"{d}/{int(f):04d}.jpg") for d in (A, B))
    if a is None or b is None: print(f, "missing"); continue
    if a.shape != b.shape: a = cv2.resize(a, b.shape[1::-1], interpolation=cv2.INTER_AREA)
    a, b = a.astype(np.float32), b.astype(np.float32); d = np.abs(a - b); m = b.mean((0, 1)) - a.mean((0, 1)); print(f"{f}: difference {d.mean():.2f}, mean colour {np.abs(m).max():.2f} (r g b {m[2]:+.2f} {m[1]:+.2f} {m[0]:+.2f}), largest field {cv2.resize(d.mean(2), (16, 9), interpolation=cv2.INTER_AREA).max():.1f}")
