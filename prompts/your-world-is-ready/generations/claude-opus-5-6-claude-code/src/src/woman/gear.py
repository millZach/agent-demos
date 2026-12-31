"""Small things of hers, made in Blender: chair, glasses, pencil, drawstring, hair tie. All in world metres."""
import bpy, math
import os
import numpy as np
from mathutils import Matrix, Vector
from woman import pose


def curve(name, lines, rad, mat, col, res=3, cyclic=False, fill=6):
    """round tubes along lines (rad: one number or one per point)"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1.0; c.bevel_resolution = fill; c.resolution_u = res; c.use_fill_caps = True
    for l in lines:
        r = np.broadcast_to(rad, len(l)); s = c.splines.new("NURBS"); s.points.add(len(l) - 1); s.order_u = 4; s.use_endpoint_u = not cyclic; s.use_cyclic_u = cyclic
        for p, q, w in zip(s.points, l, r): p.co = (*q, 1); p.radius = float(w)
    if mat: c.materials.append(mat)
    o = bpy.data.objects.new(name, c); col.objects.link(o); return o


def solid(name, v, f, mat, col, bevel=0., seg=3, sub=0, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f]); me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    return o


def sweep(name, path, sec, mat, col, bevel=.003, up=(0, 0, 1), scale=None):
    """a bar: section sec (x across, y up) along a path"""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; X = np.cross(T, up); X /= np.linalg.norm(X, axis=1)[:, None]; Y = np.cross(X, T); s = np.asarray(sec, float); n, m = len(P), len(s); k = np.ones(n) if scale is None else np.asarray(scale); V = np.concatenate([P[i] + k[i] * (s[:, :1] * X[i] + s[:, 1:] * Y[i]) for i in range(n)]); F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]; return solid(name, V, F, mat, col, bevel)


CX, CY = -.055, -.625


def chair(col, m):
    """an old kitchen chair of beech, painted once, rubbed through where hands and legs have been"""
    rng = np.random.default_rng(4); n = 25; g = np.linspace(-1, 1, n); X, Y = np.meshgrid(g, g, indexing="ij"); e = np.maximum(np.abs(X), np.abs(Y)); r = (np.abs(X) ** 5 + np.abs(Y) ** 5) ** .2; k = np.where(r > 1e-6, e / np.maximum(r, 1e-6), 1); wx = .205 - .018 * (Y < 0) * -Y; px, py = X * k * wx, Y * k * .200; dish = -.0065 * (1 - np.clip(np.hypot(X * 1.05, Y + .1), 0, 1) ** 2) - .004 * np.clip(np.abs(Y) - .8, 0, 1) * (Y > 0) / .2
    top = np.stack([CX + px, CY + py, .4515 + dish], -1).reshape(-1, 3); bot = np.stack([CX + px * .985, CY + py * .985, np.full(X.shape, .4265)], -1).reshape(-1, 3); I = np.arange(n * n).reshape(n, n); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); rim = np.concatenate([I[:, 0], I[-1, 1:], I[-2::-1, -1], I[0, -2:0:-1]]); r2 = np.roll(rim, -1); F = np.concatenate([Q, Q[:, ::-1] + n * n, np.stack([rim, rim + n * n, r2 + n * n, r2], 1)]); solid("W_seat", np.concatenate([top, bot]), F, m, col, .005, 4)
    sec = lambda a, b: [(a * math.cos(t) * (1 if abs(math.cos(t)) < .7 else 1), b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]
    for sx in (-1, 1):
        leg = [(CX + sx * (.170 + .018 * q), CY + .165 + .014 * q, .428 - .428 * q) for q in np.linspace(0, 1, 9)]; sweep("W_leg", leg, sec(.017, .017), m, col, 0, (0, 1, 0), np.interp(np.linspace(0, 1, 9), [0, .25, 1], [1.05, 1.1, .78]))
        q = np.linspace(0, 1, 22); z = .815 * q; y = CY - .185 - .055 * np.maximum(1 - 2 * q, 0) ** 1.5 - .075 * np.clip((q - .52) / .48, 0, 1) ** 1.25; sweep("W_post", np.stack([CX + sx * (.178 - .012 * q), y, z], 1), sec(.0145, .0185), m, col, 0, (0, 1, 0), np.interp(q, [0, .5, .95, 1], [.85, 1.12, .95, .72]))
        sweep("W_rung", [(CX + sx * (.181 - .003 * q), CY + .176 - .37 * q, .21 + .012 * q) for q in np.linspace(0, 1, 7)], sec(.0085, .0085), m, col, 0)
    sweep("W_rungf", [(CX - .178 + .356 * q, CY + .172, .25) for q in np.linspace(0, 1, 7)], sec(.009, .009), m, col, 0)
    for z, hh in ((.755, .030), (.625, .021)):
        q = np.linspace(-1, 1, 15); yb = CY - .185 - .075 * max(0, (z / .815 - .52) / .48) ** 1.25; path = np.stack([CX + q * .168, yb - .020 * (1 - q * q) + .004, np.full(15, z) + .006 * (1 - q * q)], 1); s = [(x, y) for x, y in ((-.0065, -hh), (.0065, -hh), (.0075, 0), (.0065, hh), (-.0065, hh), (-.0055, 0))]; sweep("W_slat", path, s, m, col, .004)


# arm of the glasses, head mm: from the upper third of the rim over the root of the ear (top 19 mm above the eyes at y -84) and down behind it, between ear and head
TEMPLE = [(54.6, 22.0, 5.6), (61.0, 21.0, 6.4), (67.4, 15.5, 7.2), (70.4, -10, 11.6), (71.9, -40, 16.2), (72.8, -62, 19.6), (74.2, -77, 21.8), (75.0, -87, 23.0), (73.2, -93, 17.0), (71.6, -95.5, 7.0), (70.9, -97, -2.0), (70.2, -99, -11.0), (69.4, -100, -19.0)]
# the end of the arm stood up to 14 mm away from the ear and got lost in the shadow (lead, 30 December, 16:06): now it follows the back of the ear, 2 mm away from it, and goes further down
HOOK = os.environ.get("WOMAN_HOOK", "1") == "1"
if HOOK: TEMPLE = TEMPLE[:8] + [(73.8, -93.2, 17.0), (72.9, -95.3, 7.0), (72.6, -95.0, -2.0), (72.2, -92.8, -11.0), (71.6, -90.2, -19.0), (70.8, -87.0, -27.0)]


def glasses(col, J, metal, glass):
    """thin round-ish metal frame, a little too low on the nose. Head space mm"""
    R, o = J["Rh"], J["head"]; W = lambda p: np.asarray(p, float) @ R.T * 1e-3 + o; a = np.linspace(0, 2 * math.pi, 49)[:-1]; tilt = math.radians(9)
    def rim(sx, k=1.0, y0=0.0):
        x, z = 24.0 * np.cos(a) * k, 21.0 * np.sin(a) * k - 1.8 * k * np.cos(2 * a) * 0 + 1.2 * np.sin(a) * np.abs(np.sin(a)) * k; X = sx * (33.5 + x); zz = -5.5 + z; y = 27.0 - .006 * (np.abs(X) - 9) ** 2 * .55 - (zz + 5) * -math.tan(tilt) + y0; return np.stack([X, y, zz], 1)
    L = [W(rim(s)) for s in (1, -1)]; curve("W_rims", L, .00095, metal, col, 4, True)
    curve("W_bridge", [W([(9.6, 25.2, .5), (6.0, 28.0, 2.6), (0, 29.6, 3.6), (-6.0, 28.0, 2.6), (-9.6, 25.2, .5)])], .00095, metal, col, 6)
    for sx in (1, -1):
        curve("W_temple", [W([(sx * x, y, z) for x, y, z in TEMPLE])], [.0009, .0010, .0008, .0008, .0008, .0008, .0008, .0011, .0015, .0017, .0017, .0015] + [.0014] * HOOK + [.0013], metal, col, 6)
        curve("W_pad", [W([(sx * 9.4, 24.6, -7), (sx * 8.0, 20.0, -8), (sx * 9.6, 17.0, -9.5)])], .0004, metal, col, 4); p = rim(sx, .985); c = p.mean(0) + [0, 1.6, 0]; rg = [c] ; V = [c]; F = []
        for q in (.35, .7, 1.0): V += [tuple(c * (1 - q) + v * q + np.array([0, -1.6 * (q * q) + 1.6 * q * 0, 0]) * 0) for v in p]
        n = len(p)
        for j in range(n): F.append((0, 1 + j, 1 + (j + 1) % n)); [F.append((1 + k * n + j, 1 + (k + 1) * n + j, 1 + (k + 1) * n + (j + 1) % n, 1 + k * n + (j + 1) % n)) for k in range(2)]
        V = np.array(V); back = V - [0, 1.3, 0]; m = len(V); F2 = F + [tuple(q + m for q in f[::-1]) for f in F]; rimi = range(1 + 2 * n, 1 + 3 * n); F2 += [(1 + 2 * n + j, m + 1 + 2 * n + j, m + 1 + 2 * n + (j + 1) % n, 1 + 2 * n + (j + 1) % n) for j in range(n)]; solid("W_lens", W(np.concatenate([V, back])), F2, glass, col)


def pencil(col, a, b, mats):
    """six-sided, chewed at the end: wood and lead at a, rubber at b"""
    a, b = np.array(a), np.array(b); d = b - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, [0, .2, 1]); u /= np.linalg.norm(u); w = np.cross(d, u); r = .0037
    def ring(t, rad, n=6): return [a + d * t + rad * (math.cos(q) * u + math.sin(q) * w) for q in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    def tube(name, ts, m, n=6, bev=.0004):
        V = np.concatenate([ring(t, x, n) for t, x in ts]); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(ts) - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((len(ts) - 1) * n, len(ts) * n))]; return solid(name, V, F, m, col, bev, 2, 0, n > 6)
    tube("W_pencil", [(.019, r * .97), (.021, r), (L * .5, r), (L - .021, r)], mats["paint"]); tube("W_pwood", [(.0035, .0009), (.0195, r * .93)], mats["wood"], 24, 0); tube("W_plead", [(0, .0003), (.0036, .00092)], mats["lead"], 16, 0)
    tube("W_ferrule", [(L - .022, r * 1.02), (L - .020, r * 1.09), (L - .018, r * 1.0), (L - .015, r * 1.09), (L - .012, r * 1.0), (L - .008, r * 1.07)], mats["metal"], 24, 0); tube("W_rubber", [(L - .009, r * .98), (L - .002, r * .97), (L - .0006, r * .86), (L, r * .5)], mats["rubber"], 24, 0)
