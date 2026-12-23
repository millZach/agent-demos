"""The rock St. Pelagia's stands on: jointed, bedded, undercut and wet, 26 m from sea to forecourt.

One continuous skin from the ground round the building, over the cliff head and down under the water. Its
relief is fracture, not noise: at four sizes the face is broken into jointed blocks, each pushed in or out and
tilted as a piece, with the joints between them eaten back. Boulders and stacks stand in the surf.
"""
import math

import bpy
import numpy as np

from . import geo, mats, site, sky


def blocks(s, z, cs, cz, seed, jitter=0.86, boxy=5.0):
    """Jointed blocks about cs by cz metres. Per point: a per-block random number, the offset from the block's
    centre (block sizes), and how far the point is from the nearest joint (0 at the joint)."""
    u, v = s / cs, z / cz
    row = np.floor(v)
    u = u + (row % 2) * 0.37                                  # courses break joint
    iu, iv = np.floor(u).astype(np.int64), row.astype(np.int64)
    d1, d2 = np.full(len(u), 9.0), np.full(len(u), 9.0)
    ident = np.zeros(len(u), np.int64)
    ou, ov = np.zeros(len(u)), np.zeros(len(u))
    zero = np.zeros_like(iu)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cu, cv = iu + a, iv + b
            ju = cu + 0.5 + (geo._hash(cu, cv, zero, seed) - 0.5) * jitter
            jv = cv + 0.5 + (geo._hash(cu, cv, zero, seed + 1) - 0.5) * jitter * 0.8
            du, dv = u - ju, v - jv
            d = (np.abs(du) ** boxy + np.abs(dv) ** boxy) ** (1 / boxy)
            first = d < d1
            d2 = np.where(first, d1, np.minimum(d2, d))
            ident = np.where(first, (cu * 73856093) ^ (cv * 19349663), ident)
            ou, ov = np.where(first, du, ou), np.where(first, dv, ov)
            d1 = np.where(first, d, d1)
    zero = np.zeros_like(ident)
    h = [geo._hash(ident & 0xFFFFFFF, zero, zero, seed + 10 + k) for k in range(4)]
    return h, ou, ov, d2 - d1


def relief(s, z, p):
    """Metres the face stands proud at arc length s and height z (p: the 3D points, for the noise)."""
    ws = s + (geo.fbm(p, 0.13, 3, 401) - 0.5) * 9.0 + (geo.fbm(p, 0.9, 3, 402) - 0.5) * 1.3
    wz = z + 0.10 * s * np.sin(s * 0.013 + 1.0) * 0.35 + (geo.fbm(p, 0.17, 3, 403) - 0.5) * 6.0 \
        + (geo.fbm(p, 1.1, 3, 404) - 0.5) * 0.8
    out = np.zeros(len(s))
    crack = np.zeros(len(s))
    for cs, cz, amp, tilt, gap, seed in ((15.0, 17.0, 4.6, 1.1, 0.10, 11), (5.6, 7.0, 2.0, 0.85, 0.09, 23),
                                         (2.1, 2.5, 0.78, 0.38, 0.09, 37), (0.80, 0.72, 0.24, 0.13, 0.10, 51)):
        h, ou, ov, e = blocks(ws, wz, cs, cz, seed)
        out += (h[0] - 0.5) * amp + (h[1] - 0.5) * tilt * ou * 2 + (h[2] - 0.62) * tilt * ov * 2
        cut = 1 - geo.smoothstep(0.0, gap, e)
        out -= cut * amp * 0.20 * (0.3 + 1.2 * h[3])
        crack = np.maximum(crack, cut)
    # beds of harder and softer rock
    bed = wz / 1.9 + geo.noise(p, 0.11, 408) * 2.0
    i = np.floor(bed).astype(np.int64)
    f = bed - i
    hard = lambda k: geo._hash(k, k * 0, k * 0, 77)
    step = geo.smoothstep(0.86, 1.0, f)
    out += ((hard(i) * (1 - step) + hard(i + 1) * step) - 0.5) * 1.35
    # gullies running the full height
    gul = np.abs(geo.fbm(np.stack([ws * 0.034, wz * 0.030], axis=1), 1.0, 3, 409) - 0.5) * 2
    out -= 5.2 * np.exp(-(gul / 0.060) ** 2) * (0.35 + 0.95 * geo.noise(p, 0.15, 412))
    out += (geo.fbm(p, 2.6, 4, 410, 0.6) - 0.5) * 0.36
    return out, crack


