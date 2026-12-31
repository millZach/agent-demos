"""Pictures of a folder on one sheet.   python tools/sheet.py <folder> <out.jpg> [cols=3] [w=640] [pick=1,25,49] [first=0]      first: film second of picture 1 ("film": the numbers are film pictures), written into the corner"""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import glob, os, sys
import cv2, numpy as np
kv = dict(a.split('=', 1) for a in sys.argv[3:]); w, cols = int(kv.get('w', 640)), int(kv.get('cols', 3)); f = sorted(glob.glob(f'{sys.argv[1]}/p_*.png')); want = [int(v) for v in kv['pick'].split(',')] if 'pick' in kv else None; f = [p for p in f if want is None or int(os.path.basename(p)[2:6]) in want]; T = []
for p in f:
    im = cv2.imread(p); im = cv2.resize(im, (w, im.shape[0] * w // im.shape[1]), interpolation=cv2.INTER_AREA); k = int(os.path.basename(p)[2:6]); s = f'{k}' if 'first' not in kv else f"{(k - 1) / 30 + (0 if kv['first'] == 'film' else float(kv['first'])):.2f} s"
    [cv2.putText(im, s, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, .75, c, t, cv2.LINE_AA) for c, t in (((0, 0, 0), 4), ((235, 240, 245), 1))]; T.append(im)
while len(T) % cols: T.append(T[0] * 0)
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 90]); print(len(f), 'pictures')
