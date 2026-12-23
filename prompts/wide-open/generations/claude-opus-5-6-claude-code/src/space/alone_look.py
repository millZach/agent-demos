"""Pictures of lead/alone.sh side by side with the difference:  py/bin/python space/alone_look.py OUT.jpg DIR_A DIR_B FRAME [...]"""
import sys, cv2, numpy as np
out, A, B = sys.argv[1:4]; R = []
for f in sys.argv[4:]:
    a, b = (cv2.imread(f"{d}/{int(f):04d}.jpg") for d in (A, B)); b = cv2.resize(b, a.shape[1::-1], interpolation=cv2.INTER_AREA) if a.shape != b.shape else b; d = a.astype(float) - b; print(f, "difference %.2f" % np.abs(d).mean(), "A - B (blue green red)", d.mean((0, 1)).round(2), "top left/right, middle, bottom left/right", [d[y:y + 60, x:x + 60].mean((0, 1)).round(1).tolist() for x, y in ((0, 0), (580, 0), (290, 150), (0, 300), (580, 300))])
    r = np.hstack([a, b, np.clip(128 + d * 6, 0, 255).astype(np.uint8)]); cv2.putText(r, f, (6, 20), 0, .6, (255, 255, 255), 1); R.append(r)
cv2.imwrite(out, np.vstack(R), [1, 90])
