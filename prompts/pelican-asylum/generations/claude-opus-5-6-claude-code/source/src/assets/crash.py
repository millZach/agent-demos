"""What flies when it lands: puddle water in ropes and drops, mud, and bits of the bicycle, at shots.WRECK at the crash.

    c = Crash(parent)      c.update(seconds since the crash)      under 0 or over 60 there is nothing

Everything flies by formula, bounces and all, so any moment can be asked for alone. What is broken stays where it
comes to rest; the water and the mud are gone in a second and a half, all but the spatter.
"""
import math

import numpy as np

import shots

from . import geo, mats, site, sky
from .geo import Builder, V, norm

G = 9.81
AT = V(shots.WRECK[0], shots.WRECK[1], site.GROUND)
COMES = V(0.0, 1.0, 0.0)                              # the way it was going: north, so most of it goes on north and out sideways


@mats.cached
def mud():
    t = mats.Tree('crash_mud')
    pos = t.attr('rest').outputs['Vector']
    base = t.mix(t.noise(pos, 60.0, 5.0, 0.7), (0.012, 0.010, 0.007), (0.052, 0.041, 0.027))
    p = t.principled(Base_Color=base, Roughness=0.28, Normal=t.bump(t.noise(pos, 90.0, 5.0, 0.7), 0.002, 0.8), Specular_IOR_Level=0.5)
    t.surface(p)
    return t.m


def fly(p0, v0, age, floor, bounce, drag=0.0):
    """Where thrown things are after `age` seconds, how long they have been moving, and whether they lie still.
    p0, v0: (n, 3). floor: z they land on. bounce: share of the fall's speed kept at each landing (0: they stick)."""
    p, v = p0.copy(), v0.copy()
    left = np.full(len(p), float(age))
    still = np.zeros(len(p), bool)
    spin = np.zeros(len(p))
    for _ in range(7):
        up = v[:, 2]
        land = (up + np.sqrt(np.maximum(up * up + 2 * G * np.maximum(p[:, 2] - floor, 0), 0))) / G
        u = np.where(still, 0.0, np.minimum(left, land))
        p = p + v * u[:, None]
        p[:, 2] -= 0.5 * G * u * u
        hit = ~still & (left > land)
        spin += u
        v[:, 2] = np.where(hit, (G * land - up) * bounce, v[:, 2] - G * u)
        v[:, :2] = np.where(hit[:, None], v[:, :2] * 0.58, v[:, :2])
        left = left - u
        still |= hit & (v[:, 2] < 0.32)
        v[still] = 0.0
        if not (left > 1e-6).any():
            break
    p[:, 2] = np.maximum(p[:, 2], floor)
    return p, v, spin, still


