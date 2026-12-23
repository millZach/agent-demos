"""Ball 8,192 / breaking: cuts the machine into broken pieces. Writes shapes.json (for the solver) and outlines.json (for the meshes).
Run: python fracture.py [out_dir]     needs shapely. Everything drum-local, metres."""
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import geo
from shapely.geometry import Polygon, MultiPolygon, Point, LineString
from shapely import affinity
RHO = dict(glass=2500., brass=8500., steel=7850.)

# ------------------------------------------------------------------ convex cells
def cut(P, p, d):
    """convex polygon P (n,2) ccw, line through p along d -> (left part, right part), either may be None"""
    s = (P - p) @ np.array([-d[1], d[0]]); out = []
    for sg in (1, -1):
        q = []; v = s * sg
        for i in range(len(P)):
            j = (i + 1) % len(P)
            if v[i] >= 0: q.append(P[i])
            if (v[i] > 0 > v[j]) or (v[i] < 0 < v[j]): q.append(P[i] + (P[j] - P[i]) * v[i] / (v[i] - v[j]))
        q = np.array(q)
        if len(q): q = q[np.linalg.norm(q - np.roll(q, 1, 0), axis=1) > 1e-7]
        out.append(q if len(q) >= 3 and area(q) > 1e-9 else None)
    return out
def area(P): x, y = P[:, 0], P[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
def rot(d, a): c, s = math.cos(a), math.sin(a); return np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
def ang(a, b): return math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)
def circle(R, n): t = np.arange(n) * 2 * math.pi / n; return np.stack([np.cos(t), np.sin(t)], 1) * R
def ray_at(O, p, d, t):
    """point on ray p + s d at distance t from O"""
    w = p - O; b = w @ d; c = w @ w - t * t; D = b * b - c
    if D < 0: return None
    s = -b + math.sqrt(D); return p + s * d if s >= 0 else None

class Fan:
    """cracks that run out from O, fork as they go, with cross cracks between them"""
    def __init__(self, O, disc, dirs, W, L, rng, skew=.32, longest=.090):
        self.O, self.W, self.L, self.rng, self.skew = np.array(O), W, L, rng, skew; self.cells = []; self.disc = disc; self.longest = longest
        n = len(dirs); dirs = sorted(dirs)
        for i in range(n):
            a, b = dirs[i], dirs[(i + 1) % n]; da, db = np.array([math.cos(a), math.sin(a)]), np.array([math.cos(b), math.sin(b)])
            c = cut(disc, self.O, da)[0]
            c = cut(c, self.O, db)[1] if c is not None else None
            if c is not None: self.wedge(c, (self.O, da), (self.O, db), 0)
    def wedge(self, c, A, B, depth, t0=0.):
        O, rng = self.O, self.rng; tmax = np.max(np.linalg.norm(c - O, axis=1)); tmin = np.min(np.linalg.norm(c - O, axis=1))
        t = max(tmin, .003, t0); k = rng.uniform(.8, 1.3)
        while t < tmax * .8 and depth < 7:
            a, b = ray_at(O, *A, t), ray_at(O, *B, t)
            if a is not None and b is not None and np.linalg.norm(a - b) > self.W(t) * k:
                g = max(ang(A[1], B[1]), math.radians(7)); u = rng.uniform(.36, .62)
                if rng.random() < .5: P, d = a, rot(A[1], g * u); left, right = cut(c, P, d); new = (P, d)
                else: P, d = b, rot(B[1], -g * u); left, right = cut(c, P, d); new = (P, d)
                if left is None or right is None: break
                t0, t1 = t * rng.uniform(1.12, 1.5), t * rng.uniform(1.12, 1.5); self.wedge(right, A, new, depth + 1, t0); self.wedge(left, new, B, depth + 1, t1); return
            t *= 1.04
        self.rungs(c)
    def rungs(self, c):
        O, rng = self.O, self.rng
        for _ in range(20):
            m = c.mean(0) - O; e = m / np.linalg.norm(m); s = (c - O) @ e; lo, hi = s.min(), s.max()
            L = self.L(lo) * rng.uniform(.72, 1.2)
            if hi - lo < min(L * 1.5, self.longest): break
            L = min(L, (hi - lo) * .62)
            a = rng.normal(0, self.skew); a = max(-.75, min(.75, a))
            far, near = cut(c, O + e * (lo + L), rot(np.array([e[1], -e[0]]), a))     # line across; left of (e rotated -90) = +e side
            if far is None or near is None: break
            if (near.mean(0) - O) @ e > (far.mean(0) - O) @ e: near, far = far, near
            self.cells.append(near); c = far
        self.cells.append(c)

