"""The copper of the wall: every box a folded copper case with a rolled front edge, soldered to its neighbours, dented, brown, black, a little green, with a stamped number.
    frame.grid(sc, cells, wet={(i, j): 0..1}, soot={...}, number=True)    cells = [(i, j)]
    frame.around(sc, i, j)       one box and its neighbours' edges, for looking at single rooms"""
import os

import numpy as np

from common.box import FRONT, H, PX, PZ, W
from wall import bl
from wall.bl import N, bpy, material, mesh, vnoise

# profile: distance outwards from the opening, depth y, how much it is touched
PROF = np.array([(.0000, .062, 0), (.0000, .035, .0), (.0000, .014, .15), (-.0018, .007, .5), (-.0022, .0015, .9), (-.0005, -.0035, 1), (.0035, -.0062, 1), (.0080, -.0068, 1), (.0120, -.0052, .9), (.0148, -.0015, .5),
                 (.0156, .0025, .1), (.0150, .0060, 0), (.0170, .0072, 0), (.0210, .0070, 0), (.0252, .0070, 0)])
R0 = .010
INNER = np.array([.7, .9, 1.0, 1.0, 1.0, .95, .85, .72, .58, .40, .22, .16, .20, .24, .24])       # how much every point of the profile sees of its own room
GLOW = 3.4
VARIANTS = 5
_c = {}


def _path(n_side=260):
    """points round the opening: position, outward direction, length so far"""
    hw, hh = W / 2 - R0, H / 2 - R0
    P, D = [], []
    na, nb_ = int(n_side * 1.35), int(n_side * .76)
    for (a, b, d, n) in (((-hw, -hh), (hw, -hh), (0, -1), na), ((hw, -hh), (hw, hh), (1, 0), nb_), ((hw, hh), (-hw, hh), (0, 1), na), ((-hw, hh), (-hw, -hh), (-1, 0), nb_)):
        t = np.linspace(0, 1, n)[:, None]
        P.append(np.array(a) * (1 - t) + np.array(b) * t)
        D.append(np.tile(np.array(d, float), (n, 1)))
        a0 = np.arctan2(d[1], d[0])
        q = np.linspace(a0, a0 + np.pi / 2, 7)[1:-1]
        P.append(np.tile(np.array(b, float), (5, 1)))
        D.append(np.stack([np.cos(q), np.sin(q)], 1))
    P, D = np.vstack(P), np.vstack(D)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P + D * R0, axis=0), axis=1))]
    return P, D, s


