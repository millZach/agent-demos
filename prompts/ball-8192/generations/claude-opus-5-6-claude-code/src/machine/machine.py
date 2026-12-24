"""The intact machine of Ball 8,192. build() -> dict name -> object (all children of the empty M_root at height geo.Z0, so
object coordinates are drum-local). key_film(objs, rigid_npz) puts the film's motion on F-curves. Importing does nothing.
For the helper "breaking": wall_section(), floor_loops(), lid_loops(), circle(), lathe(), prism() give the exact same outlines."""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector, geometry
sys.path[:0] = ['/root/work/ball', os.path.dirname(os.path.abspath(__file__))]
import geo, materials as MT
TAU = 2 * math.pi
GAP = .00002          # parts that lie on each other are 0.02 mm apart, so glass and metal faces never coincide

# ================================================================= mesh tools (plain numpy in, plain mesh out)
class Mesh:
    """vertices, faces and per-vertex attributes that can be moved and joined before they become an object"""
    def __init__(s, V, F, **att): s.V = np.asarray(V, float).reshape(-1, 3); s.F = [tuple(int(i) for i in f) for f in F]; s.a = {k: np.broadcast_to(np.asarray(v, float), (len(s.V),)).copy() for k, v in att.items()}
    def map(s, f): s.V = np.asarray(f(s.V), float); return s.fix()
    def tf(s, M): M = np.array(M); s.V = s.V @ M[:3, :3].T + M[:3, 3]; return s if np.linalg.det(M[:3, :3]) > 0 else s.flip()
    def flip(s): s.F = [f[::-1] for f in s.F]; return s
    def volume(s):
        n = np.array([len(f) for f in s.F]); I = np.fromiter((i for f in s.F for i in f), int, n.sum()); st = np.cumsum(n) - n; v = 0.
        for k in range(1, n.max() - 1):
            q = st[n > k + 1]; a, b, c = s.V[I[q]], s.V[I[q + k]], s.V[I[q + k + 1]]; v += (a[:, 0] * (b[:, 1] * c[:, 2] - b[:, 2] * c[:, 1]) + a[:, 1] * (b[:, 2] * c[:, 0] - b[:, 0] * c[:, 2]) + a[:, 2] * (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0])).sum()
        return v / 6
    def fix(s): return s.flip() if s.volume() < 0 else s
    def __add__(s, o):
        n = len(s.V); r = Mesh(np.vstack([s.V, o.V]), s.F + [tuple(i + n for i in f) for f in o.F])
        for k in set(s.a) | set(o.a): r.a[k] = np.concatenate([s.a.get(k, np.zeros(n)), o.a.get(k, np.zeros(len(o.V)))])
        return r
    def copy(s): return Mesh(s.V.copy(), s.F, **s.a)

def circle(r, n, c=(0, 0), cw=False, a0=0.):
    a = a0 + TAU * np.arange(n) / n * (-1 if cw else 1); return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
def round_poly(P, r, segs=5, sup=.00012, closed=True):
    """round every corner of a counter-clockwise polygon. r: number or one per corner. -> points, wear (1 on outside corners), dirt (1 on inside corners)"""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)); out, wear, dirt = [], [], []
    for i in range(n):
        p, a, b = P[i], P[i - 1] - P[i], P[(i + 1) % n] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        ang = math.acos(np.clip(a @ b, -1, 1)); t = r[i] / math.tan(ang / 2) if ang < 3.13 else 0; t = min(t, .45 * la, .45 * lb); rr = t * math.tan(ang / 2)
        turn = -(a[0] * b[1] - a[1] * b[0])     # > 0: outside corner
        w, d = (1., 0.) if turn > 0 else (0., 1.)
        if t < 1e-7: out.append(p); wear.append(w); dirt.append(d); continue
        h = (a + b) / np.linalg.norm(a + b); c = p + h * (rr / math.sin(ang / 2)); s0, s1 = p + a * t - c, p + b * t - c
        if t + sup < .49 * la: out.append(p + a * (t + sup)); wear.append(0.); dirt.append(.6 * d)
        th = math.acos(np.clip(s0 @ s1 / rr / rr, -1, 1))
        for k in range(segs + 1):
            u = k / segs; q = (math.sin((1 - u) * th) * s0 + math.sin(u * th) * s1) / math.sin(th); out.append(c + q); wear.append(w); dirt.append(d)
        if t + sup < .49 * lb: out.append(p + b * (t + sup)); wear.append(0.); dirt.append(.6 * d)
    return np.array(out), np.array(wear), np.array(dirt)
def lathe(P, n=720, a0=0., a1=TAU, **att):
    """turn a closed (r, z) polygon (n, 2) around z. A part turn gets flat ends"""
    P = np.asarray(P, float); m = len(P); full = abs(a1 - a0) > TAU - 1e-6; k = n if full else n + 1; a = a0 + (a1 - a0) * np.arange(k) / n
    V = np.stack([np.outer(np.cos(a), P[:, 0]), np.outer(np.sin(a), P[:, 0]), np.tile(P[:, 1], (k, 1))], 2).reshape(-1, 3)
    F = [(i * m + j, ((i + 1) % k) * m + j, ((i + 1) % k) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    at = {q: np.tile(np.broadcast_to(v, (m,)), k) for q, v in att.items()}
    if not full: F += [tuple(range(m)), tuple(range((k - 1) * m, k * m))[::-1]]
    return Mesh(V, F, **at).fix()
def spin(P, n=48, **att):
    """turn an open (r, z) line whose ends lie on the axis (r = 0) into a closed solid"""
    P = np.asarray(P, float); V = [(0, 0, P[0, 1])]; F = []; at = {q: [np.broadcast_to(v, (len(P),))[0]] for q, v in att.items()}; a = TAU * np.arange(n) / n; I = P[1:-1]
    for j, (r, z) in enumerate(I):
        V += [(r * math.cos(b), r * math.sin(b), z) for b in a]
        for q, v in att.items(): at[q] += [np.broadcast_to(v, (len(P),))[j + 1]] * n
    V.append((0, 0, P[-1, 1])); e = len(V) - 1
    for q, v in att.items(): at[q].append(np.broadcast_to(v, (len(P),))[-1])
    for k in range(n):
        q = (k + 1) % n; F.append((0, 1 + k, 1 + q)); L = 1 + (len(I) - 1) * n; F.append((e, L + q, L + k))
        F += [(1 + j * n + k, 1 + (j + 1) * n + k, 1 + (j + 1) * n + q, 1 + j * n + q) for j in range(len(I) - 1)]
    return Mesh(V, F, **at).fix()
def _offset(L, d):
    e = np.roll(L, -1, 0) - L; e /= np.linalg.norm(e, axis=1, keepdims=True); n = np.stack([-e[:, 1], e[:, 0]], 1); p = np.roll(n, 1, 0)
    return L + d * (n + p) / np.maximum(1 + (n * p).sum(1, keepdims=True), .3)
def _inside(pts, loops):
    c = np.zeros(len(pts), int); x, y = pts[:, 0], pts[:, 1]
    for L in loops:
        for p, q in zip(L, np.roll(L, -1, 0)):
            if p[1] == q[1]: continue
            hit = (p[1] > y) != (q[1] > y); c += hit & (x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) + p[0])
    return c % 2 == 1
def triangulate(loops, pts=None, inside=None):
    """triangles over the area inside loops[0] and outside the holes; pts = extra points -> (points, triangles)"""
    P = np.vstack(loops); E, k = [], 0
    for L in loops: E += [(k + i, k + (i + 1) % len(L)) for i in range(len(L))]; k += len(L)
    if pts is not None and len(pts): P = np.vstack([P, pts])
    o = geometry.delaunay_2d_cdt([Vector(p) for p in P * 1000], E, [], 1, 1e-5); back = [v[0] if v else None for v in o[3]]
    if None in back: raise RuntimeError('loops cross')
    T = np.array([[back[i] for i in f] for f in o[2]]); T = T[inside(P[T].mean(1)) if inside else _inside(P[T].mean(1), loops)]; a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    neg = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0] < 0; T[neg] = T[neg][:, ::-1]; return P, T
