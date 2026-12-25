"""near.py: the real neuron around the twig, in the film frame G. near.build(st, radius_um, model=True): branches, bumps and fibres within that distance of the spot.
   The piece of twig where the detailed model sits (|x| < HALF) is left out. radius_um None: the whole neuron with neighbours."""
import numpy as np, bpy, path, look
from mathutils import Matrix
N = '/root/work/insideyou/neuron'; HALF = 21.0
def bumps(st, at, dr, size, mat, name='bumps'):
    from mathutils import Vector
    src = bpy.data.collections.new(name + '_kinds')
    with bpy.data.libraries.load(f'{N}/neuron.blend', link=False) as (a, b): b.meshes = [m for m in a.meshes if m.startswith('spine') and m[5:].isdigit()]
    kinds = [bpy.data.objects.new(m.name, m) for m in b.meshes]; [k.data.materials.clear() or k.data.materials.append(mat) for k in kinds]; [bpy.context.scene.collection.objects.link(k) for k in kinds]
    z = np.array([0, 0, 1.]); c = np.cross(np.tile(z, (len(dr), 1)), dr); w = 1 + dr @ z; q = np.c_[c, w]; q /= np.linalg.norm(q, axis=1)[:, None] + 1e-12; a = np.random.default_rng(4).uniform(0, 2 * np.pi, len(q)); s, co = np.sin(a / 2), np.cos(a / 2)
    turn = np.stack([q[:, 0] * co + q[:, 1] * s, q[:, 1] * co - q[:, 0] * s, q[:, 2] * co + q[:, 3] * s, q[:, 3] * co - q[:, 2] * s], 1)
    pick = np.random.default_rng(6).integers(0, len(kinds), len(at)); return [st.crowd(f'{name}{i}', np.c_[at, turn, size * 10][pick == i], k) for i, k in enumerate(kinds)]
def rot(v): c, s = np.cos(path.TURN), np.sin(path.TURN); v = np.asarray(v, float); return np.stack([c * v[..., 0] + s * v[..., 1], -s * v[..., 0] + c * v[..., 1], v[..., 2]], -1)
def tube(p, r, sides=9):
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t, [0.05, .02, 1]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(t, a); g = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = (p[:, None] + r[:, None, None] * (np.cos(g)[None, :, None] * a[:, None] + np.sin(g)[None, :, None] * b[:, None])).reshape(-1, 3); i = np.arange(len(p) - 1)[:, None] * sides; j = np.arange(sides)[None]; return v, np.stack([i + j, i + (j + 1) % sides, i + sides + (j + 1) % sides, i + sides + j], -1).reshape(-1, 4)
def tubes(st, name, lines, mat):
    V, F, o = [], [], 0
    for p, r in lines: v, f = tube(p, r); V.append(v); F.append(f + o); o += len(v)
    if V: return st.mesh(name, np.concatenate(V), np.concatenate(F), mat)
