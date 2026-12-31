"""One LED of the sign and what stands around it: forms and surfaces. Lengths in millimetres; everything hangs on an empty with scale .001.
Origin = the point in the blue block we come from. The bottom of the cup lies at z = FLOOR, its rim at RIM, the drop of resin rises to TOPR."""
import bpy
import numpy as np

from pixel.nodes import X, material

FLOOR, RIM, TOPR = -.210, .30, .415
BASE = -1.55                                     # board
PITCH = 10.0
GREEN, RED = (.02, .73), (-.03, -.80)            # places of the two other blocks (blue lies at 0, 0)


def mesh(name, V, F, mats, idx=None, smooth=.7, up=None, sc=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(m)
    if idx is not None:
        me.polygons.foreach_set("material_index", np.asarray(idx, np.int32))
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=smooth)
    me.update()
    ob = bpy.data.objects.new(name, me)
    if sc:
        sc.collection.objects.link(ob)
    if up:
        ob.parent = up
    return ob


def rsquare(h, r, n=36, wob=0.0, seed=0, hy=None):
    """outline of a square with round corners, half size h"""
    hy = h if hy is None else hy
    a = np.linspace(0, np.pi / 2, n)
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        c, s = np.cos(a + k * np.pi / 2), np.sin(a + k * np.pi / 2)
        out.append(np.stack([sx * (h - r) + r * c, sy * (hy - r) + r * s], 1))
        nx = ((-1, 1), (-1, -1), (1, -1), (1, 1))[k]                       # straight side to the next corner
        b = np.array([nx[0] * (h - r), nx[1] * (hy - r)]) + r * np.array([np.cos((k + 1) * np.pi / 2), np.sin((k + 1) * np.pi / 2)])
        w = np.linspace(0, 1, 14)[1:-1, None]
        out.append(out[-1][-1] * (1 - w) + b * w)
    p = np.concatenate(out)
    if wob:
        rng = np.random.default_rng(seed)
        t = np.linspace(0, 2 * np.pi, len(p), endpoint=False)
        d = sum(rng.normal() / k * np.cos(k * t + rng.uniform(0, 7)) for k in range(2, 14))
        p = p * (1 + wob * d[:, None])
    return p


def loft(rings, close_first=False, close_last=False):
    """rings of the same number of points -> quads"""
    K = len(rings[0])
    V = np.concatenate(rings)
    k = np.arange(K)
    F = []
    for j in range(len(rings) - 1):
        F += [tuple(q) for q in np.stack([k + j * K, np.roll(k, -1) + j * K, np.roll(k, -1) + (j + 1) * K, k + (j + 1) * K], 1)]
    if close_first:
        F.append(tuple(k[::-1]))
    if close_last:
        F.append(tuple(k + (len(rings) - 1) * K))
    return V, F


def ring(p, z):
    return np.column_stack([p, np.full(len(p), z) if np.isscalar(z) else z])


# ---------------------------------------------------------------- surfaces
def black_plastic(name, wet=0.0, scale=1.0, rough=.42, base=.013, f=1.0):
    """dark moulded plastic: fine grain, flow marks, scratches, dust; `wet` = films of water. Pattern in mm of the object, scale = metres per unit for the bump"""
    m, g = material(name)
    o = g.new("ShaderNodeTexCoord")
    p = X(g, o.outputs["Object"])
    grain = g.noise(p, 16 * f, 5, .62)
    fine = g.noise(p, 75 * f, 3, .6)
    soft = g.noise(p, .9, 4, .55)
    q = g.new("ShaderNodeMapping")
    g.put(q.inputs[0], p)
    q.inputs["Scale"].default_value, q.inputs["Rotation"].default_value = (.35, 12, 3), (.1, .2, .6)
    scr = g.step(.70, .76, g.noise(X(g, q.outputs[0]), 3.0, 3, .5)) * g.step(.5, .62, soft)
    b = g.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .6, .0045 * scale * 1e-3
    film = g.step(.60 - wet * .25, .66 - wet * .25, g.noise(p, .33, 4, .55)) if wet else 0.0
    h = grain * 1.2 + fine * .5 - scr * .6
    g.put(b.inputs["Height"], h * (1 - film * .92) if wet else h)
    dust = g.step(.68, .80, g.noise(p, 34, 2, .5)) * .6 + g.step(.45, .8, soft) * .3
    col = g.mixc(dust * .30, (base, base, base * 1.06), (.085, .080, .072))
    r = (grain * .16 + soft * .14 + rough - .13 + dust * .15 - scr * .1)
    if wet:
        r = r * (1 - film) + film * .06
        col = g.mixc(film * .5, col, (base * .5, base * .5, base * .55))
    g.out(g.bsdf(Base_Color=col, Roughness=r, IOR=1.52, Normal=X(g, b.outputs[0])))
    return m


