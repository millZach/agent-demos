"""Mesh and material kit for the clocks. Parts are numpy arrays; a Builder joins them into one mesh with material slots."""
import bpy, bmesh, math, random, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
TEX = '/root/work/alice/tex/'
rng = np.random.default_rng(1700); PI = math.pi
def rad(a): return math.radians(a)


class Part:
    def __init__(s, v, loops, sizes, uv=None, nor=None, edge=None, tone=None):
        s.v = np.asarray(v, float).reshape(-1, 3); s.l = np.asarray(loops, int); s.s = np.asarray(sizes, int)
        s.uv = uv; s.n = nor; s.e = np.zeros(len(s.v)) if edge is None else edge
        s.tone = rng.uniform(.86, 1.12) if tone is None else tone

    def xf(s, M):
        M = np.array(M); s.v = s.v @ M[:3, :3].T + M[:3, 3]
        if s.n is not None: s.n = s.n @ np.linalg.inv(M[:3, :3]); s.n /= np.linalg.norm(s.n, axis=1, keepdims=True) + 1e-12
        if np.linalg.det(M[:3, :3]) < 0:
            st = np.cumsum(s.s) - s.s; idx = np.concatenate([np.arange(a + k - 1, a - 1, -1) for a, k in zip(st, s.s)]); s.l = s.l[idx]
            if s.uv is not None: s.uv = s.uv[idx]
            if s.n is not None: s.n = s.n[idx]
        return s

    def at(s, x=0, y=0, z=0): s.v = s.v + np.array([x, y, z]); return s
    def rot(s, ax, deg): return s.xf(Matrix.Rotation(rad(deg), 4, ax))
    def mirx(s): return s.xf(Matrix.Diagonal((-1, 1, 1, 1)))
    def copy(s): return Part(s.v.copy(), s.l.copy(), s.s.copy(), None if s.uv is None else s.uv.copy(), None if s.n is None else s.n.copy(), s.e.copy(), s.tone)

    def fnor(s):
        st = np.cumsum(s.s) - s.s; a = s.v[s.l[st]]; b = s.v[s.l[st + 1]]; c = s.v[s.l[st + 2]]; n = np.cross(b - a, c - a)
        q = s.s > 3
        if q.any(): d = s.v[s.l[st + np.where(q, 3, 0)]]; n = np.where(q[:, None], np.cross(c - a, d - b), n)
        return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)

    def boxuv(s, grain='x', off=True):
        n = np.abs(s.fnor()); ax = n.argmax(1); g = 'xyz'.index(grain); fl = np.repeat(ax, s.s); p = s.v[s.l]; uv = np.zeros((len(p), 2))
        for a in range(3):
            m = fl == a
            if a == g: o = [k for k in range(3) if k != g]; uv[m] = p[m][:, o] * (.3, 1)
            else: o = [k for k in range(3) if k not in (a, g)][0]; uv[m, 0] = p[m, g]; uv[m, 1] = p[m, o]
        s.uv = uv + (rng.random(2) if off else 0); return s

    def planar(s, cx, cz, half, halfz=None):
        p = s.v[s.l]; hz = halfz or half; s.uv = np.stack([(p[:, 0] - cx) / (2 * half) + .5, (p[:, 2] - cz) / (2 * hz) + .5], 1); return s

    def auto(s, ang=35):
        me = tomesh(s); me.set_sharp_from_angle(angle=rad(ang)); a = np.zeros(len(s.l) * 3); me.corner_normals.foreach_get('vector', a); s.n = a.reshape(-1, 3); bpy.data.meshes.remove(me); return s

    def wob(s, amp, scale=8, seed=0):
        r = np.random.default_rng(seed); f = r.normal(size=(3, 3)) * scale; ph = r.random((3, 3)) * 6; s.v = s.v + amp * sum(np.sin(s.v @ f.T + ph[k]) for k in range(3)) / 1.7; return s


def tomesh(p, name='t'):
    me = bpy.data.meshes.new(name); me.vertices.add(len(p.v)); me.vertices.foreach_set('co', p.v.ravel()); me.loops.add(len(p.l)); me.loops.foreach_set('vertex_index', p.l)
    me.polygons.add(len(p.s)); me.polygons.foreach_set('loop_start', np.cumsum(p.s) - p.s); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(p.s), bool)); return me


def grid(nu, nv, closeu=False, closev=False):
    """quads of a (nu x nv) lattice, index = i*nv+j"""
    i = np.arange(nu if closeu else nu - 1); j = np.arange(nv if closev else nv - 1); I, J = np.meshgrid(i, j, indexing='ij'); I = I.ravel(); J = J.ravel(); I2 = (I + 1) % nu; J2 = (J + 1) % nv
    return np.stack([I * nv + J, I2 * nv + J, I2 * nv + J2, I * nv + J2], 1)


