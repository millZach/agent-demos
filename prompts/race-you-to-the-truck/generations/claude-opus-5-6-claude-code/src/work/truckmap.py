"""truckmap.py before|after: freedom map of the pickup: far away it stays closer to the rough film, near us a little freer.
before: raw/mk15f + raw/mr17 (blue = pickup) -> raw/mk16t, which mk17f.py reads;  after: raw/mk17f -> raw/mk20f for the last two parts of the film"""
import os, sys, cv2, numpy as np
R = os.environ.get("RAW", "/root/collie/raw/"); O = os.environ.get("TO", {"before": "mk16t", "after": "mk20f"}[sys.argv[1]]); os.makedirs(R + O, exist_ok=True)
if sys.argv[1] == "before":
    for k in range(1800, 1925):          # .60 instead of .75
        m = cv2.imread(R + "mk15f/%04d.png" % k, 0).astype(np.float32) / 255; q = cv2.imread(R + "mr17/%04d.png" % k)
        if q is not None: q = cv2.resize(q[..., 0], (m.shape[1], m.shape[0]), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(cv2.dilate(q, np.ones((5, 5), np.uint8)).astype(np.float32) / 255, (0, 0), 3); m = np.minimum(m, 1 - .40 * q)
        cv2.imwrite(R + O + "/%04d.png" % k, (m * 255 + .5).astype(np.uint8))
else:
    for k in range(1, 2161):
        s, o = R + "mk17f/%04d.png" % k, R + O + "/%04d.png" % k
        if k < 1808:
            if not os.path.lexists(o): os.symlink(os.path.realpath(s), o)
            continue
        m = cv2.imread(s, 0).astype(np.float32) / 255; m = np.where(m < .75, .70 + (m - .60) / .15 * .05, m).clip(0, 1); cv2.imwrite(o, (m * 255 + .5).astype(np.uint8))          # .70
