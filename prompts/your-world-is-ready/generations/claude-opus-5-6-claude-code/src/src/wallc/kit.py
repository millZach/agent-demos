"""What the five rooms of `wallc` share: laptop of any stuff, slabs, roots and twigs, tufts, lights. Built on bl.py, mats.py, prims.py, sdf.py, parts.py (copied from src/wall)."""
import numpy as np

from wall import screen
from wallc import mats
from wallc.bl import (Bag, N, bpy, coll, data, hair, hsh, join, lamp, lathe, material, mesh, move, normals, quad, quats, rbox, rot, rz, scatter, sheet, spline, ss, tube, unit, vnoise)
from wallc.parts import Laptop, dolls

X, Z = 2.121, 1.193                                               # half opening
DESK = -.42                                                       # top of the desks


def slab(w, d, th, seed=0, wob=.01, power=7, top=.0, k=132, rings=16, edge=.35, f=5.):
    """uneven slab, lower face at z = 0: rounded rectangle seen from above. wob = how far the outline wanders, top = unevenness of the upper face"""
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    R = (np.abs(np.cos(a) / (w / 2)) ** power + np.abs(np.sin(a) / (d / 2)) ** power) ** (-1 / power)
    P = np.stack([np.cos(a) * R, np.sin(a) * R, 0 * a], 1)
    R = R + wob * vnoise(P, f, seed, 3)
    e = min(edge * th, .4 * th)
    b = np.linspace(0, np.pi / 2, 5)
    prof = [(s, None, th) for s in np.linspace(0, 1, rings) ** .8][:-1]
    prof += [(1, -e + e * np.sin(x), th - e + e * np.cos(x)) for x in b]
    prof += [(1, -e + e * np.cos(x), e - e * np.sin(x)) for x in b]
    prof += [(s, None, 0) for s in np.linspace(1, 0, 4)[1:]]
    V = []
    for s, o, z in prof:
        r = np.maximum((R - e) * s if o is None else R + o, 1e-5)
        V.append(np.stack([np.cos(a) * r, np.sin(a) * r, np.full(k, z)], 1))
    V = np.stack(V)
    up = V[..., 2] > th * .5
    V[..., 2] += up * top * vnoise(V * (1, 1, 0), f * 1.4, seed + 5, 3)
    n = len(prof)
    I, K = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    F = np.stack([I * k + K, (I + 1) * k + K, (I + 1) * k + (K + 1) % k, I * k + (K + 1) % k], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F


def pebble(seed, n=14, sc=(1, 1, .6), wob=.25, f=1.3):
    """unit stone"""
    u, v = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n, endpoint=False), indexing="ij")
    P = np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u)], -1).reshape(-1, 3)
    P = P * (1 + wob * vnoise(P, f, seed, 2))[:, None] * sc
    m = 2 * n
    I, K = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    return P, np.stack([I * m + K, (I + 1) * m + K, (I + 1) * m + (K + 1) % m, I * m + (K + 1) % m], -1).reshape(-1, 4)


def protos(name, shapes, mat):
    """[(V, F)] -> collection of objects for scatter()"""
    k = coll(name)
    for i, s in enumerate(shapes):
        mesh(f"{name}_{i:02d}", s[0], s[1], mat, s[2] if len(s) > 2 else None, True, k)
    return k


def rand_rot(r, n, tilt=180.):
    """random turns; tilt = how far (degrees) they leave the upright"""
    a, b, t = r.uniform(0, 2 * np.pi, n), r.uniform(0, 2 * np.pi, n), np.radians(tilt) * r.random(n)
    q1 = np.stack([np.cos(a / 2), 0 * a, 0 * a, np.sin(a / 2)], 1)
    q2 = np.stack([np.cos(t / 2), np.sin(t / 2) * np.cos(b), np.sin(t / 2) * np.sin(b), 0 * t], 1)
    return qmul(q2, q1)


def qmul(a, b):
    w, x, y, z = a.T
    W, X_, Y, Z_ = b.T
    return np.stack([w * W - x * X_ - y * Y - z * Z_, w * X_ + x * W + y * Z_ - z * Y, w * Y - x * Z_ + y * W + z * X_, w * Z_ + x * Y - y * X_ + z * W], 1)


