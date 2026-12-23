"""What the swells of light add: the same frames with and without them (RINGS=0 for the second run). Areas are averaged first, since a swell lifts the trees too.  python space/swell.py DIR_WITH DIR_WITHOUT
Prints for each frame the whole picture, then the picture from top to bottom in bands of 1/18 height: how many times as bright with the swells (sky and water are 1.00)."""
import sys, os, glob, numpy as np
from PIL import Image
A, B = sys.argv[1:3]; F = sorted(set(os.path.basename(f) for f in glob.glob(A + "/[0-9]*.jpg")) & set(os.path.basename(f) for f in glob.glob(B + "/[0-9]*.jpg"))); r = []; most = 0
def lin(f): return ((np.asarray(Image.open(f).convert("RGB")) / 255.) ** 2.2) @ (.2126, .7152, .0722)
for f in F:
    a, b = lin(f"{A}/{f}"), lin(f"{B}/{f}"); r.append(a.mean() / b.mean() - 1); h, w = a.shape; m = lambda x: np.stack([np.median(x[i * h // 18:(i + 1) * h // 18, w // 8:w * 7 // 8]) for i in range(18)]); q = (m(a) + .001) / (m(b) + .001); most = max(most, q.max()); print(f[:4], "whole %+.1f%%" % (100 * r[-1]), " ".join("%.2f" % v for v in q[6:]))
r = np.array(r); step = int(F[1][:4]) - int(F[0][:4]); k = max(1, round(18 / step)); print("most: %.2f times | largest change of the whole picture from them within .3 s: %.1f %%" % (most, 100 * np.abs(r[k:] - r[:-k]).max()))
