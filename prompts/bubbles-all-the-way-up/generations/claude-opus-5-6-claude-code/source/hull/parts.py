"""Mesh kit of the hull, in numpy. Every part is made FLAT: x = along the ship, z = up, h = height above the hull's face. bend() lays it on the gently curved hull.
A piece = (verts n x 3 as x, z, h; list of face arrays; edge n: 1 on edges that get rubbed bright). Bag collects pieces of one material into one mesh."""
import bpy, math, numpy as np
from world import WALL_OUT
RNG = np.random.default_rng(7)

# ---------------------------------------------------------------- the big form: cross-section of the ship, by arc length z
Z1, R_FACE, R_EDGE, TURN = 3.55, 75., 1.9, math.radians(80)        # where the shoulder begins, radius of the face, radius of the shoulder, how far it turns
_s = np.arange(-60, 60.001, .01); _k = np.where(np.abs(_s) < 1., 0., 1 / R_FACE); _k = np.where((_s > Z1) & (_s < Z1 + TURN * R_EDGE), 1 / R_EDGE, _k); _k = np.where(_s > Z1 + TURN * R_EDGE, 1 / 60., _k)
_i0 = np.argmin(np.abs(_s)); _t = np.cumsum(_k) * .01; _t -= _t[_i0]; _y = np.cumsum(np.sin(_t)) * .01; _y -= _y[_i0]; _z = np.cumsum(np.cos(_t)) * .01; _z -= _z[_i0]

def bend(v):
    """flat (x, z, h) -> cabin frame (x, y, z)"""
    v = np.asarray(v, float); t = np.interp(v[:, 1], _s, _t); return np.stack([v[:, 0], WALL_OUT + np.interp(v[:, 1], _s, _y) - v[:, 2] * np.cos(t), np.interp(v[:, 1], _s, _z) + v[:, 2] * np.sin(t)], 1)

def straight(v): v = np.asarray(v, float); return np.stack([v[:, 0], WALL_OUT - v[:, 2], v[:, 1]], 1)
def as_is(v): return np.asarray(v, float)

class Bag:
    def __init__(s): s.v, s.f, s.e, s.p, s.t, s.a, s.w, s.n = [], [], [], [], [], [], [], 0
    def add(s, piece, tone=0., pid=None, at=None, wh=(1., 1.), local=None):
        """tone -1 .. 1 darker or lighter, pid random number of the piece, at = (x, z, h) shift, local = own coordinates in metres for the shader (n x 3), wh = size of a plate"""
        v, f, e = piece[:3]; v = np.asarray(v, float); n = len(v); loc = v.copy() if local is None else np.asarray(local, float)
        if at is not None: v = v + np.asarray(at, float)
        s.v.append(v); s.f += [np.asarray(q, int) + s.n for q in f if len(q)]; s.e.append(np.broadcast_to(np.asarray(e, float), (n,))); s.p.append(np.full(n, abs(math.sin(float(v[:, 0].mean()) * 12.9898 + float(v[:, 1].mean()) * 78.233 + float(v[:, 2].mean()) * 37.7) * 43758.5453) % 1. if pid is None else pid)); s.t.append(np.full(n, float(tone))); s.a.append(loc); s.w.append(np.tile((*wh, 0.)[:3], (n, 1))); s.n += n; return s
    def mesh(s, name, mat, coll, lay=bend, sharp=35):
        if not s.v: return None
        v = lay(np.concatenate(s.v)); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        tot = np.concatenate([np.full(len(q), q.shape[1]) for q in s.f]); loops = np.concatenate([q.ravel() for q in s.f]); start = np.concatenate([[0], np.cumsum(tot)[:-1]])
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype(np.int32)); me.polygons.add(len(tot)); me.polygons.foreach_set("loop_start", start.astype(np.int32)); me.polygons.foreach_set("loop_total", tot.astype(np.int32))
        me.update(calc_edges=True); me.validate(clean_customdata=False)
        for k, d in (("edge", s.e), ("pid", s.p), ("tone", s.t)): me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.concatenate(d).astype(np.float32))
        for k, d in (("loc", s.a), ("wh", s.w)): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate(d).astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(tot), bool)); me.set_sharp_from_angle(angle=math.radians(sharp)); me.materials.append(mat); o = bpy.data.objects.new(name, me); coll.objects.link(o); return o

