"""One roof system for every landmark: rows of round and pan tiles on a curved slope with lifted corners, end tiles, ridge stacks, dormer gables, rafters.
Local coordinates, z up. Sides: 0 south, 1 east, 2 north, 3 west. s = metres along the eave from its middle, d = metres in from the eave (plan)."""
from castle_geo import *
AL = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)], float); IN = np.array([(0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0)], float); UP = np.array([0, 0, 1.0])

VIEW = dict(back={}, px=99.0)                                               # set by castle.py for the model being built: lightest detail allowed per side, pixels per metre

def _disc(r):
    """Round end tile with a raised rim and a three-comma like boss, facing +x."""
    a = Acc(5)
    if VIEW['px'] < 40: a.lathe((0, 0, 0), [(r, -.05), (r, .012), (r * .72, -.004), (0, .006)], 'disc', 9, (1, 0, 0), smooth=False, tint=.4); return a       # the boss is under a pixel wide from there
    a.lathe((0, 0, 0), [(r, -.05), (r, .012), (r * .8, .012), (r * .74, -.004), (r * .34, -.004), (r * .28, .008), (0, .011)], 'disc', 12, (1, 0, 0), smooth=False, tint=.4)
    for i in range(3): t = i * 2.094; a.boxes([(.004, math.cos(t) * r * .52, math.sin(t) * r * .52)], (.012, r * .26, r * .16), None, 'disc', tint=.5)
    return a