def rbox(x0, x1, y0, y1, z0, z1, b=.0015, grain='x', cut=.06, seg=2):
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); h = np.array([x1 - x0, y1 - y0, z1 - z0]) / 2; b = min(b, h.min() * .98)
    fr = [0, 1] if seg == 2 else [0, .414, 1]; C = []
    for a in range(3):
        q = h[a] - b; k = max(1, int(math.ceil(2 * q / cut))); inner = list(np.linspace(-q, q, k + 1)); C.append(np.array([-q - f * b for f in fr[:0:-1]] + inner + [q + f * b for f in fr[1:]]))
    V = []; L = []; NN = []; E = []; base = 0
    for a in range(3):
        for sg in (-1, 1):
            u, v = (a + 1) % 3, (a + 2) % 3; U, W = np.meshgrid(C[u], C[v], indexing='ij'); P = np.zeros((U.size, 3)); P[:, a] = sg * h[a]; P[:, u] = U.ravel(); P[:, v] = W.ravel()
            q = h - b; inn = np.clip(P, -q, q); d = P - inn; ln = np.linalg.norm(d, axis=1, keepdims=True); d = d / ln; NN.append(d); V.append(inn + d * b)
            E.append(((np.abs(P) > q + 1e-9).sum(1) > 1).astype(float)); f = grid(len(C[u]), len(C[v])); f = f if sg > 0 else f[:, ::-1]; L.append(f + base); base += len(P)
    V = np.concatenate(V) + c; L = np.concatenate(L); NN = np.concatenate(NN); p = Part(V, L.ravel(), np.full(len(L), 4), nor=NN[L.ravel()], edge=np.concatenate(E)); return p.boxuv(grain)


def lathe(prof, seg=48, ang=35, uvs=1., arc=None):
    """prof [(r,z)] bottom to top outside, round Z"""
    P = np.array(prof, float); n = len(P); full = arc is None; m = seg if full else seg + 1; t = np.arange(m) / seg * (2 * PI if full else rad(arc))
    V = np.stack([P[None, :, 0] * np.cos(t)[:, None], P[None, :, 0] * np.sin(t)[:, None], np.broadcast_to(P[None, :, 1], (m, n))], -1).reshape(-1, 3); f = grid(m, n, closeu=full)
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); rr = max(P[:, 0].max(), 1e-4); fi = np.arange(len(f)) // (n - 1); fj = np.arange(len(f)) % (n - 1)
    U = np.stack([ln[fj], ln[fj], ln[fj + 1], ln[fj + 1]], 1); T = np.stack([fi, fi + 1, fi + 1, fi], 1) / seg * 2 * PI * rr
    p = Part(V, f.ravel(), np.full(len(f), 4), uv=np.stack([U.ravel(), T.ravel()], 1) * uvs + rng.random(2)); return weld(p).auto(ang)


def weld(p):
    """drop zero-area corners at the poles"""
    k = np.round(p.v, 7); u, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); l = inv[p.l]; q = l.reshape(-1, 4); uv = p.uv.reshape(-1, 4, 2) if p.uv is not None else None; L = []; S = []; UU = []
    dup = (q == np.roll(q, -1, 1)); nd = dup.sum(1); ok = nd == 0; L.append(q[ok].ravel()); S.append(np.full(ok.sum(), 4)); UU.append(uv[ok].reshape(-1, 2)) if uv is not None else 0
    o = nd == 1
    if o.any(): keep = ~dup[o]; L.append(q[o][keep]); S.append(np.full(o.sum(), 3)); UU.append(uv[o][keep]) if uv is not None else 0
    return Part(u, np.concatenate(L), np.concatenate(S), uv=np.concatenate(UU) if uv is not None else None, tone=p.tone)


def mould(path, prof, closed=False, ang=28, cut=.08):
    """profile (out, up) swept along a path in XY with true mitres. outward is to the right of travel"""
    P = [np.array(q, float) for q in path]; n = len(P); prof = np.array(prof, float); m = len(prof); rings = []; dist = []; D = 0
    segn = n if closed else n - 1; dirs = [(P[(i + 1) % n] - P[i]) / np.linalg.norm(P[(i + 1) % n] - P[i]) for i in range(segn)]; nr = [np.array([d[1], -d[0]]) for d in dirs]
    def mit(i):
        if closed: a, b = nr[i - 1], nr[i]
        elif i == 0: return nr[0]
        elif i == n - 1: return nr[-1]
        else: a, b = nr[i - 1], nr[i]
        s = a + b; return s / max(.2, s.dot(a))
    parts = []; ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); V = []; F = []; UV = []; base = 0; ro = rng.random(2)
    for i in range(segn):
        a, b = P[i], P[(i + 1) % n]; ma, mb = mit(i), mit((i + 1) % n); L = np.linalg.norm(b - a); k = max(1, int(L / cut)); t = np.linspace(0, 1, k + 1)
        o = prof[:, 0][None, :, None]; A_ = a + o * ma; B_ = b + o * mb; q = A_ * (1 - t)[:, None, None] + B_ * t[:, None, None]; v = np.concatenate([q, np.broadcast_to(prof[:, 1][None, :, None], (k + 1, m, 1))], -1)
        f = grid(k + 1, m); uu = (q @ dirs[i]) + rng.random(); uv = np.stack([uu, np.broadcast_to(ln, (k + 1, m))], -1).reshape(-1, 2) + ro * (0, 1)
        V.append(v.reshape(-1, 3)); F.append(f + base); UV.append(uv[f.ravel()]); base += (k + 1) * m
    V = np.concatenate(V); F = np.concatenate(F); p = Part(V, F.ravel(), np.full(len(F), 4), uv=np.concatenate(UV)); p.auto(ang)
    return p


