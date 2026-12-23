"""A strip of pictures for judging movement. python src/strip.py <dir of png> <out.jpg> <from> <to> <step> [columns] [width]"""
import sys, os, cv2, numpy as np
d, out, a, b, s = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); col = int(sys.argv[6]) if len(sys.argv) > 6 else 5; w = int(sys.argv[7]) if len(sys.argv) > 7 else 480; I = []
for f in range(a, b, s):
    p = f"{d}/{f:04d}.png"
    if os.path.exists(p): x = cv2.imread(p); x = cv2.resize(x, (w, w * x.shape[0] // x.shape[1]), interpolation=cv2.INTER_AREA); cv2.putText(x, f"{f}  {f/30:.2f}s", (8, 22), 0, .6, (0, 0, 0), 3); cv2.putText(x, f"{f}  {f/30:.2f}s", (8, 22), 0, .6, (255, 255, 255), 1); I.append(x)
while len(I) % col: I.append(np.zeros_like(I[0]))
cv2.imwrite(out, np.vstack([np.hstack(I[i:i + col]) for i in range(0, len(I), col)]), [1, 90])