def frame(x, z, h=0.):
    """4 x 4 matrix that sets a rigid part (own axes x, z, h) on the hull at a flat place"""
    from mathutils import Matrix, Vector
    t = float(np.interp(z, _s, _t)); P = bend(np.array([[x, z, h]]))[0]; return Matrix.Translation(Vector(P)) @ Matrix(((1, 0, 0), (0, math.sin(t), -math.cos(t)), (0, math.cos(t), math.sin(t)))).to_4x4()

def many(piece, at, turn=0., scale=1.):
    """the same piece at n places (n x 3, flat) at once: one big piece"""
    v, f, e = piece[:3]; at = np.asarray(at, float); n, k = len(at), len(v); a = np.broadcast_to(np.radians(turn), (n,)); s = np.broadcast_to(scale, (n,)); c, d = np.cos(a), np.sin(a); x = v[None, :, 0] * c[:, None] - v[None, :, 1] * d[:, None]; z = v[None, :, 0] * d[:, None] + v[None, :, 1] * c[:, None]
    V = np.stack([x * s[:, None], z * s[:, None], v[None, :, 2] * s[:, None]], 2) + at[:, None]; return V.reshape(-1, 3), [(np.asarray(q)[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, np.asarray(q).shape[1]) for q in f], np.tile(np.broadcast_to(np.asarray(e, float), (k,)), n)

# ---------------------------------------------------------------- pieces
def holed(s, r, h0, h1, bev=.003, corner=.18, n=96):
    """square plate of width s with round corners and a round hole of radius r, middle at 0,0"""
    a = np.arange(n) * 2 * math.pi / n + math.pi / n; b = s / 2
    def edge(k):
        q = b - k; m = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))); x, z = np.cos(a) * q / m, np.sin(a) * q / m; c = corner - k; ax, az = np.abs(x) - (q - c), np.abs(z) - (q - c); o = (ax > 0) & (az > 0); L = np.maximum(np.hypot(ax, az), 1e-9); f = np.where(o, np.minimum(1., c / L), 1.); return np.stack([np.where(o, np.sign(x) * (q - c + ax * f), x), np.where(o, np.sign(z) * (q - c + az * f), z)], 1)
    def circ(q): return np.stack([np.cos(a), np.sin(a)], 1) * q
    R = [(circ(r), h0, .3), (circ(r), h1 - bev, 1.), (circ(r + bev), h1, .6), (circ(r + .05), h1, 0.), (.5 * (circ(r + .05) + edge(bev + .02)), h1, 0.), (edge(bev), h1, .6), (edge(0.), h1 - bev, 1.), (edge(0.), h0, .3)]
    return np.concatenate([np.c_[p, np.full(n, h)] for p, h, _ in R]), [ring_faces(len(R), n)], np.concatenate([np.full(n, e) for _, _, e in R])

def join(*ps):
    v, f, e, n = [], [], [], 0
    for p in ps: v.append(p[0]); f += [np.asarray(q, int) + n for q in p[1] if len(q)]; e.append(np.broadcast_to(np.asarray(p[2], float), (len(p[0]),))); n += len(p[0])
    return np.concatenate(v), f, np.concatenate(e)

def move(p, at=(0, 0, 0), turn=0., scale=1., tilt=None):
    """turn = degrees round h; tilt = 3x3 matrix applied before"""
    v = np.asarray(p[0], float) * scale
    if tilt is not None: v = v @ np.asarray(tilt).T
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); v = np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1) + np.asarray(at, float); return v, p[1], p[2]

