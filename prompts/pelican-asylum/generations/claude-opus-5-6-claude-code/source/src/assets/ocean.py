"""A storm sea round the rock.

The surface is a sum of a few hundred thousand real waves (JONSWAP wind-sea spectrum, deep-water dispersion),
evaluated by FFT and pushed sideways into sharp crests. Foam is left where a crest folds over itself and then
stays with the water and dies away. Where the seas reach the cliff they stand up, break white and throw spray:
each burst is timed and sized by the wave that arrives at that spot.

    sea = Sea(parent, detail)      sea.update(t)

Pure function of t, so any frame renders alone.
"""
import hashlib
import math
from concurrent.futures import ThreadPoolExecutor
import os
import tempfile

import bpy
import numpy as np

from . import geo, mats, site, sky

G = 9.81
HS, TP = 5.8, 8.3             # significant height (m), peak period (s): a full gale
CHOP = 1.28
STAMP = 0.25                  # seconds between the moments at which breaking crests leave foam
FOAM_LIFE = 4.4


class Cascade:
    """One periodic patch of sea, L metres across, holding the waves between two wavelengths."""

    def __init__(self, L, N, longest, shortest, seed):
        self.L, self.N = L, N
        k = 2 * math.pi * np.fft.fftfreq(N, L / N)
        kx, ky = np.meshgrid(k, k, indexing='ij')
        K = np.hypot(kx, ky)
        K[0, 0] = 1.0
        w = np.sqrt(G * K)
        S = _jonswap(w) * _scale()
        wp = 2 * math.pi / TP
        q = w / wp
        s = np.clip(np.where(q < 1, 6.97 * q ** 4.06, 9.77 * q ** -2.33), 0.6, 12.0)
        ang = np.arctan2(ky, kx) - site.WIND
        D = np.abs(np.cos(ang / 2)) ** (2 * s) * np.sqrt(s + 0.25) / (2 * math.sqrt(math.pi))
        P = S * 0.5 * np.sqrt(G / K) / K * D
        P[(K < 2 * math.pi / longest) | (K >= 2 * math.pi / shortest)] = 0.0
        P[0, 0] = 0.0
        rng = np.random.default_rng(seed)
        xi = rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))
        a = (xi * np.sqrt(P) * (2 * math.pi / L)).astype(np.complex64) * (N * N)
        self.a, self.w = a, w.astype(np.float32)
        self.ax, self.ay = (1j * kx / K * a).astype(np.complex64), (1j * ky / K * a).astype(np.complex64)

    def half(self):
        """The same waves on half the grid: a quarter of the work, for the foam history."""
        c = object.__new__(Cascade)
        n = self.N // 2
        i = np.r_[0:n // 2, self.N - n // 2:self.N]
        c.L, c.N, c.w = self.L, n, self.w[np.ix_(i, i)]
        c.a, c.ax, c.ay = (f[np.ix_(i, i)] / 4 for f in (self.a, self.ax, self.ay))
        return c

    def at(self, t, height=True):
        turn = np.exp(-1j * (self.w * np.float32(t % 1e4))).astype(np.complex64)
        f = [np.fft.ifft2(self.ax * turn).real, np.fft.ifft2(self.ay * turn).real]
        return ([np.fft.ifft2(self.a * turn).real] if height else []) + f

    def fold(self, dx, dy):
        """The Jacobian of the sideways push: under 0 the surface has folded over."""
        h = 2 * self.L / self.N
        d = lambda f, ax: (np.roll(f, -1, ax) - np.roll(f, 1, ax)) * (CHOP / h)
        return (1 + d(dx, 0)) * (1 + d(dy, 1)) - d(dx, 1) * d(dy, 0)


def _jonswap(w):
    wp = 2 * math.pi / TP
    w = np.maximum(w, 1e-3)
    sig = np.where(w <= wp, 0.07, 0.09)
    peak = np.exp(-((w - wp) ** 2) / (2 * sig ** 2 * wp ** 2))
    return w ** -5.0 * np.exp(-1.25 * (wp / w) ** 4) * 3.0 ** peak


def _scale():
    w = np.linspace(0.05, 12.0, 6000)
    return (HS / 4) ** 2 / (_jonswap(w).sum() * (w[1] - w[0]))


def _taps(x, L, N):
    u = np.mod(x / L * N, N).astype(np.float32)
    i = np.floor(u).astype(np.int32)
    f = u - i
    w = (((-0.5 * f + 1.0) * f - 0.5) * f, (1.5 * f - 2.5) * f * f + 1.0,
         ((-1.5 * f + 2.0) * f + 0.5) * f, (0.5 * f - 0.5) * f * f)
    return [(i + k - 1) % N for k in range(4)], w


def sample(fields, x, y, L):
    """Periodic Catmull-Rom look-up of several fields at the same points."""
    N = fields[0].shape[0]
    ix, wx = _taps(x, L, N)
    iy, wy = _taps(y, L, N)
    out = [np.zeros(len(x), np.float32) for _ in fields]
    flat = [f.astype(np.float32).ravel() for f in fields]
    for a in range(4):
        for b in range(4):
            j = ix[a] * N + iy[b]
            w = wx[a] * wy[b]
            for o, f in zip(out, flat):
                o += w * f[j]
    return out


_workers = []


def _pool():
    if not _workers:
        _workers.append(ThreadPoolExecutor(12))
    return _workers[0]


def _weave(*fields):
    """Several fields side by side, so that one look-up finds them all together."""
    return np.stack([f.astype(np.float32) for f in fields], axis=-1).reshape(-1, len(fields))


def _look(x, y, L, N):
    """Where in a periodic field these points fall: cell and how far into it."""
    u, v = np.mod(x / L * N, N), np.mod(y / L * N, N)
    i, j = np.floor(u), np.floor(v)
    return N, i.astype(np.int16), j.astype(np.int16), (u - i).astype(np.float32), (v - j).astype(np.float32)


def _read(woven, look):
    """Catmull-Rom between the sixteen values round each point, for all the fields at once."""
    N, i, j, u, v = look
    w = lambda f: (((-0.5 * f + 1.0) * f - 0.5) * f, (1.5 * f - 2.5) * f * f + 1.0, ((-1.5 * f + 2.0) * f + 0.5) * f, (0.5 * f - 0.5) * f * f)
    wx, wy = w(u), w(v)
    i, j = i.astype(np.int32), j.astype(np.int32)
    iy = [(j + k - 1) % N for k in range(4)]
    out = np.zeros((len(i), woven.shape[1]), np.float32)
    for a in range(4):
        row = (i + a - 1) % N * N
        for b in range(4):
            out += (wx[a] * wy[b])[:, None] * woven[row + iy[b]]
    return out


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _soften(f, sigma):
    """Periodic gaussian blur, sigma in cells."""
    n = f.shape[0]
    k = np.fft.fftfreq(n).astype(np.float32)
    g = np.exp(-2 * (math.pi * sigma) ** 2 * k * k)
    F = np.fft.rfft2(f.astype(np.float32))
    return np.fft.irfft2(F * g[:, None] * g[None, :F.shape[1]], s=f.shape).astype(np.float32)


# ------------------------------------------------------------------ materials

@mats.cached
def water():
    t = mats.Tree('sea3')
    pos = t.n('NewGeometry').outputs['Position']
    flow = t.attr('flow').outputs['Vector']                 # the water's own coordinates: patterns ride on it
    foam = t.attr('foam').outputs['Fac']
    thin = t.attr('thin').outputs['Fac']                    # how much light gets through: high in steep crests
    clock = t.n('Value')
    clock.name = 'TIME'
    tm = clock.outputs[0]
    dist = t.n('CameraData').outputs['View Distance']

    # wind ripples, too small for the mesh; they fade with distance into roughness
    drift = t.n('CombineXYZ', None, X=t.math('MULTIPLY', tm, 0.9), Y=t.math('MULTIPLY', tm, 1.5),
                Z=t.math('MULTIPLY', tm, 0.6)).outputs[0]
    lean = t.vmath('MULTIPLY', t.vmath('SUBTRACT', flow, drift), (1.0, 0.62, 1.0))
    near = t.ramp(dist, 25.0, 240.0, 1.0, 0.16)
    n1 = t.bump(t.noise(lean, 1.7, 5.0, 0.60, 0.35), 0.16, t.math('MULTIPLY', near, 0.85))
    n2 = t.bump(t.noise(lean, 8.0, 3.0, 0.6), 0.020, t.math('MULTIPLY', near, 0.75), n1)

    # foam: a lace of dying bubbles whose holes open as it ages
    warp = t.n('TexNoise', None, Vector=flow, Scale=0.55, Detail=4.0).outputs['Color']
    w1 = t.vmath('ADD', flow, t.vmath('MULTIPLY', t.vmath('SUBTRACT', warp, (0.5, 0.5, 0.5)), (3.4, 3.4, 0.0)))
    warp2 = t.n('TexNoise', None, Vector=flow, Scale=3.1, Detail=3.0).outputs['Color']
    w2 = t.vmath('ADD', w1, t.vmath('MULTIPLY', t.vmath('SUBTRACT', warp2, (0.5, 0.5, 0.5)), (0.55, 0.55, 0.0)))
    big = t.ramp(t.voronoi(w2, 0.62, 'DISTANCE_TO_EDGE'), 0.0, 0.42, 1.0, 0.0, False)
    mid = t.ramp(t.voronoi(w2, 2.1, 'DISTANCE_TO_EDGE'), 0.0, 0.40, 1.0, 0.0, False)
    fine = t.ramp(t.voronoi(w2, 7.5, 'DISTANCE_TO_EDGE'), 0.0, 0.38, 1.0, 0.0, False)
    mott = t.noise(flow, 0.35, 6.0, 0.62)
    web = t.math('ADD', t.math('ADD', t.math('MULTIPLY', big, 0.46), t.math('MULTIPLY', mid, 0.30)),
                 t.math('ADD', t.math('MULTIPLY', fine, 0.14), t.math('MULTIPLY', mott, 0.34)))
    # full amount covers everything; a little amount keeps only the strongest threads
    need = t.math('SUBTRACT', 1.08, t.math('MULTIPLY', foam, 1.12))
    cover = t.ramp(t.math('SUBTRACT', web, need), -0.03, 0.24)
    cover = t.math('MULTIPLY', cover, t.ramp(foam, 0.02, 0.12))
    cover = t.math('MAXIMUM', cover, t.ramp(foam, 0.80, 1.05, 0.0, 0.96))

    # bubbles under the surface turn the black water grey-green round the foam
    under = t.ramp(foam, 0.10, 0.85, 0.0, 1.0)
    body = t.mix(under, (0.0028, 0.0052, 0.0060), (0.026, 0.039, 0.040))
    body = t.mix(t.math('MULTIPLY', thin, 0.75), body, (0.0075, 0.021, 0.021))
    rough = t.ramp(dist, 40.0, 420.0, 0.055, 0.24)
    sea = t.principled(Base_Color=body, Roughness=rough, IOR=1.333, Normal=n2, Specular_IOR_Level=0.5)
    glow = t.n('BsdfTranslucent', None, Color=(0.020, 0.050, 0.048, 1.0), Normal=n2)
    lit = t.n('MixShader')
    t.set(lit, '0', t.math('MULTIPLY', thin, 0.42))
    t.set(lit, '1', sea.outputs[0])
    t.set(lit, '2', glow.outputs[0])

    lump = t.math('ADD', web, t.math('MULTIPLY', t.noise(flow, 11.0, 4.0, 0.65), 0.5))
    fn = t.bump(lump, 0.10, 0.8, n1)
    shade = t.ramp(t.noise(flow, 4.5, 5.0, 0.66), 0.28, 0.72, 0.62, 1.05)
    white = t.principled(Base_Color=t.vmath('MULTIPLY', (0.60, 0.64, 0.65), shade), Roughness=0.72, Normal=fn,
                         Specular_IOR_Level=0.35)
    t.set(white, 'Subsurface Weight', 0.0)
    mix = t.n('MixShader')
    t.set(mix, '0', cover)
    t.set(mix, '1', lit.outputs[0])
    t.set(mix, '2', white.outputs[0])
    t.surface(sky.fogged(t, mix, 0.0036, 60.0))
    return t.m


@mats.cached
def drops():
    t = mats.Tree('spray3')
    a = t.n('BsdfDiffuse', None, Color=(0.80, 0.86, 0.90, 1.0))
    b = t.n('BsdfTranslucent', None, Color=(0.80, 0.86, 0.90, 1.0))
    m = t.n('MixShader')
    t.set(m, '0', 0.55)
    t.set(m, '1', a.outputs[0])
    t.set(m, '2', b.outputs[0])
    t.surface(m)
    return t.m


@mats.cached
def mist():
    t = mats.Tree('mist3')
    clock = t.n('Value')
    clock.name = 'TIME'
    go = t.n('CombineXYZ', None, X=t.math('MULTIPLY', clock.outputs[0], 5.0 * site.WINDV[0]), Y=t.math('MULTIPLY', clock.outputs[0], 5.0 * site.WINDV[1]),
             Z=t.math('MULTIPLY', clock.outputs[0], 1.2)).outputs[0]
    rags = t.noise(t.vmath('SUBTRACT', t.n('NewGeometry').outputs['Position'], go), 0.34, 4.0, 0.66)       # flung water, not cotton
    d = t.math('MULTIPLY', t.attr('density').outputs['Fac'], t.ramp(rags, 0.40, 0.66, 0.04, 1.7))
    v = t.n('VolumeScatter', None, Color=(0.86, 0.90, 0.94, 1.0), Anisotropy=0.45, Density=t.math('MULTIPLY', d, 1.0))
    amb = t.n('Emission', None, Color=(0.40, 0.52, 0.72, 1.0), Strength=t.math('MULTIPLY', d, sky._value(t, 0.0035, 2.5)))
    add = t.n('AddShader')
    t.set(add, '0', v.outputs[0])
    t.set(add, '1', amb.outputs[0])
    t.volume(add)
    return t.m


# ------------------------------------------------------------------ the sea

class Sea:
    SITES = 760
    LOOK = 22                                                # stamps of history

    def __init__(self, parent, detail='full'):
        big = detail != 'low'                                 # 'mid': the same sea on a coarser net, for tests
        self.big = big
        self.A = Cascade(480.0, 1024 if big else 512, 1e9, 3.4 if big else 6.0, 5)
        self.H = self.A.half() if big else self.A
        self.B = Cascade(59.0, 512, 3.4, 0.45, 6) if big else None
        nr, na = (1020, 2600) if detail == 'full' else (760, 1900) if big else (300, 760)
        u = np.linspace(0, 1, nr)
        off = -5.0 + 34.0 * u + 1900.0 * u ** 5.2             # metres off the cliff head
        th = np.linspace(0, geo.TAU, na, endpoint=False)
        oo, tt = np.meshgrid(off, th, indexing='ij')
        ro = site.edge(tt)
        calm = 1.0 / (1.0 + (np.maximum(oo, 0) / 120.0) ** 2)  # far out the grid rounds off to a circle
        r = 58.0 + (ro - 58.0) * calm + oo
        self.x = (site.CENTRE[0] + r * np.cos(tt)).ravel()
        self.y = (site.CENTRE[1] + r * np.sin(tt)).ravel()
        self.th = tt.ravel()
        self.off = site.shore(self.x, self.y)
        self.step = np.maximum(np.repeat(np.gradient(off), na), (r * geo.TAU / na).ravel())
        out = np.stack([np.cos(self.th), np.sin(self.th)], axis=1)
        face = -(out @ site.WINDV)                            # +1 where the seas come straight in
        self.face = face
        lee = geo.smoothstep(-0.55, 0.45, face)
        far = geo.smoothstep(10.0, 190.0, self.off)
        self.keep = np.clip((0.42 + 0.58 * lee) * (1 - far) + far, 0, 1).astype(np.float32)
        self.wall = np.exp(-np.maximum(self.off, 0) / 9.0) * (0.35 + 0.65 * lee)
        p2 = np.stack([self.x, self.y], axis=1)
        self.patch = geo.fbm(p2, 0.055, 4, 77).astype(np.float32)
        self.grit = geo.fbm(p2, 0.32, 4, 78).astype(np.float32)
        self.streak = geo.fbm(np.stack([self.th * 38.0, self.off * 0.035], axis=1), 1.0, 4, 79).astype(np.float32)
        v = np.stack([self.x, self.y, np.full(len(self.x), site.SEA)], axis=1)
        zero = np.zeros(len(v))
        self.ob = geo.mesh_obj('sea', v, geo.grid_faces(nr, na, wrap_v=True, flip=True), mat=water(), parent=parent,
                               rest=False, attrs={'foam': (zero, 'FLOAT'), 'thin': (zero, 'FLOAT'),
                                                  'flow': (v - (0, 0, site.SEA), 'FLOAT_VECTOR')})
        self.stamps, self.lines = {}, {}
        key = repr((HS, TP, CHOP, STAMP, self.H.L, self.H.N, self.SITES, site.SEA, 'v4'))
        self.store = os.path.join(tempfile.gettempdir(), 'pelican-sea-' + hashlib.sha1(key.encode()).hexdigest()[:10])
        os.makedirs(self.store, exist_ok=True)

        a = np.linspace(-math.pi, math.pi, self.SITES, endpoint=False)
        rs = site.edge(a) + 2.6
        self.sites = np.stack([site.CENTRE[0] + rs * np.cos(a), site.CENTRE[1] + rs * np.sin(a)], axis=1)
        self.sout = np.stack([np.cos(a), np.sin(a)], axis=1)
        sf = -(self.sout @ site.WINDV)
        self.exposed = 0.25 + 0.75 * geo.smoothstep(-0.35, 0.55, sf)
        # headlands take the sea harder than the coves between them
        bump = site.edge(a) - np.convolve(np.r_[site.edge(a)[-30:], site.edge(a), site.edge(a)[:30]], np.ones(61) / 61, 'valid')
        self.exposed *= 0.75 + 0.5 * geo.smoothstep(-1.5, 2.0, bump)
        self.a = a

        self.spray = geo.link(bpy.data.objects.new('spray', bpy.data.hair_curves.new('spray')), parent=parent)
        self.spray.visible_shadow = False
        vol = bpy.data.volumes.new('mist')
        vol.render.step_size = 1.3                                       # metres, twice its own grain: half the marching
        vol.materials.append(mist())
        self.mist = geo.link(bpy.data.objects.new('mist', vol), parent=parent)
        self.mist.visible_shadow = False

    # ---------------------------------------------------------------- history

    def _stamp(self, k):
        """Where crests were breaking at time k * STAMP, and how high the sea stood at every shore site."""
        if k not in self.stamps:
            path = os.path.join(self.store, 's%d.npz' % k)
            if os.path.exists(path):
                f = np.load(path)
                self.stamps[k], self.lines[k] = f['a'].astype(np.float32) / 255.0, f['b']
                return self.stamps[k], self.lines[k]
            h, dx, dy = self.H.at(k * STAMP + 500.0)
            J = self.H.fold(dx, dy)
            brk = geo.smoothstep(0.70, 0.24, J).astype(np.float32)
            self.stamps[k] = _soften(brk, 0.9)
            self.lines[k] = sample([h], self.sites[:, 0], self.sites[:, 1], self.A.L)[0]
            part = path + '.%d.npz' % os.getpid()
            np.savez(part, a=np.round(self.stamps[k] * 255).astype(np.uint8), b=self.lines[k])
            os.replace(part, path)
            for old in [q for q in self.stamps if q < k - 2 * self.LOOK - 8 or q > k + 60]:
                del self.stamps[old], self.lines[old]
        return self.stamps[k], self.lines[k]

    def _rise(self, k):
        """How hard the sea is hitting each site at stamp k (0..1)."""
        up = (self._stamp(k)[1] - self._stamp(k - 2)[1]) / (2 * STAMP)
        lift = np.clip((up - 0.35) / 2.4, 0, 1) * np.clip(0.5 + self._stamp(k)[1] / HS, 0.15, 1.25)
        kern = np.array((0.25, 0.5, 0.25))
        lift = np.convolve(np.r_[lift[-1], lift, lift[0]], kern, 'valid')
        return np.clip(lift * self.exposed, 0, 1)

    # ---------------------------------------------------------------- a frame

    def _blocks(self):
        """Everything about the net that never changes, cut into blocks that fit a processor's own memory."""
        n = len(self.x)
        ang = np.concatenate([self.a, [math.pi]])
        thw = site._wrap(self.th)
        i = np.clip(np.searchsorted(ang, thw, side='right') - 1, 0, len(ang) - 2)
        f4 = lambda q: np.asarray(q, np.float32)
        smooth_far = f4(geo.smoothstep(16.0, 5.0, self.step))
        always = f4(np.exp(-np.maximum(self.off - 1.0, 0) / (2.0 + 5.0 * self.patch)) * (0.40 + 0.75 * self.grit))
        trail = f4(np.exp(-np.maximum(self.off, 0) / 26.0) * geo.smoothstep(0.46, 0.74, self.streak) * 0.62)
        still = dict(x=f4(self.x), y=f4(self.y), off=f4(self.off), grit=f4(self.grit), keep=self.keep, swell=self.keep * smooth_far, wall=f4(self.wall),
                     calm=f4(1 - 0.8 * np.clip(self.wall, 0, 1)), fine=f4(geo.smoothstep(0.9, 0.30, self.step) * (0.45 + 0.75 * self.patch)),
                     always=np.maximum(always, trail), windrow=f4(geo.smoothstep(0.60, 0.80, self.patch) * 0.16), patch=self.patch,
                     site=i.astype(np.int32), frac=f4((thw - ang[i]) / (ang[i + 1] - ang[i])))
        out = []
        for c in range(0, n, 49152):
            k = slice(c, min(n, c + 49152))
            q = {name: v[k] for name, v in still.items()}
            q['at'] = k
            q['near'] = np.flatnonzero(q['off'] < 27.0)
            q['A'] = _look(self.x[k], self.y[k], self.A.L, self.A.N)
            q['H'] = _look(self.x[k], self.y[k], self.H.L, self.H.N)
            q['B'] = _look(self.x[k], self.y[k], self.B.L, self.B.N) if self.B is not None and q['fine'].max() > 0.002 else None
            out.append(q)
        self.v = np.zeros((n, 3), np.float32)
        self.foam, self.thin = np.zeros(n, np.float32), np.zeros(n, np.float32)
        for name in ('x', 'y', 'th', 'off', 'step', 'wall', 'face', 'keep', 'patch', 'grit', 'streak'):
            delattr(self, name)
        return out

    def update(self, t):
        if not hasattr(self, 'blocks'):
            self.blocks = self._blocks()
        k0 = int(math.floor(t / STAMP))
        h, dx, dy = self.A.at(t + 500.0)
        J = self.A.fold(dx, dy)
        old = np.zeros((self.H.N, self.H.N), np.float32)
        for k in range(k0, k0 - self.LOOK, -1):
            age = t - k * STAMP
            # each stamp comes up over the next two, or the foam would jump four times a second
            w = _ease(age / (2 * STAMP)) * math.exp(-age / FOAM_LIFE) * (1.0 - 0.14 * _ease((age - 0.3) / 0.6)) * _ease((self.LOOK * STAMP - age) / 0.5)
            old = np.maximum(old, self._stamp(k)[0] * w)
        now = geo.smoothstep(0.68, 0.20, J)
        A, H = _weave(h, dx, dy, now, J), _weave(old)
        B = _weave(*self.B.at(t + 500.0)) if self.B is not None else None
        # at the wall: the swell stands up, and each hit leaves a sheet of white that slides back out
        waves = []
        for k in range(k0, k0 - 30, -1):
            age = t - k * STAMP
            r = self._rise(k).astype(np.float32)
            if r.max() > 0.004:
                waves.append((np.r_[r, r[0]], 1.2 + 4.6 * (1 - math.exp(-age / 1.1)), 1.0 / (1.0 + 0.55 * age),
                              math.exp(-age / 4.2) * 1.25 * _ease(age / (2 * STAMP)) * _ease((30 * STAMP - age) / 0.8),
                              math.sin(math.pi * age / 1.7) ** 1.5 if 0 < age < 1.7 else 0.0))

        def block(q):
            z, px, py, f_now, jac = _read(A, q['A']).T
            f_old = _read(H, q['H'])[:, 0]
            z, px, py = z * q['swell'], px * q['swell'], py * q['swell']
            if q['B'] is not None:
                s = _read(B, q['B'])
                z, px, py = z + s[:, 0] * q['fine'], px + s[:, 1] * q['fine'], py + s[:, 2] * q['fine']
            hits, surge = np.zeros(len(z), np.float32), np.zeros(len(z), np.float32)
            m = q['near']
            if len(m):
                i, f, off, grit = q['site'][m], q['frac'][m], q['off'][m], 0.45 + 1.1 * q['grit'][m]
                hi, su = np.zeros(len(m), np.float32), np.zeros(len(m), np.float32)
                for r, reach, thinner, power, lift in waves:             # reach: how far out the sheet has slid
                    rr = r[i] * (1 - f) + r[i + 1] * f
                    d = np.maximum(off - reach * grit, 0) * thinner
                    np.maximum(hi, rr * np.exp(-d * d) * power, out=hi)
                    if lift:
                        np.maximum(su, rr * lift, out=su)
                hits[m], surge[m] = hi, su * geo.smoothstep(27.0, 18.0, off).astype(np.float32)
            z = z * (1 + 0.45 * q['wall']) + surge * q['wall'] * 2.2
            px, py = px * q['calm'], py * q['calm']
            open_sea = np.clip(f_now * 0.95 + f_old * (0.45 + 0.75 * q['patch']), 0, 1.1) * q['keep']
            k = q['at']
            self.foam[k] = np.clip(np.maximum(np.maximum(open_sea, hits), q['always']) + q['windrow'], 0, 1.15)
            self.thin[k] = np.clip((z / HS - 0.12) * 1.5, 0, 1) * geo.smoothstep(1.0, 0.45, jac)
            self.v[k, 0], self.v[k, 1], self.v[k, 2] = q['x'] + CHOP * px, q['y'] + CHOP * py, site.SEA + z

        list(_pool().map(block, self.blocks))
        geo.set_verts(self.ob, self.v)
        me = self.ob.data
        me.attributes['foam'].data.foreach_set('value', self.foam)
        me.attributes['thin'].data.foreach_set('value', self.thin)
        me.update()
        water().node_tree.nodes['TIME'].outputs[0].default_value = t
        self._throw(t)

    def _throw(self, t):
        """Spray and mist from the last few seconds of hits."""
        sub = 0.0625                                                    # bursts are launched in fine slices of time
        q0 = int(math.floor(t / sub))
        each = 420 if self.big else 12
        span = int(5.2 / sub)
        jobs = []
        for q in range(q0, q0 - span, -1):
            k = q * sub / STAMP
            i, f = int(math.floor(k)), k - math.floor(k)
            jobs.append((q, self._rise(i) * (1 - f) + self._rise(i + 1) * f if f else self._rise(i)))

        def burst(job):
            q, r = job
            ts = q * sub
            age = t - ts
            hot = np.flatnonzero(r > 0.10)
            if not len(hot):
                return None
            rng = np.random.default_rng(900001 + q)
            s, e = np.nonzero(rng.random((len(hot), each), np.float32) < r[hot][:, None] ** 1.3 * 0.9)
            s = hot[s]
            rr = r[s]
            uu, gg = rng.random((len(s), 8), np.float32), rng.normal(size=(len(s), 3)).astype(np.float32)
            jet = 0.55 + 0.75 * geo.noise(np.stack([self.a[s] * 26.0, np.full(len(s), ts * 0.8)], axis=1), 1.0, 5)
            speed = (5.0 + 27.0 * rr ** 0.75) * jet * (0.12 + 1.02 * uu[:, 1] ** 1.25)
            tang = np.stack([-self.sout[s, 1], self.sout[s, 0]], axis=1)
            v0 = np.zeros((len(s), 3))
            v0[:, 2] = speed
            v0[:, :2] = self.sout[s] * (0.8 + 0.22 * speed * (uu[:, 2:3].ravel() - 0.15))[:, None] + tang * gg[:, :1] * 1.5 \
                + gg[:, 1:3] * 0.7
            along = (uu[:, 3] - 0.5) * 1.1
            p0 = np.concatenate([self.sites[s] + tang * along[:, None] - self.sout[s] * (uu[:, 4:5] * 1.6), np.full((len(s), 1), site.SEA + 0.6)], axis=1)
            size = 0.0042 + 0.022 * uu[:, 5] ** 7
            tau = 0.80 + 48.0 * size                                    # small drops are stopped by the air sooner
            wind = np.array((*(site.WINDV * 6.5), 0.0))
            vt = wind[None] + np.array((0, 0, -G))[None] * tau[:, None]
            decay = np.exp(-age / tau)[:, None]
            p = p0 + vt * age + (v0 - vt) * tau[:, None] * (1 - decay)
            vel = vt + (v0 - vt) * decay
            live = (p[:, 2] > site.SEA - 0.4) & ((site.shore(p[:, 0], p[:, 1]) > -0.5) | (p[:, 2] > 0.3))
            # the finest part hangs in the air as mist and is carried off by the wind
            m = uu[:, 6] < 0.55
            tm = 0.42
            vt = wind * 0.75 + np.array((0, 0, -0.9))
            dm = math.exp(-age / tm)
            pm = p0[m] + vt * age + (v0[m] * 1.25 - vt) * tm * (1 - dm) + gg[m] * (0.35 + 0.55 * age)
            return (p[live], size[live] * (1.0 if age < 2.5 else max(0.2, 1 - (age - 2.5) / 3.0)), vel[live], pm,
                    np.full(m.sum(), math.exp(-age / 1.9)) * (0.4 + rr[m]))

        got = [g for g in _pool().map(burst, jobs) if g is not None]
        P, R, VEL, MP, MW = [list(g) for g in zip(*got)] if got else ([], [], [], [], [])
        P = np.concatenate(P) if P else np.zeros((1, 3))
        R = np.concatenate(R) if R else np.full(1, 1e-4)
        VEL = np.concatenate(VEL) if VEL else np.zeros((1, 3))
        hc = bpy.data.hair_curves.new('spray')
        n = len(P)
        hc.add_curves([2] * n)
        way = VEL * (0.5 / 84.0)                                        # what the shutter smears, either way
        ends = np.stack([P - way, P + way], axis=1).reshape(-1, 3)
        hc.position_data.foreach_set('vector', ends.astype(np.float32).ravel())
        rad = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
        rad.data.foreach_set('value', np.repeat(R, 2).astype(np.float32))
        hc.materials.append(drops())
        was = self.spray.data
        self.spray.data = hc
        bpy.data.hair_curves.remove(was)
        self.count = len(P)
        self._mist(np.concatenate(MP) if MP else np.zeros((0, 3)), np.concatenate(MW) if MW else np.zeros(0), t)

    def _mist(self, p, w, t):
        mist_grid(self.mist, p, w, t, (-110.0, -62.0, site.SEA - 1.0), (300, 220, 60), 0.7, 0.060, 'sea')


def mist_grid(ob, p, w, t, lo, n, vox, gain, tag):
    """Puffs at p of weight w, spread into a density grid and handed to a volume object. The film can hold one frame in
    memory at a time: the file of the frame before last is taken away again."""
    import openvdb
    lo, n = np.asarray(lo, float), np.asarray(n)
    f = (p - lo) / vox - 0.5
    i = np.floor(f).astype(np.int64)
    ok = np.all((i >= 1) & (i < n - 2), axis=1) & (w > 1e-4)
    i, f, w = i[ok], (f - i)[ok], w[ok]
    d = np.zeros(int(n.prod()))
    for c in range(8):                                                      # shared between the eight cells round it, or it would jump
        b = np.array((c >> 2 & 1, c >> 1 & 1, c & 1))
        j = i + b
        share = np.prod(np.where(b, f, 1 - f), axis=1)
        d += np.bincount(j[:, 0] * n[1] * n[2] + j[:, 1] * n[2] + j[:, 2], w * share, len(d))
    d = d.reshape(n).astype(np.float32)
    for ax in (0, 1, 2):
        for _ in range(2):
            d = 0.5 * d + 0.25 * (np.roll(d, 1, ax) + np.roll(d, -1, ax))
    d = d * gain
    d = d / (1 + d * 1.6)
    d[d < 0.0015] = 0
    grid = openvdb.FloatGrid()
    grid.copyFromArray(d, tolerance=0.0005)
    grid.name = 'density'
    grid.transform = openvdb.createLinearTransform(voxelSize=vox)
    grid.transform.postTranslate(tuple(lo + vox / 2))
    folder = os.path.join(tempfile.gettempdir(), 'pelican-mist-%d' % os.getpid())
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, '%s-%07d.vdb' % (tag, int(round(t * 1000))))
    openvdb.write(path, grids=[grid])
    ob.data.filepath = path
    ob.data.grids.load()
    ob.data.update_tag()
    past = _written.setdefault(tag, [])
    if path not in past:
        past.append(path)
    while len(past) > 3:
        old = past.pop(0)
        if os.path.exists(old):
            os.remove(old)


_written = {}
