"""Bird wings feather by feather, and the way they beat. Used for cranes, pigeons and sparrows."""
from boats_geo import *
D2R = math.pi / 180
def cr(K, u):
    """Smooth curve through the rows of K at even spacing, u (n,) 0..1."""
    K = np.asarray(K, float); n = len(K) - 1; K = np.vstack([2 * K[0] - K[1], K, 2 * K[-1] - K[-2]]); s = np.clip(u, 0, 1) * n; i = np.minimum(s.astype(int), n - 1); t = (s - i)[:, None]; a, b, c, d = K[i], K[i + 1], K[i + 2], K[i + 3]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
def feather_shape(nu, nv, slim=0.0):
    """Outline of one feather: u along (0..1), v across (-1..1) and half breadth at u."""
    u = np.linspace(0, 1, nu); h = np.minimum(.34 + .66 * ss(0, .3, u), 1) * np.sqrt(np.clip(1 - np.clip((u - .68) / .325, 0, 1) ** 2.4, 0, 1)) * (1 - slim * ss(.35, .75, u)); h[-1] = .10; v = np.linspace(-1, 1, nv); return u, v, h
class Wing:
    """One left wing (+Y side), body frame +X forward. verts(pose) gives every vertex; mirror y for the other side."""
    def __init__(s, sp, lod=0, seed=0):
        s.sp = sp; rg = np.random.default_rng(seed); s.groups = []; le = s.lead; cols = sp['col']; F, C = [], []      # F flight feathers, C covert feathers: w, forward, normal offset, fan angle, length, half breadth, roll, stiffness, colour base, colour tip
        def put(T, w, fwd, nz, th, ln, wd, roll, st, c0, c1): T.append((w, fwd, nz, th + rg.normal(0, .012), ln * rg.uniform(.975, 1.025), wd, roll + rg.normal(0, .02), st, *(np.array(c0) * rg.uniform(.93, 1.05)), *(np.array(c1) * rg.uniform(.93, 1.05))))
        P, S, T = sp['n']; sc = sp['scale']; lp, ls_, lt = sp['len']; step = 1 if lod < 2 else 2
        for i in range(0, P, step): k = i / (P - 1); put(F, .64 + .355 * k, 0, 0, (16 + 70 * k ** 1.15) * D2R, lp * (.74 + .5 * k - .26 * k ** 3), sc * .029 * (1 if lod < 2 else 1.9), .16, 1.0, cols['prim'], cols['ptip'])
        for i in range(0, S, step): k = (i + .5) / S; put(F, .29 + .345 * k, 0, .001, (3 + 11 * k) * D2R, ls_ * (1.04 - .06 * k), sc * .032 * (1 if lod < 2 else 1.9), .18, .45, cols['sec'], cols['stip'])
        for i in range(0, T, step): k = (i + .5) / T; put(F, .02 + .27 * k, 0, .002, (-9 + 10 * k) * D2R, lt * (1.12 - .22 * k), sc * .044 * (1 if lod < 2 else 1.7), .15, .7, cols['ter'], cols['ter'])
        rows = [(.0, .52, .026), (.22, .36, .024), (.42, .27, .021), (.62, .21, .019), (.80, .17, .017), (.96, .13, .015)] if lod == 0 else [(.0, .52, .034), (.4, .36, .036), (.8, .26, .036)] if lod == 1 else [(.1, .62, .07)]
        for side in (1, -1):
            for r, (q, lf, wd) in enumerate(rows if side > 0 else rows[::2] if lod == 0 else rows):
                n = int(1.05 / (wd * 1.25 / (sp['span'] / 1.0)) ) if lod < 2 else 9; n = max(n, 8)
                for i in range(n):
                    w = (i + .5 + rg.uniform(-.15, .15)) / n; w = min(w, .985); base = np.interp(w, [0, .3, .62, .8, 1], [lt * .95, ls_, ls_, lp * .72, lp * .42]); c = cols['cov'] if side > 0 else cols['under']; c = np.array(c[r % len(c)] if np.ndim(c) == 2 else c); th = np.interp(w, [0, .3, .62, 1], [-6, 3, 14, 80]) * D2R; put(C, w, q, side * sc * (.0045 + .0035 * r), th, base * lf * (1.10 if side > 0 else 1.34 if r < 2 else 1.1), sc * wd * (.8 if w > .66 else 1), .14 * side, .15, c, c * (.96 if side > 0 else .9))
        nuv = ((12, 5), (6, 3)) if lod == 0 else ((8, 3), (4, 3)) if lod == 1 else ((5, 3), (4, 3)); s.t = [np.array(F).T, np.array(C).T]; s.shape = [feather_shape(*nuv[0], .28 if sp.get('slim', 1) else 0), feather_shape(*nuv[1])]; s.arm_n = (26, 12) if lod == 0 else (14, 8) if lod == 1 else (7, 6)
        Q, col, wc, rn, o = [], [], [], [], 0
        for t, (u, v, h) in zip(s.t, s.shape):
            n, a, b = t.shape[1], len(u), len(v); q = ring_faces(a, b, False); Q.append((q[None] + (np.arange(n) * a * b)[:, None, None]).reshape(-1, 4) + o); c0, c1 = t[8:11].T, t[11:14].T; tip = ss(.55, .95, u)[None, :, None, None]; col.append(np.broadcast_to(c0[:, None, None] + (c1 - c0)[:, None, None] * tip, (n, a, b, 3)).reshape(-1, 3)); wc.append(np.stack(np.broadcast_arrays(t[4][:, None, None] * u[None, :, None], t[5][:, None, None] * h[None, :, None] * v, 0 * u[None, :, None]), -1).reshape(-1, 3)); rn.append(np.repeat(rg.random(n), a * b)); o += n * a * b
        m, k = s.arm_n; Q.append(ring_faces(m, k) + o); col.append(np.broadcast_to(np.array(cols['arm']), (m * k, 3))); wc.append(np.zeros((m * k, 3))); rn.append(np.zeros(m * k)); s.Q, s.col, s.wc, s.rn = np.vstack(Q), np.vstack(col), np.vstack(wc), np.concatenate(rn); s.n = o + m * k
    def lead(s, w): return np.interp(w, [0, .12, .30, .50, .62, .8, 1], np.array([.045, .085, .115, .075, .022, .014, .008])) * s.sp['scale']      # how far the leading edge lies in front of the bones
    def chain(s, w, p):
        """Bone point, span direction, chord direction (back) and normal at span places w."""
        sp = s.sp; a, e = np.array(p['a']) * D2R, np.array(p['e']) * D2R; d = np.stack([np.sin(a), np.cos(a) * np.cos(e), np.cos(a) * np.sin(e)], 1); J = np.array([sp['root']]); 
        for i in range(3): J = np.vstack([J, J[-1] + d[i] * sp['bones'][i]])
        kn = [0, .30, .62, 1]; P = np.stack([np.interp(w, kn, J[:, i]) for i in range(3)], 1); b = [ss(.22, .38, w), ss(.56, .68, w)]; D = unit(d[0] * (1 - b[0])[:, None] + d[1] * (b[0] * (1 - b[1]))[:, None] + d[2] * b[1][:, None]); X = np.array([-1.0, 0, 0]); C_ = unit(X - D * (D @ X)[:, None]); N = np.cross(D, C_); tw = np.interp(w, [0, .3, .62, 1], p['tw']) * D2R; c, q = np.cos(tw)[:, None], np.sin(tw)[:, None]; return P, D, C_ * c - N * q, N * c + C_ * q
    def verts(s, p):
        out = []
        for t, (u, v, h) in zip(s.t, s.shape):
            w, q, nz, th, ln, wd, ro, st = t[:8]; P, D, C_, N = s.chain(w, p); P = P - C_ * (s.lead(w) * q)[:, None] + N * nz[:, None]; f = C_ * np.cos(th)[:, None] + D * np.sin(th)[:, None]; sd = np.cross(N, f); nn = N * np.cos(ro)[:, None] + sd * np.sin(ro)[:, None]; sr = np.cross(nn, f)
            U = u[None, :, None]; B = (wd[:, None] * h[None])[:, :, None] * v[None, None]; be = p['bend'] * st + p.get('droop', 0) * (1 - st) * np.interp(w, [0, .3, .6], [1, .5, 0]); z = (ln * be)[:, None, None] * U ** 2.2 - .10 * wd[:, None, None] * v[None, None] ** 2 * (1 if p['bend'] > -9 else 1)
            out.append((P[:, None, None] + f[:, None, None] * (ln[:, None, None] * U * (1 - .12 * be[:, None, None] ** 2 * U))[..., None] + sr[:, None, None] * B[..., None] + N[:, None, None] * z[..., None]).reshape(-1, 3))
        m, k = s.arm_n; w = np.linspace(0, .99, m); P, D, C_, N = s.chain(w, p); l = s.lead(w); c = P - C_ * (l * .42)[:, None]; a = np.arange(k) * TAU / k; r0 = l * .60 + .008 * s.sp['scale']; r1 = np.interp(w, [0, .3, .62, 1], [.034, .024, .014, .005]) * s.sp['scale']; out.append((c[:, None] + C_[:, None] * (r0[:, None] * np.cos(a))[..., None] + N[:, None] * (r1[:, None] * np.sin(a))[..., None]).reshape(-1, 3)); return np.vstack(out)

