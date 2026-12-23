"""Does the grain crawl? py/bin/python lead/boil.py <folder in out/> <fps> <out.jpg> <seconds>...
For each time: the picture is lined up with its neighbours by following the movement, and what still changes from picture to picture is measured in the calm dark and mid-grey areas.
Prints that number (in steps of 255; under about 1.0 is not seen, over 2 looks like crawling) and draws the change 12 times stronger next to the picture."""
import sys, os, numpy as np, cv2
os.chdir('/root/work/lastminute'); cv2.setNumThreads(4); d, fps, o, T = 'out/' + sys.argv[1], float(sys.argv[2]), sys.argv[3], [float(x) for x in sys.argv[4:]]
rows = []
for t in T:
    f = round(t * fps); I = [cv2.imread(f'{d}/{f + j:05d}.jpg') for j in (-1, 0, 1)]
    if any(i is None for i in I): print(f'{t:6.2f}  missing'); continue
    G = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in I]; h, w = G[0].shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); W = []
    for j in (0, 2):
        F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(G[1], G[j], None); W.append(cv2.remap(I[j], x + F[..., 0], y + F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
    c = I[1].astype(np.float32); D = (c - (W[0] + W[1]) / 2).mean(2); D -= cv2.GaussianBlur(D, (0, 0), 12)
    g = cv2.GaussianBlur(G[1].astype(np.float32), (0, 0), 2); e = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)); calm = (e < np.percentile(e, 45)) & (g > 6)
    m = cv2.dilate((np.abs(W[0] - W[1]).mean(2) > 14).astype(np.uint8), np.ones((9, 9))) == 0; k = calm & m
    r = np.sqrt((D[k] ** 2).mean()) if k.sum() > 500 else -1; lo = cv2.GaussianBlur(D, (0, 0), 4); r2 = np.sqrt((lo[k] ** 2).mean()) if k.sum() > 500 else -1
    print(f'{t:6.2f}  fine {r:5.2f}   blotches {r2:5.2f}   calm area {k.mean() * 100:3.0f} %'); v = np.clip(128 + 12 * D, 0, 255).astype(np.uint8); v[~k] = 128
    a = cv2.resize(I[1], (640, 360), interpolation=cv2.INTER_AREA); cv2.putText(a, f'{t:.2f}  {r:.2f} / {r2:.2f}', (6, 20), 0, .6, (0, 220, 255), 1, cv2.LINE_AA); rows.append(np.hstack([a, cv2.cvtColor(cv2.resize(v, (640, 360), interpolation=cv2.INTER_AREA), cv2.COLOR_GRAY2BGR)]))
if rows: n = (len(rows) + 1) // 2; rows += [np.zeros_like(rows[0])] * (2 * n - len(rows)); cv2.imwrite(o, np.vstack([np.hstack(rows[2 * i:2 * i + 2]) for i in range(n)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
