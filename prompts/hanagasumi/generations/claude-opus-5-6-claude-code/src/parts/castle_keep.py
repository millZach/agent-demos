"""The castle: keep, corner turrets, gatehouses, loopholed walls, stone stair flights. Local coordinates are metres from L.C, z is absolute."""
from castle_roof import *
import layout as L

# ---------------------------------------------------------------- stone walls
def ishigaki(acc, A, B, zb, zt, bat=0.0, out=None, stone=.95, res=.16, ext=(0, 0), seed=0, pw=1.7, relief=1.08):
    """Wall of fitted rough stones between plan points A and B (its top edge). zb, zt = bottom and top height, numbers or (at A, at B). bat = how far the foot stands out; ext = 1 where the end is a corner that batters too."""
    A, B = np.asarray(A, float), np.asarray(B, float); Ln = np.linalg.norm(B - A); t = (B - A) / Ln; out = np.array([t[1], -t[0]]) if out is None else np.asarray(out, float); zb, zt = np.broadcast_to(zb, 2).astype(float), np.broadcast_to(zt, 2).astype(float); H = max(np.max(zt - zb), .1); rg = np.random.default_rng(seed)
    nu, nv = max(int(Ln / res), 2) + 1, max(int(H / res), 2) + 1; U, Vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); off = bat * (1 - Vv) ** pw; u = U * Ln + ext[1] * off * U - ext[0] * off * (1 - U); z0, z1 = zb[0] + (zb[1] - zb[0]) * U, zt[0] + (zt[1] - zt[0]) * U; Z = z0 + (z1 - z0) * Vv; v = Z - zb.min()
    ch = stone * .72; cw = stone; nr, nc = int(H / ch) + 6, int((Ln + 2 * bat) / cw) + 6; sd = rg.uniform(-.34, .34, (nr, nc, 2)); sd[..., 0] += (np.arange(nr) % 2 * .5)[:, None]; tn, tl, hi = rg.random((nr, nc)), rg.normal(0, .06, (nr, nc, 2)), rg.uniform(-.05, .07, (nr, nc)); x, y = (u + bat) / cw + 2, v / ch + 2; i, j = np.floor(y).astype(int), np.floor(x).astype(int); d1 = np.full(u.shape, 9.0); d2 = d1.copy(); bi, bj = i.copy(), j.copy()
    for a in (-1, 0, 1):
        for b in (-2, -1, 0, 1):
            p, q = np.clip(i + a, 0, nr - 1), np.clip(j + b, 0, nc - 1); dx, dy = (q + .5 + sd[p, q, 0] - x) * cw, (p + .5 + sd[p, q, 1] - y) * ch * 1.15; d = np.hypot(dx, dy); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1); bi, bj = np.where(m, p, bi), np.where(m, q, bj)
    g = d2 - d1; face = L.ss(.0, .20 * stone, g); cx, cy = (bj + .5 + sd[bi, bj, 0] - x) * cw, (bi + .5 + sd[bi, bj, 1] - y) * ch; r = (face * .13 * stone + (hi[bi, bj] + tl[bi, bj, 0] * cx + tl[bi, bj, 1] * cy) * face * 1.1 - .06 * stone) * relief; o = off + r; P = np.stack([A[0] + t[0] * u + out[0] * o, A[1] + t[1] * u + out[1] * o, Z], -1)
    G = np.stack([u, v, L.ss(.0, .11 * stone, g), tn[bi, bj]], -1); acc.add(P, strip_faces(1, nv, nu), 'ishi', G.reshape(-1, 4), smooth=True)
def cornerstones(acc, c, o1, o2, zb, zt, bat, pw=1.7, seed=0, big=1.0):
    """Long and short dressed blocks laid by turns up a battered corner. c = top corner in plan, o1, o2 = outward directions of the two faces."""
    rg = np.random.default_rng(seed); o1, o2 = np.asarray(o1, float), np.asarray(o2, float); z, i = zb, 0
    while z < zt - .05:
        h = min(rg.uniform(.5, .72) * big, zt - z); m = (z + h / 2 - zb) / (zt - zb); off = bat * (1 - m) ** pw + .05; a, b = (2.1, .95) if i % 2 else (.95, 2.1); a, b = a * big * rg.uniform(.88, 1.1), b * big * rg.uniform(.88, 1.1); p = np.asarray(c, float) + (o1 + o2) * off - o2 * a / 2 - o1 * b / 2; R = np.eye(3); R[:2, 0], R[:2, 1] = o1, o2; acc.boxes([(*p, z + h / 2)], (b, a, h * .97), R[None], 'ashlar', ch=.05 * big); z += h; i += 1