def prism(loops, z0, z1, bev=.0003, segs=4, pts=None, sup=.00015, inside=None):
    """plate with round-over edges. loops[0] counter-clockwise outside, the others clockwise holes. bev: number or one per loop"""
    loops = [np.asarray(L, float) for L in loops]; bev = [bev] * len(loops) if np.isscalar(bev) else bev; lay = [(1, sup, 0, 0)]
    q = [math.pi / 2 * i / segs for i in range(segs + 1)]
    lay += [(1 - math.sin(a), 0, 1 - math.cos(a), 0) for a in q] + [(0, 0, 1, sup)]; lay += [(a, b, c, d) for a, b, c, d in lay[::-1]]; h = len(lay) // 2
    fit = []
    for L, b in zip(loops, bev):       # a rounding smaller than the bevel would fold over: shrink the bevel, say so
        e = np.roll(L, -1, 0) - L; b0 = b
        while b > 1e-6 and (((np.roll(q2 := _offset(L, b + sup), -1, 0) - q2) * e).sum(1) <= 0).any(): b *= .8
        if b < b0: print('prism: bevel %.3f -> %.3f mm' % (b0 * 1000, b * 1000))
        fit.append(b)
    bev = fit; V, F, wear, rim = [], [], [], []; bot, top, bi, ti = [], [], [], []
    for L, b in zip(loops, bev):
        m = len(L); base = len(V)
        for k, (u, s, w, s2) in enumerate(lay):
            z = (w * b + s2); z = z0 + z if k < h else z1 - z; Q = _offset(L, u * b + s)
            V += [(x, y, z) for x, y in Q]; e = 0 < k < len(lay) - 1; wear += [float(e and k not in (h - 1, h))] * m; rim += [float(e)] * m
        F += [(base + k * m + i, base + k * m + (i + 1) % m, base + (k + 1) * m + (i + 1) % m, base + (k + 1) * m + i) for k in range(len(lay) - 1) for i in range(m)]
        bot.append(np.array(V[base:base + m])[:, :2]); bi += range(base, base + m); t = base + (len(lay) - 1) * m; top.append(np.array(V[t:t + m])[:, :2]); ti += range(t, t + m)
    P, tri = triangulate(bot, pts, inside); n = len(P) - len(bi)
    for idx, z, rev in ((bi, z0, True), (ti, z1, False)):
        I = list(idx) + list(range(len(V), len(V) + n)); V += [(x, y, z) for x, y in P[len(P) - n:]] if n else []; wear += [0.] * n; rim += [0.] * n
        F += [tuple(I[i] for i in (f[::-1] if rev else f)) for f in tri]
    return Mesh(V, F, wear=wear, rim=rim).fix()
def grid_pts(loops, step, keep):
    """triangle grid points inside the area, at least keep away from its edges (so that a plate can bend)"""
    L = loops[0]; lo, hi = L.min(0), L.max(0); g = [(x + (j % 2) * step / 2, y) for j, y in enumerate(np.arange(lo[1], hi[1], step * .866)) for x in np.arange(lo[0], hi[0], step)]
    g = np.array(g) + 1.37e-5; g = g[_inside(g, loops)]; A = np.vstack(loops); d = np.full(len(g), 9.)
    for i in range(0, len(A), 400): d = np.minimum(d, np.sqrt(((g[:, None] - A[None, i:i + 400]) ** 2).sum(2)).min(1))
    return g[d > keep]
def box(x0, x1, y0, y1, z0, z1, r=.0008, bev=.0003):
    P, _, _ = round_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], max(r, bev + .0002), 5); return prism([P], z0, z1, bev)
def cyl(r, z0, z1, n=48, bev=.0003): return prism([circle(r, n)], z0, z1, bev)
def rod(a, b, r0, r1=None, n=32, bev=.0003):
    """round bar from a to b"""
    a, b = Vector(a), Vector(b); l = (b - a).length; r1 = r0 if r1 is None else r1; P, w, _ = round_poly([(0, 0), (r0, 0), (r1, l), (0, l)], [0, bev, bev, 0], 4)
    return spin(P, n, wear=w).tf(Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4())
def ring_part(r0, r1, z0, z1, n=720, bev=.0003, a0=0., a1=TAU):
    P, w, d = round_poly([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], bev, 4); return lathe(P, n, a0, a1, wear=w, dirt=d)
def hexhead(af, H, n=96, top=True):
    """hexagon with the real curved chamfer, z 0 .. H, chamfer on the top side"""
    a = TAU * np.arange(n) / n; ap = af / 2; rho = ap / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6); rc = ap * .97; ze = H - np.maximum(0, rho - rc) * .5
    V, F, wear = [], [], []; e = .00015
    for r, z, w in ((rho * .5, 0 * a, 0), (rho - e, 0 * a, 1), (rho, 0 * a + e, 1), (rho, 0 * a + 2 * e, 0), (rho, ze - 2 * e, 0), (rho, ze - e, 1), (rho - e, ze, 1), (0 * a + rc, 0 * a + H - .00005, 1), (0 * a + rc - e, 0 * a + H, .7), (0 * a + rc - 3 * e, 0 * a + H, 0)):
        V += list(np.stack([r * np.cos(a), r * np.sin(a), z], 1)); wear += [w] * n
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(9) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(9 * n, 10 * n))]
    return Mesh(V, F, wear=wear).fix()
