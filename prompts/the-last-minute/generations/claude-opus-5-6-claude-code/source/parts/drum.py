"""The year drums. Owner: drum.
year(y, lod, c) -> object at the origin (front cap centre at 0,0,0, length along +Y). lod: 'hero' 'still' 'wall' 'far'.
digit_loops(ch, levels, step) / WIDTH, PITCH: the numerals, for anyone who has to stamp the same digits elsewhere (see stamp())."""
from common import *
import datetime
from mathutils.geometry import delaunay_2d_cdt

# ------------------------------------------------------------------ numerals: strokes and arcs of constant width, 1.5 m tall
HW, CA, CH, PITCH = .110, .262, .640, .885      # half stroke, half width and half height of the centre lines, distance between digits
def _arc(cx, cz, r, a0, a1, n=None):
    n = n or max(3, int(abs(a1 - a0) / 5) + 1); a = np.radians(np.linspace(a0, a1, n)); return [(cx + r * math.cos(k), cz + r * math.sin(k)) for k in a]
def _bowl(top, bot, a, a0=0, a1=360):
    """closed rounded loop from z=bot to z=top"""
    p = _arc(0, top - a, a, 0, 180) + _arc(0, bot + a, a, 180, 360); return p + [p[0]]
def _paths(ch):
    a, h = CA, CH; zm = .045
    if ch == '0': return [_bowl(h, -h, a)]
    if ch == '1': return [[(-.20, h - .235), (.075, h), (.075, -h)]]
    if ch == '2':
        c = np.array([0, h - a]); p = np.array([-a, -h]); v = c - p; d = math.hypot(*v); e = math.degrees(math.atan2(-v[1], -v[0]) + math.acos(a / d)); e = e if e < 180 else e - 360
        return [_arc(0, h - a, a, 168, e) + [(-a, -h), (a + .005, -h)]]
    if ch == '3': return [_arc(0, h - a + .004, a - .012, 160, 0) + _arc(0, zm + a - .004, a - .012, 0, -90) + [(-.085, zm)], [(-.085, zm)] + _arc(0, zm - a, a, 90, 0) + _arc(0, -h + a, a, 0, -162)]
    if ch == '4': return [[(.135, -h), (.135, h), (-a - .01, -.235), (a + .02, -.235)]]
    if ch == '5': t = .175; return [[(a - .02, h), (-a + .035, h), (-a + .012, t - a + .105)] + _arc(0, t - a, a, 146, 0) + _arc(0, -h + a, a, 0, -162)]
    if ch in '69':
        t = .150; p = [_bowl(t, -h, a), _arc(0, h - a, a, 18, 180) + [(-a, -h + a)]]
        return p if ch == '6' else [[(-x, -z) for x, z in q] for q in p]
    if ch == '7': return [[(-a, h), (a, h), (-.085, -h)]]
    if ch == '|': return [[(0, -.42), (.02, .42)]]
    if ch == ' ': return []
    if ch == '8': return [_bowl(h, zm, a - .018), _bowl(zm, -h, a)]
def _dist(P, S):
    """distance and direction from the centre line; P (n,2), S (m,4)"""
    A, B = S[:, :2], S[:, 2:]; AB = B - A; L2 = np.maximum((AB ** 2).sum(1), 1e-12); D = np.empty(len(P)); G = np.empty((len(P), 2))
    for i in range(0, len(P), 20000):
        p = P[i:i + 20000, None]; k = np.clip(((p - A) * AB).sum(-1) / L2, 0, 1)[..., None]; q = p - (A + k * AB); d = np.sqrt((q ** 2).sum(-1)); j = d.argmin(1); r = np.arange(len(j)); D[i:i + 20000] = d[r, j]; G[i:i + 20000] = q[r, j] / np.maximum(d[r, j], 1e-9)[:, None]
    return D, G
def _march(F, lv):
    """closed loops of grid points (in grid units) where F crosses lv"""
    A = F > lv; m = A[:-1, :-1] * 1 + A[1:, :-1] * 2 + A[1:, 1:] * 4 + A[:-1, 1:] * 8; link = {}
    E = {1: ((3, 0),), 2: ((0, 1),), 3: ((3, 1),), 4: ((1, 2),), 5: ((3, 0), (1, 2)), 6: ((0, 2),), 7: ((3, 2),)}; E.update({15 - k: v for k, v in E.items() if k != 5}); E[10] = ((0, 1), (3, 2))
    for i, j in zip(*np.nonzero((m > 0) & (m < 15))):
        key = ((0, i, j), (1, i + 1, j), (0, i, j + 1), (1, i, j))
        for a, b in E[int(m[i, j])]: link.setdefault(key[a], []).append(key[b]); link.setdefault(key[b], []).append(key[a])
    def pt(k):
        o, i, j = k; a = F[i, j]; b = F[i + 1, j] if o == 0 else F[i, j + 1]; f = (lv - a) / (b - a); return (i + f, j) if o == 0 else (i, j + f)
    out, seen = [], set()
    for s in link:
        if s in seen: continue
        loop, prev, cur = [s], None, s; seen.add(s)
        while True:
            nx = [k for k in link[cur] if k != prev and k not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; seen.add(cur); loop.append(cur)
        if len(loop) > 6: out.append(np.array([pt(k) for k in loop], float))
    return out
_DL = {}
def digit_loops(ch, levels, step):
    """[(level index, points (n,2), outward direction (n,2))]: outlines at signed distances from the stroke edge (minus = inside the stroke)"""
    key = (ch, tuple(levels), step)
    if key in _DL: return _DL[key]
    S = np.array([(*p[i], *p[i + 1]) for p in _paths(ch) for i in range(len(p) - 1)]); g = .009; x = np.arange(-.47, .47, g); z = np.arange(-.84, .84, g)
    X, Z = np.meshgrid(x, z, indexing='ij'); F = _dist(np.stack([X.ravel(), Z.ravel()], 1), S)[0].reshape(X.shape); out = []
    for li, d in enumerate(levels):
        for lp in _march(F, HW + d):
            p = np.stack([x[0] + lp[:, 0] * g, z[0] + lp[:, 1] * g], 1)
            for _ in range(2): D, G = _dist(p, S); p = p - (D - HW - d)[:, None] * G
            q = np.vstack([p, p[:1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); n = max(10, int(round(s[-1] / step))); u = np.linspace(0, s[-1], n, endpoint=False)
            p = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1); D, G = _dist(p, S); p = p - (D - HW - d)[:, None] * G; out.append((li, p, _dist(p, S)[1]))
    _DL[key] = out; return out

# ------------------------------------------------------------------ geometry bag: every vertex carries its own normal, so nothing looks faceted
def vnorm(V, F):
    N = np.zeros_like(V); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a)
    if F.shape[1] == 4: n = np.cross(V[F[:, 2]] - a, V[F[:, 3]] - b)
    for k in range(F.shape[1]): np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
def flat(V, F):
    """split every face so that its edges are crisp"""
    F = np.asarray(F); k = F.shape[1]; v = np.asarray(V, float)[F].reshape(-1, 3); f = np.arange(len(v)).reshape(-1, k); return v, f, vnorm(v, f)
def lathe(prof, seg=24, sharp=True):
    """turned part round the -Y axis (it points at the viewer): profile [(r, height above the surface), ...]. Crisp along the profile, smooth around"""
    a = np.arange(seg) * 2 * math.pi / seg; c, s = np.cos(a), np.sin(a); V, F, N, n = [], [], [], 0
    for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
        L = math.hypot(r1 - r0, h1 - h0) or 1; nr, nh = (h1 - h0) / L, -(r1 - r0) / L
        for r, h in ((r0, h0), (r1, h1)): V.append(np.stack([r * c, np.full(seg, -h), r * s], 1)); N.append(np.stack([nr * c, np.full(seg, -nh), nr * s], 1))
        j = np.arange(seg); k = (j + 1) % seg; F.append(np.stack([n + j, n + k, n + seg + k, n + seg + j], 1)); n += 2 * seg
    return np.concatenate(V), np.concatenate(F), np.concatenate(N)
def hexhead(af=.065, h=.04, wash=1.0):
    """hexagon bolt head with chamfer, on a washer; points at -Y"""
    R = af / math.sqrt(3); a = np.radians(np.arange(6) * 60 + 30); top, sh = -h - .006, -(h * .84 + .006)
    ring = lambda r, y: np.stack([r * np.cos(a), np.full(6, y), r * np.sin(a)], 1)
    V = np.concatenate([ring(R, 0), ring(R, sh), ring(R * .86, top), [[0, top, 0]]]); j = np.arange(6); k = (j + 1) % 6
    q = np.concatenate([np.stack([j, k, 6 + k, 6 + j], 1), np.stack([6 + j, 6 + k, 12 + k, 12 + j], 1)]); t = np.stack([12 + j, 12 + k, np.full(6, 18)], 1); A = [flat(V, q), flat(V, t)]
    if wash: A.append(lathe([(R * 1.32 * wash, 0), (R * 1.32 * wash, .006), (R * .8, .0075)], 20))
    return A
def bead(P, w=.024, h=.008, pitch=.008, per=3, across=6, key=0, up=(0, -1, 0), closed=False):
    """weld bead with overlapping ripples along the points P (n,3)"""
    P = np.asarray(P, float); q = np.vstack([P, P[:1]]) if closed else P; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); n = max(4, int(s[-1] / pitch) * per); u = np.linspace(0, s[-1], n, endpoint=not closed)
    C = np.stack([np.interp(u, s, q[:, i]) for i in range(3)], 1); T = np.roll(C, -1, 0) - np.roll(C, 1, 0)
    if not closed: T[0] = C[1] - C[0]; T[-1] = C[-1] - C[-2]
    T /= np.linalg.norm(T, axis=1)[:, None]; U = np.stack([-C[:, 0], np.full(n, -1.4), -C[:, 2]], 1) if isinstance(up, str) else np.tile(np.asarray(up, float), (n, 1)); U /= np.linalg.norm(U, axis=1)[:, None]; S = np.cross(T, U); g = rng('bead', key); k = np.arange(n); wob = np.interp(k / per, np.arange(n // per + 2), g.normal(0, 1, n // per + 2)); ph = (k % per) / per
    f = np.linspace(0, math.pi, across); V = np.empty((n, across, 3))
    for i, a in enumerate(f): V[:, i] = C + S * ((w / 2) * (1 + .07 * wob) * math.cos(a))[:, None] + U * (h * math.sin(a) * (.80 + .34 * ph + .08 * wob) - .001 * (i in (0, across - 1)))[:, None] - T * (.55 * pitch * math.sin(a))
    V = V.reshape(-1, 3); i = np.arange(n if closed else n - 1)[:, None]; j = np.arange(across - 1)[None]; i2 = (i + 1) % n
    F = np.stack([i * across + j, i2 * across + j, i2 * across + j + 1, i * across + j + 1], -1).reshape(-1, 4); N = vnorm(V, F); m = (N * np.repeat(U, across, 0)).sum(1).mean() < 0
    return V, F[:, ::-1] if m else F, -N if m else N
def moved(part, pos=(0, 0, 0), ang=0, sc=1.0):
    """turn a part round Y by ang (radians), scale, then move"""
    V, F, N = part; c, s = math.cos(ang), math.sin(ang); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); return (V * sc) @ R.T + np.asarray(pos), F, N @ R.T

class Geo:
    def __init__(s): s.V, s.N, s.F, s.A, s.n = [], [], [], [], 0
    def put(s, part, mat=0, d=.05, edge=0., cav=0., pa=(0, 0, 0, 0), pb=(0, .5, .5, 0)):
        for V, F, N in (part if isinstance(part, list) else [part]):
            k = len(V); s.V.append(V); s.N.append(N); s.F.append((np.asarray(F) + s.n, mat)); s.n += k
            f = lambda x: np.broadcast_to(np.asarray(x, np.float32), (k,)); s.A.append((np.stack([f(d), f(edge), f(cav)], 1), np.broadcast_to(np.asarray(pa, np.float32), (k, 4)), np.broadcast_to(np.asarray(pb, np.float32), (k, 4))))
    def make(s, name, c, mats):
        V, N = np.concatenate(s.V).astype(np.float32), np.concatenate(s.N); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        for i, (f, m) in enumerate(s.F):       # a face wound against its normals would render black
            q = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]) if f.shape[1] == 3 else np.cross(V[f[:, 2]] - V[f[:, 0]], V[f[:, 3]] - V[f[:, 1]]); w = (q * N[f].sum(1)).sum(1) < 0
            if w.any(): f = f.copy(); f[w] = f[w][:, ::-1]; s.F[i] = (f, m)
        li = np.concatenate([f.astype(np.int32).ravel() for f, _ in s.F]); cnt = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f, _ in s.F]); mi = np.concatenate([np.full(len(f), m, np.int32) for f, m in s.F]); ls = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
        me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(cnt)); me.polygons.foreach_set('loop_start', ls); me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool))
        me.update(calc_edges=True)
        w = [np.concatenate([a[i] for a in s.A]) for i in range(3)]; g = me.attributes.new('ge', 'FLOAT_VECTOR', 'POINT'); g.data.foreach_set('vector', w[0].astype(np.float32).ravel())
        for i, nm in ((1, 'pa'), (2, 'pb')): g = me.attributes.new(nm, 'FLOAT_COLOR', 'POINT'); g.data.foreach_set('color', w[i].astype(np.float32).ravel())
        for m in mats: me.materials.append(m)
        me.normals_split_custom_set_from_vertices(N.astype(np.float32)); return add(name, me, c)

