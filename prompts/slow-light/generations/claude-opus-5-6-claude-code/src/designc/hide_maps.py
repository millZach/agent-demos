"""The blood vessels of the giants' ear fans, grown the way our own were (alien/maps.py), on the shape of the real fan. One picture for both ears, left ear in the left half:
red = vessels, green = where the skin is thicker, blue = mottling, alpha = old tears that healed.     python designc/hide_maps.py body=near      -> designc/cache/ear_vessels.png
The place in the picture is the place in the fan's own plane (hide_grow.fan), so the picture fits every size of mesh. 1 unit here = 2 cm, because the giant's fan is twice as wide as ours."""
import math, multiprocessing as mp, pathlib, sys, time
import cv2, numpy as np
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT)]
import hide_grow as grow
from hide import noise, unit, lerp, step
A0, Z0, WA, WZ = -.55, -1.15, 1.80, 2.40; U = 50.0; PX = .045          # metres shown, units per metre, units per pixel
class Fan:
    def __init__(s, z, sd):
        s.sd = sd; n = "R" if sd > 0 else "L"; ray, pl = grow.fan(z, n); r, c = (int(x) for x in np.asarray(z[f"ear{n}_grid"]).ravel()[:2]); P = pl[:r * c, :2].reshape(r, c, 2) * U; ribs = ray[:r * c, 0].reshape(r, c)[-1]; E = P[-1]; a = np.unwrap(np.arctan2(E[:, 1], E[:, 0])); o = np.argsort(a); s.a, s.R, s.rib = a[o], np.hypot(*E.T)[o], ribs[o]; k = int(round(ribs.max())); s.ang = np.array([s.a[np.argmin(np.abs(s.rib - j))] for j in range(k + 1)]); s.len = np.array([np.interp(q, s.a, s.R) for q in s.ang]); s.n = k + 1
    def q(s, x, y):
        """0 at the root .. 1 at the edge; more than 1 outside."""
        a = np.arctan2(y, x); a = np.where(a < s.a[0] - .4, a + 2 * np.pi, a); a = np.where(a > s.a[-1] + .4, a - 2 * np.pi, a); return np.hypot(x, y) / np.interp(a, s.a, s.R) + 9.0 * ((a < s.a[0] + .02) | (a > s.a[-1] - .02))
def grown(H, seed):
    """A tree of vessels that grows from the root into the skin until every spot is reached. Points, parent of each, width, and extra thin links between tips."""
    rng = np.random.default_rng(seed); q = rng.uniform((A0 * U, Z0 * U), ((A0 + WA) * U, (Z0 + WZ) * U), (90000, 2)); q = q[(H.q(*q.T) < .975) & (np.hypot(*q.T) > 5)]; P, par = [], []
    for j in range(H.n):                                                             # two vessels run along every rib, one on either side
        for o in (-1, 1):
            if rng.random() < .14: continue
            L = H.len[j] * rng.uniform(.38, .72); t = np.arange(4.0, L, .32); off = o * (.62 + .016 * t) + .20 * np.sin(t * rng.uniform(.5, .9) + rng.uniform(0, 6)) + .08 * np.sin(t * 2.1 + rng.uniform(0, 6)); d = np.array([math.cos(H.ang[j]), math.sin(H.ang[j])]); C = t[:, None] * d + off[:, None] * np.array([-d[1], d[0]])
            for i, c in enumerate(C): par.append(-1 if i == 0 else len(P) - 1); P.append(c)
    P = np.array(P); par = np.array(par); stride = .32
    for turn in range(1200):
        d, i = cKDTree(P).query(q); far = d > .70; q, i, d = q[far], i[far], d[far]
        if len(q) == 0: break
        m = d < 8; i, v = i[m], unit(q[m] - P[i[m]]); S = np.stack([np.bincount(i, v[:, k], len(P)) for k in (0, 1)], 1); cnt = np.bincount(i, minlength=len(P)); g = np.where(cnt > 0)[0]
        if len(g) == 0: break
        young = np.bincount(par[par >= 0], minlength=len(P))[g] == 0; g = g[rng.random(len(g)) < np.where(young, .85, .05)]                                  # tips keep growing, new side branches are rare: no combs
        if len(g) == 0: continue
        D = unit(S[g] / cnt[g, None] + .62 * unit(P[g]) + rng.normal(0, .26, (len(g), 2))); new = P[g] + D * stride; ok = cKDTree(P).query(new)[0] > .17
        if not ok.any(): q = q[rng.random(len(q)) < .7]; continue
        P = np.concatenate([P, new[ok]]); par = np.concatenate([par, g[ok]])
    n = len(P); w3 = np.zeros(n); kids = np.bincount(par[par >= 0], minlength=n); w3[kids == 0] = 1
    for i in range(n - 1, -1, -1):
        if par[i] >= 0: w3[par[i]] += w3[i]
    W = np.minimum(.040 * w3 ** .43, .40); child = np.full(n, -1); child[par[par >= 0]] = np.where(par >= 0)[0]; mid = (kids == 1) & (par >= 0)
    for _ in range(5): Q = P.copy(); Q[mid] = .5 * P[mid] + .25 * (P[par[mid]] + P[child[mid]]); P = Q
    tips = np.where(kids == 0)[0]; T = cKDTree(P); links = []
    for i in tips[rng.random(len(tips)) < .55]:
        for d, j in zip(*T.query(P[i], 14)):
            if .5 < d < 1.4 and np.dot(P[j] - P[i], P[i] - P[par[i]]) > 0: links.append((i, j)); break
    return P, par, W, np.array(links).reshape(-1, 2)
