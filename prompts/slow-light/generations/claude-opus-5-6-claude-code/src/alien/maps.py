"""Pictures the shaders read: the blood vessels, thickness and mottling of the ear skin, and the irises. Written to alien/cache/, packed into the library by build.py.
    python alien/maps.py [ears|iris]"""
from kit import *
from head import Halo
import cv2, sys
from scipy.spatial import cKDTree
PX = .03; A0, Z0, WA, WZ = -13., -44., 60., 94.                                    # ear maps: centimetres from the ear opening, x away from the head, z up
def grown(H, seed):
    """A tree of vessels that grows from the ear root into the skin until every spot is reached. Returns points, parent of each, width (cm), and extra thin links between tips."""
    rng = np.random.default_rng(seed); q = rng.uniform((A0, Z0), (A0 + WA, Z0 + WZ), (52000, 2)); r = np.hypot(*q.T); q = q[(r > 4.5) & (r < 52)]; q = q[(H.inside(q[:, 0], q[:, 1]) < -.35) & (q[:, 0] > -11.2)]
    P, par = [], []; a = H.ang[H.aP]; R = H.R[H.aP]
    for j in range(H.n):                                                             # two vessels run along every ray, one on either side
        for o in (-1, 1):
            if rng.random() < .14: continue
            L = R[j] * rng.uniform(.38, .72); t = np.arange(3.6, L, .32); off = o * (.42 + .012 * t) + .16 * np.sin(t * rng.uniform(.5, .9) + rng.uniform(0, 6)) + .07 * np.sin(t * 2.1 + rng.uniform(0, 6)); d = A(math.cos(a[j]), math.sin(a[j])); n = A(-d[1], d[0]); C = t[:, None] * d + off[:, None] * n
            for i, c in enumerate(C): par.append(-1 if i == 0 else len(P) - 1); P.append(c)
    P = np.array(P); par = np.array(par); step = .30
    for turn in range(1500):
        d, i = cKDTree(P).query(q); q, i, d = q[d > .62], i[d > .62], d[d > .62]
        if len(q) == 0: break
        m = d < 7; i, v = i[m], unit(q[m] - P[i[m]]); S = np.stack([np.bincount(i, v[:, k], len(P)) for k in (0, 1)], 1); cnt = np.bincount(i, minlength=len(P)); g = np.where(cnt > 0)[0]
        if len(g) == 0: break
        young = np.bincount(par[par >= 0], minlength=len(P))[g] == 0; g = g[rng.random(len(g)) < np.where(young, .85, .045)]                          # tips keep growing, new side branches are rare: no combs
        if len(g) == 0: continue
        D = unit(S[g] / cnt[g, None] + .62 * unit(P[g]) + rng.normal(0, .26, (len(g), 2))); new = P[g] + D * step; ok = cKDTree(P).query(new)[0] > .16
        if not ok.any(): q = q[rng.random(len(q)) < .7]; continue
        P = np.concatenate([P, new[ok]]); par = np.concatenate([par, g[ok]])
    n = len(P); w3 = np.zeros(n); kids = np.bincount(par[par >= 0], minlength=n); w3[kids == 0] = 1
    for i in range(n - 1, -1, -1):
        if par[i] >= 0: w3[par[i]] += w3[i]
    W = np.minimum(.040 * w3 ** .43, .36); child = np.full(n, -1); child[par[par >= 0]] = np.where(par >= 0)[0]
    mid = (kids == 1) & (par >= 0)
    for _ in range(5): Q = P.copy(); Q[mid] = .5 * P[mid] + .25 * (P[par[mid]] + P[child[mid]]); P = Q
    tips = np.where(kids == 0)[0]; t = cKDTree(P); links = []
    for i in tips[rng.random(len(tips)) < .55]:
        for d, j in zip(*t.query(P[i], 14)):
            if .5 < d < 1.3 and np.dot(P[j] - P[i], P[i] - P[par[i]]) > 0: links.append((i, j)); break
    return P, par, W, np.array(links).reshape(-1, 2)
