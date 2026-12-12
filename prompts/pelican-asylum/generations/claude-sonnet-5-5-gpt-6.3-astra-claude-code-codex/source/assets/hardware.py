"""Leather straps, stitching, buckles and rivets, shared by the jacket and the sets."""

import numpy as np

from . import geo
from .geo import Builder, V, norm

LEATHER = V(0.088, 0.036, 0.014)
THREAD = V(0.50, 0.38, 0.19)


class Hardware:
    """One builder per material; `emit()` makes the objects."""

    def __init__(self, seed=5):
        self.rng = np.random.default_rng(seed)
        self.leather, self.thread, self.brass = Builder(), Builder(), Builder()

    def stitches(self, path, normal, length=0.0062, pitch=0.0095, radius=0.00075):
        s = geo.arclen(path)
        if s[-1] < pitch:
            return
        at = np.arange(pitch / 2, s[-1] - length / 2, pitch)
        at = at + self.rng.normal(0, pitch * 0.07, len(at))

        def sample(a, arr):
            return np.stack([np.interp(a, s, arr[:, k]) for k in range(3)], axis=1)

        a, b = sample(at - length / 2, path), sample(at + length / 2, path)
        n = norm(sample(at, normal))
        mid = (a + b) / 2 + n * radius * 0.9
        side = norm(np.cross(b - a, n))
        ring = np.stack([side * radius, n * radius, -side * radius, -n * radius * 0.5], axis=1)
        stations = ((a, 0.35), (a * 0.7 + mid * 0.3, 1.0), (mid, 1.05), (b * 0.7 + mid * 0.3, 1.0), (b, 0.35))
        verts = np.stack([p[:, None, :] + ring * r for p, r in stations], axis=1)    # (m, 5, 4, 3)
        m = len(at)
        base = np.arange(m)[:, None, None] * 20
        i = np.arange(4)[None, :, None] * 4
        j = np.arange(4)[None, None, :]
        j2 = (j + 1) % 4
        quads = np.stack([base + i + j, base + i + j2, base + i + 4 + j2, base + i + 4 + j], axis=-1)
        shade = (0.75 + 0.5 * self.rng.random(m))[:, None] * THREAD
        self.thread.add(verts.reshape(-1, 3), quads=quads.reshape(-1, 4), color=np.repeat(shade, 20, axis=0))

    def strap(self, path, normal, width=0.030, thick=0.0042, closed=False, stitch=True, color=LEATHER,
              holes=0):
        """Flat ribbon with a bevelled section lying on a surface."""
        path, normal = np.asarray(path, float), norm(np.asarray(normal, float))
        if closed:
            path = np.vstack([path, path[:1]])
            normal = np.vstack([normal, normal[:1]])
        T = norm(np.gradient(path, axis=0))
        N = norm(normal - T * np.sum(normal * T, axis=1)[:, None])
        S = np.cross(N, T)
        w, t = width / 2, thick
        section = [(-w, 0.0), (-w, t * 0.62), (-w * 0.86, t), (0.0, t * 1.08), (w * 0.86, t), (w, t * 0.62),
                   (w, 0.0), (0.0, -0.0004)]
        v = np.stack([path + S * a + N * b for a, b in section], axis=1)
        v = v + N[:, None, :] * ((geo.noise(v, 140.0, 3) - 0.5) * 0.0009)[..., None]
        shade = (0.72 + 0.62 * geo.noise(v, 55.0, 4))[..., None] * np.asarray(color)
        for k in (1, 2, 4, 5):
            shade[:, k] *= 1.45
        m = len(section)
        self.leather.add(v.reshape(-1, 3), quads=geo.grid_faces(len(path), m, True), color=shade.reshape(-1, 3))
        if not closed:
            for end, sign in ((0, -1), (len(path) - 1, 1)):
                c = len(v.reshape(-1, 3))
                ring = v[end]
                tip = path[end] + T[end] * sign * width * 0.22 + N[end] * t * 0.5
                tris = [(m, k, (k + 1) % m) for k in range(m)]
                self.leather.add(np.vstack([ring, tip]), tris=tris, color=np.asarray(color))
        if stitch:
            for off in (-w + 0.0042, w - 0.0042):
                self.stitches(path + S * off + N * (t * 1.0), N)
        if holes:
            s = geo.arclen(path)
            for k in range(holes):
                a = s[-1] - 0.012 - k * 0.011
                p = np.array([np.interp(a, s, path[:, i]) for i in range(3)])
                n = np.array([np.interp(a, s, N[:, i]) for i in range(3)])
                v2, q2 = geo.ellipsoid(p + n * (t * 1.05), (0.0021, 0.0021, 0.0011), nu=6, nv=10)
                self.leather.add(v2, q2, color=(0.004, 0.002, 0.001))

    def wire(self, path, radius, closed=False, sides=8, builder=None):
        path = np.asarray(path, float)
        if closed:
            path = np.vstack([path, path[:2]])
        v, q, t = geo.tube(path, radius, sides, caps=not closed)
        (builder or self.brass).add(v, q, t)

    def buckle(self, p, tangent, normal, width=0.030, length=0.030):
        """Brass frame, bar, prong and a leather keeper, sitting on a strap running along `tangent`."""
        t = norm(np.asarray(tangent, float))
        n = np.asarray(normal, float)
        n = norm(n - t * np.dot(n, t))
        s = np.cross(n, t)
        w, l = width / 2 + 0.0052, length / 2
        base = p + n * 0.0066
        pts = []
        for cx, cy, a0 in ((l, w, 0.0), (-l, w, 0.5), (-l, -w, 1.0), (l, -w, 1.5)):
            for a in np.linspace(0, 0.5, 7):
                ang = (a0 + a) * np.pi
                r = 0.0062
                x = cx - np.sign(cx) * r + np.cos(ang) * r
                y = cy - np.sign(cy) * r + np.sin(ang) * r
                pts.append(base + t * x + s * y)
        self.wire(np.array(pts), 0.0026, closed=True)
        self.wire(np.array([base - s * w, base, base + s * w]), 0.0019)
        prong = geo.catmull([base + n * 0.0015, base + t * l * 0.6 + n * 0.0042, base + t * (l + 0.002) + n * 0.0022], 10)
        self.wire(prong, np.linspace(0.0017, 0.0009, 10))
        for k in (-1, 1):
            self.rivet(base - t * (l + 0.012) + s * k * width * 0.26, n, 0.0032)
        keep = []
        c = p - t * (length * 1.15)
        for a, b in ((-w, 0.001), (-w * 0.9, 0.0092), (0, 0.0100), (w * 0.9, 0.0092), (w, 0.001)):
            keep.append(c + s * a * 0.88 + n * b)
        keep = geo.catmull(keep, 16)
        self.strap(keep, np.tile(n, (16, 1)), width=0.011, thick=0.0026, stitch=False)

    def rivet(self, p, normal, radius=0.0036):
        n = norm(np.asarray(normal, float))
        u = norm(np.cross(n, (0.31, 0.77, 0.55)))
        rot = np.stack([u, np.cross(n, u), n], axis=1)
        v, q = geo.ellipsoid(p, (radius, radius, radius * 0.55), rot=rot, nu=10, nv=14)
        self.brass.add(v, q)

    def emit(self, name, parent=None):
        from . import mats
        out = []
        for key, B, mat in (('leather', self.leather, mats.leather()), ('thread', self.thread,
                            mats.vcol('thread', 0.7, 900.0, 0.0003)), ('brass', self.brass, mats.brass())):
            if B.n:
                out.append(B.object('%s_%s' % (name, key), mat, parent))
        return out
