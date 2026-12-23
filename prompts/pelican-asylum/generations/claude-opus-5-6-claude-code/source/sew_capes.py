"""Solve an orderly's cape and apron over the film's own walk, and keep it for capes.Moving.
  blender -b --factory-startup -P sew_capes.py -- <a|b> <walk|cell> [subs=24] [from= to=] [out=cache|shared]
Everything it needs comes from motion.party(t): the body, the legs, the wings through the arm slits, the other birds. Run
it four times: a and b, walk and cell."""
import ctypes, math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'src')]
import numpy as np
from mathutils import Vector
import clothc
from assets import capes, geo, motion, orderly, render
from assets.pelican import BODY, SHAPE, STAND, Pelican, body_matrix, leg_points, rigid, skeleton
import shots

arg = sys.argv[sys.argv.index('--') + 1:]
o = dict(a.split('=') for a in arg if '=' in a)
kind, span = [a for a in arg if '=' not in a][:2]
FPS, SUBS, WARM = 60, int(o.get('subs', 24)), 90
clock = time.time()


def say(*a):
    print('built %s %s %5.1f s ' % (kind, span, time.time() - clock), *a, flush=True)


def bare(kind):
    """The bird only as far as its skin, wearing the cloth."""
    class Bare(Pelican):
        def __init__(self):
            pass
    spec, b = orderly.SPECS[kind], Bare()
    b.shape = dict(SHAPE, **orderly.GUARD)
    b.body_table, b.name, b.jacketed, b.seed = BODY, 'bare', True, spec['seed']
    b.scruff, b.detail, b.lod, b.closeup, b.macro, b.morphs, b.parts, b.worn = 0.8, 1.0, 1, False, False, [], [], []
    b.p = dict(STAND, **spec['carriage'])
    b.root = geo.empty('bare', None)
    b._frames()
    b.bind, b.neck_pts = skeleton(b.p)
    b.muzzle_obs = []
    b._skin()
    return b, orderly.Garb(b, spec), spec


def distance_grid(solid, h=0.008, margin=0.05):
    v, tris = solid
    tree = geo.bvh(v, tris)
    lo, hi = v.min(axis=0) - margin, v.max(axis=0) + margin
    n = np.ceil((hi - lo) / h).astype(int) + 1
    out = np.empty(n, np.float32)
    find = tree.find_nearest
    for i in range(n[0]):
        for j in range(n[1]):
            x, y = lo[0] + i * h, lo[1] + j * h
            for k in range(n[2]):
                q = Vector((x, y, lo[2] + k * h))
                p, nor, _, d = find(q)
                out[i, j, k] = d if (q - p).dot(nor) >= 0 else -d
    return out, lo, h


def constraints(pats):
    """Both sheets in one list: threads across, down and on the bias, bending both ways, and how far each point can be from
    where its column is sewn on."""
    E, EA, B, T, TL, tris, first = [], [], [], [], [], [], 0
    lengths = []
    for name, pat, rows, cols in pats:
        q, v = pat['quads'], pat['v']
        edges = np.unique(np.sort(np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), axis=1), axis=0)
        bias = np.vstack([q[:, [0, 2]], q[:, [1, 3]]])
        E += [edges + first, bias + first]
        EA += [np.zeros(len(edges)), np.full(len(bias), 2.0e-2)]
        # straight on through a point: the far ends of two threads that meet there, not across a slit
        back = pat.get('back', np.arange(len(v)))
        r, c = back // cols, back % cols
        near = [[] for _ in range(len(v))]
        for a, b in edges:
            near[a].append(b)
            near[b].append(a)
        for m in range(len(v)):
            for axis in (r, c):
                other = c if axis is r else r
                ends = [k for k in near[m] if other[k] == other[m]]
                lo, hi = [k for k in ends if axis[k] < axis[m]], [k for k in ends if axis[k] > axis[m]]
                if lo and hi:
                    B.append((lo[0] + first, m + first, hi[0] + first))
        P = v[:rows * cols].reshape(rows, cols, 3)
        pinned = pat['pin'][:rows * cols].reshape(rows, cols) > 0.9
        base = int(np.max(np.where(pinned.all(axis=1))[0]))
        s = np.vstack([np.zeros((1, cols)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)])
        for m in range(len(v)):
            if r[m] > base:
                T.append((m + first, base * cols + c[m] + first))
                TL.append((s[r[m], c[m]] - s[base, c[m]]) * 1.004)
        tris += [q[:, [0, 1, 2]] + first, q[:, [0, 2, 3]] + first]
        first += len(v)
    return np.vstack(E), np.concatenate(EA), np.array(B), np.array(T), np.array(TL), np.vstack(tris)