def ground(x, y):
    """Height of the bare ground round the building and forecourt."""
    p = np.stack([x, y], axis=1)
    away = np.maximum(np.maximum(np.abs(x) - 53.0, np.maximum(-1.0 - y, y - 38.0)), 0)
    fc = site.FORECOURT
    paved = np.maximum(np.maximum(np.abs(x) - fc['x'] - 0.3, 0), np.maximum(fc['y0'] - 0.3 - y, 0))
    away = np.minimum(away, np.where(y < 0, paved, away))
    k = geo.smoothstep(0.0, 7.0, away)
    h = (geo.fbm(p, 0.07, 5, 421) - 0.42) * 7.0 * k
    ridge = 1 - np.abs(geo.fbm(p, 0.10, 4, 422) - 0.5) * 2
    h += (ridge ** 4) * 1.6 * k
    h += (geo.fbm(p, 0.9, 4, 423) - 0.5) * 0.55 * geo.smoothstep(0.0, 1.6, away)
    h = np.maximum(h, -0.5 * k)
    # broken bedrock: slabs that have lifted, dropped and tilted, with cracks between
    q3 = np.stack([x, y, x * 0], axis=1)
    wx, wy = x + (geo.fbm(q3, 0.4, 3, 424) - 0.5) * 3.0, y + (geo.fbm(q3, 0.4, 3, 425) - 0.5) * 3.0
    a, b = wx * 0.86 + wy * 0.51, wy * 0.86 - wx * 0.51
    bare = geo.smoothstep(1.5, 9.0, away) * geo.smoothstep(0.40, 0.56, geo.fbm(q3, 0.09, 3, 426) + 0.10 * k)
    for cs, cz, amp, tilt, seed in ((4.6, 3.1, 1.25, 0.55, 61), (1.5, 1.1, 0.42, 0.22, 62), (0.55, 0.42, 0.13, 0.08, 63)):
        r, ou, ov, e = blocks(a, b, cs, cz, seed)
        h = h + bare * ((r[0] - 0.45) * amp + (r[1] - 0.5) * tilt * ou * 2 + (r[2] - 0.5) * tilt * ov * 2 - (1 - geo.smoothstep(0.0, 0.10, e)) * amp * 0.30)
    return -0.24 + np.maximum(h, -0.9 * k)