def stonebase(acc, hx, hy, zb, zt, bat, res=.16, stone=.95, seed=0, big=1.0):
    C4 = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]; O = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for k in range(4): ishigaki(acc, C4[k], C4[(k + 1) % 4], zb, zt, bat, O[k], stone, max(res, .4) if VIEW['back'].get(k, 0) == 2 else res, (1, 1), seed + k); cornerstones(acc, C4[(k + 1) % 4], O[k], O[(k + 1) % 4], zb, zt, bat, seed=seed + 20 + k, big=big)
    acc.box(-hx - .1, hx + .1, -hy - .1, hy + .1, zt - .3, zt, 'ashlar')

# ---------------------------------------------------------------- plastered storeys
def storey(acc, hx, hy, z0, z1, win, lod, bands=(), mat='white', litp=.06, seed=0, posts=False):
    """White walls with barred windows. win = [(sides, sill height, list of middles, w, h)]."""
    rg = np.random.default_rng(seed); acc.box(-hx, hx, -hy, hy, z0, z1, mat, tint=.5); HL, HO = (hx, hy, hx, hy), (hy, hx, hy, hx)
    for z in bands: acc.box(-hx - .07, hx + .07, -hy - .07, hy + .07, z - .11, z + .11, mat, ch=.02 if lod == 0 else 0, tint=.6)
    for sides, sill, mids, w, h in win:
        for k in sides:
            for m in mids:
                if abs(m) + w / 2 > HL[k] - .3: continue
                at = AL[k] * m - IN[k] * HO[k] + UP * sill
                if lod < 2: bars(acc, at, AL[k], -IN[k], w, h, back='glow' if rg.random() < litp else 'dark', n=None if lod == 0 else 3)
                else: acc.boxes([at + UP * h / 2], (w, .1, h), frame(AL[k]), 'dark')
    if posts and lod < 2:
        for k in range(4): x = np.linspace(-HL[k] + .12, HL[k] - .12, 4 if HL[k] < 5 else 6); acc.boxes(AL[k] * x[:, None] - IN[k] * (HO[k] + .03) + UP * (z0 + z1) / 2, (.24, .12, z1 - z0), frame(AL[k]), mat, tint=.55)
def eaves_white(R, acc, over, lod):
    R.board(acc, .07, .07, .16, .17, 'white'); R.soffit(acc, over + .1, .34, 'white')
    if lod == 0: R.rafters(acc, .16, over + .1, .40, .15, .15, .34, 'white', segs=4); R.board(acc, over * .55, .50, .2, .2, 'white')
    elif lod == 1: R.rafters(acc, .16, over + .1, .60, .2, .15, .34, 'white', segs=2)
    if lod < 2: R.hiprafters(acc, over, .24, .24, .34, 'white', over=.02)
