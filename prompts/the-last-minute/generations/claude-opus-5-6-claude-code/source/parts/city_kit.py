"""City: small tools. A mesh collector that works on arrays, facade frames, snow, and a way to write shader maths as plain formulas."""
from stage import *

# ------------------------------------------------------------------ repeatable smooth noise on arrays
_TAB = rng('city', 'table').random((256, 256))
def vn(x, y, seed=0):
    """value noise 0..1"""
    x = np.asarray(x, float) + seed * 17.31; y = np.asarray(y, float) + seed * 9.77
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); i &= 255; j &= 255; i2, j2 = (i + 1) & 255, (j + 1) & 255
    return (_TAB[i, j] * (1 - u) + _TAB[i2, j] * u) * (1 - v) + (_TAB[i, j2] * (1 - u) + _TAB[i2, j2] * u) * v
def fbm(x, y, seed=0, n=3): return sum(vn(np.asarray(x) * 2 ** k, np.asarray(y) * 2 ** k, seed + k * 3) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))
def sm(k): k = np.clip(k, 0, 1); return k * k * (3 - 2 * k)

# ------------------------------------------------------------------ mesh collector
MATS = ['wall', 'trim', 'snow', 'glass', 'frame', 'slate', 'metal', 'dark']; MI = {n: i for i, n in enumerate(MATS)}
class MB:
    """collects four-sided faces (a triangle repeats its last corner). Attributes per face: a1 = (room, window, house), a2 = (width, height, kind)"""
    def __init__(s, hid=0.0, kind=0.0): s.V, s.F, s.M, s.S, s.U, s.A, s.B = [], [], [], [], [], [], []; s.n = 0; s.hid, s.kind = hid, kind; s.R = None
    def put(s, P, F, mat, uv=None, a=None, b=None, smooth=False):
        P = np.asarray(P, float).reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 4); m = len(F)
        if uv is None:
            q = P[F]; nn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); tri = F[:, 3] == F[:, 2]; nn[tri] = np.cross(q[tri, 1] - q[tri, 0], q[tri, 2] - q[tri, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
            h = np.stack([-nn[:, 1], nn[:, 0], 0 * nn[:, 0]], -1); hl = np.linalg.norm(h, axis=1); steep = hl > .3; h[steep] /= hl[steep][:, None]; h[~steep] = (1, 0, 0); w = np.cross(nn, h); w[~steep] = (0, 1, 0)
            uv = np.stack([(q * h[:, None]).sum(-1), np.where(steep[:, None], np.where(np.abs(nn[:, 2:3]) < .3, q[..., 2], (q * w[:, None]).sum(-1)), q[..., 1])], -1)
        if s.R is not None: P = P @ s.R[0].T + s.R[1]
        s.V.append(P); s.F.append(F + s.n); s.n += len(P); s.M.append(np.full(m, MI[mat] if isinstance(mat, str) else mat)); s.S.append(np.full(m, smooth)); s.U.append(np.asarray(uv, float).reshape(m, 4, 2))
        s.A.append(np.broadcast_to((0, 0, s.hid) if a is None else np.asarray(a, float), (m, 3))); s.B.append(np.broadcast_to((1, 1, s.kind) if b is None else np.asarray(b, float), (m, 3)))
    def at(s, loc=None, rz=0.0):
        """following pieces are turned by rz and moved to loc; at() switches it off"""
        if loc is None: s.R = None; return s
        c, d = math.cos(rz), math.sin(rz); s.R = (np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]]), np.asarray(loc, float)); return s
    def grid(s, P, mat, uv=None, smooth=True, a=None, b=None):
        P = np.asarray(P, float); n, m = P.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = i * m + j; F = np.stack([k, k + 1, k + m + 1, k + m], -1).reshape(-1, 4)
        if uv is not None: uv = np.asarray(uv, float).reshape(-1, 2)[F]
        s.put(P.reshape(-1, 3), F, mat, uv, a, b, smooth)
    def poly(s, P, mat, **k):
        P = np.asarray(P, float); n = len(P); c = P.mean(0); s.put(np.vstack([P, c]), [(i, (i + 1) % n, n, n) for i in range(n)], mat, **k)
    def rev(s, pr, c, mat, seg=16, a0=0.0, smooth=True, sc=(1, 1)):
        """profile [(r, z)] turned round the vertical through c"""
        p = np.asarray(pr, float); t = a0 + np.arange(seg + 1) * 2 * math.pi / seg; s.grid(np.stack([c[0] + sc[0] * p[:, 0][:, None] * np.cos(t), c[1] + sc[1] * p[:, 0][:, None] * np.sin(t), c[2] + np.repeat(p[:, 1][:, None], seg + 1, 1)], -1), mat, smooth=smooth, uv=np.stack([np.max(p[:, 0]) * np.repeat(t[None], len(p), 0), np.repeat(p[:, 1][:, None], seg + 1, 1)], -1))
    def mesh(s, name):
        V = np.concatenate(s.V).astype(np.float32); F = np.concatenate(s.F); U = np.concatenate(s.U).astype(np.float32); M = np.concatenate(s.M).astype(np.int32); S = np.concatenate(s.S)
        keep = np.ones(F.shape, bool); keep[:, 3] = F[:, 3] != F[:, 2]; li = F[keep].astype(np.int32); cnt = keep.sum(1); ls = np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', ls)
        me.polygons.foreach_set('use_smooth', S); me.polygons.foreach_set('material_index', M); uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', U[keep].ravel())
        for n, X in (('a1', s.A), ('a2', s.B)): at = me.attributes.new(n, 'FLOAT_VECTOR', 'FACE'); at.data.foreach_set('vector', np.concatenate(X).astype(np.float32).ravel())
        me.update(calc_edges=True); return me
    def obj(s, name, c, mats, loc=(0, 0, 0), rz=0.0):
        me = s.mesh(name)
        for m in MATS: me.materials.append(mats[m])
        return add(name, me, c, loc, (0, 0, rz))

