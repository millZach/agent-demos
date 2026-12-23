"""Leaves, sticks and the heap (rigid body drop). bl leaves.py [nosim] -> cache/earth/leaves.blend"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Quaternion
wipe()
t0 = time.time()
NLEAF = 3700; NFRAME = 95
L = json.load(open(TEX + 'ert_leaves/leaves.json'))
by = {k: [l for l in L if l['kind'] == k] for k in ('oak', 'chestnut', 'beech', 'hazel')}


def leafmat(kind):
    m = NT(f'ERT_leaf_{kind}')
    uv = m.coord('UV')
    c = m.img(TEX + f'ert_leaves/{kind}_col.jpg', uv)
    r = m.rnd(); r2 = m.math('FRACT', m.math('MULTIPLY', r, 7.31)); r3 = m.math('FRACT', m.math('MULTIPLY', r, 23.7))
    ob = m.coord('Object')
    c = m.hsv(c, m.mixf(r2, .485, .512), m.mixf(r3, .62, .98), m.mixf(r, .50, 1.35))
    # damp blotches and dirt, more on leaves painted low (paint x)
    blot = m.ramp(m.noise(ob, 38, 4, .6), [(.42, 0), (.66, 1)])
    c = m.mix(m.math('MULTIPLY', blot, m.mixf(r2, .15, .75)), c, m.mix(1., c, (.42, .36, .32), 'MULTIPLY'))
    spk = m.ramp(m.noise(ob, 420, 2, .5), [(.62, 0), (.70, 1)])
    c = m.mix(m.math('MULTIPLY', spk, .55), c, (.018, .012, .008))
    back = m.n('NewGeometry').outputs['Backfacing']
    c = m.mix(m.math('MULTIPLY', back, .28), c, m.mix(.5, c, (.36, .29, .21)))
    nor = m.nmap(m.img(TEX + f'ert_leaves/{kind}_nor.jpg', uv, True), 1.3)
    ro = m.mixf(blot, m.mixf(r3, .50, .74), .42)
    return m.done(c, ro, nor, .35, trans=.30, trans_color=m.mix(1., c, (1., .62, .30), 'MULTIPLY'))


MAT = {k: leafmat(k) for k in by}


def inside(poly, q):
    x, y = q[:, 0], q[:, 1]; c = np.zeros(len(q), bool); n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        m = ((a[1] > y) != (b[1] > y))
        with np.errstate(divide='ignore', invalid='ignore'):
            c ^= m & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return c


def edgedist(poly, q):
    d = np.full(len(q), 9.)
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; ab = b - a
        t = np.clip(((q - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - a - t[:, None] * ab, axis=1))
    return d


def build_leaf(src, seed, curl, name, dens=21):
    r = np.random.default_rng(seed)
    W, H = src['W'], src['H']
    right = src['stalk'] == 'right'
    fwd = lambda P: np.stack([-P[:, 1], -P[:, 0]], 1) if right else np.stack([P[:, 0], -P[:, 1]], 1)
    polys = [fwd(np.asarray(p, float)) for p in [src['outer']] + src['holes']]
    O = polys[0]; lo = O[O[:, 1].argmin()]; hi = O[O[:, 1].argmax()]
    ang = math.atan2(hi[0] - lo[0], hi[1] - lo[1]); ca, sa = math.cos(ang), math.sin(ang)
    R = np.array([[ca, -sa], [sa, ca]]); ln = np.linalg.norm(hi - lo)
    polys = [((p - lo) @ R.T) / ln for p in polys]
    O = polys[0]
    s = 1 / dens; gy = np.arange(0, 1 + s, s * .87); pts = []
    for j, y in enumerate(gy):
        gx = np.arange(-.6, .6, s) + (j % 2) * s / 2; pts.append(np.stack([gx, np.full(len(gx), y)], 1))
    g = np.concatenate(pts); g += r.normal(size=g.shape) * s * .13
    ok = inside(O, g) & (edgedist(O, g) > s * .42)
    for h in polys[1:]:
        ok &= ~inside(h, g) & (edgedist(h, g) > s * .35)
    g = g[ok]
    allp = np.concatenate(polys + [g]); E = []; Fc = []; k = 0
    for p in polys:
        n = len(p); E += [(k + i, k + (i + 1) % n) for i in range(n)]; Fc.append(list(range(k, k + n))); k += n
    vo, _, fo, *_ = delaunay_2d_cdt([Vector(p) for p in allp], E, [], 4, 1e-6)
    q = np.array([v[:] for v in vo]); f = np.array([x for x in fo if len(x) == 3])
    if len(f) < 60:  # self crossing outline: fall back to the plain inside test
        vo, _, fo, *_ = delaunay_2d_cdt([Vector(p) for p in allp], E, [], 0, 1e-6)
        q = np.array([v[:] for v in vo]); f = np.array(fo); cen = q[f].mean(1); f = f[inside(O, cen)]
    # uv back to picture space
    px = (q * ln) @ R + lo
    pic = np.stack([-px[:, 1], -px[:, 0]], 1) if right else np.stack([px[:, 0], -px[:, 1]], 1)
    uv = np.stack([pic[:, 0] / W, 1 - pic[:, 1] / H], 1)
    size = src['length'] * (src['L'] / {'oak': 640, 'chestnut': 900, 'beech': 650, 'hazel': 880}[src['kind']]) * r.uniform(.9, 1.12)
    # base of the blade: where it gets wide
    ys = np.linspace(0, .4, 40); wid = np.array([np.ptp(q[np.abs(q[:, 1] - y) < .02][:, 0]) if (np.abs(q[:, 1] - y) < .02).any() else 0 for y in ys])
    base = ys[np.argmax(wid > .07)] if (wid > .07).any() else .02
    X = q[:, 0] * size / (src['stretch'] ** .55); Y = q[:, 1] * size * (src['stretch'] ** .45)
    LL = Y.max(); t = Y / LL
    c = curl
    fold = r.uniform(.05, .35) * (.4 + c); k0 = r.normal() * 9 * c + r.choice([-1, 1]) * 14 * c; k1 = r.normal() * 16 * c
    ke = r.uniform(-1, 1) * 420 * c; asym = r.normal() * .35 * c
    ky = r.normal() * 5 * c + r.choice([-1, 1]) * 3.5 * c; ky2 = r.normal() * 14 * c; tw = r.normal() * 5 * c
    # cross section by integrating the angle outwards from the midrib
    sgn = np.sign(X); ax = np.abs(X); N = 14; cx = np.zeros(len(X)); cz = np.zeros(len(X))
    kk = (k0 + k1 * (t - .4)) * (1 + sgn * asym)
    for i in range(N):
        a = ax * (i + .5) / N; th = np.clip(fold + kk * a + ke * a * a, -2.6, 2.6)
        cx += np.cos(th) * ax / N; cz += np.sin(th) * ax / N
    cx *= sgn
    # spine
    ts = np.linspace(0, 1, 60); th = (ky * ts + ky2 * (ts - .3) ** 2 * .5) * LL
    sy = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * LL / 59)]); sz = np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * LL / 59)])
    a = np.interp(t, ts, th); y0 = np.interp(t, ts, sy); z0 = np.interp(t, ts, sz)
    twa = tw * LL * (t - .5); xx = cx * np.cos(twa) - cz * np.sin(twa); zz = cx * np.sin(twa) + cz * np.cos(twa)
    # wrinkles between the side veins, puckering of the edge
    freq = {'oak': 75, 'chestnut': 120, 'beech': 95, 'hazel': 85}[src['kind']] / LL / 12
    ph = 2 * np.pi * (Y - ax * .75) * freq
    zz = zz + np.sin(ph) * np.minimum(ax, .02) * .045
    P3 = np.stack([X, Y, np.full(len(X), seed * .37)], 1)
    ed = np.clip(ax / (np.abs(X).max() + 1e-9), 0, 1)
    zz = zz + fbm(P3, 45, 3, seed=seed % 50) * .0085 * (.25 + ed) * (.4 + c)
    v = np.stack([xx, y0 - zz * np.sin(a), z0 + zz * np.cos(a)], 1)
    n = len(v)
    mb = MB(); mat = MAT[src['kind']]
    # triangles all facing up in the flat state
    d = np.cross(np.append(q[f[:, 1]] - q[f[:, 0]], np.zeros((len(f), 1)), 1), np.append(q[f[:, 2]] - q[f[:, 0]], np.zeros((len(f), 1)), 1))[:, 2]
    f[d < 0] = f[d < 0][:, ::-1]
    mb.add(v, f, uv, mat)
    # round stalk along the narrow part
    yy = np.linspace(0, max(base * 1.15, .04), 7); cxs = []
    for y in yy:
        m = np.abs(q[:, 1] - y) < .03
        near = np.flatnonzero(m)
        cxs.append(q[near][:, 0].mean() if len(near) and y < base else (cxs[-1] if cxs else 0))
    idx = [np.argmin((q[:, 0] - x) ** 2 + (q[:, 1] - y) ** 2) for x, y in zip(cxs, yy)]
    sp = v[idx]
    keep = [0] + [i for i in range(1, len(idx)) if idx[i] != idx[i - 1]]
    if len(keep) > 2:
        tv, tf, tu = tube(resample(sp[keep], 7), np.linspace(.0012, .0007, 7) * (LL / .1) ** .5, 5, .15, seed)
        mb.add(tv, tf, np.tile(uv[idx[1]], (len(tv), 1)), mat)
    me = mb.mesh(name)
    co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co -= (co.max(0) + co.min(0)) / 2; me.vertices.foreach_set('co', co.reshape(-1)); me.update()
    return me


# ---- sticks
def stickmat():
    m = NT('ERT_stick_bark'); uv = m.coord('UV', (1, 1, 1)); ob = m.coord('Object')
    a = m.hsv(m.img(T('jolcham_oak_bark_01', 'diff', '2k'), uv), .5, .7, .85)
    r = m.rnd(); p = m.paint()
    c = m.mix(m.mixf(r, .15, .7), a, m.mix(m.noise(ob, 60, 4), (.060, .040, .027), (.20, .155, .115)))
    lich = m.ramp(m.noise(ob, 55, 5, .65), [(.60, 0), (.68, 1)])
    c = m.mix(m.math('MULTIPLY', lich, .4), c, (.20, .22, .15))
    wood = m.mix(m.noise(ob, 500, 2), (.34, .24, .14), (.17, .11, .06))
    c = m.mix(p[0], c, wood)
    h = m.math('ADD', m.img(T('jolcham_oak_bark_01', 'disp', '2k'), uv, True), m.math('MULTIPLY', m.noise(ob, 700, 3), .5))
    return m.done(c, m.mixf(p[0], .78, .6), m.bump(m.math('ADD', h, m.math('MULTIPLY', m.noise(m.coord('UV', (22, 3, 1)), 1., 5, .7), .9)), .9, .0016), .3)


STK = stickmat()


def stick(length, rad, seed, name):
    r = np.random.default_rng(seed); mb = MB()

    def branch(p, d, ln, rd, depth, sg):
        n = max(5, int(ln / .035)); P = [np.array(p, float)]; d = np.array(d, float)
        for i in range(n):
            d = d + r.normal(size=3) * (.13 if i % 3 else .30); d /= np.linalg.norm(d); P.append(P[-1] + d * ln / n)
        N = max(10, int(ln / .008)); Q = resample(P, N); tt = np.linspace(0, 1, N)
        rr = rd * (1 - .55 * tt) if depth == 0 else rd * (1 - .75 * tt)
        kn = np.zeros(N)
        for q in r.uniform(.05, .95, max(2, int(ln / .06))):
            kn += np.exp(-((tt - q) * ln / (rd * 1.3)) ** 2) * r.uniform(.12, .4)
        rr = rr * (1 + kn)
        v, f, uv = tube(Q, rr, sg, .16, seed + depth, bscale=.8, tile=.07)
        c = np.zeros((len(v), 3), F); m = len(v) - 2
        # broken ends: splintered, bare wood
        for e, sgn in ((0, -1), (N - 1, 1)):
            s = slice(e * sg, (e + 1) * sg); T_ = (Q[min(e + 1, N - 1)] - Q[max(e - 1, 0)]); T_ /= np.linalg.norm(T_)
            v[s] += T_ * (r.uniform(-.2, 1.6, sg) * rr[e] * sgn)[:, None] * .8; v[s] += (Q[e] - v[s]) * .25; c[s, 0] = 1; c[m + (0 if e == 0 else 1), 0] = 1
        mb.add(v, f, uv, STK, c)
        if depth < 2:
            for q in r.uniform(.2, .92, r.integers(1, 4) if depth == 0 else r.integers(0, 2)):
                i = int(q * (N - 1)); T_ = Q[min(i + 1, N - 1)] - Q[max(i - 1, 0)]; T_ /= np.linalg.norm(T_)
                s = np.cross(T_, r.normal(size=3)); s /= np.linalg.norm(s)
                stub = r.random() < .45
                branch(Q[i], T_ * r.uniform(.4, .9) + s, ln * (r.uniform(.03, .07) if stub else r.uniform(.18, .42)), rr[i] * r.uniform(.4, .62), depth + 1, max(5, sg - 2))
    branch((-length / 2, 0, 0), (1, 0, 0), length, rad, 0, 9)
    me = mb.mesh(name); co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    co -= (co.max(0) + co.min(0)) / 2; me.vertices.foreach_set('co', co.reshape(-1)); me.update(); return me


# contract leaves
order = [('oak', 4, .55), ('oak', 2, .9), ('oak', 6, 1.1), ('oak', 0, .35), ('beech', 0, .5), ('beech', 3, .85), ('beech', 7, .4), ('chestnut', 0, .5), ('chestnut', 1, .6), ('chestnut', 5, .65), ('hazel', 0, .6), ('hazel', 3, .95)]
leaves = []
for i, (k, j, cu) in enumerate(order):
    me = build_leaf(by[k][j % len(by[k])], 100 + i, cu, f'ERT_leaf_{i+1:02d}'); leaves.append(me)
# more shapes for the heap only
r = np.random.default_rng(5); extra = []
mixk = ['oak'] * 11 + ['beech'] * 8 + ['chestnut'] * 5 + ['hazel'] * 6
for i, k in enumerate(mixk):
    extra.append(build_leaf(by[k][i % len(by[k])], 300 + i, float(r.uniform(.25, 1.2)), f'ERT_heapleaf_{i+1:02d}', 19))
SL = [.14, .20, .27, .34, .42, .52, .62, .72]; SR = [.0028, .0035, .0042, .005, .0058, .007, .0085, .010]
sticks = [stick(SL[i], SR[i], 40 + i, f'ERT_stick_{i+1:02d}') for i in range(8)]
print('leaf tris', [tris(m) for m in leaves], 'stick tris', [tris(m) for m in sticks], 'time', time.time() - t0)
for me in leaves + sticks:
    o = bpy.data.objects.new(me.name, me); coll(me.name).objects.link(o)

# ---- heap: drop everything on a low mound with rigid bodies, at 10x scale
S = 10.
sc = bpy.context.scene
sim = coll('SIM')


def mound_h(x, y):
    d = np.hypot(x, y) / 1.28; a = np.arctan2(y, x)
    h = .44 * np.clip(1 - (d * (1 + .10 * np.sin(2 * a + 1) + .07 * np.sin(3 * a))) ** 2, 0, None) ** 1.25
    return h


n = 90; gx, gy = np.meshgrid(np.linspace(-1.75, 1.75, n), np.linspace(-1.75, 1.75, n)); q = np.stack([gx.ravel(), gy.ravel(), np.zeros(n * n)], 1)
hh = mound_h(q[:, 0], q[:, 1]); q[:, 2] = hh + np.where(hh > .01, fbm(q, 6, 3, seed=3) * .045, 0) - .004
ring = np.linspace(0, 2 * np.pi, 40, endpoint=False); pts = [np.stack([d_ * np.cos(ring), d_ * np.sin(ring), mound_h(d_ * np.cos(ring), d_ * np.sin(ring)) - (.25 if d_ > 1.0 else 0)], 1) for d_ in (.02, .2, .35, .5, .65, .8, .92, 1.02)]
cm = MB(); cm.add(np.concatenate(pts) * S, grid_faces(40, 8, True)); core = cm.obj('core', sim)
fv, ff = np.array([[x, y, z] for z in (-1., 0.) for y in (-1.9, 1.9) for x in (-1.9, 1.9)]), [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
fm = MB(); fm.add((fv - [0, 0, -.5]) * S, ff); floor = fm.obj('floor', sim); floor.location = (0, 0, -.5 * S)
bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 9; w.solver_iterations = 10; sc.gravity = (0, 0, -32); sc.render.fps = 24
w.point_cache.frame_end = NFRAME + 5
wall = MB(); a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
wall.add(np.concatenate([np.stack([1.68 * np.cos(a), 1.68 * np.sin(a), np.full(48, z)], 1) for z in (-.1, 4.)]) * S, grid_faces(48, 2, True)); wo = wall.obj('wall', sim)
r = np.random.default_rng(11)
pool = leaves + extra; active = []
simmesh = {}


def hull(me, zs=1.):
    """light collision copy at 10x"""
    if me.name not in simmesh:
        co = np.zeros(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        k = np.arange(44); z = 1 - 2 * (k + .5) / 44; a = k * 2.39996; D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
        D = np.concatenate([D, D * [1, 1, .15], D * [1, 1, 6]]); ids = np.unique((co @ D.T).argmax(0)); p = co[ids]
        import bmesh
        b = bmesh.new(); [b.verts.new(v) for v in p * S]; h = bmesh.ops.convex_hull(b, input=b.verts)
        m2 = bpy.data.meshes.new('h_' + me.name); b.to_mesh(m2); b.free(); simmesh[me.name] = m2
    return simmesh[me.name]


info = []
for i in range(NLEAF + 150):
    st = i >= NLEAF
    if st:
        me = sticks[int(r.choice(8, p=[.12, .14, .16, .16, .14, .12, .09, .07]))]; sz = r.uniform(.8, 1.3); rad = 1.2 * math.sqrt(r.random()); z = r.uniform(.75, 4.1)
    else:
        me = pool[int(r.integers(0, len(pool)))]; sz = r.uniform(.78, 1.18)
        rad = min(1.6, abs(r.normal()) * .66 if r.random() < .70 else r.uniform(.95, 1.6)); z = .55 + 3.4 * (i / NLEAF) + r.uniform(0, .1)
    a = r.uniform(0, 2 * np.pi)
    o = bpy.data.objects.new(f's{i}', hull(me)); sim.objects.link(o); o.scale = (sz,) * 3
    o.location = Vector((rad * math.cos(a), rad * math.sin(a), z)) * S; o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Quaternion(Vector((r.normal(), r.normal(), .3)).normalized(), r.normal() * (.5 if st else .8)) @ Quaternion((0, 0, 1), r.uniform(0, 6.28))
    active.append(o); info.append((me, sz, st))
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
for o in active:
    o.select_set(True)
bpy.context.view_layer.objects.active = active[0]
bpy.ops.rigidbody.objects_add(type='ACTIVE')
for o, (me, sz, st) in zip(active, info):
    b = o.rigid_body; b.collision_shape = 'CONVEX_HULL'; b.use_margin = True; b.collision_margin = .004; b.mass = .5 if st else .06
    b.friction = .85; b.restitution = 0.; b.linear_damping = .72; b.angular_damping = .7; b.use_deactivation = True
for o, shp in ((core, 'CONVEX_HULL'), (floor, 'BOX'), (wo, 'MESH')):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.rigidbody.objects_add(type='PASSIVE'); o.rigid_body.collision_shape = shp; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .004; o.rigid_body.friction = .95
print('sim start', time.time() - t0, flush=True)
for f_ in range(1, NFRAME + 1):
    sc.frame_set(f_)
    if f_ % 10 == 0:
        zz = np.array([o.matrix_world.translation.z for o in active[::9]]) / S
        print('frame', f_, 'mean z %.3f max %.3f' % (zz.mean(), zz.max()), round(time.time() - t0), flush=True)
res = [(o.matrix_world.copy(), i) for o, i in zip(active, info)]
# ---- final heap
heap = coll('ERT_heap')
m = NT('ERT_heap_core'); ob = m.coord('Object', .55)
c = m.hsv(m.img(T('dry_decay_leaves', 'diff', '2k'), ob), .505, .7, .32)
cmat = m.done(c, .85, m.bump(m.img(T('dry_decay_leaves', 'disp', '2k'), ob, True), 1., .02), .2)
n = 150; gx, gy = np.meshgrid(np.linspace(-1.6, 1.6, n), np.linspace(-1.6, 1.6, n)); q = np.stack([gx.ravel(), gy.ravel(), np.zeros(n * n)], 1)
hh = mound_h(q[:, 0], q[:, 1]); q[:, 2] = np.where(hh > .004, hh + fbm(q, 6, 3, seed=3) * .045 * smooth(0, .05, hh) - .012, -.03)
f = grid_faces(n, n); f = f[(hh[f] > .002).any(1)]
b = MB(); b.add(q, f, q[:, :2], cmat); b.obj('ERT_heap__core', heap)
k = 0; top = []
for M, (me, sz, st) in res:
    loc = M.translation / S
    if loc.z < -.05 or loc.length > 2.2 or loc.z > 1.2:
        continue
    o = bpy.data.objects.new(f'ERT_heap__{k:04d}', me); heap.objects.link(o)
    qn = M.to_quaternion(); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = qn; o.location = loc; o.scale = (sz,) * 3; k += 1; top.append(loc.z)
print('heap objects', k, 'top', sorted(top)[-10:], 'time', time.time() - t0)
bpy.ops.rigidbody.world_remove()
for o in list(sim.objects):
    bpy.data.objects.remove(o)
bpy.data.collections.remove(sim)
for m2 in simmesh.values():
    bpy.data.meshes.remove(m2)
sc.frame_set(1)
save('leaves')
