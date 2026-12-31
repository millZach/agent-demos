"""trkmeas.py: the pickup in the finished pictures (raw/v18d_h) against the magnified 3D one (raw/t25*): middle, width, foot, darkest and brightest tone -> cache/trkmeas.npy"""
import json, glob, cv2, numpy as np
from multiprocessing import Pool
R = "/root/collie/raw/"; J = {}
for p in glob.glob("/root/collie/cache/t25_?.json"): J.update({int(k): v for k, v in json.load(open(p)).items()})
LUM = np.array([.114, .587, .299], np.float32)
def load(f, s=1):
    """3D truck, place without it and outline on the grid of the film picture around it (s = finer by this factor); returns also the corner"""
    j = J[f]; z = j["z"]; x0, y0, x1, y1 = j["box"]; kx, ky = 1.5 / z, 1088 / 704 / z; X0, Y0, X1, Y1 = int(np.floor(x0 * kx)), int(np.floor(y0 * ky)), int(np.ceil(x1 * kx)), int(np.ceil(y1 * ky)); W, H = (X1 - X0) * s, (Y1 - Y0) * s; o = []
    M = np.array([[kx * s, 0, (x0 * kx - X0) * s + kx * s / 2 - .5], [0, ky * s, (y0 * ky - Y0) * s + ky * s / 2 - .5]], np.float32)
    for q, fl in (("c", 1), ("b", 1), ("a", -1)):
        i = cv2.imread(R + "t25" + q + "/%04d.png" % f, fl); i = i[..., 3] if q == "a" else i; sg = .5 / max(kx * s, 1e-6) * .8; i = cv2.GaussianBlur(i.astype(np.float32), (0, 0), sg) if kx * s < 1 else i.astype(np.float32); o.append(cv2.warpAffine(i, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    return o[0], o[1], o[2] / 255, (X0, Y0)
def one(f):
    cv2.setNumThreads(1); c, b, a, (X0, Y0) = load(f); h, w = a.shape; P = cv2.imread(R + "v18d_h/%04d.jpg" % f).astype(np.float32); q = np.zeros((h, w, 3), np.float32) + 200; ya, xa = max(0, -Y0), max(0, -X0); s = P[max(0, Y0):Y0 + h, max(0, X0):X0 + w]; q[ya:ya + s.shape[0], xa:xa + s.shape[1]] = s
    t = J[f]["truck"]; gx0, gy0, gx1, gy1 = t[0] * 1.5 - X0, t[1] * 1088 / 704 - Y0, t[2] * 1.5 - X0, t[3] * 1088 / 704 - Y0; gw, gh = gx1 - gx0, gy1 - gy0
    L = q @ LUM; red = q[..., 2] - q[..., 1]; bg = np.median(np.concatenate([L[int(gy0 + .5 * gh):int(gy1), :max(2, int(gx0 - .45 * gw))].ravel(), L[int(gy0 + .5 * gh):int(gy1), int(gx1 + .45 * gw):].ravel()])) if gw > 4 else 200
    dk = np.percentile(L[int(max(0, gy0 - 3)):int(gy1 + 6), int(max(0, gx0 - .4 * gw)):int(gx1 + .4 * gw)], 2); m = ((L < dk + .45 * (bg - dk)) | (red > 14)).astype(np.uint8); m[:max(0, int(gy0 - .25 * gh))] = 0; m[int(gy1 + .22 * gh):] = 0; m[:, :max(0, int(gx0 - .55 * gw))] = 0; m[:, int(gx1 + .55 * gw):] = 0
    n, lb, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), connectivity=8)
    if n < 2: return [f] + [np.nan] * 12
    i = 1 + int(np.argmax(st[1:, 4])); x, y, ww, hh, ar = st[i]; tl = q[lb == i] @ LUM
    return [f, (gx0 + gx1) / 2 + X0, gy1 + Y0, gw, gh, x + ww / 2 + X0, y + hh + Y0, ww, hh, np.percentile(tl, 4), np.percentile(L[int(max(0, gy0 - 4)):int(gy0 + .5 * gh), int(gx0 + .2 * gw):int(gx1 - .1 * gw)], 95), bg, np.percentile((c @ LUM)[a > .9], 4) if (a > .9).sum() > 9 else np.nan]
if __name__ == "__main__":
    F = sorted(J); 
    with Pool(14) as p: T = np.array(p.map(one, F), float)
    np.save("/root/collie/cache/trkmeas.npy", T); print("frame  3D: middle foot width height | film: middle foot width height | film dark bright ground | 3D dark")
    for t in T[::5]: print("%4d  %6.0f %5.0f %5.0f %5.0f | %6.0f %5.0f %5.0f %5.0f | %4.0f %4.0f %4.0f | %4.0f   shift %5.1f %5.1f" % (*t, t[5] - t[1], t[6] - t[2]))