def kinematics(b, spec, times):
    """Per time: the body's matrix from bind to world, and every solid thing the cloth can meet, as capsules in the world."""
    name = 'orderly_' + kind
    inv_bind = np.linalg.inv(rigid(b.rb, b.c))
    W, caps, floor, wind, heads, roots = [], [], [], [], [], []
    holds = {s: b.from_body(orderly.slit_points(s)) for s in (1, -1)}
    for t in times:
        party = motion.party(float(t))
        st = party[name]
        p = dict(STAND, **st['pose'])
        k, h = st.get('scale', spec['scale']), math.radians(st['heading'])
        root = np.eye(4)
        root[:3, :3] = np.array(((math.cos(h), -math.sin(h), 0), (math.sin(h), math.cos(h), 0), (0, 0, 1))) * k
        root[:3, 3] = (st['x'], st['y'], st.get('z', 0.0))
        rb = body_matrix(p)
        M = rigid(rb, np.array(p['body'])) @ inv_bind
        W.append((root @ M)[:3])
        at = lambda q: root[:3, :3] @ np.asarray(q) + root[:3, 3]
        row = []
        for i in (0, 1):
            hip, knee, ankle, foot, rf = leg_points(p, i)
            toes = foot + rf @ np.array((0.105, 0, -0.012))
            for a, z, ra, rz in ((hip, knee, 0.062, 0.050), (knee, ankle, 0.046, 0.034), (ankle, foot, 0.030, 0.026), (foot, toes, 0.024, 0.034)):
                row.append((*at(a), *at(z), ra * k, rz * k))
        grips = {g[0]: g for g in st.get('grips', ()) if g[3] > 0.02}
        for s in (1, -1):
            g = grips.get(s)
            if g is None:
                row += [(0,) * 8] * 7
                continue
            q = orderly.arm_lines(s, holds[s] @ M[:3, :3].T + M[:3, 3], np.array(g[1]), rb, g[2] == 'work', g[3])
            (A, E, Z), (R, L, U, _) = q['lead'], q['low']
            mid = [(A + R) / 2, (E + L) / 2, (Z + U) / 2]
            for a, z, ra, rz in ((A, E, .030, .028), (E, Z, .028, .022), (Z, q['end'], .022, .014), (R, L, .016, .016),
                                 (L, U, .016, .014), (mid[0], mid[1], .034, .030), (mid[1], mid[2], .030, .022)):
                grown = k * float(motion.smooth(0.0, 0.45, g[3]))
                row.append((*at(a), *at(z), ra * grown, rz * grown))
        for other in ('ours', 'strapped'):
            q = party.get(other)
            if q is None:
                row.append((0,) * 8)
                continue
            pp = dict(STAND, **q['pose'])
            c, rr = np.array(pp['body']), body_matrix(pp)
            row.append((*motion.to_world(q, c + rr @ np.array((-0.15, 0, 0))), *motion.to_world(q, c + rr @ np.array((0.13, 0, 0.03))),
                        0.150 * q['scale'], 0.140 * q['scale']))
        caps.append(row)
        floor.append(st.get('z', 0.0))
        heads.append(st['heading'])
        roots.append((st['x'], st['y'], st.get('z', 0.0)))
        # the storm comes in gusts from the left of the road, and dies in the doorway
        out = 1 - motion.smooth(-1.4, 0.5, st['y'])
        gust = 2.7 + 1.5 * math.sin(1.31 * t + 0.6) + 1.1 * math.sin(2.9 * t + 2.0) + 0.7 * math.sin(7.3 * t)
        turn = 0.35 * math.sin(0.83 * t) + 0.2 * math.sin(2.1 * t + 1.0)
        wind.append((out * gust * math.cos(turn + 0.32), out * gust * math.sin(turn + 0.32), 0.15 * out * gust * math.sin(4.1 * t)))
    f32 = lambda a: np.ascontiguousarray(np.array(a, float), np.float32)
    np.savez_compressed(os.path.join(HERE, 'logs', 'kin_%s_%s.npz' % (b.jacket_key, span)), W=f32(W), caps=f32(caps), t0=times[0], heading=f32(heads), root=f32(roots),
                        quads_cape=b.cape_quads, quads_apron=b.apron_quads)
    return np.array(W), f32(caps), f32(floor), f32(wind)


