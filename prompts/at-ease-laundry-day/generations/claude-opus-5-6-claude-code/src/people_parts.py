"""Everything about the two people that is not a simulated cloth: the bare skin that shows, eyes, brows, hair, boots, rolled sleeves, waistband, knots, fringe, the sock's form, the hauling rope with its small wheel.
  people/py/bin/python src/people_parts.py <haul|home>      reads people/tmp/dress_<who>_<moment>.npz -> people/data_<moment>.npz (all places in world space, ready for people.py)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_dress as D, people_body as B, people_make as K, people_hair as Z, people_human as H, people_cloth as C, warp as wp
from people_human import unit
from scipy.spatial import cKDTree, ConvexHull
from scipy.ndimage import gaussian_filter as gf, gaussian_filter1d as gf1
OUT = K.OUT


def grid_faces(k, n, off=0, wrap=True):
    i = np.arange(k * n).reshape(k, n) + off; j = np.roll(i, -1, 1); q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], 2); return (q if wrap else q[:, :-1]).reshape(-1, 4)


def ring(P, c, ax, gap, n=72, soft=1.5):
    """tight line round the points P in the plane through c across ax"""
    ax = unit(ax); e1 = unit(np.cross(ax, [0, 1., .1])); e2 = np.cross(ax, e1); q = np.stack([(P - c) @ e1, (P - c) @ e2], 1); hu = q[ConvexHull(q).vertices]; m = (hu.min(0) + hu.max(0)) / 2; a = np.linspace(-np.pi, np.pi, n, endpoint=False); d = np.stack([np.cos(a), np.sin(a)], 1); r = np.zeros(n); p = hu - m
    for x, y in zip(p, np.roll(p, -1, 0)):
        e = y - x; den = d[:, 0] * e[1] - d[:, 1] * e[0]; t = (x[0] * e[1] - x[1] * e[0]) / (den + 1e-15); u = (x[0] * d[:, 1] - x[1] * d[:, 0]) / (den + 1e-15); ok = (t > 0) & (u >= -1e-6) & (u <= 1 + 1e-6); r[ok] = t[ok]
    r = gf1(r, soft, mode='wrap') + gap; return c + (m[0] + d[:, 0] * r)[:, None] * e1 + (m[1] + d[:, 1] * r)[:, None] * e2


def band(R, ax, w, t, folds=1, wob=.002, seed=1, sides=26):
    """thick band of cloth along the closed line R, w wide along ax, t thick, with `folds` turns lying over each other -> points, faces, (around, across) in metres"""
    n = len(R); r = np.random.default_rng(seed); ct = R.mean(0); tn = unit(np.roll(R, -1, 0) - np.roll(R, 1, 0)); up = unit(ax - tn * (tn @ ax)[:, None]); ou = np.cross(tn, up); ou *= np.sign((ou * (R - ct)).sum(1).mean()); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); ca, sa = np.cos(a), np.sin(a); s = np.sign(ca) * np.abs(ca) ** .55 * w / 2; out = np.where(sa > 0, np.abs(sa) ** .5 * t, -.002)
    if folds > 1: out = out * np.where(sa > 0, .78 + .30 * np.abs(np.cos(np.pi * folds * (s / w + .5))) ** .6, 1.)
    j = np.arange(n) / n * 2 * np.pi; q = r.uniform(0, 6.28, 6); shift = wob * (np.sin(2 * j + q[0]) + .6 * np.sin(5 * j + q[1])); fat = 1 + .16 * np.sin(3 * j + q[2]) + .10 * np.sin(8 * j + q[3]) + .06 * np.sin(17 * j + q[4]); lean = .10 * np.sin(j + q[5])
    X = R[:, None] + up[:, None] * (s[None] * (1 + lean[:, None]) + shift[:, None])[..., None] + ou[:, None] * (out[None] * fat[:, None])[..., None]; L = np.linalg.norm(np.roll(R, -1, 0) - R, axis=1).sum(); return X.reshape(-1, 3), grid_faces(n, sides)[:0].reshape(-1, 4) if 0 else torus_faces(n, sides), np.stack([np.repeat(np.arange(n) / n * L, sides), np.tile(np.abs(a - np.pi) * w / np.pi, n)], 1)


def torus_faces(n, k): i = np.arange(n * k).reshape(n, k); return np.stack([i, np.roll(i, -1, 1), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 0)], 2).reshape(-1, 4)


def tubes(P, r, sides=10):
    """round tube through points; r may change"""
    P = np.asarray(P, float); n = len(P); T = unit(np.gradient(P, axis=0)); A = unit(np.cross(T, [0, 0, 1.] if abs(T[:, 2]).mean() < .8 else [1., 0, 0])); B_ = np.cross(T, A); a = np.arange(sides) * 2 * np.pi / sides; r = np.broadcast_to(r, (n,)); V = P[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B_[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]; V = np.concatenate([V.reshape(-1, 3), P[:1], P[-1:]]); F = [list(f) for f in grid_faces(n, sides)] + [[n * sides, (j + 1) % sides, j, j] for j in range(sides)] + [[n * sides + 1, (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides, (n - 1) * sides + (j + 1) % sides] for j in range(sides)]; return V, np.array(F)


def knot(c, a, b, r):
    """small tied knot: two turns of cloth pulled tight. a, b = directions of the ends"""
    t = np.linspace(0, 2 * np.pi, 64, endpoint=False); a = unit(a); b = unit(b - a * (b @ a)); n = np.cross(a, b); P = c + r * (np.sin(t) + 1.6 * np.sin(2 * t))[:, None] * a * .42 + r * (np.cos(t) - 1.6 * np.cos(2 * t))[:, None] * b * .42 - r * np.sin(3 * t)[:, None] * n * .42; tn = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); A = unit(np.cross(tn, n)); B_ = np.cross(tn, A); q = np.arange(12) * 2 * np.pi / 12; V = P[:, None] + (A[:, None] * np.cos(q)[None, :, None] * 1.25 + B_[:, None] * np.sin(q)[None, :, None] * .8) * r * .42; return V.reshape(-1, 3), torus_faces(64, 12)


# ---------------------------------------------------------------- one person
class Kit:
    def __init__(s, who, mo): s.m = m = D.Move(who, mo); D.setup(m); s.z = np.load(f'{D.OUT}/dress_{who}_{mo}.npz'); s.who = who; s.O = {}; s.h = m.h; s.M = s.z['mats']; s.v = s.z['body']; s.J = np.array([s.M[i][:, :3] @ s.h.J[i] + s.M[i][:, 3] for i in range(len(s.h.N))]); s.I = s.h.I

    def add(s, n, v, f, **k):
        s.O[f'{s.who}_{n}_v'] = s.m.place.out(v).astype('f4'); s.O[f'{s.who}_{n}_f'] = np.asarray(f, np.int32)
        for a, x in k.items(): s.O[f'{s.who}_{n}_{a}'] = np.asarray(x, 'f4')

    def fur(s, n, S, r0, r1=0., bone='head', M=None):
        """strands of the resting head, carried along by a bone"""
        if bone: A = s.M[s.I[bone]]; S = S @ A[:, :3].T + A[:, 3]
        s.O[f'{s.who}_{n}_hair'] = s.m.place.out(S).astype('f4'); s.O[f'{s.who}_{n}_rad'] = np.array([r0, r1], 'f4')

    def skin(s, bare, hidden=()):
        """the faces of the body that can be seen, with the picture coordinates of MakeHuman"""
        b = s.h.b; keep = np.zeros(13380, bool); keep[bare] = 1; F, UV = [], []
        for i in b['body']:
            f = b['F'][i]
            if keep[f].all(): F.append(f if len(f) == 4 else list(f) + [f[-1]]); u = b['VT'][b['FT'][i]]; UV.append(u if len(u) == 4 else np.r_[u, u[-1:]])
        F = np.array(F); u, i = np.unique(F, return_inverse=True); s.add('skin', s.v[u], i.reshape(-1, 4), luv=np.array(UV).reshape(-1, 2), rest=s.h.v0[u])

    def eyes(s): e = Z.balls(s.h); A = s.M[s.I['head']]; s.add('eyes', e['v'] @ A[:, :3].T + A[:, 3], e['F'], iris=e['a'], eyeco=e['d'])

    def cloths(s, names):
        for n in names:
            z = s.z; s.add(n, z[n + '_v'], z[n + '_f'], uv=z[n + '_uv'], raw=z[n + '_raw'], side=z[n + '_side'])

    def cuffs(s, garment, w, t, folds, at, gap=.003, seed=3):
        """rolled-up ends of both sleeves. at = metres along the forearm from the elbow where the middle of the roll lies"""
        z = s.z; R = z[garment + '_uv']; X = z[garment + '_v']; L = np.abs(R[:, 0]).max()
        for q, sg in (('l', 1), ('r', -1)):
            el, wr = s.J[s.I['lowerarm_' + q]], s.J[s.I['hand_' + q]]; ax = unit(wr - el); arm = s.v[s.m.part('lowerarm_' + q)]; end = X[(R[:, 0] * sg > L - .012)]; mid = np.median((end - el) @ ax) if at is None else at; c = el + ax * mid; P = np.concatenate([arm[np.abs((arm - c) @ ax) < .016], end[np.abs((end - c) @ ax) < .03]]); v, f, uv = band(ring(P, c, ax, gap), ax, w, t, folds, seed=seed + sg); s.add('roll_' + q, v, f, uv=uv)

    def write(s): return s.O


def boots(k, z1=.128, n=88, m=30):
    """ankle boots of worn leather: shaft, vamp, welt, thick sole with a low heel; made on the resting foot, carried by its bones"""
    h = k.h; v = h.v0[:13380]; W = h.b['W'][:13380]; T = K.tris(h); up = B.SOLE['woman']; z1 = h.J[h.I['foot_l']][2] + z1 - .07
    for sg, q in ((1, 'l'), (-1, 'r')):
        ft = np.flatnonzero((np.sign(v[:, 0]) == sg) & (v[:, 2] < z1 + .05)); p = v[ft]; an, ba = h.J[h.I['foot_' + q]], h.J[h.I['ball_' + q]]; import trimesh; hu = trimesh.convex.convex_hull(p[(p[:, 1] < ba[1] + .06) & (p[:, 2] < .07)]); keep = np.isin(T, ft).all(1); a = np.arange(n) * 2 * np.pi / n; u = np.linspace(0, 1, m); zs = .006 + (z1 - .006) * u ** 1.2; ZZ, AA = np.meshgrid(zs, a, indexing='ij')
        c = np.stack([np.interp(ZZ, [0, .05, z1], [an[0] * .7 + ba[0] * .3, an[0] * .85 + ba[0] * .15, an[0]]), np.interp(ZZ, [0, .05, z1], [an[1] * .75 + ba[1] * .25, an[1] * .9 + ba[1] * .1, an[1] + .004]), ZZ], 2).reshape(-1, 3); d = np.stack([np.cos(AA), np.sin(AA), 0 * AA], 2).reshape(-1, 3); R = np.zeros(len(c))
        for V_, T_ in ((v, T[keep]), (np.asarray(hu.vertices), np.asarray(hu.faces))): mm = wp.Mesh(points=C.V3(V_), indices=C.IN(np.asarray(T_, np.int32).ravel())); t = C.FL(np.zeros(len(c))); wp.launch(C.rayhit, len(c), [mm.id, C.V3(c + d * .45), C.V3(-d), t]); t = t.numpy(); R = np.maximum(R, np.where(t > 0, .45 - t, 0))
        R = R.reshape(m, n); R = np.where(R < .012, np.nan, R); R = np.array([np.interp(np.arange(n), np.flatnonzero(~np.isnan(x)), x[~np.isnan(x)], period=n) for x in R]); R = gf(R, (1.2, 1.8), mode=('nearest', 'wrap')); toe = np.clip((ba[1] - (c[:, 1] + d[:, 1] * R.ravel())) / .03, 0, 1).reshape(m, n); fold = np.exp(-((ZZ - .085) / .022) ** 2) * .0028 * np.sin(230 * ZZ + 2.2 * np.sin(2 * AA + sg)) + .0012 * np.sin(4 * AA + 60 * ZZ)
        R = R + .0065 + .004 * toe + .004 * np.clip((ZZ - z1 + .03) / .03, 0, 1) ** 2 + fold; P = c.reshape(m, n, 3) + d.reshape(m, n, 3) * R[..., None]; c0 = P[0].mean(0); dr = P[0] - c0; dl = np.linalg.norm(dr[:, :2], axis=1)[:, None]; y = P[0][:, 1]; y0, y1 = y.min(), y.max(); heel = D.sm((y - (y1 - .062)) / .010); ball = D.sm(((y0 + .150) - y) / .03); low = -up + .010 * (1 - np.maximum(heel, ball))      # the arch of the sole does not touch the ground
        rg = lambda o_, z_: np.c_[(c0 + dr * (1 + o_ / dl))[:, :2], np.broadcast_to(z_, n)]; so = [np.c_[(c0 + dr * f_)[:, :2], np.interp(1, [0, 1], [0, 1]) * low] for f_ in (.05, .4, .75)] + [rg(.0035, low), rg(.0055, low + .002), rg(.0055, np.full(n, -.004)), rg(.0045, np.full(n, .000)), rg(.0012, np.full(n, .0015))]; top = [P[-1] - unit(P[-1] - P[-1].mean(0)) * .004 - [0, 0, .001], P[-1] - unit(P[-1] - P[-1].mean(0)) * .006 - [0, 0, .035]]
        X = np.concatenate([np.array(so), P, np.array(top)]); kk = len(X); Q = X.reshape(-1, 3); _, i = cKDTree(p).query(Q, k=4); w = W[ft][i].mean(1); w = w / w.sum(1, keepdims=True); A = np.einsum('nb,bij->nij', w, k.M); Y = np.einsum('nij,nj->ni', A[..., :3], Q) + A[..., 3]
        flat = np.repeat(np.arange(kk) < len(so) + 2, n); F0 = k.M[k.I['foot_' + q]]; Y[flat] = Q[flat] @ F0[:, :3].T + F0[:, 3]; k.rig = getattr(k, 'rig', {}); k.rig['boot_' + q] = (Q, w, flat); k.add('boot_' + q, Y, grid_faces(kk, n), uv=np.stack([np.tile(a, kk) * .05, np.repeat(np.arange(kk), n) * .006], 1), sole=np.repeat(np.arange(kk) < len(so), n), rest=Q)
        # laces: five crossings up the front of the shaft
        fr = [int(np.argmin(np.abs((a + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi + o_))) for o_ in (-.34, .34)]; Yp = Y.reshape(kk, n, 3)[len(so):len(so) + m]; ls = []
        for j, zz in enumerate(np.linspace(13, m - 3, 6).astype(int)[:-1]):
            zn = np.linspace(13, m - 3, 6).astype(int)[j + 1]
            for g in (0, 1): a_, b_ = Yp[zz, fr[g]], Yp[zn, fr[1 - g]]; mid = Yp[(zz + zn) // 2, int(np.argmin(np.abs((a + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi)))]; o_ = unit(mid - Yp[(zz + zn) // 2].mean(0)); t = np.linspace(0, 1, 9)[:, None]; ls.append((1 - t) ** 2 * a_ + 2 * t * (1 - t) * (mid + o_ * (.004 + .001 * g)) + t ** 2 * b_ + o_ * .0012)
        k.O[f'woman_lace_{q}_hair'] = k.m.place.out(np.array(ls)).astype('f4'); k.O[f'woman_lace_{q}_rad'] = np.array([.0011, .0011], 'f4')


def sock_form(k, q='l', CS=36, RS=60, seed=4):
    """rings round the child's foot from the cuff half way up the calf to the toe: wool that has slipped down in soft folds. u = 0 is the front"""
    h = k.h; v = h.v0[:13380]; T = K.tris(h); sg = 1 if q == 'l' else -1; ft = np.flatnonzero((np.sign(v[:, 0]) == sg) & (v[:, 2] < .36)); T = T[np.isin(T, ft).all(1)]; M = k.M; W = h.b['W'][:13380]; x = k.v; an, ba, kn = (k.J[k.I[n + q]] for n in ('foot_', 'ball_', 'calf_')); fw = unit((ba - an) * [1, 1, 0]); foot = x[ft][(W[ft][:, [h.I['foot_' + q], h.I['ball_' + q]]].sum(1) > .5)]; tip = foot[np.argmax(foot @ fw)]; toe_y = (foot @ fw).max(); heel_y = (foot @ fw).min(); base = an @ fw; up = unit(kn - an); zf = foot[:, 2].min()
    # middle line: down the calf, round the heel, forward to the toes
    t = np.linspace(0, 1, 200); top = an + up * .118; ank = an + up * .012 + fw * .002; P = np.array([top, an + up * .06, ank, an * [1, 1, 0] + [0, 0, zf + .034] + fw * .030, an * [1, 1, 0] + [0, 0, zf + .024] + fw * ((toe_y - base) * .60), an * [1, 1, 0] + (tip - an - fw * ((tip - an) @ fw)) * [1, 1, 0] * .7 + [0, 0, zf + .016] + fw * (toe_y - base + .001)]); from scipy.interpolate import CubicSpline; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = CubicSpline(s, P); ss = np.linspace(0, s[-1], RS + 1); c = f(ss); tn = unit(f(ss, 1)); a = np.arange(CS) * 2 * np.pi / CS; side = unit(np.cross(fw, [0, 0, 1.])); G = np.zeros((RS + 1, CS, 3)); fr = unit(np.cross(side, tn)); fr *= np.sign((fr @ (fw + [0, 0, 1.])))[:, None]
    d = np.cos(a)[None, :, None] * fr[:, None] + np.sin(a)[None, :, None] * np.cross(tn, fr)[:, None]; o = np.repeat(c[:, None], CS, 1); m = wp.Mesh(points=C.V3(x), indices=C.IN(T.ravel())); tt = C.FL(np.zeros(o.size // 3)); wp.launch(C.rayhit, o.size // 3, [m.id, C.V3((o + d * .16).reshape(-1, 3)), C.V3(-d.reshape(-1, 3)), tt]); r = tt.numpy().reshape(RS + 1, CS); r = np.where(r > 0, .16 - r, np.nan)
    r = np.where((r < .004) | (r > .075), np.nan, r)
    for i in range(RS + 1): ok = ~np.isnan(r[i]); r[i] = np.interp(np.arange(CS), np.flatnonzero(ok), r[i][ok], period=CS) if ok.sum() > 3 else np.nan
    bad = np.isnan(r[:, 0]); g = np.flatnonzero(~bad); r = np.stack([np.interp(np.arange(RS + 1), g, r[g, j]) for j in range(CS)], 1); r = gf(r, (1.3, 1.2), mode=('nearest', 'wrap')); u = ss / s[-1]; rn = np.random.default_rng(seed); ph = rn.uniform(0, 6.28, 6); A = a[None]
    slack = np.exp(-((u - .30) / .13) ** 2)[:, None]; fold = slack * (.0045 * np.maximum(0, np.sin(2 * np.pi * u[:, None] * 13 + 1.1 * np.sin(A + ph[0]) + .5 * np.sin(2 * A + ph[1]))) + .0022 * np.sin(2 * np.pi * u[:, None] * 6 + 2 * np.sin(A + ph[2]))); cuff = np.exp(-(u / .05) ** 2)[:, None] * .002; r = r + .0038 + np.maximum(fold, -.001) + cuff; e = np.clip((u - .93) / .07, 0, 1)[:, None]; r = r * np.sqrt(np.maximum(1 - e ** 2 * .985, 0)); G = o + d * r[..., None]; low = G[..., 2]; G[..., 2] = np.maximum(low, zf - .0001)          # lies flat on the boards
    f_ = o[:, 0] @ fw - base; h_ = G[..., 2].max(1) - zf; cap = np.interp(f_ / (toe_y - base), [.10, .45, .80, 1.], [.080, .050, .032, .026]); q_ = np.where((f_ > .10 * (toe_y - base)) & (np.arange(RS + 1) > RS * .4), np.minimum(1, cap / np.maximum(h_, 1e-4)), 1.); q_ = gf1(q_, 1.5, mode='nearest'); G[..., 2] = zf - .0001 + (G[..., 2] - zf + .0001) * q_[:, None]      # the empty tip hangs down, it does not stand up
    k.O['child_sock_G'] = k.m.place.out(G).astype('f4'); print('  sock: lowest %.1f mm, calf ring %.0f mm wide, length %.2f m' % (G[..., 2].min() * 1000, np.ptp(G[4] @ side) * 1000, s[-1]))


def fringe(k, n=460, L=.038, seed=5):
    """short twisted ends along the two lower edges of the shawl"""
    z = k.z; R, X, T = z['shawl_uv'], z['shawl_v'], z['shawl_f']; HL = np.abs(R[:, 0]).max(); E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); e = u[c == 1]; mid = R[e].mean(1); e = e[(mid[:, 1] < -.06)]; ln = np.linalg.norm(R[e[:, 0]] - R[e[:, 1]], axis=1); r = np.random.default_rng(seed); i = r.choice(len(e), n, p=ln / ln.sum()); w = r.random((n, 1)); p = X[e[i, 0]] * (1 - w) + X[e[i, 1]] * w; q = R[e[i, 0]] * (1 - w) + R[e[i, 1]] * w; inn = cKDTree(R).query(q * .97 + np.array([0, -.10]) * .03, k=1)[1]; d = unit(p - X[inn]); nx = C.vnormals(X, T)[e[i, 0]]; d = unit(d * .8 + np.array([0, 0, -.75]) + r.normal(0, .12, (n, 3))); S = []
    for g in range(4): o = r.normal(0, .0016, (n, 3)); S.append(Z.grow(p + o * .5 + nx * .001, unit(d + r.normal(0, .07, (n, 3))), L * r.uniform(.65, 1.1, n), 7, .16, .03, r))
    k.fur('fringe', np.concatenate(S), .0011, .0007, None)


def under(k, S, clear=.0012):
    """drops the hairs that would come out through the headscarf; those in front of its edge stay"""
    A = k.M[k.I['head']]; X = (S @ A[:, :3].T + A[:, 3]); v, f = k.z['scarf_v'], k.z['scarf_f']; E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); rim = np.zeros(len(v), bool); rim[u[c == 1].ravel()] = 1; c0 = A[:, :3] @ (k.h.J[k.I['head']] + [0, -.01, .06]) + A[:, 3]; o = unit(v - c0); d, i = cKDTree(v).query(X); out = np.einsum('nkd,nkd->nk', X - v[i], o[i]); bad = ((out > -clear) & ~rim[i] & (d < .03)).any(1); print('  hairs under the scarf: %d of %d kept' % ((~bad).sum(), len(S))); return S[~bad]


