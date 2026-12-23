"""geo, with the slow parts done again in blocks and threads: same calls, same answers (noise, sampling and nearest
points come out the same to rounding), five to thirty times sooner. The bird modules do `from . import quick as geo`."""

import ctypes
import gc
import os
import weakref
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from .geo import *  # noqa: F401,F403



def _allocator():
    """Blender's malloc is Intel's TBB, which keeps whatever has been let go of, for ever: a bird is built out of ten times its own
    size in passing arrays, and half a gigabyte a bird stayed taken. Returns a function that makes it give all of that back."""
    try:
        path = next((l.split()[-1] for l in open('/proc/self/maps') if 'libtbbmalloc.so' in l), None)
        lib = ctypes.CDLL(path) if path else None
        lib.scalable_allocation_command.argtypes = (ctypes.c_int, ctypes.c_void_p)
        lib.scalable_allocation_mode.argtypes = (ctypes.c_int, ctypes.c_ssize_t)
        lib.scalable_allocation_mode(1, 512 << 20)              # TBBMALLOC_SET_SOFT_HEAP_LIMIT: above this it gives back as it goes
        return lambda: lib.scalable_allocation_command(0, None)          # TBBMALLOC_CLEAN_ALL_BUFFERS
    except (OSError, AttributeError, TypeError):                # not Linux, or built without it
        return lambda: None


_give_back = _allocator()


def tidy():
    """After building anything large: let go of what nothing needs. Blender's own leftovers go one by one (never orphans_purge: it
    takes the materials that mats.py keeps for the next bird)."""
    import bpy
    for tree in list(_grown):
        tree._tree = None
    _grown.clear()
    gc.collect()
    for kind in (bpy.data.meshes, bpy.data.hair_curves):
        for q in [q for q in kind if not q.users]:
            kind.remove(q)
    _give_back()


