"""py/bin/python folk/rough.py <out.jpg> <columns> <width of one> frame:x0,y0,x1,y1 ...    pieces of the rough pictures of the worlds (out/rough1/worlds), box in parts of the picture (0 to 1); no card"""
import sys, cv2, numpy as np, os
out, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = []
for a in sys.argv[4:]:
    f, _, b = a.partition(":"); x = cv2.imread(f"/root/work/wideopen/out/rough1/worlds/{int(f):04d}.jpg") if f.isdigit() else cv2.imread(f"/root/work/wideopen/look/{f}.jpg")
    if x is None:
        print("no", f); continue
    H, W = x.shape[:2]; b = [float(q) for q in b.split(",")] if b else [0, 0, 1, 1]; x = x[int(b[1] * H):int(b[3] * H), int(b[0] * W):int(b[2] * W)]; x = cv2.resize(x, (w, round(w * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_CUBIC if x.shape[1] < w else cv2.INTER_AREA); cv2.putText(x, f, (6, 22), 0, .7, (0, 0, 0), 4); cv2.putText(x, f, (6, 22), 0, .7, (120, 240, 255), 1, cv2.LINE_AA); T.append(x)
h = max(t.shape[0] for t in T); r = -(-len(T) // c); S = np.zeros((h * r, w * c, 3), np.uint8)
for i, t in enumerate(T):
    S[i // c * h:i // c * h + t.shape[0], i % c * w:i % c * w + w] = t
cv2.imwrite(out, S, [cv2.IMWRITE_JPEG_QUALITY, 90]); print("PICTURE", out, S.shape)