def rot(axis, deg):
    """3x3 turn about flat axis 'x', 'z' or 'h'"""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({"x": ((1, 0, 0), (0, c, -s), (0, s, c)), "z": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "h": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis], float)

def ring_faces(m, n, closed=True, flip=False):
    """m rings of n points"""
    i = np.arange(n if closed else n - 1); a = (np.arange(m - 1)[:, None] * n + i).ravel(); b = (np.arange(m - 1)[:, None] * n + (i + 1) % n).ravel(); q = np.stack([a, b, b + n, a + n], 1); return q[:, ::-1] if flip else q

def corners(prof, rub=.004):
    """splits a profile so that only the last `rub` metres beside a real corner count as edge -> points, edge"""
    P = [np.array(p[:2], float) for p in prof]; Q, E = [P[0]], [0.]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b); u, w = (a - b) / max(la, 1e-9), (c - b) / max(lc, 1e-9); out = 1. if np.dot(u, w) > -.97 else 0.
        if la > 2.2 * rub: Q.append(b + u * rub); E.append(0.)
        Q.append(b); E.append(out)
        if lc > 2.2 * rub: Q.append(b + w * rub); E.append(0.)
    Q.append(P[-1]); E.append(0.); return np.array(Q), np.array(E)

def lathe(prof, n=96, cap=False, wob=0., rub=.004):
    """prof = [(r, h), ...], turned round h. wob = metres of unroundness"""
    Q, E = corners(prof, rub); m = len(Q); a = np.arange(n) * 2 * math.pi / n; r = Q[:, 0, None] * (1 + wob * (np.sin(a * 2 + 1) + .6 * np.sin(a * 3 + 4)) / np.maximum(Q[:, 0, None], .05))
    v = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(Q[:, 1, None], n, 1)], 2).reshape(-1, 3); f = [ring_faces(m, n)]
    if cap: f.append(np.arange((m - 1) * n, m * n)[None, :])
    return v, f, np.repeat(E, n)

def bar(prof, zs, x=0., rub=.007):
    """a profile (x, h) drawn along z"""
    Q, E = corners(prof, rub); n = len(Q); m = len(zs); v = np.stack([np.tile(Q[:, 0] + x, m), np.repeat(zs, n), np.tile(Q[:, 1], m)], 1); return v, [ring_faces(m, n, False)[:, ::-1]], np.tile(E, m)

def slab(w, d, h0, h1, bev=.003, nz=1, skew=None):
    """a plate, lower left corner at 0,0: top, small chamfer, sides, no bottom. nz = steps along z for bending"""
    zs = np.unique(np.concatenate([[0, bev], np.linspace(0, d, nz + 1)[1:-1], [d - bev, d]])); xs = np.array([0, bev, w - bev, w]); X, Z = np.meshgrid(xs, zs); inner = (X > 0) & (X < w) & (Z > 0) & (Z < d); H = np.where(inner, h1, h1 - bev); m, k = X.shape
    v = np.stack([X, Z, H], 2).reshape(-1, 3); i = np.arange(m * k).reshape(m, k); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], 2).reshape(-1, 4)
    rim = np.concatenate([i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]]); low = v[rim].copy(); low[:, 2] = h0; n = len(v); r2 = np.arange(len(rim)) + n; q = np.stack([rim, r2, np.roll(r2, -1), np.roll(rim, -1)], 1)
    if skew is not None: v = v + skew(v) ; low = low + skew(low)
    return np.concatenate([v, low]), [f, q], np.concatenate([np.where(inner, 0., 1.).ravel(), np.full(len(rim), .4)])