# ------------------------------------------------------------------ the front cap: one height field through all edges
def _ang(prof):
    """slope at each point of a profile [(distance, depth)]; 0 at both ends, where the flat plate begins"""
    a = [math.atan2(h1 - h0, d1 - d0) for (d0, h0), (d1, h1) in zip(prof[:-1], prof[1:])]; a = [x if x > -math.pi / 2 else x for x in a]; return [0.] + [(x + y) / 2 for x, y in zip(a[:-1], a[1:])] + [0.]
def _circle(r, n, cx=0, cz=0, off=0.): a = (np.arange(n) + off) * 2 * math.pi / n; u = np.stack([np.cos(a), np.sin(a)], 1); return u * r + (cx, cz), u
def _rrect(cx, cz, w, h, r, rot, n):
    P, G = [], []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a = np.radians(np.linspace(90 * k, 90 * k + 90, n)); u = np.stack([np.cos(a), np.sin(a)], 1); P.append(u * r + (sx * (w / 2 - r), sz * (h / 2 - r))); G.append(u)
    P, G = np.concatenate(P), np.concatenate(G); c, s = math.cos(rot), math.sin(rot); R = np.array([[c, s], [-s, c]]); return P @ R + (cx, cz), G @ R
BASE = .12     # the disc with the year lies this far behind the ring
def cap(g, text, hero, S, mat=0, depth=.07, slots=True, holes=True, bore=.055, lite=False, pitch=PITCH):
    """front plate with the stamped year. Every feature is a set of closed outlines with a depth; the flat plate between them is triangulated"""
    P, H, Gd, A, E, n = [], [], [], [], [], 0
    def ring(p, u, dep, slope, d=.05, edge=0., cav=0.):
        """slope = d(depth)/d(outward)"""
        nonlocal n
        k = len(p); P.append(p); H.append(np.full(k, dep) if np.isscalar(dep) else dep); Gd.append(u * math.sin(slope) + 0.); A.append(np.stack([np.full(k, d), np.full(k, edge), np.full(k, cav), np.full(k, math.cos(slope))], 1)); i = np.arange(k); E.append(np.stack([n + i, n + (i + 1) % k], 1)); n += k
    # digits: raised burr, worn edge, sloping wall, dirty floor
    if hero: prof = [(.030, 0), (.017, -.0022), (.0085, -.0072), (.0030, -.0074), (-.0015, -.0030), (-.0055, .0050), (-.0110, .0170), (-.0230, .0400), (-.0350, .0600), (-.0410, .0665), (-.0500, .0695), (-.0620, .0700)]; st = .011
    else: prof = [(.026, 0), (.0060, -.0070), (-.0020, -.0010), (-.0080, .0110), (-.0360, .0630), (-.0560, .0700)]; st = .042
    if lite: prof = [(.016, 0), (.002, -.004), (-.014, .022), (-.050, .070)]; st = .075
    prof = [(d, h * (depth / .07 if h > 0 else 1)) for d, h in prof]; sl = _ang(prof[::-1])[::-1]; edge = [clamp(1 - abs(d - .0015) / .009) for d, h in prof]; cv = [clamp(h / depth) for d, h in prof]
    x0 = -(len(text) - 1) / 2 * pitch
    for i, ch in enumerate(text):
        if ch == ' ': continue
        for li, p, u in digit_loops(ch, [d for d, h in prof], st):
            q = p + (x0 + i * pitch, 0); h = prof[li][1]
            if h < 0 and hero:             # uneven like a real burr: long soft swells, a few places knocked flat, nothing regular
                k = np.floor(q[:, 0] * 13.7 + 3 * np.sin(q[:, 1] * 9.1)) * 57 + np.floor(q[:, 1] * 11.3 + 2 * np.sin(q[:, 0] * 7.7)); h = h * np.clip(1 + .22 * np.sin(q[:, 0] * 11 + 2.2 * np.sin(q[:, 1] * 7.3)) + .16 * np.sin(q[:, 1] * 23 + 3 * np.sin(q[:, 0] * 8.9)) - .30 * (np.modf(np.abs(np.sin(k * 12.9898) * 43758.5453))[0] > .86), .35, 1.4)
            ring(q, u, BASE + h, sl[li], prof[li][0], edge[li], cv[li])
    # rim, step down to the disc
    rim = [(2.500, .026, 1.25, .3), (2.4975, .0120, 1.0, 1), (2.488, .0030, .5, .8), (2.474, 0, 0, 0)]
    for r, h, a, e in rim: ring(*_circle(r, S), h, a, edge=e)
    step = [(2.070, 0, 0, 0, 0), (2.0600, .0030, -.6, .8, 0), (2.0530, .0110, -1.25, 1, .2), (2.0480, .098, -1.25, .1, .8), (2.0400, .1130, -.7, 0, 1), (2.022, BASE, 0, 0, .5), (1.985, BASE, 0, 0, 0)]
    for r, h, a, e, cc in (step if hero else step[::2]): ring(*_circle(r, S), h, a, edge=e, cav=cc)
    if slots:
        ps = [(.014, 0, 0, 0), (.0055, .002, .5, .8), (.0005, .0075, 1.0, 1), (-.003, .020, 1.4, .5), (-.008, .140, 1.4, .7), (-.018, .150, 0, 1)] if hero else [(.010, 0, 0, 0), (-.002, .010, 1.1, 1), (-.010, .150, .3, .8)]
        for k in range(12):
            a = math.radians(15 + 30 * k); cx, cz = 2.29 * math.cos(a), 2.29 * math.sin(a)
            for i, (o, h, s, e) in enumerate(ps): ring(*_rrect(cx, cz, .24 + 2 * o, .32 + 2 * o, .045 + o, a, 7 if hero else 3), h, -s, edge=e if h < .1 else 0, cav=0 if h < .02 else e)
    if holes:
        pb = [(.010, 0, 0, 0), (.003, .002, .6, .8), (-.0005, .010, 1.35, 1), (-.002, .056, 1.3, .8), (-.006, .060, 0, 1)]
        for k in range(12):
            for j in (-6.6, 0, 6.6):
                a = math.radians(30 * k + j)
                for o, h, s, e in (pb if hero else pb[1::2]): ring(*_circle(bore + o, 28 if hero else 10, 2.29 * math.cos(a), 2.29 * math.sin(a)), h, -s, edge=e if h < .03 else 0, cav=0 if h < .03 else e)
    P, H, Gd, A, E = np.concatenate(P), np.concatenate(H), np.concatenate(Gd), np.concatenate(A), np.concatenate(E)
    vo, _, fo, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in P.tolist()], E.tolist(), [], 0, 1e-7)
    ix = np.array([o[0] if o else -1 for o in ov]); xy = np.array([tuple(v) for v in vo]); bad = ix < 0
    if bad.any(): near = [int(((P - q) ** 2).sum(1).argmin()) for q in xy[bad]]; ix[bad] = near
    V = np.stack([xy[:, 0], H[ix], xy[:, 1]], 1); N = np.stack([Gd[ix, 0], -A[ix, 3], Gd[ix, 1]], 1); N /= np.linalg.norm(N, axis=1)[:, None]; F = np.array([tuple(f) for f in fo], np.int64)
    s = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 1] > 0; F[s] = F[s][:, ::-1]
    g.put((V, F, N), mat, A[ix, 0], A[ix, 1], A[ix, 2])

# ------------------------------------------------------------------ the days
def day_data(y):
    """per plate from the FRONT (31 December first): pa = (shine, gold, frost, scorch), pb = (rain, tint, roughness, rust)"""
    D = days(y); g = rng('days', y); pa, pb = np.zeros((D, 4)), np.zeros((D, 4)); j0 = datetime.date(y, 1, 1).weekday(); i = D - 1 - np.arange(D)
    we = ((i + j0) % 7) >= 5; pa[:, 0] = .30 * we + .16 * g.random(D); pb[:, 1], pb[:, 2] = np.clip(.5 + .20 * g.normal(size=D), 0, 1), g.random(D); o = g.random(D); pb[o < .10, 1] = 0.; pb[o > .92, 1] = 1.; pb[(o > .10) & (o < .16), 1] = .12; pb[:, 3] = np.clip(g.normal(-.1, .3, D), 0, 1) * (1 - we)
    if y == 2026:
        pa[:, 0] = np.where(we, .72 + .12 * g.random(D), .10 * g.random(D)); pa[:, 2] = np.clip(1.30 - i / 44., 0, 1) * np.clip(1 + .30 * g.normal(size=D), .3, 1.2) * (i < 57); pb[:, 0] = np.clip(np.minimum((i - 66) / 12., (166 - i) / 16.), 0, 1) * np.clip(1 + .35 * g.normal(size=D), .35, 1.25); pa[:, 3] = np.exp(-((i - 223) / 4.2) ** 2 * 1.2) * (abs(i - 223) < 13)
        for k in (45, 171, 172, 249, 303, 331, 357, 358): pa[D - 1 - k, 1] = 1
    return pa, pb
def flank(g, y, S=192, length=L_DRUM, mat=1, gone=()):
    """every plate with its own radius, chamfered edges and a real gap down to the core"""
    D = days(y); p = L_DRUM / D; n = int(math.ceil(length / p - 1e-6)); r = rng('flank', y); a = np.arange(S) * 2 * math.pi / S; ca, sa = np.cos(a), np.sin(a); pa, pb = day_data(y); w = p * .75
    dr = np.clip(r.normal(0, .0016, n), -.003, .003); dr[0] = 0; ex, ez = r.normal(0, .0006, (2, n)); ex[0] = ez[0] = 0; core = 2.36
    rows = [(0, core - R_DRUM, -1, .0, 1), (0, -.0045, -.75, .75, .15), (.0035, 0, 0, .55, 0), (w - .0035, 0, 0, .55, 0), (w, -.0045, .75, .75, .15), (w, core - R_DRUM, 1, 0, 1)]
    R = len(rows); V = np.empty((n, R, S, 3), np.float32); N = np.empty_like(V); ge = np.zeros((n, R, S, 3), np.float32); ge[..., 0] = np.array([1. if (datetime.date(y, 12, 31) - datetime.timedelta(days=int(k))).day == 1 else .05 for k in range(n)])[:, None, None]
    for k, (yy, rr, sl, e, cv) in enumerate(rows):
        rad = R_DRUM + rr + (dr if rr > -.1 else 0 * dr); V[:, k, :, 0] = rad[:, None] * ca + ex[:, None]; V[:, k, :, 2] = rad[:, None] * sa + ez[:, None]; V[:, k, :, 1] = (np.arange(n) * p + yy)[:, None]
        nr = math.sqrt(1 - sl * sl); N[:, k, :, 0], N[:, k, :, 1], N[:, k, :, 2] = nr * ca, sl, nr * sa; ge[:, k, :, 1] = e; ge[:, k, :, 2] = cv
    V[0, :2, :, 1] = .024; V[0, :2, :, 0], V[0, :2, :, 2] = 2.5 * ca, 2.5 * sa; V[0, 2, :, 1] = .0265; N[0, :2] = N[0, 2]; ge[0, :2, :, 2] = 0
    for k in gone:
        if k < n: V[k, 1:5, :, 0], V[k, 1:5, :, 2] = (core + .004) * ca, (core + .004) * sa; ge[k, 1:5, :, 2] = 1
    m = n * R; i = np.arange(m - 1)[:, None]; j = np.arange(S)[None]; k = (j + 1) % S; F = np.stack([i * S + j, i * S + k, (i + 1) * S + k, (i + 1) * S + j], -1).reshape(-1, 4)
    g.put((V.reshape(-1, 3), F, N.reshape(-1, 3)), mat, ge[..., 0].ravel(), ge[..., 1].ravel(), ge[..., 2].ravel(), np.repeat(pa[:n], R * S, 0), np.repeat(pb[:n], R * S, 0))

