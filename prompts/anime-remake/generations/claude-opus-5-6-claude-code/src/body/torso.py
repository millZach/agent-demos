"""arms (skin), undershirt, vest, belts, pouch"""
from kit import *

def gsurf(P, cu=False, cv=False):
    """a surface S(u,v,h) through a grid of points (nu,nv,3); u,v in 0..1, h along the normal"""
    m = grid(P, cu, cv); N = m.normals().reshape(P.shape); c = P.mean((0, 1)); nu, nv = P.shape[:2]
    def pick(G, u, v):
        x = np.asarray(u, float) * (nu if cu else nu - 1); y = np.asarray(v, float) * (nv if cv else nv - 1)
        i = np.floor(x).astype(int); j = np.floor(y).astype(int)
        if not cu: i = np.clip(i, 0, nu - 2)
        if not cv: j = np.clip(j, 0, nv - 2)
        a, b = (x - i)[..., None], (y - j)[..., None]; I = lambda q: q % nu; J = lambda q: q % nv
        return G[I(i), J(j)] * (1 - a) * (1 - b) + G[I(i + 1), J(j)] * a * (1 - b) + G[I(i), J(j + 1)] * (1 - a) * b + G[I(i + 1), J(j + 1)] * a * b
    # normals must point outwards from the middle line of the surface
    ax = P.mean(1 if cv or nv > nu else 0, keepdims=True); s = np.sign(((P - ax) * N).sum(-1).mean()) or 1
    return lambda u, v, h=0.: pick(P, u, v) + s * unit(pick(N, u, v)) * np.asarray(h, float)[..., None]

def region(b, keep):
    ix = np.nonzero(keep)[0]; ok = np.zeros(len(b.V), bool); ok[ix] = True
    m = M(b.V, [f for f in b.F if all(ok[i] for i in f)], b.W); return clean(m)

def arm_frame():
    o, e = H('upperarm_l'), H('lowerarm_l'); a = unit(e - o); L = np.linalg.norm(e - o)
    front = unit(A(0, -1, 0) - (A(0, -1, 0) @ a) * a); lat = np.cross(a, front); lat = lat if lat[2] > 0 else -lat
    return o, a, L, front, lat

def arms(b):
    """bare arm from shoulder to elbow with drawn muscles"""
    o, a, L, fr, lat = arm_frame()
    m = region(b, (b.V[:, 0] > .085) & (b.V[:, 2] > 1.02) & (wsum(b, 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb') < .5))
    fe, fw = H('lowerarm_l'), H('hand_l'); m = isocut(m, .55 - (m.V - fe) @ unit(fw - fe) / np.linalg.norm(fw - fe)); m = subdiv(subdiv(m)); R = m.V - o; t = (R @ a) / L; x, y = R @ fr, R @ lat; ph = np.arctan2(x, y)      # 0 outside, + front, - back
    m.V = smooth_vals(m, m.V, 30, keep=1 - sm(t, .84, .98)); N = m.normals(); dw = lambda p: np.abs((ph - p + np.pi) % (2 * np.pi) - np.pi)
    def bulge(tc, pc, tl, pw, h, skew=0., k=.8):
        q = 1 - ((t - tc) / tl) ** 2 - ((dw(pc + skew * (t - tc))) / pw) ** 2; return h * np.clip(q, 0, 1) ** k
    B = [bulge(.12, .15, .42, 1.45, .010), bulge(.60, 1.75, .36, .95, .0125), bulge(.46, -1.55, .40, 1.05, .0105, .5), bulge(.80, .55, .28, .55, .006)]
    d = np.max(B, 0); d = smooth_vals(m, d, 14); m.V = m.V + N * (d * sm(m.V[:, 0], .13, .19))[:, None]
    m.set('lw', 1.0); m.set('nb', .12 + .88 * sm(t, .66, .84))
    src = m; ls = []
    def on(ts, ps, w=1.0, tp=.45):
        ts = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(ts)), ts); ps = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(ps)), ps); P = []
        bv = src.bvh()
        for tt, pp in zip(ts, ps):
            d_ = lat * math.cos(pp) + fr * math.sin(pp); c = o + a * L * tt; q, n, k, dd = bv.ray_cast(Vector(c + d_ * .2), Vector(-d_)); P.append(np.array(q if q else c))
        P = smooth_line(np.array(P), 3); ls.append(polyline(P, w, tp, src=src))
    on([.02, .18, .36, .50], [1.35, 1.15, .72, .30], .9)          # front edge of the shoulder cap
    on([.10, .30, .52], [-1.25, -.95, -.10], .8)                  # back edge
    on([.42, .62, .84], [.92, .86, 1.02], .75)                    # between biceps and outer arm
    on([.62, .80], [-1.1, -.75], .55)                              # triceps end
    return join([m] + ls)
