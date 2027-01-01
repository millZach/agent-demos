"""tw30_lib.py: shared tools for truck, jump and wood: noise, tubes, grids, meshes from numpy, node helpers."""
import bpy, math, os, numpy as np
from mathutils import Matrix, Vector
D = "/root/collie/dl/tw30/"; PH = "/root/collie/dl/ph/"
def sm(x, a=0., b=1.): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def mix(a, b, w): w = np.asarray(w)[..., None]; return np.asarray(a) * (1 - w) + np.asarray(b) * w
# ---------------------------------------------------------------- gradient noise
_G = np.random.default_rng(5).normal(size=(256, 3)); _G /= np.linalg.norm(_G, axis=1)[:, None]; _P = np.random.default_rng(6).permutation(256); _P = np.concatenate([_P, _P, _P])
def perlin(p, seed=0):
    p = np.asarray(p, float) + np.array([seed * 17.13 % 97, seed * 7.77 % 89, seed * 3.31 % 83]); i = np.floor(p).astype(int); f = p - i; i &= 255; u = f * f * f * (f * (f * 6 - 15) + 10); o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _P[_P[_P[i[:, 0] + dx] + i[:, 1] + dy] + i[:, 2] + dz]; g = _G[h]; w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2]); o = o + w * (g[:, 0] * (f[:, 0] - dx) + g[:, 1] * (f[:, 1] - dy) + g[:, 2] * (f[:, 2] - dz))
    return o * 1.6
def fbm(p, seed=0, oct=4, gain=.5, lac=2.03):
    o, a, s = 0, 1., 0; p = np.asarray(p, float)
    for k in range(oct): o = o + a * perlin(p * lac ** k, seed + 11 * k); s += a * a; a *= gain
    return o / math.sqrt(s)
def ridge(p, seed=0, oct=3): o, a = 0, 1.; p = np.asarray(p, float); return sum(.55 ** k * (1 - np.abs(perlin(p * 2.07 ** k, seed + 7 * k)) * 2.2) for k in range(oct)) / 1.8
def n1(x, seed=0, oct=3): x = np.atleast_1d(np.asarray(x, float)); return fbm(np.stack([x, 0 * x + .37, 0 * x + .71], -1), seed, oct)
_T = {}
def tex(f):
    if f not in _T:
        im = bpy.data.images.load(f, check_existing=True); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); _T[f] = a.reshape(h, w, 4)[::2, ::2, 0].copy(); bpy.data.images.remove(im)
    return _T[f]
def samp(f, u, v):
    a = tex(f); h, w = a.shape; x, y = (np.asarray(u) % 1) * w, (np.asarray(v) % 1) * h; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j; i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
    return (a[j0, i0] * (1 - fx) + a[j0, i1] * fx) * (1 - fy) + (a[j1, i0] * (1 - fx) + a[j1, i1] * fx) * fy
# ---------------------------------------------------------------- mesh parts:  dict(v, f (quads and tris), uv, m (4 numbers), mat)
def quads(nx, ny, close=False):
    i = np.arange((nx if close else nx - 1) * (ny - 1)); k = nx if close else nx - 1; r, c = i // k, i % k; c1 = (c + 1) % nx; return np.stack([r * nx + c, r * nx + c1, (r + 1) * nx + c1, (r + 1) * nx + c], 1)
def part(v, f, uv=None, m=None, mat=0):
    v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int); m = np.zeros(4) if m is None else np.asarray(m, float); return dict(v=v, f=f, uv=np.zeros((len(v), 2)) if uv is None else np.asarray(uv, float), m=np.broadcast_to(m, (len(v), 4)).astype(float), mat=np.broadcast_to(mat, len(f)))
