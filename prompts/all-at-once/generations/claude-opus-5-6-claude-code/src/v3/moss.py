"""Moss made of single shoots, built by script. import moss; moss.shoot(seed), moss.stalk(seed) -> (vertices, faces, uv-like colour value per vertex). Lengths in metres."""
import numpy as np
def frame(d):
    d = d / np.linalg.norm(d, axis=-1, keepdims=True); a = np.where(np.abs(d[..., 2:3]) < .9, np.array([0, 0, 1.]), np.array([1., 0, 0])); x = np.cross(a, d); x /= np.linalg.norm(x, axis=-1, keepdims=True); return x, np.cross(d, x), d
def curve(r, h, lean, n=24):
    s = np.linspace(0, 1, n); az = r.uniform(0, 6.283); b = lean * s ** 1.6; p = np.zeros((n, 3)); d = np.stack([np.sin(b) * np.cos(az + .5 * s), np.sin(b) * np.sin(az + .5 * s), np.cos(b)], 1); p[1:] = np.cumsum((d[1:] + d[:-1]) / 2 * h / (n - 1), 0); return s, p, d
def carry(d):                                                             # a frame that travels along the curve without a twist
    d = d / np.linalg.norm(d, axis=1, keepdims=True); x = np.empty_like(d); x[0] = frame(d[:1])[0][0]
    for i in range(1, len(d)): v = x[i - 1] - d[i] * (x[i - 1] @ d[i]); x[i] = v / np.linalg.norm(v)
    return x, np.cross(d, x)
def tube(p, d, rad, k=5):
    x, y = carry(np.asarray(d, float)); a = np.arange(k) * 2 * np.pi / k; V = p[:, None] + rad[:, None, None] * (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]); n = len(p); i = np.arange(n - 1)[:, None] * k; j = np.arange(k)[None]; F = np.stack([i + j, i + (j + 1) % k, i + k + (j + 1) % k, i + k + j], -1).reshape(-1, 4); return V.reshape(-1, 3), F
def shoot(seed, h=.024, leaves=165, L=.0068, W=.00036, open_=74., tip=30.):
    """a haircap shoot: a stem with narrow pointed leaves in a spiral, wide open below, closed at the tip. Value: 0 old brown foot .. 1 fresh tip"""
    r = np.random.default_rng(seed); h = h * r.uniform(.8, 1.2); s, p, d = curve(r, h, r.uniform(.05, .45)); V, F = tube(p, d, .00022 * (1 - .5 * s)); C = np.repeat(s * .35, 5); Vs, Fs, Cs, n0 = [V], [F], [C], len(V)
    q = (np.arange(leaves) + .5) / leaves; q = .10 + .90 * q ** .85; P = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1); D = np.stack([np.interp(q, s, d[:, k]) for k in range(3)], 1); X, Y, D = frame(D); az = np.arange(leaves) * 2.39996 + r.normal(0, .25, leaves); O = np.cos(az)[:, None] * X + np.sin(az)[:, None] * Y; T = np.cross(D, O)
    op = np.radians(tip + (open_ - tip) * (1 - q ** 2.2) + r.normal(0, 7, leaves)); ln = L * (.55 + .75 * np.sin(np.pi * np.clip(q * .9 + .08, 0, 1)) ** .7) * r.uniform(.85, 1.15, leaves); m = 5; u = np.linspace(0, 1, m); cv = np.radians(r.uniform(5, 38, leaves))
    for j in range(leaves):
        a = op[j] + cv[j] * u; dirs = np.cos(a)[:, None] * D[j] + np.sin(a)[:, None] * O[j]; c = P[j] + np.concatenate([np.zeros((1, 3)), np.cumsum((dirs[1:] + dirs[:-1]) / 2 * ln[j] / (m - 1), 0)]); w = W * (1 - u ** 1.7) ** .8 * (.65 + .5 * np.sin(np.pi * np.clip(u + .25, 0, 1))); w[-1] = W * .03; up = np.cross(dirs, T[j]); k = .45 * w[:, None] * -up                            # folded like a little boat
        V = np.stack([c + T[j] * w[:, None] + k, c, c - T[j] * w[:, None] + k], 1).reshape(-1, 3); i = np.arange(m - 1)[:, None] * 3; F = np.concatenate([np.stack([i[:, 0] + e, i[:, 0] + e + 1, i[:, 0] + e + 4, i[:, 0] + e + 3], 1) for e in (0, 1)]); Vs.append(V); Fs.append(F + n0); n0 += len(V); Cs.append(np.repeat(np.clip(.15 + .75 * q[j] + .12 * u + r.normal(0, .05), 0, 1), 3))
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs)
def stalk(seed, h=.046):
    """the thin red stalk with its capsule; returns also the tip where a drop can hang. Value: 2 stalk .. 3 capsule"""
    r = np.random.default_rng(seed); h = h * r.uniform(.75, 1.2); s, p, d = curve(r, h, r.uniform(.15, .55), 40); V, F = tube(p, d, .00016 + .00003 * np.sin(s * 9), 7); C = np.full(len(V), 2.); n = 14; u = np.linspace(0, 1, n); ax = d[-1] + np.array([0, 0, -.35]); ax /= np.linalg.norm(ax); L = .0036; bend = np.linspace(0, 1, n)[:, None]; dd = d[-1] * (1 - bend) + ax * bend; dd /= np.linalg.norm(dd, axis=1, keepdims=True); c = p[-1] + np.concatenate([np.zeros((1, 3)), np.cumsum((dd[1:] + dd[:-1]) / 2 * L / (n - 1), 0)]); rad = .00016 + .00072 * np.sin(np.pi * np.clip(u, 0, .97)) ** .8 * (1 - .35 * u); rad[-1] = .0001; V2, F2 = tube(c, dd, rad, 14); return np.concatenate([V, V2]), [*F, *(F2 + len(V))], np.concatenate([C, np.full(len(V2), 3.)]), c[-1]