def smooth_line(P, n):
    for _ in range(n): P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    return P

def torso_base(b, it=6):
    m = region(b, (b.V[:, 2] > .86) & (b.V[:, 2] < 1.58) & (np.abs(b.V[:, 0]) < .27)); m = subdiv(m); return smooth(m, it)

def tank(b):
    m = torso_base(b, 3); x = np.abs(m.V[:, 0]); z = m.V[:, 2]
    f = np.minimum.reduce([.158 - x - .016 * sm(z, 1.36, 1.42), z - .93, 1.512 - z + .30 * (m.V[:, 1] + .02)])
    m = isocut(m, f); m.V += m.normals() * .004
    # pull folds at waist and armpit, tapering from their start
    def fold(p0, p1, w, h):
        p0, p1 = A(*p0), A(*p1); d = p1 - p0; L = np.linalg.norm(d); d /= L; r = m.V - p0; t = r @ d / L; q = np.linalg.norm(r - (r @ d)[:, None] * d, axis=1)
        ww = w * (.35 + .65 * np.clip(t, 0, 1)); return h * np.exp(-(q / ww) ** 2) * sm(t, 0, .12) * sm(1 - t, 0, .7)
    dz = 0
    for s in (1, -1):
        for p0, p1, w, h in (((.150, -.05, 1.27), (.05, -.13, 1.19), .011, .006), ((.150, -.03, 1.25), (.09, -.11, 1.12), .010, .006), ((.14, .0, 1.02), (.04, -.13, 1.08), .011, .006), ((.14, -.02, 1.04), (.06, -.12, 1.13), .010, .005), ((.14, .02, 1.03), (.05, .07, 1.10), .011, .006), ((.148, .02, 1.26), (.06, .08, 1.17), .012, .006)):
            dz = dz + fold((p0[0] * s, *p0[1:]), (p1[0] * s, *p1[1:]), w, h)
    m = subdiv(m) if len(m.V) < 9000 else m
    dz = 0
    for s in (1, -1):
        for p0, p1, w, h in (((.150, -.05, 1.27), (.05, -.13, 1.19), .010, .007), ((.150, -.03, 1.25), (.09, -.11, 1.12), .009, .007), ((.14, .0, 1.02), (.04, -.13, 1.08), .010, .007), ((.14, -.02, 1.04), (.06, -.12, 1.13), .009, .006), ((.14, .02, 1.03), (.05, .07, 1.10), .010, .007), ((.148, .02, 1.26), (.06, .08, 1.17), .011, .007)):
            dz = dz + fold((p0[0] * s, *p0[1:]), (p1[0] * s, *p1[1:]), w, h)
    m.V += m.normals() * np.asarray(dz)[:, None]
    hem = [L for L, c in loops(m) if c]; pipes = []; bv = m.bvh()
    for s in (1, -1):
        for y0, P2, w in ((-1, ((.138, 1.262), (.095, 1.225), (.052, 1.205)), .8), (-1, ((.138, 1.235), (.105, 1.180), (.082, 1.125)), .7), (-1, ((.132, 1.025), (.088, 1.050), (.040, 1.072)), .8), (-1, ((.132, 1.048), (.098, 1.085), (.070, 1.125)), .65), (1, ((.130, 1.035), (.09, 1.065), (.045, 1.09)), .8), (1, ((.138, 1.245), (.10, 1.21), (.06, 1.175)), .8), (-1, ((.012, 1.03), (.016, 1.10), (.008, 1.17)), .35 if s > 0 else 0)):
            if not w: continue
            R = []
            for px, pz in catmull(np.array(P2), 10):
                q, nn, *_ = bv.ray_cast(Vector((px * s, .5 * y0, pz)), Vector((0, -y0, 0)))
                if q: R.append(np.array(q) + np.array(nn) * .0012)
            pipes.append(polyline(np.array(R), w, .6, src=m))
    for L in hem[:4]:
        P = m.V[L]
        if P[:, 2].mean() > 1.1: pipes.append(cord(m, L, .0032, 0))
    return join([m] + pipes)