def white_wall():
    """inside of the cup: white moulded plastic, a little yellowed, with grain and specks. The face outside stays black"""
    m, g = material("WALLWHITE")
    p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
    n, f, s = g.noise(p, 7, 5, .6), g.noise(p, 48, 4, .6), g.step(.72, .78, g.noise(p, 21, 2, .5))
    b = g.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .6, 3e-6
    g.put(b.inputs["Height"], f + n)
    g.out(g.bsdf(Base_Color=g.mixc(s * .5, g.mixc(n, (.66, .65, .60), (.54, .52, .46)), (.16, .14, .11)), Roughness=n * .2 + .38, IOR=1.5, Normal=X(g, b.outputs[0])))
    return m


def silver(name="SILVER", k=.62):
    m, g = material(name)
    p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
    n, f, s = g.noise(p, 9, 6, .6), g.noise(p, 90, 4, .65), g.noise(p, 2.2, 3, .5)
    q = g.new("ShaderNodeMapping")
    g.put(q.inputs[0], p)
    q.inputs["Scale"].default_value = (1, 40, 1)
    roll = g.noise(X(g, q.outputs[0]), 4, 3, .5)
    b = g.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .7, 2.2e-6
    g.put(b.inputs["Height"], f + roll * .6 + n * .5)
    g.out(g.bsdf(Base_Color=g.mixc(g.step(.35, .75, s), (.92 * k, .90 * k, .86 * k), (.52 * k, .44 * k, .34 * k)), Metallic=1.0, Roughness=n * .26 + f * .18 + .12, Normal=X(g, b.outputs[0])))
    return m


def glue():
    m, g = material("GLUE")
    p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
    n, f = g.noise(p, 26, 5, .7), g.noise(p, 110, 3, .6)
    b = g.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .9, 7e-6
    g.put(b.inputs["Height"], n + f * .6)
    g.out(g.bsdf(Base_Color=(.52, .51, .49), Metallic=.55, Roughness=.34 + .25 * f, Normal=X(g, b.outputs[0])))
    return m


def gold_wire():
    m, g = material("GOLDWIRE")
    p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
    n = g.noise(p, 40, 4, .6)
    g.out(g.bsdf(Base_Color=(1.0, .72, .36), Metallic=1.0, Roughness=.16 + .16 * n))
    return m


def clear_stuff(name, ior, tint=(1, 1, 1), bump=0.0, rough=0.0, spots=False):
    """resin, water: refracts what the camera sees, lets light through straight (no noise from caustics)"""
    m, g = material(name)
    kw = {}
    if bump:
        p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
        b = g.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .5, bump * 1e-3
        g.put(b.inputs["Height"], g.noise(p, 2.2, 3, .5) * 2 + g.noise(p, 14, 3, .5) * .12)
        kw["Normal"] = X(g, b.outputs[0])
        if spots:                                                            # greasy film, dried drops
            sm = g.step(.50, .72, g.noise(p, 2.6, 5, .62))
            fine = g.step(.66, .74, g.noise(p, 38, 2, .5))
            rough = sm * .055 + fine * .10 + .004
    s = g.bsdf("ShaderNodeBsdfGlass", Color=tint, Roughness=rough, IOR=ior, **kw)
    sh = g.path("Is Shadow Ray")
    g.out(g.blend(sh, s, g.clear(tuple(.96 * c for c in tint))))
    return m