def box(sx, sz, sh, bev=.006, base=0.):
    """box standing on h = base, middle at 0,0, with chamfers"""
    a, b = sx / 2, sz / 2; c = min(bev, sh * .4); k = min(1.6 * bev + .003, sh * .3, a * .4, b * .4); V, E = [], []
    for h, i, e in ((base, 0., .2), (base + sh - c - k, 0., 0.), (base + sh - c, 0., 1.), (base + sh, c, 1.), (base + sh, c + k, 0.)):
        A, B = a - i, b - i; q = c if i <= c else c * .5
        for x, z in ((-A + q, -B), (A - q, -B), (A, -B + q), (A, B - q), (A - q, B), (-A + q, B), (-A, B - q), (-A, -B + q)): V.append((x, z, h)); E.append(e)
    return np.array(V), [ring_faces(5, 8), np.arange(32, 40)[None, :], np.arange(0, 8)[::-1][None, :]], np.array(E)

def soft(points, r=.05, n=5):
    """rounds the corners of a line of points"""
    P = [np.array(p, float) for p in points]; out = [P[0]]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b); k = min(r, .48 * la, .48 * lc); s, e = b + (a - b) / la * k, b + (c - b) / lc * k
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n)]
    return np.array(out + [P[-1]])

def tube(path, r=.016, n=12, cap=True, edge=0.):
    """r = one number or one per point"""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; r = np.broadcast_to(np.asarray(r, float), (len(P),)); a0 = np.array((0, 0, 1.)) if abs(T[0][2]) < .9 else np.array((1., 0, 0)); u = np.cross(T[0], a0); u /= np.linalg.norm(u); U = []
    for t in T: u = u - t * np.dot(u, t); u /= np.linalg.norm(u) + 1e-12; U.append(u)
    U = np.array(U); W = np.cross(T, U); a = np.arange(n) * 2 * math.pi / n; v = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None]); m = len(P); f = [ring_faces(m, n)]
    if cap: f += [np.arange(n)[::-1][None, :], np.arange((m - 1) * n, m * n)[None, :]]
    return v.reshape(-1, 3), f, np.full(m * n, edge)

def dome(r, h, n=10, m=3):
    """rivet head"""
    a = np.arange(n) * 2 * math.pi / n; V = [];
    for t in np.linspace(0, math.pi / 2, m + 1)[:-1]: V += [(r * math.cos(t) * math.cos(b), r * math.cos(t) * math.sin(b), h * math.sin(t)) for b in a]
    V.append((0, 0, h)); k = m * n - n; return np.array(V), [ring_faces(m, n), np.array([(k + i, k + (i + 1) % n, m * n) for i in range(n)])], np.r_[np.full(k, .5), np.ones(n + 1)]

def bolt(r=.012, h=.009, kind=0, wash=1.5):
    """0 hexagon with washer, 1 socket head, 2 button head, 3 empty hole with washer mark"""
    w = lathe([(r * wash, -.001), (r * wash, .0022), (r * wash - .0008, .003), (r * .5, .003)], 24, rub=.0006)
    if kind == 3: return join(w, lathe([(r * .55, .0031), (r * .5, -.004), (.0001, -.0041)], 16, rub=.0004))
    if kind == 0:
        a = np.arange(6) * math.pi / 3; R = r * 1.1; V = [(q * math.cos(b), q * math.sin(b), y) for q, y in ((R, .003), (R, h - .0015), (R * .86, h + .0012)) for b in a]; return join(w, (np.array(V), [ring_faces(3, 6), np.arange(12, 18)[None, :]], np.r_[np.zeros(6), np.ones(12)]))
    p = [(r, .003), (r, h), (r - .0015, h + .0015), (r * .52, h + .0015), (r * .5, h - .005), (.0001, h - .005)] if kind == 1 else [(r * 1.05, .003), (r * .95, h * .55), (r * .72, h * .85), (r * .45, h), (r * .42, h - .004), (.0001, h - .004)]
    return join(w, lathe(p, 24, rub=.0005))

def weld(path, r=.006, step=.007, rng=RNG):
    """a hand-laid bead: scales one after the other"""
    P = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.arange(0, L[-1], step / 3); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); Q[:, :2] += rng.normal(0, r * .12, (len(Q), 2)); k = r * (.85 + .28 * np.abs(np.sin(s / step * math.pi)) + rng.normal(0, .05, len(s))); return tube(Q, k, 8, True, .25)
