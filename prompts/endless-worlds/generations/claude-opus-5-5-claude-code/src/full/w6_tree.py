"""World 6 helper: wood and leaves. Parts are modelled in metres; one metre is MET x (distance from the origin), so everything shrinks towards the flower."""
from w1_geo import *
MET = .0085

def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def yaws(a):
    a = np.atleast_1d(np.asarray(a, float)); c, s = np.cos(a), np.sin(a); M = np.zeros((len(a), 3, 3)); M[:, 0, 0] = c; M[:, 0, 1] = -s; M[:, 1, 0] = s; M[:, 1, 1] = c; M[:, 2, 2] = 1; return M
def frames(up, yaw, rng=None):
    """Rotations whose z axis is 'up' (n,3), spun by yaw (n,)."""
    z = unit(up); x = np.cross(np.broadcast_to([0.0, 1.0, 0.0], z.shape), z); bad = np.linalg.norm(x, axis=1) < 1e-3; x[bad] = [1, 0, 0]; x = unit(x); y = np.cross(z, x); return np.stack([x, y, z], -1) @ yaws(yaw)
def aim(x, up=(0, 0, 1)):
    """Rotations whose x axis points along x (n,3), z as near to up as it can be."""
    x = unit(np.atleast_2d(x)); y = unit(np.cross(np.broadcast_to(np.asarray(up, float), x.shape), x)); return np.stack([x, y, np.cross(x, y)], -1)
def eulers(M):
    return np.c_[np.arctan2(M[:, 2, 1], M[:, 2, 2]), np.arcsin(np.clip(-M[:, 2, 0], -1, 1)), np.arctan2(M[:, 1, 0], M[:, 0, 0])]

class Bag:
    """Collects placements per kind of part, with full rotations, then hands each kind to W.instances in one go."""
    def __init__(s): s.d = {}
    def put(s, kind, pos, scale=1.0, R=None, pick=0, tint=1.0):
        pos = np.atleast_2d(np.asarray(pos, float)); n = len(pos)
        if not n: return
        sc = np.asarray(scale, float); sc = np.broadcast_to(sc[:, None] if sc.ndim == 1 and len(sc) == n and n != 3 else sc.reshape(-1, 1) if sc.ndim < 2 and sc.size in (1, n) else sc, (n, 3))
        M = np.broadcast_to(np.eye(3), (n, 3, 3)) if R is None else np.broadcast_to(yaws(np.broadcast_to(R, (n,))) if np.ndim(R) < 2 else R, (n, 3, 3))
        s.d.setdefault(kind, []).append((pos, sc, M, np.broadcast_to(pick, (n,)), np.broadcast_to(np.asarray(tint, float), (n,))))
    def get(s, kind): return [np.concatenate([np.asarray(q[i]) for q in s.d[kind]]) for i in range(5)]

class Frame:
    """A place to build in metres: origin o, turn R, metre size m."""
    def __init__(s, o, R=None, m=1.0): s.o = np.asarray(o, float); s.R = np.eye(3) if R is None else rotz(R) if np.ndim(R) == 0 else np.asarray(R, float); s.m = m
    def pt(s, p): return s.o + (np.atleast_2d(np.asarray(p, float)) @ s.R.T) * s.m
    def put(s, B, kind, p, scale=1.0, R=None, pick=0, tint=1.0):
        p = np.atleast_2d(np.asarray(p, float)); n = len(p)
        if not n: return
        M = np.eye(3)[None] if R is None else yaws(R) if np.ndim(R) < 2 else np.asarray(R, float); M = np.einsum('ij,njk->nik', s.R, np.broadcast_to(M, (n, 3, 3))); B.put(kind, s.pt(p), np.asarray(scale, float) * s.m, M, pick, tint)