def thread(r, z0, z1, pitch=.001, n=48):
    """screw thread z0 .. z1 (z0 = free end) with a real helix"""
    k = int((z1 - z0) / pitch * 8) + 1; z = np.linspace(z0, z1, k); a = TAU * np.arange(n) / n; Z, A = np.meshgrid(z, a, indexing='ij'); u = (Z / pitch - A / TAU) % 1
    d = np.clip(np.abs(u - .5) * 2.4 - .2, 0, 1) * pitch * .55; run = np.clip((Z - z0) / .0012, 0, 1); Rr = np.minimum(r - d, r - .0009 + run * .0009)
    V = np.stack([Rr * np.cos(A), Rr * np.sin(A), Z], 2).reshape(-1, 3); w = (np.clip(1 - d / pitch * 5, 0, 1) * .8).ravel(); dirt = np.clip(d / pitch * 1.6, 0, 1).ravel()
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    return Mesh(V, F, wear=w, dirt=dirt).fix()

def slot_head(r, h, sink=0., slot=.0007, n=64):
    """low screw head with a slot, z -sink .. h, gently domed"""
    c = np.linspace(-1, 1, 41); x = np.unique(np.concatenate([np.linspace(-r, r, 45), [-slot / 2 - 4e-5, -slot / 2 + 4e-5, slot / 2 - 4e-5, slot / 2 + 4e-5]])); a = TAU * np.arange(n) / n; e = r - .00025
    def top(X, Y): d = np.hypot(X, Y); z = h - .00025 * (d / r) ** 2; s = np.clip((slot / 2 + 4e-5 - np.abs(X)) / 8e-5, 0, 1); return z - s * min(.8 * h + .4 * sink, .0011)
    ring = lambda q: np.stack([q * np.cos(a), q * np.sin(a)], 1); G = np.array([(p, q) for p in x for q in np.linspace(-r, r, 33)]) + 1.1e-6; G = G[np.hypot(*G.T) < e - 6e-5]; P, tri = triangulate([ring(e)], G); m = len(P)
    V = [np.column_stack([P, top(*P.T)])]; w = [np.zeros(m)]; w[0][:n] = 1
    for q, z in ((r - .00007, h - .00034), (r, h - .0005), (r, -sink)):
        Q = ring(q); V.append(np.column_stack([Q, np.minimum(z, top(*Q.T)) if z > 0 else np.full(n, z)])); w.append(np.full(n, float(z > 0)))
    base = [0, m, m + n, m + 2 * n]; F = [tuple(t) for t in tri] + [(base[k] + i, base[k + 1] + i, base[k + 1] + (i + 1) % n, base[k] + (i + 1) % n) for k in range(3) for i in range(n)] + [tuple(range(base[3], base[3] + n))[::-1]]
    return Mesh(np.vstack(V), F, wear=np.concatenate(w)).fix()

def make(name, mesh, mat, parent=None, loc=(0, 0, 0), rest=None, sharp=48, coll=None):
    """Mesh -> object at loc (drum-local). rest = matrix that takes the mesh to its place, for the marks in the material"""
    me = bpy.data.meshes.new(name); me.from_pydata(mesh.V.tolist(), [], mesh.F); me.materials.append(mat); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    for k, v in mesh.a.items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
    ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob); ob.location = loc; ob.parent = parent
    MT.set_rest(ob, rest if rest is not None else Matrix.Translation(loc)); return ob

# ================================================================= outlines shared with "breaking"
def frame_at(phi, r=0., z=0.):
    """matrix: local x = outward, y = clockwise (travel) direction turned to a right-handed frame (y = counter-clockwise), z up"""
    t = geo.theta(phi); return Matrix.Translation((r * math.cos(t), r * math.sin(t), z)) @ Matrix.Rotation(t, 4, 'Z')
def wall_section(bev=.0002):
    """rounded closed cross-section (r, z) of the drum wall + wear + dirt. z starts 0.02 mm above the floor glass"""
    P = [(r, z + (GAP if z == 0 else -GAP if z == geo.DEPTH else 0)) for r, z in geo.WALL_PROFILE]
    return round_poly(P, [bev, bev, bev, .0012, .0012, bev, bev, bev], 4)
def gate_slot(c=.0003):
    """hole for gate and spike (x, y) clockwise, clearance c"""
    T, r0, r1, rm = geo.GATE_T, geo.GATE_R0, geo.GATE_R1, (geo.GATE_R0 + geo.GATE_R1) / 2; b, s, L = geo.SPIKE_BASE_R + c, geo.SPIKE_TIP_R + c, geo.SPIKE_L + c
    P = [(r0 - c, -T - c), (r1 + c, -T - c), (r1 + c, c), (rm + b, c), (rm + s, L), (rm - s, L), (rm - b, c), (r0 - c, c)]      # local (outward, counter-clockwise)
    P, _, _ = round_poly(P, [.0006, .0006, .0004, .0007, .0008, .0008, .0007, .0004], 4); M = np.array(frame_at(0)); return (P @ M[:2, :2].T)[::-1]
def lip_slot(c=.0003, w=None, over=.0004):
    """one curved hole for all slats, clockwise"""
    w = geo.SLAT_T / 2 + .00006 + c if w is None else w; C = np.array(geo.pol(geo.LIP_C_R, geo.PHI_ROOT)); half = geo.LIP_BETA / geo.N_SLATS / 2
    b = np.linspace(-over / geo.LIP_R, geo.LIP_BETA + over / geo.LIP_R, 160); D = np.array([geo.e_dir(geo.PHI_ROOT - x) for x in b])
    P = np.vstack([C + D * (geo.LIP_R + w), (C + D * (geo.LIP_R - w))[::-1]]); r = np.zeros(len(P)); r[[0, 159, 160, 319]] = min(w * .6, .0008)
    P, _, _ = round_poly(P, r, 4); a = P; s = (a[:, 0] * np.roll(a[:, 1], -1) - a[:, 1] * np.roll(a[:, 0], -1)).sum(); return P if s < 0 else P[::-1]
def floor_loops(n=720): return [circle(geo.FLOOR_R, n), circle(.0068, 64, cw=True), lip_slot(), gate_slot()]
def bolt_thetas(): return [geo.THETA_GATE + (k + .5) * TAU / geo.N_BOLTS for k in range(geo.N_BOLTS)]
def lid_loops(n=720):
    return [circle(geo.LID_R, n), circle(geo.PORT_R, 128, geo.pol(geo.PORT_RC, geo.PORT_PHI), cw=True)] + [circle(.0039, 40, (geo.BOLT_CIRCLE * math.cos(t), geo.BOLT_CIRCLE * math.sin(t)), cw=True) for t in bolt_thetas()]
def bow_shape(r): return np.where(r < geo.R_IN, (1 - np.minimum(r / geo.R_IN, 1) ** 2) ** 2, 0.)

