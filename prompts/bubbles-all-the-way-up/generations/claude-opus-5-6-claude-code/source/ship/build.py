"""The whole ship, a kilometre long: assets/ship.blend, collection `ship`.    b cpu ship/build.py -- [clay]
Cabin frame as everywhere: her window at 0,0,0, x along the ship, -y towards the camera, z up, metres. hull.blend fills x -36 to 25, z -22 to 6; this is everything else.
It was never designed. It began as the small ship at the left end; every generation bolted on what it needed. From right to left:
  engine block 326 to 440 | tank farm 176 to 318 | crates 94 to 160 | command tower 68 to 88 | her house -92 to 64 | the drum -246 to -104 with radiators above | harbour with small boats -392 to -262 | burnt-out module -470 to -404 | the first ship and its dust shield -562 to -476
Rule: nothing may throw a new shadow on the piece of hull that the director has approved (still 4). check() at the end looks for it."""
import bpy, sys; bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
sys.path[:0] = [ROOT + "/hull", ROOT + "/ship"]
import numpy as np
from parts import *
import parts, far
import paint
from skin import plates
CLAY = "clay" in sys.argv; C = bpy.data.collections.new("ship"); bpy.context.scene.collection.children.link(C); T0 = time.time()
M = paint.all_of_them(); M["plate"] = plates("ship_plate")
if CLAY:
    for k in M: m, g = material("c_" + k); g.out(g.shader("ShaderNodeBsdfDiffuse", Color=(.2, .2, .2))); M[k] = m
B = {k: Bag() for k in M}; rng = np.random.default_rng(5); ar = lambda q: np.array(q, float); BOX = []      # BOX: rough boxes of all large parts, for check()

# ---------------------------------------------------------------- frames: a flat piece (u, v, h) is laid on a wall, a drum, a disc
def wall(O, U, V): O, U, V = ar(O), ar(U), ar(V); U, V = U / np.linalg.norm(U), V / np.linalg.norm(V); N = np.cross(U, V); return lambda p: O + p[:, :1] * U + p[:, 1:2] * V + p[:, 2:3] * N
def drum(x0, yc, zc, R): return lambda p: np.stack([x0 + p[:, 0], yc - (R(p[:, 0]) if callable(R) else R + 0 * p[:, 0]) * np.cos(p[:, 1]) - p[:, 2] * np.cos(p[:, 1]), zc + (R(p[:, 0]) if callable(R) else R + 0 * p[:, 0]) * np.sin(p[:, 1]) + p[:, 2] * np.sin(p[:, 1])], 1)      # v = angle: 0 to the camera, up is positive
def post(xc, yc, z0, R): return lambda p: np.stack([xc - (R + p[:, 2]) * np.sin(p[:, 1]), yc - (R + p[:, 2]) * np.cos(p[:, 1]), z0 + p[:, 0]], 1)      # an upright drum: u = height, v = angle, 0 to the camera
def disc(x, yc, zc, s=1): return lambda p: np.stack([x + s * p[:, 2], yc + p[:, 1] * np.cos(p[:, 0]), zc - s * p[:, 1] * np.sin(p[:, 0])], 1)                                                    # u = angle, v = radius; s = +1 looks to +x
def lay(piece, f, at=(0, 0, 0)): return f(np.asarray(piece[0], float) + at), piece[1], piece[2]
def turned(prof, x, yc, zc, n=64, s=1, rub=.02): v, f, e = lathe(prof, n, rub=rub); return np.stack([x + s * v[:, 2], yc + v[:, 0], zc + v[:, 1]], 1), f, e          # lathe round an axis along x: prof = (radius, x)
def solid(x0, x1, y0, y1, z0, z1, bag="dark", tone=0., bev=.0):
    c = ar([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]); B[bag].add((c, [np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])], 0.), tone=tone)
def bar3(p, q, r=.3, bag="lattice", n=8, tone=None): B[bag].add(tube([ar(p), ar(q)], r, n), tone=rng.normal(0, .3) if tone is None else tone)
def truss(p, q, w, bays, up=(0, 0, 1), rc=.4, rd=.22, bag="lattice"): far.truss(B[bag], p, q, w, bays, up, rc, rd)

