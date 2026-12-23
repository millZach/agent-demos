"""Heavy cloth that has really been strapped down: a position-based solver on grids of points, in plain numpy.

Blender's cloth has no way to say "this belt is pulled tight over the cloth here", which is what makes a strait-
jacket look like one. Here a sheet is a grid with a pattern (rest lengths a little longer than what it covers), it
rests on a distance field of the body, straps hold it down from outside (caps) and seams or buckles pull it about
(pins). sew.py runs it once per jacket and keeps the result in cache/; nothing is simulated while the film renders.
"""

import numpy as np

from . import geo

F = np.float32


class Field:
    """Signed distance (negative inside) and outward direction round a closed mesh, on a grid."""

    def __init__(self, v, tris, step=0.007, margin=0.05, lo=None, hi=None):
        tree = geo.bvh(v, tris)
        self.step = step
        self.lo = (np.min(v, axis=0) if lo is None else np.asarray(lo, float)) - margin
        hi = (np.max(v, axis=0) if hi is None else np.asarray(hi, float)) + margin
        self.n = np.ceil((hi - self.lo) / step).astype(int) + 1
        ax = [self.lo[k] + np.arange(self.n[k]) * step for k in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing='ij'), axis=-1).reshape(-1, 3)
        d = np.empty(len(P), F)
        find = tree.find_nearest
        for i, p in enumerate(P.tolist()):
            hit, nor, _, dist = find(p)
            s = (p[0] - hit[0]) * nor[0] + (p[1] - hit[1]) * nor[1] + (p[2] - hit[2]) * nor[2]
            d[i] = dist if s >= 0 else -dist
        self._pack(self._signed(d.reshape(tuple(self.n))))

    def _signed(self, d):
        """The nearest face's side is wrong round a sharp rim, so flood in from outside instead: two neighbours on
        either side of the surface cannot both be further from it than half a step."""
        free = np.abs(d) > 0.55 * self.step
        out = np.zeros(d.shape, bool)
        for a in range(3):
            for e in (0, -1):
                np.moveaxis(out, a, 0)[e] = True
        out &= free & (d > 0)
        while True:
            q = out.copy()
            for a in range(3):
                u, w = np.moveaxis(q, a, 0), np.moveaxis(out, a, 0)
                u[1:] |= w[:-1]
                u[:-1] |= w[1:]
            q &= free
            if q.sum() == out.sum():
                break
            out = q
        return np.where(free, np.where(out, np.abs(d), -np.abs(d)), d)

    def _pack(self, d):
        g = np.stack(np.gradient(d, self.step), axis=-1)
        g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6)
        self.data = np.concatenate([d[..., None], g], axis=-1).astype(F).reshape(-1, 4)

    def union(self, other):
        """The nearer of this and another field, on this one's grid."""
        ax = [self.lo[k] + np.arange(self.n[k]) * self.step for k in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing='ij'), axis=-1).reshape(-1, 3)
        d, _ = other(P.astype(F))
        out = object.__new__(Field)
        out.step, out.lo, out.n = self.step, self.lo, self.n
        out._pack(np.minimum(self.data[:, 0], d).reshape(tuple(self.n)))
        return out

    def __call__(self, p):
        """(distance, outward direction) at points (m, 3)."""
        q = (p - self.lo.astype(F)) / F(self.step)
        top = (self.n - 1.001).astype(F)
        outside = np.maximum(np.maximum(-q, q - top), 0).max(axis=1) * F(self.step)
        q = np.clip(q, 0, top)
        i = q.astype(np.int32)
        f = q - i
        ny, nz = int(self.n[1]), int(self.n[2])
        base = (i[:, 0] * ny + i[:, 1]) * nz + i[:, 2]
        r = 0
        for dx in (0, 1):
            wx = f[:, 0] if dx else 1 - f[:, 0]
            for dy in (0, 1):
                wy = wx * (f[:, 1] if dy else 1 - f[:, 1])
                for dz in (0, 1):
                    w = wy * (f[:, 2] if dz else 1 - f[:, 2])
                    r = r + self.data[base + (dx * ny + dy) * nz + dz] * w[:, None]
        return r[:, 0] + outside, r[:, 1:]


