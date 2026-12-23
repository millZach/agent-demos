"""An old asylum straitjacket on a bird, and the muzzle harness that holds its bill shut.

The cloth is heavy cotton duck and it has really been strapped down: sew.py cuts a pattern a little larger than the
body, lays it over the actual skin, pulls the belts tight, puts a flattened arm in each sleeve, crosses them on the
breast and lets it all settle (tailor.py). The result is kept in cache/<KEY>.npz and only loaded here, then given
seams, stitching, patches, straps and forty years of filth. After changing a pattern:
    blender -b --factory-startup -P sew.py -- new old        (CPU, about two minutes each)
"""

from assets.hide import hide as _hide
import math
import os

import bpy
import numpy as np

from . import geo, mats, tailor
from .geo import V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware

CANVAS = V(0.445, 0.410, 0.325)
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')
SKIN_GAP, PLUME_GAP = 0.0040, 0.0090        # how far the cloth stands off the skin: under a strap, and over feathers


def _blur(a, k=1):
    for _ in range(k):
        a = (a + np.roll(a, 1, 1) + np.roll(a, -1, 1)
             + np.vstack([a[:1], a[:-1]]) + np.vstack([a[1:], a[-1:]])) / 5
    return a


def _smooth_line(p, k, closed=False):
    p = np.array(p, float)
    for _ in range(k):
        if closed:
            p = p * 0.5 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * 0.25
        else:
            p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
    return p


def _even(p, n, *more):
    """A line resampled to n even steps, with anything else that goes along it."""
    s = geo.arclen(p)
    q = np.linspace(0, s[-1], n)
    return [np.stack([np.interp(q, s, a[:, k]) for k in range(a.shape[1])], axis=1) for a in (p, *more)]


def _pad_mesh(line, T, N, half, thick, m=36, power=2.4):
    """The arm in a sleeve as a closed mesh: (verts, tris)."""
    A = np.cross(N, T)
    ph = np.linspace(0, geo.TAU, m, endpoint=False)
    c, s = np.cos(ph), np.sin(ph)
    r = (np.abs(c) ** power + np.abs(s) ** power) ** (-1 / power)
    v = (line[:, None] + A[:, None] * (half[:, None] * r * c)[..., None]
         + N[:, None] * (thick[:, None] * 0.5 * (1 + r * s))[..., None])
    return _closed(v)


def _folds(along, angle, r, lam, seed, long_=5.0, twist=0.0):
    """-1..1 over a tube of cloth: folds `lam` metres apart that run along it, `long_` times as long, turning
    `twist` radians a metre."""
    a = angle + twist * along
    P = np.stack([along / (lam * long_), np.cos(a) * r / lam, np.sin(a) * r / lam], -1)
    return np.clip((geo.noise(P, 1.0, seed) - 0.5) * 3.6, -1, 1)


def _ridges(x, y, lam, ang, seed, long_=4.0, sharp=1.35, cover=0.5):
    """Folds in cloth lying on x, y (metres): about 0..1, `lam` apart, running at `ang` radians from x, each one
    swelling and dying out over `long_` times that. cover: how much of the cloth has any."""
    ca, sa = np.cos(ang), np.sin(ang)
    u, w = x * ca + y * sa, -x * sa + y * ca
    slow = np.stack([u / (lam * long_), w / (lam * 2.2)], -1)
    phase = w / lam + (geo.noise(slow, 1.0, seed) - 0.5) * 2.6 + (geo.noise(slow * 3.1, 1.0, seed + 1) - 0.5) * 0.5
    f = 1 - np.abs((phase % 1.0) * 2 - 1)
    f = (f * f * (3 - 2 * f)) ** sharp
    each = geo.noise(np.stack([np.floor(phase) * 7.31, u / (lam * long_)], -1), 1.0, seed + 2)
    return f * smoothstep(0.62 - 0.5 * cover, 0.80 - 0.35 * cover, each)


def _closed(grid):
    """A wrapped grid of points as a closed mesh with its faces outward: (verts, tris)."""
    n, m = grid.shape[:2]
    q = geo.grid_faces(n, m, True)
    v = np.vstack([grid.reshape(-1, 3), grid[0].mean(0), grid[-1].mean(0)])
    j = np.arange(m)
    k = (j + 1) % m
    f = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]], np.stack([np.full(m, n * m), k, j], 1),
                   np.stack([np.full(m, n * m + 1), (n - 1) * m + j, (n - 1) * m + k], 1)])
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if np.einsum('ij,ij->', a, np.cross(b, c)) < 0:
        f = f[:, ::-1]
    return v, f


# ---------------------------------------------------------------- the cloth's own look

_duck = {}


def duck(stencil=None):
    """Unbleached cotton duck that has been sweated in, dribbled on, scrubbed with lye and never got clean.
    Attributes: col (tint), cloth_uv (metres along and across), stain (grime, sweat, wet), marks (rust, metres to
    the nearest sewn edge, how proud the cloth stands -1..1), sten (place in the stencil's image)."""
    key = stencil.name if stencil else None
    if key in _duck:
        return _duck[key]
    t = mats.Tree('duck')
    M = t.math
    rest = t.attr('rest').outputs['Vector']
    st = t.attr('cloth_uv').outputs['Vector']
    uv = t.n('SeparateXYZ', None, Vector=st)
    stain = t.n('SeparateXYZ', None, Vector=t.attr('stain').outputs['Vector'])
    marks = t.n('SeparateXYZ', None, Vector=t.attr('marks').outputs['Vector'])
    grime, sweat, wet = (stain.outputs[k] for k in 'XYZ')
    rust, edge, proud = (marks.outputs[k] for k in 'XYZ')

    # plain weave, two threads up and two down, 0.8 mm apart: gone into tone beyond about a metre and a half
    near = t.ramp(t.n('CameraData').outputs['View Distance'], 0.55, 1.9, 1.0, 0.12)
    wob = M('MULTIPLY', M('SUBTRACT', t.noise(st, 60.0, 2), 0.5), 0.0016)
    x = M('MULTIPLY', M('ADD', uv.outputs['X'], wob), 1250.0)
    y = M('MULTIPLY', M('SUBTRACT', uv.outputs['Y'], wob), 1250.0)
    warp = M('ABSOLUTE', M('SINE', M('MULTIPLY', x, math.pi)))
    weft = M('ABSOLUTE', M('SINE', M('MULTIPLY', y, math.pi)))
    parity = M('FLOORED_MODULO', M('ADD', M('FLOOR', x), M('FLOOR', y)), 2.0)
    weave = M('ADD', M('MULTIPLY', warp, parity), M('MULTIPLY', weft, M('SUBTRACT', 1.0, parity)))
    slub = M('ADD', t.noise(t.vmath('MULTIPLY', st, (900.0, 26.0, 1.0)), 1.0, 3, 0.6),
             t.noise(t.vmath('MULTIPLY', st, (26.0, 900.0, 1.0)), 1.0, 3, 0.6))
    # crush lines: ridged noise at two sizes, where it has been folded and lain in
    bent = t.vmath('ADD', st, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=st, Scale=17.0).outputs['Color'],
                                      (0.040, 0.040, 0.0)))
    c1 = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(bent, 27.0, 4, 0.55), 0.5)), 0.0, 0.045, 1.0, 0.0)
    c2 = t.ramp(M('ABSOLUTE', M('SUBTRACT', t.noise(bent, 80.0, 3, 0.55), 0.5)), 0.0, 0.055, 1.0, 0.0)
    where = t.ramp(t.noise(st, 9.0, 5, 0.65), 0.42, 0.62, 0.15, 1.0)
    crush = M('MULTIPLY', M('ADD', c1, M('MULTIPLY', c2, 0.5)), where)

    base = t.vmath('MULTIPLY', t.attr('col').outputs['Color'], t.ramp(slub, 0.74, 1.28, 0.74, 1.20))
    base = t.vmath('MULTIPLY', base, t.ramp(weave, 0.0, 0.9, 0.80, 1.06))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(st, 5.0, 6, 0.66), 0.30, 0.70, 0.70, 1.18))
    # sweat: yellow, with hard brown shores where each one dried
    s1 = t.noise(st, 7.5, 7, 0.62, 0.35)
    pool = M('ADD', s1, M('MULTIPLY', sweat, 0.30))
    base = t.mix(M('MULTIPLY', t.ramp(pool, 0.52, 0.64), 0.66), base, t.vmath('MULTIPLY', base, (0.80, 0.64, 0.40)))
    for level, dark in ((0.555, 0.62), (0.600, 0.45), (0.665, 0.60)):
        shore = t.ramp(M('ABSOLUTE', M('SUBTRACT', pool, level)), 0.0, 0.0075, 1.0, 0.0)
        shore = M('MULTIPLY', shore, t.ramp(t.noise(st, 22.0, 3), 0.36, 0.55))
        base = t.mix(M('MULTIPLY', shore, dark), base, (0.060, 0.034, 0.013))
    # black grease: hands, straps, floors
    g = M('ADD', M('MULTIPLY', grime, 0.62), M('MULTIPLY', M('SUBTRACT', t.noise(st, 26.0, 8, 0.70), 0.5), 1.05))
    base = t.mix(M('MULTIPLY', t.ramp(g, 0.16, 0.62), 0.86), base, (0.030, 0.0225, 0.0140))
    worn = M('MULTIPLY', t.ramp(proud, 0.10, 0.65), t.ramp(t.noise(st, 48.0, 5, 0.68), 0.36, 0.60))
    base = t.mix(M('MULTIPLY', worn, 0.17), base, (0.40, 0.35, 0.26))
    base = t.vmath('MULTIPLY', base, t.ramp(proud, -0.85, 0.05, 0.80, 1.0))
    base = t.mix(M('MULTIPLY', M('MINIMUM', crush, 1.0), 0.24), base, t.vmath('MULTIPLY', base, (0.40, 0.35, 0.29)))
    # rust weeping out of the irons
    r = M('MULTIPLY', rust, t.ramp(t.noise(t.vmath('MULTIPLY', rest, (75.0, 75.0, 14.0)), 1.0, 5, 0.65), 0.30, 0.62))
    base = t.mix(M('MULTIPLY', t.ramp(r, 0.05, 0.55), 0.85), base, (0.115, 0.040, 0.013))
    # old spots that were blood once
    spot = M('MULTIPLY', t.ramp(t.voronoi(st, 62.0), 0.07, 0.15, 1.0, 0.0), t.ramp(t.noise(st, 9.0, 3), 0.52, 0.64))
    base = t.mix(M('MULTIPLY', spot, 0.80), base, (0.030, 0.011, 0.007))
    if stencil is not None:
        tex = t.n('TexImage', {'extension': 'CLIP', 'interpolation': 'Cubic'}, Vector=t.attr('sten').outputs['Vector'])
        tex.image = stencil
        gone = M('MULTIPLY', t.ramp(t.noise(st, 120.0, 6, 0.75), 0.32, 0.46), t.ramp(crush, 0.35, 0.9, 1.0, 0.30))
        gone = M('MULTIPLY', gone, t.ramp(t.noise(st, 15.0, 4, 0.6), 0.32, 0.60, 0.62, 1.0))
        ink = M('MULTIPLY', tex.outputs['Color'], gone)
        base = t.mix(ink, base, (0.013, 0.012, 0.014))
    # the sewn edges: dark in the needle holes, rubbed pale on the fold
    hem = t.ramp(edge, 0.0, 0.0022, 1.0, 0.0)
    base = t.mix(M('MULTIPLY', hem, 0.55), base, (0.36, 0.31, 0.22))
    base = t.mix(M('MULTIPLY', t.ramp(edge, 0.002, 0.012, 1.0, 0.0), 0.36), base, (0.035, 0.026, 0.016))
    # dribble: dark, still wet
    run = t.ramp(t.noise(t.vmath('MULTIPLY', rest, (60.0, 60.0, 7.0)), 1.0, 5, 0.6), 0.36, 0.60)
    damp = M('MULTIPLY', wet, run)
    base = t.vmath('MULTIPLY', base, t.ramp(damp, 0.10, 0.45, 1.0, 0.40))
    rough = M('SUBTRACT', 0.93, M('MULTIPLY', t.ramp(damp, 0.15, 0.55), 0.55))
    rough = M('SUBTRACT', rough, M('MULTIPLY', t.ramp(g, 0.30, 0.70), 0.22))

    h = M('ADD', M('MULTIPLY', weave, 0.55), M('MULTIPLY', slub, 0.60))
    n1 = t.n('Bump', None, Height=h, Distance=0.00042, Strength=near).outputs[0]
    n2 = t.bump(M('ADD', M('MULTIPLY', crush, -0.7), M('MULTIPLY', t.noise(bent, 30.0, 4, 0.55), 1.5)), 0.0022, 0.65, n1)
    p = t.principled(Base_Color=base, Roughness=rough, Sheen_Weight=0.10, Sheen_Roughness=0.5, Normal=n2,
                     Specular_IOR_Level=0.28)
    t.surface(p)
    _duck[key] = t.m
    return t.m


@mats.cached
def lint():
    """Loose threads."""
    t = mats.Tree('lint')
    t.surface(t.principled(Base_Color=t.attr('col').outputs['Color'], Roughness=0.9, Specular_IOR_Level=0.2))
    return t.m


def _print_image(name, lines, w=0.30, h=0.14, scale=3400.0):
    """Stencilled lettering as an image made here: 1 where the ink went. lines: (text, letter size, x, y) in metres."""
    im = bpy.data.images.get(name)
    if im:
        return im
    W, H = int(w * scale), int(h * scale)
    a = np.zeros((H, W), np.float32)
    for text, size, cx, cy in lines:
        v, t = geo.text_mesh(text, size, max_edge=0.05)
        v = np.stack([(v[:, 0] + cx) * scale + W / 2, (v[:, 1] + cy) * scale + H / 2], axis=1)
        for p, q, r in v[t]:
            lo = np.maximum(np.floor(np.minimum(np.minimum(p, q), r)).astype(int), 0)
            hi = np.minimum(np.ceil(np.maximum(np.maximum(p, q), r)).astype(int) + 1, (W, H))
            if (hi <= lo).any():
                continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
            e = lambda m, n: (n[0] - m[0]) * (Y - m[1]) - (n[1] - m[1]) * (X - m[0])
            i, j, k = e(p, q), e(q, r), e(r, p)
            inside = ((i >= 0) & (j >= 0) & (k >= 0)) | ((i <= 0) & (j <= 0) & (k <= 0))
            box = a[lo[1]:hi[1], lo[0]:hi[0]]
            np.maximum(box, inside, out=box)
    # the bars a cut stencil needs, and ink that crept
    for x in np.arange(0.004, w, 0.0213):
        a[:, int(x * scale):int((x + 0.0016) * scale)] *= 0.12
    img = bpy.data.images.new(name, W, H, float_buffer=False, is_data=True)
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = a[..., None]
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def tailor_path(name):
    return os.path.abspath(os.path.join(CACHE, name + '.npz'))


class _sampler:
    """A field of another mesh made on demand on the same grid, for Field.union()."""

    def __init__(self, mesh, like):
        v, f = mesh
        self.f = tailor.Field(v, f, like.step, margin=0.030)

    def __call__(self, p):
        d, n = self.f(p)
        return d, n