# ------------------------------------------------------------------ materials: one for the cap, one for the days; each drum brings its own numbers as object properties
class NT:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.nt = s.mat.node_tree; s.N, s.L = s.nt.nodes, s.nt.links; s.N.clear()
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        elif isinstance(v, (tuple, list)): sock.default_value = (*v, 1) if len(v) == 3 and sock.type == 'RGBA' else v
        elif v is not None: sock.default_value = v
    def n(s, typ, ins=(), **props):
        k = s.N.new('ShaderNode' + typ)
        for a, b in props.items(): setattr(k, a, b)
        for a, b in dict(ins).items(): s.set(k.inputs[a], b)
        return k
    def m(s, op, a, b=None, c=None, clamp=False):
        k = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.set(k.inputs[i], v)
        return k.outputs[0]
    def mul(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('MULTIPLY', r, b)
        return r
    def addn(s, *a):
        r = a[0]
        for b in a[1:]: r = s.m('ADD', r, b)
        return r
    def inv(s, a): return s.m('SUBTRACT', 1.0, a)
    def mx(s, a, b): return s.m('MAXIMUM', a, b)
    def lin(s, x, k, o): return s.m('MULTIPLY_ADD', x, k, o)
    def col(s, f, a, b, mode='MIX'):
        k = s.n('Mix', data_type='RGBA', blend_type=mode, clamp_factor=True); s.set(k.inputs[0], f); s.set(k.inputs[6], a); s.set(k.inputs[7], b); return k.outputs[2]
    def fl(s, f, a, b):
        k = s.n('Mix', data_type='FLOAT', clamp_factor=True); s.set(k.inputs[0], f); s.set(k.inputs[2], a); s.set(k.inputs[3], b); return k.outputs[0]
    def ss(s, x, a, b, lo=0., hi=1.):
        k = s.n('MapRange', interpolation_type='SMOOTHSTEP'); r = (x, a, b, lo, hi) if isinstance(b, bpy.types.NodeSocket) or isinstance(a, bpy.types.NodeSocket) or a < b else (x, b, a, hi, lo)
        for i, v in enumerate(r): s.set(k.inputs[i], v)
        return k.outputs[0]
    def noise(s, v, scale=1., detail=4., rough=.55, dist=0., dim='3D'):
        k = s.n('TexNoise', noise_dimensions=dim); s.set(k.inputs['W' if dim == '1D' else 'Vector'], v); k.inputs['Scale'].default_value = scale; k.inputs['Detail'].default_value = detail; k.inputs['Roughness'].default_value = rough; k.inputs['Distortion'].default_value = dist; return k.outputs[0]
    def attr(s, name, kind='GEOMETRY'): return s.n('Attribute', attribute_name=name, attribute_type=kind)
    def par(s, name): return s.attr(name, 'OBJECT').outputs['Fac']
    def parc(s, name): return s.attr(name, 'OBJECT').outputs['Color']
    def xyz(s, v): return s.n('SeparateXYZ', {0: v}).outputs[:]
    def comb(s, x, y, z): return s.n('CombineXYZ', {0: x, 1: y, 2: z}).outputs[0]
    def vm(s, op, a, b=None, scale=None):
        k = s.n('VectorMath', operation=op); s.set(k.inputs[0], a)
        if b is not None: s.set(k.inputs[1], b)
        if scale is not None: s.set(k.inputs['Scale'], scale)
        return k.outputs[0]

class Skin:
    """a stack of layers over bare steel: colour, roughness, metal, height"""
    def __init__(s, t, col, rough, metal=1.): s.t, s.c, s.r, s.m, s.h = t, col, rough, metal, []
    def lay(s, f, col=None, rough=None, metal=None):
        t = s.t
        if col is not None: s.c = t.col(f, s.c, col)
        if rough is not None: s.r = t.fl(f, s.r, rough)
        if metal is not None: s.m = t.fl(f, s.m, metal)
    def bump(s, h): s.h.append(h)
    calm = None
    def done(s, tangent, aniso, coat=None):
        t = s.t; b = t.n('Bump', {'Strength': 1., 'Distance': 1., 'Height': t.mul(t.addn(*s.h), s.calm) if s.calm else t.addn(*s.h)}) if s.h else None
        p = t.n('BsdfPrincipled', {'Base Color': s.c, 'Roughness': t.m('MAXIMUM', s.r, .05), 'Metallic': s.m, 'Anisotropic': aniso})
        w = t.n('VectorTransform', {0: tangent}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD').outputs[0]; t.L.new(w, p.inputs['Tangent'])
        if b: t.L.new(b.outputs[0], p.inputs['Normal'])
        o = t.n('OutputMaterial', {0: p.outputs[0]}); return s.t.mat

def _img(t, name, u, v, ext='EXTEND'):
    p = f'/root/work/lastminute/assets/drum/{name}'; im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = 'Non-Color'; k = t.n('TexImage', {0: t.comb(u, v, 0.)}, extension=ext, interpolation='Linear'); k.image = im; return t.n('SeparateColor', {0: k.outputs[0]}).outputs[:3]

def _common(t):
    tc = t.n('TexCoord'); P = tc.outputs['Object']; x, y, z = t.xyz(P); sd = t.par('seed'); Q = t.vm('ADD', P, t.comb(t.mul(sd, 13.1), t.mul(sd, 7.7), t.mul(sd, 5.3)))
    r = t.m('SQRT', t.addn(t.mul(x, x), t.mul(z, z))); vd = t.n('CameraData').outputs['View Distance']; near = t.ss(vd, 26., 5.); d, e, cv = t.xyz(t.attr('ge').outputs['Vector']); up = t.xyz(tc.outputs['Normal'])[2]
    return P, x, y, z, Q, r, near, d, e, cv, up, vd
OXID, DARK, BRIGHT = (.050, .046, .043), (.170, .163, .158), (.51, .50, .48)
def _steel(t, tone, warm): return t.col(t.ss(warm, 0., 1.), t.col(t.ss(tone, 0., 1.), DARK, BRIGHT), t.col(t.ss(tone, 0., 1.), (.15, .118, .088), (.56, .49, .40)))
def _rust(t, n): return t.col(t.ss(n, .35, .68), (.034, .015, .0085), (.125, .052, .023))

def mat_cap():
    m = bpy.data.materials.get('drum_cap')
    if m: return m
    t = NT('drum_cap'); P, x, y, z, Q, r, near, d, e, cv, up, vd = _common(t); pa = t.attr('pa').outputs['Color']; bolt, weld, extra = t.n('SeparateColor', {0: pa}).outputs[:3]; pbn = t.attr('pb'); rnd = t.n('SeparateColor', {0: pbn.outputs['Color']}).outputs[1]
    mk = t.par('mk'); mu = t.m('DIVIDE', t.addn(t.lin(t.mul(x, t.par('mf')), .2, .5), t.m('MODULO', mk, 4.)), 4.); mv = t.m('SUBTRACT', 1., t.m('DIVIDE', t.addn(t.m('FLOOR', t.m('DIVIDE', mk, 4.)), t.lin(z, -.2, .5)), 4.)); plate = t.m('LESS_THAN', t.addn(bolt, weld, extra), .1); m1, m2, m3 = [t.mul(k, plate) for k in _img(t, 'marks.png', mu, mv)]
    flip = t.par('flip'); u = t.lin(t.mul(x, flip), .2, .5); v = t.lin(z, .2, .5); scr, drip, chalk = _img(t, 'cap_a.png', u, v); grime, bloom, wipe = _img(t, 'cap_b.png', u, v); lf = t.par('life'); lu = t.addn(t.lin(t.mul(x, t.par('lm')), .2, .5), t.par('lx')); lv = t.addn(v, t.par('lz')); L1, L2, L3 = _img(t, 'life_a.png', lu, lv); L4, L5, L6 = _img(t, 'life_b.png', lu, lv); sb = t.m('LESS_THAN', extra, .2)
    n1, n2, n3 = t.noise(Q, 1.1, 6, .6), t.noise(Q, 7., 6, .62), t.noise(Q, 55., 4, .6); disc = t.ss(r, 2.06, 2.04); inner = t.m('GREATER_THAN', y, .03)
    # facing marks from the lathe: fine rings, broader bands where the tool was changed
    fine = t.noise(t.mul(r, 330.), 1., 2, .7, dim='1D'); band = t.noise(t.addn(t.mul(r, 16.), t.par('seed')), 1., 4, .75, dim='1D')
    tone = t.addn(t.par('t'), t.lin(n1, .32, -.16), t.lin(band, .70, -.35), t.lin(n2, .25, -.125), t.mul(bolt, t.lin(rnd, .3, -.25)))
    bz, so_ = t.par('bz'), t.par('stone'); s = Skin(t, t.col(bz, _steel(t, tone, t.par('w')), t.col(t.ss(tone, 0., 1.), (.085, .050, .024), (.47, .29, .125))), t.addn(t.par('r'), t.lin(n2, .22, -.11), t.lin(band, .22, -.11), t.mul(near, t.lin(fine, .16, -.08)), t.mul(wipe, -.10)), t.lin(tone, .30, .52))
    mi = t.par('mirror'); s.calm = t.inv(t.mul(mi, .988)); s.lay(mi, t.col(n2, (.80, .80, .79), (.84, .84, .83)), t.lin(n1, .030, .022), 1.)
    ox = t.mul(t.m('GREATER_THAN', t.par('ox'), .001), t.ss(t.addn(t.mul(n1, .45), t.mul(n2, .55), t.mul(grime, .14), t.mul(n3, .10)), t.lin(t.par('ox'), -.16, .76), t.lin(t.par('ox'), -.16, .80)), t.lin(t.par('ox'), .5, .3)); s.lay(ox, OXID, .62, .55)
    s.lay(t.mul(bolt, t.ss(t.addn(n2, t.mul(rnd, .5)), .45, .9)), OXID, .5, .7)
    s.lay(t.mul(weld, .8), t.col(n2, (.10, .085, .075), (.27, .24, .21)), .42, .9)
    zc = t.n('TexVoronoi', {'Vector': Q, 'Scale': 13.}); zv = t.n('SeparateColor', {0: zc.outputs['Color']}).outputs[0]; s.lay(t.par('zinc'), t.col(zv, (.24, .25, .26), (.50, .515, .53)), t.lin(zv, .22, .30), .9)
    hh = t.mul(t.addn(t.ss(r, 1.98, .30), t.lin(n2, .22, -.11), t.lin(n1, .3, -.15)), t.par('heat')); hc = t.n('ValToRGB', {0: hh}); el = hc.color_ramp.elements
    for i, (p, k) in enumerate([(.10, (.46, .44, .41)), (.24, (.48, .36, .17)), (.38, (.33, .19, .10)), (.50, (.23, .145, .15)), (.63, (.15, .175, .225)), (.78, (.22, .24, .255)), (.95, (.33, .33, .32))]):
        if i > 1: el.new(p)
        el[i].position = p; el[i].color = (*k, 1)
    s.lay(t.ss(hh, .08, .22), hc.outputs[0], None, 1.)
    # the heat of welding left straw and blue beside the seams
    hz = t.mul(t.ss(t.m('ABSOLUTE', t.addn(t.m('ABSOLUTE', z), t.lin(n2, .03, -1.005))), .050, .012), disc, t.par('seam'), t.ss(n2, .3, .6)); s.lay(t.mul(hz, .55), t.col(t.ss(hz, .45, .95), (.36, .30, .20), (.17, .175, .19)), .36, .8)
    # paint, chipped down to the steel at edges and where things have knocked it
    pc = t.col(t.par('fade'), t.parc('pc'), (.20, .19, .172)); pcol = t.col(t.lin(n1, .8, .1), pc, t.col(.5, pc, (.30, .27, .22)))
    chip = t.addn(t.mul(n2, .60), t.mul(n1, .35), t.mul(n3, .12), t.mul(scr, .30), t.mul(e, .22), t.mul(bloom, .12)); edgep = t.par('p'); on = t.ss(chip, t.addn(edgep, .012), t.addn(edgep, -.012)); ringp = t.fl(disc, t.par('pr'), 1.); paint = t.mul(on, t.m('GREATER_THAN', edgep, .01), ringp, t.ss(d, -.002, .004))
    s.lay(paint, pcol, t.lin(n2, .25, .36), 0.); s.bump(t.mul(paint, .0006))
    s.lay(t.mul(t.par('rp'), t.inv(disc), t.ss(chip, .70, .67), t.ss(cv, .5, .2)), t.parc('ringc'), t.lin(n2, .2, .36), 0.)
    lh = t.mul(t.addn(L3, t.lin(n2, .16, -.08)), t.par('lh'), t.ss(L3, .03, .12)); lc = t.n('ValToRGB', {0: lh}); el = lc.color_ramp.elements
    for i, (p, k) in enumerate([(.12, (.42, .40, .37)), (.26, (.47, .35, .17)), (.42, (.31, .17, .085)), (.55, (.20, .12, .13)), (.70, (.13, .155, .205)), (.92, (.17, .18, .19))]):
        if i > 1: el.new(p)
        el[i].position = p; el[i].color = (*k, 1)
    s.lay(t.mul(t.ss(lh, .10, .24), t.inv(t.mx(bolt, weld)), .9), lc.outputs[0], .34, .9)
    s.lay(t.mul(L5, lf, .85), (.016, .015, .014), .85, .1)
    s.lay(t.mul(t.ss(t.mul(L2, lf), .10, .85), .93, sb), t.col(n2, (.0085, .0068, .0055), (.024, .0185, .014)), t.lin(n1, .5, .20), .10); s.lay(t.mul(L6, lf, .9), (.010, .008, .0065), .12, .1)
    s.lay(t.mul(t.ss(t.mul(L4, lf), .22, .55), sb), t.col(bz, _rust(t, t.addn(t.mul(n2, .5), t.mul(n3, .5))), t.col(n2, (.040, .085, .068), (.155, .27, .215))), .88, .05); s.bump(t.mul(L4, lf, n3, .0016))
    s.lay(t.mul(t.ss(t.mul(L1, lf), .12, .62), t.ss(cv, .3, .05), .92), t.col(n2, (.60, .585, .555), (.80, .785, .755)), t.lin(n2, .20, .22), .74)
    # dirt and rust
    s.lay(t.mul(t.ss(t.addn(t.mul(grime, .7), t.mul(n2, .6), t.mul(z, -.10)), .62, 1.0), t.par('gr')), (.022, .019, .016), .5, .25)
    wl = t.addn(z, t.lin(n1, .16, -.10)); rue = t.addn(t.par('ru'), t.mul(t.par('water'), t.ss(wl, .06, -.02), .42)); s.lay(t.mul(t.par('water'), t.ss(t.m('ABSOLUTE', t.addn(wl, -.03)), .05, .01), t.ss(n2, .35, .6)), (.33, .32, .29), .8, 0.)
    rm = t.ss(t.addn(t.mul(n2, .50), t.mul(n1, .30), t.mul(n3, .20), t.mul(drip, .22), t.mul(bloom, .25), t.mul(cv, .06)), t.lin(rue, -.62, .98), t.lin(rue, -.62, 1.08)); rust = t.mul(rm, t.m('GREATER_THAN', t.par('ru'), .001)); s.lay(rust, t.col(bz, _rust(t, t.addn(t.mul(n2, .5), t.mul(n3, .5))), t.col(n2, (.040, .085, .068), (.155, .27, .215))), .86, .05); s.bump(t.mul(rust, n3, .0012))
    s.lay(t.mul(t.ss(t.addn(drip, t.mul(n2, .3)), .35, 1.0), t.par('dr')), t.parc('dc'), .5, .2)
    # worn, bright edges and scratches; the floor of the numerals holds black oil, or old filler paint
    wear = t.par('ew'); s.lay(t.mul(t.ss(t.addn(e, t.lin(n2, .7, -.35)), .35, .75), wear), (.62, .60, .57), .27, 1.); s.lay(t.mul(scr, t.lin(near, .45, .25), t.ss(cv, .2, .0)), (.60, .585, .56), .3, 1.)
    dig = t.ss(d, -.006, -.026); fil = t.mul(dig, t.ss(t.addn(t.mul(n2, .6), t.mul(n1, .3), t.mul(n3, .15)), t.addn(t.par('f'), .02), t.addn(t.par('f'), -.02)), t.m('GREATER_THAN', t.par('f'), .01))
    s.lay(t.mul(mi, t.ss(d, -.030, -.040)), (.66, .655, .64), .34, 1.); s.lay(t.mul(mi, t.ss(t.addn(d, t.lin(n2, .02, -.01)), .024, .006), t.ss(d, .000, .003), t.ss(n1, .35, .6)), (.55, .47, .30), .02, 1.)      # new numerals: satin floor, a film of clean oil along the edge
    s.lay(t.mul(t.ss(t.addn(cv, t.lin(n2, .5, -.25)), .25, .85), t.par('gg')), t.col(n2, (.006, .0052, .0048), (.026, .020, .015)), t.lin(n1, .5, .12), .15); s.lay(fil, t.parc('fc'), .55, 0.)
    halo = t.mul(t.ss(t.addn(d, t.lin(n2, .05, -.025)), .034, .004), t.m('GREATER_THAN', d, .001), .55); s.lay(t.mul(halo, t.par('gg')), (.030, .025, .021), .4, .4)
    s.lay(t.mul(t.ss(t.addn(chalk, t.lin(n3, .8, -.4)), .35, .75), .75, t.par('ch')), (.50, .49, .46), .9, 0.)
    s.lay(t.mul(m1, .95), (.64, .62, .59), .26, 1.); s.lay(t.mul(m2, .94, t.inv(t.mul(t.par('moon'), .55))), (.013, .012, .011), .7, .1); s.lay(t.mul(m3, .8), (.50, .49, .46), .9, 0.)
    gd = t.addn(t.mul(n1, .5), t.mul(n2, .35), t.mul(n3, .15), t.mul(up, .12), t.mul(x, -.09)); ga = t.mx(t.par('moon'), t.par('ash')); s.lay(t.mul(t.ss(gd, t.lin(ga, -.62, .86), t.lin(ga, -.55, 1.0)), t.m('GREATER_THAN', ga, .01), t.inv(t.mul(m2, .75)), t.ss(cv, .55, .12)), t.col(n3, (.150, .146, .138), (.285, .278, .265)), .95, 0.)
    dust = t.mul(t.ss(up, .25, .95), t.lin(n2, .8, .15), t.par('du')); s.lay(dust, (.20, .175, .145), .92, 0.)
    fr = t.par('fr'); s.lay(t.ss(t.addn(t.mul(n2, .5), t.mul(n1, .5), t.mul(z, .04), t.mul(up, .1), t.mul(n3, .15)), t.lin(fr, -.5, .88), t.lin(fr, -.5, 1.0)), t.col(n3, (.36, .40, .45), (.72, .76, .80)), .75, 0.)
    so = t.par('so'); s.lay(t.mul(t.ss(t.addn(n1, t.mul(n2, .35), t.mul(z, .10)), t.lin(so, -.75, .98), t.lin(so, -.65, 1.25)), .93), (.014, .013, .012), .88, 0.)
    s.lay(t.m('GREATER_THAN', extra, .2), pbn.outputs['Color'], t.addn(pbn.outputs['Alpha'], t.lin(n2, .2, -.1)), t.m('LESS_THAN', extra, .7)); s.lay(t.mul(t.m('GREATER_THAN', extra, .2), t.ss(t.addn(grime, n2), .75, 1.15), .7, t.inv(mi)), (.035, .029, .023), .7, .1); s.bump(t.mul(m2, -.0040)); s.bump(t.mul(m1, -.0008))
    ck = t.noise(t.vm('MULTIPLY', Q, (9., 9., 3.2)), 1., 3, .6); s.lay(so_, t.col(t.addn(t.mul(n1, .5), t.mul(n2, .5)), (.085, .075, .062), (.30, .268, .222)), .92, 0.); s.bump(t.mul(so_, ck, .022)); s.bump(t.mul(so_, n2, .012)); s.lay(t.mul(so_, t.ss(cv, .1, .6)), (.05, .042, .034), .95, 0.)
    # height: tool marks, dents, casting skin
    s.bump(t.mul(fine, near, .00012)); s.bump(t.mul(n2, .0010)); s.bump(t.mul(n3, near, .00025)); s.bump(t.mul(scr, near, -.0004)); s.bump(t.mul(t.ss(t.noise(Q, 5.5, 1, .4), .70, .80), t.par('de'), -.012)); n4 = t.noise(Q, 21., 5, .65); s.bump(t.mul(cv, n2, .006)); s.bump(t.mul(t.ss(cv, .02, .3), n4, .0045)); s.bump(t.mul(e, t.ss(n4, .56, .70), -.0035)); s.bump(t.mul(t.ss(t.noise(Q, 30., 2, .5), .72, .80), near, -.0016))
    an = t.mul(t.m('MULTIPLY', .72, t.inv(t.mx(bolt, weld))), t.ss(cv, .3, .0)); return s.done(t.comb(x, 0., z), an)

def mat_flank(pad=False):
    """pad = the same steel for the sheets welded over cracked plates on 2026"""
    name = 'drum_pad' if pad else 'drum_flank'; m = bpy.data.materials.get(name)
    if m: return m
    t = NT(name); P, x, y, z, Q, r, near, d, e, cv, up, vd = _common(t); pa = t.attr('pa'); shine, gold, frost = t.n('SeparateColor', {0: pa.outputs['Color']}).outputs[:3]; scorch = pa.outputs['Alpha']; pb = t.attr('pb'); rain, tint, rgh = t.n('SeparateColor', {0: pb.outputs['Color']}).outputs[:3]; ru = pb.outputs['Alpha']
    pit = t.par('pitch'); ph = t.m('FRACT', t.m('DIVIDE', y, pit)); k = t.m('FLOOR', t.m('DIVIDE', y, pit)); wn = t.n('TexWhiteNoise', {'W': k}, noise_dimensions='1D').outputs['Color']
    dl = t.par('drawn'); wx, wy, wz = t.n('SeparateColor', {0: wn}).outputs[:3]; tint = t.fl(dl, tint, t.addn(t.mul(t.ss(wx, .05, .95), .62), t.mul(t.m('GREATER_THAN', wy, .90), .5), t.mul(t.m('LESS_THAN', wy, .13), -.35), .16)); rgh = t.fl(dl, rgh, wz)
    week = t.noise(t.addn(t.mul(y, 1.9), t.mul(t.par('seed'), 3.7)), 1., 4, .72, dim='1D'); month = t.m('GREATER_THAN', t.noise(t.addn(t.m('DIVIDE', k, 9.7), t.mul(t.par('seed'), 5.1)), 1., 1, .5, dim='1D'), .60)
    # every plate was turned on its own: shift the noise from plate to plate
    Qp = t.vm('ADD', Q, (3.3, 1.7, 8.1)) if pad else t.vm('ADD', Q, t.vm('SCALE', wn, scale=9.)); n1, n2, n3 = t.noise(Q, .9, 6, .6), t.noise(Qp, 5.5, 6, .62), t.noise(Qp, 48., 4, .6)
    turn = t.noise(t.vm('MULTIPLY', Qp, (1.6, 1500., 1.6)), 1., 2, .7); broad = t.noise(t.vm('MULTIPLY', Qp, (1.1, 170., 1.1)), 1., 3, .7)
    tone = t.addn(t.par('t'), t.lin(n1, .5, -.25), t.lin(n2, .35, -.175), t.lin(tint, .92, -.46), t.mul(shine, .75), t.lin(broad, .30, -.15), t.lin(week, .9, -.45), t.mul(month, -.22), t.mul(dl, -.10))
    bz, so_ = t.par('bz'), t.par('stone'); s = Skin(t, t.col(bz, _steel(t, tone, t.addn(t.par('w'), t.lin(rgh, .7, -.35))), t.col(t.ss(tone, 0., 1.), (.085, .050, .024), (.47, .29, .125))), t.addn(t.par('r'), t.lin(n2, .22, -.11), t.lin(rgh, .26, -.13), t.mul(shine, -.32), t.mul(near, t.lin(turn, .22, -.11)), t.lin(broad, .14, -.07)), t.lin(tone, .30, .52))
    mi = t.par('mirror'); s.calm = t.inv(t.mul(mi, .988)); s.lay(mi, t.col(n2, (.80, .80, .79), (.84, .84, .83)), t.lin(n1, .030, .022), 1.)
    s.lay(t.mul(t.ss(t.addn(t.mul(n1, .5), t.mul(n2, .55), t.lin(tint, .2, -.1)), .50, .70), t.par('ox'), t.inv(shine)), OXID, .60, .5)
    pf = t.par('pf'); s.lay(t.mul(t.ss(t.addn(t.mul(n2, .6), t.mul(n1, .35), t.mul(n3, .1), t.mul(e, .2)), t.addn(pf, .015), t.addn(pf, -.015)), t.m('GREATER_THAN', pf, .01)), t.col(t.par('fade'), t.parc('pc'), (.20, .19, .172)), .45, 0.)
    hang = t.noise(t.vm('MULTIPLY', Q, (3., 19., .8)), 1., 5, .62); rs = t.ss(t.addn(t.mul(n2, .42), t.mul(n1, .28), t.mul(n3, .15), t.mul(hang, .22), t.mul(ru, .10)), t.lin(t.par('ru'), -.60, .97), t.lin(t.par('ru'), -.60, 1.07)); rust = t.mul(rs, t.inv(gold), t.m('GREATER_THAN', t.par('ru'), .001)); s.lay(rust, t.col(bz, _rust(t, t.addn(t.mul(n2, .5), t.mul(n3, .5))), t.col(n2, (.040, .085, .068), (.155, .27, .215))), .86, .05); s.bump(t.mul(rust, n3, .0010))
    ga = t.mx(t.par('moon'), t.par('ash')); s.lay(t.mul(t.ss(t.addn(t.mul(n1, .5), t.mul(n2, .35), t.mul(n3, .15), t.mul(up, .16)), t.lin(ga, -.60, .90), t.lin(ga, -.52, 1.04)), t.m('GREATER_THAN', ga, .01)), t.col(n3, (.150, .146, .138), (.285, .278, .265)), .95, 0.)
    # rain: water ran down the sides, drop by drop, and left rust and lime
    rn = t.noise(t.vm('MULTIPLY', Q, (2., 34., .55)), 1., 4, .6); rf = t.noise(t.vm('MULTIPLY', Q, (5., 110., 1.4)), 1., 3, .6)
    rw = t.noise(t.vm('MULTIPLY', Q, (1.1, 7., .5)), 1., 3, .6); s.lay(t.mul(rain, t.ss(rw, .40, .56), .72), t.col(rf, (.050, .046, .042), (.135, .125, .115)), .15, 1.); s.lay(t.mul(rain, t.ss(t.addn(t.mul(rn, .7), t.mul(rw, .3)), .45, .56), .94), t.col(rf, (.070, .031, .015), (.235, .112, .050)), t.lin(rf, .4, .40), .15); s.lay(t.mul(rain, t.ss(rf, .58, .70), .85), (.46, .45, .42), .8, .05)
    # scorched week: straw, brown, violet, blue, gray, and soot in the middle
    ht = t.addn(scorch, t.lin(n2, .30, -.15), t.lin(n1, .3, -.15)); cr = t.n('ValToRGB', {0: ht}); el = cr.color_ramp.elements
    for i, (p, c) in enumerate([(.12, (.42, .40, .37)), (.24, (.46, .33, .15)), (.36, (.30, .13, .055)), (.46, (.16, .065, .115)), (.57, (.055, .085, .20)), (.72, (.11, .14, .17)), (.90, (.05, .046, .043))]):
        if i > 1: el.new(p)
        el[i].position = p; el[i].color = (*c, 1)
    s.lay(t.ss(ht, .10, .26), cr.outputs[0], .34, .95); s.lay(t.mul(t.ss(t.addn(ht, t.lin(n1, .8, -.4)), .72, 1.02), .96), (.013, .012, .011), .85, 0.)
    s.lay(t.mul(gold, t.ss(t.addn(n2, t.mul(e, .3), t.lin(n1, .5, -.25)), .27, .40)), t.col(t.ss(n2, .35, .65), (.56, .395, .175), (.90, .70, .375)), t.lin(n2, .22, .13), 1.)
    # bright bands where the claws have held it
    cl = t.mx(t.ss(t.m('ABSOLUTE', t.addn(y, -3.)), .66, .58), t.ss(t.m('ABSOLUTE', t.addn(y, -17.)), .66, .58)); sc = t.noise(t.vm('MULTIPLY', Q, (2.2, 60., 2.2)), 1., 4, .7); s.lay(t.mul(cl, t.par('cl'), t.ss(t.addn(sc, t.lin(n1, .7, -.35)), .34, .52)), (.60, .58, .555), t.lin(sc, .4, .10), 1.)
    # scratches: some run over many plates, some belong to one plate
    an = t.mul(t.m('ARCTAN2', z, x), .81); s1 = _img(t, 'cap_a.png', an, t.mul(y, .31), 'REPEAT')[0]; s2 = _img(t, 'cap_a.png', t.addn(t.mul(an, 1.7), t.mul(wz, 7.3)), t.addn(t.mul(y, .53), t.mul(wx, 5.1)), 'REPEAT')[0]
    sx = t.mul(t.mx(s1, s2), t.ss(cv, .2, .0), t.lin(near, .85, .1), t.inv(t.par('mirror'))); s.lay(t.mul(sx, .85), (.66, .645, .62), .26, .9); s.bump(t.mul(sx, -.0005))
    if pad:      # one sheet: hammered to the curve, dragged along the drum by chains and claws. Marks along the drum stay visible in the flight, marks across it blur away
        dg = t.mul(t.ss(t.noise(t.vm('MULTIPLY', Q, (46., 1.5, 46.)), 1., 4, .62), .57, .66), t.ss(t.noise(Q, 4.2, 3, .5), .36, .56)); s.lay(t.mul(dg, .72), (.60, .58, .55), .27, .95); s.bump(t.mul(dg, -.0008)); s.bump(t.mul(t.noise(Q, 8.5, 2, .4), .0075))
    # punched dates: one dot a day, a step further round each day (one turn a month), and a full ring of dots on the first of every month
    aa = t.m('ARCTAN2', z, x); cy = t.mul(t.addn(ph, -.375), pit); first = t.m('GREATER_THAN', d, .5); near2 = t.ss(vd, 15., 7.)
    a1 = t.mul(t.m('WRAP', t.addn(aa, t.mul(k, 2 * math.pi / 30.44)), math.pi, -math.pi), R_DRUM); q1 = t.m('SQRT', t.addn(t.mul(a1, a1), t.mul(cy, cy))); a2 = t.mul(t.m('WRAP', aa, math.pi / 72, -math.pi / 72), R_DRUM); q2 = t.m('SQRT', t.addn(t.mul(a2, a2), t.mul(cy, cy)))
    dot = t.mul(t.mx(t.ss(q1, .0135, .0105), t.mul(first, t.ss(q2, .0115, .0085))), near2, t.m('GREATER_THAN', d, 0.)); lip = t.mul(t.mx(t.mul(t.ss(q1, .0185, .0150), t.ss(q1, .0120, .0145)), t.mul(first, t.ss(q2, .0160, .0130), t.ss(q2, .0100, .0125))), near2)
    s.lay(dot, (.016, .013, .011), .35, .3); s.lay(t.mul(lip, .8), (.68, .66, .63), .24, 1.); s.bump(t.mul(dot, -.0040)); s.bump(t.mul(lip, .0010))
    # edges of the plates and the dark, greasy gaps
    s.lay(t.mul(t.ss(t.addn(e, t.lin(n2, .9, -.45)), .42, .80), t.par('ew')), (.63, .61, .58), .25, 1.); s.lay(t.ss(t.addn(cv, t.lin(n3, .2, -.1)), .15, .45), (.011, .0095, .008), .38, .1)
    grit = t.ss(t.addn(n2, t.mul(t.m('ABSOLUTE', t.addn(ph, -.375)), .5)), .72, .88); s.lay(t.mul(grit, t.par('gr'), .8), (.030, .026, .022), .5, .2)
    s.lay(t.mul(t.ss(up, .55, 1.), t.lin(n2, .8, .1), t.par('du')), (.20, .175, .145), .92, 0.)
    fm = t.addn(frost, t.mul(t.par('fr'), .9)); n5 = t.noise(Q, 15., 6, .68, 1.4); fz = t.mul(t.ss(t.addn(t.mul(n2, .30), t.mul(n1, .25), t.mul(n5, .40), t.mul(n3, .15), t.mul(up, .10), t.mul(e, .06)), t.lin(fm, -.56, 1.02), t.lin(fm, -.56, 1.27)), t.m('GREATER_THAN', fm, .01), t.inv(t.ss(cv, .3, .6))); s.lay(t.mul(fz, .92), t.col(t.ss(t.addn(t.mul(n5, .6), t.mul(n3, .4)), .35, .65), (.27, .285, .30), (.80, .815, .83)), .70, 0.); s.bump(t.mul(fz, t.addn(n3, n5), .0022))
    so = t.par('so'); s.lay(t.mul(t.ss(t.addn(n1, t.mul(n2, .35), t.mul(z, .10)), t.lin(so, -.75, .98), t.lin(so, -.65, 1.25)), .93), (.014, .013, .012), .88, 0.)
    ck = t.noise(t.vm('MULTIPLY', Q, (9., 9., 3.2)), 1., 3, .6); s.lay(so_, t.col(t.addn(t.mul(n1, .5), t.mul(n2, .5)), (.085, .075, .062), (.30, .268, .222)), .92, 0.); s.bump(t.mul(so_, ck, .022)); s.bump(t.mul(so_, n2, .012)); s.lay(t.mul(so_, t.ss(cv, .1, .6)), (.05, .042, .034), .95, 0.)
    # for drums whose plates are only drawn, not built
    s.lay(t.mul(dl, t.ss(t.m('ABSOLUTE', t.addn(ph, -.875)), .16, .10), t.lin(near, .10, .88)), (.012, .010, .009), .5, .1)
    s.bump(t.mul(turn, near, .00016)); s.bump(t.mul(broad, near, .00035)); s.bump(t.mul(n2, .0009)); s.bump(t.mul(n3, near, .0003)); nick = t.ss(t.noise(Qp, 11., 2, .5), .68, .76); s.bump(t.mul(nick, t.lin(e, .8, .2), near, -.0035))
    return s.done((0., 1., 0.), t.mul(.70, t.ss(cv, .3, .0)))

# ------------------------------------------------------------------ the new year: polished steel, not chrome
def _lampfield(t, N, face, x, z, r):
    """what a mirror here would show of the lamps on the walls of the Well, worked out per pixel instead of traced: no noise, no sparkle. N = calm bumped normal, world.
    Returns (colour, strength). Each lamp = a tight core and a soft skirt, drawn out across the turning marks (outward on the face, along the drum on the plates)"""
    g = t.n('NewGeometry'); P = g.outputs['Position']; R = t.n('VectorMath', {0: t.vm('SCALE', g.outputs['Incoming'], scale=-1.), 1: N}, operation='REFLECT').outputs[0]
    px, py, pz = t.xyz(P); rx, ry, rz = t.xyz(R); ab = lambda v: t.mx(t.m('ABSOLUTE', v), 1e-4); sx, sy = t.m('SIGN', rx), t.m('SIGN', ry)
    tx, ty = t.m('DIVIDE', t.m('SUBTRACT', 45., t.mul(sx, px)), ab(rx)), t.m('DIVIDE', t.m('SUBTRACT', 45., t.mul(sy, py)), ab(ry)); isx = t.m('LESS_THAN', tx, ty); tt = t.m('MINIMUM', tx, ty)
    u = t.fl(isx, t.addn(px, t.mul(rx, tt)), t.addn(py, t.mul(ry, tt))); h = t.addn(pz, t.mul(rz, tt)); wall = t.fl(isx, t.addn(sy, 17.), t.addn(sx, 5.))
    CU, CZ = (2.9, 3.0) if face else (3.8, 4.0); cu, cz = t.m('DIVIDE', u, CU), t.m('DIVIDE', h, CZ); iu, iz = t.m('FLOOR', cu), t.m('FLOOR', cz)
    wn = lambda k: t.n('SeparateColor', {0: t.n('TexWhiteNoise', {'Vector': t.comb(t.addn(iu, k), t.addn(iz, k * 1.7), wall)}, noise_dimensions='3D').outputs['Color']}).outputs[:3]
    a1, a2, a3 = wn(.5); b1, b2, b3 = wn(37.5); ou, oz = (.20, .20) if face else (.08, .20)
    du = t.mul(t.addn(t.m('SUBTRACT', cu, iu), -.5, t.lin(a1, 2 * ou, -ou)), CU); dz = t.mul(t.addn(t.m('SUBTRACT', cz, iz), -.5, t.lin(a2, 2 * oz, -oz)), CZ)
    if face: c, s_ = t.m('DIVIDE', x, t.mx(r, .05)), t.m('DIVIDE', z, t.mx(r, .05)); a, b = t.addn(t.mul(du, c), t.mul(dz, s_)), t.m('SUBTRACT', t.mul(dz, c), t.mul(du, s_)); sa, sb, ra, rb = .125, .082, .84, .52
    else: a, b = du, dz; sa, sb, ra, rb = .75, .30, 1.7, 1.05
    q = lambda p, w: t.addn(t.mul(a, a, 1 / p ** 2), t.mul(b, b, 1 / w ** 2)); core = t.m('EXPONENT', t.mul(q(sa, sb), -.5)); sk = t.mx(t.m('SUBTRACT', 1., q(ra, rb)), 0.); lamp_ = t.addn(t.mul(core, 15. if face else 9.), t.mul(sk, sk, .26))
    on = t.m('LESS_THAN', a3, t.m('MINIMUM', t.lin(h, -.009, .70), .88)); bri = t.lin(t.mul(b1, b1), 1.3, .3)      # more of them low down, fewer near the ceiling
    if face:      # the end of the front axle stands in the way: 'axle' = how far it is from the cap
        te = t.m('DIVIDE', t.par('axle'), ab(ry)); ex, ez = t.addn(px, t.mul(rx, te)), t.addn(pz, t.mul(rz, te)); see = t.ss(t.m('SQRT', t.addn(t.mul(ex, ex), t.mul(ez, ez))), 2.70, 2.85)
    else: see = t.ss(t.addn(pz, t.mul(rz, 4.)), -.6, 1.0)      # below that the machine is in the way
    return t.col(t.m('GREATER_THAN', b2, .88), (1., .62, .30), (.82, .91, 1.)), t.mul(lamp_, 1. if face else 2.2, on, bri, see, t.par('lampf' if face else 'lamps'), t.n('LightPath').outputs['Is Camera Ray'])

def _polished(name, face):
    """2027. Turned, then polished: every lamp is drawn out across the turning marks (along the drum on the plates, outward on the face), a weak haze shows
    the polisher's swirls near the lamps only, the sheet is never perfectly flat, and a thin clean oil film lies on it"""
    m = bpy.data.materials.get(name)
    if m: return m
    t = NT(name); P, x, y, z, Q, r, near, d, e, cv, up, vd = _common(t); n1, n2 = t.noise(Q, 1.1, 3, .5), t.noise(Q, 7., 5, .6); geo = t.n('NewGeometry').outputs['Normal']; H = []
    S0, S1 = (.66, .65, .635), (.80, .79, .775)
    if face:
        pa = t.attr('pa').outputs['Color']; extra = t.n('SeparateColor', {0: pa}).outputs[2]; pbn = t.attr('pb'); part = t.m('GREATER_THAN', extra, .2); disc = t.ss(r, 2.06, 2.04)
        u, v = t.lin(x, .2, .5), t.lin(z, .2, .5); grime, bloom, wipe = _img(t, 'cap_b.png', u, v)
        band = t.noise(t.mul(r, 9.), 1., 4, .8, dim='1D'); fine = t.noise(t.mul(r, 260.), 1., 2, .7, dim='1D'); wall = t.mul(t.ss(cv, .04, .15), t.ss(cv, .97, .85))
        col = t.col(t.addn(t.mul(band, .6), t.mul(n2, .4)), S0, S1); rough = t.addn(t.fl(disc, .14, t.lin(band, .045, .030)), t.mul(near, t.lin(fine, .016, -.008)), t.mul(wipe, .022)); an = t.fl(disc, .3, .86); col = t.col(disc, col, t.col(.62, (.30, .30, .30), col))
        floor = t.mul(t.ss(d, -.026, -.040), t.inv(part)); mill = t.noise(t.vm('MULTIPLY', Q, (240., 1., 26.)), 1., 2, .6)
        col = t.col(floor, col, t.col(mill, (.60, .59, .57), (.80, .785, .76))); rough = t.fl(floor, rough, t.lin(mill, .14, .32)); an = t.mul(an, t.inv(t.ss(cv, .02, .3)))
        rough = t.fl(wall, rough, .17); col = t.col(t.mul(t.ss(e, .3, .8), .8), col, (.86, .85, .83)); rough = t.fl(t.mul(t.ss(e, .3, .8), .8), rough, .16)
        # cutting oil: beads along the fresh edge, a wiped streak below the numerals, straw and gray-blue where it is thinnest
        oil = t.mul(t.mx(t.mul(t.ss(t.addn(d, t.lin(n2, .09, -.045)), .038, .014), t.ss(d, .000, .003), t.ss(n1, .40, .58)), t.mul(t.ss(cv, .80, 1.), t.ss(t.addn(d, t.lin(t.noise(Q, 3.2, 1, .4), .050, -.025)), -.058, -.040))), t.inv(part)); th = t.ss(t.addn(n2, t.mul(n1, .4)), .45, .95)
        wob = t.lin(t.noise(t.mul(z, 5.), 1., 2, .5, dim='1D'), .030, -.015); runs = 0.
        for x0, ln, w in ((-1.02, .34, .011), (-.47, .17, .009), (.66, .46, .012)):      # three thin runs of cutting oil below the numerals, each ending in a drop
            top, end = -.735, -.735 - ln; dx = t.m('ABSOLUTE', t.addn(x, wob, -x0)); dz = t.addn(z, -end); drop = t.ss(t.m('SQRT', t.addn(t.mul(dx, dx), t.mul(dz, dz, .35))), w * 2.0, w * 1.1); k = t.mx(t.mul(t.ss(dx, w, w * .45), t.m('LESS_THAN', z, top), t.m('GREATER_THAN', z, end)), drop); runs = k if runs == 0. else t.mx(runs, k)
        runs = t.mul(runs, t.inv(part), t.ss(cv, .04, .0)); oil = t.mx(oil, runs)
        col = t.col(t.mul(oil, .80), col, t.col(th, (.40, .31, .17), (.33, .31, .28))); rough = t.fl(oil, rough, .06)
        cor = t.mul(t.ss(cv, .3, .9), t.inv(floor), t.inv(part), t.ss(r, 2.0, 2.03)); col = t.col(t.mul(cor, .8), col, (.05, .047, .043)); ink = t.mul(t.ss(cv, .10, .30), t.inv(t.ss(d, -.034, -.044)), t.inv(part), t.ss(r, 2.02, 2.0)); col = t.col(t.mul(ink, .88), col, (.060, .050, .036)); rough = t.fl(ink, rough, .10)
        col = t.col(part, col, pbn.outputs['Color']); rough = t.fl(part, rough, t.addn(pbn.outputs['Alpha'], t.lin(n2, .10, -.05))); an = t.mul(an, t.inv(part)); tan = t.comb(x, 0., z); N = geo
        seen = t.mul(t.inv(part), t.ss(cv, .04, .0), t.ss(e, .25, .05), t.ss(d, .022, .031), t.inv(oil), t.fl(disc, .22, 1.), t.lin(wipe, -.5, 1.)); H = [t.mul(runs, .0011), t.mul(mill, floor, .00022), t.mul(n1, .0022, disc), t.mul(n2, .00006), t.mul(fine, near, .000010)]
    else:
        pit = t.par('pitch'); k = t.m('FLOOR', t.m('DIVIDE', y, pit)); wx, wy, wz = t.n('SeparateColor', {0: t.n('TexWhiteNoise', {'W': k}, noise_dimensions='1D').outputs['Color']}).outputs[:3]
        turn = t.noise(t.vm('MULTIPLY', Q, (1.6, 700., 1.6)), 1., 2, .7)
        col = t.col(t.addn(t.mul(wx, .6), t.mul(n2, .4)), S0, S1); rough = t.addn(t.lin(wy, .036, .056), t.mul(near, t.lin(turn, .03, -.015)), t.lin(n2, .02, -.01)); an = .97
        col = t.col(t.mul(t.ss(e, .3, .8), .7), col, (.86, .85, .83)); gap = t.ss(cv, .15, .5); col = t.col(gap, col, (.020, .018, .015)); rough = t.fl(gap, rough, .22); an = t.mul(an, t.inv(gap)); tan = (0., 1., 0.)
        # each of the 365 plates sits a hair differently, so a line of light breaks a little at every one of them
        N = t.vm('NORMALIZE', t.vm('ADD', geo, t.comb(0., t.lin(wz, .010, -.005), 0.))); seen = t.mul(t.inv(gap), t.ss(e, .30, .06)); H = [t.mul(n1, .0018), t.mul(n2, .00006)]
    # hair-thin turning lines that light up near a lamp; the haze is what the polishing left
    line = t.noise(t.mul(r, 620.), 1., 1, .6, dim='1D') if face else t.noise(t.mul(y, 620.), 1., 1, .6, dim='1D')
    haze = t.addn(.022, t.mul(t.ss(line, .56, .70), t.ss(vd, 8., 2.5), .05))
    b = t.n('Bump', {'Strength': 1., 'Distance': 1., 'Height': t.addn(*H), 'Normal': N}).outputs[0]; w = t.n('VectorTransform', {0: tan}, vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD').outputs[0]
    p = t.n('BsdfPrincipled', {'Base Color': col, 'Roughness': t.m('MAXIMUM', rough, .032), 'Metallic': 1., 'Anisotropic': an, 'Normal': b, 'Tangent': w}); h = t.n('BsdfPrincipled', {'Base Color': col, 'Roughness': .36, 'Metallic': 1., 'Normal': b})
    calm = t.n('Bump', {'Strength': 1., 'Distance': 1., 'Height': t.addn(t.mul(n1, .0011 if face else .0012), t.mul(n2, .00004)), 'Normal': N}).outputs[0]; lc, ls = _lampfield(t, calm, face, x, z, r)
    em = t.n('Emission', {0: t.col(1., col, lc, 'MULTIPLY'), 1: t.mul(ls, seen)}); t.mat.cycles.emission_sampling = 'NONE'
    t.n('OutputMaterial', {0: t.n('AddShader', {0: t.n('MixShader', {0: haze, 1: p.outputs[0], 2: h.outputs[0]}).outputs[0], 1: em.outputs[0]}).outputs[0]}); return t.mat

# ------------------------------------------------------------------ one year
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'drum'))
from table import Y as YEARS, COL
DEF = dict(t=.55, w=.1, r=.42, ox=.6, ru=.2, gr=.5, dr=.5, so=0., fr=0., de=.3, p=0., pr=0., pf=0., f=0., ew=.9, gg=1., du=.5, ch=.45, cl=1., moon=0., ash=0., heat=0., zinc=0., water=0., seam=1., rp=0., mk=0., mf=1., life=.55, lm=1., lx=0., lz=0., lh=0., fade=.50, bz=0., stone=0., mirror=0.)
STRONG = {1941: .1, 1949: .35, 1955: .1, 1966: .1, 1979: .15, 1985: .1, 1997: .30, 2002: 0.}      # about one drum in eight keeps its colour
TILES = ['none', 'ground', 'ball', 'boot', 'hookscar', 'thumb', 'spatter', 'bigscratch', 'stitch', 'meteor', 'rope', 'eclipse', 'segment', 'chalkall', 'runs', 'spare']
def _ringpath(r, y, n=240, a0=0, a1=2 * math.pi): a = np.linspace(a0, a1, n, endpoint=abs(a1 - a0) < 6.28); return np.stack([r * np.cos(a), np.full(n, y), r * np.sin(a)], 1)
def lug(w=.20, h=.105, th=.042, hole=.034):
    """lifting lug: a rounded plate with a hole that stands on the disc"""
    n = 28; a = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / n; c = np.array([0, -h * .52]); O = []
    for k in a:
        d = np.array([math.cos(k), math.sin(k)]); s = min(w / 2 / max(abs(d[0]), 1e-6), (h * .52) / max(d[1], 1e-6) if d[1] > 0 else 9, h * .50 / max((-d[1]) ** 1, 1e-6) if d[1] < 0 else 9); q = c + d * s
        if d[1] < 0: q = c + d * np.array([w / 2 * .80, h * .48])
        O.append(q)
    O = np.array(O); I = c + hole * np.stack([np.cos(a), np.sin(a)], 1); P = []; j = np.arange(n); k = (j + 1) % n
    def at(q, x): return np.stack([np.full(n, x), q[:, 1], q[:, 0]], 1)
    for x in (-th / 2, th / 2): P.append(flat(np.concatenate([at(O, x), at(I, x)]), np.stack([j, k, n + k, n + j], 1) if x > 0 else np.stack([j, n + j, n + k, k], 1)))
    P.append(flat(np.concatenate([at(O, -th / 2), at(O, th / 2)]), np.stack([j, k, n + k, n + j], 1))); P.append(flat(np.concatenate([at(I, -th / 2), at(I, th / 2)]), np.stack([j, n + j, n + k, k], 1))); return P
def rod(P, r=.011, seg=8):
    """round bar or cable along points"""
    P = np.asarray(P, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = np.cross(T, (.31, .87, .38)); U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(T, U); a = np.arange(seg) * 2 * math.pi / seg
    N = U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None]; V = P[:, None] + N * r; i = np.arange(n - 1)[:, None]; j = np.arange(seg)[None]; k = (j + 1) % seg
    return V.reshape(-1, 3), np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4), N.reshape(-1, 3)
