"""Contact sheet on the farm:  py/bin/python space/tiles.py OUT.jpg COLUMNS WIDTH DIR:FRAMES [DIR:FRAMES ...]      FRAMES 1728,1740-1788:6 ; text = seconds and frame"""
import os, sys, cv2, numpy as np
out, col, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = []
for q in sys.argv[4:]:
    d, _, fr = q.partition(":")
    for b in fr.split(","):
        a, _, st = b.partition(":"); lo, _, hi = a.partition("-")
        for f in range(int(lo), int(hi or lo) + 1, int(st or 1)):
            p = f"{d}/{f:04d}.jpg"
            if os.path.exists(p): i = cv2.resize(cv2.imread(p), (w, w * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(i, f"{f / 60:.2f} {f}", (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); T.append(i)
while len(T) % col: T.append(np.zeros_like(T[0]))
cv2.imwrite(out, np.vstack([np.hstack(T[i:i + col]) for i in range(0, len(T), col)]), [1, 88]); print(len(T), "tiles")
