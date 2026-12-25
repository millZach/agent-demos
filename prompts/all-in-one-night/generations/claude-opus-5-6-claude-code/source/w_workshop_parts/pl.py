"""small helpers for the workshop parts: arrays first, one Blender object at the end. Modelled in real metres, SC = globe metres per real metre"""
import sys, os, time, math; sys.dont_write_bytecode = True; HERE = "/root/work/christmas/w_workshop_parts/"; sys.path.insert(0, "/root/work/christmas/common"); sys.path.insert(0, HERE); from kit import *
import openvdb; from mathutils.bvhtree import BVHTree
SC = .1
_T3 = np.random.default_rng(5).random((32, 32, 32)).astype(np.float32) * 2 - 1
def vn(P, sc=1.0, seed=0):
    q = np.asarray(P, np.float32) * sc + np.float32(seed * 7.31 + 100); i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31; a, b, c = i.T; d, e, g = j.T; x, y, z = f.T; l = lambda u, v, w: u + (v - u) * w
    return l(l(l(_T3[a, b, c], _T3[d, b, c], x), l(_T3[a, e, c], _T3[d, e, c], x), y), l(l(_T3[a, b, g], _T3[d, b, g], x), l(_T3[a, e, g], _T3[d, e, g], x), y), z)
def fbm(P, sc=1.0, oct=4, seed=0, g=.5):
    s = 0; a = 1; t = 0
    for k in range(oct): s = s + a * vn(P, sc * 2.03 ** k, seed + k); t += a; a *= g
    return s / t
ss = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
def Rx(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([l, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2)
def Ry(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, o, s], -1), np.stack([o, l, o], -1), np.stack([-s, o, c], -1)], -2)
def Rz(a): a = np.asarray(a, float); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, l], -1)], -2)
nz = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
A = lambda *v: np.array(v, float)
# ------------------------------------------------ distance fields
def cap(P, a, b, ra, rb, puff=None, seed=0, sq=None):
    a, b = np.asarray(a, float), np.asarray(b, float); ba = b - a; L = np.linalg.norm(ba); h = ((P - a) @ ba) / L ** 2; hc = np.clip(h, 0, 1); q = P - a - hc[:, None] * ba; r = ra + (rb - ra) * hc
    if sq is not None: q = q * np.asarray(sq)
    if puff: w = vn(P, 14, seed) * .55 + vn(P, 34, seed + 3) * .22; r = r + puff[0] * (np.abs(np.sin(np.pi * (h * L / puff[1] + w))) ** .6 - .7) * ss(-.12, .06, h) * (1 - ss(.94, 1.12, h))
    return np.linalg.norm(q, axis=1) - r
