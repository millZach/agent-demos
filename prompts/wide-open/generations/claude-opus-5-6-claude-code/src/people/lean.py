"""Relief maps from 16 to 8 bits, with a grain of half a step, so Blender does not hold them as floats. py/bin/python people/lean.py"""
import cv2, numpy as np
for k in range(2, 10):
    f = f"people/tex/face{k}_relief.png"; im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if im.dtype == np.uint16:
        cv2.imwrite(f, np.clip(im / 257. + np.random.default_rng(k).uniform(0, 1, im.shape), 0, 255).astype(np.uint8)); print(k, im.shape, "now 8 bits")