def tiles(acc, pos, n, b0, b1, w, step, lod, eave, mat='tile', seed=0, rid=None):
    """Tile rows. pos(j, b, e) -> points: row index j, b metres up the slope from its lower end, e metres sideways. n rows of covers between n + 1 ... b0, b1 arrays per row for (cover, pan)."""
    rg = np.random.default_rng(seed); r = .27 * w
    for kind in (1, 0):                                                    # 1 round cover tiles on the joints, 0 pan tiles between
        B0, B1 = b0[kind], b1[kind]; J = np.nonzero(B1 - B0 > .06)[0]
        if not len(J): continue
        off = 0.0 if kind else .5
        if lod == 0:
            cnt = np.maximum(np.ceil((B1[J] - B0[J]) / step - .15).astype(int), 1); j = np.repeat(J, cnt); i = np.arange(len(j)) - np.repeat(np.cumsum(cnt) - cnt, cnt); d0 = B0[j] + i * step; d1 = np.minimum(d0 + step, B1[j]); d1 = np.where(i == np.repeat(cnt, cnt) - 1, B1[j], d1)
            P0, P1 = pos(j, d0, off * w), pos(j, d1, off * w); dm = (d0 + d1) / 2; T = unit(P1 - P0); Bt = unit(pos(j, dm, off * w + .03) - pos(j, dm, off * w - .03)); N = unit(np.cross(Bt, T)); N = N * np.where(N[:, 2:] < 0, -1, 1); m = len(j)
            P0 = P0 + Bt * rg.normal(0, .004, (m, 1)) + N * np.abs(rg.normal(0, .004, (m, 1))); P1 = P1 + Bt * rg.normal(0, .003, (m, 1)); ti = rg.random(m)
            if kind: a = np.linspace(0, np.pi, 7); u, h = np.cos(a) * r, np.sin(a) * r; rings = [(P0 - T * .012, .012, .70, 0.0), (P0 - T * .012, .034, 1.0, .001), (P1, .010, .94, .999)]
            else: q = np.linspace(-1, 1, 5); u, h = q * w * .5, .16 * w * q * q; rings = [(P0 - T * .02, -.060, 1.0, 0.0), (P0 - T * .02, -.022, 1.0, .001), (P1, -.048, 1.0, .999)]
            k = len(u); V = np.stack([p[:, None] + (Bt[:, None] * (u * f)[None, :, None] + N[:, None] * (h * f + z)[None, :, None]) for p, z, f, _ in rings], 1); G = np.empty((m, 3, k, 4)); G[..., 0] = (j * 2 + kind)[:, None, None]; G[..., 1] = i[:, None, None] + np.array([c for *_, c in rings])[None, :, None]; G[..., 2] = kind; G[..., 3] = ti[:, None, None]
            F = strip_faces(m, 3, k); acc.add(V, F[:, ::-1] if not kind else F, mat, G.reshape(-1, 4), smooth=True)
            if eave:
                f = i == 0; e0, tt, nn, bb = P0[f], T[f], N[f], Bt[f]
                if kind: acc.stamp(DISC(round(r * 1.16, 3)), e0 - tt * .05 + nn * .03, np.stack([-tt, np.cross(nn, -tt), nn], -1))
                else:                                                      # hanging lip of the eave pan tiles
                    m2 = len(e0); q = np.linspace(-1, 1, 5); top = np.c_[q * w * .5, .16 * w * q * q - .022]; bot = np.c_[q * w * .5, .16 * w * q * q - .13 + .03 * q * q]; L = np.stack([top, bot], 0); V = e0[:, None, None] - tt[:, None, None] * .035 + bb[:, None, None] * L[None, ..., :1] + nn[:, None, None] * L[None, ..., 1:]; acc.add(V, strip_faces(m2, 2, 5), 'disc', np.c_[np.tile(np.c_[L.reshape(-1, 2), np.zeros(10)], (m2, 1)), np.repeat(rg.random(m2), 10)], smooth=True)
        else:
            ns = 5 if lod == 1 else 4; t = np.linspace(0, 1, ns); d = B0[J][:, None] + (B1 - B0)[J][:, None] * t; j = np.repeat(J, ns); P = pos(j, d.ravel(), off * w); Bt = unit(pos(j, d.ravel(), off * w + .03) - pos(j, d.ravel(), off * w - .03)); Q = P.reshape(-1, ns, 3); T = np.empty_like(Q); T[:, 1:-1] = Q[:, 2:] - Q[:, :-2]; T[:, 0], T[:, -1] = Q[:, 1] - Q[:, 0], Q[:, -1] - Q[:, -2]; N = unit(np.cross(Bt, unit(T.reshape(-1, 3)))); N = N * np.where(N[:, 2:] < 0, -1, 1)
            if kind: a = np.linspace(0, np.pi, 5); u, h = np.cos(a) * r, np.sin(a) * r * 1.1 + .01
            else: u, h = np.array([-.5, 0, .5]) * w, np.array([0, -.16 * w, 0]) - .03
            k = len(u); V = P[:, None] + Bt[:, None] * u[None, :, None] + N[:, None] * h[None, :, None]; G = np.empty((len(P), k, 4)); G[..., 0] = (j * 2 + kind)[:, None]; G[..., 1] = (d / step).ravel()[:, None]; G[..., 2] = kind; G[..., 3] = np.repeat(rg.random(len(J)), ns)[:, None]; F = strip_faces(len(J), ns, k); acc.add(V, F[:, ::-1] if not kind else F, mat, G.reshape(-1, 4), smooth=True)
            if eave and kind: e = np.arange(len(J)) * ns; c = P[e] + N[e] * .02; tt = unit(T.reshape(-1, 3))[e]; acc.boxes(c - tt * .02, (.05, r * 2.1, r * 2.1), np.stack([-tt, np.cross(N[e], -tt), N[e]], -1), 'disc')
_D = {}
def DISC(r):
    q = (r, VIEW['px'] < 40)
    if q not in _D: _D[q] = _disc(r)
    return _D[q]

RIDGE = {}
def ridge_prof(w, h, courses, r=.09, lod=0):
    """Cross-section of a ridge: flat courses with shadow gaps, then a round cap."""
    if lod: a = np.linspace(-.15 * np.pi, 1.15 * np.pi, 5); return np.r_[[(-w / 2, 0), (w / 2, 0), (w / 2 * .86, h)], np.c_[np.cos(a) * r, np.sin(a) * r + h + r * .3], [(-w / 2 * .86, h)]]
    R = []; dz = h / courses
    for i in range(courses): q = w / 2 * (1 - .2 * i / courses); z = i * dz; R += [(q, z), (q, z + dz * .72), (q - .025, z + dz * .72), (q - .025, z + dz)]
    a = np.linspace(-.18 * np.pi, 1.18 * np.pi, 9); cap = np.c_[np.cos(a) * r, np.sin(a) * r + h + r * .4]; R = np.array(R); return np.r_[R, cap, (R * (-1, 1))[::-1]]
