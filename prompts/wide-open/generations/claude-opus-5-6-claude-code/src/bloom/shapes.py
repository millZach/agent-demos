"""Shapes in numpy: a mesh collector, tubes, blades, ferns and orchids with their bud, half-open and open poses. No Blender except in Mesh.obj."""
import math
import numpy as np

EYE = np.array([0, .03, .83])


def unit(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def st(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def quads(n, m, closed=False):
    """Faces of an n x m grid of points (row by row). closed joins the last column to the first."""
    i = np.arange(n - 1)[:, None]; j = np.arange(m if closed else m - 1)[None]; k = (j + 1) % m
    return np.stack(np.broadcast_arrays(i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j), -1).reshape(-1, 4)


class Mesh:
    """Collects points, faces and point attributes, then becomes one object."""
    def __init__(s): s.v, s.f, s.m, s.a, s.n = [], [], [], {}, 0

    def add(self, V, F, mat=0, /, **a):
        s = self
        V = np.asarray(V, float).reshape(-1, 3); k = len(V); s.v.append(V); s.f.append(np.asarray(F) + s.n); s.m.append(np.full(len(F), mat))
        for n in set(a) | set(s.a):
            if n not in s.a: s.a[n] = []
        for n, x in a.items():
            x = np.asarray(x, float); vec = x.ndim == 2 or (x.ndim == 1 and x.shape[0] == 3 and k != 3); s.a[n].append((s.n, k, np.broadcast_to(x, (k, 3) if vec else (k,)).astype(np.float32)))
        s.n += k

    def obj(s, name, mats, coll, smooth=True):
        import bpy
        V = np.concatenate(s.v).astype(np.float32); F = np.concatenate(s.f).astype(np.int32); me = bpy.data.meshes.new(name); tri = F[:, 2] == F[:, 3]; assert not tri.any()
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set("material_index", np.concatenate(s.m).astype(np.int32)); me.update(calc_edges=True)
        for m in mats: me.materials.append(m)
        for n, parts in s.a.items():
            vec = parts[0][2].ndim == 2; x = np.zeros((len(V), 3) if vec else len(V), np.float32)
            for o, k, d in parts: x[o:o + k] = d
            at = me.attributes.new(n, "FLOAT_VECTOR" if vec else "FLOAT", "POINT"); at.data.foreach_set("vector" if vec else "value", x.ravel())
        if smooth: me.shade_smooth()
        o = bpy.data.objects.new(name, me); coll.objects.link(o); print(f"  {name}: {len(V)} points"); return o


def arclen(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def bezier(a, b, c, d, n):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def even(P, step):
    s = arclen(P); n = max(4, int(s[-1] / step) + 1); q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)


def frames(P, ref=None):
    """Tangent and two sides along a line, without twist."""
    T = unit(np.gradient(P, axis=0)); a = np.array([0, 0, 1.0]) if ref is None else np.asarray(ref, float)
    if abs(T[0] @ a) > .95: a = np.array([1.0, 0, 0])
    U = np.zeros_like(T); u = unit(a - T[0] * (a @ T[0]))
    for i in range(len(T)): u = unit(u - T[i] * (u @ T[i])); U[i] = u
    return T, U, np.cross(T, U)


def tube(P, R, sides, bump=None, flat=None):
    """Points (n, sides, 3), faces, and per point the angle (0 to 1) and the length along. bump (n, sides) in metres is added to the radius. flat squashes along world z"""
    T, U, W = frames(P); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); r = np.asarray(R)[:, None] * np.ones(sides)
    if bump is not None: r = r + bump
    d = np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None]
    if flat is not None: d = d * np.array([1, 1, flat])
    return P[:, None] + d * r[..., None], quads(len(P), sides, True), np.broadcast_to(a / (2 * np.pi), r.shape), np.broadcast_to(arclen(P)[:, None], r.shape)


# ---- blades (for the `frond` nodes): s, side, off per point, uv = (across, along, kind)

def blade(nu, nv, L, W, kind, r, tip=.75, stalk=.14, wave=.03):
    u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); U, V = np.meshgrid(u, v, indexing="ij"); x = np.clip((U - stalk) / (1 - stalk), 0, 1)
    w = np.sin(np.pi * np.clip(x, 0, 1) ** tip) ** .85 * W * .5 + .0009 + .0012 * (U < stalk); w = np.where(U > .995, .0004, w); ph = r.uniform(0, 6.28)
    side = V * w * (1 + .05 * np.sin(U * 17 + ph)); off = wave * W * np.abs(V) ** 2 * np.sin(U * 15 + ph + V * 1.2) + .05 * W * V * V
    return dict(s=(U * L).ravel(), side=side.ravel(), off=off.ravel()), quads(nu, nv), np.stack([(V * .5 + .5).ravel(), x.ravel(), np.full(U.size, kind)], 1)


