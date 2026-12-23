"""Ball 8,192 / breaking: torn drum wall, rail pieces, gate piece R3, bent arm, sheared bolts. numpy only; drum-local metres.
wall_mesh() + wall_vertices(state) give the bending strip. Every other part returns a Soup (vertices, faces, 'fresh' = how freshly torn the metal is)."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import geo
RM = .190; D2T = RM * math.pi / 180          # t = metres along the ring at the inner face
GAP = .00002                                 # as in machine.py: 0.02 mm of air between metal and glass. Without it the glass showed the brass below it instead of mirroring, and changed its look when the torn wall came in
WALL_DEG = (2.6, 359.6); TAB_DEG = (359.6, 362.6)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def noise1(seed, x, cell):
    r = np.random.default_rng(seed).uniform(-1, 1, 4096); x = np.asarray(x) / cell + 1000; i = np.floor(x).astype(int); f = smooth(x - i); return r[i % 4096] * (1 - f) + r[(i + 1) % 4096] * f
def ragged(seed, x, amp):
    """torn line: big steps, small teeth"""
    return amp * (.60 * lin1(seed, x, .0105) + .30 * lin1(seed + 1, x, .0037) + .13 * lin1(seed + 2, x, .0012) + .05 * lin1(seed + 3, x, .00045))
def lin1(seed, x, cell):
    """like noise1 but with corners, uneven steps"""
    x = np.asarray(x) / cell; x = x + .33 * np.sin(x * 1.7 + seed); r = np.random.default_rng(seed).uniform(-1, 1, 4096); x = x + 1000; i = np.floor(x).astype(int); f = x - i; return r[i % 4096] * (1 - f) + r[(i + 1) % 4096] * f
def noise2(seed, x, y, cell):
    """smooth noise over two ways, -1 .. 1"""
    r = np.random.default_rng(seed).uniform(-1, 1, (256, 256)); x, y = np.asarray(x) / cell + 1000, np.asarray(y) / cell + 1000; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, g = smooth(x - i), smooth(y - j); R = lambda a, b: r[(i + a) % 256, (j + b) % 256]
    return (R(0, 0) * (1 - f) + R(1, 0) * f) * (1 - g) + (R(0, 1) * (1 - f) + R(1, 1) * f) * g
def slant(seed, x):
    """ductile sheet tears along a face tilted 45 degrees; now and then the tilt flips"""
    return np.clip(noise1(seed + 11, x, .017) * 4.5, -1, 1) * .8

class Soup:
    def __init__(s): s.V, s.F, s.fresh, s.wear, s.fib, s.M, s.n = [], [], [], [], [], [], 0
    def add(s, V, faces, fresh=0., wear=0., fib=0., mat=None):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V); s.M += [0] * sum(len(f) > 0 for f in faces) if mat is None else list(mat); s.fib.append(np.broadcast_to(np.asarray(fib, float), (len(V), 3)).copy()); s.F += [np.asarray(f).reshape(-1, np.asarray(f).shape[-1]) + s.n for f in faces if len(f)]; s.fresh.append(np.broadcast_to(np.asarray(fresh, float), len(V)).copy()); s.wear.append(np.broadcast_to(np.asarray(wear, float), len(V)).copy()); s.n += len(V); return s
    def merge(s, o): return s.add(o.verts, o.F, o.fr, o.we, o.fi, o.M)
    @property
    def verts(s): return np.concatenate(s.V)
    @property
    def fr(s): return np.concatenate(s.fresh)
    @property
    def we(s): return np.concatenate(s.wear)
    @property
    def fi(s): return np.concatenate(s.fib)
def volume(V, F):
    v = 0.
    for f in F:
        for k in range(1, f.shape[1] - 1): v += np.einsum('ij,ij->', V[f[:, 0]], np.cross(V[f[:, k]], V[f[:, k + 1]])) / 6
    return v

WEAR = {}
# ------------------------------------------------------------------ sheet with thickness: two faces and rounded or torn edges
def shell(A, B, keep, torn=None, bev=.0004, seed=0, along=None, joint=(False, False), rows=7, ease=False):
    """A, B (ni, nj, 3): both faces. keep (ni-1, nj-1). torn (ni, nj): 1 on torn edges (flat sharp fracture face with fibres), 0 on machined ones (round).
    ease: the inside of a tear that runs along a whole first or last line forgets the corners of its ragged edges (coordinate 0 only); with the corners the face was folded like an accordion.
    along (ni, nj): way along the tear in metres. joint: first / last line continues in another shell, no edge there.
    -> dict V, F (m,4), mat (0 surface, 1 fracture), fresh, wear, fib, src"""
    ni, nj = A.shape[:2]; torn = np.zeros((ni, nj)) if torn is None else torn; along = np.zeros((ni, nj)) if along is None else along; rng = np.random.default_rng(seed); idx = np.arange(ni * nj).reshape(ni, nj); C = (A + B) / 2
    i, j = np.nonzero(keep); q = np.stack([idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]], 1); k2 = np.zeros((ni + 1, nj + 1), bool); k2[1:-1, 1:-1] = keep; mid = (C[:-1, :-1] + C[1:, :-1] + C[1:, 1:] + C[:-1, 1:]) / 4
    ei, ej = np.nonzero(k2[1:, 1:-1] != k2[:-1, 1:-1]); ok = ~((joint[0] & (ei == 0)) | (joint[1] & (ei == ni - 1))); ei, ej = ei[ok], ej[ok]; s = k2[1:, 1:-1][ei, ej]; E1 = np.stack([idx[ei, ej], idx[ei, ej + 1]], 1); m1 = mid[np.where(s, np.minimum(ei, ni - 2), ei - 1), ej]
    ei, ej = np.nonzero(k2[1:-1, 1:] != k2[1:-1, :-1]); s = k2[1:-1, 1:][ei, ej]; E2 = np.stack([idx[ei, ej], idx[ei + 1, ej]], 1); m2 = mid[ei, np.where(s, np.minimum(ej, nj - 2), ej - 1)]; E = np.concatenate([E1, E2]); m = np.concatenate([m1, m2])
    a, b, c, tn, al = A.reshape(-1, 3), B.reshape(-1, 3), C.reshape(-1, 3), torn.ravel(), along.ravel(); th = b - a; h = np.linalg.norm(th, axis=1); th = th / h[:, None]
    e = c[E[:, 1]] - c[E[:, 0]]; out = np.cross(e, th[E[:, 0]] + th[E[:, 1]]); out *= np.sign(np.einsum('ij,ij->i', out, (c[E[:, 0]] + c[E[:, 1]]) / 2 - m))[:, None]; D = np.zeros_like(a); np.add.at(D, E[:, 0], out); np.add.at(D, E[:, 1], out); bv = np.unique(E); d = D[bv]; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
    q0 = q[len(q) // 2]; flip = np.cross(a[q0[1]] - a[q0[0]], a[q0[3]] - a[q0[0]]) @ th[q0[0]] > 0
    t = tn[bv] > .5; be = np.minimum(bev.ravel()[bv] if isinstance(bev, np.ndarray) else bev, .45 * h[bv]); L = rows; g = np.arange(L) / (L - 1); an = np.clip(np.minimum(g, 1 - g) * 2 * (L - 1) / (L - 3), 0, 1) * math.pi / 2; sup = np.zeros(L)
    if L == 9: an = np.array([0, .5, 1, 1, 1, 1, 1, .5, 0]) * math.pi / 2; sup[[3, 5]] = .00012          # one more line next to each rounding, as in machine.round_poly(): the flat edge then shades flat, not like a pillow
    rim = []; fr = []; fb = []
    s0 = al[bv]
    for r in range(L):                                                                  # row 0 lies on face A, the last one on face B
        q_ = g[r]; o_m = be * np.sin(an[r]); de = be * (1 - np.cos(an[r])) + np.minimum(sup[r], .2 * h[bv]); de = de if q_ < .5 else h[bv] - de; de = np.where(abs(q_ - .5) < 1e-9, h[bv] / 2, de)
        mask = math.sin(math.pi * q_) ** .5; y_ = q_ * h[bv]; fibre = (.00040 * noise2(seed + 70, s0, y_, .0060) * ease + .00024 * noise2(seed + 71, s0 + .35 * y_, y_, .0027) + .00012 * noise2(seed + 72, s0 - .5 * y_, y_, .0013) + rng.uniform(-1, 1, len(bv)) * .00004) * mask          # hills and hollows both ways. Marks that ran straight across looked like planks
        o = np.where(t, fibre * np.minimum(1, h[bv] / .0045), o_m); de = np.where(t, q_ * h[bv], de); rim.append(a[bv] + d * o[:, None] + th[bv] * de[:, None])
        if ease and 0 < r < L - 1:
            for li in (0, ni - 1):
                if not (torn[li] > .5).all(): continue
                k = np.searchsorted(bv, idx[li]); sl_ = s0[k]; K = np.exp(-.5 * ((sl_[:, None] - sl_[None]) / .0026) ** 2); m_ = math.sin(math.pi * q_) ** .6 * smooth(np.minimum(sl_ - sl_[0], sl_[-1] - sl_) / .004); base = a[bv][k, 0] + th[bv][k, 0] * de[k]; rim[-1][k, 0] += (K @ base / K.sum(1) - base) * m_
        fb.append(np.stack([s0, q_ * h[bv], np.full(len(bv), q_)], 1))
    n = ni * nj; mm = len(bv); pos = np.full(n, -1); pos[bv] = np.arange(mm); V = np.concatenate([a, b] + rim); W = []; tf = (tn[E] > .5).all(1)
    for r in range(L - 1): u = 2 * n + r * mm + pos[E]; v = u + mm; W.append(np.stack([u[:, 0], u[:, 1], v[:, 1], v[:, 0]], 1))
    w3 = W[L // 2 - 1]; g_ = np.einsum('ij,ij->i', np.cross(V[w3[:, 1]] - V[w3[:, 0]], V[w3[:, 3]] - V[w3[:, 0]]), out) > 0; W = [np.where(g_[:, None], w, w[:, ::-1]) for w in W]
    FA = q[:, ::-1] if flip else q; FB = (q if flip else q[:, ::-1]) + n; F = np.concatenate([FA, FB] + W); mat = np.r_[np.zeros(2 * len(q), int), np.tile(tf.astype(int), L - 1)]; rm = np.full(n, -1); rm[bv] = np.arange(mm)
    weld = np.arange(len(V)); f_ = ~t; weld[2 * n + np.nonzero(f_)[0]] = bv[f_]; weld[2 * n + (L - 1) * mm + np.nonzero(f_)[0]] = bv[f_] + n                 # torn edges stay split from the faces: sharp and own colour
    F = weld[F]; used = np.zeros(len(V), bool); used[F.ravel()] = True; new = np.cumsum(used) - 1; src = np.r_[np.arange(n), np.arange(n), np.tile(bv, L)]
    wear = np.r_[np.zeros(2 * n), np.repeat(((g > 0) & (g < 1)) * 1., mm) * np.tile(f_, L) * .8]; fib = np.concatenate([np.zeros((2 * n, 3))] + fb)
    return dict(V=V[used], F=new[F], mat=mat, wear=wear[used], fib=fib[used], src=src[used], fresh=np.r_[np.zeros(2 * n), np.tile(t * 1., L)][used])
def joined(parts):
    n = 0; F = []
    for p in parts: F.append(p['F'] + n); n += len(p['V'])
    r = {k: np.concatenate([p[k] for p in parts]) for k in ('V', 'mat', 'wear', 'fib', 'fresh', 'near')}; r['F'] = np.concatenate(F); return r
def soup_of(r):
    if volume(r['V'] - r['V'].mean(0), [r['F']]) < 0: r['F'] = r['F'][:, ::-1]
    return Soup().add(r['V'], [r['F'][r['mat'] == k] for k in (0, 1) if (r['mat'] == k).any()], r['near'], r['wear'], r['fib'], [k for k in (0, 1) if (r['mat'] == k).any()])

# ------------------------------------------------------------------ drum wall
def _thk(u): return .0075 - (u - .006) / .016 * .0015
def wall_section(step):
    """matching points on both faces of the C section, from the tip of the lower flange to the tip of the upper: A (nj,2) (u, w), B (nj,2), way along (nj)"""
    fix = np.array([.0218, .0186, .0175, .0160, .0145, .0130, .0115, .0104]); fl = [.0218]
    for a, b in [(.0218, .0186), (.0186, .0175), (.0175, .0160), (.0160, .0145), (.0145, .0130), (.0130, .0115), (.0115, .0104), (.0104, .0086)]: k = max(1, int(round((a - b) / step))); fl += list(np.linspace(a, b, k + 1)[1:])
    fl = np.array(fl); r, f = .0002, .0012; A = [(u, 0) for u in fl]; B = [(u, _thk(u)) for u in fl]; b0 = (.006 + f, _thk(.006 + f) + f); c = np.linspace(0, 1, max(8, int(.008 / step * (2.2 if step < .001 else 1))))
    # round the corner: B runs flat, through the fillet, up; A runs flat to the sharp outer corner and up
    pb = np.array([(.0086, _thk(.0086))] + [(b0[0] - f * math.sin(x), b0[1] - f * math.cos(x)) for x in np.radians(np.linspace(0, 90, 9))] + [(.006, .0104)]); pa = np.array([(.0086, 0)] + [(r - r * math.sin(x), r - r * math.cos(x)) for x in np.radians(np.linspace(0, 90, 5))] + [(0, .0104)])
    def walk(P, c): L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return np.stack([np.interp(c * L[-1], L, P[:, k]) for k in (0, 1)], 1)
    ca = np.unique(np.r_[c, np.linspace(.12, .62, 9)]); A += list(walk(pa, ca)[1:]); B += list(walk(pb, ca)[1:]); z = np.linspace(.0104, .0315, max(3, int(.0211 / step) + 1))[1:]; zf = z if step > .001 else np.r_[np.arange(.0104, .0290, .0002)[1:], np.linspace(.0290, .0315, 6)]
    m = lambda P, x: np.concatenate([np.array(P + [(x, k) for k in zf]), (np.array(P + [(x, k) for k in z]) * [1, -1] + [0, .063])[:-1][::-1]]); A, B = m(A, 0) - [0, .0315], m(B, .006) - [0, .0315]; [np.clip(P[:, 1], GAP - .0315, .0315 - GAP, out=P[:, 1]) for P in (A, B)]; M = (A + B) / 2; return A, B, np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]
def _mean_path(P):
    """way along that does not depend on the fineness"""
    return P / P[-1] * .1085
BOLT_HOLES = [15. + 30 * k for k in range(12)]; SCREW_HOLES = [7.5 + 15 * k for k in range(24)]; RIPPED = {7.5: 1, 337.5: 1, 52.5: 1, 97.5: 1, 142.5: 1, 187.5: 1, 202.5: 1, 262.5: 1, 307.5: 1, 322.5: 1, 352.5: 1}
def diagonal(sd, path):
    """slow part of the torn line at 359.6 degrees: a little slant, never far in front of the gate"""
    return .0040 + .0010 * np.sin(path * 75 + .6) if sd == 60 else 0 * path
AMP = {60: .0021, 40: .0040}
_FP = np.linspace(0, .1085, 4001)
def torn_line(sd, PATH, H):
    """the torn line `sd` along the section: way along it, its ragged and its slanted part, and what faces A and B add to them (metres along the ring, the same on both sides of the tear)"""
    JD = diagonal(sd, PATH); sp = np.gradient(JD, PATH); XL = np.interp(PATH, _FP, np.r_[0, np.cumsum(np.hypot(np.diff(_FP), np.diff(diagonal(sd, _FP))))]); J = ragged(sd, XL, 1.) * AMP[sd] * (1 + .45 * np.clip(sp, 0, 3)); sl = slant(sd, XL) * np.minimum(H, .0065) / 2; eA, eB = (.0010 * (.65 * lin1(sd + k_, XL, .0047) + .35 * lin1(sd + k_ + 1, XL, .0015)) for k_ in (31, 41))
    return XL, J, JD, sl + eA, eB - sl
def give_way(PATH, H):
    """the two torn lines wander more than the 10 mm between them and crossed at the flange. How far each of them gives way there, for faces A and B, so that the strip between them stays at least 1.4 mm wide. Strip and wall both use it: before the tear opens its line is closed everywhere"""
    a, b = torn_line(TEARS[0], PATH, H), torn_line(TEARS[1], PATH, H); out = []
    for k in (3, 4): w0 = (TAB_DEG[1] - TAB_DEG[0]) * D2T + (a[1] + a[2] + a[k]) - (b[1] + b[2] + b[k]); out.append((.0014 + .0005 * np.log1p(np.exp((w0 - .0014) / .0005)) - w0) / 2)
    return out
def _strip(p0, p1, tear, step, dt, stretch, slits, seed, dimple=.0010, calm=False):
    """calm: the same points in the wall as it was before (smooth, every tear a closed line); the film grows from there to the torn shape.
    piece of the wall between p0 and p1 degrees. tear: (seed of the torn line or None, same) for both ends; None = goes on in the next strip. slits: (end 0/1, way along the section, length m, mouth m)"""
    SA, SB, P0 = wall_section(step); PATH = _mean_path(P0); NJ = len(SA); t0, t1 = p0 * D2T, p1 * D2T; e0, e1 = tear[0] is not None, tear[1] is not None; near = np.r_[0, .00012, .0003, .0006, .001, .0015, .0021, .0028, .0036, .0045, .0055, .0066]
    t = list(np.linspace(t0, t1, max(2, int(round((t1 - t0) / dt)) + 1))); hs = [(h, stretch.get(h, 1.), .0045, 1) for h in BOLT_HOLES if p0 + .5 < h < p1 - .5] + [(h, 1.12, .0024, 0) for h in SCREW_HOLES if p0 + .5 < h < p1 - .5]; off = np.array([-.0082, -.0058, -.0041, -.0030, -.0015]) * RM / geo.BOLT_CIRCLE
    if e0: t = [x for x in t if x > t0 + .0072] + [t0 + x for x in near]
    if e1: t = [x for x in t if x < t1 - .0072] + [t1 - x for x in near]
    for h, e, R, up in hs: c = h * D2T; t = [x for x in t if not c - .0082 * e * .94 < x < c + .0082 * e * .94 or x < t0 + .0012 * e0 or x > t1 - .0012 * e1] + [x for x in c + np.r_[off, 0, -off] * e if t0 + .002 * e0 <= x <= t1 - .002 * e1]
    t = np.unique(np.round(t, 7)); hard = np.array([c for h, e, _, _ in hs for c in h * D2T + np.r_[off, 0, -off] * e]); ok = [0]
    for i in range(1, len(t)):                                                                                  # no two lines closer than 0.1 mm; lines through holes win
        if t[i] - t[ok[-1]] > 1e-4: ok.append(i)
        elif len(hard) and np.min(abs(hard - t[i])) < 2e-7: ok[-1] = i
    t = t[ok]; ni = len(t); d0, d1 = (t - t0)[:, None], (t1 - t)[:, None]; A = np.empty((ni, NJ, 3)); B = A.copy(); A[..., 0] = B[..., 0] = t[:, None]; A[..., 1:] = SA; B[..., 1:] = SB; torn = np.zeros((ni, NJ)); keep = np.ones((ni - 1, NJ - 1), bool); N = SB - SA; H = np.linalg.norm(N, axis=1); N = N / H[:, None]; dist = np.full(ni, 9.); EDGE = {}
    for h, e, R, up in hs:                                                                                          # holes: block of cells taken out, its border pulled onto a circle
        jc = (NJ - 1 - int(np.argmin(abs(SA[:NJ // 3, 0] - .0145)))) if up else int(np.argmin(abs(SA[:NJ // 3, 0] - .0145))); c = h * D2T; x = (t - c) / (.0041 * RM / geo.BOLT_CIRCLE * e); y = (SA[:, 0] - .0145) / .0041; J = np.arange(NJ); sel = (J > NJ // 2) == bool(up); ii = np.nonzero(abs(x) <= 1.001)[0]; jj = np.nonzero((abs(y) <= 1.001) & sel & (abs(SA[:, 1]) > .031))[0]
        X, Y = np.meshgrid(x[ii], y[jj], indexing='ij'); m = np.maximum(abs(X), abs(Y)); w = np.arctan2(Y, X); keep[ii[0]:ii[-1], jj[0]:jj[-1]] = False; r = R * m
        for P in (A, B): P[np.ix_(ii, jj, [0])] = (c + r * np.cos(w) * (1 if calm else e) * RM / geo.BOLT_CIRCLE)[..., None]; P[np.ix_(ii, jj, [1])] = (.0145 + r * np.sin(w))[..., None]
        if up: continue
        torn[ii[0]:ii[-1] + 1, jj[0]:jj[-1] + 1] = 1; rr = np.hypot((t[:, None] - c) * geo.BOLT_CIRCLE / RM, SA[:, 0] - .0145); pull = -dimple * (not calm) * np.exp(-(rr / .0048) ** 2) * (SA[:, 1] < -.02) * (abs(SA[:, 0]) > .003); A[..., 2] += pull; B[..., 2] += pull * .8      # the screw was pulled out downwards
        if h in RIPPED:                                                                                            # and some screws tore the flange open to its edge
            ic = int(np.argmin(abs(t - c))); keep[ic - 1:ic + 1, :jj[0] + 1] = False; jo = np.arange(0, jj[0] + 1); f = 1 - (SA[jo, 0] - .0145) / .0071; zig = lin1(seed + int(h), SA[jo, 0], .0013) * .0011
            for s_, k in ((-1, ic - 1), (1, ic + 1)):
                g = s_ * .00006 if calm else s_ * (.0007 + .0022 * (1 - f) ** 1.5) + zig * (1 if s_ > 0 else .7); torn[k, jo] = 1
                for P in (A, B): P[k, jo, 0] = c + g; P[k, jo, 2] += (.9 if s_ > 0 else -.5) * dimple * (1 - f) * (not calm)
    for d, sd, on in ((d0, tear[0], e0), (d1, tear[1], e1)):
        if not on: continue
        sgn = 1 if d is d0 else -1; XL, J_, JD, lA, lB = torn_line(sd, PATH, H); EDGE[0 if d is d0 else -1] = XL; near_ = 1 - smooth(d / min(.013, .85 * (t1 - t0))); J_ = J_ * near_ + JD * np.clip(1 - d / min(.0275, .9 * (t1 - t0)), 0, 1); f2 = 1 - smooth(d / .0035); A[..., 0] += J_ + lA * f2; B[..., 0] += J_ + lB * f2          # both faces have their own line (the same on both sides of the tear)
        if t1 - t0 > .02:
            gA, gB = give_way(PATH, H); A[..., 0] += sgn * gA * near_; B[..., 0] += sgn * gB * near_
        k = 1 - (.17 + .06 * noise1(sd + 5, PATH, .006)) * (1 - smooth(d / .0050)) * (not calm); M = (A + B) / 2; A[..., 1:] = (M + (A - M) * k[..., None])[..., 1:]; B[..., 1:] = (M + (B - M) * k[..., None])[..., 1:]                 # a little thinner towards the tear
        c = np.clip(1 - d / .020, 0, 1) ** 2.2 * (.35 if t1 - t0 < .02 else 1) * (not calm); v = (.0016 * noise1(sd + 6, PATH, .015) + .0006 * noise1(sd + 7, PATH, .006) + .0012 * sgn * 0) * c; v = np.where((SA[:, 1] < -.0245) & (v > 0) & (dimple == 0), v, v); v = np.where((SA[:, 1] < -.0238) & (dimple == 0), np.abs(v), v); A[..., 1:] += v[..., None] * N; B[..., 1:] += v[..., None] * N; torn[0 if d is d0 else -1] = 1; dist = np.minimum(dist, d[:, 0])
        for end, way, length, mouth in slits:                                                                      # short tears that run on into the strip
            if (end == 0) != (d is d0): continue
            j = int(np.argmin(abs(PATH - way))); dd = d[:, 0]; r = np.nonzero(dd <= length)[0]; keep[r[:-1], j] = False; ax = 1 if abs(SA[j, 1]) > .024 and SA[j, 0] > .002 else 2; gap = dd[r] * 0 + .00001 - abs(SA[j + 1, ax - 1] - SA[j, ax - 1]) if calm else .00008 + mouth * np.clip(1 - dd[r] / length, 0, 1) ** 1.2; x = PATH - (PATH[j] + PATH[j + 1]) / 2; dr = np.sign(SA[min(j + 3, NJ - 1), ax - 1] - SA[j - 3, ax - 1])
            same = (abs(SA[:, 2 - ax] - SA[j, 2 - ax]) < 1e-6) & (abs(x) < .012); mv = np.sign(x) * np.exp(-(x / .0045) ** 2) * same; wob = lin1(sd + 90 + j, dd[r], .0016) * .0005 * (not calm); sh = dr * (gap[:, None] / 2 * mv + wob[:, None] * np.exp(-(x / .0045) ** 2) * same)
            for P in (A, B): P[r, :, ax] += sh
            torn[r, j] = torn[r, j + 1] = 1
    if e0 and e1 and t1 - t0 < .02:                      # the narrow strip between the two tears: both torn lines wander more than it is wide, so it crossed over itself at the flange. At least 1.4 mm stay, and the lines inside follow both edges evenly
        g = ((t - t0) / (t1 - t0))[:, None]
        for P in (A, B): w0 = P[-1, :, 0] - P[0, :, 0]; w1 = .0014 + .0005 * np.log1p(np.exp((w0 - .0014) / .0005)); lo = P[0, :, 0] - (w1 - w0) / 2; P[..., 0] = lo + w1 * g
    al = PATH[None] + t[:, None]
    for k_, x_ in EDGE.items(): al[k_] = x_
    r = shell(A, B, keep, torn, bev=.0002, seed=seed, along=al, joint=(not e0, not e1), rows=9, ease=True); r['near'] = np.maximum(r['fresh'], .55 * (1 - smooth(dist[r['src'] // NJ] / .0035))); return r
TEARS = (40, 60)                                    # the torn line at 2.6 (362.6) degrees and at 359.6 degrees, the same for strip and tab
def wall_mesh(calm=False):
    """-> dict base (n,3): t metres along the ring, u = r - .190, w = z - .0315; faces (m,4); mat (m); fresh, wear (n); fib (n,3)"""
    st = {15.: 1.5, 45.: 1.2, 345.: 1.35, 315.: 1.2}; a, b = 11.4, 348.9
    r = joined([_strip(WALL_DEG[0], a, (TEARS[0], None), .0005, .0016, st, [(0, .040, .0125, .0020), (0, .0095, .008, .0012)], 3, calm=calm), _strip(a, b, (None, None), .0019, .0040, st, [], 4, calm=calm), _strip(b, WALL_DEG[1], (None, TEARS[1]), .0005, .0016, st, [(1, .068, .0130, .0018), (1, .101, .0085, .0011)], 5, calm=calm)])
    if volume(wall_vertices(rest_state(), r['V']), [r['F']]) < 0: r['F'] = r['F'][:, ::-1]
    return dict(base=r['V'], faces=r['F'], mat=r['mat'], fresh=r['near'], wear=r['wear'], fib=r['fib'])
def rest_state(n=116):
    """the unbroken ring in the form the solver sends it"""
    p = np.radians(np.linspace(*WALL_DEG, n)); th = geo.THETA_GATE - p; s = np.zeros((n, 6)); s[:, 0] = RM * np.cos(th); s[:, 1] = RM * np.sin(th); s[:, 2] = th - math.pi / 2; s[:, 5] = 1; return s
def wall_vertices(state, base):
    """state (n, 6): x, y of the inner face, direction angle of the strip (towards growing phi), tilt outwards, height offset, stretch, at n stations evenly from 2.6 to 359.6 degrees -> vertices, drum-local"""
    S = np.array(state, float); S[:, 2] = np.unwrap(S[:, 2]); n = len(S); h = (WALL_DEG[1] - WALL_DEG[0]) * D2T / (n - 1); x = (base[:, 0] - WALL_DEG[0] * D2T) / h; c = np.clip(x, 0, n - 1); i = np.minimum(c.astype(int), n - 2); f = (c - i)[:, None]
    G = np.empty((n + 2, 6)); G[1:-1] = S; G[0] = 2 * S[0] - S[1]; G[-1] = 2 * S[-1] - S[-2]; a, b, d, e = G[i], G[i + 1], G[i + 2], G[i + 3]
    P = b + .5 * f * (d - a + f * (2 * a - 5 * b + 4 * d - e + f * (3 * (b - d) + e - a))); lim = h / .12; ex = (x - c) * np.where(x < 0, np.clip(S[1, 2] - S[0, 2], -lim, lim), np.clip(S[-1, 2] - S[-2, 2], -lim, lim)); q = P[:, 2] + ex / 2; ca, sa = np.cos(q), np.sin(q); q = P[:, 2] + ex; cn, sn = np.cos(q), np.sin(q); st = np.maximum(P[:, 5], .2); over = (x - c) * h * st; th = 1 / np.sqrt(st)
    u = base[:, 1] * th; w = base[:, 2]; ct, si = np.cos(P[:, 3]), np.sin(P[:, 3]); o = u * ct + w * si; return np.stack([P[:, 0] + ca * over - sn * o, P[:, 1] + sa * over + cn * o, .0315 + P[:, 4] + w * ct - u * si], 1)
def ring_place(b, r0=RM):
    """(t, u, w) -> unbroken drum-local position"""
    th = geo.THETA_GATE - b[:, 0] / RM; r = r0 + b[:, 1]; return np.stack([r * np.cos(th), r * np.sin(th), .0315 + b[:, 2]], 1)

# ------------------------------------------------------------------ plain bodies
def box(half, bev, sub=(1, 1, 1), seg=3):
    """box with round edges, sub = how many cells along x, y, z"""
    half = np.array(half, float); a = 1 - np.cos(np.linspace(0, math.pi / 2, seg + 1)); a = np.sin(np.linspace(0, math.pi / 2, seg + 1)) ; L = []
    for h, n in zip(half, sub): e = h - bev; k = np.tan(np.linspace(0, math.pi / 4, seg + 1)) * bev; L.append(np.r_[-e - k[::-1], np.linspace(-e, e, n + 1)[1:-1], e + k])
    S = Soup()
    for ax in range(3):
        p, q = [(1, 2), (2, 0), (0, 1)][ax]; X, Y = np.meshgrid(L[p], L[q], indexing='ij'); n, m = X.shape; idx = np.arange(n * m).reshape(n, m); f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        for s in (1, -1): V = np.zeros((n * m, 3)); V[:, ax] = s * half[ax]; V[:, p] = X.ravel(); V[:, q] = Y.ravel(); S.add(V, [f if s > 0 else f[:, ::-1]])
    V = S.verts; c = np.clip(V, -(half - bev), half - bev); d = V - c; l = np.linalg.norm(d, axis=1)[:, None]; S.V = [c + d / l * bev]; S.wear = [((np.abs(d) > bev * .12).sum(1) >= 2) * .9]
    _, a, b = np.unique(np.round(S.V[0] / 1e-8).astype(np.int64), axis=0, return_index=True, return_inverse=True); b = b.ravel()      # weld the six sides
    S.V = [S.V[0][a]]; S.wear = [S.wear[0][a]]; S.fresh = [np.zeros(len(a))]; S.fib = [np.zeros((len(a), 3))]; S.F = [b[f] for f in S.F]; S.n = len(a); return S
def put(S, origin, ex, ey, ez):
    M = np.array([ex, ey, ez], float); V = S.verts @ M + np.array(origin); 
    S.V = [V]; S.F = [f[:, ::-1] for f in S.F] if np.linalg.det(M) < 0 else S.F; S.fresh = [S.fr]; S.wear = [S.we]; S.fib = [S.fi]; return S
def lathe(prof, n=48, fresh=None):
    """profile [(r, z)] from bottom to top, ends closed"""
    P = np.array(prof, float); a = np.arange(n) * 2 * math.pi / n; V = np.stack([P[:, None, 0] * np.cos(a), P[:, None, 0] * np.sin(a), np.repeat(P[:, None, 1], n, 1)], -1); idx = np.arange(len(P) * n).reshape(-1, n); nx = np.roll(idx, -1, 1)
    return Soup().add(V, [np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4), idx[0][::-1][None], idx[-1][None]], 0 if fresh is None else np.repeat(fresh, n))
def rbar(p0, p1, r, z): return None

# ------------------------------------------------------------------ rail pieces
SLOT_BEV = .00025
_TAN = np.tan(np.linspace(-math.pi / 4, math.pi / 4, 13))
def slot_grid(centres, w, z0, z1, x0, x1, top, xs=(), zs=(), bar=(.00015,)):
    """grid lines for a sheet x0 .. x1, 0 .. top with upright slots (ends fully round). -> x lines, z lines, keep, place(X, Z) that pulls the block borders onto the slot outline"""
    r = w / 2; R = r + SLOT_BEV; c0, c1 = z0 + r, z1 - r; e = .0004; X = [x0, x1, *xs]; Z = [e, e + .00015, top - e, top - e - .00015, *np.linspace(c0, c1, 11), *zs]
    for a in np.linspace(e, c0 - R, 8): Z += [a, top - a]
    Z += [c0 - R - .00015, c1 + R + .00015] + list(c0 + R * _TAN[_TAN <= 1e-9]) + list(c1 + R * _TAN[_TAN >= -1e-9])
    for c in centres: X += list(c + R * _TAN) + [c - R - b for b in bar] + [c + R + b for b in bar]
    hard = np.array([x0, x1] + [c + s * R for c in centres for s in (-1, 1)]); hz = np.array([e, top - e, c0 - R, c1 + R])
    def tidy(v, hard, lo, hi, d=4e-5):
        v = np.unique(np.round([q for q in v if lo - 1e-9 <= q <= hi + 1e-9], 8)); o = [v[0]]
        for q in v[1:]:
            if q - o[-1] > d: o.append(q)
            elif np.min(abs(hard - q)) < 2e-8: o[-1] = q
        return np.array(o)
    X, Z = tidy(X, hard, x0, x1), tidy(Z, hz, e, top - e); keep = np.ones((len(X) - 1, len(Z) - 1), bool); mx, mz = (X[1:] + X[:-1]) / 2, (Z[1:] + Z[:-1]) / 2; PX, PZ = np.meshgrid(X, Z, indexing='ij'); sl = np.zeros(PX.shape, bool)
    for c in centres:
        keep[np.ix_(abs(mx - c) < R, (mz > c0 - R) & (mz < c1 + R))] = False; i = np.nonzero(abs(X - c) <= R + 1e-8)[0]
        for zc, sg in ((c0, -1), (c1, 1)):
            j = np.nonzero((sg * (Z - zc) >= -1e-9) & (sg * (Z - zc) <= R + 1e-8))[0]; a, b = np.meshgrid((X[i] - c) / R, (Z[j] - zc) / R, indexing='ij'); m = np.maximum(abs(a), abs(b)); h = np.maximum(np.hypot(a, b), 1e-12); PX[np.ix_(i, j)] = c + R * m * a / h; PZ[np.ix_(i, j)] = zc + R * m * b / h
        sl[np.ix_(i, (Z >= c0 - R - 1e-8) & (Z <= c1 + R + 1e-8))] = True
    return X, Z, keep, PX, PZ, sl
RAIL_TEARS = {160: 21, 230: 43, 305: 65}            # the breaks run through the middle of these slots (at most 1.4 degrees from the solver's 160, 230, 305)
def rail_strip(p0, p1, e0, e1, seed):
    """rail between two angles with its upright slots. A torn end goes through the middle of a slot: only the narrow bridges above and below are torn, the next bar is pulled out of line"""
    k = math.pi / 180 * .175; S = np.degrees(geo.rail_slots()); q0, q1 = S[RAIL_TEARS[p0]] if e0 else p0, S[RAIL_TEARS[p1]] if e1 else p1; t0, t1 = q0 * k, q1 * k; C = [c * k for c in S if q0 - 1e-6 <= c <= q1 + 1e-6]; near = np.array([0, .0001, .00025, .0005, .0008, .0012, .0017, .0022, .0028]); xs = list(t0 + near) * e0 + list(t1 - near) * e1; cut = {}
    for on, p, end in ((e0, p0, 0), (e1, p1, 1)):                                       # at two ends the last bar is broken through as well
        if on and (p, end) in ((160, 0), (230, 0)): cut[end] = {160: .0335, 230: .0205}[p]
    zs = [c + d for c in cut.values() for d in np.r_[-np.array([.0003, .0006, .0011, .0018, .0028]), .0003, .0006, .0011, .0018, .0028, -.00006, .00006]]
    X, Z, keep, PX, PZ, sl = slot_grid(C, geo.SLOT_W, geo.SLOT_Z0, geo.SLOT_Z1, t0, t1, geo.RAIL_H, xs, zs, (.00015, .0008, .0014)); ni, nj = PX.shape; TA, TB = PX.copy(), PX.copy(); ZA, ZB = PZ.copy(), PZ.copy(); of = np.zeros((ni, nj)); hw = np.full((ni, nj), .001); torn = np.zeros((ni, nj)); dist = np.full(ni, 9.); L = geo.SLOT_W / 2
    for d, on, p, end in (((X - t0)[:, None], e0, p0, 0), ((t1 - X)[:, None], e1, p1, 1)):
        if not on: continue
        sd = 200 + int(p); s_ = 1 if end == 0 else -1; low = Z < geo.RAIL_H / 2; rg = np.where(low, ragged(sd, Z, 1.), ragged(sd + 40, Z, 1.)); mid = np.where(low, *[(-.0016, .0012), (.0013, -.0011), (-.0008, -.0015)][int(p) % 3]); J_ = (mid + rg * .0011) * np.clip(1 - d / L, 0, 1); slope = slant(sd, Z) * .0009 * (1 - smooth(d / .0016)); TA += J_ - slope; TB += J_ + slope
        hw *= 1 - (.30 + .08 * noise1(sd + 5, Z, .003)) * (1 - smooth(d / .0022)); torn[0 if end == 0 else -1] = 1; dist = np.minimum(dist, d[:, 0]); u = np.clip(1 - d / .0115, 0, 1) ** 1.6; hgt = (Z / geo.RAIL_H - .5) * 2; bend = {(160, 1): (.0024, .0016), (160, 0): (.0030, -.0012), (230, 1): (-.0021, .0018), (230, 0): (.0026, .0014), (305, 1): (.0028, -.0010), (305, 0): (.0017, .0013)}[(p, end)]
        of += u * (bend[0] * (1 - .55 * hgt ** 2) + bend[1] * hgt) + np.clip(1 - d / L, 0, 1) ** 2 * np.where(low, .0011, -.0009) * s_                          # the last bar bows out, the torn stubs curl
        if end in cut:                                                                   # bar broken through: both stumps lean different ways
            zc = cut[end]; bar = (d[:, 0] > L + .00005) & (d[:, 0] < L + .0037); j = int(np.argmin(abs(Z - zc + .00006))); i = np.nonzero(bar)[0]; i = np.arange(i[0] - (0 if not sl[i[0], j] else 0), i[-1] + 1); inner = np.nonzero(~(~keep[:, j]))[0]; near_cells = [c for c in inner if L < (d[c, 0] + d[c + 1, 0]) / 2 < L + .0036]; keep[near_cells, j] = False; ii = np.arange(min(near_cells), max(near_cells) + 2); torn[ii, j] = torn[ii, j + 1] = 1
            g = .0007 + .0005 * lin1(sd + 3, X[ii], .0011) + .0003 * lin1(sd + 4, X[ii], .0004); up = np.clip(1 - (Z - zc) / .016, 0, 1) ** 2 * (Z > zc); dn = np.clip(1 - (zc - Z) / .013, 0, 1) ** 2 * (Z <= zc); fz = np.exp(-((Z - zc) / .0016) ** 2); of[ii] += .0034 * up - .0022 * dn; sg = np.where(Z > zc, 1., -1.); wob = .0005 * lin1(sd + 6, X[ii], .0013)[:, None]
            for ZZ, tl in ((ZA, 1), (ZB, -1)): ZZ[ii] += sg * g[:, None] / 2 * fz + wob * fz + tl * .00045 * fz
            hw[ii] *= 1 - .28 * np.exp(-((Z - zc) / .0014) ** 2)
    def P(T, r, z): th = geo.THETA_GATE - T / .175; return np.stack([r * np.cos(th), r * np.sin(th), z], -1)
    bev = np.where(sl, SLOT_BEV, .0004); r = shell(P(TA, .175 - hw + of, ZA), P(TB, .175 + hw + of, ZB), keep, torn, bev=bev, seed=seed, along=PZ + PX); r['near'] = np.maximum(r['fresh'], .5 * (1 - smooth(dist[r['src'] // nj] / .0016))); return soup_of(r)
def slat_part(i):
    """slat with its slot; drum-local, standing up"""
    w, t = geo.SLAT_W, geo.SLAT_T / 2; e = .0004; X, Z, keep, PX, PZ, sl = slot_grid([0.], getattr(geo, 'SLAT_SLOT_W', .0032), geo.SLOT_Z0, geo.SLOT_Z1, -w / 2 + e, w / 2 - e, geo.SLAT_H, (), (), (.00015,)); (x, y), d = geo.slat(i); d = np.array([*d, 0.]); n = np.array([-d[1], d[0], 0]); F = lambda s: np.array([x, y, 0]) + PX[..., None] * d + s * t * n + PZ[..., None] * np.array([0, 0, 1.])
    r = shell(F(-1), F(1), keep, None, bev=np.where(sl, SLOT_BEV, e), seed=i, along=PZ); r['near'] = np.zeros(len(r['V'])); return soup_of(r)
def frame(phi): e, f = geo.e_dir(phi), geo.f_dir(phi); return np.array([*e, 0.]), np.array([*f, 0.]), np.array([0, 0, 1.])
def gate_part():
    """steel: raised gate with its spike"""
    e, f, z = frame(0); rm = (geo.GATE_R0 + geo.GATE_R1) / 2; T, H = geo.GATE_T, geo.GATE_H; S = put(box(((geo.GATE_R1 - geo.GATE_R0) / 2, T / 2, H / 2), .0005, (6, 3, 14)), e * rm + f * T / 2 + z * H / 2, e, f, z)
    a = np.radians(np.linspace(0, 90, 9)); rt, rb, L = geo.SPIKE_TIP_R, geo.SPIKE_BASE_R, geo.SPIKE_L; prof = [(rb + .0006, -.0004), (rb + .0006, .0001), (rb + .0002, .0004)] + [(rb + (rt - rb) * x, .0004 + (L - rt - .0004) * x) for x in np.linspace(.08, 1, 8)] + [(rt * math.cos(x), L - rt + rt * math.sin(x)) for x in a[1:-1]] + [(1e-5, L)]
    return S.merge(put(lathe(prof, 40), e * rm + z * geo.SPIKE_Z, e, z, -f))
RAIL_SCREWS = np.degrees(np.linspace(geo.PHI_ROOT + .10, 2 * math.pi - .10, 11))        # as in machine.py: 1.8 mm screws that come up through the floor glass
def screw_stub(R, z0, z1, seed, lean=0., pitch=.00035, n=28):
    """threaded steel stub standing on z1 (inside the part), snapped off at its lower end z0"""
    rng = np.random.default_rng(seed); d = np.r_[0, .00012, .0003, .0006, .001]; z = np.unique(np.round(np.r_[np.arange(z0 + .0012, z1, pitch / 4), z0 + d, z1], 7)); a = np.arange(n) * 2 * math.pi / n; D = (z - z0)[:, None]; fade = 1 - smooth(D / .0011)
    r = (R - .16 * R * np.abs(((z[:, None] / pitch - a / (2 * math.pi)) % 1) * 2 - 1)) * (1 - .18 * fade); Z = z[:, None] + (.35 * R * np.cos(a - seed) + .12 * R * noise1(seed, a, .5)) * fade; b = lean * np.clip((.0005 - z) / .003, 0, 2)[:, None] ** 2 * .003
    V = np.stack([r * np.cos(a) + b, r * np.sin(a), Z], -1); m = len(z); idx = np.arange(m * n).reshape(m, n); nx = np.roll(idx, -1, 1); F = [np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4)]; P = [V.reshape(-1, 3)]; prev = idx[0]; cnt = m * n; c0 = V[0].mean(0)
    for q in (.8, .55, .28): p = c0 + (V[0] - c0) * q; p[:, 2] += R * .25 * (1 - q) + rng.uniform(-1, 1, n) * R * .10; P.append(p); cur = np.arange(cnt, cnt + n); cnt += n; F.append(np.stack([prev, cur, np.roll(cur, -1), np.roll(prev, -1)], 1)); prev = cur
    F += [prev[::-1][None], idx[-1][None]]; return Soup().add(np.concatenate(P), F, np.r_[np.repeat(np.clip(1 - D[:, 0] / .0005, 0, 1), n), np.ones(3 * n)], 0., 0., [0] + [1] * 4 + [0])
def rail_stubs(i):
    """what is left of the floor screws in R0 .. R2; R3 has none, it has to stand flat"""
    p = [87, 160, 230, 305][i:i + 2]; S = Soup()
    for k, q in enumerate(RAIL_SCREWS):
        if p[0] + 2 < q < p[1] - 2: e, f, z = frame(math.radians(q)); S.merge(put(screw_stub(.0009, -[.0016, .0034, .0023, .0045][(k * 3 + i) % 4], .0012, 700 + k, [.12, -.25, .3][k % 3]), e * .175, e, f, z))
    return S
def above(S):
    for V in S.V: V[:, 2] = np.maximum(V[:, 2], GAP)
    return S
def rail(i):
    p = [87, 160, 230, 305, 360]; return above(rail_strip(p[i], p[i + 1], 1 if i else 0, 1 if i < 3 else 0, 300 + i))
def tab_part(calm=False):
    r = _strip(*TAB_DEG, (TEARS[1], TEARS[0]), .0005, .0010, {}, [], 21, dimple=0., calm=calm); r['V'] = ring_place(r['V']); r['V'][:, 2] = np.clip(r['V'][:, 2], GAP, 2 * .0315 - GAP); return soup_of(r)
def r3_parts(calm=False):
    """brass soup and steel soup of the piece the film ends with"""
    b = rail(3).merge(tab_part(calm)); e, f, z = frame(0); T, H = geo.GATE_T, geo.RAIL_H; h = H / 2
    for r0, r1, a0, a1 in [(.1738, .1761, -.0010, .0062), (.1757, .1790, T + .0001, .0080), (.1876, .1902, T + .0001, .0080)]:   # guide post: holds the gate from behind on the rail side and on the wall side
        b.merge(put(box(((r1 - r0) / 2, (a1 - a0) / 2, h), .0005, (2, 2, 10)), e * (r0 + r1) / 2 + f * (a0 + a1) / 2 + z * h, e, f, z))
    return above(b), gate_part()

# ------------------------------------------------------------------ bolts
_r = np.random.default_rng(4); TURN = [(_r.uniform(0, 6), _r.uniform(0, 6)) for _ in range(12)]      # same turns as in machine.py
def bolt(k, part):
    """part 'h' head with washer and stub, 'n' nut with stub"""
    B = dict(washer_r=.0072, washer_t=.0012, af=.011, head_h=.0048, nut_h=.0055, shear=.0638, tip=.0472); t = geo.THETA_GATE + math.radians((k + .5) * 30); c = np.array([geo.BOLT_CIRCLE * math.cos(t), geo.BOLT_CIRCLE * math.sin(t), 0]); a0 = TURN[k][part == 'n']; top = geo.DEPTH + geo.LID_T; n = 40; S = Soup(); rng = np.random.default_rng(500 + k); R = geo.BOLT_R
    def shank(z0, z1, torn_top, thread):
        L = z1 - z0; d = np.r_[0, .0002, .0005, .0009, .0014, .002, .0028]; z = np.unique(np.round(np.r_[np.arange(z0, z1, .000125 if thread else .0008), (z1 - d) if torn_top else (z0 + d), z1], 7)); a = np.arange(n) * 2 * math.pi / n; D = (z1 - z if torn_top else z - z0)[:, None]; r = np.full((len(z), n), R - (.00005 if not thread else 0))
        if thread: r = r - .00055 * np.abs(((z[:, None] / .001 - a / (2 * math.pi)) % 1) * 2 - 1) ** .8
        neck = 1 - .20 * (1 - smooth(D / .0026)); r = r * neck; Z = np.repeat(z[:, None], n, 1); sl = (.0007 * np.cos(a - t) + .00025 * noise1(k, a, .5)) * (1 - smooth(D / .003)); Z = Z + sl; V = np.stack([r * np.cos(a), r * np.sin(a), Z], -1); m = len(z); idx = np.arange(m * n).reshape(m, n); nx = np.roll(idx, -1, 1); F = [np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4)]
        end = -1 if torn_top else 0; ring = V[end]; P = [V.reshape(-1, 3)]; prev = idx[end]; cnt = m * n; sgn = 1 if torn_top else -1                       # torn face: rough cup on one half, cone on the other
        for q in (.86, .7, .52, .34, .16): p = ring.copy(); p[:, :2] *= q; p[:, 2] = ring[:, 2] * q + ring[:, 2].mean() * (1 - q) - .0006 * (1 - q) ** .7 * smooth((1 - q) / .3) + rng.uniform(-1, 1, n) * .00012; P.append(p); cur = np.arange(cnt, cnt + n); cnt += n; f = np.stack([prev, np.roll(prev, -1), np.roll(cur, -1), cur], 1); F.append(f if sgn > 0 else f[:, ::-1]); prev = cur
        F.append((prev if sgn > 0 else prev[::-1])[None]); other = idx[0][::-1] if torn_top else idx[-1]; F.append(other[None]); fr = np.r_[np.repeat(np.clip(1 - D[:, 0] / .0016, 0, 1), n), np.ones(5 * n)]; S.add(np.concatenate(P), F, fr)
    def hexa(z0, h, both):
        m = 72; a = np.arange(m) * 2 * math.pi / m; ap = B['af'] / 2; rh = ap / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6); rc = ap * .985; hi = np.arange(6); L = []
        def ring(r, z): L.append(np.stack([r * np.cos(a + a0), r * np.sin(a + a0), np.broadcast_to(z, m)], 1))
        ch = lambda r: np.maximum(0, r - rc) * .5
        lo = z0 + (ch(rh) if both else 0); up = z0 + h - ch(rh); ring(np.minimum(rh, rc), z0); ring(rh, lo + .00004); ring(rh, up); ring(np.minimum(rh, rc), z0 + h); V = np.concatenate(L); idx = np.arange(4 * m).reshape(4, m); nx = np.roll(idx, -1, 1)
        S.add(V, [np.stack([idx[:-1], nx[:-1], nx[1:], idx[1:]], -1).reshape(-1, 4), idx[0][::-1][None], idx[-1][None]])
    if part == 'h':
        shank(B['shear'], top + .0005, False, True); w, b = B['washer_r'], .00015; S.merge(put(lathe([(w - b, top), (w, top + b), (w, top + B['washer_t'] - b), (w - b, top + B['washer_t'])], 64), (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))); hexa(top + B['washer_t'], B['head_h'], False)
    else: shank(B['tip'], B['shear'], True, True); hexa(.055 - B['nut_h'], B['nut_h'], True)
    S.V = [S.verts + c]; return S

# ------------------------------------------------------------------ arm
def arm_straight():
    """hub, bar, paddle, finger at arm angle phi = 0: bar along +X (radius), travel direction = -Y (clockwise). Axis at the origin"""
    z = (geo.BAR_Z0 + geo.BAR_Z1) / 2; S = Soup(); X, Y, Z = np.eye(3); bz = (geo.BAR_Z1 - geo.BAR_Z0) / 2
    S.merge(put(box((geo.BAR_R1 / 2, geo.BAR_W / 2, bz), .0006, (110, 8, 3)), (geo.BAR_R1 / 2, 0, z), X, Y, Z)); r0, r1 = geo.PADDLE_R0 - .002, geo.PADDLE_R1; h = (geo.BAR_Z0 + .0005 - geo.PADDLE_Z0) / 2
    S.merge(put(box(((r1 - r0) / 2, geo.PADDLE_T / 2, h), .0006, (100, 2, 34)), ((r0 + r1) / 2, 0, geo.PADDLE_Z0 + h), X, Y, Z)); r0, r1 = geo.FINGER_R0, geo.FINGER_R1; S.merge(put(box(((r1 - r0) / 2, geo.FINGER_T / 2, h), .0006, (3, 3, 34)), ((r0 + r1) / 2, 0, geo.PADDLE_Z0 + h), X, Y, Z))
    H = geo.HUB_R; b = .0008; S.merge(lathe([(H - b, geo.PADDLE_Z0), (H, geo.PADDLE_Z0 + b), (H, geo.BAR_Z1 - b), (H - b, geo.BAR_Z1)], 72)); return S
def bend_arm(P, k=1.):
    """the burst has lifted the arm: P (n,3) in the arm's own frame (radius +X, travel -Y, axis at the origin) -> bent. Works on any mesh of the arm"""
    P = np.asarray(P, float); x, y, z = P.T; zc = .0585; a1 = math.radians(35) * k; x0, x1 = .030, .118; s = np.clip((x - x0) / (x1 - x0), 0, 1); a = a1 * (s * s * (3 - 2 * s) * .8 + .2 * s); g = np.linspace(0, .2, 801); sg = np.clip((g - x0) / (x1 - x0), 0, 1); ag = a1 * (sg * sg * (3 - 2 * sg) * .8 + .2 * sg); dx = np.gradient(g)
    cx = np.interp(x, g, np.cumsum(np.cos(ag) * dx) - np.cos(ag[0]) * dx[0]); cx = cx + np.minimum(x, 0); cz = np.interp(x, g, np.cumsum(np.sin(ag) * dx) - np.sin(ag[0]) * dx[0]); w = smooth((x - .017) / .03); d = z - zc; low = np.clip(-(d + .003) / .055, 0, 1)
    tw = k * w * (.42 * smooth((x - .05) / .11) + .10 * np.sin(x * 60)); crease = k * w * (.010 * np.exp(-((x - .098 - .35 * low * .05) / .011) ** 2) - .006 * np.exp(-((x - .148) / .016) ** 2) + .004 * np.sin(x * 95 + 2 * low)) * low ** 1.3
    fing = np.where(x > .1765, k * .017 * low ** 1.7, 0); Y = y + crease + fing; c, sn = np.cos(tw), np.sin(tw); y2 = Y * c - d * sn * low ** .3; d2 = d * (1 + 0 * c) - np.abs(d) * (c - 1) * 0 + Y * sn * .3
    return np.stack([cx - d2 * np.sin(a), y2, zc + cz + d2 * np.cos(a)], 1)

