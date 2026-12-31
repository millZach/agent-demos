"""lay3.py NAME OUT [film]     lays the scanned plants, the trail and the near trunks from the 3D scene over the finished pictures raw/NAME -> raw/OUT; the riders and a little room around them stay as the video model made them.
env: G = rough pictures with running blur (gs15b), CL = class pictures blurred the same way (c15b: red plants, green trail, blue near trunks), PL, TR, TK = their shares, SATP, GAINP = colour and brightness of the laid parts,
DEO = share of the rough picture where the video model painted something orange or red that is not a rider (1; 0 where the red truck is), ONLY=a-b.   film: 24 pictures a second"""
import sys, os, cv2, numpy as np; from multiprocessing import Pool
n, o = sys.argv[1], sys.argv[2]; film = "film" in sys.argv[3:]; E = os.environ.get; R = "/root/collie/raw/"; os.makedirs(R + o, exist_ok=True); G, CL = E("G", "gs15b"), E("CL", "c15b"); PL, TR, TK = float(E("PL", .85)), float(E("TR", .75)), float(E("TK", .6)); DEO, SATP, GAINP = float(E("DEO", 1)), float(E("SATP", 1.12)), float(E("GAINP", 1.04)); A, B = float(E("LOW", .72)), float(E("HIGH", 1.45)); NEAR = float(E("NEAR", .14)); TSAT, WARM = float(E("TSAT", .68)), float(E("WARM", .28)); TT = np.array([1.01, 1.0, .995], np.float32)          # wet mud is grey brown, not red: colour of the trail as a share, and a cool tint (b, g, r)
def rd(p, f=1): return cv2.imread(p, f) if os.path.exists(p) else None
def match(a, r, wt, p):          # brightness of r brought to that of a where wt counts, in large soft areas
    h, w = a.shape[:2]; s = (w // 8, h // 8); sm = lambda x: cv2.resize(x, s, interpolation=cv2.INTER_AREA); ms = sm(wt); bl = lambda x: cv2.GaussianBlur(x, (0, 0), 14); la, lr = sm(a).mean(-1) + 2, sm(r).mean(-1) + 2
    return cv2.resize(((bl(la * ms) + .05) / (bl(lr * ms) + .05)).clip(A, B) ** p, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
def one(f):
    cv2.setNumThreads(1); i = int(f[:4]); a = cv2.imread(R + n + "/" + f); k = 2 * i + 1 if film else i + 1; r = rd(R + G + "/%04d.jpg" % k); d = R + o + "/" + f; h, w = a.shape[:2]
    if r is None: cv2.imwrite(d, a, [1, 97]); return 0
    a = a.astype(np.float32); r = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32).clip(0, 255); hit = 0; q3 = rd(R + E("MR", "mr17") + "/%04d.png" % k); q3 = np.zeros((272, 480, 3), np.uint8) if q3 is None else cv2.resize(q3, (480, 272), interpolation=cv2.INTER_AREA); q0 = np.maximum(q3[..., 2], q3[..., 1]); qp = q3[..., 0]          # riders with their bikes and the dog; the pickup
    nc, lb, st, _ = cv2.connectedComponentsWithStats((q0 > 100).astype(np.uint8), connectivity=8); mg = [(j, float(np.sqrt(st[j, 4]))) for j in range(1, nc) if st[j, 4] > 30]          # riders (and the dog in the circle), each with its size in the small mask
    near0 = lambda d_, s_: cv2.resize(cv2.GaussianBlur(cv2.dilate(q0, np.ones((d_, d_), np.uint8)).astype(np.float32) / 255, (0, 0), s_), (w, h)).clip(0, 1)
    def near(d_, s_):          # room around them: a little for small far ones, up to 22 points of the small mask beside us, soft at its edge
        z = cv2.GaussianBlur(cv2.dilate(q0, np.ones((d_, d_), np.uint8)).astype(np.float32) / 255, (0, 0), s_)
        for j, sz in mg:
            e_ = min(sz * NEAR, 22) + (d_ - 7) / 2
            if e_ > d_ / 2 + .5: r_ = int(round(e_)); y_ = cv2.dilate((lb == j).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1, 2 * r_ + 1))).astype(np.float32) / 255; z = np.maximum(z, cv2.GaussianBlur(y_, (0, 0), max(s_, .38 * e_)))
        if qp.max() > 100: e_ = float(np.clip(np.sqrt((qp > 100).sum()) * .05, 1.5, 7)); r_ = int(round(e_)); z = np.maximum(z, cv2.GaussianBlur(cv2.dilate(qp, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1, 2 * r_ + 1))).astype(np.float32) / 255, (0, 0), max(1.2, .4 * e_)))
        return cv2.resize(z, (w, h)).clip(0, 1)
    if DEO > 0:
        t = cv2.resize(a, (w // 4, h // 4), interpolation=cv2.INTER_AREA); e = ((t[..., 2] - t[..., 1] - 18) / 14).clip(0, 1); e = cv2.dilate(cv2.morphologyEx(e, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); e = cv2.resize(cv2.GaussianBlur(e, (0, 0), 2.6), (w, h), interpolation=cv2.INTER_LINEAR) * (1 - near(13, 2))
        if e.max() > .02: e = (DEO * e)[..., None]; a = a * (1 - e) + (r * match(a, r, 1 - e[..., 0], 1)).clip(0, 255) * e
    c = rd(R + CL + "/%04d.png" % k)
    if c is not None and c.max() > 5:
        c = cv2.resize(c, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255; M = (PL * c[..., 2] + TR * c[..., 1] + TK * c[..., 0]).clip(0, 1) * (1 - near(7, 1.6)); g = match(a, r, M, .7); y = (r @ np.array([.114, .587, .299], np.float32))[..., None]; v = (y + (r - y) * SATP) * GAINP; M = M[..., None]; a = a * (1 - M) + (v * g).clip(0, 255) * M; q = (c[..., 1] * (1 - near0(7, 1.6))).clip(0, 1)[..., None]; y = (a @ np.array([.114, .587, .299], np.float32))[..., None]; rel = (a[..., 2:3] - a[..., 0:1]) / (y + 4); ts = TSAT + (.95 - TSAT) * ((rel - .62) / .35).clip(0, 1); a = a + ((y + (a - y) * ts) * TT - a) * q; pw = (c[..., 2] * (1 - near(7, 1.6))).clip(0, 1)[..., None] * ((a[..., 2:3] - a[..., 1:2]) / (.12 * y + 4)).clip(0, 1); a = a + (a - y) * WARM * pw; hit = 1
    cv2.imwrite(d, (a + .5).clip(0, 255).astype(np.uint8), [1, 97]); return hit
if __name__ == "__main__":
    fs = sorted(x for x in os.listdir(R + n) if x.endswith(".jpg"))
    if E("ONLY"): u, v = map(int, E("ONLY").split("-")); fs = [x for x in fs if u <= int(x[:4]) <= v]
    with Pool(int(E("N", 14))) as p: print(o, len(fs), "pictures, laid over in", sum(p.map(one, fs, chunksize=4)))