def cut(u0, u1, v0, v1, big, r):
    """strakes along the ship, joints on the frames, as on any real hull. A few plates run over two or three frames, a few are cut up"""
    nu, nv = max(1, round((u1 - u0) / big[0])), max(1, round((v1 - v0) / big[1])); q = r.choice((.72, 1., 1., 1.36), nv); V = v0 + (v1 - v0) * np.r_[0, np.cumsum(q)] / q.sum(); du = (u1 - u0) / nu; out = []
    for a, b in zip(V[:-1], V[1:]):
        i = 0
        while i < nu:
            k = min(nu - i, int(r.choice((1, 2, 3), p=(.52, .34, .14)))); c, d = u0 + du * i, u0 + du * (i + k); i += k; o = r.random()
            if k == 1 and o < .10: m = (c + d) / 2; out += [(c, m, a, b), (m, d, a, b)]
            elif k == 1 and o < .18: m = (a + b) / 2; out += [(c, d, a, m), (c, d, m, b)]
            else: out.append((c, d, a, b))
    return out
def tiles(f, u0, u1, v0, v1, big=(7., 4.5), seed=0, lift=.10, gens=(.60, .27, .09, .03, .01), lost=0., tone=0., bag="far", gap=.02, scale=(1., 1.), nv=1, deep=.3, skip=None):
    """covers a face with plates. Age goes in whole patches, not plate by plate. scale = metres per unit of u and v (a drum's v is an angle)"""
    r = np.random.default_rng(seed); ph = r.uniform(0, 9, 4); G_ = np.cumsum(gens) / sum(gens)
    for a, b, c, d in cut(u0, u1, v0, v1, (big[0] / scale[0], big[1] / scale[1]), r):
        x, y = (a + b) / 2 * scale[0], (c + d) / 2 * scale[1]
        if r.random() < lost or (skip and skip((a + b) / 2, (c + d) / 2)): continue
        w, h = (b - a) * scale[0] - 2 * gap, (d - c) * scale[1] - 2 * gap
        if w < .3 or h < .3: continue
        z = .5 + .5 * math.sin(x * .071 + ph[0]) * math.sin(y * .115 + ph[1]); g = int(np.searchsorted(G_, min(max(z * z + r.normal(0, .07), 0), .9999))); up = lift * (.25 + r.random() ** 3); v, q, e = slab(w, h, -deep, up, .03, max(1, int(nv * (d - c)) if nv > 1 else 1)); loc = v.copy(); v = v + (gap, gap, 0); v = np.c_[v[:, 0] / scale[0] + a, v[:, 1] / scale[1] + c, v[:, 2]]
        B[bag].add((f(v), q, e), tone=tone + r.normal(0, .17) + .45 * math.sin(x * .043 + ph[2]) * math.sin(y * .09 + ph[3]) + (-.7 if r.random() < .03 else 0) + (.55 if r.random() < .03 else 0), wh=(w, h, g), local=loc)
def ribs(f, us, v0, v1, h=.35, w=.22, bag="part", nv=2, sv=1.):
    """frames standing on a wall: in the low sun each draws its own shadow. us = where, sv = metres per unit of v"""
    for u in us: v, q, e = slab(w, (v1 - v0) * sv, 0., h, .02, nv); B[bag].add((f(np.c_[v[:, 0] + u - w / 2, v[:, 1] / sv + v0, v[:, 2]]), q, e), tone=rng.normal(0, .3))
def glazing(f, u, v, w, h, on, tone=0., sv=1., h0=.16, frame=.11):
    """one window: glass set back in a raised frame, so that the low sun draws its edge. on = somebody is at home; the glass knows its own coordinates (-1 to 1) for the light behind it"""
    B["lit" if on else "glass"].add((f(ar([(u - w / 2, v - h / 2 / sv, h0), (u + w / 2, v - h / 2 / sv, h0), (u + w / 2, v + h / 2 / sv, h0), (u - w / 2, v + h / 2 / sv, h0)])), [np.array([[0, 1, 2, 3]])], 0.), tone=tone, local=ar([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]))
    for a, b, c, d in ((-w / 2 - frame, -w / 2, -h / 2 - frame, h / 2 + frame), (w / 2, w / 2 + frame, -h / 2 - frame, h / 2 + frame), (-w / 2, w / 2, h / 2, h / 2 + frame), (-w / 2, w / 2, -h / 2 - frame, -h / 2)):
        c_ = ar([(u + x, v + y / sv, z) for x in (a, b) for y in (c, d) for z in (.0, h0 + .17)]); B["part"].add((f(c_), [np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]])], 0.), tone=tone * .5)