def frond(seed, L=.040, pairs=17):
    """feather moss: a flat arching frond with two rows of side shoots covered in tiny scales. Value 0..1 old..fresh"""
    r = np.random.default_rng(seed); n = 26; s = np.linspace(0, 1, n); az = r.uniform(0, 6.283); el = np.radians(62 - 58 * s ** .7 + 10 * np.sin(3 * s)); d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], 1); L = L * r.uniform(.75, 1.2); p = np.zeros((n, 3)); p[1:] = np.cumsum((d[1:] + d[:-1]) / 2 * L / (n - 1), 0); side = np.array([-np.sin(az), np.cos(az), 0.]); V, F = tube(p, d, .00020 * (1 - .6 * s), 4); Vs, Fs, Cs, n0 = [V], [F], [np.repeat(.1 + .3 * s, 4)], len(V)
    def scales(c, dd, up, sz, val):
        nonlocal n0
        k = len(c); sz = np.reshape(sz, (-1, 1)); t = np.cross(dd, up); t /= np.linalg.norm(t, axis=1, keepdims=True); sg = np.where(np.arange(k) % 2, 1., -1.)[:, None]; tip = c + dd * sz * 1.5 + t * sg * sz * .75 + up * sz * .3; a = c + t * sg * sz * .55 - dd * sz * .1; b = c - t * sg * sz * .25 + dd * sz * .55 + up * sz * .25; V = np.stack([c, a, tip, b], 1).reshape(-1, 3); F = np.arange(4 * k).reshape(-1, 4) + n0; n0 += 4 * k; Vs.append(V); Fs.append(F); Cs.append(np.repeat(val, 4))
    m = 30; q = np.linspace(.08, 1, m); P = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1); D = np.stack([np.interp(q, s, d[:, k]) for k in range(3)], 1); D /= np.linalg.norm(D, axis=1, keepdims=True); U = np.cross(np.broadcast_to(side, D.shape), D) * -1; U *= np.sign(U[:, 2:3] + 1e-9); scales(P, D, U, .0011, .3 + .6 * q)
    for j in range(pairs):
        f = (j + .7) / pairs; f = .12 + .86 * f
        for sg in (-1, 1):
            o = np.array([np.interp(f, s, p[:, k]) for k in range(3)]); dm = np.array([np.interp(f, s, d[:, k]) for k in range(3)]); dm /= np.linalg.norm(dm); up = np.cross(side, dm); up *= np.sign(up[2] + 1e-9); ln = L * .30 * np.sin(np.pi * (f * .88 + .09)) ** .8 * r.uniform(.75, 1.15); k = max(4, int(ln / .00075)); u = (np.arange(k) + .5) / k; a = np.radians(r.uniform(48, 64)); dv = np.cos(a)[None] * dm + np.sin(a) * sg * side; dv = dv[None] + up[None] * (.15 - .55 * u[:, None]) * .5 + dm[None] * u[:, None] * .35; dv /= np.linalg.norm(dv, axis=1, keepdims=True); c = o + np.cumsum(dv * ln / k, 0); scales(c, dv, np.broadcast_to(up, c.shape), .00095 * (1 - .35 * u) , np.clip(.35 + .5 * f + .25 * u + r.normal(0, .05, k), 0, 1))
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs)
def ball(r, k=12, m=8):
    a = np.arange(k) * 2 * np.pi / k; b = np.linspace(0, np.pi, m + 1)[1:-1]; V = np.concatenate([[[0, 0, 1.]], np.stack([np.sin(b)[:, None] * np.cos(a), np.sin(b)[:, None] * np.sin(a), np.cos(b)[:, None] * np.ones(k)], -1).reshape(-1, 3), [[0, 0, -1.]]]) * r; F = [(0, 1 + j, 1 + (j + 1) % k, 1 + (j + 1) % k) for j in range(k)]
    for i in range(m - 2): F += [(1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k) for j in range(k)]
    e = len(V) - 1; F += [(e, 1 + (m - 2) * k + (j + 1) % k, 1 + (m - 2) * k + j, 1 + (m - 2) * k + j) for j in range(k)]; return V, np.array(F)
