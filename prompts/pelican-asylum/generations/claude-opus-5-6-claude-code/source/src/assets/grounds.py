"""What stands round the asylum, version 3: the paved forecourt, the fence, a heap of the bicycles they were
brought in on, the numbered graves, dead trees and grass, and the old granite lighthouse on its own stack."""
import math

import bpy
import numpy as np

import shots

from . import bike, cliff, geo, island, mats, site, sky
from .geo import Builder, V, norm
from .island import block, isle_glass_mat, isle_masonry, isle_surf, revolve, rod, serif, sweep, _glow
from .props import light

GROUND, GY = site.GROUND, shots.GATE_Y
IRON = (0.012, 0.011, 0.011)


def height(x, y):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    return cliff.ground(x, y)


# ------------------------------------------------------------------ paving

def cobbles(root, big):
    fc = site.FORECOURT
    rng = np.random.default_rng(41)
    pos, size, col = [], [], []

    def row(y, d, x0, x1, lo, hi, tint):
        x = np.cumsum(np.r_[x0 + rng.uniform(-0.1, 0.0), rng.uniform(lo, hi, int((x1 - x0) / lo) + 2)])
        w = np.diff(x)
        c = x[:-1] + w / 2
        ok = c < x1
        c, w = c[ok], w[ok]
        pos.append(np.stack([c, np.full(len(c), y + d / 2)], axis=1))
        size.append(np.stack([w - 0.013, np.full(len(c), d - 0.013)], axis=1))
        col.append(np.tile(tint, (len(c), 1)) * rng.uniform(0.5, 1.5, (len(c), 1)) * np.where(rng.random((len(c), 1)) < 0.12, (1.4, 0.9, 0.7), 1.0))

    y = fc['y0'] + 0.55
    while y < 0.75:
        d = rng.uniform(0.115, 0.15)
        row(y, d, -fc['x'] + 0.4, fc['x'] - 0.4, 0.13, 0.24, V(0.052, 0.049, 0.045))
        y += d
    p, s, c = np.concatenate(pos), np.concatenate(size), np.concatenate(col)
    x, y = p[:, 0], p[:, 1]
    flags = GY + 0.30
    keep = ~((np.abs(x) < 1.24) & (y > flags) & (y < -0.9))
    keep &= ~((np.abs(np.abs(x) - 1.75) < 0.45) & (np.abs(y - GY) < 0.45)) & ~((np.abs(x) > 2.1) & (np.abs(y - GY) < 0.22))
    keep &= ~((np.abs(x) < 3.9) & (y > -0.45)) & ~((np.abs(np.abs(x) - 3.2) < 0.55) & (y > -1.5))
    lost = geo.fbm(p, 0.32, 4, 611)                                      # where the setts have been washed out
    keep &= ~((lost > 0.645) & (np.hypot(x, y + 9.4) > 3.2) & (np.abs(x) > 1.6))
    p, s, c = p[keep], s[keep], c[keep]
    # worn flags from the gate to the door
    fp, fs = [], []
    y, k = flags, 0
    while y < -0.95:
        d = min(rng.uniform(0.45, 0.75), -0.9 - y)
        xx = -1.22
        for w in ((0.78, 0.86, 0.80) if k % 2 else (1.12, 0.58, 0.74)):
            fp.append((xx + w / 2, y + d / 2))
            fs.append((w - 0.016, d - 0.016))
            xx += w
        y += d
        k += 1
    nf = len(fp)
    p, s = np.vstack([fp, p]), np.vstack([fs, s])
    c = np.vstack([V(0.085, 0.078, 0.066) * rng.uniform(0.7, 1.25, (nf, 1)), c])
    n = len(p)
    flag = np.arange(n) < nf
    near = (np.hypot(p[:, 0], p[:, 1] + 9.0) < 9.5) & big
    for part, m in ((near, 6), (~near, 4)):
        idx = np.flatnonzero(part)
        if not len(idx):
            continue
        g = np.linspace(-1, 1, m)
        u, w = [q.ravel() for q in np.meshgrid(g, g, indexing='ij')]
        q = len(idx)
        sg = lambda t: np.sign(t) * np.abs(t) ** 0.55                    # crowd the grid toward the edges
        hx, hy = s[idx, 0:1] / 2, s[idx, 1:2] / 2
        X, Y = sg(u)[None] * hx, sg(w)[None] * hy
        # rounded plan, domed worn tread, chipped arris
        rad = np.minimum(np.minimum(hx, hy) * 0.45, 0.05)
        ex, ey = np.maximum(np.abs(X) - (hx - rad), 0), np.maximum(np.abs(Y) - (hy - rad), 0)
        over = np.maximum(np.hypot(ex, ey) / rad, 1.0)
        X = np.sign(X) * (np.minimum(np.abs(X), hx - rad) + ex / over)
        Y = np.sign(Y) * (np.minimum(np.abs(Y), hy - rad) + ey / over)
        edge = np.maximum(np.abs(u), np.abs(w))[None]
        Z = -np.where(flag[idx, None], 0.004, 0.011) * edge ** 4 - 0.004 * edge * rng.random((q, m * m)) + rng.normal(0, 0.0011, (q, m * m))
        Z += rng.normal(0, 0.020, (q, 1)) * X * np.where(flag[idx, None], 0.4, 1.0) + rng.normal(0, 0.020, (q, 1)) * Y
        a = np.where(flag[idx], 0.006, 0.05) * rng.normal(0, 1, q)
        ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
        dip = -0.026 * geo.smoothstep(0.48, 0.66, geo.fbm(p[idx], 0.42, 3, 131))
        wreck = np.hypot(p[idx, 0] - shots.WRECK[0], (p[idx, 1] - shots.WRECK[1]) * 1.4)
        dip = np.minimum(dip, -0.017 * (1 - geo.smoothstep(0.7, 1.5, wreck)))
        dip = np.where(np.abs(p[idx, 0]) < 1.3, np.maximum(dip, -0.018), dip)
        rise = GROUND - 0.001 + dip + rng.normal(0, 0.003, q)
        rim = np.array([i * m for i in range(m - 1)] and
                       [(i, 0) for i in range(m - 1)] + [(m - 1, j) for j in range(m - 1)] + [(i, m - 1) for i in range(m - 1, 0, -1)]
                       + [(0, j) for j in range(m - 1, 0, -1)])
        rim = rim[:, 0] * m + rim[:, 1]
        P = np.stack([X * ca - Y * sa + p[idx, 0:1], X * sa + Y * ca + p[idx, 1:2], Z + rise[:, None]], axis=-1)
        low = P[:, rim].copy()
        low[..., 2] -= 0.065
        verts = np.concatenate([P, low], axis=1)
        quads = [tuple(f) for f in geo.grid_faces(m, m, flip=True)]
        # make sure the tread faces up
        f0 = quads[0]
        nz = np.cross(P[0][f0[1]] - P[0][f0[0]], P[0][f0[2]] - P[0][f0[0]])[2]
        if nz < 0:
            quads = [f[::-1] for f in quads]
        b, r = m * m, len(rim)
        quads += [(rim[k], b + k, b + (k + 1) % r, rim[(k + 1) % r]) for k in range(r)]
        tv = b + r
        ff = (np.array(quads)[None] + np.arange(q)[:, None, None] * tv).reshape(-1, 4)
        ob = geo.mesh_obj('cobbles', verts.reshape(-1, 3), ff, color=np.repeat(c[idx], tv, axis=0), mat=isle_masonry('cobble'),
                          parent=root, rest=False)
        ob.data.set_sharp_from_angle(angle=math.radians(50))
    # mud and grit between and under them, and the rain standing on it
    xs, ys = np.linspace(-fc['x'], fc['x'], 341 if big else 80), np.linspace(fc['y0'] + 0.3, 1.0, 251 if big else 60)
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    q = np.stack([gx.ravel(), gy.ravel()], axis=1)
    bed = GROUND - 0.030 + (geo.fbm(q, 2.2, 4, 613) - 0.5) * 0.030 + 0.014 * geo.smoothstep(0.62, 0.70, geo.fbm(q, 0.32, 4, 611))
    for name, z, mat, col_ in (('bed', bed, isle_surf('grit3', 0.55, 26.0, 0.014, moss=0.75), (0.018, 0.016, 0.011)),
                               ('puddles', np.full(len(q), island.WATER), island.isle_puddle_mat(), None)):
        ob = geo.mesh_obj(name, np.column_stack([q, z]), geo.grid_faces(len(xs), len(ys), flip=True),
                          color=None if col_ is None else np.tile(col_, (len(q), 1)), mat=mat, parent=root, rest=False)
        if name == 'puddles':
            ob.visible_shadow = False