# ---------------------------------------------------------------- wood
def sweep(P, r, n, seed=0, relief=1.0, butt=None, flat=0.0, met=1.0, world_up=False):
    """Round limb along P with ridged bark. Returns V (k,n,3), bark coordinates in metres (k,n,3), and per ring the side and up vectors.
    butt (k,): how far root flutes stand out. flat: how far the top is levelled (0..1)."""
    P = np.asarray(P, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); met = np.broadcast_to(np.asarray(met, float), (k,)); t = unit(np.gradient(P, axis=0)); a = np.arange(n) * TAU / n; rng = np.random.default_rng(seed)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) / ((met[1:] + met[:-1]) / 2))]
    if world_up: side = unit(np.cross(t, [0, 0, 1.0])); up = np.cross(side, t)
    else:
        u = np.cross(t[0], [0, 0, 1] if abs(t[0][2]) < .9 else [0, 1, 0]); u = u / np.linalg.norm(u); side, up = np.zeros((k, 3)), np.zeros((k, 3))
        for i in range(k): u = u - t[i] * (u @ t[i]); u = u / np.linalg.norm(u); side[i] = u; up[i] = np.cross(t[i], u)
    q = np.broadcast_to(a / TAU, (k, n)); S = np.broadcast_to(s[:, None], (k, n)); rm = (r / met)[:, None]; w = np.clip(rm / 8, .25, 1.6)
    mul = 1 + relief * (.17 * (fbm(q * 4, S / 24 + seed, seed, 3, px=4) - .5) + .085 * (ridge(vnoise(q * 11, S / 17 + 3 * seed, seed + 3, px=11)) - .5) + .05 * (ridge(vnoise(q * 31, S / 8, seed + 5, px=31)) - .5))
    if butt is not None:
        ph = np.sort(rng.uniform(0, TAU, 1) + np.arange(7) * TAU / 7 + rng.normal(0, .16, 7)); amp = rng.uniform(.6, 1.25, 7); d = np.abs((a[None] - ph[:, None] + math.pi) % TAU - math.pi); lob = (amp[:, None] * np.exp(-(d / .17) ** 2)).max(0); mul = mul + np.asarray(butt)[:, None] * lob[None]
    rr = r[:, None] * mul; cx, cy = rr * np.cos(a), rr * np.sin(a)
    if flat:      # cy runs along 'up'
        h0 = .55 * r[:, None]; cy = np.where(cy > h0, h0 + (cy - h0) * (1 - flat), cy)
    V = P[:, None] + cx[..., None] * side[:, None] + cy[..., None] * up[:, None]; bc = np.stack([rm * np.cos(a), rm * np.sin(a), S], -1); return V, bc, side, up, cx, cy

class Wood:
    """Gathers swept limbs into one mesh with bark coordinates."""
    def __init__(s): s.V, s.F, s.c, s.n = [], [], [], 0
    def add(s, V, bc, cap=False):
        k, n = V.shape[:2]; _, F = grid(V, wrap_v=True); s.F.append(F[0] + s.n); s.V.append(V.reshape(-1, 3)); s.c.append(bc.reshape(-1, 3)); s.n += k * n
        if cap: c = V[-1].mean(0)[None] + (V[-1].mean(0) - V[-2].mean(0)) * .5; i = np.arange(n); b = s.n - n; s.V.append(np.repeat(c, n, 0)); s.c.append(bc[-1]); s.F.append(np.c_[b + i, b + (i + 1) % n, s.n + (i + 1) % n, s.n + i]); s.n += n
    def mesh(s, W, name, mat, proto=True): return W.mesh(name, np.concatenate(s.V), np.concatenate(s.F), [mat], smooth=True, proto=proto, attrs={'bc': ('FLOAT_VECTOR', 'POINT', np.concatenate(s.c).astype('f4'))})

def bend(a, d0, L, rng, k, up=.4, wob=.10):
    """A growing branch: starts at a along d0, turns towards the light."""
    d = unit(d0); P = [np.asarray(a, float)]; w = rng.normal(0, 1, 3)
    for i in range(k - 1): d = unit(d + np.array([0, 0, up / k]) + wob * np.array([math.sin(i * .7 + w[0] * 3), math.cos(i * .6 + w[1] * 3), .4 * math.sin(i * .9 + w[2] * 3)]) * 2.2 / k); P.append(P[-1] + d * L / (k - 1))
    return np.array(P), d

