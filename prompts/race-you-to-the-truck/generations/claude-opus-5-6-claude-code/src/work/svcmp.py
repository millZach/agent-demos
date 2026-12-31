"""svcmp.py: is unpacking in two halves as good as in one piece?  svu (two halves) against svw (one piece): differences by area, before and after taking out what is wide and soft"""
import cv2, numpy as np
R = "/root/collie/raw/"; D = []; F = []
for k in range(1432, 1474, 8):
    a, b = (cv2.imread(R + d + "/%04d.jpg" % k).astype(np.float32) for d in ("svu", "svw")); d = a - b; D.append(np.abs(d).mean()); e = (a - b).mean(-1); lo = cv2.GaussianBlur(e, (0, 0), 20); F.append([np.abs(lo).max(), np.abs(e[:, :1100]).mean(), np.abs(e[:, 1216:1344]).mean(), np.abs(e[:, 1460:]).mean()]); hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 3); s = [hp(x)[:, q].std() for q in (slice(0, 1200), slice(1216, 1344), slice(1360, 2560)) for x in (a, b)]; print(k, "mean difference %.2f" % D[-1], "widest soft difference %.2f, left %.2f middle %.2f right %.2f" % tuple(F[-1]), "| fine detail left %.2f/%.2f middle %.2f/%.2f right %.2f/%.2f (halves/one piece)" % tuple(s))
k = 1452; a, b = (cv2.imread(R + d + "/%04d.jpg" % k) for d in ("svu", "svw")); cv2.imwrite("/root/collie/cache/svcmp.jpg", np.vstack([x[380:880, 880:1680] for x in (a, b)]), [1, 92])