# ------------------------------------------------------------------ walls and fence

def fence(root):
    """island._gate built the middle; this carries it out to the edge and down both sides, half fallen."""
    rng = np.random.default_rng(59)
    S, F, BALL = Builder(), Builder(), Builder()
    fc = site.FORECOURT
    tone = lambda: V(0.105, 0.097, 0.080) * rng.uniform(0.65, 1.2)

    def run(a, b, spikes=True, broken=0.0, tall=0.42):
        a, b = V(*a), V(*b)
        L = float(np.linalg.norm(b - a))
        d = (b - a) / L
        rot = np.stack([d, np.cross((0, 0, 1.0), d), (0, 0, 1.0)], axis=1)
        s = 0.0
        while s < L:
            w = min(rng.uniform(0.5, 0.9), L - s)
            c = a + d * (s + w / 2)
            down = geo.noise(np.array([[s * 0.24 + a[0], a[1]]]), 1.0, 77)[0] < broken
            block(S, c + (0, 0, tall * 0.36), (w - 0.012, 0.34, tall * 0.8), tone(), rot=rot, c=0.02)
            if not down:
                block(S, c + (0, 0, tall * 0.84), (w - 0.006, 0.42, tall * 0.22), tone(), rot=rot, c=0.025)
            s += w
        if not spikes:
            return
        s, k = 0.0, 0
        while s < L:
            c = a + d * s
            down = geo.noise(np.array([[s * 0.24 + a[0], a[1]]]), 1.0, 77)[0] < broken + 0.04
            post = k % 13 == 0
            top = (2.24 if post else 2.08) + rng.uniform(-0.015, 0.015)
            lean = d * rng.normal(0, 0.012) + np.cross((0, 0, 1.0), d) * (rng.normal(0, 0.02))
            if down:
                lean = lean + d * rng.normal(0, 0.35) + np.cross((0, 0, 1.0), d) * rng.normal(0, 0.5)
                top *= rng.uniform(0.35, 0.95)
            if not down or rng.random() < 0.45:
                e = c + lean + (0, 0, top)
                rod(F, c + (0, 0, tall), e, 0.030 if post else 0.014, V(0.030, 0.0135, 0.0065) * rng.uniform(0.6, 1.4) if rng.random() < 0.35 else IRON, 6)
                island._spear(F, e[0], e[1], e[2], IRON, 1.4 if post else 0.85)
            s += 0.17
            k += 1
        for z in (0.62, 1.86):
            s = 0.0
            while s < L - 0.4:
                e = min(s + 2.2, L)
                if geo.noise(np.array([[(s + e) / 2 * 0.24 + a[0], a[1]]]), 1.0, 77)[0] > broken + 0.03:
                    block(F, a + d * (s + e) / 2 + (0, 0, z), (e - s, 0.022, 0.040), IRON, rot=rot, c=0.006)
                s = e

    z = GROUND
    for sx in (-1, 1):
        run((sx * 13.0, GY, z), (sx * fc['x'], GY, z))
        run((sx * fc['x'], GY, z), (sx * fc['x'], 0.6, z), broken=0.20)
        run((sx * fc['x'], fc['y0'] + 0.3, z), (sx * fc['x'], GY - 0.6, z), broken=0.44, tall=0.75)
        for y in (GY, fc['y0'] + 0.3):                                  # corner piers
            for k in range(6):
                block(S, (sx * fc['x'], y, 0.22 + k * 0.45), (0.74, 0.74, 0.44), tone(), c=0.025)
            block(S, (sx * fc['x'], y, 2.90), (0.95, 0.95, 0.16), tone(), c=0.05)
            v, q = geo.ellipsoid((sx * fc['x'], y, 3.28), (0.30, 0.30, 0.33), nu=40, nv=56)
            v = v + (v - (sx * fc['x'], y, 3.28)) * (geo.fbm(v, 5.0, 4, 88)[:, None] - 0.5) * 0.30
            BALL.add(v, q, color=tone())
        run((sx * 0.9, fc['y0'] + 0.3, z), (sx * fc['x'], fc['y0'] + 0.3, z), spikes=False, broken=0.42, tall=0.95)
    from .asylum import stonework
    S.object('court_stone', stonework(), root, smooth=False)
    BALL.object('court_balls', stonework(), root)
    F.object('court_fence', isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6), root, smooth=False)


