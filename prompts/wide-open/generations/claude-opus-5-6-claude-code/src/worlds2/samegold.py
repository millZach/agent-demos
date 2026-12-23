"""Is the gold on the flight's clock the same picture as on the clock of `eye`? python worlds2/samegold.py <folder flight> <folder eye>   (compares every frame f of the flight with f - 280)"""
import glob, os, sys, cv2, numpy as np
for x in sorted(glob.glob(sys.argv[1] + "/3*.jpg")):
    f = int(os.path.basename(x)[:4]); y = f"{sys.argv[2]}/{f - 280}.jpg"
    if os.path.exists(y):
        a, b = (cv2.GaussianBlur(cv2.imread(k), (0, 0), 4).astype(float) for k in (x, y)); print(f, a.mean((0, 1))[::-1].round(1), f - 280, b.mean((0, 1))[::-1].round(1), f"differ by {np.abs(a - b).mean():.2f} of 255, at most {np.abs(a - b).max():.0f}")
