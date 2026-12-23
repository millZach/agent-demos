"""The two attendants of St. Pelagia's: big, stooped, soaked-black pelicans in oilskin capes to the ground.

The cape is real cloth: a pattern cut round the bird, hung by the cloth solver (drape.py) and kept in cache/. From
behind, which is how the film mostly has them, it is a black wet wall with ST PELAGIA'S STAFF stencilled across it.
In front it hangs open on a canvas apron that has seen years of the work. A peaked cap is pulled down to the eyes.
  'a'  the heavy one: low head, keys at the waist.
  'b'  the tall one: neck held high, round smoked spectacles.

    o = Orderly('a')
    o.apply(motion.party(t)['orderly_a'])      # places, poses, sends out the wings of state['grips'], moves the cloth

The cloth is solved beforehand over the bird's whole walk (sew.py, capes.py) and read back by the state's time. Without
that cache it keeps the one shape it was hung in (hang.py). Solve it again after changing a pattern or the walk:
    sew_capes.py        about four minutes
"""

from assets.hide import hide as _hide
import math
import os

import bpy
import numpy as np

from . import capes, drape, mats, motion
from . import quick as geo
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import Hardware
from .pelican import EYE_L, EYE_R, STAND, Pelican, body_matrix, wing_blade

# wet black plumage; the white bird they bring in has all the light
GUARD = dict(tint=(0.030, 0.027, 0.027), crest_col=(0.022, 0.020, 0.020), crest=0.6, slick=True,
             flesh=(0.60, 0.42, 0.42), horn=(0.24, 0.20, 0.21))

SPECS = dict(
    a=dict(seed=71, scale=motion.ORDERLY['orderly_a'], cap='porter', hem=0.075,
           carriage=dict(head=(0.300, 0.0, 0.930), neck1=(0.318, 0.0, 0.660), neck2=(0.165, 0.0, 0.830), head_pitch=0.74)),
    b=dict(seed=83, scale=motion.ORDERLY['orderly_b'], cap='tall', hem=0.070,
           carriage=dict(head=(0.225, 0.0, 1.070), neck1=(0.292, 0.0, 0.715), neck2=(0.112, 0.0, 0.905), head_pitch=0.60)),
)
AXIS_X = -0.045                                     # the upright line the cape is cut round
REACH = 2.74                                        # how far round it goes each way from the back, radians
STAND_UP = 8                                        # rows of turned-up collar above the neckline
ROWS, COLS = 86, 140
SLIT_AT, SLIT = 1.72, (0.085, -0.165)               # the arm slits: how far round from the back, and from/to in body heights
APRON_ROWS, APRON_COLS = 84, 60


def _faces(rows, cols):
    return geo.grid_faces(rows, cols)