# ------------------------------------------------------------------ the bicycles

@mats.cached
def wreck_metal():
    t = mats.Tree('wreck')
    pos = t.n('TexCoord').outputs['Object']
    r = t.n('ObjectInfo').outputs['Random']
    where = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('CombineXYZ', None, X=r, Y=r, Z=r).outputs[0], (17.0, 9.0, 5.0)))
    rust = t.mix(t.ramp(t.noise(where, 17.0, 6.0, 0.7), 0.34, 0.66), (0.018, 0.0075, 0.0045), (0.115, 0.040, 0.013))
    paint = t.mix(t.ramp(r, 0.45, 0.55), (0.012, 0.016, 0.020), (0.055, 0.010, 0.008))
    left = t.ramp(t.noise(where, 5.0, 8.0, 0.72), 0.56, 0.60)
    base = t.mix(left, rust, paint)
    h = t.math('ADD', t.noise(where, 60.0, 5.0, 0.7), t.math('MULTIPLY', left, 0.7))
    p = t.principled(Base_Color=base, Roughness=t.ramp(left, 0.0, 1.0, 0.72, 0.30), Metallic=t.ramp(left, 0.0, 1.0, 0.25, 0.0),
                     Normal=t.bump(h, 0.0012, 0.9))
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


def bicycles(root, big):
    if not big:
        return
    src = bike.build_bike(None, 'heap_src', 4)
    bpy.context.view_layer.update()
    vs, f4, f3, m4, m3, base = [], [], [], [], [], 0
    for ob in src.children_recursive:
        if ob.type != 'MESH' or ob.hide_render:
            continue
        me = ob.data
        n = len(me.vertices)
        v = np.empty(n * 3)
        me.vertices.foreach_get('co', v)
        M = np.array(ob.matrix_world)
        vs.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        tyre = any('rubber' in (m.name if m else '') for m in me.materials)
        size = np.empty(len(me.polygons), int)
        me.polygons.foreach_get('loop_total', size)
        start = np.empty(len(me.polygons), int)
        me.polygons.foreach_get('loop_start', start)
        loop = np.empty(len(me.loops), int)
        me.loops.foreach_get('vertex_index', loop)
        q, t = start[size == 4], start[size == 3]
        f4.append(loop[q[:, None] + np.arange(4)] + base)
        f3.append(loop[t[:, None] + np.arange(3)] + base)
        m4.append(np.full(len(q), int(tyre)))
        m3.append(np.full(len(t), int(tyre)))
        base += n
    for ob in [*src.children_recursive, src]:
        bpy.data.objects.remove(ob)
    v = np.concatenate(vs)
    whole = geo.mesh_obj('wreck', v, np.concatenate(f4), np.concatenate(f3), mat=wreck_metal(), parent=root, rest=False)
    me = whole.data
    me.materials.append(isle_surf('perished', 0.75, 40.0, 0.004, mottle=0.6))
    if not me.color_attributes.get('col'):
        geo.set_attr(me, 'col', np.tile((0.012, 0.011, 0.010), (len(v), 1)), 'FLOAT_COLOR')
    idx = np.concatenate([np.concatenate(m4), np.concatenate(m3)]).astype(np.int32)
    if len(idx) == len(me.polygons):
        me.polygons.foreach_set('material_index', idx)
    bpy.data.objects.remove(whole)
    print('bicycle %d vertices, heaped' % len(v), flush=True)
    mid = (v.max(0) + v.min(0)) / 2
    rng = np.random.default_rng(1902)
    from mathutils import Euler, Matrix

    def drop(at, roll, yaw, pitch):
        ob = geo.link(bpy.data.objects.new('wreck', me), parent=root)
        R = Euler((roll, pitch, yaw), 'XYZ').to_matrix().to_4x4()
        ob.matrix_basis = Matrix.Translation(at) @ R @ Matrix.Translation(-mid)

    for cx, cy, n, wide, tall in ((-9.6, -9.9, 46, 2.7, 2.1), (10.8, -9.6, 22, 1.9, 1.2)):
        for i in range(n):
            f = i / n
            a = rng.uniform(0, 6.283)
            r = wide * (1 - f * 0.85) * math.sqrt(rng.random())
            z = GROUND + 0.28 + tall * f * (1 - 0.35 * r / wide)
            slope = 0.55 * r / wide
            drop((cx + r * math.cos(a), cy + r * 0.72 * math.sin(a), z), math.pi / 2 * rng.choice((-1, 1)) + rng.normal(0, 0.30) + slope * math.sin(a),
                 rng.uniform(0, 6.283), rng.normal(0, 0.22) + slope * math.cos(a))
    for x, z, s in ((-6.2, 0.62, 1), (-4.4, 0.60, -1), (5.4, 0.60, 1), (7.6, 0.62, -1)):       # left leaning on the railings
        drop((x, GY - 0.36, z), 0.22, 0.0 if s > 0 else math.pi, rng.normal(0, 0.03))