def stroke(ph, d=.56): ph = ph % 1; return math.cos(TAU * (ph / d * .5 if ph < d else .5 + (ph - d) / (1 - d) * .5))
def beat(ph, g=1.0, amp=1.0, up=5.0, d=.56):
    """Wing pose at beat phase ph (0 = top of the stroke), g 1 = beating, 0 = gliding. Outer joints follow later; the wing folds a little on the way up."""
    p = ph % 1; s0, s1, s2 = stroke(p, d), stroke(p - .055, d), stroke(p - .125, d); q = (p - .03) % 1; f = .5 * (1 - math.cos(TAU * (q - d) / (1 - d))) if q > d else 0.0; f *= g; down = math.sin(math.pi * p / d) if p < d else -.8 * math.sin(math.pi * (p - d) / (1 - d)); A = g * amp
    return dict(e=(up + 3 + A * 31 * s0, up - 1 + A * 35 * s1, up - 7 + A * 41 * s2 - 10 * f * amp), a=(-12 - 9 * f, 15 + 20 * f, -11 - 36 * f), tw=(3 + 1 * A * down, 2 - 3 * A * down, 1 - 8 * A * down, -2 - 15 * A * down), bend=.09 + .17 * A * down, droop=-.10 + .10 * A * down)
def beat_env(t, period, on, ph):
    """1 while beating, 0 while gliding, eased."""
    x = (t / period + ph) % 1; e = .10; return float(ss(0, e, x) * (1 - ss(on, on + e, x)))
