"""swap_cmp.py <out.jpg> <before.jpg> <after.jpg> ... : pairs side by side with the change (3 times stronger) as third picture; prints how much changes. For the pictures in which a whole part is swapped for the broken one."""
import sys, numpy as np, cv2
out, f = sys.argv[1], sys.argv[2:]; rows = []
for a, b in zip(f[::2], f[1::2]):
    A, B = (cv2.imread(x) for x in (a, b)); d = cv2.absdiff(A, B); g = d.max(2); print(a[-9:-4], b[-9:-4], 'mean change %.2f, pixels that change by more than 40: %.2f %%' % (d.mean(), (g > 40).mean() * 100)); w = 853; rows.append(np.hstack([cv2.resize(x, (w, 480), interpolation=cv2.INTER_AREA) for x in (A, B, np.clip(d.astype(int) * 3, 0, 255).astype(np.uint8))]))
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