def ell(P, c, r): r = np.asarray(r, float); q = P - np.asarray(c, float); a = np.linalg.norm(q / r, axis=1); b = np.linalg.norm(q / r ** 2, axis=1); return a * (a - 1) / np.maximum(b, 1e-6)
def bx(P, c, s, r, R=None): q = P - np.asarray(c, float); q = q if R is None else q @ R; q = np.abs(q) - (np.asarray(s, float) / 2 - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def su(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def line(P, pts, r, sq=None, k=0.0):
    d = None
    for i in range(len(pts) - 1): e = cap(P, pts[i], pts[i + 1], r[i], r[i + 1], sq=sq); d = e if d is None else (su(d, e, k) if k else np.minimum(d, e))
    return d
def creases(P, seed=0, f=1.0, st=(1, 1, 1.6)):
    q = (P + .012 * np.stack([vn(P, 18, seed + 1), vn(P, 18, seed + 2), vn(P, 18, seed + 3)], 1)) * st * f; r = lambda sc, k: np.clip(1 - 1.9 * np.abs(vn(q, sc, seed + k)), 0, 1); return .66 * r(15, 4) ** 2.0 + .30 * r(31, 6) ** 1.8
def sdf(fn, lo, hi, h):
    lo, hi = A(*lo), A(*hi); n = np.ceil((hi - lo) / h).astype(int) + 1; X = np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"); P = np.stack(X, -1).reshape(-1, 3); D = fn(P).astype(np.float32).reshape(n)
    for ax in range(3):      # closed at the edge of the grid
        ix = [slice(None)] * 3
        for e in (0, -1): ix[ax] = e; D[tuple(ix)] = np.maximum(D[tuple(ix)], h * .3)
    g = openvdb.FloatGrid(1.0); g.copyFromArray(D); V, Q = g.convertToQuads(0.0); V = V * h + lo; f = V[Q[:, 0]]; N_ = np.cross(V[Q[:, 1]] - f, V[Q[:, 2]] - f); m = f + N_ / (np.linalg.norm(N_, axis=1)[:, None] + 1e-12) * h * .4
    return V, (Q[:, ::-1] if (fn(m) < fn(f)).mean() > .5 else Q)
# ------------------------------------------------ simple shapes as arrays
def tube_(P, r, sides=10, closed=False, flat=1.0):
    P = np.asarray(P, float); m = len(P); T = nz(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else nz(np.gradient(P, axis=0)); n = np.cross(T[0], [0.3, 0.2, 0.93]); V = []; r = np.broadcast_to(r, m); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for p, t, q in zip(P, T, r): n = n - t * (n @ t); n /= np.linalg.norm(n) + 1e-12; b = np.cross(t, n); V.append(p + q * (np.outer(np.cos(a), n) + flat * np.outer(np.sin(a), b)))
    k = m if closed else m - 1; i, j = np.meshgrid(np.arange(k), np.arange(sides), indexing="ij"); x, y = i * sides + j, i * sides + (j + 1) % sides; u, w = ((i + 1) % m) * sides + (j + 1) % sides, ((i + 1) % m) * sides + j; V = np.concatenate(V); F = np.stack([x, y, u, w], -1).reshape(-1, 4)
    if not closed: V = np.concatenate([V, P[[0, -1]]]); e = np.arange(sides); q = np.roll(e, -1); z = (m - 1) * sides; F = np.concatenate([F, np.stack([q, e, e * 0 + len(V) - 2, e * 0 + len(V) - 2], 1), np.stack([z + e, z + q, e * 0 + len(V) - 1, e * 0 + len(V) - 1], 1)])
    return V, F
def lathe_(prof, n=24, R=None, o=(0, 0, 0)):
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.outer(p[:, 1], np.ones(n))], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing="ij"); x = i * n + j; y = i * n + (j + 1) % n
    return (V if R is None else V @ np.asarray(R).T) + np.asarray(o, float), np.stack([x, y, y + n, x + n], -1).reshape(-1, 4)
def box_(s, c=(0, 0, 0), R=None, b=.12):
    """box with cut edges"""
    s = np.asarray(s, float) / 2; e = min(s) * 2 * b; V, F = [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): g = A(sx, sy, sz); V += [g * (s - [0, e, e]), g * (s - [e, 0, e]), g * (s - [e, e, 0])]
    id_ = lambda x, y, z, k: ((x > 0) * 4 + (y > 0) * 2 + (z > 0)) * 3 + k
    for k in range(3):
        o = [i for i in range(3) if i != k]
        for sg in (-1, 1):
            q = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)): t = [0, 0, 0]; t[k] = sg; t[o[0]] = u; t[o[1]] = v; q.append(id_(*t, k))
            F.append(q)
        for u in (-1, 1):
            for v in (-1, 1):
                q = []
                for w, kk in ((-1, o[0]), (1, o[0]), (1, o[1]), (-1, o[1])): t = [0, 0, 0]; t[k] = w; t[o[0]] = u; t[o[1]] = v; q.append(id_(*t, kk))
                F.append(q)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1): F.append([id_(x, y, z, 0), id_(x, y, z, 1), id_(x, y, z, 2), id_(x, y, z, 2)])
    V = A(*V); G_ = []
    for f in F: p = V[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); G_.append(f if n @ p.mean(0) > 0 else f[::-1])
    return (V if R is None else V @ np.asarray(R).T) + np.asarray(c, float), np.array(G_)
