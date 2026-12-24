"""bake_anim.py -- [what...] : keys -> numbers for the whole film. Reads the bones of the share files, solves the motion and all
hanging things, writes share/anim_<rig>.npz. Processor only."""
import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[v] = '1'
import bpy, sys, json, time, multiprocessing
import numpy as np
sys.path.insert(0, '/root/work/anime/src')
import motion, dyn, fight
from motion import nz
SH = '/root/work/anime/share/'
OUT = os.environ.get('OUT', SH)              # a trial goes into a folder of its own: OUT=/root/work/anime/tmp/x/ ... then scarfwing.py on that folder
FPS = motion.FPS
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PARTS = args or ['body', 'head', 'master']
t_ = time.time()
H = fight.hero()
M = fight.master(H)
ACT = dict(body=H, head=H, master=M)
F1 = int(round(fight.END * FPS))
B = {}


def bake(A):
    if A.kind not in B:
        f = OUT + f'body_{A.kind}.npz'
        fr, Q, L, P, W = A.bake(0, fight.END, 1, pre=.0)
        B[A.kind] = (Q, L, P, W)
        np.savez_compressed(f, names=np.array(A.names), Q=Q.astype('f4'), L=L.astype('f4'), P=P.astype('f4'), W=W.astype('f4'))
        print('body', A.kind, Q.shape, round(time.time() - t_, 1), 's')
    return B[A.kind]


def ramp(t, keys):
    a = np.array(keys, float)
    return np.interp(t, a[:, 0], a[:, 1])


from faces import AWAKE


WAVE = (1.4, .85, 1.05)                      # the scarf always carries a wave: strength (m/s), waves a second, length of one (m)
DROP = .36                                  # how far its second tail hangs down there before it flows out to the side
RUSH = (5.0, 3.1, .85)                      # while he runs it beats like a flag: the same three numbers
CALM = [(0, 1), (3.0, 1), (3.3, .3), (4.75, .3), (5.0, 1), (36.4, 1), (37.2, .3), (38.4, .08), (39.7, .08), (40.25, .62), (40.55, .5), (41, .12)]          # how much of the lake's wind the scarf gets: little while we look at his face, none at the bow, one lift at the end
LEAD = (((22.40, 22.70), (24.42, 24.5)), ((22.98, 23.22), (24.00, 24.16)))      # each tail: up to the moon and in the dive the first is led, against his flight, in between along the banner's line
LINE = ((22.72, 23.08), (24.06, 24.40))     # from trailing to banner and back
TRAIL = ((.75, (-.62, .15, .10)), (.10, (-.22, -.25, .95)))         # share of his way, and a lean: going up to the banner's side, in the dive up between the wings (not back through them)
WOUND = ((23.52, 23.80), (24.08, 24.20), .45, .10)          # he winds up for the dive and his right wing swings forward: the first tail turns with his chest and keeps this much further before it (and comes over the shoulder first, m), else the wing cuts it in two
FLIP = (2.8, 5.5)                           # a somersault, turning speed in rad/s from .. to: while he turns over, the tails stand off his back like the tail of a comet and never come round to his face
LEE = .95                                   # his own back keeps the wind of his way off: flying backwards this share of it does not reach the scarf, so it never runs ahead of his face
BANNER = (.12, 1.3, 1.05, 14.)              # the scarf before the moon runs along a drawn line: height of the wave (m), waves a second, length of one (m), how firmly it is led


def ease(t, a, b):
    x = float(np.clip((t - a) / (b - a), 0, 1))
    return x * x * (3 - 2 * x)


def led(t, c):
    return ease(t, *LEAD[c][0]) * (1 - ease(t, *LEAD[c][1]))


def nz_all(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def turning(Wc, cuts):
    """0..1 for every picture: does he turn over (about the axis from his right to his left)?"""
    D = Wc[1:] @ np.swapaxes(Wc[:-1], 1, 2)
    v = .5 * np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], -1)
    w = np.concatenate([[0], (v * Wc[1:, :, 0]).sum(-1)]) * FPS
    for c in cuts:
        w[int(np.ceil(c * FPS - 1e-6))] = 0
    over = np.abs(np.convolve(w, np.ones(9) / 9, 'same'))          # a third of a second long: a nod or a duck does not count
    k = np.clip((over - FLIP[0]) / (FLIP[1] - FLIP[0]), 0, 1)
    k = np.max([np.roll(k, i) for i in range(-2, 4)], 0)
    return np.convolve(k, np.array([1, 2, 3, 2, 1]) / 9, 'same')


