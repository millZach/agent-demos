"""While the final is drawn: every finished picture once more, small (640x360), so that it can be looked at without moving gigabytes.
.venv/bin/python tools/small.py <folder of the parts>          writes <folder>/small/<part>/m_XXXX.jpg for the pictures that have none yet"""
import os
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]
import glob, sys, time
import cv2

cv2.setNumThreads(1); o = sys.argv[1]
for p in sorted(glob.glob(f'{o}/*60/p_????.png')):
    q = f'{o}/small/{p.split("/")[-2]}/m_{p[-8:-4]}.jpg'
    if os.path.exists(q) or time.time() - os.path.getmtime(p) < 3: continue
    v = cv2.imread(p)
    if v is None: continue
    os.makedirs(os.path.dirname(q), exist_ok=True); t = q[:-4] + '_part.jpg'; cv2.imwrite(t, cv2.resize(v, (640, 360), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92]); os.replace(t, q)