def shachi(acc, at, face, size=2.0, mat='scales'):
    """Gilded dolphin-fish standing on its chin with its tail in the air. face = +1 or -1: which way along x the head looks (inwards)."""
    K = [(.42, .16), (.30, .20), (.12, .24), (-.05, .34), (-.16, .54), (-.18, .78), (-.10, 1.0), (.02, 1.18), (.08, 1.34)]; c = smooth_curve(K, 26); r = np.interp(np.linspace(0, 1, 26), [0, .06, .16, .30, .45, .65, .85, 1], [.07, .17, .255, .29, .25, .17, .10, .05]); P = np.c_[c[:, 0] * face, 0 * c[:, 0], c[:, 1]] * size + np.asarray(at, float); a = np.linspace(0, 2 * np.pi, 14, endpoint=False); T = unit(np.gradient(P, axis=0)); N = np.cross(np.broadcast_to([0, 1.0, 0], T.shape), T); V = P[:, None] + (np.cos(a)[None, :, None] * np.array([0, 1.0, 0]) * .82 + np.sin(a)[None, :, None] * N[:, None] * 1.08) * (r * size)[:, None, None]; ln = np.linspace(0, 1.75, 26); G = np.empty((26, 14, 3)); G[..., 0] = ln[:, None]; G[..., 1] = a / 6.283 * .9; G[..., 2] = 0; acc.add(V, strip_faces(1, 26, 14, True), mat, G.reshape(-1, 3), .5, True)
    at = np.asarray(at, float); X, Y = np.array([face, 0, 0.0]), np.array([0, 1.0, 0]); S = lambda o: np.array(o) * size
    for sg in (-1, 1): tilt = unit(np.array([0, sg * .55, 1.0])); acc.plate(S([(0, 0), (-.10, .20), (-.30, .46), (-.16, .42), (-.12, .60), (.02, .44), (.10, .66), (.16, .42), (.30, .50), (.22, .22), (.10, .02)]), .035 * size, at + X * .07 * size + UP * 1.30 * size + Y * sg * .02, X, tilt, 'gold'); acc.plate(S([(0, .04), (-.10, .22), (-.30, .30), (-.26, .18), (-.38, .12), (-.24, .04), (-.30, -.06), (-.08, -.08)]), .03 * size, at + X * .02 * size + UP * .34 * size + Y * sg * .19 * size, X * .8 + Y * sg * .6, UP, 'gold'); acc.lathe(at + X * .29 * size + UP * .27 * size + Y * sg * .11 * size, np.array([(.05, 0), (.045, .03), (0, .05)]) * size, 'black', 8, Y * sg); acc.tubes(at + np.array([X * a + UP * b + Y * sg * c for a, b, c in ((.40, .22, .08), (.52, .30, .13), (.56, .42, .15))]) * size, .012 * size, 'gold', 5)
    i = np.arange(4, 23, 2); q = T[i]; n = -N[i] if (N[i][:, 0] * face).mean() > 0 else N[i]; b = P[i] + n * (r[i] * size)[:, None]; acc.beams(b - n * .03, b + n * .13 * size - q * .05 * size, .02 * size, .10 * size, 'gold', up=q); acc.plate(S([(.0, -.02), (.20, -.03), (.23, .05), (.08, .05), (.22, .10), (.16, .17), (0, .15)]), .20 * size, at + X * .34 * size + UP * .12 * size, X, UP, 'gold', bevel=.03 * size)
    acc.boxes([at + UP * .04 * size], (.75 * size, .34 * size, .12 * size), None, 'ridge')