def cord(m, L, r, C, closed=True, step=.008, n=6, out=0.):
    """a round cord along border points L of m, carrying the same weights"""
    P = m.V[L]; W = m.W[L]; Q = np.concatenate([P, P[:1]]) if closed else P; Wq = np.concatenate([W, W[:1]]) if closed else W
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); k = max(6, int(d[-1] / step)); s = np.linspace(0, d[-1], k + 1)
    P2, W2 = interp(s, d, Q), interp(s, d, Wq)
    if closed:
        P2, W2 = P2[:-1], W2[:-1]
        for _ in range(3): P2 = P2 * .5 + (np.roll(P2, 1, 0) + np.roll(P2, -1, 0)) * .25
    else: P2 = smooth_line(P2, 3)
    t = tube(P2, circ(r, n), closed=closed, C=C); t.W = np.repeat(W2, n, 0).astype(np.float32); t.set('lw', .7); return t

VEST = dict(cloth=0, inside=1, brass=2, mark=3)
def vest_sheet(b):
    m = torso_base(b, 22); V = m.V; x = np.abs(V[:, 0]); y, z = V[:, 1], V[:, 2]
    # hang away from the ribs towards the hem
    c = A(0, -.02, 0); out = unit((V - c) * A(1, 1, 0)); N = unit(m.normals())
    h = sm(z, 1.36, 1.14); m.V = V + N * (.010 * (1 - h) + .004)[:, None] + out * (.012 + .022 * h)[:, None] * sm(z, 1.46, 1.36)[:, None]
    # outside the undershirt everywhere
    ref = torso_base(b, 3); bv = ref.bvh()
    for k in range(3):
        for i, p in enumerate(m.V):
            q, nn, _, _ = bv.find_nearest(Vector(p)); q, nn = np.array(q), np.array(nn); s_ = (p - q) @ nn; need = .0125
            if s_ < need: m.V[i] = p + nn * (need - s_)
        smooth(m, 4 if k < 2 else 2)
    # broad soft drawn folds from the shoulder and under the arm
    V = m.V; x = np.abs(V[:, 0]); y, z = V[:, 1], V[:, 2]
    fold = .0035 * np.sin(x * 34 + (1.4 - z) * 9) * sm(z, 1.30, 1.15) * sm(y, -.02, .06) + .002 * np.sin((z - 1.1) * 45 + x * 30) * sm(x, .125, .15) * sm(z, 1.32, 1.2)
    m.V += N * fold[:, None]
    V = m.V; x = np.abs(V[:, 0]); y, z = V[:, 1], V[:, 2]
    hem = 1.135 + .03 * sm(y, -.06, .06) - .012 * np.exp(-(x / .05) ** 2) * (y > 0) - .028 * sm(x, .12, .03) * (y < 0)
    opn = np.where(y < -.03, x - (.040 + .040 * sm(z, 1.42, 1.14)), 1.)
    arm = .178 - x + .010 * sm(z, 1.42, 1.30)
    nk = np.hypot(V[:, 0], y + .016) - .078 - .036 * sm(-y, .010, .050)      # wide at the throat: hidden under the scarf
    return isocut(m, np.minimum.reduce([z - hem, opn, arm, 1.53 - z, np.where(z > 1.40, nk, 1.)]))

def seen_inside(wr, p, r):
    """rays that see point p from the front over the rim of the wrap, though the wrap lies outside of it"""
    if wr.ray_cast(Vector(p), Vector(r))[0] is None: return 0
    n = 0
    for az in (-40, -20, 0, 20, 40):
        for el in (0, 15, 30):
            c = math.cos(math.radians(el)); a = math.radians(az); n += wr.ray_cast(Vector(p) - Vector(r) * .004, Vector((math.sin(a) * c, -math.cos(a) * c, math.sin(math.radians(el)))))[0] is None
    return n

