"""A canvas straitjacket fitted over the bird, and the muzzle harness that holds its bill shut.

The torso is cloth drawn tight over the actual skin (rays from the body axis), from the neck to the hips.
The wings are held in long closed sleeves: set in at the shoulders, down the flanks to elbows that stand out
at the sides, then crossed in an X over the front and strapped round behind. They are domed above and flat
where they press on the body, with no bound edge: leather piping round them read as a life vest's rings.
"""

import math

import numpy as np

from . import geo, mats
from .geo import V, catmull, norm, smoothstep
from .hardware import LEATHER, Hardware

CANVAS = V(0.50, 0.435, 0.310)


def _blur(a, k=1):
    for _ in range(k):
        a = (a + np.roll(a, 1, 1) + np.roll(a, -1, 1)
             + np.vstack([a[:1], a[:-1]]) + np.vstack([a[1:], a[-1:]])) / 5
    return a


CROSS = 0.372       # metres along the body axis at which the sleeves cross on the breast


class Jacket:
    # metres along the body axis at which the cloth starts, by angle from the spine (degrees): low on the
    # back, down to the hips on the flanks, cut up round the legs and down again between them
    HEM_AT = (0, 60, 100, 130, 150, 180)
    HEM = (0.012, 0.030, 0.078, 0.180, 0.205, 0.092)
    COLLAR = (0.095, 0.305)     # stretch of neck under the collar: high and stiff (the torso reaches 0.17)
    # body-space points the cloth is wrapped round, from the rear forward
    AXIS = ((-0.200, 0, -0.022), (-0.100, 0, -0.004), (0.020, 0, 0.002), (0.120, 0, 0.022))
    BRIDGE = 10                 # passes by which the cloth spans hollows: more than this and it puffs out
    FIT_TOP = 0.13              # metres below the neck end over which that stops, so it fits the neck
    BELT = 0.14                 # the waist belt, as a fraction of the way from hem to neck
    tone, number, soil = CANVAS, '404', 1.0
    open_front = False          # the torso's tube split along the belly, so it can be drawn open

    def __init__(self, bird):
        self.bird = bird
        self.groups, self._hardware = [], {}        # (part, group): what goes on together
        self.hw = self.hardware('body')
        self._torso_grid()
        self._torso_mesh()
        nsr, ntr = self.R.shape
        quads = geo.grid_faces(nsr, ntr, True)
        self.torso_bvh = geo.bvh(self.outer.reshape(-1, 3), np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]))
        self._collar()
        self.sleeves = [self._sleeve(1), self._sleeve(-1)]
        self._shade_under_sleeves()
        self._outer()
        self._straps()
        self._stencil()
        for group, hw in self._hardware.items():
            for ob in hw.emit(bird.name + '_jacket' + ('' if group == 'body' else '_' + group), bird.root):
                self._bind(ob, group)

    def hardware(self, group):
        """Straps and stitching that go on together."""
        if group not in self._hardware:
            self._hardware[group] = Hardware(self.bird.seed + 40 + len(self._hardware))
        return self._hardware[group]

    def _bind(self, ob, group='body'):
        co = geo.mesh_arrays(ob.data)[0]
        self.bird.bind_part(ob, weights=self.bird.weights(co))
        if hasattr(self, 'groups'):
            self.groups.append((self.bird.part(ob), group))
        return ob

    # ------------------------------------------------------------ torso

    def _torso_grid(self, ns=150, nt=240):
        b = self.bird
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
        tree = geo.bvh(b.skin_v, b.skin_tris)
        dirs = nn * np.cos(th)[None, :, None] + ss * np.sin(th)[None, :, None]
        R = np.zeros((ns, nt))
        for r in range(ns):
            for j in range(nt):
                _, _, d = geo.ray(tree, pos[r, j], dirs[r, j], 0.6)
                R[r, j] = 0.10 if d is None else d
        raw = np.minimum(R, 0.24)
        # cloth bridges hollows instead of following them
        R = raw
        for _ in range(self.BRIDGE):
            R = np.maximum(R, _blur(R, 1))
        R = _blur(R, 3)
        if self.FIT_TOP:
            near = smoothstep(L - self.FIT_TOP, L - 0.015, SM)
            R = R * (1 - near) + _blur(raw, 3) * near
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
        row = np.clip(((s - hem) / np.maximum(self.L - hem, 1e-6) * (ns - 1)).astype(int), 0, ns - 1)
        torso = (s > hem + margin) & (s < self.L - margin) & (np.linalg.norm(out, axis=1) < self.R[row, j] + reach)
        b = self.bird
        k = geo.nearest_index(b.curve_kd, pts)
        t = b.curve_t[k]
        collar = (t > self.COLLAR[0]) & (t < self.COLLAR[1]) & (np.linalg.norm(pts - b.curve[k], axis=1) < 0.12)
        return torso | collar

    def folds(self, SM, TH):
        """Offset from the body (m) over the torso: gathers, drag lines, seams, the lapped front."""
        rng = np.random.default_rng(self.bird.seed + 41)
        U = TH * 0.145
        circ = math.pi * 2 * 0.145
        L = self.L
        # distance from the hem as a fraction of the cloth at that angle, for things sewn along the edges
        FR = (SM - self.hem[None, :]) / (L - self.hem[None, :])
        off = np.full(SM.shape, 0.0105)

        def wrap(du):
            return (du + circ / 2) % circ - circ / 2

        # drag folds: sharp ridge with a hollow beside it
        centres = []
        for frac, th, n, reach, amp in (
                (0.20, 2.0, 11, 0.17, 0.0050), (0.20, -1.9, 9, 0.17, 0.0046), (0.30, 1.1, 9, 0.15, 0.0044),
                (0.72, 2.9, 12, 0.14, 0.0048), (0.86, 1.6, 8, 0.12, 0.0040), (0.86, -1.6, 8, 0.12, 0.0040),
                (0.30, -1.1, 7, 0.14, 0.0040), (0.52, 2.2, 8, 0.12, 0.0036), (0.40, 0.0, 8, 0.20, 0.0036)):
            for _ in range(n):
                ang = rng.uniform(0, math.pi * 2)
                s0, u0 = frac * L + rng.normal(0, 0.012), th * 0.145 + rng.normal(0, 0.015)
                ln = reach * rng.uniform(0.35, 1.0)
                centres.append((s0, u0, ang, ln, amp * 1.35 * rng.uniform(0.45, 1.15), rng.uniform(0.0045, 0.0090),
                                rng.uniform(-3.0, 3.0)))
        warp = (geo.noise(np.stack([SM, np.cos(TH) * 0.145, np.sin(TH) * 0.145], axis=-1), 24.0, 42) - 0.5) * 0.020
        for s0, u0, ang, ln, amp, wid, bend in centres:
            ds, du = SM - s0, wrap(U - u0)
            a = ds * math.cos(ang) + du * math.sin(ang)
            c = -ds * math.sin(ang) + du * math.cos(ang) + bend * a * a + warp
            env = smoothstep(-0.01, 0.025, a) * smoothstep(ln, ln * 0.45, a)
            off += amp * env * (np.exp(-(c / wid) ** 2) - 0.55 * np.exp(-((c - wid * 1.7) / (wid * 1.1)) ** 2))
        # waist belt: cinched, with pleats puckering either side
        ds = (FR - self.BELT) * (L - self.hem[None, :])
        pleat = np.abs(np.sin(TH * 27.0 + 6.0 * warp / 0.02 + np.sign(ds) * 1.3)) ** 0.6 - 0.55
        off -= 0.0050 * np.exp(-(ds / 0.019) ** 2)
        off += 0.0060 * pleat * np.exp(-((np.abs(ds) - 0.032) / 0.017) ** 2)
        # sewn seams, and the front lapped over and double stitched
        for th0 in (1.75, -1.75, 0.0):
            c = wrap(U - th0 * 0.145)
            off += 0.0028 * np.exp(-(c / 0.0048) ** 2) - 0.0014 * np.exp(-((np.abs(c) - 0.009) / 0.003) ** 2)
        c = wrap(U - math.pi * 0.145)
        off += 0.0032 * smoothstep(0.022, 0.016, np.abs(c)) - 0.0018 * np.exp(-((np.abs(c) - 0.025) / 0.003) ** 2)
        P = np.stack([SM, np.cos(TH) * 0.145, np.sin(TH) * 0.145], axis=-1)
        off += (geo.fbm(P, 17.0, 3, 43) - 0.5) * 0.0044 + (geo.fbm(P, 75.0, 3, 44) - 0.5) * 0.0018
        off += 0.0030 * smoothstep(0.10, 0.0, FR)       # the hem stands a little proud
        return np.maximum(off, 0.0058)

    def _surface(self, off):
        return self.axis + self.dirs * (self.R + off)[..., None]

    def _stain(self, col, P):
        """Years of it: grime, yellow tide marks and darker splashes, over any colour of canvas at P."""
        grime = smoothstep(0.50 - 0.07 * (self.soil - 1), 0.76, geo.fbm(P, 9.0, 4, 47))[..., None]
        grime = grime * min(0.55 * self.soil, 0.85)
        col = col * (1 - grime) + V(0.125, 0.082, 0.030) * grime
        tide = smoothstep(0.66, 0.70, geo.noise(P, 15.0, 48) + 0.22 * (geo.noise(P, 52.0, 49) - 0.5))[..., None]
        return col * (1 - 0.55 * tide) + V(0.080, 0.042, 0.016) * 0.55 * tide

    def _colour(self, P, off, SM, TH):
        circ = math.pi * 2 * 0.145
        col = np.zeros(SM.shape + (3,))
        col[:] = self.tone * 0.92
        cavity = smoothstep(0.011, 0.006, off)[..., None]
        col *= 1 - 0.40 * cavity
        col *= 1 + 0.16 * smoothstep(0.013, 0.021, off)[..., None]
        panel = geo.noise(np.stack([np.floor((TH + math.pi) / 1.75), np.floor(SM / 0.3), 0 * SM], axis=-1) + 0.5,
                          1.0, 46)[..., None]
        col *= 0.90 + 0.2 * panel
        col = self._stain(col, P)
        low = (smoothstep(-0.2, -1.0, np.cos(TH)) * 0.30)[..., None]
        col = col * (1 - low) + V(0.13, 0.092, 0.042) * low
        # sewn bands, drawn dark so that they still read across a room
        col = col * (1 - 0.42 * smoothstep(0.032, 0.025, SM - self.hem[None, :])[..., None])
        U = TH * 0.145
        for th0 in (1.75, -1.75, 0.0):
            c = (U - th0 * 0.145 + circ / 2) % circ - circ / 2
            col = col * (1 - 0.38 * np.exp(-(c / 0.0060) ** 2))[..., None]
        for d in (-0.024, 0.024):
            c = (U - math.pi * 0.145 + circ / 2) % circ - circ / 2 - d
            col = col * (1 - 0.45 * np.exp(-(c / 0.0042) ** 2))[..., None]
        return col

    def hem_at(self, theta):
        return np.interp(theta, self.th, self.hem, period=2 * math.pi)

    def frac_at(self, s, theta):
        hem = self.hem_at(theta)
        return (s - hem) / (self.L - hem)

    def at(self, s, theta, lift=0.0):
        """Point and normal on the cloth at (metres along the axis, angle from the spine)."""
        s = np.atleast_1d(np.asarray(s, float))
        theta = np.broadcast_to(np.asarray(theta, float), s.shape)
        p, n = self.surf(self.frac_at(s, theta), theta)
        return p + n * lift, n

    def _torso_mesh(self):
        ns, nt = self.R.shape
        SM = self.SM
        TH = np.ones((ns, 1)) * self.th[None, :]
        self.off = self.folds(SM, TH)
        outer = self._surface(self.off)
        inner = self._surface(np.maximum(self.off - 0.0045, 0.002))
        col = self._colour(outer, self.off, SM, TH)
        # |angle|, so the weave coordinate does not run the whole way back across the face that closes the tube
        uv = np.stack([SM, np.abs(TH) * 0.145, 0 * SM], axis=-1)
        grids, nc = (outer, inner, col, uv), nt
        if self.open_front:         # the first column again at the end, instead of faces closing the tube
            grids, nc = tuple(np.concatenate([g, g[:, :1]], axis=1) for g in grids), nt + 1
        wrap = not self.open_front
        v = np.vstack([grids[0].reshape(-1, 3), grids[1].reshape(-1, 3)])
        f = np.vstack([geo.grid_faces(ns, nc, wrap), geo.grid_faces(ns, nc, wrap, base=ns * nc, flip=True)])
        rim = []
        for row, flip in ((0, True), (ns - 1, False)):
            for j in range(nt):
                a, b = row * nc + j, row * nc + (j + 1) % nc
                q = (a, b, b + ns * nc, a + ns * nc)
                rim.append(q if not flip else q[::-1])
        f = np.vstack([f, np.array(rim)])
        c = np.vstack([grids[2].reshape(-1, 3), grids[2].reshape(-1, 3) * 0.5])
        ob = geo.mesh_obj(self.bird.name + '_jacket_body', v, f, color=c, mat=mats.canvas(), parent=self.bird.root,
                          attrs={'cloth_uv': (np.vstack([grids[3].reshape(-1, 3)] * 2), 'FLOAT_VECTOR')})
        self._bind(ob)
        self.outer, self.torso_ob = outer, ob

        nrm = norm(np.cross(np.gradient(outer, axis=0), np.roll(outer, -1, 1) - np.roll(outer, 1, 1)))
        flip = np.sign(np.sum(nrm * self.dirs, axis=-1))[..., None]
        self.nrm = nrm * np.where(flip == 0, 1, flip)
        hw = self.hw
        # double stitching: down the seams and the lapped front, and twice round the hem
        for th0, gap in ((1.75, 0.0105), (-1.75, 0.0105), (0.0, 0.0105), (math.pi, 0.019)):
            for d in (-gap, gap):
                p, n = self.surf(np.linspace(0.04, 0.95, 110), np.full(110, th0 + d / 0.145))
                hw.stitches(p + n * 0.0009, n)
        round_ = np.linspace(-math.pi, math.pi, 280)
        for up in (0.008, 0.024):
            p, n = self.at(self.hem_at(round_) + up, round_, 0.0010)
            hw.stitches(p, n)

    def surf(self, frac, theta):
        """Point and normal on the folded outer cloth at (fraction along the axis, angle)."""
        ns, nt = self.R.shape
        frac = np.clip(np.asarray(frac, float), 0, 1)
        fi = frac * (ns - 1)
        tj = ((np.asarray(theta, float) + math.pi) / (2 * math.pi) * nt) % nt
        i0 = np.clip(np.floor(fi).astype(int), 0, ns - 2)
        j0 = np.floor(tj).astype(int) % nt
        a, b = (fi - i0)[:, None], (tj - np.floor(tj))[:, None]
        j1 = (j0 + 1) % nt

        def bil(G):
            return ((G[i0, j0] * (1 - b) + G[i0, j1] * b) * (1 - a)
                    + (G[i0 + 1, j0] * (1 - b) + G[i0 + 1, j1] * b) * a)

        return bil(self.outer), norm(bil(self.nrm))

    # ------------------------------------------------------------ collar

    def _collar(self):
        b = self.bird
        s = geo.arclen(b.curve)
        i0 = int(np.argmin(np.abs(b.curve_t - 0.001) + (b.curve_t <= 0) * 1.0))
        span = s[-1] - s[i0]
        a, c = s[i0] + self.COLLAR[0] * span, s[i0] + self.COLLAR[1] * span
        nh, nt = 26, 120
        path = np.stack([np.interp(np.linspace(a, c, nh), s, b.curve[:, k]) for k in range(3)], axis=1)
        T, N, S = geo.frames(path, up=b.rb @ V(-1, 0, 0))
        tree = geo.bvh(b.skin_v, b.skin_tris)
        th = np.linspace(-math.pi, math.pi, nt, endpoint=False)
        dirs = N[:, None, :] * np.cos(th)[None, :, None] + S[:, None, :] * np.sin(th)[None, :, None]
        R = np.full((nh, nt), 0.06)
        for i in range(nh):
            for j in range(nt):
                _, _, d = geo.ray(tree, path[i], dirs[i, j], 0.2)
                if d is not None:
                    R[i, j] = min(d, 0.095)
        R = _blur(R, 12)
        k = np.linspace(0, 1, nh)[:, None]
        # a stiff, flat, close standing collar
        off = (0.0070 + 0.0050 * k ** 3) * np.ones((nh, nt))      # close, standing a little away at the top
        off += (geo.noise(path[:, None, :] + dirs * 0.06, 55.0, 48) - 0.5) * 0.0030
        off += 0.0008 * np.sin(k * 19 + th[None, :] * 2.0)
        outer = path[:, None, :] + dirs * (R + off)[..., None]
        inner = path[:, None, :] + dirs * (R + 0.004)[..., None]
        v = np.vstack([outer.reshape(-1, 3), inner.reshape(-1, 3)])
        f = np.vstack([geo.grid_faces(nh, nt, True), geo.grid_faces(nh, nt, True, base=nh * nt, flip=True)])
        rim = []
        for row in (0, nh - 1):
            for j in range(nt):
                p, q = row * nt + j, row * nt + (j + 1) % nt
                rim.append((p, q, q + nh * nt, p + nh * nt))
        f = np.vstack([f, np.array(rim)])
        col = self._stain(self.tone * (0.86 + 0.28 * geo.fbm(outer, 20.0, 4, 49))[..., None], outer)
        edge = smoothstep(0.70, 0.86, np.abs(k * 2 - 1) * np.ones((1, nt)))[..., None]
        col = col * (1 - 0.42 * edge)
        uv = np.stack([(k * 0.07) * np.ones((1, nt)), np.ones((nh, 1)) * np.abs(th[None, :]) * 0.07, 0 * off], axis=-1)
        ob = geo.mesh_obj(b.name + '_jacket_collar', v, f,
                          color=np.vstack([col.reshape(-1, 3), col.reshape(-1, 3) * 0.45]), mat=mats.canvas(),
                          parent=b.root, attrs={'cloth_uv': (np.vstack([uv.reshape(-1, 3)] * 2), 'FLOAT_VECTOR')})
        self._bind(ob, 'collar')
        hw = self.hardware('collar')
        for row in (2, 5, nh - 6, nh - 3):
            hw.stitches(np.vstack([outer[row], outer[row][:1]]), np.vstack([dirs[row], dirs[row][:1]]))
        for row in (1, nh - 2):                          # bound top and bottom in leather
            hw.strap(outer[row] + dirs[row] * 0.0010, dirs[row], width=0.0090, thick=0.0026, closed=True,
                     stitch=False)
        # two straps buckled across the throat: the side of the neck that looks the way the bird does
        j = int(np.argmax(dirs[int(nh * 0.70)] @ (b.rb @ V(1, 0, -0.2))))
        tab = np.arange(j - 20, j + 21) % nt
        for row in (int(nh * 0.55), int(nh * 0.80)):                  # both clear of the torso cloth
            hw.strap(outer[row, tab] + dirs[row, tab] * 0.0016, dirs[row, tab], width=0.017, thick=0.0030)
            tang = outer[row, (j + 1) % nt] - outer[row, j - 1]
            hw.buckle(outer[row, j] + dirs[row, j] * 0.0050, tang, dirs[row, j], width=0.017, length=0.024)
            hw.rivet(outer[row, tab[2]] + dirs[row, tab[2]] * 0.0050, dirs[row, tab[2]], 0.0036)

    # ------------------------------------------------------------ sleeves

    def _sleeve(self, side):
        """side 1: set into the left shoulder, down the flank to a bent elbow, up across the breast and over
        to the far side, where its closed cuff is strapped. Domed above, flat where it presses on the body."""
        b = self.bird
        L = self.L
        ctrl = [(0.480, 36), (0.435, 62), (0.370, 86), (0.305, 104), (0.292, 124), (0.322, 150),
                (CROSS, 180), (0.418, 208), (0.432, 234), (0.415, 260), (0.380, 282)]
        q = catmull([(s, math.radians(deg) * side * 0.15) for s, deg in ctrl], 170)
        # the strip is built in space and pressed onto the cloth: (s, angle) is squeezed where the breast
        # meets the neck, and a strip laid out in it would crumple there
        tree = self.torso_bvh
        rough = self.at(q[:, 0], q[:, 1] / 0.15)[0]
        arc0 = geo.arclen(rough)
        even = np.linspace(0, arc0[-1], 170)
        p0 = np.stack([np.interp(even, arc0, rough[:, c]) for c in range(3)], axis=1)
        for _ in range(12):
            p0[1:-1] = p0[1:-1] * 0.5 + (p0[:-2] + p0[2:]) * 0.25

        def press(pts):
            hits = [tree.find_nearest(tuple(x)) for x in pts]
            return np.array([h[0] for h in hits]), np.array([h[1] for h in hits])

        p0, n0 = press(p0)
        radial = p0 - self.line[geo.nearest_index(self.axis_kd, p0)]
        n0 *= np.where(np.sum(n0 * radial, axis=1) < 0, -1.0, 1.0)[:, None]
        n0 = norm(n0 * 0.5 + norm(radial) * 0.5)
        for _ in range(30):
            n0[1:-1] = norm(n0[1:-1] * 0.5 + (n0[:-2] + n0[2:]) * 0.25)
        n = len(p0)
        k = np.linspace(0, 1, n)
        wa = np.interp(k, [0, 0.10, 0.24, 0.34, 0.44, 0.62, 0.84, 1],
                       [0.022, 0.039, 0.040, 0.047, 0.040, 0.037, 0.029, 0.027])
        tk = np.interp(k, [0, 0.07, 0.22, 0.34, 0.46, 0.62, 0.84, 1],
                       [0.003, 0.014, 0.027, 0.038, 0.030, 0.029, 0.021, 0.019])
        kx = float(k[np.argmin(np.linalg.norm(p0 - self.at(CROSS, math.pi)[0], axis=1))])
        lift = np.full(n, 0.0018)
        if side > 0:            # the two cross on the front: the left one passes over
            lift = lift + 0.0300 * np.exp(-((k - kx) / 0.13) ** 2)
        lift = lift + 0.011 * smoothstep(0.76, 0.86, k)          # the hand lies over the other upper arm
        tan = norm(np.gradient(p0, axis=0))
        across = norm(np.cross(n0, tan))
        m = 48
        ph = np.linspace(0, geo.TAU, m, endpoint=False)
        u, v = np.cos(ph), np.sin(ph)
        arc = geo.arclen(p0)[:, None] * np.ones((1, m))
        K = k[:, None] * np.ones((1, m))
        nz = geo.noise(np.stack([arc, np.cos(ph) * 0.045 * np.ones((n, 1)), np.sin(ph) * 0.045 * np.ones((n, 1))],
                                axis=-1), 34.0, 50 + side)
        ringw = (0.5 * np.exp(-((K - 0.12) / 0.07) ** 2) + 1.7 * np.exp(-((K - 0.35) / 0.07) ** 2)
                 + 0.7 * np.exp(-((K - 0.58) / 0.09) ** 2) + 1.0 * np.exp(-((K - 0.83) / 0.05) ** 2))
        ring = np.abs(np.sin(arc * 150 + np.cos(ph)[None, :] * 2.1 * side + nz * 5.5)) ** 0.5 - 0.62
        mod = 1 + 0.30 * ring * ringw + 0.18 * (nz - 0.5)
        w = wa[:, None] * u[None, :]
        h = np.where(v[None, :] > 0, tk[:, None] * np.abs(v[None, :]) ** 0.60 * mod, -0.0028)
        # the strip's footprint on the cloth, then its thickness above that
        flat = p0[:, None, :] + across[:, None, :] * w[..., None]
        base, _ = press(flat.reshape(-1, 3))
        base = base.reshape(n, m, 3)
        for _ in range(3):
            base[1:-1] = base[1:-1] * 0.5 + (base[:-2] + base[2:]) * 0.25
        N = np.ones((n, m, 1)) * n0[:, None, :]
        V3 = base + N * (h + lift[:, None])[..., None]
        col = np.zeros((n, m, 3))
        col[:] = self.tone * (1.50 if side < 0 else 1.34)
        col *= (1 + 1.1 * np.clip(mod - 1, -0.3, 0.1))[..., None]
        col = self._stain(col, V3)
        col *= 1 - 0.55 * smoothstep(0.55, 1.0, np.abs(u))[None, :, None]      # turning under, into shadow
        col *= (1 - 0.40 * np.exp(-((ph - math.pi / 2) / 0.09) ** 2))[None, :, None]       # the top seam
        col *= 1 - 0.28 * np.exp(-((K - 0.35) / 0.055) ** 2)[..., None]                    # worn at the elbow
        uv = np.stack([arc, w, 0 * arc], axis=-1)
        ob = geo.mesh_obj(b.name + '_jacket_sleeve', V3.reshape(-1, 3), geo.grid_faces(n, m, True),
                          color=col.reshape(-1, 3), mat=mats.canvas(), parent=b.root,
                          attrs={'cloth_uv': (uv.reshape(-1, 3), 'FLOAT_VECTOR')})
        group = 'sleeve1' if side > 0 else 'sleeve2'
        self._bind(ob, group)
        hw = self.hardware(group)
        for off in (-0.20, 0.20):
            j = int(np.argmin(np.abs(ph - (math.pi / 2 + off))))
            hw.stitches(V3[8:-8, j] + N[8:-8, j] * 0.0010, N[8:-8, j])
        # the closed leather cuff, with its own strap and buckle
        centre = p0 + n0 * (tk * 0.5 + lift)[:, None]
        T = norm(np.gradient(centre, axis=0))
        i0 = int(n * 0.885)
        cuff = V3[i0:] + N[i0:] * 0.0024
        cap = centre[-1] + T[-1] * 0.016
        steps = [cuff[-1] * (1 - t) + cap * t for t in (0.45, 0.80, 1.0)]
        grid = np.concatenate([cuff, np.stack(steps)], axis=0)
        shade = (0.75 + 0.55 * geo.noise(grid, 60.0, 55))[..., None] * LEATHER * 1.25
        hw.leather.add(grid.reshape(-1, 3), quads=geo.grid_faces(len(grid), m, True), color=shade.reshape(-1, 3))
        for row in (0, 5):
            ring_n = N[i0 + row]
            hw.stitches(np.vstack([cuff[row], cuff[row][:1]]) + np.vstack([ring_n, ring_n[:1]]) * 0.0008,
                        np.vstack([ring_n, ring_n[:1]]))
        ib = int(n * 0.935)
        band = V3[ib] + N[ib] * 0.0048
        hw.strap(band, N[ib], width=0.018, closed=True)
        j = int(np.argmin(np.abs(ph - math.pi / 2)))
        hw.buckle(band[j] + N[ib, j] * 0.002, band[(j + 1) % m] - band[j - 1], N[ib, j], width=0.018, length=0.024)
        nc = norm(n0 - T * np.sum(n0 * T, axis=1)[:, None])
        return dict(v=V3, centre=centre, end=centre[-1], T=T, N=nc, A=np.cross(nc, T))

    def _shade_under_sleeves(self):
        """Darken the body cloth under and beside each sleeve so the arms stand off it."""
        me = self.torso_ob.data
        co = geo.mesh_arrays(me)[0]
        tree = geo.kd(np.vstack([sl['centre'] for sl in self.sleeves]))
        d = np.array([tree.find(p)[2] for p in co])
        col = np.empty(len(co) * 4, np.float32)
        me.attributes['col'].data.foreach_get('color', col)
        col = col.reshape(-1, 4)
        col[:, :3] *= (1 - 0.40 * smoothstep(0.074, 0.040, d))[:, None]
        me.attributes['col'].data.foreach_set('color', col.ravel())

    # ------------------------------------------------------------ straps

    def _outer(self):
        """One surface of cloth and sleeves, for straps to lie on."""
        ns, nt = self.R.shape
        verts = [self.outer.reshape(-1, 3)]
        faces = [geo.grid_faces(ns, nt, True)]
        n = ns * nt
        for sl in self.sleeves:
            a, b = sl['v'].shape[:2]
            verts.append(sl['v'].reshape(-1, 3))
            faces.append(geo.grid_faces(a, b, True, base=n))
            n += a * b
        q = np.vstack(faces)
        tris = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        self.outer_bvh = geo.bvh(np.vstack(verts), tris)

    def lay(self, ctrl, count, lift=0.0016):
        """Strap path through (fraction, degrees) control points, resting on whatever is outermost."""
        if len(ctrl) == 2:
            t = np.linspace(0, 1, count)[:, None]
            c = np.array(ctrl[0], float) * (1 - t) + np.array(ctrl[1], float) * t
        else:
            c = catmull([(f * 100, th) for f, th in ctrl], count) / np.array([100, 1])
        p, n = self.surf(c[:, 0], np.radians(c[:, 1]))
        out = p.copy()
        for i in range(count):
            hit, _, _ = geo.ray(self.outer_bvh, p[i] + n[i] * 0.11, -n[i], 0.16)
            if hit is not None and np.dot(hit - p[i], n[i]) > 0:
                out[i] = hit
        height = np.sum((out - p) * n, axis=1)
        # a taut strap bridges hollows: widest value nearby, then smoothed (never below the cloth)
        r = max(2, count // 22)
        for op in (np.max, np.mean):
            pad = np.pad(height, r, mode='edge')
            height = op(np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1), axis=1)
        return p + n * (height + lift)[:, None], n

    def _tongue(self, hw, p, along, n, drop=0.075, width=0.027):
        t = norm(along)
        pts = [p, p + t * 0.020 + n * 0.010, p + t * 0.038 + n * 0.017 + V(0, 0, -0.018),
               p + t * 0.044 + n * 0.016 + V(0, 0, -drop * 0.62), p + t * 0.040 + n * 0.012 + V(0, 0, -drop)]
        path = catmull(pts, 30)
        hw.strap(path, np.tile(n, (30, 1)), width=width * 0.94, holes=3)

    def _straps(self):
        # the waist belt
        hw = self.hardware('waist')
        p, n = self.lay([(self.BELT, -180), (self.BELT, 179)], 240)
        hw.strap(p, n, width=0.036, closed=True)
        i = int(240 * (143 + 180) / 360)
        T = norm(p[i + 1] - p[i - 1])
        hw.buckle(p[i] + n[i] * 0.003, T, n[i], width=0.036, length=0.042)
        self._tongue(hw, p[i] + n[i] * 0.005 + T * 0.018, T, n[i], 0.075, 0.034)
        # over the shoulders: two straps down the back (nothing runs down the front across the crossed arms)
        hw = self.hardware('shoulders')
        for side in (1, -1):
            p, n = self.lay([(0.96, 24 * side), (0.78, 25 * side), (0.50, 23 * side), (self.BELT, 27 * side)],
                            110, 0.002)
            hw.strap(p, n, width=0.024)
            hw.rivet(p[-3] + n[-3] * 0.0048, n[-3], 0.0045)
            hw.buckle(p[12] + n[12] * 0.004, norm(p[13] - p[11]), n[12], width=0.024, length=0.030)
        # the back closes with a row of buckled tabs across the spine
        for k, frac in enumerate((0.32, 0.52, 0.72)):
            hw = self.hardware('tab%d' % k)
            p, n = self.lay([(frac, 34), (frac, 12), (frac, -12), (frac, -34)], 60, 0.0045)
            hw.strap(p, n, width=0.026)
            i = 20
            hw.buckle(p[i], norm(p[i + 1] - p[i - 1]), n[i], width=0.026, length=0.030)
            for e in (2, -3):
                hw.rivet(p[e] + n[e] * 0.0048, n[e], 0.0046)
        # the short keeper that holds the sleeves where they cross, buckled on top
        ends = [(float(self.frac_at(s, math.pi)), 180) for s in (CROSS - 0.062, CROSS + 0.062)]
        p, n = self.lay(ends, 60, 0.0035)
        hw = self.hardware('loop')
        hw.strap(p, n, width=0.027)
        hw.buckle(p[30] + n[30] * 0.004, norm(p[31] - p[29]), n[30], width=0.032, length=0.044)
        for i in (3, -4):
            hw.rivet(p[i] + n[i] * 0.0048, n[i], 0.0045)
        # each closed cuff is hauled round by its own strap and buckled behind the back
        e1, e2 = self.sleeves[1]['end'], self.sleeves[0]['end']
        ctrl = [(float(self.frac_at(s, math.radians(d))), d)
                for s, d in ((0.318, 72), (0.292, 40), (0.282, 0), (0.292, -40), (0.318, -72))]
        p, n = self.lay(ctrl, 110, 0.0030)
        hw = self.hardware('haul')
        for end, pt, i_ in ((e1, p[0], 0), (e2, p[-1], -1)):
            k = np.linspace(0, 1, 12)[:, None]
            seg = end + (pt - end) * k
            mid = norm(n[i_])
            seg = seg + mid * (0.010 * np.sin(math.pi * k))
            hw.strap(seg, np.tile(mid, (12, 1)), width=0.024)
        hw.strap(p, n, width=0.027)
        i = 55
        T = norm(p[i + 1] - p[i - 1])
        hw.buckle(p[i] + n[i] * 0.003, T, n[i], width=0.027, length=0.034)
        self._tongue(hw, p[i] + n[i] * 0.004 + T * 0.014, norm(T + V(0, 0.6, 0)), n[i], 0.09, 0.027)
        # the crotch strap: from under the belt, between the legs, so that it cannot be pulled off
        hw = self.hardware('crotch')
        front, fn = self.surf(np.array([self.BELT]), np.array([math.pi]))
        low, ln = self.at(float(self.hem_at(math.pi)) + 0.006, math.pi)
        under, un = self.bird.body_point(np.array([-0.125, -0.165, -0.205, -0.240]), -math.pi / 2, 0.012)
        ctrl = np.vstack([front + fn * 0.006, low + ln * 0.006, under])
        path = catmull(ctrl, 80)
        nrm = np.vstack([fn, ln, un])
        near = np.array([int(np.argmin(np.linalg.norm(ctrl - q, axis=1))) for q in path])
        hw.strap(path, norm(nrm[near]), width=0.030)
        hw.buckle(path[6] + nrm[near[6]] * 0.004, norm(path[8] - path[4]), norm(nrm[near[6]]), width=0.030,
                  length=0.036)

    # ------------------------------------------------------------ lettering

    def _print(self, text, size, name, place):
        """Lettering stencilled on the cloth. place(x, y) -> (metres along the axis, angle from the spine)."""
        v, t = geo.text_mesh(text, size, line=1.10, max_edge=0.004)
        s, theta = place(v[:, 0], v[:, 1])
        p, n = self.at(s, theta, 0.0018)
        wear = smoothstep(0.64, 0.82, geo.noise(p, 160.0, 57))[:, None]
        col = V(0.022, 0.012, 0.008) * (1 - wear) + self.tone * 0.75 * wear
        ob = geo.mesh_obj(self.bird.name + name, p, f3=t, color=col, mat=mats.vcol('ink', 0.75, 300.0, 0.0008),
                          parent=self.bird.root)
        self._bind(ob)

    def _stencil(self):
        # on the flank, read from the side
        self._print("ST. PELAGIA'S\nNo. %s" % self.number, 0.027, '_jacket_stencil',
                    lambda x, y: (0.165 - x, math.radians(76) - y / 0.16))