BO, WE = dict(pa=(1, 0, 0, 0)), dict(pa=(0, 1, 0, 0))
def fittings(g, y, hero):
    """bolts, welds, lugs, cover and plugs on the front"""
    r = rng('fit', y); x = YEARS[y][1].get('x', []); nb = 48 if hero else 24; new = y == 2027; NB = dict(pa=(0, 0, .5, 0), pb=(.74, .74, .73, .10))
    for k in range(nb):
        a = (k + .5) * 2 * math.pi / nb
        if 'nobolt' in x and k == int(nb * .19): continue
        if new: g.put([moved(q, (1.93 * math.cos(a), BASE, 1.93 * math.sin(a)), math.pi / 2 - a) for q in hexhead(.064 if hero else .085, .040, 1 if hero else 0)], 0, **NB); continue
        if 'rivets' in x: rr = .040 if hero else .050; g.put(moved(lathe([(rr * math.cos(w), .034 * math.sin(w)) for w in np.linspace(0, math.pi / 2, 5 if hero else 3)], 16 if hero else 8), (1.93 * math.cos(a), BASE, 1.93 * math.sin(a))), 0, edge=.2, pa=(.6, 0, 0, 0), pb=(0, r.random(), .5, 0)); continue
        if 'newbolts' in x and k % 2: g.put([moved(q, (1.93 * math.cos(a), BASE, 1.93 * math.sin(a)), r.uniform(0, 1.05)) for q in hexhead(.064 if hero else .085, .040, 1 if hero else 0)], 0, edge=.2, pa=(0, 0, .5, 0), pb=(.46, .49, .56, .24)); continue
        h = hexhead(.064 if hero else .085, .040) if hero else hexhead(.085, .045, 0); g.put([moved(q, (1.93 * math.cos(a), BASE, 1.93 * math.sin(a)), r.uniform(0, 1.05)) for q in h], 0, edge=.30, pa=(1, 0, 0, 0), pb=(0, r.random(), .5, 0))
    if hero:
        for k in range(12):
            for j in (-6.6, 0, 6.6):
                a = math.radians(30 * k + j); p = lathe([(.0425, 0), (.0425, .036), (.0395, .040), (.0235, .040), (.0225, .014), (0, .012)], 24); g.put(moved(p, (2.29 * math.cos(a), .060, 2.29 * math.sin(a))), 0, **(NB if new else dict(edge=.35, pa=(1, 0, 0, 0), pb=(0, r.random(), .5, 0))))
        if not new: g.put(bead(_ringpath(2.034, .108), .030, .008, .0085, key=(y, 'ring'), up='ring', closed=True), 0, **WE)
        for z in () if new else (.99, -.99): L = math.sqrt(1.845 ** 2 - z * z); g.put(bead([(-L, BASE, z), (L, BASE, z)], .019, .0042, .007, key=(y, z)), 0, **WE)
    elif not new: g.put(bead(_ringpath(2.034, .108, 80), .034, .010, .16, 1, 4, key=y, up='ring', closed=True), 0, **WE)
    for sx in (-.60, .60):
        g.put([moved(q, (sx, BASE, 1.40), 0) for q in lug()], 0, **(NB if new else dict(edge=.35)))
        if hero and not new:
            for dx in (-.026, .026): g.put(bead([(sx + dx, BASE, 1.29), (sx + dx, BASE, 1.51)], .020, .010, .007, key=(y, sx, dx)), 0, **WE)
    s = 48 if hero else 20; g.put(moved(lathe([(.235, 0), (.235, .020), (.229, .026), (.150, .026), (.146, .021), (0, .021)], s), (0, BASE, -1.42)), 0, edge=.12)
    for k in range(10 if hero else 6): a = k * 2 * math.pi / (10 if hero else 6) + .3; g.put([moved(q, (.190 * math.cos(a), BASE - .026, -1.42 + .190 * math.sin(a)), r.uniform(0, 1)) for q in hexhead(.034, .020, 1 if hero else 0)], 0, **(NB if new else dict(edge=.3, pa=(1, 0, 0, 0), pb=(0, r.random(), .5, 0))))
    for i in range(0 if new else 3):       # three rungs, 40 cm wide: somebody climbs up here
        zz = -1.60 + .27 * i; u = np.linspace(0, 1, 30 if hero else 8); P = np.stack([-.86 + .40 * (u - .5) + (.10 if i == 0 else 0), BASE + .01 - .105 * np.clip(np.sin(u * math.pi) * 3.2, 0, 1), np.full(len(u), zz)], 1); g.put(rod(P, .0125, 10 if hero else 5), 0, edge=.55)
        if hero:
            for q in (P[0], P[-1]): g.put(moved(lathe([(.030, 0), (.027, .007), (.016, .012), (.012, .013)], 16), (q[0], BASE, zz)), 0, **WE)
    if hero:
        u = np.linspace(0, 1, 26); hx = -.085 + .17 * u; hy = BASE - .021 - .050 * np.clip(np.sin(u * math.pi) * 2.6, 0, 1); g.put(rod(np.stack([hx, hy, np.full(26, -1.42)], 1), .009, 10), 0, edge=.4)
        g.put(moved(lathe([(.062, 0), (.062, .016), (.056, .022), (.030, .022), (.030, .034), (.014, .036), (.012, .050), (.016, .054), (.016, .062), (.008, .070), (0, .070)], 24), (1.10, BASE, -1.27)), 0, edge=.35)
        g.put(moved(lathe([(.110, 0), (.110, .014), (.103, .020), (.050, .020), (.046, .010), (0, .010)], 40), (0, BASE, 1.42)), 0, edge=.15)