def ear(H):
    seed = 31 if H.side > 0 else 47; P, par, W, links = grown(H, seed); w, h = int(WA / PX), int(WZ / PX); k = 2; big, small = np.zeros((h * k, w * k), np.uint8), np.zeros((h * k, w * k), np.uint8); to = lambda p: tuple(np.round((p - A(A0, Z0)) / PX * k * 8).astype(int).tolist())
    for i in np.argsort(W):
        if par[i] >= 0: c = big if W[i] > .10 else small; cv2.line(c, to(P[i]), to(P[par[i]]), 255, max(1, int(round(W[i] / PX * k))), cv2.LINE_AA, 3)
    for i, j in links: m = (P[i] + P[j]) / 2 + (P[i] - P[j])[::-1] * A(1, -1) * .12; cv2.line(small, to(P[i]), to(m), 210, 1, cv2.LINE_AA, 3); cv2.line(small, to(m), to(P[j]), 210, 1, cv2.LINE_AA, 3)
    f = lambda c: cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; b, s = f(big), f(small); b = np.maximum(cv2.GaussianBlur(b, (0, 0), 1.5), .55 * cv2.GaussianBlur(b, (0, 0), 4.5)); s = cv2.GaussianBlur(s, (0, 0), .75); vein = np.clip(np.maximum(b * 1.05, s * .72), 0, 1)
    u, v = np.meshgrid((np.arange(w // 2) + .5) * PX * 2 + A0, (np.arange(h // 2) + .5) * PX * 2 + Z0); x, z = u.ravel(), v.ravel(); r, th = np.hypot(x, z), np.arctan2(z, x); _, _, _, _, front, back = H.skin(x, z, r, th); T = front + back; ur = H.ray_u(th); i = np.clip(np.round(ur).astype(int), 0, H.n - 1); a = H.ang[H.aP]; Rr = np.interp(ur, np.arange(H.n), H.R[H.aP]); q = r / Rr
    for o in (-1, 1): sp = o * .085 * np.clip(q - .60, 0, 1) / .4 * (1 + .25 * np.sin(i * 2.3)); T += .26 * np.exp(-((th - a[i] - sp) * r / .20) ** 2) * smooth(.60, .68, q) * smooth(1.0, .86, q)                      # towards the edge every ray splits in two
    P3 = np.stack([x, z, np.full(len(x), H.side * 9.)], 1); T *= 1 + .16 * fbm(P3, .22, 5, 3); mot = np.clip(.5 + .42 * fbm(P3, .16, 7, 4) + .20 * fbm(P3, .9, 12, 3), 0, 1); fr = noise(P3, 1.35, 77); mot = np.clip(mot + .55 * smooth(.62, .74, fr), 0, 1)
    if H.side < 0: d = cKDTree(H.tear).query(np.stack([x, z], 1), distance_upper_bound=4)[0]; T += .16 * np.exp(-(np.minimum(d, 9) / .45) ** 2)      # the old tear has a thick healed edge
    sc = np.zeros((h, w), np.uint8); px = lambda p: tuple(np.round((p - A(A0, Z0)) / PX * 8).astype(int).tolist()); rs = np.random.default_rng(seed + 1)
    for j, f, l, bend in ((2, .35, 15, .5), (4, .30, 11, -.4), (5, .72, 19, .35), (1, .25, 7, .3)) if H.side < 0 else ((1, .40, 17, -.45), (3, .62, 12, .4), (3, .25, 6, .2), (5, .45, 14, .3)):          # old tears, healed: a pale line in from the edge, drawn together with small puckers
        a_ = lerp(H.ang[j], H.ang[j + 1], f); t = np.linspace(0, 1, 90); rr = lerp(H.rim(A(a_))[0] + .3, H.rim(A(a_))[0] - l, t); d_, n_ = A(math.cos(a_), math.sin(a_)), A(-math.sin(a_), math.cos(a_)); C = d_ * rr[:, None] + n_ * (bend * 2.2 * np.sin(t * 3.4) + .16 * np.sin(t * 19 + j) + .08 * np.sin(t * 47))[:, None]
        for i in range(89): cv2.line(sc, px(C[i]), px(C[i + 1]), 255, max(1, int(round((.17 * (1 - .75 * t[i]) + .03 * math.sin(i * .9)) / PX))), cv2.LINE_AA, 3)
        for i in range(4, 80, 6): e = rs.uniform(.18, .42) * (1 - .6 * t[i]); q = C[i] + d_ * rs.uniform(-.15, .15); cv2.line(sc, px(q - n_ * e + d_ * rs.uniform(-.1, .1)), px(q + n_ * e), 150, 2, cv2.LINE_AA, 3)
    sc = cv2.GaussianBlur(sc.astype(np.float32) / 255, (0, 0), 1.3); vein = vein * (1 - .8 * np.clip(cv2.GaussianBlur(sc, (0, 0), 3) * 2.5, 0, 1)); T += .09 * cv2.resize(sc, (w // 2, h // 2), interpolation=cv2.INTER_AREA).ravel()
    up = lambda c: cv2.resize(c.reshape(h // 2, w // 2).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); rgb = np.stack([vein, np.clip(up(T) / 1.2, 0, 1), up(mot)], -1); n = "R" if H.side > 0 else "L"
    cv2.imwrite(str(CACHE / f"ear_{n}.png"), (np.dstack([rgb[..., ::-1], np.clip(sc, 0, 1)])[::-1] * 255 + .5).astype(np.uint8)); print(f"ear {n}: {len(P)} vessel points, widest {W.max() * 10:.1f} mm, {rgb.shape}", flush=True)
def iris(name, seed):
    """Colour and height on a sheet: across = angle round the pupil, up = from the edge of the pupil (0) to the outer ring (1)."""
    rng = np.random.default_rng(seed); W, S = 3072, 640; ph, s = np.meshgrid(np.linspace(0, 2 * np.pi, W, endpoint=False), (np.arange(S) + .5) / S); c, n_ = np.cos(ph), np.sin(ph)
    def ring(f, g, sd, warp=0): p = ph + warp; return noise(np.stack([np.cos(p) * f, np.sin(p) * f, s * g + sd * 3.1], -1).reshape(-1, 3), 1.0, seed * 7 + sd).reshape(S, W)
    wp = .085 * ring(1.6, 1.4, 1) + .035 * ring(6, 3.2, 2) + .012 * ring(17, 6, 3); ridge = lambda x, k: np.clip(1 - np.abs(x) * k, 0, 1)
    edge = .255 + .035 * ring(3.5, .01, 4) + .020 * ring(11, .01, 5); inner = smooth(.03, -.03, s - edge)                                             # the ruff of the iris, a zigzag ring round the pupil
    st = .36 * ridge(ring(7.5, 1.1, 6, wp), 2.6) ** 1.3 + .30 * ridge(ring(16, 1.7, 7, wp), 2.4) ** 1.4 + .22 * ridge(ring(34, 2.6, 8, wp * 1.1), 2.2) + .12 * ridge(ring(70, 5, 9, wp), 2.0); fine = .5 * ridge(ring(30, .9, 10, wp * .6), 2.2) + .5 * ridge(ring(62, 1.6, 11, wp * .6), 2.0); st = lerp(st, .25 + .55 * fine, inner)
    h = st + .34 * np.exp(-((s - edge) / .035) ** 2) * (.6 + .4 * ring(20, .01, 12)); hole = np.zeros_like(h)
    for _ in range(34):                                                              # dark lozenge-shaped gaps between the strands
        a, b, l, wd = rng.uniform(0, 2 * np.pi), rng.uniform(.33, .62), rng.uniform(.06, .15), rng.uniform(.018, .052); da = np.angle(np.exp(1j * (ph + wp - a))); q = np.abs(da / wd) ** 1.25 + np.abs((s - b) / l) ** 1.5; hole = np.maximum(hole, smooth(1.05, .45, q) * rng.uniform(.55, 1))
    for f, g in ((.57, .8), (.69, 1), (.79, .9)): h -= .20 * g * np.exp(-((s - f - .022 * ring(2.2, .01, 13 + int(f * 50))) / .009) ** 2) * smooth(-.15, .35, ring(2.6, .01, 23 + int(f * 50)))          # shallow rings where it folds as it opens
    h -= .55 * hole; tone = np.clip(st * 1.25 - .12 + .22 * ring(2.1, 1.0, 31) + .10 * ring(9, 5, 32), 0, 1); col = lambda *v: np.array(v)[None, None]
    deep, mid, high, gold = col(.050, .017, .008), col(.30, .118, .034), col(.66, .335, .105), col(.80, .52, .22); C = lerp(deep, mid, smooth(.05, .45, tone)[..., None]); C = lerp(C, high, smooth(.42, .86, tone)[..., None]); C = lerp(C, gold, (smooth(.70, 1, tone) * smooth(.62, .30, s) * .7)[..., None])
    sect = smooth(.12, .5, ring(1.1, .4, 41)); C = lerp(C, C * col(.62, .74, 1.0), (sect * .55)[..., None]); C = lerp(C, C * col(.10, .07, .06), (hole * .92)[..., None])                      # one side of the iris greyer than the other
    fr = smooth(.52, .66, ring(8, 5.5, 42)) * smooth(.3, .5, s); C = lerp(C, col(.075, .026, .012), (fr * .7)[..., None])                                                                                  # rust freckles
    C = lerp(C, col(.022, .012, .010), smooth(.80, .985, s + .035 * ring(5, .01, 43) + .02 * ring(20, .01, 44))[..., None]); C = lerp(C, col(.010, .006, .005), smooth(.075, .018, s + .018 * ring(9, .01, 45) + .012 * ring(26, .01, 46))[..., None])                 # dark outer ring, dark soft edge of the pupil
    srgb = np.where(C <= .0031308, C * 12.92, 1.055 * np.clip(C, 0, 1) ** (1 / 2.4) - .055); cv2.imwrite(str(CACHE / f"iris_{name}.png"), (srgb[::-1, :, ::-1] * 255 + .5).astype(np.uint8)); hh = np.clip((h - h.min()) / (h.max() - h.min()), 0, 1); cv2.imwrite(str(CACHE / f"iris_{name}_h.png"), (hh[::-1] * 65535).astype(np.uint16)); np.save(CACHE / f"iris_{name}_h.npy", cv2.resize(hh.astype(np.float32), (1024, 256), interpolation=cv2.INTER_AREA)); print("iris", name, C.shape, flush=True)
if __name__ == "__main__":
    t = time.time(); what = sys.argv[1:] or ["ears", "iris"]
    [ear(Halo(s)) for n, s in (("ear_R", 1), ("ear_L", -1)) if n in what or "ears" in what]
    if "iris" in what: iris("R", 3), iris("L", 8)
    if "ears" in what:
        a, b = (cv2.imread(str(CACHE / f"ear_{n}.png")) for n in "RL"); sh = np.concatenate([cv2.resize(q[..., i], None, fx=.33, fy=.33, interpolation=cv2.INTER_AREA) for q in (a, b) for i in (2, 1)], 1); (ROOT / "look/alien").mkdir(parents=True, exist_ok=True); cv2.imwrite(str(ROOT / "look/alien/_ears.jpg"), sh)
    if "iris" in what: cv2.imwrite(str(ROOT / "look/alien/_iris.jpg"), np.concatenate([cv2.resize(cv2.imread(str(CACHE / f"iris_{n}.png")), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for n in "RL"]))
    print(f"maps {time.time() - t:.0f} s")
