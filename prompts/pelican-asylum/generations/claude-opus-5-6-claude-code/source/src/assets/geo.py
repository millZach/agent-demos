"""Geometry kit: splines, lofts, fast mesh creation, surface sampling, noise.

Everything is numpy, in metres, Z up. Nothing here knows about pelicans.
"""

import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

TAU = math.pi * 2


def V(*a):
    return np.array(a, dtype=np.float64)


def norm(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- curves

def catmull(points, n, sharp=False):
    """Catmull-Rom through `points`, resampled to n points evenly by arc length."""
    p = np.asarray(points, float)
    if len(p) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return p[0] + (p[1] - p[0]) * t
    ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    dense = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t = np.linspace(0, 1, 60, endpoint=False)[:, None]
        dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                            + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    dense.append(p[-1:])
    d = np.vstack(dense)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, d[:, k]) for k in range(d.shape[1])], axis=1)


def arclen(p):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def profile(table, s):
    """Monotone cubic (PCHIP) interpolation of every column of `table` (first column = s)."""
    t = np.asarray(table, float)
    x = t[:, 0]
    s = np.clip(np.asarray(s, float), x[0], x[-1])
    out = []
    for k in range(1, t.shape[1]):
        y = t[:, k]
        h = np.diff(x)
        d = np.diff(y) / h
        m = np.zeros_like(y)
        m[0], m[-1] = d[0], d[-1]
        for i in range(1, len(x) - 1):
            if d[i - 1] * d[i] > 0:
                w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        i = np.clip(np.searchsorted(x, s, side='right') - 1, 0, len(x) - 2)
        hh = h[i]
        u = (s - x[i]) / hh
        u2, u3 = u * u, u * u * u
        out.append((2 * u3 - 3 * u2 + 1) * y[i] + (u3 - 2 * u2 + u) * hh * m[i]
                   + (-2 * u3 + 3 * u2) * y[i + 1] + (u3 - u2) * hh * m[i + 1])
    return out


def frames(pts, up=(0, 0, 1)):
    """Parallel-transport frames. Returns T (along), N (up-ish), S = N x T (left)."""
    pts = np.asarray(pts, float)
    T = norm(np.gradient(pts, axis=0))
    N = np.zeros_like(pts)
    n = np.asarray(up, float)
    for i in range(len(pts)):
        n = n - T[i] * np.dot(n, T[i])
        ln = np.linalg.norm(n)
        if ln < 1e-6:
            n = np.cross(T[i], (1.0, 0, 0))
            ln = np.linalg.norm(n)
        n = n / ln
        N[i] = n
    return T, N, np.cross(N, T)


# ---------------------------------------------------------------- topology

def grid_faces(nu, nv, wrap_v=False, base=0, flip=False):
    """Quads over a (nu, nv) vertex grid stored row-major (u rows of v)."""
    i = np.arange(nu - 1)[:, None]
    cols = nv if wrap_v else nv - 1
    j = np.arange(cols)[None, :]
    j2 = (j + 1) % nv
    a = i * nv + j
    b = i * nv + j2
    c = (i + 1) * nv + j2
    d = (i + 1) * nv + j
    f = np.stack([a, b, c, d], axis=-1).reshape(-1, 4) + base
    if flip:
        f = f[:, ::-1]
    return f


class Builder:
    """Accumulates pieces into one mesh with per-vertex colour."""

    def __init__(self):
        self.v, self.c, self.f4, self.f3, self.x = [], [], [], [], []
        self.n = 0

    def add(self, verts, quads=None, tris=None, color=(0.5, 0.5, 0.5), fuv=None):
        verts = np.asarray(verts, float).reshape(-1, 3)
        m = len(verts)
        col = np.asarray(color, float)
        if col.ndim == 1:
            col = np.broadcast_to(col, (m, 3))
        self.v.append(verts)
        self.c.append(col.reshape(m, 3))
        if quads is not None and len(quads):
            self.f4.append(np.asarray(quads, np.int64) + self.n)
        if tris is not None and len(tris):
            self.f3.append(np.asarray(tris, np.int64) + self.n)
        if fuv is not None:
            self.x.append((self.n, np.asarray(fuv, np.float32)))
        self.n += m
        return self

    def fuv(self):
        """Feather coordinates (barb number, distance out along the barb, a random number); zero elsewhere."""
        out = np.zeros((self.n, 3), np.float32)
        for at, x in self.x:
            out[at:at + len(x)] = x
        return out

    def arrays(self):
        v = np.vstack(self.v) if self.v else np.zeros((0, 3))
        c = np.vstack(self.c) if self.c else np.zeros((0, 3))
        f4 = np.vstack(self.f4) if self.f4 else np.zeros((0, 4), np.int64)
        f3 = np.vstack(self.f3) if self.f3 else np.zeros((0, 3), np.int64)
        return v, c, f4, f3

    def object(self, name, mat=None, parent=None, smooth=True, coll=None):
        v, c, f4, f3 = self.arrays()
        return mesh_obj(name, v, f4, f3, color=c, mat=mat, parent=parent, smooth=smooth, coll=coll,
                        attrs={'fuv': (self.fuv(), 'FLOAT_VECTOR')} if self.x else None)


