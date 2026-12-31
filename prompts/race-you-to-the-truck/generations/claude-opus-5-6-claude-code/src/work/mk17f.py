"""freedom map for the riders: far away (small in the picture) they stay closer to the rough film, so that nobody loses his bike or his jacket; near us free as before.  raw/mk15f + raw/mr17 -> raw/mk17f; pictures 1800 on take raw/mk16t (the truck)"""
import os, cv2, numpy as np; from multiprocessing import Pool
R = "/root/collie/raw/"; os.makedirs(R + "mk17f", exist_ok=True)
def one(k):
    cv2.setNumThreads(1); s = "mk16t" if k >= 1800 and os.path.exists(R + "mk16t/%04d.png" % k) else "mk15f"; m = cv2.imread(R + s + "/%04d.png" % k, 0)
    if m is None: return None
    m = m.astype(np.float32) / 255; H, W = m.shape; q = cv2.imread(R + "mr17/%04d.png" % k) if os.path.exists(R + "mr17/%04d.png" % k) else None; out = m; hs = []
    p = R + "mrm/%04d.png" % (k + 1 - k % 2); z2 = cv2.imread(p) if os.path.exists(p) else None          # man (blue) and woman (red) apart
    for c in ((2,) if z2 is None else (0, 2)):
        if (q if z2 is None else z2) is None: continue
        r = cv2.resize((q if z2 is None else z2)[..., c], (W, H), interpolation=cv2.INTER_AREA); n, lb, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((r > 90).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), connectivity=8)
        for j in range(1, n):
            if st[j, 4] < 12: continue
            h = st[j, 3] * 1088 / H; v = float(np.interp(h, [170, 330], [.60, 1.0])); hs.append((round(h), round(v, 2)))
            if v < 1: z = cv2.dilate((lb == j).astype(np.uint8), np.ones((5, 5), np.uint8)); z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 1.5); out = out * (1 - z) + np.minimum(out, v) * z
    cv2.imwrite(R + "mk17f/%04d.png" % k, (out * 255 + .5).astype(np.uint8)); return k, hs
if __name__ == "__main__":
    with Pool(10) as p: L = [x for x in p.map(one, range(1, 2161), chunksize=20) if x]
    print(len(L), [x for x in L if x[0] in (200, 400, 660, 700, 740, 800, 815, 850, 900, 1090, 1300, 1450, 1600, 1700, 1800, 1850, 1900)], cv2.imread(R + "mk17f/0660.png", 0).shape)
