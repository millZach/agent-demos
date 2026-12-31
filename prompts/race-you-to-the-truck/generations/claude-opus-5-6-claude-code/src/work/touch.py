"""touch.py IN OUT [K0 K1]     small colour slips of the video model in the jump, on finished pictures raw/IN (48 a second, numbered from 0) -> raw/OUT:
1. the dog's bandana drifts from orange to red: its hue is pulled back to orange;   2. both riders got one white calf: skin colour, a little muddy;   3. a white block where the rider comes into view (1066 to 1074): the 3D picture there.
env: G = rough pictures (gs18s), MR = masks (mr18: green = dog, red = riders)"""
import sys, os, cv2, numpy as np; from multiprocessing import Pool
i_, o_ = sys.argv[1], sys.argv[2]; K0, K1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 99999); E = os.environ.get; R = "/root/collie/raw/"; G, MR = E("G", "gs18s"), E("MR", "mr18"); os.makedirs(R + o_, exist_ok=True)
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def one(f):
    cv2.setNumThreads(1); k = int(f[:4]); d = R + o_ + "/" + f
    if os.path.lexists(d) or not K0 <= k <= K1: return 0
    a = cv2.imread(R + i_ + "/" + f).astype(np.float32) / 255; h, w = a.shape[:2]; m = cv2.imread(R + MR + "/%04d.png" % (k + 1)); r = cv2.imread(R + G + "/%04d.jpg" % (k + 1))
    if m is None: cv2.imwrite(d, (a * 255 + .5).astype(np.uint8), [1, 97]); return 0
    up = lambda z, dil, s: cv2.resize(cv2.GaussianBlur(cv2.dilate(z, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * dil + 1, 2 * dil + 1))).astype(np.float32) / 255, (0, 0), s), (w, h), interpolation=cv2.INTER_LINEAR).clip(0, 1)
    if 1066 <= k <= 1073 and r is not None:          # 3.
        r = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32).clip(0, 255) / 255; X = np.arange(w, dtype=np.float32)[None].repeat(h, 0); W = 1 - sm((X - 520) / 200); s = (w // 8, h // 8); q = cv2.resize(up(m[..., 2], 6, 3), s); lo = lambda z: cv2.resize(z, s, interpolation=cv2.INTER_AREA); ok = (1 - q)[..., None] * (1 - sm((lo(a).min(-1) - .55) / .15))[..., None] + 1e-3; bl = lambda z: cv2.GaussianBlur(z, (0, 0), 16); g = cv2.resize((bl(lo(a) * ok) / (bl(lo(r) * ok) + 1e-4)).clip(.6, 1.5), (w, h), interpolation=cv2.INTER_LINEAR); a = a * (1 - W[..., None]) + (r * g).clip(0, 1) * W[..., None]
    hsv = cv2.cvtColor(a.astype(np.float32), cv2.COLOR_BGR2HSV); H = (hsv[..., 0] + 90) % 360 - 90; S, V = hsv[..., 1], hsv[..., 2]
    if m[..., 1].max() > 100 and k < 1190:          # 1.
        M = up(m[..., 1], 5, 1.5) * (1 - up(m[..., 2], 1, 1.0) * (1 - up(m[..., 1], 0, .8))); t = M * sm((H + 16) / 6) * sm((62 - H) / 10) * sm((S - .38) / .15) * sm((V - .10) / .10); H2 = 22 + (H - 22) * .30; n = np.stack([H2 % 360, np.minimum(S, .90) * .97, np.clip(V, 0, 1) ** .93], -1).astype(np.float32); n = cv2.cvtColor(n, cv2.COLOR_HSV2BGR); a = a * (1 - t[..., None]) + n * t[..., None]
    nc, lb, st, _ = cv2.connectedComponentsWithStats((m[..., 2] > 100).astype(np.uint8), connectivity=8); f_ = w / m.shape[1]          # 2.
    if k >= 1066:
        for j in range(1, nc):
            x0, y0, bw, bh, ar = st[j]
            if ar < 25: continue
            bot = m[min(y0 + bh, m.shape[0] - 1): y0 + bh + 5, x0: x0 + bw, 1]          # the dog hides the riders' legs: nothing to do
            if bot.size and (bot.max(0) > 100).mean() > .30: continue
            Z = np.zeros(m.shape[:2], np.uint8); c = lb == j; c[: int(y0 + .50 * bh)] = False; c[int(y0 + .96 * bh):] = False; Z[c] = 255; Mj = up(Z, 3, 1.0); t = Mj * sm((.34 - S) / .14) * sm((V - .50) / .16); sk = np.stack([V * .50, V * .62, V * .84], -1); a = a * (1 - t[..., None]) + sk * t[..., None]
    cv2.imwrite(d, (a * 255 + .5).clip(0, 255).astype(np.uint8), [1, 97]); return 1
if __name__ == "__main__":
    fs = sorted(x for x in os.listdir(R + i_) if x.endswith(".jpg"))
    with Pool(int(E("N", 10))) as p: print(o_, len(fs), "pictures, touched", sum(p.map(one, fs, chunksize=2)))