def sides3(w, yf, yb): return [(-w / 2, yb), (-w / 2, yf), (w / 2, yf), (w / 2, yb)]


# moulding profiles: lists of (out, up), all from below to above, unit free helpers
def arc(cx, cz, r, a0, a1, n=6): return [(cx + r * math.cos(rad(a0 + (a1 - a0) * i / n)), cz + r * math.sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def cavetto(h, o, n=7): return [(o * (1 - math.cos(PI / 2 * i / n)), h * math.sin(PI / 2 * i / n)) for i in range(n + 1)]     # hollow, spreading upward
def ovolo(h, o, n=7): return [(o * math.sin(PI / 2 * i / n), h * (1 - math.cos(PI / 2 * i / n))) for i in range(n + 1)]       # round, spreading upward
def ogee(h, o, n=10): return [(o * (.5 - .5 * math.cos(PI * i / n)), h * i / n) for i in range(n + 1)]
def bead(h): return [(h / 2 * math.sin(PI * i / 7), h * (.5 - .5 * math.cos(PI * i / 7))) for i in range(8)]


def chain(*segs, o0=0., z0=0.):
    """stack profile pieces; numbers move: ('o',d) step out, ('z',d) step up"""
    P = [(-.012, z0), (o0, z0)]; o, z = o0, z0
    for s in segs:
        if isinstance(s, tuple): o += s[1] if s[0] == 'o' else 0; z += s[1] if s[0] == 'z' else 0; P.append((o, z))
        else:
            q = [(o + a, z + b) for a, b in s]; P += q[1:]; o, z = q[-1]
    P.append((-.012, z)); return P


def tube(path, r, seg=10, closed=False, twist=None, ang=60, cap=True):
    """round bar along a 3D path; r may be a list. twist=(strands, turns_per_metre, depth)"""
    P = np.array(path, float); n = len(P); r = np.broadcast_to(np.array(r, float), (n,)); T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not closed: T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); U = []
    for t in T: u = u - t * u.dot(t); u = u / (np.linalg.norm(u) + 1e-12); U.append(u)
    U = np.array(U)
    if closed:   # spread the closing twist
        w0 = np.cross(T[0], U[0]); e = U[-1] - T[0] * U[-1].dot(T[0]); a = math.atan2(e.dot(w0), e.dot(U[0])); W = np.cross(T, U); k = -a * np.arange(n) / n; U = U * np.cos(k)[:, None] + W * np.sin(k)[:, None]
    W = np.cross(T, U); a = np.arange(seg) / seg * 2 * PI; ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); R_ = np.repeat(r[:, None], seg, 1)
    if twist: R_ = R_ * (1 - twist[2] + twist[2] * np.abs(np.cos((a[None] - ln[:, None] * twist[1] * 2 * PI) * twist[0] / 2)))
    V = P[:, None] + R_[..., None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None]); f = grid(n, seg, closeu=closed, closev=True)[:, ::-1]
    fi = np.arange(len(f)) // seg; fj = np.arange(len(f)) % seg; ln2 = np.append(ln, ln[-1] + (np.linalg.norm(P[0] - P[-1]) if closed else 0)); q = 2 * PI * float(r.max()) / seg
    uv = np.stack([np.stack([ln2[fi], ln2[fi], ln2[fi + 1], ln2[fi + 1]], 1)[:, [0, 1, 2, 3]].ravel(), (np.stack([fj + 1, fj, fj, fj + 1], 1) * q).ravel()], 1); L = f.ravel(); S = np.full(len(f), 4)
    if not closed and cap:
        L = np.concatenate([L, np.arange(seg), np.arange(seg)[::-1] + (n - 1) * seg]); S = np.concatenate([S, [seg, seg]]); uv = np.concatenate([uv, np.zeros((2 * seg, 2))])
    return Part(V.reshape(-1, 3), L, S, uv=uv + rng.random(2)).auto(ang)


def plate(loops, t, b=.0004, grain='x', res=2, ang=30):
    """flat piece cut from sheet: loops of (x,z), holes by even-odd; t thick centred on y=0, bevel b. front is -y"""
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; b = min(b, t * .45); cu.extrude = t / 2 - b; cu.bevel_depth = b; cu.bevel_resolution = 0 if res < 3 else 1; cu.offset = -b
    for lp in loops:
        q = np.array(lp, float); sp = cu.splines.new('POLY'); sp.points.add(len(q) - 1); sp.points.foreach_set('co', np.concatenate([q, np.zeros((len(q), 1)), np.ones((len(q), 1))], 1).ravel()); sp.use_cyclic_u = True
    ob = bpy.data.objects.new('p', cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    p = frommesh(me); bpy.data.meshes.remove(me); p.rot('X', 90)
    fn = np.abs(p.fnor()); bev = (fn.max(1) < .97) & (fn[:, 1] > .2); e = np.zeros(len(p.v)); e[p.l[np.repeat(bev, p.s)]] = .7; p.e = e; p.flat = (p.v.max(0) - p.v.min(0)).max() > .12; return p.boxuv(grain).auto(ang)


def frommesh(me):
    v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); l = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', l); s = np.zeros(len(me.polygons), int); me.polygons.foreach_get('loop_total', s); return Part(v, l, s)