class Fr:
    """a vertical wall plane seen from outside: O = left bottom corner, U = to the right, N = outward. p(u, v, d) gives points"""
    def __init__(s, O, N): s.O = np.asarray(O, float); s.N = np.asarray((*N[:2], 0), float); s.N /= np.linalg.norm(s.N); s.U = np.array([-s.N[1], s.N[0], 0])
    def p(s, u, v, d=0.0): u, v, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(d, float)); return s.O + u[..., None] * s.U + d[..., None] * s.N + v[..., None] * np.array([0, 0, 1.0])
    def sub(s, u, v, d=0.0): f = Fr(s.p(u, v, d), s.N); return f

_BF = np.array([(1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6), (2, 6, 7, 3), (0, 1, 5, 4), (0, 4, 6, 2)])     # front, left, right, top, bottom, back; corner = u*4 + v*2 + d
def boxes(mb, fr, A, mat, a=None, b=None, back=False):
    """A: rows of (u0, u1, v0, v1, d0, d1)"""
    A = np.asarray(A, float).reshape(-1, 6); n = len(A)
    if not n: return
    ix = np.array([(i >> 2 & 1, i >> 1 & 1, i & 1) for i in range(8)]); P = fr.p(A[:, [0, 1]][:, ix[:, 0]], A[:, [2, 3]][:, ix[:, 1]], A[:, [4, 5]][:, ix[:, 2]]); f = _BF if back else _BF[:5]; F = (np.arange(n)[:, None, None] * 8 + f).reshape(-1, 4); k = len(f)
    mb.put(P, F, mat, None, None if a is None else np.repeat(np.broadcast_to(a, (n, 3)), k, 0), None if b is None else np.repeat(np.broadcast_to(b, (n, 3)), k, 0))

