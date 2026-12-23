"""Ball 8,192 / breaking: the broken lid and floor glass. build_glass(...) -> {name: object}. Meshes are made with numpy, origin = centre of mass.
Before they part the pieces fill the intact disc: all crack faces go through one common bending field warp(), so both sides fit."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import geo
GAP = 5e-6                      # half the open width of a crack at rest
HOLES = {k: ([np.array(p) for p in v] if k == 'bolts' else np.array(v)) for k, v in json.load(open(os.path.join(HERE, 'machine_holes.json'))).items()}     # as machine.py cuts them
BOLT_HOLE_R = float(np.linalg.norm(HOLES['bolts'][0] - HOLES['bolts'][0].mean(0), axis=1).mean()); HUB_HOLE_R = float(np.linalg.norm(HOLES['shaft'], axis=1).mean())

# ------------------------------------------------------------------ the common bending field
def _waves(seed):
    r = np.random.default_rng(seed); out = []
    for n, lo, hi, amp, kz in [(6, .045, .090, .00034, 6.), (9, .011, .024, .00007, 60.), (9, .0035, .007, .000009, 220.)]:
        for _ in range(n):
            a, b = r.uniform(0, 2 * math.pi, 2); k = 2 * math.pi / r.uniform(lo, hi); out.append((k * math.cos(a), k * math.sin(a), r.normal(0, kz), r.uniform(0, 6.3), amp * math.cos(b), amp * math.sin(b)))
    return np.array(out)
WAVES = dict(L=_waves(5), F=_waves(8))
def machined_distance(kind, x, y):
    """distance to the nearest edge that was cut before the break (rim, port, bolt holes, slots)"""
    r = np.hypot(x, y)
    if kind == 'L':
        p = geo.pol(geo.PORT_RC, geo.PORT_PHI); d = np.minimum(geo.LID_R - r, np.hypot(x - p[0], y - p[1]) - geo.PORT_R); t = np.mod(np.arctan2(y, x) - geo.THETA_GATE, math.pi / 6) - math.pi / 12
        return np.minimum(d, np.hypot(r * np.cos(t) - geo.BOLT_CIRCLE, r * np.sin(t)) - BOLT_HOLE_R)
    d = np.minimum(geo.FLOOR_R - r, r - HUB_HOLE_R); p = np.stack([np.ravel(x), np.ravel(y)], 1); d = np.array(d, float).ravel()
    for h in (HOLES['lip'], HOLES['gate']):
        near = np.nonzero(((p > h.min(0) - .008) & (p < h.max(0) + .008)).all(1))[0]
        for k in range(0, len(near), 20000): n = near[k:k + 20000]; d[n] = np.minimum(d[n], -_inside(h, p[n]))
    return d.reshape(np.shape(x))
def warp(kind, p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; W = WAVES[kind]; w = np.clip(machined_distance(kind, x, y) / .006, 0, 1); w = w * w * (3 - 2 * w); out = p.copy()
    for kx, ky, kz, ph, ax, ay in W:
        s = np.sin(kx * x + ky * y + kz * z + ph) * w; out[..., 0] += ax * s; out[..., 1] += ay * s
    return out

# ------------------------------------------------------------------ one piece
Q = np.array([0, .10, .28, .55, .80, 1.])
def _runs(kind, P):
    """outline -> list of (points, machined?) between real corners"""
    n = len(P); mid = (P + np.roll(P, -1, 0)) / 2; d0, d1 = machined_distance(kind, *P.T), machined_distance(kind, *mid.T)
    mach = (np.abs(d0) < 3e-5) & (np.abs(np.roll(d0, -1)) < 3e-5) & (np.abs(d1) < 3e-5); t = np.roll(P, -1, 0) - P; t /= np.linalg.norm(t, axis=1)[:, None]
    turn = np.abs(np.arctan2(np.roll(t, 1, 0)[:, 0] * t[:, 1] - np.roll(t, 1, 0)[:, 1] * t[:, 0], (np.roll(t, 1, 0) * t).sum(1))); corner = (turn > math.radians(12)) | (mach != np.roll(mach, 1))
    c = np.nonzero(corner)[0]; out = []
    for a, b in zip(c, np.roll(c, -1)):
        if b <= a: b += n
        out.append((P[np.arange(a, b + 1) % n], bool(mach[a])))
    return out
def _at(P, s):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return np.stack([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], 1)
def _smooth_noise(rng, u, cell):
    k = int(u.max() / cell) + 3; v = rng.random(k); x = u / cell; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return v[i] * (1 - f) + v[i + 1] * f

def glass_piece(o, step, seed, chips=1., mid_rows=4):
    """-> verts (n,3) drum-local, quads (m,4), quad material, caps (two index lists), sharp edges (k,2), attribute ck (n,3)"""
    rng = np.random.default_rng(seed); kind = o['name'][0]; P = np.array(o['outer'])
    if .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0: P = P[::-1]
    P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 2e-6]; z0, z1 = o['z0'], o['z1']; T = z1 - z0
    x, y = P.T; per = np.linalg.norm(P - np.roll(P, 1, 0), axis=1).sum(); ar = .5 * abs(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)); wide = 2 * ar / per
    O = np.array(geo.pol(.12, 0) if kind == 'L' else (0, 0)); C = []; N = []; U = []; M = []; B = [[], []]; I = [[], []]; S = [[], []]; ends = []; rnd = rng.random()
    for R, mach in _runs(kind, P):
        L = np.linalg.norm(np.diff(R, axis=0), axis=1).sum(); ch = min(.00025 if mach else .00006, L * .2); n = max(1, int(math.ceil((L - 2 * ch) / (.0009 if mach else step)))); u = np.linspace(ch, L - ch, n + 1); ck = [[], []]
        if not mach and L > .003:
            for k in (0, 1):
                for _ in range(rng.poisson(chips * L / .011)):
                    a = min(.00035 * math.exp(rng.normal(.35, .65)), .0026, L / 4.5, wide * .22)
                    if a < .00022: continue
                    uc = rng.uniform(a * 1.1, L - a * 1.1); ck[k].append((uc, a, a * rng.uniform(.55, 1.15), a * rng.uniform(.18, .45))); u = np.r_[u, uc + a * np.array([-1, -.93, -.75, -.45, 0, .45, .75, .93, 1])]
            u = np.unique(np.clip(u, ch, L - ch)); u = u[np.r_[True, np.diff(u) > 2.5e-5]]
        p = _at(R, u); g = _at(R, np.minimum(u + 2e-5, L)) - _at(R, np.maximum(u - 2e-5, 0)); g /= np.linalg.norm(g, axis=1)[:, None]; ends.append((len(U) and sum(map(len, U)), len(u))); C.append(p); N.append(np.stack([g[:, 1], -g[:, 0]], 1))
        away = np.linalg.norm(R[-1] - O) > np.linalg.norm(R[0] - O); U.append(u if away else L - u); M.append(np.full(len(u), mach))
        for k in (0, 1):
            if mach: b = np.full(len(u), .0005 if L > .02 else .0003); i = b.copy(); s = np.zeros(len(u))
            else:
                b = .00003 + .00011 * _smooth_noise(rng, u, .0011)**2 + .00003 * rng.random(len(u)); i = b * .8; s = np.zeros(len(u))
                for uc, a, d, e in ck[k]:
                    t = np.clip(1 - ((u - uc) / a)**2, 0, 1)**.5; hit = d * t > b; b = np.where(hit, d * t, b); i = np.where(hit, np.maximum(i, e * t), i); s = np.where(hit, 1., s)
            B[k].append(b); I[k].append(i); S[k].append(s)
    C, N, U, M = map(np.concatenate, (C, N, U, M)); B, I, S = ([np.concatenate(k) for k in q] for q in (B, I, S)); n = len(C); rows = []
    prof = lambda k, q: I[k] * ((1 - S[k]) * (1 - q) + S[k] * np.sqrt(np.maximum(0, 1 - q * q)))
    for q in Q: rows.append((z1 - B[1] * q, prof(1, q)))
    za, zb = z1 - B[1], z0 + B[0]
    for f in np.arange(1, mid_rows + 1) / (mid_rows + 1): rows.append((za + (zb - za) * f, 0))
    for q in Q[::-1]: rows.append((z0 + B[0] * q, prof(0, q)))
    m = len(rows); V = np.empty((m, n, 3)); g = np.where(M, 0, GAP)
    for r, (z, i) in enumerate(rows): V[r, :, :2] = C - N * (g + i)[:, None]; V[r, :, 2] = z
    V = warp(kind, V.reshape(-1, 3)); ck = np.stack([np.tile(U, m), (V[:, 2] - z0) / T, np.full(m * n, rnd)], 1); idx = np.arange(m * n).reshape(m, n); nx = np.roll(idx, -1, 1)
    quads = np.stack([idx[:-1], idx[1:], nx[1:], nx[:-1]], -1).reshape(-1, 4); qm = np.tile(np.where(M & np.roll(M, -1), 2, 1), m - 1); k = len(Q); sharp = [np.stack([idx[r], nx[r]], 1) for r in (0, k - 1, m - k, m - 1)]
    for a, c in ends:
        for j in (a, a + c - 1): sharp.append(np.stack([idx[:-1, j], idx[1:, j]], 1))
    return V, quads, qm, [idx[0], idx[-1][::-1]], np.concatenate(sharp), ck

def _inside(P, p):
    """signed distance: > 0 inside the outline P"""
    a, b = P, np.roll(P, -1, 0); d = b - a; t = np.clip(((p[:, None] - a) * d).sum(-1) / (d * d).sum(-1), 0, 1); m = np.sqrt(((p[:, None] - a - t[..., None] * d) ** 2).sum(-1)).min(1)
    c = (a[:, 1] > p[:, 1, None]) != (b[:, 1] > p[:, 1, None]); x = a[:, 0] + (p[:, 1, None] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1]) * d[:, 0]; return np.where((c & (p[:, 0, None] < x)).sum(1) % 2 == 1, m, -m)
def inner_cracks(o, seed, count=2):
    """cracks that started at an edge and stopped inside the glass: paper-thin closed gaps, normals point into the gap"""
    rng = np.random.default_rng(seed); kind = o['name'][0]; P = np.array(o['outer']); z0, z1 = o['z0'], o['z1']; T = z1 - z0; out = []; runs = [r for r in _runs(kind, P if .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]) if not r[1] and np.linalg.norm(r[0][-1] - r[0][0]) > .018]
    for _ in range(80):
        if len(out) >= count or not runs: break
        R = runs[rng.integers(len(runs))][0]; f = rng.uniform(.2, .8); p = R[0] + (R[-1] - R[0]) * f; t = (R[-1] - R[0]) / np.linalg.norm(R[-1] - R[0]); a = rng.uniform(math.radians(35), math.radians(145)); d = np.array([t[0] * math.cos(a) - t[1] * math.sin(a), t[0] * math.sin(a) + t[1] * math.cos(a)]); n = np.array([-d[1], d[0]]); L = rng.uniform(.011, .030)
        na, nb = 40, 18; A, B = np.meshgrid(np.linspace(0, 1, na), np.linspace(0, 1, nb), indexing='ij'); front = L * (1 - .55 * np.abs(2 * B - 1 + rng.uniform(-.4, .4)) ** 2.2) * (1 + .05 * np.sin(B * 17 + f * 9)); s = .0005 + A * front; bend = rng.uniform(-1, 1) * 9. * s ** 2 + .0004 * np.sin(s * 420 + B * 2.5) + rng.uniform(-.0022, .0022) * (B - .5) * 2 * (s / L) + rng.uniform(-.0012, .0012) * (B - .5)
        c = p + s[..., None] * d + bend[..., None] * n; z = z0 + .0005 + B * (T - .001); h = (4 * B * (1 - B)) ** .5 * (1 - A ** 3) * np.minimum(1, A * 8) * 6e-6
        if _inside(P, c[9:].reshape(-1, 2)).min() < .0012 or any(np.linalg.norm(c.reshape(-1, 2)[:, None] - q[0][:na * nb:7, :2][None], axis=-1).min() < .004 for q in out): continue
        V = np.concatenate([np.dstack([c + n * k * h[..., None], z]).reshape(-1, 3) for k in (1, -1)]); i = np.arange(na * nb).reshape(na, nb); m = na * nb; q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); a = np.r_[i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]; b = np.roll(a, -1)
        ck = np.stack([s.ravel(), B.ravel(), np.full(m, rng.random())], 1); mp = np.r_[np.arange(m), np.arange(m)]; inn = np.ones(m, bool); inn[a] = False; mp[m:][inn] = m + np.arange(inn.sum()); F = np.concatenate([q, mp[q[:, ::-1] + m]])        # both sides share the border points (the gap closes there), border sharp so that each side keeps its own normals
        if np.cross(V[q[300, 1]] - V[q[300, 0]], V[q[300, 3]] - V[q[300, 0]])[:2] @ n > 0: F = F[:, ::-1]                       # the +n side of the gap must look back into the gap
        out.append((warp(kind, np.concatenate([V[:m], V[m:][inn]])), F, np.r_[ck, ck[inn]], np.stack([a, b], 1)))
    return out

# ------------------------------------------------------------------ Blender side
def to_mesh(name, V, quads, qm, caps, sharp, ck, com, mats):
    import bpy
    me = bpy.data.meshes.new(name); nq = len(quads); loops = np.concatenate([quads.ravel()] + list(caps)); sizes = np.r_[np.full(nq, 4), [len(c) for c in caps]]; start = np.r_[0, np.cumsum(sizes)[:-1]]
    me.vertices.add(len(V)); me.vertices.foreach_set('co', (V - np.asarray(com)).astype(np.float32).ravel()); me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32)); me.polygons.add(len(sizes)); me.polygons.foreach_set('loop_start', start.astype(np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set('material_index', np.r_[qm, np.zeros(len(caps))].astype(np.int32)); me.polygons.foreach_set('use_smooth', np.r_[np.ones(nq, bool), np.zeros(len(caps), bool)])
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = np.sort(e.reshape(-1, 2), 1).astype(np.int64); s = np.sort(sharp, 1).astype(np.int64); k = len(V); me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE').data.foreach_set('value', np.isin(e[:, 0] * k + e[:, 1], s[:, 0] * k + s[:, 1]))
    me.attributes.new('ck', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', ck.astype(np.float32).ravel())
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel())
    for x in mats: me.materials.append(x)
    me.update(); return me

def glass_material(name, crack=True):
    """fracture faces: clear, colour of the machine's glass, bump from the attribute ck (metres along the edge, height 0..1, piece number)"""
    from nodes import NT
    import materials as MT
    t = NT(name); lp = lambda k: t.t.nodes[LP].outputs[k]; q = t.t.nodes.new('ShaderNodeLightPath'); LP = q.name; bf = t.n('NewGeometry', 6); L = lp('Ray Length')
    ab = [t.m2('EXPONENT', t.mul(L, -s)) for s in MT.ABSORB]; col = t.mix(bf, (1, 1, 1), t.n('CombineColor', Red=ab[0], Green=ab[1], Blue=ab[2])); ck = t.n('Attribute', 1, dict(attribute_name='ck'))
    s = t.t.nodes.new('ShaderNodeSeparateXYZ'); t.put(s.inputs[0], ck); u, z, r = s.outputs; mm = t.mul(u, 1000.); zc = t.sub(z, t.add(.25, t.mul(r, .5))); sh = t.mul(r, 91.)
    # Wallner lines: ripples bent like bows, spacing 0.7 to 2 mm, steep on one side; they come and go along the edge
    n1 = t.noise(t.vec(t.mul(mm, .10), t.mul(z, .8), sh), 1., 2.); ph = t.add(t.add(mm, t.mul(t.mul(zc, zc), 9.)), t.mul(n1, 7.)); saw = lambda k, o: (lambda f: t.mul(t.pw(f, 2.2), t.step(f, 1., .82)))(t.m2('FRACT', t.add(t.mul(ph, k), o)))
    wave = t.add(t.mul(saw(.62, 0.), t.step(n1, .36, .56)), t.mul(saw(1.37, .3), t.mul(t.step(n1, .60, .42), .55)))
    # hackle: fine steps that fan out near one face
    hk = t.noise(t.vec(t.mul(mm, .22), t.mul(z, 42.), sh), 1., 2., .6); side = t.m2('ABSOLUTE', t.sub(z, t.step(r, .45, .55))); hm = t.mul(t.step(side, .46, .04), t.step(t.noise(t.vec(t.mul(mm, .06), sh, 3.), 1., 1.), .40, .58))
    und = t.noise(t.vec(t.mul(mm, .35), t.mul(z, 3.), sh), 1., 1.); nor = t.bump(t.add(t.add(t.mul(wave, WAVE), t.mul(t.mul(hk, hm), 8e-5)), t.mul(und, 9e-5)))
    g = t.n('BsdfGlass', Color=col, Roughness=0., IOR=1.52, Normal=nor); f = t.n('LayerWeight', 1, Blend=.5); tr = t.n('BsdfTransparent', Color=t.mix(t.pw(f, 4.), (.80, .87, .84), (.40, .56, .48)))
    return t.done(t.smix(t.m2('MAXIMUM', lp('Is Shadow Ray'), lp('Is Diffuse Ray')), g, tr))