def panes(f, us, vs, size=(.9, .9), lit=.12, seed=0, h=.16, rate=.8, sv=1.):
    """small windows in rows. lit = share of those where somebody is at home, sv = metres per unit of v"""
    r = np.random.default_rng(seed)
    for v in vs:
        for u in us:
            if r.random() < rate: glazing(f, u, v, *size, r.random() < lit, r.normal(0, .5), sv, min(h, .2))
def block(x0, x1, y0, y1, z0, z1, seed=0, big=(7., 4.5), faces="FRTD", windows=None, frame=.32, **kw):
    """a house: a dark core, plates on the faces one can see (F to the camera, R to the sun, T roof, D underside)"""
    solid(x0 + .1, x1 - .1, y0 + .1, y1 - .1, z0 + .1, z1 - .1); BOX.append((x0, x1, y0, y1, z0, z1)); fs = {"F": (wall((x0, y0, z0), (1, 0, 0), (0, 0, 1)), x1 - x0, z1 - z0), "R": (wall((x1, y0, z0), (0, 1, 0), (0, 0, 1)), y1 - y0, z1 - z0), "T": (wall((x0, y0, z1), (1, 0, 0), (0, 1, 0)), x1 - x0, y1 - y0), "D": (wall((x0, y1, z0), (1, 0, 0), (0, -1, 0)), x1 - x0, y1 - y0)}
    for i, k in enumerate(faces): f, w, h = fs[k]; tiles(f, 0, w, 0, h, big, seed * 10 + i, **kw); (k in "FT" and w > 2.2 * big[0]) and ribs(f, np.arange(0, w + .1, w / max(1, round(w / big[0]))), 0, h, frame, .26)
    if windows: f, w, h = fs["F"]; du, dv, lit = windows; panes(f, np.arange(du * .7, w - du * .4, du), np.arange(dv * .6, h - dv * .3, dv), lit=lit, seed=seed)
def hoop(x, yc, zc, R, r=.35, bag="lattice", a0=0., a1=360., n=72): a = np.radians(np.linspace(a0, a1, n)); B[bag].add(tube(np.c_[np.full(n, x), yc - R * np.cos(a), zc + R * np.sin(a)], r, 8, a1 - a0 < 360), tone=rng.normal(0, .3))
def line(points, r=.25, bag="pipe", soften=3., n=10, tone=0.): B[bag].add(tube(soft([ar(p) for p in points], soften, 7), r, n), tone=tone)

exec(compile(open(ROOT + "/ship/house.py").read(), "house.py", "exec"))                # her house: goes on where hull.blend ends
exec(compile(open(ROOT + "/ship/blocks.py").read(), "blocks.py", "exec"))              # everything else

# ---------------------------------------------------------------- does anything stand between the sun and the hull of still 4?
def check():
    s = ar(SUN_DIR); g = np.random.default_rng(1); n = 4000; hullp = bend(np.c_[g.uniform(-16, 16, n), g.uniform(-11, 7, n), np.full(n, .02)]); more = np.c_[g.uniform(-44, 8, n), g.uniform(15, 25, n), g.uniform(8.5, 17, n)]; bad = {}
    for name, P in (("hull", hullp), ("roof", more)):
        for b in BOX:
            lo, hi = ar(b[::2]), ar(b[1::2]); a, c = (lo - P) / s, (hi - P) / s; t0 = np.minimum(a, c).max(1); t1 = np.maximum(a, c).min(1); k = ((t1 > np.maximum(t0, 0)) & (t1 > .5)).mean()
            if k > 0: bad[(name, tuple(round(float(q)) for q in b))] = round(float(k), 3)
    print("NEW SHADOWS ON THE APPROVED PIECE:", bad or "none")
check()
n = 0
for k, b in B.items():
    o = b.mesh("ship_" + k, M[k], C, as_is); n += len(o.data.polygons) if o else 0
NAME = os.environ.get("NAME", "assets/ship.blend"); f = f"{ROOT}/out/ship_{os.getpid()}.blend"; bpy.data.libraries.write(f, {C}, compress=True); os.replace(f, f"{ROOT}/{NAME}"); print(f"faces {n}, SAVED {NAME} {os.path.getsize(f'{ROOT}/{NAME}') / 1e6:.1f} MB, {time.time() - T0:.0f} s")
