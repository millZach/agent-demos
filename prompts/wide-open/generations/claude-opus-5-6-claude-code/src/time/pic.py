"""Lays pictures of a folder side by side.   py/bin/python time/pic.py out.jpg columns width folder:frame,frame,... [folder:...]     (frames from any folder below wide-open; also prints the mean colour)"""
import sys, cv2, numpy as np
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = []
for a in sys.argv[4:]:
    d, F = a.split(":")
    for f in F.split(","):
        p = cv2.imread(f"{d}/{int(f):04d}.jpg")
        if p is None: print(d, f, "missing"); p = np.zeros((9, 16, 3), np.uint8)
        else: print(d, f, p.mean((0, 1))[::-1].round(2), "spread", round(float(p.std()), 1))
        p = cv2.resize(p, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); [cv2.putText(p, f"{d.split('/')[-1]} {f}", (8, 24), 0, .7, k, n) for k, n in (((0, 0, 0), 4), ((255, 255, 255), 1))]; r.append(p)
while len(r) % c: r.append(np.zeros_like(r[0]))
cv2.imwrite(o, np.vstack([np.hstack(r[i:i + c]) for i in range(0, len(r), c)]), [1, 90])