def copper():
    if "cu" in _c:
        return _c["cu"]
    m, n = material("WALLCOPPER")
    g = n.node("ShaderNodeNewGeometry")
    co = g.outputs["Position"]
    touch = n.attr("touch")
    wet = n.node("ShaderNodeAttribute", attribute_name="wet", attribute_type="OBJECT").outputs["Fac"]
    soot = n.node("ShaderNodeAttribute", attribute_name="soot", attribute_type="OBJECT").outputs["Fac"]
    x, y, z = n.sep(n.node("ShaderNodeTexCoord").outputs["Object"])
    a, b, d = n.noise(co, 1.1, 6, .62), n.noise(co, 9, 6, .68), n.noise(co, 75, 5, .7)
    f = n.math("ADD", n.math("MULTIPLY", a, .45), n.math("MULTIPLY", b, .55))
    c = n.curve(f, [(.30, (.66, .32, .17)), (.44, (.46, .195, .095)), (.54, (.27, .105, .052)), (.64, (.11, .045, .026)), (.76, (.030, .017, .012))])
    r = n.curve(f, [(.28, .26), (.42, .34), (.55, .44), (.75, .62)])
    # heat colours beside the solder
    heat = n.math("MULTIPLY", n.ramp(n.noise(co, 4.2, 4, .6), .50, .66), n.ramp(touch, .4, 0))
    c = n.mix(c, n.mix((.22, .085, .11), (.12, .10, .15), d), n.math("MULTIPLY", heat, .55))
    # rubbed bright on the rolled edge
    rub = n.math("MULTIPLY", n.ramp(touch, .55, 1), n.ramp(n.math("ADD", n.math("MULTIPLY", b, .6), n.math("MULTIPLY", d, .4)), .44, .60))
    c = n.mix(c, (.66, .335, .185), n.math("MULTIPLY", rub, .85))
    r = n.math("SUBTRACT", r, n.math("MULTIPLY", rub, .16), clamp=True)
    # soot above warm rooms, green below wet ones and in some corners
    so = n.math("MULTIPLY", n.math("MULTIPLY", soot, n.ramp(z, .75, 1.19)), n.ramp(b, .30, .58))
    c = n.mix(c, (.006, .005, .005), so)
    v = n.math("ADD", n.math("MULTIPLY", n.ramp(z, -.7, -1.19), wet), n.math("MULTIPLY", n.ramp(n.noise(co, .8, 5, .6), .56, .70), .5))
    drip = n.noise(n.vec("MULTIPLY", co, (28, 28, 3.5)), 1.0, 5, .7)
    v = n.math("MULTIPLY", v, n.ramp(n.math("ADD", n.math("MULTIPLY", drip, .5), n.math("MULTIPLY", d, .5)), .46, .60), clamp=True)
    v = n.math("MULTIPLY", v, n.ramp(touch, 1.0, .3, .25, 1))
    c = n.mix(c, n.mix((.085, .21, .165), (.17, .30, .235), d), v)
    me = n.math("SUBTRACT", n.math("SUBTRACT", 1, v), n.math("MULTIPLY", n.math("ADD", so, n.ramp(f, .55, .75)), .45), clamp=True)
    r = n.math("ADD", r, n.math("MULTIPLY", n.math("ADD", v, so), .45), clamp=True)
    h = n.math("ADD", n.math("MULTIPLY", b, .7), n.math("ADD", n.math("MULTIPLY", d, .22), n.math("MULTIPLY", v, .3)))
    # the light of its own room on the inner half of the edge: what the metal there would see, as mean colour of the room (the real bounce alone is too weak to read)
    gl = n.node("ShaderNodeAttribute", attribute_name="glow", attribute_type="OBJECT").outputs["Vector"]
    k = n.math("MULTIPLY", n.attr("inner"), n.ramp(n.noise(co, 1.9, 4, .6), .25, .75, .45, 1.5))
    e = n.vec("SCALE", n.vec("MULTIPLY", n.mix(c, (.80, .46, .28), .45), gl), scale=n.math("MULTIPLY", k, GLOW))
    p = n.principled(Base_Color=c, Metallic=me, Roughness=r, Normal=n.bump(h, .0022, .8), Emission_Color=e, Emission_Strength=1.0)
    m.cycles.emission_sampling = "NONE"
    n.out(p)
    _c["cu"] = m
    return m


def solder():
    if "so" in _c:
        return _c["so"]
    m, n = material("SOLDER")
    co = n.node("ShaderNodeNewGeometry").outputs["Position"]
    b, d = n.noise(co, 26, 5, .65), n.noise(co, 160, 3, .6)
    c = n.mix((.40, .39, .37), (.13, .115, .10), n.ramp(b, .38, .66))
    c = n.mix(c, (.16, .07, .035), n.ramp(n.noise(co, 7, 5, .7), .56, .70, 0, .7))
    n.out(n.principled(Base_Color=c, Metallic=.9, Emission_Color=n.vec("SCALE", c, scale=.05), Emission_Strength=1.0, Roughness=n.ramp(b, .3, .7, .28, .55), Normal=n.bump(n.math("ADD", b, n.math("MULTIPLY", d, .2)), .0016, .7)))
    _c["so"] = m
    return m


