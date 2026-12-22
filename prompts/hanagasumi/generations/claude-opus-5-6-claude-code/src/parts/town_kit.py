"""Town helpers: a fast numpy mesh collector with per-piece colour and grain, a collector for instances, and the town's materials."""
from kit import *
_G = None
def gnd(x, y):
    """Finished ground of the terrain part (or the plain map), from one raster at 0.75 m made on the first call."""
    global _G
    if _G is None:
        try: import terrain_map as T; f = T.ground
        except Exception: f = L.height
        gx, gy = np.arange(-300, 300, .75), np.arange(-235, 262, .75); X, Y = np.meshgrid(gx, gy); _G = np.asarray(f(X.ravel(), Y.ravel())).reshape(X.shape)
    u, v = (np.asarray(x, float) + 300) / .75, (np.asarray(y, float) + 235) / .75; i, j = np.clip(u.astype(int), 0, _G.shape[1] - 2), np.clip(v.astype(int), 0, _G.shape[0] - 2); p, q = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1); return (_G[j, i] * (1 - p) + _G[j, i + 1] * p) * (1 - q) + (_G[j + 1, i] * (1 - p) + _G[j + 1, i + 1] * p) * q
WOOD, PLASTER, PAPER, CLOTH, STONE, TILE, THATCH, BAMBOO, GLAZE, IRON, STRAW, LEAF, DARK, SHINGLE, NAMAKO, SOIL, YARD = range(17)
def c3(h, k=1.0): return tuple(v * k for v in srgb(h)[:3])
def rot(rz=0.0, ry=0.0, rx=0.0):
    """Blender's XYZ euler as a matrix (x first, then y, then z)."""
    cz, sz, cy, sy, cx, sx = math.cos(rz), math.sin(rz), math.cos(ry), math.sin(ry), math.cos(rx), math.sin(rx)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
_SG = np.array([(a, b, c) for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float); _BQ = np.array(BOX_F)
def _bevel_template():
    """24 vertices (three per corner, each pulled in along two axes), 6 faces, 12 edge strips, 8 corner triangles."""
    IN = np.array([[(0 if a == ax else s[a]) for a in range(3)] for s in _SG for ax in range(3)]); idx = lambda c, ax: c * 3 + ax; Q, T = [], []
    for ax in range(3):
        for sg in (-1, 1):
            cs = [i for i in range(8) if _SG[i][ax] == sg]; o = [a for a in range(3) if a != ax]; cs.sort(key=lambda i: math.atan2(_SG[i][o[1]], _SG[i][o[0]])); Q.append([idx(i, ax) for i in cs])
    for i in range(8):
        T.append([idx(i, 0), idx(i, 1), idx(i, 2)])
        for ax in range(3):
            j = next(j for j in range(8) if _SG[j][ax] == -_SG[i][ax] and all(_SG[j][a] == _SG[i][a] for a in range(3) if a != ax))
            if j > i: o = [a for a in range(3) if a != ax]; Q.append([idx(i, o[0]), idx(j, o[0]), idx(j, o[1]), idx(i, o[1])])
    P = _SG.repeat(3, 0) - .2 * IN; out = lambda f: [int(v) for v in (f if np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[1]]) @ P[f].mean(0) > 0 else f[::-1])]
    return IN, np.array([out(q) for q in Q]), np.array([out(t) for t in T])
_BIN, _BVQ, _BVT = _bevel_template()

