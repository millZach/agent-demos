"""Growing trees in numpy: skeletons, branch tubes, flowers, twigs in bloom. No Blender in here.
A 'piece' is (V, F, M, A, U): points, triangles, material per triangle, and two numbers per point that the materials read: a = place along the petal or leaf (0 base, 1 tip), u = random per flower or leaf."""
import math
import numpy as np
import layout as L
PETAL, WOOD, CALYX, ANTHER, LEAF = 0, 1, 2, 3, 4

# ---------------------------------------------------------------- small maths
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def frame(d, roll=None):
    """Rotation matrices (n,3,3) whose local +X points along d, turned by roll about it."""
    d = unit(np.atleast_2d(np.asarray(d, float))); ref = np.where(np.abs(d[:, 2:]) < .93, [[0, 0, 1.0]], [[1.0, 0, 0]]); y = unit(np.cross(ref, d)); z = np.cross(d, y)
    if roll is not None: c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]; y, z = c * y + s * z, c * z - s * y
    return np.stack([d, y, z], 2)
def euler(R): return np.c_[np.arctan2(R[:, 2, 1], R[:, 2, 2]), -np.arcsin(np.clip(R[:, 2, 0], -1, 1)), np.arctan2(R[:, 1, 0], R[:, 0, 0])]
def yawm(a): a = np.atleast_1d(a); c, s, o, i = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, -s, o], 1), np.stack([s, c, o], 1), np.stack([o, o, i], 1)], 1)
def rod(ax, ang):
    """Rotation by ang (n,) about unit axes ax (n,3)."""
    c, s = np.cos(ang), np.sin(ang); x, y, z = ax.T; k = 1 - c; return np.stack([np.stack([c + x * x * k, x * y * k - z * s, x * z * k + y * s], 1), np.stack([y * x * k + z * s, c + y * y * k, y * z * k - x * s], 1), np.stack([z * x * k - y * s, z * y * k + x * s, c + z * z * k], 1)], 1)
def wob(p, f, s=0):
    """Smooth 3D-ish vector noise from the map's own noise, (n,3) in, (n,3) out."""
    x, y, z = p.T * f; return np.stack([L.noise(x + .7 * z, y - .4 * z + 11, s + 1), L.noise(x - .5 * z + 31, y + .6 * z, s + 2), L.noise(x + .3 * y + 7, z * 1.1 + 3, s + 3)], 1)

# ---------------------------------------------------------------- pieces
def join(ps):
    ps = [p for p in ps if len(p[0])]; o = np.r_[0, np.cumsum([len(p[0]) for p in ps])[:-1]]
    return tuple([np.concatenate([p[0] for p in ps]), np.concatenate([p[1].astype('i4') + int(k) for p, k in zip(ps, o)])] + [np.concatenate([p[i] for p in ps]) for i in (2, 3, 4)])
def bake(p, R, at, s=1.0, u=None):
    """n copies of a piece in one piece. R (n,3,3), at (n,3), s number or (n,), u (n,) = new random value per copy."""
    V, F, M, A, U = p; n, m = len(at), len(V); s = np.broadcast_to(s, n); W = np.einsum('nij,mj->nmi', R, V) * s[:, None, None] + at[:, None]
    return W.reshape(-1, 3).astype('f4'), (F[None].astype('i4') + (np.arange(n, dtype='i4') * m)[:, None, None]).reshape(-1, 3), np.tile(M.astype('i1'), n), np.tile(A.astype('f4'), n), np.tile(U.astype('f4'), n) if u is None else np.repeat(np.asarray(u, 'f4'), m)