def loft(centers, N, S, ry, rt, rb, ntheta=48, caps=True, power=1.0, displace=None):
    """Tube along `centers` with elliptical sections: half width ry, top rt, bottom rb.

    Returns (verts, quads, tris, s_index, theta). theta = 0 is the left side, pi/2 the top.
    """
    n = len(centers)
    th = np.linspace(0, TAU, ntheta, endpoint=False)
    ct, st = np.cos(th), np.sin(th)
    cp = np.sign(ct) * np.abs(ct) ** power
    sp = np.sign(st) * np.abs(st) ** power
    ry = np.broadcast_to(ry, (n,))
    rt = np.broadcast_to(rt, (n,))
    rb = np.broadcast_to(rb, (n,))
    rz = np.where(st[None, :] > 0, rt[:, None], rb[:, None])
    v = centers[:, None, :] + S[:, None, :] * (ry[:, None] * cp)[..., None] \
        + N[:, None, :] * (rz * sp[None, :])[..., None]
    if displace is not None:
        d = displace(np.arange(n)[:, None] * np.ones((1, ntheta)), np.ones((n, 1)) * th[None, :])
        rad = norm(v - centers[:, None, :])
        v = v + rad * d[..., None]
    v = v.reshape(-1, 3)
    q = grid_faces(n, ntheta, wrap_v=True)
    tris = []
    if caps:
        T = norm(np.gradient(centers, axis=0))
        i0 = len(v)
        c0 = centers[0] - T[0] * min(ry[0], rt[0]) * 0.5
        c1 = centers[-1] + T[-1] * min(ry[-1], rt[-1]) * 0.5
        v = np.vstack([v, c0, c1])
        last = (n - 1) * ntheta
        for j in range(ntheta):
            k = (j + 1) % ntheta
            tris.append((i0, k, j))
            tris.append((i0 + 1, last + j, last + k))
    si = np.repeat(np.arange(n), ntheta)
    return v, q, np.array(tris, np.int64).reshape(-1, 3), si, np.tile(th, n)


def tube(path, radius, sides=10, caps=True, up=(0, 0, 1)):
    """Round tube along a path with per-point radius."""
    path = np.asarray(path, float)
    T, N, S = frames(path, up)
    r = np.broadcast_to(radius, (len(path),)).astype(float)
    v, q, t, _, _ = loft(path, N, S, r, r, r, sides, caps)
    return v, q, t


def ellipsoid(center, radii, rot=None, nu=24, nv=32):
    u = np.linspace(-math.pi / 2, math.pi / 2, nu)
    w = np.linspace(0, TAU, nv, endpoint=False)
    uu, ww = np.meshgrid(u, w, indexing='ij')
    p = np.stack([np.cos(uu) * np.cos(ww), np.cos(uu) * np.sin(ww), np.sin(uu)], axis=-1)
    p = p.reshape(-1, 3) * np.asarray(radii, float)
    if rot is not None:
        p = p @ np.asarray(rot).T
    return p + np.asarray(center, float), grid_faces(nu, nv, wrap_v=True)


def box(center, size, rot=None):
    x, y, z = np.asarray(size, float) / 2
    v = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                  (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)])
    if rot is not None:
        v = v @ np.asarray(rot).T
    q = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return v + np.asarray(center, float), q


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([(1, 0, 0), (0, c, -s), (0, s, c)], float)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([(c, 0, s), (0, 1, 0), (-s, 0, c)], float)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([(c, -s, 0), (s, c, 0), (0, 0, 1)], float)


# ---------------------------------------------------------------- Blender objects

def link(obj, coll=None, parent=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, parent=None, coll=None):
    return link(bpy.data.objects.new(name, None), coll, parent)