WAVE = 3e-5
def ground_glass():
    """the machine's glass with rim = 1 everywhere: ground narrow sides and hole walls"""
    import materials as MT
    m = MT.glass().copy(); m.name = 'BRK glass ground'; t = m.node_tree
    for n in [n for n in t.nodes if n.bl_idname == 'ShaderNodeAttribute' and n.attribute_name == 'rim']:
        v = t.nodes.new('ShaderNodeValue'); v.outputs[0].default_value = 1.
        for l in list(t.links):
            if l.from_node == n: t.links.new(v.outputs[0], l.to_socket)
        t.nodes.remove(n)
    return m
def glass_materials():
    """[faces, fracture faces, ground sides]. The faces ARE the machine's glass, so nothing changes at the moment it breaks"""
    import materials as MT
    return [MT.glass(), glass_material('BRK glass crack'), ground_glass()]

def build_glass(col, shapes, mats=None, lid_step=.0006, floor_step=.0009, only=None):
    import bpy
    com = {p['name']: p['com'] for p in shapes['pieces']}; mats = mats or glass_materials(); out = {}
    vol = {p['name']: p['volume'] for p in shapes['pieces'] if p['name'][:2] == 'L_'}; big = sorted(vol, key=vol.get)[-14:]
    for i, o in enumerate(json.load(open(os.path.join(HERE, 'outlines.json')))):
        n = o['name']
        if only is not None and n not in only: continue
        V, q, qm, caps, sh, ck = glass_piece(o, lid_step if n[0] == 'L' else floor_step, 1000 + i, 1. if n[0] == 'L' else .6)
        if n in big:
            for v, f, c, e in inner_cracks(o, 3000 + i, 1 + i % 2): q = np.concatenate([q, f + len(V)]); sh = np.concatenate([sh, e + len(V)]); qm = np.r_[qm, np.ones(len(f), int)]; V = np.concatenate([V, v]); ck = np.concatenate([ck, c])
        me = to_mesh(n, V, q, qm, caps, sh, ck, com[n], mats); ob = bpy.data.objects.new(n, me); ob.location = np.array(com[n]) + [0, 0, geo.Z0]; ob.rotation_mode = 'QUATERNION'; col.objects.link(ob); out[n] = ob
    return out