def piece(V, F, mi=0, a=0.0, u=.5): V = np.asarray(V, 'f4').reshape(-1, 3); F = np.asarray(F, int).reshape(-1, 3); return V, F, np.full(len(F), mi), np.broadcast_to(np.asarray(a, float), len(V)).copy(), np.full(len(V), float(u))
def tube(P, r, sides=3, mi=WOOD, a=0.0, cap=False):
    """One tube along points P with radii r."""
    P = np.asarray(P, float); n = len(P); T = unit(np.gradient(P, axis=0)); m = unit(T.mean(0)); ref = np.array([0, 0, 1.0]) if abs(m[2]) < .8 else np.array([1.0, 0, 0]); N = unit(ref - (T @ ref)[:, None] * T); B = np.cross(T, N); th = np.arange(sides) * 2 * np.pi / sides
    V = P[:, None] + np.broadcast_to(r, n)[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] + np.sin(th)[None, :, None] * B[:, None]); i = np.arange((n - 1) * sides).reshape(-1, sides); j = np.roll(i, -1, 1); F = np.r_[np.stack([i, j, j + sides], -1).reshape(-1, 3), np.stack([i, j + sides, i + sides], -1).reshape(-1, 3)]
    if cap: k = (n - 1) * sides; F = np.r_[F, [(k, k + q, k + q + 1) for q in range(1, sides - 1)]]
    return piece(V, F, mi, a)