def tree(seed, H=130.0, fork=.42, nl=4, zlo=-8.5, trunk_r=.083, lean=.05, res=1.0, wide=1.0):
    """One whole tree in metres, base at z=0. Keeps what the town and the leaves need: the trunk's axis and radius, the forks and the tips."""
    rng = np.random.default_rng(600 + seed); wd = Wood(); hf = fork * H; k = int(150 * res); z = np.linspace(zlo, hf, k); w1, w2 = rng.uniform(0, 6, 2); up = np.clip(z / hf, 0, 1)
    ax = np.c_[lean * H * np.sin(up * 2.6 + w1) * up, lean * H * np.sin(up * 2.1 + w2) * up, z]; R0 = trunk_r * H; foot = np.clip((6 - z) / (6 - min(zlo, -40.0)), 0, 1)
    r = R0 * (1 - .30 * up) * (1 + .10 * np.exp(-((hf - z) / (.06 * H)) ** 2)) * (1 + .20 * foot ** 1.5); b = .55 * np.exp(-np.maximum(z + (3 if zlo > -40 else 60), 0) / (.10 * H)) if zlo > -40 else .15 * np.exp(-np.maximum(z, 0) / 12) + .45 * np.exp(-np.maximum(z - zlo, 0) / 16)
    V, bc, *_ = sweep(ax, r, int(112 * res), seed, 1.0, b); wd.add(V, bc, cap=True); T = dict(z=z, ax=ax, r=r, H=H, hf=hf, forks=[(ax[-1], np.array([0, 0, 1.0]), r[-1], 0)], tips=[], limbs=[], wood=wd, zlo=zlo)
    a0 = rng.uniform(0, TAU)
    for i in range(nl):
        a = a0 + i * TAU / nl + rng.normal(0, .22); e = rng.uniform(.62, .92) * wide; d = np.array([math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), math.cos(e)]); L = H * rng.uniform(.23, .30); P, d1 = bend(ax[-1] - [0, 0, .03 * H] + d * R0 * .25, d, L, rng, int(26 * res), .10, .13); rr = np.interp(np.linspace(0, 1, len(P)), [0, .15, 1], [.60, .47, .33]) * R0
        V, bc, *_ = sweep(P, rr, int(34 * res), seed * 7 + i, 1.0); wd.add(V, bc, cap=True); T['limbs'].append((P, rr)); T['forks'].append((P[-1], d1, rr[-1], 1)); n2 = 3
        for j in range(n2 + 1):
            if j == n2: st = int(len(P) * .55); a2 = rng.uniform(0, TAU); p0, dd = P[st], unit(P[st + 1] - P[st]); L2 = H * rng.uniform(.10, .14)      # one that leaves half way along
            else: a2 = a + (j - 1) * rng.uniform(.75, 1.05); p0, dd = P[-1], d1; L2 = H * rng.uniform(.12, .18)
            e2 = rng.uniform(.85, 1.15); h = np.array([math.cos(a2), math.sin(a2), 0]); d2 = unit(h * math.sin(e2) + np.array([0, 0, math.cos(e2)]) * .9 + dd * .25); Q, d3 = bend(p0, d2, L2, rng, 12, -.05, .12); r2 = np.interp(np.linspace(0, 1, 12), [0, .2, 1], [.27, .205, .13]) * R0
            V, bc, *_ = sweep(Q, r2, int(16 * res), seed * 11 + 5 * i + j, .8); wd.add(V, bc, cap=True); T['limbs'].append((Q, r2)); T['forks'].append((Q[-1], d3, r2[-1], 2))
            for q in range(3):
                a3 = a2 + (q - 1) * rng.uniform(.7, 1.0); d4 = unit(np.array([math.cos(a3), math.sin(a3), rng.uniform(.35, .8)])); X, d5 = bend(Q[-1 if q != 1 else -3], d4, H * rng.uniform(.06, .095), rng, 7, .2, .12); r3 = np.linspace(.12, .05, 7) * R0; V, bc, *_ = sweep(X, r3, int(9 * res), seed + q, .5); wd.add(V, bc, cap=True); T['tips'].append((X[-1], d5, r3[-1])); T['limbs'].append((X, r3))
    return T

# ---------------------------------------------------------------- leaves: real outlines, folded on the midrib, hung on twigs
def blade(kind, L=1.0, droop=.25, fold=.28, rng=None):
    """One leaf along +x, face up. Returns V and quads/tris."""
    if kind == 'oval': s = np.array([0, .16, .40, .66, .86, 1.0]); w = np.array([.02, .20, .30, .25, .12, .0]) * 1.0
    elif kind == 'lance': s = np.array([0, .15, .42, .72, 1.0]); w = np.array([.015, .085, .115, .085, .0])
    elif kind == 'heart': s = np.array([-.10, .06, .30, .58, .84, 1.0]); w = np.array([.16, .37, .43, .32, .14, .0])
    else: s = np.array([0, .2, .5, .8, 1.0]); w = np.array([.02, .16, .20, .15, .0])
    z = -droop * np.clip(s, 0, 1) ** 2.0; k = len(s); V = np.r_[np.c_[s, w, z + fold * w], np.c_[s, 0 * s, z], np.c_[s, -w, z + fold * w]] * L; i = np.arange(k - 1)
    if kind == 'heart': V[k] = np.array([.04, 0, 0]) * L
    return V, [np.r_[np.c_[i + k, i + 1 + k, i + 1, i], np.c_[i + 2 * k, i + 1 + 2 * k, i + 1 + k, i + k]]]
