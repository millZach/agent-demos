"""Hold Still, the built things for the moving film.
    import things
    things.film(t)                # every picture: loads once, shows and moves what is there at film second t, hides the rest (or one by one: things.slab(t), things.cabin(t) ...)
    things.WHERE                  # where the things stand (x, y in metres)
    things.saw_at(t), things.wagon_at(t), things.car_at(t)      # 4x4 matrices for whoever holds, pulls, drives or sits: handles, hitch, seats are in things.SPOTS (in the thing's own metres)
    things.weather(snow=0..1, wet=0..1)                         # white on what faces up, or wet; for everything at once
Every thing has its own collection trunk_thing_<name>. Moving parts carry a `velocity`, so blur needs no keys."""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film as FM, ground
from trunk import N
SHARE = "/root/work/holdstill/share/"; TAU = 2 * math.pi; G = lambda x, y: np.asarray(ground.height(x, y), float); DT = 1 / 120.
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
pol = lambda az, r: tuple(float(v) for v in FM.polar(az, r))
# compass and distance of the places
WHERE = dict(basin=pol(279., 6.1), shelter=(0., 10.2), cabin=(-3.5, 6.05), pile=(-6.65, 6.3), saw=pol(346., 10.0), car=(6.40, .2))
CABIN_AZ, SHELTER_DOOR = 352., 212.                        # compass the cabin's gable looks to; compass the shelter's door looks to


# --- small mesh kit --------------------------------------------------------------------------------
class Kit:
    """collects parts, each with grain coordinates (x along the grain), one random number and the height above the ground"""
    def __init__(s): s.V, s.F, s.M, s.S, s.L, s.R, s.H, s.W, s.n = [], [], [], [], [], [], [], [], 0

    def add(s, V, F, mat, L=None, rnd=0., smooth=False, hgt=9., vel=None):
        V = np.asarray(V, np.float32).reshape(-1, 3); n = len(V); s.V.append(V); s.L.append(np.asarray(V if L is None else L, np.float32).reshape(-1, 3)); s.R.append(np.broadcast_to(np.asarray(rnd, np.float32), (n,)).copy()); s.H.append(np.broadcast_to(np.asarray(hgt, np.float32), (n,)).copy())
        s.W.append(np.zeros((n, 3), np.float32) if vel is None else np.broadcast_to(np.asarray(vel, np.float32), (n, 3)).copy())
        for f in F if isinstance(F, list) else [F]: s.F.append(np.asarray(f, np.int32) + s.n); s.M.append(np.full(len(f), mat, np.int32)); s.S.append(np.full(len(f), not smooth, bool))
        s.n += n

    def boards(s, A, B, S, W, T, mat, rnd=None, bev=.004, mid=0, point=0., bow=0., seed=1, hgt=None, vel=None, end=1.):
        """many boards from A to B, wide along S, with broken edges. point: length of a pointed end at B; end: width of the B end against the A end"""
        A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float)); n = len(A)
        if not n: return
        g = np.random.default_rng(seed); S = np.broadcast_to(np.asarray(S, float), (n, 3)); W = np.broadcast_to(np.asarray(W, float), (n,)); T = np.broadcast_to(np.asarray(T, float), (n,)); rnd = g.random(n) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (n,)); D = B - A; Ln = np.linalg.norm(D, axis=1); D = D / Ln[:, None]
        S = S - D * (S * D).sum(1)[:, None]; S = S / np.linalg.norm(S, axis=1)[:, None]; U = np.cross(D, S); b = np.minimum(bev, np.minimum(W, T) * .3)
        st = [0., None] + [(k + 1) / (mid + 1) for k in range(mid)] + [None, 1.]; m = len(st); X = np.zeros((n, m)); sw = np.ones((n, m, 1)); sh = np.zeros((n, m, 1))
        for i, q in enumerate(st): X[:, i] = q * Ln if q is not None else (b if i == 1 else Ln - np.maximum(b, point))
        sh[:, 0, 0] = sh[:, -1, 0] = b * .8; taper = 1 + (end - 1) * (X / Ln[:, None])[..., None]
        yy = np.stack([W / 2 - b, W / 2, W / 2, W / 2 - b, -W / 2 + b, -W / 2, -W / 2, -W / 2 + b], 1); zz = np.stack([-T / 2, -T / 2 + b, T / 2 - b, T / 2, T / 2, T / 2 - b, -T / 2 + b, -T / 2], 1)
        Y = np.repeat(yy[:, None], m, 1) * taper; Z = np.repeat(zz[:, None], m, 1); Y -= np.sign(Y) * sh; Z -= np.sign(Z) * sh
        if point: Y[:, -1] *= .12
        if np.any(bow): Z = Z + (np.broadcast_to(np.asarray(bow, float), (n,))[:, None] * 4 * (X / Ln[:, None]) * (1 - X / Ln[:, None]))[..., None]
        P = A[:, None, None] + X[..., None, None] * D[:, None, None] + Y[..., None] * S[:, None, None] + Z[..., None] * U[:, None, None]; L = np.stack([np.repeat(X[..., None], 8, 2) + rnd[:, None, None] * 37., Y + rnd[:, None, None] * 11., Z + rnd[:, None, None] * 5.], -1)
        a = np.arange(8); c = (a + 1) % 8; q = np.concatenate([np.stack([i * 8 + a, i * 8 + c, i * 8 + 8 + c, i * 8 + 8 + a], 1) for i in range(m - 1)]); e = np.array([[0, 7, 6, 5], [0, 5, 4, 3], [0, 3, 2, 1]]); e2 = np.array([[0, 1, 2, 3], [0, 3, 4, 5], [0, 5, 6, 7]]) + (m - 1) * 8; f = np.concatenate([q, e, e2]); k = m * 8
        F = (f[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, 4); h = 9. if hgt is None else (P[..., 2] - np.broadcast_to(np.asarray(hgt, float), (n,))[:, None, None]).ravel()
        s.add(P, F, mat, L, np.repeat(rnd, k), hgt=h, vel=None if vel is None else np.repeat(np.broadcast_to(np.asarray(vel, float), (n, 3)), k, 0))

    def tube(s, P, R, sides, mat, rnd=0., cap=True, smooth=True, squash=1., up=(0, 0, 1), rough=0., hgt=None, seed=3):
        """round thing along points P with radii R. squash: height against width; rough: uneven surface in metres"""
        P = np.asarray(P, float); m = len(P); R = np.broadcast_to(np.asarray(R, float), (m,)); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; u = np.broadcast_to(np.asarray(up, float), (m, 3)); a = np.cross(D, u); q = np.linalg.norm(a, axis=1) < .05; a[q] = np.cross(D[q], (1., 0, 0)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, D); w = np.arange(sides) / sides * TAU
        r = R[:, None] * np.ones((m, sides)); x = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if rough: g = np.random.default_rng(seed); k = fbm(np.repeat(x[:, None], sides, 1) * 1.1 + g.random() * 50, np.cos(w)[None] * 1.7 + np.sin(w)[None] * .6 + 9, seed) + .6 * fbm(np.repeat(x[:, None], sides, 1) * .5, np.sin(w)[None] * 4.3 + np.cos(w)[None] * 3 + 30, seed + 1); r = r + k * rough
        V = P[:, None] + (r * np.cos(w))[..., None] * a[:, None] + (r * np.sin(w) * squash)[..., None] * b[:, None]; L = np.stack([np.repeat(x[:, None], sides, 1) + rnd * 37, r * np.cos(w) + rnd * 11, r * np.sin(w)], -1)
        i = np.arange(sides); j = (i + 1) % sides; F = [np.concatenate([np.stack([k * sides + i, k * sides + j, k * sides + sides + j, k * sides + sides + i], 1) for k in range(m - 1)])]; h = 9. if hgt is None else V[..., 2].ravel() - hgt
        s.add(V, F, mat, L, rnd, smooth, h)
        if cap:
            for k, o in ((0, -1), (m - 1, 1)): C = np.vstack([V[k], P[k][None] + 0]); f = np.stack([np.full(sides, sides), i, j] if o > 0 else [np.full(sides, sides), j, i], 1); s.add(C, f, mat, np.vstack([L[k] * [0, 1, 1] + [L[k][0, 0] * .1, 0, 0], [[L[k][0, 0] * .1, rnd * 11, 0]]]), rnd, False, 9. if hgt is None else C[:, 2] - hgt)

    def sheet(s, P, mat, th=0., rnd=0., smooth=True, L=None, hgt=None):
        """a x b points; th > 0 gives it a back and edges"""
        P = np.asarray(P, float); a, b = P.shape[:2]; i = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)[None]).ravel(); f = np.stack([i, i + 1, i + b + 1, i + b], 1); du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); no = np.cross(dv, du); no /= np.linalg.norm(no, axis=-1)[..., None] + 1e-12
        if L is None: L = np.stack([np.cumsum(np.linalg.norm(du, axis=-1), 0) + rnd * 37, np.cumsum(np.linalg.norm(dv, axis=-1), 1) + rnd * 11, P[..., 0] * 0 + rnd], -1)
        if np.ndim(th) == 0 and not th: s.add(P, f[:, ::-1], mat, L, rnd, smooth, 9. if hgt is None else P[..., 2].ravel() - hgt); return
        th = np.broadcast_to(np.asarray(th, float), (a, b))[..., None]; Q = P - no * th; n = a * b; V = np.concatenate([P.reshape(-1, 3), Q.reshape(-1, 3)]); LL = np.concatenate([L.reshape(-1, 3), L.reshape(-1, 3) + [0, 0, .02]]); r = np.arange(n).reshape(a, b); e = np.concatenate([r[0, :], r[1:, -1], r[-1, -2::-1], r[-2:0:-1, 0]]); e2 = np.roll(e, -1)
        h = 9. if hgt is None else V[:, 2] - hgt; s.add(V, [f[:, ::-1], f + n], mat, LL, rnd, smooth, h); k = len(e); s.add(np.concatenate([V[e], V[e + n]]), np.stack([np.arange(k), (np.arange(k) + 1) % k, (np.arange(k) + 1) % k + k, np.arange(k) + k], 1), mat, np.concatenate([LL[e], LL[e + n]]), rnd, False, 9. if hgt is None else np.concatenate([h[e], h[e + n]]))

    def mesh(s, name, mats):
        old = bpy.data.objects.get("trunk_thing_" + name); me = old.data if old else bpy.data.meshes.new("trunk_thing_" + name); me.clear_geometry()
        if old is None:
            old = bpy.data.objects.new("trunk_thing_" + name, me)
            for m in mats: me.materials.append(m)
        if s.n:
            V = np.concatenate(s.V); idx = np.concatenate([f.ravel() for f in s.F]); sz = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in s.F]); me.vertices.add(s.n); me.loops.add(len(idx)); me.polygons.add(len(sz)); me.vertices.foreach_set("co", V.ravel()); me.loops.foreach_set("vertex_index", idx); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sz)[:-1]]).astype(np.int32))
            me.polygons.foreach_set("material_index", np.concatenate(s.M)); me.update(calc_edges=True); a = me.attributes.get("sharp_face") or me.attributes.new("sharp_face", "BOOLEAN", "FACE"); a.data.foreach_set("value", np.concatenate(s.S))
            for k, ty, fi, v in (("loc", "FLOAT_VECTOR", "vector", s.L), ("rnd", "FLOAT", "value", s.R), ("hgt", "FLOAT", "value", s.H), ("velocity", "FLOAT_VECTOR", "vector", s.W)):
                v = np.concatenate(v)
                if k == "velocity" and not v.any(): continue
                a = me.attributes.new(k, ty, "POINT"); a.data.foreach_set(fi, v.ravel())
        return old