# ---------------------------------------------------------------- skeletons
def curve(a, b, up=0.0, n=8, bend=(0, 0, 0)):
    """Points from a to b that leave a in a rising arc."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n + 1)[1:, None]; m = (a + b) / 2 + [0, 0, up] + np.asarray(bend); return (1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * b
class Skel:
    """Branch points and their parents; parents always come first."""
    def __init__(s, root): s.P, s.par = [np.asarray(root, float)], [-1]
    def path(s, at, pts):
        for p in pts: s.P.append(np.asarray(p, float)); s.par.append(at); at = len(s.P) - 1
        return at
    def reach(s, k, b, step, up=.5, bend=(0, 0, 0)): a = s.P[k]; return s.path(k, curve(a, b, up, max(2, int(np.linalg.norm(np.asarray(b) - a) / step)), bend))
    def nearest(s, p, lo=0): P = np.array(s.P[lo:]); o = P[:, :2] - s.P[0][:2]; q = np.asarray(p)[:2] - s.P[0][:2]; return lo + int(np.argmin(np.linalg.norm(P - p, axis=1) + .6 * np.maximum(P[:, 2] - p[2], 0) + .9 * np.maximum(np.linalg.norm(o, axis=1) - np.linalg.norm(q), 0) + .5 * np.maximum(0, -(o @ unit(q)))))      # never climb down, back inward or across the tree
    def fill(s, att, step, kill, infl, rg, lift=.05, wander=.25, rounds=70):
        """Space colonisation: branches grow towards free points until each is reached."""
        P = np.array(s.P); par = list(s.par); att = np.asarray(att, float); nk = np.zeros(len(P), int); d = np.full(len(att), 1e9); k = np.zeros(len(att), int); new0 = 0
        for _ in range(rounds):
            Q = P[new0:]; D = np.linalg.norm(att[:, None] - Q[None], axis=2); j = D.argmin(1); q = D[np.arange(len(att)), j]; m = q < d; d = np.where(m, q, d); k = np.where(m, j + new0, k); keep = (d > kill) & (nk[k] < 4); att, d, k = att[keep], d[keep], k[keep]
            act = d < infl
            if not act.any(): break
            w = unit(att[act] - P[k[act]]); u, inv = np.unique(k[act], return_inverse=True); S = np.stack([np.bincount(inv, w[:, c]) for c in range(3)], 1); S = unit(unit(S) + [0, 0, lift] + rg.normal(0, wander, S.shape)); nk[u] += 1; new0 = len(P); P = np.r_[P, P[u] + S * step]; par += list(u); nk = np.r_[nk, np.zeros(len(u), int)]
        s.P, s.par = list(P), [int(v) for v in par]; return s
    def finish(s, trunk, tip, relax=2):
        """Radii by the pipe rule, main child of every point, distance from the root."""
        P, par = np.array(s.P), np.array(s.par); n = len(P); cnt = np.ones(n); kids = np.zeros(n, int); np.add.at(kids, par[1:], 1); cnt[kids > 0] = 0
        for i in range(n - 1, 0, -1): cnt[par[i]] += cnt[i]
        main = np.full(n, -1); best = np.zeros(n)
        for i in range(1, n):
            if cnt[i] > best[par[i]]: best[par[i]] = cnt[i]; main[par[i]] = i
        for _ in range(relax): m = (main >= 0) & (par >= 0); P[m] = P[m] * .5 + .25 * (P[par[m]] + P[main[m]])
        ln = np.zeros(n); seg = np.linalg.norm(P - P[np.maximum(par, 0)], axis=1)
        for i in range(1, n): ln[i] = ln[par[i]] + seg[i]
        e = math.log(cnt[0]) / math.log(trunk / tip); s.r = tip * cnt ** (1 / e) * np.where(cnt > .97 * cnt[0], 1.08 - .22 * np.clip(ln / max(ln[cnt > .97 * cnt[0]].max(), .1), 0, 1), 1); s.P, s.par, s.main, s.cnt, s.ln, s.kids = P, par, main, cnt, ln, kids; s.dir = unit(P - P[np.maximum(par, 0)]); s.dir[0] = (0, 0, 1); return s
    def warp(s, amp, f, seed): s.P = s.P + wob(s.P, f, seed) * amp * np.clip(s.ln / 1.5, 0, 1)[:, None]; s.dir = unit(s.P - s.P[np.maximum(s.par, 0)]); s.dir[0] = (0, 0, 1); return s
    def wood(s, rmin=0.0, sides=(3, 14), fine=.05, lump=.06, flare=.5, seed=0, k=70.0):
        """Tubes for all branches thicker than rmin. Returns a piece and the bark coordinates (n,3): metres round and along the branch."""
        out, bk = [], []; ok = s.r >= rmin; start = [i for i in range(1, len(s.P)) if ok[i] and (s.par[i] == 0 and s.main[0] == i or s.main[s.par[i]] != i)]; groups = {}
        for c, i in enumerate(start):
            ids = [s.par[i]]
            while i >= 0 and ok[i]: ids.append(i); i = s.main[i]
            P, r, ln = s.P[ids], s.r[ids].copy(), s.ln[ids]; root = ids[0] == 0
            if not root: r[0] = min(s.r[ids[0]] * .95, r[1] * 1.5); r[1] = r[1] * 1.12
            r[-1] *= .45
            if r.max() > fine and len(ids) > 2:      # smooth curve through the points of the thick ones
                m = 4 if r.max() > .12 else 2; t = np.arange((len(P) - 1) * m + 1) / m; q = np.minimum(t.astype(int), len(P) - 2); f = (t - q)[:, None]; E = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; a, b, d, e = E[q], E[q + 1], E[q + 2], E[q + 3]
                P = .5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f * f + (3 * b - a - 3 * d + e) * f ** 3); r = np.interp(t, np.arange(len(r)), r); ln = np.interp(t, np.arange(len(ln)), ln)
            groups.setdefault(int(np.clip(round(3 + r.max() * k), *sides)), []).append((P, r, ln, root, c))
        for S, G in groups.items():
            n = np.array([len(g[0]) for g in G]); P = np.concatenate([g[0] for g in G]); r = np.concatenate([g[1] for g in G]); ln = np.concatenate([g[2] for g in G]); cid = np.repeat(np.arange(len(G)), n); last = np.cumsum(n) - 1; first = np.r_[0, last[:-1] + 1]; idx = np.arange(len(P))
            T = unit(P[np.minimum(idx + 1, last[cid])] - P[np.maximum(idx - 1, first[cid])]); m = unit(P[last] - P[first]); ref = np.where(np.abs(m[:, 2:]) < .75, [[0, 0, 1.0]], [[1.0, .1, 0]])[cid]; N = unit(ref - (ref * T).sum(1, keepdims=True) * T); B = np.cross(T, N); th = np.arange(S) * 2 * np.pi / S; ct, st = np.cos(th)[None], np.sin(th)[None]
            R = np.repeat(r[:, None], S, 1); big = r > fine
            if big.any() and S > 5:
                q = np.nonzero(big)[0]; ph = seed + np.array([g[4] for g in G])[cid[q]][:, None] * 3.1; h = ln[q][:, None]; R[q] *= 1 + lump * (L.fbm(ct * 1.3 + ph, h * 1.6 + st * 1.3, seed + 5, 4) + .5 * np.sin(3 * th[None] + h * 1.1 + ph))
                rt = np.array([g[3] for g in G])[cid[q]][:, None]; R[q] *= 1 + rt * flare * np.exp(-h / (2.2 * r[q][:, None])) * (1 + .55 * np.sin(5 * th[None] + ph) + .3 * np.sin(3 * th[None] + 2 * ph))
            V = P[:, None] + R[..., None] * (ct[..., None] * N[:, None] + st[..., None] * B[:, None]); i0 = idx[idx != last[cid]]; i = (i0[:, None] * S + np.arange(S)[None]); j = i0[:, None] * S + (np.arange(S)[None] + 1) % S; F = np.r_[np.stack([i, j, j + S], -1).reshape(-1, 3), np.stack([i, j + S, i + S], -1).reshape(-1, 3)]
            out.append(piece(V, F, WOOD)); bk.append(np.stack([R * ct, R * st, np.repeat(ln[:, None], S, 1)], -1).reshape(-1, 3))
        return join(out), np.concatenate(bk)

# ---------------------------------------------------------------- cherry flowers
def petal(lod, L_=1.0, w=.43, notch=.14):
    """One petal lying along +X from the flower's middle, length L_."""
    if lod == 0:
        t = np.array([0, .2, .42, .64, .82, .94, 1.0]); c = np.linspace(-1, 1, 5); T, K = np.meshgrid(t, c, indexing='ij'); W = np.interp(T, [0, .2, .42, .64, .82, .94, 1], [.12, .42, .76, .98, 1.0, .84, .60]) * w
        x = T * (1 - notch * np.exp(-(K / .3) ** 2) * T ** 5 - .10 * K ** 2 * T ** 3); y = W * K; z = .16 * T ** 2 + .11 * K ** 2 * T - .05 * T ** 4 + .018 * np.sin(6 * T + 3 * K); i = np.arange(6 * 5).reshape(6, 5)[:, :4].ravel(); F = np.r_[np.c_[i, i + 5, i + 6], np.c_[i, i + 6, i + 1]]; V = np.stack([x, y, z], -1).reshape(-1, 3) * L_; return piece(V, F, PETAL, T.ravel())
    if lod == 1: V = np.array([(0, 0, 0), (.55, -w * .95, .11), (.58, 0, .03), (.55, w * .95, .11), (.98, -w * .62, .2), (1 - notch, 0, .13), (.98, w * .62, .2)]) * L_; return piece(V, [(0, 1, 2), (0, 2, 3), (1, 4, 5), (1, 5, 2), (2, 5, 3), (3, 5, 6)], PETAL, [0, .55, .55, .55, 1, .9, 1])
    return piece(np.array([(0, 0, 0), (.95, -w * .95, .18), (.95, w * .95, .18)]) * L_, [(0, 1, 2)], PETAL, [.1, .9, .9])
