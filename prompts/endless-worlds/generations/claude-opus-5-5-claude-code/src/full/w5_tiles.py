"""World 5 helper: flat patterns -> real glazed tiles with grooves, rounded edges and small tilts; the water channels; the plaza."""
from w5_mats import *
from w1_geo import Geo, grid, to_mesh, tube, cbox, lathe, ball, box, rotz
COLS = {k: srgb(v) for k, v in PAL.items()}
def split_long(P, L=.035):
    out = []
    for a, b in zip(P, nxt(P)): k = max(1, int(math.ceil(np.hypot(*(b - a)) / L))); out.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.concatenate(out)
def tile_mesh(W, name, T, M, seed=0, gap=.00045, bev=.0011, depth=.004, tilt=.010, lift=.0006, strap_lift=.0011, keep=None, matte=('clay', 'clay2', 'clay3', 'stone', 'sand'), grout=None, proto=True, polar=True, drop=0.0):
    """One mesh of tiles. (u, v) becomes radius e^u and angle v; heights grow with the radius. keep(centre) -> False leaves a tile out."""
    rng = np.random.default_rng(seed); V, E, Q, T3, NG_, qi, ti, ni = [], [], [], [], [], [], [], []; n0 = 0; cols, rnd, mi = [], [], []
    for P, k, h in zip(T.P, T.k, T.h):
        z0, (tx, ty), r_, lost = rng.normal(0, lift), rng.normal(0, tilt, 2), rng.random(), rng.random() < drop
        if lost or (keep is not None and not keep(centroid(P))): continue
        P = split_long(np.asarray(P, float)); size = math.sqrt(area(P)); b = min(bev, size * .10); A = inset(P, min(gap, size * .03)); A = P if A is None else A; B = inset(A, b); C = inset(A, b * 2.6); c = centroid(P); B = c + (A - c) * .90 if B is None else B; C = c + (A - c) * .78 if C is None else C
        n = len(P); h3 = h * strap_lift + z0; top = lambda p, d: h3 - d + (p - c) @ [tx, ty]; w = min(1.0, b * 2.6 / (size * .42))
        V += [np.c_[A, np.full(n, -depth)], np.c_[A, top(A, b)], np.c_[B, top(B, b * .25)], np.c_[C, top(C, 0)], np.array([[*c, h3 + size * .006]])]; E += [np.zeros(n), np.zeros(n), np.full(n, w * .4), np.full(n, w), np.ones(1)]
        i = np.arange(n); i2 = (i + 1) % n; q = np.concatenate([np.c_[a + i, a + i2, a + n + i2, a + n + i] for a in (0, n, 2 * n)]) + n0; Q.append(q); qi.append(np.full(len(q), len(cols))); x, y = C - c, C[i2] - c
        if (x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0] > 0).all(): T3.append(np.c_[3 * n + i, 3 * n + i2, np.full(n, 4 * n)] + n0); ti.append(np.full(n, len(cols)))
        else: NG_.append(3 * n + i + n0); ni.append(len(cols))
        cols.append(COLS[k]); rnd.append(r_); mi.append(1 if k in matte else 0); n0 += 4 * n + 1
    V = np.concatenate(V); E = np.concatenate(E); own = np.concatenate([np.concatenate(qi), np.concatenate(ti), np.array(ni, int)]); ln = np.concatenate([np.full(sum(map(len, Q)), 4), np.full(sum(map(len, T3)), 3), np.array([len(f) for f in NG_], int)]).astype(int); fl = np.concatenate([np.concatenate(Q).ravel(), np.concatenate(T3).ravel()] + NG_)
    if grout:      # the bed the tiles sit in
        u0, u1, v0, v1, z = grout; a, b = np.meshgrid(np.linspace(u0, u1, 14), np.linspace(v0, v1, max(4, int((v1 - v0) / .03) + 2)), indexing='ij'); m = a.shape; g = np.c_[a.ravel(), b.ravel(), np.full(a.size, z)]; i, j = np.meshgrid(np.arange(m[0] - 1), np.arange(m[1] - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); f = np.c_[i * m[1] + j, (i + 1) * m[1] + j, (i + 1) * m[1] + j + 1, i * m[1] + j + 1] + len(V)
        V = np.r_[V, g]; E = np.r_[E, np.ones(len(g))]; own = np.r_[own, np.full(len(f), len(cols))]; ln = np.r_[ln, np.full(len(f), 4)]; fl = np.r_[fl, f.ravel()]; cols.append(COLS['sand']); rnd.append(.5); mi.append(2)
    r = np.exp(V[:, 0]); X = np.c_[r * np.cos(V[:, 1]), r * np.sin(V[:, 1]), r * V[:, 2]] if polar else V
    me = bpy.data.meshes.new(f'W{W.k + 1}_{name}'); me.vertices.add(len(X)); me.vertices.foreach_set('co', X.astype('f4').ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl.astype('i4')); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4')); me.polygons.foreach_set('material_index', np.array(mi, 'i4')[own])
    me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', np.array(rnd, 'f4')[own]); me.attributes.new('col', 'FLOAT_COLOR', 'FACE').data.foreach_set('color', np.array(cols, 'f4')[own].ravel()); me.attributes.new('e', 'FLOAT', 'POINT').data.foreach_set('value', E.astype('f4')); me.update(calc_edges=True); me.shade_smooth()
    for k in ('zel', 'paver', 'lime' if name.startswith('band') else 'grout'): me.materials.append(M[k])
    ob = bpy.data.objects.new(me.name, me); return W.proto(ob) if proto else W.link(ob)

RISE, ZF = .020, -.097      # the step up at the outer edge of every group, as a share of its radius; the floor beside the mount
def floor_of(k): return ZF + sum(RISE * RI * GQ ** (j + 1) for j in range(int(k)))
FLOORS = np.array([floor_of(j) for j in range(NG + 1)])
def group_at(r): return np.clip(np.floor(np.log(np.maximum(r, RI * 1.0001) / RI) / GU + 1e-9), 0, NG - 1).astype(int)
def plaza_z(r): return FLOORS[group_at(r)]
def arc_strip(prof, v0, v1, n):
    """A profile [(log radius, height)...] listed from the outside in runs round the centre; faces look up and outwards from the profile's left."""
    v = np.linspace(v0, v1, n); return grid(np.stack([np.c_[math.exp(u) * np.cos(v), math.exp(u) * np.sin(v), np.full(n, z * math.exp(u))] for u, z in prof]))
def plaza(W, M):
    """Five copies of one group of rings, each GQ times the one inside it, 24 sectors each. Every group has its own colours, and two sets of chips and tilts that take turns."""
    pr = [tile_mesh(W, f'tiles{k}{s}', group(RINGS[k]), M, seed=10 * k + s, grout=(-.001, U_W[0] + .004, 0, SA, -.0026)) for k in range(NG) for s in range(2)]; P, S, Rz, K = [], [], [], []
    for k in range(NG):
        for j in range(NS): P.append([0, 0, floor_of(k)]); S.append(RI * GQ ** k); Rz.append(j * SA); K.append(2 * k + j % 2)
    S, Rz = np.array(S), np.array(Rz); W.instances('plaza', pr, P, S, Rz, K)
    # water: stone kerbs, a tiled bed, the step up behind it with upright tiles and a spout
    u0, u1 = U_W; w = u1 - u0; g = Geo(1); e = .0012; kerb = lambda a, b, z0, z1: [(b, z0), (b, z1 - e), (b - e, z1), (a + e, z1), (a, z1 - e), (a, z0)]; ui = u0 + w * .80
    for a, b, z0, z1 in ((u0 + .0006, u0 + w * .22, -.012, .0035), (ui, u1 - .0005, -.012, RISE + .0004)):
        for s in range(4): g.add(arc_strip(kerb(a, b, z0, z1), s * SA / 4 + .0005, (s + 1) * SA / 4 - .0005, 5), 'marble')
    for j in range(12): g.add(arc_strip([(ui - .0005, .0165), (ui - .0011, .0155), (ui - .0011, .0035), (ui - .0005, .0025)], j * SA / 12 + .0012, (j + 1) * SA / 12 - .0012, 3), 'tq' if j % 2 else 'lp')
    g.add(arc_strip([(u1, -.011), (u0, -.011)], 0, SA, 9), 'grout'); R0 = math.exp(ui); g.add(cbox(-.006, .002, -.0028, .0028, .008, .0125, .0008), 'marble', rotz(SA / 2), [R0 * math.cos(SA / 2), R0 * math.sin(SA / 2), 0]); t = np.linspace(0, 1, 6); g.add(tube(np.c_[R0 - .006 - .011 * t, 0 * t, .0105 - .0135 * t ** 2], .0011, 5), 'foam', rotz(SA / 2))
    f = Geo(2); f.add(arc_strip([(u0 + w * .84, -.0030), (u0 + w * .18, -.0030)], 0, SA, 13), 'rill')
    for nm, q in (('kerb', g), ('rill', f)): W.instances(nm + 's', [to_mesh(W, nm, q, M)], P, S, Rz)