def _bilinear(grids, i, j, wrap):
    """Sample (rows, cols, k) grids at fractional row i and column j."""
    nr, nc = grids[0].shape[:2]
    i, j = np.broadcast_arrays(np.asarray(i, float), np.asarray(j, float))
    i = np.clip(i, 0, nr - 1)
    i0 = np.clip(np.floor(i).astype(int), 0, nr - 2)
    if wrap:
        j = j % nc
        j0 = np.floor(j).astype(int) % nc
        j1 = (j0 + 1) % nc
        b = (j - np.floor(j))[..., None]
    else:
        j = np.clip(j, 0, nc - 1)
        j0 = np.clip(np.floor(j).astype(int), 0, nc - 2)
        j1 = j0 + 1
        b = (j - j0)[..., None]
    a = (i - i0)[..., None]
    out = []
    for G in grids:
        out.append((G[i0, j0] * (1 - b) + G[i0, j1] * b) * (1 - a) + (G[i0 + 1, j0] * (1 - b) + G[i0 + 1, j1] * b) * a)
    out[-1] = norm(out[-1])
    return tuple(out)


def _taut(p, n):
    """A loop pulled tight: its convex hull in its own plane, evenly spaced, starting nearest where it started.
    Normals follow the surface it lies on, smoothed."""
    c = p.mean(0)
    _, _, vt = np.linalg.svd(p - c, full_matrices=False)
    a, b, w = vt
    q = np.stack([(p - c) @ a, (p - c) @ b], 1)
    h = (p - c) @ w
    hull = np.array(_hull(q))
    ang = lambda z: np.arctan2(z[:, 1], z[:, 0])
    ring = np.vstack([hull, hull[:1]])
    s = geo.arclen(ring)
    m = len(p)
    even = np.linspace(0, s[-1], m, endpoint=False)
    z = np.stack([np.interp(even, s, ring[:, 0]), np.interp(even, s, ring[:, 1])], 1)
    k0 = int(np.argmin(np.linalg.norm(z - q[0], axis=1)))
    z = np.roll(z, -k0, axis=0)
    if np.linalg.norm(z[m // 5] - q[m // 5]) > np.linalg.norm(z[-(m // 5)] - q[m // 5]):
        z = np.roll(z[::-1], 1, axis=0)
    order = np.argsort(ang(q))
    pick = lambda val: np.interp(ang(z), ang(q)[order], val[order], period=2 * math.pi)
    out = c + a * z[:, :1] + b * z[:, 1:] + w * _smooth_line(pick(h)[:, None], 8, True)
    nn = np.stack([pick(n[:, i]) for i in range(3)], 1)
    out = _smooth_line(out, 2, True)
    nn = norm(_smooth_line(norm(nn), 10, True))
    t = norm(np.roll(out, -1, 0) - np.roll(out, 1, 0))
    return out, norm(nn - t * np.sum(nn * t, 1)[:, None])


def _proud(P, n, wrap=True, r=3, full=0.0013):
    """How far a grid stands proud of the cloth round it: 1 on a sharp fold, -1 down in a crease."""
    L = np.zeros(P.shape[:2])
    for axis, loop in ((0, False), (1, wrap)):
        if loop:
            a, b = np.roll(P, r, axis), np.roll(P, -r, axis)
        else:
            i = np.arange(P.shape[axis])
            a, b = np.take(P, np.maximum(i - r, 0), axis), np.take(P, np.minimum(i + r, len(i) - 1), axis)
        L += np.sum((P - (a + b) * 0.5) * n, axis=-1)
    return np.clip(L / full, -1, 1)


class _Build:
    """The half of Jacket that turns the sewn grids into objects. Everything lies on the cloth as it settled."""

    def _cloth(self):
        got = self.sewn
        self._torso_relief()
        self.sleeves = [self._sleeve_grid(1), self._sleeve_grid(-1)]
        self._collar_grid()
        self._outermost()
        self._straps()
        self._torso_mesh()
        for sl in self.sleeves:
            self._sleeve_mesh(sl)
        self._collar_mesh()
        self._patches()
        for group, hw in self._hardware.items():
            for ob in hw.emit(self.bird.name + '_jacket' + ('' if group == 'body' else '_' + group), self.bird.root):
                self._bind(ob, group)

    # ------------------------------------------------------------ torso

    def _torso_relief(self):
        """Seams, the lapped front and the rolled hem, raised on the settled cloth."""
        self.outer = self.sewn['torso'].copy()
        self._normals()
        ns, nt = self.NS, self.NT
        TH = np.ones((ns, 1)) * self.th[None]
        S = np.linspace(0, 1, ns)[:, None] * self.long[None]
        circ = 2 * math.pi * 0.145
        off = np.zeros((ns, nt))
        edge = np.minimum(S, 0.05)
        wob = (geo.noise(np.stack([S, TH * 0.145], -1), 14.0, 71) - 0.5) * 0.004
        for th0, half, high in ((1.75, 0.0065, 0.0016), (-1.75, 0.0065, 0.0016), (0.0, 0.0065, 0.0016),
                                (math.pi, 0.021, 0.0026)):
            c = np.abs((TH * 0.145 - th0 * 0.145 + circ / 2) % circ - circ / 2 + wob)
            along = np.sin(S * 420.0 + 5 * geo.noise(np.stack([S * 30, 0 * S + th0], -1), 1.0, 72))
            off += high * smoothstep(half + 0.0035, half, c)
            off += 0.0011 * along * np.exp(-((c - half - 0.006) / 0.007) ** 2)       # puckered by its own stitches
            edge = np.minimum(edge, np.abs(c - half))
        off += 0.0024 * smoothstep(0.024, 0.017, S) + 0.0012 * smoothstep(0.004, 0.0, S)
        edge = np.minimum(edge, np.abs(S - 0.022))
        P2 = np.stack([S, np.cos(TH) * 0.145, np.sin(TH) * 0.145], -1)
        off += (geo.fbm(P2, 60.0, 3, 73) - 0.5) * 0.0016
        how = (S, TH * 0.145, S / np.maximum(self.long[None], 1e-6))
        drawn = self._drawn(self.outer, *how)
        off += drawn
        if self.slack:              # before the straps are on, the folds run on where they will lie
            self.unstrapped = self.nrm * (self._drawn(self.outer, *how, strapped=False) - drawn)[..., None]
        self.outer = self.outer + self.nrm * off[..., None]
        self._normals()
        self.edge = edge
        self.torso_uv = np.stack([S, TH * 0.145, 0 * S], -1)

    def _strap_edge(self, P, names):
        """Metres from the nearest edge of any of the straps the cloth was pressed by (negative under one)."""
        wide = dict(waist=0.036, chest=0.026, girth=0.030, throat=0.020, loop=0.028)
        out = np.full(P.shape[:2], 9.0)
        for k in names:
            line = self.sewn[k]
            closed = k != 'loop'
            q = np.vstack([line, line[:1]]) if closed else line
            fine = np.stack([np.interp(np.linspace(0, len(q) - 1, 400), np.arange(len(q)), q[:, a]) for a in range(3)], 1)
            tree = geo.kd(fine)
            d = np.array([tree.find(p)[2] for p in P.reshape(-1, 3)]).reshape(P.shape[:2])
            out = np.minimum(out, d - wide[k] / 2)
        return out

    def _drawn(self, P, S, X, fr, strapped=True):
        """How far tension lifts the torso's cloth: gathers beside each strap, long drag lines on the slant towards
        the buckles, slack folds between. S metres up from the hem, X metres round."""
        seed = self.bird.seed * 7
        d = self._strap_edge(P, ('waist', 'chest', 'throat')) if strapped else np.full(S.shape, 9.0)
        side = np.sign(X)
        free = smoothstep(0.0, 0.010, d) * smoothstep(0.0, 0.012, S)
        beside = np.exp(-np.maximum(d, 0) / 0.030) * free
        off = 0.0034 * beside * _ridges(S, X, 0.0200, 0.12 * side, seed + 1, 3.2, 1.2, 0.72)
        slant = side * (0.60 + 0.35 * np.cos(X / 0.145))
        off += 0.0078 * free * _ridges(S, X, 0.056, slant, seed + 5, 3.4, 1.6, 0.62)
        off += 0.0042 * free * _ridges(S, X, 0.034, -slant * 0.7, seed + 9, 3.2, 1.8, 0.30)
        off += 0.0016 * free * _ridges(S, X, 0.0135, slant * 1.7, seed + 13, 3.0, 1.6, 0.25)
        off += 0.0050 * smoothstep(0.075, 0.010, S) * free * _ridges(S, X, 0.022, 0.0, seed + 17, 3.0, 1.2, 0.85)
        off -= 0.0016 * smoothstep(0.010, -0.002, d)                             # the straps bite
        return off * (1 - 0.65 * smoothstep(0.90, 0.99, fr))

    def _soil(self, P, n, seed, base=0.0):
        """(grime, sweat, wet) and rust at points, from where they are on the bird and what is near them."""
        b = self.bird
        P, n = P.reshape(-1, 3), n.reshape(-1, 3)
        q = b.to_body(P)
        low = smoothstep(0.02, -0.15, q[:, 2])
        cloud = geo.fbm(P, 7.0, 4, seed)
        tree = geo.kd(np.vstack(self.grease))
        d = np.array([tree.find(p)[2] for p in P])
        grime = 0.10 + base + 0.62 * np.exp(-(d / 0.013) ** 2) + 0.24 * np.exp(-(d / 0.040) ** 2) + 0.34 * low \
            + 0.55 * smoothstep(0.50, 0.74, cloud)
        nd = b.curve[geo.nearest_index(b.curve_kd, P)]
        neck = np.exp(-(np.maximum(np.linalg.norm(P - nd, axis=1) - 0.06, 0) / 0.05) ** 2) * (q[:, 0] > 0.10)
        pits = np.exp(-(((np.abs(q[:, 1]) - 0.15) / 0.045) ** 2 + ((q[:, 0] - 0.05) / 0.07) ** 2 + ((q[:, 2] + 0.01) / 0.07) ** 2))
        sweat = 0.75 * neck + 0.9 * pits + 0.3 * geo.noise(P, 5.0, seed + 1)
        ahead = np.clip(n @ (b.rb @ V(1, 0, -0.3)), 0, 1)
        wet = np.exp(-((q[:, 1] - 0.012) / 0.050) ** 2) * ahead * smoothstep(-0.14, 0.02, q[:, 2]) * 0.9
        rust = np.zeros(len(P))
        for at, size in self.irons:
            e = P - at
            lat, drop = np.hypot(e[:, 0], e[:, 1]), -e[:, 2]
            reach = 0.055 + 2.4 * size
            rust = np.maximum(rust, np.exp(-(np.linalg.norm(e, axis=1) / (size * 1.5 + 0.004)) ** 2))
            rust = np.maximum(rust, 0.85 * np.exp(-(lat / (size * 0.9 + 0.003)) ** 2) * smoothstep(reach, 0, drop) * (drop > 0))
        return np.stack([grime * self.soil, sweat * self.soil, wet], 1), rust

    def _object(self, name, v, faces, col, uv, stain, marks, group, sten=None, image=None, smooth=True):
        attrs = {'cloth_uv': (uv, 'FLOAT_VECTOR'), 'stain': (stain, 'FLOAT_VECTOR'), 'marks': (marks, 'FLOAT_VECTOR')}
        if sten is not None:
            attrs['sten'] = (sten, 'FLOAT_VECTOR')
        ob = geo.mesh_obj(self.bird.name + name, v, faces, color=col, mat=duck(image), parent=self.bird.root, attrs=attrs,
                          smooth=smooth)
        return self._bind(ob, group)

    def _torso_mesh(self):
        ns, nt = self.NS, self.NT
        nc = nt + 1                 # the first column again at the end: the front is lapped, not joined
        ext = lambda g: np.concatenate([g, g[:, :1]], axis=1)
        outer, nrm = ext(self.outer), ext(self.nrm)
        inner = outer - nrm * 0.0026
        proud = ext(_proud(self.outer, self.nrm))
        stain, rust = self._soil(self.outer, self.nrm, 80)
        stain, rust = ext(stain.reshape(ns, nt, 3)), ext(rust.reshape(ns, nt))
        marks = np.stack([rust, ext(self.edge), proud], -1)
        th = np.append(self.th, math.pi)[None] * np.ones((ns, 1))
        panel = geo.noise(np.stack([np.floor((th + math.pi) / 1.75), 0 * th], -1) + 0.5, 1.0, 46)[..., None]
        col = self.tone * (0.84 + 0.30 * panel)
        uv = ext(self.torso_uv)
        uv[:, -1, 1] = math.pi * 0.145
        # the number on the breast, as it is read by whoever stands in front of the bird
        W, H = 0.30 * self.stencil_size, 0.14 * self.stencil_size
        k = self.stencil_at
        d = (th * 0.145 - math.radians(k[1]) * 0.145 + math.pi * 0.145) % (2 * math.pi * 0.145) - math.pi * 0.145
        fr, a0 = self.across(k[0], (k[0][0] - 0.175, 0.150))
        S = uv[..., 0] - ext((np.interp(self.th, a0, fr, period=2 * math.pi) * self.long)[None])
        c, s_ = math.cos(k[2]), math.sin(k[2])
        a, e = d * k[3], S
        sten = np.stack([(a * c + e * s_) / W + 0.5, (e * c - a * s_) / H + 0.5, 0 * d], -1)
        front = np.cos(th - math.radians(k[1])) > 0.2
        sten[~front] = -5.0
        image = _print_image('stencil_' + self.number, self.printed(), 0.30, 0.14)
        one = lambda g, m=1.0: np.vstack([g.reshape(-1, g.shape[-1]), g.reshape(-1, g.shape[-1]) * m])
        v = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)])
        f = [geo.grid_faces(ns, nc), geo.grid_faces(ns, nc, base=ns * nc, flip=True)]
        i = np.arange(nc - 1)
        for row, flip in ((0, True), (ns - 1, False)):
            a, b = row * nc + i, row * nc + i + 1
            q = np.stack([a, b, b + ns * nc, a + ns * nc], 1)
            f.append(q[:, ::-1] if flip else q)
        j = np.arange(ns - 1)
        for c_, flip in ((0, False), (nc - 1, True)):
            a, b = j * nc + c_, (j + 1) * nc + c_
            q = np.stack([a, b, b + ns * nc, a + ns * nc], 1)
            f.append(q[:, ::-1] if flip else q)
        self.torso_ob = self._object('_jacket_body', v, np.vstack(f), one(np.broadcast_to(col, outer.shape), 0.55), one(uv),
                                     one(stain), one(marks), 'body', one(sten), image)
        hw = self.hardware('body')
        thread = dict(length=0.0043, pitch=0.0060, radius=0.00050)
        for th0, gap in ((1.75, 0.0044), (-1.75, 0.0044), (0.0, 0.0044), (math.pi, 0.0185), (math.pi, 0.0130)):
            for d in (-gap, gap):
                p, n = self.surf(np.linspace(0.03, 0.97, 200), np.full(200, th0 + d / 0.145))
                hw.stitches(p + n * 0.0002, n, **thread)
        round_ = np.linspace(-math.pi, math.pi, 420)
        for up in (0.0045, 0.0165):
            p, n = self.at(up, round_ * 1.0, 0.0002)
            hw.stitches(p, n, **thread)
        p, n = self.at(0.0006 + 0 * round_, round_)
        self._lint(p, n, 900, 'body', out=-self.line_T[60])
        p, n = self.surf(np.linspace(0.05, 0.95, 200), np.full(200, math.pi + 0.0215 / 0.145))
        self._lint(p, n, 260, 'body')

    def printed(self):
        """The lettering of the stencil: (text, size, x, y) in metres."""
        return ((self.number, 0.082, 0.0, -0.022), ("ST. PELAGIA'S", 0.0255, 0.0, 0.040))

    stencil_size = 0.66
    stencil_at = ((0.262, 0.000), 172, 0.05, -1.0)     # (ahead, up) on the body, degrees from the spine, tilt, 1 or -1 to mirror

    # ------------------------------------------------------------ threads

    def _lint(self, p, n, count, group, out=None, long_=0.012):
        """Threads worked loose along a line of cloth."""
        rng = np.random.default_rng(self.bird.seed + 600 + len(self.groups))
        i = rng.integers(0, len(p) - 1, count)
        i = i[geo.noise(p[i], 40.0, 91) > rng.uniform(0.15, 0.75, len(i))]         # it frays in places
        m = len(i)
        if not m:
            return
        t = norm(np.gradient(p, axis=0))[i]
        root = p[i] + (p[i + 1] - p[i]) * rng.random((m, 1))
        way = np.cross(n[i], t) * rng.choice((-1.0, 1.0), m)[:, None] if out is None else np.tile(out, (m, 1))
        d = norm(way + t * rng.normal(0, 0.8, (m, 1)) + n[i] * rng.uniform(0.0, 0.9, (m, 1)))
        L = long_ * rng.uniform(0.25, 1.0, m) ** 1.6 * np.where(rng.random(m) < 0.05, 3.0, 1.0)
        pts = [root]
        for k in range(1, 5):
            d = norm(d + rng.normal(0, 0.45, (m, 3)) + V(0, 0, -0.22 * k))
            pts.append(pts[-1] + d * (L / 4)[:, None])
        pts = np.stack(pts, 1)
        name = self.bird.name + '_jacket_lint'
        cu = bpy.data.hair_curves.new(name)
        cu.add_curves([5] * m)
        cu.attributes['position'].data.foreach_set('vector', pts.astype(np.float32).ravel())
        rad = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
        rad.data.foreach_set('value', np.repeat(rng.uniform(0.00010, 0.00022, m), 5).astype(np.float32))
        ca = cu.attributes.new('col', 'FLOAT_COLOR', 'POINT')
        rgba = np.ones((m, 5, 4), np.float32)
        rgba[..., :3] = (self.tone * rng.uniform(0.35, 1.25, (m, 1)))[:, None]
        ca.data.foreach_set('color', rgba.ravel())
        cu.materials.append(lint())
        ob = geo.link(bpy.data.objects.new(name, cu), parent=self.bird.root)
        self._bind(ob, group)

    # ------------------------------------------------------------ sleeves

    def _sleeve_grid(self, side):
        name = 'sleeve1' if side > 0 else 'sleeve2'
        g = self.sewn
        P, line, T, N = g[name].copy(), g[name + '_line'], g[name + '_T'], g[name + '_N']
        half, thick = g[name + '_size'][:, 0], g[name + '_size'][:, 1]
        n, m = P.shape[:2]
        k = np.linspace(0, 1, n)
        nrm = tailor.normals(P)
        out = P - (line + N * (thick * 0.5)[:, None])[:, None]
        nrm *= np.where(np.sum(nrm * out, -1).mean() < 0, -1.0, 1.0)
        # the tube the solver leaves is round with the air in it: the arm is drawn flat
        flat = np.interp(k, [0, 0.10, 0.30, 0.45, 1.0], [1.0, 0.84, 0.86, 0.72, 0.74])
        d = P - line[:, None]
        h = np.sum(d * N[:, None], -1)
        P = P + N[:, None] * (np.maximum(h, 0) * (flat[:, None] - 1))[..., None]
        nrm = tailor.normals(P) * np.where(np.sum(tailor.normals(P) * nrm, -1) < 0, -1.0, 1.0)[..., None]
        # which column is the seam along the top of the arm: follow it as the cloth twisted
        top = np.argmax(np.sum(nrm * N[:, None], -1) - 0.02 * np.abs(np.arange(m) - m // 4)[None], 1).astype(float)
        top = _smooth_line(np.stack([top, 0 * top], 1), 60)[:, 0]
        arc = geo.arclen(line)
        ph = np.arange(m)[None] * np.ones((n, 1))
        width = np.linalg.norm(np.roll(P, -1, 1) - P, axis=-1).sum(1)[:, None] / m
        c = (ph - top[:, None] + m / 2) % m - m / 2
        c = c * width
        A = arc[:, None] * np.ones((1, m))
        wob = (geo.noise(np.stack([A, 0 * A], -1), 30.0, 74 + side) - 0.5) * 0.006
        cc = np.abs(c + wob + 0.012)
        off = 0.0016 * smoothstep(0.0095, 0.0060, cc) + 0.0011 * np.sin(A * 430 + 4 * np.sin(A * 60)) * np.exp(-((cc - 0.013) / 0.006) ** 2)
        end = np.minimum(A, 0.05)
        off += 0.0020 * smoothstep(0.016, 0.011, A) + (geo.fbm(np.stack([A, c, 0 * c], -1), 70.0, 3, 75) - 0.5) * 0.0014
        # drawn folds: long ones that wind round the arm the way it is hauled, crescents crushed into the elbow,
        # gathers either side of what is buckled over it and where it is set in
        q = self.bird.seed * 11 + 5 * side
        e = self._strap_edge(P, ('girth', 'loop'))
        free = smoothstep(-0.001, 0.010, e)
        up = np.clip(np.sum(nrm * N[:, None], -1) * 1.6 + 0.35, 0, 1)
        bend = np.exp(-((A - 0.335 * arc[-1]) / 0.070) ** 2)
        body = smoothstep(0.012, 0.045, A) * smoothstep(0.0, 0.05, arc[-1] - A)
        off += 0.0060 * body * free * (1 - 0.6 * bend) * _ridges(A, c, 0.0340, 0.30 * side, q + 1, 5.2, 1.5, 0.62)
        off += 0.0026 * body * free * _ridges(A, c, 0.0190, -0.50 * side, q + 5, 3.6, 1.7, 0.30)
        off += 0.0066 * bend * free * _ridges(A + 3.2 * c * c, c, 0.0250, math.pi / 2, q + 9, 1.7, 1.3, 0.80)
        off += 0.0046 * np.exp(-np.maximum(e, 0) / 0.026) * free * _ridges(A, c, 0.0150, 0.0, q + 13, 4.0, 1.3, 0.80)
        off += 0.0055 * np.exp(-((A - 0.022) / 0.024) ** 2) * smoothstep(0.010, 0.018, A) * _ridges(A, c, 0.0140, 0.0, q + 17, 3.0, 1.2, 0.95)
        off += 0.0009 * body * _ridges(A, c, 0.0085, 1.1, q + 21, 2.6, 1.6, 0.25)
        off -= 0.0014 * smoothstep(0.008, -0.004, e)
        P = P + nrm * (off * (0.45 + 0.55 * up))[..., None]
        nrm = norm(tailor.normals(P) * np.where(np.sum(tailor.normals(P) * nrm, -1) < 0, -1.0, 1.0)[..., None])
        edge = np.minimum(np.abs(cc - 0.0075), np.abs(A - 0.0135))
        return dict(name=name, side=side, v=P, n=nrm, line=line, T=T, N=N, A=np.cross(N, T), half=half, thick=thick, k=k, arc=arc,
                    centre=line, seam=(top - 0.012 / width[:, 0]) % m, width=width[:, 0], edge=np.minimum(edge, 0.05),
                    uv=np.stack([A, ph * width, 0 * A], -1), top=top)

    def _on_sleeve(self, sl, row, col):
        """Point and normal on a sleeve at fractional row and column."""
        return _bilinear((sl['v'], sl['n']), row, col, True)

    def _sleeve_mesh(self, sl):
        P, nrm = sl['v'], sl['n']
        n, m = P.shape[:2]
        stain, rust = self._soil(P, nrm, 90 + sl['side'], 0.06)
        k = sl['k'][:, None] * np.ones((1, m))
        # elbows and forearms: rubbed black on stool, wall and floor
        stain[:, 0] += (0.55 * np.exp(-((k - 0.34) / 0.09) ** 2) + 0.30 * np.exp(-((k - 0.80) / 0.09) ** 2)).ravel() * self.soil
        marks = np.stack([rust, sl['edge'].ravel(), _proud(P, nrm).ravel()], 1)
        col = np.tile(self.tone * (1.10 if sl['side'] > 0 else 0.94), (n * m, 1))
        v = np.vstack([P.reshape(-1, 3), P[-1].mean(0) + sl['T'][-1] * 0.003])
        f = geo.grid_faces(n, m, True)
        j = np.arange(m)
        cap = np.stack([(n - 1) * m + j, (n - 1) * m + (j + 1) % m, np.full(m, n * m)], 1)
        last = lambda a: np.vstack([a, a[-1:]])
        faces = np.vstack([f, np.concatenate([cap, cap[:, 2:]], 1)[:0]])
        ob = geo.mesh_obj(self.bird.name + '_jacket_sleeve', v, faces, cap, color=last(col), mat=duck(), parent=self.bird.root,
                          attrs={'cloth_uv': (last(sl['uv'].reshape(-1, 3)), 'FLOAT_VECTOR'),
                                 'stain': (last(stain), 'FLOAT_VECTOR'), 'marks': (last(marks), 'FLOAT_VECTOR')})
        self._bind(ob, sl['name'])
        sl['ob'] = ob
        hw = self.hardware(sl['name'])
        rows = np.linspace(4, n - 6, 420)
        seam = np.interp(rows, np.arange(n), np.unwrap(sl['seam'], period=m))
        wid = np.interp(rows, np.arange(n), sl['width'])
        for d in (-0.0045, 0.0045):
            p, nn = self._on_sleeve(sl, rows, seam + d / wid)
            hw.stitches(p + nn * 0.0002, nn, length=0.0043, pitch=0.0060, radius=0.00050)
        c = np.linspace(0, m, 200)
        for r in (0.7, 3.2):                                    # set into the shoulder
            p, nn = self._on_sleeve(sl, np.full(200, r), c)
            hw.stitches(p + nn * 0.0002, nn, length=0.0043, pitch=0.0060, radius=0.00050)
        p, nn = self._on_sleeve(sl, np.linspace(6, n - 8, 260), np.interp(np.linspace(6, n - 8, 260), np.arange(n), np.unwrap(sl['seam'], period=m)) + 0.0075 / 0.0033)
        self._lint(p, nn, 420, sl['name'])

    # ------------------------------------------------------------ collar

    def _collar_grid(self):
        X = self.sewn['collar'].copy()
        nh, nt = X.shape[:2]
        n = tailor.normals(X)
        n *= np.where(np.sum(n * (X - X.mean(1, keepdims=True)), -1).mean() < 0, -1.0, 1.0)
        k = np.linspace(0, 1, nh)[:, None] * np.ones((1, nt))
        off = 0.0016 * smoothstep(0.80, 0.86, k) + 0.0012 * smoothstep(0.17, 0.12, k)
        X = X + n * off[..., None]
        self.collar, self.collar_n, self.collar_k = X, n, k

    def _collar_mesh(self):
        X, n, k = self.collar, self.collar_n, self.collar_k
        nh, nt = X.shape[:2]
        inner = X - n * 0.0036
        stain, rust = self._soil(X, n, 85, 0.24)
        high = 0.092
        edge = np.minimum(np.minimum(k, 1 - k) * high, np.abs(k - 0.83) * high)
        marks = np.stack([rust, edge.ravel(), _proud(X, n).ravel()], 1)
        th = np.linspace(-math.pi, math.pi, nt, endpoint=False)
        uv = np.stack([k * high + 0.7, th[None] * 0.07 * np.ones((nh, 1)), 0 * k], -1).reshape(-1, 3)
        two = lambda a, m=1.0: np.vstack([a, a * m])
        f = [geo.grid_faces(nh, nt, True), geo.grid_faces(nh, nt, True, base=nh * nt, flip=True)]
        j = np.arange(nt)
        for row, flip in ((0, True), (nh - 1, False)):
            a, b = row * nt + j, row * nt + (j + 1) % nt
            q = np.stack([a, b, b + nh * nt, a + nh * nt], 1)
            f.append(q[:, ::-1] if flip else q)
        self._object('_jacket_collar', two(X.reshape(-1, 3), 1) if False else np.vstack([X.reshape(-1, 3), inner.reshape(-1, 3)]),
                     np.vstack(f), two(np.tile(self.tone * 0.92, (nh * nt, 1)), 0.6), two(uv), two(stain), two(marks), 'collar')
        hw = self.hardware('collar')
        loop = lambda r: _bilinear((X, n), np.full(300, r * (nh - 1)), np.linspace(0, nt, 300), True)
        for r in (0.035, 0.12, 0.855, 0.965):
            p, nn = loop(r)
            hw.stitches(p + nn * 0.0002, nn, length=0.0043, pitch=0.0060, radius=0.00050)
        p, nn = loop(1.0)
        self._lint(p, nn, 700, 'collar', out=self.bird.curve_T[int(np.argmin(np.abs(self.bird.curve_t - 0.3)))], long_=0.009)

    # ------------------------------------------------------------ straps

    def _outermost(self):
        """One surface of torso and sleeves, for straps to lie on."""
        ns, nt = self.NS, self.NT
        verts, faces, n = [self.outer.reshape(-1, 3)], [geo.grid_faces(ns, nt, True)], ns * nt
        for sl in self.sleeves:
            a, b = sl['v'].shape[:2]
            verts.append(sl['v'].reshape(-1, 3))
            faces.append(geo.grid_faces(a, b, True, base=n))
            n += a * b
        q = np.vstack(faces)
        self.outer_bvh = geo.bvh(np.vstack(verts), np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))

    def lay(self, ctrl, count, lift=0.0016):
        """Strap path through (fraction, degrees) control points, resting on whatever is outermost."""
        if len(ctrl) == 2:
            t = np.linspace(0, 1, count)[:, None]
            c = np.array(ctrl[0], float) * (1 - t) + np.array(ctrl[1], float) * t
        else:
            c = catmull([(f * 100, th) for f, th in ctrl], count) / np.array([100, 1])
        p, n = self.surf(c[:, 0], np.radians(c[:, 1]))
        return self._rest_on(p, n, lift)

    def _rest_on(self, p, n, lift, r=None):
        count = len(p)
        n = norm(_smooth_line(n, 8))
        height = np.zeros(count)
        for i in range(count):
            hit, _, _ = geo.ray(self.outer_bvh, p[i] + n[i] * 0.11, -n[i], 0.16)
            if hit is not None:
                height[i] = max(np.dot(hit - p[i], n[i]), -0.004)
        r = r or max(2, count // 22)
        for op in (np.max, np.mean):
            pad = np.pad(height, r, mode='edge')
            height = op(np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1), axis=1)
        return p + n * (height + lift)[:, None], n

    def _theta(self, p):
        """Angle from the spine of points near the torso, radians."""
        i = geo.nearest_index(self.axis_kd, p)
        d = p - self.line[i]
        return np.arctan2(np.sum(d * self.line_S[i], 1), np.sum(d * self.line_N[i], 1))

    def _belt(self, group, line, width, thick, at, buckle=None, tail=0.0, holes=5, color=LEATHER):
        """A closed strap where the solver had it, a buckle `at` degrees round, and its loose end lapped past it."""
        p, n = line
        m = len(p)
        k = 420
        q = np.arange(k) * m / k
        i0 = np.floor(q).astype(int)
        f = (q - i0)[:, None]
        p, n = (a[i0] * (1 - f) + a[(i0 + 1) % m] * f for a in (p, n))
        n = norm(n)
        hw = self.hardware(group)
        p = p + n * 0.0010
        hw.strap(p, n, width=width, thick=thick, closed=True, color=color)
        self.grease.append(p[::3])
        i = int(np.argmin(np.abs((self._theta(p) - math.radians(at) + math.pi) % (2 * math.pi) - math.pi)))
        roll = lambda a: np.roll(a, -i, axis=0)
        P, N = roll(p), roll(n)
        step = np.linalg.norm(P[1] - P[0])
        lap = max(4, int(tail / step))
        T = norm(P[1] - P[-1])
        path = np.vstack([P[:lap] + N[:lap] * (thick + 0.0010)])
        if tail:
            end = path[-1]
            t = norm(path[-1] - path[-3])
            curl = [end + t * a + N[lap] * b + V(0, 0, -c) for a, b, c in ((0.012, 0.003, 0.001), (0.024, 0.010, 0.006), (0.034, 0.014, 0.016))]
            path = catmull(np.vstack([path[:: 4], curl]), 60)
            hw.strap(path, np.vstack([N[:lap], np.tile(N[lap], (60, 1))])[np.linspace(0, lap + 20, 60).astype(int)],
                     width=width * 0.94, thick=thick * 0.92, holes=holes, color=color)
        hw.buckle(P[0] + N[0] * (thick * 0.5 + 0.0010), T, N[0], width=width, length=buckle or width * 1.15)
        self.irons.append((P[0], width * 0.7))
        return P, N

    def _straps(self):
        g = self.sewn
        self.irons, self.grease = [], [self.sewn['girth']]
        self._belt('waist', (g['waist'], g['waist_n']), 0.036, 0.0044, 148, tail=0.05)
        self._belt('chest', (g['chest'], g['chest_n']), 0.026, 0.0040, 193, tail=0.045)
        self._belt('girth', (g['girth'], g['girth_n']), 0.030, 0.0044, -142, tail=0.055)
        self._belt('collar', (g['throat'], g['throat_n']), 0.020, 0.0036, 200, tail=0.03, holes=3)
        # the keeper that holds the arms where they cross
        hw = self.hardware('loop')
        p, n = _even(g['loop'], 90, g['loop_n'])
        n = norm(n)
        p = p + n * 0.0010
        hw.strap(p, n, width=0.028, thick=0.0046)
        hw.buckle(p[50] + n[50] * 0.0032, norm(p[52] - p[48]), n[50], width=0.030, length=0.036)
        self.grease.append(p[::3])
        self.irons.append((p[50], 0.022))
        for i in (4, 9, -5, -10):
            for s in (-1, 1):
                side = norm(np.cross(n[i], p[i + 1] - p[i - 1])) * 0.0075 * s
                hw.rivet(p[i] + side + n[i] * 0.0046, n[i], 0.0034)
            self.irons.append((p[i], 0.006))
        self._hauls()
        self._behind()

    def _hauls(self):
        """The sleeves are sewn shut; a riveted leather end on each takes the strap that is hauled round behind."""
        for sl in self.sleeves:
            hw = self.hardware('haul')
            n, m = sl['v'].shape[:2]
            r0, r1 = int(n * 0.835), n - 1
            rows = np.linspace(r0, r1, 46)
            top = np.interp(rows, np.arange(n), sl['top'])
            c = np.linspace(-0.40, 0.40, 40)
            R = rows[:, None] * np.ones((1, 40))
            C = top[:, None] + c[None] * m
            R = R - (np.abs(c[None] * 2.5) ** 2.2) * 0.8 * (rows[:, None] < r0 + 3)
            p, nn = self._on_sleeve(sl, R, C)
            v = p + nn * (0.0026 + 0.0006 * geo.noise(p, 70.0, 95))[..., None]
            shade = (0.70 + 0.65 * geo.noise(v, 45.0, 96))[..., None] * LEATHER * 1.15
            rim = p - nn * 0.0004
            ring = np.concatenate([np.concatenate([rim[:1], v, rim[-1:]], 0)], 0)
            ring = np.concatenate([ring[:, :1] * 0 + np.concatenate([rim[:1, :1], rim[:, :1], rim[-1:, :1]], 0), ring,
                                   np.concatenate([rim[:1, -1:], rim[:, -1:], rim[-1:, -1:]], 0)], 1)
            sh = np.pad(shade, ((1, 1), (1, 1), (0, 0)), mode='edge') * 1.0
            hw.leather.add(ring.reshape(-1, 3), quads=geo.grid_faces(*ring.shape[:2]), color=sh.reshape(-1, 3))
            for q in (2, 5):
                hw.stitches(v[q], nn[q], length=0.0046, pitch=0.0066, radius=0.0006)
            for q in (2, -3):
                hw.stitches(v[:, q], nn[:, q], length=0.0046, pitch=0.0066, radius=0.0006)
            self.grease.append(p[0][::3])
            # the strap: along the arm, off its end, and round to the spine
            side = sl['side']
            mid = 20
            a = v[8:, mid]
            na = nn[8:, mid]
            fr0, th0 = self.spot(a[-1])
            go = (np.linspace(0, 1, 13)[1:] * 0.97)
            bp, bn = self.surf(fr0 + (self.HAUL - fr0) * go, th0 * (1 - go) + 0.0)
            bp, bn = self._rest_on(bp, bn, 0.0030, 2)
            path, nor = np.vstack([a[::4], bp]), np.vstack([na[::4], bn])
            path = _smooth_line(path, 2)
            even = catmull(path, 130)
            near = np.argmin(np.linalg.norm(even[:, None] - path[None], axis=2), 1)
            nor = norm(_smooth_line(nor[near], 12))
            hw.strap(even + nor * 0.0012, nor, width=0.026, thick=0.0042)
            self.grease.append(even[::4])
            for q in (4, 12, 20):
                for d in (-1, 1):
                    w = norm(np.cross(nor[q], even[q + 1] - even[q - 1])) * 0.0078 * d
                    hw.rivet(even[q] + w + nor[q] * 0.0056, nor[q], 0.0035)
                self.irons.append((even[q], 0.007))
        p, n = self.lay([(self.HAUL, 14), (self.HAUL, -14)], 30, 0.006)
        hw.buckle(p[15], norm(p[16] - p[14]), n[15], width=0.027, length=0.034)

    def _behind(self):
        """Down the back, and the strap between the legs."""
        hw = self.hardware('shoulders')
        for side in (1, -1):
            p, n = self.lay([(0.96, 24 * side), (0.78, 25 * side), (0.50, 23 * side), (self.BELT, 27 * side)], 110, 0.002)
            hw.strap(p, n, width=0.024)
            hw.rivet(p[-3] + n[-3] * 0.0048, n[-3], 0.0045)
            hw.buckle(p[12] + n[12] * 0.004, norm(p[13] - p[11]), n[12], width=0.024, length=0.030)
            self.grease.append(p[::4])
        for k, frac in enumerate((0.32, 0.52, 0.72)):
            hw = self.hardware('tab%d' % k)
            p, n = self.lay([(frac, 34), (frac, 12), (frac, -12), (frac, -34)], 60, 0.0045)
            hw.strap(p, n, width=0.026)
            i = 20
            hw.buckle(p[i], norm(p[i + 1] - p[i - 1]), n[i], width=0.026, length=0.030)
            for e in (2, -3):
                hw.rivet(p[e] + n[e] * 0.0048, n[e], 0.0046)
        hw = self.hardware('crotch')
        front, fn = self.surf(self.across(*self.WAIST)[0][:1], np.array([math.pi]))
        low, ln = self.at(0.006, math.pi)
        under, un = self.bird.body_point(np.array([-0.125, -0.165, -0.205, -0.240]), -math.pi / 2, 0.012)
        ctrl = np.vstack([front + fn * 0.007, low + ln * 0.006, under])
        path = catmull(ctrl, 80)
        nrm = np.vstack([fn, ln, un])
        near = np.array([int(np.argmin(np.linalg.norm(ctrl - q, axis=1))) for q in path])
        nor = norm(_smooth_line(nrm[near], 6))
        hw.strap(path, nor, width=0.030)
        hw.buckle(path[8] + nor[8] * 0.003, norm(path[10] - path[6]), nor[8], width=0.030, length=0.036)
        self.irons.append((path[8], 0.02))

    # ------------------------------------------------------------ mending

    def _patch(self, sample, centre, scale, size, turn, seed, group, tone, crude=True):
        """A piece of other cloth sewn on: sample(i, j) gives the surface, scale metres per row and column."""
        rng = np.random.default_rng(seed)
        nu, nv = 30, 34
        a, b = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
        w = np.stack([a, b], -1)
        jag = 1 + (geo.noise(w * 1.0, 3.2, seed) - 0.5) * 0.16
        x, y = a * size[0] / 2 * jag, b * size[1] / 2 * (1 + (geo.noise(w, 2.6, seed + 1) - 0.5) * 0.16)
        c, s = math.cos(turn), math.sin(turn)
        p, n = sample(centre[0] + (x * c - y * s) / scale[0], centre[1] + (x * s + y * c) / scale[1])
        rim = np.minimum(1 - np.abs(a), 1 - np.abs(b))
        h = 0.0016 + 0.0016 * smoothstep(0.0, 0.25, rim) * geo.noise(p, 60.0, seed + 2) \
            + 0.0012 * np.sin((a * size[0] + b * size[1]) * 260 + 6 * geo.noise(p, 30.0, seed + 3)) * smoothstep(0.35, 0.05, rim)
        P = p + n * h[..., None]
        P[rim < 1e-6] = (p + n * 0.0004)[rim < 1e-6]
        stain, rust = self._soil(P, n, seed + 5, -0.05)
        edge = np.minimum((1 - np.abs(a)) * size[0] / 2, (1 - np.abs(b)) * size[1] / 2)
        marks = np.stack([rust, edge.ravel(), _proud(P, n, False, 2, 0.0008).ravel()], 1)
        uv = np.stack([x + seed * 0.37, y + seed * 0.21, 0 * x], -1).reshape(-1, 3)
        self._object('_jacket_patch', P.reshape(-1, 3), geo.grid_faces(nu, nv), np.tile(tone, (nu * nv, 1)), uv, stain, marks, group)
        # whipped round the edge by somebody in a hurry
        hw = self.hardware(group)
        idx = [(0, j) for j in range(nv)] + [(i, nv - 1) for i in range(nu)] + [(nu - 1, j) for j in range(nv)[::-1]] + [(i, 0) for i in range(nu)[::-1]]
        ij = np.array(idx)
        E, EN = P[ij[:, 0], ij[:, 1]], n[ij[:, 0], ij[:, 1]]
        mid = P[nu // 2, nv // 2]
        arc = geo.arclen(E)
        at = np.arange(0.004, arc[-1], 0.0098)
        at = at + rng.normal(0, 0.0014, len(at))
        for q in at:
            e = np.array([np.interp(q, arc, E[:, k]) for k in range(3)])
            en = norm(np.array([np.interp(q, arc, EN[:, k]) for k in range(3)]))
            t = norm(np.array([np.interp(q + 0.003, arc, E[:, k]) for k in range(3)]) - np.array([np.interp(q - 0.003, arc, E[:, k]) for k in range(3)]))
            into = np.cross(en, t)
            into = into * (1.0 if np.dot(into, mid - e) > 0 else -1.0)
            lean = t * rng.normal(0.0024, 0.0012)
            p0, p1 = e - into * rng.uniform(0.0025, 0.0045) - lean, e + into * rng.uniform(0.0035, 0.0060) + lean
            arch = catmull([p0 - en * 0.0006, p0 * 0.7 + p1 * 0.3 + en * 0.0020, p0 * 0.25 + p1 * 0.75 + en * 0.0024, p1 + en * 0.0004], 9)
            v, f, tr = geo.tube(arch, 0.00062, 6)
            hw.thread.add(v, f, tr, color=V(0.060, 0.045, 0.030) * rng.uniform(0.5, 1.4))
        self._lint(E, EN, 160, group, long_=0.008)

    def _patches(self):
        ns, nt = self.NS, self.NT
        t = lambda i, j: _bilinear((self.outer, self.nrm), i, j, True)

        def torso(up, deg, size, turn, seed, tone):
            th = math.radians(deg)
            i, j = float(self.frac_at(up, (th + math.pi) % (2 * math.pi) - math.pi)) * (ns - 1), (th + math.pi) / (2 * math.pi) * nt
            p, _ = t(np.array([i, i + 2, i]), np.array([j, j, j + 2]))
            self._patch(t, (i, j), (np.linalg.norm(p[1] - p[0]) / 2, np.linalg.norm(p[2] - p[0]) / 2), size, turn, seed, 'body', tone)

        for q in self.torso_patches:
            torso(*q)
        for which, k, col, size, turn, seed, tone in self.sleeve_patches:
            sl = self.sleeves[which]
            n, m = sl['v'].shape[:2]
            row = k * (n - 1)
            step = sl['arc'][-1] / (n - 1)
            self._patch(lambda i, j, sl=sl: self._on_sleeve(sl, i, j), (row, np.interp(row, np.arange(n), sl['top']) + col), (step, float(sl['width'][int(row)])), size,
                        turn, seed, sl['name'], tone)

    torso_patches = ((0.215, 214, (0.070, 0.085), 0.12, 301, V(0.235, 0.215, 0.165)),)
    # (sleeve: 0 the one on top, how far down it, columns from its top, size, turn, seed, tone)
    sleeve_patches = ((0, 0.36, 2, (0.095, 0.070), 0.10, 302, V(0.225, 0.205, 0.165)),
                      (1, 0.50, -3, (0.060, 0.050), -0.15, 303, V(0.300, 0.250, 0.170)))


# ---------------------------------------------------------------- the jacket

class Jacket(_Build):
    KEY = 'jacket_new'
    # metres along the body axis at which the cloth starts, by angle from the spine (degrees): low on the
    # back, down to the hips on the flanks, cut up round the legs and down again between them
    HEM_AT = (0, 60, 100, 130, 150, 180)
    HEM = (0.012, 0.030, 0.078, 0.180, 0.205, 0.092)
    COLLAR = (0.095, 0.305)     # stretch of neck under the collar: high and stiff (the torso reaches 0.17)
    # body-space points the cloth is wrapped round, from the rear forward
    AXIS = ((-0.200, 0, -0.022), (-0.100, 0, -0.004), (0.020, 0, 0.002), (0.120, 0, 0.022))
    BRIDGE = 10                 # passes by which the pattern spans hollows
    FIT_TOP = 0.13              # metres below the neck end over which that stops, so it fits the neck
    BELT = 0.12                 # the waist belt behind, as a fraction of the way from hem to neck
    HAUL = 0.42                 # where the sleeves' straps are buckled together over the spine, the same
    # where straps go round: (ahead, up) on the bird's body in front and behind, metres
    WAIST = (-0.040, -0.165), (-0.150, 0.105)
    CHEST = (0.236, -0.082), (0.060, 0.150)         # above the arms
    GIRTH = (0.088, -0.160), (-0.055, 0.140)        # over the arms, at the elbows
    NS, NT = 150, 240
    SR, SC = 176, 64            # rows down a sleeve, points round it
    CR, CC = 34, 160            # the collar's
    tone, number, soil = CANVAS, '404', 1.0
    slack = False               # also keep the cloth as it hangs before it is strapped (DressingJacket)

    def __init__(self, bird, sew=False):
        self.bird = bird
        self.groups, self._hardware = [], {}        # (part, group): what goes on together
        self.irons, self.grease = [], []            # where rust weeps from; lines that black grease gathers along
        self._torso_grid()
        self._pattern()
        kept = tailor_path(self.KEY)
        if sew:
            got = self._sew()
            os.makedirs(sew, exist_ok=True)
            np.savez_compressed(os.path.join(sew, self.KEY + '.npz'), **{k: np.asarray(v, np.float32) for k, v in got.items()})
            return
        self.sewn = self._fetch(kept)
        if self.sewn is None:
            print('built NOTE: %s has not been sewn (sew.py); the pattern is shown as cut' % self.KEY, flush=True)
            self.sewn = self._sew(still=True)
        self._cloth()

    def _fetch(self, kept):
        if not os.path.exists(kept):
            return None
        with np.load(kept) as z:
            got = {k: z[k].astype(float) for k in z.files}
        if got.get('torso', np.zeros(0)).shape != (self.NS, self.NT, 3) or got['sleeve1'].shape[:2] != (self.SR, self.SC):
            return None
        b = self.bird
        if np.abs(got['frame'][3] - b.c).max() > 1e-5 or np.abs(got['frame'][:3] - b.rb).max() > 1e-5:
            c, R = got['frame'][3], got['frame'][:3]            # sewn on a body that sat a little differently
            for k in got:
                if k != 'frame':
                    got[k] = got[k] @ R @ b.rb.T if k.endswith('_n') else (got[k] - c) @ R @ b.rb.T + b.c
        return got

    def hardware(self, group):
        """Straps and stitching that go on together."""
        if group not in self._hardware:
            self._hardware[group] = Hardware(self.bird.seed + 40 + len(self._hardware))
        return self._hardware[group]

    def _bind(self, ob, group='body'):
        if ob.type == 'CURVES':
            n = len(ob.data.attributes['position'].data)
            co = np.empty(n * 3, np.float32)
            ob.data.attributes['position'].data.foreach_get('vector', co)
            co = co.reshape(-1, 3).astype(float)
        else:
            co = geo.mesh_arrays(ob.data)[0]
        self.bird.bind_part(ob, weights=self.bird.weights(co))
        self.groups.append((self.bird.part(ob), group))
        return ob

    # ------------------------------------------------------------ the pattern

    def _torso_grid(self):
        b, ns, nt = self.bird, self.NS, self.NT
        s = geo.arclen(b.curve)
        base = b.c + b.rb @ V(0.185, 0, 0.075)
        i0 = int(np.argmin(np.linalg.norm(b.curve - base, axis=1)))
        neck_at = lambda f: b.curve[min(len(s) - 1, int(np.searchsorted(s, s[i0] + f * (s[-1] - s[i0]))))]
        pts = [b.from_body(V(*q)[None])[0] for q in self.AXIS]
        pts += [neck_at(0.0) * 0.8 + b.from_body(V(0.17, 0, 0.04)[None])[0] * 0.2, neck_at(0.09), neck_at(0.17)]
        axis = catmull(pts, 400)
        T, N, S = geo.frames(axis, up=b.rb @ V(0, 0, 1))
        sa = geo.arclen(axis)
        L = float(sa[-1])
        th = np.linspace(-math.pi, math.pi, nt, endpoint=False)
        # where the cloth starts, in metres along the axis, by angle from the spine
        hem = np.interp(np.abs(np.degrees(th)), self.HEM_AT, self.HEM)
        for _ in range(60):
            hem = (np.roll(hem, 1) + hem * 2 + np.roll(hem, -1)) / 4
        SM = hem[None, :] + (L - hem[None, :]) * np.linspace(0, 1, ns)[:, None]
        fi = np.interp(SM, sa, np.arange(400))
        i = np.clip(fi.astype(int), 0, 398)
        a = (fi - i)[..., None]
        pos = axis[i] * (1 - a) + axis[i + 1] * a
        nn = norm(N[i] * (1 - a) + N[i + 1] * a)
        ss = norm(S[i] * (1 - a) + S[i + 1] * a)
        self.skin_tree = geo.bvh(b.skin_v, b.skin_tris)
        dirs = nn * np.cos(th)[None, :, None] + ss * np.sin(th)[None, :, None]
        R = np.zeros((ns, nt))
        for r in range(ns):
            for j in range(nt):
                _, _, d = geo.ray(self.skin_tree, pos[r, j], dirs[r, j], 0.6)
                R[r, j] = 0.10 if d is None else d
        raw = np.minimum(R, 0.24)
        # up the neck a ray may run on inside it: no wider there than the neck is
        high = smoothstep(L - 0.16, L - 0.06, SM)
        raw = raw * (1 - high) + np.minimum(raw, 1.22 * np.median(raw, axis=1, keepdims=True)) * high
        # cloth bridges hollows instead of following them
        R = raw
        for _ in range(self.BRIDGE):
            R = np.maximum(R, _blur(R, 1))
        R = _blur(R, 3)
        if self.FIT_TOP:
            near = smoothstep(L - self.FIT_TOP, L - 0.015, SM)
            R = R * (1 - near) + _blur(raw, 3) * near
        # the rows so far are planes across the body's axis, which crowd together on the breast under the neck: deal
        # them out again by the length of cloth down each column
        q = pos + dirs * (R + PLUME_GAP)[..., None]
        run = np.vstack([np.zeros((1, nt)), np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=2), axis=0)])
        want = np.linspace(0, 1, ns)
        row = np.stack([np.interp(want * run[-1, j], run[:, j], np.arange(ns)) for j in range(nt)], 1)
        for _ in range(12):
            row = (np.roll(row, 1, 1) + 2 * row + np.roll(row, -1, 1)) / 4
        i = np.clip(row.astype(int), 0, ns - 2)
        f, J = row - i, np.arange(nt)[None]
        pick = lambda g: g[i, J] * (1 - f.reshape(f.shape + (1,) * (g.ndim - 2))) + g[i + 1, J] * f.reshape(f.shape + (1,) * (g.ndim - 2))
        pos, dirs, R, SM = pick(pos), norm(pick(dirs)), pick(R), pick(SM)
        q = pos + dirs * (R + PLUME_GAP)[..., None]
        self.long = np.linalg.norm(np.diff(q, axis=0), axis=2).sum(0)       # metres of cloth from hem to neck
        self.axis, self.th, self.dirs, self.R, self.SM, self.hem = pos, th, dirs, R, SM, hem
        self.L = L
        self.line, self.line_s, self.line_N, self.line_S = axis, sa, N, S
        self.line_T = T
        self.axis_kd = geo.kd(axis)

    def covered(self, pts, margin=0.0, reach=0.03):
        """Points hidden under the torso cloth or the collar (their feathers are not grown)."""
        idx = geo.nearest_index(self.axis_kd, pts)
        d = pts - self.line[idx]
        along = np.sum(d * self.line_T[idx], axis=1)
        s = self.line_s[idx] + along
        out = d - self.line_T[idx] * along[:, None]
        th = np.arctan2(np.sum(out * self.line_S[idx], axis=1), np.sum(out * self.line_N[idx], axis=1))
        ns, nt = self.R.shape
        j = ((th + math.pi) / (2 * math.pi) * nt).astype(int) % nt
        hem = self.hem[j]
        row = np.clip((self.SM[:, j] < s[None]).sum(0) - 1, 0, ns - 1)
        torso = (s > hem + margin) & (s < self.L - margin) & (np.linalg.norm(out, axis=1) < self.R[row, j] + reach)
        b = self.bird
        k = geo.nearest_index(b.curve_kd, pts)
        t = b.curve_t[k]
        collar = (t > self.COLLAR[0]) & (t < self.COLLAR[1]) & (np.linalg.norm(pts - b.curve[k], axis=1) < 0.12)
        hidden = torso | collar
        # the breast bulges out past the end of that axis: there, ask the cloth itself which side of it a point is on
        left = np.flatnonzero(~hidden)
        if len(left) and getattr(self, 'nrm', None) is not None:
            skip = 2
            cloth, face = self.outer[::skip, ::skip], self.nrm[::skip, ::skip]
            lo, hi = cloth.reshape(-1, 3).min(0) - 0.01, cloth.reshape(-1, 3).max(0) + 0.01
            left = left[((pts[left] > lo) & (pts[left] < hi)).all(1)]
        if len(left) and getattr(self, 'nrm', None) is not None:
            near = geo.nearest_index(geo.kd(cloth.reshape(-1, 3)), pts[left])
            e = pts[left] - cloth.reshape(-1, 3)[near]
            row = near // cloth.shape[1]
            under = (np.sum(e * face.reshape(-1, 3)[near], axis=1) < 0.001) & (np.linalg.norm(e, axis=1) < 0.05)
            hidden[left[under & (row > 3) & (row < len(cloth) - 5)]] = True
        return hidden

    def _pattern(self):
        self.outer = self.axis + self.dirs * (self.R + PLUME_GAP)[..., None]
        self._normals()

    def _normals(self):
        n = tailor.normals(self.outer)
        flip = np.sign(np.sum(n * self.dirs, axis=-1))[..., None]
        self.nrm = n * np.where(flip == 0, 1, flip)

    def frac_at(self, up, theta):
        """How far from hem (0) to neck (1) a point `up` metres of cloth above the hem is."""
        return up / np.interp(theta, self.th, self.long, period=2 * math.pi)

    def at(self, up, theta, lift=0.0):
        """Point and normal on the cloth at (metres of cloth above the hem, angle from the spine)."""
        up, theta = np.broadcast_arrays(np.atleast_1d(np.asarray(up, float)), np.asarray(theta, float))
        p, n = self.surf(self.frac_at(up, theta), theta)
        return p + n * lift, n

    def across(self, front, back, count=150):
        """Where a level cut through the body crosses the cloth: (fraction, angle) from the spine round. front and
        back: (x, z) of the bird's body, metres."""
        f, k = (self.bird.from_body(V(q[0], 0, q[1])[None])[0] for q in (front, back))
        m = norm(np.cross(f - k, self.bird.rb @ V(0, 1, 0)))
        d = (self.axis + self.dirs * (self.R + PLUME_GAP)[..., None] - f) @ m
        if d[-1].mean() < 0:
            d = -d
        ns, nt = d.shape
        row = np.empty(nt)
        for j in range(nt):
            i = int(np.flatnonzero(d[:, j] < 0)[-1]) if (d[:, j] < 0).any() else 0
            i = min(i, ns - 2)
            row[j] = np.clip(i - d[i, j] / (d[i + 1, j] - d[i, j] + 1e-9), i, i + 1)
        for _ in range(8):
            row = (np.roll(row, 1) + 2 * row + np.roll(row, -1)) / 4
        th = np.linspace(-math.pi, math.pi, count, endpoint=False)
        return np.interp(th, self.th, row, period=2 * math.pi) / (ns - 1), th

    def spot(self, p):
        """(fraction, angle) of the place on the cloth nearest to a point."""
        i = int(np.argmin(np.linalg.norm(self.outer.reshape(-1, 3) - p, axis=1)))
        return i // self.NT / (self.NS - 1), float(self.th[i % self.NT])

    def surf(self, frac, theta):
        """Point and normal on the outer cloth at (fraction along the axis, angle)."""
        ns, nt = self.R.shape
        frac = np.clip(np.asarray(frac, float), 0, 1)
        return _bilinear((self.outer, self.nrm), frac * (ns - 1),
                         (np.asarray(theta, float) + math.pi) / (2 * math.pi) * nt, True)

    # ------------------------------------------------------------ sewing: only sew.py comes here

    def _ring(self, front, back, count=150, closed_up=0.0):
        """A taut strap round the body: (points, normals) from the spine round, at the skin."""
        p, n = self.surf(*self.across(front, back, count))
        p = p - n * (PLUME_GAP - SKIN_GAP - 0.0010 + closed_up)
        return _taut(p, n)

    # the way an arm goes, in millimetres of the bird's body (ahead, its own side, up): shoulder, elbow, across the
    # breast, round the other flank and up behind
    ARM = ((236, 74, 146), (205, 112, 112), (150, 155, 60), (85, 168, 0), (48, 160, -58), (78, 122, -112), (138, 55, -140),
           (168, 0, -130), (190, -60, -100), (186, -118, -52), (138, -155, 12), (75, -164, 66), (18, -152, 102))

    def _arm(self, side, field, clear, still):
        """The line a sleeved arm takes over `field`, its frames, and how wide and thick the arm is."""
        n = self.SR
        q = catmull(np.array(self.ARM, float) * (0.001, 0.001 * side, 0.001), 300)
        p0 = self.bird.from_body(q)
        near = geo.nearest_index(self.axis_kd, p0)
        n0 = p0 - self.line[near]
        n0 = norm(n0 - self.line_T[near] * np.sum(n0 * self.line_T[near], axis=1)[:, None])
        for _ in range(4):              # on to the surface, whatever this bird's build
            d, g = field(p0.astype(np.float32))
            p0 = p0 - g * d[:, None]
            p0 = _smooth_line(p0, 6)
        n0 = norm(_smooth_line(norm(field((p0 + n0 * 0.02).astype(np.float32))[1] + 0.35 * n0), 40))
        p0, n0 = _even(p0, n, n0)
        n0 = norm(n0)
        # taut over whatever is there: the lowest line that clears it, then smoothed without sinking in
        hs = np.linspace(-0.03, 0.10, 66)
        P = p0[None] + n0[None] * hs[:, None, None]
        d = field(P.reshape(-1, 3).astype(np.float32))[0].reshape(len(hs), n)
        low = np.array([hs[min(np.flatnonzero(d[:, i] < clear)[-1] + 1, len(hs) - 1)] if (d[:, i] < clear).any() else hs[0]
                        for i in range(n)])
        h = low.copy()
        for _ in range(160):
            h[1:-1] = h[1:-1] * 0.5 + (h[:-2] + h[2:]) * 0.25
            h = np.maximum(h, low)
        line = _smooth_line(p0 + n0 * h[:, None], 6)
        line, n0 = _even(line, n, n0)
        T = norm(np.gradient(line, axis=0))
        N = norm(n0 - T * np.sum(n0 * T, axis=1)[:, None])
        k = np.linspace(0, 1, n)
        half = np.interp(k, [0, 0.06, 0.20, 0.33, 0.44, 0.62, 0.84, 0.94, 1],
                         [0.050, 0.052, 0.049, 0.048, 0.046, 0.044, 0.039, 0.036, 0.033])
        thick = np.interp(k, [0, 0.05, 0.18, 0.33, 0.45, 0.62, 0.84, 0.93, 1],
                          [0.003, 0.015, 0.034, 0.041, 0.032, 0.024, 0.017, 0.009, 0.005])
        return dict(line=line, T=T, N=N, half=half, thick=thick)

    def _squeeze(self, arm, strap, width):
        """An arm goes thinner under a strap."""
        d = np.min(np.linalg.norm(arm['line'][:, None] - strap[0][None], axis=2), axis=1)
        arm['thick'] = arm['thick'] * (1 - 0.42 * np.exp(-(np.maximum(d - 0.022, 0) / (width * 0.7)) ** 2))

    def _over(self, meshes, p, n, lift=0.0030):
        """A line resting on the outermost of several meshes, bridging the hollows between."""
        base, verts, faces = 0, [], []
        for v, f in meshes:
            verts.append(v)
            faces.append(np.asarray(f) + base)
            base += len(v)
        tree = geo.bvh(np.vstack(verts), np.vstack(faces))
        h = np.zeros(len(p))
        for i in range(len(p)):
            hit, _, _ = geo.ray(tree, p[i] + n[i] * 0.13, -n[i], 0.16)
            if hit is not None:
                h[i] = np.dot(hit - p[i], n[i])
        return p + n * (h + lift)[:, None]

    def _sew(self, still=False):
        """Everything the solver makes: torso (and torso_loose), sleeve1, sleeve2, collar, the arms' lines, and the
        straps that pressed the cloth."""
        b = self.bird
        rng = np.random.default_rng(b.seed + 500)
        run = lambda k: 0 if still else k
        near = np.linalg.norm(b.skin_v - (b.c + b.rb @ V(0.05, 0, 0.05)), axis=1) < 0.42
        box = b.skin_v[near]
        body = tailor.Field(b.skin_v, b.skin_tris, 0.008, lo=box.min(0), hi=box.max(0))
        L, th = self.L, self.th
        TH = np.ones((self.NS, 1)) * th[None]
        FR = np.linspace(0, 1, self.NS)[:, None] * np.ones((1, self.NT))
        front = 0.5 - 0.5 * np.cos(TH)

        waist = self._ring(*self.WAIST, closed_up=0.003)
        chest = self._ring(*self.CHEST, closed_up=0.002)
        got = dict(waist=waist[0], waist_n=waist[1], chest=chest[0], chest_n=chest[1])

        # rough arms on the pattern: only to know where the torso will be pressed flat under them
        first = [self._arm(side, body, 0.004, still) for side in (-1, 1)]
        belts = [tailor.Strap(*waist, 0.036, True), tailor.Strap(*chest, 0.026, True)]
        presses = [tailor.Strap(a['line'][24:-6:4] + a['N'][24:-6:4] * 0.003, a['N'][24:-6:4], 0.062, slope=0.55,
                                reach=0.030) for a in first]

        def torso(start, ease_round, ease_down, straps, steps, gap, seed, pull, weight=0.9):
            x0, fine = np.asarray(start, float), None
            dirs_, SU = self.dirs, FR * self.long[None]
            gather = _folds(SU, TH, 0.145, 0.028, seed + 3, 5.0, 1.5) * 0.7 + _folds(SU, TH, 0.145, 0.050, seed + 4, 1.6, -4.0) * 0.5
            lift_ = 0.0070 * smoothstep(1.0, 0.86, FR) * smoothstep(0.0, 0.06, FR)
            for level, (dec, count, iters) in enumerate(((2, steps[0], 12), (1, steps[1], 16))):
                pat = x0[:: dec, :: dec]
                hang = x0 + dirs_ * (gather * lift_)[..., None]
                P = np.stack([FR * 0.4, np.cos(TH) * 0.145, np.sin(TH) * 0.145], axis=-1)[:: dec, :: dec]
                wild = 1 + (geo.fbm(P, 16.0, 3, seed) - 0.5) * 0.16
                er = (ease_round * wild)[:: 1] if np.ndim(ease_round) == 0 else ease_round[:: dec, :: dec] * wild
                ed = (ease_down if np.ndim(ease_down) == 0 else ease_down[:: dec, :: dec]) * (2 - wild)
                begin = hang[:: dec, :: dec] if fine is None else tailor.finer(fine, True, self.NS, self.NT)
                sh = tailor.Sheet(begin, True, (ed, er), pattern=pat,
                                  bends=((1, 0.30), (2, 0.12)) if dec == 2 else ((1, 0.40), (3, 0.16), (5, 0.06)))
                nr, nc = pat.shape[:2]
                idx = np.arange(nr * nc).reshape(nr, nc)
                g = np.full(nr * nc, gap, np.float32)
                fr, tt = FR[:: dec, :: dec], TH[:: dec, :: dec]
                sm = (self.long[None] * FR)[:: dec, :: dec]
                hold = np.clip(smoothstep(0.965, 0.985, fr) + 0.05 * (fr < 0.012), 0, 1)
                to = pat.copy()
                for s0, deg, ds, du, rad, power in pull:
                    du0 = (tt - math.radians(deg) + math.pi) % (2 * math.pi) - math.pi
                    r = np.hypot(sm - s0, du0 * 0.145)
                    w = np.exp(-(r / rad) ** 2) * power
                    to = to + (np.gradient(pat, axis=0) / np.maximum(np.linalg.norm(np.gradient(pat, axis=0), axis=-1, keepdims=True), 1e-6) * ds
                               + np.gradient(pat, axis=1) / np.maximum(np.linalg.norm(np.gradient(pat, axis=1), axis=-1, keepdims=True), 1e-6) * du) * (w > 0.02)[..., None]
                    hold = np.maximum(hold, w)
                sel = np.flatnonzero(hold.ravel() > 0.02)
                p0, p1, w = pat.reshape(-1, 3)[sel], to.reshape(-1, 3)[sel], hold.ravel()[sel]
                ramp = (lambda k: min(1.0, k / 0.6)) if level == 0 else (lambda k: 1.0)
                fine = tailor.settle(sh, body, g, straps, None, lambda k: (sel, p0 + (p1 - p0) * ramp(k), w), run(count),
                                     iters, gravity=weight, drag=0.25, say='torso %d' % level)
            return tailor.finer(fine, True, self.NS, self.NT) if fine.shape[0] != self.NS else fine

        # fuller at the belly and the flanks, fitted at the neck
        full = smoothstep(1.0, 0.70, FR)
        er = 1.0 + (0.090 + 0.060 * front) * full - 0.045 * smoothstep(0.03, 0.0, FR)
        ed = 1.0 + 0.085 * full + 0.045 * front * full
        # (metres above the hem, degrees, pulled up, pulled round, radius, strength): seams, rivets and buckles
        # dragging at it
        fr_w = self.across(*self.WAIST)[0]
        up_w = lambda deg: float(np.interp(math.radians(deg), th, np.interp(th, np.linspace(-math.pi, math.pi, 150, endpoint=False), fr_w) * self.long, period=2 * math.pi))
        pull = [(0.400, 36, -0.012, 0.012, 0.020, 0.8), (0.400, -36, -0.012, -0.012, 0.020, 0.8),
                (up_w(150), 158, 0.0, 0.008, 0.018, 0.5), (up_w(150), 140, 0.0, -0.008, 0.018, 0.5),
                (0.020, 176, -0.012, 0.0, 0.016, 0.8), (0.020, -176, -0.012, 0.0, 0.016, 0.8),
                (0.180, 100, 0.006, 0.010, 0.018, 0.55), (0.200, -98, 0.006, -0.010, 0.018, 0.55),
                (0.130, 160, 0.006, 0.010, 0.012, 0.5),
                (0.120, -164, 0.004, -0.010, 0.012, 0.5), (0.150, 128, -0.004, 0.010, 0.014, 0.5)]
        out = torso(self.outer, er, ed, belts + presses, (110, 60), 0.0065, b.seed + 501, pull)
        got['torso'] = out
        if self.slack:
            slack = 0.044 * (1 - 0.88 * smoothstep(0.45, 0.92, FR))
            start = self.axis + self.dirs * (self.R + 0.010 + slack)[..., None]
            got['torso_loose'] = torso(start, 1.0 + 0.05 * full, 1.0 + 0.10 * full, [], (70, 40), 0.008, b.seed + 502, [])

        tv, tf = _closed(out)
        keep = self.outer, self.nrm
        self.outer = out
        self._normals()
        chestwall = tailor.Field(tv, tf, 0.008, margin=0.085)
        arms = {}
        arms[-1] = self._arm(-1, chestwall, 0.0045, still)
        # where the straps over the arms will run, so that the arms can be squeezed under them
        g0 = self._ring(*self.GIRTH)
        self._squeeze(arms[-1], g0, 0.030)
        m2 = _pad_mesh(*(arms[-1][k] for k in ('line', 'T', 'N', 'half', 'thick')))
        both = chestwall.union(_sampler(m2, chestwall))
        arms[1] = self._arm(1, both, 0.0060, still)
        self._squeeze(arms[1], g0, 0.030)
        m1 = _pad_mesh(*(arms[1][k] for k in ('line', 'T', 'N', 'half', 'thick')))
        rest = self._over(((tv, tf), m2, m1), g0[0], g0[1], 0.0022)
        girth = _taut(rest, g0[1])
        near = np.linalg.norm(arms[1]['line'][:, None] - arms[-1]['line'][None], axis=2)
        near[: self.SR // 3] = near[:, : self.SR // 3] = 9.0
        i, j = np.unravel_index(near.argmin(), near.shape)
        fr0, th0 = self.spot(arms[-1]['line'][j])
        long0 = float(np.interp(th0, th, self.long, period=2 * math.pi))
        lp, ln = self.surf(fr0 + np.linspace(-0.070, 0.066, 40) / long0, np.full(40, th0))
        ln = norm(_smooth_line(ln, 20))
        lp = self._over(((tv, tf), m2, m1), lp, ln, 0.0005)
        h = np.sum((lp - lp[0]) * ln, axis=1)
        lp = _smooth_line(lp, 10)
        got.update(girth=girth[0], girth_n=girth[1], loop=lp, loop_n=ln)
        over = [tailor.Strap(*girth, 0.030, True), tailor.Strap(lp, ln, 0.028)]

        under = chestwall
        for side in (-1, 1):
            a = arms[side]
            name = 'sleeve1' if side > 0 else 'sleeve2'
            got[name] = self._sleeve_cloth(a, under, over, run, b.seed + 510 + side)
            for k in ('line', 'T', 'N'):
                got['%s_%s' % (name, k)] = a[k]
            got[name + '_size'] = np.stack([a['half'], a['thick'], a['thick']], 1)
            if side < 0:
                under = chestwall.union(_sampler(_closed(got[name]), chestwall))
        got['collar'], got['throat'], got['throat_n'] = self._collar_cloth(body, run)
        self.outer, self.nrm = keep
        got['frame'] = np.vstack([b.rb, b.c])
        return got

    def _sleeve_cloth(self, a, under, over, run, seed):
        n, m = self.SR, self.SC
        k = np.linspace(0, 1, n)
        ph = np.linspace(0, geo.TAU, m, endpoint=False)
        c, s = np.cos(ph), np.sin(ph)
        half, thick, line, T, N = (a[q] for q in ('half', 'thick', 'line', 'T', 'N'))
        A = np.cross(N, T)
        r = (np.abs(c) ** 2.4 + np.abs(s) ** 2.4) ** (-1 / 2.4)
        X = (line[:, None] + A[:, None] * ((half[:, None] + 0.003) * r * c)[..., None]
             + N[:, None] * (thick[:, None] * 0.5 + (thick[:, None] * 0.5 + 0.0025) * r * s)[..., None])
        round_ = np.linalg.norm(np.roll(X, -1, 1) - X, axis=-1).sum(1)
        out = norm(X - (line + N * (thick * 0.5)[:, None])[:, None])
        # cut wider than the arm, gathered into the shoulder seam, and nothing like as bent as the arm is
        ease = np.interp(k, [0, 0.03, 0.10, 0.33, 0.45, 0.80, 0.92, 1], [1.16, 1.28, 1.26, 1.32, 1.28, 1.22, 1.13, 1.03])
        round_ = _smooth_line(np.maximum(round_, 0.150)[:, None], 10)[:, 0] * ease
        arc = geo.arclen(line)
        long_ = 1.01 + 0.13 * np.exp(-((k - 0.34) / 0.10) ** 2) + 0.05 * np.exp(-((k - 0.62) / 0.08) ** 2) \
            + 0.05 * np.exp(-((k - 0.12) / 0.07) ** 2)
        # it starts out gathered in long folds, which the solver then finds room for
        KA, PH = arc[:, None] * np.ones((1, m)), np.ones((n, 1)) * ph[None]
        bend = np.exp(-((k - 0.34) / 0.09) ** 2)[:, None]
        gather = _folds(KA, PH, 0.034, 0.021, seed + 7, 5.5, 9.0) * (1 - 0.5 * bend) + 0.8 * bend * _folds(KA, PH, 0.034, 0.030, seed + 8, 0.55)
        start = X + out * (gather * np.interp(k, [0, 0.05, 0.12, 0.9, 1], [0, 0.003, 0.0068, 0.0060, 0.001])[:, None] + 0.002)[..., None]
        run_ = np.concatenate([[0], np.cumsum(np.diff(arc) * long_[1:])])
        flat = np.stack([run_[:, None] * np.ones((1, m)), (round_ / geo.TAU)[:, None] * c, (round_ / geo.TAU)[:, None] * s], -1)
        wild = 1 + (geo.fbm(flat, 34.0, 3, seed) - 0.5) * 0.18
        pin_rows = np.r_[0, 1, n - 3, n - 2, n - 1]
        x = None
        for dec, steps, iters in ((2, 90, 12), (1, 55, 16)):
            pat = flat[:: dec, :: dec]
            begin = start[:: dec, :: dec] if x is None else tailor.finer(x, True, n, m)
            sh = tailor.Sheet(begin, True, (wild[:: dec, :: dec], 2 - wild[:: dec, :: dec]), pattern=pat, shear=0.14,
                              bends=((1, 0.22),) if dec == 2 else ((1, 0.34), (3, 0.10)))
            nr, nc = pat.shape[:2]
            core = tailor.Core(line[:: dec], T[:: dec], N[:: dec], half[:: dec], np.maximum(thick[:: dec], 0.004))
            rows = np.unique(np.clip(pin_rows // dec, 0, nr - 1))
            idx = (rows[:, None] * nc + np.arange(nc)).ravel()
            # held loosely to the arm all along (it is tied, buttoned and hauled at), so that it creases, not slides
            every = np.arange(nr * nc)
            soft = np.full(nr * nc, 0.0060 if dec == 2 else 0.0030)
            soft[idx] = 1.0
            home = X[:: dec, :: dec].reshape(-1, 3)
            x = tailor.settle(sh, under, 0.0028, (), core, lambda k_: (every, home, soft), run(steps), iters,
                              gravity=0.45, drag=0.25, say='sleeve %d' % dec)
        if run(1):
            x = tailor.pressed(x, over, under, 0.0026)
        return x

    def _collar_cloth(self, body, run):
        b = self.bird
        s = geo.arclen(b.curve)
        i0 = int(np.argmin(np.abs(b.curve_t - 0.001) + (b.curve_t <= 0) * 1.0))
        span = s[-1] - s[i0]
        a, c = s[i0] + self.COLLAR[0] * span, s[i0] + self.COLLAR[1] * span
        nh, nt = self.CR, self.CC
        path = np.stack([np.interp(np.linspace(a, c, nh), s, b.curve[:, k]) for k in range(3)], axis=1)
        T, N, S = geo.frames(path, up=b.rb @ V(-1, 0, 0))
        th = np.linspace(-math.pi, math.pi, nt, endpoint=False)
        dirs = N[:, None, :] * np.cos(th)[None, :, None] + S[:, None, :] * np.sin(th)[None, :, None]
        R = np.full((nh, nt), 0.06)
        for i in range(nh):
            for j in range(nt):
                _, _, d = geo.ray(self.skin_tree, path[i], dirs[i, j], 0.2)
                if d is not None:
                    R[i, j] = min(d, 0.095)
        R = _blur(R, 14)
        k = np.linspace(0, 1, nh)[:, None]
        X = path[:, None, :] + dirs * (R + 0.0075 + 0.0060 * k ** 2)[..., None]
        P = np.stack([k * 0.09 * np.ones((1, nt)), np.cos(th)[None] * 0.075 * np.ones((nh, 1)), np.sin(th)[None] * 0.075 * np.ones((nh, 1))], -1)
        wild = 1 + (geo.fbm(P, 22.0, 3, b.seed + 520) - 0.5) * 0.14
        row = int(nh * 0.56)
        tp, tn = _taut(X[row] - dirs[row] * 0.0040, dirs[row])
        sh = tailor.Sheet(X, True, (1.13 * wild, 1.045 * (2 - wild)), bends=((1, 0.5), (3, 0.22), (5, 0.10)))
        idx = np.arange(nt * 2)
        hold = X.reshape(-1, 3)[idx]
        top = np.arange((nh - 1) * nt, nh * nt)
        rim = X.reshape(-1, 3)[top] - np.repeat(T[-1][None], nt, 0) * (0.006 + 0.007 * geo.noise(P[-1], 30.0, b.seed + 521))[:, None]
        ii, tt = np.r_[idx, top], np.vstack([hold, rim])
        ww = np.r_[np.ones(len(idx)), np.full(nt, 0.10)]
        x = tailor.settle(sh, body, 0.0050, [tailor.Strap(tp, tn, 0.020, True)], None, lambda k_: (ii, tt, ww), run(110), 14,
                          gravity=1.5, drag=0.25, say='collar')
        return x, tp, tn


class OldJacket(Jacket):
    """The one the other patient has had on for a long while: greyer, soiled, another number."""
    KEY = 'jacket_old'
    tone, number, soil = V(0.330, 0.302, 0.240), '217', 1.30
    torso_patches = ((0.250, 150, (0.080, 0.070), -0.15, 311, V(0.300, 0.265, 0.185)),
                     (0.170, 205, (0.055, 0.075), 0.10, 312, V(0.170, 0.165, 0.145)))
    sleeve_patches = ((0, 0.66, 0, (0.075, 0.062), 0.08, 313, V(0.320, 0.275, 0.190)),
                      (1, 0.34, 0, (0.085, 0.075), 0.05, 314, V(0.190, 0.180, 0.150)))


# shape= for that patient: dingier white and a thin grey crest, so the two never read as twins
BOUND_SHAPE = dict(tint=(0.82, 0.81, 0.80), crest_col=(0.56, 0.55, 0.54), crest=0.90)


class DressingJacket(Jacket):
    """The same jacket, put on by degrees. dress(k), which Pelican.pose calls with its 'dress': 0 it is not
    there; to WRAPPED it is drawn round from the back, the sleeves hanging; to 0.55 the sleeves are pulled
    across and it tightens; then the straps buckle one by one (0.58, 0.9 are when the buckles ring). A pure
    function of k: between k = 0 and 1 the cloth runs from how it hung loose to how it lies strapped, both settled."""
    slack = True
    WRAPPED = 0.26
    BUNDLE, GROW = 0.15, 0.085      # shaken out from behind the bird by this k; how long before its time a strap starts
    ON = dict(body=0.0, sleeve1=0.0, sleeve2=0.0, collar=0.40, shoulders=0.55, waist=0.58, crotch=0.62, chest=0.64,
              tab0=0.66, tab1=0.74, girth=0.72, loop=0.78, tab2=0.83, haul=0.90)      # the amount each part appears at

    def __init__(self, bird, sew=False):
        super().__init__(bird, sew)
        if sew:
            return
        self._rest = [(part, group, part.rest.copy()) for part, group in self.groups]
        self._where, self._from, self._pace, self._at = {}, {}, {}, None
        self._hang = [self._hanging_path(sl) for sl in self.sleeves]
        self._sag = (self.sewn['torso_loose'] - self.sewn['torso']) if 'torso_loose' in self.sewn else 0 * self.outer
        self._sag = self._sag + self.unstrapped
        self._skin = (self.outer + self._sag)[::4, ::4].reshape(-1, 3)
        self._skin_n, self._skin_kd = self.nrm[::4, ::4].reshape(-1, 3), geo.kd(self._skin)

    def dress(self, k):
        k = float(np.clip(k, 0.0, 1.0))
        if k == self._at:
            return
        self._at = k
        for i, (part, group, rest) in enumerate(self._rest):
            on = k >= 1.0 or k > max(self.ON[group] - (0.12 if group == 'collar' else self.GROW), 0.0)
            _hide(part.ob, not on)
            if not on:
                continue
            part.rest = rest if k >= 1.0 else self._bundled(self._loose(i, rest, group, k), k)
            part._groups, part.dirty = None, True
            if part.rigid is not None:
                part.write(part.rest)
                part.written = False

    def _bundled(self, p, k):
        """The jacket is shaken out from behind the bird: small at its back to begin with, so it never just appears."""
        g = float(smoothstep(-0.02, self.BUNDLE, k))
        if g >= 1.0:
            return p
        back = self.bird.from_body(V(-0.13, 0, 0.02)[None])[0]
        return back + (p - back) * g

    def _arriving(self, p, group, k):
        """How a collar or a strap comes on: the collar is pulled up out of the neck of the jacket, a strap is drawn
        from where it is sewn on. All there at the k in ON."""
        g = float(smoothstep(self.ON[group] - (0.12 if group == 'collar' else self.GROW), self.ON[group], k))
        if g >= 1.0:
            return p
        if group not in self._from:
            every = np.vstack([rest for _, name, rest in self._rest if name == group])
            up = self.line_T[-1]
            self._from[group] = ((every @ up).min(), up) if group == 'collar' else every[np.argmin(every @ self.bird.rb[:, 0])]
        if group == 'collar':
            low, up = self._from[group]
            return p - up * (np.maximum(p @ up - low, 0) * (1 - g) * 0.95)[:, None]
        return self._from[group] + (p - self._from[group]) * max(g, 0.02)

    FLOOR = 0.030                   # how low a sleeve's middle line can go, over the floor under the bird

    def _hanging_path(self, sl):
        """Tangents and normals of a sleeve not yet pulled across: over the shoulder, straight down the side of the
        body, and what is left of its length lying along the floor."""
        side, n = sl['side'], len(sl['line'])
        own = geo.arclen(sl['line'])
        i = int(np.searchsorted(own, 0.185))            # as far as here it lies on the body as it will when strapped
        q = sl['line'][i]
        down = q[2] - self.FLOOR
        fall = [q + V(x, y * side, -z * down) for x, y, z in (
            (-0.004, 0.014, 0.10), (0.004, 0.006, 0.27), (0.000, 0.016, 0.46), (0.016, 0.004, 0.66), (0.022, 0.016, 0.85),
            (0.050, 0.024, 0.965), (0.115, 0.050, 1.0), (0.205, 0.020, 0.985), (0.300, 0.070, 1.0), (0.420, 0.040, 1.0),
            (0.900, 0.090, 1.0))]
        path = catmull(list(sl['line'][:i + 1:max(i // 4, 1)][:4]) + [q] + fall, 500)
        s = geo.arclen(path)
        path = np.stack([np.interp(own, s, path[:, a]) for a in range(3)], 1)
        T, N, _ = geo.frames(path, up=sl['N'][0])
        u = np.linspace(0, 1, n)
        keep = smoothstep(own[i] / own[-1] * 1.15, own[i] / own[-1] * 0.6, u)[:, None]
        N = N * (1 - keep) + sl['N'] * keep
        # empty cloth twists as it hangs
        N = norm(N - T * np.sum(N * T, axis=1)[:, None])
        turn = side * smoothstep(0.12, 0.42, u) * (0.62 + 0.24 * np.sin(u * 8.0 + 1.3 * side))
        N = N * np.cos(turn)[:, None] + np.cross(T, N) * np.sin(turn)[:, None]
        return T, N

    def _loose(self, i, rest, group, k):
        """The rest shape of one part part-way on."""
        b = self.bird
        if group.startswith('sleeve'):
            n = int(group[-1]) - 1
            sl = self.sleeves[n]
            if i not in self._where:        # each vertex in the sleeve's own frame
                rows, m = sl['v'].shape[:2]
                if self._rest[i][0].ob == sl['ob']:
                    near = np.minimum(np.arange(len(rest)) // m, rows - 1)
                else:
                    near = geo.nearest_index(geo.kd(sl['v'].reshape(-1, 3)), rest) // m
                d = rest - sl['line'][near]
                self._where[i] = (near, [np.sum(d * sl[key][near], axis=1)[:, None] for key in 'ANT'])
            near, (a, b_, c) = self._where[i]
            line, T, N, A, e = self._swung(n, k)
            # nothing in it: the two layers lie together and hang in long soft folds, not as a pipe
            limp = ((1 - e[near]) * smoothstep(0.03, 0.22, near / (len(line) - 1.0)))[:, None]
            s = sl['arc'][near][:, None]
            fold = 0.0125 * np.sin(a * 118.0 + 2.2 * np.sin(s * 6.1 + n) + 1.7 * n) + 0.0060 * np.sin(a * 61.0 - s * 9.0 + 2.0 * n)
            sag = 0.0060 * np.sin(s * 47.0 + a * 30.0 + n) * smoothstep(0.35, 0.8, s / sl['arc'][-1])
            return line[near] + A[near] * a * (1 - 0.16 * limp) + N[near] * (b_ * (1 - 0.58 * limp) + (fold + sag) * limp) + T[near] * c
        if i not in self._where:            # round the body's axis: distance along, radius, angle from the spine
            around = None
            if self._rest[i][0].ob == self.torso_ob:    # the open front's two edges lie together at rest: say which
                nc = self.NT + 1                        # is which, or the cloth between them is stretched across the gap
                column = np.arange(len(rest)) % nc
                half = np.concatenate([self._sag, self._sag[:, :1]], 1).reshape(-1, 3)
                sag = np.vstack([half, half])
                around = column
            else:
                sag = self._sag.reshape(-1, 3)[geo.nearest_index(self._cloth_kd(), rest)]
                if group == 'collar':
                    sag = sag * 0.0
            near = geo.nearest_index(self.axis_kd, rest)
            self._where[i] = (near, sag, around)
        near, sag, column = self._where[i]
        tight = float(smoothstep(self.WRAPPED * 0.8, 0.64, k))
        p = rest + sag * (1.0 - tight)
        d = p - self.line[near]
        along = np.sum(d * self.line_T[near], axis=1)
        qn = np.sum(d * self.line_N[near], axis=1)
        qs = np.sum(d * self.line_S[near], axis=1)
        th = np.arctan2(qs, qn)
        if column is not None:
            nc = self.NT + 1
            th = np.where((column < 8) & (th > 2), th - 2 * math.pi, np.where((column > nc - 9) & (th < -2), th + 2 * math.pi, th))
        r = np.hypot(qn, qs)
        wrap = 0.28 + 0.72 * float(smoothstep(0.0, self.WRAPPED, k))
        round_ = group in ('waist', 'chest', 'girth')
        if round_:                          # these come round from behind
            wrap = 0.10 + 0.90 * float(smoothstep(self.ON[group] - self.GROW, self.ON[group], k))
        th = th * wrap
        p = (self.line[near] + self.line_T[near] * along[:, None] + self.line_N[near] * (r * np.cos(th))[:, None]
             + self.line_S[near] * (r * np.sin(th))[:, None])
        return p if round_ or group == 'body' else self._arriving(p, group, k)

    def _cloth_kd(self):
        if not hasattr(self, '_kd'):
            self._kd = geo.kd(self.outer.reshape(-1, 3))
        return self._kd

    def _swung(self, n, k):
        """Sleeve n at k. It is pulled across at an even pace: how far round it is goes by how far its cloth travels."""
        x = float(np.clip((k - 0.27 - 0.03 * n) / 0.30, 0, 1))
        if n not in self._pace:
            at = np.linspace(0, 1, 49)
            lines = [self._swing(n, a)[0] for a in at]
            far = [0.0] + [float(np.linalg.norm(q - p, axis=1).max()) for p, q in zip(lines, lines[1:])]
            self._pace[n] = at, np.cumsum(far)
        at, far = self._pace[n]
        return self._swing(n, float(np.interp(smoothstep(0, 1, x) * far[-1], far, at)))

    def _swing(self, n, s):
        """A sleeve on its way across: the line keeps its length while its direction goes from hanging to strapped,
        carried round in front of the body, never through it nor through the floor."""
        sl = self.sleeves[n]
        T0, N0 = self._hang[n]
        u = np.linspace(0, 1, len(T0))
        e = smoothstep(0, 1, np.clip(s * 1.25 - 0.25 * (1 - u), 0, 1))
        mid = np.sin(math.pi * e)[:, None]
        way = V(0.42, 0, -0.30) + V(0, 0.25 * sl['side'], 0) * (1 - u)[:, None]
        T = norm(T0 * (1 - e)[:, None] + sl['T'] * e[:, None] + way * mid)
        ds = np.linalg.norm(np.diff(sl['line'], axis=0), axis=1)[:, None]
        run = lambda t: sl['line'][0] + np.vstack([np.zeros((1, 3)), np.cumsum((t[1:] + t[:-1]) * 0.5 * ds, axis=0)])
        line = run(T) + (sl['line'] - run(sl['T'])) * e[:, None]
        loose = smoothstep(1.0, 0.75, e)
        if loose.any():
            for _ in range(3):
                near = geo.nearest_index(self._skin_kd, line)
                d = np.sum((line - self._skin[near]) * self._skin_n[near], axis=1)
                off = self._skin_n[near] * (np.maximum(0.026 - d, 0) * loose * smoothstep(0.06, 0.20, u))[:, None]
                line = line + _smooth_line(off, 6)
            low = np.maximum(self.FLOOR - line[:, 2], 0) * loose
            line = line + V(0, 0, 1) * _smooth_line(low[:, None], 3)
            T = norm(T * (1 - loose)[:, None] + norm(np.gradient(line, axis=0)) * loose[:, None])
        N = N0 * (1 - e)[:, None] + sl['N'] * e[:, None] + V(0.5, 0, 0.2) * mid
        N = norm(N - T * np.sum(N * T, axis=1)[:, None])
        return line, T, N, np.cross(N, T), e


class Inmate:
    """Our pelican in the cell, from walking in to buckled, as one bird: build it once and give it
    motion.inmate(t) states (motion.apply, or anything that calls place and pose). While the cloth is still
    coming round it, the bare bird shows, wings and all; from then on the jacketed one."""

    def __init__(self, name='inmate', seed=3, parent=None, lod=0):
        from .pelican import Pelican
        from .poses import LOITER, RESTRAINED

        self.root = geo.empty(name, parent)
        self.bare = Pelican(name + '_bare', pose=dict(LOITER), seed=seed, parent=self.root, lod=lod, tip_drip=False)
        self.bird = Pelican(name, pose=dict(RESTRAINED), garment=DressingJacket, beak_strap=True, seed=seed,
                            parent=self.root, lod=lod, tip_drip=False)
        worn = ('%s_jacket' % name, '%s_harness' % name)    # these look after their own visibility
        self._bare = list(self.bare.root.children_recursive)
        self._body = [o for o in self.bird.root.children_recursive if not o.name.startswith(worn)]
        # the feathers it keeps round the neck until the collar is up: the jacketed bird has none where the collar goes
        own = self.bare.name
        self._nape = [(q, *self._pieces(q.ob)) for q in self.bare.parts if q.rigid is None and
                      q.ob.name.startswith((own + '_down', own + '_plumage')) and '_crest' not in q.ob.name]
        self.p, self.hand_obs, self._last_M = self.bird.p, [], None

    def place(self, x, y, heading, z=0.0):
        self.root.location = (x, y, z)
        self.root.rotation_euler = (0.0, 0.0, math.radians(heading))

    def pose(self, **changes):
        self.bird._last_M = None        # any frame renders alone
        self.bird.pose(**changes)
        k = self.bird.p['dress']
        bare = k < DressingJacket.WRAPPED
        nape = not bare and k < DressingJacket.ON['collar']
        if bare or nape:
            self.bare._last_M = None
            self.bare.pose(**changes)
        kept = self._keep_nape() if nape else ()
        for ob in self._bare:
            _hide(ob, not bare and ob.name not in kept)
        for ob in self._body:
            _hide(ob, bare)

    @staticmethod
    def _pieces(ob):
        """First point of each feather or strand of an object, and how many points it has. Their points lie one feather after the other."""
        if ob.type == 'CURVES':
            n = len(ob.data.attributes['position'].data)
            start = np.arange(0, n, 4)
        else:
            n = len(ob.data.vertices)
            e = np.empty(len(ob.data.edges) * 2, np.int32)
            ob.data.edges.foreach_get('vertices', e)
            e = np.sort(e.reshape(-1, 2), axis=1)
            held = np.cumsum(np.bincount(e[:, 0], minlength=n) - np.bincount(e[:, 1], minlength=n))
            start = np.concatenate([[0], np.flatnonzero(held[:-1] == 0) + 1])
        return start, np.diff(np.append(start, n))

    def _keep_nape(self):
        """Of the bare bird show only the neck feathers between the collar's edge, as far as it has come up, and
        where the jacketed bird's own begin. The rest is shrunk to nothing inside the chest. Names of what shows."""
        jacket, M = self.bird.jacket, self.bird._last_M
        part, rest = next((q, r) for q, g, r in jacket._rest if g == 'collar' and q.ob.name.endswith('collar'))

        def posed(points):
            if part.rigid is not None:
                m = M[part.rigid]
                return points @ m[:3, :3].T + m[:3, 3]
            was, part.rest = part.rest, points
            out = part.skinned(M)
            part.rest = was
            return out
        k = self.bird.p['dress']
        full, now = posed(rest), posed(jacket._arriving(rest, 'collar', k))
        h = rest @ jacket.line_T[-1]
        tall = h - h.min() > 0.80 * np.ptp(h)
        c = full[tall].mean(0)
        n = norm(c - full[h - h.min() < 0.20 * np.ptp(h)].mean(0))
        u = norm(np.cross(n, V(0.31, 0.77, 0.55)))
        w = np.cross(n, u)
        turn = lambda p: np.arctan2((p - c) @ w, (p - c) @ u)

        def edge(points):               # how high the collar reaches, by the way round
            a = ((turn(points) + math.pi) / geo.TAU * 40).astype(int) % 40
            top = np.full(40, -9.0)
            np.maximum.at(top, a, (points - c) @ n)
            at = np.flatnonzero(top > -9)
            return lambda q: np.interp(q, (at + 0.5) / 40 * geo.TAU - math.pi, top[at], period=geo.TAU)
        low, high = edge(now), edge(full)
        g = float(smoothstep(DressingJacket.ON['collar'] - 0.12, DressingJacket.ON['collar'], k))
        inside = c - n * 0.13
        names = []
        for q, start, count in self._nape:
            p = q.skinned(self.bare._last_M)
            up, a = (p - c) @ n, turn(p)
            over = np.maximum.reduceat(up - low(a), start) > -0.020 * (1 - g)
            under = np.maximum.reduceat(up - high(a), start) < 0.002
            gone = np.repeat(~(over & under), count)
            if gone.all():
                continue
            root = np.repeat(p[start], count, axis=0)
            p[gone] = inside + (p[gone] - root[gone]) * 0.01
            q.write(p)
            names.append(q.ob.name)
            self.kept = getattr(self, 'kept', 0) + int((over & under).sum())
        return names


def beak_harness(bird, strap_u):
    """Muzzle: two bands round the bill, and cheek straps that meet behind the head. It goes on in that
    order as the pose's muzzle runs 0 to 1: the band near the tip, the one at the base, then the rest. A band
    is passed under the bill and closes on top; the cheek straps run back from the base band to behind the head."""
    parts = [Hardware(bird.seed + 60 + i, wet=True) for i in range(3)]      # tip band, base band, keeper and cheek straps
    R = bird.bill_R
    side, up = R[:, 1], R[:, 2]
    rings, frames = [], []
    for k, u in enumerate(strap_u):
        c = bird.bill_axis([u])[0] - up * 0.005
        pts = []
        for a in np.linspace(0, geo.TAU, 72, endpoint=False):
            d = side * math.cos(a) + up * math.sin(a)
            hit, _, _ = geo.ray(bird.bill_bvh, c + d * 0.16, -d, 0.17)
            if hit is None:
                hit = c + d * 0.012
            pts.append((np.dot(hit - c, side), np.dot(hit - c, up)))
        hull = _hull(pts)
        closed = np.array(hull + hull[:1])
        s = geo.arclen(closed)
        q = np.linspace(0, s[-1], 73)[:-1]
        q2 = np.stack([np.interp(q, s, closed[:, 0]), np.interp(q, s, closed[:, 1])], axis=1)
        out = norm(q2 - q2.mean(0))
        q2 = q2 + out * 0.0006               # the strap's underside lies on the skin
        ring = c + side * q2[:, :1] + up * q2[:, 1:]
        nrm = norm(side * out[:, :1] + up * out[:, 1:])
        hw = parts[1 - k]
        hw.strap(ring, nrm, width=0.0175, thick=0.0034, closed=True)
        rings.append((ring, nrm, q2))
        frames.append((c + side * q2[:, 0].mean() + up * q2[:, 1].mean(), q2 - q2.mean(0)))
        top = int(np.argmax(q2[:, 1] - 0.4 * np.abs(q2[:, 0] - 0.004)))
        tang = ring[(top + 1) % 72] - ring[top - 1]
        if k == 0:
            hw.buckle(ring[top], tang, nrm[top], width=0.0175, length=0.019)
        else:
            hw.rivet(ring[top] + nrm[top] * 0.0042, nrm[top], 0.0034)
    # a keeper strap along the top ties the two bands together
    t0 = int(np.argmax(rings[0][2][:, 1]))
    t1 = int(np.argmax(rings[1][2][:, 1]))
    uu = np.linspace(strap_u[0], strap_u[1], 40)
    axis = bird.bill_axis(uu)
    pts, nrm = [], []
    for c in axis:
        hit, _, _ = geo.ray(bird.bill_bvh, c + up * 0.12, -up, 0.2)
        pts.append((c if hit is None else hit) + up * 0.0002)     # on the horn: any higher and light shows under
        nrm.append(up)
    hw = parts[2]
    keeper, keeper_n = np.array(pts), np.array(nrm)
    hw.strap(keeper, keeper_n, width=0.010, thick=0.0028)
    # cheek straps: along the side of the upper bill, clear of the mouth line, then round the head
    skin = geo.bvh(bird.skin_v, bird.skin_tris)

    def flank(s):
        out = []
        for u in np.linspace(strap_u[0], 0.03, 14):
            c = bird.bill_axis([u])[0] + up * (0.0100 + 0.004 * max(0.0, 0.12 - u) / 0.12)
            hit, _, _ = geo.ray(bird.bill_bvh, c + side * s * 0.09, -side * s, 0.09)
            out.append((c + side * s * 0.012 if hit is None else hit) + side * s * 0.0006)
        return np.array(out), np.tile(side * s, (14, 1))

    def on_head(local):
        core = bird.from_head(V(local[0] * 0.55, 0, 0.0)[None])[0]
        goal = bird.from_head(V(*local)[None])[0]
        d = norm(goal - core)
        hit, _, _ = geo.ray(skin, core, d, 0.2)
        if hit is None:
            return goal, d
        return hit + d * 0.0030, d

    guides = [(0.050, 0.05, 0.004), (0.032, 0.06, -0.008), (-0.002, 0.06, -0.011), (-0.036, 0.05, -0.001),
              (-0.052, 0.025, 0.014)]
    path = guides + [(-0.056, 0.0, 0.022)] + [(g[0], -g[1], g[2]) for g in guides[::-1]]
    hp, hn = zip(*[on_head(q) for q in catmull(path, 90)])
    hp, hn = np.array(hp), norm(np.array(hn))
    for _ in range(5):
        hp[1:-1] = hp[1:-1] * 0.5 + (hp[:-2] + hp[2:]) * 0.25
    lp, ln = flank(1)
    rp, rn = flank(-1)
    full = np.vstack([lp, hp, rp[::-1]])
    fn = np.vstack([ln, hn, rn[::-1]])
    for _ in range(4):
        full[1:-1] = full[1:-1] * 0.5 + (full[:-2] + full[2:]) * 0.25
    hw.strap(full, fn, width=0.0090, thick=0.0028, stitch=False)    # stitches read as blobs under the eye
    for i in (len(lp) - 6, len(full) - len(rp) + 5):    # on the bill: by the eye a stud is a ball in close-up
        hw.rivet(full[i] + fn[i] * 0.0030, fn[i], 0.0024)
    half = len(full) // 2
    runs = [(keeper, keeper_n), (full[:half + 1], fn[:half + 1]), (full[:half - 1:-1], fn[:half - 1:-1])]
    for i, (hw, name, span) in enumerate(zip(parts, ('tip', 'base', 'cheek'), ((0.0, 0.17), (0.20, 0.38), (0.50, 0.80)))):
        for ob in hw.emit('%s_harness_%s' % (bird.name, name), bird.root):
            bird.bind_part(ob, 'head')
            rest = bird.part(ob).rest
            whole = 'iron' in ob.name or 'brass' in ob.name
            on = _round_bill(rest, *frames[1 - i], side, up, whole) if i < 2 else _run_back(rest, runs)
            bird.muzzle_obs.append((ob, span, on))


def _round_bill(rest, c, ring, side, up, whole):
    """A band part-way on: g 0..1 to its points. Both ends come up round the bill from underneath and meet on
    top; whatever is not on yet lies folded inside the bill. A buckle (whole) rides on the end it belongs to."""
    fwd = np.cross(side, up)
    d = rest - c
    x, y, z = d @ side, d @ up, d @ fwd
    a, r = np.arctan2(x, -y), np.hypot(x, y)
    ra = np.arctan2(ring[:, 0], -ring[:, 1])
    by = np.argsort(ra)
    lie = lambda q: np.interp(q, ra[by], np.hypot(ring[:, 0], ring[:, 1])[by], period=geo.TAU)
    own = np.full(len(a), math.atan2(float(x.mean()), -float(y.mean()))) if whole else a
    if whole:
        a = own + (a - own + math.pi) % geo.TAU - math.pi
    proud = r - lie(own)

    def on(g):
        q = own * g
        b, far = q + (a - own), lie(q) + proud
        return c + side * (np.sin(b) * far)[:, None] - up * (np.cos(b) * far)[:, None] + fwd * z[:, None]
    return on


def _run_back(rest, runs):
    """Straps drawn out along their own paths, each from its first point: g 0..1 to their points."""
    built = []
    for path, n in runs:
        T = norm(np.gradient(path, axis=0))
        N = norm(n - T * np.sum(n * T, axis=1)[:, None])
        built.append((path, T, N, np.cross(N, T)))
    near = [np.array([np.linalg.norm(b[0] - p, axis=1).min() for p in rest]) for b in built]
    which = np.argmin(near, axis=0)
    parts = []
    for k, (path, T, N, S) in enumerate(built):
        sel = np.flatnonzero(which == k)
        if not len(sel):
            continue
        p = rest[sel]
        i = np.array([np.argmin(np.linalg.norm(path - q, axis=1)) for q in p])
        d = p - path[i]
        parts.append((sel, i.astype(float), [np.sum(d * f[i], axis=1)[:, None] for f in (T, N, S)], (path, T, N, S)))

    def on(g):
        out = np.array(rest, float)
        for sel, i, (a, b, c), (path, T, N, S) in parts:
            j = i * g
            lo = np.minimum(j.astype(int), len(path) - 2)
            f = (j - lo)[:, None]
            at = [q[lo] * (1 - f) + q[lo + 1] * f for q in (path, T, N, S)]
            out[sel] = at[0] + at[1] * a * g + at[2] * b + at[3] * c
        return out
    return on


def _hull(points):
    pts = sorted(set((round(float(a), 5), round(float(b), 5)) for a, b in points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out

    lower, upper = half(pts), half(pts[::-1])
    return lower[:-1] + upper[:-1]
