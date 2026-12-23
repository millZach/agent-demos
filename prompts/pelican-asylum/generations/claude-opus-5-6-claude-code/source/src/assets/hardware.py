"""Leather straps, stitching, roller buckles and rivets, shared by the jacket and the sets."""

import numpy as np

from . import geo
from .geo import Builder, V, norm

LEATHER = V(0.046, 0.022, 0.012)
THREAD = V(0.170, 0.128, 0.074)


def strapping(wet=False):
    """Harness leather nobody has oiled for years: cracked across where it bends, rubbed to the suede along its
    edges, black with hands. 'fuv' on straps is (metres along, metres across, 1 in the middle to 2 at the edges); it is zero on anything else."""
    from . import mats
    key = 'strapping%d' % wet
    if key in _made:
        return _made[key]
    t = mats.Tree(key)
    M = t.math
    col, rest = t.attr('col').outputs['Color'], t.attr('rest').outputs['Vector']
    f = t.n('SeparateXYZ', None, Vector=t.attr('fuv').outputs['Vector'])
    along, across, strap = f.outputs['X'], f.outputs['Y'], M('MINIMUM', f.outputs['Z'], 1.0)
    warp = t.vmath('ADD', rest, t.vmath('MULTIPLY', t.noise(rest, 90.0), (0.006, 0.006, 0.006)))
    grain = t.ramp(t.voronoi(warp, 420.0, 'DISTANCE_TO_EDGE'), 0.0, 0.22)
    big, mid = t.noise(rest, 17.0, 7, 0.68), t.noise(rest, 64.0, 6, 0.70)
    # cracks: a net all over, and long ones straight across
    net = t.ramp(t.voronoi(warp, 260.0 if wet else 105.0, 'DISTANCE_TO_EDGE'), 0.0, 0.055, 1.0, 0.0)    # the bill's straps are seen from a hand away
    net = M('MULTIPLY', net, t.ramp(t.noise(rest, 33.0, 4), 0.42, 0.60))
    lay = t.n('CombineXYZ', None, X=M('MULTIPLY', along, 330.0), Y=M('MULTIPLY', across, 46.0), Z=M('MULTIPLY', mid, 1.4))
    split = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(lay, 1.0, 3, 0.55), 0.5)), 0.0, 0.034, 1.0, 0.0)
    split = M('MULTIPLY', M('MULTIPLY', split, strap), t.ramp(t.noise(rest, 21.0, 4), 0.38, 0.58))
    crack = M('MAXIMUM', M('MULTIPLY', net, 0.5 if wet else 0.7), split)
    wear = t.ramp(M('ADD', big, M('MULTIPLY', M('SUBTRACT', mid, 0.5), 0.6)), 0.54, 0.68)
    base = t.vmath('MULTIPLY', col, t.ramp(mid, 0.3, 0.7, 0.55, 1.35))
    base = t.mix(M('MULTIPLY', wear, 0.75), base, t.vmath('ADD', t.vmath('MULTIPLY', base, (1.9, 1.75, 1.55)), (0.016, 0.0095, 0.0040)))
    base = t.mix(M('MULTIPLY', t.ramp(t.noise(rest, 9.0, 8, 0.72), 0.44, 0.62), 0.62), base, (0.0085, 0.0060, 0.0042))
    base = t.mix(M('MULTIPLY', crack, 0.82), base, (0.0045, 0.0030, 0.0020))
    lip = M('MULTIPLY', t.ramp(split, 0.05, 0.45), t.ramp(split, 0.55, 0.95, 1.0, 0.0))
    base = t.mix(M('MULTIPLY', lip, 0.45), base, (0.095, 0.052, 0.026))
    if wet:
        rub = M('MULTIPLY', M('MULTIPLY', t.ramp(f.outputs['Z'], 1.72, 1.94), strap), t.ramp(t.noise(rest, 150.0, 5, 0.7), 0.40, 0.60))
        base = t.mix(M('MULTIPLY', rub, 0.60), base, (0.105, 0.058, 0.030))
    rough = M('ADD', t.ramp(mid, 0.3, 0.7, 0.36, 0.56), M('MULTIPLY', wear, 0.24))
    coat = 0.05
    if wet:                             # licked, dribbled on, never dry
        w = t.ramp(t.noise(rest, 40.0, 5, 0.65), 0.36, 0.56)
        base = t.vmath('MULTIPLY', base, t.ramp(w, 0.0, 1.0, 1.0, 0.55))
        rough = M('SUBTRACT', rough, M('MULTIPLY', w, 0.26))
        coat = M('MULTIPLY', w, 0.8)
    n1 = t.bump(grain, 0.0003 if wet else 0.0005, 0.7)
    n2 = t.bump(mid, 0.0009 if wet else 0.0016, 0.6, n1)
    n3 = t.bump(crack, -0.0005 if wet else -0.0011, 1.0, n2)
    t.surface(t.principled(Base_Color=base, Roughness=rough, Normal=n3, Coat_Weight=coat, Coat_Roughness=0.10,
                           Specular_IOR_Level=0.42))
    _made[key] = t.m
    return t.m


