"""The thin skin of clay on the ledge around the gap, and the dark bed it has broken away from. System Python, on the farm.
The clay lies two to four centimetres thick on the rock and goes in plates: big ones along its own cracks (the plates of land/shape.py clay()), hand-sized ones and crumbs. Where it has gone the rock is bare, lower than the clay, with dust in its hollows and a few loose plates on it.
  make()            everything on one grid of four millimetres (kept in out/walk/crust.npz): z, the looks, how much clay
  pick(k, x, y)     any of it at any place
  patch()           the mesh of the ledge's top, part "skin" of walk/gap.py"""
import math, pathlib, sys
import numpy as np, cv2
import skins as K, route as R, carve as C
from skins import S, M, N, fbm, smooth, mix, BONE
BOX = (-2.70, 4.70, 4.60, 9.95); DX = .004; SIDE = .75                                               # x from, to, y from, to; over this many metres at both ends our border becomes the lead's own again
FILE = K.ROOT / "out" / "walk" / "crust.npz"; _c = {}
def cells(x, y):
    """The clay's own plates of half a metre and 15 cm (the same numbers as in S.clay), and crumbs of 5 cm: middle x, y, number, distance to the crack."""
    a = N.blocks2(x + .10 * fbm(x, y, .55, 4, 195), y + .10 * fbm(x + 7, y, .55, 4, 196), .50, 194, .95, .4, .85); b = N.blocks2(x + .030 * fbm(x, y, .13, 3, 198), y + .030 * fbm(x, y + 3, .13, 3, 201), .15, 197, .95, .1, .9); c = N.blocks2(x + .010 * fbm(x, y, .05, 3, 1202), y + .010 * fbm(x, y + 3, .05, 3, 1203), .050, 1204, .95, .2, .85); return a, b, c
