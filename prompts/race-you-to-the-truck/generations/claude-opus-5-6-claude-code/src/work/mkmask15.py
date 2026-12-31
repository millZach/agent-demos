"""mkmask15.py RIDERS_IN OUT REST FIRST LAST [LAST_REST]     white = free: only the riders (and the dog seen from outside) are free, everything else stays closer to the rough film by REST (LAST_REST from picture 1780 on, eased from 1700)"""
import sys, os, numpy as np, cv2; from multiprocessing import Pool
ar, b, kr, F0, F1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); kl = float(sys.argv[6]) if len(sys.argv) > 6 else kr; os.makedirs(b, exist_ok=True); GR = int(os.environ.get("GROWR", 27))
def one(i):
    p = "%s/%04d.png" % (ar, i); r = cv2.imread(p, 0) if os.path.exists(p) else None; free = np.zeros((272, 480), np.float32); u = float(np.clip((i - 1700) / 80, 0, 1)); k_ = kr * (1 - u) + kl * u
    if r is not None: free = cv2.GaussianBlur(cv2.dilate(r.astype(np.float32) / 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (GR, GR))), (0, 0), 7)
    cv2.imwrite("%s/%04d.png" % (b, i), (np.clip(1 - k_ * (1 - free), 0, 1) * 255 + .5).astype(np.uint8)); return r is not None
if __name__ == "__main__":
    with Pool(12) as p: print(b, "with riders", sum(p.map(one, range(F0, F1 + 1), chunksize=20)))
