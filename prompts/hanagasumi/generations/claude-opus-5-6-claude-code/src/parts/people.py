"""Everybody who lives on the island, and what they hold. Figures come from people_fig, their places and actions from people_cast.
All moving figures share one mesh and all still ones another; a tick writes new vertices for the moving ones."""
import bpy, math, os, time
import numpy as np
import layout as L
import people_fig as G
import people_head as HD
import people_props as Q
import people_cast as C
from kit import srgb
from people_fig import ss
MATS = G.MATS + ['felt', 'net']; FELT, NET = len(G.MATS), len(G.MATS) + 1; LAG = .09

# ---------------------------------------------------------------- pictures: faces and woven patterns
def image(name, A, data=False):
    """8 bits a channel: masks as they are, pictures in linear colour are stored as sRGB."""
    h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; P = np.ones((h, w, 4), 'f4')
    if A.ndim == 2: P[..., :3] = A[..., None]
    else: P[..., :A.shape[2]] = A
    if not data: c = np.clip(P[..., :3], 0, 1); P[..., :3] = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(P.ravel()); im.update(); im.pack(); return im
class Palette:
    """Every pair of colours in use, once. A face carries only its number ('pal'); the shaders look the pair up in a small picture."""
    N = 8192
    def __init__(s): s.im = bpy.data.images.new('people_palette', s.N, 2, alpha=True, float_buffer=True); s.im.colorspace_settings.name = 'Non-Color'; s.ix = {}
    def add(s, C, C2, F):
        i = F[:, 0]; q = np.c_[C[i], C2[i]].astype('f4'); _, a, inv = np.unique(q @ np.array([1.0, 7.31, 53.7, 391.1, 2871.0, 20903.0]), return_index=True, return_inverse=True); return np.array([s.ix.setdefault(tuple(np.round(q[k], 4).tolist()), len(s.ix)) for k in a], 'f4')[inv.ravel()]
    def write(s):
        assert len(s.ix) <= s.N, len(s.ix); P = np.ones((2, s.N, 4), 'f4'); q = np.array(list(s.ix), 'f4'); P[0, :len(q), :3], P[1, :len(q), :3] = q[:, :3], q[:, 3:]; s.im.pixels.foreach_set(P.ravel()); s.im.update(); s.im.pack()