def vest(b):
    m = subdiv(vest_sheet(b)); z = m.V[:, 2]; import scarf; wr = scarf.wraps(b).bvh(); r_ = unit((m.V - A(0, -.016, 0)) * A(1, 1, 0))
    k_ = [i for i in np.nonzero((m.V[:, 1] < .0) & (z > 1.38))[0] if seen_inside(wr, m.V[i], r_[i])]; print('vest seen inside the scarf:', len(k_), 'points', m.V[k_].min(0).round(3) if k_ else '', m.V[k_].max(0).round(3) if k_ else ''); assert not k_
    up = BI['upperarm_l'], BI['upperarm_r']; cv = BI['clavicle_l'], BI['clavicle_r']; W = smooth_vals(m, m.W.astype(float), 16)
    for u, c_ in zip(up, cv): W[:, c_] += W[:, u] * .30; W[:, BI['spine_03']] += W[:, u] * .25; W[:, u] *= .45
    m.W = W.astype(np.float32)
    # hem swings on its own short chains
    s = sm(z, 1.31, 1.17) * .85; lowr = sm(z, 1.25, 1.16)
    x, y = m.V[:, 0], m.V[:, 1]; wb = sm(y, -.05, .06); wl = sm(x, -.05, .05); g = [(1 - wb) * wl, (1 - wb) * (1 - wl), wb]
    m.W = m.W * (1 - s)[:, None]
    for i, q in enumerate(g):
        m.W[:, BI['dyn_vest_%02d_0' % i]] += s * q * (1 - lowr); m.W[:, BI['dyn_vest_%02d_1' % i]] += s * q * lowr
    sheet = m; out = [solid(m, .007, 0)]; n = len(m.F); out[0].C = [0] * n + [1] * n + [0] * (len(out[0].F) - 2 * n)
    for L, c in loops(sheet):
        if len(L) > 20: out.append(cord(sheet, L, .0052, VEST['brass'], c, n=8))
    # stand-up collar: stands free behind the neck, sinks under the scarf at the sides and ends there
    bv = sheet.bvh(); n_ = 73; an = np.linspace(-86, 86, n_); e = np.abs(an); th = np.radians(an) + np.pi / 2; R_ = .104 + .020 * sm(e, 12, 50) - .010 * sm(e, 62, 86); base = []
    for t, r in zip(th, R_):
        for d_ in np.arange(0, .05, .003):
            q, *_ = bv.ray_cast(Vector(((r + d_) * math.cos(t), -.014 + (r + d_) * math.sin(t), 1.7)), Vector((0, 0, -1)))
            if q: break
        base.append(np.array(q))
    base = smooth_line(np.array(base), 10); rad = unit((base - A(0, -.014, 0)) * A(1, 1, 0)); hh = np.maximum(1.534 - base[:, 2], .018); hh = smooth_line(hh.reshape(-1, 1).copy(), 10)[:, 0]; hh = hh * (1 - sm(e, 48, 80)) + .004
    fl = .024 * (1 - sm(e, 45, 90)); rows = [base - A(0, 0, .010) - rad * .001]
    for q in np.linspace(.06, 1, 10): rows.append(base + rad * (.002 + fl * q ** 1.7)[:, None] + np.outer(hh * q, A(0, 0, 1)))
    # the wrap never comes through: push the free part of the collar outside the scarf, evenly
    Rw = np.array(rows); need = np.zeros(n_)
    for i in range(n_):
        if e[i] > 66: continue
        for k in range(1, len(rows)):
            for d_ in np.arange(0, .05, .002):
                p = Rw[k, i] + rad[i] * d_; q, nn, *_ = wr.find_nearest(Vector(p))
                if (p - np.array(q)) @ np.array(nn) > .011: break
            need[i] = max(need[i], d_)
    need = np.array([need[max(0, i - 3):i + 4].max() for i in range(n_)]); need = smooth_line(need.reshape(-1, 1), 14)[:, 0]
    for k in range(1, len(rows)): Rw[k] += rad * (need * sm(k / (len(rows) - 1), 0, .30))[:, None]
    # nothing of it may be seen inside the wrap from the front, over its rim
    seen = 0
    for i in range(n_):
        for k in (len(rows) - 1, len(rows) // 2):
            if e[i] < 50: continue
            seen += seen_inside(wr, Rw[k, i], rad[i])
    print('collar pushed out by up to', round(need.max(), 4), '| rays that see it inside the wrap', seen); assert seen == 0, 'collar shows inside the scarf'; rows = list(Rw); nr = len(rows); c = grid(Rw, C=0)
    if (c.normals() * np.tile(rad, (nr, 1))).sum() < 0: c.flip()
    c.W = np.tile(sheet.sample(base), (nr, 1)).astype(np.float32); so = solid(c, .007, 0); so.C = [0] * len(c.F) + [1] * len(c.F) + [0] * (len(so.F) - 2 * len(c.F)); out.append(so)
    out.append(cord(c, border_walk(None, n_, nr), .0046, VEST['brass'], False, n=8)); k = (nr - 3) * n_; out.append(polyline(c.V[k + 3:k + n_ - 3] + rad[3:-3] * .0006, .5, .05, W=c.W[k + 3:k + n_ - 3]))
    # seams, stitching, mark
    def proj(P2, back=True, h=.0006, ref=None):
        R = []
        for px, pz in P2:
            q, nn, *_ = bv.ray_cast(Vector((px, .6 if back else -.6, pz)), Vector((0, -1 if back else 1, 0))); R.append(np.array(q) + np.array(nn) * h * (1 if (nn.y > 0) == back else -1) if q else A(np.nan, 0, 0))
        R = np.array(R); return R[~np.isnan(R[:, 0])]
    g = lambda *p: catmull(np.array(p), 10); ls = []
    ls.append((proj(g((-.17, 1.330), (-.09, 1.306), (0, 1.296), (.09, 1.306), (.17, 1.330))), 1.0))
    ls.append((proj(g((-.17, 1.324), (-.09, 1.300), (0, 1.290), (.09, 1.300), (.17, 1.324))), .45))
    for s_ in (1, -1):
        ls.append((proj(g((.078 * s_, 1.303), (.070 * s_, 1.25), (.066 * s_, 1.18))), .9)); ls.append((proj(g((.055 * s_, 1.23), (.047 * s_, 1.19), (.045 * s_, 1.165))), .6))
        ls.append((proj(g((.17 * s_, 1.385), (.12 * s_, 1.372), (.055 * s_, 1.38)), False), .8)); ls.append((proj(g((.115 * s_, 1.37), (.118 * s_, 1.27), (.112 * s_, 1.15)), False), .7))
        ls.append((proj(g((.150 * s_, 1.29), (.120 * s_, 1.265), (.098 * s_, 1.262)), False), .6))
    out += [polyline(p, w, .15, src=sheet) for p, w in ls if len(p) > 4]
    out += [mark(proj, sheet)]
    return join(out)
def W0sample(s, P): return s.sample(P)
def border_walk(L, n, rows):
    """left edge up, along the top, right edge down (point numbers of a rows x n grid)"""
    return [r * n for r in range(1, rows)] + [(rows - 1) * n + i for i in range(1, n)] + [r * n + n - 1 for r in range(rows - 2, 0, -1)]

def ribbon2(P, w):
    """flat strip round a 2D line, w: half width per point"""
    P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1); return P + n * w[:, None], P - n * w[:, None]