def keep(acc, lod):
    stonebase(acc, 14.35, 12.85, 91.7, 103.0, 2.75, .10 if lod == 0 else .14 if lod == 1 else 1.1, 1.05, 3, 1.15)
    S = [(14.0, 12.5, 103.0), (12.0, 10.5, 110.2), (9.75, 8.25, 117.0), (7.5, 6.0, 123.0), (5.4, 4.1, 128.2)]; over = (2.45, 2.35, 2.25, 2.15); ze = (108.35, 115.0, 121.1, 126.6); pair = lambda c, g=.95: [x for m in c for x in (m - g, m + g)]; rows = [pair([-9.3, -5.6, 5.6, 9.3], .85), pair([-9.6, -5.8, -2.0, 2.0, 5.8, 9.6][::1], .75), pair([-7, 0, 7]), pair([-4.4, 0, 4.4], .8), []]
    kara = ([(0, 0, 4.2, 1.55), (2, 0, 4.2, 1.55)], [], [(1, 0, 3.0, 1.15), (3, 0, 3.0, 1.15)], [(0, 0, 3.0, 1.2), (2, 0, 3.0, 1.2)])
    for i in range(4):
        hx, hy, z0 = S[i]; nx, ny, nz = S[i + 1]; z1 = ze[i] + .55; w, h = ((1.05, 1.5), (.95, 1.35), (.95, 1.3), (.9, 1.2))[i]; sill = (z0 + 1.75, z0 + 1.75, z0 + 1.55, z0 + 1.2)[i]
        storey(acc, hx, hy, z0 - (.0 if i == 0 else 1.0), z1, [((0, 2), sill, rows[i], w, h), ((1, 3), sill, [x for x in rows[i] if abs(x) < hy - 1], w, h)], lod, (sill - .28, sill + h + .32), seed=i)
        if i == 0 and lod < 2:                                             # wide lattice bay under the bow-shaped gable
            for k in (0, 2): c = -IN[k] * hy; acc.boxes([c - IN[k] * .22 + UP * (sill + .75)], (5.6, .5, 2.7), frame(AL[k]), 'white', .03); acc.boxes([c - IN[k] * .24 + UP * (sill + z) for z in (-.68, 2.18)], (5.9, .62, .16), frame(AL[k]), 'white', .02); [bars(acc, c - IN[k] * .47 + AL[k] * m + UP * (sill - .25), AL[k], -IN[k], 1.55, 2.0, back='glow' if m == 0 else 'dark', n=7 if lod == 0 else 4, depth=.12) for m in (-1.75, 0, 1.75)]; acc.boxes([c - IN[k] * .2 + AL[k] * m + UP * (sill - .95) for m in (-2.4, -.8, .8, 2.4)], (.2, .4, .42), frame(AL[k]), 'white')
        D = over[i] + (hx - nx); R = Roof(hx + over[i], hy + over[i], ze[i], D, nz + .55 - ze[i], .42, .62, 3.4, None, kara[i], .30, .28, lod, 11 + i); R.cover(acc, 'tile_c'); R.ridges(acc, 1.0, .60, two_step=True); eaves_white(R, acc, over[i], lod); R.karaboard(acc)
        a = np.linspace(-1, 1, 2)
        for k in range(4): acc.boxes([-IN[k] * ((ny, nx, ny, nx)[k] + .16) + UP * (nz + .62)], ((nx, ny, nx, ny)[k] * 2 + .6, .34, .3), frame(AL[k]), 'ridge')     # flashing course where the slope meets the next wall
        if lod < 2 or i in (1, 2):
            if i == 0: [R.dormer(acc, k, 0, 3.7, .55, 2.5, window=True, mat='tile_c') for k in (1, 3)]
            if i == 1: [R.dormer(acc, k, m, 3.5, .5, 2.75, window=True, mat='tile_c') for k in (0, 2) for m in (-4.9, 4.9)]; [R.dormer(acc, k, 0, 6.6, .4, 4.7, pend=1.0, window=True, mat='tile_c') for k in (1, 3)]
            if i == 2: [R.dormer(acc, k, 0, 4.6, .45, 3.6, pend=.85, window=True, mat='tile_c') for k in (0, 2)]
            if i == 3: [R.dormer(acc, k, 0, 2.6, .5, 1.95, pend=.55, mat='tile_c') for k in (1, 3)]
    # top room: open veranda band of windows, dark timber frames
    hx, hy, z0 = S[4]; storey(acc, hx, hy, z0 - 1.2, 132.6, [], lod, (z0 + .75, z0 + 2.75), seed=9, posts=True)
    if lod < 2:
        for k in range(4): HLk, HO = (hx, hy)[k % 2], (hy, hx)[k % 2]; n = 5 if k % 2 == 0 else 3; m = (np.arange(n) - (n - 1) / 2) * (2 * HLk - .6) / n; [bars(acc, AL[k] * x - IN[k] * HO + UP * (z0 + .95), AL[k], -IN[k], (2 * HLk - .6) / n - .5, 1.55, 'woodg', 'woodg', 'glow' if (i + 2 * k) % 5 == 1 else 'dark', n=6 if lod == 0 else 4, depth=.14) for i, x in enumerate(m)]
    R = Roof(hx + 2.25, hy + 2.25, 131.75, hy + 2.25, 4.75, .40, .72, 3.0, 2.75, (), .30, .28, lod, 21); R.cover(acc, 'tile_c'); R.ridges(acc, 1.0, .60); eaves_white(R, acc, 2.25, lod); X, zt = R.main_ridge(acc, .85, .46, .20, 1.15); R.gables(acc, depth=.5, pend=.95)
    for sg in (-1, 1): shachi(acc, (sg * (X - .45), 0, zt - .1), -sg, 1.55 if lod < 2 else 1.8)
    if lod < 2:                                                            # stone-drop bays at the corners of the lowest storey, loopholes between the windows
        for sx in (-1, 1):
            for sy in (-1, 1):
                for d in ((0, sy), (sx, 0)): o = np.array([*d, 0.0]); a = np.array([sx if d[0] == 0 else 0, sy if d[1] == 0 else 0, 0.0]); c = np.array([sx * 14.0 if d[0] else sx * 12.7, sy * 12.5 if d[1] else sy * 11.2, 0]); acc.sweeps(np.stack([c - a * 1.3, c + a * 1.3]), np.array([(0, 105.7), (.12, 105.6), (.75, 103.0), (0, 103.0)]) * ((-1 if np.cross(UP, a) @ o < 0 else 1), 1), 'white', vert=True)
        for k in range(4): x = np.arange(-10.5, 10.6, 3.5) if k % 2 == 0 else np.arange(-8.7, 8.8, 3.5); acc.boxes(AL[k] * x[:, None] - IN[k] * (12.5 if k % 2 == 0 else 14.0) + UP * 104.1, (.24, .06, .34), frame(AL[k]), 'dark')

