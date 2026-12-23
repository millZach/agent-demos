"""Mesh accumulator, materials and the closed book. Blender side."""
import bpy, json, math, os
import numpy as np
T = '/root/work/alice/tex/books/'
DES = json.load(open(T + 'designs.json'))
SHEET = 4096.
MATS = ['BK_spine0', 'BK_spine1', 'BK_spine2', 'BK_spine3', 'BK_cover', 'BK_edges', 'BK_paper']
COVER, EDGES, PAPER = 4, 5, 6


def lin(c):
    c = np.asarray(c, float) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ------------------------------------------------------------------ geometry store
class Geo:
    def __init__(s): s.v = []; s.f = []; s.uv = []; s.m = []; s.c = []; s.n = 0; s.fl = []

    def grid(s, P, UV, mat, col, flip=False):
        """P (n,m,3) UV (n,m,2) col (4,) or (n,m,4)"""
        P = np.asarray(P, float); n, m = P.shape[:2]; UV = np.asarray(UV, float); col = np.broadcast_to(np.asarray(col, float), (n, m, 4))
        i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
        q = np.stack([a, b, c, d] if not flip else [a, d, c, b], -1).reshape(-1, 4)
        s._add(P.reshape(-1, 3), q, UV.reshape(-1, 2), mat, col.reshape(-1, 4))

    def _add(s, V, q, UV, mat, col):
        s.v.append(V); s.f.append(q + s.n); s.uv.append(UV); s.c.append(col); s.m.append(np.full(len(q), mat)); s.n += len(V)

    def cap(s, P, UV, mat, col, flip=False):
        """triangle fan as quads around the centre of an even ring"""
        P = np.asarray(P, float); k = len(P); UV = np.asarray(UV, float); V = np.vstack([P, P.mean(0)]); U = np.vstack([UV, UV.mean(0)]); i = np.arange(k)
        if k % 2: raise ValueError('even ring')
        a = i[::2]; q = np.stack([a, (a + 1) % k, (a + 2) % k, np.full(len(a), k)], -1)
        s._add(V, q[:, ::-1] if flip else q, U, mat, np.broadcast_to(np.asarray(col, float), (k + 1, 4)))

    def xform(s, start, M):
        M = np.asarray(M, float)
        for i in range(start, len(s.v)): s.v[i] = s.v[i] @ M[:3, :3].T + M[:3, 3]

    def mark(s): return len(s.v)

    def bounds(s, start=0): V = np.vstack(s.v[start:]); return V.min(0), V.max(0)

    def mesh(s, name, mats, angle=38):
        V = np.vstack(s.v); Fq = np.vstack(s.f); UV = np.vstack(s.uv); C = np.vstack(s.c); mi = np.concatenate(s.m)
        used = sorted(set(mi.tolist())); remap = np.zeros(max(used) + 1, int)
        for k, u in enumerate(used): remap[u] = k
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(Fq.size); me.loops.foreach_set('vertex_index', Fq.astype(np.int32).ravel()); me.polygons.add(len(Fq)); me.polygons.foreach_set('loop_start', np.arange(0, Fq.size, 4, dtype=np.int32))
        for u in used: me.materials.append(mats[u])
        me.polygons.foreach_set('material_index', remap[mi].astype(np.int32))
        l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', UV[Fq.ravel()].astype(np.float32).ravel())
        a = me.color_attributes.new('bk', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', C.astype(np.float32).ravel())
        me.update(calc_edges=True); me.validate(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(angle)); me.update()
        return me


def rot(axis, a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]; M[i, i] = c; M[i, j] = -s; M[j, i] = s; M[j, j] = c; return M


def tr(x, y, z): M = np.eye(4); M[:3, 3] = x, y, z; return M


# ------------------------------------------------------------------ materials
class N:
    """tiny node helper"""
    def __init__(s, name):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; s.m = m; s.t = m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s.b = s.t.nodes.new('ShaderNodeBsdfPrincipled'); s.t.links.new(s.b.outputs[0], s.out.inputs[0])

    def n(s, ty, **k):
        x = s.t.nodes.new('ShaderNode' + ty)
        for a, b in k.items(): setattr(x, a, b)
        return x

    def l(s, a, b): s.t.links.new(a, b)

    def put(s, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.l(v, sock)
        else: sock.default_value = v

    def img(s, path, data=False, vec=None):
        x = s.n('TexImage'); x.image = bpy.data.images.load(path, check_existing=True); x.interpolation = 'Linear'
        if data: x.image.colorspace_settings.name = 'Non-Color'
        if vec is not None: s.l(vec, x.inputs[0])
        return x

    def math(s, op, a, b=0., clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp); s.put(x.inputs[0], a); s.put(x.inputs[1], b); return x.outputs[0]

    def mix(s, a, b, f, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]

    def fmix(s, a, b, f): x = s.n('Mix', data_type='FLOAT'); s.put(x.inputs[0], f); s.put(x.inputs[2], a); s.put(x.inputs[3], b); return x.outputs[0]

    def range(s, v, a, b, c=0., d=1.):
        x = s.n('MapRange'); s.put(x.inputs[0], v)
        for i, k in enumerate((a, b, c, d)): x.inputs[i + 1].default_value = k
        return x.outputs[0]

    def attr(s, name='bk'): x = s.n('Attribute'); x.attribute_name = name; return x

    def sep(s, c): x = s.n('SeparateColor'); s.l(c, x.inputs[0]); return x.outputs

    def noise(s, scale, detail=3., vec=None):
        x = s.n('TexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail
        if vec is None: vec = s.n('TexCoord').outputs['Object']
        s.l(vec, x.inputs['Vector']); return x.outputs[0]

    def rand(s, lo, hi): return s.range(s.n('ObjectInfo').outputs['Random'], 0, 1, lo, hi)

    def scale(s, c, f):
        x = s.n('VectorMath', operation='SCALE'); s.l(c, x.inputs[0]); s.put(x.inputs['Scale'], f); return x.outputs[0]

    def bump(s, h, dist, strength=1.):
        x = s.n('Bump'); s.put(x.inputs['Height'], h); x.inputs['Distance'].default_value = dist; x.inputs['Strength'].default_value = strength; return x.outputs[0]

    def set(s, **k):
        names = dict(color='Base Color', rough='Roughness', metal='Metallic', normal='Normal', spec='Specular IOR Level', alpha='Alpha', sheen='Sheen Weight')
        for a, v in k.items(): s.put(s.b.inputs[names[a]], v)
        return s.m


DUST = (0.165, 0.145, 0.118, 1)


def dusty(k, col, rough, amt, scale=60.):
    """dust from the painted alpha of 'bk', broken up by noise"""
    n = k.noise(scale, 4.); f = k.math('MULTIPLY', amt, k.range(n, .32, .62, .25, 1.), True)
    return k.mix(col, DUST, f), k.fmix(rough, .95, f), f


def deep(k, col, e=1.17):
    """old leather is deeper and more amber than it draws"""
    q = k.n('Gamma'); k.l(col, q.inputs[0]); q.inputs[1].default_value = e; return k.mix(q.outputs[0], (1., .93, .82, 1), 1., 'MULTIPLY')


def materials():
    out = []
    for i in range(4):
        k = N('BK_spine%d' % i); c = k.img(T + 'spine%d_c.png' % i); d = k.img(T + 'spine%d_d.png' % i, True); r, h, g = k.sep(d.outputs[0])[:3]; a = k.attr()
        col = k.mix(c.outputs[0], a.outputs['Color'], 1., 'MULTIPLY'); col = k.scale(col, k.rand(.86, 1.10)); col = k.mix(deep(k, col), col, g)      # leather deep, gilt as drawn
        col, ro, f = dusty(k, col, r, a.outputs['Alpha']); out.append(k.set(color=col, rough=ro, metal=k.math('MULTIPLY', g, .62), normal=k.bump(h, .0009, .65), spec=.42))
    k = N('BK_cover'); c = k.img(T + 'cover_c.png'); d = k.img(T + 'cover_d.png', True); r, h, m = k.sep(d.outputs[0])[:3]; a = k.attr()
    tint = k.mix((1, 1, 1, 1), a.outputs['Color'], m); col = k.scale(k.mix(c.outputs[0], tint, 1., 'MULTIPLY'), k.rand(.86, 1.10)); col = deep(k, col)
    col, ro, f = dusty(k, col, r, a.outputs['Alpha']); out.append(k.set(color=col, rough=ro, normal=k.bump(h, .0010, .8), spec=.42))
    k = N('BK_edges'); c = k.img(T + 'edges_c.png'); h = k.img(T + 'edges_h.png', True); a = k.attr(); col = k.scale(k.mix(c.outputs[0], a.outputs['Color'], 1., 'MULTIPLY'), k.rand(.85, 1.08))
    col, ro, f = dusty(k, col, .86, a.outputs['Alpha'], 45.); out.append(k.set(color=col, rough=ro, normal=k.bump(h.outputs[0], .0009, .7), spec=.2))
    k = N('BK_paper'); a = k.attr(); n = k.noise(90., 4.); col = k.scale(a.outputs['Color'], k.range(n, .3, .7, .78, 1.1)); col, ro, f = dusty(k, col, .85, a.outputs['Alpha']); out.append(k.set(color=col, rough=ro, spec=.2))
    return out


# ------------------------------------------------------------------ one closed book
def cover_cell(D, rng):
    k = D['kind']; r = np.random.default_rng(D['set'])
    if k == 'half': return 6 + int(r.integers(9))
    if k == 'cloth':
        CL = np.array([(50, 68, 50), (88, 62, 46), (48, 58, 80), (92, 43, 41), (126, 104, 74)]); return 15 + int(np.argmin(((CL - np.array(D['color'])) ** 2).sum(1)))
    if k == 'vellum': return 20 + int(r.integers(2))
    if k == 'boards': return 22 + int(r.integers(2))
    return int(r.integers(6))


def cover_uv(cell, u, v):
    """u 0 at the spine 1 at the fore-edge, v 0 at the foot"""
    cx, cy = cell % 6, cell // 6; u = np.clip(u, .008, .992); v = np.clip(v, .006, .994)
    return np.stack([(cx + u) * 682 / SHEET, 1 - (cy + 1 - v) * 1024 / SHEET], -1)


MM = .001


def thick(D): return D['w'] / (1 + .85 * D['round'] ** 1.5) * MM


def book(g, D, depth, rng, dust=.6, slips=0., segs=10, splay=1.):
    """Spine to -Y with its apex near y=0, foot on z=0, centred in x. Returns (thickness, depth, height)."""
    st = g.mark(); Tm, H, B = thick(D) / MM, D['h'], depth / MM; wear = D['wear']; j = rng.normal
    tb = float(np.clip(1.5 + Tm * .025 + (H - 150) * .005, 1.4, 3.6)) if D['kind'] != 'vellum' else 1.2
    bul = D['round'] * Tm * .72; am = 1.15; yj = bul
    val = 1 + j() * .07; tintv = np.array([val * (1 + j() * .03), val, val * (1 + j() * .03)])
    # --- spine
    a = np.linspace(-am, am, segs + 1); sx = np.sin(a) / math.sin(am) * Tm / 2; sy = yj - bul * (np.cos(a) - math.cos(am)) / (1 - math.cos(am))
    dl = np.hypot(np.diff(sx), np.diff(sy)); ua = np.concatenate([[0], np.cumsum(dl)]) / dl.sum(); nx, ny = np.sin(a) * .9, -np.cos(a)
    bw = 2.6 + H * .004; bh = (1.15 + H * .0035) * (1 + .15 * j()); zs = [(0, .9, 0.), (.0, .0, 0.), (1.2, -.35, 0.), (5, 0, 0.)]; prev = 5   # (z, inset, dust)
    for z in D['bands']:
        zs += [((prev + z) / 2, .15, 0.)]
        for dz, o, du in ((-1.0, 0, 0), (-.62, .55, 0), (-.3, .95, 0), (.12, 1., .10), (.5, .72, .45), (.8, .2, .4), (1.1, 0, .15)): zs.append((z + dz * bw * .72, -o * bh, du))
        prev = z
    if not D['bands']: zs += [(H * t, .0, 0.) for t in (.2, .4, .6, .8)]
    zs += [((prev + H - 5) / 2, .1, 0.), (H - 5, 0, 0.), (H - 1.5, -.45, .15), (H - .3, -.25, .55), (H, .7, .9), (H - .4, 2.0, .9), (H - 2.5, 2.8, .4)]
    zs = np.array(zs); z = zs[:, 0][:, None]; ins = zs[:, 1][:, None]; Zc = z / H
    es = np.clip(1 - np.abs(a / am) ** 6, 0, 1)      # bands die into the joints
    off = np.where(ins < 0, ins * (.35 + .65 * es), ins)
    c1, c2, c3 = j() * 1.1, j() * .7, j() * Tm * .035      # cocked, bowed
    X = sx - off * nx + c1 * (Zc - .5) * .8; Y = np.broadcast_to(sy, X.shape) - off * ny
    # worn head cap: pulled down in the middle or at one side
    lost = (rng.random() < .12 + .35 * wear) * rng.uniform(1, 3 + 4 * wear); cc = rng.uniform(-.7, .7); dip = lost * np.exp(-((a / am - cc) / .55) ** 2)
    Zz = np.broadcast_to(z, X.shape) - dip * np.clip((Zc - .955) / .045, 0, 1) ** 1.5 + .25 * np.sin(a * 3 + j()) * (Zc > .97)
    v = np.clip(np.broadcast_to(z, X.shape) / H, .0015, .9985)
    U = (D['x'] + ua * D['w'] * 4) / SHEET; V = 1 - (D['y'] + (1 - v) * H * 4) / SHEET
    col = np.empty(X.shape + (4,)); col[..., :3] = tintv; col[..., 3] = zs[:, 2][:, None] * dust
    g.grid(np.stack([X, Y, Zz], -1), np.stack([np.broadcast_to(U, V.shape), V], -1), D['sheet'], col)
    # --- boards
    cell = cover_cell(D, rng); ct = np.append(np.clip(lin(D['color']) / .60 * tintv, 0, 1), 0); spl = [abs(j()) * .010 * splay, abs(j()) * .010 * splay]
    bl = (.5 + 2.6 * wear) * (.4 + rng.random((2, 2)))        # blunted corners
    for s in (0, 1):
        sg = 1 if s else -1; o = Tm / 2
        ring = np.array([(o, yj - .2), (o - .9 * min(1, tb / 2), yj + 2.4), (o + .1, yj + 6), (o + .1, B * .55), (o + .05, B - 9), (o, B - .8), (o - .45, B), (o - tb + .4, B), (o - tb, B - .8), (o - tb, yj + 1.)])
        lv = np.array([(0, .5), (.55, 0), (8, 0), (H * .5, 0), (H - 8, 0), (H - .55, 0), (H, .5)])
        P = np.zeros((len(lv), len(ring), 3)); mid = o - tb / 2
        for i, (zz, q) in enumerate(lv):
            x = ring[:, 0] + (mid - ring[:, 0]) * (q / (tb / 2)) * .8; y = ring[:, 1] - q * (ring[:, 1] > B - 2); fy = np.clip(ring[:, 1] / B, 0, 1)
            e = 1 if zz > H / 2 else 0; far = np.clip((ring[:, 1] - (B - 9)) / 9, 0, 1); near = max(0, 1 - min(zz, H - zz) / 8)
            y = y - bl[s, e] * far * near * .8; dz = -(1 if e else -1) * bl[s, e] * .8 * far * near * (near > .5)
            x = x + spl[s] * B * fy ** 1.6 * (.7 + .3 * (2 * zz / H - 1) * (1 if s else -1)) * 1.; P[i] = np.stack([sg * x + c1 * (zz / H - .5) * .8 * (1 - fy), y, zz + dz], -1)
        uvu = np.clip((ring[:, 1] - yj + 3) / (B - yj + 3), 0, 1); UVb = cover_uv(cell, np.broadcast_to(uvu, P.shape[:2]), np.broadcast_to(lv[:, 0][:, None] / H, P.shape[:2]))
        cc4 = np.tile(ct, P.shape[:2] + (1,)); cc4[-1, :, 3] = dust * .8; P2 = np.concatenate([P, P[:, :1]], 1); U2 = np.concatenate([UVb, UVb[:, :1]], 1); C2 = np.concatenate([cc4, cc4[:, :1]], 1)
        g.grid(P2, U2, COVER, C2, flip=not s)
        g.cap(P[-1], cover_uv(cell, uvu, np.full(10, .997)), COVER, np.append(ct[:3], dust * .8), flip=not s); g.cap(P[0], cover_uv(cell, uvu, np.full(10, .003)), COVER, ct, flip=bool(s))
    # --- leaves
    sq = 2.2 + H * .006; xi = Tm / 2 - tb + .15; nxs = 9; t = np.linspace(-1, 1, nxs); strip = int(np.random.default_rng(D['set'] + 9).choice([0, 0, 1, 1, 2, 4, 4, 5, 3, 6, 7])); u0 = rng.random() * max(0, 1 - Tm / 60.) * .96 + .02
    hol = bul * .55 * (1 - t ** 2); yb = yj + 1.5 - bul * .75 * (1 - t ** 2); yf = B - sq * 1.15 - hol; ys = np.array([0, .3, .7, .985, 1.])
    wob = np.cumsum(j(size=nxs)) * .10; sag = .25 * (1 - t ** 2)
    Yt = yb[None] + (yf - yb)[None] * ys[:, None]; Xt = np.broadcast_to(t * xi, Yt.shape) * np.linspace(1, 1 + 2 * max(spl) * B / Tm * .5, 5)[:, None].clip(1, 1.12); zt = np.broadcast_to(H - sq + wob * .5 - sag, Yt.shape).copy(); zt[-1] -= .5
    Us = lambda xx: (strip + np.clip(u0 + (xx / Tm + .5) * Tm / 60., .01, .99)) / 8
    # paper ages by the set: cream, buff, brown, a few stained; the head is dirtiest at the back and along the boards
    q = np.random.default_rng(D['set'] * 7 + 3); tone = np.array([(1.12, 1.08, 1.02), (1.05, .98, .86), (.92, .80, .62), (.70, .55, .39), (.50, .37, .25), (.78, .36, .28)][q.choice(6, p=[.26, .22, .20, .16, .10, .06])]) * q.uniform(.92, 1.06); dt = dust * q.choice([.12, .3, .55, .85])
    pc = np.append(tone * (.9 + .1 * rng.uniform(.72, 1.05)), dt); top = np.empty(Yt.shape + (4,)); top[..., :3] = pc[:3] * (1 - .30 * t[None, :, None] ** 6) * np.array([.62, .90, 1., .92, .86])[:, None, None]; top[..., 3] = dt * (1 - .5 * t[None] ** 4)
    g.grid(np.stack([Xt, Yt, zt], -1), np.stack([Us(Xt), .02 + Yt / 310.], -1), EDGES, top)
    zz = np.linspace(sq, H - sq, 4)[:, None]; Yf = np.broadcast_to(yf, (4, nxs)); Xf = np.broadcast_to(Xt[-1], (4, nxs)); Zf = np.broadcast_to(zz, (4, nxs)).copy(); Zf[-1] = zt[-1]
    g.grid(np.stack([Xf, Yf, Zf], -1), np.stack([Us(Xf), .02 + Zf / 360.], -1), EDGES, np.append(pc[:3], .1 * dust), flip=True)
    g.grid(np.stack([Xt, Yt, np.full(Yt.shape, sq)], -1), np.stack([Us(Xt), .02 + Yt / 310.], -1), EDGES, np.append(pc[:3] * .8, 0), flip=True)
    # --- slips of paper left between the leaves
    while rng.random() < slips:
        slips *= .55; w = rng.uniform(6, 26); L = rng.uniform(5, 20); x = rng.uniform(-.6, .6) * xi; y0 = rng.uniform(yj + 6, B * .55); n = 4; tt = np.linspace(0, 1, n)[:, None]; cur = j() * 6
        P = np.zeros((n, 3, 3)); P[..., 0] = x + cur * tt ** 2 * .8; P[..., 1] = y0 + np.linspace(0, w, 3)[None] + j() * 2 * tt; P[..., 2] = H - sq - 3 + (L + 3) * tt - abs(cur) * .25 * tt ** 2 + j() * .8 * np.linspace(0, 1, 3)[None]
        c = np.append(lin([(196, 178, 140), (170, 150, 116), (206, 194, 164), (150, 126, 96)][rng.integers(4)]), .2 * dust); g.grid(P, np.zeros((n, 3, 2)), PAPER, c)
    if rng.random() < .05 and Tm > 18:      # ribbon marker over the head
        w = 4.; P = np.zeros((6, 2, 3)); tt = np.linspace(0, 1, 6)[:, None]; x = j() * xi * .3; P[..., 0] = x + np.array([-w / 2, w / 2]) + 3 * np.sin(tt * 2 + j()); P[..., 1] = yj + 3 - 6 * tt - 1.5 * np.sin(tt * 3.1); P[..., 2] = H - sq + 3.6 * np.sin(tt * 3.14 * .8) - 14 * np.clip(tt - .55, 0, 1)
        g.grid(P, np.zeros((6, 2, 2)), PAPER, np.append(lin([(96, 40, 36), (60, 66, 52), (120, 96, 60)][rng.integers(3)]), 0.))
    M = np.eye(4) * MM; M[3, 3] = 1; g.xform(st, M)
    return Tm * MM, depth, H * MM
