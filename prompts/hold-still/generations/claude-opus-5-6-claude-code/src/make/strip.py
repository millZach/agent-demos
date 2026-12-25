"""strip.py <folder> <out.jpg> <second,...> [step=2] [n=4] [w=480]   (farm, in lead/) for every second one row of n neighbouring pictures, the named one is the second of them"""
import sys, cv2, numpy as np
F, O, T = sys.argv[1:4]; A = dict(step=2, n=4, w=480); A.update({k: int(v) for k, v in (a.split("=") for a in sys.argv[4:])}); R = []
for t in T.split(","):
    c = int(round(float(t) * 60)); row = []
    for i in range(-1, A["n"] - 1):
        q = cv2.imread(f"{F}/{c + i * A['step']:06d}.jpg"); q = np.zeros((720, 1280, 3), np.uint8) if q is None else q; q = cv2.resize(q, (A["w"], A["w"] * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(q, f"{(c + i * A['step']) / 60:.2f}", (6, 20), 0, .6, (0, 255, 255), 1, cv2.LINE_AA); row.append(q)
    R.append(np.hstack(row))
cv2.imwrite(O, np.vstack(R), [1, 86])