def ball_(r, c=(0, 0, 0), seg=16, rings=10):
    u = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = np.linspace(0, np.pi, rings + 1); V = np.stack([np.outer(np.sin(v), np.cos(u)), np.outer(np.sin(v), np.sin(u)), np.outer(np.cos(v), np.ones(seg))], -1).reshape(-1, 3) * r; i, j = np.meshgrid(np.arange(rings), np.arange(seg), indexing="ij"); a = i * seg + j; b = i * seg + (j + 1) % seg; return V + np.asarray(c, float), np.stack([a, a + seg, b + seg, b], -1).reshape(-1, 4)
def extrude_(poly, t, R=None, o=(0, 0, 0)):
    """flat outline (x, z) with thickness t in y"""
    from mathutils.geometry import tessellate_polygon
    p = np.asarray(poly, float); n = len(p); V = np.concatenate([np.stack([p[:, 0], 0 * p[:, 0] + s * t / 2, p[:, 1]], 1) for s in (-1, 1)] * 2); T = np.array(tessellate_polygon([[Vector((x, y, 0)) for x, y in p]])); T = np.concatenate([T, T[:, 2:]], 1); ar = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); tn = np.cross(np.append(p[T[0, 1]] - p[T[0, 0]], 0), np.append(p[T[0, 2]] - p[T[0, 0]], 0))[2]; T = T if tn > 0 else T[:, [2, 1, 0, 0]]
    i = np.arange(n); j = np.roll(i, -1); side = np.stack([i, j, j + n, i + n], 1) + 2 * n; side = side if ar > 0 else side[:, ::-1]; return (V if R is None else V @ np.asarray(R).T) + np.asarray(o, float), np.concatenate([T, T[:, [2, 1, 0, 0]] + n, side])
def spl(K, n=60):
    K = np.asarray(K, float); P = np.concatenate([[2 * K[0] - K[1]], K, [2 * K[-1] - K[-2]]]); t = np.linspace(0, len(K) - 1 - 1e-9, n); i = t.astype(int); u = (t - i)[:, None]; a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]; return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
