"""The red sock as thick wool: springs in the knit, bending, and springs between front and back (own solver, small steps).
  blender -b -t 1 -P wool.py -- <case> <out.npz>
cases: tip (lies over the Heron's fingertip), hang (one pin, calm air), wind (one pin, strong wind)
P[frame, (sock.RS+1)*sock.CS, 3]; origin: tip = top front of the pad (world axes), hang/wind = pinned point on the rope (rope along x)."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sock
CS, RS = 24, 46
GRIP = 2.4                              # wet rough wool on cracked rubber: it catches
SET = [float(k) for k in os.environ.get('SET', '.12,.02,.03,-65').split(',')]       # sock on the pad: back from the nose, cuff behind that point, heel side


def grid(thick=.0065):
    R, L = sock.rest(CS, RS, thick)
    R[-1] = R[-1].mean(0) + (R[-2] - R[-2].mean(0)) * .6
    return R.reshape(-1, 3)


def springs(X):
    """(i, j, rest, softness) in groups whose points do not repeat."""
    I = lambda r, c: r * CS + c % CS
    A = []
    def add(r0, c0, r1, c1, soft): A.append((I(r0, c0), I(r1, c1), soft))
    for r in range(RS + 1):
        for c in range(CS):
            add(r, c, r, c + 1, 2e-5)
            if r < RS: add(r, c, r + 1, c, 1e-5); add(r, c, r + 1, c + 1, 2e-4); add(r, c + 1, r + 1, c, 2e-4)
            if r < RS - 1: add(r, c, r + 2, c, 6e-3)
            if r < RS - 4: add(r, c, r + 5, c, 2.5e-2)
            add(r, c, r, c + 2, 6e-3)
            if 0 < c < CS // 2: add(r, c, r, CS - c, 2e-3)
    A = np.array(A)
    i, j = A[:, 0].astype(int), A[:, 1].astype(int)
    rest = np.linalg.norm(X[i] - X[j], axis=1)
    order = np.random.default_rng(1).permutation(len(A))
    used, group = [], np.zeros(len(A), int)
    for k in order:
        for g, u in enumerate(used):
            if i[k] not in u and j[k] not in u:
                u.add(i[k]); u.add(j[k]); group[k] = g; break
        else:
            used.append({i[k], j[k]}); group[k] = len(used) - 1
    return [(i[m], j[m], rest[m], A[m, 2]) for m in (group == g for g in range(len(used)))]


def wind_at(P, t, power, rough):
    """Air speed (m/s): mostly along -y (away from the storm at +y), with travelling waves."""
    a = np.stack([np.sin(P[:, 0] * 9 + t * 11) + np.sin(P[:, 2] * 14 - t * 17 + 1), np.sin(P[:, 0] * 6 - t * 7 + 2) + np.sin(P[:, 2] * 11 + t * 13), np.sin(P[:, 1] * 12 + t * 9) + np.sin(P[:, 0] * 8 + t * 19)], 1) * .5
    g = 1 + .35 * math.sin(t * 2.3) + .2 * math.sin(t * 5.1 + 1)
    return np.array([-.25, -1., .10]) * power * g + a * rough


def run(case, out, frames=None, sub=24, tip=None, keep=2):
    X = grid()
    n = len(X)
    G = springs(X)
    F = np.array([(r * CS + c, r * CS + (c + 1) % CS, (r + 1) * CS + (c + 1) % CS, (r + 1) * CS + c) for r in range(RS) for c in range(CS)])
    w = np.full(n, 1.)
    v = np.repeat(np.arange(RS + 1) / RS, CS)
    wind = {'hang': (.5, .3), 'wind': (8., 3.), 'tip': (1.2, .6)}[case]
    tree = None
    if case == 'tip':
        from mathutils.bvhtree import BVHTree
        TP, TF = tip if tip is not None else pad()
        tree = BVHTree.FromPolygons([tuple(p) for p in TP], [tuple(int(k) for k in f) for f in TF])
        a, b = math.radians(SET[3]), math.radians(SET[3] + 90)
        al, sd = np.array([math.cos(a), math.sin(a), 0]), np.array([math.cos(b), math.sin(b), 0])
        ax = np.array([math.cos(math.radians(-13)), math.sin(math.radians(-13)), 0])
        front = np.array(TP)[np.argmax(np.array(TP) @ ax)]
        lay = front - ax * SET[0] - al * SET[1] - sd * SET[2]
        lay[2] = max(p[2] for p in TP if np.hypot(*(np.array(p[:2]) - lay[:2])) < .06)
        P = lay + al * (-X[:, 2:3]) + sd * X[:, 0:1] + np.array([0, 0, -1.]) * X[:, 1:2] + np.array([0, 0, .016])
        P[:, 2] += .02 * np.maximum(0, -X[:, 2] - .08)
        frames = frames or 240
    else:
        c0 = X[v < 1e-9].mean(0)
        P = X - c0 + np.array([0, -.0125, .012])
        near = np.exp(-(P[:, 0] / .018) ** 2 - ((P[:, 2] - .004) / .024) ** 2)
        P[:, 1] = -.0088 * near - .0125 * (1 - near) + (P[:, 1] + .0125) * (1 - .82 * near)
        w[(np.abs(P[:, 0]) < .009) & (P[:, 2] > -.012)] = 0
        frames = frames or 240
    m = .046 / n
    V = np.zeros_like(P)
    h = 1 / 60 / sub
    seq, t = [], 0.
    hit = np.zeros(n, bool)
    N, Q = np.zeros_like(P), np.zeros_like(P)
    for f in range(frames):
        if tree:                                       # nearest surface piece, once per quarter picture is plenty
            pass
        for s in range(sub):
            t += h
            if tree and s % 6 == 0:
                for k in range(n):
                    q, nn, _, d = tree.find_nearest(P[k], .05)
                    hit[k] = q is not None
                    if q is not None:
                        Q[k], N[k] = q, nn
            q = P.reshape(RS + 1, CS, 3)
            e1, e2 = np.roll(q, -1, 1) - np.roll(q, 1, 1), np.gradient(q, axis=0) * 2
            nn = np.cross(e1, e2).reshape(-1, 3) * .25                      # area normal
            rel = wind_at(P, t, *wind) - V
            force = .5 * 1.2 * 1.1 * (np.abs((nn * rel).sum(1)) / np.maximum(np.linalg.norm(nn, axis=1), 1e-9))[:, None] * nn * np.sign((nn * rel).sum(1))[:, None] * .5
            V += h * (w[:, None] * (force / m + np.array([0, 0, -9.81])) - V * .55)
            old = P.copy()
            P = P + V * h * w[:, None]
            for i, j, rest, soft in G:
                d = P[i] - P[j]
                ln = np.sqrt((d * d).sum(1)) + 1e-9
                ws = w[i] + w[j]
                lam = (ln - rest) / (ws + soft * 1e-3 * .0004 / (h * h) / m * 1e-1 + 1e-12)
                d *= (lam / ln)[:, None]
                P[i] -= d * w[i][:, None]
                P[j] += d * w[j][:, None]
            if tree:
                dist = ((P - Q) * N).sum(1) - .0022
                c = hit & (dist < 0)
                P[c] -= dist[c][:, None] * N[c]
                mv = P[c] - old[c]
                tn = mv - (mv * N[c]).sum(1)[:, None] * N[c]
                lt = np.linalg.norm(tn, axis=1, keepdims=True)
                P[c] -= tn * np.minimum(1, GRIP * (np.abs(dist[c])[:, None] + 9.81 * h * h * 3) / np.maximum(lt, 1e-9))
            else:                                          # the rope behind the cuff
                d = P[:, 1:] * (w > 0)[:, None]
                ln = np.sqrt((d * d).sum(1))
                c = (ln < .0066) & (w > 0)
                P[c, 1:] += d[c] / ln[c][:, None] * (.0066 - ln[c])[:, None]
            V = (P - old) / h
            sp = np.linalg.norm(V, axis=1, keepdims=True)
            V *= np.minimum(1, 12 / np.maximum(sp, 1e-9))
            # inner friction of the wool: neighbours calm each other
            vq = V.reshape(RS + 1, CS, 3)
            av = (np.roll(vq, 1, 1) + np.roll(vq, -1, 1) + np.concatenate([vq[:1], vq[:-1]]) + np.concatenate([vq[1:], vq[-1:]])) * .25
            V += (av.reshape(-1, 3) - V) * .10 * w[:, None]
        if f % keep == keep - 1:
            seq.append(P.copy())
    uu, vv = np.tile(np.arange(sock.CS) / sock.CS, sock.RS + 1), np.repeat(np.arange(sock.RS + 1) / sock.RS, sock.CS)
    fine = np.array([sock.on_surface(q.reshape(RS + 1, CS, 3), uu, vv) for q in seq])
    np.savez_compressed(out, P=fine.astype('f'))
    e = P
    st = np.concatenate([np.sqrt(((P[i] - P[j]) ** 2).sum(1)) / r for i, j, r, s in G for ok in [s < 1e-4] if ok.any() for i, j, r in [(i[ok], j[ok], r[ok])]])
    print('WOOL', case, 'x', e[:, 0].min().round(3), e[:, 0].max().round(3), 'y', e[:, 1].min().round(3), e[:, 1].max().round(3), 'z', e[:, 2].min().round(3), e[:, 2].max().round(3),
          'mm/picture', (np.abs(seq[-1] - seq[-2]).max() * 1000 / keep).round(2), 'stretch', st.min().round(3), st.max().round(3), 'nan', bool(np.isnan(P).any()))


def pad(az=-13., up=8., w=.17, t=.145, L=1.1, nose=.20):
    """Stand-in for the Heron's fingertip until its real shape is there: round section, egg-shaped nose; top front is the origin."""
    from mathutils import Matrix
    n, m = 44, 48
    P = []
    for i in range(n):
        s = i / (n - 1)
        a = max(0., (s - .3) / .7) * math.pi / 2
        z, k = (-L + (L - nose) * s / .3, 1.) if s < .3 else (-nose + nose * math.sin(a), math.cos(a) ** .8)
        P += [(z, w * k * math.cos(2 * math.pi * j / m), t * k * math.sin(2 * math.pi * j / m)) for j in range(m)]
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    R = np.array(Matrix.Rotation(math.radians(az), 3, 'Z') @ Matrix.Rotation(-math.radians(up), 3, 'Y'))
    P = np.array(P) @ R.T
    top = P[(P @ R[:, 0]) > -.16]
    return P - top[np.argmax(top[:, 2])], F


