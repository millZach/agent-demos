"""Mean colour, brightness of the edges and place of the white heart for every frame on both sides of the join, and one sheet."""
import glob, os, sys, cv2, numpy as np
d = sys.argv[1]; f = sorted(glob.glob(d + "/2*.jpg")); I = [cv2.imread(x)[..., ::-1] for x in f]; T = []
for x, i in zip(f, I):
    a = i.astype(float); h, w = a.shape[:2]; l = cv2.GaussianBlur(a.mean(2), (0, 0), 3); yy, xx = np.mgrid[0:h, 0:w]; m = np.clip(l - .93 * l.max(), 0, None); e = np.concatenate([a[:, :40].reshape(-1, 3), a[:, -40:].reshape(-1, 3)]).mean(0)
    print("JC", os.path.basename(x)[:4], "mean", *(f"{v:6.1f}" for v in a.mean((0, 1))), " edges", *(f"{v:6.1f}" for v in e), f" heart {(m * xx).sum() / m.sum() - w / 2:+.1f} {(m * yy).sum() / m.sum() - h / 2:+.1f}  hot part {(l > 235).mean() * 100:.2f} %")
S = np.zeros((((len(I) + 5) // 6) * 180, 6 * 320, 3), np.uint8)
for k, i in enumerate(I): S[k // 6 * 180:k // 6 * 180 + 180, k % 6 * 320:k % 6 * 320 + 320] = cv2.resize(i, (320, 180), interpolation=cv2.INTER_AREA)
cv2.imwrite(os.path.dirname(os.path.abspath(d)) + "/jcsheet.jpg", S[..., ::-1])