def oni(acc, at, out, size, lod=0, mat='ridge'):
    """Ridge-end ornament: a shield with horns and curls, a boss, and the round tile that sticks out above it. out = direction it faces."""
    f = unit(np.array([out[0], out[1], 0.0])); lf = np.cross(UP, f); at = np.asarray(at, float); h = np.array([(0, 1.0), (.09, .97), (.15, .84), (.25, .99), (.36, 1.06), (.34, .86), (.40, .66), (.38, .48), (.47, .40), (.62, .40), (.70, .28), (.64, .14), (.52, .12), (.50, .02), (.42, -.10), (0, -.10)]) * size; o = np.r_[h, (h * (-1, 1))[::-1][1:-1]]
    acc.plate(o, .16 * size, at, lf, UP, mat, bevel=.03 * size if lod == 0 else 0)
    if lod == 0: acc.lathe(at + f * .06 * size + UP * .5 * size, np.array([(.27, 0), (.27, .05), (.22, .08), (.16, .05), (.13, .1), (.07, .15), (0, .16)]) * size, mat, 12, f)
    q = at + UP * size * .90 - f * .15 * size; e = unit(f + UP * .16); acc.tubes(np.stack([q, q + e * .32 * size]), .10 * size, mat, 10 if lod == 0 else 6);
    if lod == 0: acc.stamp(DISC(.115), [q + e * .32 * size], frame(e), size)
def gegyo(acc, at, out, size, mat='gegyo', boss=True):
    """Carved pendant under the point of a gable."""
    f = unit(np.array([out[0], out[1], 0.0])); lf = np.cross(UP, f); h = np.array([(0, .05), (.2, .02), (.42, -.10), (.66, -.16), (.80, -.32), (.70, -.48), (.52, -.44), (.46, -.34), (.40, -.46), (.42, -.60), (.28, -.70), (.16, -.66), (.12, -.80), (0, -.98)]) * size; o = np.r_[h, (h * (-1, 1))[::-1][1:-1]]; acc.plate(o, .1 * size, np.asarray(at, float), lf, UP, mat, bevel=.03 * size)
    if boss: acc.lathe(np.asarray(at, float) + f * .05 * size - UP * .22 * size, np.array([(.13, 0), (.13, .03), (.07, .05), (.05, .1), (0, .11)]) * size, 'gold', 6, f, smooth=False)