WORKERS = max(2, min(8, (os.cpu_count() or 4) // 2))
_pool = ThreadPoolExecutor(WORKERS)
BLOCK = 24576


def each(fn, items):
    """fn over items on threads (numpy lets go of the interpreter in anything large). Results in order."""
    items = list(items)
    if len(items) < 2:
        return [fn(q) for q in items]
    return list(_pool.map(fn, items))


def blocks(fn, n, out, size=BLOCK):
    """Fill out[a:b] = fn(a, b) for all of 0..n."""
    def work(a):
        b = min(a + size, n)
        out[a:b] = fn(a, b)
    each(work, range(0, n, size))
    return out


# ---------------------------------------------------------------- noise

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


def noise(p, scale=1.0, seed=0):
    """Value noise in [0, 1]. p: (..., 3) or (..., 2)."""
    p = np.asarray(p, float)
    if p.shape[-1] == 2:
        p = np.concatenate([p, np.zeros(p.shape[:-1] + (1,))], axis=-1)
    q = p.reshape(-1, 3)
    out = np.empty(len(q))
    blocks(lambda a, b: _value(q[a:b], scale, seed), len(q), out)
    return out.reshape(p.shape[:-1])


def fbm(p, scale=1.0, octaves=4, seed=0, gain=0.5):
    p = np.asarray(p, float)
    if p.shape[-1] == 2:
        p = np.concatenate([p, np.zeros(p.shape[:-1] + (1,))], axis=-1)
    q = p.reshape(-1, 3)

    def work(a, b):
        amp, s, tot, res = 1.0, scale, 0.0, 0.0
        for o in range(octaves):
            res = res + amp * _value(q[a:b], s, seed + o * 17)
            tot += amp
            amp *= gain
            s *= 2.03
        return res / tot
    return blocks(work, len(q), np.empty(len(q))).reshape(p.shape[:-1])


# ---------------------------------------------------------------- trees

_grown = weakref.WeakSet()              # every tree that stands; tidy() fells them, and one that is asked again grows again


class _Bvh:
    """A surface to shoot at: a mathutils BVHTree, made when it is first asked."""

    def __init__(self, v, tris):
        self.v, self.tris, self._tree = v, tris, None

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        if self._tree is None:
            tris = self.tris
            self._tree = BVHTree.FromPolygons(np.asarray(self.v, float).tolist(), tris.tolist() if hasattr(tris, 'tolist') else tris)
            _grown.add(self)
        return getattr(self._tree, name)


def bvh(v, tris):
    return _Bvh(v, tris)


def ray(tree, origin, direction, dist=10.0):
    hit, nor, idx, d = tree.ray_cast(tuple(origin), tuple(direction), dist)
    if hit is None:
        return None, None, None
    return np.array(hit), np.array(nor), d


def distances(tree, origins, directions, dist=10.0):
    """How far each ray goes before it meets the tree; nan where it does not."""
    cast = tree.ray_cast
    d = np.broadcast_to(directions, np.shape(origins))
    got = [cast(o, w, dist)[3] for o, w in zip(np.asarray(origins).tolist(), d.tolist())]
    return np.array([np.nan if q is None else q for q in got], float)


def crossing(tree, a, b):
    """Which of the segments a..b (m, 3) meet the tree."""
    d = b - a
    n = np.linalg.norm(d, axis=1)
    d = d / np.maximum(n, 1e-12)[:, None]
    cast = tree.ray_cast
    return np.array([k > 1e-6 and cast(o, w, k)[3] is not None for o, w, k in zip(a.tolist(), d.tolist(), n.tolist())], bool)


class _Near:
    """Points to find the nearest of: a few by brute force, many with a tree."""

    def __init__(self, v):
        self.v = np.array(v, float)
        self._tree = None

    def tree(self):
        if self._tree is None:
            t = KDTree(len(self.v))
            put = t.insert
            for i, p in enumerate(self.v.tolist()):
                put(p, i)
            t.balance()
            self._tree = t
            _grown.add(self)
        return self._tree

    def find(self, p):
        return self.tree().find(tuple(p))


def kd(v):
    return _Near(v)


def nearest_index(tree, pts):
    pts = np.asarray(pts, float).reshape(-1, 3)
    if isinstance(tree, _Near) and len(tree.v) <= 700:
        half = (tree.v ** 2).sum(axis=1) / 2
        T = tree.v.T
        return blocks(lambda a, b: np.argmin(half - pts[a:b] @ T, axis=1), len(pts), np.empty(len(pts), np.int64), 6144)
    find = (tree.tree() if isinstance(tree, _Near) else tree).find
    return np.array([find(p)[1] for p in pts.tolist()], np.int64)


def near_any(pts, verts, reach):
    """True for points that may be within `reach` of a vertex (never wrongly False): boxes, not distances."""
    lo = verts.min(axis=0) - 2.5 * reach
    size = np.floor((verts.max(axis=0) + 2.5 * reach - lo) / reach).astype(int) + 1
    grid = np.zeros(size, bool)
    i = np.floor((verts - lo) / reach).astype(int)
    grid[i[:, 0], i[:, 1], i[:, 2]] = True
    for ax in range(3):
        g = np.moveaxis(grid, ax, 0)
        grown = g.copy()
        grown[1:] |= g[:-1]
        grown[:-1] |= g[1:]
        grid = np.moveaxis(grown, 0, ax)
    j = np.floor((pts - lo) / reach).astype(int)
    inside = np.all((j >= 0) & (j < size), axis=1)
    out = np.zeros(len(pts), bool)
    j = j[inside]
    out[inside] = grid[j[:, 0], j[:, 1], j[:, 2]]
    return out


# ---------------------------------------------------------------- sampling

def _pairs(p, r):
    """All (i, j) with j < i and |p_i - p_j| < r_i."""
    level = np.floor(np.log2(r / r.min()) * 2.0 + 1e-9).astype(int)
    jobs = []
    for q in np.unique(level):
        mine = np.where(level == q)[0]
        cell = float(r[mine].max()) * 1.0001
        k = np.floor((p - p.min(axis=0)) / cell).astype(np.int64) + 1
        span = k.max(axis=0) + 2
        key = (k[:, 0] * span[1] + k[:, 1]) * span[2] + k[:, 2]
        order = np.argsort(key, kind='stable')
        jobs += [(mine, key, key[order], order, (dx * span[1] + dy) * span[2] + dz)
                 for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)]

    def work(job):
        mine, key, ks, order, off = job
        want = key[mine] + off
        a, b = np.searchsorted(ks, want, 'left'), np.searchsorted(ks, want, 'right')
        n = b - a
        hit = n > 0
        a, n, who = a[hit], n[hit], mine[hit]
        if not len(n):
            return np.zeros((2, 0), np.int64)
        i = np.repeat(who, n)
        at = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(a, n)
        j = order[at]
        s = j < i
        i, j = i[s], j[s]
        d = p[i] - p[j]
        s = np.einsum('ij,ij->i', d, d) < r[i] ** 2
        return np.stack([i[s], j[s]])
    return np.concatenate(each(work, jobs), axis=1)


def surface_sample(v, nor, tris, radius_fn, rng, density=9.0):
    """Poisson-disk points on a mesh. radius_fn(points) -> per point minimum spacing (m), 0 for none there."""
    a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    r = np.asarray(radius_fn((a + b + c) / 3), float)
    expect = area * density / np.maximum(r, 1e-4) ** 2
    expect[r <= 0] = 0
    count = np.floor(expect + rng.random(len(tris))).astype(int)
    idx = np.repeat(np.arange(len(tris)), count)
    if len(idx) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, int), np.zeros(0)
    idx = idx[rng.permutation(len(idx))]                    # first come, first served, from here on
    r1, r2 = np.sqrt(rng.random(len(idx))), rng.random(len(idx))
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)
    p = a[idx] * w[:, :1] + b[idx] * w[:, 1:2] + c[idx] * w[:, 2:]
    rr = r[idx]
    i, j = _pairs(p, rr)
    # a point stays if none that stayed before it is within its own spacing: settled in rounds
    state = np.zeros(len(p), np.int8)                       # 0 not known yet, 1 stays, 2 goes
    waiting = np.bincount(i, minlength=len(p))
    state[waiting == 0] = 1
    while len(i):
        gone = np.unique(i[state[j] == 1])
        state[gone] = 2
        left = (state[i] == 0) & (state[j] == 0)
        i, j = i[left], j[left]
        waiting = np.bincount(i, minlength=len(p))
        state[(state == 0) & (waiting == 0)] = 1
    keep = np.where(state == 1)[0]
    idx, w = idx[keep], w[keep]
    n = norm(nor[tris[idx, 0]] * w[:, :1] + nor[tris[idx, 1]] * w[:, 1:2] + nor[tris[idx, 2]] * w[:, 2:])  # noqa: F405
    return p[keep], n, tris[idx, np.argmax(w, axis=1)], rr[keep]
