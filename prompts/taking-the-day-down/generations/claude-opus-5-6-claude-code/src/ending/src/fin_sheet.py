"""Pictures of the ending side by side.  python fin_sheet.py <dir> <out.jpg> <columns> <width> 18.6 19.0 ...  or from:to:step   [crop=x,y,w,h in parts of the picture]"""
import sys, os, cv2, numpy as np
kv = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); a = [q for q in sys.argv[1:] if '=' not in q]; d, out, n, w = a[0], a[1], int(a[2]), int(a[3]); T = []
for q in a[4:]: p = [float(v) for v in q.split(':')]; T += list(np.arange(p[0], p[1] + 1e-6, p[2])) if len(p) == 3 else p
L = []
for t in T:
    k = int(round(t * 30)) + 1; p = cv2.imread(f'{d}/{kv.get("as", "p")}_{k:04d}.png')
    if p is None: continue
    if 'crop' in kv: x, y, cw, ch = [float(v) for v in kv['crop'].split(',')]; H, W = p.shape[:2]; p = p[int(y * H):int((y + ch) * H), int(x * W):int((x + cw) * W)]
    p = cv2.resize(p, (w, round(p.shape[0] * w / p.shape[1])), interpolation=cv2.INTER_AREA if w < p.shape[1] else cv2.INTER_CUBIC); cv2.putText(p, f'{(k - 1) / 30:.2f}', (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); L.append(p)
L += [L[0] * 0] * (-len(L) % n); cv2.imwrite(out, np.vstack([np.hstack(L[i:i + n]) for i in range(0, len(L), n)]), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out, len(L))