def slab(w, h, th, r=.02, n=3):
    """plate with rounded corners in the XZ plane, front at y = -th"""
    P, G = _rrect(0, 0, w, h, r, 0, n); k = len(P); j = np.arange(k); i = (j + 1) % k; f = lambda y, q=P: np.stack([q[:, 0], np.full(k, y), q[:, 1]], 1); e = min(.004, th * .4); I = P - G * e
    side = (np.concatenate([f(0), f(-th + e)]), np.stack([j, i, k + i, k + j], 1), np.tile(np.stack([G[:, 0], 0 * j, G[:, 1]], 1), (2, 1))); N = np.stack([G[:, 0] * .7, -.7 + 0 * j, G[:, 1] * .7], 1); fc = np.stack([0 * j[1:-1], j[1:-1], j[2:]], 1); front = (f(-th, I), fc, np.tile([[0., -1, 0]], (k, 1)))
    return [side, (np.concatenate([f(-th + e), f(-th, I)]), np.stack([j, i, k + i, k + j], 1), np.concatenate([N, N * (.4, 1, .4)])), front]
def lump(r, key, n=2):
    """broken chip: a dented cube, corners knocked off"""
    g = rng('lump', key); V, F = box(2, 2, 2); V = V * g.uniform(.55, 1.1, (8, 3)); V = V @ np.asarray(Euler(tuple(g.uniform(0, 6, 3))).to_matrix()); return flat(V * r, F)