def build(st, radius=None):
    d = np.load(f'{N}/surface2.npz'); k = np.load(f'{N}/skeleton.npz'); F = np.load(f'{N}/fibres.npz'); C = path.SPOT; R = radius or 1e9
    skin = st.tissue('near_branch', 'ivory', 'neuron.neuron', scatter=7, rough=.42, wet=.55, bump=.3, grain=.09); head = st.tissue('near_bump', 'bone', 'neuron.spine', scatter=3.3, rough=.45, wet=.5, bump=0, grain=.2)
    n, l = skin.node_tree.nodes, skin.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); c = next(x for x in n if x.type == 'TEX_COORD'); z = n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = .55; z.inputs['Detail'].default_value = 5; b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .85; b.inputs['Distance'].default_value = .55
    l.new(c.outputs['Object'], z.inputs['Vector']); l.new(z.outputs['Fac'], b.inputs['Height']); l.new(p.inputs['Normal'].links[0].from_socket, b.inputs['Normal']); l.new(b.outputs['Normal'], p.inputs['Normal'])      # fine skin, as uneven as the detailed model it joins
    for m, a in ((head, 'neuron.neuron'),):                              # near the spot the bumps take the colour of the detailed model, far away their own
        n, l = m.node_tree.nodes, m.node_tree.links; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); g = n.new('ShaderNodeNewGeometry'); ln = n.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 60; r.inputs['From Max'].default_value = 420; r.interpolation_type = 'SMOOTHERSTEP'
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*st.PAL['spine.neuron_membrane'], 1); l.new(g.outputs['Position'], ln.inputs[0]); l.new(ln.outputs['Value'], r.inputs['Value']); l.new(r.outputs['Result'], x.inputs[0]); l.new(p.inputs['Base Color'].links[0].from_socket, x.inputs[7]); l.new(x.outputs[2], p.inputs['Base Color'])
    v = d['v']; f = d['f']; use = np.linalg.norm(v - C, axis=1) < R; G = path.g(v).astype('f4'); hole = (np.abs(G[:, 0]) < HALF) & (np.hypot(G[:, 1], G[:, 2]) < 12); f = f[use[f].all(1) & ~hole[f].any(1)]; u, i = np.unique(f, return_inverse=True); cell = st.mesh('near_branches', G[u], i.reshape(-1, 3), skin)
    at = d['spine_at']; j = np.linalg.norm(at - C, axis=1) < R; pa, pd, ps = path.g(at[j]), rot(d['spine_dir'][j]), d['spine_scale'][j]; rg = np.random.default_rng(12); K = path.g(k['pos']); par = k['par']; i0 = int(np.argmin(np.linalg.norm(K, axis=1))); q0 = [i0]
    while par[q0[-1]] > 0 and np.linalg.norm(K[q0[-1]]) < 130: q0.append(par[q0[-1]])
    q0 = K[q0]; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q0, axis=0), axis=1))]; e = []                     # the stretch in front of the lens had few bumps, most of them behind: more, as dense as on the detailed piece
    for x in np.arange(21.6, 118, .62):
        c = np.array([np.interp(x, ln, q0[:, m]) for m in range(3)]); w = rg.uniform(np.pi * .93, np.pi * 1.97) if x < 70 else rg.uniform(0, 2 * np.pi); u = np.array([rg.normal(0, .22), np.cos(w), np.sin(w)]); u /= np.linalg.norm(u); at_ = c + u * 4.4
        if np.linalg.norm(pa - at_, axis=1).min() > 1.6 and (not e or np.linalg.norm(np.array(e)[:, :3] - at_, axis=1).min() > 1.6): e.append((*at_, *u))
    e = np.array(e); pa = np.r_[pa, e[:, :3]]; pd = np.r_[pd, e[:, 3:]]; ps = np.r_[ps, rg.uniform(.7, 1.25, len(e))]; print('bumps added on the twig in front:', len(e)); spots = bumps(st, pa, pd, ps, head)
    basket = st.tissue('near_basket', 'grey', 'neuron.basket', scatter=5, rough=.42, wet=.5, bump=0, grain=.15); climb = st.tissue('near_climbing', 'rose', 'neuron.climbing', scatter=6, rough=.4, wet=.55, bump=.1, grain=.15); par = st.tissue('near_parallel', 'grey', 'neuron.parallel', scatter=4, rough=.5, wet=.3, bump=0, grain=.1); sets = {0: [], 1: []}
    for i in range(len(F['cut']) - 1):
        p, r = F['p'][F['cut'][i]:F['cut'][i + 1]].astype(float), F['r'][F['cut'][i]:F['cut'][i + 1]].astype(float)
        if np.linalg.norm(p - C, axis=1).min() < R: sets[int(r.min() >= .25)].append((path.g(p), r * 10))
    tubes(st, 'near_basket', sets[0], basket); tubes(st, 'near_climbing', sets[1], climb); lines = []
    for i, p in enumerate(F['par']):
        p = p.astype(float); r = .10 + .22 * np.clip(np.sin(p[:, 1] * 1.21 + i) - .62, 0, 1) / .38; w = np.linalg.norm(p - C, axis=1) < R
        if w.sum() > 3: lines.append((path.g(p[w]), r[w] * 10))
    tubes(st, 'near_parallel', lines, par)
    if radius is None:
        ax, dist = k['axon'].astype(float), k['axon_d'].astype(float); my = st.tissue('near_myelin', 'bone', 'neuron.myelin', scatter=6, rough=.35, wet=.6, bump=.2, grain=.08); s0 = 42.0; L = []
        while s0 < dist[-1] - 5: e1 = min(s0 + 88, dist[-1]); s = np.linspace(s0, e1, 160); e = np.minimum(s - s0, e1 - s); L.append((path.g(np.stack([np.interp(s, dist, ax[:, c]) for c in range(3)], 1)), 10 * (.66 + .62 * np.clip(e / 2.6, 0, 1) ** .5))); s0 = e1 + 1.6
        tubes(st, 'near_myelin', L, my)
    return dict(cell=cell, bumps=spots)