def circle(r, n=48, c=(0, 0), a0=0): return [(c[0] + r * math.sin(2 * PI * i / n + a0), c[1] + r * math.cos(2 * PI * i / n + a0)) for i in range(n)]
def rect(x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def mir(half): return list(half) + [(-x, z) for x, z in reversed(half) if abs(x) > 1e-9]     # right side going up


def spline(pts, n=8, closed=False):
    """Catmull-Rom through points of any dimension"""
    P = [np.array(p, float) for p in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = [P[(i + k) % m] if closed else P[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        for j in range(n): t = j / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed: out.append(tuple(P[-1]))
    return out


def ribbon2d(path, w):
    """outline of a tapering stroke. w function of 0..1 or number"""
    P = np.array(path); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; N_ = np.stack([-T[:, 1], T[:, 0]], 1); t = np.linspace(0, 1, len(P)); W = np.array([w(q) if callable(w) else w for q in t])[:, None] / 2
    return [tuple(q) for q in P + N_ * W] + [tuple(q) for q in (P - N_ * W)[::-1]]


def wheel(n, r, hub=.12, spokes=4, rim=.16, tooth=None, t=.0022, kind='cog', spw=.09, b=.0002):
    """clock wheel cut from plate, crossings with curved corners"""
    m = 2 * PI * r / n if tooth is None else tooth; L = []
    for i in range(n):
        a = 2 * PI * i / n; s = 2 * PI / n
        if kind == 'cog':
            for u, q in ((-.27, -m * .62), (-.25, -m * .1), (-.12, m * .28), (0, m * .36), (.12, m * .28), (.25, -m * .1), (.27, -m * .62)): L.append(((r + q) * math.sin(a + u * s), (r + q) * math.cos(a + u * s)))
        else:      # escape wheel, raked pointed teeth
            for u, q in ((-.40, -m * .9), (-.05, -m * .75), (.36, 0), (.42, 0), (.44, -m * .9)): L.append(((r + q) * math.sin(a + u * s), (r + q) * math.cos(a + u * s)))
    loops = [L]; ri = r * (1 - rim) - m * .5; rh = r * hub
    if spokes:
        for k in range(spokes):
            a0 = 2 * PI * k / spokes; a1 = 2 * PI * (k + 1) / spokes; do = r * spw / 2 / ri; di = r * spw / 2 / (rh * 1.05); q = []; f = .16
            for i in range(9): a = a0 + do * 1.5 + (a1 - a0 - do * 3) * i / 8; q.append((ri * math.sin(a), ri * math.cos(a)))
            am = (a0 + a1) / 2
            for i in range(5): a = a1 - min(di * 1.1, (a1 - a0) * .42) + (-(a1 - a0) + 2 * min(di * 1.1, (a1 - a0) * .42)) * i / 4; q.append((rh * 1.05 * math.sin(a), rh * 1.05 * math.cos(a)))
            loops.append(q)
    return plate(loops, t, b)


def yax(p): return p.rot('X', 90)       # lathe axis Z -> front -Y


def arbor(y0, y1, r=.0012, seg=10): return yax(lathe([(0, -y1), (r * .5, -y1), (r, -y1 + r), (r, -y0 - r), (r * .5, -y0), (0, -y0)], seg))


def relief(name, half, depth, gap=.0, n=105):
    """one cast spandrel at the lower left corner (corner at 0,0), size .66*half"""
    h = np.load(f'{TEX}clk_{name}/spandrel.npy'); k = h.shape[0] // n; h = h[:k * n, :k * n].reshape(n, k, n, k).max(axis=(1, 3)) * .6 + h[k // 2:k * n:k, k // 2:k * n:k][:n, :n] * .4; U = .66 * half
    xs = (np.arange(n) + .5) / n * U; Xg, Zg = np.meshgrid(xs, xs); f = grid(n, n); hv = h.ravel(); keep = (hv[f] > .008).any(1); f = f[keep]; V = np.stack([Xg.ravel(), -(hv - .009) * half * depth, Zg.ravel()], 1); used = np.unique(f); mp = np.zeros(n * n, int); mp[used] = np.arange(len(used)); f = mp[f]
    p = Part(V[used], f.ravel(), np.full(len(f), 4)); q = p.fnor()
    if q[:, 1].mean() > 0: p.l = p.l.reshape(-1, 4)[:, ::-1].ravel()
    p.e = np.clip(hv[used] / .04 - .35, 0, 1); return p.boxuv('x').auto(80)


def pane(x0, x1, z0, z1, y, amp=.00012, seed=0, arch=0):
    nx = max(6, int((x1 - x0) / .02)); nz = max(6, int((z1 - z0) / .02)); X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz), indexing='ij'); r = np.random.default_rng(seed); Y = np.zeros_like(X)
    for k in range(6): a = r.uniform(0, 6.3); f = r.uniform(12, 55); Y += np.sin((X * math.cos(a) + Z * math.sin(a)) * f + r.uniform(0, 6)) / f * 12
    f = grid(nx, nz); return Part(np.stack([X.ravel(), y + Y.ravel() * amp * 2, Z.ravel()], 1), f.ravel(), np.full(len(f), 4)).boxuv('x').auto(80)


class Builder:
    def __init__(s): s.p = []; s.m = []
    def add(s, p, mat): s.p.append(p); s.m.append(mat); return p
    def mirror(s, p, mat): s.add(p, mat); q = p.copy().mirx(); q.uv = q.uv + rng.random(2) if q.uv is not None else None; s.add(q, mat)

    def make(s, name, coll, parent=None, origin=(0, 0, 0), rot=None, ao=.08, env=None, rays=20, bake=None):
        """bake: matrix applied to the geometry around the origin before it becomes local"""
        mats = []; O = np.array(origin); [mats.append(m) for m in s.m if m not in mats]
        base = 0; V = []; L = []; S = []; UV = []; NO = []; E = []; T = []; MI = []
        for p, m in zip(s.p, s.m):
            if p.n is None: p.auto()
            if p.uv is None: p.boxuv('x')
            V.append(p.v); L.append(p.l + base); base += len(p.v); S.append(p.s); UV.append(p.uv); NO.append(p.n); E.append(p.e); T.append(np.full(len(p.v), p.tone)); MI.append(np.full(len(p.s), mats.index(m)))
        P = Part(np.concatenate(V) - O, np.concatenate(L), np.concatenate(S)); no = np.concatenate(NO); me = tomesh(P, name); me.polygons.foreach_set('material_index', np.concatenate(MI)); [me.materials.append(m) for m in mats]
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.concatenate(UV).astype(np.float32).ravel()); me.normals_split_custom_set(no)
        for nm, d in (('edge', np.concatenate(E)), ('tone', np.concatenate(T))): a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', d.astype(np.float32))
        # occlusion baked per vertex, so dirt sits where dirt sits
        vn = np.zeros((len(P.v), 3)); np.add.at(vn, P.l, no); vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9; A_ = np.ones(len(P.v), np.float32)
        if ao:
            polys = []; st = np.cumsum(P.s) - P.s; ll = P.l.tolist(); polys = [ll[a:a + k] for a, k in zip(st.tolist(), P.s.tolist())]; bv = BVHTree.FromPolygons(P.v.tolist(), polys); r = np.random.default_rng(3); D = r.normal(size=(rays, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
            for i in range(len(P.v)):
                n = vn[i]; o = Vector(P.v[i] + n * .0004); hit = 0
                for d in D:
                    q = n + d * .95; h = bv.ray_cast(o, Vector(q), ao)
                    if h[3] is not None: hit += 1 - .6 * h[3] / ao
                A_[i] = 1 - hit / rays
        k = 0
        for p in s.p:      # big sheets have no inner points to carry a gradient: give them one even value instead of smears
            if getattr(p, 'flat', False): A_[k:k + len(p.v)] = np.percentile(A_[k:k + len(p.v)], 85)
            k += len(p.v)
        a = me.attributes.new('ao', 'FLOAT', 'POINT'); a.data.foreach_set('value', A_); ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob.location = origin
        if parent: ob.parent = parent; ob.location = Vector(origin) - parent.location
        if rot is not None: ob.rotation_euler = rot
        ob['tris'] = int((P.s - 2).sum()); return ob


# ================================================================= materials
class G:
    """tiny node writer"""
    def __init__(s, name):
        m = bpy.data.materials.get(name)
        if m: bpy.data.materials.remove(m)
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('ShaderNodeOutputMaterial'); s.x = 0

    def n(s, typ, **kw):
        q = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(q, k, v)
        return q

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and sock.type == 'RGBA' else v

    def math(s, op, a, b=None, c=None, clamp=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.set(q.inputs[i], v)
        return q.outputs[0]

    def ramp(s, v, a, b, lo=0., hi=1.):
        q = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); [s.set(q.inputs[i], k) for i, k in enumerate((v, a, b, lo, hi))]; return q.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        q = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode, clamp_factor=True); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]

    def attr(s, n): return s.n('ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    def noise(s, scale, det=4, rough=.6, vec=None, dist=0.):
        q = s.n('ShaderNodeTexNoise'); s.set(q.inputs['Vector'], vec or s.obj()); s.set(q.inputs['Scale'], scale); s.set(q.inputs['Detail'], det); s.set(q.inputs['Roughness'], rough); s.set(q.inputs['Distortion'], dist); return q.outputs[0]

    def obj(s):
        if not hasattr(s, '_o'): s._o = s.n('ShaderNodeTexCoord').outputs['Object']
        return s._o

    def uv(s, sc=(1, 1, 1), rot=0.):
        q = s.n('ShaderNodeMapping'); s.set(q.inputs['Vector'], s.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]); q.inputs['Scale'].default_value = sc; q.inputs['Rotation'].default_value = (0, 0, rot); return q.outputs[0]

    def img(s, path, vec=None, color=True, ext='REPEAT'):
        im = bpy.data.images.load(TEX + path, check_existing=True); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; q = s.n('ShaderNodeTexImage', image=im, extension=ext)
        if vec: s.set(q.inputs[0], vec)
        return q.outputs[0]

    def sep(s, c): return s.n('ShaderNodeSeparateColor'), c
    def rgb(s, c): q = s.n('ShaderNodeSeparateColor'); s.set(q.inputs[0], c); return q.outputs
    def rnd(s, lo, hi): return s.math('MULTIPLY_ADD', s.n('ShaderNodeObjectInfo').outputs['Random'], hi - lo, lo)
    def up(s): q = s.n('ShaderNodeSeparateXYZ'); s.set(q.inputs[0], s.n('ShaderNodeNewGeometry').outputs['Normal']); return q.outputs[2]
    def nmap(s, c, st): q = s.n('ShaderNodeNormalMap', uv_map='UVMap'); s.set(q.inputs[1], c); s.set(q.inputs[0], st); return q.outputs[0]
    def bump(s, h, st, dist, nor=None): q = s.n('ShaderNodeBump'); s.set(q.inputs['Height'], h); s.set(q.inputs['Strength'], st); s.set(q.inputs['Distance'], dist); s.set(q.inputs['Normal'], nor) if nor else 0; return q.outputs[0]

    def pbr(s, **k):
        b = s.n('ShaderNodeBsdfPrincipled')
        for a, v in k.items(): s.set(b.inputs[a.replace('_', ' ')], v)
        s.t.links.new(b.outputs[0], s.out.inputs[0]); return s.m


def wood(name, tex, wear=(.34, .17, .065), rough=0., dust=.62, spec=.5, nst=.6, edge=.6, scale=1.):
    g = G(name); v = g.uv((scale,) * 3); c = g.img(tex + '/diff.png', v, ext='MIRROR'); rm = g.rgb(g.img(tex + '/rm.png', v, False, 'MIRROR')); ao = g.attr('ao'); fine = g.noise(90, 5); big = g.noise(7, 3)
    c = g.mix(1., c, g.n('ShaderNodeCombineColor').outputs[0], 'MULTIPLY') if False else c
    hs = g.n('ShaderNodeHueSaturation'); g.set(hs.inputs['Color'], c); g.set(hs.inputs['Value'], g.math('MULTIPLY', g.attr('tone'), g.rnd(.85, 1.15))); c = hs.outputs[0]
    e = g.math('MULTIPLY', g.attr('edge'), g.ramp(g.math('ADD', g.math('MULTIPLY', fine, .5), g.math('MULTIPLY', big, .5)), .46, .60)); c = g.mix(g.math('MULTIPLY', e, edge), c, wear)
    gr = g.math('MULTIPLY', g.ramp(ao, .88, .35), g.ramp(fine, .25, .6, .55, 1.)); c = g.mix(g.math('MULTIPLY', gr, .82), c, (.010, .0065, .004))
    du = g.math('MULTIPLY', g.ramp(g.up(), .55, .95), g.ramp(g.noise(24, 5), .32, .62, .30, 1.)); du = g.math('MULTIPLY', du, dust); c = g.mix(du, c, (.21, .175, .135))
    r = g.math('ADD', rm[0], g.math('ADD', g.math('MULTIPLY', gr, .3), g.math('ADD', g.math('MULTIPLY', du, 1.1), rough)), clamp=True)
    return g.pbr(Base_Color=c, Roughness=r, Specular_IOR_Level=spec, Normal=g.nmap(g.img(tex + '/nor.png', v, False, 'MIRROR'), nst))


def metal(name, base, dark, r0=.2, r1=.55, tarn=(.45, .68), scale=30, scr=.25, edge=(1, 1, 1), smear=.10, dust=.25, aog=.9, aniso=0.):
    """old polished metal: bright where hands and dusters reach, brown in the corners"""
    g = G(name); ao = g.attr('ao'); n1 = g.noise(scale, 6, .62); n2 = g.noise(scale * 7, 3); q = g.math('ADD', g.math('MULTIPLY', n1, .75), g.math('MULTIPLY', n2, .25)); t = g.ramp(q, *tarn)
    occ = g.ramp(ao, .9, .3); t2 = g.math('ADD', g.math('MULTIPLY', t, .62), g.math('MULTIPLY', occ, aog), clamp=True); c = g.mix(t2, base, dark); e = g.math('MULTIPLY', g.attr('edge'), g.ramp(n2, .35, .6)); c = g.mix(g.math('MULTIPLY', e, .65), c, tuple(min(1, a * 1.12) for a in base))
    v = g.uv((4, 4, 4)); sm = g.img('Smear005/Smear005_2K-JPG_Opacity.jpg', v, False); sc = g.img('Scratches004/Scratches004_2K-JPG_NormalGL.jpg', g.uv((7, 7, 7), .5), False)
    du = g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(g.up(), .6, .97), g.ramp(g.noise(60, 4), .3, .65)), dust); c = g.mix(du, c, (.19, .16, .125)); c = g.mix(1., c, g.combine(g.rnd(.9, 1.06)) if hasattr(g, 'combine') else c, 'MULTIPLY') if False else c
    r = g.math('ADD', g.math('MULTIPLY_ADD', t2, r1 - r0, r0), g.math('ADD', g.math('MULTIPLY', sm, smear), g.math('MULTIPLY', du, .8)), clamp=True); met = g.math('SUBTRACT', 1., g.math('MULTIPLY', g.math('MAXIMUM', du, g.math('MULTIPLY', occ, .5)), .9))
    if aniso:   # turned on the lathe: fine circular lines, so highlights fan out from the middle. U of the UV runs along the radius
        ta = g.n('ShaderNodeTangent', direction_type='UV_MAP', uv_map='UVMap'); m = g.pbr(Base_Color=c, Roughness=r, Metallic=met, Anisotropic=aniso, Anisotropic_Rotation=.25, Tangent=ta.outputs[0]); return m
    return g.pbr(Base_Color=c, Roughness=r, Metallic=met, Normal=g.nmap(sc, scr))


