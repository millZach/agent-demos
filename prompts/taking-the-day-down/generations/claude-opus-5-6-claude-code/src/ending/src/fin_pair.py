"""An approved still above or beside my picture, same crop.   python fin_pair.py <still.png> <mine.png> <out.jpg> [crop=x,y,w,h in parts] [w=960] [side=1]"""
import sys, cv2, numpy as np
kv = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); a = [q for q in sys.argv[1:] if '=' not in q]; w = int(kv.get('w', 960)); x, y, cw, ch = [float(v) for v in kv.get('crop', '0,0,1,1').split(',')]; L = []
for p in a[:2]: q = cv2.imread(p); H, W = q.shape[:2]; q = q[int(y * H):int((y + ch) * H), int(x * W):int((x + cw) * W)]; print(p, q.shape, 'mean', np.round(q.mean((0, 1)), 2)); L.append(cv2.resize(q, (w, round(w * ch * 9 / (cw * 16))), interpolation=cv2.INTER_AREA if q.shape[1] > w else cv2.INTER_CUBIC))
cv2.imwrite(a[2], (np.hstack if kv.get('side', '1') == '1' else np.vstack)(L), [cv2.IMWRITE_JPEG_QUALITY, 90])