def snowbars(mb, fr, A, a=None, k=4, seed=0):
    """soft ridges of snow on ledges. A: rows of (u0, u1, v, height, d0, d1); k cross sections each"""
    A = np.asarray(A, float).reshape(-1, 6); n = len(A)
    if not n: return
    L = A[:, 1] - A[:, 0]; e = np.minimum(.10, L * .2)
    if k == 4: u = np.stack([A[:, 0], A[:, 0] + e, A[:, 1] - e, A[:, 1]], 1); hs = np.array([.45, 1, .95, .4])
    else: q = np.linspace(0, 1, k - 2); u = np.concatenate([A[:, :1], A[:, :1] + e[:, None] + q * (L - 2 * e)[:, None], A[:, 1:2]], 1); hs = np.ones(k); hs[[0, -1]] = .45
    w = fr.O[0] * .13 + fr.O[1] * .17; hh = A[:, 3:4] * hs * (.55 + .9 * vn(u * (1.3 if k < 9 else 2.6) + w, A[:, 2:3] * 1.7, seed)); d1 = A[:, 5:6] + (.05 if k < 9 else .11) * (vn(u * (1.9 if k < 9 else 3.4) + w, A[:, 2:3] * 2.3, seed + 5) - .35) - (0 if k < 9 else .05 * (np.abs((u - A[:, :1]) / L[:, None] * 2 - 1) ** 6)); d0 = np.broadcast_to(A[:, 4:5], u.shape); dep = d1 - d0; v = A[:, 2:3]
    C = [(d0, v + 0 * u), (d1 - .01, v + 0 * u), (d1 + .02, v + .4 * hh), (d1 - .12 * dep, v + .85 * hh), (d0 + .45 * dep, v + 1.03 * hh), (d0, v + hh)]
    P = np.stack([fr.p(u, y, d) for d, y in C], 2); m = len(C); i, j, q = np.meshgrid(np.arange(n), np.arange(k - 1), np.arange(m - 1), indexing='ij'); b = (i * k + j) * m + q; F = np.stack([b, b + m, b + m + 1, b + 1], -1).reshape(-1, 4)
    r = np.arange(n) * k * m; caps = np.concatenate([np.stack([r + o + x for x in c], -1) for o in (0, (k - 1) * m) for c in ((0, 1, 2, 3), (0, 3, 4, 5))]); aa = None
    if a is not None: a = np.broadcast_to(a, (n, 3)); aa = np.concatenate([np.repeat(a, (k - 1) * (m - 1), 0), np.tile(a, (4, 1))])
    mb.put(P.reshape(-1, 3), np.concatenate([F, caps]), 'snow', None, aa, None, True)

def profile(mb, fr, u0, u1, pr, mat, miter=True):
    """a moulding along a wall: pr = [(out, up), ...] from bottom to top. miter: the ends grow outward by as much as it sticks out, to meet the next wall"""
    p = np.asarray(pr, float); ex = np.maximum(p[:, 0], 0) if miter else 0 * p[:, 0]; P = np.stack([fr.p(u0 - ex, p[:, 1], p[:, 0]), fr.p(u1 + ex, p[:, 1], p[:, 0])], 1); mb.grid(P, mat, smooth=False)
    for k in (0, 1): mb.poly(P[:, k], mat)

def edges(L, res, e=(.0, .06, .18, .4)):
    """sample positions along a length: close together at both ends"""
    if L < 1.0: return np.array([0, .12, .5, .88, 1]) * L
    q = np.linspace(e[-1], L - e[-1], max(2, int((L - 2 * e[-1]) / res) + 1)); return np.concatenate([e[:-1], q, [L - x for x in e[:-1][::-1]]])
def snowslab(mb, A, B, C, D, T=.3, res=.6, seed=0, slip=.45, lip=.14, bare=(), uv=None):
    """thick snow on a sloping surface. A, B = eave left and right (seen from outside), C, D = top right and top left. Where it slid off, the roof below shows.
    slip: share of the surface that lost its snow, bare: [(s, t, radius in m)] melted spots, for example round chimneys"""
    A, B, C, D = (np.asarray(x, float) for x in (A, B, C, D)); L = max(np.linalg.norm(B - A), np.linalg.norm(C - D)); H = np.linalg.norm((D + C) / 2 - (A + B) / 2); n = np.cross(B - A, (D + C) / 2 - (A + B) / 2); n /= np.linalg.norm(n); n = n if n[2] > 0 else -n; up = ((D + C) / 2 - (A + B) / 2) / H
    s = edges(L, res); t = np.concatenate([[0, 0, .05], edges(H, res)[1:]]); S, TT = np.meshgrid(s / L, t / H); P = (A + (B - A) * S[..., None]) * (1 - TT[..., None]) + (D + (C - D) * S[..., None]) * TT[..., None]
    x, y = S * L + seed * 3.7, TT * H + seed * 1.9; big = fbm(x * .16, y * .10, seed, 3) + .07 * fbm(x * .8, y * .55, seed + 21, 3) + .035 * vn(x * 3.1, y * 2.3, seed + 33); hgt = .50 + .55 * fbm(x * .7, y * .45, seed + 40, 2) + .55 * fbm(x * .22, y * .13, seed + 60, 2)
    q = np.quantile(big, slip) if slip > 0 else -1; th = T * hgt * np.clip((big - q) / .06 + .5, -.35, 1)                      # slid areas go below the roof
    e = np.minimum(S * L, (1 - S) * L); th = np.where(th > 0, th * np.sqrt(np.clip(e / .16, .02, 1)), th)
    for bs, bt, br in bare: th = np.minimum(th, T * (np.hypot((S - bs) * L, (TT - bt) * H) - br) / .35)
    th[-1] = np.minimum(th[-1], T * .8); on = th[2:3] > .02; k = np.where(on, 1.0, 0); th = np.concatenate([np.full_like(th[:1], -.04), th[2:3] * .45, th[2:3] * .95, th[3:]]) if len(th) > 3 else th
    out = np.zeros_like(th); out[0] = -.02; out[1] = lip * k * (.6 + .8 * vn(x[0] * .9, 0 * x[0], seed + 9)); out[2] = out[1] * .75
    P = P + th[..., None] * n - out[..., None] * up; P[1, :, 2] -= .05 * k[0]; mb.grid(P, 'snow', smooth=True)
