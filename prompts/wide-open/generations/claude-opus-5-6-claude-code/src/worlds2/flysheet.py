"""Single pictures of the flight on one sheet, with their film frames: python worlds2/flysheet.py <prefix> <sheet.jpg> [columns] [width] [first-last]"""
import glob, os, re, sys, cv2, numpy as np
pre, out = sys.argv[1:3]; C = int(sys.argv[3]) if len(sys.argv) > 3 else 5; w = int(sys.argv[4]) if len(sys.argv) > 4 else 480; lo, hi = map(int, sys.argv[5].split("-")) if len(sys.argv) > 5 else (0, 9999)
f = [(int(re.search(r"(\d{4})\.jpg$", x)[1]), x) for x in glob.glob(pre + "*.jpg")]; f = sorted(q for q in f if lo <= q[0] <= hi); h = w * 9 // 16
if not f: sys.exit("no pictures " + pre)
S = np.zeros((-(-len(f) // C) * h, C * w, 3), np.uint8)
for k, (n, x) in enumerate(f):
    i = cv2.resize(cv2.imread(x), (w, h), interpolation=cv2.INTER_AREA); cv2.putText(i, str(n), (6, h - 7), 0, .5, (0, 0, 0), 3); cv2.putText(i, str(n), (6, h - 7), 0, .5, (255, 255, 255), 1); S[k // C * h:k // C * h + h, k % C * w:k % C * w + w] = i
cv2.imwrite(os.path.abspath(out), S); print(len(f), S.shape)