def mark(proj, src):
    """embroidered sign on the yoke: an open ring with a breaking wave (his own mark)"""
    ms = []; c = A(0, 1.351)
    def strip(P, w):
        a, b_ = ribbon2(P, w); X = proj(a, h=.0016); Y = proj(b_, h=.0016); assert len(X) == len(P) == len(Y), 'the sign does not lie on the vest'
        m = grid(np.stack([X, Y]), C=VEST['mark']); m.set('lw', .35); ms.append(m)
    t = np.radians(np.linspace(-205, 78, 60)); s = np.linspace(0, 1, 60); strip(c + .031 * np.stack([np.cos(t), np.sin(t)], 1), .0006 + .0042 * np.sin(np.pi * s) ** .6)
    for k, (x0, h, L, u) in enumerate(((-.024, -.004, .046, .012), (-.019, -.014, .036, .008))):
        q = np.linspace(0, 1, 40); P = c + A(x0, h) + np.stack([q * L, u * np.sin(q * 3.6 - .2)], 1); strip(P, .0004 + .0031 * np.sin(np.pi * np.sqrt(q)) ** .8)
    a = np.radians(np.linspace(150, -120, 40)); q = np.linspace(0, 1, 40); r = .0095 * (1 - .72 * q); strip(c + A(.008, .011) + np.stack([r * np.cos(a), r * np.sin(a)], 1), .0004 + .0022 * np.sin(np.pi * np.sqrt(q)) ** .8)
    m = join(ms); m.W = src.sample(m.V); m.F = [f if fnorm(m, f)[1] > 0 else f[::-1] for f in m.F]; return m
def fnorm(m, f): return np.cross(m.V[f[1]] - m.V[f[0]], m.V[f[2]] - m.V[f[0]])