def roofside(mb, A, B, C, D, T=.3, res=.6, seed=0, slip=.45, bare=(), mat='slate', lip=.14):
    mb.put([A, B, C, D], [(0, 1, 2, 3)], mat); snowslab(mb, A, B, C, D, T, res, seed, slip, lip, bare)
def pad(mb, x0, x1, y0, y1, z, h, seed=0, out=.05, n=3):
    """a cushion of snow on a flat top"""
    u, v = np.linspace(0, 1, 2 * n + 3), np.linspace(0, 1, 2 * n + 3); u = np.concatenate([[0, .02], u[1:-1], [.98, 1]]); v = np.concatenate([[0, .02], v[1:-1], [.98, 1]]); U, V = np.meshgrid(u, v); W, Dp = x1 - x0, y1 - y0; X, Y = x0 + U * W, y0 + V * Dp
    e = np.minimum(np.minimum(U, 1 - U) * W, np.minimum(V, 1 - V) * Dp); r = np.clip(e / min(.22, W * .3, Dp * .3), 0, 1); Z = z + h * np.sqrt(1 - (1 - r) ** 2) * (.7 + .6 * vn(X * 1.1, Y * 1.1, seed)); X = X + np.where(r < .5, np.sign(U - .5) * out * (r > 0) * (np.minimum(U, 1 - U) < .1), 0); Y = Y + np.where(r < .5, np.sign(V - .5) * out * (r > 0) * (np.minimum(V, 1 - V) < .1), 0)
    mb.grid(np.stack([X, Y, Z], -1), 'snow', smooth=True)
