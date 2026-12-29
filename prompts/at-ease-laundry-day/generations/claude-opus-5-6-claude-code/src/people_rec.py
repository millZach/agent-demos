"""Recordings of real people (CMU motion capture, free for any use; BVH conversion by B. Hahne, from github.com/una-dinosauria/cmu-mocap).
  load(name) -> Rec: names, P (T, J, 3) joints in metres, R (T, J, 3, 3) world turns, fps, Z up. In the first picture of each file the person stands in a T.
  python people_rec.py sheet out.jpg take:from-to:n ...     stick figures from the side and the front
  python people_rec.py find haul|look                        moments that look like what we need"""
import glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get('PEOPLE_BVH', '/work/atease/people/bvh')
UNIT = .056444


def _rot(ax, a):
    c, s = np.cos(a), np.sin(a)
    R = np.zeros((len(a), 3, 3))
    i, j, k = {'X': (0, 1, 2), 'Y': (1, 2, 0), 'Z': (2, 0, 1)}[ax]
    R[:, i, i] = 1
    R[:, j, j] = R[:, k, k] = c
    R[:, j, k], R[:, k, j] = -s, s
    return R


class Rec:
    def __init__(s, name):
        s.name = name
        c = f'{DIR}/{name}.npz'
        if os.path.exists(c):
            z = np.load(c); s.P, s.R, s.rest, s.fps, s.floor = z['P'], z['R'], z['rest'], int(z['fps']), float(z['floor'])
            s.names, s.par = [str(x) for x in z['names']], [int(x) for x in z['par']]
        else:
            s.read(name)
            np.savez(c + '.tmp.npz', P=s.P.astype('f4'), R=s.R.astype('f4'), rest=s.rest, fps=s.fps, floor=s.floor, names=s.names, par=s.par); os.replace(c + '.tmp.npz', c)
        s.I = {n: k for k, n in enumerate(s.names)}
        s.n = len(s.P)

    def read(s, name):
        L = open(f'{DIR}/{name}.bvh', errors='ignore').read().split('\n')
        names, par, off, ch, st, i, cur = [], [], [], [], [], 0, 0
        while 'MOTION' not in L[i]:
            w = L[i].split()
            if w and w[0] in ('ROOT', 'JOINT'):
                names.append(w[1]); par.append(st[-1] if st else -1); cur = len(names) - 1
            elif w and w[0] == 'End':
                names.append(names[st[-1]] + '_end'); par.append(st[-1]); cur = len(names) - 1; ch.append([])
            elif w and w[0] == '{': st.append(cur)
            elif w and w[0] == '}': st.pop()
            elif w and w[0] == 'OFFSET': off.append([float(x) for x in w[1:4]])
            elif w and w[0] == 'CHANNELS': ch.append(w[2:])
            i += 1
        s.fps = round(1 / float(L[i + 2].split()[-1]))
        D = np.array([[float(x) for x in l.split()] for l in L[i + 3:] if l.strip()])
        T, J = len(D), len(names)
        R, P, c = np.zeros((T, J, 3, 3)), np.zeros((T, J, 3)), 0
        for j in range(J):
            r, p = np.broadcast_to(np.eye(3), (T, 3, 3)), np.tile(np.array(off[j]), (T, 1))
            for q in ch[j]:
                if q.endswith('position'): p[:, 'XYZ'.index(q[0])] = D[:, c]
                else: r = r @ _rot(q[0], np.radians(D[:, c]))
                c += 1
            if par[j] < 0: R[:, j], P[:, j] = r, p
            else: R[:, j] = R[:, par[j]] @ r; P[:, j] = P[:, par[j]] + np.einsum('tij,tj->ti', R[:, par[j]], p)
        C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
        s.P, s.R, s.names, s.par = P @ C.T * UNIT, C @ R @ C.T, names, par
        # rest: file's own zero pose (a T, facing -Y after the turn to Z up)
        O = np.array(off); Q = np.zeros((J, 3))
        for j in range(J):
            if par[j] >= 0: Q[j] = Q[par[j]] + O[j]
        s.rest = Q @ C.T * UNIT
        s.I = {n: k for k, n in enumerate(names)}
        s.floor = np.percentile(np.minimum(s.P[:, names.index('LeftToeBase'), 2], s.P[:, names.index('RightToeBase'), 2]), 5)

    def __getitem__(s, n): return s.P[:, s.I[n]]

    def body(s):
        """everything seen from the hips: x to the person's left, y backwards (faces -Y), z up from the floor"""
        a, b = s['LeftUpLeg'], s['RightUpLeg']
        x = (a - b) * [1, 1, 0]
        x /= np.linalg.norm(x, axis=1)[:, None]
        z = np.tile([0, 0, 1.], (s.n, 1))
        y = np.cross(z, x)
        c = (a + b) / 2 * [1, 1, 0] + [0, 0, s.floor]
        M = np.stack([x, y, z], 1)
        return np.einsum('tij,tkj->tki', M, s.P - c[:, None])


def limbs(rec): return [(p, j) for j, p in enumerate(rec.par) if p >= 0]


