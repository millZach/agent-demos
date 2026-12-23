"""Are the pictures just before and after a jump to another place clean? Steps between neighbours, from finished or raw pictures: py/bin/python lead/crossing.py <folder> <first> <last> [ext]"""
import sys, cv2, numpy as np
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); e = sys.argv[4] if len(sys.argv) > 4 else "jpg"; im = {f: cv2.imread(f"{d}/{f:04d}.{e}") for f in range(a, b + 1)}
im = {f: cv2.GaussianBlur(cv2.resize(x, (640, 360), interpolation=cv2.INTER_AREA), (0, 0), 1.2).astype(np.float32) for f, x in im.items() if x is not None}
for f in sorted(im):
    if f + 1 in im: print(f, "to", f + 1, "step %.2f" % np.abs(im[f + 1] - im[f]).mean(), " sharp %.1f" % cv2.Laplacian(im[f].mean(2), cv2.CV_32F).std())