class Garb:
    """What Pelican calls a garment: hides the plumage under it, and carries the cape and the apron."""

    open_front = False

    def __init__(self, bird, spec):
        self.bird, self.spec = bird, spec
        self.key = 'cape_%s' % spec['cap']
        self.solid = self._solid()
        self.cape, self.apron = self._cape_pattern(), self._apron_pattern()
        self.obs = {}
        self._dress()

    def covered(self, pts, margin=0.0, reach=0.03):
        b = self.bird
        region, t, idx, bl, hl = b.classify(pts)
        under_cape = (region == 2) & (bl[:, 0] < 0.205 - margin)
        under_collar = (region == 1) & (t < 0.05 - margin)
        cap = (hl[:, 2] > 0.024) & (hl[:, 2] < 0.11) & ((hl[:, 0] / 0.054) ** 2 + (hl[:, 1] / 0.049) ** 2 < 1.0)
        return under_cape | under_collar | cap

    # ------------------------------------------------------------ patterns

    def _solid(self):
        """What the cloth lies on: the body with its folded wings, tail and thighs, and the legs. Bind space."""
        b = self.bird
        B = Builder()
        keep = np.linalg.norm(b.skin_v - b.c, axis=1) < 0.36
        q = b.skin_tris[keep[b.skin_tris].all(axis=1)]
        used = np.unique(q)
        lut = np.zeros(len(b.skin_v), int)
        lut[used] = np.arange(len(used))
        for s in (1, -1):
            v, f = geo.ellipsoid((0, 0, 0), (0.215, 0.066, 0.115), nu=18, nv=26)
            B.add(b.from_body(v + V(-0.050, 0.118 * s, 0.022)), f)
            v, f = geo.ellipsoid((0, 0, 0), (0.070, 0.050, 0.060), nu=12, nv=18)            # the wrist of the wing
            B.add(b.from_body(v + V(0.128, 0.128 * s, 0.040)), f)
        v, f = geo.ellipsoid((0, 0, 0), (0.150, 0.085, 0.040), nu=12, nv=18)
        B.add(b.from_body(v + V(-0.330, 0, -0.020)), f)
        w, t2, bt, z = geo.profile(b.body_table, np.linspace(-0.33, 0.28, 40))
        cen = b.from_body(np.stack([np.linspace(-0.33, 0.28, 40), 0 * w, z], axis=1))
        v, q4, tr, _, _ = geo.loft(cen, np.tile(b.rb @ V(0, 0, 1), (40, 1)), np.tile(b.rb @ V(0, 1, 0), (40, 1)),
                                   w + 0.016, t2 + 0.016, bt + 0.010, 40)
        B.add(v, q4, tr)
        v, _, tris = geo.voxel_union(B, voxel=0.0125, smooth_iters=4)
        return v, tris

    def legs(self):
        """Capsules for thigh, shank and foot of each leg: (bone, verts, faces) in bind space."""
        from .pelican import leg_points
        out = []
        for i, side in enumerate('LR'):
            hip, knee, ankle, foot, rf = leg_points(self.bird.p, i)
            for bone, a, z, r in (('thigh', hip, knee, 0.058), ('shank', knee, ankle, 0.044), ('tarsus', ankle, foot, 0.034)):
                path = np.linspace(a, z, 6)
                v, q, t = geo.tube(path, np.full(6, r), 12)
                out.append((bone + side, v, np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]], t])))
        return out

    def _cape_pattern(self):
        b = self.bird
        pts = self.solid[0]
        th = np.linspace(-REACH, REACH, COLS)                       # 0 = the back
        out = np.stack([-np.cos(th), -np.sin(th), 0 * th], axis=1)
        # the neckline, round the root of the neck and tipped with it
        k = int(np.argmin(np.abs(b.curve_t - 0.075) + (b.curve_t <= 0)))
        c0, T0 = b.curve[k], norm(b.curve_T[k] * V(1, 0, 1) + V(0, 0, 0.55))
        N = norm(V(-1, 0, 0) - T0 * np.dot(V(-1, 0, 0), T0))
        S = np.cross(T0, N)
        S = S if S[1] < 0 else -S
        tree = b.skin_bvh
        way = N * np.cos(th)[:, None] + S * np.sin(th)[:, None]
        rad = np.array([(lambda d: 0.095 if d is None else d)(geo.ray(tree, c0, w, 0.2)[2]) for w in way])
        for _ in range(12):
            rad[1:-1] = (rad[:-2] + 2 * rad[1:-1] + rad[2:]) / 4
        rad = np.minimum(rad, 0.118) + 0.020
        neck = c0 + way * rad[:, None]
        # it trails on the ground behind and clears the toes in front, and was never cut quite even
        hem = np.interp(np.abs(th), [0.0, 0.9, 1.9, REACH], [-0.012, 0.006, 0.040, self.spec['hem'] - 0.012])
        hem = hem + 0.006 * np.sin(th * 3.7 + self.spec['seed']) + 0.004 * np.sin(th * 11.0 + 2.0)
        A = V(AXIS_X, 0, 0)
        rows = ROWS - STAND_UP
        P = np.zeros((ROWS, COLS, 3))
        for j in range(COLS):
            r = (pts - A) @ out[j]
            side = np.abs((pts - A) @ np.array((-out[j][1], out[j][0], 0.0)))
            near = (side < 0.075) & (r > 0)
            far = float(np.max((pts - A) @ out[j]))
            start = neck[j]
            r0 = float((start - A) @ out[j])
            end = (far + 0.165 + 0.012 * math.sin(th[j] * 9.0) + 0.010 * math.sin(th[j] * 14.0 + 1.0), hem[j])
            # the tightest line over everything from the neckline to the hem
            hull = [(r0, start[2])]
            cand = sorted([(float(x) + 0.020, float(z) + 0.026) for x, z in zip(r[near], pts[near, 2])] + [end])
            cand = [q for q in cand if q[0] > r0 + 1e-3]
            for q in cand:
                while len(hull) > 1:
                    (x1, z1), (x2, z2) = hull[-2], hull[-1]
                    if (x2 - x1) * (q[1] - z1) - (z2 - z1) * (q[0] - x1) >= 0:
                        hull.pop()
                    else:
                        break
                hull.append(q)
            hull = [q for q in hull if q[0] <= end[0] + 1e-6]
            line = np.array(hull)
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
            u = np.linspace(0, s[-1], rows)
            x, z = np.interp(u, s, line[:, 0]), np.interp(u, s, line[:, 1])
            drift = (start - A) - out[j] * r0 - V(0, 0, start[2])                   # the neckline is not on the ray
            fade = np.clip(1 - u / 0.12, 0, 1) ** 2
            P[STAND_UP:, j] = A + out[j] * x[:, None] + V(0, 0, 1) * z[:, None] + drift * fade[:, None]
        for _ in range(6):                                          # even it out across the panels
            P[STAND_UP + 1:, 1:-1] = (P[STAND_UP + 1:, :-2] + 2 * P[STAND_UP + 1:, 1:-1] + P[STAND_UP + 1:, 2:]) / 4
        # the collar, turned up and standing away from the neck, longest behind the head
        up = np.linspace(1, 0, STAND_UP + 1)[:-1]
        tall = 0.105 - 0.030 * smoothstep(1.2, REACH, np.abs(th))
        k1 = int(np.argmin(np.abs(b.curve_t - 0.27)))
        lean = norm(b.curve[k1] - c0)
        for i, h in enumerate(up):
            flare = 0.012 + 0.034 * h ** 1.5 + 0.010 * h * np.sin(th * 5.0 + 0.7)
            P[i] = neck + lean * (h * tall)[:, None] + way * flare[:, None]
        pin = np.zeros((ROWS, COLS))
        pin[:STAND_UP + 1] = 1.0
        pin[STAND_UP + 1] = 0.55
        # metres of cloth: across from the middle of the back (as wide as it is where the letters go), and down
        down = np.concatenate([-(up * 0.10), np.linspace(0, 1, rows) * geo.arclen(P[STAND_UP:, COLS // 2])[-1]])
        row = STAND_UP + int(rows * 0.50)
        across = geo.arclen(P[row])
        across = across - across[COLS // 2]
        uv = np.stack([np.tile(across, (ROWS, 1)), np.tile(down[:, None], (1, COLS)), np.zeros((ROWS, COLS))], axis=-1)
        edge = np.minimum(np.abs(np.tile(np.minimum(across - across[0], across[-1] - across), (ROWS, 1))),
                          np.minimum(down[-1] - uv[..., 1], uv[..., 1] - down[0]))
        quads = _faces(ROWS, COLS)
        extra, back = [], np.arange(ROWS * COLS)                    # where the slits are cut the column is there twice
        z = b.to_body(P.reshape(-1, 3)).reshape(ROWS, COLS, 3)[..., 2]
        column = (quads % COLS).min(axis=1)
        for at in (-SLIT_AT, SLIT_AT):
            j = int(np.argmin(np.abs(th - at)))
            cut = np.where((z[:, j] < SLIT[0]) & (z[:, j] > SLIT[1]) & (np.arange(ROWS) > STAND_UP + 3))[0]
            lut = np.arange(ROWS * COLS)
            lut[cut * COLS + j] = ROWS * COLS + len(extra) + np.arange(len(cut))
            right = column == j
            quads[right] = lut[quads[right]]
            extra += (cut * COLS + j).tolist()
            line = geo.arclen(P[:, j])
            away = np.hypot(uv[..., 0] - uv[int(cut.mean()), j, 0],
                            np.maximum(0, np.maximum(line[cut[0]] - line, line - line[cut[-1]]))[:, None])
            edge = np.minimum(edge, away)
        back = np.r_[back, np.array(extra, int)]
        take = lambda a: a.reshape(ROWS * COLS, -1)[back]
        return dict(v=take(P), quads=quads, pin=take(pin).ravel(), uv=take(uv), edge=take(edge).ravel(), back=back)

    def _apron_pattern(self):
        """Bib and skirt in one: hung round the neck, tied at the waist, down to the feet."""
        pts = self.solid[0]
        nr, nc = APRON_ROWS, APRON_COLS
        wide = 0.205
        y = np.linspace(-1, 1, nc)
        top, low = 0.560, self.spec['hem'] + 0.035
        z = np.linspace(top, low, nr)
        half = np.interp(z, [low, 0.33, 0.45, top], [wide * 1.12, wide, 0.155, 0.085])
        P = np.zeros((nr, nc, 3))
        for i in range(nr):
            band = np.abs(pts[:, 2] - z[i]) < 0.03
            for j in range(nc):
                at = y[j] * half[i]
                near = band & (np.abs(pts[:, 1] - at) < 0.03)
                x = pts[near, 0].max() if near.any() else -9.0
                P[i, j] = (x, at, z[i])
        # below the breast it falls straight; never let it cut back under the belly
        front = np.maximum.accumulate(P[..., 0], axis=0)
        P[..., 0] = np.maximum(P[..., 0], front - 0.0) + 0.016
        for _ in range(10):
            P[1:-1, :, 0] = (P[:-2, :, 0] + 2 * P[1:-1, :, 0] + P[2:, :, 0]) / 4
            P[:, 1:-1, 0] = (P[:, :-2, 0] + 2 * P[:, 1:-1, 0] + P[:, 2:, 0]) / 4
        P[..., 0] += 0.004 * np.sin(P[..., 1] * 70.0) * smoothstep(0.40, 0.2, P[..., 2])
        # the bottom has dragged and torn: it hangs lower on one side, scalloped, with the corners gone
        sag = -0.016 * y * math.copysign(1.0, self.spec['seed'] - 77) + 0.010 * np.sin(y * 5.3 + self.spec['seed'])
        sag = sag + 0.007 * np.sin(y * 17.0 + 1.0) + 0.0045 * np.sin(y * 41.0) - 0.030 * smoothstep(0.80, 1.0, np.abs(y)) ** 2
        for x, deep in ((0.35, 0.028), (-0.62, 0.040), (0.78, 0.022)):                          # tears
            sag = sag - deep * np.exp(-((y - x) / 0.030) ** 2)
        P[..., 2] -= sag * smoothstep(0.30, low, z)[:, None]
        pin = np.zeros((nr, nc))
        pin[0] = 1.0
        waist = int(np.argmin(np.abs(z - 0.385)))
        pin[waist - 1:waist + 2, :3] = 1.0
        pin[waist - 1:waist + 2, -3:] = 1.0
        uv = np.stack([P[..., 1], top - P[..., 2], 0 * P[..., 2]], axis=-1)
        edge = np.minimum(half[:, None] - np.abs(P[..., 1]), np.minimum(top - P[..., 2], P[..., 2] - low))
        return dict(v=P.reshape(-1, 3), quads=_faces(nr, nc), pin=pin.ravel(), uv=uv.reshape(-1, 3), edge=edge.ravel())

    # ------------------------------------------------------------ hanging it

    def hang(self, frames=52):
        """Drop the cape and the apron on the standing bird and keep how they came to rest."""
        solids = [dict(v=self.solid[0], faces=self.solid[1], gap=0.006)]
        solids += [dict(v=v, faces=f, gap=0.005) for _, v, f in self.legs()]
        cape = dict(self.cape, mass=0.34, bending=1.6, tension=26.0, shear=8.0)
        apron = dict(self.apron, mass=0.25, bending=0.9, self=False)
        got = drape.simulate([cape, apron], solids, frames, fps=24, quality=7)
        os.makedirs(drape.CACHE, exist_ok=True)
        np.savez_compressed(drape.path(self.key), cape=got[0][-1], apron=got[1][-1])
        return got

    def _dress(self):
        kept = drape.path(self.key)
        if os.path.exists(kept):
            with np.load(kept) as z:
                hung = {k: z[k].astype(float) for k in ('cape', 'apron')}
            if len(hung['cape']) == ROWS * COLS:                    # hung whole, before the slits were cut
                hung['cape'] = hung['cape'][self.cape['back']]
            if any(len(hung[k]) != len(getattr(self, k)['v']) for k in hung):
                hung = None
        else:
            hung = None
        self.hung = hung
        self.moving = capes.Moving(self.key)
        if hung is None:
            print('built NOTE: %s has not been hung (hang.py); the pattern is shown as cut' % self.key, flush=True)
        for name, mat in (('cape', mats.oilskin(stencil('st-pelagias'))), ('apron', mats.foul_canvas())):
            pat = getattr(self, name)
            v = pat['v'] if hung is None else drape.relax(hung[name], pat['quads'], 1)
            ob = geo.mesh_obj(self.bird.name + '_' + name, v, pat['quads'], color=np.ones((len(v), 3)), mat=mat,
                              parent=self.bird.root, attrs={'cloth_uv': (pat['uv'], 'FLOAT_VECTOR'), 'edge': (pat['edge'], 'FLOAT')})
            m = ob.modifiers.new('fine', 'SUBSURF')
            m.levels, m.render_levels = 0, 1
            m = ob.modifiers.new('thick', 'SOLIDIFY')
            m.thickness, m.offset = 0.0028, 0.0
            self.bird.bind_part(ob, 'body')
            self.obs[name] = ob
        self._ties()

    def _ties(self):
        """A tarnished chain across the throat, the apron's belt, and on the heavy one a ring of keys."""
        b, hw = self.bird, Hardware(self.bird.seed + 44)
        cape = self.obs['cape']
        v = np.empty(len(cape.data.vertices) * 3, np.float32)
        cape.data.vertices.foreach_get('co', v)
        P = v.reshape(-1, 3)[:ROWS * COLS].reshape(ROWS, COLS, 3).astype(float)
        a, z = P[STAND_UP + 3, 3], P[STAND_UP + 3, -4]
        links = 11
        line = catmull([a, (a + z) / 2 + V(0.030, 0, -0.030), z], 60)
        s = geo.arclen(line)
        for k in range(links):
            c = [np.interp((k + 0.5) / links * s[-1], s, line[:, i]) for i in range(3)]
            t = norm(np.array([np.interp((k + 1.0) / links * s[-1], s, line[:, i]) for i in range(3)]) - np.array(c))
            side = norm(np.cross(t, V(1, 0, 0.3) if k % 2 else V(0, 0.4, 1)))
            q = np.linspace(0, geo.TAU, 18, endpoint=False)
            ring = np.array(c) + t * (0.0098 * np.cos(q))[:, None] + side * (0.0055 * np.sin(q))[:, None]
            hw.wire(ring, 0.0016, closed=True)
        for p in (a, z):
            hw.rivet(p + V(0.003, 0, 0.0), V(1, 0, 0.2), 0.0085)
        w = self.obs['apron']
        v = np.empty(len(w.data.vertices) * 3, np.float32)
        w.data.vertices.foreach_get('co', v)
        Q = v.reshape(APRON_ROWS, APRON_COLS, 3).astype(float)
        i = int(np.argmin(np.abs(np.linspace(0.560, self.spec['hem'] + 0.035, APRON_ROWS) - 0.385)))
        belt = Q[i]
        n = norm(np.gradient(belt, axis=0) @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 0]], float).T)
        n = np.where(n[:, :1] < 0, -n, n)
        hw.strap(belt + n * 0.004, n, width=0.030, thick=0.0042, color=V(0.020, 0.012, 0.008))
        hw.buckle(belt[27] + n[27] * 0.0055, norm(belt[29] - belt[25]), n[27], width=0.032, length=0.036)
        if self.spec['cap'] == 'porter':
            keys(hw, belt[14] + n[14] * 0.012, n[14])
        for ob in hw.emit(b.name + '_garb', b.root):
            b.bind_part(ob, 'body')

    def move(self, t):
        """Put the cloth where it was at film time t."""
        got = self.moving.at(t) if t is not None else None
        for name, v in (got or {}).items():
            geo.set_verts(self.obs[name], v)

    # ------------------------------------------------------------ where a wing comes out

    def holds(self, side):
        """Bind-space points a wing is carried from, all just inside the slit: its front edge at the top, its rear edge at
        the bottom, and where the hand lies when it is not wanted."""
        return self.bird.from_body(slit_points(side))


def slit_points(side):
    return np.array([(0.000, 0.135 * side, 0.052), (-0.014, 0.142 * side, -0.112), (-0.085, 0.150 * side, -0.085)])


def keys(hw, at, normal):
    """A ring of long iron keys."""
    n = norm(np.asarray(normal, float))
    down = norm(V(0, 0, -1) - n * np.dot(n, V(0, 0, -1)))
    side = np.cross(n, down)
    a = np.linspace(0, geo.TAU, 32, endpoint=False)
    centre = at + down * 0.034
    hw.wire(centre + side * (0.026 * np.cos(a))[:, None] + down * (0.026 * np.sin(a))[:, None], 0.0021, closed=True)
    for k, (off, length, lean) in enumerate(((-0.017, 0.070, -0.35), (-0.007, 0.086, -0.12), (0.004, 0.076, 0.06),
                                            (0.014, 0.092, 0.22), (0.021, 0.062, 0.42))):
        d = norm(down + side * lean * 0.6)
        x = norm(np.cross(n, d))
        top = centre + down * 0.024 + side * off + n * (0.0025 * (k % 3))
        bow = top + d * 0.010
        q = np.linspace(0, geo.TAU, 20, endpoint=False)
        hw.wire(bow + x * (0.0075 * np.cos(q))[:, None] + d * (0.0095 * np.sin(q))[:, None], 0.0016, closed=True)
        end = bow + d * length
        hw.wire(np.array([bow + d * 0.009, end]), 0.0021)
        for h, w in ((0.002, 0.013), (0.009, 0.010), (0.015, 0.012)):
            hw.wire(np.array([end - d * h, end - d * h + x * w]), 0.0021)


_stencils = {}


def stencil(name):
    """The letters as an image made here: 1 where the paint went, painted over the cloth by the material."""
    if name in _stencils:
        return _stencils[name]
    W, H, scale = 1536, 768, 2560.0                 # pixels, pixels per metre
    im = np.zeros((H, W), np.float32)
    lines = (("ST PELAGIA'S", 0.066, 0.052), ('STAFF', 0.118, -0.058)) if name == 'st-pelagias' else ((name, 0.135, 0.0),)
    for text, size, y in lines:
        v, t = geo.text_mesh(text, size, max_edge=0.05)
        v = np.stack([v[:, 0] * scale + W / 2, (v[:, 1] + y) * scale + H / 2], axis=1)
        for a, b, c in v[t]:
            lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
            hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, (W, H))
            if (hi <= lo).any():
                continue
            X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
            e = lambda p, q: (q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])
            u, w, z = e(a, b), e(b, c), e(c, a)
            inside = ((u >= 0) & (w >= 0) & (z >= 0)) | ((u <= 0) & (w <= 0) & (z <= 0))
            im[lo[1]:hi[1], lo[0]:hi[0]] = np.maximum(im[lo[1]:hi[1], lo[0]:hi[0]], inside)
    # the bridges of a cut stencil
    x = np.arange(W)[None, :] / scale
    img = bpy.data.images.new(name, W, H, float_buffer=False, is_data=True)
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = im[..., None]
    img.pixels.foreach_set(px.ravel())
    img.pack()
    _stencils[name] = img
    return img