def walk(r, p, d, L, n, wild=.35, pull=(0, 0, 0), k=.0):
    """random walk of a root or twig: n points, length L"""
    p, d = np.asarray(p, float), unit(np.asarray(d, float))
    out, v = [p], np.zeros(3)
    for i in range(n - 1):
        v = .6 * v + r.normal(0, wild / 2, 3)
        d = unit(d + (v + np.asarray(pull) * .5) / n * 3)
        p = p + d * L / (n - 1)
        out.append(p)
    return np.array(out)


def roots(bag, r, p, d, L, rad, depth=2, wild=.5, pull=(0, 0, -.6), kids=(2, 5), nv=8, end=.25, spread=1.1, step=.035):
    """a root or twig with its branches"""
    n = max(6, int(L / step))
    P = walk(r, p, d, L, n, wild, pull)
    R = rad * (1 - (1 - end) * np.linspace(0, 1, n)) * (1 + .13 * r.normal(0, 1, n))
    bag.tube(P, R, nv)
    if depth > 0:
        for _ in range(int(r.integers(*kids))):
            i = int(r.uniform(.2, .95) * (n - 1))
            t = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
            roots(bag, r, P[i], unit(t + r.normal(0, spread * .6, 3)), L * r.uniform(.3, .6), R[i] * r.uniform(.45, .75), depth - 1, wild, pull, kids, max(5, nv - 1), end, spread, step)


def laptop(c, at, yaw, base, lid=None, bezel=None, w=.58, lean=16, seed=0, t=19.9, scene=None, th=(.030, .022), wob=.006, power=9, top=.002, border=.030, strength=2.0, tint=(1, 1, 1), deep=None):
    """two slabs with a hinge LID and the shining screen. Returns the Laptop; put keys on it with .keys(), end with .shut()"""
    L = Laptop(c, at, yaw, w, lean, seed, t, th[0], deep, border)
    b = Bag(seed)
    b.add(slab(L.W, L.D, th[0], seed + 1, wob, power, top), L.at, L.R)
    b.done("LAPTOP_BASE", base, c)
    V, F = slab(L.W, L.h + 2 * border, th[1], seed + 2, wob, power, 0)
    V = V + (0, (L.h + 2 * border) / 2, -th[1])                    # shining side at z = 0
    b = Bag(seed + 1)
    b.add((V @ L.lidR().T + L.hinge, F), g=V)
    L.on_lid(b.done("LAPTOP_LID", lid or base, c))
    if bezel:
        b, m, q = Bag(seed + 2), .010, L.border
        for x, y, sx, sy in ((0, q - m / 2, w + 2 * m, m), (0, q + L.h + m / 2, w + 2 * m, m), (-w / 2 - m / 2, q + L.h / 2, m, L.h), (w / 2 + m / 2, q + L.h / 2, m, L.h)):
            V, F = rbox((sx, sy, .012), .002, 2)
            V = V + (x, y, .003)
            b.add((V @ L.lidR().T + L.hinge, F), g=V)
        L.on_lid(b.done("BEZEL", bezel, c))
    L.screen(.0035, scene, strength, tint)
    return L


def soil(name="soil", col=(.075, .043, .024), dark=(.022, .012, .007), pale=(.17, .115, .07), rough=.95, wet=0.0, bump=.006):
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    a, b, d = n.noise(co, 3, 5, .6), n.noise(co, 24, 5, .7), n.noise(co, 130, 3, .7)
    c = n.mix(dark, col, n.ramp(a, .3, .65))
    c = n.mix(c, pale, n.math("MULTIPLY", n.ramp(b, .56, .74), n.ramp(a, .35, .7, .15, .8)))
    c = n.mix(c, dark, n.ramp(d, .55, .7, 0, .7))
    v = n.voro(co, 55, "F1")
    g = n.voro(co, 210, "F1")                                      # grains
    c = n.mix(c, pale, n.math("MULTIPLY", n.ramp(n.voro(co, 210, "F1", out="Color"), .86, .93), .22))
    h = n.math("ADD", n.math("MULTIPLY", b, 1.0), n.math("ADD", n.math("MULTIPLY", d, .35), n.math("ADD", n.math("MULTIPLY", v, -.5), n.math("MULTIPLY", g, -.22))))
    n.out(n.principled(Base_Color=c, Roughness=n.ramp(b, .3, .7, rough - .35 * wet, rough), Specular_IOR_Level=.3 + .3 * wet, Normal=n.bump(h, bump, .9)))
    return m