def fern(L, W, r, pairs=20):
    """A frond: midrib with leaflets on both sides that get shorter to the tip."""
    S, D, O, F, UV, n = [], [], [], [], [], 0; m = 12; u = np.linspace(0, 1, m); q = np.array([-1, 0, 1.0]); a, b = np.meshgrid(u, q, indexing="ij")
    S.append((a * L).ravel()); D.append((b * .0021 * (1.15 - a)).ravel()); O.append(((np.abs(b) - 1) * .0016).ravel()); F.append(quads(m, 3)); UV.append(np.stack([np.full(a.size, .5), a.ravel(), np.full(a.size, 3)], 1)); n = a.size
    for i in range(pairs):
        x = .12 + .86 * (i / pairs); ln = W * .5 * math.sin(math.pi * min(1, (x * .93 + .07)) ** .62) ** .9 * r.uniform(.9, 1.08)
        for sg in (-1, 1):
            nu, nv = 4, 3; a, b = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij"); w = L / pairs * .60 * (np.sin(np.pi * np.clip(a * .92 + .08, 0, 1) ** .5) ** .6 * .5 + .02)
            sweep = .34 + .1 * r.uniform(-1, 1); S.append((x * L + (sg > 0) * L * .012 + a * ln * sweep + b * w).ravel()); D.append((sg * a * ln * .95).ravel()); O.append((-.10 * ln * a * a + .003 * np.sin(a * 9 + i) + .06 * w * np.abs(b)).ravel())
            F.append((quads(nu, nv) if sg > 0 else quads(nu, nv)[:, ::-1]) + n); UV.append(np.stack([(b * .5 + .5).ravel(), a.ravel(), np.full(a.size, 3)], 1)); n += a.size
    return dict(s=np.concatenate(S), side=np.concatenate(D), off=np.concatenate(O)), np.concatenate(F), np.concatenate(UV)


# ---- orchids: three poses per point in the flower's own axes (x right, y up, z out of its face), size 1 = petals about 1 long

def _petal(az, L, W, form, th_open, th_mid, cup, ruff, r, nu, nv, base=(0, 0, 0), reach=1.0, ph=0.0, twist=0.0):
    """th_open, th_mid: angle of the midrib from the flower's axis at the foot, in the middle and at the tip (degrees). cup: curvature across, foot to tip."""
    u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); a, b, foot = form; w = np.clip(u, .0, 1) ** a * np.clip(1 - u, 0, 1) ** b; w = w / w.max() * W * .5; w = np.maximum(w, foot * W * .5 * (1 - u) ** 1.5); w[-1] = .012 * W
    e = np.array([math.cos(az), math.sin(az), 0]); k = np.array([0, 0, 1.0]); l = np.cross(k, e); V = np.linspace(-1, 1, nv)[None]; out = []
    poses = [((58, 6, -52), .60, .78, None, 0), (th_mid, .86, .95, (3.2, 1.6), .5), (th_open, 1.0, 1.0, cup, 1.0)]
    for (t0, t1, t2), sl, sw, cu, rf in poses:
        q = np.radians(np.where(u < .5, t0 + (t1 - t0) * u * 2, t1 + (t2 - t1) * (u * 2 - 1))); q = np.convolve(np.pad(q, 2, "edge"), [.1, .2, .4, .2, .1], "valid"); d = np.cos(q)[:, None] * k + np.sin(q)[:, None] * e
        P = np.zeros((nu, 3)); P[1:] = np.cumsum((d[1:] + d[:-1]) * .5 * L * sl / (nu - 1), axis=0); N = np.sin(q)[:, None] * k - np.cos(q)[:, None] * e; x = V * w[:, None] * sw
        if cu is None: rad = np.maximum(P @ e, .03) + .012 * reach; ka = 1 / rad[:, None]
        else: ka = (cu[0] + (cu[1] - cu[0]) * u)[:, None] / max(W, .1)
        ka = np.where(np.abs(ka) < .02, .02, ka); lat, nor = np.sin(np.clip(ka * x, -3, 3)) / ka, (1 - np.cos(np.clip(ka * x, -3, 3))) / ka; U = u[:, None]
        nor = nor + rf * ruff * W * (np.abs(V) ** 2.2 * U ** .7 * np.sin(U * 21 + ph + 1.7 * np.sign(V)) + .35 * np.abs(V) * np.sin(U * 9 + ph * 2 + V * 2)) + rf * twist * lat * U
        out.append((np.asarray(base) * (.55 if cu is None else 1) + P)[:, None] + lat[..., None] * l + nor[..., None] * N[:, None])
    a, b = np.meshgrid(u, v, indexing="ij"); return out, quads(nu, nv), a.ravel(), b.ravel()