class Roof:
    """Half eave sizes ex, ey, eave height ze. D = how deep the slope runs in plan, rise over that depth. curve 0 = straight, .5 = strongly hollow.
    lift = how far the corners turn up, over `reach` metres. gable: None = hipped skirt or pyramid; a number = hip-and-gable with short sides that deep (0 = plain gable roof, ridge along x). kara = [(side, s0, half width, height)]: bow-shaped waves in the eave."""
    def __init__(s, ex, ey, ze, D, rise, curve=.4, lift=.5, reach=3.0, gable=None, kara=(), w=.30, step=.27, lod=0, seed=1):
        s.ex, s.ey, s.ze, s.D, s.rise, s.curve, s.lift, s.reach, s.gable, s.kara, s.w, s.step, s.lod, s.seed = ex, ey, ze, D, rise, curve, lift, reach, gable, kara, w, step, lod, seed; s.L = [ex, ey, ex, ey]; s.O = [ey, ex, ey, ex]
    def z(s, k, a, d):
        a, d = np.asarray(a, float), np.asarray(d, float); e = np.maximum(s.L[k] - np.abs(a), 0); t = d / s.D; z = s.ze + s.rise * ((1 - s.curve) * t + s.curve * t * np.abs(t)); z = z + s.lift * np.clip(1 - e / s.reach, 0, 1) ** 2.1 * np.clip(1 - d / (s.reach * 1.1), 0, 1) ** 1.2
        for kk, s0, hw, H in s.kara:
            if kk == k: b = .5 + .5 * np.cos(np.pi * np.clip(np.abs(a - s0) / hw, 0, 1)); q = s.ze + H * b ** .92 + .16 * d - .02; m = .10; f = np.clip(.5 + .5 * (q - z) / m, 0, 1); z = np.where(np.abs(a - s0) < hw, z * (1 - f) + q * f + m * f * (1 - f), z)
        return z
    def pos(s, k, a, d, drop=0.0): a, d = np.broadcast_arrays(np.asarray(a, float), np.asarray(d, float)); return AL[k] * a[..., None] + IN[k] * (d - s.O[k])[..., None] + UP * (s.z(k, a, d) - drop)[..., None]
    def dmax(s, k, a):
        e = s.L[k] - np.abs(a)
        if s.gable is None: return np.minimum(s.D, e)
        if k % 2 == 0: return np.where(e >= s.gable - 1e-6, s.D, e)
        return np.minimum(s.gable + (.5 if s.gable else 0), e)
    def sides(s): return (0, 2) if s.gable == 0 else (0, 1, 2, 3)
    # ---- tiles
    def cover(s, acc, mat='tile', sides=None):
        for k in sides or s.sides():
            L = s.L[k]; lod = max(s.lod, VIEW['back'].get(k, 0))
            if lod >= 2:
                nd, na = (6, 15) if not s.kara else (6, 41); D = s.dmax(k, 0.0); d = np.linspace(0, float(D), nd); hi = np.full(nd, L) - (np.minimum(d, s.gable) if s.gable is not None and k % 2 == 0 else d); q = np.linspace(-1, 1, na); q = np.sign(q) * np.abs(q) ** .75; A = hi[:, None] * q[None]; P = s.pos(k, A, np.repeat(d[:, None], na, 1)); G = np.stack([A / s.w, np.repeat(d[:, None], na, 1) / s.step, np.full(A.shape, 2.0)], -1); acc.add(P, strip_faces(1, nd, na)[:, ::-1], mat, G.reshape(-1, 3), smooth=True); continue
            n = int(2 * L / s.w); a0 = -(n - 1) / 2 * s.w; S = a0 + np.arange(n) * s.w; ed = lambda x: np.maximum(s.dmax(k, x) - (.06 if s.gable is None else 0.0), 0)
            tiles(acc, lambda j, b, e, S=S, k=k: s.pos(k, S[j] + e, b), n, {1: np.zeros(n), 0: np.zeros(n)}, {1: ed(S), 0: np.where(S + s.w / 2 < L, ed(np.minimum(S + s.w * .5, L)), 0)}, s.w, s.step, lod, True, mat, s.seed * 10 + k)
    def ridges(s, acc, size=1.0, oni_size=.62, two_step=False, mat='ridge', top=True):
        """Stacks along the hips, and for hip-and-gable roofs the ridges that run down beside the gable."""
        lod = min(s.lod, 1); prof = ridge_prof(.34 * size, .30 * size, 4, .085 * size, lod); low = ridge_prof(.27 * size, .15 * size, 2, .075 * size, lod); n = 12 if s.lod == 0 else 7
        if s.gable != 0:
            D = s.D if s.gable is None else s.gable; D = min(D, s.ex, s.ey)
            for k in range(4):                                             # hip between side k (its + end) and the next side
                L = s.L[k]; H = lambda d, k=k, L=L: s.pos(k, L - d, d, .0)
                out = unit((AL[k] - IN[k])); a, b = (.30 * D, .22) if two_step else (.38, None)
                p = H(np.linspace(D - .02, a, n)); acc.sweeps(p, prof, mat, vert=True);
                if s.lod < 2: oni(acc, H(np.array(a)) + out * .06 + UP * .05, out, oni_size, lod, mat)
                if two_step:
                    acc.sweeps(H(np.linspace(a, b, n)), low, mat, vert=True)
                    if s.lod < 2: oni(acc, H(np.array(b)) + out * .05, out, oni_size * .60, lod, mat)
        if s.gable is not None and top and s.gable > 0 and s.lod < 2:
            for k in (0, 2):
                for sg in (-1, 1): a = sg * (s.L[k] - s.gable - .62); acc.sweeps(s.pos(k, np.full(n, a), np.linspace(s.D - .1, s.gable - .1, n)), prof, mat, vert=True); oni(acc, s.pos(k, a, s.gable - .1) - IN[k] * .05 + UP * .03, -IN[k], oni_size, lod, mat)
    def main_ridge(s, acc, h=.75, w=.42, sori=.22, oni_size=1.1, over=.12, mat='ridge'):
        """The big ridge of a gabled or hip-and-gable roof. Returns its half length and top height at the ends."""
        X = s.ex - (s.gable or 0) + over; x = np.linspace(-X, X, 17 if s.lod < 2 else 5); z = s.ze + s.rise - .06 + sori * np.abs(x / X) ** 2.4; acc.sweeps(np.c_[x, 0 * x, z], ridge_prof(w, h, max(int(h / .085), 3), .11, min(s.lod, 1)), mat, vert=True)
        for sg in (-1, 1): oni(acc, (sg * (X + .07), 0, z[0] - .12), (sg, 0, 0), oni_size, min(s.lod, 1), mat)
        return X, z[0] + h + .15
    # ---- gable ends of hip-and-gable and plain gable roofs
    def gables(s, acc, board='white', fill='white', inset=.55, depth=.42, thick=.10, pend=.9, lattice=False, edge='black', pendmat='gegyo', sides=(-1, 1)):
        g = s.gable; xg = s.ex - g; m = 13 if s.lod < 2 else 5; d = np.linspace(max(g * .92, .02), s.D, m)
        for sg in sides:
            A = s.pos(0, np.full(m, sg * xg), d); B = s.pos(2, np.full(m, -sg * xg), d); E = np.r_[A, B[::-1][1:]]; out = np.array([sg, 0, 0.0]); f = np.linspace(1.22, 1, m); dp = np.r_[f, f[::-1][1:]] * depth
            q = np.stack([np.stack([(-thick / 2, -a), (thick / 2, -a), (thick / 2, -.03), (-thick / 2, -.03)]) for a in dp.tolist()]); acc.sweeps(E - out * (thick / 2 - .03), q, board, vert=True)
            if s.lod == 0: q2 = np.stack([np.stack([(-.02, -a * .36), (.02, -a * .36), (.02, -.05), (-.02, -.05)]) for a in dp.tolist()]); acc.sweeps(E + out * .055, q2, edge, vert=True)
            if s.lod < 2: verge(acc, E, out, s.w, .30, s.lod)
            ze = s.z(0, 0.0, g + inset) if g else s.ze - .1; fx = sg * (xg - inset); T = E[E[:, 2] > ze - .3].copy(); T[:, 0] = fx; T[:, 2] -= depth * .5; poly = np.r_[[(fx, T[0, 1], ze - .35)], T, [(fx, T[-1, 1], ze - .35)]]; L2 = np.c_[poly[:, 1], poly[:, 2]]; acc.plate(L2, .06, (fx, 0, 0), (0, 1, 0), UP, fill)
            top = E[m - 1]
            if s.lod < 2 and lattice:
                yy = np.arange(-6, 6.01, .22); hh = np.interp(yy, T[:, 1], T[:, 2], left=-99, right=-99) - .1; ok = hh > ze + .15; acc.boxes(np.c_[np.full(ok.sum(), fx + sg * .06), yy[ok], (hh[ok] + ze - .2) / 2], np.c_[np.full(ok.sum(), .05), np.full(ok.sum(), .07), hh[ok] - ze + .2], None, lattice)
                zz = np.arange(ze + .1, top[2] - .5, .22); w2 = np.array([np.abs(T[T[:, 2] > z + .1, 1]).max() if (T[:, 2] > z + .1).any() else 0 for z in zz]); ok = w2 > .15; acc.boxes(np.c_[np.full(ok.sum(), fx + sg * .05), np.zeros(ok.sum()), zz[ok]], np.c_[np.full(ok.sum(), .05), np.full(ok.sum(), .06), np.zeros(ok.sum())][:, [0, 2, 1]] + np.c_[np.zeros(ok.sum()), w2[ok] * 2, np.zeros(ok.sum())], None, lattice)
            if s.lod < 2 and pend: gegyo(acc, top + out * .07 - UP * depth * .72, out, pend, pendmat)
    # ---- dormer gable (chidori-hafu)
    def dormer(s, acc, k, s0, hw, df, H, board='white', fill='white', pend=.7, mat='tile', window=False, lattice=False):
        """Triangular gable standing on side k: centre s0, half width hw, front edge df in from the eave, H high."""
        z0 = float(s.z(k, s0 + hw, df)); c = .42; q = lambda x: (1 + c) * (np.abs(x) / hw) - c * (np.abs(x) / hw) ** 2; zc = lambda x: z0 + H * (1 - q(x)); dd = np.linspace(df, s.D * 1.3, 200); de = float(np.interp(z0 + H, s.z(k, s0, dd), dd)); de = min(de, s.D)
        def valley(D): x = np.linspace(0, hw * 1.1, 90); g = zc(x)[None] - s.z(k, s0 + x[None], D[:, None]); neg = g < 0; i = np.where(neg.any(1), neg.argmax(1), 89); i = np.maximum(i, 1); a, b = g[np.arange(len(D)), i - 1], g[np.arange(len(D)), i]; return np.where(g[:, 0] < 0, 0, x[i - 1] + (x[i] - x[i - 1]) * np.clip(a / np.maximum(a - b, 1e-9), 0, 1))
        P = lambda x, d: AL[k] * (s0 + np.asarray(x, float))[..., None] + IN[k] * (np.asarray(d, float) - s.O[k])[..., None] + UP * (zc(np.asarray(x, float)))[..., None]; lod = min(s.lod, 1); n = max(int((de - df) / s.w), 1); S = df + .12 + np.arange(n) * s.w
        for sg in (-1, 1): vx, vp = valley(S) + .05, valley(S + s.w / 2) + .05; tiles(acc, lambda j, b, e, sg=sg, vx=vx, vp=vp: P(sg * np.maximum((vp if abs(e) > s.w * .3 else vx)[j] - b, 0), S[j] + e), n, {1: np.zeros(n), 0: np.zeros(n)}, {1: vx - .04, 0: vp - .04}, s.w, s.step, lod, False, mat, s.seed * 10 + k + 5)
        out = -IN[k]; x = np.linspace(-hw, hw, 25 if lod == 0 else 11); E = P(x, np.full(len(x), df)); dep = .30 + .05 * hw; f = 1 + .25 * np.abs(x / hw); q4 = np.stack([np.stack([(-.06, -a), (.06, -a), (.06, -.03), (-.06, -.03)]) for a in (f * dep).tolist()]); acc.sweeps(E, q4, board, vert=True); acc.sweeps(np.stack([P(np.zeros(()), np.array(v)) - UP * .05 for v in (df - .12, de)]), ridge_prof(.30, .24, 3, .08, lod), 'ridge', vert=True); oni(acc, P(np.zeros(()), np.array(df - .14)) - UP * .1, out, .46 + .05 * hw, lod)
        if lod == 0: q5 = np.stack([np.stack([(-.02, -a * .34), (.02, -a * .34), (.02, -.05), (-.02, -.05)]) for a in (f * dep).tolist()]); acc.sweeps(E + out * .07, q5, 'black', vert=True)
        verge(acc, E, out, s.w, .24, lod); fd = df + .5; xx = np.linspace(-hw * .97, hw * .97, 21); zt = zc(xx) - dep * .5; zb = s.z(k, s0 + xx, fd) - .1; ok = zt > zb; xx, zt, zb = xx[ok], zt[ok], zb[ok]; o = np.r_[np.c_[xx, zb], np.c_[xx, zt][::-1]]; at = IN[k] * (fd - s.O[k]) + AL[k] * s0; acc.plate(o, .06, at, AL[k], UP, fill)
        if pend: gegyo(acc, P(np.zeros(()), np.array(df)) + out * .08 - UP * dep * .75, out, pend)
        if lattice:
            v = np.arange(-hw, hw, .2); t = np.interp(v, xx, zt) - .05; b = np.interp(v, xx, zb) + .05; ok = t - b > .15; acc.boxes(at + AL[k] * v[ok][:, None] + out * .05 + UP * ((t + b) / 2)[ok][:, None], np.c_[np.full(ok.sum(), .06), np.full(ok.sum(), .05), (t - b)[ok]], np.stack([AL[k], IN[k], UP], -1), lattice)
        if window and H > 1.6: zw = float(s.z(k, s0, fd)) + .35; hw2 = min(H * .32, .9); bars(acc, at + UP * zw + out * .05, AL[k], out, hw * .5, hw2)
    def karaboard(s, acc, board='white', fill='white', pend=.6):
        """Bow-shaped boards, infill and pendant under every wave of the eave."""
        for k, s0, hw, H in s.kara:
            x = np.linspace(-hw, hw, 41 if s.lod == 0 else 15); out = -IN[k]; E = s.pos(k, s0 + x, np.full(len(x), .06)); f = 1 - .35 * (np.abs(x) / hw); q = np.stack([np.stack([(-.07, -.12 - a), (.07, -.12 - a), (.07, -.10), (-.07, -.10)]) for a in (f * .42).tolist()]); acc.sweeps(E, q, board, vert=True)
            if s.lod == 0: q = np.stack([np.stack([(-.02, -.2), (.02, -.2), (.02, -.11), (-.02, -.11)])] * len(x)); acc.sweeps(E + out * .09, q, 'black', vert=True)
            fd = .75; zt = s.z(k, s0 + x, .1) - .3; zb = np.full(len(x), s.ze - .5); at = IN[k] * (fd - s.O[k]) + AL[k] * s0; acc.plate(np.r_[np.c_[x, zb], np.c_[x, zt][::-1]], .06, at, AL[k], UP, fill)
            if pend and s.lod < 2: gegyo(acc, s.pos(k, s0, 0.0) + out * .06 - UP * .42, out, pend * H)
    # ---- what is under the tiles
    def _along(s, k, d, n):
        q = np.linspace(-1, 1, n); q = np.sign(q) * (1 - (1 - np.abs(q)) ** 1.35)
        if any(kk == k for kk, *_ in s.kara): q = np.linspace(-1, 1, max(n, 61))
        return (s.L[k] - d) * q
    def board(s, acc, d, drop, w, h, mat, over=0.0):
        """A board that follows the eave at depth d, its top `drop` under the tiles."""
        for k in s.sides(): a = s._along(k, d - over, 33 if s.lod == 0 else 17 if s.lod == 1 else 7); acc.sweeps(s.pos(k, a, np.full(len(a), d), drop + h / 2), rect(w, h), mat, vert=True)
    def soffit(s, acc, depth, drop, mat, d0=.05):
        for k in s.sides(): nd = 5 if s.lod < 2 else 2; n = len(s._along(k, 0, 25 if s.lod < 2 else 7)); d = np.linspace(d0, depth, nd); A = np.stack([s._along(k, x if s.gable != 0 else 0, 25 if s.lod < 2 else 7) for x in d]); P = s.pos(k, A, np.repeat(d[:, None], n, 1), drop); acc.add(P, strip_faces(1, nd, n), mat, np.c_[A.ravel(), np.repeat(d, n), np.zeros(A.size)], .5, True)
    def rafters(s, acc, d0, d1, gap, w, h, drop, mat, tip=None, segs=3, slope=None):
        """Parallel rafters between depths d0 and d1, cut at the hips. tip = material of the painted end."""
        if s.lod >= 2: return
        for k in s.sides():
            L = s.L[k]; n = int((2 * L - .5) / gap); a = (np.arange(n) - (n - 1) / 2) * gap; hi = np.minimum(d1, L - np.abs(a) - .02) if s.gable != 0 else np.full(n, d1); ok = hi > d0 + .1; a, hi = a[ok], hi[ok]; t = np.linspace(0, 1, segs); d = d0 + (hi - d0)[:, None] * t[None]; P = s.pos(k, np.repeat(a[:, None], segs, 1), d, drop + h / 2)
            if slope is not None: P[..., 2] = P[:, :1, 2] + slope * (d - d0)
            acc.sweeps(P, rect(w, h), mat, up=UP)
            if tip: T = unit(P[:, 1] - P[:, 0]); acc.boxes(P[:, 0] - T * .006, (.016, w * 1.02, h * 1.02), frame(T), tip)
    def hiprafters(s, acc, d1, w, h, drop, mat, cap=None, over=.03):
        """Big diagonal timbers under the corners. Returns the four end points (where the bells hang)."""
        E = []
        for k in range(4): L = s.L[k]; d = np.linspace(-over, d1, 7); P = s.pos(k, L - d, np.maximum(d, 0), drop + h / 2) + np.where(d < 0, d, 0)[:, None] * IN[k]; acc.sweeps(P, rect(w, h), mat, vert=True); E.append(P[0]);
        if cap:
            for k in range(4): o = unit(AL[k] - IN[k]); acc.boxes([E[k] + o * .01], (.05, w * 1.06, h * 1.06), frame(o), cap)
        return np.array(E)