def arm_lines(side, holds, target, rb, work=False, k=1.0):
    """The bones of a wing sent out through the slit, posed bird space. holds: slit_points carried by the body; target: the
    top of the other bird's wing; k: how far out it is, 0 folded inside the cape, 1 there. Bent at the elbow with `work`.
    Gives dict(lead, low, face, point, length, spread, end), and is what the cloth is solved round (capes.py)."""
    top, rear, home = holds
    outward, back, up = rb @ V(0, side, 0), rb @ V(-1, 0, 0), V(0, 0, 1)
    if work:
        point = norm(norm(target - top) - up * 0.45 - outward * 0.15)
        W = target - point * 0.085
        E = (top + W) / 2 + outward * 0.095 - up * 0.050
        U = W - point * 0.050 - up * 0.075
        L = (rear + U) / 2 + outward * 0.040 - up * 0.030
        length, spread = 0.115, 0.018
    else:
        point = norm(outward * 0.70 + back * 0.68 - up * 0.16)          # the way the fingers lie
        W = target - point * 0.050 + up * 0.034
        E = (top + W) / 2 + up * 0.045 + outward * 0.010
        U = W + back * 0.085 - up * 0.050
        L = (rear + U) / 2 + outward * 0.020 - up * 0.020
        length, spread = 0.190, 0.032
    # folded: the hand against the flank inside the cape, everything short
    fold = norm(back * 0.80 - up * 0.60)
    W0, E0 = home + up * 0.030, (top + home) / 2 + up * 0.030 + outward * 0.010
    U0, L0 = home - up * 0.045, (rear + home) / 2 - up * 0.020
    # out first, sideways through the slit, and then along to what it wants
    a, b = smoothstep(0.0, 0.75, k), smoothstep(0.10, 1.0, k)
    out = outward * (0.10 * math.sin(math.pi * min(max(k, 0.0), 1.0)))
    W, E, U, L = (p0 + (p1 - p0) * b + out for p0, p1 in ((W0, W), (E0, E), (U0, U), (L0, L)))
    point = norm(fold * (1 - b) + point * b + outward * 0.8 * a * (1 - b))
    return dict(lead=[top, E, W], low=[rear, L, U, W + (back * 0.012 - up * 0.026 if not work else -point * 0.008 - up * 0.030)],
                face=up * 0.55 + outward * 0.80, point=point, length=length * (0.45 + 0.55 * b), spread=spread * (0.4 + 0.6 * b),
                end=W + point * length * (0.45 + 0.55 * b))