def flower(lod, rg, size=.0178, stalk=.024, wide=1.0):
    """A five-petal cherry flower facing +Z with its stalk hanging behind it. Returns the piece and the point where the stalk meets the twig."""
    ps = []; el0 = rg.uniform(.12, .42) * wide
    for k in range(5):
        p = petal(lod, size * rg.uniform(.93, 1.05), rg.uniform(.41, .47)); e = el0 + rg.normal(0, .07) + .05 * (k % 2); tw = rg.normal(0, .08); R = yawm(2 * np.pi * k / 5 + rg.normal(0, .05))[0] @ np.array([[math.cos(e), 0, -math.sin(e)], [0, 1, 0], [math.sin(e), 0, math.cos(e)]]) @ np.array([[1, 0, 0], [0, math.cos(tw), -math.sin(tw)], [0, math.sin(tw), math.cos(tw)]]); ps.append((p[0] @ R.T + [0, 0, .0004 * (k % 3)],) + p[1:])
    az = rg.uniform(0, 6.28); lean = rg.uniform(.15, .75) * stalk; q = np.array([math.cos(az) * lean, math.sin(az) * lean, -.3 * size - math.sqrt(stalk ** 2 - lean ** 2)]); c = np.array([0, 0, -.32 * size])
    if lod == 0:
        for _ in range(17):      # stamens
            a, b, l = rg.uniform(0, 6.28), rg.uniform(.05, .62), size * rg.uniform(.42, .66); d = np.array([math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b)]); s = np.array([-math.sin(a), math.cos(a), 0]) * .00016; e = d * l; ps.append(piece([-s, s, e + s * .6, e - s * .6], [(0, 1, 2), (0, 2, 3)], PETAL, .05)); g = .00062; ps.append(piece([e + [g, 0, 0], e + [-g * .5, g * .87, 0], e + [-g * .5, -g * .87, 0], e + [0, 0, g * 1.4], e - [0, 0, g]], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)], ANTHER))
        ps.append(tube([(0, 0, .0006), c * .6, c * 1.3], [size * .20, size * .15, size * .07], 6, CALYX)); t = np.linspace(0, 1, 5)[:, None]; ps.append(tube(c + (q - c) * t + np.array([math.cos(az), math.sin(az), 0]) * -lean * .5 * t * (1 - t), .00055, 4, CALYX))
        for k in range(5): a = 2 * np.pi * (k + .5) / 5; ps.append(piece([(math.cos(a - .3) * size * .16, math.sin(a - .3) * size * .16, -.0003), (math.cos(a + .3) * size * .16, math.sin(a + .3) * size * .16, -.0003), (math.cos(a) * size * .42, math.sin(a) * size * .42, .05 * size)], [(0, 1, 2)], CALYX))
    elif lod == 1:
        a = np.arange(5) * 2 * np.pi / 5; ps.append(piece(np.r_[[(0, 0, size * .3)], np.c_[np.cos(a), np.sin(a), a * 0 + .35] * size * .17], [(0, i + 1, (i + 1) % 5 + 1) for i in range(5)], CALYX)); ps.append(tube([(0, 0, 0), c, q], [size * .17, .0011, .0007], 3, CALYX))
    return join(ps), q