def set_attr(me, name, data, kind):
    a = me.attributes.get(name) or me.attributes.new(name, kind, 'POINT')
    if kind == 'FLOAT_COLOR':
        d = np.ones((len(data), 4), np.float32)
        d[:, :data.shape[1]] = data
        a.data.foreach_set('color', d.ravel())
    elif kind == 'FLOAT_VECTOR':
        a.data.foreach_set('vector', np.asarray(data, np.float32).ravel())
    else:
        a.data.foreach_set('value', np.asarray(data, np.float32).ravel())


def mesh_obj(name, v, f4=None, f3=None, color=None, mat=None, parent=None, smooth=True,
             coll=None, rest=True, attrs=None):
    f4 = np.zeros((0, 4), np.int64) if f4 is None else np.asarray(f4, np.int64).reshape(-1, 4)
    f3 = np.zeros((0, 3), np.int64) if f3 is None else np.asarray(f3, np.int64).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    loops = np.concatenate([f4.ravel(), f3.ravel()]).astype(np.int32)
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    nf = len(f4) + len(f3)
    me.polygons.add(nf)
    starts = np.concatenate([np.arange(len(f4)) * 4, len(f4) * 4 + np.arange(len(f3)) * 3]).astype(np.int32)
    me.polygons.foreach_set('loop_start', starts)
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    else:
        me.shade_flat()          # new meshes are smooth by default, which pillowed every tile
    if color is not None:
        set_attr(me, 'col', np.asarray(color, float), 'FLOAT_COLOR')
    if rest:
        set_attr(me, 'rest', np.asarray(v, float), 'FLOAT_VECTOR')
    for k, (data, kind) in (attrs or {}).items():
        set_attr(me, k, data, kind)
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    return link(ob, coll, parent)


def set_verts(ob, v):
    ob.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
    ob.data.update()


def mesh_arrays(me):
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    nor = np.empty(n * 3, np.float32)
    me.vertex_normals.foreach_get('vector', nor)
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tri)
    return co.reshape(-1, 3).astype(float), nor.reshape(-1, 3).astype(float), tri.reshape(-1, 3)


def voxel_union(builder, voxel=0.006, smooth_iters=6, smooth_factor=0.6):
    """Fuse closed pieces into one watertight skin. Returns verts, normals, tris."""
    v, _, f4, f3 = builder.arrays()
    ob = mesh_obj('_union', v, f4, f3, rest=False)
    mod = ob.modifiers.new('r', 'REMESH')
    mod.mode = 'VOXEL'
    mod.voxel_size = voxel
    mod.adaptivity = 0.0
    sm = ob.modifiers.new('s', 'SMOOTH')
    sm.iterations = smooth_iters
    sm.factor = smooth_factor
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    out = mesh_arrays(me)
    ev.to_mesh_clear()
    data = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(data)
    return out


def vertex_normals(v, tris):
    fn = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, tris[:, k], fn)
    return norm(n)


def bvh(v, tris):
    return BVHTree.FromPolygons([Vector(p) for p in v], [tuple(int(i) for i in t) for t in tris])


def ray(tree, origin, direction, dist=10.0):
    hit, nor, idx, d = tree.ray_cast(Vector(origin), Vector(direction), dist)
    if hit is None:
        return None, None, None
    return np.array(hit), np.array(nor), d


def kd(v):
    t = KDTree(len(v))
    for i, p in enumerate(v):
        t.insert(p, i)
    t.balance()
    return t


def nearest_index(tree, pts):
    return np.array([tree.find(p)[1] for p in pts], np.int64)


# ---------------------------------------------------------------- sampling

def surface_sample(v, nor, tris, radius_fn, rng, density=9.0):
    """Poisson-disk points on a mesh. radius_fn(points) -> per point minimum spacing (m)."""
    a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    cen = (a + b + c) / 3
    r = np.asarray(radius_fn(cen), float)
    expect = area * density / np.maximum(r, 1e-4) ** 2
    expect[r <= 0] = 0
    count = np.floor(expect + rng.random(len(tris))).astype(int)
    idx = np.repeat(np.arange(len(tris)), count)
    if len(idx) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, int), np.zeros(0)
    r1 = np.sqrt(rng.random(len(idx)))
    r2 = rng.random(len(idx))
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)
    p = (a[idx] * w[:, :1] + b[idx] * w[:, 1:2] + c[idx] * w[:, 2:])
    n = norm(nor[tris[idx, 0]] * w[:, :1] + nor[tris[idx, 1]] * w[:, 1:2] + nor[tris[idx, 2]] * w[:, 2:])
    near = tris[idx, np.argmax(w, axis=1)]
    rr = r[idx]
    order = rng.permutation(len(p))
    cell = max(float(rr.max()), 1e-3)
    grid = {}
    keep = []
    keys = np.floor(p / cell).astype(int)
    pl = p.tolist()
    for i in order.tolist():
        x, y, z = pl[i]
        kx, ky, kz = keys[i]
        ri = rr[i] ** 2
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for (qx, qy, qz) in grid.get((kx + dx, ky + dy, kz + dz), ()):
                        if (qx - x) ** 2 + (qy - y) ** 2 + (qz - z) ** 2 < ri:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault((kx, ky, kz), []).append((x, y, z))
            keep.append(i)
    keep = np.array(keep, int)
    return p[keep], n[keep], near[keep], rr[keep]


