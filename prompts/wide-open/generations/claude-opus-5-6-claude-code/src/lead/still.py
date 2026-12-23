"""still.py A.png|exr-finished B.png ...   pairs of pictures: how much they differ, whole and by thirds. Small helper for repairs that may change only one thing."""
import sys, cv2, numpy as np
P = sys.argv[1:]
for a, b in zip(P[0::2], P[1::2]):
    x, y = (cv2.imread(q).astype(np.float32) for q in (a, b)); d = np.abs(cv2.GaussianBlur(x, (0, 0), 1.5) - cv2.GaussianBlur(y, (0, 0), 1.5)).max(2); h, w = d.shape
    print(a.split("/")[-1], "mean %.2f, over 8: %.2f %%; middle field %.2f, corners %.2f; brightness %.2f to %.2f" % (d.mean(), (d > 8).mean() * 100, d[h // 3:2 * h // 3, w // 3:2 * w // 3].mean(), np.mean([d[:h // 4, :w // 5].mean(), d[:h // 4, -w // 5:].mean(), d[-h // 4:, :w // 5].mean(), d[-h // 4:, -w // 5:].mean()]), x.mean(), y.mean()))