def rusty():
    """Buckles and rivets: a skin of old plating in the hollows, rust everywhere else, rubbed bright on a few edges."""
    from . import mats
    if 'rusty' in _made:
        return _made['rusty']
    t = mats.Tree('rusty_irons')
    M = t.math
    rest = t.attr('rest').outputs['Vector']
    a, b = t.noise(rest, 95.0, 8, 0.74), t.noise(rest, 380.0, 6, 0.74)
    m = M('ADD', a, M('MULTIPLY', M('SUBTRACT', b, 0.5), 0.35))
    rust = t.ramp(m, 0.36, 0.47)
    base = t.mix(rust, (0.165, 0.150, 0.130), t.mix(t.ramp(b, 0.36, 0.66), (0.020, 0.0085, 0.0050), (0.105, 0.040, 0.0145)))
    base = t.mix(M('MULTIPLY', t.ramp(t.noise(rest, 40.0, 5), 0.48, 0.66), 0.6), base, (0.014, 0.0085, 0.0055))
    t.surface(t.principled(Base_Color=base, Metallic=t.ramp(rust, 0.0, 1.0, 0.95, 0.08, False), Specular_IOR_Level=0.40,
                           Roughness=t.ramp(rust, 0.0, 1.0, 0.34, 0.82, False), Normal=t.bump(M('ADD', b, M('MULTIPLY', rust, 0.8)), 0.00075, 0.9)))
    _made['rusty'] = t.m
    return t.m


_made = {}