def dial(name, d, tag='', nst=1., coat=0., rough=0., dust=0., spec=.35):
    g = G(name); c = g.img(f'clk_{d}/{tag}diff.png'); rm = g.rgb(g.img(f'clk_{d}/{tag}rm.png', None, False)); ao = g.ramp(g.attr('ao'), .55, .0); c = g.mix(g.math('MULTIPLY', ao, .75), c, (.30, .25, .20), 'MULTIPLY')
    k = dict(Base_Color=c, Roughness=g.math('ADD', rm[0], rough, clamp=True), Metallic=rm[1], Specular_IOR_Level=spec); f = TEX + f'clk_{d}/{tag}nor.png'
    import os
    if os.path.exists(f): k['Normal'] = g.nmap(g.img(f'clk_{d}/{tag}nor.png', None, False), nst)
    if coat: k['Coat Weight'] = coat; k['Coat Roughness'] = .08
    return g.pbr(**k)


def plain(name, col, rough=.6, metallic=0., var=.3, scale=40, dust=0.):
    g = G(name); n = g.noise(scale, 5); ao = g.ramp(g.attr('ao'), .9, .3); c = g.mix(g.math('MULTIPLY', n, var * 2), col, tuple(a * .35 for a in col)); c = g.mix(g.math('MULTIPLY', ao, .75), c, tuple(a * .15 for a in col))
    if dust: c = g.mix(g.math('MULTIPLY', g.ramp(g.up(), .4, .9), dust), c, (.2, .17, .13))
    return g.pbr(Base_Color=c, Roughness=g.math('MULTIPLY_ADD', n, .25, rough - .12), Metallic=metallic)


