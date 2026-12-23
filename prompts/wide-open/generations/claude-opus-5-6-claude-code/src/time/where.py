"""Where two pictures differ: signed difference, grey = equal (gain 6), in a row.   py/bin/python time/where.py out.jpg folderA folderB frame ..."""
import sys, cv2, numpy as np
o, A, B = sys.argv[1:4]; r = []
for f in sys.argv[4:]:
    a, b = (cv2.resize(cv2.imread(f"{d}/{int(f):04d}.jpg"), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32) for d in (A, B)); d = cv2.GaussianBlur(b - a, (0, 0), 2); print(f, "fields (new - old):"); print(cv2.resize(d.mean(2), (8, 5), interpolation=cv2.INTER_AREA).round(1)); r.append(np.hstack([np.clip(b, 0, 255), np.clip(128 + d * 6, 0, 255)]))
cv2.imwrite(o, np.vstack(r).astype(np.uint8), [1, 88])