# ------------------------------------------------ one object out of many pieces
class Acc:
    def __init__(s): s.V, s.C, s.F, s.raw, s.m, s.n = [], [], [], [], [], 0
    def add(s, VF, col, mat, smooth=True, raw=False):
        V, F = VF; V = np.asarray(V, float); F = np.asarray(F, int); c = col(V) if callable(col) else col; c = np.broadcast_to(np.asarray(c, np.float32), V.shape); s.V.append(V); s.C.append(c); s.F.append((F + s.n, mat, smooth)); s.raw.append(np.full(len(V), raw)); s.n += len(V); return s
    def fur(s, VF, n, ln, w, col, seed=0, droop=.25, mat="p fur", keep=None, mess=.45, comb=None):
        """blades of hair, one triangle each, on the faces of a mesh"""
        V, F = VF; r = np.random.default_rng(seed); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N_ = np.cross(b - a, c - a); ar = np.linalg.norm(N_, axis=1)
        if keep is not None: ar = ar * keep((a + c) / 2)
        i = r.choice(len(F), n, p=ar / ar.sum()); u = r.random((n, 2)); p = a[i] + (b[i] - a[i]) * u[:, :1] + (V[F[i, -1]] - a[i]) * u[:, 1:]; d = nz(N_[i]) + r.normal(0, mess, (n, 3)) + [0, 0, -droop]
        if comb is not None: d = d + comb(p)
        d = nz(d); t = nz(np.cross(d, r.normal(size=(n, 3)))); l = ln * r.uniform(.6, 1.3, n)[:, None]; p = p - d * l * .15; X = np.stack([p - t * w, p + t * w, p + d * l], 1).reshape(-1, 3); k = np.arange(n) * 3; cc = col(p) if callable(col) else np.broadcast_to(np.asarray(col, float), (n, 3)); cc = cc * r.uniform(.8, 1.2, n)[:, None]
        return s.add((X, np.stack([k, k + 1, k + 2, k + 2], 1)), np.repeat(cc, 3, 0), mat, True, True)
    def place(s, R=None, t=(0, 0, 0), k=1.0): s.V = [((v * k) if R is None else (v * k) @ np.asarray(R).T) + np.asarray(t, float) for v in s.V]; return s
    def join(s, q, R=None, t=(0, 0, 0), k=1.0):
        for v, c, (f, m, sm), r in zip(q.V, q.C, q.F, q.raw): v = v * k; s.V.append((v if R is None else v @ np.asarray(R).T) + np.asarray(t, float)); s.C.append(c); s.F.append((f + s.n, m, sm)); s.raw.append(r)
        s.n += q.n; return s
    def obj(s, name, c, sc=SC, rays=18, reach=None):
        V = np.concatenate(s.V); C = np.concatenate(s.C); raw = np.concatenate(s.raw); F = np.concatenate([f for f, _, _ in s.F]); ml = []; mi = []; sm = []
        for f, m, k in s.F:
            if m not in ml: ml.append(m)
            mi.append(np.full(len(f), ml.index(m))); sm.append(np.full(len(f), k))
        mi, sm = np.concatenate(mi), np.concatenate(sm); tri = F[:, 2] == F[:, 3]; rf = raw[F[:, 0]]
        # normals, bent edges, and how much sky each point sees (baked, no node for it)
        fn_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N_ = np.zeros_like(V); [np.add.at(N_, F[:, k], fn_) for k in range(4)]; N_ = nz(N_); E = np.concatenate([F[~rf][:, [k, (k + 1) % 4]] for k in range(4)]); E = E[E[:, 0] != E[:, 1]]; dl = V[E[:, 1]] - V[E[:, 0]]; cv = -np.einsum("ij,ij->i", nz(dl), N_[E[:, 0]]); cn = np.maximum(np.bincount(E[:, 0], minlength=len(V)), 1); edge = np.clip(np.bincount(E[:, 0], cv, len(V)) / cn, 0, 1)
        keep = np.ones(len(V)); [keep.__setitem__(np.unique(f), 0.0) for f, m_, k in s.F if m_ == "p paint" and (not k or len(f) < 190)]; edge = edge * keep      # few faces: every corner would count as worn
        ao = np.ones(len(V)); w = np.flatnonzero(~raw); size = np.ptp(V, axis=0).max(); reach = reach or size * .35
        if rays and len(w):
            t = BVHTree.FromPolygons(V.tolist(), [list(f[:3]) if q else list(f) for f, q in zip(F[~rf].tolist(), tri[~rf])]); r = np.random.default_rng(1); D = nz(r.normal(size=(rays, 3))); acc = np.zeros(len(w))
            for d in D:
                dd = nz(N_[w] + d * .98); hit = [t.ray_cast(Vector(p), Vector(q), reach)[3] for p, q in zip((V[w] + N_[w] * size * .004).tolist(), dd.tolist())]; acc += np.array([1.0 if h is None else (h / reach) ** .7 for h in hit])
            ao[w] = acc / rays
        me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", (V * sc).astype(np.float32).ravel()); n = np.where(tri, 3, 4); st = np.concatenate([[0], np.cumsum(n)[:-1]]); lp = F[np.stack([np.ones(len(F), bool)] * 3 + [~tri], 1)]; me.loops.add(len(lp)); me.loops.foreach_set("vertex_index", lp.astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", st.astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", sm); me.polygons.foreach_set("material_index", mi.astype(np.int32))
        for m in ml: me.materials.append(mats()[m])
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).astype(np.float32).ravel()); me.attributes.new("ao", "FLOAT", "POINT").data.foreach_set("value", ao.astype(np.float32)); me.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", edge.astype(np.float32)); me.update(); o = bpy.data.objects.new(name, me); c.objects.link(o); return o
# ------------------------------------------------ materials: colour, shade and worn edges come from the mesh
_M = {}
def mats():
    if _M: return _M
    def mk(name, rough, bump, f, spec=.4, metal=0.0, coat=0.0, sheen=0.0, wear=None, dark=.30, grain=(1, 1, 1), var=.35, detail=4):
        n = N(name); at = lambda k, o="Fac": n("Attribute", dict(attribute_name=k)).outputs[o]; ob = n("TexCoord").outputs["Object"]; k = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=grain), Scale=f, Detail=detail, Roughness=.62).outputs[0]
        v = n.math("MULTIPLY", n.ramp(at("ao"), [(.25, dark), (.95, 1.0)]), n.math("ADD", 1 - var / 2, n.math("MULTIPLY", k, var))); c = n("VectorMath", dict(operation="SCALE"), i0=at("col", "Color"), Scale=v).outputs[0]
        if wear: c = n("Mix", dict(data_type="RGBA"), Factor=n.math("MULTIPLY", n.ramp(n.math("ADD", at("edge"), n.math("MULTIPLY", k, .28)), [(wear[1], 0.0), (wear[1] + .10, 1.0)]), wear[2]), A=c, B=wear[0]).outputs["Result"]
        _M[name] = n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=n.math("ADD", rough - .08, n.math("MULTIPLY", k, .16)), Metallic=metal, Specular_IOR_Level=spec, Coat_Weight=coat, Coat_Roughness=.12, Sheen_Weight=sheen, Normal=n("Bump", None, Height=k, Strength=bump, Distance=.0006).outputs[0]))
    mk("p cloth", .92, .45, 520, .2, sheen=.25, var=.30); mk("p fur", .95, .3, 700, .15, sheen=.3, dark=.5, var=.2, detail=2); mk("p wool", .95, .9, 760, .15, sheen=.2, var=.5, detail=2); mk("p skin", .50, .1, 200, .4, var=.12, dark=.55); mk("p leather", .46, .4, 330, .45, wear=((.26, .14, .07), .36, .6), var=.45)
    mk("p wood", .56, .4, 60, .4, coat=.08, grain=(1, 1, 9), wear=((.55, .34, .16), .34, .5), var=.8); mk("p metal", .30, .15, 130, .5, metal=.95, var=.4, dark=.35); mk("p paint", .30, .10, 210, .5, coat=.5, wear=((.42, .25, .11), .40, .85), var=.16, dark=.38); mk("p paper", .75, .15, 90, .3, var=.12)
    return _M
def bake(o, path, fr, val):
    """many keys at once, straight lines between them"""
    val = np.asarray(val, float); o.keyframe_insert(path, frame=float(fr[0])); bags = o.animation_data.action.layers[0].strips[0].channelbags; fc = sorted([f for b in bags for f in b.fcurves if f.data_path == path], key=lambda f: f.array_index)
    for k, f in enumerate(fc): n = len(fr); f.keyframe_points.add(n - len(f.keyframe_points)); f.keyframe_points.foreach_set("co", np.stack([fr, val[:, k]], 1).astype(np.float32).ravel()); f.keyframe_points.foreach_set("interpolation", np.full(n, 1, np.int32)); f.extrapolation = "CONSTANT"; f.update()
def quats(R):
    out = []; last = None
    for r in R:
        q = Matrix(r.tolist()).to_quaternion()
        if last and last.dot(q) < 0: q.negate()
        last = q.copy(); out.append(q[:])
    return np.array(out)