def air(A, base=1.0):
    Q, L, P, W = B[A.kind]
    hip = P[:, A.names.index('pelvis')]
    chest = dyn.ahead_of(W[:, A.names.index('spine_03')])
    back = nz_all(W[:, A.names.index('spine_03')][:, :, 1] + .35 * W[:, A.names.index('spine_03')][:, :, 0])
    flip = turning(W[:, A.names.index('spine_03')], A.cuts)
    last = [int(np.ceil(c * FPS - 1e-6)) - 1 for c in A.cuts] + [len(hip) - 1]

    def wind(t, X):
        f = np.clip(t * FPS, 0, len(hip) - 1.001)
        i = int(f)
        h = hip[i] * (1 - f + i) + hip[i + 1] * (f - i)
        w = np.zeros_like(X)
        gust = 1.0 + .7 * np.sin(.9 * t + .11 * X[:, 0]) + .5 * np.sin(2.3 * t + 1.7)
        w[:, 0] = -1.1 * base * gust
        w[:, 1] = -.5 * np.sin(1.3 * t + X[:, 2])
        w[:, 2] = .25 * np.sin(1.9 * t + X[:, 0] * .7)
        if A.kind == 'hero':
            a = ramp(t, AWAKE)
            r = np.linalg.norm(X[:, :2] - h[:2], axis=-1)
            k = a * np.exp(-(r / 1.3) ** 2)
            m = np.clip((t - 22.85) / .25, 0, 1) * np.clip((24.15 - t) / .2, 0, 1)          # before the moon it blows him a banner to the side
            w[:, 2] += k * (1 - .78 * m) * (5.2 + 1.8 * np.sin(17 * t + 5 * X[:, 0]) + 1.2 * np.sin(29 * t + 7 * X[:, 1]))
            w[:, 0] -= m * 6.5
            w[:, 1] -= m * 3.2
            w[:, 0] += k * 1.2 * np.sin(13 * t + 4 * X[:, 2])
            w[:, 1] += k * 1.2 * np.cos(11 * t + 4 * X[:, 2])
            if base > 1:                          # the two tails of the scarf (they come first, 13 points each): a slow wave runs from the neck to the ends
                Y = X.reshape(-1, 13, 3)[:2]
                S = np.concatenate([np.zeros((2, 1)), np.cumsum(np.linalg.norm(np.diff(Y, axis=1), axis=-1), 1)], 1)
                b = ease(t, *LINE[0]) * (1 - ease(t, *LINE[1]))
                hv = (hip[i + 1] - hip[i]) * FPS
                calm = float(ramp(t, CALM))
                w *= calm
                e = min(x for x in last if x >= i)          # his way over some pictures, never across a cut
                way = hip[min(i + 3, e)] - hip[max(i - 3, 0)]
                way = -way / max(np.linalg.norm(way), 1e-6)
                fwd = chest[i] * (1 - f + i) + chest[min(i + 1, e)] * (f - i)
                fwd = fwd / np.linalg.norm(fwd)
                if i < e:
                    w -= LEE * (1 - led(t, 0)) * max(float(-hv @ fwd), 0) * fwd
                for c, (d, n, ph, am) in enumerate((((-.82, -.50, .44), (.42, 0, .90), 0., 1.), ((-1., 0, 0), (.10, 0, .99), 2.2, .7))):
                    z = slice(c * 13, c * 13 + 13)
                    g = led(t, c)
                    w[z] += (calm * WAVE[0] * np.clip(S[c] / .5, 0, 1) * np.sin(2 * np.pi * (WAVE[1] * t - S[c] / WAVE[2]) + ph))[:, None] * np.array([.45, .30, .84])
                    run = float(np.clip((t - 7.50) / .15, 0, 1) * np.clip((9.20 - t) / .10, 0, 1))
                    if run > 0:
                        w[z] += (run * am * RUSH[0] * np.clip(S[c] / .45, 0, 1) * np.sin(2 * np.pi * (RUSH[1] * t - S[c] / RUSH[2]) + ph))[:, None] * np.array([.20, .35, .91])
                    fl = flip[i] * (1 - f + i) + flip[min(i + 1, e)] * (f - i)
                    if fl > 0 and not 22.1 < t < 24.6:
                        q = Y[c, :1] + S[c][:, None] * (back[i] * (1 - f + i) + back[min(i + 1, e)] * (f - i))
                        w[z] = w[z] * (1 - fl) + fl * (hv + 24 * (q - Y[c]) + (.8 * np.clip(S[c] / .5, 0, 1) * np.sin(2 * np.pi * (2 * t - S[c]) + ph))[:, None] * np.array([.45, .3, .84]))
                    if g > 0:                     # before the moon they are led along a drawn line, up over his right shoulder
                        d = np.array(d) / np.linalg.norm(d)
                        wd = ease(t, *WOUND[0]) * (1 - ease(t, *WOUND[1])) if c == 0 else 0.
                        if wd > 0:
                            a = wd * (np.clip(np.arctan2(fwd[0], -fwd[1]), -.2, .65) - .19)          # how far his chest has turned since he hung there
                            d = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a), d[2]])
                            d = nz(d + wd * WOUND[2] * np.array([fwd[0], fwd[1], 0]))
                        r = S[c]
                        if c == 0:                # one up over his right shoulder
                            line = r[:, None] * d + wd * WOUND[3] * (1 - np.exp(-r / .10))[:, None] * np.array([fwd[0], fwd[1], .35])
                        else:                     # the other hangs from the far side of the neck: down over the chest first, then out under his arm
                            line = np.stack([-.95 * (r - .13 * (1 - np.exp(-r / .13))), -.15 * (1 - np.exp(-r / .10)) - .10 * r, -DROP * (1 - np.exp(-r / .20)) - .05 * r], 1)
                        if c == 0:
                            u, v = TRAIL[int(t > 23.5)]
                            line = line * b + (1 - b) * r[:, None] * nz(u * way + v)
                        q = Y[c, :1] + line + (am * BANNER[0] * np.clip(S[c] / .55, 0, 1) ** 1.2 * np.sin(2 * np.pi * (S[c] / BANNER[2] - BANNER[1] * t) + ph))[:, None] * np.array(n)
                        w[z] = w[z] * (1 - g) + g * (hv + (BANNER[3] + 16 * (c == 0 and not 23.2 < t < 24.0)) * (q - Y[c]))
        else:                                    # he hangs in the air before the moon: the air goes along with him, so beard and beads come to rest
            k = np.clip((t - 32.25) / .35, 0, 1) * np.clip((35.38 - t) / .15, 0, 1)
            w = w * (1 - .75 * k) + (1. if 6.27 < t < 7.0 else max(k, .92)) * (hip[i + 1] - hip[i]) * FPS                     # and in the fight most of it: he is heavy, his beard follows him and does not whip
        # blows push the air away
        for tb, x, z, amp in ((9.21, 28.0, 1.5, 9), (14.92, 27.5, 1.1, 14), (25.5, 27.5, 1.5, 16), (31.58, 29.8, 2.2, 14)):
            if tb <= t < tb + .5:
                amp = amp * (1 if A.kind == 'hero' else .3)
                d = X - np.array([x, 0, z])
                n = np.linalg.norm(d, axis=-1)
                w += (d / np.maximum(n, .2)[:, None]) * (amp * np.exp(-(t - tb) * 7) * np.exp(-(n / 2.2) ** 2))[:, None]
        return w
    return wind