def turret(acc, lod, hx=3.1, hy=2.7, base=1.2):
    """Two-storey corner turret, ground at z = 0."""
    stonebase(acc, hx + .15, hy + .15, -.4, base, .28, .09 if lod == 0 else .13, .7, 40, .7); z = base
    storey(acc, hx, hy, z, z + 3.3, [((0, 1, 2, 3), z + 1.15, (-1.3, 1.3), .8, 1.05)], lod, (z + .9, z + 2.45), litp=.1, seed=1); R = Roof(hx + 1.3, hy + 1.3, z + 2.95, 1.3 + .75, 1.25, .4, .34, 2.0, None, (), .30, .28, lod, 31); R.cover(acc, 'tile_c'); R.ridges(acc, .8, .5); eaves_white(R, acc, 1.3, max(lod, 1)); z += 3.7
    storey(acc, hx - .75, hy - .75, z - .5, z + 2.7, [((0, 1, 2, 3), z + .95, (-.95, .95), .7, 1.0)], lod, (z + .7, z + 2.2), litp=.1, seed=2); R = Roof(hx + .6, hy + .6, z + 2.4, hy + .6, 2.35, .4, .40, 2.0, 1.45, (), .30, .28, lod, 32); R.cover(acc, 'tile_c'); R.ridges(acc, .8, .5); eaves_white(R, acc, 1.35, max(lod, 1)); R.main_ridge(acc, .5, .36, .12, .75); R.gables(acc, depth=.34, pend=.6)
def gatehouse(acc, lod, w=5.4, d=2.6, gap=2.3, h=4.4):
    """Gate under a long white room, way through along y, ground at z = 0. w, d half sizes."""
    for sg in (-1, 1): c = Acc(3 + sg); xo = sg * (w + gap) / 2; hx = (w - gap) / 2; stonebase(c, hx, d, -2.6, h, .45, .09 if lod == 0 else .13, .8, 60, .8); acc.stamp(c, [(xo, 0, 0)])
    acc.boxes([(sg * (gap - .25), y, h / 2) for sg in (-1, 1) for y in (-d + .5, d - .5)], (.55, .5, h), None, 'wood', ch=.03); acc.box(-gap - .4, gap + .4, -d + .1, -d + .75, h - .75, h - .05, 'wood', .03); acc.box(-gap, gap, -d, d, h - .1, h + .1, 'wood')
    for sg in (-1, 1):                                                     # doors standing open, iron straps
        R = rotz(sg * 1.25)[0]; c = np.array([sg * (gap - .5), -d + .9, 0]); p = c + R @ np.array([-sg * 1.0, 0, 0]); acc.boxes([p + UP * 1.85], (2.0, .14, 3.5), R[None], 'door', .02); acc.boxes([p + UP * z for z in (.5, 1.4, 2.3, 3.2)], (2.02, .19, .16), R[None], 'iron')
    storey(acc, w, d + .15, h, h + 3.1, [((0, 2), h + 1.0, np.linspace(-w + 1.3, w - 1.3, 5), .95, 1.1), ((1, 3), h + 1.0, (0,), .9, 1.0)], lod, (h + .75, h + 2.35), litp=.2, seed=5); acc.box(-w - .1, w + .1, -d - .25, d + .25, h - .02, h + .3, 'woodg', .02)
    R = Roof(w + 1.35, d + 1.5, h + 2.75, d + 1.5, 2.9, .4, .45, 2.4, 1.7, (), .30, .28, lod, 41); R.cover(acc, 'tile_c'); R.ridges(acc, .85, .55); eaves_white(R, acc, 1.35, max(lod, 1)); R.main_ridge(acc, .55, .38, .14, .85); R.gables(acc, depth=.36, pend=.65)