def picture(job):
    z, sd = job; H = Fan(z, sd); seed = 31 if sd > 0 else 47; P, par, W, links = grown(H, seed); w, h = int(WA * U / PX), int(WZ * U / PX); o = np.array([A0, Z0]) * U; to = lambda p: tuple(np.round((p - o) / PX * 8).astype(int).tolist()); big, small, sc = (np.zeros((h, w), np.uint8) for _ in range(3))
    for i in np.argsort(W):
        if par[i] >= 0: cv2.line(big if W[i] > .10 else small, to(P[i]), to(P[par[i]]), 255, max(1, int(round(W[i] / PX))), cv2.LINE_AA, 3)
    for i, j in links: m = (P[i] + P[j]) / 2 + (P[i] - P[j])[::-1] * np.array([1, -1]) * .12; cv2.line(small, to(P[i]), to(m), 210, 1, cv2.LINE_AA, 3); cv2.line(small, to(m), to(P[j]), 210, 1, cv2.LINE_AA, 3)
    b, s = big.astype(np.float32) / 255, small.astype(np.float32) / 255; b = np.maximum(cv2.GaussianBlur(b, (0, 0), 1.4), .55 * cv2.GaussianBlur(b, (0, 0), 4.0)); s = cv2.GaussianBlur(s, (0, 0), .8); vein = np.clip(np.maximum(b * 1.05, s * .85), 0, 1)
    x, y = np.meshgrid((np.arange(w // 3) + .5) * PX * 3 + o[0], (np.arange(h // 3) + .5) * PX * 3 + o[1]); P3 = np.stack([x.ravel(), y.ravel(), np.full(x.size, sd * 9.0)], 1); up = lambda c: cv2.resize(c.reshape(h // 3, w // 3).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); thick = np.clip(.5 + .32 * noise(P3, .20, 5, 3), 0, 1); mot = np.clip(.5 + .42 * noise(P3, .16, 4, 7) + .20 * noise(P3, .9, 3, 12) + .55 * step(noise(P3, 1.35, 2, 77), .24, .60), 0, 1); rs = np.random.default_rng(seed + 1)
    for j, f, l, bend in ((2, .35, 17, .5), (6, .30, 13, -.4), (7, .72, 21, .35), (1, .25, 9, .3)) if sd < 0 else ((1, .40, 19, -.45), (4, .62, 14, .4), (7, .25, 8, .2)):            # old tears, healed: a pale line in from the edge, drawn together with small puckers
        a_ = lerp(H.ang[j], H.ang[j + 1], f); t = np.linspace(0, 1, 90); R = np.interp(a_, H.a, H.R); rr = lerp(R + .3, R - l, t); d_, n_ = np.array([math.cos(a_), math.sin(a_)]), np.array([-math.sin(a_), math.cos(a_)]); C = d_ * rr[:, None] + n_ * (bend * 2.2 * np.sin(t * 3.4) + .16 * np.sin(t * 19 + j) + .08 * np.sin(t * 47))[:, None]
        for i in range(89): cv2.line(sc, to(C[i]), to(C[i + 1]), 255, max(1, int(round((.20 * (1 - .75 * t[i]) + .03 * math.sin(i * .9)) / PX))), cv2.LINE_AA, 3)
        for i in range(4, 80, 6): e = rs.uniform(.18, .42) * (1 - .6 * t[i]); q = C[i] + d_ * rs.uniform(-.15, .15); cv2.line(sc, to(q - n_ * e + d_ * rs.uniform(-.1, .1)), to(q + n_ * e), 150, 2, cv2.LINE_AA, 3)
    sc = cv2.GaussianBlur(sc.astype(np.float32) / 255, (0, 0), 1.2); vein = vein * (1 - .8 * np.clip(cv2.GaussianBlur(sc, (0, 0), 3) * 2.5, 0, 1)); print(f"{'right' if sd > 0 else 'left'} fan: {len(P)} vessel points, {len(links)} links", flush=True); return np.dstack([up(mot), np.clip(up(thick) + .5 * sc, 0, 1), vein, np.clip(sc, 0, 1)])[::-1]
if __name__ == "__main__":
    a = dict(body="near"); a.update(x.split("=", 1) for x in sys.argv[1:]); t0 = time.time(); q = np.load(ROOT / "giant" / "cache" / f"body_{a['body']}.npz", allow_pickle=True); z = {k: q[k] for k in q.files if k.startswith("ear")}
    with mp.Pool(2) as p: L, R = p.map(picture, [(z, -1), (z, 1)])
    im = (np.clip(np.concatenate([L, R], 1), 0, 1) * 255 + .5).astype(np.uint8); (HERE / "cache").mkdir(exist_ok=True); cv2.imwrite(str(HERE / "cache" / "ear_vessels.png"), im, [cv2.IMWRITE_PNG_COMPRESSION, 3]); cv2.imwrite(str(ROOT / "look" / "design" / "hide_vessels.jpg"), cv2.resize(im[..., 2], None, fx=.35, fy=.35, interpolation=cv2.INTER_AREA)); print(im.shape, f"{time.time() - t0:.0f} s")
