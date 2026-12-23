"""One small picture sheet for a slow connection. python src/sheet.py <out.jpg> <columns> <width of one> <picture> [picture ...]"""
import sys, cv2, numpy as np, os
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = []
for p in sys.argv[4:]: x = cv2.imread(p); x = cv2.resize(x, (w, w * x.shape[0] // x.shape[1]), interpolation=cv2.INTER_AREA); cv2.putText(x, os.path.basename(p)[:-4], (10, 26), 0, .7, (0, 0, 0), 4); cv2.putText(x, os.path.basename(p)[:-4], (10, 26), 0, .7, (255, 255, 255), 1); I.append(x)
while len(I) % c: I.append(np.zeros_like(I[0]))
cv2.imwrite(o, np.vstack([np.hstack(I[i:i + c]) for i in range(0, len(I), c)]), [1, 84])