F, I = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int)


class Job(ctypes.Structure):
    _fields_ = [('n', ctypes.c_int)] + [(k, F) for k in ('X', 'Vel', 'w', 'mass', 'pin', 'area')] + [
        ('ne', ctypes.c_int), ('E', I), ('EL', F), ('EA', F), ('nb', ctypes.c_int), ('B', I), ('BL', F), ('BA', F),
        ('nt', ctypes.c_int), ('T', I), ('TL', F), ('ntri', ctypes.c_int), ('Tri', I), ('nf', ctypes.c_int), ('W', F), ('Wi', F),
        ('ncap', ctypes.c_int), ('Cap', F), ('sdf', F), ('gx', ctypes.c_int), ('gy', ctypes.c_int), ('gz', ctypes.c_int)] + [
        (k, ctypes.c_float) for k in ('ox', 'oy', 'oz', 'h', 'scale', 'gap')] + [('wind', F), ('floorz', F)] + [
        (k, ctypes.c_float) for k in ('wall_x', 'wall_y0', 'wall_y1', 'wall_gap0', 'wall_gap1')] + [
        ('subs', ctypes.c_int)] + [(k, ctypes.c_float) for k in ('thick', 'fric', 'floorfric', 'smooth', 'damp', 'dt_frame')] + [
        ('nself', ctypes.c_int), ('Rest', F), ('arm0', ctypes.c_int), ('arm1', ctypes.c_int), ('armstep', ctypes.c_float)]


def solver():
    src = os.path.join(HERE, 'logs', 'cloth_%d.c' % os.getpid())
    os.makedirs(os.path.dirname(src), exist_ok=True)
    open(src, 'w').write(clothc.SOURCE)
    lib = src[:-2] + '.so'
    subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', lib, '-lm'], check=True)
    f = ctypes.CDLL(lib).solve
    f.argtypes = [ctypes.POINTER(Job), F]
    return f