class OldJacket(Jacket):
    """The one the other patient has had on for a long while: greyer, soiled, another number."""
    tone, number, soil = V(0.330, 0.315, 0.250), '217', 1.5


# shape= for that patient: dingier white and a thin grey crest, so the two never read as twins
BOUND_SHAPE = dict(tint=(0.82, 0.81, 0.80), crest_col=(0.56, 0.55, 0.54), crest=0.90)


class DressingJacket(Jacket):
    """The same jacket, put on by degrees. dress(k), which Pelican.pose calls with its 'dress': 0 it is not
    there; to WRAPPED it is drawn round from the back, the sleeves hanging; to 0.55 the sleeves are pulled
    across and it tightens; then the straps buckle one by one (0.58, 0.9 are when the buckles ring)."""
    open_front = True
    WRAPPED = 0.26
    ON = dict(body=0.0, sleeve1=0.0, sleeve2=0.0, collar=0.40, shoulders=0.55, waist=0.58, crotch=0.62,
              tab0=0.66, tab1=0.74, loop=0.78, tab2=0.83, haul=0.90)      # the amount each part appears at

    def __init__(self, bird):
        super().__init__(bird)
        self._rest = [(part, group, part.rest.copy()) for part, group in self.groups]
        self._where, self._at = {}, None
        self._hang = [self._hanging_path(sl, side) for sl, side in zip(self.sleeves, (1, -1))]

    def dress(self, k):
        k = float(np.clip(k, 0.0, 1.0))
        if k == self._at:
            return
        self._at = k
        for i, (part, group, rest) in enumerate(self._rest):
            on = k >= 1.0 or k > self.ON[group]
            part.ob.hide_render = part.ob.hide_viewport = not on
            if not on:
                continue
            part.rest = rest if k >= 1.0 else self._loose(i, rest, group, k)
            part._groups, part.dirty = None, True
            if part.rigid is not None:
                part.write(part.rest)
                part.written = False

    def _hanging_path(self, sleeve, side):
        """Centre line and frames of a sleeve not yet pulled across: out from the shoulder and down."""
        b, start = self.bird, sleeve['centre'][0]
        steps = ((0, 0, 0), (0.04, 0.10, -0.03), (0.09, 0.15, -0.15), (0.13, 0.16, -0.30), (0.14, 0.15, -0.37))
        path = catmull([start + b.rb @ V(x, y * side, z) for x, y, z in steps], len(sleeve['centre']))
        T, N, _ = geo.frames(path, up=b.rb @ V(0, side, 0))
        return path, T, N, np.cross(N, T)

    def _loose(self, i, rest, group, k):
        """The rest shape of one part part-way on."""
        if group.startswith('sleeve'):
            n = int(group[-1]) - 1
            sl = self.sleeves[n]
            if i not in self._where:        # each vertex in the sleeve's own frame
                near = geo.nearest_index(geo.kd(sl['centre']), rest)
                d = rest - sl['centre'][near]
                self._where[i] = (near, [np.sum(d * sl[key][near], axis=1)[:, None] for key in 'ANT'])
            near, (a, b_, c) = self._where[i]
            path, T, N, A = self._hang[n]
            hang = path[near] + A[near] * a + N[near] * b_ + T[near] * c
            s = float(smoothstep(0.28, 0.55, k))
            front = self.bird.rb @ V(1, 0, 0)
            # swung out in front on the way over, hand most: the shoulder stays sewn on
            reach = smoothstep(0.05, 0.65, near / (len(sl['centre']) - 1))[:, None]
            return hang * (1 - s) + rest * s + front * (0.10 * math.sin(math.pi * s)) * reach
        if i not in self._where:            # round the body's axis: distance along, radius, angle from the spine
            near = geo.nearest_index(self.axis_kd, rest)
            d = rest - self.line[near]
            along = np.sum(d * self.line_T[near], axis=1)
            qn = np.sum(d * self.line_N[near], axis=1)
            qs = np.sum(d * self.line_S[near], axis=1)
            around = np.arctan2(qs, qn)
            if self._rest[i][0].ob == self.torso_ob:    # the open front's two edges lie together at rest: say which
                nc = self.R.shape[1] + 1    # is which, or the cloth between them is stretched across the gap
                column = np.arange(len(rest)) % nc
                around[column == 0], around[column == nc - 1] = -math.pi, math.pi
            self._where[i] = (near, along, np.hypot(qn, qs), around)
        near, along, r, th = self._where[i]
        wrap = 0.28 + 0.72 * float(smoothstep(0.0, self.WRAPPED, k))
        # slack stands off the body low down, much less at the neck end, which would gape like a bucket
        slack = 0.050 * (1.0 - 0.8 * smoothstep(0.45, 0.90, self.line_s[near] / self.L))
        r = r + slack * (1.0 - float(smoothstep(self.WRAPPED, 0.60, k)))
        th = th * wrap
        return (self.line[near] + self.line_T[near] * along[:, None] + self.line_N[near] * (r * np.cos(th))[:, None]
                + self.line_S[near] * (r * np.sin(th))[:, None])