def glass(name, dirt=.035, rough=.0, gain=1.7):
    """thin pane: transparent plus schlick mirror, faint wiping streaks; clear to shadow rays"""
    g = G(name); ge = g.n('ShaderNodeNewGeometry'); dt = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.set(dt.inputs[0], ge.outputs['Normal']); g.set(dt.inputs[1], ge.outputs['Incoming']); c = g.math('ABSOLUTE', dt.outputs['Value'])
    f = g.math('MULTIPLY', g.math('MULTIPLY_ADD', g.math('POWER', g.math('SUBTRACT', 1., c), 5.), .96, .04), gain, clamp=True); v = g.uv((2.2, 2.2, 2.2), .3); sm = g.img('Smear005/Smear005_2K-JPG_Opacity.jpg', v, False)
    gl = g.n('ShaderNodeBsdfAnisotropic') if False else g.n('ShaderNodeBsdfGlossy'); g.set(gl.inputs['Color'], (1, 1, 1)); g.set(gl.inputs['Roughness'], g.math('MULTIPLY_ADD', sm, .12, .012 + rough)); tr = g.n('ShaderNodeBsdfTransparent'); g.set(tr.inputs[0], (.965, .975, .955)); m1 = g.n('ShaderNodeMixShader'); g.set(m1.inputs[0], f); g.set(m1.inputs[1], tr.outputs[0]); g.set(m1.inputs[2], gl.outputs[0])
    df = g.n('ShaderNodeBsdfDiffuse'); g.set(df.inputs[0], (.55, .5, .42)); d = g.math('MULTIPLY', g.math('ADD', g.ramp(g.noise(14, 6, .7), .42, .75), g.math('MULTIPLY', sm, .8)), dirt); m2 = g.n('ShaderNodeMixShader'); g.set(m2.inputs[0], d); g.set(m2.inputs[1], m1.outputs[0]); g.set(m2.inputs[2], df.outputs[0])
    lp = g.n('ShaderNodeLightPath'); t2 = g.n('ShaderNodeBsdfTransparent'); m3 = g.n('ShaderNodeMixShader'); g.set(m3.inputs[0], lp.outputs['Is Shadow Ray']); g.set(m3.inputs[1], m2.outputs[0]); g.set(m3.inputs[2], t2.outputs[0]); g.t.links.new(m3.outputs[0], g.out.inputs[0]); return g.m