def rim(v):
    """mesh of one box edge, variant v"""
    k = f"rim{v}"
    if k in _c:
        return _c[k]
    r = np.random.default_rng(900 + v)
    P, D, s = _path()
    m, k_ = len(P), len(PROF)
    q = np.c_[P * 1.0, np.full(m, v * 17.0)]
    wo = .0011 * vnoise(q, 1.4, 1, 3) + .0005 * vnoise(q, 9, 2, 2)
    wy = .0016 * vnoise(q, 1.1, 3, 3) + .0005 * vnoise(q, 11, 4, 2)
    o = PROF[None, :, 0] + wo[:, None] * np.clip(PROF[None, :, 2] * 1.2, 0, 1)
    y = PROF[None, :, 1] + wy[:, None] * np.clip(.35 + PROF[None, :, 2], 0, 1)
    for _ in range(46):                                             # dents in the rolled edge
        a, w, d = r.uniform(0, s[-1]), r.uniform(.005, .035), r.uniform(.0010, .0042)
        g = np.exp(-((s - a) / w) ** 2)[:, None] * PROF[None, :, 2] ** 1.5
        o, y = o + g * d * r.uniform(-.6, .6), y + g * d
    # the last points must meet the neighbour
    X = P[:, None, 0] + D[:, None, 0] * (R0 + o)
    Zz = P[:, None, 1] + D[:, None, 1] * (R0 + o)
    end = o > .0245
    X = np.where(end, np.clip(X * 1.0, -PX / 2 - .0004, PX / 2 + .0004), X)
    # square outer corner
    c1 = np.abs(D[:, 0]) * np.abs(D[:, 1]) > .01
    for i in np.where(c1)[0]:
        for j in np.where(PROF[:, 0] > .02)[0]:
            f = (PROF[j, 0] - .017) / (.0252 - .017)
            t = np.array([np.sign(D[i, 0]) * (PX / 2 + .0002), np.sign(D[i, 1]) * (PZ / 2 + .0002)])
            X[i, j], Zz[i, j] = X[i, j] * (1 - f) + t[0] * f, Zz[i, j] * (1 - f) + t[1] * f
    V = np.stack([X, y, Zz], -1).reshape(-1, 3)
    I, K = np.meshgrid(np.arange(m), np.arange(k_ - 1), indexing="ij")
    F = np.stack([I * k_ + K, I * k_ + K + 1, ((I + 1) % m) * k_ + K + 1, ((I + 1) % m) * k_ + K], -1).reshape(-1, 4)
    ob = mesh(f"RIM{v}", V, F, copper(), {"touch": np.tile(PROF[:, 2], m), "inner": np.tile(INNER, m)}, True, _store())
    _c[k] = ob.data
    return ob.data


def _store():
    return bpy.data.collections.get("WALLPARTS") or bpy.data.collections.new("WALLPARTS")


def seam(v, L, vertical):
    """bead of solder along a seam of length L, round its middle"""
    k = f"seam{v}{vertical}"
    if k in _c:
        return _c[k]
    n, m = int(L / .008), 9
    u = np.linspace(-L / 2, L / 2, n)
    q = np.stack([u, 0 * u + v * 9.1, 0 * u + 40 * vertical], 1)
    w = .0062 + .0018 * vnoise(q, 7, 5, 3) + .0016 * vnoise(q, 40, 6, 2)
    h = .0050 + .0016 * vnoise(q, 11, 7, 3) + .0010 * np.maximum(vnoise(q, 60, 8, 1), 0)
    off = .0022 * vnoise(q, 3, 9, 3)
    a = np.linspace(-np.pi / 2, np.pi / 2, m)
    A = off[:, None] + w[:, None] * np.sin(a)[None]
    Y = .0078 - h[:, None] * np.cos(a)[None] ** .8
    U = np.repeat(u[:, None], m, 1)
    V = np.stack([A, Y, U] if vertical else [U, Y, A], -1).reshape(-1, 3)
    I, K = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    F = np.stack([I * m + K, I * m + K + 1, (I + 1) * m + K + 1, (I + 1) * m + K], -1).reshape(-1, 4)
    me = mesh(f"SEAM{v}", V, F if vertical else F[:, ::-1], solder(), None, True, _store()).data
    _c[k] = me
    return me