class Inmate:
    """Our pelican in the cell, from walking in to buckled, as one bird: build it once and give it
    motion.inmate(t) states (motion.apply, or anything that calls place and pose). While the cloth is still
    coming round it, the bare bird shows, wings and all; from then on the jacketed one."""

    def __init__(self, name='inmate', seed=3, parent=None, lod=0):
        from .pelican import Pelican
        from .poses import LOITER, RESTRAINED

        self.root = geo.empty(name, parent)
        self.bare = Pelican(name + '_bare', pose=dict(LOITER), seed=seed, parent=self.root, lod=lod)
        self.bird = Pelican(name, pose=dict(RESTRAINED), garment=DressingJacket, beak_strap=True, seed=seed,
                            parent=self.root, lod=lod)
        worn = ('%s_jacket' % name, '%s_harness' % name)    # these look after their own visibility
        self._bare = list(self.bare.root.children_recursive)
        self._body = [o for o in self.bird.root.children_recursive if not o.name.startswith(worn)]
        self.p, self.hand_obs, self._last_M = self.bird.p, [], None

    def place(self, x, y, heading, z=0.0):
        self.root.location = (x, y, z)
        self.root.rotation_euler = (0.0, 0.0, math.radians(heading))

    def pose(self, **changes):
        self.bird._last_M = None        # any frame renders alone
        self.bird.pose(**changes)
        bare = self.bird.p['dress'] < DressingJacket.WRAPPED
        if bare:
            self.bare._last_M = None
            self.bare.pose(**changes)
        for ob in self._bare:
            ob.hide_render = ob.hide_viewport = not bare
        for ob in self._body:
            ob.hide_render = ob.hide_viewport = bare


def beak_harness(bird, strap_u):
    """Muzzle: two bands round the bill, and cheek straps that meet behind the head. It goes on in that
    order as the pose's muzzle runs 0 to 1: the band near the tip, the one at the base, then the rest."""
    parts = [Hardware(bird.seed + 60 + i) for i in range(3)]      # tip band, base band, keeper and cheek straps
    R = bird.bill_R
    side, up = R[:, 1], R[:, 2]
    rings = []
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
    hw.strap(np.array(pts), np.array(nrm), width=0.010, thick=0.0028)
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
    for hw, name, at in zip(parts, ('tip', 'base', 'cheek'), (0.05, 0.30, 0.65)):
        for ob in hw.emit('%s_harness_%s' % (bird.name, name), bird.root):
            bird.bind_part(ob, 'head')
            bird.muzzle_obs.append((ob, at))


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