class Hardware:
    """One builder per material; `emit()` makes the objects. wet: this leather is in a bird's mouth."""

    def __init__(self, seed=5, wet=False):
        self.rng, self.wet = np.random.default_rng(seed), wet
        self.leather, self.thread, self.brass = Builder(), Builder(), Builder()

    def stitches(self, path, normal, length=0.0062, pitch=0.0095, radius=0.00075):
        s = geo.arclen(path)
        if s[-1] < pitch:
            return
        at = np.arange(pitch / 2, s[-1] - length / 2, pitch)
        at = at + self.rng.normal(0, pitch * 0.10, len(at))
        at = at[self.rng.random(len(at)) > 0.05]        # some have rotted through
        if len(at) < 2:
            return

        def sample(a, arr):
            return np.stack([np.interp(a, s, arr[:, k]) for k in range(3)], axis=1)

        length = length * self.rng.uniform(0.82, 1.12, (len(at), 1))
        a, b = sample(at - length[:, 0] / 2, path), sample(at + length[:, 0] / 2, path)
        n = norm(sample(at, normal))
        skew = norm(np.cross(b - a, n)) * self.rng.normal(0, radius * 0.55, (len(at), 1))
        a, b = a - skew, b + skew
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
        shade = (0.35 + 0.75 * self.rng.random(m))[:, None] * THREAD
        self.thread.add(verts.reshape(-1, 3), quads=quads.reshape(-1, 4), color=np.repeat(shade, 20, axis=0))

    def strap(self, path, normal, width=0.030, thick=0.0042, closed=False, stitch=True, color=LEATHER,
              holes=0):
        """A strap of harness leather lying on a surface: real thickness, rounded and nicked edges, a little cupped."""
        path, normal = np.asarray(path, float), norm(np.asarray(normal, float))
        if closed:
            path = np.vstack([path, path[:1]])
            normal = np.vstack([normal, normal[:1]])
        T = norm(np.gradient(path, axis=0))
        N = norm(normal - T * np.sum(normal * T, axis=1)[:, None])
        S = np.cross(N, T)
        w, t = width / 2, thick
        section = [(-0.96, 0.0), (-1.0, 0.22), (-1.0, 0.66), (-0.95, 0.90), (-0.85, 1.0), (-0.45, 0.97), (0.0, 0.95), (0.45, 0.97),
                   (0.85, 1.0), (0.95, 0.90), (1.0, 0.66), (1.0, 0.22), (0.96, 0.0), (0.0, -0.05)]
        s = geo.arclen(path)
        # the edges wander, and have been nicked and stretched at the holes
        e = np.stack([geo.noise(np.stack([s * 38.0, 0 * s + self.rng.uniform(0, 50)], 1), 1.0, k) for k in (5, 6)], 1) - 0.5
        nick = np.stack([geo.noise(np.stack([s * 160.0, 0 * s + self.rng.uniform(0, 50)], 1), 1.0, k) for k in (7, 8)], 1)
        e = 1 + e * 0.11 - 0.10 * np.clip((nick - 0.74) * 8, 0, 1)
        if closed:
            k = np.linspace(0, 1, len(s))[:, None]
            e = e * (1 - k ** 6) + e[:1] * k ** 6
        v = np.stack([path + S * (a * w * e[:, [0 if a < 0 else 1]]) + N * b * t for a, b in section], axis=1)
        top = np.array([b > 0.3 for _, b in section])
        v = v + N[:, None, :] * ((geo.noise(v, 140.0, 3) - 0.5) * 0.0011 + (geo.noise(v, 45.0, 13) - 0.5) * 0.0012 * top)[..., None]
        shade = (0.72 + 0.62 * geo.noise(v, 55.0, 4))[..., None] * np.asarray(color)
        for k in (1, 2, 3, 9, 10, 11):
            shade[:, k] *= 1.75
        m = len(section)
        fuv = np.stack([np.tile(s[:, None], (1, m)) + self.rng.uniform(0, 30), np.tile([a * w for a, _ in section], (len(s), 1)), np.tile([1 + abs(a) for a, _ in section], (len(s), 1))], -1)
        self.leather.add(v.reshape(-1, 3), quads=geo.grid_faces(len(path), m, True), color=shade.reshape(-1, 3), fuv=fuv.reshape(-1, 3))
        if not closed:
            for end, sign in ((0, -1), (len(path) - 1, 1)):
                c = len(v.reshape(-1, 3))
                ring = v[end]
                tip = path[end] + T[end] * sign * width * 0.22 + N[end] * t * 0.5
                tris = [(m, k, (k + 1) % m) for k in range(m)]
                self.leather.add(np.vstack([ring, tip]), tris=tris, color=np.asarray(color) * 1.5)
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
        """An iron roller buckle: frame, roller, bar, prong and a leather keeper, on a strap running along `tangent`."""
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
        pts = np.array(pts)
        pts = pts + (geo.noise(pts, 45.0, 14)[:, None] - 0.5) * n * 0.0030         # it has been trodden on
        self.wire(pts, 0.0028, closed=True, sides=10)
        self.wire(np.array([base - s * w, base, base + s * w]), 0.0020)
        roll = np.linspace(-1, 1, 9)[:, None] * s * (w - 0.0050) + base + t * l
        self.wire(roll, 0.0042 * (1 + 0.05 * np.sin(np.arange(9) * 2.4)), sides=14)
        prong = geo.catmull([base + n * 0.0015, base + t * l * 0.6 + n * 0.0052, base + t * (l + 0.003) + n * 0.0046], 10)
        self.wire(prong, np.linspace(0.0020, 0.0012, 10))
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
        v, q = geo.ellipsoid(p, (radius * 1.45, radius * 1.45, radius * 0.16), rot=rot, nu=8, nv=16)     # a washer
        self.brass.add(v + (geo.noise(v, 300.0, 15)[:, None] - 0.5) * n * radius * 0.2, q)
        v, q = geo.ellipsoid(p, (radius, radius, radius * 0.55), rot=rot, nu=10, nv=14)
        self.brass.add(v, q)

    def emit(self, name, parent=None):
        from . import mats
        out = []
        for key, B, mat in (('leather', self.leather, strapping(self.wet)), ('thread', self.thread,
                            mats.vcol('thread', 0.7, 900.0, 0.0003)), ('brass', self.brass, rusty())):
            if B.n:
                out.append(B.object('%s_%s' % (name, key), mat, parent))
        return out
