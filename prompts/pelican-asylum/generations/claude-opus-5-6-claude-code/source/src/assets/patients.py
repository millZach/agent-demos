"""The five in the day room. The same species as ours, years later: each one is a build, a way of having gone wrong, and
what the ward has put on it.

    bird = patients.build('arguer')         # a Pelican; motion.apply(bird, motion.arguer(t)) moves it, chains and all

  arguer    gaunt, plucks its own breast and neck to the raw; flight feathers snapped; one cuff, chained to the floor
  spoonist  old and heavy, stained down the front; right eye bandaged, split bill taped
  pedaller  wings cropped to stumps so that it cannot leave; both legs in irons, a chain between them
  counter   blind in the right eye, bald-crowned; in a numbered ticking smock
  rocker    matted, plucked at the breast, a ward blanket over its back; its left eye is the eye of the match"""

import math
import os

import numpy as np

from . import drape, mats, motion, orderly, plumage
from . import quick as geo
from .feathers import FeatherSet, realise
from .geo import Builder, V, catmull, norm, smoothstep
from .hardware import Hardware
from .pelican import EYE_L, EYE_R, NECK_R, STAND, Pelican, get_colour, leg_points, set_colour

# bald: (where, centre, radius): body or head space points, or along the neck (t, how far round from its front, reach in t)
SPECS = dict(
    arguer=dict(seed=5, scruff=2.2, filth=0.62, shape=dict(body_h=0.90, tint=(0.90, 0.88, 0.84), crest_col=(0.52, 0.48, 0.38), crest=0.8),
                bald=(('body', (0.215, 0.05, 0.010), 0.105), ('body', (0.12, -0.10, -0.075), 0.070), ('neck', (0.22, 0.4, 0.17)), ('neck', (0.52, -1.5, 0.10)),
                      ('neck', (0.36, 2.6, 0.12)), ('head', (-0.040, 0.012, 0.026), 0.020), ('body', (-0.10, 0.04, 0.130), 0.050)),
                broken=0.55, missing=0.16, cuff=('L',), chain='floor', matted=0.5, thin=0.92),
    spoonist=dict(seed=9, scruff=1.6, filth=0.85, shape=dict(body_h=1.10, tint=(0.80, 0.755, 0.66), crest_col=(0.40, 0.35, 0.25), crest=0.6, flesh=(0.92, 0.80, 0.78)),
                  bald=(('body', (0.20, -0.075, 0.015), 0.072), ('neck', (0.30, -1.2, 0.09)), ('head', (-0.020, -0.018, 0.034), 0.016)),
                  broken=0.25, missing=0.10, bandage=-1, tape=True, matted=0.9, slops=1.0, thin=1.06),
    pedaller=dict(seed=13, scruff=1.8, filth=0.70, shape=dict(body_h=0.96, tint=(0.86, 0.85, 0.83), crest_col=(0.50, 0.47, 0.42), crest=1.1),
                  bald=(('body', (-0.02, -0.125, 0.075), 0.062), ('neck', (0.40, 3.0, 0.15)), ('body', (0.21, -0.02, 0.02), 0.060), ('body', (-0.14, 0.03, 0.10), 0.055)),
                  broken=0.35, missing=0.22, cropped=(1, -1), cuff=('L', 'R'), chain='between', matted=0.6, thin=0.96),
    counter=dict(seed=17, scruff=1.5, filth=0.58, shape=dict(body_h=0.93, tint=(0.88, 0.86, 0.80), crest_col=(0.55, 0.52, 0.45), crest=0.35),
                 bald=(('head', (-0.012, 0.0, 0.044), 0.030), ('head', (-0.045, -0.010, 0.010), 0.022), ('neck', (0.60, 2.2, 0.12)), ('neck', (0.30, -0.8, 0.10)), ('neck', (0.85, -1.6, 0.08))),
                 broken=0.2, missing=0.1, milky=-1, smock='0977', matted=0.4, thin=0.90),
    rocker=dict(seed=19, scruff=1.9, filth=0.72, shape=dict(body_h=0.95, tint=(0.84, 0.83, 0.80), crest_col=(0.56, 0.55, 0.54), crest=0.9),
                bald=(('body', (0.215, 0.06, 0.02), 0.090), ('neck', (0.24, 0.8, 0.13)), ('neck', (0.50, -0.9, 0.10)), ('head', (-0.044, -0.014, 0.020), 0.016)),
                broken=0.3, missing=0.12, blanket=True, matted=0.8, thin=0.95),
)


