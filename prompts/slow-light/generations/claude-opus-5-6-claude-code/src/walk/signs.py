"""Small signs that the mirror under our face is water: dry husks, a split stalk and a loose drift of seeds that float beside the mirrored face, each in its own dent, and fine dust in soft streaks near the stones.
System Python, on the farm:  python walk/signs.py          writes tex/walk_signs.npz (the things) and puts dents and dust into tex/walk_film_close.png (its clean version stays in out/walk/film_close_base.png).
Nothing may lie over face or ears from 23.3 s on: out/walk/mirrored.npz (walk/mirrored.py) says where the eye finds them; build() checks it and prints the smallest distance."""
import math, pathlib, shutil, sys
import numpy as np, cv2
import skins as K
from skins import N, fbm, smooth
sys.path += [str(K.ROOT / "take"), str(K.ROOT / "src")]
W = -6.5; X0, Y0, DX = 2.30, 29.40, .0008                                                            # the finest of the three pictures over the water: corner and size of a point (skins.film)
SUN = np.array([-.366, -.785, .5])
def grid_faces(n, m, ring=False): i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 1); return (np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1) if ring else np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)).reshape(-1, 4)
def tube(P, R, n=12):
    """A stalk along points P with half widths R."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, [0, 0, 1.0]); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(A, T); a = np.arange(n) / n * 2 * math.pi; V = P[:, None] + R[:, None, None] * (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]); return V.reshape(-1, 3), grid_faces(len(P), n, True)
def husk(r, L, wide, up=.0016, bow=.10, tint=(.215, .138, .080)):
    """A dry husk like a flat little boat: closed, pointed at one end, the rim curled in a little, a rib down its middle, fine lines along it."""
    n, m = 150, 61; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m), indexing="ij"); s = r.uniform(0, 90); w = wide * np.clip(1 - np.abs(u) ** 2.1, 0, 1) ** .80 * (1 - .20 * u) * (1 + .05 * fbm(u * 2 + s, np.sign(v), 1.0, 3, 5)) + .00035; av = np.abs(v); lip = smooth((av - .84) / .16)
    y = np.sign(v) * w * (av - .13 * lip) + bow * L * (1 - u ** 2); f, g, li = fbm(u * 3 + s, v * 2, 1.0, 4, 11), fbm(u * 16 + s, v * 9, 1.0, 4, 12), fbm(u * 1.6 + s, v * 15, 1.0, 4, 13)
    rib = np.exp(-(v / (.055 + .02 * u)) ** 2) * smooth((1 - np.abs(u)) / .06); side = np.where(v < 0, r.uniform(.75, 1.0), r.uniform(1.0, 1.35)); z = up * side * av ** 2.6 * (1 - .5 * u ** 4) + .75 * up * np.abs(u) ** 5 - .10 * up * lip + .00042 * rib + .00010 * li + .00025 * f * (.3 + av)
    c = np.array(tint) * (1 + .38 * li + .28 * f + .16 * g)[..., None]; c = K.mix(c, np.array(tint) * 1.75, .75 * rib); c = K.mix(c, np.array(tint) * .34, .75 * smooth((av - .80) / .16)); c = K.mix(c, np.array(tint) * .30, .8 * smooth((fbm(u * 4 + s, v * 3, 1.0, 4, 17) - .24) / .09)); c = K.mix(c, np.array(tint) * .42, smooth((np.abs(u) - .90) / .08) * .7)
    return np.stack([L * u, y, z], -1).reshape(-1, 3), grid_faces(n, m), c.reshape(-1, 3), np.full(u.size, .22)
def grain(r, a, long, c):
    """A seed: long, a little flat, one end pointed, with fine ribs and a pale scar at its blunt end."""
    t, p = np.meshgrid(np.linspace(.04, math.pi - .04, 22), np.arange(26) / 26 * 2 * math.pi, indexing="ij"); d = np.stack([np.cos(t), np.sin(t) * np.cos(p), np.sin(t) * np.sin(p)], -1); w = 1 + .05 * np.sin(p * 7) * np.sin(t) + .10 * fbm(d[..., 0] * 2 + r.uniform(0, 50), d[..., 1] * 2 + d[..., 2], 1.0, 3, 21); taper = 1 - .30 * smooth((d[..., 0] + .1) / 1.1); V = d * w[..., None] * np.stack([np.full(t.shape, a * long), a * taper, a * .72 * taper], -1)
    col = np.array(c) * (1 + .28 * np.sin(p * 7) + .3 * fbm(d[..., 0] * 5, d[..., 1] * 5 + 9, 1.0, 3, 22))[..., None]; col = K.mix(col, np.array(c) * 1.9, .7 * smooth((-.86 - d[..., 0]) / .08)); return V.reshape(-1, 3), grid_faces(22, 26, True), np.clip(col, .008, .5).reshape(-1, 3), np.zeros(t.size)
DRIFT = [(3.352, 30.806), (3.400, 30.792), (3.442, 30.754), (3.462, 30.700)]                          # the line along which the seeds have gathered
def things():
    """name, points around (0, 0, 0) with z up, squares, colours, how thin; place on the water, turn (degrees), width of the dent (metres), its steepest lean, how far the thing sinks in."""
    r = np.random.default_rng(23); o = []
    def add(name, m, at, turn, dent, steep, sink): g = math.radians(turn); c, s = math.cos(g), math.sin(g); V = np.asarray(m[0], float); V = np.stack([V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c, V[:, 2] - V[:, 2].min() - sink], -1); o.append((name, V + [at[0], at[1], 0], np.asarray(m[1], "i4"), m[2], m[3], np.array(at), dent, steep))
    add("husk 1", husk(r, .0145, .0054), (2.9500, 30.5750), 57, .0075, .62, -.0001)                                     # lower left at 24.0 s
    add("husk 2", husk(r, .0110, .0040, .0013, -.12, (.180, .108, .060)), (3.0020, 30.7960), 158, .0068, .62, -.0001)    # upper left
    add("husk 3", husk(r, .0150, .0050, .0017, .14, (.250, .170, .102)), (3.5700, 30.8050), 21, .0075, .62, -.0001)      # further out: in the picture until 23.9 s
    n = 40; t = np.linspace(-1, 1, n); P = np.stack([t * .0185, .0016 * np.sin(1.7 * t + .4), .0011 * t ** 2 + .0002 * np.sin(5 * t)], -1); R = .00062 * (1 - .22 * (t + 1) / 2) * (1 + .40 * np.exp(-((t + .30) / .035) ** 2) + .35 * np.exp(-((t - .52) / .03) ** 2)); V, F = tube(P, R); k = np.repeat(t, 12); c = K.mix(np.tile([.40, .30, .175], (len(V), 1)), np.array([.15, .088, .052]), np.clip(np.exp(-((k + .30) / .05) ** 2) + np.exp(-((k - .52) / .045) ** 2) + (np.abs(k) > .955), 0, 1) * .8); add("stalk", (V, F, c, np.zeros(len(V))), (3.449, 30.655), 63, .0050, .60, .0004)          # right
    C = np.array(DRIFT); q = np.linspace(0, 1, 200)[:, None]; B = (1 - q) ** 3 * C[0] + 3 * q * (1 - q) ** 2 * C[1] + 3 * q * q * (1 - q) * C[2] + q ** 3 * C[3]; got = []; tones = ((.115, .068, .038), (.165, .098, .055), (.085, .052, .032), (.215, .142, .082), (.135, .082, .047))
    for _ in range(4000):
        if len(got) >= 21: break
        s = float(np.clip(r.choice([r.normal(.60, .10), r.normal(.33, .06), r.uniform(0, 1)], p=[.50, .30, .20]), 0, 1)); w = .0062 + .0075 * abs(s - .5) * 2; p = B[int(s * 199)] + r.normal(0, w, 2); a, long = r.uniform(.00080, .00112), r.uniform(1.75, 2.25)
        if all(np.hypot(*(p - g)) > .92 * (a * long * .75 + h) for g, h in got) and np.hypot(*(p - [3.449, 30.655])) > .026: got.append((p, a * long * .75)); add(f"seed {len(got):02d}", grain(r, a, long, tones[int(r.integers(5))]), p, r.normal(-35, 55), .0042, .56, .45 * a)
    return o
def glint(at, t):
    """Lean of the water at which the eye would find the sun itself in it: no dent may get there, it would blaze."""
    import plan
    v = np.array(plan.eye(t)[0], float) - [at[0], at[1], W]; h = v / np.linalg.norm(v) + SUN / np.linalg.norm(SUN); return math.hypot(h[0], h[1]) / h[2]
def face():
    """Distance (metres) of every millimetre of water from the mirrored face and ears, 23.3 to 24.2 s together."""
    z = np.load(K.ROOT / "out" / "walk" / "mirrored.npz"); x0, y0, s = 2.6, 30.35, 1000.0; U = np.zeros((700, 1200), "u1"); [[cv2.fillConvexPoly(U, np.round((a - [x0, y0]) * s * 16).astype("i4"), 1, shift=4) for a in z[str(round(float(t), 2))]] for t in np.arange(23.3, 24.21, .1)]; return cv2.distanceTransform(1 - U, cv2.DIST_L2, 5) / s, x0, y0, s
def clear_of_face(o):
    """Smallest distance (metres) between a thing and the mirrored face or ears, from 23.3 to 24.2 s."""
    f = K.ROOT / "out" / "walk" / "mirrored.npz"
    if not f.exists(): return None
    D, x0, y0, s = face(); return min((float(D[np.clip(((q[1][:, 1] - y0) * s).astype(int), 0, 699), np.clip(((q[1][:, 0] - x0) * s).astype(int), 0, 1199)].min()), q[0]) for q in o)
STREAKS = [((2.70, 30.640), (2.84, 30.605), (3.030, 30.500), .020, .10), ((3.69, 30.665), (3.55, 30.565), (3.370, 30.500), .020, .10), ((2.68, 30.900), (2.80, 30.905), (2.955, 30.835), .015, .07)]          # soft curved streaks of dust that begin at the stones: three points of the curve, half width, share of the water they cover
def dust(x, y):
    """How much of the water the dust covers: thick along the streaks, nothing between them."""
    o = np.zeros(x.shape)
    for i, (a, b, c, wide, cover) in enumerate(STREAKS):
        t = np.linspace(0, 1, 160)[:, None]; P = (1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(b) + t * t * np.array(c); d, at = np.full(x.shape, 9.0, "f4"), np.zeros(x.shape, "f4")
        for k in range(0, 160, 3): q = np.hypot(x - P[k, 0], y - P[k, 1]); m = q < d; d[m] = q[m]; at[m] = t[k, 0]
        lump = smooth((fbm(x, y, .030, 4, 51 + i, .6) + .16) / .34); thread = smooth((fbm(x + 3 * i, y, .007, 3, 61 + i) + .18) / .28); w = wide * (.55 + .45 * smooth(at / .25)) * (1 + .35 * fbm(x, y, .08, 3, 71 + i)); o = np.maximum(o, cover * 1.6 * np.exp(-(d / w) ** 2) * (.12 + .88 * lump) * (.15 + .85 * thread) * smooth((1.02 - at) / .16) * (d < 2.2 * w))
    return o
DUST = (2.62, 30.29, 1.16, .76, .0004)                                                               # its own picture: corner, size, size of a point (metres). mats.water knows these numbers
def specks(places):
    """tex/walk_dust.png: the grains, each less than half a millimetre."""
    x0, y0, w, h, dx = DUST; y, x = np.meshgrid(y0 + (np.arange(round(h / dx)) + .5) * dx, x0 + (np.arange(round(w / dx)) + .5) * dx, indexing="ij"); f, a, b, s = face(); far = cv2.remap(f.astype("f4"), ((x - a) * s).astype("f4"), ((y - b) * s).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); free = smooth((far - .003) / .008)
    for p in places: free = free * smooth((np.hypot(x - p[0], y - p[1]) - .8 * p[2]) / .004)
    r = np.random.default_rng(5); want = dust(x, y) * free; hit = (r.random(x.shape) < want * 1.15) * r.uniform(.35, 1.0, x.shape); g = K.ROOT / "tex" / "new_walk_dust.png"; cv2.imwrite(str(g), (hit[::-1] * 255 + .5).astype("u1")); g.replace(K.ROOT / "tex" / "walk_dust.png"); return hit, float(np.percentile(want[want > .02], 90))
def build(new=False):
    base, f = K.ROOT / "out" / "walk" / "film_close_base.png", K.ROOT / "tex" / "walk_film_close.png"
    if new or not base.exists(): shutil.copy(f, base)
    I = cv2.imread(str(base), cv2.IMREAD_UNCHANGED)[::-1, :, ::-1].astype("f8") / 65535; h, w = I.shape[:2]; o = things(); out = {}; s = 8; places = []
    for name, V, F, c, thin, at, dent, steep in o:
        steep = min(steep, min(glint(at, t) for t in np.arange(23.3, 24.21, .1)) - .08); x0, y0 = V[:, :2].min(0) - .012; x1, y1 = V[:, :2].max(0) + .012; i0, j0 = int((x0 - X0) / DX), int((y0 - Y0) / DX); ni, nj = int((x1 - x0) / DX) + 1, int((y1 - y0) / DX) + 1; m = np.zeros((nj * s, ni * s), "u1"); q = ((V[F][:, :, :2] - [X0 + i0 * DX, Y0 + j0 * DX]) / DX * s - .5); [cv2.fillConvexPoly(m, np.round(p * 16).astype("i4"), 1, shift=4) for p in q]
        d = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) * DX / s; H = cv2.GaussianBlur((-steep * dent / 1.9 * np.clip(1 - d / dent, 0, 1) ** 1.9).astype("f4"), (0, 0), 3.0); gy, gx = np.gradient(H, DX / s); ey, ex = np.gradient(cv2.GaussianBlur(d.astype("f4"), (0, 0), 4.0)); n = np.maximum(np.hypot(ex, ey), 1e-9); lit = np.clip((-ex * SUN[0] - ey * SUN[1]) / n / math.hypot(SUN[0], SUN[1]), 0, 1); line = .9 * lit * np.exp(-((d - .0005) / .00050) ** 2) * (m < 1); cut = np.s_[j0:j0 + nj, i0:i0 + ni]; less = lambda A: cv2.resize(A.astype("f4"), (ni, nj), interpolation=cv2.INTER_AREA)
        I[cut][..., 1] -= less(gx); I[cut][..., 2] -= less(gy); I[cut][..., 0] = np.maximum(I[cut][..., 0], less(line)); out |= {f"{name}/co": (V + [0, 0, W]).astype("f4"), f"{name}/face": F, f"{name}/col": np.clip(c, 0, 1).astype("f4"), f"{name}/thin": thin.astype("f4")}; places.append((*at, np.hypot(*(V[:, :2] - at).T).max()))
        if name[:4] != "seed" or name[-2:] == "01": print(f"  {name}: {len(V)} points, {np.ptp(V[:, 0]) * 1000:.0f} x {np.ptp(V[:, 1]) * 1000:.0f} x {np.ptp(V[:, 2]) * 1000:.1f} mm, steepest {np.hypot(gx, gy).max():.2f}, the sun would show at {min(glint(at, t) for t in np.arange(23.3, 24.21, .1)):.2f}")
    grey, cover = specks(np.array(places)); g = K.ROOT / "tex" / "new_walk_film_close.png"; cv2.imwrite(str(g), (np.clip(I, 0, 1)[::-1, :, ::-1] * 65535 + .5).astype("u2")); g.replace(f); out["places"] = np.array(places, "f4"); K.keep.savez(K.ROOT / "tex" / "walk_signs.npz", **out)
    print(f"signs: {len(o)} things, {sum(len(q[1]) for q in o)} points, smallest distance to face and ears: {clear_of_face(o)}; dust covers {100 * cover:.1f} % in the middle of the streaks")
if __name__ == "__main__": build("--new" in sys.argv)