def main():
    render.clear()
    b, garb, spec = bare(kind)
    scale = spec['scale']
    say('cut: cape %d, apron %d points' % (len(garb.cape['v']), len(garb.apron['v'])))
    grid, lo, h = distance_grid(garb.solid)
    say('solid %s' % (grid.shape,))
    pats = [('cape', garb.cape, orderly.ROWS, orderly.COLS), ('apron', garb.apron, orderly.APRON_ROWS, orderly.APRON_COLS)]
    rest = np.vstack([p['v'] for _, p, _, _ in pats])
    hung = garb.hung or {n: p['v'] for n, p, _, _ in pats}
    start = np.vstack([hung[n] for n, _, _, _ in pats])
    pin = np.concatenate([p['pin'] for _, p, _, _ in pats]) > 0.5
    # the apron's belt holds it all the way round
    nc = len(garb.cape['v'])
    z = np.linspace(0.560, spec['hem'] + 0.035, orderly.APRON_ROWS)
    waist = int(np.argmin(np.abs(z - 0.385)))
    pin[nc + (waist - 1) * orderly.APRON_COLS: nc + (waist + 2) * orderly.APRON_COLS] = True
    E, EA, B, T, TL, tris = constraints(pats)
    area = np.zeros(len(rest))
    a, c, d = (rest[tris[:, k]] for k in range(3))
    each = np.linalg.norm(np.cross(c - a, d - a), axis=1) / 6 * scale ** 2
    for k in range(3):
        np.add.at(area, tris[:, k], each)
    heavy = np.where(np.arange(len(rest)) < nc, 1.05, 0.65)               # wet waxed canvas and wet drill, kg a square metre
    mass = np.maximum(area, 0.3 * np.median(area)) * heavy
    edge = np.concatenate([p['edge'] for _, p, _, _ in pats])
    mass *= 1 + 0.6 * (edge < 0.012)                                        # hems are doubled over
    w = np.where(pin, 0.0, 1 / mass)
    EL = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1) * scale
    second = rest[B[:, 0]] + rest[B[:, 2]] - 2 * rest[B[:, 1]]
    BL = np.linalg.norm(second, axis=1) * scale * 0.9
    span_len = (np.linalg.norm(rest[B[:, 0]] - rest[B[:, 1]], axis=1) + np.linalg.norm(rest[B[:, 2]] - rest[B[:, 1]], axis=1)) / 2 * scale
    stiff = np.where(B[:, 1] < nc, 7.0e-4, 2.5e-4)                          # bending rigidity, N m
    BA = span_len ** 3 / (stiff * 0.014)
    t0, t1 = capes.SPANS[span]
    t0, t1 = float(o.get('from', t0)), float(o.get('to', t1))
    times = t0 + np.arange(int(round((t1 - t0) * FPS)) + 1) / FPS
    b.jacket_key, b.cape_quads, b.apron_quads = garb.key, garb.cape['quads'], garb.apron['quads']
    W, caps, floor, wind = kinematics(b, spec, times)
    say('%d frames of walk, %d solids' % (len(times), caps.shape[1]))
    still = lambda A: np.concatenate([np.repeat(A[:1], WARM, axis=0), A])
    W, caps, floor, wind = still(W), still(caps), still(floor), still(wind)
    full = np.concatenate([W, np.tile(np.array([[[0, 0, 0, 1.0]]]), (len(W), 1, 1))], axis=1)
    Wi = np.linalg.inv(full)[:, :3]
    X = (start @ W[0][:, :3].T + W[0][:, 3])
    X[:, 2] = np.maximum(X[:, 2], floor[0] + 0.005)
    f32 = lambda q: np.ascontiguousarray(q, np.float32)
    i32 = lambda q: np.ascontiguousarray(q, np.int32)
    arrays = dict(X=f32(X), Vel=f32(np.zeros_like(X)), w=f32(w), mass=f32(mass), pin=f32(start), area=f32(area), E=i32(E), EL=f32(EL), EA=f32(EA),
                  B=i32(B), BL=f32(BL), BA=f32(BA), T=i32(T), TL=f32(TL * scale), Tri=i32(tris), W=f32(W), Wi=f32(Wi), Cap=caps, sdf=f32(grid),
                  wind=wind, floorz=floor, Rest=f32(rest * scale))
    arrays['Cap'], arrays['wind'], arrays['floorz'] = f32(caps), f32(wind), f32(floor)
    rng = np.random.default_rng(4)                                          # solved in no particular order, so nothing leans
    for a, others in (('E', ('EL', 'EA')), ('B', ('BL', 'BA'))):
        k = rng.permutation(len(arrays[a])) if a == 'B' else np.r_[np.arange(int((EA == 0).sum())), int((EA == 0).sum()) + rng.permutation(int((EA > 0).sum()))]
        for q in (a,) + others:
            arrays[q] = np.ascontiguousarray(arrays[q][k])
    c = shots.CORRIDOR
    J = Job(n=len(rest), ne=len(E), nb=len(B), nt=len(T), ntri=len(tris), nf=len(W), ncap=caps.shape[1], gx=grid.shape[0], gy=grid.shape[1],
            gz=grid.shape[2], ox=lo[0], oy=lo[1], oz=lo[2], h=h, scale=scale, gap=0.009, wall_x=c['half_width'] - 0.01, wall_y0=0.4,
            wall_y1=c['y1'] - 0.1, wall_gap0=shots.DAYDOOR[0] - 0.7, wall_gap1=shots.DAYDOOR[1] + 0.7, subs=SUBS, thick=0.0085, fric=0.35, floorfric=0.55,
            smooth=0.035, damp=0.25, dt_frame=1 / FPS, nself=1, arm0=8, arm1=22, armstep=0.0035)
    for name, ctype in Job._fields_:
        if ctype in (F, I):
            setattr(J, name, arrays[name].ctypes.data_as(ctype))
    out = np.empty((len(W), len(rest), 3), np.float32)
    say('solving %d points, %d threads, %d bends' % (len(rest), len(E), len(B)))
    solver()(ctypes.byref(J), out.ctypes.data_as(F))
    say('solved')
    out = out[WARM:]
    W, Wi, floor = W[WARM:], Wi[WARM:], floor[WARM:]
    bad = ~np.isfinite(out).all()
    L = np.linalg.norm(out[-1][E[:, 0]] - out[-1][E[:, 1]], axis=1)[EA == 0] / EL[EA == 0]
    step = np.linalg.norm(np.diff(out, axis=0), axis=2).max(axis=1)
    say('CHECK nan %s, stretch 1%% %.3f 99%% %.3f, fastest point %.1f m/s at %.2f s' % (bad, *np.percentile(L, (1, 99)), step.max() * FPS, times[int(step.argmax())]))
    local = np.einsum('fij,fnj->fni', Wi[:, :, :3].astype(np.float32), out) + Wi[:, None, :, 3].astype(np.float32)
    # a light smoothing over the sheet takes out what is smaller than a thread
    k = 0
    sheets = {}
    for n, p, _, _ in pats:
        m = len(p['v'])
        sheets[n] = relax_all(local[:, k:k + m], p['quads'], p['pin'] > 0.5)
        k += m
    say('smoothed')
    name = '%s_%s.npz' % (garb.key, span)
    path = os.path.join(capes.SHARED if o.get('out') == 'shared' else capes.HERE, name)
    worst, usual = capes.keep(os.path.abspath(path), t0, FPS, sheets, rank=int(o.get('rank', 170)))
    say('kept')
    say('DONE %s %.1f MB, kept to %.1f mm at worst, %.2f mm usually' % (name, os.path.getsize(path) / 1e6, worst * 1e3, usual * 1e3))


def relax_all(X, quads, pin):
    e = np.unique(np.sort(np.vstack([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]]), axis=1), axis=0)
    f, n, _ = X.shape
    deg = np.bincount(e.ravel(), minlength=n).astype(np.float32)
    # neighbours as a table, padded with the point itself
    order = np.argsort(np.r_[e[:, 0], e[:, 1]], kind='stable')
    a, b = np.r_[e[:, 0], e[:, 1]][order], np.r_[e[:, 1], e[:, 0]][order]
    slot = np.arange(len(a)) - np.r_[0, np.cumsum(np.bincount(a, minlength=n))][a]
    table = np.tile(np.arange(n)[:, None], (1, int(slot.max()) + 1))
    table[a, slot] = b
    pad = (table.shape[1] - deg)[:, None]
    X = X.copy()
    for sign in (0.45, -0.47):
        for i in range(0, f, 64):
            q = X[i:i + 64]
            s = q[:, table].sum(axis=2) - pad * q
            d = s / deg[:, None] - q
            d[:, pin] = 0
            X[i:i + 64] = q + sign * d
    return X


main()