# ================================================================= digits: one engraved line, height 1, middle at 0
def _arc(cx, cy, rx, ry, a0, a1, n=20): a = np.radians(np.linspace(a0, a1, n)); return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
def digit_lines(d):
    A = _arc; w = .29
    return {0: [A(0, 0, w, .5, 0, 360, 48)], 1: [[(-.17, .30), (.02, .5), (.02, -.5)], [(-.17, -.5), (.21, -.5)]],
        2: [np.vstack([A(0, .22, .27, .28, 165, -30, 26), [(-.29, -.5), (.30, -.5)]])], 3: [np.vstack([A(-.01, .245, .25, .255, 150, -80, 26), A(-.01, -.235, .29, .265, 82, -150, 28)])],
        4: [[(.12, -.5), (.12, .5), (-.31, -.20), (.31, -.20)]], 5: [np.vstack([[(.24, .5), (-.19, .5), (-.235, .04)], A(-.01, -.19, .285, .31, 130, -145, 30)])],
        6: [np.vstack([[(.17, .5)], A(.10, -.17, .385, .50, 118, 180, 14), A(0, -.205, .285, .295, 180, 540, 44)])], 7: [[(-.28, .5), (.28, .5), (-.08, -.5)]],
        8: [A(0, .255, .225, .245, -90, 270, 40), A(0, -.235, .285, .265, 90, 450, 44)], 9: [np.vstack([[(-.17, -.5)], A(-.10, .17, .385, .50, -62, 0, 14), A(0, .205, .285, .295, 0, 360, 44)])]}[d]
def _dist(P, lines):
    d = np.full(len(P), 9.)
    for L in lines:
        L = np.asarray(L, float)
        for a, b in zip(L[:-1], L[1:]):
            ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); d = np.minimum(d, np.hypot(*(P - a - t[:, None] * ab).T))
    return d
DIGIT_H, STROKE, ENGRAVE = .0074, .00138, .00045      # 36 degrees of this wheel are only 10.4 mm, so digits are 7.4 mm (+ stroke) high
READ_UP = math.radians(40)        # the digit that counts faces forward and this much up
def wheel_mesh(nx=96, na=800):
    """axis = X, digit d faces forward (-Y) and READ_UP upward at wheel angle a = d * 36 deg (rotation about X by -a). attribute sdf in mm for the dark filling"""
    R, W = geo.WHEEL_R - .0003, geo.WHEEL_W; hx = W / 2; bev = .0004; x = np.linspace(-hx + bev, hx - bev, nx); al = TAU * np.arange(na) / na        # al: height on the front = R * sin(al)
    X, A = np.meshgrid(x, al, indexing='ij'); k = np.round((A - READ_UP) / (TAU / 10)).astype(int); u = (A - READ_UP - k * TAU / 10) * R; sdf = np.full(X.shape, 9.)
    for dg in range(10):
        m = (k % 10) == (-dg) % 10; P = np.stack([X[m], u[m]], 1) / DIGIT_H; sdf[m] = _dist(P, digit_lines(dg)) * DIGIT_H - STROKE / 2      # digit d sits d * 36 deg BELOW the reading direction
    q = np.clip((-sdf + .00006) / .00030, 0, 1); dep = ENGRAVE * q * q * (3 - 2 * q); r = R - dep
    V = np.stack([X, -r * np.cos(A), r * np.sin(A)], 2).reshape(-1, 3); wear = np.zeros(len(V)); sd = np.clip(sdf * 1000, -1, 3).ravel(); F = [(i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na) for i in range(nx - 1) for j in range(na)]
    out = Mesh(V, F, wear=wear, sdf=sd); side = [(R - bev * (1 - math.cos(t)), hx - bev + bev * math.sin(t), 1.) for t in np.linspace(.3, math.pi / 2, 4)] + [(R - .0022, hx, 0.), (R - .0026, hx - .0006, 0.), (.0040, hx - .0006, 0.), (.0036, hx, 0.), (.0015, hx, 0.)]
    n0 = len(V); VV, ww, FF = [V], [wear], list(F)
    for sgn, start in ((-1, 0), (1, (nx - 1) * na)):
        prev = start
        for rr, xx, w in side:
            i0 = sum(len(v) for v in VV); VV.append(np.stack([np.full(na, sgn * xx), -rr * np.cos(al), rr * np.sin(al)], 1)); ww.append(np.full(na, w))
            FF += [((prev + j, i0 + j, i0 + (j + 1) % na, prev + (j + 1) % na))[::sgn] for j in range(na)]; prev = i0
    out = Mesh(np.vstack(VV), FF, wear=np.concatenate(ww)); out.a['sdf'] = np.concatenate([sd, np.full(len(out.V) - n0, 3.)]); return out.fix()

HOOD_R, HOOD_T, WIN_X, WIN_A = .0185, .0010, .0246, math.radians(17.6)      # outside radius, thickness, half width and half angle of the window
def hood_mesh(e):
    """part cylinder over the number wheels with one window around the reading direction, x -e .. e. Closed underneath up to the wall: from below one could read the back of the wheels (4476 with 32 balls)"""
    rm = HOOD_R - HOOD_T / 2; a0, a1 = math.radians(-146), math.radians(140); st = .0006
    def dense(P): return np.vstack([a + (b - a) * np.arange(n)[:, None] / n for a, b in zip(P, np.roll(P, -1, 0)) for n in [max(1, int(np.linalg.norm(b - a) / st))]])
    out = dense(np.array([(-e + .00005, a0 * rm), (e - .00005, a0 * rm), (e - .00005, a1 * rm), (-e + .00005, a1 * rm)])); w, _, _ = round_poly([(-WIN_X, (READ_UP - WIN_A) * rm), (WIN_X, (READ_UP - WIN_A) * rm), (WIN_X, (READ_UP + WIN_A) * rm), (-WIN_X, (READ_UP + WIN_A) * rm)], .0012, 8); L = [out, dense(w)[::-1]]
    m = prism(L, -HOOD_T / 2, HOOD_T / 2, [.0002, .00035], 4, pts=grid_pts(L, .0009, .0007), sup=.0001)
    return m.map(lambda V: np.stack([V[:, 0], -geo.WHEEL_AXIS_R - (rm + V[:, 2]) * np.cos(V[:, 1] / rm), geo.WHEEL_AXIS_Z + (rm + V[:, 2]) * np.sin(V[:, 1] / rm)], 1))
