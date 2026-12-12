"""The two pelican orderlies wear worn hospital whites, navy cuffs and peaked caps.
Their grey plumage, dark trim and shoulder boards separate the staff from the white patient.

Both wear the coat: turned-down collar and shoulder boards, brass buttons, a black belt, tails,
ST. PELAGIA'S STAFF on the back, and a peaked cap with a brass band and badge. Told apart at a glance:
  'a'  the heavy one: bigger, head carried low, keys on the belt.
  'b'  the tall one: neck held high, a taller cap, round wire spectacles, double-breasted.
A folded wing lies in its sleeve along the coat; the holding wing is spread to the patient as a bare wing
out of a short sleeve.

    o = Orderly('a')
    o.apply(motion.party(t)['orderly_a'])      # places, poses, and reaches if the state has a 'grip'
"""

import math

import numpy as np

from . import geo, mats, motion
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import Hardware
from .jacket import Jacket
from .pelican import EYE_L, EYE_R, STAND, Pelican, wing_blade

INK = V(0.012, 0.016, 0.040)
NAVY = V(0.016, 0.024, 0.075)
BELT = V(0.014, 0.011, 0.009)

# Lighter slate on the neck catches the lamp above the gate. Retain the low-profile
# head feathers under each cap (the downy white birds have tint above 0.5).
GUARD = dict(tint=(0.42, 0.43, 0.45), crest_col=(0.22, 0.22, 0.21), crest=0.5)

SPECS = dict(
    a=dict(seed=71, scale=motion.ORDERLY['orderly_a'], coat=(0.445, 0.400, 0.326), cap='porter',
           carriage=dict(head=(0.262, 0.0, 0.915), neck1=(0.312, 0.0, 0.640), neck2=(0.138, 0.0, 0.795),
                         head_pitch=0.70)),
    b=dict(seed=83, scale=motion.ORDERLY['orderly_b'], coat=(0.506, 0.474, 0.404), cap='tall',
           carriage=dict(head=(0.190, 0.0, 1.040), neck1=(0.288, 0.0, 0.700), neck2=(0.100, 0.0, 0.875),
                         head_pitch=0.54)),
)


