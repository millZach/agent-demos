"""proof.py out.jpg width cols file[@x,y,w,h] ...   small proof sheet on the farm, so the download stays short"""
import sys, cv2, numpy as np, os
out, W, cols = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = []
for a in sys.argv[4:]:
    f, _, c = a.partition("@"); im = cv2.imread(f)
    if im is None:
        print("missing", f, file=sys.stderr); continue
    if c:
        x, y, w, h = map(int, c.split(",")); im = im[y:y + h, x:x + w]
    im = cv2.resize(im, (W, max(1, round(im.shape[0] * W / im.shape[1]))), interpolation=cv2.INTER_AREA); cv2.putText(im, os.path.basename(f)[:-4] + (" crop" if c else ""), (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, os.path.basename(f)[:-4] + (" crop" if c else ""), (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA); ims.append(im)
rows = []
for k in range(0, len(ims), cols):
    r = ims[k:k + cols]; H = max(i.shape[0] for i in r); r = [cv2.copyMakeBorder(i, 0, H - i.shape[0], 0, 0, cv2.BORDER_CONSTANT) for i in r]; r += [np.zeros_like(r[0])] * (cols - len(r)); rows.append(np.hstack(r))
cv2.imwrite(out, np.vstack(rows), [1, 80])
