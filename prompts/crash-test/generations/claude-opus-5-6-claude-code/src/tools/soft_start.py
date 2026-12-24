"""py/bin/python tools/soft_start.py   the switch from the whole car to the crash model at 1.5 s (picture 90) as a short dissolve instead of one step: bumper edge, grille and tire grooves are shaded a little differently in the two.
First draw both versions of the pictures 90 to 101:
  WHOLE=2 tools/b src/film.py -- --t0 1.5 --t1 1.7 --fps 60 <options of the film> --out out/lead/soft_whole
          tools/b src/film.py -- --t0 1.5 --t1 1.7 --fps 60 <options of the film> --out out/lead/soft_crash
Then this script mixes them into out/lead/final. Can be repeated."""
import cv2, os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/lead/'; A, B = 90, 101
for k in range(A, B + 1):
    a, b = (cv2.imread(f'{R}{d}/{k:05d}.jpg') for d in ('soft_whole', 'soft_crash')); assert a is not None and b is not None, k
    x = (k - A + 1) / (B - A + 2); w = x * x * (3 - 2 * x); p = f'{R}final/.{k:05d}.part.jpg'
    c = a.astype(np.float32) * (1 - w) + b.astype(np.float32) * w; cv2.imwrite(p, np.clip(c + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 98, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); os.replace(p, f'{R}final/{k:05d}.jpg')
    print(k, f'{w:.2f} crash model, the two differ by {np.abs(a.astype(int) - b.astype(int)).mean():.2f} of 255 on average')