SCARF = dict(scarf=dict(stiffness=.22, damping=.85, gravity=1.0, radius=.045, front=1, air=10.0, flutter=.3, bend=30, round=4))          # round: cloth bends in a round (dyn.soften)
# the master: the beard lies on the robe, the beads keep their loop, the moustache is stiff
MASTER = {f'dyn_beard_{i:02d}': dict(stiffness=.62, damping=.6, gravity=.3, radius=.01, air=2.) for i in (9, 10, 11, 12)}
MASTER['dyn_beard_00'] = dict(stiffness=.17, damping=.95, gravity=1.25, radius=.06, air=1.7, flutter=.06)          # the heavy braid
MASTER.update({f'dyn_beard_{i:02d}': dict(stiffness=.27, damping=.85, gravity=1.1, radius=.05, air=1.9, flutter=.18) for i in range(1, 9)})
MASTER['dyn_tassel'] = dict(stiffness=.12, damping=.5, gravity=1.0, radius=.035, air=.6, flutter=.15)
MASTER['dyn_beads'] = dict(stiffness=.72, damping=.7, gravity=.35, radius=.034, free=1, air=.4)
ROBE = [('pelvis', 'spine_03', .235, 0, 1), ('spine_03', 'neck_01', .235, 0, .42), ('neck_01', 'head', .085, 0, 1)]        # neither arms nor thighs: coming up from below they threw the beard over his head; master/chains.py lays it on the cloth afterwards


