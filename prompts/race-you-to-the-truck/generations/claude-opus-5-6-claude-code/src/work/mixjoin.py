"""mixjoin.py OUT PARTA PARTB FIRST N     soft join in the finished film pictures: frames FIRST..FIRST+N-1 of raw/OUT become a blend from PARTA to PARTB (both laid over: names end in L, double rate; half2.py is used for both)"""
import sys, os, subprocess, cv2, numpy as np
o, a, b, f, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); R = "/root/collie/raw/"
for x, t in ((a, "a"), (b, "b")): subprocess.run([sys.executable, "half2.py", x, "%s_j%d%s" % (o, f, t), "0", str(f), str(f + n - 1), ".09"], check=True, stdout=subprocess.DEVNULL)
for i in range(n):
    k = f + i; w = (i + 1) / (n + 1); w = w * w * (3 - 2 * w); p, q = (cv2.imread(R + "%s_j%d%s/%04d.jpg" % (o, f, t, k)).astype(np.float32) / 255 for t in "ab"); y = ((1 - w) * p ** 2.2 + w * q ** 2.2) ** (1 / 2.2); cv2.imwrite(R + o + "/%04d.jpg" % k, (y * 255 + .5).clip(0, 255).astype(np.uint8), [1, 97])
print("soft join", a, b, f, "to", f + n - 1)