def smallgate(acc, lod, gap=2.0, h=3.9, mat='wood'):
    """Korai-mon: two great posts, a plain tiled gable roof, and a small roof over each prop behind. Way through along y."""
    acc.boxes([(sg * gap, 0, h / 2) for sg in (-1, 1)], (.5, .42, h + .5), None, mat, .03); acc.boxes([(sg * gap, 1.9, h * .36) for sg in (-1, 1)], (.3, .3, h * .75), None, mat, .02); acc.box(-gap - .8, gap + .8, -.2, .2, h - .62, h - .1, mat, .03); acc.beams([(sg * gap, 0, h * .62) for sg in (-1, 1)], [(sg * gap, 2.1, h * .62) for sg in (-1, 1)], .18, .24, mat)
    R = Roof(gap + 1.3, 1.45, h + .25, 1.45, 1.15, .3, .16, 1.6, 0.0, (), .28, .28, lod, 51); R.cover(acc, 'tile_c'); R.soffit(acc, 1.45, .2, mat); R.rafters(acc, .06, 1.4, .3, .09, .1, .2, mat, segs=2); R.main_ridge(acc, .32, .3, .06, .5); R.gables(acc, mat, mat, .7, .26, .08, .4)
    for sg in (-1, 1): r = Acc(8 + sg); Q = Roof(1.0, .62, h * .80, .62, .5, .2, .05, 1, 0.0, (), .28, .28, max(lod, 1), 52); Q.cover(r, 'tile_c'); Q.main_ridge(r, .16, .24, .02, .3); acc.stamp(r, [(sg * gap, 1.35, 0)], rotz(np.pi / 2));
    for sg in (-1, 1): Rm = rotz(sg * 1.35)[0]; p = np.array([sg * (gap - .3), .25, h * .42]) + Rm @ np.array([-sg * .85, 0, 0]); acc.boxes([p], (1.7, .12, h * .78), Rm[None], 'door', .02); acc.boxes([p + UP * z for z in (-1.1, 0, 1.1)], (1.72, .16, .13), Rm[None], 'iron')

# ---------------------------------------------------------------- loopholed walls
def wallpiece(lod, ln=2.0, kind=0):
    """White wall with a little tiled roof, along x, loophole in the middle; ground at z = 0."""
    a = Acc(70 + kind); a.box(-ln / 2, ln / 2, -.28, .28, -.5, .42, 'ashlar', .03 if lod == 0 else 0); a.box(-ln / 2, ln / 2, -.17, .17, .42, 2.05, 'white', tint=.5); a.box(-ln / 2 - .06, ln / 2 + .06, -.155, .155, .40, 2.0, 'white', tint=.5); a.box(-ln / 2 - .06, ln / 2 + .06, -.255, .255, -.5, .39, 'ashlar');      # the thinner core laps into the next piece, so no two faces share a plane
    hole = [(-.1, 0), (.1, 0), (.1, .42), (-.1, .42)] if kind == 0 else [(-.16, 0), (.16, 0), (0, .30)] if kind == 1 else [(math.cos(t) * .13, .15 + math.sin(t) * .13) for t in np.arange(0, 6.2, .7)]
    if lod < 2 and kind < 3:
        for sg in (-1, 1): a.plate(hole, .02, (0, sg * .175, 1.0), (1, 0, 0), UP, 'dark')
    R = Roof(ln / 2 + .02, .52, 2.02, .52, .36, .2, 0, 1, 0.0, (), ln / round(ln / .29), .26, lod, 71 + kind); R.L = [ln / 2] * 4; R.cover(a, 'tile_c'); a.box(-ln / 2, ln / 2, -.42, .42, 1.94, 2.05, 'white', tint=.6); x = np.array([-ln / 2 - .02, ln / 2 + .02]); a.sweeps(np.c_[x, 0 * x, 0 * x + 2.34], ridge_prof(.24, .14, 2, .08, min(lod, 1)), 'ridge', vert=True); return a