def case():
    """the sides of the box behind the edge"""
    if "case" in _c:
        return _c["case"]
    hx, hz, d = PX / 2 - .0015, PZ / 2 - .0015, 7.5
    V = np.array([(sx * hx, y, sz * hz) for y in (.0068, d) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    F = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m, n = material("CASE")
    n.out(n.principled(Base_Color=(.09, .035, .018), Metallic=.8, Roughness=.55))
    _c["case"] = mesh("CASE", V, F, m, None, False, _store()).data
    return _c["case"]


def number(sc, i, j, r):
    """little plate on the left edge with the address of the box"""
    if "font" not in _c:
        _c["font"] = bpy.data.fonts.load(os.path.join(os.path.dirname(__file__), "../common/fonts/BarlowCondensed-SemiBold.ttf"))
        V, F = bl.rbox((.030, .0022, .150), .0010, 2)
        g = np.linspace(0, np.pi / 2, 5)
        cap = bl.lathe(np.c_[.0032 * np.cos(g), .0018 * np.sin(g)], 10)
        R = bl.rot((1, 0, 0), 90)
        it = [(V, F)] + [(cap[0] @ R.T + (0, -.0011, z), cap[1]) for z in (-.068, .068)]
        V, F, _ = bl.join(it)
        _c["tag"] = mesh("TAG", V, F, bpy.data.materials["WALLCOPPER"], {"touch": np.full(len(V), .92), "inner": np.full(len(V), .30)}, True, _store()).data
        for nm, col, ro in (("STAMP", (.012, .007, .005), .7), ("STAMP_EDGE", (.72, .40, .24), .3)):
            m, n = material(nm)
            n.out(n.principled(Base_Color=col, Metallic=.9 if nm == "STAMP_EDGE" else .2, Roughness=ro))
            _c[nm] = m
    from mathutils import Matrix
    x, y, z = i * PX - PX / 2, FRONT - .0088, j * PZ - .93
    a = r.normal(0, .9)
    M = Matrix.Translation((x + r.normal(0, .0012), y, z)) @ Matrix.Rotation(np.radians(a), 4, "Y")
    o = bpy.data.objects.new("TAG", _c["tag"])
    o.matrix_world = M
    sc.collection.objects.link(o)
    for nm, dx, dz, dy in (("STAMP_EDGE", .0006, -.0006, -.0012), ("STAMP", 0, 0, -.0013)):
        c = bpy.data.curves.new("NR", "FONT")
        c.font, c.size, c.align_x, c.align_y = _c["font"], .0285, "CENTER", "CENTER"
        c.body = f"{1400 + j:04d} {2500 + i:04d}"
        c.space_character = 1.06
        c.materials.append(_c[nm])
        t = bpy.data.objects.new("NR", c)
        # text lies in xy, reading +x; turned so that it reads upwards and looks at -y
        t.matrix_world = M @ Matrix.Translation((dx, dy, dz)) @ Matrix.Rotation(np.radians(-90), 4, "Y") @ Matrix.Rotation(np.radians(90), 4, "X")
        sc.collection.objects.link(t)


def grid(sc, cells, wet=None, soot=None, numbers=True, glow=None):
    cells = set(cells)
    wet, soot, glow = wet or {}, soot or {}, glow or {}
    try:
        _c["cu"].name
    except (KeyError, ReferenceError):                              # a new empty scene
        _c.clear()
    copper()
    for (i, j) in sorted(cells):
        r = np.random.default_rng((i * 7919 + j * 104729 + 5_000_000) % (2 ** 31))
        o = bpy.data.objects.new(f"RIM_{i}_{j}", rim(int(r.integers(VARIANTS))))
        o.location = (i * PX + r.normal(0, .0007), FRONT + r.normal(0, .0009), j * PZ + r.normal(0, .0007))
        fl = r.integers(4)
        o.scale = (-1 if fl & 1 else 1, 1, -1 if fl & 2 else 1)
        if fl & 2:                                                  # upside down: soot and green have to stay on their sides
            o.scale = (o.scale[0], 1, 1)
        o["wet"], o["soot"] = float(wet.get((i, j), .12)), float(soot.get((i, j), .15))
        o["glow"] = tuple(float(v) for v in glow.get((i, j), (.07, .055, .04)))
        sc.collection.objects.link(o)
        o = bpy.data.objects.new("CASE", case())
        o.location = (i * PX, FRONT, j * PZ)
        sc.collection.objects.link(o)
        for di, dj, ver in ((-1, 0, True), (1, 0, True), (0, -1, False), (0, 1, False)):
            if (di + dj > 0) and (i + di, j + dj) in cells:
                continue
            L = PZ if ver else PX
            o = bpy.data.objects.new("SEAM", seam(int(r.integers(4)), L, ver))
            o.location = (i * PX + di * PX / 2, FRONT, j * PZ + dj * PZ / 2)
            sc.collection.objects.link(o)
        if numbers:
            number(sc, i, j, r)


def around(sc, i, j, glow=None):
    cells = [(i + a, j + b) for a, b in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))]
    grid(sc, cells, numbers=True, glow={c: glow for c in cells} if glow else None)
