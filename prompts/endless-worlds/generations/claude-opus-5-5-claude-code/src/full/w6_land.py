"""World 6 helper: where everything stands. One great tree family round a well of light: giants on the far side and the flanks, their limbs reaching in and forking into smaller whole trees, terraces below, and the Great Limb that carries the road to the flower."""
from w6_kit import *
LO, HI = .60, .30                     # the limbs' tops lie at about -(LO + HI * distance)
def base(q): return -(LO + HI * np.asarray(q))
def pol(q, th, z): t = np.radians(th); return np.stack(np.broadcast_arrays(q * np.cos(t), q * np.sin(t), z), -1).astype(float)

class Limb:
    """A swept limb with a level top that things can stand on. s runs 0..1 from the thick end."""
    def __init__(s, P, thick, seed, res=40, flat=.72):
        s.P = np.asarray(P, float); k = len(s.P); s.d = np.linalg.norm(s.P, axis=1); s.met = MET * s.d; s.r = np.asarray(thick) * s.d * (1 + .07 * np.sin(np.linspace(0, 23, k) + seed)); s.V, s.bc, s.side, s.up, s.cx, s.cy = sweep(s.P, s.r, res, seed, 1.0, None, flat, s.met, True); s.t = unit(np.gradient(s.P, axis=0)); s.len = s.bc[:, 0, 2]      # len: metres along the limb
    def at(s, f, x=0.0, h=0.0):
        """Points on the top: f 0..1 along (by index), x metres to the side, h metres up. Returns positions, metre sizes and the yaw of the limb's direction."""
        f = np.atleast_1d(np.asarray(f, float)) * (len(s.P) - 1); f, x = np.broadcast_arrays(f, np.asarray(x, float)); i = np.clip(f.astype(int), 0, len(s.P) - 2); w = (f - i)[:, None]; m = s.met[i] * (1 - w[:, 0]) + s.met[i + 1] * w[:, 0]; y = np.empty(len(f))
        for j, (a, q) in enumerate(zip(i, x * m)): cx, cy = s.cx[a], s.cy[a]; t = cy > -.2 * s.r[a]; o = np.argsort(cx[t]); y[j] = np.interp(q, cx[t][o], cy[t][o])
        side, up, t = (A[i] * (1 - w) + A[i + 1] * w for A in (s.side, s.up, s.t)); p = s.P[i] * (1 - w) + s.P[i + 1] * w + side * (x * m)[:, None] + up * y[:, None] + np.array([0, 0, 1.0]) * (np.asarray(h) * m)[:, None]; return p, m, np.arctan2(t[:, 1], t[:, 0]), t
    def f_at(s, metres): return np.interp(metres, s.len, np.arange(len(s.P)) / (len(s.P) - 1))
    def half(s, f): return .835 * np.interp(np.asarray(f) * (len(s.P) - 1), np.arange(len(s.P)), s.r / s.met)      # half the width of the top, in metres