# ------------------------------------------------------------------ graves

def roman(n):
    out = ''
    for v, c in ((50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            out, n = out + c, n - v
    return out


def graves(root):
    rng = np.random.default_rng(113)
    S, T, D = Builder(), Builder(), Builder()
    num = 1
    for x0, x1, y0, y1 in ((19.5, 47.0, -21.0, -3.5), (-46.0, -19.5, -20.0, -3.5)):
        for y in np.arange(y1, y0, -2.35):
            for x in np.arange(x0, x1, 1.62):
                px, py = x + rng.normal(0, 0.14), y + rng.normal(0, 0.16)
                if site.shore(px, py) > -3.0 or rng.random() < 0.20:
                    num += 1
                    continue
                g = float(height(px, py)[0])
                lean = geo.rot_x(rng.normal(-0.04, 0.13)) @ geo.rot_y(rng.normal(0, 0.12)) @ geo.rot_z(rng.normal(0, 0.10))
                at = V(px, py, g - 0.08)
                w, h, d = rng.uniform(0.42, 0.58), rng.uniform(0.62, 1.05), rng.uniform(0.09, 0.14)
                tone = V(0.085, 0.080, 0.068) * rng.uniform(0.55, 1.35)
                if rng.random() < 0.22:                                 # a cross
                    for c, s in (((0, 0, h * 0.62), (0.15, d, h * 1.25)), ((0, 0, h * 0.86), (0.56, d, 0.15))):
                        block(S, at + lean @ V(*c), s, tone, rot=lean, c=0.02)
                else:
                    a = np.linspace(0, math.pi, 13)
                    top = h - w * 0.32
                    ol = np.array([(-w / 2, 0.0), (w / 2, 0.0), *[(w / 2 * math.cos(q), top + w * 0.32 * math.sin(q)) for q in a]])
                    n = len(ol)
                    v = np.concatenate([np.stack([ol[:, 0] * k, np.full(n, yy), ol[:, 1] * (1 - (1 - k) * 0.4)], axis=1)
                                        for yy, k in ((-d / 2, 0.93), (-d / 2 + 0.015, 1.0), (d / 2 - 0.015, 1.0), (d / 2, 0.93))])
                    q = geo.grid_faces(4, n, wrap_v=True)
                    cap = [(0, i, i + 1) for i in range(1, n - 1)] + [(3 * n, 3 * n + i + 1, 3 * n + i) for i in range(1, n - 1)]
                    S.add(v @ lean.T + at, q, cap, color=tone)
                if num < 90:
                    serif(T, roman(num), 0.15, at + lean @ V(0, -d / 2 - 0.002, h * 0.60), (0.006, 0.006, 0.005), right=tuple(lean[:, 0]), up=tuple(lean[:, 2]),
                          depth=0.004, max_width=w * 0.8)
                # the mound, sunk in the middle where the box gave way
                gu, gv = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 19), indexing='ij')
                rr = np.sqrt(np.clip(np.maximum(np.abs(gu), np.abs(gv)) ** 2 * 0.5 + (gu ** 2 + gv ** 2) * 0.5, 0, 2))
                mx, my = px + gu * 0.52, py - 1.12 + gv * 1.02
                rise = 0.20 * np.clip(1 - rr ** 2.6, 0, 1) - 0.17 * np.exp(-(gu / 0.45) ** 2 - ((gv - rng.uniform(-0.3, 0.3)) / 0.6) ** 2) * rng.random()
                q2 = np.stack([mx.ravel(), my.ravel()], axis=1)
                mz = height(mx.ravel(), my.ravel()) - 0.03 + rise.ravel() + (geo.fbm(q2, 3.5, 3, 641) - 0.5) * 0.09
                D.add(np.column_stack([q2, mz]), geo.grid_faces(11, 19, flip=True), color=V(0.030, 0.025, 0.015) * rng.uniform(0.6, 1.3))
                num += 1
    from .asylum import stonework
    S.object('graves', stonework(), root, smooth=False)
    D.object('mounds', isle_surf('grave_earth', 0.72, 24.0, 0.020, moss=0.8, mottle=0.7), root)
    T.object('grave_numbers', mats.vcol('gravecut', 0.9, 60.0, 0.001), root, smooth=False)