def tuft(seed, kind="hair", R=.045, n=300, dew=.10):
    """many shoots on a small round cushion. returns V, F, value, material number per face (0 moss, 1 water)"""
    r = np.random.default_rng(seed); base = [shoot(seed * 100 + k) if kind == "hair" else frond(seed * 100 + k) for k in range(12)]; Vs, Fs, Cs, Ms, n0 = [], [], [], [], 0; bv, bf = ball(1.)
    for i in range(n):
        rho = R * np.sqrt((i + .5) / n) * r.uniform(.93, 1.07); th = i * 2.39996 + r.normal(0, .2); V, F, C = base[r.integers(12)]; a = r.uniform(0, 6.283); ca, sa = np.cos(a), np.sin(a); V = V @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]); t = .55 * (rho / R) ** 2 + r.normal(0, .08); ct, st = np.cos(t), np.sin(t); V = V @ np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]]); cb, sb = np.cos(th), np.sin(th); V = V @ np.array([[cb, sb, 0], [-sb, cb, 0], [0, 0, 1]]) * r.uniform(.8, 1.15); o = np.array([rho * cb, rho * sb, .010 * (1 - (rho / R) ** 2) - .006 + r.normal(0, .0015)]); V = V + o; Vs.append(V); Fs.append(F + n0); Cs.append(np.clip(C + r.normal(0, .06), 0, 1)); Ms.append(np.zeros(len(F), int)); n0 += len(V)
        if r.random() < dew * (4 if kind == "hair" else 2):
            w = V[r.integers(len(V) // 3, len(V))]; s_ = .00035 * np.exp(r.normal(0, .55)); Vs.append(bv * s_ + w); Fs.append(bf + n0); Cs.append(np.ones(len(bv))); Ms.append(np.ones(len(bf), int)); n0 += len(bv)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), np.concatenate(Ms)