# ================================================================= the parts
def gear(teeth, r, z0, z1, hub, spokes=5):
    a = np.concatenate([[(i + u) * TAU / teeth for u in (.0, .10, .30, .40, .55, .85)] for i in range(teeth)]); h = r / teeth * 2.1; rr = np.tile([r, r + h * .5, r + h * .5, r, r - h * .55, r - h * .55], teeth)
    L = [np.stack([rr * np.cos(a), rr * np.sin(a)], 1)]; ri = r - h * .55 - .0022; ro = hub + .002
    if ri - ro > .003:
        for s in range(spokes):
            g = .0011; b0, b1 = s * TAU / spokes, (s + 1) * TAU / spokes; o = np.linspace(b0 + g / ri, b1 - g / ri, 14); i = np.linspace(b0 + g / ro, b1 - g / ro, 8)
            P = np.vstack([np.stack([ri * np.cos(o), ri * np.sin(o)], 1), np.stack([ro * np.cos(i), ro * np.sin(i)], 1)[::-1]]); L.append(P[::-1])
    return prism(L, z0, z1, .00012, 2, sup=.00005)
def arm_mesh():
    """phi = 0 pose in the frame (x outward, y counter-clockwise, z up)"""
    g = geo; h = g.BAR_W / 2; R1 = g.BAR_R1
    P, _, _ = round_poly([(-.0155, -h), (g.HUB_R, -h), (.150, -h * .80), (R1, -h * .62), (R1, h * .62), (.150, h * .80), (g.HUB_R, h), (-.0155, h)], [.0068, .02, .2, .0038, .0038, .2, .02, .0068], 10)
    S = lambda x0, x1, w: np.vstack([np.stack([x0 + w * np.cos(a), w * np.sin(a)], 1) for a in [np.linspace(math.pi / 2, 1.5 * math.pi, 14)]] + [np.stack([x1 + w * np.cos(a), w * np.sin(a)], 1) for a in [np.linspace(-math.pi / 2, math.pi / 2, 14)]])[::-1]
    lower = prism([P], g.BAR_Z0, g.BAR_Z1 - .0016, .0004); upper = prism([P, S(.026, .095, .0030), S(.104, .160, .0023)], g.BAR_Z1 - .0016 - .00001, g.BAR_Z1, [.0004, .0003, .0003])
    body = lower + upper
    hp, w, d = round_poly([(0, g.PADDLE_Z0), (g.HUB_R, g.PADDLE_Z0), (g.HUB_R, .0545), (g.HUB_R, g.BAR_Z1), (0, g.BAR_Z1)], [0, .0008, 0, .0008, 0], 5); body += spin(hp, 128, wear=w, dirt=d)
    # paddle: plate in the plane (x, z) with staggered 8 mm holes
    x0, x1, z0, z1 = g.PADDLE_R0 - .004, g.PADDLE_R1, g.PADDLE_Z0, g.BAR_Z0 + .001; O, _, _ = round_poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [0, .0012, 0, 0], 5); L = [O]
    for j, z in enumerate((.0105, .0215, .0325, .0435)):
        for i in range(13):
            x = .0265 + i * .0118 + (j % 2) * .0059
            if x < x1 - .0065: L.append(circle(.0040, 40, (x, z), cw=True))
    T = g.PADDLE_T / 2; pd = prism(L, -T, T, .00035, 3); body += pd.map(lambda V: np.stack([V[:, 0], V[:, 2], V[:, 1]], 1))
    # finger: upside-down U, two prongs that hold the ball like a cradle, the camera looks through between them
    m, a, b, zt = (g.FINGER_R0 + g.FINGER_R1) / 2, g.FORK_IN, g.FORK_OUT, g.FORK_Z; flat = lambda V: np.stack([V[:, 0], V[:, 2], V[:, 1]], 1); th = np.linspace(0, math.pi, 25)
    arch = np.stack([m + a * np.cos(th), zt - a + a * np.sin(th)], 1); U = np.vstack([[(m - b, z1), (m - b, z0), (m - a, z0)], arch[::-1], [(m + a, z0), (m + b, z0), (m + b, z1)]]); rr = np.zeros(len(U)); rr[[1, 2, len(U) - 3, len(U) - 2]] = .00062
    U, _, _ = round_poly(U, rr, 4); body += prism([U], -.002, .002, .0004, 4, sup=.0001).map(flat)
    for s in (-1, 1):
        x = sorted((m + s * a, m + s * b)); P, _, _ = round_poly([(x[0], z0), (x[1], z0), (x[1], .0215), (x[0], .0215)], [.00055, .00055, .0009, .0009], 5); body += prism([P], -g.FORK_FRONT, .0019, .0004, 4, sup=.0001).map(flat)
    return body
SLAT_SLOT_W = geo.SLAT_SLOT_W      # 3.2 mm: a slat is only 5.8 mm wide, geo.SLOT_W (6.8 mm) would cut it in two
def slot_loop(c, w, z0, z1, n=14, m=14):
    """upright slot with round ends, clockwise"""
    h = w / 2; a = np.linspace(0, math.pi, n); u = np.linspace(z1 - h, z0 + h, m)[1:-1]
    P = np.vstack([np.stack([c + h * np.cos(a), z1 - h + h * np.sin(a)], 1), np.stack([0 * u + c - h, u], 1), np.stack([c - h * np.cos(a), z0 + h - h * np.sin(a)], 1), np.stack([0 * u + c + h, u[::-1]], 1)]); return P[::-1]
def rail_mesh():
    """the bent strip with geo.rail_slots(). Made flat (length along the middle radius, height) and then bent"""
    g = geo; rm = (g.RAIL_R0 + g.RAIL_R1) / 2; s0, s1 = g.PHI_ROOT * rm, TAU * rm; S = np.array(g.rail_slots()) * rm; h = g.SLOT_W / 2; zc, hl = (g.SLOT_Z0 + g.SLOT_Z1) / 2, (g.SLOT_Z1 - g.SLOT_Z0) / 2 - h
    n = int((s1 - s0) / .0009); L = np.linspace(s0, s1, n); out = np.vstack([np.stack([L[:-1], 0 * L[:-1] + GAP], 1), np.stack([0 * L[:12] + s1, np.linspace(GAP, g.RAIL_H, 13)[:-1]], 1), np.stack([L[:0:-1], 0 * L[1:] + g.RAIL_H], 1), np.stack([0 * L[:12] + s0, np.linspace(g.RAIL_H, GAP, 13)[:-1]], 1)])
    def dist(p): k = np.clip(np.round((p[:, 0] - S[0]) / (S[1] - S[0])).astype(int), 0, len(S) - 1); return np.hypot(p[:, 0] - S[k], np.maximum(np.abs(p[:, 1] - zc) - hl, 0)) - h
    q = np.array([(x + (j % 2) * .00075, z) for j, z in enumerate(np.arange(.0013, g.RAIL_H - .001, .0014)) for x in np.arange(s0 + .001, s1 - .0018, .0015)]); q = q[dist(q) > .0008]
    m = prism([out] + [slot_loop(c, g.SLOT_W, g.SLOT_Z0, g.SLOT_Z1) for c in S], -.001, .001, [.00035] + [.00025] * len(S), 3, pts=q, sup=.0001, inside=lambda p: dist(p) > .00036)      # the flat faces start .35 mm outside the slot's edge
    def bend(V): t = g.THETA_GATE - V[:, 0] / rm; r = rm + V[:, 2]; return np.stack([r * np.cos(t), r * np.sin(t), V[:, 1]], 1)
    return m.map(bend)