# ------------------------------------------------------------------ true outlines, hulls, mass
def polys(g): return [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(q, Polygon) and q.area > 0]
def hull8(g, n=8):
    P = np.array(g.convex_hull.exterior.coords)[:-1]
    if area(P) < 0: P = P[::-1]
    while len(P) > 3:
        a, b = np.roll(P, 1, 0), np.roll(P, -1, 0); t = .5 * np.abs((P[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]) - (P[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]))
        i = int(np.argmin(t))
        if len(P) <= n and t[i] > 2e-8: break
        P = np.delete(P, i, 0)
    return P
def ring_moments(P):
    x, y = P[:, 0], P[:, 1]; X, Y = np.roll(x, -1), np.roll(y, -1); c = x * Y - X * y
    return np.array([c.sum() / 2, ((x + X) * c).sum() / 6, ((y + Y) * c).sum() / 6, ((x * x + x * X + X * X) * c).sum() / 12, ((y * y + y * Y + Y * Y) * c).sum() / 12,
                     ((x * Y + 2 * x * y + 2 * X * Y + X * y) * c).sum() / 24])
def moments(g):
    if isinstance(g, np.ndarray): g = Polygon(g)
    m = np.zeros(6)
    for q in polys(g):
        for r, sg in [(q.exterior, 1)] + [(h, -1) for h in q.interiors]:
            k = ring_moments(np.array(r.coords)[:-1]); m += sg * math.copysign(1, k[0]) * k
    return m
def body(prisms):
    """prisms: list of (shape, z0, z1, rho) -> volume, mass, com, inertia about the com"""
    M = 0; V = 0; S = np.zeros(3); Q = np.zeros((3, 3))
    for g, z0, z1, rho in prisms:
        A, Sx, Sy, Sxx, Syy, Sxy = moments(g); h = z1 - z0; z = (z0 + z1) / 2; zz = (z1**3 - z0**3) / 3
        V += A * h; M += rho * A * h; S += rho * np.array([Sx * h, Sy * h, A * h * z])
        Q += rho * np.array([[Sxx * h, Sxy * h, Sx * h * z], [Sxy * h, Syy * h, Sy * h * z], [Sx * h * z, Sy * h * z, A * zz]])
    c = S / M; Q -= M * np.outer(c, c); return V, M, c, np.trace(Q) * np.eye(3) - Q
def piece(name, mat, prisms, hulls, **more):
    V, M, c, I = body(prisms)
    return dict(name=name, mat=mat, volume=V, mass=M, com=c.tolist(), inertia=I.tolist(),
                prisms=[dict(poly=np.round(np.asarray(h), 7).tolist(), z0=a, z1=b) for h, a, b in hulls], **more)

def drop_small(region):
    """keep the big part of a cell that a hole or slot has cut apart"""
    return max(polys(region), key=lambda q: q.area)

