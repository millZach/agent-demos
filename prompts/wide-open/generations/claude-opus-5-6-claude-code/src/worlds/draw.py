"""The flower as a drawing with real depth, on the laptop, no Blender (about 1 s a picture): python worlds/draw.py out.jpg 2400 2630 8 [width]
Rose = skin of the bud, blue = open window, dark green = the tower of `time` (a plain column), yellow = the golden heart, black = sky. Also prints the numbers of the movement."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds"]
import cuts; cuts.stub()
import numpy as np, clock, bloom as B, flower as F
from PIL import Image, ImageDraw
PL = F.petal_list(); PL = [p for p in PL if p["ring"] < F.RINGS]
U, V = np.meshgrid(np.linspace(-1, 1, 121), np.linspace(.005, 1, 230)); su, sv = U.ravel(), V.ravel()
TR = np.random.default_rng(1); TA = TR.uniform(0, 6.28, 60000); TZ = TR.uniform(-40, 75, 60000); TW = np.stack([4 + 7.5 * np.cos(TA), 50 + 7.5 * np.sin(TA), TZ], 1)
WCOL = [(.45, .75, .95), (.98, .75, .60), (.55, .45, .85), (.5, .8, .5)]


def scene_pts(t):
    """Everything in the flower's axes (x right, y ahead, z up): list of (points, colour)."""
    out = []; c = {}
    for p in PL:
        a = F.age(p["ring"], t)
        if a < -.3 or F.reach(a) > 9: continue
        k = (p["ring"], p["lay"], p["var"])
        if k not in c: q = F.sheet(su, sv, F.shape_age(p["ring"], t, p["i"]) * F.LATE[p["var"]], 4 * p["ring"] + p["var"], p["lay"]); g = q.reshape(230, 121, 3); n = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0)).reshape(-1, 3); c[k] = (q, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12))
        q, n = c[k]; M = np.asarray(F.petal_matrix(p, t)); X = q @ M[:3, :3].T + M[:3, 3]; m = n @ M[:3, :3].T; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-12; sh = .50 + .50 * np.abs(m @ np.array([.35, .55, .76]))
        ro = F.rose(p, t); edge = np.minimum((1 - np.abs(su)) * F.outline(sv, 1.0), (1 - sv) * 2.4); cl = B.cleared(p["ring"], p["i"], t); wide = clock.lerp(1.12, .02, clock.smoother(0, 1, cl) ** .7) if cl is not None else .02 + .2 * (1 - clock.smooth(.9, 2.4, a)); win = np.minimum(edge - wide, (sv - .30) * .62) > .10
        lot = np.array([.97, .62, .60]) * (1 - .45 * np.clip((sv - .6) / .4, 0, 1))[:, None] + np.array([.0, -.18, -.05]) * np.clip((sv - .6) / .4, 0, 1)[:, None]; ti = F.TINT[F.RINGTINT[p["ring"]]]; col = lot * ro + np.array(ti[1]) * (1 - ro); col = np.where((edge < .05)[:, None], np.array(ti[0]) * (1 - ro) + np.array([.80, .15, .30]) * ro, col); col = np.where(win[:, None], np.array(WCOL[(p["ring"] + p["i"] % 2) % 4]), col)
        out.append((np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1), col * sh[:, None]))
    r = np.random.default_rng(2); h = B.heart(t); a, q = r.uniform(0, 6.28, 9000), np.sqrt(r.random(9000)) * .27 * h; out.append((np.stack([q * np.cos(a), -(.09 + .16 * (1 - (q / (.27 * h)) ** 2)) * h, q * np.sin(a)], 1), np.tile([1, .7, .2], (9000, 1))))
    for j in range(7):
        if F.age(j, t) < 0: continue
        rr, hh, z0 = F.flesh(j, t); a, e = r.uniform(0, 6.28, 9000), r.uniform(0, 1, 9000) ** .5; P = np.stack([rr * e * np.cos(a), rr * e * np.sin(a), z0 + hh * (1 - e ** 4) ** .5], 1); out.append((np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1), np.tile([.95, .75, .45], (9000, 1)) * (.6 + .4 * (1 - e[:, None]))))
    R, o = B.frame(t); out.append((((TW - o) @ R) / B.K, np.tile([.10, .28, .10], (len(TW), 1)))); return out


def draw(t, cam, W=480):
    Hh = W * 9 // 16; g, hf = cam(t); f = W / 2 / math.tan(math.radians(hf) / 2); img = np.zeros((Hh, W, 3)); img[:] = (.05, .04, .14); zb = np.full(Hh * W, 1e9); I = img.reshape(-1, 3)
    for P, c in scene_pts(t):
        X = (P - g[:3, 3]) @ g[:3, :3]; z = X[:, 1]; ok = z > .02; x = np.round(W / 2 + f * X[:, 0] / np.maximum(z, .02)).astype(int); y = np.round(Hh / 2 - f * X[:, 2] / np.maximum(z, .02)).astype(int); ok &= (x >= 0) & (x < W) & (y >= 0) & (y < Hh); k = (y * W + x)[ok]; zz, cc = z[ok], c[ok]; o = np.argsort(-zz); k, zz, cc = k[o], zz[o], cc[o]; best = np.full(Hh * W, 1e9); best[k] = zz; put = np.zeros((Hh * W, 3)); put[k] = cc; m = best < zb; zb[m] = best[m]; I[m] = put[m]
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); return im


if __name__ == "__main__":
    A = sys.argv[1:]; lo, hi, st = (int(x) for x in A[1:4]); W = int(A[4]) if len(A) > 4 else 480
    import importlib; cam = importlib.import_module("drawcam").cam
    I = [(f, draw(f / 60, cam, W)) for f in range(lo, hi + 1, st)]; n = 5; h = W * 9 // 16; S = Image.new("RGB", (W * n, h * math.ceil(len(I) / n)))
    for i, (f, im) in enumerate(I):
        ImageDraw.Draw(im).text((6, 4), str(f), fill=(255, 255, 0)); S.paste(im, (W * (i % n), h * (i // n)))
    S.save(A[0], quality=90)