def move(p, M=None, t=(0, 0, 0)): q = dict(p); q["v"] = (p["v"] @ np.asarray(M, float).T if M is not None else p["v"]) + np.asarray(t, float); return q
def join(ps):
    ps = [p for p in ps if p is not None and len(p["v"])]; o, L = 0, []
    for p in ps: L += [(f + o, np.broadcast_to(m, len(f))) for f, m in (p["f"] if isinstance(p["f"], list) else [(p["f"], p["mat"])])]; o += len(p["v"])
    return dict(v=np.concatenate([p["v"] for p in ps]), f=L, uv=np.concatenate([p["uv"] for p in ps]), m=np.concatenate([p["m"] for p in ps]), mat=None)
def normals(v, f): n = np.zeros_like(v); a = v[f]; c = np.cross(a[:, 2] - a[:, 0], a[:, -1] - a[:, 1]) if f.shape[1] == 4 else np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); [np.add.at(n, f[:, k], c) for k in range(f.shape[1])]; return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
def mesh(name, p, mats, smooth=True, attr="tw"):
    me = bpy.data.meshes.new(name); F = p["f"] if isinstance(p["f"], list) else [(p["f"], p["mat"])]; v = (np.round(p["v"] * 65536.) / 65536.).astype(np.float32); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    lv = np.concatenate([f.ravel() for f, _ in F]).astype(np.int32); n = np.concatenate([np.full(len(f), f.shape[1]) for f, _ in F]).astype(np.int32); mi = np.concatenate([np.broadcast_to(m, len(f)) for f, m in F]).astype(np.int32)
    me.loops.add(len(lv)); me.loops.foreach_set("vertex_index", lv); me.polygons.add(len(n)); st = np.concatenate([[0], np.cumsum(n)[:-1]]).astype(np.int32); me.polygons.foreach_set("loop_start", st)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", mi); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", (np.round(p["uv"][lv] * 4096.) / 4096.).astype(np.float32).ravel()); a = me.color_attributes.new(attr, "BYTE_COLOR", "POINT"); a.data.foreach_set("color", np.clip(p["m"], 0, 1).astype(np.float32).ravel()); me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set("use_smooth", np.full(len(n), bool(smooth))); return me
def frames(P):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; a = np.array([0, 0, 1.]) if abs(T[0, 2]) < .8 else np.array([1., 0, 0]); A = [np.cross(T[0], a)]; A[0] /= np.linalg.norm(A[0])
    for i in range(1, len(P)): q = A[-1] - T[i] * (A[-1] @ T[i]); A.append(q / (np.linalg.norm(q) + 1e-12))
    A = np.array(A); return T, A, np.cross(T, A)
def tube(P, r, n=10, uvs=1., m=None, mat=0, caps=True, rough=0., seed=0, freq=30., closed=False):
    """swept tube along points P with radius r (number or per point); rough: relative unevenness"""
    P = np.asarray(P, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), k); T, A, B = frames(P); th = np.linspace(0, 2 * math.pi, n + 1); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); c, q = np.cos(th), np.sin(th)
    N_ = A[:, None] * c[None, :, None] + B[:, None] * q[None, :, None]; R = np.repeat(r[:, None], n + 1, 1)
    if rough: X = (P[:, None] + N_ * R[..., None]).reshape(-1, 3); e = fbm(X * freq, seed, 3).reshape(k, n + 1); e[:, -1] = e[:, 0]; R = R * (1 + rough * e)
    V = (P[:, None] + N_ * R[..., None]).reshape(-1, 3); uv = np.stack([np.repeat((th / (2 * math.pi) * 2 * math.pi * max(r.mean(), 1e-4))[None], k, 0).ravel(), np.repeat(s, n + 1)], -1) * uvs; mm = None if m is None else (np.repeat(np.asarray(m, float), n + 1, 0) if np.ndim(m) == 2 else m); F = quads(n + 1, k)[:, ::-1]; out = [part(V, F, uv, mm, mat)]
    if caps:
        for e, sg in ((0, 1), (k - 1, -1)):
            ring = V.reshape(k, n + 1, 3)[e, :n]; o = part(np.r_[ring, [P[e]]], np.array([[j, (j + 1) % n, n][::sg] for j in range(n)]), np.r_[np.c_[c[:n], q[:n]] * r[e], [[0, 0]]] * uvs, None if mm is None else (mm.reshape(k, n + 1, 4)[e, 0] if np.ndim(mm) == 2 else mm), mat); out.append(o)
    return join(out)