def woman(mo):
    k = Kit('woman', mo); m = k.m; v = k.v; z = k.z; k.skin(np.concatenate([m.part('head', 'neck', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')])); calf = np.flatnonzero((k.h.v0[:13380, 2] < .42)); F = np.array([f if len(f) == 4 else list(f) + [f[-1]] for f in (k.h.b['F'][i] for i in k.h.b['body'])]); on = np.zeros(13380, bool); on[calf] = 1; F = F[on[F].all(1)]; u, i = np.unique(F, return_inverse=True); nx = C.vnormals(v, m.T); k.add('stocking', (v + nx * .0022)[u], i.reshape(-1, 4), uv=np.c_[np.arctan2(*(k.h.v0[u] - [.08, 0, 0])[:, :2].T) * .05, k.h.v0[u, 2]])
    k.eyes(); k.cloths(['blouse', 'skirt', 'apron', 'shawl', 'scarf']); k.cuffs('blouse', .046, .0085, 2, None); boots(k); fringe(k)
    # waistband of the apron over the gathers of the skirt
    t = np.flatnonzero(z['skirt_uv'][:, 1] > z['skirt_uv'][:, 1].max() - 1e-6); P = z['skirt_v'][t]; c = P.mean(0); ax = unit(np.linalg.svd(P - c)[2][2]); ax = ax * np.sign(ax[2]); v_, f_, uv = band(ring(np.concatenate([P, z['apron_v'][z['apron_uv'][:, 1] > z['apron_uv'][:, 1].max() - .008]]), c, ax, .002, 160, 2.), ax, .030, .0035, 1, .0012, 7); k.add('band', v_, f_, uv=uv)
    # knot under the chin
    tie = z['scarf_tie']; P = z['scarf_v'][tie]; c = P.mean(0); H_ = k.M[k.I['head']][:, :3]; kn, kf = knot(c + H_ @ np.array([0, -.004, 0]), H_ @ np.array([1., 0, 0]), H_ @ np.array([0, -.3, 1.]), .0135); k.add('knot', kn, kf, uv=kn[:, :2])
    tie = z['shawl_tie']; P = z['shawl_v'][tie]; c = P.mean(0); A = k.M[k.I['spine_01']][:, :3]; out = A @ np.array([0, 1., 0]); print('  shawl knot at', k.m.place.out(c).round(3)); kn, kf = knot(c + out * .010, A @ np.array([1., 0, .25]), A @ np.array([0, .15, 1.]), .021); k.add('knot2', kn, kf, uv=kn[:, ::2] - kn[:, ::2].mean(0) + .3)
    s = k.h.k / .1; r = np.random.default_rng(4); p, no = Z.roots(k.h, 30000, r); g = Z.margin(k.h, p); on = (g < .013 * s) & (p[:, 1] < p[:, 1].min() + .050 * s); p, no = p[on][:4000], no[on][:4000]; d = np.stack([np.sign(p[:, 0]) * .25, np.full(len(p), .8), np.full(len(p), -.25)], 1) + no * .1; S = Z.lay(k.h, p - no * .0005, no, d, .034 * r.uniform(.6, 1.1, len(p)), 8, r.uniform(.0004, .0016, len(p)), .02, .04, r); S = under(k, Z.clumps(S, r, .006, .6)); k.fur('hair', S, .00004, .00002); k.fur('brow', Z.brows(k.h, 900), .00004, .00001); k.fur('lash', Z.lashes(k.h), .00004, .00001); return k


def child(mo):
    k = Kit('child', mo); m = k.m; z = k.z; ank = k.h.v0[:13380]; bare = np.concatenate([m.part('head', 'neck', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'lowerarm', 'calf', 'foot', 'ball')]); sock = (ank[:, 0] > 0) & (ank[:, 2] < .115); k.skin(bare[~sock[bare]]); k.eyes(); k.cloths(['trousers', 'pullover']); k.cuffs('pullover', .040, .0085, 2, None, gap=.0025); sock_form(k)
    # ribbed collar and hem
    zc = m.neck_up; J = k.M[k.I['neck_01']]; e = np.flatnonzero((z['pullover_raw'] < 1e-6) & (np.abs(z['pullover_uv'][:, 0]) < .082) & (z['pullover_uv'][:, 1] > z['pullover_uv'][:, 1].max() - .10)); P = z['pullover_v'][e]; c = P.mean(0); w = P - c; ax = unit(np.linalg.svd(w)[2][2]); ax = ax * np.sign(ax[2]); a = np.arctan2(w @ unit(np.cross(ax, [0, 1., 0])), w @ np.cross(ax, unit(np.cross(ax, [0, 1., 0])))); g = np.linspace(-np.pi, np.pi, 90, endpoint=False); o = np.argsort(a); R = np.stack([np.interp(g, a[o], P[o, i], period=2 * np.pi) for i in range(3)], 1); R = gf1(R, 2.5, axis=0, mode='wrap'); R = c + (R - c) * .97; v_, f_, uv = band(R + ax * .004, ax, .024, .0055, 1, .0008, 9); k.add('collar', v_, f_, uv=uv)
    s = k.h.k / .1; r = np.random.default_rng(11); n = 52000; p, no = Z.roots(k.h, n, r); wh = np.array([.018 * s, k.h.J[k.h.I['head']][1] + .055 * s]); top = k.h.v0[:13380, 2].max(); q_ = np.flatnonzero((np.linalg.norm(p[:, :2] - wh, axis=1) < .024 * s) & (p[:, 2] > top - .07 * s)); q_ = np.repeat(q_, 5); p = np.concatenate([p, p[q_] + np.cross(no[q_], r.normal(0, .0016, (len(q_), 3)))]); no = np.concatenate([no, no[q_]]); n = len(p); up = np.clip((p[:, 2] - (top - .07 * s)) / (.05 * s), 0, 1)[:, None]; wh = np.array([.018 * s, k.h.J[k.h.I['head']][1] + .055 * s]); away = unit(np.c_[p[:, :2] - wh, np.zeros(n)]); turn = np.stack([-away[:, 1], away[:, 0], away[:, 2]], 1); d = (1 - up) * (np.stack([np.sign(p[:, 0]) * .08, .10 + 0 * p[:, 0], np.full(n, -1.)], 1) + no * .18) + up * (away + turn * .45 + no * .22); q = np.random.default_rng(3); w_ = np.exp(-(np.linalg.norm(p[:, :2] - wh, axis=1) / (.016 * s)) ** 2)[:, None] * up; d = d * (1 - w_) + w_ * (np.array([.25, .75, .0]) + no * .2 + r.normal(0, .35, (n, 3))); big = sum(np.sin(p @ q.normal(0, 95, 3) + q.uniform(0, 6))[:, None] * q.normal(0, .24, 3) for _ in range(5)); S = Z.lay(k.h, p - no * .0006, no, d + big, .066 * s * r.uniform(.40, 1.15, n), 11, r.uniform(.0006, .0072, n), .26, .075, r); S = Z.clumps(S, r, .0095 * s, .82, .95, .10); k.fur('hair', S, .000056, .000026); k.fur('brow', Z.brows(k.h, 1300, L=.0070, thick=1.25), .000035, .00001); k.fur('lash', Z.lashes(k.h), .00004, .00001); return k


def settle(P, solids, L, clear=.0068, steps=700):
    """rope between two fixed ends, hanging under its weight, lying on whatever is in the way. solids = (points, triangles, open sheet?)"""
    P = np.asarray(P, float); n = len(P); l = L / (n - 1); X = P.copy(); V = np.zeros_like(X); ms = [(wp.Mesh(points=C.V3(v), indices=C.IN(np.asarray(t).ravel())), np.asarray(v, float), np.asarray(t), o) for v, t, o in solids]
    for i in range(steps):
        N = X + V * .96 + np.array([0, 0, -.00028]); N[[0, 1, -1]] = P[[0, 1, -1]]
        for _ in range(14):
            for q in (0, 1): a, b = N[q:-1:2], N[q + 1::2]; m = min(len(a), len(b)); d = b[:m] - a[:m]; ln = np.linalg.norm(d, axis=1)[:, None]; e = d * (.5 * (ln - l) / (ln + 1e-9)); N[q:-1:2][:m] += e; N[q + 1::2][:m] -= e
            b = N[2:] - N[:-2]; ln = np.linalg.norm(b, axis=1)[:, None]; e = b * np.minimum(0, ln - 1.55 * l) / (ln + 1e-9) * .25; N[:-2] += e; N[2:] -= e; N[[0, 1, -1]] = P[[0, 1, -1]]
        for m, v, t, o in ms:
            f, u = wp.zeros(n, dtype=int), wp.zeros(n, dtype=wp.vec2); wp.launch(D.near, n, [m.id, C.V3(N), f, u]); f, u = f.numpy(), u.numpy(); w = np.c_[u, 1 - u.sum(1)]; c = np.einsum('nk,nkd->nd', w, v[t[f]]); nn = unit(np.cross(v[t[f, 1]] - v[t[f, 0]], v[t[f, 2]] - v[t[f, 0]])); d = N - c; ln = np.linalg.norm(d, axis=1); a = (d * nn).sum(1); hit = (ln < clear) | ((a < 0) & (ln < .05) & (not o)); hit[[0, 1, -1]] = 0; g = np.where((a < 0)[:, None] & (not o), nn, d / (ln[:, None] + 1e-9)); s_ = np.where((a < 0) & (not o), -ln, ln); N[hit] += (g * (clear - s_)[:, None])[hit] * .7
        V = np.clip(N - X, -.004, .004); X = N
    ln = np.linalg.norm(np.diff(X, axis=0), axis=1); r = []
    for m, v, t, o in ms:
        q = C.poke(X[3:-2], v, t) if not o else None
        if q is not None: r.append(round(float(q.min()) * 1000, 1))
        else: f, u = wp.zeros(n, dtype=int), wp.zeros(n, dtype=wp.vec2); wp.launch(D.near, n, [m.id, C.V3(X), f, u]); f, u = f.numpy(), u.numpy(); w = np.c_[u, 1 - u.sum(1)]; r.append(round(float(np.linalg.norm(X - np.einsum('nk,nkd->nd', w, v[t[f]]), axis=1)[3:-2].min()) * 1000, 1))
    print('  rope: distance to each thing in mm', r, 'stretch %.2f' % (ln.max() / l)); return X


def rope(k):
    """the loop's end she pulls: off the muzzle's wheel, round the small wheel on a pole, through both hands, slack over the outside of the rail, made fast on it, the rest hung up in a coil"""
    A = np.concatenate([K.ROPE, [K.HAND_R, K.HAND_L]]); d = unit(K.HAND_L - K.HAND_R); L = K.HAND_L; c = np.array([12.627, 8.685]); u = np.linspace(0, 1, 160); a = np.radians(185) + u * 2 * np.pi * 3.2; y = -2.315 - u * .034; w = np.stack([c[0] + .0405 * np.cos(a), y, c[1] + .0405 * np.sin(a)], 1); o = k.m.place.out; z = k.z; rv, rt = D.rails(); O = k.O
    P = np.array([L + d * .045, L + d * .055 + [-.004, -.002, -.004], [12.545, -1.93, 8.80], [12.52, -2.00, 8.62], [12.53, -2.12, 8.52], [12.55, -2.24, 8.56], w[0]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = np.linspace(0, s[-1], 90); X = np.stack([np.interp(g, s, P[:, i]) for i in range(3)], 1); X[1] = X[0] + unit(d + [-.05, 0, -.10]) * s[-1] / 89; tail = settle(X, [(o(k.v), k.m.T, 0), (rv, rt, 0), (o(z['blouse_v']), z['blouse_f'], 1), (o(z['shawl_v']), z['shawl_f'], 1), (o(z['apron_v']), z['apron_f'], 1)] + [(O[f'woman_roll_{q}_v'], np.concatenate([O[f'woman_roll_{q}_f'][:, [0, 1, 2]], O[f'woman_roll_{q}_f'][:, [0, 2, 3]]]), 1) for q in 'lr'], s[-1])
    r = np.random.default_rng(2); coil = []
    for j in range(5): b = np.linspace(0, 1, 60); x0 = c[0] - .0475 - .004 * (j % 2) - .0028 * j; yy = -2.385 - .012 * j; wd, hg = .062 + r.uniform(-.008, .012), .30 + r.uniform(-.03, .04); th = b * 2 * np.pi; coil.append(np.stack([x0 + .006 * np.sin(th * 2 + j) + np.where(np.cos(th) > .8, .012 * (np.cos(th) - .8) / .2, 0), yy + wd * np.sin(th) * (1 - .25 * np.cos(th)), c[1] - hg / 2 + .050 + hg / 2 * np.cos(th)], 1))
    line = [np.concatenate([np.linspace(A[0], arc()[0], 40)[:-1], arc(), np.linspace(arc()[-1], K.HAND_R, 40)[1:-1], np.linspace(K.HAND_R, K.HAND_L, 24)[:-1], np.linspace(K.HAND_L, tail[0], 6)[:-1], tail[:-1], w])]; return line, coil


def arc():
    """round the small wheel"""
    a = np.radians(np.linspace(178, 298, 26)); return np.stack([K.W2[0] + .0605 * np.cos(a), K.W2[1] + .0605 * np.sin(a), np.full(26, K.W2[2])], 1)


if __name__ == '__main__':
    mo = sys.argv[1]; O = {}
    w = woman(mo); O.update(w.O); O.update(child(mo).O)
    if mo == 'haul':
        line, coil = rope(w)
        O['rope_wheel'] = K.W2
        for i, p in enumerate(line + coil): O[f'rope_{i}_path'] = np.asarray(p, 'f4')
    # nothing goes through anything: smallest distances between the two people and the things beside them
    T = {q: cKDTree(np.concatenate([O[n] for n in O if n.startswith(q) and n.endswith('_v') and 'eyes' not in n])) for q in ('woman', 'child')}; print('  woman to child %.0f mm' % (1000 * T['woman'].query(T['child'].data)[0].min()))
    if mo == 'haul':
        a = np.linspace(0, 2 * np.pi, 120); b = np.concatenate([np.stack([13.2 + r_ * np.cos(a), -2.28 + r_ * np.sin(a), 0 * a + 8.50 + z_], 1) for z_, r_ in ((.0, .10), (.04, .112), (.08, .120), (.12, .127), (.15, .132), (.165, .135))] + [np.stack([13.2 + .13 * np.cos(a / 2), 0 * a - 2.28, 8.65 + .21 * np.sin(a / 2)], 1)])
        for q in T: d, i = T[q].query(b); print('  basket to %s %.0f mm at' % (q, 1000 * d.min()), b[d.argmin()].round(2))
    np.savez(f'{OUT}/data_{mo}.npz', **O); print('data', mo, len(O), 'fields, %.1f MB' % (os.path.getsize(f'{OUT}/data_{mo}.npz') / 1e6))
