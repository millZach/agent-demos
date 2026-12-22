"""All trees, shrubs, bamboo and petals. Tree shapes: trees_kinds.py. Petals in the air, on the ground and on the water: trees_petals.py.
Near trees = one wood mesh with separate twigs in bloom that move in the wind; far trees = one baked mesh. Test line-ups: TREES_TEST=lineup and a --cam near (0, 0, 400)."""
import gc, os, time
from kit import *
from trees_geo import *
import trees_kinds as K, trees_petals as PT

# ---------------------------------------------------------------- materials
def glow(n, col, thru, share, rough=None):
    """Thin sheet: scatters light back and lets some through in a deeper colour."""
    return n('ShaderNodeMixShader', {0: share, 1: n('ShaderNodeBsdfDiffuse', {0: col}), 2: n('ShaderNodeBsdfTranslucent', {0: thru})}).outputs[0]
def m_petal(W):
    def f(n):
        t = n.attr('tint', 'INSTANCER'); a = n.attr('pa'); u = n.attr('pu'); t = n.math('ADD', t, n.math('MULTIPLY', n.math('SUBTRACT', u, .5), .16)); tip = n.ramp(t, [(0, 'fcfafb'), (.3, 'fbf0f6'), (.6, 'f9e4ef'), (.82, 'f2daee'), (1, 'eacbe9')]); mid = n.ramp(t, [(0, 'f8eaf1'), (.3, 'f5d8e6'), (.6, 'efc6df'), (.82, 'e2bbe0'), (1, 'd8aada')])      # far paler and cooler than they look: light goes through many petals and the low sun is orange
        c = n.mix(n('ShaderNodeMapRange', {0: a, 1: -.35, 2: .62}).outputs[0], mid, tip); g = n('ShaderNodeGamma', {0: c, 1: 1.12}); return glow(n, c, g.outputs[0], .5)
    return W.mat('petal', f)
def m_bark(W, name, dark, mid, light, band=(6, 70), dash='8c6b55', dashes=.55, rough=.62, bump=.5, moss=.0, lichen=.25):
    """Bark in its own coordinates: metres round the branch and along it. band = how fine it is round and along."""
    def f(n):
        co = n.attr('bk', out='Vector'); t = n.attr('tint', 'INSTANCER'); r = n('ShaderNodeNewGeometry'); st = n('ShaderNodeVectorMath', {0: co, 1: (band[0], band[0], band[1])}, operation='MULTIPLY').outputs[0]; tex = lambda s, d=4.0, v=None, o=0: n('ShaderNodeTexNoise', {'Vector': v or st, 'Scale': s, 'Detail': d, 'Roughness': .6}).outputs[o]
        a = tex(1.0); b = tex(1.0, 3, n('ShaderNodeVectorMath', {0: co, 1: (9, 9, 7)}, operation='MULTIPLY').outputs[0]); c = tex(1.0, 2, n('ShaderNodeVectorMath', {0: co, 1: (band[0] * 2.2, band[0] * 2.2, band[1] * 1.7)}, operation='MULTIPLY').outputs[0]); d = n('ShaderNodeMapRange', {0: c, 1: .60, 2: .68}).outputs[0]
        col = n.mix(n('ShaderNodeMapRange', {0: a, 1: .3, 2: .7}).outputs[0], srgb(dark), srgb(mid)); col = n.mix(n('ShaderNodeMapRange', {0: b, 1: .45, 2: .75, 4: .75}).outputs[0], col, srgb(light)); col = n.mix(n.math('MULTIPLY', d, dashes), col, srgb(dash)); li = n('ShaderNodeMapRange', {0: tex(1.0, 5, n('ShaderNodeVectorMath', {0: co, 1: (13, 13, 11)}, operation='MULTIPLY').outputs[0]), 1: .58, 2: .66, 4: lichen}).outputs[0]; col = n.mix(li, col, srgb('8d9180'))
        if moss: up = n('ShaderNodeSeparateXYZ', {0: r.outputs['Normal']}).outputs; h = n('ShaderNodeSeparateXYZ', {0: co}).outputs[2]; m = n.math('ADD', n.math('ADD', n.math('MULTIPLY', up[2], .55), n.math('MULTIPLY', up[1], .28)), n.math('ADD', n.math('MULTIPLY', n.math('SUBTRACT', b, .5), 2.6), n('ShaderNodeMapRange', {0: h, 1: 0, 2: 7, 3: .32, 4: -.12}).outputs[0])); m = n('ShaderNodeMapRange', {0: m, 1: .18, 2: .5, 4: moss}).outputs[0]; col = n.mix(m, col, n.mix(c, srgb('3c4a1c'), srgb('7c8436')))
        h = n.math('ADD', n.math('MULTIPLY', a, .7), n.math('MULTIPLY', d, .35)); return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': .45, 'Normal': n('ShaderNodeBump', {'Strength': bump, 'Distance': .02, 'Height': h}).outputs[0]})
    return W.mat(name, f)
def m_leaf(W, name, stops, thru=1.0, share=.42, tip=None, gamma=.8):
    """stops: colours over tint; light coming through is brighter and yellower."""
    def f(n):
        t = n.math('ADD', n.attr('tint', 'INSTANCER'), n.math('MULTIPLY', n.math('SUBTRACT', n.attr('pu'), .5), .3)); c = n.ramp(t, stops); c = n('ShaderNodeHueSaturation', {'Hue': .5, 'Value': n('ShaderNodeMapRange', {0: n.attr('pu'), 1: 0, 2: 1, 3: .78, 4: 1.2}).outputs[0], 'Color': c}).outputs[0]
        if tip: c = n.mix(n.math('MULTIPLY', n.attr('pa'), .45), c, srgb(tip))
        return glow(n, c, n.mix(1.0, n('ShaderNodeGamma', {0: c, 1: gamma}).outputs[0], (1.0 * thru, 1.0 * thru, .55 * thru, 1), 'MULTIPLY'), share)
    return W.mat(name, f)