def lobed(L=1.0, n=5):
    """A hand-shaped leaf: lobes from one point."""
    V, F, o = [], [], 0
    for j in range(n):
        a = (j - (n - 1) / 2) * 1.02; q = L * (1 - .10 * abs(j - (n - 1) / 2)); W_ = blade('oval', q, .30, .20)[0] * [1, .95, 1]; c, s = math.cos(a), math.sin(a); V.append(np.c_[W_[:, 0] * c - W_[:, 1] * s, W_[:, 0] * s + W_[:, 1] * c, W_[:, 2] + .004 * j]); F.append(blade('oval')[1][0] + o); o += len(W_)
    return np.concatenate(V), [np.concatenate(F)]
def spray(seed, kind, n=15, span=4.4, size=1.5):
    """A leafy twig end: leaves alternate along a forked twig, faces to the light. Lies along +x with +z up."""
    rng = np.random.default_rng(seed); g = Geo(seed); tw = []
    for j, a in enumerate((0.0, .75, -.8)):
        t = np.linspace(0, 1, 5); L = span * (.62 if j == 0 else .46); P = np.c_[t * L, 0 * t, .22 * L * np.sin(t * 2.2)] @ rotz(a).T + [0, 0, 0]; g.add(tube(P, [.06, .05, .04, .03, .015], 3), 'twig'); tw.append((P, a))
    for i in range(n):
        P, a = tw[i % 3]; u = rng.uniform(.25, 1.0); p = P[min(int(u * 4), 3)] * (1 - u * 4 % 1) + P[min(int(u * 4) + 1, 4)] * (u * 4 % 1); b = a + (1 if (i // 3) % 2 else -1) * rng.uniform(.5, 1.5) * (0.35 if u > .9 else 1); s = size * rng.uniform(.7, 1.15); tilt = rng.normal(0, .30, 2)
        V, F = lobed(s * .95) if kind == 'lobed' else blade(kind, s, rng.uniform(.12, .45), rng.uniform(.15, .45)); g.add((V, F), 'leaf', rotz(b) @ roty(tilt[0]) @ rotx(tilt[1]), p, rnd=rng.random())
    return g
def pinnate(seed, n=5, L=4.2):
    """Feather leaves (ash, acacia): rows of leaflets on a stalk."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for k in range(n):
        a = k * TAU / n + rng.normal(0, .25); t = np.linspace(0, 1, 8); l = L * rng.uniform(.7, 1.05); P = np.c_[t * l * .9, 0 * t, l * (.30 * np.sin(t * 2.0) - .22 * t ** 2)] @ rotz(a).T; g.add(tube(P, np.linspace(.05, .015, 8), 3), 'twig'); r = rng.random()
        for i in range(1, 8):
            for sg in (-1, 1): V, F = blade('lance2', l * .22 * (1 - .35 * abs(i / 7 - .45)), .25, .2); g.add((V, F), 'leaf', rotz(a + sg * 1.15) @ rotx(rng.normal(0, .25)), P[i], rnd=(r + rng.uniform(-.08, .08)) % 1)
    return g
def fern(seed, n=9, L=2.6):
    """A rosette of arching fronds; each frond is two rows of narrow leaflets."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for k in range(n):
        a = k * 2.4 + rng.normal(0, .2); l = L * rng.uniform(.65, 1.1); t = np.linspace(0, 1, 11); rise = rng.uniform(.55, 1.0); P = np.c_[l * t, 0 * t, l * (rise * t - .95 * rise * t ** 2.3)]; T = np.gradient(P, axis=0); w = l * .26 * np.sin(t * 2.75 + .32); r = rng.random(); A, B = P[:-1], P[:-1] + T[:-1] * .62
        for sg in (-1, 1): o = np.c_[T[:-1, 0] * .9, sg * w[:-1], -.16 * w[:-1]]; V = np.stack([A, B, B * .25 + A * .75 + o + T[:-1] * .25, A * .9 + B * .1 + o], 1).reshape(-1, 3); g.add((V, [np.arange(40).reshape(10, 4)[:, ::sg]]), 'fern', rotz(a), rnd=r)
        g.add(tube(P, np.linspace(.03, .008, 11), 3), 'fern', rotz(a), rnd=.95)
    return g
def rosette(seed, n=14, L=1.5, kind='brom'):
    """A bromeliad: stiff arching straps round a cup, flushed at the heart."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for k in range(n): a = k * 2.4; l = L * rng.uniform(.7, 1.1) * (1 - .4 * k / n); e = .5 + .75 * k / n; t = np.linspace(0, 1, 5); P = np.c_[l * t * math.cos(e), 0 * t, l * (t * math.sin(e) - .45 * t ** 2)]; w = .12 * L * np.array([.9, 1, .85, .5, .02]); V = np.r_[P + np.c_[0 * t, w, .4 * w], P, P + np.c_[0 * t, -w, .4 * w]]; i = np.arange(4); g.add((V, [np.r_[np.c_[i + 5, i + 6, i + 1, i], np.c_[i + 10, i + 11, i + 6, i + 5]]]), 'bloom' if k > n * .68 else 'fern', rotz(a), rnd=rng.random())
    return g
def orchid(seed):
    """Strap leaves and two arching sprays of small flowers."""
    rng = np.random.default_rng(seed); g = Geo(seed); r = (.05, .3, .55, .8)[seed % 4]
    for k in range(5): V, F = blade('lance', 1.0, .5, .3); g.add((V * [1, 1.6, 1], F), 'fern', rotz(k * 1.3) @ roty(-.5), rnd=.4)
    for q in range(3):
        a = rng.uniform(0, TAU); t = np.linspace(0, 1, 9); P = np.c_[1.5 * t ** 1.3, 0 * t, 1.5 * np.sin(t * 2.3)] @ rotz(a).T; g.add(tube(P, .02, 3), 'fern', rnd=.9)
        for i in range(3, 9):
            for j in range(5): V, F = blade('oval', .20, .1, .2); g.add((V, F), 'bloom', frames(unit(P[i] - P[0] + [0, 0, .4])[None], np.zeros(1))[0] @ rotz(j * TAU / 5) @ roty(-.25), P[i] + [0, 0, -.06], rnd=r)
    return g
def tuft(seed, n=26, L=.8, R_=.7, mat='grass'):
    rng = np.random.default_rng(seed); g = Geo(seed); a = rng.uniform(0, TAU, n); q = R_ * np.sqrt(rng.random(n)); p = np.c_[q * np.cos(a), q * np.sin(a), 0 * a]; l = L * rng.uniform(.5, 1.1, n)[:, None]; d = unit(np.c_[np.cos(a) * .5, np.sin(a) * .5, np.ones(n)] + rng.normal(0, .28, (n, 3))); s = unit(np.cross(d, rng.normal(size=(n, 3)))) * L * .055
    m = p + d * l * .55; e = p + d * l + np.c_[np.cos(a), np.sin(a), -.5 + 0 * a] * l * .28; V = np.stack([p - s, p + s, m + s * .8, m - s * .8, e], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; g.add((V, [i + np.array([[0, 1, 2, 3]]), i + np.array([[3, 2, 4]])]), mat, rnd='each'); return g
def vine(seed, L=13.0):
    """A hanging creeper: a few strands with small heart-shaped leaves. Hangs from z=0."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for _ in range(3):
        l = L * rng.uniform(.45, 1.0); k = 12; t = np.linspace(0, 1, k); o = rng.normal(0, .5, 2); P = np.c_[o[0] + .35 * np.sin(t * 5 + o[0] * 9) * t, o[1] + .35 * np.sin(t * 4 + o[1] * 9) * t, -l * t]; g.add(tube(P, np.linspace(.07, .025, k), 3), 'twig')
        for i in range(int(l * 2.0)): u = rng.random() ** .85 * (k - 1.01); j = int(u); p = P[j] + (P[j + 1] - P[j]) * (u - j); V, F = blade('heart', rng.uniform(.55, .95), .3, .2); g.add((V, F), 'leaf', rotz(rng.uniform(0, TAU)) @ roty(rng.uniform(.5, 1.2)), p, rnd=rng.random())
    return g
def rootlet(seed, L=16.0):
    """Bare hanging air roots."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for _ in range(6): l = L * rng.uniform(.4, 1); t = np.linspace(0, 1, 8); o = rng.normal(0, .8, 2); g.add(tube(np.c_[o[0] + .25 * np.sin(t * 4 + o[0]), o[1] + .25 * np.sin(t * 5 + o[1]), -l * t], np.linspace(.09, .02, 8), 4), 'twig')
    return g
def conk(seed):
    """A tier of bracket fungi. Grows out along +x."""
    rng = np.random.default_rng(seed); g = Geo(seed)
    for k in range(rng.integers(3, 6)):
        r = rng.uniform(.7, 1.9); a = np.linspace(-1.75, 1.75, 15); t = np.array([0, .45, .85, 1.0, .92, .4, 0]); h = np.array([.34, .30, .16, .03, -.05, -.10, -.16]); wob = 1 + .07 * np.sin(a * 5 + seed) ; P = np.stack([np.c_[r * q * np.cos(a) * wob, r * q * np.sin(a) * wob, np.full(15, r * z_)] for q, z_ in zip(t, h)]); g.add(grid(P[::-1]), 'conk', rotz(rng.normal(0, .25)), [-.15, rng.normal(0, 1.1), k * rng.uniform(.8, 1.3)], rnd=np.repeat(np.array([.1, .3, .9, .95, .6, .2])[::-1], 14))
    return g

LEAF_SETS = ['oval', 'lobed', 'heart', 'lance', 'pinnate', 'oval2']
def leaf_library():
    """Two sprays of each sort, in LEAF_SETS order: pick = 2 x sort + 0 or 1."""
    out = []
    for i, k in enumerate(LEAF_SETS):
        for j in range(2):
            s = 10 * i + j; out.append(spray(s, 'oval', 15, 4.2, 1.55) if k == 'oval' else spray(s, 'lobed', 9, 4.4, 1.35) if k == 'lobed' else spray(s, 'heart', 12, 4.4, 1.5) if k == 'heart' else spray(s, 'lance', 22, 4.6, 1.9) if k == 'lance' else pinnate(s) if k == 'pinnate' else spray(s, 'oval', 20, 4.2, 1.1))
    return out

def clump(seed, n=1000, r=10.0):
    """A rounded mass of foliage about 10 m in radius: single folded leaves on the skin of a few lobes, over a dark core."""
    rng = np.random.default_rng(900 + seed); g = Geo(seed); k = 9; c = np.c_[rng.normal(0, .42, (k, 2)), rng.uniform(-.05, .42, k)] * r; c[0] = 0; R_ = rng.uniform(.38, .58, k) * r; j = rng.integers(0, k, n); v = rng.normal(size=(n, 3)); v[:, 2] = np.abs(v[:, 2]) - .35; v = unit(v); p = c[j] + v * (R_[j] * rng.uniform(.82, 1.08, n))[:, None] * [1, 1, .72]
    up = unit(v * .8 + [0, 0, .6] + rng.normal(0, .30, (n, 3))); d = unit(np.cross(up, rng.normal(size=(n, 3)))); s = np.cross(up, d); L = rng.uniform(1.2, 2.3, n)[:, None]; e = p + d * L - up * L * .22; mid = p + d * L * .45; a = mid + s * L * .30 + up * L * .10; b = mid - s * L * .30 + up * L * .10; V = np.stack([p, a, e, b], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4; g.add((V, [np.r_[i + np.array([[0, 2, 1]]), i + np.array([[0, 3, 2]])]]), 'bough', rnd=np.tile(rng.random(n), 2))
    [g.add(ball(R_[q] * .86, 9, 6, (1, 1, .66)), 'bough', t=c[q], rnd=.15) for q in range(k)]; return g

def crown(T, rng, pad=.066, per=46, flat=.46):
    """Where the leaf sprays of a tree go: a shallow dome of them over every twig end. Returns local positions, rotations, scales, shade (0 underside, 1 top)."""
    P, U, S, Z = [], [], [], []; H = T['H']
    for p, d, r in T['tips']:
        a = pad * H * rng.uniform(.75, 1.2); n = int(per * (a / (pad * H)) ** 2); v = rng.normal(size=(n, 3)); v[:, 2] = np.abs(v[:, 2]) * 1.0 - .22; v = unit(v); rad = rng.uniform(.62, 1.04, n)[:, None]; P.append(p + v * rad * [a, a, a * flat]); U.append(v * [.75, .75, .6] + [0, 0, .75] + rng.normal(0, .22, (n, 3))); S.append(rng.uniform(.8, 1.3, n)); Z.append(np.clip(v[:, 2] * rad[:, 0], 0, 1))
    P, U, S, Z = map(np.concatenate, (P, U, S, Z)); return P, frames(U, rng.uniform(0, TAU, len(P))), S, Z