class Coat(Jacket):
    AXIS = ((-0.255, 0, -0.030),) + Jacket.AXIS         # on back to the root of the tail
    HEM = (0.000, 0.004, 0.085, 0.175, 0.255, 0.290)
    COLLAR = (0.045, 0.215)
    HEM_AT = (0, 50, 85, 105, 130, 180)
    BRIDGE, FIT_TOP = 60, 0.0                           # a looser cut than the straitjacket's
    ORIGIN = (-0.060, 0.0, -0.030)                      # the belt and the top of the tails are round this

    def __init__(self, bird, spec):
        self.bird, self.spec = bird, spec
        self.hw = Hardware(bird.seed + 40)
        self.sleeves = []
        self._torso_grid()
        self._torso_mesh()
        self._outer()
        self._skirt()
        self._belt()
        self._collar()
        self._front()
        self._lettering()
        for ob in self.hw.emit(bird.name + '_coat', bird.root):
            self._bind(ob)

    # the cap hides the crown as well
    def covered(self, pts, margin=0.0, reach=0.03):
        hl = self.bird.to_head(pts)
        under_cap = ((hl[:, 2] > 0.026) & (hl[:, 2] < 0.11)
                     & ((hl[:, 0] / 0.052) ** 2 + (hl[:, 1] / 0.047) ** 2 < 1.0))
        return super().covered(pts, margin, reach) | under_cap

    # ------------------------------------------------------------ cloth

    def folds(self, SM, TH):
        rng = np.random.default_rng(self.bird.seed + 41)
        U = TH * 0.145
        circ = math.pi * 2 * 0.145
        off = np.full(SM.shape, 0.0160)

        def wrap(du):
            return (du + circ / 2) % circ - circ / 2

        warp = (geo.noise(np.stack([SM, np.cos(TH) * 0.145, np.sin(TH) * 0.145], axis=-1), 22.0, 42) - 0.5) * 0.024
        for frac, th, n, reach, amp in ((0.25, 1.7, 6, 0.17, 0.0040), (0.25, -1.7, 6, 0.17, 0.0040),
                                        (0.80, 1.5, 6, 0.14, 0.0044), (0.80, -1.5, 6, 0.14, 0.0044),
                                        (0.45, 0.4, 4, 0.18, 0.0030), (0.40, -2.6, 5, 0.15, 0.0036)):
            for _ in range(n):
                ang = rng.uniform(0, math.pi * 2)
                s0, u0 = frac * self.L + rng.normal(0, 0.014), th * 0.145 + rng.normal(0, 0.018)
                ln, wid, bend = reach * rng.uniform(0.4, 1.0), rng.uniform(0.0050, 0.0095), rng.uniform(-3, 3)
                ds, du = SM - s0, wrap(U - u0)
                a = ds * math.cos(ang) + du * math.sin(ang)
                c = -ds * math.sin(ang) + du * math.cos(ang) + bend * a * a + warp
                env = smoothstep(-0.01, 0.025, a) * smoothstep(ln, ln * 0.45, a)
                off += amp * rng.uniform(0.5, 1.1) * env * (np.exp(-(c / wid) ** 2)
                                                            - 0.5 * np.exp(-((c - wid * 1.7) / (wid * 1.1)) ** 2))
        for th0 in (1.9, -1.9, 0.0):         # seams
            c = wrap(U - th0 * 0.145)
            off += 0.0022 * np.exp(-(c / 0.0045) ** 2) - 0.0014 * np.exp(-((np.abs(c) - 0.009) / 0.003) ** 2)
        c = wrap(U - math.pi * 0.145)        # button placket down the breast
        off += 0.0030 * smoothstep(0.021, 0.016, np.abs(c)) - 0.0020 * np.exp(-((np.abs(c) - 0.023) / 0.003) ** 2)
        P = np.stack([SM, np.cos(TH) * 0.145, np.sin(TH) * 0.145], axis=-1)
        off += (geo.fbm(P, 16.0, 3, 43) - 0.5) * 0.0042 + (geo.fbm(P, 70.0, 3, 44) - 0.5) * 0.0014
        return np.maximum(off, 0.0095)

    def cloth(self, P, low=0.0, shade=1.0):
        """Faded hospital drill. Water darkens the hem and stains collect along the folds."""
        col = np.zeros(P.shape)
        col[:] = np.array(self.spec['coat'])
        col *= 1 + 0.27 * (geo.fbm(P, 7.0, 3, self.bird.seed) - 0.5)[..., None]
        grime = smoothstep(0.60, 0.80, geo.fbm(P, 9.0, 4, self.bird.seed + 1))[..., None]
        col = col * (1 - 0.52 * grime) + V(0.125, 0.082, 0.043) * 0.52 * grime
        splash = smoothstep(0.80, 0.86, geo.noise(P, 34.0, self.bird.seed + 2)
                            + 0.25 * (geo.noise(P, 90.0, self.bird.seed + 3) - 0.5))[..., None]
        col = col * (1 - 0.40 * splash) + V(0.095, 0.045, 0.022) * 0.40 * splash
        low = np.asarray(low)[..., None]
        col = col * (1 - 0.35 * low) + V(0.045, 0.040, 0.032) * 0.35 * low
        return col * np.asarray(shade)[..., None]

    def _cloth_object(self, name, v, faces, col, uv):
        return geo.mesh_obj(self.bird.name + name, v, faces, color=col, mat=mats.serge(), parent=self.bird.root,
                            attrs={'cloth_uv': (uv, 'FLOAT_VECTOR')})

    def _piping(self, path, radius=0.0048, color=NAVY, bone=None, name='_coat_piping'):
        v, q, t = geo.tube(path, radius, 8)
        ob = geo.mesh_obj(self.bird.name + name, v, q, t, color=np.tile(color, (len(v), 1)), mat=mats.serge(),
                          parent=self.bird.root, attrs={'cloth_uv': (v, 'FLOAT_VECTOR')})
        if bone:
            self.bird.bind_part(ob, bone)
        else:
            self._bind(ob)

    def _torso_mesh(self):
        ns, nt = self.R.shape
        TH = np.ones((ns, 1)) * self.th[None, :]
        self.off = self.folds(self.SM, TH)
        outer = self._surface(self.off)
        inner = self._surface(np.maximum(self.off - 0.0045, 0.002))
        low = smoothstep(-0.35, -1.0, np.cos(TH)) * 0.5
        col = self.cloth(outer, low, 1 - 0.22 * smoothstep(0.017, 0.011, self.off))
        uv = np.stack([self.SM, np.abs(TH) * 0.145, 0 * TH], axis=-1)     # |angle|: no wrap at the seam
        v = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)])
        f = np.vstack([geo.grid_faces(ns, nt, True), geo.grid_faces(ns, nt, True, base=ns * nt, flip=True)])
        rim = []
        for row, flip in ((0, True), (ns - 1, False)):
            for j in range(nt):
                a, b = row * nt + j, row * nt + (j + 1) % nt
                q = (a, b, b + ns * nt, a + ns * nt)
                rim.append(q[::-1] if flip else q)
        ob = self._cloth_object('_coat_body', v, np.vstack([f, np.array(rim)]),
                                np.vstack([col.reshape(-1, 3), col.reshape(-1, 3) * 0.55]),
                                np.vstack([uv.reshape(-1, 3)] * 2))
        self._bind(ob)
        self.outer, self.torso_ob = outer, ob
        nrm = norm(np.cross(np.gradient(outer, axis=0), np.roll(outer, -1, 1) - np.roll(outer, 1, 1)))
        flip = np.sign(np.sum(nrm * self.dirs, axis=-1))[..., None]
        self.nrm = nrm * np.where(flip == 0, 1, flip)
        for th0 in (1.9, -1.9, 0.0):
            for d in (-0.0095, 0.0095):
                p, n = self.surf(np.linspace(0.05, 0.94, 100), np.full(100, th0 + d / 0.145))
                self.hw.stitches(p + n * 0.0006, n)
        self._piping(np.vstack([outer[1], outer[1][:2]]), 0.0055)            # the hem of the body

    def _patch(self, name, frac0, frac1, th0, th1, lift, color, nu=16, nv=18):
        """A flat piece lying on the coat between (fraction, degrees) limits, edged all round."""
        f = np.linspace(frac0, frac1, nu)[:, None] * np.ones((1, nv))
        t = np.ones((nu, 1)) * np.radians(np.linspace(th0, th1, nv))[None, :]
        p, n = self.surf(f.ravel(), t.ravel())
        p = p + n * lift
        col = np.asarray(color) * (0.8 + 0.4 * geo.fbm(p, 30.0, 3, 77))[:, None]
        uv = np.stack([f.ravel() * 0.4, t.ravel() * 0.145, 0 * p[:, 0]], axis=-1)
        ob = self._cloth_object(name, p, geo.grid_faces(nu, nv), col, uv)
        self._bind(ob)
        return p.reshape(nu, nv, 3), n.reshape(nu, nv, 3)

    # ------------------------------------------------------------ tails, belt, collar

    def _waist(self, angles):
        """Points on the cloth level with ORIGIN, at angles round the body (0 = breast), and the way out."""
        ns, nt = self.R.shape
        q = geo.grid_faces(ns, nt, True)
        tree = geo.bvh(self.outer.reshape(-1, 3), np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
        b = self.bird
        origin = b.from_body(V(*self.ORIGIN)[None])[0]
        pts = np.zeros((len(angles), 3))
        for i, a in enumerate(angles):
            d = b.rb @ V(math.cos(a), math.sin(a), 0.0)
            hit, _, _ = geo.ray(tree, origin + d * 0.6, -d, 0.62)
            pts[i] = origin + d * 0.12 if hit is None else hit
        return pts, origin

    def _skirt(self):
        """Coat tails: cloth hanging from the belt round the sides and back, open at the front so the legs
        can swing, longest behind, with a vent there and a navy hem."""
        b = self.bird
        nb, nk = 170, 30
        beta = np.radians(np.linspace(38, 322, nb))
        waist, origin = self._waist(beta)
        waist[1:-1] = waist[1:-1] * 0.5 + (waist[:-2] + waist[2:]) * 0.25
        out = norm((waist - origin) * V(1, 1, 0))
        k = np.linspace(0, 1, nk)[None, :]
        back = smoothstep(math.radians(100), 0.0, np.abs(beta - math.pi))
        zhem = 0.222 - 0.060 * back + 0.004 * (geo.noise(waist, 14.0, 81) - 0.5) * 2
        zhem = np.minimum(zhem, waist[:, 2] - 0.075)
        phase = beta * 11.0 + 2.0 * (geo.noise(waist, 22.0, 82) - 0.5) * 2
        fold = (np.sin(phase)[:, None] * 0.0052 + np.sin(phase * 2.3 + 1.7)[:, None] * 0.0018) * k ** 0.8
        flare = 0.032 * k ** 1.2 + fold
        P = waist[:, None, :] + out[:, None, :] * (flare + 0.0050)[..., None]
        P[..., 2] = waist[:, 2:3] + (zhem - waist[:, 2])[:, None] * k
        col = self.cloth(P, smoothstep(0.7, 1.0, k) * np.ones((nb, 1)) * 0.5,
                         1 + 0.07 * np.clip(np.sin(phase), -1, 1)[:, None] * k)
        arc = geo.arclen(waist)[:, None] * np.ones((1, nk))
        uv = np.stack([arc, k * 0.2 * np.ones((nb, 1)), 0 * arc], axis=-1).reshape(-1, 3)
        inner = P - out[:, None, :] * 0.0040
        faces = np.vstack([geo.grid_faces(nb, nk), geo.grid_faces(nb, nk, base=nb * nk, flip=True)])
        ob = self._cloth_object('_coat_skirt', np.vstack([P.reshape(-1, 3), inner.reshape(-1, 3)]), faces,
                                np.vstack([col.reshape(-1, 3), col.reshape(-1, 3) * 0.5]), np.vstack([uv, uv]))
        b.bind_part(ob, 'body')
        lift = out * 0.0012
        for edge in (P[:, -1] + lift, P[0] + lift[0], P[-1] + lift[-1]):
            self._piping(edge, 0.0058, bone='body', name='_coat_skirthem')
        mid = nb // 2
        for side in (-2, 2):                                    # the vent
            self._piping(P[mid + side, nk // 4:] + out[mid + side] * 0.0016, 0.0034, bone='body',
                         name='_coat_vent')
        self._piping(P[mid, nk // 4:] - out[mid] * 0.0005, 0.0045, color=V(0.004, 0.004, 0.006), bone='body',
                     name='_coat_vent')
        hw = Hardware(b.seed + 44)
        hw.stitches(P[:, nk - 3] + out * 0.0009, out)
        for o in hw.emit(b.name + '_coat_skirtstitch', b.root):
            b.bind_part(o, 'body')

    def _belt(self):
        """A broad black belt round the waist, brass buckle in front; the porter's keys hang from it."""
        n = 240
        angles = np.linspace(0, geo.TAU, n, endpoint=False)
        pts, origin = self._waist(angles)
        for _ in range(8):
            pts = pts * 0.5 + (np.roll(pts, 1, 0) + np.roll(pts, -1, 0)) * 0.25
        out = norm((pts - origin) * V(1, 1, 0))
        p = pts + out * 0.0085
        self.hw.strap(p, out, width=0.040, thick=0.0060, closed=True, color=BELT)
        self.hw.buckle(p[0] + out[0] * 0.002, norm(p[1] - p[-1]), out[0], width=0.044, length=0.050)
        for off in (-1, 1):                                     # two coat buttons behind, over the belt
            j = (n // 2 + off * 9) % n
            self._disc(p[j] + out[j] * 0.0075, out[j], 0.0095, brass=True)
        if self.spec['cap'] == 'porter':
            j = int(n * 100 / 360)
            self._keys(p[j] + out[j] * 0.014, out[j])
            self._keys(p[n - j] + out[n - j] * 0.014, out[n - j])

    def _collar(self):
        """A stand round the root of the neck with the leaf turned down over the coat, open at the throat,
        long points either side, edged navy."""
        b = self.bird
        s = geo.arclen(b.curve)
        i0 = int(np.argmin(np.abs(b.curve_t - 0.001) + (b.curve_t <= 0) * 1.0))
        span = s[-1] - s[i0]
        nf, nt = 36, 160
        fine = np.linspace(0.040, 0.232, nf)
        path = np.stack([np.interp(s[i0] + fine * span, s, b.curve[:, k]) for k in range(3)], axis=1)
        T, N, S = geo.frames(path, up=b.rb @ V(-1, 0, 0))       # th = 0 is the nape, +-pi the throat
        tree = geo.bvh(b.skin_v, b.skin_tris)
        th = np.linspace(-math.pi, math.pi, nt)
        dirs = N[:, None, :] * np.cos(th)[None, :, None] + S[:, None, :] * np.sin(th)[None, :, None]
        R = np.full((nf, nt), 0.06)
        for i in range(nf):
            for j in range(nt):
                _, _, d = geo.ray(tree, path[i], dirs[i, j], 0.2)
                if d is not None:
                    R[i, j] = min(d, 0.100)
        for _ in range(10):
            R[1:-1] = (R[:-2] + R[1:-1] * 2 + R[2:]) / 4
            R[:, 1:-1] = (R[:, :-2] + R[:, 1:-1] * 2 + R[:, 2:]) / 4

        def sheet(f, lift, cols):
            """f (rows, len(cols)) = height up the neck; lift = clearance from the skin."""
            fi = np.interp(f, fine, np.arange(nf))
            i = np.clip(fi.astype(int), 0, nf - 2)
            a = fi - i
            j = np.broadcast_to(cols, f.shape)
            r = R[i, j] * (1 - a) + R[i + 1, j] * a
            base = path[i] * (1 - a)[..., None] + path[i + 1] * a[..., None]
            dr = dirs[i, j] * (1 - a)[..., None] + dirs[i + 1, j] * a[..., None]
            return base + dr * (r + lift)[..., None], dr

        def emit(name, P, D, shade):
            nu, nv = P.shape[:2]
            col = self.cloth(P, 0.0, shade)
            inner = P - D * 0.0040
            faces = np.vstack([geo.grid_faces(nu, nv), geo.grid_faces(nu, nv, base=nu * nv, flip=True)])
            uv = np.stack(np.meshgrid(np.linspace(0, 0.08, nu), np.linspace(0, 0.6, nv), [0.0],
                                      indexing='ij'), axis=-1).reshape(-1, 3)
            ob = self._cloth_object(name, np.vstack([P.reshape(-1, 3), inner.reshape(-1, 3)]), faces,
                                    np.vstack([col.reshape(-1, 3), col.reshape(-1, 3) * 0.5]), np.vstack([uv, uv]))
            self._bind(ob)

        cols = np.arange(nt)
        f = np.linspace(0.100, 0.222, 8)[:, None] * np.ones((1, nt))
        P, D = sheet(f, np.full(f.shape, 0.021), cols)
        emit('_coat_stand', P, D, 0.92)
        cols = np.where(np.abs(th) < 2.80)[0]
        t = th[cols]
        points = 0.062 * np.exp(-((np.abs(t) - 2.52) / 0.24) ** 2)
        k = np.linspace(0, 1, 14)[:, None]
        f = 0.222 - k * (0.098 + points)[None, :]
        lift = 0.025 + 0.024 * k ** 0.8 + 0.006 * np.sin(math.pi * k) + 0.0 * f
        P, D = sheet(f, lift, cols)
        emit('_coat_leaf', P, D, 1.08)
        for edge, d in ((P[-1], D[-1]), (P[:, 0], D[:, 0]), (P[:, -1], D[:, -1])):
            self._piping(edge + d * 0.0010, 0.0056)
        self.hw.stitches(P[-3] + D[-3] * 0.0010, D[-3])

    # ------------------------------------------------------------ front and back

    def _disc(self, p, normal, radius, brass=False):
        n = norm(np.asarray(normal, float))
        u = norm(np.cross(n, (0.3, 0.7, 0.6)))
        rot = np.stack([u, np.cross(n, u), n], axis=1)
        v, q = geo.ellipsoid(p, (radius, radius, radius * 0.45), rot=rot, nu=10, nv=18)
        if brass:
            self.hw.brass.add(v, q)
        else:
            self.hw.leather.add(v, q, color=(0.010, 0.014, 0.045))

    def _front(self):
        # the edge of the front down the breast, from the collar to the belt
        belt, _ = self._waist([0.0])
        frac = np.linspace(0.20, 0.955, 120)
        p, n = self.surf(frac, np.full(120, math.pi * 0.955))
        keep = (p[:, 2] > belt[0, 2] + 0.012)
        if keep.sum() > 4:
            self._piping(p[keep] + n[keep] * 0.0035, 0.0044)
            top = frac[keep]
            lo, hi = float(top.min()), 0.86
            double = self.spec['cap'] != 'porter'
            for f in np.linspace(lo + 0.07, hi - 0.03, 3 if double else 4):
                for deg in ((158.0, 202.0) if double else (170.0,)):
                    q, m = self.surf(np.array([f]), np.radians([deg]))
                    self._disc(q[0] + m[0] * 0.0060, m[0], 0.0100 if double else 0.0118, brass=True)
        # shoulder boards
        for s in (1, -1):
            g, gn = self._patch('_coat_board', 0.745, 0.865, 34 * s, 58 * s, 0.0058, NAVY)
            for edge, en in ((g[0], gn[0]), (g[-1], gn[-1])):
                self.hw.stitches(edge + en * 0.0012, en)
            self._disc(g[12, 9] + gn[12, 9] * 0.0030, gn[12, 9], 0.0085, brass=True)

    def _keys(self, at, normal):
        n = norm(np.asarray(normal, float))
        down = norm(V(0, 0, -1) - n * np.dot(n, V(0, 0, -1)))
        side = np.cross(n, down)
        a = np.linspace(0, geo.TAU, 24, endpoint=False)
        centre = at + down * 0.030
        self.hw.wire(centre + side * (0.018 * np.cos(a))[:, None] + down * (0.018 * np.sin(a))[:, None],
                     0.0020, closed=True)
        for k, (off, length) in enumerate(((-0.010, 0.052), (0.001, 0.066), (0.011, 0.046))):
            top = centre + down * 0.017 + side * off + n * 0.002 * k
            end = top + down * length + side * off * 0.8
            self.hw.wire(np.array([top, end]), 0.0027)
            self.hw.wire(np.array([end - down * 0.002, end + side * 0.012]), 0.0024)
            self.hw.wire(np.array([end - down * 0.013, end - down * 0.013 + side * 0.010]), 0.0024)

    def _lettering(self):
        v, t = geo.text_mesh("ST. PELAGIA'S\nSTAFF", 0.0400, line=1.15, max_edge=0.004)
        theta = -v[:, 0] / 0.150
        s = 0.60 * self.L + v[:, 1]
        nt = self.R.shape[1]
        hem = self.hem[((theta + math.pi) / (2 * math.pi) * nt).astype(int) % nt]
        p, n = self.surf((s - hem) / (self.L - hem), theta)
        p = p + n * 0.0044
        wear = smoothstep(0.70, 0.88, geo.noise(p, 150.0, 57))[:, None]
        col = V(0.024, 0.029, 0.039) * (1 - wear) + V(*self.spec['coat']) * wear
        ob = geo.mesh_obj(self.bird.name + '_coat_lettering', p, f3=t, color=col,
                          mat=mats.vcol('ink', 0.75, 300.0, 0.0008), parent=self.bird.root)
        self._bind(ob)


class Arm:
    """One wing of an orderly. Folded, it lies in a flat sleeve along the coat, the black tips showing past
    the cuff. Holding, it is spread to the other bird: a wing, its root in a short sleeve."""

    NK, NM = 56, 32

    def __init__(self, bird, coat, side, seed):
        self.bird, self.coat, self.side, self.seed = bird, coat, side, seed

    def _sleeve(self, centre, across, thick, wa, wb):
        """A flat tube of cloth along `centre`: half-width wa along `across`, half-depth wb along `thick`."""
        k = np.linspace(0, 1, self.NK)
        ph = np.linspace(0, geo.TAU, self.NM, endpoint=False)
        K, PH = np.meshgrid(k, ph, indexing='ij')
        AR = geo.arclen(centre)[:, None] * np.ones((1, self.NM))
        bunch = np.exp(-((K - 0.45) / 0.10) ** 2) + 0.6 * np.exp(-((K - 0.14) / 0.09) ** 2)
        wr = np.abs(np.sin(AR * 150 + 2.0 * np.sin(PH) + 4.0 * geo.noise(
            np.stack([AR, np.cos(PH) * 0.04, np.sin(PH) * 0.04], axis=-1), 30.0, self.seed))) ** 0.5 - 0.62
        mod = 1 + 0.16 * wr * bunch
        grid = (centre[:, None, :] + across[:, None, :] * (wa[:, None] * np.cos(PH) * mod)[..., None]
                + thick[:, None, :] * (wb[:, None] * np.sin(PH) * mod)[..., None])
        col = self.coat.cloth(grid, 0.0, 0.93 + 0.4 * np.clip(mod - 1, -0.2, 0.08))
        col = np.where(((K > 0.84) & (K < 0.975))[..., None], NAVY, col)                         # cuff
        col = np.where(((K > 0.78) & (K < 0.805))[..., None], NAVY, col)                         # and its braid
        col = np.where((np.abs(np.angle(np.exp(1j * (PH - math.pi / 2)))) < 0.12)[..., None], col * 0.55, col)
        uv = np.stack([AR, np.minimum(PH, geo.TAU - PH) * 0.045, 0 * AR], axis=-1)
        cloth = Builder().add(grid.reshape(-1, 3), quads=geo.grid_faces(self.NK, self.NM, True),
                              color=col.reshape(-1, 3))
        return cloth, uv.reshape(-1, 3)

    def folded(self):
        """Bind space: (sleeve, uv, feathers)."""
        side = self.side
        ctrl = [(0.83, 50), (0.70, 80), (0.54, 96), (0.38, 100), (0.25, 97)]        # (fraction, degrees)
        c = catmull([(f * 100, d) for f, d in ctrl], self.NK) / np.array([100.0, 1.0])
        p, n = self.coat.surf(c[:, 0], np.radians(c[:, 1] * side))
        for _ in range(8):
            n[1:-1] = norm(n[:-2] + n[1:-1] * 2 + n[2:])
            p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
        k = np.linspace(0, 1, self.NK)
        wa = np.interp(k, [0, 0.16, 0.55, 1], [0.022, 0.044, 0.036, 0.027])
        wb = np.interp(k, [0, 0.16, 0.55, 1], [0.004, 0.014, 0.012, 0.010])
        centre = p + n * (wb + 0.003)[:, None]
        T = norm(np.gradient(centre, axis=0))
        N = norm(n - T * np.sum(n * T, axis=1)[:, None])
        A = np.cross(N, T)
        cloth, uv = self._sleeve(centre, A, N, wa, wb)
        # the folded wing tip: black primaries lying back past the cuff, a few white coverts over their roots
        rng = np.random.default_rng(self.seed + 5)
        end, along, up, across = centre[-1], T[-1], N[-1], A[-1]
        j = np.linspace(-1, 1, 6)
        fs = FeatherSet()
        fs.add(end - along * 0.016 + across * (j * 0.018)[:, None] + up * (0.004 - 0.004 * j * j)[:, None],
               norm(along + across * (j * 0.10)[:, None] + up * 0.04), up, 0.135 - 0.022 * j * j, 0.030,
               V(0.016, 0.013, 0.011) * (1 + rng.normal(0, 0.1, 6))[:, None], tip=0.7)
        feathers = Builder()
        realise(fs, 'flight', 22, np.random.default_rng(self.seed + 6), feathers)
        j = np.linspace(-1, 1, 9)
        fs = FeatherSet()
        fs.add(end - along * 0.016 + across * (j * 0.024)[:, None] + up * 0.008,
               norm(along + across * (j * 0.16)[:, None] + up * 0.08), up, 0.050, 0.020,
               V(0.84, 0.82, 0.77) * np.array(self.bird.shape['tint']), tip=0.9)
        realise(fs, 'blade', 12, np.random.default_rng(self.seed + 7), feathers)
        return cloth, uv, feathers

    def holding(self, shoulder, rear, flank, target, rb, work=False):
        """Posed bird space: the wing from the shoulder to `target`, the top of the other bird's wing. With
        `work` it is bent at the elbow instead, its short fingers pointing at what they are fastening."""
        side = self.side
        outward, back = rb @ V(0, side, 0), rb @ V(-1, 0, 0)
        up = V(0, 0, 1)
        if work:
            point = norm(norm(target - shoulder) - up * 0.45 - outward * 0.15)
            W = target - point * 0.085
            E = (shoulder + W) / 2 + outward * 0.095 - up * 0.050
            U = W - point * 0.050 - up * 0.075
            low = [rear, (flank + U) / 2 - up * 0.040, U, W - point * 0.008 - up * 0.030]
            length, spread = 0.105, 0.016
        else:
            point = norm(outward * 0.70 + back * 0.68 - up * 0.16)          # the way the fingers lie
            W = target - point * 0.050 + up * 0.034
            E = (shoulder + W) / 2 + up * 0.050 - outward * 0.020
            U = W + back * 0.085 - up * 0.050
            low = [rear, (flank + U) / 2 - up * 0.030, U, W + back * 0.012 - up * 0.026]
            length, spread = 0.155, 0.028
        lead = [shoulder, E, W]
        face = up + outward * 0.35
        feathers = Builder()
        tint = np.array(self.bird.shape['tint'])
        wing_blade(feathers, lead, low, face, np.random.default_rng(self.seed + 11), self.bird.lod, tint)
        # only the coat's short sleeve goes with it, flat over the root of the wing: a sleeve any further
        # along a spread wing reads as a pipe
        A, Z = catmull(lead, 48), catmull(low, 48)
        x = np.linspace(0.0, 0.32, self.NK)
        a = np.stack([np.interp(x, np.linspace(0, 1, 48), A[:, i]) for i in range(3)], axis=1)
        z = np.stack([np.interp(x, np.linspace(0, 1, 48), Z[:, i]) for i in range(3)], axis=1)
        T = norm(np.gradient(a, axis=0))
        C = z - a
        C = norm(C - T * np.sum(C * T, axis=1)[:, None])
        N = norm(np.cross(T, C))
        N = N if np.sum(N @ face) > 0 else -N
        k = np.linspace(0, 1, self.NK)
        wa = np.interp(k, [0, 0.5, 1], [0.060, 0.056, 0.047])
        wb = np.interp(k, [0, 0.5, 1], [0.032, 0.033, 0.030])
        cloth, uv = self._sleeve(a + C * (wa * 0.62)[:, None] + N * 0.008, C, N, wa, wb)
        # fingers: long dark primaries over the other bird's back, short white coverts at their roots
        rng = np.random.default_rng(self.seed + 5)
        end, along = A[-1], norm(A[-1] - A[-3])
        nail = norm(up - point * np.dot(up, point))
        across = norm(rb @ V(1, 0, 0) - point * np.dot(rb @ V(1, 0, 0), point))
        j = np.linspace(-1, 1, 6)
        fs = FeatherSet()
        fs.add(end - along * 0.012 + across * (j * spread)[:, None] + nail * (0.008 - 0.008 * j * j)[:, None],
               norm(point + across * (j * 0.26)[:, None] + nail * 0.10), nail,
               length - 0.15 * length * j * j + rng.normal(0, 0.006, 6), 0.036 if length > 0.12 else 0.028,
               V(0.016, 0.013, 0.011) * (1 + rng.normal(0, 0.1, 6))[:, None], curl=-0.30, tip=0.7)
        realise(fs, 'flight', 22, np.random.default_rng(self.seed + 6), feathers)
        j = np.linspace(-1, 1, 10)
        fs = FeatherSet()
        fs.add(end - along * 0.020 + across * (j * 0.030)[:, None] + nail * 0.012,
               norm(point + across * (j * 0.20)[:, None] + nail * 0.12), nail, 0.058, 0.022,
               V(0.84, 0.82, 0.77) * tint, curl=-0.12, tip=0.9)
        realise(fs, 'blade', 12, np.random.default_rng(self.seed + 7), feathers)
        return cloth, uv, feathers

    def make(self, name, geometry):
        b = self.bird
        cloth, uv, feathers = geometry
        v, col, quads, _ = cloth.arrays()
        sleeve = geo.mesh_obj(b.name + name + '_sleeve', v, quads, color=col, mat=mats.serge(), parent=b.root,
                              attrs={'cloth_uv': (uv, 'FLOAT_VECTOR')})
        wing =feathers.object(b.name + name + '_hand', mats.plume(), b.root, smooth=True)
        return sleeve, wing

    @staticmethod
    def move(objects, geometry):
        cloth, _, feathers = geometry
        for ob, B in zip(objects, (cloth, feathers)):
            geo.set_verts(ob, B.arrays()[0])


class Orderly:
    def __init__(self, kind='a', name=None, lod=0, parent=None, pose=None):
        spec = SPECS[kind]
        self.spec, self.kind = spec, kind
        p = dict(STAND, **spec['carriage'])
        p.update(pose or {})
        self.bird = bird = Pelican(name or 'orderly_' + kind, pose=p, seed=spec['seed'], scruff=0.45, lod=lod,
                                   parent=parent, garment=lambda b: Coat(b, spec), shape=GUARD)
        self.root = bird.root
        self.root.scale = (spec['scale'],) * 3
        self._cap()
        if kind == 'b':
            self._spectacles()
        self.rest, self.reaching = {}, {}
        for side in (1, -1):
            arm = Arm(bird, bird.jacket, side, spec['seed'] + 100 + side)
            objects = arm.make('_arm%s' % ('L' if side > 0 else 'R'), arm.folded())
            for ob in objects:
                bird.bind_part(ob, 'body')
            self.rest[side] = (arm, objects)
        self.bird.pose()

    # ------------------------------------------------------------ arms

    def reach(self, side, target, work=False):
        """Send a wing to `target` (bird space, on top of the other bird's wing) to take hold from above,
        its dark finger feathers laid across that bird's back, or fold it again with None. `work`: bent, to
        buckle or to pull a door, not to hold."""
        arm, rest = self.rest[side]
        have = self.reaching.get(side)
        if target is None:
            for ob in rest:
                ob.hide_render = ob.hide_viewport = False
            for ob in (have[1] if have else ()):
                ob.hide_render = ob.hide_viewport = True
            return
        b = self.bird
        on_coat = np.vstack([b.jacket.surf(np.array([f]), np.radians([d * side]))[0]
                             for f, d in ((0.82, 52), (0.34, 100), (0.58, 108))])
        shoulder, rear, flank = b.moved(on_coat, 'body')
        g = arm.holding(shoulder, rear, flank, V(*target), motion.rot_y(-b.p['pitch']), work)
        if have is None:
            have = self.reaching[side] = (arm, arm.make('_reach%s' % ('L' if side > 0 else 'R'), g))
        else:
            Arm.move(have[1], g)
        for ob in have[1]:
            ob.hide_render = ob.hide_viewport = False
        for ob in rest:
            ob.hide_render = ob.hide_viewport = True

    # ------------------------------------------------------------ hats and glasses

    def _head_object(self, name, v_local, quads, color, mat, tris=None, uv=None):
        b = self.bird
        v = b.from_head(v_local)
        ob = geo.mesh_obj(b.name + name, v, quads, tris, color=color, mat=mat, parent=b.root,
                          attrs={'cloth_uv': (v_local if uv is None else uv, 'FLOAT_VECTOR')})
        b.bind_part(ob, 'head')
        return ob

    def _ring_stack(self, profile, centre, tilt, n=96):
        """A turned shape: [(height, radius x, radius y)] revolved about a tilted axis, in head space."""
        R = motion.rot_y(tilt)
        a = np.linspace(0, geo.TAU, n, endpoint=False)
        rows = []
        for z, rx, ry in profile:
            rows.append(np.stack([rx * np.cos(a), ry * np.sin(a), np.full(n, z)], axis=1))
        v = np.array(rows) @ R.T + centre
        return v, geo.grid_faces(len(profile), n, True), a, R

    def _cap(self):
        """A guard's peaked cap, far wider than the head so that it reads from behind: dark band, flared
        crown, brass braid round it, a brass badge and a long glossy peak."""
        tall = 1.0 if self.spec['cap'] == 'porter' else 1.22
        centre = V(-0.006, 0.0, 0.029)
        cloth = V(0.014, 0.022, 0.040)
        prof = [(z * tall, rx, ry) for z, rx, ry in (
            (0.000, 0.0472, 0.0455), (0.004, 0.0486, 0.0468), (0.022, 0.0480, 0.0462), (0.029, 0.0640, 0.0625),
            (0.044, 0.0810, 0.0790), (0.054, 0.0785, 0.0765), (0.060, 0.0540, 0.0528), (0.062, 0.001, 0.001))]
        v, q, a, R = self._ring_stack(prof, centre, -0.17)
        col = np.tile(cloth, (v.shape[0] * v.shape[1], 1)).reshape(v.shape)
        col *= (0.8 + 0.4 * geo.fbm(v, 60.0, 3, self.spec['seed']))[..., None]
        col[:3] = (0.006, 0.006, 0.008)
        self._head_object('_cap', v.reshape(-1, 3), q, col.reshape(-1, 3), mats.serge())
        hw = Hardware(self.spec['seed'] + 9)
        # the peak, its leather strap, the braid and the badge
        nu, nv = 14, 48
        ang = np.linspace(-1.15, 1.15, nv)
        k = np.linspace(0, 1, nu)[:, None]
        base = np.stack([0.0480 * np.cos(ang), 0.0462 * np.sin(ang), 0.004 + 0 * ang], axis=1)
        tip = base + np.stack([0.042 * np.cos(ang) ** 2 + 0.006, 0.010 * np.sin(ang), -0.014 * np.cos(ang)], axis=1)
        P = base[None] * (1 - k[..., None]) + tip[None] * k[..., None]
        P[..., 2] += 0.0045 * np.sin(math.pi * k[:, 0])[:, None]
        P = P.reshape(-1, 3) @ R.T + centre
        top = P + R[:, 2] * 0.0026
        faces = np.vstack([geo.grid_faces(nu, nv), geo.grid_faces(nu, nv, base=nu * nv, flip=True)])
        self._head_object('_cap_peak', np.vstack([top, P]), faces, np.tile((0.006, 0.005, 0.005), (2 * nu * nv, 1)),
                          mats.vcol('peak', 0.22, 300.0, 0.0002, coat=0.6))
        strap = np.stack([0.0493 * np.cos(ang), 0.0475 * np.sin(ang), 0.0080 * tall + 0 * ang], axis=1) @ R.T + centre
        nrm = norm(np.stack([np.cos(ang), np.sin(ang), 0 * ang], axis=1) @ R.T)
        hw.strap(self.bird.from_head(strap), nrm @ self.bird.rh.T, width=0.0065, thick=0.0018, stitch=False,
                 color=V(0.012, 0.010, 0.008))
        round_ = np.linspace(0, geo.TAU, 64, endpoint=False)
        braid = np.stack([0.0490 * np.cos(round_), 0.0472 * np.sin(round_), 0.0185 * tall + 0 * round_],
                         axis=1) @ R.T + centre
        hw.wire(self.bird.from_head(braid), 0.0017, closed=True)
        badge = V(0.0530, 0.0, 0.026 * tall) @ R.T + centre
        v2, q2 = geo.ellipsoid(badge, (0.0036, 0.0125, 0.0150), rot=R, nu=14, nv=20)
        hw.brass.add(self.bird.from_head(v2), q2)
        for end in (-1.15, 1.15):
            p = V(0.0493 * math.cos(end), 0.0475 * math.sin(end), 0.0080 * tall) @ R.T + centre
            hw.rivet(self.bird.from_head(p[None])[0], self.bird.rh @ norm(p - centre), 0.0044)
        for o in hw.emit(self.bird.name + '_cap', self.bird.root):
            self.bird.bind_part(o, 'head')

    def _spectacles(self):
        b = self.bird
        hw = Hardware(self.spec['seed'] + 11)
        inner = {}
        for s in (1, -1):
            e = EYE_L * V(1, s, 1)
            axis = norm(V(0.40, 1.0 * s, 0.05))
            u = norm(V(1, 0, 0) - axis * axis[0])
            w = np.cross(axis, u)
            c = e + axis * (EYE_R + 0.0085)
            a = np.linspace(0, geo.TAU, 48, endpoint=False)
            ring = c + (u * np.cos(a)[:, None] + w * np.sin(a)[:, None]) * EYE_R * 1.62
            hw.wire(b.from_head(ring), 0.0016, closed=True)
            front = c + u * EYE_R * 1.62
            back = c - u * EYE_R * 1.62
            inner[s] = front
            temple = catmull([back, back + V(-0.020, s * 0.006, 0.004), V(-0.050, s * 0.040, 0.012),
                              V(-0.062, s * 0.020, 0.000)], 30)
            hw.wire(b.from_head(temple), 0.0012)
        bridge = catmull([inner[1], V(0.060, 0.023, 0.035), V(0.066, 0.0, 0.037), V(0.060, -0.023, 0.035),
                          inner[-1]], 40)
        hw.wire(b.from_head(bridge), 0.0014)
        for o in hw.emit(b.name + '_specs', b.root):
            b.bind_part(o, 'head')

    # ------------------------------------------------------------ posing

    def pose(self, **changes):
        self.bird.pose(**changes)

    def apply(self, state):
        """Take a walk or escort state: place, pose, and reach if the state has a grip."""
        motion.apply(self.bird, dict(state, scale=state.get('scale', self.spec['scale'])))
        grip = state.get('grip')                # (side, bird-space point) and, in the cell, 'work'
        for side in (1, -1):
            self.reach(side, grip[1] if grip and grip[0] == side else None, bool(grip) and len(grip) > 2)
