"""cloth.py : real cloth for the monk (robe skirt, both sleeves, under-robe, mantle) over the whole film.
  python3 cloth.py            (processor only; run it again when share/body_master.npz or share/master.blend changed)
writes share/cloth_robe.pc2, cloth_underrobe.pc2, cloth_mantle.pc2 : one sample per film picture, object space, replaces the mesh after 'rig'"""
import os
for v_ in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[v_] = '1'
import sys, time, ctypes, subprocess, struct, multiprocessing
import numpy as np
R = '/root/work/anime/'
TMP = R + 'tmp/master/'
HERE = R + 'master/'
FPS, SUB = 24, 32
CUTS = [20.9, 29.9, 32.3, 35.45]
GLIDE = (6.20, 7.15)                                    # he glides back over the lake: the robe streams after him, but only softly
PIECE, PRE, FADE = 5.0, 30, 5
t0 = time.time()
os.makedirs(TMP, exist_ok=True)
try:
    sys.path.insert(0, R + 'src')
    import fight
    CUTS = [float(c) for c in fight.master(fight.hero()).cuts]
except Exception as e:
    print('cuts from this file, not from fight.py:', repr(e)[:90])
IN = TMP + 'cloth_in.npz'
if not os.path.exists(IN) or os.path.getmtime(IN) < max(os.path.getmtime(R + 'share/master.blend'), os.path.getmtime(HERE + 'cloth_in.py')):
    subprocess.run(['nice', '-n', '15', 'blender', '-b', '--factory-startup', '-t', '8', '--python-exit-code', '3', '-P', HERE + 'cloth_in.py'], check=True, stdout=subprocess.DEVNULL)
so = TMP + 'cloth.so'
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(HERE + 'cloth.c'):
    subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', HERE + 'cloth.c', '-o', so, '-lm'], check=True)
Z = dict(np.load(IN))
names = [str(n) for n in Z['names']]
n_ = {n: i for i, n in enumerate(names)}
Hd, Tl = Z['head'], Z['tail']
mo = np.load(R + 'share/body_master.npz')
P, W = mo['P'].astype('f8'), mo['W'].astype('f8')
FR = len(P)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def skin(v, g, f):
    g = g / np.maximum(g.sum(1, keepdims=True), 1e-9)
    o = P[f] - np.einsum('bij,bj->bi', W[f], Hd)
    M = g @ np.concatenate([W[f].reshape(-1, 9), o], 1)
    return np.einsum('nij,nj->ni', M[:, :9].reshape(-1, 3, 3), v) + M[:, 9:]


# ---------- the body as cones, measured on the body in the file ----------
B1, B2, B4, B8 = 1, 2, 4, 8          # skirt, under-robe, sleeves, mantle
body = np.concatenate([Z[f'body_{k}_v'] for k in ('master_hit', 'wraps', 'feet', 'hand_l', 'hand_r') if f'body_{k}_v' in Z])
bodg = np.concatenate([Z[f'body_{k}_g'] for k in ('master_hit', 'wraps', 'feet', 'hand_l', 'hand_r') if f'body_{k}_v' in Z])
CAP = []                               # bone, a, b (rest), ra, rb, mask


def limb(bone, a, b, k, mask, group=None, lo=0., hi=1., extra=0.):
    w = bodg[:, [n_[q] for q in (group or [bone])]].sum(1) > .5
    p = body[w]
    u = b - a
    L = np.linalg.norm(u)
    u = u / L
    h = (p - a) @ u / L
    r = np.linalg.norm(p - a - np.outer(h * L, u), axis=1)
    e = np.linspace(lo, hi, k + 1)
    rr = []
    for x in e:
        q = r[np.abs(h - x) < .6 * (hi - lo) / k]
        rr.append(np.percentile(q, 92) if len(q) > 5 else (rr[-1] if rr else .05))
    rr = np.array(rr) + extra
    for i in range(k):
        CAP.append((n_[bone], a + u * L * e[i], a + u * L * e[i + 1], rr[i], rr[i + 1], mask))
    print(f'  {bone:12s}', np.round(rr, 3))


