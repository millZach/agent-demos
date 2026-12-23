"""Makes the frozen champagne spray once (processor only): assets/' + os.environ.get('OUTN', 'roof_spray') + '.npz.  blender -b --factory-startup -P roof/sculpt.py -- [voxel mm] [million particles]
A liquid jet is a cloud of parcels with a smooth random speed field. Flying on, the parcels bunch up into sheets, strings and knots, as real spray does.
Everything is relative to the mouth of the bottle, world axes, metres, at world time 1.0. Every point keeps its age (0 = just out, 1 = first out) so that it can fly."""
import sys, time; sys.path.insert(0, '/root/work/lastminute/src')
from common import *
import openvdb as vdb
A_ = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv and __name__ == '__main__' else []
VOX = float(A_[0]) / 1000 if A_ else .001; NP = int(float(A_[1]) * 1e6) if len(A_) > 1 else 9_000_000
AXIS = np.array(Vector((.30, -.20, .93)).normalized()); E1 = np.cross(AXIS, (0, 1, 0)); E1 /= np.linalg.norm(E1); E2 = np.cross(AXIS, E1)
LEN = .50; MOUTH = .0092
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:5.0f} s]', *a, flush=True)
def waves(key, n, kmin, kmax, ka):
    r = rng('spray', key); k = r.normal(size=(n, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; k *= r.uniform(kmin, kmax, n)[:, None]; k[:, 2] *= ka
    return k.astype(np.float32), r.uniform(0, 2 * np.pi, n).astype(np.float32), (r.normal(size=(n, 3)) / math.sqrt(n / 2)).astype(np.float32)
G = [float(x) for x in os.environ.get('GAIN', '.05,.055,.032,.014').split(',')]
KA = float(os.environ.get('KA', 1.2))      # below 2: pieces are drawn out along the flight
W = [(waves('big', 10, 1.2, 2.6, 2.2), G[0]), (waves('mid', 16, 3.0, 6.5, KA), G[1]), (waves('small', 24, 8., 17., KA), G[2]), (waves('fine', 30, 20., 42., KA), G[3])]
def field(q, scale=1.0):
    out = np.zeros((len(q), 3), np.float32)
    for (k, ph, am), g in W: out += (np.cos(q @ k.T + ph) @ am) * g
    return out * scale
def h(a): return (1 - np.exp(-1.35 * a)) / (1 - math.exp(-1.35))
def flow(u, v, a, wide=1.0):
    """parcel (place in the mouth, age) -> where it is"""
    rho = np.sqrt(u * u + v * v); f = field(np.stack([u, v, a], 1).astype(np.float32)); hh = h(a)
    s = (.10 + .20 * rho ** 1.6) * wide; sp = LEN * (1.08 - .30 * rho ** 2 + 1.5 * f[:, 2]) * hh
    x = u * (MOUTH + s * LEN * hh) + f[:, 0] * LEN * hh * wide * 1.25; y = v * (MOUTH + s * LEN * hh) + f[:, 1] * LEN * hh * wide * 1.25
    p = AXIS * sp[:, None] + E1 * x[:, None] + E2 * y[:, None]; p[:, 2] -= .055 * hh ** 2 * (1 + rho); return p
if __name__ == '__main__':
    lo, hi = np.array([-.20, -.30, -.012]), np.array([.40, .22, .56]); n = np.ceil((hi - lo) / VOX).astype(int); log('grid', n, n.prod() / 1e6, 'M')
    D = np.zeros(n.prod(), np.float32); n2 = n // 3 + 1; Ag = np.zeros(n2.prod(), np.float32); Ac = np.zeros(n2.prod(), np.float32)
    r = rng('spray', 'parcels')
    for c in range(0, NP, 1_000_000):
        m = 1_000_000; rr = np.sqrt(r.random(m)); th = r.random(m) * 2 * np.pi; a = r.random(m) ** .85; p = flow(rr * np.cos(th), rr * np.sin(th), a)
        i = np.floor((p - lo) / VOX).astype(np.int64); ok = ((i >= 1) & (i < n - 1)).all(1); i = i[ok]; a = a[ok]
        D += np.bincount((i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2], minlength=len(D)).astype(np.float32)
        j = i // 3; j = (j[:, 0] * n2[1] + j[:, 1]) * n2[2] + j[:, 2]; Ag += np.bincount(j, a, len(Ag)).astype(np.float32); Ac += np.bincount(j, None, len(Ac)).astype(np.float32)
    log('parcels done')
    def blur(X, s):
        R = int(np.ceil(2.6 * s)); k = np.exp(-.5 * (np.arange(-R, R + 1) / s) ** 2); k /= k.sum()
        for ax in range(3):
            Y = np.zeros_like(X)
            for o, w in zip(range(-R, R + 1), k):
                a = [slice(None)] * 3; b = [slice(None)] * 3; a[ax] = slice(max(o, 0), X.shape[ax] + min(o, 0)); b[ax] = slice(max(-o, 0), X.shape[ax] + min(-o, 0)); Y[tuple(b)] += np.float32(w) * X[tuple(a)]
            X = Y
        return X
    D = blur(D.reshape(n), 1.15e-3 / VOX); log('blur 1')
    Ac3 = blur(Ac.reshape(n2), 1.5); Ag3 = blur(Ag.reshape(n2), 1.5) / np.maximum(Ac3, 1e-6)
    M3 = blur(Ac.reshape(n2) / 27, .016 / (3 * VOX)); log('local mean')
    # the liquid is where parcels bunch up: density against its surroundings; close to the mouth everything is liquid
    ix = [np.minimum(np.arange(n[k]) // 3, n2[k] - 1) for k in range(3)]
    zz = np.sqrt(sum(np.meshgrid(*[((np.arange(n[k]) + .5) * VOX + lo[k]) ** 2 for k in range(3)], indexing='ij', sparse=True))).astype(np.float32)
    per = NP * VOX ** 3; k = np.clip(zz / .16, 0, 1); need = .35 + float(os.environ.get('NEED', 3.2)) * k * k * (3 - 2 * k); floor = np.float32(per * float(os.environ.get('FLOOR', 40)))
    F = D / np.maximum(M3[np.ix_(*ix)] * need, floor * np.clip((zz - .03) / .2, .1, 1)) - 1; del D
    R = blur(rng('spray', 'foam').normal(size=tuple(n // 2 + 1)).astype(np.float32), .0011 / VOX); R /= R.std(); R2 = blur(R, .0022 / VOX); R = R + 1.2 * R2 / R2.std(); log('foam noise')
    iy = [np.minimum(np.arange(n[k]) // 2, n[k] // 2) for k in range(3)]; amp = np.exp(-(zz / .15) ** 2) * .30 + .05
    F += np.where(F > -.95, R[np.ix_(*iy)] * amp, 0); del R, R2
    np.clip(F, -1, 1.5, out=F); F = blur(F, .55e-3 / VOX)
    # surface tension: a few rounds of soften and sharpen turn ragged scraps into rounded strings and drops
    for i in range(int(os.environ.get('ROUND', 2))): F = np.clip(blur(F, 1.05e-3 / VOX) * 2.6 + float(os.environ.get('BIAS', .16)), -1, 1.5)
    F = blur(F, .5e-3 / VOX); F[0] = F[-1] = -1; F[:, 0] = F[:, -1] = -1; F[:, :, 0] = F[:, :, -1] = -1; log('field, liquid part', float((F > 0).mean()))
    g = vdb.FloatGrid(-1.0); g.copyFromArray(F, tolerance=1e-4); log('vdb'); v, q = g.convertToQuads(0.0); q = np.asarray(q); v = np.asarray(v, np.float32); log('mesh', len(v), len(q))
    q = q[:, ::-1]
    # drop crumbs under 40 points, keep the rest: connected parts by repeated minimum
    lab = np.arange(len(v)); 
    for it in range(400):
        l0 = lab.copy(); m = lab[q].min(1); np.minimum.at(lab, q.ravel(), np.repeat(m, 4)); lab = lab[lab]
        if (l0 == lab).all(): break
    cnt = np.bincount(lab, minlength=len(v))[lab]; keep = cnt >= 24; ren = np.cumsum(keep) - 1; q = ren[q[keep[q].all(1)]]; v = v[keep]; log('parts', len(np.unique(lab)), 'after', it, 'kept', len(v))
    i = np.clip(np.floor(v).astype(int), 0, n - 1); j = i // 3; age = Ag3[j[:, 0], j[:, 1], j[:, 2]]; den = M3[j[:, 0], j[:, 1], j[:, 2]] / per
    P = v * VOX + lo + VOX * .5; size = np.log10(cnt[keep])
    print('median distance', np.percentile(np.linalg.norm(P, axis=1), [10, 50, 90]))
    np.savez('/root/work/lastminute/assets/' + os.environ.get('OUTN', 'roof_spray') + '.npz', v=P.astype(np.float32), q=q.astype(np.int32), age=age.astype(np.float32), den=den.astype(np.float32), size=size.astype(np.float32)); log('saved', P.min(0), P.max(0), 'den', np.percentile(den, [5, 50, 95]))
