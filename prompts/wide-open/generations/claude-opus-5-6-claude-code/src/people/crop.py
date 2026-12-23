"""People: enlarged pieces of rendered frames on one sheet. py/bin/python people/crop.py out.jpg folder columns frame:x,y,half ...   (x, y, half as pixels of a 1280 wide picture)"""
import sys, cv2, numpy as np
out, d, c = sys.argv[1], sys.argv[2], int(sys.argv[3]); r = []
for a in sys.argv[4:]:
    f, b = a.split(":"); x, y, h = [float(v) for v in b.split(",")]; I = cv2.imread(f"{d}/{int(f):04d}.jpg")
    if I is None:
        print("no", f); continue
    s = I.shape[1] / 1280; I = cv2.copyMakeBorder(I, 400, 400, 400, 400, cv2.BORDER_CONSTANT); x, y, h = int(x * s) + 400, int(y * s) + 400, int(h * s); J = cv2.resize(I[y - h:y + h, x - h:x + h], (480, 480), interpolation=cv2.INTER_CUBIC); cv2.putText(J, f, (8, 24), 0, .7, (0, 0, 0), 4); cv2.putText(J, f, (8, 24), 0, .7, (120, 255, 255), 1); r.append(J)
r += [np.zeros((480, 480, 3), np.uint8)] * (-len(r) % c); cv2.imwrite(out, np.vstack([np.hstack(r[i:i + c]) for i in range(0, len(r), c)]), [1, 90])