def coll(name):
    n = "trunk_thing_" + name; c = bpy.data.collections.get(n)
    if c is None: c = bpy.data.collections.new(n)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


KEY = {}


def show(name, key, make):
    """make() -> list of objects; only runs when key has changed. key None = not there"""
    c = coll(name); hid = key is None
    if c.hide_render != hid: c.hide_render = c.hide_viewport = hid
    if hid or KEY.get(name) == key: return c
    for o in make():
        if o.name not in c.objects: c.objects.link(o)
    KEY[name] = key; return c


# --- noise ---------------------------------------------------------------------------------------
_T = np.random.default_rng(77).random((64, 256, 256)).astype(np.float32) * 2 - 1


def vn(x, y, seed=0):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); t = _T[seed % 64]; a = lambda p, q: t[p & 255, q & 255]
    return (a(i, j) * (1 - u) + a(i + 1, j) * u) * (1 - v) + (a(i, j + 1) * (1 - u) + a(i + 1, j + 1) * u) * v


def fbm(x, y, seed=0, n=4): return sum(vn(x * 2. ** k, y * 2. ** k, seed + 7 * k) * .5 ** k for k in range(n)) / 1.6


# --- surfaces --------------------------------------------------------------------------------------
def _end(q, col, rough, height, dist=.004, strength=.6, metal=0., spec=.4, dirt=.35, extra=None):
    """same last steps for all: dirt near the ground, wet, snow, then the shader"""
    h = q("Attribute", attribute_name="hgt").outputs["Fac"]; geo = q("NewGeometry"); pos = geo.outputs["Position"]; nz = q("SeparateXYZ", {0: geo.outputs["Normal"]}).outputs[2]; ns = q("TexNoise", {"Vector": pos, "Scale": 3.1, "Detail": 5.}).outputs[0]
    d = q.math("MULTIPLY", q("MapRange", {0: q.math("ADD", h, q.math("MULTIPLY", ns, .25)), 1: .40, 2: .08, 3: 0., 4: 1.}, clamp=True).outputs[0], dirt); dust = q.math("MULTIPLY", q("MapRange", {0: nz, 1: .55, 2: 1., 3: 0., 4: 1.}, clamp=True).outputs[0], q.math("MULTIPLY", ns, .45 * min(1., dirt * 2)))
    col = q.mix(q.math("MAXIMUM", d, dust), col, (.17, .115, .075, 1)); wet = q("Value"); wet.label = wet.name = "HS_wet"; wet.outputs[0].default_value = 0.; w = wet.outputs[0]; col = q.mix(q.math("MULTIPLY", w, .55), col, (.012, .010, .008, 1)); ro = q.mix(q.math("MULTIPLY", w, .8), rough if not isinstance(rough, float) else (rough,) * 3 + (1,), (.16, .16, .16, 1))
    sn = q("Value"); sn.label = sn.name = "HS_snow"; sn.outputs[0].default_value = 0.; e = q.math("MULTIPLY", sn.outputs[0], q("MapRange", {0: q.math("ADD", nz, q.math("MULTIPLY_ADD", ns, .5, -.25)), 1: .35, 2: .60, 3: 0., 4: 1.}, clamp=True).outputs[0]); f = q("MapRange", {0: q.math("ADD", e, q.math("MULTIPLY_ADD", q("TexNoise", {"Vector": pos, "Scale": 40., "Detail": 4.}).outputs[0], .5, -.25)), 1: .3, 2: .7, 3: 0., 4: 1.}, clamp=True).outputs[0]; f = q.math("MULTIPLY", f, q.math("GREATER_THAN", sn.outputs[0], .001))
    col = q.mix(f, col, (.80, .83, .88, 1)); ro = q.mix(f, ro, (.6, .6, .6, 1)); b = q("Bump", {"Height": height, "Strength": strength, "Distance": dist}).outputs[0]; me = q.math("MULTIPLY", metal, q.math("SUBTRACT", 1., f)) if metal else 0.
    p = q("BsdfPrincipled", {"Base Color": col, "Roughness": ro, "Normal": b, "Metallic": me, "Specular IOR Level": spec, **(extra or {})}); q("OutputMaterial", {0: p.outputs[0]}); return q.m