KINDS = {   # sepal (L, W, form), petal, lip (L, W, form, open, mid, cup, ruffle), ruffle of the petals, how flat it opens
    0: dict(sep=(1.0, .36, (.62, .50, .22)), pet=(.98, .74, (.85, .42, .14)), lip=(.95, .78, (.62, .16, .52), (18, 62, 128), (12, 34, 62), (5.2, .5), .10), ruff=.075, open=(66, 90, 108)),
    1: dict(sep=(.86, .52, (.60, .46, .20)), pet=(.94, 1.02, (.52, .36, .12)), lip=(.50, .46, (.35, .40, .50), (30, 70, 40), (15, 40, 30), (3.0, 1.2), .03), ruff=.018, open=(74, 90, 94)),
    2: dict(sep=(.92, .40, (.66, .50, .20)), pet=(.92, .56, (.80, .44, .14)), lip=(.82, .92, (.75, .15, .36), (30, 80, 118), (15, 45, 70), (2.6, .2), .085), ruff=.10, open=(62, 88, 118)),
    3: dict(sep=(1.02, .34, (.55, .62, .24)), pet=(1.02, .27, (.55, .60, .24)), lip=(.62, .52, (.45, .28, .55), (24, 60, 135), (12, 34, 70), (4.4, .8), .05), ruff=.035, open=(58, 84, 100)),
    4: dict(sep=(.84, .52, (.80, .36, .14)), pet=(.84, .56, (.85, .34, .10)), lip=(.44, .30, (.40, .40, .60), (24, 50, 85), (12, 30, 50), (4.0, 1.5), .02), ruff=.03, open=(70, 90, 98)),
    5: dict(sep=(.98, .38, (.62, .52, .22)), pet=(1.0, .62, (.80, .44, .14)), lip=(.80, .62, (.60, .20, .50), (20, 66, 124), (12, 36, 62), (4.6, .5), .08), ruff=.06, open=(66, 90, 112))}


def orchid(kind, r, res=1.0):
    """-> (p1, p2, p3), faces, uv (across, along, atlas) and delay (seconds each point lags behind the beat)"""
    K = KINDS[kind]; A, F, UV, D, n = [[], [], []], [], [], [], 0; j = lambda s: r.normal(0, s); nu, nv = max(6, round(13 * res)), max(4, round(8 * res)) | 1; few = res < .7          # few: a small flower far away, about 200 points

    def put(P, f, u, v, row, late):
        nonlocal n
        for a, p in zip(A, P): a.append(p.reshape(-1, 3))
        F.append(f + n); n += len(u); UV.append(np.stack([(kind + .5 + .47 * v) / 6, (3 - row + .02 + .96 * u) / 4, np.full(len(u), float(kind))], 1)); D.append(late + .07 * u)
    for az in (90, 212, 328):
        L, W, form = K["sep"]; o = np.array(K["open"]) + j(5); put(*_petal(math.radians(az + j(3)), L * (1 + j(.03)), W, form, o + (6, 6, 10), (26, 42, 40 + j(6)), (.5, .7), K["ruff"] * .5, r, nu, 3 if few else max(5, nv - 2), (0, 0, -.03), 1.6, r.uniform(0, 6), j(.12)), 0, .0)
    for sg in (0, 1):
        az = 24 + j(3) if sg == 0 else 156 + j(3); L, W, form = K["pet"]; o = np.array(K["open"]) + j(5); put(*_petal(math.radians(az), L * (1 + j(.03)), W, form, o, (16, 34, 34 + j(6)), (.35, .5), K["ruff"], r, nu, nv, (0, 0, .015), .9, r.uniform(0, 6), j(.12)), 1, .05)
    L, W, form, o, m, cup, ruff = K["lip"]; put(*_petal(math.radians(270 + j(2)), L, W, form, np.array(o) + j(5), m, cup, ruff, r, nu + (2 if few else 4), nv + (2 if few else 4), (0, .02, .04), .5, r.uniform(0, 6)), 2, .10)
    P = np.array([[0, .015, -.02], [0, .03, .08], [0, .035, .17], [0, .01, .24], [0, -.012, .262]]); V, f, a, b = tube(P, np.array([.045, .042, .05, .052, .004]), 5 if few else 7); put([V * .55, V * .9, V], f, np.full(V[..., 0].size, .24), (a.ravel() - .5) * .3, 2, .05)
    return [np.concatenate(a) for a in A], np.concatenate(F), np.concatenate(UV), np.concatenate(D)