# ---------- belts ----------
def ring(b, zc, off, n=96, tilt=None, dz=.02, yc=-.02):
    """tight line round the waist at height zc(theta): theta 0 = left (+X), 90 = back"""
    th = np.arange(n) * 2 * np.pi / n; z = np.full(n, float(zc)) if tilt is None else zc + tilt(th); V = b.V[(np.abs(b.V[:, 0]) < .2)]; P = []
    for t, zz in zip(th, z):
        s = V[np.abs(V[:, 2] - zz) < dz][:, :2] - A(0, yc); u = np.stack([np.cos(th), np.sin(th)], 1); h = (s @ u.T).max(0); c = np.cos(th - t); r = np.min(np.where(c > .05, h / np.maximum(c, .05), 9)); P.append((math.cos(t) * r, yc + math.sin(t) * r, zz))
    P = np.array(P)
    for _ in range(4): P = P * .5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * .25
    rad = unit((P - A(0, yc, 0)) * A(1, 1, 0)); return P + rad * np.asarray(off if np.isscalar(off) else off(th)[:, None]), rad

BELT = dict(leather=0, light=1, brass=2)
def buckle(S, u, v, w, h, r=.0032, prong=True, lift=.006, bone=None, C=2):
    """brass frame lying on a surface S(u,v,h); w along u, h along v in metres (S already measured in metres)"""
    pr = rrect(w, h, min(w, h) * .22, 3); P = S(u + pr[:, 0], v + pr[:, 1], np.full(len(pr), lift)); out = [tube(P, rrect(r * 2, r * 2, r * .6, 1), closed=True, C=C)]
    if prong: P = S(np.full(5, u), v + np.linspace(-h * .55, h * .5, 5), lift + .0025 * np.array([1, 1.2, 1.4, 1.2, .8])); out.append(tube(P, circ(r * .75, 6), C=C))
    m = join(out); m.set('lw', .7); return m