def verge(acc, E, out, w, length, lod):
    """Short round tiles lying across the edge of a gable with their discs facing out. E (n,3) edge curve."""
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; m = max(int(ln[-1] / w), 2); u = (np.arange(m) + .5) / m * ln[-1]; P = np.stack([np.interp(u, ln, E[:, i]) for i in range(3)], -1); T = np.stack([np.interp(u + .05, ln, E[:, i]) - np.interp(u - .05, ln, E[:, i]) for i in range(3)], -1); out = np.asarray(out, float); N = unit(np.cross(unit(T), out)); N = N * np.where(N[:, 2:] < 0, -1, 1); r = w * .27; a = np.linspace(0, np.pi, 6 if lod == 0 else 4)
    acc.sweeps(np.stack([P - out * length + N * .02, P + out * .06 + N * .02], 1), np.c_[np.cos(a), np.sin(a)] * r, 'ridge', up=np.repeat(N, 2, 0), closed=False, caps=False, smooth=True)
    if lod == 0: acc.stamp(DISC(round(r * 1.16, 3)), P + out * .07 + N * .02, np.stack([np.broadcast_to(out, N.shape), np.cross(N, out), N], -1))
def bars(acc, at, X, out, w, h, frame_mat='white', bar='white', back='dark', n=None, depth=.18, lod=0):
    """Small barred window: at = middle of the sill, X = along the wall, out = outwards; w, h full size. Sits on the wall face with a dark hollow behind the bars."""
    X, out, at = np.asarray(X, float), np.asarray(out, float), np.asarray(at, float); R = np.stack([X, -out, UP], -1); acc.boxes([at + UP * h / 2 + out * .004], (w, .02, h), R, back)
    f = .10; acc.boxes(np.stack([at - UP * f / 2 + out * depth / 2, at + UP * (h + f / 2) + out * depth / 2, at - X * (w + f) / 2 + UP * h / 2 + out * depth / 2, at + X * (w + f) / 2 + UP * h / 2 + out * depth / 2]), np.array([(w + 2 * f, depth, f), (w + 2 * f, depth, f), (f, depth, h), (f, depth, h)]), R, frame_mat)
    n = n or max(int(w / .26), 2); x = (np.arange(n) + .5) / n * w - w / 2; acc.boxes(at + X * x[:, None] + UP * h / 2 + out * depth * .55, (.10, .09, h), R, bar)