def draw(ax, rec, B, k, side=True):
    for p, j in limbs(rec):
        n = rec.names[j]
        c = '#c33' if n.startswith('Left') else '#36c' if n.startswith('Right') else '#222'
        if n.startswith('L') and 'Thumb' in n or 'Finger' in n: c = '#999'
        a, b = B[k, p], B[k, j]
        ax.plot([a[1] if side else -a[0], b[1] if side else -b[0]], [a[2], b[2]], c=c, lw=1.6)
    ax.plot([-.6, .6], [0, 0], c='#bbb', lw=.6)


def sheet(out, specs, cols=12):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cells = []
    for s in specs:
        q = s.split(':'); r = Rec(q[0]); B = r.body()
        a, b = (float(x) for x in q[1].split('-')) if len(q) > 1 and q[1] else (0, r.n / r.fps)
        for t in np.linspace(a, min(b, (r.n - 1) / r.fps), int(q[2]) if len(q) > 2 else cols): cells.append((r, B, int(t * r.fps)))
    rows = -(-len(cells) // cols)
    f, A = plt.subplots(rows * 2, cols, figsize=(cols * 1.5, rows * 3.4), squeeze=False)
    for a in A.ravel(): a.axis('off'); a.set_aspect('equal'); a.set_xlim(-.8, .7); a.set_ylim(-.1, 2.1)
    for i, (r, B, k) in enumerate(cells):
        draw(A[i // cols * 2, i % cols], r, B, k, True); draw(A[i // cols * 2 + 1, i % cols], r, B, k, False)
        A[i // cols * 2, i % cols].set_title(f'{r.name} {k / r.fps:.2f}', fontsize=7)
    plt.subplots_adjust(0, 0, 1, .98, 0, .05); plt.savefig(out, dpi=75); print(out, len(cells))


def features(r):
    """per picture, in body heights: hands before the shoulders, their height, lean of the trunk, bend of the knees ..."""
    B = r.body(); H = r.rest[:, 2].max() - r.rest[:, 2].min()
    g = lambda n: B[:, r.I[n]]
    sh = (g('LeftArm') + g('RightArm')) / 2
    hip = (g('LeftUpLeg') + g('RightUpLeg')) / 2
    d = sh - hip
    lean = np.degrees(np.arctan2(-d[:, 1], d[:, 2]))
    F = dict(L=(g('LeftHand') - sh) / H, R=(g('RightHand') - sh) / H, lean=lean, hipz=hip[:, 2] / H, fl=g('LeftFoot') / H, fr=g('RightFoot') / H)
    hd = r.R[:, r.I['Head']]; F['look'] = np.degrees(np.arcsin(np.clip(np.einsum('tij,j->ti', hd, [0, -1., 0])[:, 2], -1, 1)))
    F['speed'] = np.linalg.norm(np.gradient(g('LeftHand'), axis=0), axis=1) * r.fps
    return F


def find(kind, top=24):
    res = []
    for f in sorted(glob.glob(DIR + '/*.bvh')):
        n = os.path.basename(f)[:-4]
        try: r = Rec(n)
        except Exception as e: print('bad', n, e); continue
        F = features(r); q = 0
        if kind == 'haul':
            far = np.where(F['L'][:, 1] < F['R'][:, 1], 1, 0)
            a = np.where(far[:, None], F['L'], F['R']); b = np.where(far[:, None], F['R'], F['L'])      # a = hand further out
            q = np.linalg.norm((a - [0, -.27, -.03]) * [.6, 1, 1], axis=1) + np.linalg.norm((b - [0, -.15, -.08]) * [.6, 1, 1], axis=1)
            q = q + .012 * np.abs(F['lean'] - 14) + 2 * np.abs(F['hipz'] - .50) + .3 * np.abs(np.abs(F['fl'][:, 1] - F['fr'][:, 1]) - .15)
        if kind == 'help':                         # a child at the basket: one or both hands before the chest, head up
            a = np.minimum(np.linalg.norm((F['L'] - [.06, -.24, -.03]) * [.6, 1, 1], axis=1), np.linalg.norm((F['R'] - [-.06, -.24, -.03]) * [.6, 1, 1], axis=1))
            q = a + .008 * np.abs(F['look'] - 14) + 2 * np.abs(F['hipz'] - .52) + .008 * np.abs(F['lean'] - 4) + .3 * np.minimum(.1, F['speed'])
        if kind == 'look':
            q = .02 * np.abs(F['look'] - 18) + 2 * np.abs(F['hipz'] - .52) + .01 * np.abs(F['lean'] - 4) + np.abs(F['L'][:, 2] + .30) + np.abs(F['R'][:, 2] + .30)
        q = q.copy()
        for _ in range(3):
            k = int(q.argmin()); res.append((q[k], n, k / r.fps, F['lean'][k], F['look'][k], F['L'][k].round(2), F['R'][k].round(2))); q[max(0, k - r.fps * 2):k + r.fps * 2] = 9
    res.sort(key=lambda x: x[0])
    for x in res[:top]: print('%.3f %s %.2f lean %.0f look %.0f' % x[:5], x[5], x[6])
    return res[:top]


if __name__ == '__main__':
    if sys.argv[1] == 'sheet': sheet(sys.argv[2], sys.argv[3:])
    if sys.argv[1] == 'find':
        q = find(sys.argv[2]); sheet(f'/work/atease/people/tmp/find_{sys.argv[2]}.jpg', [f'{x[1]}:{x[2]:.2f}-{x[2]:.2f}:1' for x in q])