def bud(size=.0075):
    a = np.arange(5) * 2 * np.pi / 5; V = np.r_[[(0, 0, -size * .8)], np.c_[np.cos(a) * size * .42, np.sin(a) * size * .42, a * 0], np.c_[np.cos(a + .6) * size * .36, np.sin(a + .6) * size * .36, a * 0 + size * .6], [(0, 0, size)]]; F = [(0, (i + 1) % 5 + 1, i + 1) for i in range(5)] + [(i + 1, (i + 1) % 5 + 1, i + 6) for i in range(5)] + [((i + 1) % 5 + 1, (i + 1) % 5 + 6, i + 6) for i in range(5)] + [(i + 6, (i + 1) % 5 + 6, 11) for i in range(5)]; return piece(V, F, PETAL, -.4)
def leaf(l, w, fold=.25, droop=.3, mi=LEAF, n=3):
    """A pointed leaf along +X, folded on its middle rib."""
    t = np.linspace(0, 1, n + 1); h = np.sin(np.pi * np.clip(t * .94 + .03, 0, 1) ** .8) * w / 2; z = -droop * l * t ** 2; V = np.r_[np.c_[t * l, 0 * t, z], np.c_[t * l, h, z + fold * h], np.c_[t * l, -h, z + fold * h]]; m = n + 1; F = []
    for i in range(n): F += [(i, i + 1, m + i + 1), (i, m + i + 1, m + i), (i, 2 * m + i + 1, i + 1), (i, 2 * m + i, 2 * m + i + 1)]
    return piece(V, F, mi, np.r_[t, t, t])
def umbels(rg, at, T, lod, FL, per=(3, 5), down=0.0, buds=.06, size=1.0):
    """Flower bunches at the points at (n,3) on twigs running along T. Returns a piece, flower middles and facings."""
    n = len(at); k = rg.integers(per[0], per[1] + 1, n); i = np.repeat(np.arange(n), k); m = len(i); u = rg.normal(0, 1, (m, 3)); u -= .55 * (u * T[i]).sum(1, keepdims=True) * T[i]; u = unit(unit(u) + down * np.array([1.0, 0, 0]) + rg.normal(0, .15, (m, 3))); R = frame(u, rg.uniform(0, 6.28, m))[:, :, [1, 2, 0]]      # local +Z of the flower along u
    pick = rg.integers(0, len(FL), m); isb = rg.random(m) < buds; s = rg.uniform(.86, 1.12, m) * size; val = rg.random(m); mid = np.zeros((m, 3)); out = []
    for j, (p, q) in enumerate(FL):
        c = at[i] - np.einsum('nij,j->ni', R, q) * s[:, None] + T[i] * rg.uniform(-.012, .012, (m, 1)); w = pick == j; mid[w] = c[w]; w = w & ~isb
        if w.any(): out.append(bake(p, R[w], c[w], s[w], val[w]))
    if isb.any() and lod < 2: out.append(bake(bud(), R[isb], at[i[isb]] + u[isb] * .02, s[isb], val[isb]))
    return join(out), mid[~isb], u[~isb]