def spiral(a, b, k=110, sag=.0, seed=0, wob=.05, ease=1.0):
    """From point a in to point b: distance shrinks evenly by ratio, the bearing turns evenly, so it curves like a shell."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, k); qa, qb = np.hypot(*a[:2]), np.hypot(*b[:2]); ta, tb = math.atan2(a[1], a[0]), math.atan2(b[1], b[0]); dt = (tb - ta + math.pi) % TAU - math.pi; q = np.exp(np.log(qa) * (1 - t) + np.log(qb) * t); rng = np.random.default_rng(seed); p1, p2 = rng.uniform(0, 6, 2); env = np.sin(t * math.pi)
    th = ta + dt * t ** ease + wob * env * np.sin(t * 7 + p1); zr = a[2] / qa * (1 - t) + b[2] / qb * t - sag * env + .4 * wob * env * np.sin(t * 9 + p2); return np.c_[q * np.cos(th), q * np.sin(th), q * zr]

#        name  distance bearing  height  size  shape leaf hue   parent
TREES = [('g0', 25.0, 152, None, 1.00, 5, 0, .62, None), ('g1', 24.9, 117, None, 1.04, 6, 4, .40, None), ('g2', 25.2, 79, None, .98, 5, 1, .72, None), ('g3', 24.85, 41, None, 1.03, 6, 2, .30, None), ('g4', 26.0, 4, None, .95, 5, 0, .55, None), ('g5', 26.0, 189, None, .95, 6, 3, .75, None),
         ('a', 14.2, 133, None, .95, 0, 2, .35, 'g1'), ('b', 13.2, 60, None, 1.0, 1, 5, .60, 'g2'), ('c', 9.6, 99, None, .92, 2, 0, .78, 'g1'), ('d', 7.4, 143, None, .90, 3, 4, .45, 'a'), ('e', 6.4, 38, None, .95, 4, 1, .35, 'b'), ('f', 4.9, 113, None, .90, 0, 5, .66, 'c'),
         ('h', 3.7, 62, None, .86, 1, 4, .85, 'e'), ('i', 3.0, 150, None, .85, 2, 1, .52, 'd'), ('j', 2.25, 108, None, .80, 4, 2, .42, 'f'), ('n', 8.6, 10, None, .75, 3, 3, .62, 'g4'), ('o', 1.75, 48, None, .70, 3, 0, .70, 'h')]
# trees that rise out of the depths below the road: distance, bearing, height of the crown / distance, size, shape, leaf, hue
LOWER = [(19, 262, -1.02, .95, 5, 0, .40), (15.5, 226, -1.12, .85, 2, 4, .30), (12.6, 333, -1.08, .90, 0, 2, .55), (9.6, 268, -1.16, .85, 1, 5, .42), (7.6, 318, -1.10, .80, 4, 1, .62), (6.2, 236, -1.18, .85, 3, 0, .34), (4.7, 336, -1.12, .80, 2, 4, .50), (3.7, 262, -1.22, .80, 0, 2, .38), (2.85, 318, -1.20, .80, 1, 1, .60), (2.3, 226, -1.30, .78, 4, 5, .44), (1.75, 276, -1.45, .75, 3, 0, .36), (1.4, 338, -1.50, .72, 2, 2, .56), (11.0, 196, -1.0, .8, 4, 3, .48), (3.2, 188, -1.15, .75, 0, 3, .55), (21, 305, -1.0, .9, 3, 1, .35)]
#          name  distance bearing height/distance size shape parent
SHELVES = [('t1', 13.0, 301, -.62, 1.35, 0, 'g4'), ('t2', 8.0, 221, -.66, 1.30, 1, 'g5'), ('t3', 4.9, 292, -.66, 1.35, 2, 't1'), ('t4', 3.05, 208, -.68, 1.25, 3, 't2'), ('t5', 1.95, 310, -.74, 1.25, 0, 't3'), ('t7', 17.5, 246, -.80, 1.3, 2, 'g5'), ('t8', 1.28, 232, -.92, 1.0, 1, 't4')]

def great_limb():
    """The road to the flower: out of giant g0, down round the left and the near side, up the right, behind, and in under the stem."""
    q = np.exp(np.linspace(math.log(24.0), math.log(.16), 480)); th = 152 + np.degrees(np.log(24.0 / q) / .37) + 5 * np.sin(np.log(q) * 2.3); z = base(q) - .02 * q - .02 * q * np.sin(np.log(q) * 3.1) - np.where(q < 1.4, .20 * (1 - q / 1.4), 0); return Limb(pol(q, th, z), .088 + .050 * ss(1.0, -.6, np.log(q)), 3, 64)

def giants_and_boughs(W, M, B):
    """Trees, their limbs and the shelves. Returns the places (frames) that the towns are built on."""
    T = [tree(0), tree(1, nl=3, lean=.08), tree(2, nl=5, lean=.03), tree(3, fork=.36, nl=4, lean=.07), tree(4, fork=.46, nl=3, lean=.04), tree(5, zlo=-66, trunk_r=.098, res=1.35, lean=.03), tree(6, zlo=-66, trunk_r=.104, nl=5, res=1.35, lean=.04)]
    obs = [t['wood'].mesh(W, f'tree{i}', M['bark']) for i, t in enumerate(T)]; A = great_limb(); P, limbs = {}, {'A': A}
    for i, (nm, q, th, zz, sz, sh, lf, hu, par) in enumerate(TREES): z = float(base(q)) if zz is None else zz; o = pol(q, th, z); m = MET * np.linalg.norm(o) * sz; P[nm] = dict(o=o, m=m, T=T[sh], sh=sh, fr=Frame(o, math.radians(137.5 * i + 40), m), leaf=lf, hue=hu, par=par, q=q, th=th, kind='tree')
    for i, (nm, q, th, zr, sz, sh, par) in enumerate(SHELVES): o = pol(q, th, zr * q - .18); m = MET * np.linalg.norm(o) * sz; P[nm] = dict(o=o, m=m, sh=sh, par=par, q=q, th=th, kind='shelf', hue=.5)
    for i, (nm, p) in enumerate(P.items()):
        if p['par'] is None: continue
        u = P[p['par']]; big = np.hypot(*u['o'][:2]); lvl = {'tree': (.02, .16), 'shelf': (-.42, -.2)}[p['kind']]
        if u['kind'] == 'tree': h = lvl[i % 2] * 130 * u['m']; T_ = u['T']; zt = h / u['m']; ax = np.array([np.interp(zt, T_['z'], T_['ax'][:, j]) for j in range(3)]); a = u['fr'].pt(ax)[0]
        else: f = u['limb']; a = f.P[int(len(f.P) * .62)]
        e = p['o'] - [0, 0, (3.5 if p['kind'] == 'tree' else 5.5) * p['m']]; path = spiral(a, e, 120, sag=.05 if p['kind'] == 'tree' else .02, seed=i, wob=.07); L = Limb(path, .066 if p['kind'] == 'tree' else .060, 20 + i, 44); p['limb'] = L; limbs[nm] = L
        if p['kind'] == 'shelf': d = p['o'] - path[-18]; p['fr'] = Frame(p['o'], math.atan2(d[1], d[0]), p['m'])
    for i, (q, th, zc_, sz, sh, lf, hu) in enumerate(LOWER):
        top = pol(q, th, zc_ * q - .35); m = MET * np.linalg.norm(top) * sz; o = top - [0, 0, .72 * 130 * m]; P[f'low{i}'] = dict(o=o, m=m, T=T[sh], sh=sh, fr=Frame(o, math.radians(137.5 * i + 80), m), leaf=lf, hue=hu, par='deep', q=q, th=th, kind='low')
    rd = np.random.default_rng(61); j = 0
    for cone, (lo, hi) in enumerate(((1.0, 27), (.8, 22), (.7, 15))):      # three rings of crowns, each deeper and darker than the last
        step = (.46, .42, .40)[cone]; qs = np.exp(np.arange(math.log(lo), math.log(hi), step))
        for a, q0 in enumerate(qs):
            n = (9, 7, 5)[cone]
            for b in range(n):
                q = q0 * math.exp(rd.uniform(-.2, .2)); th = (b + .5 * (a % 2) + rd.uniform(-.25, .25)) * 360 / n; top = pol(q, th, -(1.30, 1.95, 3.0)[cone] * q * rd.uniform(.92, 1.12) - .35); d = np.linalg.norm(top)
                if d > 33: continue
                sz = rd.uniform(.75, 1.05); m = MET * d * sz; sh = int(rd.integers(0, 5)); o = top - [0, 0, .74 * 130 * m]; P[f'deep{j}'] = dict(o=o, m=m, T=T[sh], sh=sh, fr=Frame(o, rd.uniform(0, 6.2), m), leaf=0, hue=rd.uniform(.2, .75) - .08 * cone, par='deep', q=q, th=th, kind='deep'); j += 1
    wd = Wood(); met = []
    for nm, L in limbs.items(): wd.add(L.V, L.bc); met.append(np.repeat(L.met, L.V.shape[1]))
    tv = [np.concatenate([v.reshape(-1, 3) for v in t['wood'].V]) for t in T]      # a deep tree whose trunk would cross the glass keeps only its crown
    for nm, p in P.items():
        if np.linalg.norm(p['o']) < 38 and (p['kind'] == 'tree' or p['kind'] in ('low', 'deep') and np.linalg.norm(p['fr'].pt(tv[p['sh']]), axis=1).max() < 39.3): B.put(f"tree{p['sh']}", p['o'], p['m'], p['fr'].R)
    V = np.concatenate(wd.V); ob = W.mesh('limbs', V, np.concatenate(wd.F), [M['bark']], smooth=True, attrs={'bc': ('FLOAT_VECTOR', 'POINT', np.concatenate(wd.c).astype('f4')), 'met': ('FLOAT', 'POINT', np.concatenate(met).astype('f4'))}); return T, obs, P, limbs

# ---------------------------------------------------------------- green things
def sunlit(p, c=.17):
    """True where a thing would stand between the sun and the middle of the world; the crowns leave a hole there, so the flower and the road to it are always in the light."""
    k = p @ SUN[0]; return (k > 0) & (np.linalg.norm(p - k[:, None] * SUN[0], axis=1) < .42 + c * k)
SUN = [np.array([0, 0, 1.0])]
def open_side(W, p, rad):      # leaves must not hang between the camera and the middle: wider on the near side than W.clear asks for
    q = np.linalg.norm(p, axis=1); c = W.path[len(W.path) // 2]; c = c / np.linalg.norm(c); k = p @ c; return W.clear(p, rad, .15) | ((k > 0) & (np.linalg.norm(p - k[:, None] * c, axis=1) < .50 * k))
def leaves_on(W, B, P, rng):
    for nm, p in P.items():
        if p['kind'] == 'shelf': continue
        if p['kind'] == 'deep':
            q = np.array([t[0] for t in p['T']['tips']])[int(p['q'] * 997) % 2::2] + [0, 0, 1.5]; n = len(q); w = p['fr'].pt(q); ok = ~open_side(W, w, 8 * p['m']) & (np.linalg.norm(w, axis=1) < 37); p['fr'].put(B, 'clump', q[ok], rng.uniform(.85, 1.20, n)[ok], rng.uniform(0, 6, n)[ok], rng.integers(0, 8, n)[ok], np.clip(p['hue'] + rng.normal(0, .09, n), 0, 1)[ok]); continue
        giant = p['par'] is None; L, R_, S, Z = crown(p['T'], rng, per=34 if giant else 30 if p['kind'] == 'low' else 44); w = p['fr'].pt(L); n = len(w); ok = (np.linalg.norm(w, axis=1) < 39.0) & ~sunlit(w) & ~open_side(W, w, 3 * p['m']); pk = p['leaf'] * 2 + rng.integers(0, 2, n); hu = np.clip(p['hue'] + .28 * (Z - .5) + rng.normal(0, .07, n), 0, 1); p['fr'].put(B, 'leafs', L[ok], (S * (1.75 if giant else 1.35))[ok], R_[ok], pk[ok], hu[ok])
        T = p['T']; F = [f for f in T['forks'] if f[3] >= 1]; q = []      # creepers and air roots under the forks and limbs
        for X, r in T['limbs'][:26]:
            for u in rng.uniform(.1, .95, 2): i = int(u * (len(X) - 1)); q.append(X[i] - [0, 0, r[i] * .8])
        q = np.array(q); n = len(q); w = p['fr'].pt(q); ok = (rng.random(n) < .75) & ~open_side(W, w, 4 * p['m']) & (np.linalg.norm(w, axis=1) < 35.5); p['fr'].put(B, 'vine', q[ok], rng.uniform(.8, 1.9, n)[ok], rng.uniform(0, 6, n)[ok], rng.integers(0, 6, n)[ok], np.full(n, p['hue'])[ok])

def dress_limb(W, B, L, rng, hue=.5, path=2.0, dens=1.0, f0=.03, f1=.97):
    """Moss, grass, ferns, orchids and small shrubs on the top and shoulders, creepers below, fungi on the flanks."""
    N = L.len[-1]; n = int(N * 4.2 * dens); f = L.f_at(rng.uniform(f0, f1, n) * N); hw = L.half(f); x = rng.normal(0, .62, n) * hw; x = np.where(np.abs(x) < path + .5, np.sign(x) * (path + .5 + rng.random(n) * 2), x); ok = np.abs(x) < hw * 1.16; f, x = f[ok], x[ok]; n = len(f); p, m, y, t = L.at(f, x); up = np.c_[0 * x, 0 * x, 1 + 0 * x] + L.side[(f * (len(L.P) - 1)).astype(int)] * (x / L.half(f) * .55)[:, None]; R_ = frames(up, rng.uniform(0, TAU, n)); c = rng.random(n)
    for kind, lo, hi, s0, s1, pk in (('tuft', 0, .52, .8, 1.7, 5), ('fern', .52, .80, .55, 1.25, 4), ('rosette', .80, .86, .6, 1.2, 3), ('orchid', .86, .91, .6, 1.0, 4), ('leafs', .91, 1, .35, .7, 12)):
        q = (c >= lo) & (c < hi); k = q.sum(); B.put(kind, p[q], m[q] * rng.uniform(s0, s1, k), R_[q], rng.integers(0, pk, k), np.clip(hue + rng.normal(0, .16, k), 0, 1))
    n = int(N / 7 * dens); f = L.f_at(rng.uniform(f0, f1, n) * N); i = (f * (len(L.P) - 1)).astype(int); s = rng.uniform(-.8, .8, n); p = L.P[i] + L.side[i] * (s * L.r[i])[:, None] - L.up[i] * (np.sqrt(1 - s * s) * L.r[i] * .93)[:, None]; B.put('vine', p, L.met[i] * rng.uniform(.8, 2.2, n), rng.uniform(0, 6, n), rng.integers(0, 6, n), np.clip(hue + rng.normal(0, .15, n), 0, 1))
    n = int(N / 11 * dens); f = L.f_at(rng.uniform(f0, f1, n) * N); i = (f * (len(L.P) - 1)).astype(int); s = rng.choice([-1, 1], n); e = rng.uniform(-.5, .35, n); o = L.side[i] * (s * np.cos(e))[:, None] + L.up[i] * np.sin(e)[:, None]; B.put('conk', L.P[i] + o * (L.r[i] * .96)[:, None], L.met[i] * rng.uniform(.5, 1.25, n), aim(o), rng.integers(0, 4, n))

def trunk_green(B, p, rng):
    """Ferns, fungi and creepers on a trunk."""
    T = p['T']; n = 120; z = rng.uniform(-8, T['hf'] * .98, n); a = rng.uniform(0, TAU, n); r = np.interp(z, T['z'], T['r']); ax = np.stack([np.interp(z, T['z'], T['ax'][:, j]) for j in range(3)], 1); o = np.c_[np.cos(a), np.sin(a), 0 * a]; q = ax + o * (r * 1.0)[:, None]; c = rng.random(n)
    for kind, lo, hi, s0, s1, pk, up in (('fern', 0, .42, .7, 1.3, 4, .9), ('conk', .42, .68, .6, 1.4, 4, 0), ('orchid', .68, .80, .8, 1.2, 4, .9), ('vine', .80, 1, .6, 1.5, 6, None)):
        k = (c >= lo) & (c < hi); j = k.sum(); R_ = aim(o[k]) if kind == 'conk' else frames(o[k] + [0, 0, 1.0], rng.uniform(0, 6, j)) if up else rng.uniform(0, 6, j); p['fr'].put(B, kind, q[k] + o[k] * (.5 if kind == 'vine' else 0), rng.uniform(s0, s1, j), R_, rng.integers(0, pk, j), p['hue'])

# ---------------------------------------------------------------- towns
def trunk_town(W, B, p, rng, face, full=1.0):
    """Houses stacked up the side of a trunk that faces the middle, with a spiral stair past every door, decks, lifts and lamps. face: bearing (world) the town looks to."""
    T, fr = p['T'], p['fr']; hf = T['hf']; yaw0 = math.atan2(fr.R[1, 0], fr.R[0, 0]); fa = face - yaw0; R_at = lambda z: np.interp(z, T['z'], T['r']); ax_at = lambda z: np.stack([np.interp(z, T['z'], T['ax'][:, j]) for j in range(3)], -1); on = lambda z, a, d: ax_at(z) + np.stack([np.cos(a), np.sin(a), 0 * a], -1) * (R_at(z) + d)[:, None]
    # stair: from the limb up to the fork
    n = int((hf - 2) / .30); z = np.linspace(1.0, hf - 2, n); pitch = 25.0; sg = 1 if rng.random() < .5 else -1; a0 = rng.uniform(0, TAU); a = a0 + sg * z / pitch * TAU; fr.put(B, 'step', on(z, a, .35), 1.0, a, 0); p['stair'] = (z, a, sg)
    pos, az, zz = [], [], []      # a few dense quarters, quiet bark between them
    lv = np.r_[np.arange(7.0, hf * .42, 6.6), np.arange(hf * .55, hf * .90, 6.4)]
    for j, zl in enumerate(lv):
        span = rng.uniform(1.0, 1.75) * full; R0 = float(R_at(zl)); step = 7.4 / (R0 + 3.0); m = max(1, int(2 * span / step)); off = rng.uniform(-.3, .3)
        for i in range(m):
            if rng.random() < .16: continue
            pos.append(zl + rng.normal(0, .9)); az.append(fa + off + (i - (m - 1) / 2) * step + rng.normal(0, .05))
    z, a = np.array(pos), np.array(az); n = len(z); pk = rng.integers(0, 10, n); r = np.array([3.0, 3.4, 2.6, 3.2, 3.6, 2.5, 3.1, 3.8, 2.9, 3.3])[pk]; q = on(z, a, r * .62); sc = rng.uniform(.88, 1.12, n); w = fr.pt(q); ok = ~W.clear(w, 5 * p['m']); fr.put(B, 'pod', q[ok], sc[ok], a[ok], pk[ok]); folk(fr, B, on(z, a, r * 1.55)[ok] + [0, 0, .02], rng, .62); p['doors'] = (q[ok], a[ok], r[ok])
    # ring decks with halls and stalls at the foot and at the fork
    n = int(2 * math.pi * 1.0); zr = [(hf * .48, 5.5)]
    for zc_, out in zr:
        R0 = float(R_at(zc_)); k = 34; aa = fa + np.linspace(-1.9, 1.9, k); q = on(np.full(k, zc_), aa, out / 2); fr.put(B, 'segment', q, np.c_[np.full(k, 1.0), np.full(k, (R0 + out) * 3.8 / k / 2.0 * 1.04), np.ones(k)], aa); folk(fr, B, on(np.full(46, zc_), fa + rng.uniform(-1.8, 1.8, 46), rng.uniform(1.2, 4.8, 46)) + [0, 0, .06], rng, 1.0)
        b = fa + np.array([-1.35, -.62, .08, .75, 1.4]); fr.put(B, 'stall', on(np.full(5, zc_), b, 2.0), .95, b + math.pi / 2, rng.integers(0, 7, 5)); b = fa + np.linspace(-1.8, 1.8, 11); fr.put(B, 'lamp', on(np.full(11, zc_), b, out - .7), 1.0, b)
    b = fa + rng.choice([-1, 1]) * rng.uniform(.5, 1.1, 1); fr.put(B, 'lift', on(np.full(1, hf * .50), b, -.3), 1.15, b, rng.integers(0, 2, 1))
    # the fork: a crown town on its own decks, nests under the limbs
    f0 = T['forks'][0][0]; k = 7; b = fa + np.linspace(-1.5, 1.5, k) + rng.normal(0, .08, k); d = rng.uniform(9.5, 13.5, k); q = f0 + np.c_[d * np.cos(b), d * np.sin(b), rng.uniform(-4.5, 1.0, k)]; fr.put(B, 'pod', q, rng.uniform(.9, 1.2, k), b, rng.integers(0, 10, k)); q = []
    for X, r in T['limbs']:
        if r[0] < .22 * T['r'].min(): continue
        for u in (.45, .8):
            if rng.random() < .6: i = int(u * (len(X) - 1)); q.append(X[i] - [0, 0, r[i] * .8])
    q = np.array(q); w = fr.pt(q); ok = ~W.clear(w - [0, 0, 4 * p['m']], 4 * p['m']); q = q[ok]; k = len(q); fr.put(B, 'nest', q, rng.uniform(.85, 1.3, k), fa + rng.normal(0, .5, k), rng.integers(0, 4, k))
    for X, r in T['limbs'][:20]:
        if r[0] > .3 * T['r'].min() and rng.random() < .8:      # a hut where a limb forks again
            e = X[-1] + [0, 0, r[-1] * .7 + .5]; fr.put(B, 'hut', e, rng.uniform(.8, 1.05), fa + rng.normal(0, .6), rng.integers(0, 10)); fr.put(B, 'swing', X[len(X) // 2] - [0, 0, r[len(X) // 2] * .8], 1.2, rng.uniform(0, 6), rng.integers(0, 3))

def folk(fr, B, p, rng, keep=1.0, size=(1.15, 1.4)):
    p = np.atleast_2d(p); p = p[rng.random(len(p)) < keep]; n = len(p); fr.put(B, 'person', p, rng.uniform(*size, n), rng.uniform(0, TAU, n), rng.integers(0, 12, n))

def road(W, B, ropes, L, rng, f0, f1, quarters=None, big=1.0, halls=0.0):
    """A boarded road along the top of a limb, with huts on stilts at both sides, squares with stalls, looms and dye lines, lamps and ropes."""
    s0, s1 = np.interp([f0, f1], np.arange(len(L.P)) / (len(L.P) - 1), L.len); s = np.arange(s0, s1, .56); p, m, y, t = L.at(L.f_at(s), 0.0, .10); B.put('board', p, m, aim(t) @ yaws(math.pi / 2), 0)
    for x in (-1, 1):      # rope rail at the edge of the top
        s = np.arange(s0, s1, 2.6); f = L.f_at(s); hw = L.half(f) * .93; q, m, *_ = L.at(f, x * hw, 0.0); top = q + np.array([0, 0, 1.0]) * (1.05 * m)[:, None]; [ropes.add(tube([a - [0, 0, .4 * k], b], .06 * k, 4), 'timber') for a, b, k in zip(q, top, m)]
        for h in (1.0, .55): u = np.linspace(0, len(s) - 1, len(s) * 3 - 2); C = np.stack([np.interp(u, np.arange(len(s)), top[:, j]) for j in range(3)], 1); mm = np.interp(u, np.arange(len(s)), m); C[:, 2] -= mm * (1.05 - h + .12 * np.sin(np.pi * (u % 1))); ropes.add(tube(C, .035 * mm, 4), 'rope')
    s = s0 + 5.0; busy = {-1: s0, 1: s0}; rg = np.random.default_rng(int(L.len[-1] * 10) % 100003)      # its own stream: house sizes, setbacks and gaps change nothing else
    while s < s1 - 5:
        dens = quarters(s) if quarters else .7; f = float(L.f_at(s)); hw = float(L.half(f)); step = rng.uniform(7.2, 9.0)
        for x in (-1, 1):
            if s < busy[x]: continue
            if halls and dens > .5 and s > busy[x] + 60 and rng.random() < halls:      # a long hall with its back over the edge of the limb
                fh = float(L.f_at(s + 8.5)); hw_ = float(L.half(fh)); q, m, y, t = L.at(fh, x * hw_ * .80, .75); B.put('hall', q, m * .98, y - x * math.pi / 2, rng.integers(0, 2)); busy[x] = s + 20; continue
            if rng.random() < dens:
                k = int(rng.integers(0, 10)); off = min(hw * .80, 7.2) + rng.uniform(-.2, .7); sz, turn = rng.uniform(.9, 1.15), rng.normal(0, .12); g_, e_, b_, w_ = rg.random(), rg.uniform(-.5, 2.4), rg.uniform(-1.5, 1.5), rg.normal(0, .22); fs = float(np.clip(L.f_at(s + b_), 0, 1))
                if g_ < .15: q, m, y, t = L.at(np.full(3, fs), x * (off + rg.uniform(-1.5, 1.5, 3)), .3); B.put('leafs', q, m * rg.uniform(.6, 1.0, 3), rg.uniform(0, 6, 3), rg.integers(0, 12, 3), rg.uniform(.35, .7, 3)); continue      # a plot left to shrubs
                q, m, y, t = L.at(fs, x * (off + e_), .9); B.put('hut', q, m * sz * big * (.64 if g_ < .42 else .86 if g_ < .72 else 1.16), y - x * math.pi / 2 + turn + w_, k)
            elif rng.random() < .75:
                kind = str(rng.choice(['loom', 'dye', 'stall', 'goods', 'pavilion', 'stall'])); off = (4.2 if kind in ('loom', 'stall', 'goods') else 5.4); q, m, y, t = L.at(f, x * off, .12 if kind != 'pavilion' else .5); B.put(kind, q, m * (1.0 if kind != 'goods' else .9), y + (0 if kind in ('dye',) else -x * math.pi / 2 + math.pi / 2) + rng.normal(0, .1), rng.integers(0, {'loom': 4, 'dye': 5, 'stall': 7, 'goods': 5, 'pavilion': 4}[kind]))
        s += step
    s = np.arange(s0 + 4, s1 - 2, 11.0); f = L.f_at(s); x = np.where(np.arange(len(s)) % 2, 2.1, -2.1); q, m, y, t = L.at(f, x, .05); B.put('lamp', q, m, y - np.sign(x) * math.pi / 2, 0)
    n = int((s1 - s0) * .75); s = rng.uniform(s0, s1, n); f = L.f_at(s); x = np.where(rng.random(n) < .75, rng.uniform(-1.5, 1.5, n), rng.uniform(-1, 1, n) * 4.5); q, m, y, t = L.at(f, x, .13); B.put('person', q, m * rng.uniform(1.2, 1.45, n), y + math.pi * rng.integers(0, 2, n) - math.pi / 2 + rng.normal(0, .4, n), rng.integers(0, 12, n))

def waterworks(B, L, rng, f0, f1, every=70.0, n=13):
    """Bamboo channels on trestles along the shoulder of a limb, each ending in a thread of water over the edge, some past a wheel."""
    s0, s1 = np.interp([f0, f1], np.arange(len(L.P)) / (len(L.P) - 1), L.len); s = s0 + 10; x = 1
    while s + 4.0 * n + 6 < s1:
        u = s + 4.0 * np.arange(n); f = L.f_at(u); off = np.minimum(L.half(f) * .97, 12.0); h = np.linspace(4.6, 2.7, n); p, m, y, t = L.at(f, x * off, 0.0); top = L.at(f, 0.0, 0.0)[0][:, 2]; p[:, 2] = top + (h - .6) * m; d = unit(np.gradient(p, axis=0)); B.put('channel', p, m, aim(d)); e = p[-1] + d[-1] * 4.1 * m[-1]; B.put('fall', e, m[-1] * .9, y[-1] + x * .5, 1 + 2 * rng.integers(0, 2))
        if rng.random() < .6: q, m2, y2, _ = L.at(L.f_at(u[-1] + 5.2), x * (off[-1] + .2), 0.0); B.put('mill', [q[0][0], q[0][1], e[2] - 2.6 * m2[0]], m2 * .9, y2, 0)
        s += 4.0 * n + every * rng.uniform(.7, 1.3); x = -x

def rope_bridge(W, B, ropes, a, b, ma, mb, rng, sag=.07, longest=95):
    """Hanging footbridge from a to b (world points), metre sizes ma and mb at its ends."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); n = max(int(L / ((ma + mb) / 2) / .52), 6)
    if n * .52 > longest: return False
    t = np.linspace(0, 1, n); C = a + (b - a) * t[:, None]; C[:, 2] -= 4 * sag * L * t * (1 - t); m = ma + (mb - ma) * t
    if W.clear(C, 2.5 * m, .10).any(): return False
    T = np.gradient(C, axis=0); R_ = aim(T); B.put('bplank', C, m, R_ @ yaws(math.pi / 2), 0); sd = R_[:, :, 1]; k = max(8, n // 3); i = np.linspace(0, n - 1, k).astype(int)
    for s in (-1, 1):
        for h, r in ((0.0, .05), (1.08, .05)): ropes.add(tube(C[i] + (sd * (s * (.92 + .08 * h) * m)[:, None])[i] + np.array([0, 0, 1.0]) * (h * m)[i, None], r * m[i], 4), 'rope')
    k = max(2, n // 16); j = rng.integers(2, n - 2, k); B.put('person', C[j] + sd[j] * (rng.uniform(-.4, .4, k) * m[j])[:, None], m[j] * 1.25, np.arctan2(T[j, 1], T[j, 0]) + math.pi / 2 + math.pi * rng.integers(0, 2, k), rng.integers(0, 12, k)); return True

def shelf_town(W, B, p, rng, info, full=True):
    """Paddies at work, a hamlet on the top step, threads of water over the edge."""
    fr = p['fr']; steps, (top, zt) = info; B.put('terrace', p['o'], p['m'], fr.R, p['sh'])
    for k, (outer, inner, z, sec, crop) in enumerate(steps):
        m = len(outer); n = 120; i = rng.integers(0, m, n); t = rng.uniform(.06, .94, n); q = outer[i] + (inner[i] - outer[i]) * t[:, None]; c = crop[sec[i]]; ok = np.isin(c, ['rice', 'rice2', 'rice3']); w = np.linalg.norm(outer[i] - inner[i], axis=1) > 2.2; ok &= w; fr.put(B, 'rice', np.c_[q, np.full(n, z)][ok], rng.uniform(.75, 1.0, n)[ok], rng.uniform(0, 6, n)[ok], rng.integers(0, 3, n)[ok], np.where(c == 'rice3', .95, np.where(c == 'rice', .6, .25))[ok]); j = (~ok) & (np.arange(n) < 10); folk(fr, B, np.c_[q, np.full(n, z - .05)][(np.arange(n) < 6)], rng, .8, (1.2, 1.5))
        a = rng.integers(0, m, 2); folk(fr, B, np.c_[outer[a], np.full(2, z + .3)], rng, .9, (1.2, 1.5))
    c = top.mean(0); R0 = np.linalg.norm(top - c, axis=1).mean(); n = 5; a = np.arange(n) * TAU / n + rng.uniform(0, 1); q = np.c_[c + np.c_[np.cos(a), np.sin(a)] * (R0 * .95 + 1.0) * [[1.0, 1.25]], np.full(n, zt + .7)]; sc, ya, pk = rng.uniform(.9, 1.15, n), a + rng.normal(0, .3, n), rng.integers(0, 10, n); sq = q[0, :2].copy(); q[0, :2] = c; q[1:, :2] = c + (q[1:, :2] - c) * 1.32; sc = sc * np.r_[1.02, np.full(n - 1, .60)]; pk[0] = (1, 7, 4)[pk[0] % 3]; fr.put(B, 'hut', q, sc, ya, pk); folk(fr, B, np.c_[c + rng.normal(0, R0 * .5, (14, 2)), np.full(14, zt + .1)], rng); fr.put(B, 'dye', [*sq, zt], .8, rng.uniform(0, 3), rng.integers(0, 5))
    o = steps[0][0]; i = np.argsort(-o[:, 0])[:60]; i = i[[5, 34, 50]]; a = np.arctan2(o[i, 1], o[i, 0]); fr.put(B, 'fall', np.c_[o[i] * 1.0, np.full(3, .34)], rng.uniform(.8, 1.15, 3), a, rng.integers(0, 4, 3))

def low_town(W, B, p, rng):
    """Roofs among the tops of the trees below: a few huts at the forks and decks on the crown, seen from above."""
    T, fr = p['T'], p['fr']; q = [X[-1] + [0, 0, r[-1] + .8] for X, r in T['limbs'] if r[0] > .16 * T['r'].min() and rng.random() < .34] or [T['tips'][0][0]]; q = np.array(q); n = len(q); fr.put(B, 'hut', q, rng.uniform(1.0, 1.35, n), rng.uniform(3.6, 5.8, n), rng.integers(0, 10, n)); k = 2 if p['kind'] == 'low' else 0; t = np.array([x[0] for x in T['tips']]); j = rng.choice(len(t), k, replace=False); fr.put(B, 'pavilion', t[j] + [0, 0, 5.5], 1.3, 0.0, rng.integers(0, 4, k)); folk(fr, B, np.repeat(t[j], 3, 0) + [0, 0, 5.6] + rng.normal(0, 1.6, (3 * k, 3)) * [1, 1, 0], rng)