def slat_mesh():
    """x along the arc, y across, z up; one slot in the middle, heights as on the rail when the slat is up"""
    w, t = geo.SLAT_W / 2, geo.SLAT_T / 2; z0, z1 = -.0140, geo.SLAT_H; O, _, _ = round_poly([(-w, z0), (w, z0), (w, z1), (-w, z1)], .0004, 4)
    return prism([O, slot_loop(0., SLAT_SLOT_W, geo.SLOT_Z0, geo.SLOT_Z1)], -t, t, .00025, 3, sup=.0001).map(lambda V: np.stack([V[:, 0], V[:, 2], V[:, 1]], 1))
def gate_mesh():
    """x outward, y counter-clockwise (= towards the coming balls), z up"""
    g = geo; P, _, _ = round_poly([(g.GATE_R0, -g.GATE_T), (g.GATE_R1, -g.GATE_T), (g.GATE_R1, 0), (g.GATE_R0, 0)], .0007, 4); m = prism([P], -.0140, g.GATE_H, .0005); rm = (g.GATE_R0 + g.GATE_R1) / 2
    s, sw, _ = round_poly([(0, -.0005), (g.SPIKE_BASE_R, -.0005), (g.SPIKE_BASE_R, .0), (g.SPIKE_TIP_R, g.SPIKE_L), (0, g.SPIKE_L)], [0, 0, 0, .0009, 0], 8)
    return m + spin(s, 64, wear=sw).tf(Matrix.Translation((rm, 0, g.SPIKE_Z)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
def guide_boxes():
    """thin curved tube under the glass for the slats (with a wall between neighbours), a square one for the gate"""
    top, bot = -geo.FLOOR_T - GAP, -.0722; out = lip_slot(w=.0026, over=.0016)[::-1]; inn = lip_slot(c=.0003); m = prism([out, inn], bot + .001, top, .0002, 2, sup=.00005) + prism([out], bot, bot + .001 - .00001, .0002, 2, sup=.00005)
    T, r0, r1, rm = geo.GATE_T, geo.GATE_R0, geo.GATE_R1, (geo.GATE_R0 + geo.GATE_R1) / 2; P, _, _ = round_poly([(r0 - .0018, -T - .0018), (r1 + .0018, -T - .0018), (r1 + .0018, .0076), (r0 - .0018, .0076)], .0012, 5)
    M = np.array(frame_at(0)); P = P @ M[:2, :2].T; return m, prism([P, gate_slot()], bot + .001, top, .0002, 2, sup=.00005) + prism([P], bot, bot + .001 - .00001, .0002, 2, sup=.00005)
def drive_mesh():
    """clockwork under the centre: brass plates, pillars, gears. 62 mm wide"""
    zt, zb = -.0288, -.0560; R = .031; br = prism([circle(R, 160), circle(.0035, 40, cw=True)], zt - .0025, zt, .0004)
    ring = [circle(R, 160)]
    for s in range(3):
        a = np.linspace(s * TAU / 3 + .16, (s + 1) * TAU / 3 - .16, 20); b = np.linspace(s * TAU / 3 + .42, (s + 1) * TAU / 3 - .42, 14)
        P = np.vstack([np.stack([.0255 * np.cos(a), .0255 * np.sin(a)], 1), np.stack([.0095 * np.cos(b), .0095 * np.sin(b)], 1)[::-1]]); P, _, _ = round_poly(P, [.0015 if i in (0, 19, 20, 33) else 0 for i in range(34)], 4); ring.append(P[::-1])
    br += prism(ring, zb, zb + .0025, .0004); st = Mesh(np.zeros((0, 3)), [])
    for s in range(3):
        a = s * TAU / 3; c = Matrix.Translation((.0278 * math.cos(a), .0278 * math.sin(a), 0)); br += cyl(.0022, zb + .0024, zt - .0024, 32).tf(c); st += hexhead(.0050, .0018, 48).tf(c @ Matrix.Translation((0, 0, zb)) @ Matrix.Rotation(math.pi, 4, 'X'))
    for x, y, r, n, z in ((0, 0, .0165, 60, -.0365), (.0126, .0126, .0050, 16, -.0365), (.0126, .0126, .0112, 48, -.0420), (-.0010, .0205, .0026, 10, -.0420), (-.0010, .0205, .0085, 36, -.0470)):
        c = Matrix.Translation((x, y, 0)); br += gear(n, r, z - .0010, z + .0010, .002).tf(c); st += cyl(.0010, zb - .0006, zt, 24).tf(c)
    br += cyl(.0098, -.0535, -.0400, 96).tf(Matrix.Translation((-.0110, -.0130, 0))); st += cyl(.0022, zb - .0025, -.0380, 32).tf(Matrix.Translation((-.0110, -.0130, 0)))
    st += cyl(.0058, zt - .003, .0009, 64); br += ring_part(.0062, .0110, zt, -geo.FLOOR_T - GAP, 96); return br, st

def build(coll=None):
    """make every part, return {name: object}. Rest pose: arm at phi 0, gate and slats up, counter 0000, cover closed"""
    g = geo; O = {}
    if coll is None: coll = bpy.data.collections.new('Machine'); bpy.context.scene.collection.children.link(coll)
    root = bpy.data.objects.new('M_root', None); coll.objects.link(root); root.location = (0, 0, g.Z0); O['M_root'] = root
    def same(name, first, loc, turn=0.):       # another object on the mesh of an earlier one: identical parts cost memory only once
        o = bpy.data.objects.new(name, O[first].data); coll.objects.link(o); o.parent = root; o.location = loc; o.rotation_euler[2] = turn; O[name] = o; return o
    def mk(name, mesh, mat, **k): k.setdefault('parent', root); O[name] = make(name, mesh, mat, coll=coll, **k); return O[name]
    turned, brushed, st, gl = MT.brass('turned'), MT.brass('brushed'), MT.steel('brushed'), MT.glass()
    # --- fixed round parts
    P, w, d = wall_section(); mk('M_wall', lathe(P, 1440, wear=w, dirt=d), turned)
    B = [(r, z - (3 * GAP if z == -.012 else 0)) for r, z in g.BASE_PROFILE]; P, w, d = round_poly(B, [.0012, .0012, .0005, .0003, .0003, .0005], 5); base = mk('M_base', lathe(P, 1440, wear=w, dirt=d), turned)
    c = np.array([(g.GATE_R0 - .0019, -g.GATE_T - .0019), (g.GATE_R1 + .0019, -g.GATE_T - .0019), (g.GATE_R1 + .0019, .0077), (g.GATE_R0 - .0019, .0077)]); cut = make('cut', prism([c], -.030, -.0050, 0.00001).tf(frame_at(0)), turned, parent=root, coll=coll)
    md = base.modifiers.new('notch', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(base.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    base.modifiers.clear(); base.data = new; new.name = 'M_base'; bpy.data.objects.remove(cut)
    L = floor_loops(); mk('M_floor', prism(L, -g.FLOOR_T, 0, [.0005, .0003, .00025, .00025]), gl)
    L = lid_loops(); lid = mk('M_lid', prism(L, g.DEPTH + GAP * 0, g.DEPTH + g.LID_T, [.0008, .0006] + [.0003] * 12, pts=grid_pts(L, .0062, .0022)), gl)
    a = np.empty(len(lid.data.vertices) * 3, np.float32); lid.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3); lid.shape_key_add(name='Basis'); kb = lid.shape_key_add(name='bow'); b = a.copy(); b[:, 2] += bow_shape(np.hypot(a[:, 0], a[:, 1])); kb.data.foreach_set('co', b.ravel()); kb.slider_min, kb.slider_max, kb.value = -1, 1, 0
    post = box(.1738, .1761, -.0062, .0010, GAP, g.RAIL_H + .0004, .0005, .0004).tf(frame_at(0)); mk('M_rail', rail_mesh() + post, turned)
    # --- fixings: rail screws come up through the floor glass (brass washer, steel head under it); 24 low screws hold the wall on the base ring
    rs, rw = Mesh(np.zeros((0, 3)), []), Mesh(np.zeros((0, 3)), []); hd = slot_head(.0026, .0016).tf(Matrix.Rotation(math.pi, 4, 'X')); rnd = np.random.default_rng(9)
    for ph in np.linspace(g.PHI_ROOT + .10, TAU - .10, 11):
        x, y = g.pol((g.RAIL_R0 + g.RAIL_R1) / 2, ph); M = Matrix.Translation((x, y, -g.FLOOR_T)); rw += ring_part(.0013, .0042, -.0009, -GAP, 48, .0002).tf(M); rs += hd.copy().tf(M @ Matrix.Translation((0, 0, -.0009)) @ Matrix.Rotation(rnd.uniform(0, 6), 4, 'Z')); rs += cyl(.0009, -.0010, g.FLOOR_T - .0002, 24, .0001).tf(M)
    mk('M_rail_screws', rs, st); mk('M_rail_washers', rw, brushed); ws = Mesh(np.zeros((0, 3)), []); hd = slot_head(.0030, .0006, sink=.0012); (ra, za), (rb, zb) = g.WALL_PROFILE[2:4]; k = (g.BOLT_CIRCLE - rb) / (ra - rb); tilt = math.atan2(zb - za, ra - rb)
    for k2 in range(24):
        t = g.THETA_GATE + (k2 + .5) * TAU / 24; ws += hd.copy().tf(Matrix.Rotation(t, 4, 'Z') @ Matrix.Translation((g.BOLT_CIRCLE, 0, zb + k * (za - zb))) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(rnd.uniform(0, 6), 4, 'Z'))
    mk('M_wall_screws', ws, st)
    # --- moving parts
    mk('M_arm', arm_mesh().tf(Matrix.Rotation(g.theta(0), 4, 'Z')), st)
    gm = gate_mesh().tf(frame_at(0)); mk('M_gate', gm, st); sm = slat_mesh()
    for i in range(g.N_SLATS):
        (x, y), t = g.slat(i); M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(t[1], t[0]), 4, 'Z'); mk(f'M_slat_{i:02d}', sm.copy().tf(M), brushed)
    # --- bolts
    head = hexhead(.011, .0047).tf(Matrix.Translation((0, 0, .001))) + thread(g.BOLT_R, -.0262, .0012, .001); wsh = ring_part(.0039, .0069, .00002, .001, 72, .0002); nut = hexhead(.011, .0056, 96).tf(Matrix.Rotation(math.pi, 4, 'X')); rnd = np.random.default_rng(4)
    for k, t in enumerate(bolt_thetas()):
        x, y = g.BOLT_CIRCLE * math.cos(t), g.BOLT_CIRCLE * math.sin(t); zt = g.DEPTH + g.LID_T
        for nm, me, z in (('M_bolt', head, zt), ('M_washer', wsh, zt), ('M_nut', nut, .0548)):
            if k == 0: mk(nm + '_00', me, st, loc=(x, y, z))
            else: same(f'{nm}_{k:02d}', nm + '_00', (x, y, z), rnd.uniform(0, TAU))
    # --- loading port: brass ring with glass in it, on a pivot screw. M_cover turns about its own z; positive angle opens it (inward over the lid)
    c = np.array(g.pol(g.PORT_RC, g.PORT_PHI)); f = np.array(g.f_dir(g.PORT_PHI)); pv = c + .0325 * f; zt = g.DEPTH + g.LID_T; hinge = bpy.data.objects.new('M_cover_base', None); coll.objects.link(hinge); hinge.parent = root; hinge.location = (*pv, zt); O['M_cover_base'] = hinge
    dirc = c - pv; al = math.atan2(dirc[1], dirc[0]); r0, r1 = .0232, g.PORT_COVER_R; rg = ring_part(r0, r1, .0003, .0042, 200, .0005); ear = np.vstack([circle(.0055, 48)[12:37], [(.0068, -.0048), (.0068, .0048)]]); ear, _, _ = round_poly(ear, 0, 2); ear = prism([ear, circle(.0021, 32, cw=True)], .0003, .0030, .0004)
    M = Matrix.Rotation(al, 4, 'Z'); D = M @ Matrix.Translation((.0325, 0, 0)); rest = Matrix.Translation((*pv, zt)); mk('M_cover', rg.tf(D) + ear.tf(M), MT.brass('plain'), parent=hinge, rest=rest); mk('M_cover_glass', prism([circle(r0 - .0001, 160)], .0006, .0036, .0004).tf(D), gl, parent=O['M_cover'], rest=rest)
    mk('M_cover_screw', spin(round_poly([(0, -.004), (.0019, -.004), (.0019, .0031), (.0042, .0031), (.0042, .0047), (0, .0054)], [0, 0, 0, .0002, .0004, 0], 4)[0], 48), st, parent=hinge, rest=rest)
    # --- under the floor
    lipbox, gatebox = guide_boxes(); mk('M_guide_lip', lipbox, brushed); mk('M_guide_gate', gatebox, brushed); br, ste = drive_mesh(); mk('M_drive', br, MT.brass('plain')); mk('M_drive_steel', ste, st)
    sp = Mesh(np.zeros((0, 3)), [])
    for deg in (30, 150, 270):
        M = Matrix.Rotation(math.radians(deg), 4, 'Z'); P, _, _ = round_poly([(.012, -.004), (.030, -.004), (.186, -.0025), (.206, -.004), (.206, .004), (.186, .0025), (.030, .004), (.012, .004)], [.002, .02, .02, .002, .002, .02, .02, .002], 5); sp += prism([P], -.0285, -.0243, .0005).tf(M)
        sp += hexhead(.0055, .0026, 48).tf(M @ Matrix.Translation((.200, 0, -.0285)) @ Matrix.Rotation(math.pi, 4, 'X'))
    b = g.theta(g.PHI_ROOT) + g.LIP_BETA * .52; q = np.array(g.pol(g.LIP_C_R, g.PHI_ROOT)) + (g.LIP_R - .0020) * np.array([math.cos(b), math.sin(b)]); u = q / np.hypot(*q); sp += rod((*(u * .027), -.050), (*q, -.050), .0016)
    q = np.array(g.pol(g.GATE_R0 - .0012, .012)); u = q / np.hypot(*q); sp += rod((*(u * .027), -.050), (*q, -.050), .0016); mk('M_spokes', sp, st)
    lg = Mesh(np.zeros((0, 3)), [])
    for deg in (90, 210, 330):
        t = math.radians(deg); u = Vector((math.cos(t), math.sin(t), 0)); a, b = u * .200 + Vector((0, 0, -.034)), u * .270 + Vector((0, 0, -g.Z0 + .010)); M = Matrix.Rotation(t, 4, 'Z'); lg += rod(a, b, .0085, .0055, 64, .0005)
        lg += box(.1865, .2135, -.011, .011, -.036, -.02405, .003, .0008).tf(M); P, w, _ = round_poly([(0, 0), (.017, 0), (.017, .004), (.0075, .013), (0, .013)], [0, .0006, .001, .002, 0], 5); lg += spin(P, 96, wear=w).tf(Matrix.Translation(u * .270 + Vector((0, 0, -g.Z0 + .0001))))
    mk('M_legs', lg, st)
    # --- counter
    ax = (0, -g.WHEEL_AXIS_R, g.WHEEL_AXIS_Z); wm = wheel_mesh(); pitch = g.WHEEL_W + .0005
    for k in range(4):
        x = (k - 1.5) * pitch
        if k == 0: mk('M_wheel_0', wm, MT.number_brass(), loc=(x, ax[1], ax[2]), rest=Matrix.Identity(4))
        else: same(f'M_wheel_{k}', 'M_wheel_0', (x, ax[1], ax[2]))
    e = 2 * pitch + .0005; fr = hood_mesh(e); y0 = -math.sqrt(.196 ** 2 - e ** 2) - .00015; q = np.linspace(math.pi / 2, 1.5 * math.pi, 48); rp = HOOD_R + .0005
    P = np.vstack([np.stack([ax[1] + rp * np.cos(q), ax[2] + rp * np.sin(q)], 1), [(y0, ax[2] - rp), (y0, ax[2] + rp)]])
    for s in (-1, 1): fr += prism([P], 0, .0026, .0004).map(lambda V: np.stack([(V[:, 2] + e) * s, V[:, 0], V[:, 1]], 1))
    mk('M_counter_frame', fr, MT.brass('axle')); axl = rod((-e - .0058, *ax[1:]), (e + .0058, *ax[1:]), .00145, n=40)
    for s in (-1, 1): axl += hexhead(.0062, .0024, 48).tf(Matrix.Translation((s * (e + .0026), *ax[1:])) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y'))
    mk('M_counter_axle', axl, st); return O

# ================================================================= motion
COVER_OPEN = math.radians(112)      # this cover angle leaves the port completely free
def pose(objs, arm=0., gate=1., slats=None, wheels=(0, 0, 0, 0), bow=0., cover=0.):
    """still pose without keys, same meaning as rigid.npz"""
    for name, path, i, v in _channels(arm, gate, np.ones(geo.N_SLATS) if slats is None else slats, wheels, bow, cover):
        o = objs[name]
        if path == 'value': o.data.shape_keys.key_blocks['bow'].value = v
        else: getattr(o, path)[i] = v
def _channels(arm, gate, slats, wheels, bow, cover):
    """rigid.npz values (numbers or arrays (F, 3)) -> object, path, index, value"""
    sl = np.asarray(slats); wh = np.asarray(wheels); c = geo.pol(geo.PORT_RC, geo.PORT_PHI); u = geo.PORT_RC / geo.R_IN; lift = (1 - u * u) ** 2; slope = -4 * u * (1 - u * u) / geo.R_IN; r = geo.PORT_RC
    out = [('M_arm', 'rotation_euler', 2, -np.asarray(arm, float)), ('M_gate', 'location', 2, (np.asarray(gate, float) - 1) * geo.DROP), ('M_lid', 'value', None, np.asarray(bow, float)), ('M_cover', 'rotation_euler', 2, np.asarray(cover, float)),
        ('M_cover_base', 'location', 2, geo.DEPTH + geo.LID_T + np.asarray(bow, float) * lift), ('M_cover_base', 'rotation_euler', 0, np.asarray(bow, float) * slope * c[1] / r), ('M_cover_base', 'rotation_euler', 1, -np.asarray(bow, float) * slope * c[0] / r)]
    out += [(f'M_slat_{i:02d}', 'location', 2, (sl[..., i] - 1) * geo.DROP) for i in range(geo.N_SLATS)]; out += [(f'M_wheel_{k}', 'rotation_euler', 0, -wh[..., k]) for k in range(4)]; return out
def key_film(objs, rigid_npz_path, frame_offset=0):
    """three linear keys per film frame (f - .25, f, f + .25), so the blur is exact. f = row + frame_offset"""
    z = np.load(rigid_npz_path) if isinstance(rigid_npz_path, str) else rigid_npz_path; F = z['arm'].shape[0]; t = (np.arange(F)[:, None] + frame_offset + np.array([-.25, 0, .25])).ravel().astype(np.float32); acts = {}
    for name, path, i, v in _channels(*(z[k] for k in ('arm', 'gate', 'slats', 'wheels', 'bow', 'cover'))):
        ob = objs[name]; idb = ob.data.shape_keys if path == 'value' else ob; dp = 'key_blocks["bow"].value' if path == 'value' else path
        if idb.name not in acts:
            idb.animation_data_clear(); ad = idb.animation_data_create(); ac = bpy.data.actions.new('film_' + name); sl = ac.slots.new(idb.id_type, idb.name); ad.action = ac; ad.action_slot = sl
            acts[idb.name] = ac.layers.new('film').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
        fc = acts[idb.name].fcurves.new(dp, index=i or 0); v = np.asarray(v, np.float32).reshape(-1); fc.keyframe_points.add(len(v)); fc.keyframe_points.foreach_set('co', np.stack([t, v], 1).ravel())
        fc.keyframe_points.foreach_set('interpolation', np.ones(len(v), np.int32)); fc.update()
    return objs