def build_crumbs(col, mats, n=12):
    """GC_00 .. GC_11: glass crumbs, longest side 1 mm at scale 1; use scale 1 to 4"""
    import bpy, bmesh
    out = {}
    for i in range(n):
        r = np.random.default_rng(70 + i); k = r.integers(9, 15); p = r.normal(size=(k, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p *= r.uniform(.7, 1, (k, 1)) * np.array([1, r.uniform(.45, .9), r.uniform(.25, .7)]); bm = bmesh.new()
        for v in p: bm.verts.new(v)
        res = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.dissolve_limit(bm, angle_limit=.12, verts=bm.verts, edges=bm.edges); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.025, segments=1, affect='EDGES', clamp_overlap=True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        v = np.array([x.co for x in bm.verts]); s = .001 / np.ptp(v, axis=0).max(); c = v.mean(0)
        for x in bm.verts: x.co = (np.array(x.co) - c) * s
        me = bpy.data.meshes.new('GC_%02d' % i); bm.to_mesh(me); bm.free(); a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3); me.attributes.new('ck', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([a[:, 0], a[:, 1] * 400 + .5, np.full(len(a), i / n)], 1).astype(np.float32).ravel()); me.materials.append(mats[1])
        ob = bpy.data.objects.new('GC_%02d' % i, me); ob.rotation_mode = 'QUATERNION'; col.objects.link(ob); out[ob.name] = ob
    return out
def mesh_volume(V, quads, caps):
    f = lambda a, b, c: np.einsum('ij,ij->', V[a], np.cross(V[b], V[c])) / 6
    v = f(quads[:, 0], quads[:, 1], quads[:, 2]) + f(quads[:, 0], quads[:, 2], quads[:, 3])
    for c in caps: v += f(np.full(len(c) - 2, c[0]), c[1:-1], c[2:])
    return v
if __name__ == '__main__':
    S = {p['name']: p for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']}; tot = dict(L=[0, 0, 0], F=[0, 0, 0]); worst = 0
    for i, o in enumerate(json.load(open(os.path.join(HERE, 'outlines.json')))):
        V, q, qm, caps, sh, ck = glass_piece(o, .0006 if o['name'][0] == 'L' else .0009, 1000 + i, 1. if o['name'][0] == 'L' else .6); v = mesh_volume(V - V.mean(0), q, caps); t = tot[o['name'][0]]; t[0] += v; t[1] += S[o['name']]['volume']; t[2] += len(V); worst = max(worst, abs(v / S[o['name']]['volume'] - 1)); assert v > 0, o['name']
    for k, t in tot.items(): print(k, 'mesh volume %.3f of %.3f cm3 (%.2f %%), points %d' % (t[0] * 1e6, t[1] * 1e6, 100 * (t[0] / t[1] - 1), t[2]))
    O = {o['name']: o for o in json.load(open(os.path.join(HERE, 'outlines.json')))}; big = sorted((n for n in S if n[:2] == 'L_'), key=lambda n: S[n]['volume'])[-14:]; print('inner cracks', {n: len(inner_cracks(O[n], 3000 + list(O).index(n), 1 + list(O).index(n) % 2)) for n in big})
    print('largest difference of one piece %.1f %%' % (100 * worst))