# ------------------------------------------------------------------ dead things

@mats.cached
def bark():
    t = mats.Tree('bark3')
    pos = t.n('NewGeometry').outputs['Position']
    ridg = t.noise(t.vmath('MULTIPLY', pos, (13.0, 13.0, 1.9)), 1.0, 7.0, 0.68, 0.6)
    base = t.mix(t.ramp(ridg, 0.36, 0.64), (0.012, 0.010, 0.008), (0.070, 0.062, 0.050))
    base = t.mix(t.math('MULTIPLY', t.ramp(t.noise(pos, 2.4, 9.0, 0.75), 0.54, 0.62), 0.6), base, (0.060, 0.068, 0.040))
    p = t.principled(Base_Color=base, Roughness=0.52, Normal=t.bump(ridg, 0.030, 0.9), Specular_IOR_Level=0.45)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


def tree(B, base, seed, h):
    """A thorn that grew in one wind and then died."""
    rng = np.random.default_rng(seed)
    wind = V(site.WINDV[0], site.WINDV[1], 0.0)

    def limb(p, d, r, L, level):
        n = 9 if level < 3 else 6
        pts, q, dd = [p], p.copy(), d.copy()
        curl = rng.normal(0, 0.16 + 0.05 * level, 3)
        for i in range(n):
            dd = norm(dd + curl * (0.6 + 0.8 * math.sin(i * 1.3 + seed)) + rng.normal(0, 0.13 + 0.03 * level, 3) + wind * (0.055 + 0.03 * level) + V(0, 0, 0.03))
            q = q + dd * L / n
            pts.append(q)
        pts = geo.catmull(np.array(pts), n * (4 if level < 2 else 2))
        f = np.linspace(0, 1, len(pts))
        rad = r * (1 - 0.48 * f)
        if level == 0:
            rad = rad * (1 + 1.1 * np.exp(-f * 11))
        if level < 3:
            rad = rad * (1 + 0.16 * (geo.noise(pts, 3.0, seed + level) - 0.5) * 2)
        if level >= 5:
            rad = r * (1 - 0.85 * f)
        v, qd, t = geo.tube(pts, rad, (16, 12, 9, 7, 5, 4, 3)[min(level, 6)])
        B.add(v, qd, t, color=(0.05, 0.045, 0.038))
        if level >= 6 or r < 0.004:
            return
        kids = (4, 4, 4, 3, 3, 2)[level]
        for k in range(kids):
            f0 = 1.0 if k == 0 else rng.uniform(0.35 if level else 0.45, 0.96)
            i = min(int(f0 * (len(pts) - 1)), len(pts) - 1)
            along = norm(pts[i] - pts[max(i - 1, 0)])
            side = norm(np.cross(along, rng.normal(0, 1, 3)))
            ang = rng.uniform(0.15, 0.5) if k == 0 else rng.uniform(0.6, 1.25)
            if level > 0 and rng.random() < 0.10:                       # snapped off
                continue
            limb(pts[i], norm(along * math.cos(ang) + side * math.sin(ang)), rad[i] * (0.85 if k == 0 else rng.uniform(0.45, 0.68)),
                 L * rng.uniform(0.62, 0.86), level + 1)

    base = V(*base)
    limb(base - (0, 0, 0.3), norm(V(0.10, 0.05, 1.0)), h * 0.050, h * 0.36, 0)
    for k in range(6):                                                  # roots
        a = k * 1.05 + rng.uniform(-0.3, 0.3)
        e = base + V(math.cos(a), math.sin(a), 0) * h * rng.uniform(0.10, 0.20)
        e[2] = float(height(e[0], e[1])[0]) - 0.08
        v, q, t = geo.tube(geo.catmull([base + (0, 0, h * 0.035), (base + e) / 2 + (0, 0, h * 0.008), e], 14), np.linspace(h * 0.030, h * 0.007, 14), 9)
        B.add(v, q, t, color=(0.05, 0.045, 0.038))


