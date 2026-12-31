"""freedom map for the jump with the new dog: dog free, far riders closer to the rough film, the forest .75; other pictures linked from raw/mk17f -> raw/mk18f"""
import os, cv2, numpy as np; from multiprocessing import Pool
R = "/root/collie/raw/"; os.makedirs(R + "mk18f", exist_ok=True)
def one(k):
    cv2.setNumThreads(1); d = R + "mk18f/%04d.png" % k
    if not 815 <= k <= 1194:
        if not os.path.lexists(d): os.symlink("../mk17f/%04d.png" % k, d)
        return None
    q = cv2.imread(R + "mr18/%04d.png" % k)
    if q is None: return k, "missing"
    H, W = 272, 480; q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA); out = np.full((H, W), .75, np.float32); r = q[..., 2]; n, lb, st, _ = cv2.connectedComponentsWithStats((r > 90).astype(np.uint8), connectivity=8)
    for j in range(1, n):
        if st[j, 4] < 12: continue
        v = float(np.interp(st[j, 3] * 1088 / H, [170, 330], [.60, 1.0])); z = cv2.GaussianBlur(cv2.dilate((lb == j).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.5); out = out * (1 - z) + v * z
    g = cv2.GaussianBlur(cv2.dilate((q[..., 1] > 90).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32), (0, 0), 2.5); out = out * (1 - g) + g; cv2.imwrite(d, (out * 255 + .5).astype(np.uint8)); return k, round(float(g.mean()), 2)
if __name__ == "__main__":
    with Pool(8) as p: L = [x for x in p.map(one, range(1, 2161), chunksize=20) if x]
    print(len(L), "missing", [a for a, b in L if b == "missing"][:20], [x for x in L if x[0] in (825, 833, 837, 850, 900, 1000, 1100, 1160, 1170, 1180)])