def materials():
    M = {}
    M['walnut'] = wood('CLK_walnut', 'clk_w_walnut'); M['burr'] = wood('CLK_walnut_figured', 'clk_w_burr', scale=1.35, rough=-.04); M['mahog'] = wood('CLK_mahogany', 'clk_w_mahog', wear=(.30, .11, .04)); M['oak'] = wood('CLK_oak', 'clk_w_oak', wear=(.40, .24, .11), nst=1.)
    M['ebon'] = wood('CLK_ebonised', 'clk_w_ebon', wear=(.085, .045, .022), dust=.42, edge=.8); M['inside'] = wood('CLK_inside_boards', 'clk_w_oak', rough=.35, dust=.5, wear=(.2, .12, .06), spec=.25); M['string'] = plain('CLK_boxwood_line', (.36, .24, .11), .4, var=.35, scale=120)
    M['brass'] = metal('CLK_brass', (.66, .43, .165), (.16, .092, .038)); M['brass_dull'] = metal('CLK_brass_dull', (.50, .32, .125), (.085, .052, .026), r0=.30, r1=.68, tarn=(.38, .60), scale=18); M['gilt'] = metal('CLK_brass_cast', (.70, .45, .16), (.10, .055, .022), r0=.24, r1=.6, tarn=(.5, .75), scale=60, scr=.1, aog=1.1)
    M['bob'] = metal('CLK_brass_bob', (.74, .50, .20), (.30, .175, .07), r0=.24, r1=.45, tarn=(.55, .8), aniso=.75, dust=.12)
    M['blued'] = metal('CLK_blued_steel', (.030, .036, .062), (.045, .030, .024), r0=.18, r1=.5, tarn=(.52, .7), scale=80, scr=.15, dust=.1); M['steel'] = metal('CLK_steel', (.42, .40, .37), (.12, .075, .05), r0=.25, r1=.6, scale=50); M['iron'] = metal('CLK_iron', (.12, .11, .10), (.045, .026, .018), r0=.42, r1=.75, scale=40)
    M['silver'] = metal('CLK_silver', (.80, .775, .73), (.12, .095, .075), r0=.13, r1=.45, tarn=(.55, .82), scale=140, scr=.32, dust=0, smear=.12, aog=1.25); M['bell'] = metal('CLK_bell_metal', (.40, .31, .19), (.075, .07, .05), r0=.3, r1=.6, tarn=(.36, .62), scale=16); M['lead'] = metal('CLK_lead', (.21, .205, .20), (.09, .085, .08), r0=.45, r1=.75, scale=30)
    M['rope'] = plain('CLK_rope', (.23, .16, .085), .9, scale=300, var=.4); M['gut'] = plain('CLK_gut_line', (.33, .22, .10), .45, scale=200); M['ivory'] = plain('CLK_ivory', (.62, .53, .36), .35, scale=90, var=.15); M['velvet'] = plain('CLK_velvet', (.045, .008, .010), .95, scale=300); M['black'] = plain('CLK_dark_gap', (.012, .009, .007), .8)
    M['glass'] = glass('CLK_glass', dirt=.022); M['crystal'] = glass('CLK_watch_crystal', dirt=.02, gain=1.5); M['dome'] = glass('CLK_dome_glass', dirt=.03, gain=1.6)
    M['d_walnut'] = dial('CLK_dial_walnut', 'walnut'); M['d_bracket'] = dial('CLK_dial_bracket', 'bracket'); M['d_lantern'] = dial('CLK_dial_lantern', 'lantern'); M['d_english'] = dial('CLK_dial_english', 'english'); M['d_regulator'] = dial('CLK_dial_regulator', 'regulator', nst=.5); M['d_pocket'] = dial('CLK_dial_pocket', 'pocket', nst=.5); M['d_oak'] = dial('CLK_dial_oak', 'oak'); M['d_skeleton'] = dial('CLK_dial_skeleton', 'skeleton')
    M['d_tavern'] = dial('CLK_dial_tavern', 'tavern'); M['t_panel'] = dial('CLK_tavern_panel', 'tavern', 'panel_'); M['lacquer'] = dial('CLK_tavern_lacquer', 'tavern', 'plain_')
    M['d_hooded'] = dial('CLK_dial_hooded', 'hooded'); M['d_ebony'] = dial('CLK_dial_ebony', 'ebony'); M['lid'] = dial('CLK_watch_lid', 'lid'); M['d_carriage'] = dial('CLK_dial_carriage', 'carriage', nst=.5); M['d_shield'] = dial('CLK_painted_shield', 'shield')
    return M
