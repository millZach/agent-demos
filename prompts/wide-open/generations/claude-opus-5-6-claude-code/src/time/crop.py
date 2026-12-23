"""A part of the picture over several frames, one row per folder.   py/bin/python time/crop.py out.jpg x0 y0 x1 y1 (of 1280x720) first last step folder folder ..."""
import sys, cv2, numpy as np
o = sys.argv[1]; x0, y0, x1, y1, a, b, s = map(int, sys.argv[2:9]); r = []
for d in sys.argv[9:]:
    q = []
    for f in range(a, b + 1, s):
        p = cv2.imread(f"{d}/{f:04d}.jpg"); p = np.zeros((720, 1280, 3), np.uint8) if p is None else cv2.resize(p, (1280, 720), interpolation=cv2.INTER_AREA) if p.shape[1] != 1280 else p; p = p[y0:y1, x0:x1].copy(); cv2.putText(p, str(f), (8, 26), 0, .8, (0, 0, 0), 4); cv2.putText(p, str(f), (8, 26), 0, .8, (255, 255, 255), 2); q.append(p)
    n = (len(q) + 1) // 2; q += [np.zeros_like(q[0])] * (2 * n - len(q)); r += [np.hstack(q[:n]), np.hstack(q[n:])]
cv2.imwrite(o, np.vstack(r), [1, 88])