class Strap:
    """A taut strap from outside: under it the cloth may stand no higher than the strap's inner face, and it curls
    up again beyond its edges. p: centre line (k, 3), n: outward normals, width in metres."""

    def __init__(self, p, n, width, closed=False, slope=1.3, reach=0.014, depth=0.05):
        self.p, self.n = np.asarray(p, F), geo.norm(np.asarray(n, float)).astype(F)
        q = np.vstack([p, p[:1]]) if closed else np.asarray(p)
        t = np.gradient(np.asarray(q, float), axis=0)[:len(p)]
        self.t = geo.norm(t).astype(F)
        self.s = np.cross(self.n, self.t).astype(F)
        self.half, self.slope, self.reach, self.depth, self.closed = width / 2, slope, reach, depth, closed
        self.on = None

    def touch(self, x):
        """Which points are near it, and which of its own points each is under."""
        lo, hi = self.p.min(0) - 0.05, self.p.max(0) + 0.05
        near = np.flatnonzero(np.all((x > lo) & (x < hi), axis=1))
        if not len(near):
            self.on = None
            return
        d = np.empty((len(near), len(self.p)), F)
        for a in range(0, len(near), 8000):
            d[a:a + 8000] = ((x[near[a:a + 8000], None] - self.p[None]) ** 2).sum(-1)
        k = d.argmin(1)
        off = np.abs(np.einsum('ij,ij->i', x[near] - self.p[k], self.s[k]))
        sel = off < self.half + self.reach + 0.01
        self.on = (near[sel], k[sel])

    def press(self, x, grip=0.0, prev=None):
        if self.on is None or not len(self.on[0]):
            return
        i, k = self.on
        d = x[i] - self.p[k]
        h = np.einsum('ij,ij->i', d, self.n[k])
        side = np.abs(np.einsum('ij,ij->i', d, self.s[k]))
        run = np.abs(np.einsum('ij,ij->i', d, self.t[k]))
        room = np.maximum(side - self.half, 0) * self.slope
        over = np.where((side < self.half + self.reach) & (h < self.depth) & (run < 0.02), np.maximum(h - room, 0), 0)
        x[i] -= self.n[k] * over[:, None]
        if grip and prev is not None:
            hold = (over > 0) & (side < self.half)
            j = i[hold]
            x[j] += (prev[j] - x[j]) * F(grip)


class Core:
    """The arm inside a sleeve: a flattened pad swept along a line, flat side down. x never goes inside it."""

    def __init__(self, line, T, N, half, thick, power=2.4):
        self.line, self.T, self.N = (np.asarray(a, F) for a in (line, T, N))
        self.A = np.cross(self.N, self.T).astype(F)
        self.half, self.thick, self.power = np.asarray(half, F), np.asarray(thick, F), power

    def push(self, x, rows, cols):
        """x: (rows*cols, 3), row i of the sleeve round about row i of the arm."""
        i = np.repeat(np.arange(rows), cols)
        d = x - self.line[i]
        run = np.einsum('ij,ij->i', d, self.T[i])
        step = np.linalg.norm(self.line[1] - self.line[0])
        i = np.clip(i + np.round(run / max(step, 1e-5)).astype(int), 0, rows - 1)
        d = x - self.line[i]
        a = np.einsum('ij,ij->i', d, self.A[i])
        h = np.einsum('ij,ij->i', d, self.N[i])
        w, t = self.half[i], self.thick[i] * 0.5
        u, v = a / w, (h - t) / t
        r = (np.abs(u) ** self.power + np.abs(v) ** self.power) ** (1 / self.power)
        inside = r < 1
        k = np.where(inside, 1 / np.maximum(r, 0.05), 1.0) - 1
        k = np.minimum(k, 1.5)
        x += self.A[i] * (a * k)[:, None] + self.N[i] * ((h - t) * k)[:, None]