def rnd_frames(n, rng, up=None):
    """n random right-handed frames (columns x, y, z); z near `up` when given"""
    z = np.asarray(up, float) if up is not None else rng.normal(size=(n, 3)); z = z / np.linalg.norm(z, axis=1)[:, None]; x = np.cross(rng.normal(size=(n, 3)), z); x /= np.linalg.norm(x, axis=1)[:, None]; return np.stack([x, np.cross(z, x), z], 2)
def strew(tv, tf, pos, R, s, col, mat, tcol=None):
    """copies of a small shape (tv, tf) at places pos with frames R (n,3,3), sizes s, colours col (n,3 or 4)"""
    n, k = len(pos), len(tv); V = np.einsum("nij,kj->nki", R, tv) * np.asarray(s, float).reshape(-1, 1, 1 if np.ndim(s) == 1 else 3) + np.asarray(pos)[:, None]; F = (np.asarray(tf)[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, np.asarray(tf).shape[1]); c = np.c_[col, np.ones(n)] if np.shape(col)[1] == 3 else np.asarray(col); C_ = np.repeat(c[:, None], k, 1); C_ = C_ * np.r_[1, 1, 1, 0][None, None] * (1 if tcol is None else np.asarray(tcol)[None, :, None]) + C_ * np.r_[0, 0, 0, 1][None, None]; return part(V.reshape(-1, 3), F, None, C_.reshape(-1, 4), mat)
# ---------------------------------------------------------------- moss, needles, leaves
def frond(rng, k=5):
    """one shoot of feather moss, 1 long, lying along +y, arching up in z"""
    y = np.linspace(0, 1, k + 2); z = .21 * np.sin(y * 2.4) * rng.uniform(.5, 1.1); x = rng.normal(0, .08) * y * y; V, F, c = [], [], []
    w = .035
    for i in (0, 2, 4): o = len(V); j = min(i + 2, k + 1); V += [[x[i] - w * (1 - y[i]), y[i], z[i]], [x[i] + w * (1 - y[i]), y[i], z[i]], [x[j], y[j], z[j]]]; F.append([o, o + 1, o + 2]); c += [.6, .6, .8]
    for i in range(k):
        L = .42 * math.sin(math.pi * (.18 + .75 * (i + .5) / k)) * rng.uniform(.75, 1.2); y0 = y[i] + .06
        for sg in (-1, 1): o = len(V); d = rng.uniform(-.10, .02); z0 = np.interp(y0, y, z); V += [[x[i], y0 - .045, z0], [x[i], y0 + .045, z0], [x[i] + sg * L, y0 + L * .75, z0 + d]]; F.append([o, o + 1, o + 2] if sg < 0 else [o + 1, o, o + 2]); c += [.75, .75, rng.uniform(1.0, 1.45)]
    return np.array(V), np.array(F), np.array(c)
def tuft(rng, k=9):
    """star of small upright moss leaves, 1 high"""
    V, F, c = [], [], []
    for i in range(k): a = rng.uniform(0, 6.28); t = rng.uniform(.15, .8); h = rng.uniform(.45, 1.0); o = len(V); d = np.array([math.cos(a), math.sin(a)]); q = np.array([-d[1], d[0]]) * .09; b = d * .04; e = d * t * .7; V += [[*(b - q), .0], [*(b + q), .0], [*e, h]]; F.append([o, o + 1, o + 2]); c += [.5, .5, rng.uniform(1.0, 1.5)]
    return np.array(V), np.array(F), np.array(c)
MOSS = np.array([(.064, .082, .016), (.100, .114, .027), (.043, .059, .014), (.130, .130, .041), (.072, .055, .022)])
def moss(P, N, w, n, rng, size=(.014, .034), mat=1, kind=None, tone=1.0):
    """moss shoots on points P (normals N, weights w)"""
    out = []; w = np.clip(w, 0, None)
    if w.sum() <= 0: return None
    w = w * (.12 + sm(perlin(P * 4.3, 79) + .5 * perlin(P * 13, 80), -.45, .5)); pick = rng.choice(len(P), n, p=w / w.sum()); f = 1.2 * perlin(P[pick] * 2.6, 77) + .6 * perlin(P[pick] * 8, 78)
    for k in range(8):
        i = pick[k::8]; g = f[k::8]; up = N[i] + rng.normal(0, .25, (len(i), 3)); up /= np.linalg.norm(up, axis=1)[:, None]; dn = np.array([0, 0, -1.]) * .6 + rng.normal(0, .8, (len(i), 3)); y = dn - up * (dn * up).sum(1)[:, None]; y /= np.linalg.norm(y, axis=1)[:, None]; x = np.cross(y, up); R = np.stack([x, y, up], 2)
        s = (size[0] + (size[1] - size[0]) * rng.random(len(i)) ** 1.6) * (1 + .55 * g).clip(.45, 1.9); fr = k < 6 if kind is None else kind; tv, tf, tc = frond(rng) if fr else tuft(rng); c = MOSS[np.clip((g * 1.6 + 1.2 + rng.normal(0, .5, len(i))), 0, 3.99).astype(int)] * rng.uniform(.65, 1.25, (len(i), 1)); c[rng.random(len(i)) < .035] = MOSS[4]; c = c * tone
        out.append(strew(tv, tf, P[i] + rng.normal(0, .003, (len(i), 3)) + up * .001, R, s * (1 if fr else .8), c, mat, tc))
    return join(out)
def needles(P, N, n, rng, mat=2, L=(.012, .024), w=None):
    i = rng.choice(len(P), n, p=None if w is None else w / w.sum()); up = N[i]; R = rnd_frames(n, rng, up + rng.normal(0, .12, (n, 3))); tv = np.array([[-.030, -.5, 0], [.030, -.5, 0], [.025, .1, .05], [-.025, .1, .05], [0, .5, .0]]); tf = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4]]); c = np.array([(.075, .040, .017), (.110, .062, .024), (.045, .026, .013), (.045, .050, .015)])[rng.integers(0, 4, n)] * rng.uniform(.7, 1.2, (n, 1)); return strew(tv, tf, P[i] + up * .004, R, rng.uniform(*L, n), c, mat)
