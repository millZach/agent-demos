"""Pictures side by side as one jpg.  python src/v_sheet.py <folder> 13,31,.. <out.jpg> [w=960] [cols=2] [crop=x,y,w,h]    pictures are p_%04d.png of 1920 x 1080"""
import sys, cv2, numpy as np
d, ks, out = sys.argv[1], [int(v) for v in sys.argv[2].split(',')], sys.argv[3]; kv = dict(a.split('=', 1) for a in sys.argv[4:]); w, cols = int(kv.get('w', 960)), int(kv.get('cols', 2)); T = []; off = int(kv.get('off', 0))
for k in ks:
    a = cv2.imread(f'{d}/p_{k:04d}.png')
    if a is None: a = np.zeros((1080, 1920, 3), np.uint8)
    if 'crop' in kv: x, y, cw, ch = (int(v) for v in kv['crop'].split(',')); a = a[y:y + ch, x:x + cw]
    h = round(w * a.shape[0] / a.shape[1]); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if w < a.shape[1] else cv2.INTER_CUBIC); cv2.putText(a, f'{k + off} {(k - 1) / 30 + 13.2:.2f} s', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2, cv2.LINE_AA); T.append(a)
while len(T) % cols: T.append(np.zeros_like(T[0]))
cv2.imwrite(out, np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