@mats.cached
def rock():
    t = mats.Tree('rock3')
    geom = t.n('NewGeometry')
    pos = geom.outputs['Position']
    nz = t.n('SeparateXYZ', None, Vector=geom.outputs['Normal']).outputs['Z']
    z = t.n('SeparateXYZ', None, Vector=pos).outputs['Z']
    crack = t.attr('crack').outputs['Fac']
    S = site.SEA
    big = t.noise(pos, 0.16, 7.0, 0.66)
    base = t.mix(t.ramp(big, 0.34, 0.66), (0.040, 0.038, 0.037), (0.108, 0.092, 0.074))
    band = t.noise(t.vmath('MULTIPLY', pos, (0.05, 0.05, 0.95)), 1.0, 6.0, 0.62)
    base = t.mix(t.ramp(band, 0.45, 0.62), base, t.vmath('MULTIPLY', base, (1.55, 1.42, 1.28)))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 3.2, 8.0, 0.72), 0.28, 0.72, 0.52, 1.48))
    base = t.vmath('MULTIPLY', base, t.ramp(t.noise(pos, 24.0, 5.0, 0.7), 0.28, 0.72, 0.70, 1.28))
    # black seepage, rust from the drains, and lime under the walls
    run = t.noise(t.vmath('MULTIPLY', pos, (0.85, 0.85, 0.055)), 1.0, 6.0, 0.62)
    base = t.mix(t.math('MULTIPLY', t.ramp(run, 0.55, 0.66), 0.80), base, (0.012, 0.013, 0.012))
    rust = t.math('MULTIPLY', t.ramp(run, 0.36, 0.30), t.ramp(t.noise(pos, 0.31, 4.0), 0.52, 0.60))
    base = t.mix(t.math('MULTIPLY', rust, 0.55), base, (0.105, 0.040, 0.013))
    # generations of seabirds on every ledge
    perch = t.math('MULTIPLY', t.ramp(nz, 0.30, 0.72), t.ramp(t.noise(pos, 0.42, 5.0, 0.6), 0.52, 0.64))
    drip = t.math('MULTIPLY', t.ramp(t.noise(t.vmath('MULTIPLY', pos, (3.1, 3.1, 0.16)), 1.0, 5.0, 0.66), 0.585, 0.66),
                  t.ramp(t.noise(pos, 0.24, 4.0), 0.50, 0.60))
    guano = t.math('MULTIPLY', t.math('MAXIMUM', perch, drip),
                   t.math('MULTIPLY', t.ramp(z, S + 7.0, S + 13.0), t.ramp(z, -1.6, -3.4)))
    base = t.mix(t.math('MULTIPLY', guano, 0.70), base, (0.33, 0.32, 0.28))
    lichen = t.math('MULTIPLY', t.ramp(t.noise(pos, 1.3, 12.0, 0.78), 0.54, 0.60), t.ramp(z, S + 9.0, S + 15.0))
    base = t.mix(t.math('MULTIPLY', lichen, 0.75), base, (0.085, 0.090, 0.050))
    # turf and mud on top
    soil = t.math('MULTIPLY', t.ramp(nz, 0.78, 0.93), t.ramp(z, -2.4, -1.1))
    soil = t.math('MULTIPLY', soil, t.ramp(t.noise(pos, 0.7, 7.0, 0.7), 0.30, 0.44))
    base = t.mix(soil, base, t.mix(t.noise(pos, 5.0, 6.0, 0.7), (0.016, 0.014, 0.008), (0.060, 0.050, 0.022)))
    # weed and the wet, black splash zone
    level = t.math('ADD', z, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(pos, 0.45, 5.0), 0.5), 5.0))
    weed = t.ramp(level, S + 2.6, S + 5.2, 1.0, 0.0)
    base = t.mix(weed, base, t.mix(t.noise(pos, 2.2, 7.0, 0.7), (0.004, 0.006, 0.003), (0.024, 0.028, 0.008)))
    base = t.mix(t.math('MULTIPLY', crack, 0.75), base, (0.006, 0.006, 0.006))
    splash = t.ramp(level, S + 4.0, S + 15.0, 1.0, 0.0)
    wet = t.ramp(t.noise(pos, 0.9, 6.0), 0.36, 0.62, 0.20, 0.62)
    wet = t.math('MULTIPLY', wet, t.ramp(splash, 0.0, 1.0, 1.0, 0.34))
    n1 = t.bump(t.noise(pos, 1.9, 8.0, 0.70), 0.30, 0.75)
    cracks = t.voronoi(t.vmath('ADD', t.vmath('MULTIPLY', pos, (1.0, 1.0, 1.5)),
                               t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=1.4).outputs['Color'], (0.9, 0.9, 0.9))),
                       1.9, 'DISTANCE_TO_EDGE')
    n2 = t.bump(t.ramp(cracks, 0.0, 0.06), 0.045, t.math('MULTIPLY', 0.8, t.math('SUBTRACT', 1.0, t.ramp(z, -4.0, -1.2))), n1)
    n3 = t.bump(t.noise(pos, 19.0, 5.0, 0.68), 0.022, 0.8, n2)
    p = t.principled(Base_Color=base, Roughness=wet, Normal=n3, Specular_IOR_Level=0.5)
    t.surface(sky.fogged(t, p, 0.0040, 30.0))
    return t.m