class Crash:
    def __init__(self, parent):
        from .rain import Quads
        rng = np.random.default_rng(880)
        # ---- water, thrown out low in ragged fingers: ropes of it first, drops, and a haze of fine spray the air soon stops
        kinds = ((1500, 0.0022, 0.0050, 1.00, 0.050, 0.55), (5200, 0.0012, 0.0052, 1.10, 0.004, 0.55), (9000, 0.0006, 0.0011, 1.35, 0.0, 0.16))
        P, W, S, R, L, D = [], [], [], [], [], []
        for n, thin, thick, push, rope, slow in kinds:
            ang = rng.uniform(0, geo.TAU, n)
            finger = 0.30 + 1.55 * geo.smoothstep(0.38, 0.72, geo.noise(np.stack([np.cos(ang) * 4.4, np.sin(ang) * 4.4], axis=1), 1.0, 5))
            fast = rng.gamma(2.0, 1.15, n) * finger * push
            P.append(AT + np.stack([np.cos(ang), np.sin(ang), np.zeros(n)], axis=1) * rng.uniform(0.05, 0.75, n)[:, None] * (1.0, 0.5, 1.0) + (0, 0, 0.01))
            W.append(np.stack([np.cos(ang) * fast, np.sin(ang) * fast, rng.gamma(2.2, 0.72, n) * (0.35 + 0.65 * finger)], axis=1) + COMES * 0.9)
            S.append(thin + (thick - thin) * rng.random(n) ** 3)
            R.append(rng.uniform(0.0, 0.040, n))
            L.append(rope * rng.uniform(0.3, 1.6, n))
            D.append(np.full(n, slow) * rng.uniform(0.7, 1.3, n))
        self.wp, self.wv = np.concatenate(P), np.concatenate(W)
        self.ws, self.ragged, self.rope, self.slow = (np.concatenate(q) for q in (S, R, L, D))
        self.q = Quads('crash_drops', len(self.ws), parent)
        # ---- mud: gouts that stick where they land
        self.mud = self._lumps('crash_mud', rng, 620, mud(), parent, lambda k: 0.0028 + 0.013 * k ** 4)
        n = 620
        ang = rng.uniform(0, geo.TAU, n)
        out = rng.gamma(2.2, 0.85, n)
        self.mp = AT + np.stack([np.cos(ang) * 0.4, np.sin(ang) * 0.25, 0 * ang + 0.01], axis=1)
        self.mv = np.stack([np.cos(ang) * out, np.sin(ang) * out, rng.gamma(2.6, 0.85, n)], axis=1) + COMES * 1.2
        # ---- the bicycle's own: spokes, links, glass, a bell, a pedal block, a lamp rim, chips of stone
        self.bits = self._broken(rng, parent)

    @staticmethod
    def _lumps(name, rng, n, mat, parent, size):
        v, q = geo.ellipsoid((0, 0, 0), (1, 1, 1), nu=6, nv=8)
        s = size(rng.random(n))[:, None, None] * rng.uniform(0.5, 1.4, (n, 1, 3))
        base = v[None] * (1 + rng.uniform(-0.28, 0.28, (n, len(v), 1))) * s
        faces = (np.asarray(q)[None] + np.arange(n)[:, None, None] * len(v)).reshape(-1, 4)
        ob = geo.mesh_obj(name, base.reshape(-1, 3), faces, mat=mat, parent=parent, rest=True)
        return ob, base, rng.normal(0, 9, (n, 3))

    def _broken(self, rng, parent):
        from .island import isle_glass_mat, isle_surf
        steel = isle_surf('crash_steel', 0.24, 90.0, 0.0006, metal=1.0, mottle=0.35)
        dark = isle_surf('crash_iron', 0.42, 90.0, 0.0010, metal=0.6, mottle=0.5)
        stone = isle_surf('crash_chip', 0.6, 60.0, 0.002, mottle=0.5)
        out = []

        def add(kind, n, make, mat, fast, bounce, thick, near=0.35):
            verts, faces, at = [], [], 0
            each = []
            for _ in range(n):
                B = Builder()
                make(B)
                v, c, f4, f3 = B.arrays()
                verts.append((v, c))
                faces.append((np.asarray(f4).reshape(-1, 4) + at, np.asarray(f3).reshape(-1, 3) + at))
                each.append(len(v))
                at += len(v)
            v = np.concatenate([a for a, _ in verts])
            ob = geo.mesh_obj('crash_' + kind, v, np.concatenate([a for a, _ in faces]), np.concatenate([b for _, b in faces]),
                              color=np.concatenate([c for _, c in verts]), mat=mat, parent=parent, smooth=False, rest=False)
            ang = rng.uniform(0, geo.TAU, n)
            r = rng.gamma(3.0, fast / 3.0, n)
            p0 = AT + np.stack([np.cos(ang) * near * rng.random(n) ** 0.5, np.sin(ang) * near * 0.4, rng.uniform(0.1, 0.8, n)], axis=1)
            v0 = np.stack([np.cos(ang) * r, np.sin(ang) * r, rng.uniform(0.8, 3.6, n)], axis=1) + COMES * 0.9
            axis = norm(rng.normal(0, 1, (n, 3)))
            out.append(dict(ob=ob, v=v, who=np.repeat(np.arange(n), each), p0=p0, v0=v0, axis=axis, rate=rng.uniform(6, 26, n), bounce=bounce, thick=thick,
                            yaw=rng.uniform(0, geo.TAU, n)))

        def spoke(B):
            L = rng.uniform(0.12, 0.30)
            bend = rng.normal(0, 0.05, 2)
            v, q, t = geo.tube(geo.catmull([(-L / 2, 0, 0), (0, bend[0], bend[1] * 0.2), (L / 2, 0, 0)], 8), 0.0011, 5)
            B.add(v, q, t, color=(0.42, 0.41, 0.38))

        def link(B):
            for y in (-0.004, 0.004):
                v, q = geo.box((0, y, 0), (0.017, 0.0016, 0.008))
                B.add(v, q, color=(0.05, 0.035, 0.022))

        def glass(B):
            m = rng.integers(3, 6)
            a = np.sort(rng.uniform(0, geo.TAU, m))
            r = rng.uniform(0.006, 0.026, m)
            top = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(m, 0.001)], axis=1)
            v = np.concatenate([top, top - (0, 0, 0.002)])
            B.add(v, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)],
                  [(0, i, i + 1) for i in range(1, m - 1)] + [(m, m + i + 1, m + i) for i in range(1, m - 1)], color=(0.8, 0.85, 0.8))

        def bell(B):
            a = np.linspace(0, math.pi / 2, 9)
            prof = np.stack([0.029 * np.cos(a), 0.020 * np.sin(a)], axis=1)
            th = np.linspace(0, geo.TAU, 20, endpoint=False)
            v = np.stack([np.outer(np.cos(th), prof[:, 0]), np.outer(np.sin(th), prof[:, 0]), np.tile(prof[:, 1], (20, 1))], axis=-1).reshape(-1, 3)
            B.add(v, geo.grid_faces(20, 9), color=(0.50, 0.48, 0.43)) if False else B.add(
                v, [(i * 9 + j, ((i + 1) % 20) * 9 + j, ((i + 1) % 20) * 9 + j + 1, i * 9 + j + 1) for i in range(20) for j in range(8)], color=(0.50, 0.48, 0.43))

        def pedal(B):
            for y in (-0.028, 0.028):
                v, q = geo.box((0, y, 0), (0.085, 0.022, 0.022))
                B.add(v, q, color=(0.016, 0.014, 0.012))
            v, q = geo.box((0, 0, 0), (0.012, 0.09, 0.012))
            B.add(v, q, color=(0.12, 0.10, 0.08))

        def rim(B):
            a = np.linspace(0, geo.TAU * 0.92, 40)
            v, q, t = geo.tube(np.stack([0.042 * np.cos(a), 0.042 * np.sin(a), 0.004 * np.sin(3 * a)], axis=1), 0.0042, 7)
            B.add(v, q, t, color=(0.40, 0.38, 0.33))

        def chip(B):
            v, q = geo.ellipsoid((0, 0, 0), rng.uniform(0.005, 0.020, 3), nu=4, nv=5)
            B.add(v * rng.uniform(0.7, 1.3, (len(v), 1)), q, color=V(0.075, 0.070, 0.062) * rng.uniform(0.6, 1.4))

        add('spokes', 16, spoke, steel, 2.0, 0.34, 0.0012)
        add('links', 11, link, dark, 1.6, 0.22, 0.004)
        add('glass', 70, glass, isle_glass_mat(), 2.6, 0.22, 0.0015)
        add('bell', 1, bell, steel, 1.9, 0.48, 0.001)
        add('pedal', 1, pedal, dark, 1.5, 0.30, 0.011)
        add('rim', 1, rim, steel, 2.4, 0.42, 0.005)
        add('chips', 90, chip, stone, 2.2, 0.36, 0.006)
        return out

    def update(self, since):
        on = -1e-6 <= since < 60.0
        young = on and since < 1.6
        for ob, show in [(self.q.ob, young), (self.mud[0], on), *((b['ob'], on) for b in self.bits)]:
            sky.put_away(ob, not show)
        if not on or (since > 4.0 and getattr(self, 'settled', False)):
            self.settled = self.settled if on and hasattr(self, 'settled') else False
            return
        self.settled = since > 4.0
        since = max(since, 0.0)
        if young:
            age = np.maximum(since - self.ragged, 0.0)[:, None]
            slow = self.slow[:, None]
            flat, up = self.wv * (1, 1, 0), self.wv * (0, 0, 1)
            fine = (slow < 0.3)                                            # spray hangs; the rest falls as it should
            fall = np.where(fine, 0.35, 1.0) * G
            p = self.wp + flat * slow * (1 - np.exp(-age / slow)) + up * np.where(fine, slow * 2 * (1 - np.exp(-age / slow / 2)), age) - V(0, 0, 0.5) * fall * age * age
            now = flat * np.exp(-age / slow) + up * np.where(fine, np.exp(-age / slow / 2), 1.0) - V(0, 0, 1) * fall * age
            now = now / 84.0 + norm(now) * (self.rope[:, None] * np.exp(-age / 0.16))      # ropes draw out, then break up
            import bpy
            cam = bpy.context.scene.camera
            eye = np.array(cam.location) if cam else V(-1.34, -16.4, 1.5)
            self.q.set(p, now, self.ws, np.where((p[:, 2] > site.GROUND - 0.01) & (since > self.ragged), 0.9 * (0.28 + 0.72 * geo.smoothstep(0.02, 0.20, since)), 0.0), eye)
        ob, base, spin = self.mud
        p, v, turned, still = fly(self.mp, self.mv, since, site.GROUND + 0.002, 0.0)
        a = turned[:, None, None] * 0.0 + base
        flat = np.where(still[:, None, None], (1.5, 1.5, 0.22), (1.0, 1.0, 1.0))
        geo.set_verts(ob, (a * flat + p[:, None]).reshape(-1, 3))
        for b in self.bits:
            p, v, turned, still = fly(b['p0'], b['v0'], since, site.GROUND + b['thick'], b['bounce'])
            ang = turned * b['rate']
            c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
            w, x = b['who'], b['v']
            # it tumbles about its own axis, and lies down flat as it comes to rest
            rest_ = geo.smoothstep(0.0, 0.25, np.where(still, since - turned, 0.0))[:, None]
            K = b['axis'][w]
            spun = x * c[w] + np.cross(K, x) * s[w] + K * np.sum(K * x, axis=1, keepdims=True) * (1 - c[w])
            cy, sy = np.cos(b['yaw'])[w], np.sin(b['yaw'])[w]
            lie = np.stack([x[:, 0] * cy - x[:, 1] * sy, x[:, 0] * sy + x[:, 1] * cy, x[:, 2]], axis=1)
            geo.set_verts(b['ob'], spun * (1 - rest_[w]) + lie * rest_[w] + p[w])
