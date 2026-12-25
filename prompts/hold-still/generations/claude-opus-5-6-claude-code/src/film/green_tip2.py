"""still 2, second tip: the same stem and the same branches as green_tip.py, other foliage: long narrow plumes of cords that point along the twigs and droop a little, gaps between them, olive to blue-green,
brown inside, a few cones. The film uses it from 5.8 s on when green_grow.TIP2 is on (film_state, film_parts); for still 2 -> collection 'green_tip' in a file of its own.
blender -b -P src/green_tip2.py -- save=/root/work/holdstill/green/green_tip2.blend [age=still] [near=9]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, film
import green_mesh as G
from green_mesh import nrm, turn, frame, Cords, GA, kids, leaves, rot_to
import green_hero as HH
from green_hero import Hero, smooth
UP = np.array([0, 0, 1.])
YOUNG = [(0., (.085, .118, .042)), (.48, (.225, .268, .088)), (1., (.400, .420, .140))]          # green_bpy.LEAF['sequoia']


# ---------------------------------------------------------------- pieces
def plume(seed, L=.50, fine=1):
    """one spray as it hangs at the end of a twig: thin cords, all swept forward, three to four times as long as wide, the ends sinking. Base at the origin along +Z, upper side +X"""
    g = np.random.default_rng(seed + 4000); w = g.uniform(.80, 1.20)
    A = Cords([[0., 0, 0]], turn(np.array([[0., 0, 1]]), .08, g.uniform(0, 6.28, 1)), L, [[-g.uniform(.12, .34), g.normal(0, .09), 0]], .0036, .0019, .5, 1., .10)
    B = kids(A, 40, .10, .97, lambda l, s: w * .50 * l * (1 - s) ** .62 * np.minimum(1, .50 + 1.8 * s) + .025, (.66, .34), g, .22, .0023, .0016, jit=.38, flat=.30); B.b += np.array([[-.16, 0, 0]]) * g.uniform(.3, 1.6, (len(B), 1)); B.w0[:] = .45
    C = kids(B, 46, .16, .95, lambda l, s: .50 * l * (1 - s) ** .6 + .016, (.58, .34), g, .22, .0019, .0014, jit=.40); C.b += [[-.08, 0, 0]]
    D = kids(C.take(C.L > .045), 50, .20, .92, lambda l, s: .45 * l * (1 - s) ** .6 + .010, (.55, .35), g, .2, .0017, .0013, jit=.4)
    dead = g.random(len(B)) < .08; B.dead[dead] = 1.
    if not fine: return G.join([A.tubes(3, 3), B.tubes(2, 3), G.blades(C, 1, g, 1.9), leaves(B, 90, .020, .0034, .34, g, 'thin', skip=.10), leaves(C, 85, .017, .0032, .36, g, 'thin')])          # a fifth of the triangles, for the boughs further down
    s = [A.tubes(6, 4), B.tubes(4, 3), C.tubes(2, 3), D.tubes(1, 3)]
    return G.join(s + [leaves(A, 150, .011, .0022, (.25, .35), g, 'thin', skip=.45), leaves(B, 230, .0095, .0020, .30, g, 'thin', skip=.10), leaves(C, 230, .0085, .0019, .32, g, 'thin'), leaves(D, 230, .0075, .0018, .32, g, 'thin')])


def plume_bough(seed, L=1.15, n=30, gap=.13):
    """a whole branch end hung with light plumes, gaps between them. Base at the origin along +Z, upper side +X, as large as green_mesh.sequoia_bough"""
    g = np.random.default_rng(seed + 5000); A = Cords([[0., 0, 0]], [[.05, 0, 1.]], L * .8, [[.02, g.normal(0, .08), 0]], .011, .004, .5, 1, .9); B = kids(A, 13, .15, .97, lambda l, s: .62 * l * (1 - s) ** .55 * np.minimum(1, s * 2.4) + .10, (1.05, .6), g, .25, .0065, .0030, flat=.30); B.b += [[-.10, 0, 0]]; B.w0[:] = 1; B.w1[:] = .8; c = Cords.__new__(Cords)
    for k in A.__dict__: setattr(c, k, np.concatenate([getattr(A, k), getattr(B, k)]))
    w = c.L.copy(); w[0] *= .35; i = g.choice(len(c), 1200, p=w / w.sum()); t = g.uniform(.10, 1, 1200) ** .6; i[:len(c)] = np.arange(len(c)); t[:len(c)] = .97; p, d = c.at(i, t); q = []
    for j in range(len(p)):
        if len(q) < n and (not q or np.min(np.linalg.norm(p[q] - p[j], axis=1)) > gap * g.uniform(.7, 1.3)): q.append(j)
    p, d, t = p[q], d[q], t[q]; m = len(q); sd = nrm(np.cross(d, [1., 0, 0]) + 1e-6); th = np.where(t > .9, .12, g.uniform(.35, .75, m)); sg = np.where(np.arange(m) % 2, 1., -1.); e = nrm(d * np.cos(th)[:, None] + sd * (sg * np.sin(th))[:, None] + np.array([1., 0, 0]) * g.uniform(-.50, .16, m)[:, None]); X = np.array([1., 0, 0]); x = nrm(X - e * (e @ X)[:, None] + 1e-6); a = g.uniform(-.6, .6, m); y = np.cross(e, x); x, y = x * np.cos(a)[:, None] + y * np.sin(a)[:, None], -x * np.sin(a)[:, None] + y * np.cos(a)[:, None]; R = np.stack([x, y, e], -1); sc = g.uniform(.62, 1.05, m); out = [c.tubes(3, 4)]
    for j in range(m): s = G.place(plume(100 + seed * 7 + j % 7, fine=0), p[j:j + 1], R[j:j + 1], sc[j:j + 1]); s['c'][:, 0] = np.clip(s['c'][:, 0] + g.normal(0, .14), 0, 1); out.append(s)
    return G.join(out)


def frond_mat(name='green_frond_tip'):
    """tint (instance): -1 blue-green .. 1 olive; brown (instance): 0 at the tips .. 1 deep inside, duller, browner, single cords dead. No word 'leaf' in the name: still_tip.py then leaves it as it is"""
    import bpy; from green_bpy import new_mat
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); a = N('ShaderNodeAttribute', attribute_name='g'); sp = N('ShaderNodeSeparateColor', inp={0: a.outputs['Color']}); r, w, al, dd = sp.outputs[0], sp.outputs[1], sp.outputs[2], a.outputs['Alpha']
    ti = N('ShaderNodeAttribute', attribute_name='tint', attribute_type='INSTANCER').outputs['Fac']; bi = N('ShaderNodeAttribute', attribute_name='brown', attribute_type='INSTANCER').outputs['Fac']; oi = N('ShaderNodeObjectInfo').outputs['Random']; ol = N('ShaderNodeAttribute', attribute_name='olive', attribute_type='INSTANCER').outputs['Fac']; mu, ad = lambda x, y: N.math('MULTIPLY', x, y), lambda x, y: N.math('ADD', x, y)
    x = ad(ad(ad(mu(r, .42), mu(al, .34)), mu(N.math('SUBTRACT', oi, .5), .30)), .10); x = N.math('SUBTRACT', x, mu(bi, .30), clamp=True)
    blue = N.ramp(x, [(0., (.032, .042, .024)), (.48, (.220, .255, .128)), (1., (.565, .595, .310))]); oliv = N.ramp(x, [(0., (.036, .040, .015)), (.48, (.330, .318, .098)), (1., (.810, .735, .260))])
    col = N.mix(N.math('ADD', mu(ti, .50), .76, clamp=True), blue, oliv); y = N.math('ADD', ad(ad(mu(r, .55), mu(al, .22)), mu(ti, .32)), ad(mu(N.math('SUBTRACT', oi, .5), .16), .06), clamp=True); col = N.mix(ol, N.ramp(y, YOUNG), col)          # olive 0: colours of the young tree as leaf_mat('sequoia') paints it, 1: those of still 2
    col = N.mix(mu(bi, .45), col, (.150, .118, .060))
    de = N.math('MAXIMUM', dd, N.math('GREATER_THAN', mu(bi, .55), ad(r, .06))); col = N.mix(de, col, N.mix(r, (.115, .062, .034), (.27, .150, .078)))
    col = N.mix(mu(w, w), col, (.150, .082, .050))
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .55, 'Specular IOR Level': .28}); tl = N('ShaderNodeBsdfTranslucent', inp={'Color': N.mix(.35, col, (.46, .46, .17))}); f = mu(N.math('SUBTRACT', 1., N.math('MAXIMUM', w, de)), N.math('SUBTRACT', .34, mu(ol, .18)))
    mx = N('ShaderNodeMixShader', inp={0: f}); N.link(p.outputs[0], mx.inputs[1]); N.link(tl.outputs[0], mx.inputs[2]); N.link(mx.outputs[0], out.inputs[0]); m.use_backface_culling = False; return m


# ---------------------------------------------------------------- where they stand
class Hero2(Hero):
    """same branches as Hero; the side twigs and the sprays on them are others: fewer, longer, forward"""
    P = dict(step=.062, keep=.95, size=.80, side=.115, sstep=.056, skeep=.62, ssize=.74, droop=.12, sink=.55, thin=.12)          # droop at the very top, + sink more from 6 m further down

    def sprays_on(s, C, gid, a, W, g):
        L = C.L; res = []; q_ = dict(s.P); q_['size'] *= 1.30 - .30 * smooth(180., 440., a); q_['ssize'] *= 1.30 - .30 * smooth(180., 440., a);          # a young tree is fuller and has little dead wood
        old = smooth(120, 420, a); young = 1 - smooth(130, 330, a)
        def h(*k): x = np.sin(sum(np.asarray(v, float) * c for v, c in zip(k, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453; return x - np.floor(x)
        def lay(par, key, step, keep, size, ang, tint, dr):
            m = int(par.L.max() / step) + 1; x = (np.arange(m) + .3)[None] * step; k = np.arange(m)[None]; r = par.L[:, None] - x; ii, kk = np.where((r > 0) & (r < keep)); xx = x[0, kk]; rr = r[ii, kk]; p, d = par.at(ii, xx / par.L[ii]); u, v, w = h(key[ii], kk + 1), h(key[ii], kk + 1, 3.), h(key[ii], kk + 1, 9.)
            sc = size * np.clip((rr + .10) / .50, .1, 1.) ** .55 * (.62 + .66 * u) * smooth(-.004, .11, rr); sd = nrm(np.cross(d, UP) + 1e-6); sg = np.where((kk + (key[ii] * 7).astype(int)) % 2 == 0, 1., -1.)[:, None]      # left and right of the twig, some on top, few below
            th = ang * (.55 + .8 * v); q = nrm(d * np.cos(th)[:, None] + sd * sg * np.sin(th)[:, None] + UP * ((w - .42) * .62 - dr[ii] * smooth(-.15, .6, rr))[:, None]); lim = keep * np.minimum(.45 + .6 * u, 1.); ok = (w < 1 - q_['thin']) & (rr < lim); sc = sc * smooth(-.004, .20, lim - rr)
            res.append(dict(pos=p[ok], dir=q[ok], scl=sc[ok], key=(u * .001 + v)[ok], h=(u * 13.7 + v)[ok], dist=rr[ok], spin=((w * 7 % 1 - .5) * 1.5)[ok], tint=(tint[ii] + 1.0 * (v - .5))[ok]))
            e = par.at(np.arange(len(par)), np.ones(len(par))); u = h(key, 77.); res.append(dict(pos=e[0] - e[1] * .06, dir=nrm(e[1] - UP * dr[:, None] * .6), scl=size * np.clip((par.L / .42) ** .6, .02, 1.) * smooth(0., .07, par.L) * (.75 + .4 * u), key=u, h=u * 13.7 + .5, dist=0 * u, spin=(u * 40 % 1 - .5) * 1.5, tint=tint + .3 + 0 * u))
        low = q_['droop'] + q_['sink'] * smooth(.8, 7., film.height(a) - s.z[gid]); bt = (h(gid, 5., 2.) - .5) * 1.5                                    # every branch its own green
        lay(C, gid.astype(float), q_['step'], q_['keep'], q_['size'], .62, bt, low)
        step = q_['side']; m = int(L.max() / step) + 1; x = (np.arange(m) + .9) * step; r = L[:, None] - x[None]; far = 2.0 + .8 * old; ii, kk = np.where((r > .04) & (r < far)); xx = x[kk]; rr = r[ii, kk]; p, d = C.at(ii, xx / L[ii]); u, v, w = h(gid[ii], kk, 5.), h(gid[ii], kk, 6.), h(gid[ii], kk, 7.); ok = (rr < far * np.minimum(.55 + .5 * w, .995)) & (u < .92); ii, kk, rr, p, d, u, v, w = [q[ok] for q in (ii, kk, rr, p, d, u, v, w)]
        if len(ii):
            sd = nrm(np.cross(d, UP)); sg = np.where(kk % 2 == 0, 1., -1.)[:, None]; an = .88 - .30 * np.exp(-rr); q = nrm(d * np.cos(an)[:, None] + sd * sg * np.sin(an)[:, None] + UP * ((v - .42) * .8)[:, None]); l2 = np.minimum((.52 + .16 * old) * rr ** .8 * (.35 + 1.15 * u ** 1.5), 1.25 + .35 * old) * np.clip((far * np.minimum(.55 + .5 * w, .995) - rr) / (.35 + .5 * (1 - young)), .01, 1) * smooth(.03, .22, rr)
            S = Cords(p, q, l2, d * .16 + UP * (.12 - (.10 + .55 * low[ii]) * (.3 + v))[:, None], np.minimum(.0012 + .0095 * l2, .012), np.minimum(.0024, .0008 + .004 * l2), u, np.clip(l2 / .25, .1, 1), np.clip(l2 / .5, 0, 1)); W.append(S); lay(S, gid[ii] * 41. + kk, q_['sstep'], q_['skeep'], q_['ssize'], .55, bt[ii] + .5 * (w - .5), low[ii])
        q = {k: np.concatenate([p[k] for p in res]) for k in res[0]}; q['key'] = q['key'] % 1.; return q


def rot_up(d, spin):
    """+Z to d, +X to the upper side, turned by spin around d"""
    x = nrm(UP - d * (d @ UP)[:, None] + 1e-6); y = np.cross(d, x); c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]; return np.stack([x * c + y * s, -x * s + y * c, d], -1)


Z1, Z2 = 16.6, 31.          # metres above the ground: branches born below the first keep the old foliage for all their life, above the second all have the new one. The tip passes there from 5.84 to 6.7 s
olive = lambda z: smooth(16.6, 50., z)          # the colour goes along with it
def when(a, _t={}):
    """second of the film at an age of the tree (5 to 12 s)"""
    if not _t: _t['t'] = np.linspace(5., 12., 421); _t['a'] = np.array([film.age(film.year(x)) for x in _t['t']])
    return float(np.interp(a, _t['a'], _t['t']))


_hash = lambda k: (lambda x: x - np.floor(x))(np.sin(np.asarray(k, float) * 91.3458 + 7.13) * 47453.5453)


class HeroF(Hero2):
    """the tree of the film: every branch has the foliage of green_hero.Hero or of Hero2, by its height on the stem, and never changes it"""
    def fresh(s, gid): return _hash(gid) < smooth(Z1, Z2, s.z[gid])

    def sprays_on(s, C, gid, a, W, g):
        f = s.fresh(gid); res = []
        for v, F in ((~f, Hero), (f, Hero2)):
            if v.any(): q = F.sprays_on(s, C.take(v), gid[v], a, W, g); q['new'] = np.full(len(q['key']), F is Hero2); q['idn'] = (q['key'] % 1. * 7919 % 1. * 10).astype(int) % 10; res.append(q)
        H = float(film.height(a)); k = np.arange(int(max(H - 4.6, Z1) / .04), int(H / .04)); z = k * .04; r = [_hash(k * m + 3.) for m in (1.13, 2.71, 5.37, 7.77)]; f = (1 - smooth(9.2, 9.95, when(a))) * smooth(.10, .55, H - z) * (1 - smooth(3.2, 4.5, H - z)); v = (f > .02) & (r[0] < smooth(Z1, Z2, z) * 1.1)          # short sprays on the stem itself between the branches: the young tip is full, no bare dark stem
        if v.any(): k, z, f, r = k[v], z[v], f[v], [q[v] for q in r]; w = k * GA; o = np.stack([np.cos(w), np.sin(w), 0 * w], 1); n = nrm(o * (.55 + .5 * r[1])[:, None] + UP * (.75 + .3 * r[2])[:, None]); res.append(dict(pos=o * (s.girth(z, a) * .85)[:, None] + UP * z[:, None], dir=n, scl=.62 * f * (.7 + .6 * r[3]), key=r[1], h=k * 1.37 + 100., dist=0 * z + .3, spin=(r[2] - .5) * 2., tint=(r[3] - .5) * 1., new=np.ones(len(z), bool), idn=(r[0] * 997 % 10).astype(int)))
        return {k: np.concatenate([q[k] for q in res]) for k in res[0]}

    def girth(s, z, a):
        """thickness of the stem: from 7.4 to 8.95 s it goes over to film.radius, the thickness of trunk.film_build, which takes over at 9.0 s"""
        r = HH.stem_radius(z, a); w = smooth(7.4, 8.95, when(a)); return r + w * (np.maximum(film.radius(z, a), .0015) - r)

    def stem(s, a, z0=0., **k):
        q, uv = Hero.stem(s, a, z0, **k); r = np.hypot(q['v'][:, 0], q['v'][:, 1]); f = s.girth(q['v'][:, 2], a) / np.maximum(HH.stem_radius(q['v'][:, 2], a), 1e-5); q['v'][:, :2] *= np.where(r > 1e-6, np.clip(f, 1., 6.), 1.)[:, None]; return q, uv

    def close(s, i, d, near, H):
        """single plumes or whole branch ends: mixed branch by branch over ten metres of the stem, no line between them. A branch changes once, while its place is 7.5 to 18.5 m under the tip and out of the picture; above 58 to 69 m never"""
        return s.z[i] > min(H - 7.5, 69.) - 11. * _hash(i * 1.37 + 11.)

    def boughs_on(s, C, gid, nb): q = Hero.boughs_on(s, C, gid, nb); q['new'] = s.fresh(gid)[q['own']]; q['scl'] = q['scl'] * (1 - .22 * smooth(50., 68., q['pos'][:, 2])); return q


_f = None
def reach(h, a, z):
    """length of the branches around a height, evened out over 1.5 m: a soft curve, so that nothing jumps when a spray rises past the foot of the next branch"""
    i = np.arange(h.n); x = np.arange(0, float(h.z.max()) + .3, .3); l = np.interp(x, h.z, h.length(a, i)); k = np.hanning(13)[1:-1]; l = np.convolve(np.pad(l, 5, 'edge'), k / k.sum(), 'valid'); return np.interp(z, x, l)


def film_state(a, near=9.):
    """-> hero, dict(H, age, wood, spray, bough: the old foliage; plume, limb: the new one; cone). Every random number hangs on the place on the tree, not on the picture"""
    global _f
    h = _f = _f or HeroF(); st = h.state(a, near=near, cones=False); H = st['H']; cut = lambda q, m: {k: v[m] for k, v in q.items()}
    for k, n in (('spray', 'plume'), ('bough', 'limb')):
        q = st.pop(k, None)
        if q is None or not len(q['pos']): continue
        f = q['new'].astype(bool); q['olive'] = olive(q['pos'][:, 2]); st[k] = cut(q, ~f); st[n] = cut(q, f)
    q = st.get('plume')
    if q is None or not len(q['pos']): return h, st
    rr = np.hypot(q['pos'][:, 0], q['pos'][:, 1]); ln = reach(h, a, q['pos'][:, 2]); deep = np.clip(1 - rr / np.maximum(ln, .3), 0, 1); hs = lambda k: (np.floor(q['h'] * 9973.) * .61803399 * k + q['h'] * 57.31 * k) % 1.          # random numbers that stay with a spray for all its life
    q['idx'] = q['idn']; q['brown'] = np.clip(.9 * smooth(.25, .75, deep) + .35 * smooth(.2, .6, q['dist']) + .30 * (hs(1.) - .5), 0, 1) * (.30 + .70 * smooth(180., 440., a)); q['R'] = rot_up(q['dir'], q['spin'])
    size = np.minimum(smooth(.05, .20, q['dist']), 1 - smooth(.50, .60, q['dist'])) * (1 - smooth(.42, .55, deep)) * smooth(.8, 1.3, H - q['pos'][:, 2]) * smooth(70., 140., a); k = np.where((hs(2.) < .055) & (size > .02))[0]; c = 1 + (hs(3.)[k] * 3.99).astype(int); m = np.repeat(k, c); j = np.concatenate([np.arange(i) for i in c]) if len(c) else np.zeros(0, int); u = np.stack([(hs(5.)[m] * 31 + j * .377 + i * .291) % 1. for i in range(4)], 1)
    pos = q['pos'][m] + q['dir'][m] * (.04 + .16 * u[:, :1]); dr = nrm(turn(q['dir'][m], .5 + .8 * u[:, 1], 6.28 * u[:, 2]) + UP * (.25 - .9 * u[:, 1:2])); st['cone'] = dict(pos=pos, R=rot_to(dr, u[:, 3] * 6.28), scl=(.95 + .45 * u[:, 0]) * size[m], idx=(u[:, 1] * 3).astype(int), brown=(u[:, 2] < .45) * 1., tint=u[:, 3] * 2 - 1, olive=olive(pos[:, 2])); return h, st


state = film_state


def cone_mat(name='green_cones_tip'):
    """closed cones: olive while they live (up to 20 years), brown when they are dry"""
    from green_bpy import new_mat
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); a = N('ShaderNodeAttribute', attribute_name='g'); r = N('ShaderNodeSeparateColor', inp={0: a.outputs['Color']}).outputs[0]; bi = N('ShaderNodeAttribute', attribute_name='brown', attribute_type='INSTANCER').outputs['Fac']
    col = N.mix(bi, N.mix(r, (.095, .090, .038), (.200, .185, .075)), N.mix(r, (.090, .048, .028), (.230, .130, .075))); N.link(N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .7, 'Specular IOR Level': .25}).outputs[0], out.inputs[0]); return m


def wood_mat2(name='green_wood_tip2'):
    """branches: colours of green_bpy.wood_mat up to 16.6 m, lighter and redder brown from 50 m on"""
    import bpy; from green_bpy import new_mat
    if bpy.data.materials.get(name): return bpy.data.materials[name]
    m, N = new_mat(name); out = N('ShaderNodeOutputMaterial'); at = N('ShaderNodeAttribute', attribute_name='g'); gp = N('ShaderNodeTexCoord').outputs['Object']; n = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 14., 'Detail': 7, 'Roughness': .65}).outputs[0]; z = N('ShaderNodeSeparateXYZ', inp={0: gp}).outputs[2]; f = N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP', inp={0: z, 1: 16.6, 2: 50.}).outputs[0]
    col = N.mix(f, N.ramp(n, [(.30, (.060, .034, .020)), (.68, (.155, .092, .058))]), N.ramp(n, [(.30, (.105, .058, .034)), (.68, (.250, .145, .090))])); gr = N.ramp(n, [(.3, (.040, .031, .024)), (.68, (.112, .088, .068))]); col = N.mix(at.outputs['Alpha'], col, gr); w = N('ShaderNodeTexNoise', inp={0: gp, 'Scale': 60., 'Detail': 5}).outputs[0]
    p = N('ShaderNodeBsdfPrincipled', inp={'Base Color': col, 'Roughness': .85, 'Specular IOR Level': .2}); bp = N('ShaderNodeBump', inp={'Strength': .7, 'Distance': .008, 'Height': N.math('ADD', n, N.math('MULTIPLY', w, .4))}); N.link(bp.outputs[0], p.inputs['Normal']); N.link(p.outputs[0], out.inputs[0]); return m


def stem_mat2(name='tip2'):
    """bark of the young stem; with the object property grown (0..1) it goes over to the red-brown of trunk.py (mean .255 .122 .073), so that nothing changes when the trunk takes over at 9.0 s"""
    import bpy; from green_bpy import bark_mat, Nodes
    if bpy.data.materials.get('green_bark_' + name): return bpy.data.materials['green_bark_' + name]
    m = bark_mat(name, 'japanese_cedar_bark', (.95, .72, .60), 1.05, .95, shoot=True); t = m.node_tree; N = Nodes(t); p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); l = p.inputs['Base Color'].links[0]; c = l.from_socket; g = N('ShaderNodeAttribute', attribute_name='grown', attribute_type='OBJECT').outputs['Fac']
    lum = N('ShaderNodeSeparateColor', inp={0: c}).outputs[0]; k = N.math('MINIMUM', 1.45, N.math('ADD', .45, N.math('MULTIPLY', lum, 15.)))
    # furrows that run up the stem, broken and joined again: without them the grown stem looked like a smooth pole between its neighbours (7.5 to 9 s)
    ob = N('ShaderNodeTexCoord').outputs['Object']; wob = N('ShaderNodeVectorMath', operation='MULTIPLY_ADD', inp={0: N('ShaderNodeTexNoise', inp={0: ob, 'Scale': 1.3, 'Detail': 3.}).outputs[1], 1: (.16, .16, 0.), 2: ob}).outputs[0]
    fu = [N('ShaderNodeTexNoise', inp={0: N('ShaderNodeMapping', inp={0: wob, 'Scale': (q, q, z)}).outputs[0], 'Scale': 1., 'Detail': 4., 'Roughness': .6}).outputs[0] for q, z in ((7., .42), (24., 1.5))]; ri = [N.math('MINIMUM', 1., N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SUBTRACT', f, .5)), w)) for f, w in zip(fu, (9., 7.))]
    hi = N.math('ADD', N.math('MULTIPLY', ri[0], .68), N.math('MULTIPLY', ri[1], .32)); k = N.math('MULTIPLY', k, N.math('ADD', .42, N.math('MULTIPLY', hi, .86))); red = N.mix(1., (.255, .122, .073), N('ShaderNodeCombineColor', inp={i: k for i in range(3)}).outputs[0], 'MULTIPLY'); t.links.new(N.mix(g, c, red), p.inputs['Base Color'])
    bu = N('ShaderNodeBump', inp={'Strength': .9, 'Distance': .055, 'Height': N.math('MULTIPLY', hi, g)}); t.links.new(p.inputs['Normal'].links[0].from_socket, bu.inputs['Normal']); t.links.new(bu.outputs[0], p.inputs['Normal']); return m


def leaf_mat2():
    """the material of the old sprays and of the shoot at the top, for their last metres: with the attribute (or object property) olive it goes over to the colour of the new ones"""
    import bpy; from green_bpy import leaf_mat, Nodes
    m = leaf_mat('sequoia', tag='_t2')
    if 'green_t2' in m: return m
    m['green_t2'] = 1; t = m.node_tree; N = Nodes(t); rp = next(n for n in t.nodes if n.type == 'VALTORGB' and abs(n.color_ramp.elements[1].color[0] - YOUNG[1][1][0]) < 1e-4 and len(n.color_ramp.elements) == 3); to = [l.to_socket for l in rp.outputs[0].links]; ol = N('ShaderNodeAttribute', attribute_name='olive', attribute_type='INSTANCER').outputs['Fac']
    c = N.mix(ol, rp.outputs[0], N.ramp(rp.inputs[0].links[0].from_socket, [(0., (.034, .040, .018)), (.48, (.290, .295, .108)), (1., (.740, .695, .275))]))
    for q in to: t.links.new(c, q)
    return m


def film_parts():
    """hidden collections with the new pieces: plumes, branch ends, cones"""
    from green_bpy import coll, obj, mesh
    s, b, k = [coll(n, hide=True) for n in ('green_u2_plume', 'green_u2_bough', 'green_u2_cone')]
    if not s.objects:
        M, K = frond_mat(), cone_mat()
        for j in range(10): obj(f'green_plume_{j}', mesh(f'green_plume_{j}', plume(j), M), s)
        for j in range(8): obj(f'green_bough2_{j}', mesh(f'green_bough2_{j}', plume_bough(j + 1), M), b)
        for j in range(3): obj(f'green_cone2_{j}', mesh(f'green_cone2_{j}', G.sequoia_cone(j), K), k)
    return s, b, k


NONE = dict(pos=np.zeros((0, 3)), R=np.zeros((0, 3, 3)), scl=np.zeros(0), idx=np.zeros(0), tint=np.zeros(0), brown=np.zeros(0), olive=np.zeros(0))
def put(name, C, pick, q, spin=False):
    """instancer (made once, then only its points are exchanged) with the additional number olive"""
    from green_bpy import points
    q = q if q is not None and len(q['pos']) else NONE; R = rot_to(q['dir'], q['spin']) if spin and len(q['pos']) else q['R']; o = points(name, C, pick, q['pos'], G.quat(R) if len(q['pos']) else np.zeros((0, 4)), q['scl'], q['idx'], q['tint'], q['brown']); o.hide_render = o.hide_viewport = not len(q['pos']); a = o.data.attributes.new('olive', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(q['olive'], np.float32)); return o


def film_put(st, C, tag, old=None):
    """all foliage of film_state into collection C. old = (sprays, boughs) of green_tip.parts, wanted while there are old branches"""
    s, b, k = film_parts()
    if old: put(tag + 'sprays', C, old[0], st.get('spray'), spin=True); put(tag + 'boughs', C, old[1], st.get('bough'))
    put(tag + 'plumes', C, s, st.get('plume')); l = st.get('limb'); put(tag + 'limbs', C, b, None if l is None else dict(l, tint=np.clip(l['tint'] * 2, -1, 1))); put(tag + 'cones2', C, k, st.get('cone'))


def build(age, C, near=9., tag=''):
    from green_bpy import obj, mesh, bark_mat; hero, st = film_state(age, near)
    obj('green_wood' + tag, mesh('green_wood' + tag, G.join(st['wood']), wood_mat2(), True), C); q, uv = hero.stem(age, 0.); obj('green_stem' + tag, mesh('green_stem' + tag, q, bark_mat('young', 'japanese_cedar_bark', (.95, .72, .60), 1.05, .95), True, uv), C); o = obj('green_leader' + tag, mesh('green_leader' + tag, hero.leader(age), leaf_mat2()), C); o['olive'] = float(olive(st['H'])); old = [st.get(k) for k in ('spray', 'bough')]
    if any(q is not None and len(q['pos']) for q in old): import green_tip; old = green_tip.parts(1)
    else: old = None
    film_put(st, C, 'green_', old); print({k: len(v['pos']) for k, v in st.items() if isinstance(v, dict)}, 'H', st['H'], flush=True)


if __name__ == '__main__':
    from green_bpy import *
    A = argv(); age = film.age(film.year(film.STILLS['tip'])) if A.get('age', 'still') == 'still' else float(A['age'])
    for k in Hero2.P:
        if k in A: Hero2.P[k] = float(A[k])
    clean(); build(age, coll('green_tip'), float(A.get('near', 9))); f = os.path.abspath(A['save']); assert '/share' not in f and 'share_ro' not in f, 'never into the shared folder'
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f, compress=False, relative_remap=False); print('saved', f, round(os.path.getsize(f) / 1e6), 'MB')