def wood(name, c1, c2, paint=None, worn=.45, rough=.78, grain=1., knots=1., dirt=.35, spread=.5):
    name = "trunk_thing_" + name; m = bpy.data.materials.get(name)
    if m: return m
    q = N(name); L = q("Attribute", attribute_name="loc").outputs["Vector"]; r = q("Attribute", attribute_name="rnd").outputs["Fac"]; mp = lambda s: q("Mapping", {"Vector": L, "Scale": s}).outputs[0]
    wob = q("TexNoise", {"Vector": mp((1.3, 3, 3)), "Scale": 1., "Detail": 2.}).outputs[1]; W = q("VectorMath", {0: L, 1: q("VectorMath", {0: wob, "Scale": .03}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    g1 = q("TexNoise", {"Vector": q("Mapping", {"Vector": W, "Scale": (1.1, 34, 34)}).outputs[0], "Scale": 1., "Detail": 5., "Roughness": .62}).outputs[0]; g2 = q("TexNoise", {"Vector": q("Mapping", {"Vector": W, "Scale": (7, 210, 210)}).outputs[0], "Scale": 1., "Detail": 3.}).outputs[0]
    k = q("MapRange", {0: g1, 1: .34, 2: .68}, clamp=True).outputs[0]; col = q.mix(k, (*c1, 1), (*c2, 1)); v = q("TexVoronoi", {"Vector": mp((1.7, 5.5, 5.5)), "Scale": 1.}).outputs["Distance"]; kn = q.math("MULTIPLY", q("MapRange", {0: v, 1: .13, 2: .06}, clamp=True).outputs[0], .75 * knots); col = q.mix(kn, col, (.035, .018, .010, 1))
    big = q("TexNoise", {"Vector": mp((.8, 2.5, 2.5)), "Scale": 1., "Detail": 3.}).outputs[0]; val = q.math("MULTIPLY", q.math("MULTIPLY_ADD", r, spread, 1. - spread / 2), q.math("MULTIPLY", q.math("MULTIPLY_ADD", g2, .7, .65), q.math("MULTIPLY_ADD", big, .8, .6))); col = q("VectorMath", {0: col, "Scale": val}, operation="SCALE").outputs[0]
    if paint: f = q("MapRange", {0: q.math("ADD", q.math("MULTIPLY", g1, .55), q.math("MULTIPLY_ADD", q("TexNoise", {"Vector": mp((2.2, 9, 9)), "Scale": 1., "Detail": 6., "Roughness": .7}).outputs[0], .55, q.math("MULTIPLY", r, .12))), 1: worn, 2: worn + .10}, clamp=True).outputs[0]; pc = q("VectorMath", {0: (*paint, 1)[:3], "Scale": q.math("MULTIPLY_ADD", g2, .22, .88)}, operation="SCALE").outputs[0]; col = q.mix(f, col, pc)
    return _end(q, col, rough, q.math("ADD", q.math("MULTIPLY", g1, 1.), q.math("MULTIPLY", g2, .5)), .006 * grain, .7, dirt=dirt)


def bark(name="cedar_bark", c1=(.105, .060, .036), c2=(.255, .160, .100), dirt=.35):
    name = "trunk_thing_" + name; m = bpy.data.materials.get(name)
    if m: return m
    q = N(name); L = q("Attribute", attribute_name="loc").outputs["Vector"]; r = q("Attribute", attribute_name="rnd").outputs["Fac"]; w = q("VectorMath", {0: L, 1: q("VectorMath", {0: q("TexNoise", {"Vector": L, "Scale": 4., "Detail": 3.}).outputs[1], "Scale": .07}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    a = q("TexNoise", {"Vector": q("Mapping", {"Vector": w, "Scale": (2.4, 28, 28)}).outputs[0], "Scale": 1., "Detail": 6., "Roughness": .65}).outputs[0]; b = q("TexNoise", {"Vector": q("Mapping", {"Vector": w, "Scale": (10, 170, 170)}).outputs[0], "Scale": 1., "Detail": 3.}).outputs[0]; k = q("MapRange", {0: a, 1: .36, 2: .66}, clamp=True).outputs[0]
    col = q.mix(k, (*c1, 1), (*c2, 1)); col = q.mix(q.math("MULTIPLY", q("MapRange", {0: q("TexNoise", {"Vector": L, "Scale": 2.2, "Detail": 4.}).outputs[0], 1: .5, 2: .7}, clamp=True).outputs[0], .5), col, (.20, .175, .15, 1)); col = q("VectorMath", {0: col, "Scale": q.math("MULTIPLY", q.math("MULTIPLY_ADD", r, .6, .7), q.math("MULTIPLY_ADD", b, .8, .6))}, operation="SCALE").outputs[0]
    return _end(q, col, .9, q.math("ADD", a, q.math("MULTIPLY", b, .35)), .022, .9, spec=.2, dirt=dirt)


def granite():
    m = bpy.data.materials.get("trunk_thing_granite")
    if m: return m
    q = N("trunk_thing_granite"); P = q("Attribute", attribute_name="loc").outputs["Vector"]; hole = q("Attribute", attribute_name="rnd").outputs["Fac"]; no = lambda s, d=4., k=0: q("TexNoise", {"Vector": P, "Scale": s, "Detail": d}).outputs[k]
    sp = q("TexVoronoi", {"Vector": P, "Scale": 430.}); c = q("SeparateColor", {0: sp.outputs["Color"]}).outputs[0]; col = q.mix(q("MapRange", {0: c, 1: .15, 2: .8}, clamp=True).outputs[0], (.185, .178, .168, 1), (.37, .355, .335, 1)); s2 = q("SeparateColor", {0: q("TexVoronoi", {"Vector": P, "Scale": 250.}).outputs["Color"]}).outputs[1]; col = q.mix(q("MapRange", {0: s2, 1: .80, 2: .92, 3: 0., 4: .8}, clamp=True).outputs[0], col, (.040, .037, .035, 1))
    st = q("MapRange", {0: no(1.6, 6.), 1: .42, 2: .68}, clamp=True).outputs[0]; col = q.mix(q.math("MULTIPLY", st, .55), col, (.13, .115, .10, 1)); li = q("MapRange", {0: q.math("ADD", no(5.5, 7.), q.math("MULTIPLY", hole, -.6)), 1: .59, 2: .63}, clamp=True).outputs[0]; col = q.mix(q.math("MULTIPLY", li, .55), col, (.115, .125, .085, 1)); l2 = q("MapRange", {0: q.math("ADD", no(8.7, 7.), q.math("MULTIPLY", hole, -.6)), 1: .655, 2: .68}, clamp=True).outputs[0]; col = q.mix(q.math("MULTIPLY", l2, .8), col, (.022, .022, .020, 1))
    col = q("VectorMath", {0: col, 1: (.70, .655, .60)}, operation="MULTIPLY").outputs[0]; w1 = q("MapRange", {0: q.math("ADD", no(.9, 5.), q.math("MULTIPLY", hole, -.5)), 1: .44, 2: .62}, clamp=True).outputs[0]; col = q.mix(q.math("MULTIPLY", w1, .55), col, (.060, .052, .042, 1)); du = q("MapRange", {0: q.math("ADD", no(4.3, 9.), q.math("ADD", q.math("MULTIPLY", no(1.1, 3.), .8), q.math("MULTIPLY", hole, -.7))), 1: .98, 2: 1.05}, clamp=True).outputs[0]; col = q.mix(q.math("MULTIPLY", du, .85), col, (.085, .050, .030, 1)); col = q.mix(q.math("MULTIPLY", hole, .35), col, (.26, .235, .205, 1)); h = q.math("MULTIPLY", q.math("ADD", no(60., 6.), q.math("MULTIPLY", no(11., 5.), 1.6)), q.math("MULTIPLY_ADD", hole, -.85, 1.)); return _end(q, col, .82, h, .012, .75, spec=.35, dirt=.95)


def metal(name, col, rough=.4, rust=.35, met=1., dirt=.2, rustcol=(.13, .055, .025)):
    name = "trunk_thing_" + name; m = bpy.data.materials.get(name)
    if m: return m
    q = N(name); P = q("Attribute", attribute_name="loc").outputs["Vector"]; a = q("TexNoise", {"Vector": P, "Scale": 9., "Detail": 7., "Roughness": .65}).outputs[0]; f = q.math("MULTIPLY", q("MapRange", {0: a, 1: .62 - .3 * rust, 2: .78 - .2 * rust}, clamp=True).outputs[0], min(1., rust * 1.6)); c = q.mix(f, (*col, 1), (*rustcol, 1)); r = q.mix(f, (rough,) * 3 + (1,), (.85, .85, .85, 1))
    return _end(q, c, r, a, .002, .4, metal=met * (1 - .5 * rust), dirt=dirt)


def cloth():
    m = bpy.data.materials.get("trunk_thing_canvas")
    if m: return m
    q = N("trunk_thing_canvas"); P = q("NewGeometry").outputs["Position"]; a = q("TexNoise", {"Vector": P, "Scale": 2.4, "Detail": 6.}).outputs[0]; c = q.mix(q("MapRange", {0: a, 1: .35, 2: .72}, clamp=True).outputs[0], (.60, .54, .43, 1), (.36, .29, .20, 1)); return _end(q, c, .92, q("TexNoise", {"Vector": P, "Scale": 130., "Detail": 3.}).outputs[0], .003, .4, spec=.15, dirt=.3)


def plain_cloth():
    m = bpy.data.materials.get("trunk_thing_roofcloth")
    if m: return m
    q = N("trunk_thing_roofcloth"); P = q("Attribute", attribute_name="loc").outputs["Vector"]; a = q("TexNoise", {"Vector": P, "Scale": 5., "Detail": 5.}).outputs[0]; return _end(q, q.mix(a, (.020, .018, .016, 1), (.060, .054, .047, 1)), .85, a, .01, .5, spec=.25, dirt=.3)


def water():
    m = bpy.data.materials.get("trunk_thing_water")
    if m: return m
    q = N("trunk_thing_water"); P = q("NewGeometry").outputs["Position"]; b = q("Bump", {"Height": q("TexNoise", {"Vector": P, "Scale": 26., "Detail": 1.}).outputs[0], "Strength": .05, "Distance": .01}).outputs[0]; f = q("Fresnel", {"IOR": 1.33, "Normal": b}).outputs[0]; g = q("BsdfGlossy", {"Roughness": .07, "Normal": b}).outputs[0]; t = q("BsdfTransparent", {0: (.60, .62, .56, 1)}).outputs[0]; q("OutputMaterial", {0: q("MixShader", {0: f, 1: t, 2: g}).outputs[0]}); return q.m


def pane():
    m = bpy.data.materials.get("trunk_thing_pane")
    if m: return m
    q = N("trunk_thing_pane"); f = q.math("MULTIPLY", q.math("MULTIPLY", q("Fresnel", {"IOR": 1.4}).outputs[0], .8), q.math("SUBTRACT", 1., q("NewGeometry").outputs["Backfacing"])); q("OutputMaterial", {0: q("MixShader", {0: f, 1: q("BsdfTransparent", {0: (.90, .92, .90, 1)}).outputs[0], 2: q("BsdfGlossy", {"Roughness": .10}).outputs[0]}).outputs[0]}); return q.m


M_ = dict(raw=lambda: wood("wood_fresh", (.43, .235, .125), (.30, .135, .065)), shake=lambda: wood("wood_shake", (.36, .165, .085), (.22, .085, .042), spread=.8), grey=lambda: wood("wood_grey", (.27, .225, .18), (.125, .098, .078)), white=lambda: wood("wood_white", (.26, .215, .17), (.13, .10, .08), paint=(.66, .635, .57), worn=.50, dirt=.7), pole=lambda: wood("wood_pole", (.20, .135, .085), (.10, .062, .040)),
          log=lambda: wood("wood_rail", (.30, .235, .175), (.13, .090, .062), grain=2.2, knots=.6), broken=lambda: wood("wood_broken", (.50, .29, .15), (.34, .16, .075), grain=2.5, knots=.2, dirt=.1), bark=bark, granite=granite, steel=lambda: metal("steel", (.33, .325, .32), .36, .16), iron=lambda: metal("iron", (.045, .040, .037), .6, .5, .6), rope=lambda: wood("rope", (.33, .25, .15), (.20, .14, .08), knots=0.), water=water, cloth=cloth)
mats = lambda *k: [M_[x]() for x in k]


def weather(snow=0., wet=0.):
    for m in bpy.data.materials:
        if m.name.startswith("trunk_thing_") and m.use_nodes:
            for k, v in (("HS_snow", snow), ("HS_wet", wet)):
                n = m.node_tree.nodes.get(k)
                if n and abs(n.outputs[0].default_value - v) > 1e-4: n.outputs[0].default_value = v


# --- 1. granite slab with grinding holes ------------------------------------------------------------
_r = np.radians(279.); SU, SV = np.array([math.cos(_r), -math.sin(_r)]), np.array([math.sin(_r), math.cos(_r)])         # along the slab (clockwise round the tree), away from the tree
HOLES = np.array([(0., 0., .100, .165), (.58, .30, .080, .115), (-.52, .38, .085, .10), (.36, -.36, .062, .06), (.98, -.08, .070, .09), (-.80, -.18, .075, .07), (1.12, .48, .060, .05), (-.16, .66, .070, .08)]); SLAB_TOP = None      # sideways, outwards, radius, depth


def slab_height(u, v, holes=True):
    """height of the rock's surface above the level of the tree's foot; u along, v away from the tree, from the middle of the basin"""
    global SLAB_TOP
    if SLAB_TOP is None: x, y = WHERE["basin"]; SLAB_TOP = float(G(x, y)) + .50
    u, v = np.asarray(u, float), np.asarray(v, float); uc, vc = (u - .15) / 1.52, (v - .16) / 1.02; w = np.arctan2(vc, uc); rad = (np.abs(uc) ** 2.7 + np.abs(vc) ** 2.7) ** (1 / 2.7) * (1 + .11 * vn(np.cos(w) * 2.3 + 5, np.sin(w) * 2.3 + 5, 3) + .03 * vn(np.cos(w) * 5 + 5, np.sin(w) * 5 + 5, 4))
    ed = ss(.55, .95, rad); top = SLAB_TOP + .02 - .05 * v - .015 * u + .030 * fbm(u * 1.3, v * 1.3, 6) + .007 * fbm(u * 7, v * 7, 7) + ed * (.085 * fbm(u * 1.5 + 4, v * 1.5 + 8, 12) + .030 * fbm(u * 5 + 2, v * 5, 13)); drop = .06 * rad ** 2 + .13 * ss(.58, 1.02, rad) ** 1.5 + .44 * ss(.84, 1.22, rad) + 2.6 * ss(1.12, 1.62, rad); step = .055 * ss(-.030, .016, v + .55 * u + .85 + .07 * fbm(u * 3, v * 3, 8)); z = top - drop - .055 + step
    cr = np.abs(u * .42 - v + .02 + .07 * vn(u * 1.7, 3., 9) + .012 * fbm(u * 9, 1., 10)); m = ss(.45, .62, np.hypot(u, v)); z = z - .022 * np.exp(-(cr / .010) ** 1.4) * m; j = np.abs(u * .95 + v * .34 - .93 + .05 * vn(v * 1.9, 5., 14)); z = z - .11 * np.exp(-(j / .030) ** 1.3) * ss(.62, .90, rad)            # a joint that splits the edge
    if not holes: return z
    h = np.zeros(np.shape(z))
    for a, b, r, d in HOLES: q = np.hypot(u - a, v - b) / r; z = z - d * (1 - ss(.18, 1.10, q)); h = np.maximum(h, 1 - ss(.9, 1.5, q))
    z = z - .020 * np.exp(-(np.hypot(u, v * 1.15) / .24) ** 2.5); h = np.maximum(h, .75 * np.exp(-(np.hypot(u, v) / .27) ** 4)); t = np.clip(v / 1.15, 0, 1); gr = np.abs(u - .30 * t - .03 * np.sin(v * 7)); z = z - .016 * np.exp(-(gr / .026) ** 2) * ss(.06, .16, v) * ss(1.2, .9, v)      # the groove in which the rain runs off
    return z, h


def slab_world(u, v): x, y = WHERE["basin"]; return x + u * SU[0] + v * SV[0], y + u * SU[1] + v * SV[1]


def basin_level(level=1.):
    """height of the water in the main hole: 0 = empty, 1 = at the lip"""
    slab_height(0., 0.); return SLAB_TOP - .055 - .165 - .02 + .055 + .172 * float(level)


def slab(t):
    def make():
        k = Kit(); g = .009; u, v = np.meshgrid(np.arange(-1.85, 2.15, g), np.arange(-1.30, 1.62, g), indexing="xy"); z, h = slab_height(u, v); x, y = slab_world(u, v); gz = G(x, y); z = np.maximum(z, gz - .45); st = ss(.5, 2.2, np.hypot(*np.gradient(z, g))); w_ = np.arctan2(v - .16, (u - .15) / 1.5); n_ = .060 * fbm(w_ * 2.6 + 20, z * 3.5, 21) + .014 * np.round(1.6 * vn(w_ * 1.9 + 40, z * 5.5 + .6 * vn(w_ * 3, z * 2, 23), 22)) + .012 * fbm(w_ * 11 + 9, z * 14, 24); x, y = slab_world(u + n_ * st * np.cos(w_), v + n_ * st * np.sin(w_)); k.sheet(np.stack([x, y, z], -1), 0, L=np.stack([u, v, z], -1), hgt=None); k.R[-1] = h.ravel().astype(np.float32); k.H[-1] = (z - gz).ravel().astype(np.float32); o = k.mesh("slab", mats("granite")); p = Kit()
        a = np.array([0, .004, .02, .06, .12, .17, .21, .235, .247, .250]); r = np.array([.004, .019, .031, .036, .034, .032, .030, .024, .014, .003]); P = np.stack([a * 0, a * 0, a], -1); p.tube(P, r, 24, 0, .3, up=(0, 1, 0), rough=.0015); q = p.mesh("pestle", mats("granite")); return [o, q]
    c = show("slab", 1, make); q = bpy.data.objects["trunk_thing_pestle"]
    if not q.get("placed"): q["placed"] = 1; rest(q)
    return c


def rest(o):                                                          # the pestle lies next to the hole until somebody takes it: set its matrix from outside
    x, y = slab_world(.30, .10); z = float(slab_height(.30, .10)[0]); o.matrix_world = Matrix.Translation((x, y, z + .036)) @ Matrix.Rotation(math.radians(35), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")


def basin_water(level=0., others=.7):
    """water in the grinding holes; level 0 = dry, 1 = the main hole stands full to the lip, 1.06 = it runs over"""
    def make():
        k = Kit(); n = 48; w = np.arange(n) / n * TAU
        for i, (a, b, r, d) in enumerate(HOLES):
            l = level if i == 0 else level * others
            if l <= .02: continue
            zz = basin_level(l) if i == 0 else float(slab_height(a + r * 1.15, b, False)) - d * (1 - l) - .008; e = r * (1.12 if i else 1.02 + max(0., l - .95) * 6); x, y = slab_world(a + e * np.cos(w), b + e * np.sin(w)); cx, cy = slab_world(a, b); V = np.vstack([np.stack([x, y, x * 0 + zz], -1), [[cx, cy, zz]]]); k.add(V, np.stack([np.full(n, n), np.arange(n), (np.arange(n) + 1) % n], 1), 0, smooth=True)
        return [k.mesh("basin_water", mats("water"))]
    return show("basin_water", None if level <= .02 else round(level, 3), make)


def water_level(t): return float(np.interp(t, [22.35, 22.75, 23.3, 23.6], [0., .80, 1.0, 1.05]))         # snow melts and rain fills it


# --- 2. shelter of cedar bark ----------------------------------------------------------------------
def shelter(t):
    def make():
        k = Kit(); g = np.random.default_rng(12); cx, cy = WHERE["shelter"]; z0 = float(G(cx, cy)); H, R0 = 3.05, 1.75; door = math.radians(SHELTER_DOOR); wall = lambda a, h, out=0.: np.stack([cx + np.sin(a) * (R0 * (1 - h / 3.35) + out), cy + np.cos(a) * (R0 * (1 - h / 3.35) + out), z0 + h], -1)
        for i in range(15):                                             # poles that cross above the top
            a = (i + g.uniform(-.25, .25)) / 15 * TAU; lo = np.array([cx + math.sin(a) * (R0 - .07), cy + math.cos(a) * (R0 - .07), 0.]); lo[2] = float(G(lo[0], lo[1])) - .1; hi = np.array([cx - math.sin(a) * g.uniform(.03, .16), cy - math.cos(a) * g.uniform(.03, .16), z0 + H + g.uniform(.12, .55)]); u = np.linspace(0, 1, 9)[:, None]; k.tube(lo + (hi - lo) * u + np.sin(u * 3.1) * g.normal(0, .03, 3), np.linspace(.046, .026, 9), 9, 0, g.random(), rough=.004, hgt=z0)
        for lay, (n, h0, h1, w) in enumerate(((34, -.06, 1.70, .40), (30, .80, 2.35, .36), (22, 1.45, 2.80, .32), (14, 2.05, 3.02, .28))):
            for i in range(n):
                a = (i + g.uniform(-.2, .2)) / n * TAU + lay * .13; da = (a - door + math.pi) % TAU - math.pi; b0 = h0 + g.uniform(-.10, .16) * (lay > 0); b1 = h1 + g.uniform(-.22, .22)
                if abs(da) < .27 and lay == 0: continue
                if abs(da) < .30 and lay in (1, 2): b0 = max(b0, 1.32 + .12 * (lay - 1) + g.uniform(-.05, .1))
                nh, nw = 16, 11; s_ = np.linspace(0, 1, nh)[:, None]; c_ = np.linspace(-1, 1, nw)[None]; ww = w * g.uniform(.75, 1.25) * (1 - .10 * s_); h = b0 + (b1 - b0) * s_; tilt = g.normal(0, .05); sd = int(g.integers(40)); hh = h + (.05 * vn(c_ * 1.6 + sd, s_ * 0 + lay, sd) + .035 * vn(c_ * 5.3 + sd, s_ * 0 + lay, sd + 5)) * ((s_ < .01) | (s_ > .99))
                r = np.maximum(R0 * (1 - hh / 3.35), .05); ang = a + np.clip(ww * c_ / 2 / r, -1.3, 1.3) + tilt * (s_ - .5); ang = ang + .02 * vn(s_ * 6, np.sign(c_) * 3 + 9, sd + 1) * (np.abs(c_) > .9); out = .035 + .034 * lay + g.uniform(0, .02) + .022 * c_ ** 2 * g.uniform(-.6, 1.) + .020 * fbm(s_ * 5 + sd, c_ * 2.2 + 7, sd) + .025 * (s_ < .01)
                P = np.stack([cx + np.sin(ang) * (r + out), cy + np.cos(ang) * (r + out), z0 + hh], -1)
                if lay == 0: P[0, :, 2] = np.minimum(P[0, :, 2], G(P[0, :, 0], P[0, :, 1]) - .02)
                L = np.stack([np.broadcast_to(h, hh.shape) + g.random() * 40, np.broadcast_to(c_ * ww / 2, hh.shape) + g.random() * 9, hh * 0], -1); k.sheet(P, 1, th=.020 + .012 * fbm(s_ * 7, c_ * 3 + 4, sd + 2), rnd=float(g.random()), L=L, hgt=z0)
        for i in range(8):                                              # a few poles leaned against the outside hold the bark down
            a = door + .55 + i * .72 + g.uniform(-.1, .1); q = wall(a, np.linspace(-.02, 2.5 + g.uniform(-.3, .25), 8), .16); q[0, 2] = float(G(q[0, 0], q[0, 1])) - .03; k.tube(q, np.linspace(.030, .018, 8), 8, 0, g.random(), rough=.003, hgt=z0)
        w = np.linspace(0, TAU * 2.1, 60); k.tube(np.stack([cx + np.sin(w) * .17, cy + np.cos(w) * .17, z0 + 2.93 + .03 * w / TAU + .01 * np.sin(w * 3)], -1), .011, 6, 2, .4, cap=False); return [k.mesh("shelter", mats("pole", "bark", "rope"))]
    return show("shelter", 1 if 17.0 < t < 21.6 else None, make)


# --- 3. Kaweah colony ---------------------------------------------------------------------------------
T_CABIN = (24.38, 25.00, 25.45, 25.92)                       # first board, last board, first board off, last board gone
T_PILE = (24.33, 24.46, 25.60, 25.85); T_SAW = (24.56, 24.80, 25.24, 25.90)


def _cabin():
    """all boards of the cabin in its own frame: x to the right seen from the front, y to the back, z up. -> dict of arrays"""
    g = np.random.default_rng(5); A, B, S, W, T, M, O = [], [], [], [], [], [], []; hx, hy, ez, rz = 1.75, 1.92, 2.25, 3.55
    def put(a, b, s, w, t, m, o): A.append(a); B.append(b); S.append(s); W.append(w); T.append(t); M.append(m); O.append(o)
    roof = lambda x: ez + (rz - ez) * (1 - abs(x) / hx)
    for x in (-hx + .05, hx - .05):
        for j, y in enumerate((-hy + .05, 0., hy - .05)): put((x, y, -9.), (x, y, ez), (1, 0, 0), .10, .10, 0, .02 + .03 * j + .02 * (x > 0))
        for z, o in ((.10, .10), (1.15, .14), (ez - .03, .17)): put((x, -hy, z), (x, hy, z), (0, 0, 1), .10, .05, 0, o)
    for y in (-hy + .05, hy - .05):
        for z, o in ((.10, .12), (ez - .03, .18)): put((-hx, y, z), (hx, y, z), (0, 0, 1), .10, .05, 0, o)
        put((0, y, ez), (0, y, rz - .06), (1, 0, 0), .09, .07, 0, .21)
    put((0, -hy - .22, rz - .06), (0, hy + .22, rz - .06), (0, 0, 1), .13, .045, 0, .23)
    for i in range(7):
        y = -hy + .02 + i * (2 * hy - .04) / 6
        for q in (-1, 1): put((0, y, rz - .03), (q * (hx + .24), y, ez - .03 - .24 * (rz - ez) / hx), (0, 1, 0), .045, .09, 0, .25 + .012 * i)
    for q in (-1, 1):
        for i in range(6): f = (i + .35) / 5.6; x = q * (hx + .24) * f; z = rz + .035 - (rz - ez) * abs(x) / hx; put((x, -hy - .22, z), (x, hy + .22, z), (1, 0, -q * (rz - ez) / hx), .09, .022, 0, .36 + .012 * i)
    door = lambda x: -.50 < x < .42
    for side, n, half in (("front", 18, hx), ("right", 20, hy), ("left", 20, hy), ("back", 18, hx)):
        for i in range(n):
            w = 2 * half / n; c = -half + (i + .5) * w; o = {"front": .42, "left": .46, "right": .44, "back": .50}[side] + .20 * i / n + g.uniform(-.012, .012); lo = -9. + g.uniform(-.03, .03); ww = w + g.uniform(-.006, .012)
            if side in ("front", "back"):
                y = (-hy - .013) if side == "front" else hy + .013; hi = roof(c) - .02 + g.uniform(-.02, .01)
                if side == "front" and door(c): put((c, y, 1.88), (c, y, hi), (1, 0, 0), ww, .024, 1, o)
                else: put((c, y, lo), (c, y, hi), (1, 0, 0), ww, .024, 1, o)
            else:
                x = (hx + .013) * (1 if side == "right" else -1); hi = ez + .02; win = -.42 < c - .25 < .42
                if win: put((x, c, lo), (x, c, .98), (0, 1, 0), ww, .024, 1, o); put((x, c, 1.68), (x, c, hi), (0, 1, 0), ww, .024, 1, o)
                else: put((x, c, lo), (x, c, hi + g.uniform(-.015, .02)), (0, 1, 0), ww, .024, 1, o)
    for x in (-.53, .45): put((x, -hy - .035, -9.), (x, -hy - .035, 1.94), (1, 0, 0), .09, .024, 1, .66)
    put((-.60, -hy - .038, 1.92), (.52, -hy - .038, 1.92), (0, 0, 1), .10, .024, 1, .67)
    for q in (-1, 1):
        for z in (.96, 1.70): put((q * (hx + .035), -.22, z), (q * (hx + .035), .72, z), (0, 0, 1), .08, .024, 1, .68)
    a = math.radians(38); dx, dy = math.cos(a), -math.sin(a)                                # the door stands open
    for i in range(5): r = .09 + i * .178; put((-.48 + r * dx, -hy - .03 + r * dy, .10), (-.48 + r * dx, -hy - .03 + r * dy, 1.86), (dx, dy, 0), .174, .022, 1, .70 + .006 * i)
    for z in (.42, 1.52): put((-.46, -hy - .055, z), (-.46 + .86 * dx, -hy - .055 + .86 * dy, z), (0, 0, 1), .10, .022, 1, .73)
    nn = np.array([(rz - ez), 0., hx]); nn /= np.linalg.norm(nn); sl = math.hypot(hx, rz - ez) * (hx + .30) / hx; rows = 8
    for q in (-1, 1):
        d = np.array([q * hx, 0., -(rz - ez)]) / math.hypot(hx, rz - ez); up = np.array([nn[0] * q, 0, nn[2]])
        for r in range(rows):
            y = -hy - .27 + g.uniform(-.06, 0)
            while y < hy + .25:
                w = g.uniform(.11, .24); e = sl * (r + 1) / rows + g.uniform(-.03, .03); b = np.array([0, y + w / 2, rz]) + d * e + up * (.075 + .010 * (r % 2) + g.uniform(0, .010)); s0 = max(.02, e - .74); a_ = np.array([0, y + w / 2, rz]) + d * s0 + up * .052; put(tuple(a_), tuple(b), (0, 1, 0), w - .008, .013, 2, .70 + .26 * (1 - (r + .5) / rows) * .0 + .26 * (r_ := (rows - 1 - r) / rows) + g.uniform(0, .035)); y += w
    for q in (-1, 1): put((q * .075, -hy - .30, rz + .075), (q * .075, hy + .30, rz + .075), (hx, 0, -q * (rz - ez)), .17, .022, 1, .985)
    A, B, S = (np.array(v, float) for v in (A, B, S)); return dict(A=A, B=B, S=S, W=np.array(W), T=np.array(T), M=np.array(M), O=np.clip(np.array(O), 0, 1), R=g.random(len(A)))


_CAB = None


def cabin(t):
    global _CAB
    a0, a1, b0, b1 = T_CABIN
    if not a0 <= t <= b1 + .1: return show("cabin", None, None)
    if _CAB is None:
        c = _cabin(); x, y = WHERE["cabin"]; a = math.radians(CABIN_AZ); f = np.array([math.sin(a), math.cos(a)]); r = np.array([-f[1], f[0]])       # to the front, to the right (seen from the front)
        w = lambda p: np.stack([x + p[:, 0] * r[0] - p[:, 1] * f[0], y + p[:, 0] * r[1] - p[:, 1] * f[1], p[:, 2]], -1); xs, ys = np.meshgrid(np.linspace(-1.75, 1.75, 9), np.linspace(-1.92, 1.92, 9)); q = w(np.stack([xs.ravel(), ys.ravel(), xs.ravel() * 0], -1)); c["z0"] = z0 = float(np.percentile(G(q[:, 0], q[:, 1]), 80))
        for k in "AB":
            p = w(c[k]); lo = c[k][:, 2] < -5; p[:, 2] += z0; p[lo, 2] = G(p[lo, 0], p[lo, 1]) - .06 + (c[k][lo, 2] + 9.) * .5; c[k] = p
        s = c["S"]; c["S"] = np.stack([s[:, 0] * r[0] - s[:, 1] * f[0], s[:, 0] * r[1] - s[:, 1] * f[1], s[:, 2]], -1); c["C"] = np.array([x, y, z0 + 1.6]); _CAB = c
    c = _CAB; full = a1 + .08 < t < b0
    def make():
        k = Kit(); du = .085; tin = a0 + (a1 - a0) * c["O"]; tout = b1 - (b1 - b0) * c["O"]
        def off(t): p = ss(0, 1, (t - tin) / du); q = ss(0, 1, (t - tout) / du); m = (c["A"] + c["B"]) / 2 - c["C"]; m = m * [1, 1, .25]; m /= np.linalg.norm(m, axis=1)[:, None] + 1e-9; e = -c["C"] * [1, 1, 0]; e /= np.linalg.norm(e); m = m - np.maximum(m @ e, 0)[:, None] * e; return (1 - p)[:, None] * (m * .55 + [0, 0, -.35]) + q[:, None] * (m * .5 + [0, 0, -.45]), (p > 0) & (q < 1)
        o, on = off(t); v = (off(t + DT)[0] - off(t - DT)[0]) / (2 * DT); gz = c["z0"]
        for m in range(3): i = on & (c["M"] == m); k.boards(c["A"][i] + o[i], c["B"][i] + o[i], c["S"][i], c["W"][i], c["T"][i], (0, 0, 1)[m], c["R"][i], bev=.003, hgt=gz, vel=v[i])
        return [k.mesh("cabin", mats("raw", "shake"))]
    return show("cabin", "full" if full else round(t, 4), make)


def pile(t):
    a0, a1, b0, b1 = T_PILE
    if not a0 <= t <= b1 + .1: return show("pile", None, None)
    def make():
        k = Kit(); g = np.random.default_rng(8); x, y = WHERE["pile"]; a = math.radians(4.); f = np.array([math.sin(a), math.cos(a), 0]); r = np.array([f[1], -f[0], 0]); n, m = 6, 4; L = 3.9; e = [np.array([x, y, 0]) + f * q for q in (-1.5, 0., 1.5)]; z0 = max(float(G(p[0], p[1])) for p in e) + .10; left = 1 - ss(T_CABIN[0] + .06, T_CABIN[1], t) * .80
        for p in e: q = p.copy(); q[2] = z0 - .06; k.boards([q - r * .55], [q + r * .55], (0, 0, 1), .12, .10, 0, .3, hgt=float(G(p[0], p[1])))
        for l in range(n):
            z = z0 + l * .046
            if l and l / n < left:
                for p in e: q = p + [0, 0, z - .0135]; k.boards([q - r * .5], [q + r * .5], f, .04, .022, 0, .6)
            for j in range(m):
                o = (l * m + j) / (n * m); ti = a0 + (a1 - a0) * o; p = ss(0, 1, (t - ti) / .05); to = b0 + (b1 - b0) * (1 - o)
                g1, g2, g3 = g.uniform(-.14, .14), g.uniform(-.012, .012), g.random()
                if p <= 0 or o > left or t > to: continue
                c = np.array([x, y, z]) + r * ((j - 1.5) * .245 + g2) + f * g1 + np.array([0, 0, .35 * (1 - p)]); k.boards([c - f * L / 2], [c + f * L / 2], r + f * g2, .225, .024, 0, g3, bev=.003, mid=3, bow=g2 * .8, hgt=z0 - .1)
        return [k.mesh("pile", mats("raw"))]
    return show("pile", round(t, 4) if t < a1 + .06 or T_CABIN[0] < t < T_CABIN[1] or t > b0 else "s", make)


SPOTS = dict(saw_handles=[(-1.52, 0., 0.), (1.52, 0., 0.)], wagon_hitch=(0., 4.6, .80), wagon_seat=(0., 1.45, 1.73), wagon_feet=(0., 1.95, 1.16), car_driver=(-.38, -.32, 1.12), car_front=(.38, -.32, 1.12), car_back=[(-.38, -1.36, 1.12), (.38, -1.36, 1.12)], car_floor=.72, car_wheel=(-.38, .10, 1.52))      # x right, y forward, z up, metres in the thing's own frame; seats = the top of the cushion under the hips


HELD = False                                                   # True as soon as two men hold the saw: then it moves with saw_at(t) and is carried off; until then it stands in the cut of a small log


def saw_at(t):
    """the two-man saw: x along the blade, z up, origin in the middle of the blade's back. Held at hip height, teeth down; from 25.24 on it is lowered and carried off to the right of the picture, against the way the camera runs (so the men are out of sight from 25.6 s on)"""
    x, y = WHERE["saw"]; a = math.radians(71.); q = float(ss(T_SAW[2], T_SAW[3], t)); inn = 1 - float(ss(T_SAW[0], T_SAW[1], t)); d = Vector((math.sin(a), math.cos(a), 0)); p = Vector((x, y, 0)) + d * (inn * 3.0 - q * 5.2) - Vector((d.y, -d.x, 0)) * (q * q * .9); z = float(G(p.x, p.y)); h = .98 - .10 * float(ss(25.18, 25.40, t)) + .02 * math.sin(t * 20) * q
    if not HELD: p = Vector((x, y, 0)); h = .86; z = float(G(x, y)) - _log_up(t)
    X = d; Z = Vector((0, 0, 1)); Y = Z.cross(X); m = Matrix((X, Y, Z)).transposed().to_4x4(); m.translation = (p.x, p.y, z + h); return m


def saw(t):
    if not T_SAW[0] <= t <= T_SAW[3] or HELD: show("log", None, None)
    if not T_SAW[0] <= t <= T_SAW[3]: return show("saw", None, None)
    def make():
        k = Kit(); n = 128; x = np.linspace(-1.42, 1.42, n * 4 + 1); back = .010 * np.cos(x / 1.42 * 1.4); belly = -.105 - .075 * np.cos(x / 1.42 * math.pi / 2) ** 1.0; ph = (np.arange(len(x)) % 20) / 4.; tooth = np.abs((ph % 1) - .5) * 2; rake = (ph >= 4); te = np.where(rake, .55 * (1 - tooth), 1 - tooth) * .024; lo = belly - te; m = len(x); th = .0016
        V = np.concatenate([np.stack([x, x * 0 + s * th, z], -1) for s in (-1, 1) for z in (back, belly + .03, lo)]); i = np.arange(m - 1); F = [np.stack([a + i, a + i + 1, a + m + i + 1, a + m + i], 1)[:, ::(1 if s < 0 else -1)] for s, b in ((-1, 0), (1, 3)) for a in (b * m, (b + 1) * m)]; F += [np.stack([i + 1, i, i + 3 * m, i + 3 * m + 1], 1), np.stack([i + 2 * m, i + 2 * m + 1, i + 5 * m + 1, i + 5 * m], 1)]; k.add(V, F, 0, V, .5)
        for q in (-1, 1): u = np.linspace(-1, 1, 11); k.tube(np.stack([u * 0 + q * 1.49, u * 0, .055 + u * .165], -1), .0165 + .0035 * np.cos(u * 3) * (np.abs(u) < .9), 12, 1, .4 + .1 * q); k.boards([(q * 1.40, 0, -.05)], [(q * 1.50, 0, -.03)], (0, 0, 1), .05, .012, 2, .2)
        o = k.mesh("saw", mats("steel", "pole", "iron")); return [o]
    c = show("saw", 1, make); o = bpy.data.objects["trunk_thing_saw"]; _place(o, saw_at, t)
    if not HELD: show("log", round(_log_up(t), 3), lambda: _log(_log_up(t)))
    return c


def _log_up(t): return .95 * (1 - float(ss(T_SAW[0], T_SAW[0] + .07, t)) + float(ss(T_SAW[3] - .07, T_SAW[3], t)))


def _log(down):
    """a small pine log with fresh ends, across the saw"""
    k = Kit(); x, y = WHERE["saw"]; a = math.radians(341.); d = np.array([math.sin(a), math.cos(a)]); r = np.array([d[1], -d[0]]); u = np.linspace(-.95, 1.25, 15); X, Y = x + d[0] * u, y + d[1] * u; gz = G(X, Y); zz = np.polyval(np.polyfit(u, gz, 1), u) + .355 - down; P = np.stack([X, Y, zz], -1); R = .385 - .012 * u; k.tube(P, R, 40, 0, .3, cap=False, rough=.014, hgt=float(gz.mean()))
    V = k.V[-1].reshape(15, 40, 3)
    for e, s in ((0, -1), (14, 1)): c = V[e].mean(0); rr = np.linspace(0, 1, 9)[:, None, None]; Q = c + (V[e][None] - c) * rr * .995; Q = np.concatenate([Q, Q[:, :1]], 1); w = np.arange(41) / 40 * TAU; L = np.stack([np.repeat(np.linspace(0, .06, 41)[None], 9, 0), rr[..., 0] * .385 + 0 * w[None], 0 * w[None] + rr[..., 0] * 0], -1); k.sheet(Q[::s], 1, rnd=.45, L=L[::s], hgt=float(gz.mean()))
    g = np.random.default_rng(3); n = 700; q = g.normal(0, 1, (n, 2)) * [.55, .16]; c = np.array([x, y]) + q[:, :1] * r + q[:, 1:] * d; z = G(c[:, 0], c[:, 1]) + .004 - down; w = g.uniform(0, TAU, n); v = np.stack([np.cos(w), np.sin(w), g.normal(0, .3, n)], -1) * g.uniform(.008, .030, n)[:, None]; A = np.column_stack([c, z]); k.boards(A, A + v, np.stack([-np.sin(w), np.cos(w), 0 * w], -1), g.uniform(.004, .012, n), .0015, 1, bev=.0003, hgt=z)
    return [k.mesh("log", mats("bark", "raw"))]


def _place(o, f, t):
    """puts an object where f(t) says and gives its points the speed they have in the world"""
    m = f(t); o.matrix_world = m; a, b = f(t - DT), f(t + DT); d = (b - a) * (1 / (2 * DT)); inv = m.to_3x3().inverted(); me = o.data; n = len(me.vertices)
    if not n: return
    V = o.get("_co"); V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); D = np.array(inv @ d.to_3x3()); off = np.array(inv @ d.to_translation()); w = (V @ D.T + off).astype(np.float32); at = me.attributes.get("velocity") or me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", w.ravel())


# --- 4. freight wagon and 5. car (free models, see notes/sources.md; prepared by things_models.py) ------
def _models():
    if "wagon_body" in bpy.data.objects: return
    with bpy.data.libraries.load(SHARE + "things_models.blend", link=False) as (a, b): b.objects = list(a.objects)
    q = bpy.data.objects["wagon_cloth"].data; q.materials.clear(); q.materials.append(cloth())
    for m in {m for n in ("car_body",) for m in bpy.data.objects[n].data.materials if m and m.use_nodes}:                             # the car of the photograph is dark
        for p in [p for p in m.node_tree.nodes if p.type == "BSDF_PRINCIPLED" and p.inputs[0].links]:
            l = p.inputs[0].links[0].from_socket; h = m.node_tree.nodes.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .62; h.inputs["Value"].default_value = .55; m.node_tree.links.new(l, h.inputs["Color"]); m.node_tree.links.new(h.outputs[0], p.inputs[0])
    g_ = bpy.data.objects["car_glass"].data; g_.materials.clear(); g_.materials.append(pane())
    for m in {m for m in bpy.data.objects["car_body"].data.materials if m and m.use_nodes}:                                              # the pale mat on the floor of the car is dark cloth here
        for p in [p for p in m.node_tree.nodes if p.type == "BSDF_PRINCIPLED" and p.inputs[0].links]:
            nd, ln = m.node_tree.nodes, m.node_tree.links; l = p.inputs[0].links[0].from_socket; tc = nd.new("ShaderNodeTexCoord"); f = None
            for ax, lo, hi in ((0, -.70, .70), (1, -.25, .95), (2, .60, .95)):
                x = nd.new("ShaderNodeSeparateXYZ"); ln.new(tc.outputs["Object"], x.inputs[0]); c = nd.new("ShaderNodeMath"); c.operation = "COMPARE"; ln.new(x.outputs[ax], c.inputs[0]); c.inputs[1].default_value = (lo + hi) / 2; c.inputs[2].default_value = (hi - lo) / 2
                if f is None: f = c.outputs[0]
                else: q = nd.new("ShaderNodeMath"); q.operation = "MULTIPLY"; ln.new(f, q.inputs[0]); ln.new(c.outputs[0], q.inputs[1]); f = q.outputs[0]
            q = nd.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; ln.new(f, q.inputs[0]); q.inputs[1].default_value = -.90; q.inputs[2].default_value = 1.; v = nd.new("ShaderNodeVectorMath"); v.operation = "SCALE"; ln.new(l, v.inputs[0]); ln.new(q.outputs[0], v.inputs["Scale"]); ln.new(v.outputs[0], p.inputs[0])
    k = Kit(); g = np.random.default_rng(6)                                                                                           # the roof lies folded behind the back seat, held by its bows
    for i in range(5):
        u = np.linspace(-1, 1, 34)[:, None]; v = np.linspace(0, TAU, 25)[None]; w = .60 + .02 * i; z0 = 1.33 + .042 * i; y0 = -1.70 - .012 * i; th = .034 + .010 * fbm(u * 3 + i, v * .8, 30 + i); P = np.stack([u * w * (1 + 0 * v), y0 + (.27 - .02 * i) * np.cos(v) * (1 - .10 * u ** 6) + .02 * fbm(u * 4 + i * 3, v, 31), z0 + th * np.sin(v) + .016 * fbm(u * 5, v * 1.3 + i, 32 + i) - .02 * np.cos(v)], -1); k.sheet(P, 0, rnd=.1 * i)
        for q in (-1, 1): e = 0 if q < 0 else -1; k.add(np.vstack([P[e], P[e].mean(0)]), np.stack([np.full(24, 25), np.arange(24), np.arange(1, 25)], 1)[:, ::q], 0, rnd=.1 * i)
    for q in (-1, 1):
        for i in range(3): a = np.array([q * .64, -1.12 + .03 * i, 1.16 + .03 * i]); b = np.array([q * .655, -1.96, 1.30 + .055 * i]); k.tube(a + (b - a) * np.linspace(0, 1, 5)[:, None], .010, 8, 1, .5)
    o = k.mesh("car_top", [plain_cloth(), mats("iron")[0]]); o.name = "car_top"


def road(y, x0): return x0 - .034 * y * y                     # the wagon road passes the tree on its east side


def _ride(p, d, w=1.4, l=2.6):
    """stands a vehicle on the ground: p = place (x, y), d = direction it looks to"""
    d = np.asarray(d, float) / np.hypot(*d); r = np.array([d[1], -d[0]]); q = [p + d * a * l / 2 + r * b * w / 2 for a in (-1, 1) for b in (-1, 1)]; z = np.array([float(G(*c)) for c in q]); Y = Vector((d[0], d[1], (z[2] + z[3] - z[0] - z[1]) / 2 / l)).normalized(); X = Vector((r[0], r[1], (z[1] + z[3] - z[0] - z[2]) / 2 / w)); X = (X - Y * X.dot(Y)).normalized(); m = Matrix((X, Y, X.cross(Y))).transposed().to_4x4(); res = max(q[i][0] * 0 + z[i] - z.mean() - (Y.z / math.hypot(Y.x, Y.y)) * a * l / 2 - (X.z / math.hypot(X.x, X.y)) * b * w / 2 for i, (a, b) in enumerate((a, b) for a in (-1, 1) for b in (-1, 1))); m.translation = (p[0], p[1], z.mean() + max(0., res - .03)); return m


T_WAGON, T_CAR = (25.50, 27.00), (28.36, 28.86, 29.82, 30.28)


def _wagon_y(t): return 8.7 + 5.2 * (t - 26.35)
def _wagon_out(t):
    """metres the whole team is further out on the road: at 25.50 everybody is just outside the left edge of the picture (src/folk_t22.py), from 26.00 on all are on their line"""
    u = min(max((t - 25.50) / .50, 0.), 1.); return 1.35 * (1 - u * u * (3 - 2 * u))
def _wagon_way(t):
    """metres ridden, for the legs: along the road and inwards"""
    n = 24; h = max(26. - max(t, 25.5), 0.) / n; v = [(_wagon_out(t + (i + 1) * h) - _wagon_out(t + i * h)) / h for i in range(n)] if h > 1e-6 else []; return _wagon_y(t) - sum((math.hypot(5.2, x) - 5.2) * h for x in v)
def wagon_at(t):
    """goes north along the road, team ahead of it; origin on the ground between the axles"""
    y = _wagon_y(t); e = _wagon_out(t) / math.hypot(1, .068 * y); p = np.array([road(y, 9.3) + e, y + .068 * y * e]); return _ride(p, (-.068 * y, 1.), 1.5, 2.2)


def _car_y(t):
    a, b, c, d = T_CAR; u = np.clip((t - a) / (b - a), 0, 1); v = np.clip((t - c) / (d - c), 0, 1); return WHERE["car"][1] + 8.2 * (1 - u) ** 2.2 - 8.6 * v ** 2.2
def car_at(t):
    """comes from the north, stands in front of the hollow for the photograph (front to the south, left in the picture), drives off to the south"""
    y = _car_y(t); f = lambda y: WHERE["car"][0] - .009 * (y - WHERE["car"][1]) ** 2; return _ride(np.array([f(y), y]), (.018 * (y - WHERE["car"][1]), -1.), 1.45, 2.75)


def _vehicle(name, t, at, dist, parts, wheels, sign):
    def make(): _models(); return [bpy.data.objects[n] for n in parts + wheels]
    show(name, 1, make); m = at(t)
    for n in parts: _place(bpy.data.objects[n], at, t)
    for n in wheels:
        o = bpy.data.objects[n]
        if "ax" not in o: o["ax"] = list(o.location); o["r"] = float(o.dimensions.z) / 2
        c, r = Vector(o["ax"]), o["r"]; _place(o, lambda s: at(s) @ Matrix.Translation(c) @ Matrix.Rotation(sign * dist(s) / r, 4, "X"), t)


def wagon(t):
    if not T_WAGON[0] <= t <= T_WAGON[1]: return show("wagon", None, None)
    _models(); _vehicle("wagon", t, wagon_at, _wagon_y, [n for n in ("wagon_body", "wagon_cloth") if n in bpy.data.objects], sorted(o.name for o in bpy.data.objects if o.name.startswith("wagon_wheel")), -1)


def car(t):
    if not T_CAR[0] <= t <= T_CAR[3]: return show("car", None, None)
    _models(); _vehicle("car", t, car_at, lambda s: -_car_y(s), [n for n in ("car_body", "car_glass", "car_top") if n in bpy.data.objects], sorted(o.name for o in bpy.data.objects if o.name.startswith("car_wheel")), -1)


# --- 5. picket fence of 1905 ---------------------------------------------------------------------------
T_FENCE = (26.02, 26.62, 28.28, 28.80); FENCE_R = 7.5; _FEN = None


def _fence():
    c = [np.array(pol(a, FENCE_R / math.cos(math.radians(20)))) for a in np.arange(18., 378., 40.)]; g = np.random.default_rng(21); P, Q, rail, post = [], [], [], []; o = 0
    for i in range(9):
        a, b = c[i], c[(i + 1) % 9]; L = np.linalg.norm(b - a); d = (b - a) / L; n = 2; r = np.array([d[1], -d[0]]); r *= np.sign(r @ (a + b))                                                  # outwards
        for k in range(n):
            p, q = a + d * L * k / n, a + d * L * (k + 1) / n; zp, zq = float(G(*p)), float(G(*q)); post.append((p - r * .06, zp, (i + k / n) / 9)); m = int(L / n / .137)
            for z in (.30, .86): rail.append((np.array([*(p - r * .025), zp + z]), np.array([*(q - r * .025), zq + z]), (i + (k + .5) / n) / 9))
            for j in range(m): f = (j + .5) / m; x = p + (q - p) * f + r * .012; z = zp + (zq - zp) * f; lo = max(float(G(*x)) + .03, z - .25); P.append((np.array([*x, lo + g.uniform(0, .03)]), np.array([*(x + g.normal(0, .004, 2)), z + 1.13 + g.uniform(-.012, .012)]), d, (i + (k + f) / n) / 9, g.random(), z))
    return P, rail, post, g.random(len(post))


def fence(t):
    global _FEN
    a0, a1, b0, b1 = T_FENCE
    if not a0 <= t <= b1 + .05: return show("fence", None, None)
    if _FEN is None: _FEN = _fence()
    P, rail, post, pr = _FEN; du = .06
    def make():
        k = Kit(); w = lambda o: (np.asarray(o) + .02) % 1.; on = lambda o: (ss(0, 1, (t - (a0 + (a1 - a0) * w(o))) / du), ss(0, 1, (t - (b0 + (b1 - b0) * w(o))) / du)); A, B, S, R, Z, U, VV = [], [], [], [], [], [], []
        for a, b, d, o, r, z in P:
            p, q = on(o)
            if p <= 0 or q >= 1: continue
            s = np.array([0, 0, -(1 - p) * .9 - q * .9]); A.append(a + s); B.append(b + s); S.append((*d, 0)); R.append(r); Z.append(z); VV.append((0, 0, 0.))
        if A: k.boards(np.array(A), np.array(B), np.array(S), .068, .020, 0, np.array(R), bev=.003, point=.055, hgt=np.array(Z), vel=np.array(VV))
        for a, b, o in rail:
            p, q = on(o)
            if p > .5 and q < .5: d = b - a; n = np.array([d[1], -d[0], 0]); k.boards([a - d * .004], [b + d * .004], (0, 0, 1), .088, .038, 0, o * 7 % 1)
        for (x, z, o), r in zip(post, pr):
            p, q = on(o)
            if p > .5 and q < .5: k.boards([(*x, z - .1)], [(*x, z + 1.05)], (1, 0, 0), .10, .10, 0, r, bev=.006, hgt=z)
        return [k.mesh("fence", mats("white"))]
    return show("fence", "s" if a1 + du < t < b0 else round(t, 4), make)


# --- 6. log rail of the visitors ---------------------------------------------------------------------
T_RAIL = (32.62, 33.02); T_LIMB = 34.80; _RAIL = None


def rail_r(az):
    """distance of the rail from the tree: wider on the visitors' side, so that the camera is inside from second 36 on"""
    az = np.asarray(az, float) % 360; return 9.3 + 7.2 * ss(118., 150., az) * (1 - ss(178., 206., az))


def _rail():
    a = np.arange(0., 360., .5); r = rail_r(a); x, y = np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r; s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x, append=x[0]), np.diff(y, append=y[0])))]); n = int(round(s[-1] / 3.9)); q = np.interp(np.arange(n) / n * s[-1], s, np.arange(len(s)) * .5) % 360; g = np.random.default_rng(4); r = rail_r(q); p = np.stack([np.sin(np.radians(q)) * r, np.cos(np.radians(q)) * r], -1); return p, G(p[:, 0], p[:, 1]), q, g.random((n, 6))


def rail(t):
    global _RAIL
    if t < T_RAIL[0]: return show("rail", None, None)
    if _RAIL is None: _RAIL = _rail()
    p, z, az, g = _RAIL; n = len(p); hit = T_LIMB <= t < 35.42; near = lambda a: abs((a - 226. + 180) % 360 - 180)
    def make():
        k = Kit(); up = lambda i: float(ss(0, 1, (t - T_RAIL[0] - (T_RAIL[1] - T_RAIL[0]) * ((az[i] - 70) % 360) / 360) / .10)); f = float(np.clip((t - T_LIMB) / .13, 0, 1)) ** 1.7 if hit else 0.
        for i in range(n):
            u = up(i)
            if u <= 0: continue
            q = near(az[i]); cr = f * float(q < 24); d = p[i] / np.linalg.norm(p[i]); lean = cr * (.55 + .5 * g[i, 3]) * np.array([*(d * (1 if g[i, 4] > .4 else -1)), 0]); h = .92 + .06 * g[i, 0] - (1 - u) * 1.1; b = np.array([*p[i], z[i] - .3]); top = b + np.array([0, 0, .3 + h]) + lean * [1, 1, 0] - np.array([0, 0, .28 * cr]); k.boards([b], [top], (*np.array([d[1], -d[0]]), 0), .24 + .04 * g[i, 1], .24 + .04 * g[i, 2], 0, g[i, 5], bev=.018, hgt=z[i])
            j = (i + 1) % n
            if up(j) <= .5: continue
            u = min(u, up(j)); m = (p[i] + p[j]) / 2; q = near(math.degrees(math.atan2(m[0], m[1]))); a = np.array([*p[i], z[i] + .80]); e = np.array([*p[j], z[j] + .80]); dd = (e - a) / np.linalg.norm(e - a); si = np.array([dd[1], -dd[0], 0]); si *= np.sign(si[:2] @ m); a = a - dd * .16 + si * .10; e = e + dd * .16 + si * .10; w = np.linspace(0, 1, 9)[:, None]; R = .112 + .014 * g[i, 3]; dz = np.array([0, 0, -(1 - u) * 1.])
            if q < 17 and f > 0:                                          # broken in the middle: both halves lie with the broken end on the ground
                br = .42 + .16 * g[i, 2]; mid = a + (e - a) * br; gz = float(G(mid[0], mid[1])) + .07; low = mid * 1.; low[2] = mid[2] + (gz - mid[2]) * f; s1 = low + si * .22 * f; s2 = low - si * .30 * f + dd * .10 * f
                for c, o, r_ in ((a - [0, 0, .25 * f], s1, g[i, 0]), (e - [0, 0, .32 * f], s2, g[i, 1])): k.tube(c + (o - c) * w, R * (1 - .10 * w[:, 0] ** 6), 14, 0, r_, squash=.82, rough=.008, hgt=z[i], seed=i % 40); dn = (o - c) / np.linalg.norm(o - c); th = np.arange(9) / 9 * TAU; ra = np.sqrt((np.arange(9) + .5) / 9) * R * .8; v1 = np.cross(dn, (0, 0, 1.)); v1 /= np.linalg.norm(v1); v2 = np.cross(v1, dn); st = o - dn * .05 + (np.cos(th * 5) * ra)[:, None] * v1 + (np.sin(th * 5) * ra)[:, None] * v2; k.boards(st, st + dn * (.10 + .26 * np.random.default_rng(i).random(9))[:, None] + .02 * v1, v1, .045, .016, 1, None, end=.25, seed=i)
            else:
                sag = -.05 * g[i, 2] * 4 * w * (1 - w); k.tube(a + (e - a) * w + [0, 0, 1.] * sag + dz, R * (1 + .06 * np.sin(w[:, 0] * 5 + g[i, 1] * 6)), 14, 0, g[i, 0], squash=.82, rough=.008, hgt=z[i], seed=i % 40)
        return [k.mesh("rail", mats("log", "broken"))]
    mv = t < T_RAIL[1] + .12 or T_LIMB <= t < T_LIMB + .14
    return show("rail", round(t, 4) if mv else "broken" if hit else "s", make)


def film(t):
    if t > 10.0: slab(t)                                                # bare rock was always there; it comes into view from behind our trunk at 16.1 s, at 17.0 it popped up in full view
    else: show("slab", None, None)
    basin_water(water_level(t) if 22. < t < 26. else 0.); shelter(t); pile(t); cabin(t); saw(t); wagon(t); fence(t); car(t); rail(t)


update = film
