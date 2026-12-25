"""the shapes of the new young firs of green.py firs2=1, without Blender: SHAPE by height, and shaped(H), under which green_boughs grows them. HOLES: gaps in the fir of 34.6 m through which one sees the red trunk behind it in 1913 (number 1276; the camera stands still from 28 to 31.1 s, so the side it shows is always the same)"""
import contextlib, numpy as np
import green_boughs as N_
SHAPE = {34.6: dict(cap=.168, k=.66, ring=.80, low=-.46, curl=.20, hang=.28, green=(.70, .92), most=4.8, side=1.6, seed=56, base=.07),
         15.: dict(cap=.215, k=.64, ring=.62, low=-.26, curl=.16, hang=.20, green=(.76, .95), most=3.2, side=1.25, seed=57, base=.05),
         10.: dict(cap=.235, k=.62, ring=.54, low=-.16, curl=.14, hang=.14, green=(.82, .97), most=2.4, side=.95, seed=58, base=.04),
         6.: dict(cap=.31, k=.70, ring=.42, low=-.06, curl=.12, hang=.10, green=(.86, .98), most=1.7, side=.70, seed=59, base=.035),
         3.: dict(per=9, cap=.44, k=.74, ring=.19, low=.0, curl=.10, hang=.08, green=(.90, .99), most=1.05, side=.46, seed=60, base=.04)}
# the tall ones behind our tree (green to the ground, 40 to 57 m high, 60 m away and more, never close to the camera): seen from below against the bright sky storeys look like a venetian blind. Three trees without storeys, so no two neighbours carry the same steps
for _h, _q in {34.1: dict(ring=.80, per=6, jz=.46, low=-.42, curl=.22, seed=61), 34.2: dict(ring=1.25, per=9, jz=.62, low=-.24, curl=.30, seed=62), 34.3: dict(ring=.62, per=5, jz=.38, low=-.62, curl=.34, seed=63)}.items(): SHAPE[_h] = {**SHAPE[34.6], 'hang': .46, 'roll': .52, 'loose': 1., **_q}
for _h, _b, _q in ((15.1, 15., dict(ring=.84, per=8, jz=.40, low=-.34, seed=64)), (15.2, 15., dict(ring=.50, per=5, jz=.30, low=-.12, curl=.26, seed=65)), (10.1, 10., dict(ring=.72, per=8, jz=.32, low=-.24, seed=66)), (10.2, 10., dict(ring=.42, per=5, jz=.24, low=-.04, curl=.24, seed=67))): SHAPE[_h] = {**SHAPE[_b], 'hang': .34, 'roll': .50, 'loose': 1.15, **_q}          # and two each of 15 and 10 m
SEEN = -1.093          # from where the camera of 1913 sees this fir, in the tree's own frame (rad)
HOLES = dict([(34.6, dict(z=((4.6, 5.4), (7.6, 8.6), (10.6, 11.4)), x=(.1, 1.4)))])          # heights of the gaps (m above the foot), and how far left and right of the stem they reach as seen from the camera


def loosen(A, d, k, seed, H=34.):
    """breaks up the storeys: groups of limbs that hang and groups that rise, long ones beside short ones, holes on one side only"""
    g = np.random.default_rng(seed + 7100); n = len(A); z = A.p0[:, 2]; az = np.arctan2(A.d[:, 1], A.d[:, 0]); f = g.uniform(0, 6.283, 6); h = np.stack([np.cos(az), np.sin(az), 0 * az], 1); m_ = 34. / H; deep = np.clip(d * m_ / 6., 0, 1); p = np.arcsin(np.clip(A.d[:, 2], -1, 1))
    p = np.clip(p + k * deep * (.24 * np.sin(z * m_ ** .6 * 1.27 + az + f[0]) + .17 * np.sin(z * m_ ** .6 * .55 - 2 * az + f[1]) + g.normal(0, .17, n)), -1.05, .95); A.d = h * np.cos(p)[:, None] + np.array([0, 0, 1.]) * np.sin(p)[:, None]
    A.L = A.L * np.clip(np.exp(k * deep * (.24 * np.sin(z * m_ ** .6 * .93 - az + f[2]) + .15 * np.sin(z * m_ ** .6 * 2.1 + 2 * az + f[3]) + g.normal(0, .15, n))), .42, 1.42); A.b[:, 2] *= g.uniform(.3, 1.9, n)
    gone = np.zeros(n, bool)
    for _ in range(int(20 * k * m_ ** -.5)): q, a, r = g.uniform(z.min(), z.max() - 5 / m_), g.uniform(0, 6.283), g.uniform(.4, 1.0); gone |= (np.abs(z - q + .5 * np.sin(az * 2 + f[4])) < g.uniform(.35, 1.2) * m_ ** -.6) & (np.abs((az - a + np.pi) % 6.2832 - np.pi) < r)
    return A.take(~gone), d[~gone]


@contextlib.contextmanager
def shaped(H):
    q = dict(SHAPE[H]); info = dict(seed=q.pop('seed'), base=q.pop('base')); k_ = q.pop('loose', 0.); old, limbs = dict(N_.SPEC['white']), N_.limbs; N_.SPEC['white'] = {**old, **dict(per=6, gap=.10, tint=.05), **q}

    def open_(*a, **k):
        A, d = limbs(*a, **k); h = HOLES.get(H)
        if k_: A, d = loosen(A, d, k_, info['seed'], min(H, 34.))
        if not h: return A, d
        r = np.array([-np.sin(SEEN), np.cos(SEEN), 0]); i = np.repeat(np.arange(len(A)), 9); p, _ = A.at(i, np.tile(np.linspace(.12, 1, 9), len(A))); x, z = p @ r, p[:, 2]; hit = np.zeros(len(p), bool)
        for a_, b_ in h['z']: hit |= (z > a_) & (z < b_) & (x > h['x'][0]) & (x < h['x'][1])
        ok = ~hit.reshape(len(A), 9).any(1); return A.take(ok), d[ok]
    N_.limbs = open_
    try: yield info
    finally: N_.SPEC['white'] = old; N_.limbs = limbs