for s in 'lr':
    limb('thigh_' + s, Hd[n_['thigh_' + s]], Hd[n_['calf_' + s]], 4, B1 | B2 | B4, lo=.12)
    limb('calf_' + s, Hd[n_['calf_' + s]], Hd[n_['foot_' + s]], 4, B1 | B2)
    limb('foot_' + s, Hd[n_['foot_' + s]], Tl[n_['ball_' + s]], 2, B1 | B2, ['foot_' + s, 'ball_' + s], lo=.05, hi=.9)
    limb('upperarm_' + s, Hd[n_['upperarm_' + s]], Hd[n_['lowerarm_' + s]], 3, B4, lo=.15)
    limb('upperarm_' + s, Hd[n_['upperarm_' + s]], Hd[n_['lowerarm_' + s]], 3, B8, lo=.0, extra=.042)     # the mantle lies on the sleeve
    limb('lowerarm_' + s, Hd[n_['lowerarm_' + s]], Hd[n_['hand_' + s]], 3, B4 | B8 | B1)
    fing = [q for q in names if q.endswith('_' + s) and any(k in q for k in ('hand', 'index', 'middle', 'ring', 'pinky'))]
    mid = Hd[n_['middle_02_' + s]] if 'middle_02_' + s in n_ else Tl[n_['hand_' + s]]
    limb('hand_' + s, Hd[n_['hand_' + s]], mid, 1, B4 | B1, fing)
# hips, and the clothed trunk as lying capsules (what the sleeves and the mantle rest on)
v, g = Z['robe_v'][:74 * 118], Z['robe_g'][:74 * 118]
for z, bone in ((1.22, 'pelvis'), (1.36, 'pelvis'), (1.48, 'spine_01'), (1.60, 'spine_02'), (1.72, 'spine_03'), (1.83, 'spine_03')):
    q = v[np.abs(v[:, 2] - z) < .035]
    w = np.percentile(np.abs(q[:, 0]), 96)
    y0, y1 = np.percentile(q[:, 1], 3), np.percentile(q[:, 1], 97)
    r = (y1 - y0) / 2 - (.04 if z < 1.3 else .012)
    c = np.array([max(w - r - .012, .01), (y0 + y1) / 2, z])
    CAP.append((n_[bone], c * [-1, 1, 1], c, r, r, B4 | (B8 if z > 1.5 else 0)))
    print('  trunk', z, bone, 'half width', w.round(3), 'depth', r.round(3))
CAP.append((n_['head'], np.array([0, -.055, 1.96]), np.array([0, -.045, 2.20]), .165, .150, B4))          # hood and mask, for the sleeves of raised arms
# KNOT: the great knot of the belt and the two rope ends below it are solid for the sleeves (else a sleeve sweeps through them)
CAP.append((n_['pelvis'], np.array([-.015, -.300, 1.350]), np.array([.115, -.300, 1.350]), .088, .088, B4))
CAP.append((n_['pelvis'], np.array([.010, -.310, 1.300]), np.array([-.002, -.310, 1.060]), .062, .055, B4))
CAP.append((n_['pelvis'], np.array([.095, -.310, 1.300]), np.array([.110, -.310, 1.000]), .062, .055, B4))
cb = np.array([c[0] for c in CAP])
cA, cB = np.array([c[1] for c in CAP]), np.array([c[2] for c in CAP])
ra, rb, cm = np.array([c[3] for c in CAP], 'f4'), np.array([c[4] for c in CAP], 'f4'), np.array([c[5] for c in CAP], 'i4')

# ---------- the cloth: sheets of threads ----------
con, rest, comp = [], [], []
V, G, pin, ks, D, grp, off, Q = [], [], [], [], [], [], [], []
order, omin = [], []
at = 0
PART = {}


def sheet(v, g, pn, nr, nc, closed, spring, reach, bit, dist, faces, bend=(55., 40.), weft=1500.):
    """nr rows (row 0 is held) x nc threads"""
    global at
    ix = np.arange(nr * nc).reshape(nr, nc) + at
    i2 = np.concatenate([ix, ix[:, :2]], 1) if closed else ix
    x = np.concatenate([v, v[:0]])

    def add(a, b, om):
        a, b = a.ravel(), b.ravel()
        con.append(np.stack([a, b], 1))
        rest.append(np.linalg.norm(v[a - at] - v[b - at], axis=1))
        comp.append(np.full(len(a), 1 / om ** 2))
    e = i2[:, :nc + 1] if closed else ix
    add(e[:-1], e[1:], 3000.) if not closed else add(ix[:-1], ix[1:], 3000.)
    add(e[:, :-1], e[:, 1:], weft)
    add(e[:-1, :-1], e[1:, 1:], 350.)
    add(e[1:, :-1], e[:-1, 1:], 350.)
    add(ix[:-2], ix[2:], bend[0])
    add(i2[:, :-2], i2[:, 2:], bend[1])
    # order round the body, measured along the posed outline
    c = np.arange(nc)
    for k in (1, 3):
        for q in (c if closed else c[:-k]):
            i, j = ix[1:, q], ix[1:, (q + k) % nc]
            lo, hi = q - 3, q + k + 3
            lo, hi = (lo % nc, hi % nc) if closed else (max(lo, 0), min(hi, nc - 1))
            a, b = ix[1:, lo], ix[1:, hi]
            u = v[b - at] - v[a - at]
            u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
            e = ((v[j - at] - v[i - at]) * u).sum(1)
            order.append(np.stack([i, j, a, b], 1)), omin.append(np.minimum(e, np.maximum(.25 * e, .002)))
    # and downwards: a skirt cannot roll up over itself
    for k in (2, 4) if bit != B4 else ():
        i, j = ix[1:-k].ravel(), ix[1 + k:].ravel()
        a, b = ix[:-k - 1].ravel(), np.concatenate([ix[2 + k:], ix[-1:]]).ravel()
        order.append(np.stack([i, j, a, b], 1)), omin.append(.15 * np.linalg.norm(v[j - at] - v[i - at], axis=1))
    V.append(v), G.append(g), pin.append(pn), ks.append(spring), D.append(reach), grp.append(np.full(len(v), bit)), off.append(np.full(len(v), dist)), Q.append(faces + at)
    at += len(v)