class MB:
    """Mesh collector. Pieces are given in the current frame (house) and get attributes: col (base colour), uvw (metres, x along the grain), tr (random, height above the ground, extra)."""
    def __init__(s, seed=1, bevel=0.0, kq=1.0):
        s.kq = kq; s.rg = np.random.default_rng(seed); s.bevel = bevel; s.B, s.RM = [], [np.eye(3)]; s.P = []; s.Q, s.T = [], []; s.n = 0; s.FR = [(np.eye(3), np.zeros(3))]; s.fr = 0
    def frame(s, yaw=0.0, at=(0, 0, 0)): s.FR.append((rot(yaw), np.asarray(at, float))); s.fr = len(s.FR) - 1; return s
    # ---- boxes are only noted down here and made all at once in obj()
    def raw(s, c, h, mat, col, R=None, ex=0.0, bv=None):
        if R is not None: s.RM.append(R); i = len(s.RM) - 1
        else: i = 0
        s.B.append((*c, *h, mat, *col, i, s.fr, ex, s.bevel if bv is None else bv)); return s
    def box(s, x0, x1, y0, y1, z0, z1, mat, col, **k): return s.raw(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2), mat, col, **k)
    def beam(s, p, q, w, h, mat, col, **k):
        """Square timber from p to q, w across (level), h deep."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; l = np.linalg.norm(d); d = d / l; a = np.cross([0, 0, 1], d) if abs(d[2]) < .999 else np.array([0, 1., 0]); a /= np.linalg.norm(a); return s.raw((p + q) / 2, (l / 2, w / 2, h / 2), mat, col, R=np.c_[d, a, np.cross(d, a)], **k)
    def add(s, V, Q=None, T=None, mat=0, col=(.5, .5, .5), uvw=None, rnd=None, ex=0.0, smooth=True, hz=None):
        V = np.asarray(V, 'f8').reshape(-1, 3); m = len(V); U = V + s.rg.uniform(0, 40, 3) if uvw is None else np.asarray(uvw, float).reshape(-1, 3); R, o = s.FR[s.fr]
        X = np.empty((m, 3)); X[:, 0] = s.rg.random() if rnd is None else rnd; X[:, 1] = V[:, 2] if hz is None else hz; X[:, 2] = ex; s.P.append(((V @ R.T + o).astype('f4'), U.astype('f4'), np.broadcast_to(np.asarray(col, 'f4'), (m, 3)), X.astype('f4')))
        for F, L_ in ((Q, s.Q), (T, s.T)):
            if F is not None and len(F): F = np.asarray(F); L_.append((F + s.n, np.full(len(F), mat), np.full(len(F), smooth)))
        s.n += m; return s
    def tube(s, P, r, mat, col, k=8, caps=True, ex=0.0, rnd=None, R=None, at=None):
        k = min(k, max(4, round(k * s.kq))) if np.ndim(ex) == np.ndim(rnd) == 0 else k; P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), n); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-12; a = np.array([0, 0, 1.]) if abs(D[0][2]) < .9 else np.array([1., 0, 0]); A = np.empty((n, 3))
        for i in range(n): a = a - D[i] * (a @ D[i]); a = a / (np.linalg.norm(a) + 1e-12); A[i] = a
        B = np.cross(D, A); t = np.linspace(0, 2 * np.pi, k, endpoint=False); V = P[:, None] + r[:, None, None] * (np.cos(t)[None, :, None] * A[:, None] + np.sin(t)[None, :, None] * B[:, None]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        U = np.stack([np.repeat(l[:, None], k, 1), r[:, None] * np.cos(t), r[:, None] * np.sin(t)], -1).reshape(-1, 3) + s.rg.uniform(0, 40, 3); V = V.reshape(-1, 3); Q = _ringq(n, k); T = []
        if caps:
            V = np.vstack([V, P[0], P[-1]]); U = np.vstack([U, U[0], U[-1]]); e = n * k; j = np.arange(k); T = np.vstack([np.c_[np.full(k, e), (j + 1) % k, j], np.c_[np.full(k, e + 1), (n - 1) * k + j, (n - 1) * k + (j + 1) % k]])
        if R is not None: V = V @ R.T
        if at is not None: V = V + np.asarray(at, float)
        return s.add(V, Q, T, mat, col, U, rnd, ex)
    def lathe(s, prof, mat, col, at=(0, 0, 0), k=16, R=None, ex=0.0, squash=None, rnd=None, smooth=True, uvw=None):
        """prof: [(radius, height)] from bottom to top. A sharp corner: give the point twice."""
        k = min(k, max(6, round(k * s.kq))) if uvw is None and np.ndim(ex) == np.ndim(rnd) == 0 else k; prof = np.asarray(prof, float)
        if s.kq < 1 and uvw is None and np.ndim(ex) == np.ndim(rnd) == 0:                # coarser copies: leave out rings that hardly change the outline
            q = _slim(prof, .0015 if s.kq > .5 else .012); prof = prof[q]; col = np.asarray(col, float); col = col[q] if col.ndim == 2 else col
        n = len(prof); t = np.linspace(0, 2 * np.pi, k, endpoint=False); V = np.stack([prof[:, :1] * np.cos(t), prof[:, :1] * np.sin(t), np.repeat(prof[:, 1:], k, 1)], -1).reshape(-1, 3)
        if squash is not None: V = V * squash
        U = np.c_[V[:, 2], V[:, 0], V[:, 1]] + s.rg.uniform(0, 40, 3) if uvw is None else uvw; V = V if R is None else V @ R.T; col = np.asarray(col, float); col = np.repeat(col, k, 0) if col.ndim == 2 else col; return s.add(V + np.asarray(at, float), _ringq(n, k), None, mat, col, U, rnd, ex, smooth)
    def sheet(s, G, mat, col, uvw=None, ex=0.0, rnd=None, smooth=True):
        """G: grid of points (rows, columns, 3)."""
        G = np.asarray(G, float); a, b = G.shape[:2]
        if s.kq < .5 and min(a, b) > 4 and np.ndim(ex) == np.ndim(rnd) == 0 and np.ndim(col) == 1:      # far away: every second row and column
            q, w = np.unique(np.r_[0:a:2, a - 1]), np.unique(np.r_[0:b:2, b - 1]); uvw = None if uvw is None else np.asarray(uvw, float).reshape(a, b, 3)[q][:, w]; G = G[q][:, w]; a, b = G.shape[:2]
        i = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)).ravel(); return s.add(G.reshape(-1, 3), np.c_[i, i + 1, i + 1 + b, i + b], None, mat, col, uvw, rnd, ex, smooth)
    def prism(s, O, d, mat, col, R=None, at=(0, 0, 0), ex=0.0):
        """Flat outline O (n,2) in the y-z plane, counter-clockwise seen from +x, pushed d along x. Star-shaped about its middle."""
        O = np.asarray(O, float); n = len(O); m = O.mean(0); O = O if np.sum(O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1]) > 0 else O[::-1]; V = np.vstack([np.c_[np.zeros(n), O], np.c_[np.full(n, d), O], [0, *m], [d, *m]]); j = np.arange(n); k = (j + 1) % n; V = V if R is None else V @ np.asarray(R).T
        return s.add(V + np.asarray(at, float), np.c_[j, k, k + n, j + n], np.vstack([np.c_[np.full(n, 2 * n), k, j], np.c_[np.full(n, 2 * n + 1), j + n, k + n]]), mat, col, None, None, ex, False)
    def _boxes(s):
        A = np.array(s.B, float); RM = np.array(s.RM); bv = A[:, 13]; FR = np.array([f[0] for f in s.FR]); FO = np.array([f[1] for f in s.FR])
        for bevel in (False, True):
            m = (bv > 0) == bevel; b = A[m]; N = len(b)
            if not N: continue
            c, h, col = b[:, :3], b[:, 3:6], b[:, 7:10]; R = RM[b[:, 10].astype(int)]
            if bevel: w = np.minimum(b[:, 13:14], h.min(1, keepdims=True) * .45); loc = _SG.repeat(3, 0)[None] * h[:, None] - _BIN[None] * w[:, None]; q, t = _BVQ, _BVT
            else: loc = _SG[None] * h[:, None]; q, t = _BQ, None
            k = loc.shape[1]; V = np.einsum('nij,nkj->nki', R, loc) + c[:, None]; hz = V[..., 2].copy(); fi = b[:, 11].astype(int); V = np.einsum('nij,nkj->nki', FR[fi], V) + FO[fi][:, None]
            o = np.argsort(-h, axis=1, kind='stable'); U = np.take_along_axis(loc, np.broadcast_to(o[:, None], loc.shape), 2) + s.rg.uniform(0, 40, (N, 1, 3)); X = np.stack([np.repeat(s.rg.random((N, 1)), k, 1), hz, np.repeat(b[:, 12:13], k, 1)], -1)
            s.P.append(tuple(q.reshape(-1, 3).astype('f4') for q in (V, U, np.repeat(col, k, 0), X))); base = s.n + np.arange(N) * k; mt = b[:, 6].astype(int); s.Q.append(((q[None] + base[:, None, None]).reshape(-1, 4), np.repeat(mt, len(q)), np.zeros(N * len(q), bool)))
            if t is not None: s.T.append(((t[None] + base[:, None, None]).reshape(-1, 3), np.repeat(mt, len(t)), np.zeros(N * len(t), bool)))
            s.n += N * k
        s.B = []
    def obj(s, W, name, proto=False):
        if s.B: s._boxes()
        if not s.P: return None
        V, U, C, X = (np.concatenate([p[i] for p in s.P]) for i in range(4)); Q = np.concatenate([q[0] for q in s.Q]).astype('i4') if s.Q else np.zeros((0, 4), 'i4'); T = np.concatenate([q[0] for q in s.T]).astype('i4') if s.T else np.zeros((0, 3), 'i4')
        mi = np.concatenate([q[1] for q in s.Q + s.T]).astype('i4'); sm = np.concatenate([q[2] for q in s.Q + s.T]); used = np.unique(mi); remap = np.zeros(64, 'i4'); remap[used] = np.arange(len(used)); me = bpy.data.meshes.new(f'{W.part}_{name}'); nl = Q.size + T.size
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(nl); me.loops.foreach_set('vertex_index', np.concatenate([Q.ravel(), T.ravel()])); me.polygons.add(len(Q) + len(T)); me.polygons.foreach_set('loop_start', np.concatenate([np.arange(len(Q)) * 4, Q.size + np.arange(len(T)) * 3]).astype('i4')); me.polygons.foreach_set('material_index', remap[mi])
        for an, v in (('uvw', U), ('col', C), ('tr', X)): me.attributes.new(an, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.ravel())
        me.update(calc_edges=True)
        if not sm.all(): me.attributes.new('sharp_face', 'BOOLEAN', 'FACE').data.foreach_set('value', ~sm)
        MM = mats(W); [me.materials.append(MM[i]()) for i in used]; ob = bpy.data.objects.new(me.name, me)
        if proto: W.lib.objects.link(ob); return ob
        return W.link(ob)
def _slim(P, tol):
    """Rows of an outline that are needed to stay within tol of it (Douglas-Peucker)."""
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; q = P[a + 1:b] - P[a]; t = np.clip(q @ d / max(d @ d, 1e-12), 0, 1); e = np.linalg.norm(q - t[:, None] * d, axis=1); i = int(e.argmax())
        if e[i] > tol: i += a + 1; keep.add(i); todo += [(a, i), (i, b)]
    return np.array(sorted(keep))
def _ringq(n, k): i = (np.arange(n - 1)[:, None] * k + np.arange(k)).ravel(); j = (np.arange(n - 1)[:, None] * k + (np.arange(k) + 1) % k).ravel(); return np.c_[i, j, j + k, i + k]

class Put:
    """Collects copies of small models. The models are made at the end, when all copies are placed: full detail only for those the camera passes, coarser ones for the rest."""
    def __init__(s, W, makers): s.W, s.mk, s.ix, s.obs, s.D, s.fr = W, makers, {}, [], {}, (0.0, np.zeros(3))
    def frame(s, yaw, at): s.fr = (yaw, np.asarray(at, float))
    def need(s, name):
        if name not in s.ix:
            assert name.split(':')[0] in s.mk, name; s.ix[name] = len(s.ix)
        return s.ix[name]
    def __call__(s, name, p, rz=0.0, ry=0.0, rx=0.0, sc=1.0, tint=0.0, group='kit'):
        """name: one model name or a list (one per copy). sc: number, (3,), (n,1) or (n,3). tint: whole part picks a palette, fraction is brightness."""
        p = np.atleast_2d(np.asarray(p, float)); n = len(p); yaw, o = s.fr; c, q = math.cos(yaw), math.sin(yaw); P = np.c_[p[:, 0] * c - p[:, 1] * q, p[:, 0] * q + p[:, 1] * c, p[:, 2]] + o; ix = np.full(n, s.need(name)) if isinstance(name, str) else np.array([s.need(a) for a in name])
        E = np.empty((n, 3)); E[:, 0], E[:, 1], E[:, 2] = rx, ry, np.asarray(rz) + yaw; s.D.setdefault(group, []).append((P, E, np.broadcast_to(np.asarray(sc, float), (n, 3)), ix, np.broadcast_to(np.asarray(tint, float), n)))
    def flush(s):
        out = {}; s.count = 0; names = list(s.ix); made = {}
        for g, L_ in s.D.items():
            P, E, S, I, T = (np.concatenate([d[i] for d in L_]) for i in range(5)); d = s.W.near(P) * 28 / max(s.W.lens, 14); v = s.W.seen(P, 1.5); lv = np.where(v & (d < 15), 0, np.where((v & (d < 50)) | (d < 9), 1, 2)); key = I * 3 + lv; u, inv = np.unique(key, return_inverse=True)
            for q in u:
                if q not in made: made[q] = s.make(names[q // 3], int(q % 3)); s.obs.append(made[q])
            out[g] = (s.W.instances(g, [made[q] for q in u], P, S, E, inv, T), P, E); s.count += len(P)
        s.D = {}; return out
    def make(s, name, lv):
        f, *a = name.split(':'); m = MB(sum(ord(c) * (i + 3) for i, c in enumerate(name)), (.004, 0, 0)[lv], (1, .7, .42)[lv]); s.mk[f](m, *a); return m.obj(s.W, 'p_' + name.replace(':', '_') + f'_{lv}', True)

# ---------------------------------------------------------------- materials
def _v(n, a, b, op='MULTIPLY'): return n('ShaderNodeVectorMath', {0: a, 1: b}, operation=op).outputs[0]
def _sc(n, a, k):
    q = n('ShaderNodeVectorMath', {0: a}, operation='SCALE')
    if isinstance(k, bpy.types.NodeSocket): n.t.links.new(k, q.inputs['Scale'])
    else: q.inputs['Scale'].default_value = k
    return q.outputs[0]
def _nz(n, v, scale=1.0, detail=4.0, rough=.55, dist=0.0): return n('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
def _mr(n, x, a, b, c=0.0, d=1.0, smooth=False): return n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: c, 4: d}, clamp=True, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR').outputs[0]
def _attrs(n): tr = n('ShaderNodeSeparateXYZ', {0: n.attr('tr', out='Vector')}); return n.attr('uvw', out='Vector'), n.attr('col', out='Vector'), tr.outputs[0], tr.outputs[1], tr.outputs[2]
def _pos(n): return n('ShaderNodeNewGeometry').outputs['Position']
def _nup(n): return n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
def _pal(n, cols):
    """The whole part of 'tint' picks a colour, its fraction the brightness (0 = no tint)."""
    t = n.attr('tint', 'INSTANCER'); k = n.math('FLOOR', t); f = n.math('SUBTRACT', t, k); r = n('ShaderNodeValToRGB', {0: n.math('DIVIDE', n.math('ADD', k, .5), len(cols))}); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
    while len(e) < len(cols): e.new(1.0)
    for i, (q, c) in enumerate(zip(e, cols)): q.position = i / len(cols); q.color = (*c, 1)
    return r.outputs[0], n.math('ADD', n.math('ADD', f, .5), n.math('MULTIPLY', n.math('LESS_THAN', f, .001), .5)), f
def _bsdf(n, col, rough=.7, bump=None, dist=.004, strength=.7, **k):
    d = {'Base Color': col, 'Roughness': rough, **k}
    if bump is not None: d['Normal'] = n('ShaderNodeBump', {'Height': bump, 'Distance': dist, 'Strength': strength}).outputs[0]
    return n('ShaderNodeBsdfPrincipled', d)
WOODS = [(1, 1, 1), c3('6f5440'), c3('83786b'), c3('7a4231'), c3('40372f'), c3('9a7a58'), c3('5a4a3c'), c3('a3978a')]      # tint 1 brown, 2 grey, 3 iron red, 4 nearly black, 5 fresh cedar, 6 dark brown, 7 pale grey
def _wood(n):
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pal, br, _ = _pal(n, WOODS); pos = _pos(n); g = _nz(n, _v(n, uv, (1.5, 34, 34)), 1, 5, .62, .5); fine = _nz(n, _v(n, uv, (7, 210, 210)), 1, 2, .5); big = _nz(n, pos, .9, 4)
    c = _sc(n, _v(n, col, pal), M('MULTIPLY', br, M('MULTIPLY', _mr(n, g, .28, .72, .55, 1.4), _mr(n, rnd, 0, 1, .74, 1.24)))); grey = _v(n, n('ShaderNodeRGBToBW', {0: c}).outputs[0], (1.4, 1.27, 1.15))
    c = n.mix(M('MULTIPLY', _mr(n, big, .42, .7), .6), c, grey); c = n.mix(M('MULTIPLY', _mr(n, M('ADD', hz, M('MULTIPLY', M('SUBTRACT', big, .5), .9)), .05, .5, 1, 0), .55), c, _v(n, c, (.42, .4, .36)))
    crack = _mr(n, g, .30, .36, 1, 0); c = n.mix(M('MULTIPLY', crack, .6), c, _sc(n, c, .25)); return _bsdf(n, c, _mr(n, g, .3, .7, .82, .55), M('ADD', g, M('MULTIPLY', fine, .35)), .005, .8, **{'Specular IOR Level': .35})
def _plaster(n):
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pal, br, _ = _pal(n, [(1, 1, 1), c3('ddd5c4'), c3('cdb58e'), c3('b88f5c'), c3('3c3a39'), c3('c9beb0')]); pos = _pos(n); blot = _nz(n, pos, .75, 6, .6); f = _nz(n, pos, 16, 4); st = _nz(n, _v(n, pos, (4.5, 4.5, .3)), 1, 5, .6)
    c = _sc(n, _v(n, col, pal), M('MULTIPLY', br, M('MULTIPLY', _mr(n, blot, .3, .7, .8, 1.08), _mr(n, f, .3, .7, .93, 1.05)))); c = n.mix(M('MULTIPLY', _mr(n, st, .5, .74), .55), c, _v(n, c, (.6, .52, .42)))
    low = _mr(n, M('ADD', hz, M('MULTIPLY', M('SUBTRACT', blot, .5), 1.6)), .15, 1.1, 1, 0); c = n.mix(M('MULTIPLY', low, .75), c, _v(n, c, (.5, .43, .33)))
    wob = _v(n, pos, n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 3.0}).outputs['Color'], 'ADD'); vo = n('ShaderNodeTexVoronoi', {'Vector': wob, 'Scale': 1.5}, feature='DISTANCE_TO_EDGE').outputs[0]; cr = M('MULTIPLY', _mr(n, vo, .002, .008, 1, 0), _mr(n, blot, .56, .66)); c = n.mix(M('MULTIPLY', cr, .16), c, _sc(n, c, .5))
    return _bsdf(n, c, .9, M('SUBTRACT', M('ADD', blot, M('MULTIPLY', f, .3)), M('MULTIPLY', cr, .3)), .012, .45, **{'Specular IOR Level': .2})
def _paper(n):
    """Window and lantern paper. extra = how strongly the lamp behind it glows."""
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pos = _pos(n); fib = _nz(n, pos, 60, 3, .7); bl = _nz(n, pos, 1.6, 3); c = _sc(n, col, M('MULTIPLY', _mr(n, fib, .3, .7, .88, 1.06), _mr(n, bl, .3, .7, .84, 1.05)))
    d = n('ShaderNodeMixShader', {0: .45, 1: n('ShaderNodeBsdfDiffuse', {0: c}), 2: n('ShaderNodeBsdfTranslucent', {0: c})}); warm = _v(n, c, (1.25, .68, .29)); e = n('ShaderNodeEmission', {0: warm, 1: M('MULTIPLY', ex, _mr(n, bl, .32, .68, .72, 1.2))}); return n('ShaderNodeAddShader', {0: d, 1: e})
CLOTHS = [(1, 1, 1), c3('2b3b5c'), c3('8d392c'), c3('e0d5c0'), c3('4d5f42'), c3('a8602c'), c3('5b3a55'), c3('c79a3e'), c3('3a3533')]      # tint 1 indigo, 2 red, 3 undyed, 4 moss, 5 persimmon, 6 plum, 7 mustard, 8 charcoal
def _cloth(n):
    """extra = printed pattern: 0 none, 1 ring with three dots, 2 ring with a diamond, 3 two bars in a ring, 4 stripes, 5 chequer, 6 waves. uvw x, y = metres from the middle of the pattern; z over 500 = a plain light band."""
    uv, col, rnd, hz, ex = _attrs(n); M = n.math; pal, br, _ = _pal(n, CLOTHS); s = n('ShaderNodeSeparateXYZ', {0: uv}); u, v = s.outputs[0], s.outputs[1]; pos = _pos(n); wv = _nz(n, pos, 300, 1); fade = _nz(n, pos, 2.2, 4)
    r = M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v))); ring = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', r, .155)), .016); dot = lambda a, b, k: M('LESS_THAN', M('SQRT', M('ADD', M('POWER', M('ABSOLUTE', M('SUBTRACT', u, a)), 2), M('POWER', M('ABSOLUTE', M('SUBTRACT', v, b)), 2))), k)
    three = M('MAXIMUM', ring, M('MAXIMUM', dot(0, .066, .05), M('MAXIMUM', dot(.058, -.036, .05), dot(-.058, -.036, .05)))); dia = M('ADD', M('MULTIPLY', M('ABSOLUTE', u), 9), M('MULTIPLY', M('ABSOLUTE', v), 13)); dia = M('MAXIMUM', ring, M('MULTIPLY', M('LESS_THAN', dia, 1), M('GREATER_THAN', M('ABSOLUTE', M('SUBTRACT', dia, .55)), .08)))
    bars = M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', M('ABSOLUTE', v), .04)), .022), M('LESS_THAN', r, .125)); bars = M('MAXIMUM', bars, ring); stripe = M('LESS_THAN', M('FRACT', M('MULTIPLY', u, 14)), .28); chk = M('COMPARE', M('FLOORED_MODULO', M('ADD', M('FLOOR', M('MULTIPLY', u, 9)), M('FLOOR', M('MULTIPLY', v, 9))), 2), 0, .1)
    row = M('FLOOR', M('MULTIPLY', v, 16)); fu = M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', u, 8), M('MULTIPLY', row, .5))), .5); fv = M('FRACT', M('MULTIPLY', v, 16)); rr = M('SQRT', M('ADD', M('MULTIPLY', fu, fu), M('MULTIPLY', M('MULTIPLY', fv, fv), .25))); wave = M('GREATER_THAN', M('FRACT', M('MULTIPLY', rr, 6)), .62)
    m = 0.0
    for i, p in enumerate((three, dia, bars, stripe, chk, wave)): m = M('ADD', M('MULTIPLY', p, M('COMPARE', ex, i + 1, .2)), m)
    c = _sc(n, _v(n, col, pal), M('MULTIPLY', br, M('MULTIPLY', _mr(n, fade, .3, .7, .78, 1.14), _mr(n, wv, .3, .7, .85, 1.12)))); m = M('MAXIMUM', m, M('GREATER_THAN', s.outputs[2], 500)); lum = M('GREATER_THAN', n('ShaderNodeRGBToBW', {0: _v(n, col, pal)}).outputs[0], .3); c = n.mix(M('MULTIPLY', m, .8), c, n.mix(lum, (.68, .61, .49, 1), (.06, .05, .075, 1))); b = _bsdf(n, c, .95, wv, .001, .4, **{'Specular IOR Level': .1, 'Sheen Weight': .15})
    return n('ShaderNodeMixShader', {0: .32, 1: b, 2: n('ShaderNodeBsdfTranslucent', {0: c})})
def _stone(n):
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pos = _pos(n); a = _nz(n, pos, 1.7, 6, .62); f = _nz(n, pos, 28, 5, .7); c = _sc(n, col, M('MULTIPLY', _mr(n, rnd, 0, 1, .74, 1.22), M('MULTIPLY', _mr(n, a, .3, .7, .7, 1.2), _mr(n, f, .3, .7, .72, 1.25))))
    moss = M('MULTIPLY', _mr(n, _nz(n, pos, 2.6, 6, .7), .5, .62), _mr(n, _nup(n), -.2, .7, .25, 1)); c = n.mix(M('MULTIPLY', moss, .7), c, (.075, .095, .03, 1)); c = n.mix(_mr(n, M('ADD', hz, M('MULTIPLY', a, .3)), .1, .4, .5, 0), c, _v(n, c, (.4, .38, .34))); return _bsdf(n, c, .86, M('ADD', a, M('MULTIPLY', f, .45)), .018, .7, **{'Specular IOR Level': .3})
TILES = [c3('59626b'), c3('8a9299'), c3('7b5f4c'), c3('5f6853'), c3('9c978c'), c3('41474e'), c3('7d5748'), c3('6f8a7d')]      # tint 0 blue grey, 1 silver, 2 brown, 3 old green grey, 4 pale and weathered, 5 dark, 6 red-brown glaze, 7 old copper green
def _tile(n):
    uv, col, rnd, hz, ex = _attrs(n); pal, br, fr = _pal(n, TILES); pos = _pos(n); oi = n('ShaderNodeObjectInfo').outputs['Random']; M = n.math; a = _nz(n, pos, .8, 6, .62); f = _nz(n, pos, 26, 4, .65)
    k = M('MULTIPLY', M('MULTIPLY', br, _mr(n, rnd, 0, 1, .56, 1.42)), M('MULTIPLY', _mr(n, oi, 0, 1, .86, 1.14), _mr(n, a, .3, .7, .72, 1.25))); c = _sc(n, _v(n, col, pal), k); c = n.mix(M('MULTIPLY', M('GREATER_THAN', M('FRACT', M('MULTIPLY', rnd, 17.3)), .94), .5), c, (.30, .27, .235, 1))
    li = M('MULTIPLY', _mr(n, _nz(n, pos, 4.5, 6, .72), .56, .66), .5); c = n.mix(li, c, (.29, .29, .235, 1)); mo = M('MULTIPLY', _mr(n, _nz(n, pos, 1.15, 7, .7), .54, .68), M('MULTIPLY', _mr(n, f, .35, .6), _mr(n, M('FRACT', M('MULTIPLY', fr, 7.31)), .25, 1, .1, .95))); c = n.mix(mo, c, (.085, .1, .032, 1))
    return _bsdf(n, c, M('ADD', _mr(n, a, .3, .7, .36, .6), M('MULTIPLY', mo, .3)), M('ADD', f, M('MULTIPLY', mo, 1.4)), .004, .55, **{'Specular IOR Level': .55})
def _thatch(n):
    """uvw x = down the slope. extra = 0 on the weathered top, 1 on the cut edge."""
    uv, col, rnd, hz, ex = _attrs(n); M = n.math; pos = _pos(n); s1 = _nz(n, _v(n, uv, (2.2, 46, 46)), 1, 4, .65, .4); s2 = _nz(n, _v(n, uv, (9, 170, 170)), 1, 2); a = _nz(n, pos, .55, 6, .62); tint = _pal(n, [(1, 1, 1), (1.1, 1.0, .9), (.86, .86, .84), (1.18, 1.05, .82), (.78, .8, .76)])
    c = _sc(n, _v(n, col, tint[0]), M('MULTIPLY', M('MULTIPLY', _mr(n, s1, .28, .72, .5, 1.45), _mr(n, s2, .3, .7, .72, 1.3)), _mr(n, a, .3, .7, .74, 1.2))); band = _nz(n, _v(n, uv, (5, .4, .4)), 1, 3); c = n.mix(M('MULTIPLY', _mr(n, band, .5, .7), .3), c, _sc(n, c, .55))
    grey = _v(n, n('ShaderNodeRGBToBW', {0: c}).outputs[0], (1.03, 1.0, 1.01)); c = n.mix(M('MULTIPLY', M('SUBTRACT', 1, ex), _mr(n, a, .3, .66, .85, .45)), c, grey)
    sd = n('ShaderNodeVectorMath', {0: n('ShaderNodeNewGeometry').outputs['Normal'], 1: (float(SUN[0]), float(SUN[1]), 0.0)}, operation='DOT_PRODUCT').outputs['Value']      # moss keeps to the side away from the sun; how much of it a roof has comes with the mesh
    mo = M('MULTIPLY', M('MULTIPLY', _mr(n, M('ADD', _nz(n, pos, .62, 7, .72), M('MULTIPLY', M('SUBTRACT', rnd, .5), .40)), .44, .74), M('MULTIPLY', _mr(n, _nup(n), .1, .6), _mr(n, sd, .12, -.30))), M('SUBTRACT', 1, ex)); c = n.mix(M('MULTIPLY', mo, .8), c, n.mix(s1, (.040, .046, .024, 1), (.125, .130, .070, 1)))
    return _bsdf(n, c, .95, M('ADD', s1, M('MULTIPLY', s2, .5)), .035, .9, **{'Specular IOR Level': .15})
def _bamboo(n):
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); x = n('ShaderNodeSeparateXYZ', {0: uv}).outputs[0]; node = _mr(n, M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', x, .31)), .5)), 0, .035, 1, 0); g = _nz(n, _v(n, uv, (1.1, 60, 60)), 1, 4); c = _sc(n, col, M('MULTIPLY', _mr(n, g, .3, .7, .68, 1.25), _mr(n, rnd, 0, 1, .74, 1.25))); c = n.mix(M('MULTIPLY', node, .6), c, _sc(n, c, .4)); return _bsdf(n, c, .48, M('ADD', M('MULTIPLY', node, .6), M('MULTIPLY', g, .3)), .004, .6)
def _glaze(n):
    """Pottery, fish, fruit: extra = roughness on top of .14."""
    uv, col, rnd, hz, ex = _attrs(n); pos = _pos(n); a = _nz(n, pos, 14, 4); f = _nz(n, pos, 90, 2); c = _sc(n, col, n.math('MULTIPLY', _mr(n, a, .3, .7, .72, 1.18), _mr(n, f, .3, .7, .9, 1.08))); return _bsdf(n, c, n.math('ADD', ex, .14), f, .001, .4)
def _iron(n): uv, col, rnd, hz, ex = _attrs(n); a = _nz(n, _pos(n), 22, 4); return _bsdf(n, n.mix(_mr(n, a, .5, .68, 0, .8), col, (.12, .055, .028, 1)), _mr(n, a, .3, .7, .4, .75), a, .002, .5, **{'Metallic': .55})
def _straw(n): uv, col, rnd, hz, ex = _attrs(n); g = _nz(n, _v(n, uv, (6, 130, 130)), 1, 3); a = _nz(n, uv, 3, 4); return _bsdf(n, _sc(n, col, n.math('MULTIPLY', _mr(n, rnd, 0, 1, .74, 1.2), n.math('MULTIPLY', _mr(n, g, .28, .72, .5, 1.4), _mr(n, a, .3, .7, .78, 1.15)))), .85, g, .006, .8, **{'Specular IOR Level': .25})
def _leaf(n): uv, col, rnd, hz, ex = _attrs(n); oi = n('ShaderNodeObjectInfo').outputs['Random']; c = _sc(n, col, n.math('MULTIPLY', _mr(n, rnd, 0, 1, .55, 1.4), _mr(n, oi, 0, 1, .8, 1.2))); return n('ShaderNodeMixShader', {0: .35, 1: _bsdf(n, c, .5), 2: n('ShaderNodeBsdfTranslucent', {0: _v(n, c, (1.3, 1.2, .6))})})
def _dark(n): return n('ShaderNodeBsdfDiffuse', {0: n.attr('col', out='Vector')})
def _shingle(n):
    """Weathered cedar boards on a roof."""
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pal, br, _ = _pal(n, [(1, 1, 1), c3('8d857a'), c3('7b6a58'), c3('9b9488')]); pos = _pos(n); g = _nz(n, _v(n, uv, (2, 48, 48)), 1, 4, .6); a = _nz(n, pos, .9, 6, .65); c = _sc(n, _v(n, col, pal), M('MULTIPLY', br, M('MULTIPLY', _mr(n, rnd, 0, 1, .55, 1.4), _mr(n, g, .28, .72, .6, 1.3)))); c = n.mix(M('MULTIPLY', _mr(n, a, .5, .66), .6), c, (.085, .095, .035, 1)); return _bsdf(n, c, .85, g, .005, .8)
def _namako(n):
    """Dark square tiles set on the diagonal with fat white plaster joints. uvw y, z = metres across and up the wall."""
    uv, col, rnd, hz, ex = _attrs(n); M = n.math; s = n('ShaderNodeSeparateXYZ', {0: uv}); y, z = s.outputs[1], s.outputs[2]; pos = _pos(n); k = 1 / .42; a, b = M('MULTIPLY', M('ADD', y, z), k), M('MULTIPLY', M('SUBTRACT', y, z), k); da, db = (M('ABSOLUTE', M('SUBTRACT', M('FRACT', q), .5)) for q in (a, b)); j = M('MAXIMUM', da, db)
    jo = _mr(n, j, .40, .435, 0, 1, True); d = _nz(n, pos, 2.4, 5); cell = n('ShaderNodeTexWhiteNoise', {'Vector': n('ShaderNodeCombineXYZ', {0: M('FLOOR', a), 1: M('FLOOR', b)})}, noise_dimensions='2D').outputs[0]; dk = _sc(n, (.055, .06, .066), M('MULTIPLY', _mr(n, cell, 0, 1, .6, 1.6), _mr(n, d, .3, .7, .7, 1.3))); wh = _sc(n, (.62, .58, .5), _mr(n, d, .3, .7, .62, 1.08)); return _bsdf(n, n.mix(jo, dk, wh), _mr(n, jo, 0, 1, .42, .9), M('MULTIPLY', jo, M('SUBTRACT', 1, M('MULTIPLY', M('SUBTRACT', j, .47), 3))), .03, .9)
def _soil(n):
    """Turned garden soil: dark, crumbly, a little lighter where it has dried."""
    uv, col, rnd, hz, ex = _attrs(n); pos = _pos(n); a = _nz(n, pos, 1.3, 5, .6); f = _nz(n, pos, 22, 5, .7); c = _sc(n, col, n.math('MULTIPLY', _mr(n, a, .3, .7, .75, 1.25), _mr(n, f, .3, .7, .6, 1.35))); return _bsdf(n, c, .95, n.math('ADD', a, f), .03, .9, **{'Specular IOR Level': .15})
def _yard(n):
    """Trodden earth between the houses. extra = 0 where everybody walks, 1 where the grass takes over; the edge is ragged and clear."""
    M = n.math; uv, col, rnd, hz, ex = _attrs(n); pos = _pos(n); a = _nz(n, pos, .8, 5, .62); f = _nz(n, pos, 16, 5, .7); m = _mr(n, M('ADD', ex, M('MULTIPLY', M('SUBTRACT', _nz(n, pos, 1.1, 6, .68), .5), 1.5)), .62, .80, 1, 0, True); c = _sc(n, col, M('MULTIPLY', _mr(n, a, .3, .7, .78, 1.2), _mr(n, f, .3, .7, .8, 1.18))); return m, _bsdf(n, c, .95, f, .012, .6, **{'Specular IOR Level': .15})
_B = {WOOD: ('wood', _wood), PLASTER: ('plaster', _plaster), PAPER: ('paper', _paper), CLOTH: ('cloth', _cloth), STONE: ('stone', _stone), TILE: ('tile', _tile), THATCH: ('thatch', _thatch), BAMBOO: ('bamboo', _bamboo), GLAZE: ('glaze', _glaze), IRON: ('iron', _iron), STRAW: ('straw', _straw), LEAF: ('leaf', _leaf), DARK: ('dark', _dark), SHINGLE: ('shingle', _shingle), NAMAKO: ('namako', _namako), SOIL: ('soil', _soil), YARD: ('yard', _yard)}
def mats(W): return {i: (lambda a=nm, f=fn: W.mat(a, f)) for i, (nm, fn) in _B.items()}