NX = 4
def face_atlas(res=384):
    fn = os.path.join(G.CACHE, f'faces_{res}_{G._KEY}.npy')
    if os.path.exists(fn): return np.load(fn).astype('f4')
    n = len(HD.NAMES); ny = -(-n // NX); A = np.zeros((ny * res, NX * res, 4), 'f4')
    for i, k in enumerate(HD.NAMES): A[i // NX * res:(i // NX + 1) * res, i % NX * res:(i % NX + 1) * res] = HD.paint(k, res)
    os.makedirs(G.CACHE, exist_ok=True); np.save(fn + '.tmp.npy', A.astype('f2')); os.replace(fn + '.tmp.npy', fn); return A
def face_uv(U):
    ny = -(-len(HD.NAMES) // NX); i = (U[:, 2] % 100).astype(int); m = U[:, 2] < 50; x = np.clip((U[:, 0] + HD.TY) / (2 * HD.TY), .006, .994); y = np.clip((U[:, 1] - HD.TZ0) / (HD.TZ1 - HD.TZ0), .006, .994); return np.stack([(i % NX + x) / NX, (i // NX + y) / ny, m * 1.0], -1)
def tiles(res=256):
    """Seamless pattern masks: name -> (picture, tile width, tile height in metres)."""
    g = (np.arange(res) + .5) / res; X, Y = np.meshgrid(g, g); aa = 1.3 / res; T = {}; rg = np.random.default_rng(5); line = lambda d, w: np.clip((w - np.abs(d)) / aa + .5, 0, 1); wrap = lambda d: (d + .5) % 1 - .5; soft = lambda m: .86 * m + .14 * m * rg.random(m.shape)
    T['stripe'] = (soft(np.clip(line(wrap(X - .25), .055) + .75 * line(wrap(X - .62), .022) + .75 * line(wrap(X - .74), .022), 0, 1)), .052, .052)
    a, b = line(wrap(X - .5), .20), line(wrap(Y - .5), .20); T['check'] = (soft(.52 * a + .48 * b - .10 * (line(wrap(X), .02) + line(wrap(Y), .02))), .056, .056)
    d = np.minimum(np.hypot(wrap(X - .25), wrap(Y - .25)), np.hypot(wrap(X - .75), wrap(Y - .75))); T['dots'] = (soft(np.clip((.085 - d) / aa + .5, 0, 1)), .044, .044)
    # hemp leaf: triangle grid with lines from every centre to the corners; the tile is 1 wide and sqrt3 high
    s3 = math.sqrt(3); x, y = X, Y * s3; D = np.full(X.shape, 9.0)
    def seg(p, q):
        nonlocal D
        for ox in (-1, 0, 1):
            for oy in (-s3, 0, s3): px, py = x - p[0] - ox, y - p[1] - oy; dx, dy = q[0] - p[0], q[1] - p[1]; t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1); D = np.minimum(D, np.hypot(px - t * dx, py - t * dy))
    for bx, by in ((0, 0), (.5, s3 / 2)):
        P = np.array([bx, by])
        for k in range(6): a0 = math.pi / 3 * k; e = P + [math.cos(a0), math.sin(a0)]; f = P + [math.cos(a0 + math.pi / 3), math.sin(a0 + math.pi / 3)]; c = (P + e + f) / 3; seg(P, e); seg(P, c)
    T['asanoha'] = (np.clip((.022 - D) / (aa * 1.5) + .5, 0, 1) * .8, .050, .050 * s3)
    # waves: overlapping fans of rings, nearer rows lie on top
    m = np.zeros(X.shape); y = Y * .5
    for j in range(5, -4, -1):
        for i in range(-1, 3): r = np.hypot(X - i - .5 * (j % 2), y - j * .25 + .25); on = r < .5; v = np.clip(sum(line(r - q, .020) for q in (.475, .365, .255, .145, .04)), 0, 1); m = np.where(on, v, m)
    T['seigaiha'] = (m * .85, .078, .039)
    # blossoms of three sizes with a few falling petals
    m = np.zeros((res, res)); placed = []
    for R in (.135, .12, .105, .095, .085, .075, .065, .055, .05, .045):
        for _ in range(60):
            cx, cy = rg.random(2)
            if all(math.hypot((cx - p + .5) % 1 - .5, (cy - q + .5) % 1 - .5) > (R + S) * 1.12 for p, q, S in placed): break
        else: continue
        placed.append((cx, cy, R)); dx, dy = wrap(X - cx), wrap(Y - cy); r = np.hypot(dx, dy) / R; th = np.arctan2(dy, dx) + rg.uniform(0, 6); c5 = np.abs(np.cos(2.5 * th)); ed = .52 + .48 * c5 ** .55 - .16 * np.exp(-((1 - c5) / .03) ** 1.0 * 1.0) * 0 - .13 * np.clip((c5 - .965) / .035, 0, 1); v = np.clip((ed - r) / (aa / R * 1.4) + .5, 0, 1) * (.62 + .38 * ss(.1, .8, r)); v = np.where((r < .42) & (np.abs(np.sin(5 * th)) < .16), v * .55, v); v = np.where(r < .11, .25, v); m = np.maximum(m, v)
    for _ in range(26): cx, cy, a0 = *rg.random(2), rg.uniform(0, 6); dx, dy = wrap(X - cx), wrap(Y - cy); u, w = dx * math.cos(a0) + dy * math.sin(a0), -dx * math.sin(a0) + dy * math.cos(a0); m = np.maximum(m, .7 * np.clip((1 - np.hypot(u / .022, w / .012)) * 6, 0, 1))
    T['flower'] = (m, .27, .27)
    u, v = np.abs(wrap(2 * X)), np.abs(wrap(2 * Y)); q = lambda d, w, s: np.clip((w - d) / s + .5, 0, 1); T['kasuri'] = (np.clip(q(u, .055, .05) * q(v, .23, .16) + q(v, .055, .05) * q(u, .23, .16), 0, 1) * (.75 + .25 * rg.random((res, res))), .080, .080)
    return T

# ---------------------------------------------------------------- materials
def materials(W, pal):
    P = 'ShaderNodeBsdfPrincipled'; atlas = image('people_faces', face_atlas()); M = {}; T = tiles()
    def bits(n):
        x = n.math('MULTIPLY_ADD', n.attr('pal'), 1 / Palette.N, .5 / Palette.N); look = lambda y: n('ShaderNodeTexImage', {'Vector': n('ShaderNodeCombineXYZ', {0: x, 1: y}).outputs[0]}, image=pal.im, interpolation='Closest', extension='EXTEND').outputs[0]
        return look(.25), look(.75), n.attr('uvw', out='Vector')
    noise = lambda n, uv, sc, scale, det=3, dist=0.0: n('ShaderNodeTexNoise', {'Vector': n('ShaderNodeVectorMath', {0: uv, 1: sc}, operation='MULTIPLY').outputs[0], 'Scale': scale, 'Detail': det, 'Distortion': dist}).outputs[0]
    bump = lambda n, h, st, d, nm=None: n('ShaderNodeBump', {'Height': h, 'Strength': st, 'Distance': d, **({'Normal': nm} if nm is not None else {})}).outputs[0]
    shade = lambda n, c, f, lo, hi: n('ShaderNodeHueSaturation', {'Color': c, 'Value': n('ShaderNodeMapRange', {0: f, 1: .25, 2: .75, 3: lo, 4: hi}).outputs[0]}).outputs[0]
    def cloth(kind):
        def f(n):
            c, c2, uv = bits(n)
            if kind in T:
                im, w, h = T[kind]; tx = n('ShaderNodeTexImage', {'Vector': n('ShaderNodeVectorMath', {0: uv, 1: (1 / w, 1 / h, 1)}, operation='MULTIPLY').outputs[0]}, image=image('people_' + kind, im, True), interpolation='Linear'); c = n.mix(tx.outputs[0], c, c2)
            obj = n('ShaderNodeNewGeometry').outputs['Position']; big = noise(n, uv, (7, 3, 1), 1.0, 3, .4); c = shade(n, c, big, .86, 1.12); folds = noise(n, uv, (26, 5, 1), 1.0, 2, .9); weave = noise(n, uv, (1, 1, 1), 420.0, 1); nm = bump(n, weave, .10, .0010, bump(n, folds, .42, .010))
            pb = n(P, {'Base Color': c, 'Roughness': .82, 'Specular IOR Level': .22, 'Sheen Weight': .10, 'Sheen Roughness': .4, 'Normal': nm}); return n('ShaderNodeMixShader', {0: .12, 1: pb, 2: n('ShaderNodeBsdfTranslucent', {'Color': c, 'Normal': nm})})
        return f
    def skin(face):
        def f(n):
            c, _, uv = bits(n); p = n('ShaderNodeNewGeometry').outputs['Position']; c0 = c
            if face: tx = n('ShaderNodeTexImage', {'Vector': uv}, image=atlas, interpolation='Cubic', extension='EXTEND'); m = n.math('MULTIPLY', tx.outputs[1], n('ShaderNodeSeparateXYZ', {0: uv}).outputs[2]); c = n.mix(m, c, tx.outputs[0])
            return n(P, {'Base Color': c, 'Roughness': .47, 'Specular IOR Level': .38, 'Subsurface Weight': .16, 'Subsurface Radius': (1.0, .36, .20), 'Subsurface Scale': .011, 'Sheen Weight': .05})
        return f
    def hair(n): c, _, uv = bits(n); s = noise(n, uv, (240, 3, 1), 1.0, 3, .2); return n(P, {'Base Color': shade(n, c, s, .6, 1.5), 'Roughness': n('ShaderNodeMapRange', {0: s, 1: .3, 2: .7, 3: .27, 4: .46}).outputs[0], 'Specular IOR Level': .55, 'Anisotropic': .4, 'Normal': bump(n, s, .5, .0025)})
    def straw(n):      # sewn coils: rings along v, crossed by fine stitches; loose straw (no uv) only gets the noise
        c, _, uv = bits(n); x = n('ShaderNodeSeparateXYZ', {0: uv}); s = noise(n, uv, (14, 260, 60), 1.0, 2, .3); w = noise(n, uv, (90, 12, 20), 1.0, 2); v = n.math('ADD', x.outputs[1], n.math('MULTIPLY', w, .0016)); ring = n.math('MULTIPLY_ADD', n.math('SINE', n.math('MULTIPLY', v, 6.2832 / .0085)), .5, .5); st = n.math('MULTIPLY_ADD', n.math('SINE', n.math('ADD', n.math('MULTIPLY', x.outputs[0], 95.0), n.math('MULTIPLY', v, 740.0))), .5, .5); s = n.math('ADD', n.math('MULTIPLY', s, .4), n.math('ADD', n.math('MULTIPLY', ring, .42), n.math('MULTIPLY', st, .18))); c = shade(n, shade(n, c, s, .62, 1.16), w, .84, 1.12); pb = n(P, {'Base Color': c, 'Roughness': .74, 'Specular IOR Level': .3, 'Normal': bump(n, s, .6, .0035)}); return n('ShaderNodeMixShader', {0: .10, 1: pb, 2: n('ShaderNodeBsdfTranslucent', {'Color': c})})
    def wood(n): c, _, uv = bits(n); s = noise(n, uv, (70, 70, 5), 1.0, 3, .8); return n(P, {'Base Color': shade(n, c, s, .70, 1.16), 'Roughness': .58, 'Specular IOR Level': .35, 'Normal': bump(n, s, .25, .002)})
    def lacquer(n): c, _, uv = bits(n); return n(P, {'Base Color': c, 'Roughness': .20, 'Specular IOR Level': .5, 'Coat Weight': .35, 'Coat Roughness': .08})
    def paper(n): c, _, uv = bits(n); s = noise(n, uv, (1, 1, 1), 34.0, 4); c = shade(n, c, s, .90, 1.07); return n('ShaderNodeMixShader', {0: .48, 1: n(P, {'Base Color': c, 'Roughness': .55, 'Specular IOR Level': .3, 'Normal': bump(n, s, .15, .001)}), 2: n('ShaderNodeBsdfTranslucent', {'Color': c})})
    def felt(n): c, _, uv = bits(n); f = noise(n, uv, (1, 1, 1), 260.0, 2); b = noise(n, uv, (1, 1, 1), 2.2, 4); return n(P, {'Base Color': shade(n, shade(n, c, f, .80, 1.15), b, .84, 1.12), 'Roughness': .95, 'Specular IOR Level': .12, 'Sheen Weight': .06, 'Sheen Roughness': .4, 'Sheen Tint': (1.0, .35, .28, 1), 'Normal': bump(n, f, .35, .0016, bump(n, b, .25, .012))})
    fn = dict(skin=skin(False), face=skin(True), hair=hair, grey=hair, straw=straw, wood=wood, lacquer=lacquer, paper=paper, felt=felt, net=lambda n: n(P, {'Base Color': bits(n)[0], 'Roughness': .7}))
    return [W.mat(k, fn.get(k) or cloth(k)) for k in MATS]

# ---------------------------------------------------------------- one person, ready to draw
def creases(V, F, deg=78):
    """Hard edges made by doubling the points on them, so the mesh needs one normal a point and not one a corner (much less memory).
    Returns the points to double and the faces that use the doubles."""
    m, k = F.shape; a = V[F]; N = np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]) if k == 4 else np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    c = np.arange(m * k).reshape(m, k); i, j = F.ravel(), np.roll(F, -1, 1).ravel(); ci, cj = c.ravel(), np.roll(c, -1, 1).ravel(); lo = i < j; key = np.where(lo, i, j).astype('i8') * (len(V) + 1) + np.where(lo, j, i); A, B = np.where(lo, ci, cj), np.where(lo, cj, ci)      # corners at the lower and upper end of every edge
    o = np.argsort(key, kind='stable'); t = np.nonzero((key[o][1:] == key[o][:-1]) & (i[o][1:] != j[o][1:]))[0]; e, g = o[t], o[t + 1]; soft = (N[e // k] * N[g // k]).sum(1) > math.cos(math.radians(deg)); hard = np.zeros(len(V), bool); hard[i[e[~soft]]] = hard[j[e[~soft]]] = True
    if not hard.any(): return np.zeros(0, int), F
    p = np.r_[A[e[soft]], B[e[soft]]]; q = np.r_[A[g[soft]], B[g[soft]]]; on = hard[i[p]]; p, q = p[on], q[on]; L_ = np.arange(m * k)
    for _ in range(40):
        w = np.minimum(L_[p], L_[q]); old = L_.copy(); np.minimum.at(L_, p, w); np.minimum.at(L_, q, w)
        if (old == L_).all(): break
    h = np.nonzero(hard[i])[0]; pair = i[h].astype('i8') * (m * k) + L_[h]; u, inv = np.unique(pair, return_inverse=True); v = u // (m * k); first = np.r_[True, v[1:] != v[:-1]]; new = np.where(first, v, len(V) + np.cumsum(~first) - 1); G_ = F.ravel().copy(); G_[h] = new[inv.ravel()]; return v[~first].astype(int), G_.reshape(m, k)
class Actor:
    def __init__(s, p, lod):
        s.p, s.lod = p, lod; s.f = f = G.Fig(lod=lod, **p.look); s.props = p.props(lod) if p.props and lod < 3 else (p.props(2) if p.props and p.tag in ('net', 'umbrella') else {}); F, mi = [f.faces()], [np.concatenate(f.mi)]; C1, C2, U = np.vstack(f.C), np.vstack(f.C2), np.vstack(f.UV); fc = np.zeros(f.nv, bool); fc[np.unique(F[0][mi[0] == G.MI['face']])] = True; U = U.copy(); U[fc] = face_uv(U[fc]); c, d, u, n = [C1], [C2], [U], f.nv; s.fixed = {}
        for k, parts in s.props.items():
            V = []
            for v, q, m, col, uv, col2 in parts: q = np.asarray(q); F.append(q + n); mi.append(np.full(len(q), NET if k == 'net' else G.MI[m])); a = G.hexl(col); b = G.hexl(col2) if col2 else a; c.append(np.repeat(a[None], len(v), 0)); d.append(np.repeat(b[None], len(v), 0)); u.append(np.zeros((len(v), 3)) if uv is None else np.asarray(uv, float).reshape(-1, 3)); n += len(v); V.append(np.asarray(v, float))
            s.fixed[k] = np.vstack(V)
        s.n = n; s.nf = sum(map(len, F)); s.draw = np.vstack(F).astype('i4'), np.concatenate(mi).astype('i4'), np.vstack(c).astype('f4'), np.vstack(d).astype('f4'), np.vstack(u).astype('f4')
    def pack(s, t):
        """Hand everything over once; afterwards only what the pose needs stays in memory."""
        f = s.f; s.dup = None; V = s.at(t); F, mi, C1, C2, U = s.draw
        if s.lod < 3: s.dup, F = creases(V, F); V, C1, C2, U = (np.concatenate([a, a[s.dup]]) for a in (V, C1, C2, U))
        q = (V.astype('f4'), F, mi, C1, C2, U); s.draw = None; f.C = f.C2 = f.UV = f.mi = f.F = f.V0 = None; return q
    def at(s, t):
        f = s.f; P, r, X = s.p.act(f, t); lag = s.p.act(f, t - LAG)[0] if s.lod < 3 else None; V = [f.pose(P, lag)]
        for k, v in s.fixed.items(): x = X[k]; V.append(v @ np.asarray(x[0]).T + np.asarray(x[1]) if isinstance(x, tuple) else x)
        V = np.vstack(V); V = V if s.dup is None else np.concatenate([V, V[s.dup]])
        if len(r) == 2: return V @ np.asarray(r[0]).T + r[1]
        c, q = math.cos(r[3]), math.sin(r[3]); return np.stack([V[:, 0] * c - V[:, 1] * q + r[0], V[:, 0] * q + V[:, 1] * c + r[1], V[:, 2] + r[2]], -1)
def join(W, name, parts, mats, pal):
    """parts: list of (V, F, mi, C, C2, U)"""
    n = np.cumsum([0] + [len(p[0]) for p in parts]); ix = np.concatenate([pal.add(p[3], p[4], np.asarray(p[1])) for p in parts])
    ob = W.mesh(name, np.vstack([p[0] for p in parts]), np.vstack([p[1] + o for p, o in zip(parts, n)]), mats, smooth=True, mi=np.concatenate([p[2] for p in parts]), attrs=dict(pal=('FLOAT', 'FACE', ix), uvw=('FLOAT_VECTOR', 'POINT', np.vstack([p[5] for p in parts]).astype('f4'))))
    return ob, n
def in_view(W, at, rad=2.5):
    """Smallest distance to the camera while in the picture; 1e9 if never. (W.near also counts those behind the camera.) at(k) gives the points at step k of the camera path."""
    out = np.full(len(at(0)), 1e9)
    if W.targets is None: return W.near(at(0))
    for k in range(0, len(W.cams), 3): c, t, pos = W.cams[k], W.targets[k], at(k); f = t - c; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); v = pos - c; z = v @ f; h = np.maximum(z, 0) * 22.5 / W.lens; ok = (z > -rad) & (np.abs(v @ r) < h + rad * 1.5) & (np.abs(v @ u) < h * .62 + rad * 1.5); out = np.where(ok, np.minimum(out, np.linalg.norm(v, axis=1)), out)
    return out
def picnic_things(S):
    out = []
    for v, F, m, col, uv, c2 in S: a = G.hexl(col); b = G.hexl(c2) if c2 else a; v = np.asarray(v, float); F = np.asarray(F); uv = np.zeros((len(v), 3)) if uv is None else np.asarray(uv, float).reshape(-1, 3); w, F = creases(v, F); v, uv = np.concatenate([v, v[w]]), np.concatenate([uv, uv[w]]); out.append((v, F, np.full(len(F), G.MI[m]), np.repeat(a[None], len(v), 0), np.repeat(b[None], len(v), 0), uv))
    for i, (x, y, a) in enumerate(L.PICNIC): v, F, uv = Q.cloth(seed=i); c, s = math.cos(a), math.sin(a); X, Y = v[:, 0] * c - v[:, 1] * s + x, v[:, 0] * s + v[:, 1] * c + y; z = C.ground(X, Y); r = G.hexl(['8f1f1a', '96241c', '8a1c1a', '93201e', '9a2219'][i]); out.append((np.c_[X, Y, z + v[:, 2] + .012], F, np.full(len(F), FELT), np.repeat(r[None], len(v), 0), np.repeat(r[None], len(v), 0), uv))
    return out

def build(W):
    t0 = time.time(); pal = Palette(); mats = materials(W, pal); cast, things = C.everyone(); at = np.array([p.at for p in cast]) + (0, 0, 1); f0 = {k[0]: k[1] for k in L.SHOTS}.get(W.shot); trk = [(i, *p.act.trk) for i, p in enumerate(cast) if getattr(p.act, 'trk', None)]; d = W.near(at)
    def where(k):      # walkers are where they are at that moment, everybody else keeps to one spot
        q = at.copy()
        if f0 is not None:
            for i, path, s0, v_ in trk: q[i] = path.at(s0 + v_ * (f0 + k) / L.FPS)[:3]; q[i, 2] += 1
        return q
    v = in_view(W, where); see = v < 1e8; q = v * 30 / W.lens
    ts = {k[0]: (k[1] + k[2]) / 2 / L.FPS for k in L.SHOTS}.get(W.shot, 6.25); lod = np.where(see, np.where(q < 9, 0, np.where(q < 26, 1, np.where(q < 90, 2, 3))), np.where(d < 12, 2, 3)); move = (see & (d < 330)) | (d < 12); use = see | (d < 60); t1 = time.time()      # those never in the picture only cast shadows and show in water: far ones are left out
    A = [Actor(p, int(k)) for p, k, u in zip(cast, lod, use) if u]; move, lod = move[use], lod[use]; mov = [a for a, m in zip(A, move) if m]; nf = [sum(a.nf for a, m in zip(A, move) if m == k) for k in (True, False)]; pic = in_view(W, lambda k: np.array([(x, y, 19.0) for x, y, _ in L.PICNIC]), 4).min()
    parts = [a.pack(ts) for a, m in zip(A, move) if not m] + (picnic_things(things) if pic < 330 else []); print(f'  people: {len(cast)} in all, {len(A)} near or in view, {len(mov)} moving; detail 0-3: {np.bincount(lod, minlength=4)}; faces moving {nf[0] / 1e3:.0f}k, still {nf[1] / 1e3:.0f}k', end='', flush=True); del A, things
    if parts: join(W, 'still', parts, mats, pal)
    del parts
    if mov:
        parts = [a.pack(ts) for a in mov]; ob, n = join(W, 'moving', parts, mats, pal); del parts; me = ob.data; clock = [0]
        def tick(fr):
            t = time.time(); buf = np.empty((n[-1], 3), 'f4')
            for a, i, j in zip(mov, n[:-1], n[1:]): buf[i:j] = a.at(fr['t'])
            me.vertices.foreach_set('co', buf.ravel()); me.update(); clock[0] += 1
            if clock[0] <= 2: print(f'  people moved in {time.time() - t:.2f} s', flush=True)
        W.tick.append(tick)
    pal.write(); G._HEADS.clear(); print(f'; {len(pal.ix)} colour pairs; {t1 - t0:.1f} + {time.time() - t1:.1f} s', flush=True)