def split_round(cells, centre, R, step):
    """cells that see more than `step` of a round hole get cuts running out from it"""
    out = []; centre = np.array(centre); C = Point(*centre).buffer(R, 64)
    for c in cells:
        g = Polygon(c); arc = LineString(C.exterior.coords).intersection(g)
        if arc.is_empty or arc.length < 1e-4: out.append(c); continue
        if g.contains(Point(*centre)): raise SystemExit('hole inside one cell')
        pts = np.concatenate([np.array(q.coords) for q in getattr(arc, 'geoms', [arc]) if hasattr(q, 'coords')]); v = pts - centre
        ref = v[len(v) // 2]; a = np.array([ang(ref, w) for w in v]); lo, hi = a.min(), a.max()
        n = int(math.ceil((hi - lo) / step)); todo = [c]
        for k in range(1, n):
            d = rot(ref / np.linalg.norm(ref), lo + (hi - lo) * (k + RNG.uniform(-.18, .18)) / n); nxt = []
            for q in todo: nxt += [w for w in cut(q, centre, d) if w is not None]
            todo = nxt
        out += todo
    return out

# ------------------------------------------------------------------ lid
START = geo.pol(.120, 0)
def bolt_xy(k): t = geo.THETA_GATE + math.radians((k + .5) * 30); return (geo.BOLT_CIRCLE * math.cos(t), geo.BOLT_CIRCLE * math.sin(t))
BOLT_HOLE_R = .0041
HUB_HOLE_R = .008         # shaft hole in the floor
PINNED = dict(L=222, F=167)  # the chosen crack patterns: piece names depend on them
def lid(seed, k=1.75):
    global RNG
    rng = RNG = np.random.default_rng(seed); O = np.array(START); disc = circle(geo.LID_R * 1.0005, 360)
    n0 = 9; base = np.arange(n0) * 2 * math.pi / n0 + rng.uniform(-.2, .2, n0) + rng.uniform(0, 6)
    W = lambda t: .0075 + .034 * k * min(1, max(0, t) / .27) ** .8
    L = lambda t: .0100 + .064 * min(1, max(0, t) / .17) ** 1.05
    cells = Fan(O, disc, base, W, L, rng).cells
    H = np.array(geo.pol(geo.PORT_RC, geo.PORT_PHI))
    out = []                                                       # one crack straight through the middle of the port, so no cell surrounds it
    for c in cells:
        if Polygon(c).contains(Point(*H)): out += [q for q in cut(c, H, rot((H - O) / np.linalg.norm(H - O), 1.2)) if q is not None]
        else: out.append(c)
    cells = split_round(out, H, geo.PORT_R, math.radians(48))
    for k in range(12):                                            # cracks run into the bolt holes
        b = np.array(bolt_xy(k)); out = []
        for c in cells:
            if Polygon(c).buffer(-.0005).contains(Point(*b)):
                d = rot((O - b) / np.linalg.norm(O - b), rng.normal(0, .5)); out += [q for q in cut(c, b, d) if q is not None]
            else: out.append(c)
        cells = out
    solid = Point(0, 0).buffer(geo.LID_R, 512).difference(Point(*H).buffer(geo.PORT_R, 96))
    for k in range(12): solid = solid.difference(Point(*bolt_xy(k)).buffer(BOLT_HOLE_R, 24))
    return cells, solid

# ------------------------------------------------------------------ floor
SLOT_W, GATE_SLOT = .0027, .0005
def lip_arc(n=200, b0=-.02, b1=geo.LIP_BETA + .02):
    c = geo.pol(geo.LIP_C_R, geo.PHI_ROOT)
    return [(c[0] + geo.LIP_R * geo.e_dir(geo.PHI_ROOT - b)[0], c[1] + geo.LIP_R * geo.e_dir(geo.PHI_ROOT - b)[1]) for b in np.linspace(b0, b1, n)]
def gate_slot(m=GATE_SLOT):
    e, f = np.array(geo.e_dir(0)), np.array(geo.f_dir(0)); r0, r1 = geo.GATE_R0 - m, geo.GATE_R1 + m
    return Polygon([e * r0 - f * m, e * r1 - f * m, e * r1 + f * (geo.GATE_T + m), e * r0 + f * (geo.GATE_T + m)])
def floor(seed):
    global RNG
    rng = RNG = np.random.default_rng(seed); disc = circle(geo.FLOOR_R * 1.0005, 360); G = np.array(gate_slot().centroid.coords[0])
    n0 = 7; g0 = math.atan2(G[1], G[0]); base = [g0] + [g0 + i * 2 * math.pi / n0 + rng.uniform(-.2, .2) for i in range(1, n0)]
    cells = Fan((0, 0), disc, [b % (2 * math.pi) for b in base], lambda t: .052 + .026 * min(1, max(0, t) / .2), lambda t: .040 + .034 * min(1, max(0, t) / .09), rng, .38, .110).cells
    cen = np.array(geo.pol(geo.LIP_C_R, geo.PHI_ROOT)); arc = LineString(lip_arc()); out = []
    for c in cells:                                                # the row of slat slots: cuts so that no piece sees more than 20 degrees of it
        a = arc.intersection(Polygon(c)); todo = [c]
        if not a.is_empty and a.length > 1e-4:
            v = np.concatenate([np.array(q.coords) for q in getattr(a, 'geoms', [a]) if hasattr(q, 'coords')]) - cen
            t = np.array([ang(v[0], w) for w in v]); lo, hi = t.min(), t.max(); n = int(math.ceil((hi - lo) / math.radians(21)))
            for k in range(1, n):
                d = rot(v[0] / np.linalg.norm(v[0]), lo + (hi - lo) * k / n); todo = [w for q in todo for w in cut(q, cen, d) if w is not None]
        out += todo
    cells = []
    for c in out:                                                  # a second small fan from the gate slot
        if np.min(np.linalg.norm(c - G, axis=1)) < .004 and area(c) > 6e-4:
            m = c.mean(0) - G; cells += [q for q in cut(c, G, rot(m / np.linalg.norm(m), rng.normal(0, .2))) if q is not None]
        else: cells.append(c)
    solid = Point(0, 0).buffer(geo.FLOOR_R, 512).difference(gate_slot()).difference(arc.buffer(SLOT_W / 2, cap_style=2))
    return cells, solid

def trial(a):
    """one seed -> (score, seed, count, regions, lost)"""
    make, s, amin = a
    try: cells, solid = make(s)
    except SystemExit: return None
    reg = []; lost = 0
    for c in cells:
        for q in polys(Polygon(c).buffer(0).intersection(solid)):
            if q.area < 4e-6: lost += q.area; continue
            reg.append(q)
    bad = lost * 1e5
    for q in reg:
        r = q.minimum_rotated_rectangle.exterior.coords; a = math.dist(r[0], r[1]); b = math.dist(r[1], r[2])
        bad += max(0, 1 - q.area / amin) * 3 + max(0, max(a, b) / (min(a, b) + 1e-5) - 4.5) * .7 + max(0, .004 - min(a, b)) * 1500 + max(0, max(a, b) - .095) * 100
    return bad, s, len(reg), reg, lost
def solve(make, lo, hi, tag, amin, seeds):
    """try seeds side by side, keep the most natural result inside the wanted count"""
    if tag in PINNED: bad, s, n, reg, lost = trial((make, PINNED[tag], amin)); print(tag, 'pinned seed', s, 'pieces', n); return reg, make(s)[1]
    import multiprocessing as mp
    with mp.Pool(min(WORKERS, seeds)) as pool: res = [r for r in pool.imap_unordered(trial, [(make, s, amin) for s in range(seeds)], 1) if r]
    ok = [r for r in res if lo <= r[2] <= hi]; print(tag, 'counts', sorted(r[2] for r in res)[::max(1, len(res) // 12)], 'fit', len(ok))
    if not ok: raise SystemExit(tag + ': no seed fits')
    bad, s, n, reg, lost = min(ok, key=lambda r: r[0]); print(tag, 'seed', s, 'score %.2f' % bad, 'pieces', n, 'lost mm2 %.2f' % (lost * 1e6))
    return reg, make(s)[1]

def as_machined(reg, make, seed, tag):
    """the same pieces with the holes exactly as machine.py cuts them (machine_holes.json). Only for the meshes, names and shapes.json stay"""
    H = json.load(open(os.path.join(HERE, 'machine_holes.json'))); cells = make(seed)[0]; R = geo.LID_R if tag == 'L' else geo.FLOOR_R; solid = Point(0, 0).buffer(R, 512)
    for h in ([H['port']] + H['bolts'] if tag == 'L' else [H['shaft'], H['lip'], H['gate']]): solid = solid.difference(Polygon(h).buffer(0))
    C = [Polygon(c).buffer(0) for c in cells]; out = []
    for q in reg: c = max(C, key=lambda c: c.intersection(q).area); out.append(max(polys(c.intersection(solid)), key=lambda p: p.intersection(q).area))
    print(tag, 'as machined: %.3f %% of the glass lost in slivers' % (100 * (1 - sum(p.area for p in out) / solid.area))); return out
def order(reg, O): return sorted(reg, key=lambda q: math.dist(q.centroid.coords[0], O))

# ------------------------------------------------------------------ brass and steel
RAIL_CUTS = [87, 160, 230, 305, 360]
TAB = (359.6, 362.6)          # degrees phi of the small rest of the wall that stays on the gate's outer edge (nothing in front of the spike)
WALL_PARTS = [(.190, .212, 0, .0067), (.190, .196, .0067, .0543), (.190, .212, .0543, .063)]   # drum wall as three plain rings
POST = (360.0, 361.6, .1735, .1765)                                                             # guide post at the end of the rail: phi, phi, r, r
def sector(r0, r1, p0, p1, n=None):
    n = n or max(2, int(abs(p1 - p0) / .5)); a = [geo.pol(r1, math.radians(p)) for p in np.linspace(p1, p0, n)]; b = [geo.pol(r0, math.radians(p)) for p in np.linspace(p0, p1, n)]
    return np.array(a + b)
def hull_sector(r0, r1, p0, p1, z0, z1, step=6.):
    n = max(1, int(math.ceil((p1 - p0) / step))); e = np.linspace(p0, p1, n + 1); return [(sector(r0, r1, a, b, 2), z0, z1) for a, b in zip(e[:-1], e[1:])]
def rails():
    out = []
    for i in range(4):
        p0, p1 = RAIL_CUTS[i:i + 2]; b = RHO['brass']; pr = [(sector(geo.RAIL_R0, geo.RAIL_R1, p0, p1), 0, geo.RAIL_H, b)]; hu = hull_sector(geo.RAIL_R0, geo.RAIL_R1, p0, p1, 0, geo.RAIL_H)
        more = dict(arc_deg=[p0, p1], r=[geo.RAIL_R0, geo.RAIL_R1])
        if i == 3:
            s = RHO['steel']; e, f = np.array(geo.e_dir(0)), np.array(geo.f_dir(0))
            gate = np.array(gate_slot(0).exterior.coords)[:-1]; gate = gate if area(gate) > 0 else gate[::-1]
            post = sector(POST[2], POST[3], POST[0], POST[1], 4); rm = (geo.GATE_R0 + geo.GATE_R1) / 2; l, w = geo.SPIKE_L, .0035
            spike = np.array([e * (rm - w) + f * 1e-6, e * (rm - .001) - f * l, e * (rm + .001) - f * l, e * (rm + w) + f * 1e-6]); spike = spike if area(spike) > 0 else spike[::-1]
            pr += [(gate, 0, geo.GATE_H, s), (post, 0, geo.RAIL_H, b), (spike, geo.SPIKE_Z - .003, geo.SPIKE_Z + .003, s)]; hu += [(gate, 0, geo.GATE_H), (sector(POST[2], POST[3], POST[0], POST[1], 2), 0, geo.RAIL_H), (spike, geo.SPIKE_Z - .003, geo.SPIKE_Z + .003)]
            for r0, r1, z0, z1 in WALL_PARTS: pr.append((sector(r0, r1, *TAB), z0, z1, b)); hu += hull_sector(r0, r1, *TAB, z0, z1, 5.2)
            more.update(tab_deg=list(TAB), gate_corners=gate.tolist(), spike_tip=[*(e * rm - f * l).tolist(), geo.SPIKE_Z])
        out.append(piece('R%d' % i, 'brass', pr, hu, **more))
    return out
def ngon(c, r, n=8, a0=0.): t = np.arange(n) * 2 * math.pi / n + a0; return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1)
BOLT = dict(washer_r=.0072, washer_t=.0012, head_af=.011, head_h=.0048, nut_h=.0055, shear_z=.0638, tip_z=.0472)
def bolts():
    out = []; B = BOLT; top = geo.DEPTH + geo.LID_T; s = RHO['steel']; hexr = B['head_af'] / 2 / math.cos(math.pi / 6)
    for k in range(12):
        c = bolt_xy(k); a0 = .4 * k; shank = ngon(c, geo.BOLT_R, 24); w = ngon(c, B['washer_r'], 24); hx = ngon(c, hexr, 6, a0); z1 = top + B['washer_t']; nz = .055 - B['nut_h']
        q = lambda P, a, b: (P, a, b, s); H = [q(shank, B['shear_z'], top), q(w, top, z1), q(hx, z1, z1 + B['head_h'])]; N = [q(shank, B['tip_z'], B['shear_z']), q(hx, nz, .055)]
        N[0] = q(shank, B['tip_z'], nz); N.append(q(shank, .055, B['shear_z']))
        o8 = ngon(c, geo.BOLT_R); w8 = ngon(c, B['washer_r'])
        out.append(piece('B_%02dh' % k, 'steel', H, [(o8, B['shear_z'], top), (w8, top, z1), (hx, z1, z1 + B['head_h'])], axis_xy=list(c), hex_a0=a0))
        out.append(piece('B_%02dn' % k, 'steel', N, [(o8, B['tip_z'], B['shear_z']), (hx, nz, .055)], axis_xy=list(c), hex_a0=a0))
    return out
def others():
    out = []; c = geo.pol(geo.PORT_RC, geo.PORT_PHI); z = geo.DEPTH + geo.LID_T; R = geo.PORT_COVER_R
    ring = Point(*c).buffer(R, 48).difference(Point(*c).buffer(R - .003, 48))
    out.append(piece('C_0', 'glass+brass', [(ngon(c, R - .003, 96), z, z + .005, RHO['glass']), (ring, z, z + .006, RHO['brass'])], [(ngon(c, R, 8), z, z + .006)]))
    for i in range(geo.N_SLATS):
        (x, y), t = geo.slat(i); t = np.array(t); n = np.array([-t[1], t[0]]); a, b = geo.SLAT_W / 2, geo.SLAT_T / 2; p = np.array([x, y])
        P = np.array([p - a * t - b * n, p + a * t - b * n, p + a * t + b * n, p - a * t + b * n]); out.append(piece('S_%02d' % i, 'brass', [(P, 0, geo.SLAT_H, RHO['brass'])], [(P, 0, geo.SLAT_H)]))
    # counter: four wheels side by side along X, axis at y = -WHEEL_AXIS_R, two side plates. Round shapes as stacked slabs
    y0, z0, R, w = -geo.WHEEL_AXIS_R, geo.WHEEL_AXIS_Z, geo.WHEEL_R, geo.WHEEL_W * 4 / 2; pr = []; box = lambda x0, x1, a, b: np.array([(x0, a), (x1, a), (x1, b), (x0, b)])
    e = np.linspace(-R, R, 25)
    for a, b in zip(e[:-1], e[1:]):
        h = math.sqrt(R * R - ((a + b) / 2)**2); pr.append((box(-w, w, y0 - h, y0 + h), z0 + a, z0 + b, RHO['brass'] * .72))        # wheels are partly hollow
    hu = []
    for sx in (-1, 1):
        P = box(*sorted((sx * (w + .0006), sx * (w + .0036))), y0 - .010, -.1962); pr.append((P, z0 - .0125, z0 + .0125, RHO['brass'])); hu.append((P, z0 - .0125, z0 + .0125))
    for a, b in [(-R, -.7 * R), (-.7 * R, .7 * R), (.7 * R, R)]:
        h = math.sqrt(R * R - (min(abs(a), abs(b)) if a * b > 0 else 0)**2); h = min(h, R) * (.92 if a * b > 0 else 1.); hu.append((box(-w, w, y0 - h, y0 + h), z0 + a, z0 + b))
    out.append(piece('P_0', 'brass', pr, hu)); return out

def main(out):
    P = []; O = []
    for tag, make, lo, hi, amin, z0, z1, k, ctr in [('L', lid, 145, 178, 4e-5, geo.DEPTH, geo.DEPTH + geo.LID_T, SEEDS, START), ('F', floor, 62, 89, 2.2e-4, -geo.FLOOR_T, 0., SEEDS, (0, 0))]:
        reg, solid = solve(make, lo, hi, tag, amin, k); reg = order(reg, ctr); hulls = []
        if tag == 'F': h = Point(0, 0).buffer(HUB_HOLE_R, 64); solid = solid.difference(h); reg = [drop_small(q.difference(h)) if q.intersects(h) else q for q in reg]
        true = as_machined(reg, make, PINNED[tag], tag)
        for i, q in enumerate(reg):
            h = hull8(q); hulls.append(Polygon(h)); n = '%s_%03d' % (tag, i)
            P.append(piece(n, 'glass', [(q, z0, z1, RHO['glass'])], [(h, z0, z1)]))
            O.append(dict(name=n, z0=z0, z1=z1, outer=np.array(true[i].exterior.coords)[:-1].tolist(), holes=[np.array(r.coords)[:-1].tolist() for r in true[i].interiors]))
        v = sum(p['volume'] for p in P if p['name'][0] == tag); ref = solid.area * (z1 - z0); print(tag, 'volume %.3f cm3 of %.3f, off by %.3f %%' % (v * 1e6, ref * 1e6, 100 * (v / ref - 1)))
        ov = max((hulls[i].intersection(hulls[j]).area for i in range(len(hulls)) for j in range(i)), default=0); print(tag, 'largest overlap of two hulls mm2 %.5f' % (ov * 1e6))
        conv = min(min(ang(h[(i + 1) % len(h)] - h[i], h[(i + 2) % len(h)] - h[(i + 1) % len(h)]) for i in range(len(h))) for h in [np.array(q.exterior.coords)[:-1] if area(np.array(q.exterior.coords)[:-1]) > 0 else np.array(q.exterior.coords)[:-1][::-1] for q in hulls])
        s = [math.dist(*[(a, b) for a, b in zip(q.minimum_rotated_rectangle.exterior.coords, q.minimum_rotated_rectangle.exterior.coords[1:])][k]) for q in reg for k in (0, 1)]; s = np.sort(np.array(s).reshape(-1, 2), 1)
        print(tag, 'smallest turn at a corner %.4f rad' % conv, 'corners max', max(len(q.exterior.coords) - 1 for q in hulls), 'hull cover %.4f' % (sum(q.area for q in hulls) / solid.area), 'long side mm min/med/max', np.round(1000 * np.percentile(s[:, 1], [0, 50, 100]), 1), 'short', np.round(1000 * np.percentile(s[:, 0], [0, 50, 100]), 1))
    P += rails() + bolts() + others()
    for p in P: assert np.all(np.linalg.eigvalsh(np.array(p['inertia'])) > 0), p['name']
    json.dump(dict(frame='drum-local, metres, kg; prism corners counter-clockwise from above', wall_deg=[TAB[1] - 360, TAB[0]], pieces=P), open(os.path.join(out, 'shapes.json'), 'w'))
    json.dump(O, open(os.path.join(out, 'outlines.json'), 'w')); print(len(P), 'pieces, mass kg', round(sum(p['mass'] for p in P), 3))
    return P
SEEDS = int(os.environ.get('SEEDS', 96)); WORKERS = int(os.environ.get('WORKERS', 32))
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else HERE)