class Patient(Pelican):
    def __init__(self, name, ward=None, lod=0, parent=None, closeup=False, seed=None):
        self.ward = q = ward or SPECS[name]
        self.cloth_key = {'smock': 'ward_smock', 'blanket': 'ward_blanket'}.get(next((k for k in ('smock', 'blanket') if q.get(k)), ''), None)
        self.irons = {}
        self.chain_ob = None
        garment = (lambda b: WardCloth(b, 'smock' if q.get('smock') else 'blanket')) if self.cloth_key else None
        super().__init__(name, pose=dict(getattr(motion, name)(30.0)['pose']), seed=q['seed'], scruff=q['scruff'], lod=lod, parent=parent,
                         shape=q['shape'], closeup=closeup, garment=garment)
        self._raw()
        self._pins()
        if q.get('matted'):
            self._matted(q['matted'])
        self._irons()
        self._foul()
        self._cataract()
        self._last_M = None
        self.pose()

    # ------------------------------------------------------------ plucked

    def _frames(self):
        super()._frames()
        k = self.ward.get('thin', 1.0)
        self.body_table = self.body_table * np.array((1.0, k, 1.0, 1.0, 1.0))

    def bald_mask(self, pts):
        region, t, idx, bl, hl = self.classify(pts)
        rag = (geo.noise(pts, 55.0, self.seed + 31) - 0.5) + 0.6 * (geo.noise(pts, 140.0, self.seed + 32) - 0.5)
        out = np.zeros(len(pts))
        for where, centre, *r in self.ward['bald']:
            if where == 'neck':
                at, round_, reach = centre
                N = norm(self.rb @ V(1, 0, 0) - self.curve_T[idx] * (self.curve_T[idx] @ (self.rb @ V(1, 0, 0)))[:, None])     # the neck's front
                S = np.cross(self.curve_T[idx], N)
                d = pts - self.curve[idx]
                ang = np.arctan2(np.sum(d * S, axis=1), np.sum(d * N, axis=1))
                off = np.abs((ang - round_ + math.pi) % geo.TAU - math.pi)
                a = np.hypot((t - at) / reach, off / 1.25) + rag * 0.75
                m = np.where(region == 1, smoothstep(1.0, 0.80, a), 0.0)
            else:
                here = bl if where == 'body' else hl
                a = np.linalg.norm(here - np.array(centre), axis=1) / r[0] + rag * 0.75
                m = np.where(region == (2 if where == 'body' else 0), 1.0, 0.75 if where == 'body' else 0.0) * smoothstep(1.0, 0.82, a)
            out = np.maximum(out, m)
        return out

    def _raw_colour(self, pts):
        return plumage.raw_colour(pts, self.seed)

    def _raw(self):
        """The skin with its follicles."""
        me = self.skin_ob.data
        a = me.attributes.new('raw', 'FLOAT', 'POINT')
        a.data.foreach_set('value', self.bald_mask(self.skin_v).astype(np.float32))
        me.materials[0] = plumage.raw_skin()

    def _pins(self):
        """What comes back on a plucked patch: blue-grey quills still in their sheaths, a few broken off, wisps of down."""
        rng = np.random.default_rng(self.seed + 51)
        pts, nor, near, _ = geo.surface_sample(self.skin_v, self.skin_n, self.skin_tris,
                                               lambda q: np.where(self.bald_mask(q) > 0.55, 0.0085, 0.0), rng)
        if self.jacket is not None and len(pts):
            out = ~self.jacket.covered(pts)
            pts, nor, near = pts[out], nor[out], near[out]
        m = len(pts)
        if not m:
            return
        region, t, idx, bl, hl = self.classify(pts)
        flow = np.where((region == 1)[:, None], -self.curve_T[idx], -(self.rb @ V(1, 0, 0.3))[None, :])
        flow = norm(flow - nor * np.sum(flow * nor, axis=1)[:, None] + 1e-6)
        lean = rng.uniform(0.25, 1.1, m)[:, None]
        d = norm(nor * lean + flow + rng.normal(0, 0.22, (m, 3)))
        L = rng.uniform(0.004, 0.017, m) * np.where(region == 0, 0.5, 1.0) * np.where(rng.random(m) < 0.25, 0.4, 1.0)
        bow = nor * -0.10
        k = np.array((0.0, 0.35, 0.7, 1.0))
        line = pts[:, None] - nor[:, None] * 0.0006 + d[:, None] * (k[None, :, None] * L[:, None, None]) + bow[:, None] * (k ** 2)[None, :, None] * L[:, None, None]
        rad = np.array((0.00078, 0.00072, 0.00056, 0.00030))[None] * rng.uniform(0.7, 1.25, m)[:, None] * np.where(region == 0, 0.6, 1.0)[:, None]
        col = np.where((rng.random(m) < 0.6)[:, None], V(0.175, 0.165, 0.175), V(0.42, 0.35, 0.25)) * rng.uniform(0.7, 1.2, m)[:, None]
        clear = ~self.pierces(line)
        self._bind_to_skin(self._strands(self.name + '_pins', line[clear], rad[clear], col[clear]), near[clear])
        # some have burst: a tuft at the end of the quill
        tuft = clear & (rng.random(m) < 0.30) & (L > 0.007)
        if tuft.any():
            fs = FeatherSet()
            n = int(tuft.sum())
            fs.add(line[tuft, 2], norm(d[tuft] + rng.normal(0, 0.2, (n, 3))), nor[tuft], rng.uniform(0.008, 0.017, n), rng.uniform(0.0030, 0.0055, n),
                   V(0.62, 0.55, 0.42) * rng.uniform(0.6, 1.1, n)[:, None], curl=rng.normal(-0.05, 0.08, n), tip=0.9)
            B = Builder()
            owner = realise(fs, 'pointed', 5, rng, B, nseg=2)
            who = near[tuft][owner]
            self.bind_part(B.object(self.name + '_pintufts', mats.feather(), self.root), weights=(self.skin_w[0][who], self.skin_w[1][who]))

    # ------------------------------------------------------------ filth

    def _matted(self, much):
        """Feathers stuck together in points and never preened out: over the back, the nape and the thighs."""
        rng = np.random.default_rng(self.seed + 66)
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris

        def on(pts, spacing):
            region, t, idx, bl, hl = self.classify(pts)
            r = np.where(region == 2, spacing, np.where((region == 1) & (t < 0.92), spacing * 0.70, 0.0))
            r = np.where(geo.fbm(pts, 9.0, 3, self.seed + 8) > 0.60 - 0.22 * much, r, 0.0)
            r = np.where(self.bald_mask(pts) > 0.25, 0.0, r)
            if self.jacket is not None:
                r = np.where(self.jacket.covered(pts, margin=-0.01), 0.0, r)
            return np.where(self.grows(hl), r, 0.0)

        heads, hn, _, _ = geo.surface_sample(v, n, tris, lambda q: on(q, 0.036), rng)
        pts, nor, near, _ = geo.surface_sample(v, n, tris, lambda q: on(q, 0.0100), rng)
        if len(heads) < 3 or not len(pts):
            return
        region, t, idx, bl, hl = self.classify(pts)
        m = len(pts)
        flow = np.where((region == 1)[:, None], -self.curve_T[idx], -(self.rb @ V(1, 0, 0.25))[None, :])
        flow = norm(flow - nor * np.sum(flow * nor, axis=1)[:, None] + V(0, 0, -0.05))
        mine = geo.nearest_index(geo.kd(heads), pts)
        d = heads[mine] + flow * 0.050 + hn[mine] * 0.009 - pts
        reach = np.linalg.norm(d, axis=1)
        d = norm(norm(d) * 0.80 + flow * 0.60 + nor * 0.11 + rng.normal(0, 0.06, (m, 3)))
        L = np.clip(reach, 0.030, 0.072) * rng.uniform(0.85, 1.15, m) * np.where(region == 1, 0.55, 1.0)
        tone = rng.uniform(0.45, 0.95, len(heads))[mine] * rng.uniform(0.92, 1.06, m)
        fs = FeatherSet()
        fs.add(pts + nor * 0.002, d, nor, L, L * rng.uniform(0.15, 0.24, m), V(0.74, 0.68, 0.56) * tone[:, None],
               curl=rng.normal(-0.03, 0.04, m), bend=rng.normal(0, 0.05, m), tip=0.9)
        clear = ~self.pierces(np.stack([pts, pts + d * L[:, None]], axis=1))
        B = Builder()
        owner = realise(fs, 'pointed', 6, rng, B, nseg=2)
        v_, c_, f4, _ = B.arrays()
        stay = clear[owner]
        f4 = (np.cumsum(stay) - 1)[f4[stay[f4].all(axis=1)]]
        ob = geo.mesh_obj(self.name + '_plumage_mats', v_[stay], f4, color=c_[stay], mat=mats.plume(), parent=self.root, attrs={'fuv': (B.fuv()[stay], 'FLOAT_VECTOR')})
        who = near[owner[stay]]
        self.bind_part(ob, weights=(self.skin_w[0][who], self.skin_w[1][who]))

    def _foul(self):
        """Everything it grows takes the colour of the room."""
        q = self.ward
        front = self.from_body(V(0.26, 0, -0.02)[None])[0]
        for part in self.parts:
            name = part.ob.name
            if not any(s in name for s in ('_plumage', '_wing', '_down', '_tail', '_fringe', '_tibia', '_legfeathers')):
                continue
            col = get_colour(part.ob)
            step = 1 if part.ob.type == 'CURVES' else 4             # hair has one to a strand of four points
            # worked out at every fourth point, and its neighbours (the same row of barbs, the same strand) take after it
            pts = np.asarray(part.rest[::4], float)
            was = np.asarray(col[::step], float)
            c = was
            bl = self.to_body(pts)
            c = plumage.soil(pts, c, bl, q['filth'], self.seed + 3)
            # blood round the places it cannot leave alone
            sore = smoothstep(0.0, 0.5, self._near_bald(pts))[:, None] * smoothstep(0.42, 0.62, geo.fbm(pts, 30.0, 4, self.seed + 15))[:, None]
            c = c * (1 - 0.8 * sore) + V(0.105, 0.034, 0.018) * 0.8 * sore
            if q.get('slops'):                                      # everything it has dropped down itself
                run = smoothstep(0.20, 0.05, np.abs(bl[:, 1]) + 0.35 * np.linalg.norm(pts - front, axis=1)) * smoothstep(0.02, 0.10, bl[:, 0])
                run = (run * smoothstep(0.30, 0.55, geo.fbm(pts * V(1, 1, 0.35), 24.0, 4, self.seed + 21) + 0.18 * run))[:, None] * q['slops']
                c = c * (1 - 0.9 * run) + V(0.135, 0.078, 0.032) * 0.9 * run
            set_colour(part.ob, col * np.repeat((c + 0.002) / (was + 0.002), step, axis=0)[:len(col)])

    def _near_bald(self, pts):
        """1 close round a bald patch, falling to 0 a hand away."""
        if not hasattr(self, '_bald_at'):
            m = self.bald_mask(self.skin_v) > 0.5
            self._bald_at = geo.kd(self.skin_v[m][::7]) if m.sum() > 20 else None
            self._bald_v = self.skin_v[m][::7]
        if self._bald_at is None:
            return np.zeros(len(pts))
        d = np.linalg.norm(pts - self._bald_v[geo.nearest_index(self._bald_at, pts)], axis=1)
        return smoothstep(0.045, 0.006, d)

    # ------------------------------------------------------------ wings

    def _wing_layout(self):
        """Quills gone, snapped off short, or cut."""
        q = self.ward
        rng = np.random.default_rng(self.seed + 71)
        out = super()._wing_layout()
        for r in out:
            n = len(r['L0'])
            big = r['name'] in ('primary', 'secondary', 'greater', 'tertial', 'scapular')
            keep = np.ones(n)
            snapped = rng.random(n) < q['broken'] * (1.0 if big else 0.25)
            keep = np.where(snapped, rng.uniform(0.35, 0.80, n), keep)
            gone = rng.random(n) < q['missing'] * (1.0 if big else 0.7)
            bald = self.bald_mask(r['p0']) > 0.5
            if r['side'] in q.get('cropped', ()):
                if r['name'] == 'primary':
                    keep = rng.uniform(0.16, 0.24, n)
                elif r['name'] == 'secondary':
                    keep = rng.uniform(0.26, 0.40, n)
                elif r['name'] in ('greater', 'tertial'):
                    keep = keep * rng.uniform(0.45, 0.72, n)
            size = np.where(gone | bald, 0.02, keep)
            r['L0'], r['L1'] = r['L0'] * size, r['L1'] * size
            r['W'] = r['W'] * np.where(gone | bald, 0.02, 0.45 + 0.55 * np.sqrt(keep))
            # lying at odds with one another
            j = rng.normal(0, 0.085 * self.scruff / 2, (n, 3))
            r['d0'] = norm(r['d0'] + j)
            r['p0'] = r['p0'] + r['n0'] * np.abs(rng.normal(0, 0.0022, n))[:, None]
        return out

    # ------------------------------------------------------------ eyes

    def face_color(self, pts):
        col = super().face_color(pts)
        hl = self.to_head(pts)
        rng = np.random.default_rng(self.ward.get('face', self.seed) + 81)
        for _ in range(7):                                          # sores and scars on the bare face
            c = V(rng.uniform(0.02, 0.066), rng.choice((-1, 1)) * rng.uniform(0.018, 0.034), rng.uniform(-0.016, 0.026))
            r = rng.uniform(0.0022, 0.0062)
            a = np.linalg.norm(hl - c, axis=1) + (geo.noise(pts, 420.0, 5) - 0.5) * r * 0.9
            rim, core = smoothstep(r * 1.7, r, a)[:, None], smoothstep(r, r * 0.55, a)[:, None]
            col = col * (1 - 0.7 * rim) + V(0.36, 0.070, 0.050) * 0.7 * rim
            col = col * (1 - 0.9 * core) + V(0.050, 0.018, 0.012) * 0.9 * core
        if self.ward.get('filth', 0) > 0.5:                         # it has cried down its face for years
            for s in (1, -1):
                e = EYE_L * V(1, s, 1)
                run = smoothstep(0.0065, 0.0015, np.abs(hl[:, 0] - e[0] - 0.006 + (geo.noise(pts, 160.0, 8) - 0.5) * 0.004)) \
                    * smoothstep(0.004, -0.006, hl[:, 2] - e[2]) * (np.sign(hl[:, 1]) == s)
                col = col * (1 - 0.55 * run[:, None]) + V(0.110, 0.050, 0.026) * 0.55 * run[:, None]
        return col

    def _cataract(self):
        """A blind eye: iris and pupil gone behind a blue-white film."""
        side = self.ward.get('milky')
        if not side:
            return
        ob = self.eye_obs[0 if side > 0 else 1][0]
        for k, (kind, o, fn) in enumerate(self.morphs):
            if o is ob and kind == 'colour':
                n = len(fn(0.0, 0.0, 0.0))
                film = 0.55 + 0.45 * geo.fbm(np.asarray(self.part(ob).rest, float)[:n], 320.0, 4, 88)[:, None]

                def clouded(*a, fn=fn, film=film):
                    c = fn(*a)
                    return c * 0.16 + V(0.42, 0.44, 0.43) * film * 0.84
                self.morphs[k] = (kind, o, clouded)
        self._morphed = None

    # ------------------------------------------------------------ what the ward has put on it

    def _kit(self):
        q = self.ward
        if q.get('bandage'):
            self._wear(lambda: self._bandage(q['bandage']))
        if q.get('tape'):
            self._tape()

    def _strip(self, name, rows, colour, thick=0.0012):
        """A cloth strip from (k, w, 3) points: outer face, inner face, edges."""
        k, w, _ = rows.shape
        n = norm(np.cross(np.gradient(rows, axis=0), np.gradient(rows, axis=1)))
        if np.sum(n * (rows - rows.reshape(-1, 3).mean(axis=0))) < 0:
            n = -n
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows[:, w // 2], axis=0), axis=1))]
        across = np.linspace(-1, 1, w) * np.linalg.norm(rows[0, -1] - rows[0, 0]) / 2
        uv = np.stack([np.tile(s[:, None], (1, w)), np.tile(across, (k, 1)), np.zeros((k, w))], axis=-1).reshape(-1, 3)
        v = np.concatenate([(rows + n * thick).reshape(-1, 3), rows.reshape(-1, 3)])
        f = np.vstack([geo.grid_faces(k, w), geo.grid_faces(k, w, base=k * w, flip=True)])
        i = np.arange(k - 1)
        rim = [np.stack([i * w + e, (i + 1) * w + e, (i + 1) * w + e + k * w, i * w + e + k * w], axis=1) for e in (0, w - 1)]
        ob = geo.mesh_obj(self.name + name, v, np.vstack([f] + rim), color=np.concatenate([colour, colour * 0.7]), mat=plumage.gauze(),
                          parent=self.root, attrs={'cloth_uv': (np.concatenate([uv, uv]), 'FLOAT_VECTOR')})
        self.bind_part(ob, 'head')
        return ob

    def _bandage(self, side):
        """Gauze round the head, over one eye and behind the other, turn on turn, and what has come through it."""
        rng = np.random.default_rng(self.seed + 91)
        eye = EYE_L * V(1, side, 1)
        turns, w, n = 5, 9, 150
        a = np.linspace(0, geo.TAU, n)
        for turn in range(turns):
            tilt, shift = rng.normal(0, 0.10) + (turn - 2) * 0.09, rng.normal(0, 0.003)
            across = norm(V(1.0, -0.42 * side + tilt * side, 0.16 + rng.normal(0, 0.06)))       # what the strip is wide along
            e1 = norm(V(0, side, 0) - across * across[1] * side)
            e2 = np.cross(across, e1)
            e2 = e2 if e2[2] > 0 else -e2
            centre = V(0.006 + shift, 0.0, 0.002)
            ring = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
            rows = np.empty((n, w, 3))
            for j, off in enumerate(np.linspace(-0.0125, 0.0125, w)):
                o = centre + across * off
                d = geo.distances(self.skin_bvh, self.from_head(np.tile(o, (n, 1))), ring @ self.rh.T, 0.14)
                d = np.where(np.isfinite(d), d, np.nanmedian(d))
                p = ring * d[:, None]
                d = d + 0.0050 * np.exp(-(np.linalg.norm(o + p - eye * 1.10, axis=1) / 0.013) ** 2)      # the ball of the eye under it
                d[-1] = d[0]
                d = np.minimum(d, 0.062)
                for _ in range(60):                                 # pulled tight it spans the hollows
                    m = (np.roll(d[:-1], 1) + np.roll(d[:-1], -1)) / 2 / math.cos(geo.TAU / (n - 1))
                    d[:-1] = np.maximum(d[:-1], m * 0.999)
                    d[-1] = d[0]
                rows[:, j] = o + ring * d[:, None]
            slack = geo.noise(rows, 95.0, 40 + turn)[..., None] - 0.5
            out = norm(rows - centre)
            curl = np.linspace(-1, 1, w)[None, :, None] ** 4 * 0.0010
            rows = rows + out * (0.0016 + 0.0010 * turn + slack * 0.0022 + curl)
            world = self.from_head(rows.reshape(-1, 3))
            c = np.tile(V(0.37, 0.325, 0.245), (n * w, 1)) * (0.75 + 0.5 * geo.fbm(world, 40.0, 4, 50 + turn))[:, None]
            de = np.linalg.norm(rows.reshape(-1, 3) - eye * V(1, 1.2, 1) + V(0, 0, 0.004), axis=1) + (geo.noise(world, 130.0, 51) - 0.5) * 0.011
            for r, tone, much in ((0.021, (0.27, 0.185, 0.075), 0.8), (0.0145, (0.145, 0.058, 0.028), 0.85), (0.0085, (0.060, 0.016, 0.011), 0.92)):
                k = smoothstep(r, r * 0.72, de)[:, None] * much
                c = c * (1 - k) + np.array(tone) * k
            c *= np.tile(np.where(np.abs(np.linspace(-1, 1, w)) > 0.9, 0.6, 1.0), n)[:, None]
            self._strip('_bandage', world.reshape(n, w, 3), c)
        # the end has worked loose at the nape
        start = V(-0.050, -0.020 * side, 0.002)
        path = catmull([start + V(0.012, -0.004 * side, 0.010), start, start + V(-0.016, -0.006 * side, -0.020), start + V(-0.014, -0.014 * side, -0.052),
                        start + V(-0.022, -0.011 * side, -0.085)], 40)
        wide = norm(V(0.35, side, 0.1))
        u = np.linspace(-1, 1, 7)
        twist = np.linspace(0, 1.5, 40)
        wd = wide * np.cos(twist)[:, None] + V(1, 0, 0) * np.sin(twist)[:, None]
        rows = path[:, None] + wd[:, None] * (u * 0.0105)[None, :, None]
        rows = rows + (geo.noise(rows, 120.0, 60)[..., None] - 0.5) * 0.003
        world = self.from_head(rows.reshape(-1, 3))
        self._strip('_bandage_end', world.reshape(40, 7, 3), np.tile(V(0.31, 0.265, 0.19), (280, 1)) * (0.7 + 0.6 * geo.fbm(world, 50.0, 4, 61))[:, None])

    def _tape(self):
        """The upper bill has split and been bound with cloth tape, more than once."""
        bill = next(p for p in self.parts if p.ob.name.startswith(self.name + '_bill'))
        v = self.to_head(np.asarray(bill.rest, float))
        rng = np.random.default_rng(self.seed + 95)
        a = np.linspace(0, geo.TAU, 72)
        for x0, wide, turns in ((0.205, 0.017, 3), (0.268, 0.012, 2)):
            for turn in range(turns):
                x = x0 + rng.normal(0, 0.002)
                lean = rng.normal(0, 0.10)
                rows = np.empty((72, 5, 3))
                for j, off in enumerate(np.linspace(-wide / 2, wide / 2, 5)):
                    s = v[np.abs(v[:, 0] - x - off) < 0.006]
                    c = (s.min(axis=0) + s.max(axis=0)) / 2
                    y, z = s[:, 1] - c[1], s[:, 2] - c[2]
                    reach = (np.cos(a)[:, None] * y + np.sin(a)[:, None] * z).max(axis=1)           # the hull, by its support
                    slope = np.gradient(reach[:-1], a[1]); slope = np.r_[slope, slope[0]]
                    r = reach + 0.0009 + 0.0007 * turn
                    rows[:, j] = np.stack([x + off + lean * z.max() * np.sin(a), c[1] + r * np.cos(a) - slope * np.sin(a),
                                           c[2] + r * np.sin(a) + slope * np.cos(a)], axis=1)
                rows[-1] = rows[0]
                rows = rows + (geo.noise(rows, 220.0, 70 + turn)[..., None] - 0.5) * 0.0012
                world = self.from_head(rows.reshape(-1, 3))
                c = np.tile(V(0.25, 0.215, 0.155), (360, 1)) * (0.55 + 0.8 * geo.fbm(world, 90.0, 4, 71))[:, None]
                self._strip('_tape', world.reshape(72, 5, 3), c, thick=0.0008)
        # the split itself, running back from the tip along the side the camera has
        a = bill.ob.data.attributes['col']
        col = np.empty(len(a.data) * 4, np.float32)
        a.data.foreach_get('color', col)
        col = col.reshape(-1, 4)
        way = 0.0055 * np.sin(v[:, 0] * 46.0) + 0.0022 * np.sin(v[:, 0] * 170.0)
        mid = np.interp(v[:, 0], [0.10, 0.45], [np.median(v[np.abs(v[:, 0] - 0.12) < 0.01, 2]), np.median(v[np.abs(v[:, 0] - 0.40) < 0.01, 2])])
        k = smoothstep(0.0026, 0.0007, np.abs(v[:, 2] - mid - way * 0.5 - 0.002)) * smoothstep(0.15, 0.20, v[:, 0]) * (v[:, 1] < 0)
        halo = smoothstep(0.012, 0.002, np.abs(v[:, 2] - mid - way * 0.5 - 0.002)) * smoothstep(0.15, 0.20, v[:, 0]) * (v[:, 1] < 0)
        col[:, :3] = col[:, :3] * (1 - 0.45 * halo[:, None]) * (1 - 0.95 * k[:, None]) + V(0.010, 0.005, 0.004) * k[:, None]
        a.data.foreach_set('color', col.ravel())

    # ------------------------------------------------------------ irons

    def _irons(self):
        q = self.ward
        for side in q.get('cuff', ()):
            i = 'LR'.index(side)
            _, _, ankle, foot, rf = leg_points(self.p, i)
            T = norm(foot - ankle)
            c = ankle + (foot - ankle) * 0.60
            u = norm(rf @ V(1, 0, 0) - T * np.dot(rf @ V(1, 0, 0), T))
            w = np.cross(T, u)
            B = Builder()
            th = np.linspace(0, geo.TAU, 72, endpoint=False)
            # a band with rolled edges, hung crooked on the leg
            sec = np.array([(0.0262, -0.012), (0.0290, -0.0125), (0.0302, -0.0105), (0.0288, -0.0085), (0.0288, 0.0085), (0.0302, 0.0105), (0.0290, 0.0125),
                            (0.0262, 0.012)])
            tilt = 0.12 * np.cos(th)
            v = c + (np.cos(th)[:, None, None] * u + np.sin(th)[:, None, None] * w) * sec[None, :, :1] + T * (sec[None, :, 1] + 0.004 * tilt[:, None])[..., None]
            B.add(v.reshape(-1, 3), _torus(72, 8))
            for a, r in ((0.0, 0.0052), (math.pi, 0.0046)):         # hinge behind, lock in front
                p = c + (math.cos(a) * u + math.sin(a) * w) * 0.0315
                v2, q2, t2 = geo.tube(np.array([p - T * 0.0135, p, p + T * 0.0135]), r, 14)
                B.add(v2, q2, t2)
            eye = c + (-u * 0.55 + w * (0.83 if side == 'R' else -0.83)) * 0.0375
            hw = Hardware(self.seed + i)
            ring = np.linspace(0, geo.TAU, 22, endpoint=False)
            hw.wire(eye + T * (0.0085 * np.cos(ring))[:, None] + norm(eye - c) * (0.0085 * np.sin(ring))[:, None], 0.0022, closed=True)
            self.bind_part(B.object(self.name + '_cuff', mats.iron(), self.root), 'tarsus' + side)
            for o in hw.emit(self.name + '_cuff', self.root):
                self.bind_part(o, 'tarsus' + side)
            self.irons[side] = eye + norm(eye - c) * 0.007
            shin = next((p for p in self.parts if p.ob.name.startswith(self.name + '_tarsus') and p.rigid is not None
                         and np.linalg.norm(np.asarray(p.rest).mean(axis=0) - (ankle + foot) / 2) < 0.05), None)
            if shin is not None:                                    # rubbed raw above and below it
                a = shin.ob.data.attributes['col']
                col = np.empty(len(a.data) * 4, np.float32)
                a.data.foreach_get('color', col)
                col = col.reshape(-1, 4)
                pts = np.asarray(shin.rest, float)
                k = smoothstep(0.030, 0.012, np.abs((pts - c) @ T) + (geo.noise(pts, 150.0, 6) - 0.5) * 0.016)[:, None] * 0.9
                col[:, :3] = col[:, :3] * (1 - k) + V(0.20, 0.030, 0.020) * k
                a.data.foreach_set('color', col.ravel())
        if q.get('chain'):
            self.chain_n = 30 if q['chain'] == 'between' else 46
            v, f = self._chain()
            self.chain_ob = geo.mesh_obj(self.name + '_chain', v, f, mat=mats.iron(), parent=self.root, color=np.full((len(v), 3), 0.2))

    def _chain(self):
        """The links where they hang now: between the cuffs, or from the one cuff to a ring in the boards."""
        M = self.bone_matrices()
        from .pelican import BI
        at = lambda s: M[BI['tarsus' + s]][:3, :3] @ self.irons[s] + M[BI['tarsus' + s]][:3, 3]
        u = np.linspace(0, 1, 200)
        if self.ward['chain'] == 'between':
            a, z, length = at('L'), at('R'), 0.42
        else:
            a, z, length = at('L'), V(-0.50, 0.42, 0.012), 0.92
        d = np.linalg.norm(z - a)
        sag = math.sqrt(max(3 * d * (max(length, d * 1.01) - d) / 8, 0.0))
        P = a + (z - a) * u[:, None]
        P[:, 2] -= 4 * sag * u * (1 - u)
        if self.ward['chain'] != 'between':
            low = smoothstep(0.03, 0.0, P[:, 2])
            side = norm(np.cross(z - a, V(0, 0, 1)))
            P += side * (low * (0.055 * np.sin(u * 11.0) + 0.03 * np.sin(u * 23.0)) * np.sin(np.pi * u))[:, None]
            P[:, 2] = np.maximum(P[:, 2], 0.0065 + 0.002 * np.sin(u * 90.0))
        else:
            P[:, 0] -= 0.4 * sag * 4 * u * (1 - u) * 0.25
            P[:, 2] = np.maximum(P[:, 2], 0.0065)
        s = geo.arclen(P)
        n = self.chain_n
        k = (np.arange(n) + 0.5) / n * s[-1]
        c = np.stack([np.interp(k, s, P[:, i]) for i in range(3)], axis=1)
        half = 0.62 * s[-1] / n
        t = norm(np.stack([np.interp(np.minimum(k + 0.004, s[-1]), s, P[:, i]) - np.interp(np.maximum(k - 0.004, 0), s, P[:, i]) for i in range(3)], axis=1))
        e = norm(np.cross(t, V(0.13, 0.21, 0.97)))
        b = np.cross(t, e)
        turn = np.arange(n) * math.pi / 2 + 0.5 + 0.25 * np.sin(np.arange(n) * 2.4)
        flat = np.cos(turn)[:, None] * e + np.sin(turn)[:, None] * b
        up = np.cross(t, flat)
        q = np.linspace(0, geo.TAU, 18, endpoint=False)
        lx, ly = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.8 * half, np.sin(q) * 0.0070          # the wire's middle line
        r, m = 0.0021, 7
        g = np.linspace(0, geo.TAU, m, endpoint=False)
        ox, oy = norm(np.stack([np.cos(q) * 0.8, np.sin(q)], axis=1)).T
        lx, ly = lx[:, None] + ox[:, None] * np.cos(g) * r, ly[:, None] + oy[:, None] * np.cos(g) * r
        lz = np.tile(np.sin(g) * r, (18, 1))
        v = c[:, None, None] + t[:, None, None] * lx[None, ..., None] + flat[:, None, None] * ly[None, ..., None] + up[:, None, None] * lz[None, ..., None]
        f = (_torus(18, m)[None] + np.arange(n)[:, None, None] * 18 * m).reshape(-1, 4)
        return v.reshape(-1, 3), f

    def pose(self, **changes):
        super().pose(**changes)
        if self.chain_ob is not None:
            geo.set_verts(self.chain_ob, self._chain()[0])


def _torus(n, m):
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij')
    return np.stack([i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m], axis=-1).reshape(-1, 4)


# ---------------------------------------------------------------- cloth

class WardCloth:
    """A smock tied at the back, or a blanket thrown over. Hung once on the bird as it sits or stands (hang.py) and kept."""

    open_front = False
    ROWS, COLS = 64, 120

    def __init__(self, bird, kind):
        self.bird, self.kind = bird, kind
        self.key = 'ward_' + kind
        self.solid = orderly.Garb._solid(self)
        self.sheet = self._pattern()
        self.obs = {}
        self._dress()

    def covered(self, pts, margin=0.0, reach=0.03):
        region, t, idx, bl, hl = self.bird.classify(pts)
        if self.kind == 'smock':
            return (region == 2) & (bl[:, 0] < 0.200 - margin)
        return ((region == 2) & (bl[:, 0] < 0.035 - margin)) | ((region == 2) & (bl[:, 2] > 0.05 + margin) & (bl[:, 0] < 0.105 - margin))

    legs = orderly.Garb.legs

    def _pattern(self):
        b, smock = self.bird, self.kind == 'smock'
        rows, cols = self.ROWS, self.COLS
        pts = self.solid[0]
        reach = 3.02 if smock else 2.25
        th = np.linspace(-reach, reach, cols) + (math.pi if smock else 0.0)              # the smock opens at the back, the blanket in front
        out = np.stack([-np.cos(th), -np.sin(th), 0 * th], axis=1)
        k = int(np.argmin(np.abs(b.curve_t - (0.035 if smock else 0.13)) + (b.curve_t <= 0)))
        c0, T0 = b.curve[k], norm(b.curve_T[k] * V(1, 0, 1) + V(0, 0, 0.55 if smock else 0.2))
        N = norm(V(-1, 0, 0) - T0 * np.dot(V(-1, 0, 0), T0))
        S = np.cross(T0, N)
        S = S if S[1] < 0 else -S
        way = N * np.cos(th)[:, None] + S * np.sin(th)[:, None]
        rad = np.array([(lambda d: 0.095 if d is None else d)(geo.ray(b.skin_bvh, c0, w, 0.2)[2]) for w in way])
        for _ in range(12):
            rad[1:-1] = (rad[:-2] + 2 * rad[1:-1] + rad[2:]) / 4
        neck = c0 + way * (np.minimum(rad, 0.125) + (0.012 if smock else 0.007))[:, None]
        rng = np.random.default_rng(b.seed + 5)
        wave = 0.010 * np.sin(th * 3.1 + 1.0) + 0.006 * np.sin(th * 9.0)
        hem = 0.205 + wave * 1.6 if smock else 0.004 + 0 * wave
        flare = 0.060 + 0.010 * np.sin(th * 8.0) if smock else 0.205 + 0.05 * np.sin(th * 2.3 + 0.8) + 0.015 * np.sin(th * 11.0)
        A = V(-0.045, 0, 0)
        P = np.zeros((rows, cols, 3))
        for j in range(cols):
            o = out[j]
            r = (pts - A) @ o
            near = (np.abs((pts - A) @ np.array((-o[1], o[0], 0.0))) < 0.075) & (r > 0) & (pts[:, 2] > hem[j])
            start = neck[j]
            r0 = float((start - A) @ o)
            end = (float(r.max()) + float(flare[j]), float(hem[j]))
            hull = [(r0, start[2])]
            cand = sorted([(float(x) + 0.014, float(z) + 0.018) for x, z in zip(r[near], pts[near, 2])] + [end])
            for q in [q for q in cand if q[0] > r0 + 1e-3]:
                while len(hull) > 1:
                    (x1, z1), (x2, z2) = hull[-2], hull[-1]
                    if (x2 - x1) * (q[1] - z1) - (z2 - z1) * (q[0] - x1) >= 0:
                        hull.pop()
                    else:
                        break
                hull.append(q)
            line = np.array([q for q in hull if q[0] <= end[0] + 1e-6])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
            u = np.linspace(0, s[-1], rows)
            x, z = np.interp(u, s, line[:, 0]), np.interp(u, s, line[:, 1])
            drift = (start - A) - o * r0 - V(0, 0, start[2])
            P[:, j] = A + o * x[:, None] + V(0, 0, 1) * z[:, None] + drift * (np.clip(1 - u / 0.12, 0, 1) ** 2)[:, None]
        for _ in range(6):
            P[1:, 1:-1] = (P[1:, :-2] + 2 * P[1:, 1:-1] + P[1:, 2:]) / 4
        pin = np.zeros((rows, cols))
        pin[0] = 1.0
        pin[1] = 0.5
        if smock:                                                   # the tapes that tie it behind
            for row in (int(rows * 0.30), int(rows * 0.55)):
                pin[row:row + 2, :2] = pin[row:row + 2, -2:] = 1.0
        down = np.linspace(0, 1, rows) * geo.arclen(P[:, cols // 2])[-1]
        across = geo.arclen(P[rows // 2])
        across = across - across[cols // 2]
        uv = np.stack([np.tile(across, (rows, 1)), np.tile(down[:, None], (1, cols)), np.zeros((rows, cols))], axis=-1)
        edge = np.minimum(np.tile(np.minimum(across - across[0], across[-1] - across), (rows, 1)), down[-1] - uv[..., 1])
        edge = np.where(uv[..., 1] < 0.02, np.maximum(edge, 0.02), edge)
        return dict(v=P.reshape(-1, 3), quads=geo.grid_faces(rows, cols), pin=pin.ravel(), uv=uv.reshape(-1, 3), edge=edge.ravel())

    def hang(self, frames=44):
        solids = [dict(v=self.solid[0], faces=self.solid[1], gap=0.006)] + [dict(v=v, faces=f, gap=0.005) for _, v, f in self.legs()]
        fv, ff = geo.box((0, 0, -0.05), (4, 4, 0.1))
        solids.append(dict(v=fv, faces=ff, gap=0.004))
        smock = self.kind == 'smock'
        got = drape.simulate([dict(self.sheet, mass=0.22 if smock else 0.42, bending=0.5 if smock else 1.1, tension=22.0, shear=6.0)], solids, frames, fps=24, quality=7)
        os.makedirs(drape.CACHE, exist_ok=True)
        np.savez_compressed(drape.path(self.key), cloth=got[0][-1].astype(np.float32))

    def _dress(self):
        b, q = self.bird, self.sheet
        kept = drape.path(self.key)
        v = q['v']
        if os.path.exists(kept):
            with np.load(kept) as z:
                if len(z['cloth']) == len(v):
                    v = drape.relax(z['cloth'].astype(float), q['quads'], 1)
        if self.kind == 'smock':
            at = q['uv'].reshape(self.ROWS, self.COLS, 3)
            j = int(self.COLS * 0.27)                               # on its right flank, toward the back: where the camera is
            mat = plumage.ward_cloth('ward_smock', orderly.stencil(b.ward['smock']), at=(float(at[0, j, 0]), float(at[int(self.ROWS * 0.50), 0, 1])))
        else:
            mat = plumage.ward_cloth('ward_blanket', stripe=(0.150, 0.058, 0.044), ground=(0.150, 0.142, 0.128), wool=True)
        ob = geo.mesh_obj(b.name + '_wardcloth', v, q['quads'], color=np.ones((len(v), 3)), mat=mat, parent=b.root,
                          attrs={'cloth_uv': (q['uv'], 'FLOAT_VECTOR'), 'edge': (q['edge'], 'FLOAT')})
        m = ob.modifiers.new('fine', 'SUBSURF')
        m.levels, m.render_levels = 0, 1
        m = ob.modifiers.new('thick', 'SOLIDIFY')
        m.thickness, m.offset = (0.0016 if self.kind == 'smock' else 0.0042), 0.0
        self.obs['cloth'] = ob
        if self.kind == 'smock':
            b.bind_part(ob, 'body')
            return
        # the blanket goes with its back where it lies on it, and stays on the floor where it lies on that
        from .pelican import BI
        k = smoothstep(0.02, 0.20, v[:, 2])
        idx = np.tile(np.array([BI['body'], BI['footL']]), (len(v), 1))
        b.bind_part(ob, weights=(idx, np.stack([k, 1 - k], axis=1)))


class Strapped(Patient):
    """The one that was there before ours: years in the same jacket. Its face is the rocker's (the picture passes from the
    one's eye to the other's), its neck is rubbed raw by the collar, its feathers are grey and stuck together."""

    def __init__(self, parent=None):
        import shots
        from .jacket import BOUND_SHAPE, OldJacket
        self.ward = dict(filth=0.62, face=SPECS['rocker']['seed'], broken=0.0, missing=0.0, slops=0.55, matted=0.7,
                         bald=(('neck', (0.30, 0.5, 0.10)), ('neck', (0.52, -1.5, 0.07)), ('head', (-0.040, 0.016, 0.026), 0.014)))
        self.irons, self.chain_ob, self.cloth_key = {}, None, None
        Pelican.__init__(self, 'strapped', pose=motion.strapped(shots.T['eye_match'])['pose'], garment=OldJacket, beak_strap=True,
                         seed=29, scruff=1.8, closeup=True, shape=BOUND_SHAPE, tip_drip=False, parent=parent)
        self._raw()
        self._pins()
        self._matted(self.ward['matted'])
        self._foul()
        self._last_M = None
        self.pose()


def build(name, lod=0, parent=None):
    if name == 'strapped':
        return Strapped(parent)
    return Patient(name, lod=lod, parent=parent, closeup=name == 'rocker')