def leaf_old(rng, k=15):
    """one fallen leaf, about 1 long: outline with teeth, folded along the rib and curled"""
    a = np.linspace(0, 2 * math.pi, k, endpoint=False); big = rng.random() < .45; r = (.40 + .13 * np.cos(5 * a) + .05 * np.cos(10 * a + .5)) if big else (.44 + .03 * np.cos(9 * a)) * (1 - .38 * np.abs(np.sin(a))); x, y = r * np.sin(a) * (1.05 if big else .82), r * np.cos(a); q = rng.uniform(.2, .9); zf = lambda x, y: q * .35 * np.abs(x) + rng.normal(0, .012, np.shape(x)) + .30 * q * (y * y) - .1 * q * x * y; V = [np.stack([x * t, y * t, zf(x * t, y * t)], -1) for t in (1., .6)]; V = np.r_[V[0], V[1], [[0, 0, 0]]]
    F = [[j, (j + 1) % k, k + (j + 1) % k] for j in range(k)] + [[j, k + (j + 1) % k, k + j] for j in range(k)] + [[k + j, k + (j + 1) % k, 2 * k] for j in range(k)]; F = np.array(F)[:, ::-1]; o = len(V); V = np.r_[V, [[-.012, -.36, zf(0, -.36)], [.012, -.36, zf(0, -.36)], [.0, -.85, .10 * q]]]; return V, np.r_[F, [[o, o + 1, o + 2]]], np.r_[np.full(k, .75), np.full(k, 1.), [1.15, .7, .7, .7]]