def _pull(A, B, rest, ks, kc):
    d = B - A
    l = np.sqrt(np.einsum('...k,...k->...', d, d)) + F(1e-9)
    e = (l - rest) / l
    c = d * (np.where(e > 0, F(ks), F(kc)) * e * F(0.5))[..., None]
    A += c
    B -= c


class Sheet:
    """A grid of points (rows, cols, 3) and its pattern. wrap joins the last column to the first."""

    def __init__(self, x, wrap=True, ease=(1.0, 1.0), pattern=None, bends=((1, 0.35), (3, 0.12)), stretch=1.0,
                 squash=0.6, shear=0.18):
        self.x = np.asarray(x, F).copy()
        self.wrap = wrap
        q = self.x if pattern is None else np.asarray(pattern, F)
        L = lambda d: np.sqrt((d * d).sum(-1))
        ev, eu = (np.broadcast_to(np.asarray(e, F), q.shape[:2]) for e in ease)     # along rows' step, round
        self.down = L(q[1:] - q[:-1]) * ev[:-1]
        right = np.roll(q, -1, axis=1)
        self.round = L(right - q) * eu
        both = np.sqrt((ev ** 2 + eu ** 2) / 2)
        self.d1 = L(right[1:] - q[:-1]) * both[:-1]
        self.d2 = L(q[1:] - right[:-1]) * both[:-1]
        self.bends, self.stretch, self.squash, self.shear = bends, stretch, squash, shear

    def cloth(self):
        x, w = self.x, self.wrap
        nr, nc = x.shape[:2]
        for s in (0, 1):
            m = (nr - s) // 2 * 2
            _pull(x[s:s + m:2], x[s + 1:s + 1 + m:2], self.down[s:s + m:2][:m // 2], self.stretch, self.squash)
        for s in (0, 1):
            m = (nc - s) // 2 * 2
            _pull(x[:, s:s + m:2], x[:, s + 1:s + 1 + m:2], self.round[:, s:s + m:2][:, :m // 2], self.stretch,
                  self.squash)
        if w:
            _pull(x[:, nc - 1], x[:, 0], self.round[:, nc - 1], self.stretch, self.squash)
        last = nc if w else nc - 1
        for s in (0, 1):
            a = np.arange(s, nr - 1, 2)
            for d, way in ((self.d1, 1), (self.d2, 0)):
                R = np.roll(x, -1, axis=1)
                P, Q = (x[a], R[a + 1]) if way else (R[a], x[a + 1])
                P0, Q0 = P.copy(), Q.copy()
                _pull(P0, Q0, d[a], self.shear, self.shear)
                dP, dQ = P0 - P, Q0 - Q
                dP[:, last:], dQ[:, last:] = 0, 0
                if way:
                    x[a] += dP
                    x[a + 1] += np.roll(dQ, 1, axis=1)
                else:
                    x[a] += np.roll(dP, 1, axis=1)
                    x[a + 1] += dQ
        for stride, k in self.bends:
            if nr > 2 * stride:
                L = (x[2 * stride:] + x[:-2 * stride]) * F(0.5) - x[stride:-stride]
                L *= F(k * 0.33)
                x[stride:-stride] += L
                x[2 * stride:] -= L * F(0.5)
                x[:-2 * stride] -= L * F(0.5)
            if w:
                L = ((np.roll(x, -stride, 1) + np.roll(x, stride, 1)) * F(0.5) - x) * F(k * 0.33)
                x += L - (np.roll(L, stride, 1) + np.roll(L, -stride, 1)) * F(0.5)
            elif nc > 2 * stride:
                L = ((x[:, 2 * stride:] + x[:, :-2 * stride]) * F(0.5) - x[:, stride:-stride]) * F(k * 0.33)
                x[:, stride:-stride] += L
                x[:, 2 * stride:] -= L * F(0.5)
                x[:, :-2 * stride] -= L * F(0.5)


def settle(sheet, field=None, gap=0.003, straps=(), core=None, pins=None, steps=60, iters=12, dt=1 / 40, gravity=9.8,
           drag=0.10, friction=0.35, push=None, ceiling=None, say=None):
    """Let a sheet come to rest. pins: fn(k) -> (index array, targets, strength 0..1) with k going 0 to 1 over the
    run. push: (m, 3) metres per second squared, extra force. ceiling: per point, the most it may stand off the
    field (np.inf for free)."""
    x = sheet.x
    shape = x.shape
    flat = x.reshape(-1, 3)
    vel = np.zeros_like(flat)
    g = np.array((0, 0, -gravity), F) if push is None else np.array((0, 0, -gravity), F) + np.asarray(push, F)
    for step in range(steps):
        k = step / max(steps - 1, 1)
        prev = flat.copy()
        flat += vel * F(dt) + g * F(dt * dt)
        if step % 4 == 0:
            for s in straps:
                s.touch(flat)
        pinned = pins(k) if pins else None
        for it in range(iters):
            sheet.cloth()
            if core is not None:
                core.push(flat, shape[0], shape[1])
            if ceiling is not None and field is not None:
                d, n = field(flat)
                over = np.maximum(d - ceiling, 0)
                flat -= n * (np.minimum(over, 0.004) * 0.5)[:, None]
            for s in straps:
                s.press(flat, 0.04 if it == iters - 1 else 0.0, prev)
            if field is not None and (it % 2 == 1 or it == iters - 1):
                d, n = field(flat)
                sunk = np.maximum(gap - d, 0)
                flat += n * np.minimum(sunk, 0.012)[:, None]
                if it == iters - 1 and friction:
                    hold = d < gap + 0.0015
                    move = flat[hold] - prev[hold]
                    along = move - n[hold] * np.einsum('ij,ij->i', move, n[hold])[:, None]
                    flat[hold] -= along * F(friction)
            if pinned is not None:
                i, to, w = pinned
                flat[i] += (np.asarray(to, F) - flat[i]) * np.asarray(w, F).reshape(-1, 1)
        vel = (flat - prev) / F(dt) * F(1 - drag)
        speed = np.linalg.norm(vel, axis=1, keepdims=True)
        vel *= np.minimum(1, 1.2 / np.maximum(speed, 1e-6))
        if not np.isfinite(flat).all():
            raise RuntimeError('the cloth blew up at step %d' % step)
    if say:
        print('built %s settled: moving %.4f m/s, highest %.3f' % (say, float(np.median(np.linalg.norm(vel, axis=1))),
                                                                  float(np.percentile(np.linalg.norm(vel, axis=1), 98))),
              flush=True)
    return x


def pressed(x, straps, field, gap):
    """Settled cloth with straps drawn down over it: under each it goes no higher than the strap, rising again to
    either side; and it never goes into what is beneath."""
    shape = x.shape
    flat = np.asarray(x, F).reshape(-1, 3).copy()
    for s in straps:
        s.touch(flat)
        for _ in range(3):
            s.press(flat)
            d, n = field(flat)
            flat += n * np.clip(gap - d, 0, 0.02)[:, None]
    return flat.reshape(shape)


def finer(x, wrap=True, rows=None, cols=None):
    """The same surface on a denser grid (Catmull-Rom in both directions)."""
    x = np.asarray(x, float)

    def along(a, n, loop):
        m = len(a)
        q = np.arange(n) * (m / n) if loop else np.linspace(0, m - 1, n)
        i = np.floor(q).astype(int)
        f = (q - i).reshape((-1,) + (1,) * (a.ndim - 1))
        at = (lambda k: a[k % m]) if loop else (lambda k: a[np.clip(k, 0, m - 1)])
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2
                      + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)

    y = along(x, rows or len(x), False)
    return np.swapaxes(along(np.swapaxes(y, 0, 1), cols or x.shape[1], wrap), 0, 1)


def normals(x, wrap=True):
    """Unit normals of a grid; the sign is the caller's to check."""
    du = np.gradient(x, axis=0)
    if wrap:
        dv = np.roll(x, -1, 1) - np.roll(x, 1, 1)
    else:
        dv = np.gradient(x, axis=1)
    return geo.norm(np.cross(du, dv))