def shine(name, col, power, light=True, at=(0, 0)):
    """body of a block that shines; power(g) = its strength in the network g"""
    m, g = material(name, light)
    p = X(g, g.new("ShaderNodeTexCoord").outputs["Object"])
    n = g.noise(p, 4, 5, .6)
    x, y, _ = g.sep(p)
    dx, dy = (x - at[0] - .05) / .22, (y - at[1] + .05) / .15
    s = (n * .5 + .35 + ((dx * dx + dy * dy) * -1.0).exp() * 2.2) * power(g)
    s = s / (s * g.path("Is Transmission Ray") / 8 + 1)                      # seen through the resin it does not burn out to white; on the walls it falls with full strength
    g.out(g.add(g.bsdf(Base_Color=(.3, .3, .3), Roughness=.25), g.emission(col, s)))
    return m


# ---------------------------------------------------------------- forms
def cup(sc, up, fine=True, seed=1, mats=None):
    """body of black plastic with the hollow, silver plates at its bottom"""
    n = 36 if fine else 7
    w = .0022 if fine else 0
    R = lambda h, r, z, s=0: ring(rsquare(h, r, n, w, seed + s), z)
    rings = [R(1.70, .16, BASE - .2), R(1.70, .16, RIM - .06), R(1.685, .15, RIM - .018), R(1.655, .14, RIM), R(1.46, .34, RIM + .004, 1), R(1.425, .35, RIM - .010, 1), R(1.405, .36, RIM - .045, 1),
             R(1.335, .36, -.02, 2), R(1.275, .36, FLOOR + .05, 2), R(1.24, .34, FLOOR + .012, 2), R(1.19, .32, FLOOR, 2)]
    V, F = loft(rings, close_last=True)
    if fine:                                                                  # the rim is not flat, a burr of the mould on two sides
        rng = np.random.default_rng(seed)
        top = V[:, 2] > RIM - .03
        a = np.arctan2(V[:, 1], V[:, 0])
        V[top, 2] += sum(.0035 / k * np.cos(k * a[top] + rng.uniform(0, 7)) for k in range(1, 9))
        cut = (V[:, 0] - V[:, 1] > 2.98) & (V[:, 2] > RIM - .1)                 # cut corner: marks the first pin
        d = (V[cut, 0] - V[cut, 1] - 2.98) / 2
        V[cut, 0] -= d
        V[cut, 1] += d
    K = len(rings[0])
    ob = mesh("CUP", V, F, [mats["cup"], mats["wall"]], [1 if i >= 6 * K else 0 for i in range(len(F))], sc=sc, up=up, smooth=.6)
    out = [ob]
    # plates: a common one under the blocks, three small ones for the wires
    def plate(cx, cy, hx, hy, r=.06, z=FLOOR + .004, s=0):
        p = rsquare(hx, r, 10 if fine else 3, .004 if fine else 0, seed + 20 + s, hy) + (cx, cy)
        c = np.array([cx, cy])
        V, F = loft([ring(p, FLOOR - .01), ring(p, z - .006), ring((p - c) * (1 - .006 / min(hx, hy)) + c, z)], close_last=True)
        out.append(mesh("PLATE", V, F, mats["silver"], sc=sc, up=up, smooth=.6))
    plate(.04, -.02, .43, 1.10, r=.09)
    for i, (y, h) in enumerate(((.335, .135), (1.055, .10), (-.465, .135))):
        plate(.80, y, .17 + .03 * (i == 1), h, r=.05, s=i + 1)
    plate(-.90, -.02, .085, .34, r=.05, s=5)
    return out


