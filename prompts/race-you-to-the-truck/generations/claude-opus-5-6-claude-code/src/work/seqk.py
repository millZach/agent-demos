"""seqk.py OUT.jpg SIZE COLS K,K,K...: the truck's surroundings at single steps (48 a second), even = approved film, odd = new ones; window follows the truck"""
import sys, cv2, json, glob, numpy as np
o, S, c, ks = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), [int(x) for x in sys.argv[4].split(",")]; R = "/root/collie/raw/"; J = {}; Q = {}
for p in glob.glob("/root/collie/cache/t30_?.json"): J.update({2 * int(k): v for k, v in json.load(open(p)).items()})
for p in glob.glob("/root/collie/cache/t31_?.json"): J.update({int(k): v for k, v in json.load(open(p)).items()})
T = []
for k in ks:
    x = cv2.imread(R + ("v20_h/%04d.jpg" % (k // 2) if k % 2 == 0 else "m48u/%04d.jpg" % k)); t = np.array(J[k]["truck"]) * np.array([1.5, 1088 / 704, 1.5, 1088 / 704]); w = max(t[2] - t[0], t[3] - t[1]) * 1.15; cx, cy = (t[0] + t[2]) / 2, (t[1] + t[3]) / 2; M = np.array([[S / w / 1.0, 0, S / 2 - cx * S / w], [0, S / w, S / 2 - cy * S / w]], np.float32); y = cv2.warpAffine(x, M, (S, S), flags=cv2.INTER_LINEAR); cv2.putText(y, "%d%s" % (k, "" if k % 2 == 0 else " new"), (6, 22), 0, .6, (0, 255, 255), 1, cv2.LINE_AA); T.append(y)
while len(T) % c: T.append(np.zeros_like(T[0]))
cv2.imwrite("/root/collie/cache/" + o, np.vstack([np.hstack(T[i:i + c]) for i in range(0, len(T), c)]), [1, 92])