def belts(b, pants_r=.0):
    out = []; th = np.arange(96) * 2 * np.pi / 96
    P, rad = ring(b, .992, .017, tilt=lambda t: .006 * np.sin(t))
    up = A(0, 0, 1); m = tube(P, rrect(.054, .007, .0028, 1), up=up, closed=True, C=0); out.append(m)
    G = np.stack([P + up * z + rad * .0036 for z in np.linspace(-.027, .027, 5)], 1); per = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum(); Sg = gsurf(G, cu=True)
    S = lambda u, v, h=0.: Sg((u / per) % 1.0, np.clip(v / .054 + .5, 0, 1), h)
    front = .75 * per          # theta 270
    for vz in (-.0205, .0205): p = S(np.linspace(0, per, 97), np.full(97, vz), .0004); out.append(polyline(p, .5, .01))
    out.append(buckle(S, front, 0, .062, .070, .0042, False, .0075)); 
    q = S(front + np.array([-.030, -.015, .0, .012, .026]), np.zeros(5), .0085 + np.array([0, .003, .004, .004, .002])); out.append(tube(q, circ(.0034, 6), C=2))
    # tongue of the belt past the buckle and its keeper
    out.append(panel(lambda u, v, h: S(u, v, h), front + .026, front + .135, -.024, .024, .0065, .002, 10, 6, bm=None, C=0, shape=lambda s, t: (np.where(s > .5, s - (np.abs(t - .5) * 2) ** 2.2 * .13 * sm(s, .6, 1), s), t)))
    out.append(panel(S, front + .078, front + .092, -.031, .031, .0105, .002, 2, 6, C=1))
    for k in (.047, .060, .108, .121): out.append(dot(S, front + k, 0, .0026, .0068))
    # loops of the trousers
    for a in (.10, .32, .50, .97, .62): out.append(panel(S, a * per - .007, a * per + .007, -.034, .034, .0058, .002, 2, 6, C=1))
    for x in out: x.rigid('pelvis'); 
    m0 = join(out); s = sm(m0.V[:, 2], .97, 1.03) * .5; m0.W[:, BI['pelvis']] = 1 - s; m0.W[:, BI['spine_01']] = s
    # second belt, hanging low over one hip
    P2, rad2 = ring(b, .940, lambda t: .030 + .016 * np.cos(t + .5), tilt=lambda t: -.040 * np.cos(t + .35) - .010 * np.sin(2 * t), dz=.03)
    o2 = [tube(P2, rrect(.034, .006, .0024, 1), up=A(0, 0, 1), closed=True, C=1)]
    G2 = np.stack([P2 + up * z + rad2 * .003 for z in np.linspace(-.017, .017, 5)], 1); per2 = np.linalg.norm(np.roll(P2, -1, 0) - P2, axis=1).sum(); Sg2 = gsurf(G2, cu=True)
    S2 = lambda u, v, h=0.: Sg2((u / per2) % 1.0, np.clip(v / .034 + .5, 0, 1), h); f2 = .84 * per2
    o2.append(buckle(S2, f2, 0, .038, .044, .0033, False, .006)); o2.append(tube(S2(f2 + np.array([-.018, 0, .017]), np.zeros(3), .0075 + np.array([0, .002, 0])), circ(.0026, 6), C=2))
    for vz in (-.012, .012): o2.append(polyline(S2(np.linspace(0, per2, 97), np.full(97, vz), .0004), .4, .01))
    for k in range(9): o2.append(dot(S2, f2 - .06 - k * .035, 0, .0036, .0045, 2))
    # short strap end hanging from the buckle
    p0 = S2(np.array([f2 + .024]), np.array([0.]), np.array([.004]))[0]; rd = unit((p0 - A(0, -.02, p0[2]))); k = np.linspace(0, 1, 12)[:, None]; tg = np.cross(A(0, 0, 1), rd)
    Q = p0 + A(0, 0, -.15) * k + rd * (.010 * np.sin(k * 2.6) + .006) + tg * .018 * k ** 1.5
    st = tube(Q, rrect(.030, .0048, .002, 1), up=tg, C=1, scale=np.stack([np.where(k[:, 0] > .9, .62, 1), np.ones(12)], 1)); st.W = np.zeros((len(st.V), len(BONES)), np.float32)
    kk = np.repeat(k[:, 0], len(st.V) // 12); st.W[:, BI['dyn_strap_00_0']] = 1 - sm(kk, .3, .7); st.W[:, BI['dyn_strap_00_1']] = sm(kk, .3, .7)
    for x in o2: x.rigid('pelvis')
    tip = panel(lambda u, v, h: Q[-2] + tg * u[..., None] + A(0, 0, -1) * v[..., None] + rd * (h[..., None]), -.0155, .0155, -.004, .020, .0052, .0015, 3, 3, C=2, base=-.0052, shape=lambda s, t: (.5 + (s - .5) * (1 - .55 * sm(t, .35, 1)), t)); tip.W[:, BI['dyn_strap_00_1']] = 1; o2.append(tip)
    # pouch on the right hip, towards the back
    a = 158 * math.pi / 180; i = int(a / (2 * np.pi) * 96); c0, rn = P[i] + A(0, 0, -.068), unit(rad[i]); sx = np.cross(A(0, 0, 1), rn)
    F = lambda u, v, h: c0 + sx * u[..., None] + A(0, 0, 1) * v[..., None] + rn * (h - 1.9 * u ** 2 + .004)[..., None]
    pb = [panel(F, -.044, .044, -.052, .045, .040, .012, 6, 6, C=0, shape=lambda s, t: (.5 + (s - .5) * (1 - .10 * sm(t, 1, 0)), t)),
          panel(F, -.0475, .0475, -.006, .052, .0455, .006, 8, 6, C=1, shape=lambda s, t: (s, 1 - (1 - t) * (1 - .22 * (2 * np.abs(s - .5)) ** 2))),
          panel(F, -.008, .008, -.034, .014, .0485, .002, 2, 6, C=0), dot(lambda u, v, h=0.: F(np.asarray(u, float), np.asarray(v, float), np.asarray(h, float)), 0, -.022, .0062, .049, 2)]
    for x in pb: x.rigid('pelvis'); x.set('lw', .8)
    return join([m0, st] + o2 + pb), dict(ring=P, ring2=P2)

def dot(S, u, v, r, h, C=0):
    """a small round stud on a surface"""
    k = 10; a = np.arange(k) * 2 * np.pi / k; V = []
    for q, e in ((1., -.002), (1., .0), (.75, r * .35), (.0, r * .5)):
        V.append(S(u + r * q * np.cos(a), v + r * q * np.sin(a), np.full(k, h + e)))
    m = weld(grid(np.array(V), False, True, C), 1e-6); m = orient(m); m.a = {}; m.set('lw', .5); return m