if __name__ == '__main__':
    W = wall_mesh(); v = wall_vertices(rest_state(), W['base']); print('wall points', len(v), 'faces', len(W['faces']), 'volume cm3 %.2f' % (volume(v, [W['faces']]) * 1e6))
    print('rest state error mm %.4f' % (1e3 * np.abs(v - ring_place(W['base'])).max()))
    A = {p['name']: p for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']}; ar = np.pi * (.196**2 - .190**2) * (.0543 - .0067) + np.pi * (.212**2 - .190**2) * (.0067 + .0087); print('plain wall ring share cm3 %.2f' % (ar * (342 - 2.6) / 360 * 1e6))
    for n, S in [('R%d' % i, rail(i)) for i in range(3)] + [('B_00h', bolt(0, 'h')), ('B_00n', bolt(0, 'n'))]: V = S.verts; print(n, 'points', len(V), 'volume cm3 %.3f of %.3f' % (volume(V - V.mean(0), S.F) * 1e6, A[n]['volume'] * 1e6))
    b, s = r3_parts(); print('R3 points', b.n, s.n, 'volume cm3 %.2f of %.2f' % ((volume(b.verts, b.F) + volume(s.verts, s.F)) * 1e6, A['R3']['volume'] * 1e6)); a = arm_straight(); print('arm', a.n, 'cm3 %.2f' % (volume(a.verts, a.F) * 1e6), 'bent tip', bend_arm(np.array([[.187, 0, .0585]]))[0])
    for i in range(3): V = rail(i).verts; print('R%d lowest %.4f highest %.4f' % (i, V[:, 2].min() * 1e3, V[:, 2].max() * 1e3))
    S = slat_part(0); print('slat points', S.n, 'cm3 %.3f, wanted %.3f' % (volume(S.verts - S.verts.mean(0), S.F) * 1e6, (geo.SLAT_W * .054 - .0032 * .0418 - math.pi * .0016 ** 2) * .002 * 1e6))