def mats(W):
    calyx = W.mat('calyx', lambda n: n('ShaderNodeBsdfDiffuse', {0: n.mix(n.attr('pu'), srgb('6d2f36'), srgb('7c5a3c'))})); anther = W.mat('anther', lambda n: n('ShaderNodeBsdfDiffuse', {0: srgb('e2b45a')})); pet = m_petal(W); twig = W.mat('twig', lambda n: n('ShaderNodeBsdfDiffuse', {0: n.mix(n.attr('pu'), srgb('3a2824'), srgb('553d35'))}))
    bronze = m_leaf(W, 'bronze', [(0, '8a5a35'), (.5, '7c7038'), (1, '93492f')]); cherry = m_bark(W, 'cherrybark', '241f20', '453c3c', '7b7374', (5, 26), dash='6f5d55', dashes=.4, rough=.6, bump=.35, lichen=.4); old = m_bark(W, 'oldbark', '251c1a', '4d3f38', '7a6c62', (3.2, 9), dashes=.2, moss=.95, rough=.78, bump=.9, lichen=.45); pine = m_bark(W, 'pinebark', '33251f', '6b4a38', '93654a', (11, 7), dashes=.0, rough=.85, bump=.9); map_ = m_bark(W, 'maplebark', '4a4238', '75695a', '9a907e', (5, 9), dashes=.0, rough=.75)
    cane = W.mat('cane', lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(n('ShaderNodeMapRange', {0: n.math('PINGPONG', n('ShaderNodeSeparateXYZ', {0: n.attr('bk', out='Vector')}).outputs[2], .17), 1: 0, 2: .012}).outputs[0], srgb('c9c3a0'), n.mix(n.attr('pu'), srgb('5e7a34'), srgb('96974a'))), 'Roughness': .38}))
    needle = m_leaf(W, 'needle', [(0, '2f4a2a'), (.5, '3f5c30'), (1, '5a6e38')], thru=.8, share=.22, tip='7f8f4c'); ml = m_leaf(W, 'mapleleaf', [(0, '6c8448'), (.55, '86984f'), (.74, 'a09f5e'), (.80, '6e2a26'), (1, '83332b')], thru=.9, share=.42, gamma=.88); bl = m_leaf(W, 'bamboleaf', [(0, '6d8838'), (.5, '86994a'), (1, 'a2a556')], share=.42); al = m_leaf(W, 'azalealeaf', [(0, '3c5a26'), (.5, '4e6a2c'), (1, '667a34')], share=.25)
    af = W.mat('azaleaflower', lambda n: glow(n, n.ramp(n.attr('tint', 'INSTANCER'), [(0, 'c4409a'), (.35, 'd662ac'), (.62, 'e8a4cc'), (.75, 'f5e9e8'), (1, 'fbf5f2')]), n.ramp(n.attr('tint', 'INSTANCER'), [(0, 'b52a86'), (.35, 'cc4a9a'), (.62, 'e08cba'), (.75, 'f0dcd4'), (1, 'f6eadf')]), .42)); heart = W.plain('heart', '1f2314', .95)
    return dict(cherry=[pet, cherry, calyx, anther, bronze], twig=[pet, twig, calyx, anther, bronze], old=[pet, old, calyx, anther, bronze], pine=[pet, pine, W.plain('candle', 'b7a878'), anther, needle], maple=[pet, map_, calyx, anther, ml], bamboo=[pet, cane, calyx, anther, bl], azalea=[af, heart, heart, W.plain('stamen', 'e8b9c8'), al])

# ---------------------------------------------------------------- from pieces to objects
class Bin:
    """Collects copies of many models and makes one instancer."""
    def __init__(s, W, name): s.W, s.name, s.protos, s.key, s.rows = W, name, [], {}, []
    def proto(s, key, make):
        if key not in s.key: s.key[key] = len(s.protos); s.protos.append(make())
        return s.key[key]
    def add(s, k, p, R, sc, tint): n = len(p); s.rows.append((np.asarray(p, float).reshape(-1, 3), R, np.broadcast_to(np.asarray(sc, float), n), np.broadcast_to(k, n), np.broadcast_to(tint, n)))
    def done(s):
        if not s.rows: return None
        s.p, s.R, s.s, s.k, s.t = (np.concatenate([r[i] for r in s.rows]) for i in range(5)); s.ob = s.W.instances(s.name, s.protos, s.p, s.s, euler(s.R), s.k, s.t); return s
def solid(W, name, p, mats, bk=None, smooth=False):
    V, F, M, A, U = p; at = {'pa': ('FLOAT', 'POINT', A.astype('f4')), 'pu': ('FLOAT', 'POINT', U.astype('f4'))}
    if bk is not None: at['bk'] = ('FLOAT_VECTOR', 'POINT', np.r_[bk, np.zeros((len(V) - len(bk), 3))].astype('f4'))
    return W.mesh(name, V, F.astype('i4'), mats, smooth, proto=True, mi=M, attrs=at)
FACET = piece([(-.5, -.34, 0), (.12, -.5, .1), (.5, .3, 0), (-.2, .5, .12)], [(0, 1, 2), (0, 2, 3)], PETAL, [.45, .8, .95, .8])
def facets(rg, T, S, n, size, wide=None):
    """The bloom of a whole tree as n small faces, taken from the places where its flowers are."""
    P, N = [], []
    if T['tw'] is not None:
        tw = T['tw']; c = np.array([len(s['mid']) for s in S['spray']])[tw['pick']]; m = int(n if T['ch'] is None else n * .3); i = rg.choice(len(c), m, p=c / c.sum()); j = (rg.random(m) * c[i]).astype(int)
        for k, s in enumerate(S['spray']): w = tw['pick'][i] == k; q = i[w]; P.append(tw['p'][q] + np.einsum('nij,nj->ni', tw['R'][q], s['mid'][j[w]]) * tw['s'][q, None]); N.append(np.einsum('nij,nj->ni', tw['R'][q], s['face'][j[w]]))
    if T['ch'] is not None:
        p, R, c, k, e, pk = K.chain_static(T['ch']); m = n - sum(map(len, P)); i = rg.integers(0, len(p), m); pk = pk % len(S['strand']); sc = T['ch']['seg'] / .5
        for q, s in enumerate(S['strand']): w = i[pk[i] == q]; j = rg.integers(0, len(s['mid']), len(w)); P.append(p[w] + np.einsum('nij,nj->ni', R[w], s['mid'][j]) * sc); N.append(np.einsum('nij,nj->ni', R[w], s['face'][j]))
    P, N = np.concatenate(P), np.concatenate(N); m = len(P); return bake(FACET, frame(unit(N + rg.normal(0, .35, (m, 3))), rg.uniform(0, 6.28, m))[:, :, [1, 2, 0]], P, size * rg.uniform(.7, 1.3, m), rg.random(m))