def leaf(rng, k=44):
    """one fallen leaf, about 1 long: alder or cottonwood (egg-shaped, fine teeth) or vine maple (lobes), folded along the rib, curled, with stalk"""
    a = np.linspace(-math.pi, math.pi, k, endpoint=False); t = np.abs(a) / math.pi          # 0 = tip, 1 = stalk
    if rng.random() < .22: lob = max; r = .20 + .34 * np.max([h * np.exp(-((np.abs(a) - c) / w) ** 2) for c, w, h in ((0, .30, 1.), (.78, .27, .92), (1.55, .26, .74), (2.2, .25, .45))], 0); r = r * (1 + .06 * np.sign(np.sin(a * 21)))
    else: wd = rng.uniform(.26, .36); y_ = np.cos(a) * .5; x_ = wd * np.sin(a) * (1 - .30 * np.cos(a)) * (1 - .25 * np.exp(-(a / .35) ** 2)); r = np.hypot(x_, y_) * (1 + .025 * np.sign(np.sin(a * 19 + 1))); a = np.arctan2(x_, y_)
    x, y = r * np.sin(a), r * np.cos(a); x *= rng.uniform(.88, 1.06); q, tw_, cu = rng.uniform(.25, 1.05), rng.normal(0, .42), rng.uniform(-.1, .85); w = rng.normal(0, 1, 4); zf = lambda x, y: q * .45 * np.abs(x) + cu * y * y + tw_ * x * y + .03 * np.sin(7 * x + 5 * y + w[0]) + .025 * np.sin(11 * y - 6 * x + w[1]) + .20 * np.clip(np.hypot(x, y) - .32, 0, 1) * (w[2] + np.sin(3 * np.arctan2(x, y) + w[3])) * .6
    V = np.concatenate([np.stack([x * s, y * s, zf(x * s, y * s)], -1) for s in (1., .72, .38)] + [[[0, 0, 0.]]]); F = [[r_ * k + j, r_ * k + (j + 1) % k, (r_ + 1) * k + (j + 1) % k] for r_ in range(2) for j in range(k)] + [[r_ * k + j, (r_ + 1) * k + (j + 1) % k, (r_ + 1) * k + j] for r_ in range(2) for j in range(k)] + [[2 * k + j, 2 * k + (j + 1) % k, 3 * k] for j in range(k)]; F = np.array(F)[:, ::-1]; o = len(V); V = np.r_[V, [[-.014, -.44, zf(0., -.44)], [.014, -.44, zf(0., -.44)], [.05 * w[2], -.86, .12 * q]]]; e = 1 - .35 * (rng.random(k) < .35); return V, np.r_[F, [[o, o + 1, o + 2]]], np.r_[.62 * e, .95 * np.ones(k), 1.08 * np.ones(k), [1.25, .75, .75, .75]]
LEAFC = np.array([(.092, .050, .020), (.062, .033, .017), (.118, .074, .024), (.042, .026, .016), (.052, .044, .019), (.074, .034, .017)])
def leaves(P, N, n, rng, size=(.035, .085), mat=2, w=None, lift=.006):
    out = []; i = rng.choice(len(P), n, p=None if w is None else w / w.sum())
    for q in range(n): tv, tf, tc = leaf(rng); up = N[i[q:q + 1]] + rng.normal(0, .16, (1, 3)); out.append(strew(tv, tf, P[i[q:q + 1]] + up * lift, rnd_frames(1, rng, up), [rng.uniform(*size)], LEAFC[rng.integers(0, 6)][None] * rng.uniform(.6, 1.15), mat, tc))
    return join(out) if out else None
