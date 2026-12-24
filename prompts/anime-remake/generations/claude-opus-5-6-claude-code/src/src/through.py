"""through.py [t0 t1] : do limbs go through each other? Every limb is a capsule on the baked skeletons; prints the stretches where two of them overlap.
Processor only, some seconds.  python3 src/through.py"""
import sys, numpy as np
SH = '/root/work/anime/share/'
FPS = 24
LIVE = 'live' in sys.argv            # straight from the keys, springs included: before a bake
if LIVE:
    sys.argv.remove('live')
    import os, multiprocessing as mp
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fight
    H_ = fight.hero()
    ACT = dict(hero=H_, master=fight.master(H_))
def one(a):
    k, i = a
    pos = ACT[k].film(i)[1]
    return [np.asarray(pos[b], float) for b in ACT[k].names]
def load(k):
    if LIVE:
        todo = [(k, i) for i in range(int(fight.END * FPS) + 1)]
        if os.name == 'nt' or __name__ != '__main__':      # on the laptop, or asked for by another script: one process
            return ACT[k].names, np.array([one(a) for a in todo]), None
        with mp.Pool(14) as pool:
            return ACT[k].names, np.array(pool.map(one, todo, 16)), None
    z = np.load(SH + f'body_{k}.npz')
    return [str(n) for n in z['names']], z['P'].astype(float), z
SC = dict(hero=1.0, master=1.30)
# from, to, radius (of the 1.76 m body), how far the end is pushed on beyond the last joint
LIMB = dict(head=('neck_01', 'head', .088, .17), chest=('spine_02', 'neck_01', .125, 0), belly=('pelvis', 'spine_02', .12, 0),
            **{f'{n}{s}': (a + s, b + s, r, e) for s in ('_l', '_r') for n, a, b, r, e in (('uparm', 'upperarm', 'lowerarm', .042, 0), ('forearm', 'lowerarm', 'hand', .036, .0), ('fist', 'hand', 'middle_01', .038, .02), ('thigh', 'thigh', 'calf', .066, 0), ('calf', 'calf', 'foot', .045, 0), ('foot', 'foot', 'ball', .035, .06))})
NEXT = {frozenset(p) for p in [('head', 'chest'), ('chest', 'belly')] + [(a + s, b + s) for s in ('_l', '_r') for a, b in (('uparm', 'forearm'), ('forearm', 'fist'), ('uparm', 'fist'), ('thigh', 'calf'), ('calf', 'foot'))] + [('chest', 'uparm' + s) for s in ('_l', '_r')] + [('belly', 'thigh' + s) for s in ('_l', '_r')] + [('chest', 'thigh' + s) for s in ('_l', '_r')] + [('thigh_l', 'thigh_r'), ('belly', 'uparm_l'), ('belly', 'uparm_r')]}
def seg(k):
    nm, P, z = load(k)
    out = {}
    for n, (a, b, r, e) in LIMB.items():
        b = b if b in nm else next((x for x in nm if x.startswith(b.rsplit('_', 1)[0]) and x.endswith(b[-2:])), a)
        A, B = P[:, nm.index(a)], P[:, nm.index(b)]
        if e:
            d = B - A
            B = B + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * e * SC[k]
        out[n] = (A, B, r * SC[k])
    return out
def dist(A, B, C, D):
    """distance of segments AB and CD, all pictures at once"""
    u = np.linspace(0, 1, 9)
    p = A[:, None] + (B - A)[:, None] * u[None, :, None]
    d = (D - C); L = np.maximum((d * d).sum(1), 1e-9)
    t = np.clip(((p - C[:, None]) * d[:, None]).sum(2) / L[:, None], 0, 1)
    return np.linalg.norm(p - C[:, None] - d[:, None] * t[:, :, None], axis=2).min(1)
S = {k: seg(k) for k in ('hero', 'master')}
t0, t1 = (float(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 99)
rows = []
def test(ka, a, kb, b, tol):
    A, B, r = S[ka][a]; C, D, q = S[kb][b]
    n = min(len(A), len(C)); d = dist(A[:n], B[:n], C[:n], D[:n]) - r - q
    bad = np.where((d < -tol) & (np.arange(n) / FPS >= t0) & (np.arange(n) / FPS <= t1))[0]
    if len(bad):
        for g in np.split(bad, np.where(np.diff(bad) > 3)[0] + 1):
            w = g[np.argmin(d[g])]
            rows.append((g[0] / FPS, g[-1] / FPS, f'{ka} {a}', f'{kb} {b}', -d[w] * 100, w / FPS))
L = list(LIMB)
for k in S:
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            if frozenset((a, b)) not in NEXT:
                test(k, a, k, b, .030 if not ('fist' in a and 'fist' in b) else .06)
for a in L:
    for b in L:
        test('hero', a, 'master', b, .035)
for r in sorted(rows):
    print('%6.2f %6.2f  %-18s %-18s %4.0f cm at %.2f' % r)
print(len(rows), 'stretches')