class Arm:
    """A wing sent out from under the cape: soaked black, its long primaries laid on whatever it takes hold of."""

    def __init__(self, bird, side, seed):
        self.bird, self.side, self.seed = bird, side, seed

    def geometry(self, holds, target, rb, work=False, k=1.0):
        """The feathers over arm_lines; as many points whatever it is doing."""
        up = V(0, 0, 1)
        q = arm_lines(self.side, holds, target, rb, work, k)
        lead, low, point, length, spread = q['lead'], q['low'], q['point'], q['length'], q['spread']
        B = Builder()
        tint = np.array(self.bird.shape['tint'])
        wing_blade(B, lead, low, q['face'], np.random.default_rng(self.seed + 11), self.bird.lod, tint, turn=self.side if work else -self.side)
        rng = np.random.default_rng(self.seed + 5)
        A = catmull(lead, 48)
        end, along = A[-1], norm(A[-1] - A[-3])
        nail = norm(up - point * np.dot(up, point))
        across = norm(rb @ V(1, 0, 0) - point * np.dot(rb @ V(1, 0, 0), point))
        j = np.linspace(-1, 1, 7)
        fs = FeatherSet()
        fs.add(end - along * 0.012 + across * (j * spread)[:, None] + nail * (0.008 - 0.008 * j * j)[:, None],
               norm(point + across * (j * 0.30)[:, None] + nail * 0.10), nail,
               length - 0.15 * length * j * j + rng.normal(0, 0.006, 7), 0.036 if not work else 0.028,
               V(0.013, 0.011, 0.010) * (1 + rng.normal(0, 0.1, 7))[:, None], curl=-0.30, tip=0.7)
        realise(fs, 'flight', 22, np.random.default_rng(self.seed + 6), B)
        j = np.linspace(-1, 1, 12)
        fs = FeatherSet()
        fs.add(end - along * 0.020 + across * (j * 0.032)[:, None] + nail * 0.012,
               norm(point + across * (j * 0.20)[:, None] + nail * 0.12), nail, 0.062, 0.022, V(0.84, 0.82, 0.77) * tint,
               curl=-0.12, tip=0.9)
        realise(fs, 'blade', 12, np.random.default_rng(self.seed + 7), B)
        return B


