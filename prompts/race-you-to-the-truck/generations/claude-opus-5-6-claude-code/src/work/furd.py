"""furd.py IN OUT K0 K1 [GAIN]     puts the single hairs of the 3D dog back on the finished pictures raw/IN (48 a second, numbered from 0) between K0 and K1 (fading in and out over 5 pictures) -> raw/OUT; all other pictures are linked.
env: G = rough pictures (gs18s), MR = masks of riders and dog (mr18)"""
import sys, os, cv2, numpy as np; from multiprocessing import Pool
i_, o_, K0, K1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); GA = float(sys.argv[5]) if len(sys.argv) > 5 else .9; E = os.environ.get; R = "/root/collie/raw/"; G, MR = E("G", "gs18s"), E("MR", "mr18"); os.makedirs(R + o_, exist_ok=True)
def one(f):
    cv2.setNumThreads(1); k = int(f[:4]); d = R + o_ + "/" + f; w = float(np.clip(min(k - K0, K1 - k) / 5 + .2, 0, 1))
    if os.path.lexists(d): return 0
    r, m = cv2.imread(R + G + "/%04d.jpg" % (k + 1)), cv2.imread(R + MR + "/%04d.png" % (k + 1))
    if w <= 0 or r is None or m is None: os.symlink("../" + i_ + "/" + f, d); return 0
    a = cv2.imread(R + i_ + "/" + f).astype(np.float32); h, wi = a.shape[:2]; r = cv2.resize(r, (wi, h), interpolation=cv2.INTER_CUBIC).astype(np.float32); q = cv2.resize(m, (480, 272), interpolation=cv2.INTER_AREA); q = np.maximum(q[..., 2], q[..., 1]); n, lb, st, _ = cv2.connectedComponentsWithStats((q > 100).astype(np.uint8), connectivity=8)
    if n < 2: os.symlink("../" + i_ + "/" + f, d); return 0
    j = 1 + int(np.argmax(st[1:, 4])); M = (lb == j).astype(np.uint8) * 255; M = cv2.erode(cv2.copyMakeBorder(M, 4, 4, 4, 4, cv2.BORDER_REPLICATE), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))[4:-4, 4:-4]; M = cv2.resize(cv2.GaussianBlur(M.astype(np.float32) / 255, (0, 0), 1.6), (wi, h), interpolation=cv2.INTER_LINEAR)
    c = np.array([.114, .587, .299], np.float32); hsv = cv2.cvtColor(r.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV); hs2 = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_BGR2HSV); org = lambda z: ((z[..., 1] > 110) & (z[..., 2] > 60) & (z[..., 0] < 28)).astype(np.float32); o = cv2.GaussianBlur(cv2.dilate(np.maximum(org(hsv), org(hs2)), np.ones((9, 9), np.uint8)), (0, 0), 4).clip(0, 1)          # not on the bandana
    y = r @ c; hp = (y - cv2.GaussianBlur(y, (0, 0), 11)).clip(-70, 70); lo = cv2.GaussianBlur(y, (0, 0), 16); la = cv2.GaussianBlur(a @ c, (0, 0), 16); s = np.clip(np.sqrt((la + 6) / (lo + 6)), .6, 1.4)          # hairs as strong as the light on his back there
    a = a + (GA * w * hp * s * M * (1 - o))[..., None] * np.array([1.0, 1.0, 1.02], np.float32); cv2.imwrite(d, (a + .5).clip(0, 255).astype(np.uint8), [1, 97]); return 1
if __name__ == "__main__":
    fs = sorted(x for x in os.listdir(R + i_) if x.endswith(".jpg"))
    with Pool(int(E("N", 10))) as p: print(o_, len(fs), "pictures, hairs on", sum(p.map(one, fs, chunksize=4)))