# ---------------------------------------------------------------- lettering

def text_mesh(body, size, align='CENTER', line=1.1, max_edge=0.006):
    """Flat lettering in the XY plane (built-in font), finely triangulated so it can be draped."""
    import bmesh

    cu = bpy.data.curves.new('_text', 'FONT')
    cu.body, cu.size, cu.space_line = body, size, line
    cu.align_x, cu.align_y = align, 'CENTER'
    ob = link(bpy.data.objects.new('_text', cu))
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(6):
        long = [e for e in bm.edges if e.calc_length() > max_edge]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    v = np.array([p.co[:] for p in bm.verts], float).reshape(-1, 3)
    t = np.array([[p.index for p in f.verts] for f in bm.faces], np.int64).reshape(-1, 3)
    bm.free()
    return v, t


# ---------------------------------------------------------------- noise

def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 1274126177 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF) / float(0xFFFFFF)


# The lattice hash above in 32-bit steps, all eight corners sharing their work: the same values to 2e-7, 4 to 26 times sooner.
_A, _B, _C, _S = (np.uint32(k) for k in (374761393, 668265263, 1274126177, 1442695041))
_13, _16, _LOW = np.uint32(13), np.uint32(16), np.uint32(0xFFFFFF)


def _value(p, scale, seed):
    p = p * scale
    i = np.floor(p)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    i = i.astype(np.int64).astype(np.uint32)
    s = np.uint32((int(seed) * 1442695041) & 0xFFFFFFFF)
    x0, y0, z0 = i[:, 0] * _A + s, i[:, 1] * _B, i[:, 2] * _C

    def at(h):
        h ^= h >> _13
        h *= _C
        h ^= h >> _16
        h &= _LOW
        return h.astype(np.float32)
    fz = f[:, 2]
    side = []
    for dx in (0, 1):
        xs = x0 + _A if dx else x0
        rows = []
        for dy in (0, 1):
            xy = xs + y0
            if dy:
                xy += _B
            xy += z0
            a = at(xy.copy())
            xy += _C
            b = at(xy)
            b -= a
            b *= fz
            a += b
            rows.append(a)
        rows[1] -= rows[0]
        rows[1] *= f[:, 1]
        rows[0] += rows[1]
        side.append(rows[0])
    side[1] -= side[0]
    side[1] *= f[:, 0]
    side[0] += side[1]
    return side[0] * np.float32(1.0 / 0xFFFFFF)


_BLOCK = 24576
_threads = None


def noise(p, scale=1.0, seed=0):
    """Value noise in [0, 1]. p: (..., 3) or (..., 2)."""
    global _threads
    p = np.asarray(p, float)
    if p.shape[-1] == 2:
        p = np.concatenate([p, np.zeros(p.shape[:-1] + (1,))], axis=-1)
    q = p.reshape(-1, 3)
    n, out = len(q), np.empty(len(q))

    def work(at):
        out[at:at + _BLOCK] = _value(q[at:at + _BLOCK], scale, seed)
    if n <= _BLOCK:
        work(0)
    else:
        if _threads is None:
            from concurrent.futures import ThreadPoolExecutor
            _threads = ThreadPoolExecutor(6)
        list(_threads.map(work, range(0, n, _BLOCK)))
    return out.reshape(p.shape[:-1])[()]                    # a plain number for a single point


def fbm(p, scale=1.0, octaves=4, seed=0, gain=0.5):
    a, s, tot, res = 1.0, scale, 0.0, 0
    for o in range(octaves):
        res = res + a * noise(p, s, seed + o * 17)
        tot += a
        a *= gain
        s *= 2.03
    return res / tot