class Orderly:
    def __init__(self, kind='a', name=None, lod=0, parent=None, pose=None):
        spec = SPECS[kind]
        self.spec, self.kind = spec, kind
        p = dict(STAND, **spec['carriage'])
        p.update(pose or {})
        self.bird = bird = Pelican(name or 'orderly_' + kind, pose=p, seed=spec['seed'], scruff=0.8, lod=lod,
                                   parent=parent, garment=lambda b: Garb(b, spec), shape=GUARD)
        self.garb = bird.jacket
        self.root = bird.root
        self.root.scale = (spec['scale'],) * 3
        self._cap()
        self._dull_eyes()
        if kind == 'b':
            self._spectacles()
        self.arms = {side: Arm(bird, side, spec['seed'] + 100 + side) for side in (1, -1)}
        self.reaching = {}
        self.bird.pose()
        for side in (1, -1):            # the pattern on a sent-out wing lies as it did in its first shape: always this one
            self.reach(side, V(0.5, side * 0.35, 0.6))
            self.reach(side, None)

    # ------------------------------------------------------------ arms

    def reach(self, side, target, work=False, k=1.0):
        """Send a wing to `target` (bird space, on top of the other bird's wing) to take hold from above, or take it back
        under the cape with None. `work`: bent, to buckle or to pull a door, not to hold. k: how far out, 0..1."""
        have = self.reaching.get(side)
        if target is None:
            if have:
                _hide(have, True)
            return
        b = self.bird
        B = self.arms[side].geometry(b.moved(self.garb.holds(side), 'body'), V(*target), body_matrix(b.p), work, k)
        if have is None:
            have = self.reaching[side] = B.object('%s_reach%s' % (b.name, 'L' if side > 0 else 'R'), mats.slick(), b.root)
        else:
            geo.set_verts(have, B.arrays()[0])
        _hide(have, False)

    # ------------------------------------------------------------ cap and glasses

    def _head_object(self, name, v_local, quads, color, mat, tris=None, uv=None):
        b = self.bird
        v = b.from_head(v_local)
        ob = geo.mesh_obj(b.name + name, v, quads, tris, color=color, mat=mat, parent=b.root,
                          attrs={'cloth_uv': (v_local if uv is None else uv, 'FLOAT_VECTOR')})
        b.bind_part(ob, 'head')
        return ob

    def _cap(self):
        """An attendant's peaked cap, old and rained on: the crown has slumped to one side, the band is greasy, and
        the cracked peak comes down over the eyes."""
        seed = self.spec['seed']
        tall = 1.0 if self.spec['cap'] == 'porter' else 1.16
        lean = 1.0 if self.spec['cap'] == 'porter' else -1.0
        centre, R = V(-0.007, 0.0, 0.0285), motion.rot_y(-0.040)
        n, a = 160, np.linspace(0, geo.TAU, 160, endpoint=False)
        prof = np.array([(z * tall, r) for z, r in ((-0.0015, 0.0460), (0.000, 0.0478), (0.010, 0.0480), (0.0195, 0.0474),
                                                    (0.0225, 0.0500), (0.0290, 0.0635), (0.0360, 0.0725), (0.0420, 0.0745),
                                                    (0.0475, 0.0700), (0.0500, 0.0560), (0.0490, 0.0360), (0.0475, 0.0160), (0.0470, 0.0005))])
        s = geo.arclen(np.column_stack([prof, 0 * prof[:, 0]]))
        u = np.linspace(0, s[-1], 64)
        zz, rr = np.interp(u, s, prof[:, 0]), np.interp(u, s, prof[:, 1])
        for _ in range(3):
            zz[1:-1], rr[1:-1] = (zz[:-2] + 2 * zz[1:-1] + zz[2:]) / 4, (rr[:-2] + 2 * rr[1:-1] + rr[2:]) / 4
        up = smoothstep(0.021 * tall, 0.040 * tall, zz)[:, None]
        X = rr[:, None] * np.cos(a) * 1.02
        Y = rr[:, None] * np.sin(a) * 0.97
        Z = zz[:, None] * np.ones((1, n))
        # soaked felt sinks where nothing holds it
        soft = np.stack([X, Y, Z], axis=-1)
        dent = geo.fbm(soft, 24.0, 3, seed) - 0.5
        Z = Z - up * (0.018 * smoothstep(-0.02, 0.07, Y * lean) + 0.007 * smoothstep(0.0, -0.07, X)) + up * dent * 0.018
        ripple = np.sin(a * 13.0 + 5.0 * dent) * np.exp(-((zz - 0.028 * tall) / 0.007) ** 2)[:, None]
        X = X + np.cos(a) * ripple * 0.0016 + up * dent * 0.010
        Y = Y + np.sin(a) * ripple * 0.0016 + up * lean * 0.004
        v = np.stack([X, Y, Z], axis=-1)
        col = np.tile(V(0.0125, 0.0125, 0.0145), (64, n, 1)) * (0.7 + 0.6 * geo.fbm(v, 60.0, 3, seed))[..., None]
        band = (zz > -0.01) & (zz < 0.020 * tall)
        col[band] = col[band] * 0.45
        uv = np.stack([u[:, None] * np.ones((1, n)), a[None, :] * 0.06 * np.ones((64, 1)), 0 * Z], axis=-1)
        self._head_object('_cap', v.reshape(-1, 3) @ R.T + centre, geo.grid_faces(64, n, True), col.reshape(-1, 3), mats.serge(),
                          uv=uv.reshape(-1, 3))
        hw = Hardware(seed + 9)
        nu, nv = 26, 90
        ang = np.linspace(-1.22, 1.22, nv)
        k = np.linspace(0, 1, nu)[:, None]
        base = np.stack([0.0482 * np.cos(ang), 0.0466 * np.sin(ang), 0.0050 + 0 * ang], axis=1)
        tip = base + np.stack([0.044 * np.cos(ang) ** 1.3 + 0.004, 0.012 * np.sin(ang), -0.0120 - 0.0045 * np.sin(ang) ** 2], axis=1)
        P = base[None] * (1 - k[..., None]) + tip[None] * k[..., None]
        P[..., 2] += 0.0060 * np.sin(math.pi * k[:, 0])[:, None] + (geo.fbm(P, 55.0, 3, seed + 3) - 0.5) * 0.0035
        P = P.reshape(-1, 3) @ R.T + centre
        top = P + R[:, 2] * 0.0024
        faces = np.vstack([geo.grid_faces(nu, nv), geo.grid_faces(nu, nv, base=nu * nv, flip=True)])
        self._head_object('_cap_peak', np.vstack([top, P]), faces, np.tile((0.010, 0.0085, 0.0075), (2 * nu * nv, 1)), mats.leather())
        nrm = norm(np.stack([np.cos(ang), np.sin(ang), 0 * ang], axis=1) @ R.T)
        strap = np.stack([0.0497 * np.cos(ang), 0.0480 * np.sin(ang), 0.0075 + 0.0010 * np.cos(ang * 3)], axis=1) @ R.T + centre
        hw.strap(self.bird.from_head(strap), nrm @ self.bird.rh.T, width=0.0070, thick=0.0018, stitch=False, color=V(0.014, 0.010, 0.008))
        for end in (-1.22, 1.22):
            p = V(0.0499 * math.cos(end), 0.0482 * math.sin(end), 0.0075) @ R.T + centre
            hw.rivet(self.bird.from_head(p[None])[0], self.bird.rh @ norm(p - centre), 0.0040)
        # the badge: a small dull cross in a ring
        badge, out, high = V(0.0520, 0.0, 0.0165 * tall) @ R.T + centre, R[:, 0], R[:, 2]
        wide = R[:, 1]
        q = np.linspace(0, geo.TAU, 28, endpoint=False)
        ring = badge + wide * (0.0085 * np.cos(q))[:, None] + high * (0.0085 * np.sin(q))[:, None]
        hw.wire(self.bird.from_head(ring), 0.0013, closed=True)
        for d in (wide, high):
            hw.wire(self.bird.from_head(np.array([badge - d * 0.0075, badge + d * 0.0075])), 0.0016)
        for o in hw.emit(self.bird.name + '_cap', self.bird.root):
            self.bird.bind_part(o, 'head')

    def _dull_eyes(self):
        """Nothing to be read in them: near black from lid to lid, only the wet of them catches a lamp."""
        b = self.bird
        eyes = [ob for ob, _ in b.eye_obs]
        for k, (kind, ob, fn) in enumerate(b.morphs):
            if kind == 'colour' and ob in eyes:
                b.morphs[k] = (kind, ob, lambda *a, fn=fn: fn(*a) * V(0.085, 0.060, 0.050) + 0.0012)
        b._morphed = None
        b._last_M = None
        b.pose()

    def _spectacles(self):
        """Small round smoked lenses in heavy wire: no eyes to be seen behind them."""
        b = self.bird
        hw = Hardware(self.spec['seed'] + 11)
        inner, glass = {}, Builder()
        for s in (1, -1):
            e = EYE_L * V(1, s, 1)
            axis = norm(V(0.40, 1.0 * s, 0.05))
            u = norm(V(1, 0, 0) - axis * axis[0])
            w = np.cross(axis, u)
            c = e + axis * (EYE_R + 0.0085)
            r = EYE_R * 1.62
            a = np.linspace(0, geo.TAU, 64, endpoint=False)
            hw.wire(b.from_head(c + (u * np.cos(a)[:, None] + w * np.sin(a)[:, None]) * r), 0.0019, closed=True)
            k = np.linspace(0.02, 1, 14)
            K, A = np.meshgrid(k, a, indexing='ij')
            dome = c + (u * np.cos(A)[..., None] + w * np.sin(A)[..., None]) * (K * r)[..., None] + axis * (0.0042 * (1 - K ** 2))[..., None]
            glass.add(b.from_head(dome.reshape(-1, 3)), quads=geo.grid_faces(14, 64, True), color=(0.004, 0.005, 0.006))
            front, back = c + u * r, c - u * r
            inner[s] = front
            hw.wire(b.from_head(catmull([back, back + V(-0.020, s * 0.006, 0.004), V(-0.050, s * 0.040, 0.012), V(-0.062, s * 0.020, 0.000)], 30)), 0.0013)
        bridge = catmull([inner[1], V(0.060, 0.023, 0.035), V(0.066, 0.0, 0.037), V(0.060, -0.023, 0.035), inner[-1]], 40)
        hw.wire(b.from_head(bridge), 0.0016)
        for o in hw.emit(b.name + '_specs', b.root):
            b.bind_part(o, 'head')
        b.bind_part(glass.object(b.name + '_lenses', mats.smoked(), b.root), 'head')

    # ------------------------------------------------------------ posing

    def pose(self, **changes):
        self.bird.pose(**changes)

    def apply(self, state):
        """Take a walk or escort state: place, pose, send out the wings of its 'grips', move the cloth to its 't'."""
        motion.apply(self.bird, dict(state, scale=state.get('scale', self.spec['scale'])))
        grips = {g[0]: g for g in state.get('grips', ()) if g[3] > 0.02}
        for side in (1, -1):
            g = grips.get(side)
            self.reach(side, None) if g is None else self.reach(side, g[1], g[2] == 'work', g[3])
        self.garb.move(state.get('t'))