def resin(sc, up, mat, fine=True, seed=3, flat=0.0):
    """the drop that fills the cup: rises to the wall, bulges in the middle"""
    n = 24 if fine else 5
    rings = []
    N = 26 if fine else 8
    p1 = rsquare(1.43, .35, n)
    p0 = rsquare(.05, .05, n) * .4
    for i in range(N + 1):
        u = i / N
        k = u ** .8
        p = p0 * (1 - k) + p1 * k
        r = np.hypot(p[:, 0], p[:, 1]) / 1.43
        q = np.abs(p).max(1) / 1.43
        z = TOPR - (TOPR - RIM + .055) * (1 - np.sqrt(np.clip(1 - .93 * q ** 2.4, 0, 1))) / (1 - np.sqrt(.07)) + .05 * np.exp(-((1 - q) / .055) ** 2)
        z = z + .006 * np.sin(p[:, 0] * 1.7 + 1) * np.cos(p[:, 1] * 1.3) * (1 - q)
        rings.append(ring(p, z))
    side = rsquare(1.445, .36, n)
    low = rsquare(1.25, .34, n)
    rings += [ring(side, RIM - .08), ring(low, FLOOR - .02)]
    V, F = loft(rings, close_first=True, close_last=True)
    ob = mesh("RESIN", V, [f[::-1] for f in F], mat, sc=sc, up=up, smooth=1.2)
    return ob


def bead(cx, cy, z, r, h, seed=0, K=28, J=9, tilt=(0, 0), stretch=1.0, turn=0.0):
    """a drop lying on something: flat closed cap with an uneven outline"""
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    w = 1 + sum(rng.normal() * .075 / k * np.cos(k * a + rng.uniform(0, 7)) for k in range(2, 6))
    R = []
    prof = [(1 - .04, -.16)] + [(np.cos(t) ** .72, np.sin(t) ** .92) for t in np.linspace(.0, np.pi / 2 * .985, J)]
    for u, v in prof:
        x, y = np.cos(a) * r * w * u * stretch, np.sin(a) * r * w * u
        x, y = x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)
        R.append(np.column_stack([cx + x, cy + y, z + v * h + x * tilt[0] + y * tilt[1]]))
    V, F = loft(R, close_first=True, close_last=True)
    return V, F


def join(parts):
    V, F, M, n = [], [], [], 0
    for p in parts:
        v, f = p[0], p[1]
        V.append(v)
        F += [tuple(i + n for i in q) for q in f]
        M += [p[2] if len(p) > 2 else 0] * len(f)
        n += len(v)
    return np.concatenate(V), F, M


def tube(path, r, K=12, caps=True):
    """a wire along a smooth path (points x 3)"""
    p = np.asarray(path, float)
    s = np.linspace(0, len(p) - 1, 40)
    q = np.stack([np.interp(s, np.arange(len(p)), p[:, k]) for k in range(3)], 1)
    ker = np.hanning(9); ker /= ker.sum()
    q2 = np.stack([np.convolve(np.pad(q[:, k], 4, mode="reflect", reflect_type="odd"), ker, "valid") for k in range(3)], 1)
    q2[0], q2[-1] = p[0], p[-1]
    d = np.gradient(q2, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12
    ref = np.array([.3, .9, .1])
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    R = []
    for c, t in zip(q2, d):
        u = np.cross(t, ref); u /= np.linalg.norm(u)
        v = np.cross(t, u)
        R.append(c + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v))
    return loft(R, True, True)