def skin(rgb, rough=.6, metal=False): return dict(pa=(0, 0, .5 if metal else 1, 0), pb=(*rgb, rough))
def extras(g, y, x, hero):
    """the real parts that single years carry"""
    r = rng('extra', y); S = 192 if hero else 72
    for k in [i for i in x if i.startswith('strap')]:                    # steel lashing bands with a ratchet
        for i, yy in enumerate([.62, 1.75, 2.95][:int(k[5:]) + (1 if k == 'strap2' else 0)]):
            b = [(2.5, 0), (2.5145, .001), (2.5145, .089), (2.5, .09)]; V, F, N = lathe(b, S); V[:, 1] *= -1; N[:, 1] *= -1; g.put((V + (0, yy, 0), F[:, ::-1], N), 0, edge=.12, pa=(.8, 0, 0, 0), pb=(0, r.random(), .5, 0))
            w = r.uniform(1.0, 2.1); c, s_ = math.cos(w), math.sin(w)
            for dx, sx, sz, h in ((0, .20, .115, .05), (.17, .10, .06, .03), (-.15, .07, .10, .035)):
                V, F = box(sx, sz, h); V[:, 2] += 2.512 + h / 2; V[:, 0] += dx; V = np.stack([V[:, 0] * s_ + V[:, 2] * c, V[:, 1] + yy + .045, -V[:, 0] * c + V[:, 2] * s_], 1); g.put(flat(V, F), 0, edge=.35, pa=(.6, 0, 0, 0), pb=(0, r.random(), .5, 0))
    for k, (px, pz) in dict(patchlow=(.70, -1.27), patchhigh=(-.98, 1.27)).items():
        if k in x:
            w, h = .56, .30; col = COL['primer'] if y in (1966,) else None; g.put([moved(q, (px, BASE, pz), .04) for q in slab(w, h, .016, .03, 5)], 0, edge=.12, **(skin(col, .5) if col else dict(pa=(.35, 0, 0, 0), pb=(0, .9, .5, 0))))
            P, _ = _rrect(px, pz, w + .008, h + .008, .034, -.04, 6); g.put(bead(np.stack([P[:, 0], np.full(len(P), BASE), P[:, 1]], 1), .022 if hero else .03, .009, .008 if hero else .06, 3 if hero else 1, 6 if hero else 4, key=(y, k), closed=True), 0, **WE)
    if 'tag' in x:
        g.put(rod([(.60, BASE - .055, 1.37), (.585, BASE - .075, 1.30), (.60, BASE - .05, 1.22)], .004, 5), 0, edge=.4); g.put([moved(q, (.60, BASE - .030, 1.10), .10) for q in slab(.17, .25, .004, .03)], 0, **skin(COL['tan'] if y > 1990 else COL['cream'], .8))
    if 'chain' in x:
        u = np.linspace(-1, 1, 19); X = .57 * u; Zc = 1.35 - .36 * (1 - u ** 2); n = 14 if hero else 10; a = np.linspace(0, 2 * math.pi, n + 1)
        for i in range(18):
            p0, p1 = np.array([X[i], Zc[i]]), np.array([X[i + 1], Zc[i + 1]]); d = p1 - p0; L = np.linalg.norm(d); d /= L; m = (p0 + p1) / 2; o = np.array([-d[1], d[0]]); lx, ly = (L * .72) * np.cos(a), .026 * np.sin(a) * (1.25 - .25 * np.cos(2 * a)); fl = i % 2
            P = np.stack([m[0] + d[0] * lx + o[0] * ly * (1 - fl), BASE - .034 - ly * fl, m[1] + d[1] * lx + o[1] * ly * (1 - fl)], 1); g.put(rod(P, .0085, 6 if hero else 4), 0, edge=.35, pa=(.5, 0, 0, 0))
    if 'shims' in x:
        for a in (1.05, 2.25): g.put([moved(q, (1.985 * math.cos(a), BASE, 1.985 * math.sin(a)), math.pi / 2 - a) for q in slab(.26, .055, .030, .006)], 0, edge=.2, **skin((.60, .40, .15), .25, True))
    if 'concrete' in x:
        pal = [(.40, .26, .24), (.20, .30, .30), (.42, .35, .17), (.33, .32, .30), (.33, .32, .30), (.14, .17, .26), (.45, .43, .39)]
        for i in range(150 if hero else 110):
            a = r.uniform(-.4, 3.6); k = int(r.integers(1, 60)); q = r.uniform(.022, .060); V, F, N = lump(q, (y, i)); V = V * (1, .55, 1); g.put((V + (2.505 * math.cos(a), k * DAY - .007, 2.505 * math.sin(a)), F, N), 0, **skin(pal[int(r.integers(0, 7))], .9))
        for i in range(26): a = r.uniform(3.6, 5.8); q = r.uniform(.02, .045); V, F, N = lump(q, (y, 'd', i)); rr = 2.03 - q * .6; g.put((V + (rr * math.cos(a), BASE - q * .6, rr * math.sin(a)), F, N), 0, **skin(pal[int(r.integers(0, 7))], .9))
    if 'cables' in x:
        cc = [((.030, .030, .031), .55), ((.33, .115, .030), .5), ((.15, .15, .152), .5), ((.34, .235, .055), .5), ((.028, .028, .030), .6)]; sg = 8 if hero else 5
        for i in range(15):
            q = r.uniform(.020, .034); a = np.linspace(0, 2 * math.pi, 120 if hero else 56); y0 = .22 + .235 * i + r.normal(0, .03); w = r.uniform(.02, .11); P = np.stack([(2.5 + q + .035 * (i % 3 == 2)) * np.cos(a), y0 + w * np.sin(a * r.integers(1, 3) + r.uniform(0, 6)), (2.5 + q + .035 * (i % 3 == 2)) * np.sin(a)], 1); sag = np.clip(-np.sin(a), 0, 1) ** 6 * r.uniform(0, .22); P[:, 2] -= sag; c_, ro = cc[int(r.integers(0, 5))]; g.put(rod(P, q, sg), 0, **skin(c_, ro))
        for i, (x0, x1, zz) in enumerate(((-2.2, 1.95, 1.18), (-1.9, 2.25, 1.02), (-2.25, 1.7, -1.10), (-1.75, 2.2, -1.30))):           # across the front, above and below the numerals
            u = np.linspace(0, 1, 40 if hero else 18); z0, z1 = [math.sqrt(max(2.53 ** 2 - k * k, 0)) * (1 if zz > 0 else -1) * .5 + zz * .5 for k in (x0, x1)]; e = np.clip(np.minimum(u, 1 - u) * 9, 0, 1); q = .027; yy = -.035 + (BASE - .02) * np.clip((np.minimum(u, 1 - u) - .10) * 9, 0, 1); P = np.stack([x0 + (x1 - x0) * u, yy, z0 + (z1 - z0) * u - .16 * np.sin(math.pi * u) * (1 if zz > 0 else -.5)], 1); c_, ro = cc[(i * 2 + 1) % 5]; g.put(rod(P, q, sg), 0, **skin(c_, ro))
        for i in range(5):                                                 # a coil on the left lug, its plug hanging free
            a = np.linspace(0, 2 * math.pi, 40 if hero else 20); q = .185 + .013 * i; g.put(rod(np.stack([-.60 + q * np.cos(a), np.full(len(a), BASE - .075 - .012 * i), 1.40 - q * .85 + q * 1.05 * np.sin(a)], 1), .017, sg), 0, **skin((.33, .115, .030), .5))
        g.put(moved(lathe([(.045, 0), (.045, .10), (.030, .115), (0, .115)], 14), (-.43, BASE, 1.02)), 0, **skin((.02, .02, .021), .5))
    if 'weights' in x:
        for a in r.uniform(.2, 2.9, 11):
            V, F = box(.085, .055, .028); V[:, 2] += 2.514; c, s_ = math.cos(a), math.sin(a); V = np.stack([V[:, 0] * s_ + V[:, 2] * c, V[:, 1] + .11, -V[:, 0] * c + V[:, 2] * s_], 1); g.put(flat(V, F), 0, **skin((.20, .21, .225), .5, True))
    if 'bolts10' in x:
        S_ = [np.array([(*p[i], *p[i + 1]) for p in _paths(ch) for i in range(len(p) - 1)]) + np.tile((-(3) / 2 * PITCH + k * PITCH, 0), 2) for k, ch in enumerate(str(y))]; S_ = np.concatenate(S_); n = 0; p = .148
        G = np.array([(p * (i + .5 * (j % 2)), p * .866 * j) for i in range(-15, 16) for j in range(-17, 18)]); G = G + r.normal(0, .004, G.shape); d = _dist(G, S_)[0]; R = np.hypot(*G.T); keep = (d > HW + .062) & (R < 1.84); keep &= ~((np.hypot(G[:, 0], G[:, 1] + 1.42) < .30) | (np.hypot(np.abs(G[:, 0]) - .6, (G[:, 1] - 1.4) * .7) < .13)) & ~((np.abs(G[:, 0] + .86) < .30) & (np.abs(G[:, 1] + 1.33) < .36))
        for a in np.arange(96) * math.pi / 48: G = np.vstack([G, [(1.985 if hero else 1.99) * math.cos(a), 1.985 * math.sin(a)]]); keep = np.append(keep, True)
        for q in G[keep]: g.put([moved(k, (q[0], BASE, q[1]), r.uniform(0, 1)) for k in hexhead(.060, .034, 1 if hero else 0)], 0, edge=.35, pa=(.7, 0, 0, 0), pb=(0, r.random(), .5, 0)); n += 1
        for i in range(260 if hero else 150):
            a = r.uniform(0, 6.283); yy = r.integers(1, 40) * DAY * 2 + .02; V, F, N = hexhead(.040, .024, 0)[0]; c, s_ = math.cos(a), math.sin(a); f = lambda q, o: np.stack([-q[:, 1] * c + q[:, 0] * s_ + o * c, q[:, 2], -q[:, 1] * s_ - q[:, 0] * c + o * s_], 1); g.put(flat(f(V, 2.498), F), 0, edge=.4, pa=(.7, 0, 0, 0), pb=(0, r.random(), .5, 0))
    if 'stripes' in x:
        for z0, c_ in ((1.115, (.10, .125, .215)), (1.235, (.36, .29, .15))): L = math.sqrt(1.80 ** 2 - z0 ** 2) * .98; g.put([moved(q, (0, BASE, z0)) for q in slab(2 * L, .085, .0012, .004)], 0, **skin(c_, .5))
        for z0, c_ in ((-1.075, (.10, .125, .215)),): L = math.sqrt(1.80 ** 2 - z0 ** 2) * .98; g.put([moved(q, (0, BASE, z0)) for q in slab(2 * L, .085, .0012, .004)], 0, **skin(c_, .5))
