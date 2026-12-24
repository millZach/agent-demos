"""trousers: a loose cut, draped by cloth simulation at rest and in three bent poses (run: pants.py -- <pose>), then
cleaned, strengthened and stored as shape keys that follow hip and knee by drivers"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
NO, NI = 30, 16; D_ = '/root/work/anime/body/cache'
POS = dict(rest=(0, 0), sit=(85, 95), kick=(85, 0), kneel=(0, 95))
HEM = .296
def hullr(V, z, dz, c, th):
    s = V[np.abs(V[:, 2] - z) < dz][:, :2] - c; u = np.stack([np.cos(th), np.sin(th)], 1); h = (s @ u.T).max(0); r = []
    for t in th: cs = np.cos(th - t); r.append(np.min(np.where(cs > .05, h / np.maximum(cs, .05), 9)))
    return np.array(r)
def cut(b):
    """the loose cut: rows of points; returns mesh, pin values, gathered hem positions"""
    V = b.V[(np.abs(b.V[:, 0]) < .27) & (b.V[:, 2] < 1.1)]; full = np.arange(96) * 2 * np.pi / 96; yc = -.02
    # hips
    zs = np.linspace(1.005, .885, 10); thO = np.linspace(-np.pi / 2, np.pi / 2, NO + 1); top = []
    for z in zs:
        r = hullr(V, z, .02, A(0, yc), full); q = sm(z, 1.0, .90); e = .006 + .026 * q; rr = np.interp(thO % (2 * np.pi), np.append(full, 2 * np.pi), np.append(r, r[0])) + e
        top.append(np.stack([rr * np.cos(thO), yc + rr * np.sin(thO), np.full(NO + 1, z)], 1)); top[-1][[0, -1], 0] = 0
    # crotch row: outer half goes on, inner half is the seam between the legs
    last = top[-1]; t = np.linspace(0, 1, NI + 1); yb, yf = last[-1, 1], last[0, 1]; seam = np.stack([0 * t, yb + (yf - yb) * t, .885 - .078 * np.sin(np.pi * t) ** .6], 1)
    rows = [np.concatenate([last, seam[1:-1]])]; n = NO + NI
    ang = np.concatenate([np.linspace(-115, 115, NO + 1), np.linspace(115, 245, NI + 1)[1:-1]]) * np.pi / 180
    leg = lambda z: A(interp(z, [.07, .513, .936], [.200, .154, .112]), interp(z, [.07, .30, .513, .936], [-.006, .004, -.022, -.012]))
    NR = 48; hem0 = HEM - .115
    for j in range(1, NR + 1):
        q = j / NR; z = .862 + (hem0 - .862) * q; r = interp(q, [0, .15, .45, .8, 1.], [.128, .122, .108, .102, .092]); c = leg(max(z, .2)); ring = np.stack([c[0] + r * np.cos(ang), c[1] + r * 1.04 * np.sin(ang), np.full(n, z)], 1)
        w = sm(q, 0, .20); base = rows[0] + A(0, 0, z - .862); base[:NO + 1, 0] = np.maximum(base[:NO + 1, 0], .0); base[NO + 1:, 0] += .012 * min(j, 3) / 3; base[[0, NO], 0] += .010 * min(j, 3) / 3; rows.append(base * (1 - w) + ring * w)
    # points: left leg rows, hip rows, then the mirrored side, welded at x = 0
    P = np.array(rows); g = grid(P, False, True); g.F = [f for f in g.F]; tp = grid(np.array(top)); m = weld(join([both(g), both(tp)]), 1e-5); m = orient(m)
    pin = np.zeros(len(m.V)); z = m.V[:, 2]; pin[z > .985] = 1; bot = z < hem0 + .004; pin[bot] = 1
    G = m.V.copy(); sx = np.sign(m.V[:, 0]); c = leg(HEM); d = m.V[bot][:, :2] - np.stack([sx[bot] * leg(.2)[0], np.full(bot.sum(), leg(.2)[1])], 1); a = np.arctan2(d[:, 1], d[:, 0]); rr = .0635 + .0025 * np.sin(a * 9)
    G[bot] = np.stack([sx[bot] * c[0] + rr * np.cos(a), c[1] + rr * 1.04 * np.sin(a), np.full(bot.sum(), HEM)], 1); return m, pin, G
def leg_pose(rig, h, k, f=1.):
    from poses import turn
    for s, q in (('l', 1), ('r', -1)):
        turn(rig, 'thigh_' + s, ('Y', -14 * q * h / 85 * f), ('X', -h * f)); turn(rig, 'calf_' + s, ('X', k * f))
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); bd, rig = mh.build('hero', mh.HERO, 1.76); b = body(rig); return bd, rig, b
def sim(name):
    bd, rig, b = setup(); m, pin, G = cut(b); m.skin(b, 25); h, k = POS[name]; sc = bpy.context.scene; col = bpy.context.collection
    ob = make('pants', m, rig, [], col, width=0); g = ob.vertex_groups.new(name='pin'); [g.add([int(i)], 1., 'REPLACE') for i in np.nonzero(pin)[0]]
    ob.shape_key_add(name='Basis'); kb = ob.shape_key_add(name='gather'); kb.data.foreach_set('co', G.ravel()); kb.value = 0; kb.keyframe_insert('value', frame=1); kb.value = 1; kb.keyframe_insert('value', frame=30)
    pb = [rig.pose.bones[x] for x in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r')]
    for f, q in ((1, 0), (26, 0), (38, .25), (50, .5), (62, .75), (74, 1)):
        leg_pose(rig, h, k, q); [p.keyframe_insert('rotation_quaternion', frame=f) for p in pb]
    # body as a slightly thicker collider, legs and hips only
    keep = [i for i in range(len(b.V)) if b.V[i, 2] < 1.12 and abs(b.V[i, 0]) < .3]; c = clean(M(b.V, [f for f in b.F if all(b.V[i, 2] < 1.1 and abs(b.V[i, 0]) < .27 for i in f)], b.W)); c = subdiv(c); co = make('col', c, rig, [], col, width=0)
    cm = co.modifiers.new('c', 'COLLISION'); co.collision.thickness_outer = .005; co.collision.cloth_friction = 12
    bpy.data.objects.remove(bd)
    cl = ob.modifiers.new('cloth', 'CLOTH'); s = cl.settings; s.quality = 9; s.mass = .35; s.air_damping = 3; s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 9; s.bending_stiffness = .55; s.bending_damping = 1.; s.tension_damping = s.compression_damping = 8; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    cs = cl.collision_settings; cs.use_collision = True; cs.distance_min = .003; cs.collision_quality = 4; cs.use_self_collision = True; cs.self_distance_min = .006; cs.self_friction = 5
    N = 110; sc.frame_start = 1; sc.frame_end = N; cl.point_cache.frame_end = N; import time; t0 = time.time()
    for f in range(1, N + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg).data; X = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', X); X = X.reshape(-1, 3)
    B = np.array([np.array(rig.pose.bones[x].matrix @ rig.data.bones[x].matrix_local.inverted()) for x in BONES]); os.makedirs(D_, exist_ok=True); np.savez(f'{D_}/pants_{name}.npz', X=X, B=B, W=m.W, V=m.V); print('SIM', name, len(X), 'z', X[:, 2].min(), X[:, 2].max(), 'sec', round(time.time() - t0))
def strengthen(m, X, k=.50, it=24):
    """clean small wrinkles away, make the big folds bigger"""
    q = M(X, m.F, m.W); zc = X
    a = smooth_vals(q, X, 5); lo = smooth_vals(q, X, it); d = a - lo; keep = m.a['keep'][:, None]; Y = X * keep + (a + d * k) * (1 - keep)
    # the fly stays calm: wide smoothing in front of the crotch
    V0 = m.V; w = np.exp(-(V0[:, 0] / .070) ** 4) * sm(-V0[:, 1], -.10, -.03) * sm(V0[:, 2], .72, .77) * sm(-V0[:, 2], -.975, -.94); s = smooth_vals(q, Y, 90, keep=np.maximum(m.a['keep'], 1 - np.minimum(1, w * 2.2))); return Y * (1 - w[:, None]) + s * w[:, None]
def load(b, names):
    """rest mesh and shape key offsets (in the rest frame of the skeleton)"""
    m, pin, G = cut(b); R = {n: np.load(f'{D_}/pants_{n}.npz') for n in POS if os.path.exists(f'{D_}/pants_{n}.npz')}; w_ = R['rest']['W'].astype(np.float32); m.W = np.zeros((len(m.V), len(BONES)), np.float32); m.W[:, [BI[x] for x in names]] = w_; z0 = m.V[:, 2]; m.a['keep'] = pin.copy(); W = w_ / w_.sum(1, keepdims=True)
    rest = strengthen(m, R['rest']['X'], .15, 48); out = {}
    for n, r in R.items():
        if n == 'rest': continue
        X = strengthen(m, r['X']); Mx = np.einsum('vb,bij->vij', W, r['B']); A3 = Mx[:, :3, :3]; p = X - Mx[:, :3, 3]; lam = .03
        rhs = np.einsum('vji,vj->vi', A3, p) + lam * rest; Q = np.einsum('vji,vjk->vik', A3, A3) + lam * np.eye(3); x = np.linalg.solve(Q, rhs[..., None])[..., 0]; d = x - rest; l = np.linalg.norm(d, axis=1); d *= (np.minimum(l, .12) / np.maximum(l, 1e-9))[:, None]; out[n] = smooth_vals(m, d, 1)
    m.V = rest; side = sm(rest[:, 0], -.05, .05); keys = {}
    for n, d in out.items(): keys[n + '_l'] = d * side[:, None]; keys[n + '_r'] = d * (1 - side)[:, None]
    ks = list(keys); 
    for n in ks:
        for i in range(3): m.a[f'k_{n}_{i}'] = keys[n][:, i]
    m = subdiv(m); K = {n: np.stack([m.a.pop(f'k_{n}_{i}') for i in range(3)], 1) for n in ks}; path = drawn(m); m.a.pop('keep'); return strokes(m, K, path)
def drawn(m):
    """long folds as an artist places them: each starts sharp at a point of tension and fades out. Same set on both legs, not quite equal"""
    N = m.normals(); V = m.V; sx = np.where(V[:, 0] >= 0, 1., -1.); x = np.abs(V[:, 0]); z = V[:, 2]; cx = interp(z, [.07, .513, .936], [.200, .154, .112]); cy = interp(z, [.07, .30, .513, .936], [-.006, .004, -.022, -.012])
    a = np.degrees(np.arctan2(V[:, 1] - cy, x - cx)); a = np.where(a > 200 - 1e-6, a - 360, a)            # 0 outside, -90 front, 90 back, 180 inside
    F = [  # start (angle, z), end, width m, height m
        ((-128, .845), (-38, .700), .013, .0100), ((-134, .820), (-62, .615), .013, .0095), ((-20, .915), (-78, .770), .013, .0080), ((14, .900), (-12, .700), .014, .0085),
        ((-150, .545), (-70, .500), .010, .0085), ((-150, .520), (-52, .445), .011, .0090), ((-48, .565), (-104, .600), .011, .0070), ((-46, .490), (-100, .420), .011, .0070),
        ((110, .840), (36, .690), .014, .0095), ((128, .800), (62, .600), .013, .0085), ((72, .530), (124, .470), .011, .0080), ((64, .495), (108, .420), .011, .0070), ((150, .60), (120, .74), .011, .0070)]
    d = np.zeros(len(V)); path = []
    for i, ((a0, z0), (a1, z1), w, h) in enumerate(F):
        for s in (1, -1):
            j = .012 * math.sin(i * 2.3 + s); r = .10; p0 = A(math.radians(a0) * r, z0 + j); p1 = A(math.radians(a1 + 6 * s * math.cos(i * 1.7)) * r, z1 - j); u = p1 - p0; L = np.linalg.norm(u); u /= L; n = A(-u[1], u[0]); da = (np.radians(a) - p0[0] / r + np.pi) % (2 * np.pi) - np.pi; R = np.stack([da * r, z - p0[1]], 1)
            t = (R @ u) / L; q = R @ n - .10 * L * np.sin(np.pi * np.clip(t, 0, 1)); ww = 1.6 * w * (.6 + .8 * np.clip(t, 0, 1)); g = np.where(q > 0, np.exp(-(q / (ww * 1.5)) ** 2), np.exp(-(q / (ww * .55)) ** 2)) - .55 * np.exp(-((q + ww * 1.25) / (ww * .8)) ** 2)
            k = np.linspace(.01, .50 + .12 * math.sin(i * 3.1 + s), 26); o_ = .10 * L * np.sin(np.pi * k) - 1.6 * w * (.6 + .8 * k) * 1.05
            P2 = p0 + np.outer(k * L, u) + np.outer(o_, n); path.append((s, P2[:, 0] / r, P2[:, 1], h / .0100))
            d += (sx == s) * h * .80 * g * sm(t, -.04, .10) * (1 - sm(t, .45, 1.05))
    m.V = V + N * (d * (1 - m.a['keep']))[:, None]; return path
def strokes(m, K, path):
    """ink strokes in the valleys of the long folds; they carry skin and shape keys of the cloth under them"""
    bv = m.bvh(); ms = [m]; ex = {n: [d] for n, d in K.items()}
    for s, an, z, w in path:
        P = []; T = []; B = []
        for a, zz in zip(an, z):
            c = Vector((s * float(interp(zz, [.07, .513, .936], [.200, .154, .112])), float(interp(zz, [.07, .30, .513, .936], [-.006, .004, -.022, -.012])), zz)); q, nn, k, _ = bv.ray_cast(c, Vector((s * math.cos(a), math.sin(a), 0)))
            if q is None or abs(q.x) < .012: continue
            t = m._t[k]; P.append(np.array(q) + np.array(nn) * .0006 * (1 if nn.dot(q - c) > 0 else -1)); T.append(t); B.append(bary(np.array(q), *m.V[t]))
        if len(P) < 8: continue
        l = polyline(np.array(P), 1.25 * w, .55, W=np.array([b @ m.W[t] for t, b in zip(T, B)])); x = np.linspace(0, 1, len(P)); l.a['ln'] = 1.25 * w * np.minimum(sm(x, -.02, .14), 1 - .92 * sm(x, .35, 1)); ms.append(l)
        for n in K: ex[n].append(np.array([b @ K[n][t] for t, b in zip(T, B)]))
    return join(ms), {n: np.concatenate(v) for n, v in ex.items()}
if __name__ == '__main__' and '--' in sys.argv and os.path.basename(sys.argv[sys.argv.index('-P') + 1]) == 'pants.py': sim(sys.argv[sys.argv.index('--') + 1])