def stone(name, col=(.20, .19, .175), dark=(.07, .065, .06), rough=.7, wet=0.0, obj=True, bump=.003, scale=1.0, moss=0.0):
    """rock; wet = water film on it"""
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"] if obj else n.attr("g", "Vector")
    co = n.vec("SCALE", co, scale=scale)
    a, b, d = n.noise(co, 2.2, 5, .62), n.noise(co, 19, 5, .7), n.noise(co, 120, 3, .7)
    c = n.mix(dark, col, n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", b, .4)), .36, .62))
    c = n.mix(c, (.33, .31, .28), n.ramp(d, .60, .74, 0, .35))
    f = n.ramp(n.noise(co, 1.3, 4, .6), .60 - .35 * wet, .68 - .30 * wet) if wet else 0.0
    if wet:
        c = n.mix(c, n.mix((0, 0, 0), c, .42), f)
    if moss:
        up = n.sep(n.node("ShaderNodeNewGeometry").outputs["Normal"])[2]
        g = n.math("MULTIPLY", n.ramp(n.noise(co, 4, 6, .7), .5, .62), n.ramp(up, -.4, .6, .3, 1), clamp=True)
        c = n.mix(c, n.mix((.018, .035, .008), (.06, .09, .018), d), n.math("MULTIPLY", g, moss))
    h = n.math("ADD", n.math("MULTIPLY", b, 1.0), n.math("MULTIPLY", d, .25))
    p = n.principled(Base_Color=c, Roughness=n.ramp(b, .3, .7, rough - .12, rough + .1), Normal=n.bump(h, bump, .8))
    if wet:
        n.put(p.inputs["Coat Weight"], n.math("MULTIPLY", f, wet))
        n.put(p.inputs["Coat Roughness"], .06)
        n.put(p.inputs["Coat Normal"], n.bump(n.noise(co, 9, 3, .5), .003, .6))
    n.out(p)
    return m


def flesh(name, col, sub=.35, radius=(.02, .008, .005), rough=.4, coat=0.0, bump=None, scale=60, attr=None, spec=.5, coat_rough=.08):
    """living skin. attr = name of a colour attribute that is multiplied"""
    m, n = material(name)
    co = n.node("ShaderNodeTexCoord").outputs["Object"]
    b = n.noise(co, scale, 4, .65)
    c = n.mix(np.array(col) * .72, np.minimum(np.array(col) * 1.22, 1), n.ramp(n.noise(co, scale / 6, 4, .6), .3, .7))
    if attr:
        c = n.mix(c, n.attr(attr, "Color"), 1.0, "MULTIPLY")
    v = n.voro(co, scale, "DISTANCE_TO_EDGE")
    h = n.math("ADD", n.ramp(v, 0, .25), n.math("MULTIPLY", b, .5))
    p = n.principled(Base_Color=c, Roughness=n.ramp(b, .3, .7, rough - .08, rough + .1), Subsurface_Weight=sub, Subsurface_Radius=radius, Subsurface_Scale=1.0, Specular_IOR_Level=spec, Coat_Weight=coat, Coat_Roughness=coat_rough)
    if bump:
        n.put(p.inputs["Normal"], n.bump(h, bump, .8))
    n.out(p)
    return m


def fur(name="fur", rough=.35, radial=.5, tint=None):
    """hair with the colour of the attribute "col" per strand"""
    m, n = material(name)
    h = n.node("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "COLOR"
    col = n.attr("col", "Color")
    if tint:
        col = n.mix(col, tint, 1.0, "MULTIPLY")
    n.put(h.inputs["Color"], col)
    n.put(h.inputs["Roughness"], rough)
    n.put(h.inputs["Radial Roughness"], radial)
    n.put(h.inputs["Random Roughness"], .3)
    n.out(h)
    return m


def box_wall(c, mat, d, seed=0, y0=.05, sides="LRBFC", wob=.004, hole=None, floor=None, ceil=None, back=None):
    """plain shell; hole = (x0, x1, z0, z1) of a window in the back wall"""
    from wallc.parts import shell
    if hole is None:
        return shell(c, d, mat, floor or mat, ceil or mat, back, "L" in sides, "R" in sides, y0, wob, -Z + .016, Z - .016, seed=seed)
    o = shell(c, d, mat, floor or mat, ceil or mat, False, "L" in sides, "R" in sides, y0, wob, -Z + .016, Z - .016, seed=seed)
    x0, x1, z0, z1 = hole
    b = Bag(seed)
    for a, e, f, g in ((-X, x0, -Z, Z), (x1, X, -Z, Z), (x0, x1, -Z, z0), (x0, x1, z1, Z)):
        if e - a > .001 and g - f > .001:
            n, m = max(2, int((e - a) / .05)), max(2, int((g - f) / .05))
            b.add(sheet((a, d, f), (e - a, 0, 0), (0, 0, g - f), n, m))
    b.done("WALL_B", back or mat, c)
    return o


def slot(c, name, fn):
    """builds once per process and keeps the mesh (four copies of a room in one picture)"""
    return fn()


def weathered(name, dark=(.060, .054, .047), light=(.255, .238, .208), warm=(.20, .135, .080), worn=.4, rough=.86, dust=0.0, nails=None, wet=0.0):
    """old boards without paint: open grain, cracks along it, knots, gray skin and warm wood below. g.x runs along the grain"""
    m, n = material(name)
    g, tone = n.attr("g", "Vector"), n.attr("tone")
    bend = n.noise(n.vec("MULTIPLY", g, (1.1, 5, 5)), 1.0, 3, .6)
    x, y, z = n.sep(g)
    kn = n.node("ShaderNodeTexVoronoi", {"Vector": n.vec("MULTIPLY", g, (1.25, 6.5, 6.5)), "Scale": 1.0, "Randomness": 1.0}, voronoi_dimensions="3D", feature="F1")
    kd, kc = kn.outputs["Distance"], kn.outputs["Color"]
    knot = n.math("MULTIPLY", n.ramp(kd, .34, .0), n.ramp(n.sep(kc)[0], .66, .70))
    q = n.vec("ADD", n.vec("MULTIPLY", g, (1.3, 46, 46)), n.comb(0, n.math("ADD", n.math("MULTIPLY", bend, 5.0), n.math("MULTIPLY", knot, 5.0)), 0))
    a = n.noise(q, 1.0, 4, .62)
    fine = n.noise(n.vec("MULTIPLY", q, (3.0, 5.5, 5.5)), 1.0, 3, .65)
    crack = n.ramp(n.noise(n.vec("MULTIPLY", q, (.9, 1.9, 1.9)), 1.0, 2, .5), .655, .70)
    c = n.mix(dark, light, n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", fine, .4)), .34, .64))
    patch = n.noise(g, 2.3, 6, .72)
    c = n.mix(c, n.mix(c, warm, .75), n.math("MULTIPLY", n.ramp(patch, .50, .64), worn))
    c = n.mix(c, n.mix((.50, .50, .52), (1.30, 1.26, 1.20), tone), 1.0, "MULTIPLY")
    c = n.mix(c, (.045, .028, .018), n.math("MULTIPLY", knot, .8))
    c = n.mix(c, (.008, .007, .006), n.math("MULTIPLY", crack, .9))
    c = n.mix(c, n.mix(c, (.018, .016, .013), .7), n.ramp(n.noise(g, 1.1, 5, .66), .54, .72))
    ro = n.math("SUBTRACT", rough, n.math("MULTIPLY", n.ramp(patch, .5, .7), .12 + .4 * wet))
    c, ro = mats._dust(n, c, ro, dust, g)
    h = n.math("ADD", n.math("MULTIPLY", crack, -1.6), n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", fine, .45)))
    n.out(n.principled(Base_Color=c, Roughness=ro, Specular_IOR_Level=.35, Normal=n.bump(h, .0020, .9)))
    return m


def drape(p, q, w, sag, nu=60, nv=26, seed=0):
    """points of a net or cloth hung between p and q, w long"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = p + (q - p) * s[..., None] + np.array([0, 0, -1.0]) * (t * w + sag * 4 * s * (1 - s) * (1 - .3 * t))[..., None]
    return P, s, t