def flank_lite(g, y, S=96, length=5., gone=(), special=None):
    """plates drawn by the shader; only the ones that stick out, are missing or are different get their own geometry"""
    D = days(y); p = L_DRUM / D; n = int(length / p); pa, pb = day_data(y); sp = dict(special or {}); a = np.arange(S) * 2 * math.pi / S; ca, sa = np.cos(a), np.sin(a); j = np.arange(S); k1 = (j + 1) % S
    def ring(y0, y1, r0, r1, A, B, cv0=0, cv1=0, e=0):
        L = math.hypot(y1 - y0, r1 - r0); nr, ny = (y1 - y0) / L, -(r1 - r0) / L; V = np.concatenate([np.stack([q * ca, np.full(S, yy), q * sa], 1) for yy, q in ((y0, r0), (y1, r1))]); N = np.tile(np.stack([nr * ca, np.full(S, ny), nr * sa], 1), (2, 1))
        g.put((V, np.stack([j, k1, S + k1, S + j], 1), N), 1, edge=e, cav=np.repeat([cv0, cv1], S), pa=A, pb=B)
    cuts = sorted(set(list(sp) + [k for k in gone]) | ({k for k in range(1, n) if pa[k, 1] > 0 or pa[k, 3] > .05 or pa[k, 2] > .05})); cur = .026; rr = R_DRUM
    for k in cuts + [n]:
        y0 = k * p
        if y0 > cur + 1e-6: ring(cur, y0, rr, rr, (.08, 0, 0, 0), (0, .5, .5, 0))
        if k == n: break
        if k in gone: ring(y0, y0 + .0005, rr, 2.36, (0,) * 4, (0,) * 4, .2, 1); ring(y0 + .0005, y0 + p, 2.36, 2.36, (0,) * 4, (0,) * 4, 1, 1); ring(y0 + p, y0 + p + .0005, 2.36, rr, (0,) * 4, (0,) * 4, 1, .2)
        else: ring(y0, y0 + p, rr, rr, tuple(sp.get(k, pa[k])), tuple(pb[k]))
        cur = y0 + p
