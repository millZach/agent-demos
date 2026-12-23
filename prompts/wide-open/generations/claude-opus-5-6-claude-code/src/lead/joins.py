"""One row per join of the film, 8 finished frames around it. py/bin/python lead/joins.py <dir with finished frames> <step> <out.jpg>"""
import sys, cv2, numpy as np, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")); import film
d, step, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; ext = "jpg" if any(x.endswith(".jpg") for x in os.listdir(d)) else "png"; rows = []
for j in film.JOINS:
    f0 = -(-j // step) * step; r = []
    for f in range(f0 - 4 * step, f0 + 4 * step, step):
        im = cv2.imread(f"{d}/{f:04d}.{ext}"); im = np.zeros((130, 232, 3), np.uint8) if im is None else cv2.resize(im, (232, 130), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{f}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 3); cv2.putText(im, f"{f}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (120, 255, 255), 1); r.append(im)
    rows.append(np.hstack(r))
cv2.imwrite(out, np.vstack(rows), [1, 82])