def build(root, detail='full'):
    from . import island
    big = detail == 'full'
    na = 3400 if big else 900
    th = np.linspace(math.pi / 2, math.pi / 2 + geo.TAU, na, endpoint=False)     # the seam is at the back
    ro = site.edge(th)
    R0 = 57.0
    s = (th - math.pi / 2) * R0
    # the seam: fade the relief to a common value either side of it
    seam = geo.smoothstep(0.0, 0.05, np.minimum(th - math.pi / 2, math.pi / 2 + geo.TAU - th))
    # ---- the face
    nz = 300 if big else 80
    zz = np.concatenate([np.linspace(0, -1.2, 10, endpoint=False), np.linspace(-1.2, site.SEA - 5.0, nz)])
    rows = []
    cr = []
    top_r = None
    for i, z in enumerate(zz):
        # the plan of the face changes on the way down, or every buttress would hang like a curtain
        q = np.stack([s * 0.050, np.full(na, z * 0.085)], axis=1)
        w = geo.smoothstep(-1.5, -9.0, z) * (1 - 0.65 * geo.smoothstep(site.SEA + 7.0, site.SEA, z))
        ro = site.edge(th + ((geo.fbm(q, 1.0, 4, 433) - 0.5) * 0.44 * w) * seam)
        base = np.stack([site.CENTRE[0] + ro * np.cos(th), site.CENTRE[1] + ro * np.sin(th), np.full(na, z)], axis=1)
        d, c = relief(s, np.full(na, z), base)
        d *= seam
        k = 0.42 + 0.58 * geo.smoothstep(-0.1, -3.0, z)
        depth = -z / (-site.SEA)
        out = 0.8 * depth + 4.8 * max(0.0, depth - 0.45) ** 2 * 2.0                # battered, splayed at the foot
        notch = -2.0 * math.exp(-((z - (site.SEA + 2.2)) / 1.7) ** 2)              # the sea has cut under it
        r = ro + d * k + out + notch
        zj = z + (geo.fbm(base, 0.5, 3, 431) - 0.5) * 1.0 * min(1.0, -z / 1.0)
        rows.append(np.stack([site.CENTRE[0] + r * np.cos(th), site.CENTRE[1] + r * np.sin(th), zj], axis=1))
        cr.append(c * k)
        if i == 0:
            top_r = r
    # ---- the top, in rings out to the same edge
    nt = 150 if big else 50
    f = np.linspace(0.0, 1.0, nt, endpoint=False) ** 0.75
    tops, tc = [], []
    drop = 0.0
    for q in f:
        r = top_r * max(q, 0.02)
        x, y = site.CENTRE[0] + r * np.cos(th), site.CENTRE[1] + r * np.sin(th)
        h = ground(x, y)
        brink = geo.smoothstep(4.5, 0.0, top_r - r)
        h = h * (1 - brink) + brink * (-0.35 + (geo.fbm(np.stack([x, y], axis=1), 0.7, 4, 432) - 0.5) * 0.9 + 0.55 * (h + 0.24))
        tops.append(np.stack([x, y, h], axis=1))
        tc.append(np.zeros(na))
    rows[0][:, 2] = tops[-1][:, 2] - 0.05
    for j in range(1, 10):                                                        # round the brink over
        rows[j][:, 2] = np.minimum(rows[j][:, 2], rows[j - 1][:, 2] - 0.05)
    v = np.concatenate(tops + rows)
    c = np.concatenate(tc + cr)
    n = nt + len(zz)
    ob = geo.mesh_obj('rock', v, geo.grid_faces(n, na, wrap_v=True, flip=True), mat=rock(), parent=root, rest=False,
                      attrs={'crack': (c, 'FLOAT')})
    ob.data.set_sharp_from_angle(angle=math.radians(38))

    # ---- stacks and boulders in the surf, and loose rock along the head
    rng = np.random.default_rng(77)
    stones = [island._stone_mesh(800 + i, 46 if big else 14, rock()) for i in range(10)]

    def stone(loc, scale, rz, tilt=0.35):
        island._place('boulder', stones[rng.integers(len(stones))], loc, scale,
                      (rng.normal(0, tilt), rng.normal(0, tilt), rz), root)

    for _ in range(420):
        a = rng.uniform(-math.pi, math.pi)
        r = float(site.edge(a)) + 3.5 + abs(rng.normal(0.0, 3.4))
        k = 0.7 + 3.4 * rng.random() ** 3.2
        stone((site.CENTRE[0] + r * math.cos(a), site.CENTRE[1] + r * math.sin(a), site.SEA + rng.uniform(-0.7, 0.45) * k),
              (k * rng.uniform(0.9, 1.7), k, k * rng.uniform(0.6, 1.1)), rng.uniform(0, 6.3))
    for (x, y, h) in ((-34.0, -44.0, 9.0), (-41.0, -40.0, 5.0), (39.0, -47.0, 12.0), (46.0, -40.0, 6.0), (78.0, -16.0, 15.0),
                      (84.0, 4.0, 7.0), (20.0, -43.0, 3.2), (-16.0, -45.0, 2.4), (-70.0, 52.0, 13.0), (66.0, 62.0, 16.0)):
        z, k = site.SEA - 2.0, h * 0.62 + 1.2
        while z < site.SEA + h:
            for _ in range(2):
                stone((x + rng.normal(0, k * 0.14), y + rng.normal(0, k * 0.14), z),
                      (k * rng.uniform(0.85, 1.2), k * rng.uniform(0.8, 1.1), k * rng.uniform(0.7, 1.0)), rng.uniform(0, 6.3), 0.16)
            z += k * 0.34
            k = max(k * rng.uniform(0.80, 0.92), 0.9)
    fc = site.FORECOURT
    placed = 0
    while placed < 420:
        a = rng.uniform(-math.pi, math.pi)
        r = float(site.edge(a)) - rng.gamma(1.6, 3.0) - 0.4
        x, y = site.CENTRE[0] + r * math.cos(a), site.CENTRE[1] + r * math.sin(a)
        if (abs(x) < 54 and -1.5 < y < 39) or (abs(x) < fc['x'] + 0.6 and fc['y0'] - 0.5 < y < 0):
            continue
        k = 0.25 + 1.5 * rng.random() ** 4
        h = float(ground(np.array([x]), np.array([y]))[0])
        stone((x, y, h + 0.05 * k), (k * rng.uniform(0.9, 1.7), k, k * rng.uniform(0.5, 0.9)), rng.uniform(0, 6.3), 0.25)
        placed += 1
    return ob