def repairs(g, y):
    """along the flank: stitch welds across a few plates, a pad welded on, a clamp, and two rows of threaded lifting plugs"""
    r = rng('repair', y); D_ = days(y); p = L_DRUM / D_
    def on(w, yy, h=0.): return np.array([(R_DRUM + h) * math.cos(w), yy, (R_DRUM + h) * math.sin(w)])
    for i in range(34):                                                    # short beads that tie two or more plates together
        w = r.uniform(-.7, 1.9) if i % 3 else r.uniform(1.9, 5.5); k = int(r.integers(6, D_ - 8)); n = int(r.integers(1, 5)); L = r.uniform(.02, .05)
        for j in range(int(r.integers(1, 4))):
            u = np.linspace(0, 1, 8); w2 = w + j * .05; P = np.stack([on(w2 + .003 * math.sin(9 * q), k * p + .012 + q * (n * p - .02 + L * 0), .001) for q in u]); g.put(bead(P, .022, .007, .0075, key=(y, i, j), up=(math.cos(w2), 0, math.sin(w2))), 0, **WE)
    A_, B_ = day_data(y)
    for i, (w, yy) in enumerate(((.50, 5.55), (.22, 13.6), (.62, 19.5), (1.9, 9.3))):       # curved pads over cracked plates
        W, H = r.uniform(.34, .5), r.uniform(.24, .36); r.random(); th, cr, m = .014, .055, 112; q = rng('pad', i)
        c = np.concatenate([np.array([sx * (W / 2 - cr), sy * (H / 2 - cr)]) + cr * np.stack([np.cos(h), np.sin(h)], 1) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for h in [np.linspace(a0, a0 + 1, 9) * math.pi / 2]])
        c = np.vstack([c, c[:1]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); u = np.linspace(0, l[-1], m, endpoint=False); O = np.stack([np.interp(u, l, c[:, k]) for k in (0, 1)], 1); O += (O / np.linalg.norm(O, axis=1)[:, None]) * (.0035 * np.sin(u / l[-1] * 2 * math.pi * 5 + q.uniform(0, 6)) + .0020 * np.sin(u / l[-1] * 2 * math.pi * 13 + q.uniform(0, 6)))[:, None]      # cut by hand
        ring = [(.02, th), (.2, th), (.4, th), (.6, th), (.76, th), (.88, th), (.95, th), (.985, th - .001), (1., th - .005), (1., -.004)]; k = len(ring)      # (size, height)
        X = np.concatenate([O * f for f, _ in ring]); hh = np.repeat([h for _, h in ring], m); f = np.repeat([f for f, _ in ring], m); a = w + X[:, 0] / R_DRUM; R_ = R_DRUM + .004 + hh; V = np.stack([R_ * np.cos(a), yy + X[:, 1], R_ * np.sin(a)], 1)
        n = np.arange(k - 1)[:, None]; j = np.arange(m)[None]; F = np.stack([n * m + j, n * m + (j + 1) % m, (n + 1) * m + (j + 1) % m, (n + 1) * m + j], -1).reshape(-1, 4); N = vnorm(V, F); N = -N if (N[:m * 6] * np.stack([np.cos(a), 0 * a, np.sin(a)], 1)[:m * 6]).sum(1).mean() < 0 else N
        at = lambda T, width: np.stack([np.interp(V[:, 1], (np.arange(len(T)) + .4) * p, np.convolve(np.pad(T[:, z], width, 'edge'), np.ones(2 * width + 1) / (2 * width + 1), 'valid')) for z in range(4)], 1)      # the wear of the days below, blended over a few plates
        pa, pb = at(A_, 3), at(B_, 3); edge = np.clip((f - .74) / .26, 0, 1); pa[:, 1] = 0; pb[:, 0] *= .40; pa[:, 3] = .46 * edge ** 1.5; pb[:, 1] = .50 + .8 * (pb[:, 1] - .5); pb[:, 3] = np.clip(pb[:, 3] + .10 + .5 * edge, 0, 1); cv = np.interp(f, [.93, 1.], [0., .30])
        g.put((V, F, N), 2, -1., .05, cv, pa, pb)
        T = lambda grow: np.array([on(w + (z[0] * (1 + grow / np.linalg.norm(z))) / R_DRUM, yy + z[1] * (1 + grow / np.linalg.norm(z)), .003) for z in O]); up_ = (math.cos(w), 0, math.sin(w))      # two runs of weld: a low one on the plates, a high one on the edge of the sheet
        g.put(bead(T(.024), .034, .011, .010, key=(y, 'pad', i, 0), up=up_, closed=True), 0, **WE); g.put(bead(T(.002), .040, .024, .011, key=(y, 'pad', i), up=up_, closed=True), 0, **WE)
    for yy in (7.0, 14.0):                                                 # plugs for the lifting bolts, every 45 degrees
        for k in range(8):
            w = k * math.pi / 4 + .1; V, F, N = lathe([(.062, 0), (.060, .010), (.048, .012), (.024, .012), (.022, .002), (0, .001)], 24); c, s_ = math.cos(w), math.sin(w); f = lambda q, o: np.stack([-q[:, 1] * c + q[:, 0] * s_ + o * c, q[:, 2] + (yy if o else 0), -q[:, 1] * s_ - q[:, 0] * c + o * s_], 1); g.put((f(V, R_DRUM - .003), F, f(N, 0.)), 0, edge=.3, pa=(.5, 0, 0, 0), pb=(0, r.random(), .5, 0))
def year(y, lod='wall', c=None, **over):
    c = c or coll('drum'); q = dict(DEF); q.update(YEARS[y][1]); q.update(over); x = q.pop('x', []); g = Geo(); hero = lod in ('hero', 'still'); S = 192 if hero else 96; gone = q.pop('gone', ())
    sp = {k: (.75, 0, 0, 0) for k in q.pop('new', ())}; sp.update({k: (0, 1, 0, 0) for k in q.pop('gold', ())})
    if 'touched' in q: sp[q.pop('touched')] = (1., .12, 0, 0)
    if 'record' in q: sp[q.pop('record')] = (0, 1, 0, 0)
    cap(g, str(y), hero, S, holes=hero); fittings(g, y, hero)
    if 'ringc' in q: q['rp'] = 1.
    q['lm'] = 1. if y == 2026 else float(rng('lm', y).choice([-1, 1])); q['fade'] = over.get('fade', STRONG.get(y, .40)); q['life'] = over.get('life', 1. if y == 2026 else 0. if y == 2027 else float(rng('life', y).uniform(.25, .75)))
    if q['f']: q['f'] = max(q['f'], .72)      # old filler paint may be chipped, but the year stays readable
    if y == 2026: q['lh'] = 1.
    else: q['lx'], q['lz'] = [float(k) for k in rng('ls', y).uniform(-.075, .075, 2)]
    if q['p'] and y not in STRONG: q["p"] -= .035
    if not hero and y != 2027: q['t'] *= .74; q['life'] = min(1., q['life'] + .25); q['ew'] *= .6; q['gr'] = min(1., q['gr'] + .25)      # seen from far away: darker, so that 2026 stays the brightest
    for k in x:
        if k in TILES: q['mk'] = float(TILES.index(k)); q['mf'] = -1. if y in (2024, 1957) else 1.
    q.pop('redplate', 0); extras(g, y, x, hero)
    if hero: flank(g, y, S, L_DRUM if lod == 'hero' else 5., gone=gone)
    else: flank_lite(g, y, S, gone=gone, special=sp)
    if lod == 'hero' and y != 2027: repairs(g, y)
    if lod == 'hero':
        b = lathe([(2.5, 0), (2.49, .012), (2.05, .012), (2.045, -.1), (0, -.1)], S); V = b[0].copy(); V[:, 1] = L_DRUM - .012 - V[:, 1]; N = b[2].copy(); N[:, 1] *= -1; g.put((V, b[1][:, ::-1], N), 0)
    o = g.make(f'year{y}_{lod}', c, [_polished('new_cap', True), _polished('new_flank', False)] if y == 2027 else [mat_cap(), mat_flank()] + ([mat_flank(True)] if lod == 'hero' else [])); r = rng('look', y); o['seed'] = float(r.uniform(0, 9)); o['flip'] = float(r.choice([-1, 1])); o['pitch'] = L_DRUM / days(y); o['drawn'] = 0. if hero else 1.
    for k in ('pc', 'fc', 'dc', 'ringc'): o[k] = tuple(COL[q.pop(k, {'pc': 'grey', 'fc': 'white', 'dc': 'rusty', 'ringc': 'grey'}[k])])
    for k, v in q.items():
        if isinstance(v, (int, float)): o[k] = float(v)
    if y == 2027:      # both follow the clock of the film, at any number of pictures a second
        now = f'frame / {bpy.context.scene.render.fps}'; lamps = q.get('lamps', 1.8)
        for k, v, e in (('axle', 14., f'0.01 + 14 * (1 - smoothstep(42.95, 43.9, {now}))'),      # as timeline.axle: the front half closes and hides the lamps
                        ('lampf', lamps, f'{lamps} * smoothstep(42.45, 42.95, {now}) * smoothstep(42.45, 42.95, {now})')):      # lamps in the face: before 42.7 s they move .3 to .55 of the gap between two lamps per picture, which twinkles; so they come up softly while the drum settles
            o[k] = v; dr = o.driver_add(f'["{k}"]').driver; dr.type = 'SCRIPTED'; dr.expression = e
    return o

# ------------------------------------------------------------------ older wheels
KIND = dict(steel=dict(t=.34, w=.5, ox=.9, ru=.42, r=.46, gr=.8, du=.8), iron=dict(t=.16, w=.45, ox=1., ru=.55, r=.58, gr=1., du=.9, ew=.6), bronze=dict(t=.45, w=.5, ox=.25, ru=.62, r=.42, gr=.5, bz=1., du=.7), stone=dict(stone=1., ox=0., ru=0., r=.9, gr=.0, dr=0., ew=0., gg=0., du=.6, ch=0., life=0., de=.0, seam=0.))
def old(kind, i=0, lod='wall', c=None, year=None):
    """a wheel from before 1940. kind: steel iron bronze stone; i: variant 0..5; year: a readable number (cheap digits, about 2000 points), otherwise tally marks or none"""
    c = c or coll('drum'); r = rng('old', kind, i, year or 0); g = Geo(); far = lod == 'far'; S = 20 if far else 48; q = dict(DEF); q.update(KIND[kind]); stone = kind == 'stone'
    for k, w in (('t', .12), ('w', .3), ('ru', .14), ('ox', .2), ('r', .06)): q[k] = float(q[k] + (0 if stone else r.normal(0, w * .6)))
    if kind in ('steel', 'iron') and not stone:
        if r.random() < .22: q.update(p=.55, pc=str(r.choice(['primer', 'cream', 'graphite', 'olive'])), fade=.6)
        if r.random() < .2: q['so'] = float(r.uniform(.25, .45))
        if r.random() < .12: q['fr'] = .4
    if far: g.put(lathe([(2.5, -.3), (2.5, -.02), (2.47, 0), (2.06, 0), (2.04, -.12), (0, -.12)][:6], S), 0, cav=0); g.put((lambda a: (a[0], a[1], a[2]))(lathe([(2.5, -5.), (2.5, -.3)], S)), 1)
    else:
        n = [4, 3, 0, 5, 2, 1][i % 6]; text = str(year) if year is not None else '|' * n; cap(g, text, False, S, depth=.06 if not stone else .045, slots=kind in ('steel', 'iron') and year is not None, holes=False, lite=True, pitch=PITCH if year is not None else .40)
        if not stone:
            nb = {'steel': 24, 'iron': 16, 'bronze': 12}[kind]
            for k in range(nb): a = (k + .5) * 2 * math.pi / nb; g.put(moved(lathe([(.062, 0), (.046, .034), (0, .046)], 6), (1.90 * math.cos(a), BASE, 1.90 * math.sin(a))), 0, edge=.2, pa=(.6, 0, 0, 0), pb=(0, r.random(), .5, 0))
            for z0 in (1.02, -1.02) if kind != 'bronze' else (): L = math.sqrt(1.78 ** 2 - z0 ** 2); V, F = box(2 * L, .034, .13, (0, BASE - .017, z0)); g.put(flat(V, F), 0, edge=.15, pa=(.3, 0, 0, 0), pb=(0, r.random(), .5, 0))
        if kind == 'bronze': g.put(lathe([(1.46, -BASE), (1.44, -BASE + .035), (1.34, -BASE + .035), (1.32, -BASE)], S), 0, edge=.2) if year is None else None
        g.put(lathe([(2.5, -5.), (2.5, -.026)] if not stone else [(2.5, -k) for k in (5., 4., 3., 2.2, 1.5, .9, .4, .026)], S), 1)
        if stone:                          # cut by hand: no wheel is round, no face is flat
            ph = r.uniform(0, 6.28, 12)
            for i, V in enumerate(g.V):
                a = np.arctan2(V[:, 2], V[:, 0]); R = np.hypot(V[:, 0], V[:, 2]); f = sum(m * np.sin(k * a + ph[j] + 1.3 * V[:, 1] * (j % 3)) for j, (k, m) in enumerate(((2, .012), (3, .012), (5, .010), (9, .007), (14, .006), (23, .004)))); w = np.clip((R - 1.7) / .7, 0, 1); V = V.copy(); V[:, 0] *= 1 + f * w; V[:, 2] *= 1 + f * w
                V[:, 1] += (V[:, 1] < 1) * .05 * np.sin(1.1 * V[:, 0] + ph[6]) * np.sin(.9 * V[:, 2] + ph[7]) - .10 * np.clip(np.sin(4 * a + ph[8]) - .86, 0, 1) * (R > 2.4) * (V[:, 1] < .1) * -4; g.V[i] = V
    o = g.make(f'old_{kind}{i}_{year or ""}', c, [mat_cap(), mat_flank()]); o['seed'] = float(r.uniform(0, 9)); o['flip'] = float(r.choice([-1, 1])); o['lm'] = float(r.choice([-1, 1])); q['lx'], q['lz'] = [float(k) for k in r.uniform(-.09, .09, 2)]; o['pitch'] = L_DRUM / 365 * (1 if kind == 'steel' else 2.2 if kind == 'iron' else 5.); o['drawn'] = 0. if stone else 1.
    for k, d in (('pc', 'grey'), ('fc', 'white'), ('dc', 'rusty'), ('ringc', 'grey')): o[k] = tuple(COL[q.pop(k, d)])
    for k, v in q.items():
        if isinstance(v, (int, float)) and k != 'lm': o[k] = float(v)
    return o