def loose(r, zr, Dr, x, y, ok, n=26):
    """Plates that have come off and lie on the rock: outline, turned any way, a little tilted, thicker than their curled rim. Returns their top (or -9) and which one."""
    top, idn, taken = np.full(zr.shape, -9.0), np.zeros(zr.shape, "i2"), np.zeros(zr.shape, "u1"); w = (ok & (Dr > .035) & (Dr < .70)) * np.exp(-Dr / .13); c = np.cumsum(w.ravel()); k = 0
    for q in np.searchsorted(c, r.random(n * 6) * c[-1]):
        j, i = divmod(int(q), zr.shape[1]); size = float(np.clip(.055 * math.exp(r.exponential(.70)), .05, .25)); h = int(size * 1.25 / DX) + 2; b = np.s_[max(0, j - h):j + h + 1, max(0, i - h):i + h + 1]
        if k >= n or taken[b][h // 4:-h // 4 or None, h // 4:-h // 4 or None].any() or not ok[b].all(): continue
        X, Y = x[b] - x[j, i], y[b] - y[j, i]; m = int(r.integers(4, 7)); a = (np.arange(m) + r.uniform(-.42, .42, m)) / m * 2 * math.pi + r.uniform(0, 6.28); reach = size * r.uniform(.34, .92, m); rough = .012 * fbm(x[b], y[b], .05, 4, 1210 + k, .6) + .0025 * fbm(x[b], y[b], .010, 2, 1211 + k)
        e = np.max([X * math.cos(g) + Y * math.sin(g) - d for g, d in zip(a, reach)], 0) + rough                          # negative inside
        inside = e < 0
        if inside.sum() < 60: continue
        gx, gy = r.normal(0, .055, 2); thick = r.uniform(.016, .027); z = float(np.percentile(zr[b][inside], 85)) + thick + gx * X + gy * Y + .006 * np.exp(e / .018) - .007 * np.exp(e / .004) + .0022 * fbm(x[b], y[b], .035, 4, 1212 + k); k += 1; top[b] = np.where(inside, z, top[b]); idn[b] = np.where(inside, k, idn[b]); taken[b] |= cv2.dilate(inside.astype("u1"), np.ones((7, 7), "u1"))
    return top, idn, k
def make():
    import gap as G
    x, y = np.meshgrid(np.arange(BOX[0], BOX[1], DX), np.arange(BOX[2], BOX[3], DX)); s = S.ledge(x, y); nt = G.notch(x, y, s); near = cv2.distanceTransform((nt < 0).astype("u1"), cv2.DIST_L2, 5) * DX; at = lambda A, u, v: S._pick(np.asarray(A, "f4"), u, v, x[0, 0], y[0, 0], DX, cv2.INTER_LINEAR).astype(float); flags = R.GAP; R.GAP = False
    b0, up0, chip0, _ = S.lip_rock(x, y, s, True); q = smooth((x - BOX[0] - .12) / SIDE) * smooth((BOX[1] - .12 - x) / SIDE); w0 = .95 + .75 * fbm(x, y, 3.4, 4, 173)
    # how far the clay has gone back: from the brink of the ledge, and from the broken edge of the gap
    f1, f2, f3 = fbm(x, y, 1.5, 4, 1221), fbm(x, y, .50, 4, 1222), fbm(x, y, 3.0, 3, 1223); w = mix1(w0, .62 + .62 * f3 + .42 * f1 + .16 * f2, q); wn = .42 + .40 * f1 + .30 * f3 + .16 * f2; beta = np.maximum(w - s, np.where(nt < 0, wn - near, .6)).astype("f4")
    a, b, c = cells(x, y); r = lambda v, k: ((v[..., 2] * k) % 1) - .5; m = .46 * at(beta, a[..., 0], a[..., 1]) + .39 * at(beta, b[..., 0], b[..., 1]) + .15 * at(beta, c[..., 0], c[..., 1]) + .26 * r(a, 7.7) + .15 * r(b, 5.3) + .045 * r(c, 3.1); clay_ = (m < 0).astype("u1")
    for v, small in ((1, .0035), (0, .0060)):                                                                           # no lonely crumbs, no pinholes
        n, lab, st, _ = cv2.connectedComponentsWithStats((clay_ == v).astype("u1"), connectivity=4); clay_[(st[:, 4] * DX * DX < small)[lab] & (lab > 0)] = 1 - v
    Dc, Dr = cv2.distanceTransform(clay_, cv2.DIST_L2, 5) * DX, cv2.distanceTransform(1 - clay_, cv2.DIST_L2, 5) * DX; on = clay_ > 0; base = S.ledge_top(x, y, np.maximum(s, 0)) - (b0 * up0 + (1 - b0) * S.clay(x, y)[0]); cl = S.clay(x, y)[0]
    # the clay breaks with a rough edge, a little curled up, its brow crumbled
    zc = cl + .009 * np.exp(-Dc / .045) * (.55 + .9 * f2 + .5 * r(b, 9.1)) - (.010 + .008 * fbm(x, y, .02, 3, 1224)) * np.exp(-Dc / .0050) - .0035 * np.exp(-((Dc - .016) / .006) ** 2) * smooth((fbm(x, y, .06, 3, 1225) - .05) / .15)
    thick = .026 + .012 * f1 + .006 * f2; low = -thick + (.15 * smooth((Dr - .10) / .75)); rk = np.minimum(up0 * .85 - .010, low) + .0022 * fbm(x, y, .03, 4, 1226, .6)
    zr = rk; wide = cv2.GaussianBlur(zr.astype("f4"), (0, 0), .045 / DX).astype(float); fill = wide - .0035 + .003 * fbm(x, y, .05, 3, 1227); much = np.clip(np.exp(-Dr / .32) * 1.15 + .42 * smooth((f2 + .5 * f1 - .02) / .25), 0, 1); reach_ = .004 + .034 * smooth((fbm(x, y, .16, 4, 1230) + .10) / .42); foot = -thick - .002 + .013 * (1 + 1.2 * fbm(x, y, .04, 3, 1228)) * np.exp(-Dr / reach_); fill = np.maximum(np.where(much > .28, fill, -9), np.where(Dr < 2.2 * reach_, foot, -9)); dust = smooth((fill - zr + .001) / .005); zr = np.maximum(zr, fill)
    lz, idn, n = loose(np.random.default_rng(31), zr, Dr, x, y, (~on) & (nt < -.10) & (s > .16) & (x > BOX[0] + .9) & (x < BOX[1] - .9)); lay = idn > 0; zr = np.where(lay, lz, zr); z = np.where(on, zc, zr)
    bare = np.where(on | lay, 0.0, 1 - .93 * dust); e = smooth(np.minimum(np.minimum((x - BOX[0]) / .12, (BOX[1] - x) / .12), 1)); bare = mix1(b0, bare, e); rel = mix1(b0 * up0 + (1 - b0) * cl, z, e); chip = chip0 * np.where(on | lay, 0, 1)
    keep_, lead, high = M.save, S.lip_rock, S.height; got = {}; S.height = lambda u, v, detail=False, loose=True, back=None: high(u, v, detail, loose, None); M.save = lambda name, px, P_, c_, fr, w_, **k: got.update(P=P_, col=c_, frost=fr, wet=w_, **k); S.lip_rock = lambda u, v, s_, more=False: (lambda B, H: (B, H, at(chip, u, v), 0 * B) if more else (B, H))(at(bare, u, v), at(up0, u, v))
    try: M.ground("ledge", x, y, 1.0)
    finally: M.save, S.lip_rock, S.height = keep_, lead, high; R.GAP = flags
    col = got["col"]; fresh = np.exp(-Dc / .004) * on + np.exp(-Dr / .05) * (dust > .3) * .35; g = fbm(x, y, .02, 3, 1229)[..., None]; col = mix(col, np.array([.50, .41, .315]) * (1 + .18 * g), np.clip(fresh, 0, 1) * .55 * q); tone = 1 + .22 * (((idn * .618) % 1) - .5); col = np.where(lay[..., None], np.array([.50, .405, .305]) * (1 + .10 * g) * tone[..., None], col); col = mix(col, np.array([.47, .385, .295]) * (1 + .12 * g), (1 - on) * (1 - lay) * q * .9)
    out = dict(z=(base + rel).astype("f4"), col=col.astype("f4"), frost=(got["frost"] * (1 - .8 * (1 - on) * q)).astype("f4"), wet=got["wet"].astype("f4"), rubble=(got["rubble"] * (1 - .7 * (1 - on) * q)).astype("f4"), bare=bare.astype("f4"), chip=(chip * bare).astype("f4"), clay=clay_, dr=Dr.astype("f4"), s=s.astype("f4"), nt=nt.astype("f4"), at=np.array([x[0, 0], y[0, 0], DX])); _c.clear(); _c.update(out); FILE.parent.mkdir(parents=True, exist_ok=True); K.keep.savez(FILE, **out)
    print(f"  crust: {x.shape}, clay on {100 * on[(s > 0) & (nt < 0)].mean():.0f} % of the ledge's top here, {n} loose plates, step at the border {1000 * np.median((base + zc)[on & (Dc < .012) & (Dc > .008)]) - 1000 * np.median((base + rk)[(~on) & (Dr < .012)]):.0f} mm", flush=True); return out
def mix1(a, b, t): return a * (1 - t) + b * t
def got(): return _c if _c else make()
def pick(k, x, y):
    d = got(); x0, y0, dx = d["at"]; f = lambda A: S._pick(A, x, y, x0, y0, dx, cv2.INTER_LINEAR).astype(float); return np.stack([f(d[k][..., i]) for i in range(3)], -1) if d[k].ndim == 3 else f(d[k].astype("f4"))
def within(x, y, e=0.0): return (x > BOX[0] + e) & (x < BOX[1] - e) & (y > BOX[2] + e) & (y < BOX[3] - e)
def patch(xband):
    """The top as a mesh: up to three centimetres over the strip that walk/gap.py makes along the broken edge and the brink."""
    d = got(); s, nt = d["s"], d["nt"]; near = cv2.distanceTransform((nt < 0).astype("u1"), cv2.DIST_L2, 5) * DX; h, w = s.shape; x, y = np.meshgrid(d["at"][0] + np.arange(w) * DX, d["at"][1] + np.arange(h) * DX); mid = (x > xband[0] + .02) & (x < xband[1] - .02); ok = np.where(mid, s > .11, s > .20) & (nt < 0) & (near > .07) & (s < 2.75)
    i = np.arange(h * w, dtype="i4").reshape(h, w); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]]; P, q, u = C.only(np.stack([x, y, d["z"]], -1).reshape(-1, 3), q, np.ones(len(q), bool)); f = lambda k: d[k].reshape(h * w, *d[k].shape[2:])[u].astype(float); one = np.ones(len(P))
    return {"skin": dict(co=P, face=q, col=np.clip(f("col"), .01, .85), frost=f("frost").clip(0, 1), wet=f("wet").clip(0, 1), rubble=f("rubble").clip(0, 1), bare=f("bare").clip(0, 1), chip=f("chip").clip(0, 1), own=one)}
def covered(x, y, xband):
    """Where the lead's own ledge goes away for it."""
    s, nt = pick("s", x, y), pick("nt", x, y); mid = (x > xband[0] + .05) & (x < xband[1] - .05); return within(x, y, .06) & np.where(mid, s > .02, s > .24) & (s < 2.68)
if __name__ == "__main__":
    d = make(); im = np.where(d["clay"][..., None] > 0, d["col"] * 1.6, .12 + 0 * d["col"]); im = im * (1 - .8 * d["bare"][..., None]) ; gy, gx = np.gradient(d["z"], DX); im = im * np.clip(.55 + 1.1 * (gx * .35 + gy * .75) + .35, .15, 1.9)[..., None]; im[(d["s"] < 0) | (d["nt"] > 0)] = (.05, .08, .2); cv2.imwrite(str(K.ROOT / "look" / "walk" / "crust_top.jpg"), (np.clip(im, 0, 1)[::-1, :, ::-1] ** .6 * 255).astype("u1"))