# ---------------------------------------------------------------- node helpers
class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes["Principled BSDF"]; s.o = s.t.nodes["Material Output"]
    def n(s, k, **kw):
        q = s.t.nodes.new("ShaderNode" + k)
        for a, v in kw.items(): setattr(q, a, v)
        return q
    def put(s, sock, v):
        if v is None: return
        if hasattr(v, "is_output") or hasattr(v, "links") and not isinstance(v, (tuple, list)): s.t.links.new(v, sock)
        else: sock.default_value = v if not (isinstance(v, tuple) and len(v) == 3 and len(sock.default_value) == 4) else (*v, 1)
    def math(s, op, a, b=0., c=None, clamp=False): q = s.n("Math", operation=op, use_clamp=clamp); s.put(q.inputs[0], a); s.put(q.inputs[1], b); s.put(q.inputs[2], c); return q.outputs[0]
    def ramp(s, x, a, b, lo=0., hi=1., smooth=True): q = s.n("MapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR"); s.put(q.inputs["Value"], x); s.put(q.inputs["From Min"], a); s.put(q.inputs["From Max"], b); s.put(q.inputs["To Min"], lo); s.put(q.inputs["To Max"], hi); return q.outputs[0]
    def mix(s, f, a, b, blend="MIX"): q = s.n("Mix", data_type="RGBA", blend_type=blend); s.put(q.inputs[0], f); s.put(q.inputs[6], a); s.put(q.inputs[7], b); return q.outputs[2]
    def attr(s, name, geo=True): q = s.n("Attribute", attribute_name=name); return q
    def sep(s, c): q = s.n("SeparateColor"); s.put(q.inputs[0], c); return q.outputs
    def obj(s): return s.n("TexCoord").outputs["Object"]
    def uv(s, name="uv"): return s.n("UVMap", uv_map=name).outputs[0]
    def map(s, v, scale=(1, 1, 1), rot=0., loc=(0, 0, 0)): q = s.n("Mapping"); s.put(q.inputs["Vector"], v); q.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3; q.inputs["Rotation"].default_value = (0, 0, rot); q.inputs["Location"].default_value = loc; return q.outputs[0]
    def noise(s, v, scale, detail=4, rough=.55, dist=0.): q = s.n("TexNoise"); s.put(q.inputs["Vector"], v); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = rough; q.inputs["Distortion"].default_value = dist; return q.outputs[0]
    def vor(s, v, scale, feature="F1", rand=1.): q = s.n("TexVoronoi", feature=feature); s.put(q.inputs["Vector"], v); q.inputs["Scale"].default_value = scale; q.inputs["Randomness"].default_value = rand; return q
    def img(s, f, v, data=False, proj=None, ext="REPEAT"):
        q = s.n("TexImage"); q.image = bpy.data.images.load(f, check_existing=True); q.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; q.extension = ext; s.put(q.inputs["Vector"], v)
        if proj: q.projection = "BOX"; q.projection_blend = .25
        return q.outputs[0]
    def mul(s, c, t): q = s.n("VectorMath", operation="MULTIPLY"); s.put(q.inputs[0], c); s.put(q.inputs[1], t); return q.outputs[0]
    def scale(s, c, k): q = s.n("VectorMath", operation="SCALE"); s.put(q.inputs[0], c); s.put(q.inputs["Scale"], k); return q.outputs[0]
    def hsv(s, c, sat=1., val=1.): q = s.n("HueSaturation"); s.put(q.inputs["Color"], c); s.put(q.inputs["Saturation"], sat); s.put(q.inputs["Value"], val); return q.outputs[0]
    def bump(s, h, dist, strength=1., normal=None): q = s.n("Bump"); s.put(q.inputs["Height"], h); q.inputs["Distance"].default_value = dist; s.put(q.inputs["Strength"], strength); s.put(q.inputs["Normal"], normal); return q.outputs[0]
    def rnd(s): return s.n("ObjectInfo").outputs["Random"]
    def set(s, **kw):
        N = dict(color="Base Color", rough="Roughness", metal="Metallic", spec="Specular IOR Level", normal="Normal", coat="Coat Weight", coatr="Coat Roughness", coatn="Coat Normal", trans="Transmission Weight", ior="IOR", alpha="Alpha", sub="Subsurface Weight", sheen="Sheen Weight", emit="Emission Strength", emitc="Emission Color")
        for k, v in kw.items(): s.put(s.b.inputs[N[k]], v)
        return s.m
