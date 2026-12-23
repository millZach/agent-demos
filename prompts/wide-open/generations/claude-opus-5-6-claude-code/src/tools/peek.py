"""A sheet of finished pictures of the final:  py/bin/python tools/peek.py /tmp/peek.jpg 3240,3300,3344 [columns 4] [width 640] [folder out/final_done] [crop x,y,w,h in the 2560 picture]"""
import sys, cv2, numpy as np
o, fs = sys.argv[1], []; c = int(sys.argv[3]) if len(sys.argv) > 3 else 4; w = int(sys.argv[4]) if len(sys.argv) > 4 else 640; d = sys.argv[5] if len(sys.argv) > 5 else "out/final_done"; crop = [int(v) for v in sys.argv[6].split(",")] if len(sys.argv) > 6 else None
for b in sys.argv[2].split(","):
    r, _, s = b.partition(":"); lo, _, hi = r.partition("-"); fs += range(int(lo), int(hi or lo) + 1, int(s or 1))
P = []
for f in fs:
    x = cv2.imread(f"{d}/{f:04d}.png")
    if x is None: x = cv2.imread(f"{d}/{f:04d}.jpg")
    if x is None: print("not there", f); continue
    if crop: x = x[crop[1]:crop[1] + crop[3], crop[0]:crop[0] + crop[2]]
    h = round(w * x.shape[0] / x.shape[1]); x = cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA) if x.shape[1] != w else x.copy(); cv2.putText(x, f"{f}  {f / 60:.2f}", (8, 22), 0, .6, (0, 0, 0), 3); cv2.putText(x, f"{f}  {f / 60:.2f}", (8, 22), 0, .6, (255, 255, 255), 1); P.append(x)
while len(P) % c: P.append(np.zeros_like(P[0]))
cv2.imwrite(o, np.vstack([np.hstack(P[i:i + c]) for i in range(0, len(P), c)]), [cv2.IMWRITE_JPEG_QUALITY, 85]); print(o, len(P))