def trees(root, big):
    B = Builder()
    for x, y, h, seed in ((-22.5, -7.0, 11.5, 3), (24.0, -12.5, 9.5, 8), (-36.0, -13.0, 8.0, 12), (43.0, -8.0, 8.5, 15), (13.2, -4.2, 7.5, 21),
                          (-12.6, -3.6, 8.6, 27))[:6 if big else 2]:
        tree(B, (x, y, float(height(x, y)[0]) if abs(x) > 17 else GROUND), seed, h)
    B.object('trees', bark(), root)


@mats.cached
def straw():
    t = mats.Tree('straw3')
    r = t.n('HairInfo').outputs['Random']
    f = t.n('HairInfo').outputs['Intercept']
    base = t.mix(r, (0.030, 0.028, 0.012), (0.115, 0.092, 0.045))
    base = t.mix(f, t.vmath('MULTIPLY', base, (0.35, 0.35, 0.35)), base)
    p = t.principled(Base_Color=base, Roughness=0.6)
    t.surface(sky.fogged(t, p, 0.0046, 18.0))
    return t.m


def grass(root, big):
    rng = np.random.default_rng(71)
    n = 420000 if big else 12000
    x, y = rng.uniform(-66, 66, n * 3), rng.uniform(-31, 30, n * 3)
    # it grows in tussocks
    p = np.stack([x, y], axis=1)
    k = geo.fbm(p, 0.35, 4, 621) + 0.35 * (geo.noise(p, 2.2, 622) - 0.5)
    near = np.exp(-np.maximum(-y - 2, 0) * 0.0) * (y < 2)
    ok = (k > 0.41) & (site.shore(x, y) < -0.8) & ~((np.abs(x) < 17.4) & (y > -24.5) & (y < 24)) & ~((np.abs(x) < 54.4) & (y > 0.2) & (y < 21.5)) \
        & ((near > 0) | (rng.random(n * 3) < 0.25))
    x, y, k = x[ok][:n], y[ok][:n], k[ok][:n]
    n = len(x)
    z = height(x, y)
    L = rng.uniform(0.10, 0.42, n) * (0.5 + 2.2 * np.clip(k - 0.41, 0, 0.3) / 0.3)
    a = rng.normal(site.WIND, 0.75, n)
    bend = rng.uniform(0.35, 1.0, n)
    f = np.linspace(0, 1, 5)[None]
    out = (bend * L)[:, None] * f ** 1.7
    pts = np.stack([x[:, None] + np.cos(a)[:, None] * out, y[:, None] + np.sin(a)[:, None] * out,
                    z[:, None] - 0.03 + L[:, None] * (f - 0.42 * bend[:, None] * f ** 2.2)], axis=-1)
    hc = bpy.data.hair_curves.new('grass')
    hc.add_curves([5] * n)
    hc.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    r = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', (rng.uniform(0.0014, 0.0034, n)[:, None] * (1 - 0.8 * f)).astype(np.float32).ravel())
    hc.materials.append(straw())
    geo.link(bpy.data.objects.new('grass', hc), parent=root)


# ------------------------------------------------------------------ the lighthouse

BEAM_L = 150.0


BEAM_R = lambda x: 0.42 + x * 0.0125                   # a lens throws it nearly parallel


@mats.cached
def beam_mat():
    """The lit air in the beam: thickest near the lamp, streaked by the rain falling through it."""
    t = mats.Tree('beam3')
    much = t.n('Value')
    much.name = 'BEAM'                                    # how much of it shows; outside.set_time sets it
    much.outputs[0].default_value = 1.0
    pos = t.n('TexCoord').outputs['Object']
    sep = t.n('SeparateXYZ', None, Vector=pos)
    x = t.math('ABSOLUTE', sep.outputs['X'])
    rad = t.math('ADD', 0.40, t.math('MULTIPLY', x, 0.0120))
    drop = t.math('ADD', sep.outputs['Z'], t.math('MULTIPLY', x, 0.045))
    r = t.math('DIVIDE', t.math('SQRT', t.math('ADD', t.math('MULTIPLY', sep.outputs['Y'], sep.outputs['Y']), t.math('MULTIPLY', drop, drop))), rad)
    core = t.math('POWER', t.math('MAXIMUM', t.math('SUBTRACT', 1.0, t.math('MULTIPLY', r, r)), 0.0), 1.7)
    clock = t.n('Value')
    clock.name = 'TIME'
    tm = clock.outputs[0]
    world = t.n('NewGeometry').outputs['Position']
    gone = t.n('CombineXYZ', None, X=t.math('MULTIPLY', tm, 4.0), Y=t.math('MULTIPLY', tm, 7.5), Z=0.0).outputs[0]
    air = t.ramp(t.noise(t.vmath('SUBTRACT', world, gone), 0.11, 3.0, 0.62), 0.32, 0.70, 0.30, 1.6)
    fell = t.n('CombineXYZ', None, X=t.math('MULTIPLY', tm, 3.5), Y=t.math('MULTIPLY', tm, 6.5), Z=t.math('MULTIPLY', tm, -9.0)).outputs[0]
    rods = t.ramp(t.noise(t.vmath('MULTIPLY', t.vmath('SUBTRACT', world, fell), (2.6, 2.6, 0.5)), 1.0, 2.0, 0.6), 0.42, 0.70, 0.55, 2.0)
    k = t.math('MULTIPLY', t.math('MULTIPLY', t.math('MULTIPLY', core, air), rods), 
               t.math('MULTIPLY', t.math('DIVIDE', 0.125, t.math('ADD', 1.0, t.math('MULTIPLY', x, 0.035))), t.math('MULTIPLY', much.outputs[0], t.ramp(x, 25.0, BEAM_L - 4.0, 1.0, 0.0))))
    t.volume(t.n('Emission', None, Color=(0.82, 0.88, 1.0, 1), Strength=k))
    t.m.cycles.emission_sampling = 'NONE'
    return t.m