rv, rg, rp, rf = Z['robe_v'].astype('f8'), Z['robe_g'], Z['robe_pin'], Z['robe_f']
nb, ns = 74 * 118, 40 * 52
t = np.clip((1.335 - rv[:nb, 2]) / 1.165, 0, 1)
fq = rf[(rf.max(1) < nb)]
sheet(rv[:nb], rg[:nb], rp[:nb], 74, 118, False, 10 + 14 * (1 - t), .03 + .30 * t, B1, .022, fq)
for k in range(2):
    a = nb + k * ns
    tt = np.repeat(np.linspace(0, 1, 40), 52)
    sheet(rv[a:a + ns], rg[a:a + ns], rp[a:a + ns], 40, 52, True, 22 + 40 * (1 - tt), .02 + .16 * tt, B4, .016, rf[(rf.min(1) >= a) & (rf.max(1) < a + ns)] - a, bend=(60., 60.))
PART['robe'] = (0, at)
u0 = at
uv = Z['underrobe_v'].astype('f8')
t = np.clip((1.335 - uv[:, 2]) / 1.165, 0, 1)
sheet(uv, Z['underrobe_g'], Z['underrobe_pin'], 40, 96, True, 26 + 20 * (1 - t), .02 + .13 * t, B2, .012, Z['underrobe_f'], weft=140.)
PART['underrobe'] = (u0, at)
m0 = at
mv = Z['mantle_v'].astype('f8')
row = np.repeat(np.arange(20) / 19, 120)
mp = np.asarray(smooth(.62, .30, row), 'f4')
sheet(mv, Z['mantle_g'], mp, 20, 120, True, 30 + 40 * (1 - row), .02 + .14 * smooth(.3, 1, row), B8, .020, Z['mantle_f'], bend=(80., 50.))
PART['mantle'] = (m0, at)
V, G, pin, ks, D = np.concatenate(V), np.concatenate(G), np.concatenate(pin).astype('f4'), np.concatenate(ks).astype('f4'), np.concatenate(D).astype('f4')
grp, off, Q = np.concatenate(grp).astype('i4'), np.concatenate(off).astype('f4'), np.concatenate(Q).astype('i4')
con, rest, comp = np.concatenate(con).astype('i4'), np.concatenate(rest).astype('f4'), np.concatenate(comp).astype('f4')
order, omin = np.concatenate(order).astype('i4'), np.concatenate(omin).astype('f4')
n = len(V)
# the robe lies on the under-robe
li = np.where((np.arange(n) < nb) & (pin < .999))[0].astype('i4')
d2 = ((V[li][:, None] - uv[None]) ** 2).sum(-1)
lg = d2.argmin(1).astype('i4')
lgap = np.clip(np.sqrt(d2.min(1)), .006, .018).astype('f4')
print(n, 'points', len(con), 'threads', len(CAP), 'cones', 'cuts', CUTS)

# which way is outside, for every point and every cone: as at rest, carried by the bone
u = cB - cA
u = u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-9)
out = V[:, None] - cA[None]
out = out - (out * u[None]).sum(-1, keepdims=True) * u[None]
out = (out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9)).astype('f4')

# ---------- motion ----------
hip = P[:, n_['pelvis']]
vel = np.zeros_like(hip)
vel[1:] = np.diff(hip, axis=0) * FPS
cutf = [int(np.ceil(c * FPS - 1e-6)) for c in CUTS]
for c in cutf:
    vel[c] = vel[min(c + 1, FR - 1)]
