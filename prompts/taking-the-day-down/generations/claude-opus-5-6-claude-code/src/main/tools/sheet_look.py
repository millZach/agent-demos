"""python gust_look.py <folder with f_*.png> <out.jpg> <pictures 662,668,...> [cols=2] [w=960] [box=x0,y0,x1,y1]"""
import os, sys, cv2, numpy as np
d, out, ks = sys.argv[1:4]; kv = dict(q.split('=') for q in sys.argv[4:]); cols, w = int(kv.get('cols', 2)), int(kv.get('w', 960)); b = [int(v) for v in kv['box'].split(',')] if 'box' in kv else None; t = []
for k in map(int, ks.split(',')):
    v = cv2.imread(f'{d}/f_{k:04d}.png'); v = v if b is None else v[b[1]:b[3], b[0]:b[2]]; v = cv2.resize(v, (w, round(w * v.shape[0] / v.shape[1])), interpolation=cv2.INTER_AREA if v.shape[1] > w else cv2.INTER_CUBIC); cv2.putText(v, f'{(k - 1) / float(os.environ.get("FPS", 30)):.2f} s', (12, 34), 0, .9, (255, 255, 255), 2, cv2.LINE_AA); t.append(v)
t += [np.zeros_like(t[0])] * (-len(t) % cols); cv2.imwrite(out, np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)]), [1, 90])
