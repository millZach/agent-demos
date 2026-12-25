"""crops.py <out.jpg> <n,n,...> [step=2] (farm, in lead/): for every picture the place that differs most from both neighbours: before, it, after"""
import cv2, sys, numpy as np
st = int(sys.argv[3]) if len(sys.argv) > 3 else 2; rows = []
for n in map(int, sys.argv[2].split(",")):
    A = [cv2.imread(f"out/fnf/{k:06d}.jpg") for k in (n - st, n, n + st)]; a, b, c = [cv2.resize(q, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32) for q in A]
    d = cv2.blur(np.minimum(np.abs(b - a), np.abs(b - c)).mean(2) * (np.sign((b - a).mean(2)) == np.sign((b - c).mean(2))), (9, 9)); y, x = np.unravel_index(d.argmax(), d.shape); x, y = int(np.clip(x * 8 - 320, 0, 2560 - 640)), int(np.clip(y * 8 - 180, 0, 1440 - 360)); r = np.hstack([q[y:y + 360, x:x + 640] for q in A]); cv2.putText(r, f"{n} {n/60:.2f}s x{x} y{y}", (8, 28), 0, .8, (0, 255, 255), 2); rows.append(r)
h = (len(rows) + 1) // 2; rows += [rows[0] * 0] * (h * 2 - len(rows)); cv2.imwrite(sys.argv[1], np.hstack([np.vstack(rows[:h]), np.vstack(rows[h:])]), [1, 88])