# the film is solved in pieces at the same time; each starts a second and a half early and is faded into the one before
def in_pieces(bones, A, P, W, par, alt, aw, k, pieces=7, pre=36, half=7, base=1.0):
    global JOB
    F = len(P)
    cut = np.linspace(0, F, pieces + 1).astype(int)
    rng = [(max(0, cut[i] - pre), min(F, cut[i + 1] + half)) for i in range(pieces)]

    def job(i):
        a, b = rng[i]
        r, pts, ch = dyn.solve_rest(bones, A.H, A.names, P[a:b], W[a:b], par, wind=air(A, base), alt=alt, altw=None if aw is None else aw[a:b], scale=A.stand / .941, t0=a / FPS,
                                     cuts={int(np.ceil(c * FPS - 1e-6)) - a for c in A.cuts}, **k)
        return np.stack([r[n] for n in r], 1), list(r), pts, ch
    JOB = job
    with multiprocessing.get_context('fork').Pool(pieces) as p:
        R = p.map(run_job, range(pieces))
    Q, X = np.zeros((F,) + R[0][0].shape[1:]), np.zeros((F,) + R[0][2].shape[1:])
    for i, (q, n, pts, ch) in enumerate(R):
        a, b = rng[i]
        w = np.ones(b - a)
        f = np.arange(a, b)
        if i:
            w = np.clip((f - (cut[i] - half)) / (2 * half), 0, 1)
            w = w * w * (3 - 2 * w)
        old = Q[a:b]
        s = np.sign((old * q).sum(-1, keepdims=True))
        s[s == 0] = 1
        Q[a:b] = old * (1 - w)[:, None, None] + q * s * w[:, None, None]
        X[a:b] = X[a:b] * (1 - w)[:, None, None, None] + pts * w[:, None, None, None]
    Q /= np.linalg.norm(Q, axis=-1, keepdims=True)
    for f in range(1, F):                    # no sudden sign change
        s = np.sign((Q[f] * Q[f - 1]).sum(-1, keepdims=True))
        s[s == 0] = 1
        Q[f] *= s
    return {n: Q[:, j] for j, n in enumerate(R[0][1])}, X, R[0][3]


def run_job(i):
    return JOB(i)


for part in PARTS:
    A = ACT[part]
    Q, L, P, W = bake(A)
    bpy.ops.wm.open_mainfile(filepath=SH + part + '.blend')
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    bones = {b.name: dict(parent=b.parent.name, head=np.array(rig.matrix_world @ b.head_local), tail=np.array(rig.matrix_world @ b.tail_local), mat=np.array(b.matrix_local.to_3x3()))
             for b in rig.data.bones if b.name.startswith('dyn_')}
    # the body skeleton in the file must be the one the keys were made for
    for b in A.names:
        d = np.linalg.norm(np.array(rig.data.bones[b].head_local) - A.H[b])
        if d > .002:
            print('BONE MOVED', part, b, round(d, 4))
    out = dict(names=np.array(A.names), Q=Q.astype('f4'), L=L.astype('f4'))
    if bones:
        par = json.loads(rig['dyn']) if 'dyn' in rig else {}
        alt = json.loads(rig['hair_awake']) if 'hair_awake' in rig else None
        aw = ramp(np.arange(len(P)) / FPS, AWAKE) if alt else None
        k = {}
        if part == 'master':
            par.update(MASTER)
            k = dict(caps=ROBE, kick=1.5, carry=lambda t: float(ramp(t, [(6.28, .75), (6.32, 1), (6.94, 1), (6.98, .75)])), thick=lambda t: float(ramp(t, [(0, 3), (32.30, 3), (32.60, 6), (35.22, 6), (35.42, 3)])))
        if part == 'body':                    # heavier cloth than silk: it comes down after him; no sharp folds; the wind of the lake carries it
            par.update(SCARF)
            k = dict(kick=.3, carry=lambda t: .6, front=lambda t: 1 - ease(t, 22.1, 22.4) * (1 - ease(t, 24.5, 24.7)))          # it goes along with him: when he stops short it does not fly on past his face
        if part == 'head':                    # the locks on the crown: stiffer, and none of them stands up like an ear
            for n, v in par.items():
                if n.startswith('hair'):
                    v.update(dict(stiffness=.74, damping=.5, lean=20) if v.get('kind') == 'top' else dict(lean=34))
        res, pts, chains = in_pieces(bones, A, P, W, par, alt, aw, k, base=1.55 if part == 'body' else .5)
        for n in res:                         # the beads lie on his chest and only give a little
            if 'beads' in n:
                tt = np.arange(len(P)) / FPS
                g = .28 * (1 - .8 * np.clip((tt - 31.45) / .2, 0, 1) * np.clip((35.52 - tt) / .1, 0, 1))[:, None]          # quiet while he flies
                q = res[n] * np.sign(res[n][:, :1] + 1e-12) * g
                q[:, 0] += 1 - g[:, 0]
                res[n] = q / np.linalg.norm(q, axis=1, keepdims=True)
        out['dnames'] = np.array(list(res))
        out['D'] = np.stack([res[b] for b in res], 1).astype('f4')
        sp = np.linalg.norm(np.diff(pts, axis=0), axis=-1).max((1, 2)) * FPS
        print(part, len(chains), 'chains', out['D'].shape, 'finite', np.isfinite(out['D']).all(), 'fastest tip m/s', round(float(sp.max()), 1), 'at', round(float(sp.argmax() / FPS), 2), round(time.time() - t_, 1), 's')
        np.savez_compressed(OUT + f'pts_{part}.npz', pts=pts.astype('f4'), chains=np.array(chains))
    np.savez_compressed(OUT + f'anim_{part}.npz', **out)
print('done', round(time.time() - t_, 1), 's; warnings', len(H.warn), len(M.warn))
