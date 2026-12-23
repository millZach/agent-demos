"""Contact sheet: python src/meadow_strip.py out.jpg columns width file file ..."""
import sys, cv2, numpy as np, os
o, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); L = []
for f in sys.argv[4:]:
    im = cv2.imread(f)
    if im is None: continue
    im = cv2.resize(im, (w, im.shape[0] * w // im.shape[1]), interpolation=cv2.INTER_AREA); cv2.putText(im, os.path.basename(f).split(".")[0][-4:], (5, 15), 0, .45, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, os.path.basename(f).split(".")[0][-4:], (5, 15), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); L.append(im)
while len(L) % n: L.append(np.zeros_like(L[0]))
cv2.imwrite(o, np.concatenate([np.concatenate(L[i:i + n], 1) for i in range(0, len(L), n)]), [1, 90])
