"""py/bin/python lead/years_sheet.py [size]    all year pictures on one sheet, one decade a row; prints brightness and sharpness of each and whether any is missing"""
import cv2, numpy as np, os, sys; os.chdir('/root/work/lastminute'); s = int(sys.argv[1]) if len(sys.argv) > 1 else 190; R = []; miss = []; T = []
for d in range(1940, 2030, 10):
    r = []
    for y in range(d, d + 10):
        p = f'out/stills_v1/{y}.jpg'; x = cv2.imread(p) if os.path.exists(p) else None
        if x is None: r.append(np.zeros((s, s, 3), np.uint8)); miss += [y] if y < 2027 else []; continue
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY); T.append((y, x.shape[0], g.mean(), (g > 250).mean() * 100, cv2.Laplacian(g, cv2.CV_64F).var())); r.append(cv2.resize(x, (s, s), interpolation=cv2.INTER_AREA))
    R.append(np.hstack(r))
cv2.imwrite('out/lead/years_sheet.jpg', np.vstack(R), [cv2.IMWRITE_JPEG_QUALITY, 90]); A = np.array(T); print(len(T), 'pictures, missing:', miss, '| sizes', set(A[:, 1].astype(int)), '| brightness %.0f to %.0f, usual %.0f' % (A[:, 2].min(), A[:, 2].max(), np.median(A[:, 2])), '| darkest', [int(t[0]) for t in sorted(T, key=lambda q: q[2])[:4]], 'brightest', [int(t[0]) for t in sorted(T, key=lambda q: -q[2])[:4]], '| burnt out most %.1f %%' % A[:, 3].max(), '| softest', [int(t[0]) for t in sorted(T, key=lambda q: q[4])[:4]])