def ringwalk(q, step, C=L.C):
    """Points along the squarish curve sq = q, evenly spaced: x, y relative to the centre, heading."""
    a = np.linspace(0, 2 * np.pi, 7201); d = np.c_[np.cos(a), np.sin(a)]; P = d * (q / (np.abs(d) ** 6).sum(1) ** (1 / 6))[:, None]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = int(round(s[-1] / step)); u = (np.arange(n) + .5) / n * s[-1]; X, Y = np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1]); T = np.c_[np.interp(u + .3, s, P[:, 0], period=s[-1]) - np.interp(u - .3, s, P[:, 0], period=s[-1]), np.interp(u + .3, s, P[:, 1], period=s[-1]) - np.interp(u - .3, s, P[:, 1], period=s[-1])]; return X, Y, np.arctan2(T[:, 1], T[:, 0]), s[-1] / n

# ---------------------------------------------------------------- the winding way up: three stone flights against the terrace walls
# x from, x to (relative to L.C), y of the wall it leans on, z from, z to, width, foot of the stonework, how far the steps reach back into the slope, length of the top landing
FLIGHTS = [(12.6, 28.2, -50.7, 53.0, 65.0, 3.4, 46.5, 1.0, 5.4), (28.6, 8.0, -39.2, 65.0, 78.0, 3.2, 64.6, 2.4, 4.6), (4.4, -13.2, -26.3, 78.0, 92.0, 3.2, 77.6, 2.4, 4.6)]
GATES = [(30.9, -47.1, 65.0, 5.4), (5.7, -36.2, 78.0, 3.3), (-15.5, -23.2, 92.0, 3.3)]       # x, y, z, half width of the gates at the top of each flight
TURRETS = [(40.3, -40.3, 65.0, 0), (-40.3, -40.3, 65.0, 1), (40.3, 40.3, 65.0, 1), (-40.3, 40.3, 65.0, 0), (28.9, -28.9, 78.0, 1), (-28.9, -28.9, 78.0, 0), (-28.9, 28.9, 78.0, 1), (18.2, -18.0, 92.0, 0), (18.2, 18.0, 92.0, 1), (-18.2, 18.0, 92.0, 0)]
def flight(acc, f, lod):
    x0, x1, yw, z0, z1, w, zb, back, lt = f; sg = 1 if x1 > x0 else -1; n = int(round((z1 - z0) / .24)); run = abs(x1 - x0); r = run / n; i = np.arange(n); o = yw - w; xe = x1 + sg * lt
    c = np.c_[x0 + sg * (i + .5) * r, np.full(n, yw + (back - w) / 2 + .1), z0 + (i + 1) * (z1 - z0) / n - .4]; acc.boxes(c, (r * 1.12, w + back - .2, .8), None, 'ashlar', .02 if lod == 0 else 0); acc.box(min(x1, xe), max(x1, xe), o + .2, yw + back + .4, z1 - .5, z1, 'ashlar', .03)
    m = max(int(run / 1.6), 2); P = Acc(84); P.box(-.84, .84, -.16, .16, -1.6, 1.0, 'white', tint=.5); Q = Roof(.84, .42, 1.0, .42, .28, .2, 0, 1, 0.0, (), .28, .26, max(lod, 1), 85); Q.cover(P, 'tile_c'); P.sweeps([(-.86, 0, 1.24), (.86, 0, 1.24)], ridge_prof(.22, .1, 1, .07, 1), 'ridge', vert=True); u = (np.arange(m) + .5) / m; acc.stamp(P, np.c_[x0 + (x1 - x0) * u, np.full(m, o + .36), z0 + (z1 - z0) * u + .35], None, np.c_[np.full(m, run / m / 1.62), np.ones(m), np.ones(m)]); q = int(round(lt / 1.6)); acc.stamp(P, np.c_[x1 + sg * (np.arange(q) + .5) / q * lt, np.full(q, o + .36), np.full(q, z1 + .2)], None, np.c_[np.full(q, lt / q / 1.62), np.ones(q), np.ones(q)])
def landing(acc, f, lod):
    """The stone platform in the moat where the bridge ends and the first flight starts."""
    x0, yw, z0, w = f[0], f[2], f[3] - .55, f[5]; a, b, o = 4.2, x0 + .6, yw - w; acc.box(a - .1, b + .2, o - .1, yw + 2, z0 - .25, z0, 'ashlar', .03)