sp = np.linalg.norm(vel, axis=1)
keep = .65 / np.maximum(1, sp / 4.5)
tm = np.arange(FR) / FPS
g_ = (tm >= GLIDE[0]) & (tm <= GLIDE[1])
keep[g_] = np.minimum(keep[g_], 1.5 / np.maximum(sp[g_], .1))
part = np.cumsum(vel * keep[:, None], 0) / FPS
O = hip - part                                         # what is taken out; put back at the end
gust = 1 + .5 * np.sin(1.7 * tm) + .35 * np.sin(3.9 * tm + 1)
wind = np.stack([-1.0 * gust, .45 * np.sin(1.3 * tm + .7), .10 * np.sin(2.1 * tm)], 1).astype('f4')
#             gravity drag damp rub vmax, neighbours
par = np.array([5.5, 2.6, .55, .10, 14., float(os.environ.get('KV', 60))], 'f4')
segs = [0] + cutf + [FR]
JOBS = []                                              # first picture to solve, first and last to keep, true start?
for a, b in zip(segs[:-1], segs[1:]):
    k = max(1, int(round((b - a) / FPS / PIECE)))
    e = np.linspace(a, b, k + 1).astype(int)
    for i in range(k):
        JOBS.append((max(a, e[i] - PRE) if i else a, e[i], e[i + 1], i == 0, i == k - 1))
C = ctypes.CDLL(so)


def ptr(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def job(j):
    s, a, b, first, last = JOBS[j]
    e = b if last else b + FADE
    F = e - s
    T = np.stack([skin(V, G, f) - O[f] for f in range(s, e)]).astype('f4')
    A = np.stack([P[f, cb] + np.einsum('cij,cj->ci', W[f, cb], cA - Hd[cb]) - O[f] for f in range(s, e)]).astype('f4')
    B = np.stack([P[f, cb] + np.einsum('cij,cj->ci', W[f, cb], cB - Hd[cb]) - O[f] for f in range(s, e)]).astype('f4')
    X = np.empty((F, n, 3), 'f4')
    CW = np.ascontiguousarray(W[s:e][:, cb]).astype('f4')
    fz = (.02 - O[s:e, 2]).astype('f4')
    w = np.ascontiguousarray(wind[s:e])
    I = ctypes.c_int
    C.run(I(F), I(n), ptr(T), ptr(pin), ptr(ks), ptr(D), ptr(grp), ptr(off), I(len(con)), ptr(con), ptr(rest), ptr(comp), I(len(cb)), ptr(A), ptr(B), ptr(ra), ptr(rb), ptr(cm), ptr(CW), ptr(out),
          I(len(Q)), ptr(Q), I(len(order)), ptr(order), ptr(omin), I(9), I(len(li)), ptr(li), I(u0), I(40), I(96), ptr(lg), ptr(lgap), ptr(fz), ptr(w), ptr(par), I(SUB), I(30 if first else 0), ptr(X))
    X += O[s:e, None].astype('f4')
    X = X[max(a - FADE, s) - s:] if not first else X
    np.save(TMP + f'cl_{j:02d}.npy', X)
    # how far legs, arms and hands stand out of the cloth is measured by cloth_check.py
    return j, (a if first else max(a - FADE, s)), len(X), float(np.abs(X).max()), bool(np.isfinite(X).all())


if __name__ == '__main__':
    print('ready', round(time.time() - t0, 1), 's;', len(JOBS), 'pieces')
    with multiprocessing.get_context('fork').Pool(len(JOBS)) as p:
        res = p.map(job, range(len(JOBS)), chunksize=1)
    print('solved', round(time.time() - t0, 1), 's', 'all finite', all(r[4] for r in res))
    ALL = np.zeros((FR, n, 3), 'f4')
    for j, a, k, mx, ok in res:
        X = np.load(TMP + f'cl_{j:02d}.npy')
        w = np.ones(k)
        if not JOBS[j][3]:
            w = smooth(-FADE, FADE, np.arange(a, a + k) - JOBS[j][1] + .5)
        ALL[a:a + k] = ALL[a:a + k] * (1 - w)[:, None, None] + X * w[:, None, None]
        os.remove(TMP + f'cl_{j:02d}.npy')
    for k, (a, b) in PART.items():
        f = R + f'share/cloth_{k}.pc2'
        with open(f + '.t', 'wb') as h:
            h.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, b - a, 0., 1., FR))
            np.ascontiguousarray(ALL[:, a:b], '<f4').tofile(h)
        os.replace(f + '.t', f)
        print(f, os.path.getsize(f) >> 20, 'MB')
    print('done', round(time.time() - t0, 1), 's')