def look(case, npz, out, *v_):
    import kit
    sc = kit.fresh()
    K = kit.Kit(1, 'T')
    sock.knit(np.load(npz)['P'][-1], 'sock', wet=.5 if case == 'tip' else 0.)
    if case == 'tip':
        P, F = pad()
        if v_:
            d = np.load('/work/atease/heron/tip_catch.npz'); P, F = d['P'] - np.array([-18, -26, 12.8]), d['F'].tolist()
        p = K.part('tip'); p.add(P.tolist(), F, 'rubber', smooth=True); p.done()
        views = {'a': ((.6, -1.2, -.10), (-.25, .1, .02), 28), 'b': ((.42, -1.2, -.37), (.0, -.03, -.04), 50)}
        az = 200
    else:
        import laundry
        laundry.rope('r', np.stack([np.linspace(-1, 1, 50), np.zeros(50), np.zeros(50)], 1))
        r = sock.clothespin(K, 'pin', 1.45, (0, -.0045, -.018)); r.rotation_euler = (0, 0, math.pi / 2)
        views = {'a': ((.12, -.9, -.08), (.03, 0, -.17), 50), 'b': ((.62, -.6, .05), (.03, 0, -.17), 50)}
        az = 215
    kit.daylight(sc, 24, az)
    for v, (pos, tar, lens) in views.items():
        kit.shoot(f'{out}_{case}_{v}.png', pos, tar, lens, (1200, 900), 64)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'look':
        look(*a[1:])
    else:
        t0 = time.time()
        real = '/work/atease/heron/tip_catch.npz'
        tip = None
        if a[0] == 'tip' and os.path.exists(real) and 'proxy' not in a:
            d = np.load(real)
            tip = d['P'] - np.array([-18, -26, 12.8]), d['F']
            print('real fingertip')
        run(a[0], a[1], tip=tip)
        print('seconds', round(time.time() - t0, 1))