def tube(mb, P, R, mat, seg=6, smooth=True):
    """a pipe or branch through the points P with radii R"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), len(P)); d = np.gradient(P, axis=0) if len(P) > 1 else P; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; ref = np.where(np.abs(d[:, 2:3]) < .9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]])); u = np.cross(d, ref); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u)
    a = np.arange(seg + 1) * 2 * math.pi / seg; mb.grid(P[:, None] + R[:, None, None] * (u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]), mat, smooth=smooth)

# ------------------------------------------------------------------ shader maths as formulas
class G: nt = None
class V:
    def __init__(s, k): s.k = k
    def __add__(a, b): return M('ADD', a, b)
    def __radd__(a, b): return M('ADD', b, a)
    def __sub__(a, b): return M('SUBTRACT', a, b)
    def __rsub__(a, b): return M('SUBTRACT', b, a)
    def __mul__(a, b): return M('MULTIPLY', a, b)
    def __rmul__(a, b): return M('MULTIPLY', b, a)
    def __truediv__(a, b): return M('DIVIDE', a, b)
    def __rtruediv__(a, b): return M('DIVIDE', b, a)
    def __pow__(a, b): return M('POWER', a, b)
    def __neg__(a): return M('MULTIPLY', a, -1.0)
    def __lt__(a, b): return M('LESS_THAN', a, b)
    def __gt__(a, b): return M('GREATER_THAN', a, b)
def feed(sock, v):
    if isinstance(v, V): G.nt.links.new(v.k, sock)
    elif isinstance(v, (tuple, list)): sock.default_value = tuple(v) + ((1.0,) if len(v) == 3 and len(sock.default_value) == 4 else ())
    else: sock.default_value = v
def nd(kind, out=0, **k):
    """make a node: names of inputs or properties as keywords; returns one output"""
    n = G.nt.nodes.new(kind); ins = {}
    for a, v in k.items():
        if a.startswith('i_') : ins[a[2:]] = v
        else: setattr(n, a, v)
    for a, v in ins.items(): feed(n.inputs[int(a)] if a.isdigit() else n.inputs[a.replace('_', ' ')], v)
    return V(n.outputs[out])
def M(op, a, b=None, c=None, clamp=False):
    n = G.nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate((a, b, c)):
        if x is not None: feed(n.inputs[i], x)
    return V(n.outputs[0])
def VM(op, a, b=None, s=None):
    n = G.nt.nodes.new('ShaderNodeVectorMath'); n.operation = op; feed(n.inputs[0], a)
    if b is not None: feed(n.inputs[1], b)
    if s is not None: feed(n.inputs['Scale'], s)
    return V(n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector'])
def mn(a, b): return M('MINIMUM', a, b)
def mx(a, b): return M('MAXIMUM', a, b)
def ab(a): return M('ABSOLUTE', a)
def sn(a): return M('SINE', a)
def ex(a): return M('EXPONENT', a)
def fr_(a): return M('FRACT', a)
def fl(a): return M('FLOOR', a)
def sat(a): return M('ADD', a, 0.0, clamp=True)
def step(x, a, b): return nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP', i_Value=x, i_1=a, i_2=b)
def xyz(v): n = G.nt.nodes.new('ShaderNodeSeparateXYZ'); feed(n.inputs[0], v); return V(n.outputs[0]), V(n.outputs[1]), V(n.outputs[2])
def vec(x, y, z=0.0): return nd('ShaderNodeCombineXYZ', i_0=x, i_1=y, i_2=z)
def attr(name, kind='GEOMETRY', out='Vector'):
    n = G.nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = name; n.attribute_type = kind; return V(n.outputs[out])
def noise(v, scale=1.0, detail=2.0, rough=.5, dist=0.0): return nd('ShaderNodeTexNoise', i_Vector=v, i_Scale=scale, i_Detail=detail, i_Roughness=rough, i_Distortion=dist)
def white(x, y, z=0.0):
    """three repeatable random numbers"""
    n = G.nt.nodes.new('ShaderNodeTexWhiteNoise'); n.noise_dimensions = '3D'; feed(n.inputs[0], vec(x, y, z)); return xyz(V(n.outputs['Color']))
def mix(f, a, b, mode='MIX'):
    n = G.nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True
    s = {x.identifier: x for x in n.inputs}; feed(s['Factor_Float'], f); feed(s['A_Color'], a); feed(s['B_Color'], b); return V([x for x in n.outputs if x.identifier == 'Result_Color'][0])
def tint(c, s):
    """colour times number"""
    return VM('SCALE', c, s=s)
def ramp(x, stops, kind='LINEAR'):
    n = G.nt.nodes.new('ShaderNodeValToRGB'); n.color_ramp.interpolation = kind; e = n.color_ramp.elements; feed(n.inputs[0], x)
    while len(e) < len(stops): e.new(.5)
    for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = (*c, 1)
    return V(n.outputs[0])
class NewMat:
    """with NewMat('name') as m: ... formulas ...; m.out(shader)"""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear()
    def __enter__(s): s.old = G.nt; G.nt = s.nt; return s
    def __exit__(s, *a): G.nt = s.old; s.m.cycles.emission_sampling = 'NONE'
    def out(s, sh): o = s.nt.nodes.new('ShaderNodeOutputMaterial'); s.nt.links.new(sh.k, o.inputs[0])
def surf(color, rough=.8, metal=0.0, glow_=None, normal=None, spec=.3, power=1.0):
    n = G.nt.nodes.new('ShaderNodeBsdfPrincipled'); feed(n.inputs['Base Color'], color); feed(n.inputs['Roughness'], rough); feed(n.inputs['Metallic'], metal); feed(n.inputs['Specular IOR Level'], spec)
    if glow_ is not None: feed(n.inputs['Emission Color'], glow_); feed(n.inputs['Emission Strength'], power)
    if normal is not None: feed(n.inputs['Normal'], normal)
    return V(n.outputs[0])
def bump(h, dist=.02, strength=1.0): return nd('ShaderNodeBump', i_Height=h, i_Distance=dist, i_Strength=strength)
def raylen(): return nd('ShaderNodeLightPath', 'Ray Length')
def near(a, b):
    """1 closer than a, 0 beyond b: fades fine patterns out before they can crawl"""
    return 1.0 - step(raylen(), a, b)