NEAR = 3.0      # metres: closer than this a flower is more than about 16 pixels wide in the film and gets all its detail
class Forest:
    def __init__(s, W): s.W, s.M, s.T, s.S, s.chains = W, mats(W), {}, {}, []; s.stand, s.twig = Bin(W, 'stand'), Bin(W, 'twig')
    def tree(s, kind, i):
        if (kind, i) not in s.T: s.T[kind, i] = dict(cherry=K.cherry, pine=K.pine, maple=K.maple)[kind](i)
        return s.T[kind, i]
    def lib(s, kind, lod):
        """Twigs in bloom or leaf, a list of versions for each level of detail."""
        if (kind, lod) not in s.S:
            if kind in ('cherry', 'leafy', 'double', 'strand', 'veil', 'tip', 'spur'):
                fl = [flower(lod, np.random.default_rng(20 + j), size=.0178 if kind != 'double' else .021, wide=1.0 if kind != 'double' else 1.9) for j in range(5)]
                q = [strand(700 + j, lod, fl, thin=dict(strand=1.12, veil=.72, tip=.5)[kind]) for j in range(6 if lod else 3)] if kind in ('strand', 'veil', 'tip') else [spray(780 + j, lod, fl, length=.09, side=0, gap=.022, per=(5, 8)) for j in range(3)] if kind == 'spur' else [spray(800 + j, lod, fl, length=.52 + .03 * (j % 4), side=4 + j % 2, leaves=.30 if kind == 'leafy' else .02, per=(3, 5) if kind != 'double' else (4, 6)) for j in range((1 if kind == 'double' else 2, 5, 8)[lod])]      # close up, two versions of each: they are heavy, and turned every way
            elif kind == 'pine': q = [K.tuft(lod, 40 + j) for j in range(6)]
            else: q = [K.leaf_spray(lod, 60 + j) for j in range(6)]
            s.S[kind, lod] = q
        return s.S[kind, lod]
    def twigkind(s, kind, T): return kind if kind != 'cherry' else 'leafy' if T['q'].get('leafy') else 'double' if T['q'].get('double') else 'cherry'
    def baked(s, kind, i, far):
        """A whole tree in one mesh. far 0: about 60 to 200 m away, 1: farther."""
        T = s.tree(kind, i); sk = T['sk']; rg = np.random.default_rng(900 + i); w, bk = sk.wood((.011, .035)[far], (3, (7, 4)[far]), k=60, seed=i)
        if kind == 'cherry': tk = s.twigkind(kind, T); f = facets(rg, T, dict(spray=s.lib(tk, 2), strand=s.lib('strand', 2)), int((19000, 4200)[far] * (T['q']['Rc'] / 4.6) ** 2 * (1.5 if T['ch'] else 1)), (.084, .18)[far])
        else:
            tw = T['tw']; L2 = s.lib(kind, 2); keep = np.nonzero(rg.random(len(tw['p'])) < ((.26, .10) if kind == 'maple' else (.50, .22))[far])[0]; f = join([bake(q['piece'], tw['R'][keep][tw['pick'][keep] == j], tw['p'][keep][tw['pick'][keep] == j], tw['s'][keep][tw['pick'][keep] == j] * ((1.8, 2.7) if kind == 'maple' else (1.38, 2.1))[far], rg.random((tw['pick'][keep] == j).sum())) for j, q in enumerate(L2)])
        return solid(s.W, f'{kind}{i}_far{far}', join([w, f]), s.M[kind], bk)
    def wood(s, kind, i, close): w, bk = s.tree(kind, i)['sk'].wood(0 if close else .006, (3, 16) if close else (3, 9), seed=i); return solid(s.W, f'{kind}{i}_wood{int(close)}', w, s.M[kind], bk, True)
    def twigs(s, kind, pick, p, R, sc, tint, size=1.0):
        """Separate twigs, each at the detail its own distance needs."""
        d = s.W.near(p) / size; lod = np.where(d < NEAR, 0, np.where(d < 26, 1, 2)); lod = np.where(s.W.seen(p, .5), lod, 2)
        for l in np.unique(lod):
            pk = pick % len(s.lib(kind, l))
            for k in np.unique(pk[lod == l]): w = (lod == l) & (pk == k); n = s.twig.proto((kind, l, k), lambda: solid(s.W, f'{kind}_{l}_{k}', s.lib(kind, l)[k]['piece'], s.M['twig' if kind in ('cherry', 'leafy', 'double', 'spur') else kind], smooth=l == 0)); s.twig.add(n, p[w], R[w], sc[w], tint[w])
    def plant(s, kind, i, p, yaw, sc, tint, level):
        """m copies of one tree. level: 0 separate twigs, 1 baked, 2 baked for far away."""
        p = np.asarray(p, float).reshape(-1, 3); Y = yawm(yaw); m = len(p); T = s.tree(kind, i); rg = np.random.default_rng(int(abs(p[0, 0]) * 100) + i)
        if level: s.stand.add(s.stand.proto((kind, i, level), lambda: s.baked(kind, i, level - 1)), p, Y, sc, tint); return
        close = s.W.near(p).min() < 25; s.stand.add(s.stand.proto((kind, i, 'wood', close), lambda: s.wood(kind, i, close)), p, Y, sc, tint)
        for q in range(m):
            tw = T['tw']; n = len(tw['p']); s.twigs(s.twigkind(kind, T), tw['pick'], p[q] + tw['p'] @ Y[q].T * sc[q], np.einsum('ij,njk->nik', Y[q], tw['R']), tw['s'] * sc[q] ** .5, np.clip(tint[q] + rg.normal(0, .05, n), 0, 1))
            if T['ch']: s.hang(T['ch'], p[q], Y[q], sc[q], tint[q], rg)
            if kind == 'cherry' and s.W.near(p[q]).min() < 30: s.spurs(T['sk'], p[q], Y[q], sc[q], tint[q], rg, 16)
    def spurs(s, sk, at, Y, sc, tint, rg, n, rmin=.05):
        """Little bunches that flower straight from the trunk and the old limbs."""
        i = np.nonzero((sk.r > rmin) & (sk.P[:, 2] > .8))[0]; i = rg.choice(i, n); d = unit(np.cross(sk.dir[i], rg.normal(0, 1, (n, 3)))); s.twigs('spur', rg.integers(0, 3, n), at + (sk.P[i] + d * sk.r[i, None] * .95) @ Y.T * sc, np.einsum('ij,njk->nik', Y, frame(d, rg.uniform(0, 6, n))), np.full(n, 1.0), np.full(n, tint))
    def hang(s, ch, at, Y, sc, tint, rg):
        p, R, c, k, e, pk = K.chain_static(ch); P = at + p @ Y.T * sc; R = np.einsum('ij,njk->nik', Y, R); z = np.full(len(p), ch['seg'] / .5 * sc); t = np.clip(tint + rg.normal(0, .06, len(ch['p']))[c], 0, 1); n0 = sum(len(r[0]) for r in s.twig.rows)
        ids = []; kind = np.where(e, 2, (rg.random(len(ch['p'])) < .4)[c]); d = s.W.near(P); lod = np.where(d < NEAR, 0, np.where(d < 26, 1, 2)); lod = np.where(s.W.seen(P, .5), lod, 2); m = kind * 100 + lod * 10 + np.where(lod == 0, pk % 3, pk % 6)
        for q in np.unique(m): w = np.nonzero(m == q)[0]; name, l, j = ('strand', 'veil', 'tip')[q // 100], q // 10 % 10, q % 10; ids.append(w); s.twig.add(s.twig.proto((name, l, j), lambda: solid(s.W, f'{name}_{l}_{j}', s.lib(name, l)[j]['piece'], s.M['twig'], smooth=l == 0)), P[w], R[w], z[w], t[w])
        if s.W.near(P).min() < 60: s.chains.append(swing(n0, np.concatenate(ids), ch, at, Y, sc))

def lineup(W):
    """Every tree in a row at y = 0, z = 400 on a plain floor, for a look at the models."""
    F = Forest(W); V, Q = box(0, 0, 399.6, 400, 400, .4); W.mesh('floor', V, Q, [W.plain('floor', '6d7a45', .9)]); x = -60.0
    for kind, n in (('cherry', 8), ('pine', 5), ('maple', 3)):
        for i in range(n): F.plant(kind, i, [(x, 0, 400)], np.array([.4]), np.array([1.0]), np.array([(.2, .35, .1, .4, .3, .6, .25, .92)[i] if kind == 'cherry' else (.3, .5, .9)[i % 3]]), 0); F.plant(kind, i, [(x, 40, 400)], np.array([.4]), np.array([1.0]), np.array([.35]), 1); F.plant(kind, i, [(x, 80, 400)], np.array([.4]), np.array([1.0]), np.array([.35]), 2); x += 12.5
    for i in range(3):
        for lod in (0, 1, 2): F.stand.add(F.stand.proto(('bamboo', i, lod), lambda: solid(W, f'bamboo{i}{lod}', *(lambda q: (q[0], F.M['bamboo'], q[1]))(K.bamboo(i, lod)))), [(-60 + 9 * i, -20 + 0 * lod - 14 * lod, 400)], yawm(0), 1.0, .5); F.stand.add(F.stand.proto(('azalea', i, lod), lambda: solid(W, f'azalea{i}{lod}', K.azalea(i, lod, (0, .5, 1)[i]), F.M['azalea'])), [(-20 + 4 * i, -20 - 6 * lod, 400)], yawm(0), 1.0, (.2, .1, .9)[i])
    F.stand.done(); F.twig.done(); return F

# ---------------------------------------------------------------- the old weeping cherry
def old_cherry(W, F):
    hx, hy = map(float, L.HERO_TREE); g0 = float(L.height(hx, hy)); at = np.array([hx, hy, g0]); s = next(q for q in L.SHOTS if q[0] == 'picnic'); path = np.array([L.camera(f)['pos'] for f in range(s[1], s[2], 3)]) - at
    out = [(x - hx, y - hy, 2.5, 3.5) for x, y, _ in L.PICNIC] + [(*p[:2], 2.4, p[2] + 1.25) for p in path] + [(*p[:2], 8.0, p[2] + .55) for p in path[::3]]; T = K.hero(out); sk = T['sk']; d = float(W.near(at + [0, 0, 8])[0]); see = bool(W.seen([at + [0, 0, 8]], 14)[0]); live = d < 75 and see; rg = np.random.default_rng(78); tint = .54
    if not live:
        far = int(d > 330 or not see); w, bk = sk.wood((.02, .05)[far], (3, (10, 6)[far]), k=40); S = dict(spray=F.lib('cherry', 2), strand=F.lib('strand', 2)); f = facets(rg, T, S, (130000, 26000)[far], (.104, .21)[far]); f[4][:] += tint / .16      # one object, not a copy, so the colour has to sit in the mesh (see m_petal)
        W.link(ob := solid(W, 'hero_far', join([w, f]), F.M['old'], bk)); ob.location = at; return T, at
    w, bk = sk.wood(0, (4, 34), k=52, lump=.09, flare=0); W.link(o := solid(W, 'hero_wood', w, F.M['old'], bk, True)); o.location = at; w, bk = K.hero_trunk(sk); W.link(o := solid(W, 'hero_trunk', w, F.M['old'], bk, True)); o.location = at
    tw = T['tw']; F.twigs('cherry', tw['pick'], at + tw['p'], tw['R'], tw['s'], np.clip(tint + rg.normal(0, .06, len(tw['p'])), 0, 1)); F.hang(T['ch'], at, np.eye(3), 1.0, tint, rg); F.spurs(sk, at, np.eye(3), 1.0, tint, rg, 60, .09)
    prop = m_bark(W, 'prop', '5d5248', '8b7d6c', 'a89a86', (34, 2.2), dashes=0, rough=.8, bump=.5, lichen=.5); straw = m_bark(W, 'straw', '8a744a', 'b39a63', 'd0b981', (40, 5), dashes=0, rough=.9, bump=.8, lichen=0); g, bk = [], []; ro, rb = [], []      # props under the heavy limbs
    def pole(a, b, r, mats=(g, bk), n=9, sides=10): t = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * t + rg.normal(0, .012, (n, 3)); l = np.linalg.norm(b - a); p = tube(P, r * (1 - .18 * t[:, 0]), sides, WOOD, cap=True); a_ = np.arange(sides) * 2 * np.pi / sides; mats[0].append(p); mats[1].append(np.c_[np.tile(np.c_[np.cos(a_), np.sin(a_)] * r, (n, 1)) + rg.uniform(0, 9), (t * l).repeat(sides, 0)])
    def wrap(c, ax, r, turns, w=.022):
        k = turns * 14; t = np.linspace(0, turns * 2 * np.pi, k); B = frame(ax)[0]; P = c + (np.c_[t / (2 * np.pi) * w * 1.7 - turns * w * .85, np.cos(t) * r, np.sin(t) * r]) @ B.T; p = tube(P, w, 6); ro.append(p); rb.append(np.c_[np.tile(np.c_[np.cos(np.arange(6)), np.sin(np.arange(6))] * w, (k, 1)), (t * r).repeat(6)])
    for foot, head, d_, r in K.crutches(sk, out, path):
        f = foot + [0, 0, float(L.height(*(foot[:2] + at[:2]))) - g0 - .35]; side = unit(np.cross(unit(d_), [0, 0, 1.0])); pole(f, head - [0, 0, .06], .105); pole(head + side * (r + .28) - [0, 0, .10], head - side * (r + .28) - [0, 0, .10], .075, n=4); wrap(head - [0, 0, .10] + (f - head) * .02, unit(head - f), .125, 5); wrap(head + [0, 0, r * .85], unit(d_), r * 1.06, 4, .028)
    W.link(o := solid(W, 'props', join(g), [F.M['old'][0], prop], np.concatenate(bk), True)); o.location = at
    tr, tb = K.hero_trunk(sk); V = tr[0].reshape(90, 160, 3); row = int(np.argmin(np.abs(V[:, 0, 2] - 1.75))); ring = V[row]; c = ring.mean(0); q = np.linspace(0, 2 * np.pi, 241); a0 = np.unwrap(np.arctan2(ring[:, 1] - c[1], ring[:, 0] - c[0])); rr = np.linalg.norm(ring[:, :2] - c[:2], axis=1); o_ = np.argsort(a0 % (2 * np.pi)); rad = np.interp(q, (a0 % (2 * np.pi))[o_], rr[o_], period=2 * np.pi); hull = np.array([rad[np.abs((q - x + np.pi) % (2 * np.pi) - np.pi) < .55].max() for x in q]); rad = np.maximum(rad, hull * .955) + .07
    for k in range(3): ph = q * 26 + k * 2 * np.pi / 3; P = np.c_[c[0] + (rad + .055 * np.cos(ph)) * np.cos(q), c[1] + (rad + .055 * np.cos(ph)) * np.sin(q), 1.75 + .05 * np.sin(2 * q + 1) + .055 * np.sin(ph)]; p = tube(P, .062, 7); ro.append(p); rb.append(np.c_[np.tile(np.c_[np.cos(np.arange(7) * .9), np.sin(np.arange(7) * .9)] * .06, (241, 1)), (q * 1.4 * 3).repeat(7)])      # twisted straw rope round the sacred trunk
    paper = W.plain('paper', 'efe8da', .8); PV, PF = [], []
    for k in range(9):      # folded paper streamers
        a = k * 2 * np.pi / 9 + .2; j = int(a / (2 * np.pi) * 240); b = np.array([c[0] + (rad[j] + .09) * math.cos(a), c[1] + (rad[j] + .09) * math.sin(a), 1.69]); s_ = np.array([-math.sin(a), math.cos(a), 0]); o_ = np.array([math.cos(a), math.sin(a), 0]); x = 0
        for m in range(4): p0 = b + s_ * x - [0, 0, .105 * m] + o_ * .012 * (m % 2); PF.append([len(PV) + v for v in range(4)]); PV += [p0 - s_ * .045, p0 + s_ * .045, p0 + s_ * .055 - [0, 0, .125] + o_ * .02, p0 - s_ * .035 - [0, 0, .125] + o_ * .02]; x += .05 * (-1) ** m
    W.link(o := solid(W, 'rope', join(ro), [F.M['old'][0], straw], np.concatenate(rb), True)); o.location = at; o = W.mesh('streamers', np.array(PV), PF, [paper]); o.location = at; return T, at

# ---------------------------------------------------------------- where everything stands
def props():
    """Where the town part has put carts, benches, posts and jars along the outer edge of the terrace streets (world x, y)."""
    out = [np.zeros((0, 2))]
    for ob in [o for c in bpy.data.collections if c.name.startswith('town') for o in c.objects if o.type == 'MESH' and 'inst' in o.modifiers]:
        q = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', q); q = q.reshape(-1, 3); k, _ = L.terrace(q[:, 0], q[:, 1]); r, _ = L.polar(q[:, 0], q[:, 1]); t = r - L.R0 - L.RW * k; w = (k >= 0) & (t > 13.9) & (t < 15.6) & (np.abs(q[:, 2] - (L.Z0 - L.DZ * k)) < 1.2); out.append(q[w, :2].astype(float))
    return np.concatenate(out)
def crowd(W):
    """The map's tree list with kinds chosen, camera paths cleared and the floating side islands planted. Same in every shot."""
    T = L.trees(); rg = np.random.default_rng(17); st = []
    for q in range(L.RN):      # street cherries along the outer edge of every terrace
        r = L.R0 + L.RW * q + 14.9; a = -205.0 + rg.uniform(0, 8)
        while a < 25:
            X, Y = L.from_polar(r, a)
            if L.in_town(a) > .97 and min(abs(L.adiff(a, b)) * math.pi / 180 * r - w / 2 for b, w in L.STAIRS) > 3.5 and L.river(X, Y) > L.river_width(r) / 2 + 6 and L.edge(X, Y) > 16 and L.lake(X, Y) > 8 and math.hypot(X - L.TEMPLE[0], Y - L.TEMPLE[1]) > 60 and not (q == 4 and -98.5 < a < -78): st.append((X, Y, 0, rg.uniform(.50, .72), rg.uniform(0, 6.28)))
            a += math.degrees(rg.uniform(17, 38) / r)
    q = rg.uniform((-300, -235), (320, 120), (5200, 2)); q = q[L.free(q[:, 0], q[:, 1], 1.6)]; g = np.array([np.abs(L.height(q[:, 0] + a, q[:, 1] + b) - L.height(q[:, 0] - a, q[:, 1] - b)) for a, b in ((1, 0), (0, 1))]).sum(0); old = np.c_[T['x'], T['y']]; big = T['kind'] < 3; more = []      # the open meadows are filled up with more cherries
    for (X, Y), steep in zip(q, g):
        if steep > 4 or len(more) >= 230 or math.hypot(X - L.HERO_TREE[0], Y - L.HERO_TREE[1]) < 29 or (X < -205 and Y > 20): continue
        if np.min(np.hypot(old[:, 0] - X, old[:, 1] - Y) - 2.6 * big) < 2.6 or any(math.hypot(X - m[0], Y - m[1]) < 6.2 for m in more): continue
        more.append((X, Y, 0, rg.uniform(.7, 1.25), rg.uniform(0, 6.28)))
    pr = props()
    if len(pr):      # a street tree stands between the town's things, never in them
        for i, (X, Y, *q) in enumerate(st):
            r, a = L.polar(X, Y); c = [(float(min(np.hypot(pr[:, 0] - u, pr[:, 1] - v).min(), 1.45)) - .02 * abs(d), u, v) for d in np.arange(-3.5, 3.6, .25) for u, v in [L.from_polar(r, a + math.degrees(d / r))]]; _, u, v = max(c); st[i] = (float(u), float(v), *q)
    ns = len(st); st = np.array(st + more); x, y, k, s, yaw = (np.r_[T[q], st[:, i]] for i, q in enumerate(('x', 'y', 'kind', 's', 'yaw'))); k = k.astype(int); n = len(x); street = (np.arange(n) >= len(T['x'])) & (np.arange(n) < len(T['x']) + ns); lk = L.lake(x, y); e = L.edge(x, y); r, _ = L.polar(x, y); canal = L.river(x, y) < 9
    v = np.zeros(n, int); c = k == 0; v[c] = rg.choice(8, c.sum(), p=[.24, .18, .13, .06, .13, .09, .11, .06]); water = c & (lk > 2) & (lk < 9) & (rg.random(n) < .55); v[water] = 3; v[canal & c] = np.resize([0, 4, 2, 6, 0, 7, 1, 2, 0, 6, 4], (canal & c).sum()); big = c & (r < 190) & ~canal & np.isin(v, (1, 6)); v[big] = 4; v[street] = rg.choice([0, 0, 2, 4, 5], street.sum())
    grad = lambda f, x, y: np.arctan2(f(x, y + 1) - f(x, y - 1), f(x + 1, y) - f(x - 1, y)); w = v == 3; yaw[c & w] = np.where(water, grad(L.lake, x, y) + np.pi + rg.normal(0, .35, n), yaw)[c & w]
    p = k == 1; v[p] = rg.choice(3, p.sum(), p=[.4, .3, .3]); rim = p & (e < 30) & (rg.random(n) < .8); v[rim] = rg.choice([3, 4], rim.sum()); yaw[rim] = (grad(L.edge, x, y) + np.pi + rg.normal(0, .4, n))[rim]; shore = p & (lk < 10); v[shore] = 3; yaw[shore] = (grad(L.lake, x, y) + np.pi)[shore]
    m = (k > 1); v[m] = rg.integers(0, 3, m.sum()); tint = np.clip(rg.normal(.46, .17, n), .04, .74); tint = np.where(c & (v == 7), rg.uniform(.60, .84, n), np.where(c & (v == 2), rg.uniform(.02, .28, n), np.where(c & (v == 5), rg.uniform(.40, .72, n), tint))); tint = np.where(k == 1, rg.uniform(.1, .95, n), tint); tint = np.where(k == 2, np.where(rg.random(n) < .13, rg.uniform(.84, 1, n), rg.uniform(.02, .60, n)), tint); tint = np.where(k > 2, rg.random(n), tint); s = s * rg.uniform(.94, 1.06, n)
    R = np.select([k == 0, k == 1, k == 2, k == 3], [np.array([q['Rc'] for q in K.CHERRY])[v * (k == 0)], np.array([q['Rc'] for q in K.PINE])[v * (k == 1)], np.array([q['Rc'] for q in K.MAPLE])[v * (k == 2)], 2.6], 1.1) * s; H = np.select([k == 0, k == 1, k == 2, k == 3], [7.4, 9.0, 6.8, 9.5], .9) * s; z = PT.coarse(x, y)[0]
    keep = np.hypot(x - L.HERO_TREE[0], y - L.HERO_TREE[1]) > 15 + R * .8
    for q in L.SHOTS:      # step aside from the camera
        C = np.array([L.camera(f)['pos'] for f in range(q[1], q[2], 2)])
        for _ in range(4):
            D = np.hypot(x[:, None] - C[None, :, 0], y[:, None] - C[None, :, 1]); D = np.where((C[None, :, 2] < (z + H)[:, None] + 1.0) & (C[None, :, 2] > z[:, None] - 1), D, 1e9); j = D.argmin(1); dm = D[np.arange(n), j]; need = R * (1.12 if q[0] == 'picnic' else 1.02) + (1.6 if q[0] == 'picnic' else .8); bad = dm < need
            if not bad.any(): break
            u = unit(np.c_[x, y] - C[j, :2]); push = (need - dm + .1)[:, None] * u; tight = bad & canal; s = np.where(tight, s * np.clip(dm / need, .72, 1), s); R = np.where(tight, R * np.clip(dm / need, .72, 1), R); go = bad & ~canal; x, y = np.where(go, x + push[:, 0], x), np.where(go, y + push[:, 1], y); z = PT.coarse(x, y)[0]
    z = PT.land(x, y); ok = keep & ~((k == 4) & (np.hypot(x - L.HERO_TREE[0], y - L.HERO_TREE[1]) < 24)); P = [np.c_[x, y, z, k, v, s, yaw, tint, R][ok]]
    for i, (cx, cy, cz, a, b, _, what) in enumerate(L.ISLETS):      # side islands
        rows = []; tries = 0; want = dict(pagoda3=26, shrine=20, pine_torii=11, cherry=13, pines=34)[what]; lo = dict(pagoda3=.50, shrine=.52, pine_torii=.42, cherry=.0, pines=.0)[what]
        while len(rows) < want and tries < 900:
            tries += 1; f = lo + (.88 - lo) * math.sqrt(rg.random()); t = rg.uniform(0, 6.28); X, Y = cx + a * f * math.cos(t), cy + b * f * math.sin(t); kk = int(rg.choice([0, 0, 0, 1, 2, 4, 4] if what in ('pagoda3', 'shrine') else [1, 1, 1, 0, 4] if what == 'pines' else [1, 1, 4] if what == 'pine_torii' else [0, 0, 0, 4, 1])); size = rg.uniform(.75, 1.1) * (.85 if a < 25 else 1); rad = (4.4, 3.5, 3.4, 2, 1.1)[kk] * size
            if any(math.hypot(X - q[0], Y - q[1]) < (rad + q[8]) * .72 for q in rows) or (i == 0 and math.hypot(X - L.LONG_BRIDGE[1][0], Y - L.LONG_BRIDGE[1][1]) < rad + 3): continue
            vv = int(rg.choice([0, 1, 4, 5, 6, 3])) if kk == 0 else int(rg.choice([3, 4, 0, 1]) if f > .55 else rg.integers(0, 3)) if kk == 1 else int(rg.integers(0, 3)); lean = (kk == 0 and vv == 3) or (kk == 1 and vv > 2); rows.append((X, Y, islet_top(i, X, Y, cz), kk, vv, size, t + rg.normal(0, .3) if lean else rg.uniform(0, 6.28), rg.uniform(.1, .6) if kk != 0 or vv != 5 else .6, rad))
        P.append(np.array(rows))
    a = math.radians(205); P.append(np.array([(L.SHRINE_ISLET[0] + 7.6 * math.cos(a), L.SHRINE_ISLET[1] + 7.6 * math.sin(a), 9.8, 1, 3, .8, a, .5, 3.)])); P += walk(); P = np.concatenate(P); return dict(zip(('x', 'y', 'z', 'k', 'v', 's', 'yaw', 'tint', 'R'), P.T))
def walk():
    """Two cherries at the railing of the street shot: spot, kind, turn and size were searched so that the crowns pass over the camera and no wood or twig comes nearer than 1.3 m."""
    out = []
    for a, v, s, yaw, tint in ((-87.6, 3, .9, 4.451, .42), (-95.6, 7, 1.2, 3.142, .46)): x, y = L.from_polar(L.R0 + L.RW * 4 + 15.1, a); out.append((float(x), float(y), L.Z0 - L.DZ * 4, 0, v, s, yaw, tint, K.CHERRY[v]['Rc'] * s))
    return [np.array(out)]
def islet_top(i, x, y, z):
    """Ground on a side island: asks the ground that is really there, else the map."""
    import mathutils
    for ob in sorted(bpy.data.objects, key=lambda o: not o.name.endswith('_top')):
        if ob.name.startswith(('terrain_islet%d_top' % i, 'terrain_islet%d' % i)) and ob.type == 'MESH' and len(ob.data.polygons):
            hit, p, *_ = ob.ray_cast(ob.matrix_world.inverted() @ mathutils.Vector((x, y, z + 60)), (0, 0, -1))
            if hit and abs(p[2] + ob.location[2] - z) < 9: return p[2] + ob.location[2]
    return z
def sway(W, B):
    """Wind from the west: every free twig near the camera swings a little about its foot; hanging chains bend more towards their ends."""
    near = np.nonzero(W.near(B.p) < 60)[0]
    if not len(near): return
    rg = np.random.default_rng(55); x, y, z = B.p.T; f1, f2 = rg.uniform(-.7, .7, (2, len(x))); hang = np.array([any(q in p.name for q in ('strand', 'veil', 'tip')) for p in B.protos])[B.k]; amp = np.where(hang, 0, rg.uniform(.012, .030, len(x))); e0 = euler(B.R)
    def tick(fr):
        t = fr['t']; g = .6 + .4 * np.sin(.55 * t - .035 * x + .02 * y); a = amp * (g * (.55 + .8 * np.sin(1.7 * t - .22 * x + .1 * y + f1) + .35 * np.sin(3.9 * t - .4 * x + 3 * f2))); b = amp * .6 * np.sin(2.1 * t - .18 * x + 2 * f2); ax = np.c_[b, -a, .6 * b]; n = np.linalg.norm(ax, axis=1); R = rod(ax / np.maximum(n, 1e-9)[:, None], n) @ B.R; p = B.p
        for c in B.chains: p = c(t, R, p)
        W.move_instances(B.ob, p, euler(R))
    W.tick.append(tick)
def swing(row0, m, ch, at, Y, sc):
    """Forward chain for hanging twigs: returns fn(t, R, p) that overwrites rows row0.. of the twig arrays."""
    n, K_ = ch['pick'].shape; mask = np.arange(K_)[None] < ch['n'][:, None]; base = at + ch['p'] @ Y.T * sc; R0 = np.einsum('ij,nkjl->nkil', Y, ch['R']); seg = ch['seg'] * sc; ph = ch['ph']; k = np.arange(K_)[None]; x = base[:, :1]; y = base[:, 1:2]; soft = 1 - np.exp(-(k + .6) / 5.0); order = m
    def f(t, R, p):
        g = .55 + .45 * math.sin(.5 * t + .6) * 1.0; w = 1.35 * t - .16 * x + .07 * y; a = soft * (.055 * g + .050 * np.sin(w - .20 * k + .35 * np.sin(ph)[:, None]) + .018 * np.sin(2.7 * t - .3 * x - .33 * k + ph[:, None])); b = soft * .032 * np.sin(1.1 * t + .12 * y - .22 * k + ph[:, None] * .5 + 1)
        ax = np.stack([b, -a, 0 * a], -1).reshape(-1, 3); q = np.linalg.norm(ax, axis=1); S = (rod(ax / np.maximum(q, 1e-9)[:, None], q) @ R0.reshape(-1, 3, 3)).reshape(n, K_, 3, 3); J = base[:, None] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(S[..., 0] * seg, 1)], 1)[:, :-1]; p = p.copy(); R[row0:row0 + mask.sum()] = S[mask][order]; p[row0:row0 + mask.sum()] = J[mask][order]; return p
    return f