def bond(bend=1.0, seed=0):
    """end of the wire on its plate, measured from the middle of the block: comes down, lies down, is squashed flat by the tool (wedge bond).
    Second: the ridge of silver that the tool has pushed up round it. bend = how far the tail turns to +y"""
    c = np.array([(.6905, .3383, -.146), (.694, .340, -.160), (.700, .343, -.180), (.713, .3495, -.194), (.735, .3605, -.1995), (.765, .3755, -.2005), (.800, .393, -.2025), (.822, .404, -.2035)])
    a = np.array([.0116, .0116, .0118, .0135, .020, .029, .031, .027])
    b = np.array([.0116, .0116, .0115, .0105, .0085, .0062, .0045, .0022])
    c[:, 1] = .343 + (c[:, 1] - .343) * np.where(c[:, 1] > .343, bend, 1)
    u, k = np.linspace(0, 7, 43), np.arange(8.0)
    soft = lambda y: np.convolve(np.pad(np.interp(u, k, y), 3, mode="reflect", reflect_type="odd"), np.array([1, 2, 3, 4, 3, 2, 1]) / 16, "valid")
    P, A, B = np.column_stack([soft(c[:, i]) for i in range(3)]), soft(a), soft(b)
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    flat = np.array([c[-1, 0] - c[3, 0], c[-1, 1] - c[3, 1], 0])
    flat /= np.linalg.norm(flat)
    side = np.array([-flat[1], flat[0], 0])
    rng = np.random.default_rng(seed)
    w = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    R = []
    for i in range(len(P)):
        up_ = np.cross(t[i], side)
        up_ /= np.linalg.norm(up_)
        e = 1 - .45 * min(1.0, max(0.0, (A[i] / B[i] - 1.2) / 2))                 # round, then a flat strip with round edges
        cs, sn = np.cos(w), np.sin(w)
        R.append(P[i] + (A[i] * (1 + .03 * rng.normal()) * np.sign(cs) * np.abs(cs) ** e)[:, None] * side + (B[i] * np.sign(sn) * np.abs(sn) ** e)[:, None] * up_)
    m = (c[5] + c[6]) / 2
    q = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    ln = .066 * (1 + .05 * np.cos(3 * q + seed)), .043 * (1 + .06 * np.cos(2 * q + 1 + seed))
    ridge = [np.array([m[0], m[1], 0]) + (ln[0] * f * np.cos(q))[:, None] * flat + (ln[1] * f * np.sin(q))[:, None] * side + np.array([0, 0, 1.0]) * z
             for f, z in ((1.24, FLOOR + .003), (1.13, FLOOR + .0058), (1.0, FLOOR + .0092), (.90, FLOOR + .0065), (.80, FLOOR + .0035))]
    return loft(R, True, True), loft(ridge)


def box(x0, x1, y0, y1, z0, z1, b=.012):
    """box with small bevels"""
    c, hx, hy = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), (x1 - x0) / 2, (y1 - y0) / 2
    def r(d, z):
        h = np.array([[hx - b, hy - d], [hx - d, hy - b], [hx - d, -hy + b], [hx - b, -hy + d], [-hx + b, -hy + d], [-hx + d, -hy + b], [-hx + d, hy - b], [-hx + b, hy - d]])[::-1]
        return ring(h + c, z)
    return loft([r(b * .9, z0), r(0, z0 + b), r(0, z1 - b), r(b * .9, z1)], True, True)


def visor(length=160.0, seed=0, n=96):
    """rib over a row: 1.5 mm thick at its foot, .9 at the tip, 5.6 mm forward, the tip hangs a little. Runs along x from 0 to length, foot at y = 0."""
    rng = np.random.default_rng(seed)
    x = np.linspace(.12, length - .12, n)
    dip = .16 * np.interp(x, np.linspace(0, length, 9), rng.normal(size=9)) * .5
    z0, z1 = BASE - .1, 5.6
    prof = [(-.78, z0), (-.70, BASE + .25), (-.62, .4), (-.60, 3.0), (-.62, 5.2), (-.52, 5.52), (-.30, 5.62), (-.02, 5.58), (.14, 5.35), (.22, 4.6), (.42, 1.5), (.62, -.2), (.80, BASE + .35), (1.05, z0)]
    R = []
    for i, xx in enumerate(x):
        e = 1 - .25 * np.exp(-min(xx, length - xx) / .15)
        R.append(np.array([(xx, -(y * e) * 1.0 - .10 * max(z, 0) ** 1.3 / 5 + dip[i] * max(z, 0) / 5.6, z) for y, z in prof]))
    return loft(R, True, True)