def lighthouse(root, parts):
    rng = np.random.default_rng(1811)
    x, y = site.LIGHTHOUSE
    B, I, M = Builder(), Builder(), Builder()
    z0, z1 = -17.6, 14.6
    prof = lambda z: np.interp(z, (z0, z0 + 2.5, z0 + 9, z1 - 2, z1), (4.9, 3.95, 3.35, 2.42, 2.45))
    z, k = z0, 0
    while z < z1:
        h = 0.46
        r = float(prof(z + h / 2))
        n = int(geo.TAU * r / 0.86)
        for i in range(n):
            a = geo.TAU * (i + 0.5 * (k % 2)) / n
            red = 4.2 < z < 8.4 or -5.2 < z < -1.0
            old = geo.fbm(np.array([[a * 2.2, z * 0.42, 0.0]]), 1.0, 4, 83)[0]
            tone = V(0.090, 0.086, 0.076) * rng.uniform(0.7, 1.3)
            if old > 0.52:                                              # what is left of the paint
                tone = tone * 0.4 + (V(0.115, 0.018, 0.013) if red else V(0.23, 0.22, 0.19)) * 0.6
            rr = r - 0.20 + rng.normal(0, 0.012)
            block(B, (x + rr * math.cos(a), y + rr * math.sin(a), z + h / 2), (0.46, geo.TAU * r / n - 0.014, h - 0.014), tone,
                  rot=geo.rot_z(a), c=0.035 * rng.uniform(0.6, 1.5))
        z += h
        k += 1
    revolve(M, ((z0 - 1, 4.6), (z0, 4.55), *[(q, float(prof(q)) - 0.10) for q in np.linspace(z0 + 0.5, z1, 24)], (z1, 0.2)), (x, y), (0.040, 0.037, 0.030), 72)
    # windows, one with a light
    for z, a, lit in ((-10.5, -1.25, 0), (-3.4, -1.1, 0), (3.4, -1.3, 1), (9.6, -1.15, 0), (0.0, 0.2, 0)):
        r = float(prof(z))
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        c = V(x, y, z) + d * (r + 0.02)
        rot = np.stack([s, -d, (0, 0, 1.0)], axis=1)
        q = np.array([c + s * i * 0.32 + d * 0.05 + (0, 0, j) for i, j in ((-1, -0.62), (1, -0.62), (1, 0.62), (-1, 0.62))])
        geo.mesh_obj('lh_window', q, [(0, 1, 2, 3)], mat=_glow('lhwin3', (1.0, 0.55, 0.20), 1.4) if lit else mats.plain('lhdark', 0.002, 0.002, 0.002, 0.2),
                     parent=root, smooth=False, rest=False)
        for off, size in (((0, 0.72), (0.98, 0.34, 0.22)), ((0, -0.72), (1.02, 0.42, 0.18)), ((-0.42, 0), (0.20, 0.32, 1.3)), ((0.42, 0), (0.20, 0.32, 1.3))):
            block(B, c + s * off[0] + (0, 0, off[1]), size, V(0.10, 0.095, 0.082) * rng.uniform(0.8, 1.2), rot=rot, c=0.03)
    # gallery on corbels, lantern room, dome
    for k in range(20):
        a = geo.TAU * k / 20
        for zz, out, tall in ((z1 - 0.1, 0.55, 0.30), (z1 - 0.42, 0.32, 0.30)):
            block(B, (x + (2.45 + out / 2) * math.cos(a), y + (2.45 + out / 2) * math.sin(a), zz), (out + 0.3, 0.34, tall), V(0.095, 0.09, 0.078) * rng.uniform(0.7, 1.2), rot=geo.rot_z(a), c=0.04)
    revolve(B, ((z1 + 0.05, 1.0), (z1 + 0.05, 3.15), (z1 + 0.30, 3.22), (z1 + 0.34, 3.05), (z1 + 0.36, 1.0)), (x, y), (0.085, 0.080, 0.068), 64)
    g = z1 + 0.36
    for k in range(44):
        a = geo.TAU * k / 44
        if rng.random() < 0.12:
            continue
        p = (x + 3.0 * math.cos(a), y + 3.0 * math.sin(a))
        rod(I, (*p, g), (p[0] + rng.normal(0, 0.03), p[1] + rng.normal(0, 0.03), g + 1.15), 0.022, (0.045, 0.020, 0.010) if rng.random() < 0.4 else IRON, 6)
    for zz in (g + 0.6, g + 1.15):
        sweep(I, [(x + 3.0 * math.cos(a), y + 3.0 * math.sin(a), zz) for a in np.linspace(0, geo.TAU, 90)], 0.030, IRON, 6)
    R, t0, t1 = 1.65, g + 0.5, g + 3.4
    revolve(I, ((g, R + 0.12), (t0, R + 0.12), (t0 + 0.05, R)), (x, y), (0.030, 0.028, 0.026), 48)
    for k in range(16):
        a, b = geo.TAU * k / 16, geo.TAU * ((k + 8) % 16) / 16
        P = lambda q, zz: (x + R * math.cos(q), y + R * math.sin(q), zz)
        rod(I, P(a, t0), P(a, t1), 0.040, IRON, 8)
        rod(I, P(a, t0), P(a + geo.TAU / 16, (t0 + t1) / 2), 0.022, IRON, 6)     # diamond astragals
        rod(I, P(a + geo.TAU / 16, (t0 + t1) / 2), P(a, t1), 0.022, IRON, 6)
    for zz in (t0, (t0 + t1) / 2, t1):
        sweep(I, [(x + R * math.cos(a), y + R * math.sin(a), zz) for a in np.linspace(0, geo.TAU, 64)], 0.045, IRON, 8)
    revolve(I, ((t1, R + 0.35), (t1 + 0.12, R + 0.32), (t1 + 0.5, R * 0.92), (t1 + 0.95, R * 0.62), (t1 + 1.25, 0.28), (t1 + 1.32, 0.34), (t1 + 1.6, 0.36), (t1 + 1.75, 0.12), (t1 + 3.2, 0.015)),
            (x, y), (0.030, 0.036, 0.036), 48)
    from .asylum import stonework
    B.object('lighthouse', stonework(), root, smooth=False)
    M.object('lighthouse_core', isle_masonry('mortar'), root)
    I.object('lighthouse_iron', isle_surf('wrought', 0.38, 70.0, 0.0022, metal=0.65, streak=0.3, mottle=0.6), root, smooth=False)
    ring = [(x + (R - 0.03) * math.cos(a), y + (R - 0.03) * math.sin(a), zz) for zz in (t0, t1) for a in np.linspace(0, geo.TAU, 16, endpoint=False)]
    pane = geo.mesh_obj('lantern_glass', np.array(ring), geo.grid_faces(2, 16, wrap_v=True), mat=isle_glass_mat(), parent=root, smooth=False, rest=False)
    pane.visible_shadow = False
    zc = (t0 + t1) / 2
    # the lens: stacked prisms round the burner
    L = Builder()
    for q in np.linspace(-0.85, 0.85, 13):
        rr = 0.62 * math.sqrt(max(1 - (q / 1.05) ** 2, 0.05))
        revolve(L, ((zc + q - 0.055, rr * 0.92), (zc + q, rr), (zc + q + 0.055, rr * 0.92)), (x, y), (1, 1, 1), 32)
    lens = L.object('lens', _glow('lens3', (1.0, 0.90, 0.66), 32.0), root)
    lens.visible_shadow = lens.visible_diffuse = lens.visible_volume_scatter = False
    light('lantern_light', 'POINT', (x, y, zc), 1500.0, (1.0, 0.88, 0.62), root, size=0.45)
    pivot = geo.empty('beams', root)
    pivot.location = (x, y, zc)
    parts['beam'] = pivot
    parts['cones'] = []
    for sign in (1, -1):
        s = np.linspace(1.2, BEAM_L, 30)
        path = np.stack([s * sign, np.zeros(30), -s * 0.045], axis=1)
        v, q, tri = geo.tube(path, BEAM_R(s), 28)
        cone = geo.mesh_obj('beam%d' % sign, v, q, tri, mat=beam_mat(), parent=pivot, smooth=False, rest=False)
        cone.visible_shadow = cone.visible_diffuse = cone.visible_volume_scatter = False
        parts['cones'].append(cone)
        light('beam_spot%d' % sign, 'SPOT', (sign * 1.2, 0, 0), 260000.0, (0.90, 0.93, 1.0), pivot, target=(sign * 100.0, 0, -4.5), size=0.4,
              spot=math.radians(2.9), blend=0.7)
    # its stack
    stones = [island._stone_mesh(900 + i, 40, cliff.rock()) for i in range(6)]
    z, k = site.SEA - 3.0, 8.6
    while z < z0 + 0.4:
        for i in range(5):
            a = i * 1.256 + rng.uniform(-0.4, 0.4)
            island._place('lh_rock', stones[rng.integers(6)], (x + k * 0.42 * math.cos(a), y + k * 0.42 * math.sin(a), z),
                          (k * rng.uniform(1.0, 1.35), k * rng.uniform(0.9, 1.2), 4.2 * rng.uniform(0.8, 1.1)), (rng.normal(0, 0.12), rng.normal(0, 0.12), rng.uniform(0, 6.3)), root)
        z += 1.9
        k *= 0.93