def build(W):
    keep = W.cams, W.targets
    if W.shot == 'free': W.cams, W.targets = np.repeat(W.cams, 3, 0), np.repeat(W.targets, 3, 0)      # near() and seen() look at every third camera only
    try: lineup(W) if os.environ.get('TREES_TEST') == 'lineup' else plant(W)
    finally: W.cams, W.targets = keep
def plant(W):
    t0 = time.time(); F = Forest(W); C = crowd(W); P = np.c_[C['x'], C['y'], C['z']]; k, v = C['k'].astype(int), C['v'].astype(int); mid = P + np.c_[0 * C['x'], 0 * C['x'], np.select([k < 3, k == 3], [4.5, 5], .5) * C['s']]; d = W.near(mid); see = W.seen(mid, C['R'] * 1.25 + 1); lv = np.where(see & (d < 42), 0, np.where((see & (d < 270)) | (d < 40), 1, 2)); print(f"  trees {len(P)}, live {(lv[k < 3] == 0).sum()}, baked {(lv[k < 3] == 1).sum()}, far {(lv[k < 3] == 2).sum()}", flush=True)
    for kind, name in enumerate(('cherry', 'pine', 'maple')):
        for i in range((8, 5, 3)[kind]):
            for l in (0, 1, 2):
                w = (k == kind) & (v == i) & (lv == l)
                if w.any(): F.plant(name, i, P[w], C['yaw'][w], C['s'][w], C['tint'][w], l)
    for kind, name in ((3, 'bamboo'), (4, 'azalea')):
        L_ = np.where(see & (d < (45, 22)[kind - 3]), 0, np.where(see & (d < (170, 75)[kind - 3]), 1, 2)); bl = np.where(C['tint'] < .38, 0, np.where(C['tint'] < .62, 1, 2))      # azaleas: green, some flowers, full of flowers
        for i in range(3):
            for l in (0, 1, 2):
                for b in ((0, 1, 2) if kind == 4 else (0,)):
                    w = (k == kind) & (v == i) & (L_ == l) & ((bl == b) | (kind == 3))
                    if w.any(): q = F.stand.proto((name, i, l, b), (lambda: solid(W, f'bamboo{i}{l}', *(lambda q: (q[0], F.M['bamboo'], q[1]))(K.bamboo(i, l)))) if kind == 3 else (lambda: solid(W, f'azalea{i}{l}{b}', K.azalea(i, l, (0, .35, 1)[b]), F.M['azalea']))); F.stand.add(q, P[w], yawm(C['yaw'][w]), C['s'][w], (C['tint'][w] * 7.3) % 1 if kind == 4 else C['tint'][w])
    HT, at = old_cherry(W, F); F.stand.done()
    if F.twig.done(): F.twig.chains = F.chains; sway(W, F.twig)
    print(f'  trees up in {time.time() - t0:.1f}s, twigs {0 if not F.twig.rows else len(F.twig.p)}', flush=True); c = k == 0; T = np.r_[np.c_[C['x'], C['y'], C['R'], C['s'] * 0 + 1][c], [[*L.HERO_TREE, 14.5, 1.0], [L.HERO_TREE[0] + 5, L.HERO_TREE[1] - 15, 10, .8]]]; F.W = W
    F.S.clear(); F.T.clear(); C = k = v = None; gc.collect()
    pm = [solid(W, f'petal{j}', petal(1 if j < 2 else 0, .0165, .42 + .02 * j), F.M['twig'], smooth=True) for j in range(4)]; F.solid = lambda name, p, proto=False: solid(W, name, p, F.M['twig']) if proto else free(solid(W, name, p, F.M['twig']))
    mid = mid[c]; PT.air(W, np.r_[mid, [at + [0, 0, 9]], at + np.array([[8, 0, 7], [-8, 0, 7], [0, 8, 7], [3, -11, 6]])], pm); PT.ground(W, F, T); PT.afloat(W, F, T); gc.collect(); print(f'  petals done at {time.time() - t0:.1f}s', flush=True)
def free(ob):
    """Out of the library, so that it can stand in the scene itself."""
    for c in list(ob.users_collection): c.objects.unlink(ob)
    return ob