def spray(seed, lod, FL, length=.55, side=4, gap=.0245, leaves=0.0, per=(3, 5), droop=.12, size=1.0, bare=.0):
    """A twig in bloom along +X. Same twig for every lod. Returns dict(piece, mid, face)."""
    rg = np.random.default_rng(seed); tw = []; t = np.linspace(0, 1, 7)[:, None]; b = rg.normal(0, .09, 2); main = np.c_[t * length, b[0] * np.sin(t * 2.6) * length, b[1] * np.sin(t * 3.4) * length - droop * length * t ** 2]; tw.append((main, .0052, .0014))
    for j in range(side):
        f = (j + .7) / (side + .5) * .88; p = np.array([np.interp(f, t[:, 0], main[:, c]) for c in range(3)]); a = (-1) ** j * rg.uniform(.55, .95); el = rg.normal(.08, .28); l = length * rg.uniform(.32, .55) * (1.1 - .55 * f); d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]); s = np.linspace(0, 1, 5)[:, None]; tw.append((p + d * l * s + np.array([.12, 0, -.05]) * l * s ** 2 + rg.normal(0, .012, (5, 3)) * s * l, .0031, .0012))
    out, at, T = [], [], []
    for P, r0, r1 in tw:
        if lod < 2: out.append(tube(P, np.linspace(r0, r1, len(P)), 4 if lod == 0 else 3, WOOD, cap=True))
        ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.arange(bare * ln[-1] + .02, ln[-1], gap); s = s + rg.uniform(-.3, .3, len(s)) * gap; f = lambda q: np.stack([np.interp(q, ln, P[:, c]) for c in range(3)], 1); at.append(f(s)); T.append(unit(f(s + .01) - f(s - .01)))
    at, T = np.concatenate(at), np.concatenate(T); p, mid, face = umbels(np.random.default_rng(seed + 1), at, T, lod, FL, per, size=size); out.append(p)
    if leaves and lod < 2:
        rg = np.random.default_rng(seed + 2); w = rg.random(len(at)) < leaves; k = int(w.sum())
        if k: out.append(bake(leaf(.035, .014, .3, .15, n=3 if lod == 0 else 2), frame(unit(T[w] * .8 + rg.normal(0, .6, (k, 3))), rg.uniform(0, 6.28, k)), at[w], rg.uniform(.6, 1.2, k), rg.random(k)))
    return dict(piece=join(out), mid=mid, face=face)
def strand(seed, lod, FL, n=3, length=.5, wide=.1, gap=.036, size=.82, thin=1.0):
    """A piece of hanging curtain along +X (which hangs down): n thin twigs side by side whose ends line up with the next piece."""
    rg = np.random.default_rng(seed); out, mid, face = [], [], []; off = np.array([(0, 0), (wide, .35 * wide), (-.75 * wide, .6 * wide), (.1 * wide, -.9 * wide), (-.6 * wide, -.55 * wide)])[:n]
    for j in range(n):
        t = np.linspace(0, 1, 6)[:, None]; w = np.sin(t * np.pi) ** 2 * rg.normal(0, .022, (1, 2)); P = np.c_[t * length, off[j] + w]
        if lod < 2: out.append(tube(P, .0017 * thin, 3, WOOD))
        s = np.arange(rg.uniform(0, gap), length, gap / thin); at = np.stack([np.interp(s, t[:, 0] * length, P[:, c]) for c in range(3)], 1)
        if len(at): p, m, f = umbels(rg, at, np.tile([1.0, 0, 0], (len(at), 1)), lod, FL, (2, 4), down=.55, buds=.08 if thin > .6 else .35, size=size); out.append(p); mid.append(m); face.append(f)
    return dict(piece=join(out), mid=np.concatenate(mid), face=np.concatenate(face))
