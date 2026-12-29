"""Checks of ox_move.py with the real meshes, split so that parts run side by side.
  blender -b ox/ox.blend -P src/ox_move_check.py -- clash <i> <n> [t0 t1 step]   arm, hand, tool, head against every other part, the ground, village, balcony
  blender -b ox/ox.blend -P src/ox_move_check.py -- tool <i> <n>                 tool and pin against ropes, laundry, pins, Heron: smallest distances"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import ox, ox_move as om
T0 = time.time()
a = sys.argv[sys.argv.index('--') + 1:]
mode, I, N = a[0], int(a[1]), int(a[2])
ROOT = '/work/atease'


def tri(o):
    P = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', P)
    o.data.calc_loop_triangles(); F = np.empty(len(o.data.loop_triangles) * 3, 'i'); o.data.loop_triangles.foreach_get('vertices', F)
    return P.reshape(-1, 3), F.reshape(-1, 3)


def world(o, P):
    M = np.array(o.matrix_world); return P @ M[:3, :3].T + M[:3, 3]


K = ox.load()
MOVE = set()
def under(j):
    for c in j.children:
        if c.type == 'MESH': MOVE.add(c.name)
        else: under(c)
under(K.joints['shoulder_R'])
plants = lambda n: n.startswith(('OX_g_', 'OX_drops', 'OX_lamp'))
OB = {o.name: (o, *tri(o), o.parent.name) for o in K.col.all_objects if o.type == 'MESH' and o.parent and not plants(o.name) and len(o.data.polygons)}
LISTS = {n: q[2].tolist() for n, q in OB.items()}
if mode == 'clash':
    st = []
    for f in ('ox/static_village.npz', 'ox/static_balcony.npz'):
        if os.path.exists(f'{ROOT}/{f}'):
            z = np.load(f'{ROOT}/{f}'); st.append((BVHTree.FromPolygons(z['P'].tolist(), z['F'].tolist(), all_triangles=True), z['N'], z['names']))
    print('still things', len(st), round(time.time() - T0), 's')
    def cross(R=None):
        bpy.context.view_layer.update()
        W = {n: world(q[0], q[1]) for n, q in OB.items()}; B = {n: (w.min(0), w.max(0)) for n, w in W.items()}; T = {}
        def tree(n):
            if n not in T: T[n] = BVHTree.FromPolygons(W[n].tolist(), LISTS[n], all_triangles=True)
            return T[n]
        out = {}
        for x in sorted(MOVE & set(OB)):
            for y in OB:
                if y == x or OB[x][3] == OB[y][3] or (y in MOVE and y < x): continue
                if (B[x][0] < B[y][1]).all() and (B[y][0] < B[x][1]).all():
                    k = tree(x).overlap(tree(y))
                    if k: out[x[3:], y[3:]] = len(k)
        still = {}
        if R is not None:
            for x in MOVE & set(OB):
                if W[x][:, 2].min() < .03: still[x[3:], 'GROUND'] = float(W[x][:, 2].min())
                for tr, nn, names in st:
                    k = tr.overlap(tree(x))
                    if k:
                        for q in set(names[nn[i]] for i, _ in k): still[x[3:], str(q)] = still.get((x[3:], str(q)), 0) + len(k)
        return out, still
    ox.pose(K, 'rest'); om.apply(K, 0.); base, s0 = cross(True)
    if I == 0: print('AT REST', sorted(((v, *k) for k, v in base.items()), reverse=True)[:14], '| still:', s0)
    r = [float(x) for x in a[3:6]] or None
    times = np.arange(r[0], r[1] + 1e-6, r[2]) if r else np.r_[np.arange(29.3, 33.5, .6), np.arange(33.5, 39.5, .1), np.arange(39.5, 47.6, .3), np.arange(47.6, 54.6, .14)]
    for t in times[I::N]:
        om.apply(K, float(t)); c, s = cross(True)
        bad = sorted(((v, base.get(k, 0), *k) for k, v in c.items() if v > base.get(k, 0) * 1.25 + 12 and not (k[0].startswith('set_') and k[1].startswith('set_'))), reverse=True)
        s = {k: v for k, v in s.items() if k not in s0 or (isinstance(v, int) and v > s0[k] * 1.25 + 12)}
        print(f'T {t:6.2f}', bad[:7] or 'ok', s or '')
if mode == 'tool':
    import laundry, line_move, sock, kit
    tight = 1.
    P = kit.Kit(3, 'P'); before = set(bpy.data.objects)
    laundry.ropes(tight=tight)
    try: laundry.hang_all(ROOT + '/laundry', 'breeze', P, tight=tight, names=['sheet4', 'small1', 'small2', 'pillow1', 'pillow2', 'apron'])
    except Exception as e: print('NO LAUNDRY', repr(e)[:120])
    for o in set(bpy.data.objects) - before:                                # pillow1 hangs .11 m nearer to the Ox (laundry_move)
        if 'pillow1' in o.name and not o.parent: o.location.x += .11
    H = None
    if os.path.exists(ROOT + '/heron/heron.blend'):
        import stills, heron, heron_move
        stills.add(ROOT + '/heron/heron.blend', 'HER'); H = heron.load(); heron.pose(H, 'pin')
    bpy.context.view_layer.update()
    LAU = []
    for o in set(bpy.data.objects) - before:
        if o.name.startswith('HER'): continue
        if o.type == 'CURVE' or o.type == 'MESH':
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            p = np.empty(len(e.vertices) * 3, 'f'); e.vertices.foreach_get('co', p); e.calc_loop_triangles(); f = np.empty(len(e.loop_triangles) * 3, 'i'); e.loop_triangles.foreach_get('vertices', f)
            w = world(o, p.reshape(-1, 3))
            if len(f) and w[:, 0].min() < 6 and w[:, 0].max() > -6: LAU.append((o.name, BVHTree.FromPolygons(w.tolist(), f.reshape(-1, 3).tolist(), all_triangles=True), w.min(0), w.max(0)))
    HE = [(o, *tri(o)) for o in bpy.data.objects if o.name.startswith('HER_') and o.type == 'MESH' and any(k in o.name for k in ('index', 'middle', 'thumb', 'ring', 'little', 'hand')) and len(o.data.polygons) and not any(k in o.name for k in ('drip', 'moss', 'ivy'))]
    TOOL = [n for n in OB if n in MOVE and any(k in n for k in ('set_', 'jaw', 'door', 'f1', 'f2', 'f3', 'th_', 'palm', 'hand'))]
    pin = sock.clothespin(P, 'spare', 0., None); pin.rotation_mode = 'QUATERNION'
    PW = [o for o in bpy.data.objects if o.name.startswith('P_spare')]
    RX = np.arange(-4., 1.6, .01); STR = [(f'{n}{y:+.1f}', f, y) for y in (-.6, .6) for n, f in (('front', line_move.strand), ('back', line_move.back))]
    def tube(c, r=.0055, m=8):
        q = np.arange(m) / m * 2 * np.pi; w = (c[:, None] + np.stack([0 * q, np.cos(q), np.sin(q)], 1)[None] * r).reshape(-1, 3)
        return w, [k for i in range(len(c) - 1) for j in range(m) for k in ((i * m + j, i * m + (j + 1) % m, (i + 1) * m + j), (i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j))]
    r = [float(x) for x in a[3:6]]; times = (np.arange(r[0], r[1] + 1e-6, r[2]) if r else np.arange(38.1, 48.6, .05))[I::N]
    for t in times:
        t = float(t); om.apply(K, t)
        G = om.grip(t); pin.location, pin.rotation_quaternion = G[:3, 3], Matrix(G[:3, :3].tolist()).to_quaternion(); g = om.pin_gap(t)
        for o in PW:
            if o.name.endswith(('_L', '_R')):
                o.matrix_local = Matrix.Translation((0, 0, .034)) @ Matrix.Rotation(-np.radians(g * 7.5) * (1 if o.name.endswith('R') else -1), 4, 'Y') @ Matrix.Translation((0, 0, -.034))
        if H: heron_move.apply(H, t)
        bpy.context.view_layer.update()
        own = [(n[3:], world(OB[n][0], OB[n][1]), LISTS[n]) for n in TOOL]
        pw = [(o.name, world(o, tri(o)[0]), tri(o)[1].tolist()) for o in PW]
        best = (9., '', ''); cuts = []
        rb = {}                                                               # the four strands as tubes (laundry.ropes are hair curves, nothing to measure on)
        for q in STR:
            c = np.stack([RX, *[np.asarray(k, float) for k in q[1](RX, q[2], t)]], 1); w, f = tube(c)
            rt = BVHTree.FromPolygons(w.tolist(), f, all_triangles=True)
            for n, w2, f2 in own + pw:
                g = 'pin' if n.startswith('P_') else 'tool'
                near = w2[(np.abs(w2[:, 1:] - c[len(c) // 2, 1:]) < .45).all(1) & (w2[:, 0] > RX[0]) & (w2[:, 0] < RX[-1])]
                if not len(near): continue
                d = min(rt.find_nearest(Vector(v), .6)[3] or 9. for v in near[::max(1, len(near) // 1500)])
                k = rt.overlap(BVHTree.FromPolygons(w2.tolist(), f2, all_triangles=True))
                if d < rb.get((g, q[0]), (9,))[0] or k: rb[g, q[0]] = (round(d, 4), n, len(k) + rb.get((g, q[0]), (0, 0, 0))[2])
        for n, w, f in own + (pw if om.GRASP < t < om.BITE - .06 else []):
            lo, hi = w.min(0) - .4, w.max(0) + .4; tr = None
            for m, bt, l2, h2 in LAU:
                if m.startswith('P_spare') or (lo > h2).any() or (hi < l2).any(): continue
                tr = tr or BVHTree.FromPolygons(w.tolist(), f, all_triangles=True)
                k = tr.overlap(bt)
                if k: cuts.append((n, m, len(k)))
                near = w[((w > l2 - .4) & (w < h2 + .4)).all(1)]
                d = min((bt.find_nearest(Vector(q), .5)[3] or 9. for q in near[::max(1, len(near) // 250)]), default=9.)
                best = min(best, (round(d, 3), n, m))
        hb = (9., '', '')
        if H:
            hw = [(o.name[4:], world(o, p), f) for o, p, f in HE]
            for n, w, f in own + pw:
                for m, w2, f2 in hw:
                    if (w.min(0) - .8 > w2.max(0)).any() or (w.max(0) + .8 < w2.min(0)).any(): continue
                    bt = BVHTree.FromPolygons(w2.tolist(), f2.tolist(), all_triangles=True)
                    near = w[((w > w2.min(0) - .8) & (w < w2.max(0) + .8)).all(1)]
                    hb = min(hb, (round(min((bt.find_nearest(Vector(q), .9)[3] or 9. for q in near[::max(1, len(near) // 300)]), default=9.), 3), n, m))
        print(f'T {t:6.2f} nearest linen/rope {best}  Heron {hb}  cuts {cuts}  ROPES {({k: v for k, v in rb.items() if v[0] < .3 or v[2]})}')
print('DONE', round(time.time() - T0), 's')
