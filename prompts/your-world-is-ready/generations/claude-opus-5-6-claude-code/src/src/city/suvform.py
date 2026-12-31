"""The front of the SUV (order of the lead, 12-30): people/carform.py gives every car a smooth nose with lamps, grille and bumper only PAINTED on it; from the side and behind it was a flat slab.
Here the SUV gets a nose with depth: corners rounded in plan, bumper that stands out with a shelf above it, recessed grille and lower intake with real bars, side intakes, a head lamp with housing, projectors and a day-light strip that wraps round the corner.
    ./W -f -p -m 3 -t 3 src/city/suvform.py [out folder]      -> <out>/suv.npz, suv_fine.npz, suv_nose.npz, suv_a.png, suv_b.png, suv_col.png   (default cache/city/cars2)
cab.py uses:   headat(V)  hole for the lamp;   nose(cab)  lamps, bars -> mesh
Nothing is loaded from outside: all shapes are the numbers below. No make has this face."""
import os
import sys

if __name__ == "__main__":
    sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "/root/worlds/src"]
import numpy as np

OLD, OUT = "/root/worlds/cache/city/cars", "/root/worlds/cache/city/cars2"
SIDE = [(2.40, .30), (2.445, .42), (2.455, .60), (2.440, .78), (2.395, .92), (2.300, 1.022), (2.10, 1.088), (1.70, 1.140), (1.20, 1.18), (.82, 1.46), (.48, 1.68), (.15, 1.77), (-.6, 1.80), (-1.5, 1.785), (-2.12, 1.72),
        (-2.32, 1.40), (-2.43, 1.12), (-2.47, .85), (-2.46, .55), (-2.36, .36), (-1.4, .27), (0, .26), (1.4, .27)]
PLAN = (1.55, 2.515, 2.6, 2.2)                                          # front corners: full width up to the wheels, then round (the old form was nearly a right angle)
CX, CY, RS = .58, 2.03, .40                                              # the way round the corner is an angle about this axis times RS
LAMP = np.array([(-.270, 1.006), (-.17, .962), (-.04, .926), (.10, .898), (.26, .872), (.46, .856), (.70, .864), (.725, .896), (.700, .962), (.52, .992), (.30, 1.002), (.12, 1.010), (-.04, 1.016), (-.17, 1.018)])           # head lamp: (round the corner from the side to the front, height)
GRILLE = np.array([(0, .765), (.40, .765), (.475, .80), (.505, .955), (.47, .985), (0, .990)])                         # half of it, (x, z)
INTAKE = np.array([(0, .380), (.48, .380), (.575, .400), (.535, .495), (.48, .512), (0, .512)])
POCKET = np.array([(.705, .425), (.795, .435), (.812, .560), (.765, .600), (.732, .570)])
PROJ = ((.215, .950, .031), (.375, .936, .034), (.535, .926, .032))      # projectors: round the corner, height, radius
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def sdf(P, X):
    d, s, n = np.full(len(X), 1e9), np.ones(len(X)), len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        e, w = b - a, X - a
        q = w - np.clip(w @ e / (e @ e), 0, 1)[:, None] * e
        d = np.minimum(d, (q * q).sum(1))
        c1, c2, c3 = X[:, 1] >= a[1], X[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
        s[(c1 & c2 & c3) | (~c1 & ~c2 & ~c3)] *= -1
    return s * np.sqrt(d)


def shape(P, X, r=.014):
    """distance to an outline mirrored at x = 0, its corners rounded by r"""
    if P[0][0] == 0:
        P = np.concatenate([P, P[::-1][:-1] * (-1, 1) if P[-1][0] != 0 else P[::-1][1:-1] * (-1, 1)])
    return sdf(P, X) - r


def turn(V):
    return RS * np.arctan2(V[:, 1] - CY, np.maximum(np.abs(V[:, 0]) - CX, -.45))


def headat(V):
    """(distance to the edge of the head lamp, way round the corner, height)"""
    V = np.asarray(V, float)
    s = turn(V)
    d = np.full(len(V), .05)
    m = (V[:, 1] > CY - .42) & (np.abs(V[:, 2] - .93) < .20) & (np.abs(V[:, 0]) > .25)
    if m.any():
        d[m] = np.minimum(sdf(LAMP, np.stack([s[m], V[m, 2]], 1)) - .012, .05)
    return np.stack([d, s, V[:, 2]], 1)


def shelf(s):
    return .712 - .050 * ss((s - .20) / .45)                               # upper edge of the bumper, falls a little towards the middle


def relief(X, holes=True):
    """how far the skin stands out here (metres)"""
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
    o = np.zeros(len(X))
    m = y > 1.80
    if not m.any():
        return o
    x, y, z = x[m], y[m], z[m]
    s = turn(X[m])
    round_ = ss((y - 1.905) / .012)                                        # begins at the joint behind the wheel arch
    # bumper: stands out 26 mm, soft shelf on top, chin drawn in
    b = .026 * ss((shelf(s) - z) / .036) * ss((z - .300) / .050) * round_
    b += .010 * np.exp(-((z - .345) / .022) ** 2) * round_                  # lip at the chin
    if not holes:
        o[m] = b
        return o
    XZ = np.stack([x, z], 1)
    front = ss((y - 2.05) / .08)
    g, i, p = (shape(GRILLE, XZ), shape(INTAKE, XZ, .026), sdf(POCKET, XZ) - .024)
    b += .007 * np.exp(-((g - .016) / .010) ** 2) * front                   # frame of the grille
    b -= .050 * ss((.002 - g) / .020) * front
    b -= .050 * ss((.004 - i) / .034) * front                               # walls 34 mm wide: three faces of the net, so that the edge runs in one line
    b -= .036 * ss((.004 - p) / .034) * front
    # hood: its edge stands 6 mm over lamp and grille, a crease runs back from each lamp
    b += .006 * ss((z - 1.016 - .004) / .010) * ss((y - 1.80) / .1)
    # corner of the bumper: a crease that ends the side
    b += .005 * np.exp(-((s - .10 - .10 * (z - .5)) / .035) ** 2) * ss((.66 - z) / .04) * ss((z - .36) / .04) * round_
    o[m] = b
    return o


def field(k="suv", holes=True):
    """carform.field with the new nose"""
    from people import carform as F
    c = F.CARS["suv"]
    side = F.Field2(F.spline(SIDE), 4)
    hw, hl = c["W"] / 2, c["L"] / 2
    wy, r = (c["wb"] / 2, -c["wb"] / 2), c["r"] + .055

    def half(y, z):
        t = np.clip(np.abs(y) / (hl + .02), 0, .9995)
        u = np.clip((y - PLAN[0]) / (PLAN[1] - PLAN[0]), 0, .9995)
        plan = np.where(y > 0, (1 - u ** PLAN[2]) ** (1 / PLAN[3]), (1 - t ** (c["plan"][1] * 2.2)) ** (1 / 2.6)) * (1 - .035 * t ** 2)
        b, H = c["belt"], c["H"]
        low = 1 - .030 * np.clip((.62 - z) / .4, 0, 1) ** 1.6 - .012 * np.clip((z - .72) / (b - .72), 0, 1)
        up = np.clip((z - b) / (H - b), 0, 1.3)
        ta = np.where(z < b, low, .988 - (.988 - c["roofw"]) * (up ** 1.12) - .012 * np.clip(up * 14, 0, 1))
        fade = 1 - ss((y - 1.42) / .30)                                    # the creases of the side run out before the lamp
        return hw * plan * ta + fade * (.006 * np.exp(-((z - (b - .16) - .02 * y / hl) / .022) ** 2) - .006 * np.exp(-((z - (b - .52)) / .05) ** 2))

    def f(X):
        x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]
        crown = .035 * (x / hw) ** 2 * (z > .8)
        d = F.smax((x - half(y, z)) * .95, side(y, z + crown), c["round"])
        for w in wy:
            q = np.hypot(y - w, z - c["r"] * .98)
            d = d - .012 * np.exp(-((q - r - .022) / .020) ** 2) * (x > hw * .8)
        d = d - relief(X, holes)
        for w in wy:
            q = np.hypot(y - w, z - c["r"] * .98)
            d = F.smax(d, np.minimum(r - q, x - hw + .34), .010)
        return d
    return f, wy


def views(P):
    """the four painted pictures of carform.paint: the painted lamps, grille and bumper lines go, what is left to paint comes on"""
    from PIL import ImageDraw
    from people import carform as F
    BLK, DK, SAT = (.012, .012, .013), (.028, .028, .030), (.020, .020, .021)
    S, A, T = P["side"], P["front"], P["top"]
    hw, zmax = A.b[1], A.b[3]
    full = [(-hw, 0), (hw, 0), (hw, 1.10), (-hw, 1.10)]
    for m in ("part", "line", "lamp", "metal", "red"):                       # front view below the hood edge: empty
        A.poly(m, full, 0)
    ImageDraw.Draw(A.col).polygon(A.xy(full), fill=(0, 0, 0))
    ImageDraw.Draw(S.m["lamp"]).rectangle([(0, 0), S.m["lamp"].size], fill=0)
    x0, x1 = S.b[0], S.b[1]
    S.poly("line", [(1.87, 0), (x1, 0), (x1, 1.10), (1.87, 1.10)], 0)
    f, _ = field(holes=False)
    w = np.linspace(-.13, 1.02, 40)                                        # joint of the bumper: up behind the wheel arch, then along its shelf round the corner
    p, _ = around(f, w, shelf(w) + .004)
    S.line([(1.905, .30), (1.905, .60), (1.908, .700)] + [(q[1], q[2]) for q in p if q[1] > 1.912], .006)
    mid = [(float(p[-1, 0]), float(p[-1, 2]))]
    for c in (-1, 1):
        A.line([(c * q[0], q[2]) for q in p], .006)
    A.line([(-mid[0][0], mid[0][1]), mid[0]], .006)
    S.line([(1.905, .712), (1.900, .925)], .004)                                # wing: from the bumper up to the lamp
    S.line([(1.20, 1.118), (1.60, 1.086), (1.90, 1.046), (2.10, 1.030), (2.42, 1.012)], .006)                    # hood against wing and lamp
    S.part([(1.87, 0), (x1, 0), (x1, .355), (1.90, .345)], DK)
    A.line([(-.80, 1.014), (-.5, 1.010), (.5, 1.010), (.80, 1.014)], .007)
    A.part([(-hw, 0), (hw, 0), (hw, .355), (-hw, .355)], DK)
    both = lambda Q, g: [tuple(q) for q in np.concatenate([grow(Q, g), grow(Q, g)[::-1] * (-1, 1)])]
    A.part(both(GRILLE, .018), SAT)
    A.part(both(INTAKE, .022), SAT)
    for q in (-1, 1):
        A.part([(q * a, b) for a, b in grow(POCKET, .020)], SAT)
    A.part([(-.155, .550), (.155, .550), (.155, .624), (-.155, .624)], (.6, .6, .58))
    A.text("T 48 KQ", 0, .587, .056, (.02, .03, .10))
    for c in (-1, 1):                                                       # washers, sensors: small dark points on the bumper
        for x in (.36, .74):
            A.part([(c * x + .011 * np.cos(a), .625 + .011 * np.sin(a)) for a in np.linspace(0, 6.28, 12)], BLK)
    L2 = 2.475
    T.poly("line", [(-1, L2 - .25), (1, L2 - .25), (1, L2 + .1), (-1, L2 + .1)], 0)
    T.line([(s, L2 - q) for s, q in ((-.80, .27), (-.55, .115), (0, .075), (.55, .115), (.80, .27))], .007)
    return P


def grow(P, r):
    """outline moved out by r (roughly: away from its middle, edges on x = 0 stay)"""
    n = len(P)
    o = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e, f = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        m = np.array([e[1] + f[1], -e[0] - f[0]])
        m /= max(np.linalg.norm(m), 1e-9)
        q = b + m * r / max(.5, m @ np.array([e[1], -e[0]]))
        if b[0] == 0:
            q = np.array([0, b[1] + (r if b[1] > P[:, 1].mean() else -r)])
        o.append(q)
    return np.array(o)


# ---------------------------------------------------------------- what is set into the holes
def around(f, s, z):
    """point of the skin at the way s round the corner (right side of the car), and its normal"""
    from people import body
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
    c, n = np.cos(s / RS), np.sin(s / RS)
    P = lambda q: np.stack([CX + q * c, CY + q * n, z], 1)
    a, b = np.full(len(s), .05), np.full(len(s), .75)
    for _ in range(26):
        m = (a + b) / 2
        i = f(P(m)) < 0
        a, b = np.where(i, m, a), np.where(i, b, m)
    p = P(a)
    g = body.grad(f, p)
    return p, g / np.linalg.norm(g, axis=1)[:, None]


def ahead(f, x, z):
    """y of the skin seen from in front"""
    a, b = np.full(len(x), 1.7), np.full(len(x), 2.60)
    for _ in range(26):
        m = (a + b) / 2
        i = f(np.stack([x, m, z], 1)) < 0
        a, b = np.where(i, m, a), np.where(i, b, m)
    return a


def grid(n, m, closed=False):
    i, j = [q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing="ij")]
    return np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], 1)


def finer(V, Q, Nn, m):
    """every face of the net into m x m, corners welded (as in cab.py, which needs Blender)"""
    a = np.linspace(0, 1, m + 1)
    u, v = [x.ravel() for x in np.meshgrid(a, a, indexing="ij")]
    w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
    P, B = (np.einsum("kc,fcd->fkd", w, X[Q]).reshape(-1, 3) for X in (V, Nn))
    F = (grid(m + 1, m + 1)[:, ::-1][None] + (np.arange(len(Q)) * (m + 1) ** 2)[:, None, None]).reshape(-1, 4)
    _, first, inv = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[F]
    F = F[(F[:, 0] != F[:, 2]) & (F[:, 1] != F[:, 3])]
    B = B[first]
    return P[first], F, B / np.linalg.norm(B, axis=1)[:, None]


def bar(P, U, W, h, d, n=12):
    """a bar along the points P: h high along U, d deep along W, edges rounded"""
    t = np.arange(n) / n * 2 * np.pi
    c, s = np.cos(t), np.sin(t)
    c, s = np.sign(c) * np.abs(c) ** .55, np.sign(s) * np.abs(s) ** .55
    V = P[:, None] + U[:, None] * (h / 2 * s)[None, :, None] + W[:, None] * (d / 2 * c)[None, :, None]
    return V.reshape(-1, 3), grid(len(P), n, True)


def dome(P, N, prof, n=28):
    """turned part round the axis N through P: profile (radius, height along N)"""
    a = np.cross([0, 0, 1.0], N); a /= np.linalg.norm(a)
    b = np.cross(N, a)
    t = np.arange(n) / n * 2 * np.pi
    V = np.concatenate([P + N * h + r * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b) for r, h in prof])
    return V, grid(len(prof), n, True)


def parts(D):
    """lamp glass, housing, projectors, day light, bars of grille and intake, fog lamps:  [(V, Q, material, lamp or None)]"""
    f, _ = field(holes=False)
    V, Q, Nn = np.asarray(D["V"], float), np.asarray(D["Q"], int), np.asarray(D["N"], float)
    L = headat(V)
    P, F, B = finer(V, Q[(L[Q][:, :, 0] < .014).any(1)], Nn, 2)
    L = headat(P)
    F = F[(L[F][:, :, 0] < .007).any(1)]
    us, k = np.unique(F, return_inverse=True)
    P, B, L, F = P[us], B[us], L[us], k.reshape(-1, 4)
    d = L[:, 0]
    out = [(P + B * (.0015 + .0060 * ss(-d / .040))[:, None], F, "headlens", L), (P - B * (.004 + .066 * ss((-d - .001) / .022))[:, None], F, "headhouse", L)]
    one = []                                                               # right side, the left one is its mirror
    ahead_ = np.array([0, 1.0, 0])
    for s, z, r in PROJ:
        p, n = around(f, [s], [z])
        a = n[0] * .35 + ahead_ * .65                                     # they look ahead, not out of the corner
        a /= np.linalg.norm(a)
        c = p[0] - n[0] * .050
        one.append((*dome(c, a, [(r * 1.18, -.02), (r * 1.20, .016), (r * 1.10, .020), (r * 1.02, .010), (r * .98, -.004)]), "headring", None))
        one.append((*dome(c, a, [(r * .99, -.002), (r * .93, .007), (r * .70, .015), (r * .38, .020), (r * .02, .021)]), "headbulb", None))
    # day light: a strip that follows the lower edge of the lamp and turns up at both ends
    low = np.array([(-.225, 1.000), (-.14, .972), (-.03, .946), (.10, .922), (.26, .897), (.46, .881), (.655, .887), (.690, .910), (.682, .948)])
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(low, axis=0), axis=1))]
    q = np.linspace(0, t[-1], 70)
    sz = np.stack([np.interp(q, t, low[:, i]) for i in (0, 1)], 1)
    for _ in range(3):
        sz[1:-1] = (sz[:-2] + 2 * sz[1:-1] + sz[2:]) / 4
    p, n = around(f, sz[:, 0], sz[:, 1])
    c = p - n * .020
    tn = np.gradient(c, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]
    one.append((*bar(c, np.cross(n, tn), n, .011, .010), "headday", None))
    # amber side marker at the rear end of the lamp: it burns with the lamps and is what one sees from behind
    w = np.linspace(-.185, -.055, 24)
    p, n = around(f, w, .998 - .04 * (w + .185))
    c = p - n * .017
    tn = np.gradient(c, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]
    one.append((*bar(c, np.cross(n, tn), n, .020, .010), "headamber", None))
    # fog lamp in the side intake
    y = ahead(f, np.array([.765]), np.array([.505]))
    n = around(f, [RS * np.arctan2(y[0] - CY, .765 - CX)], [.505])[1][0]
    c, a = np.array([.765, y[0], .505]) - n * .033, n * .5 + ahead_ * .5
    a /= np.linalg.norm(a)
    one.append((*dome(c, a, [(.036, -.02), (.037, .010), (.033, .013), (.031, .006)]), "headring", None))
    one.append((*dome(c, a, [(.031, .004), (.024, .010), (.012, .013), (.001, .014)]), "headfog", None))
    for v, q, m, l in one:
        out += [(v, q, m, l), (v * (-1, 1, 1), q[:, ::-1], m, l)]
    # bars
    w = lambda P, z: max(np.interp(z, [P[i][1], P[i + 1][1]], [P[i][0], P[i + 1][0]]) for i in range(len(P) - 1) if P[i][1] <= z <= P[i + 1][1] and P[i + 1][1] > P[i][1])
    for P_, zs, h, dp, back, mt in ((GRILLE, np.linspace(.797, .957, 5), .016, .022, .016, "slat"), (INTAKE, (.424, .470), .014, .020, .020, "slatblack")):
        for z in zs:
            e = w(P_, z) + .004
            x = np.linspace(-e, e, 61)
            y = ahead(f, x, np.full(61, z))
            c = np.stack([x, y - back, np.full(61, z)], 1)
            out.append((*bar(c, np.tile([0, 0, 1.0], (61, 1)), np.tile(ahead_, (61, 1)), h, dp), mt, None))
    return out


# ---------------------------------------------------------------- in Blender
def mats(cab):
    from people.stuff import N as Node
    _m = cab.C["cars"]["_m"]
    if "headlens" in _m:
        return _m

    def simple(n, **k):
        g = Node("CARP_" + n)
        _m[n] = g.done(g.n("BsdfPrincipled", None, **k).outputs[0])
        _m[n].cycles.emission_sampling = "NONE"
    simple("headhouse", Base_Color=(.030, .030, .032, 1), Roughness=.30, Coat_Weight=.5)
    simple("headring", Base_Color=(.55, .55, .56, 1), Roughness=.18, Metallic=1.0)
    simple("headfog", Base_Color=(.35, .36, .38, 1), Roughness=.08, Metallic=.6, Coat_Weight=1.0)
    simple("slat", Base_Color=(.30, .30, .31, 1), Roughness=.26, Metallic=1.0)
    simple("slatblack", Base_Color=(.016, .016, .017, 1), Roughness=.38)
    simple("headamber", Base_Color=(.75, .22, .02, 1), Roughness=.2, Coat_Weight=1.0, Emission_Color=(1, .30, .03, 1), Emission_Strength=1.6)
    for n, st, side in (("headbulb", 26.0, .10), ("headday", 5.0, .45)):     # bright only from ahead, as real lamps are; names begin with CAR_ so that scene.calm_lamps keeps their mirror image calm
        g = Node("CAR_" + n)
        v = g.n("VectorTransform", dict(vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT"), Vector=g.n("NewGeometry").outputs["Incoming"])
        y = g.n("SeparateXYZ", None, Vector=v.outputs[0]).outputs[1]
        k = g.math("ADD", side, g.math("MULTIPLY", g.ramp(y, .25, .95), 1 - side))
        _m[n] = g.done(g.n("Emission", None, Color=(1, .93, .80, 1) if n == "headbulb" else (1, .97, .92, 1), Strength=g.math("MULTIPLY", k, st)).outputs[0])
        _m[n].cycles.emission_sampling = "NONE"
    g = Node("CAR_headlens")                                              # clear, smooth plastic with a dark edge; drops of rain on it
    d = g.n("SeparateXYZ", None, Vector=g.attr("lamp").outputs["Vector"]).outputs[0]
    ob = g.n("TexCoord").outputs["Object"]
    h = g.math("MAXIMUM", cab.cells(g, ob, 80, .11, .27, .6, 0.0), cab.cells(g, ob, 32, .08, .19, .5, 3.1))
    bu = g.n("Bump", None, Strength=1, Distance=1.0, Height=g.math("MULTIPLY", h, .8))
    f = g.math("ADD", g.math("MULTIPLY", g.n("Fresnel", None, IOR=1.5).outputs[0], 1.2), g.math("MULTIPLY", g.ramp(h, .00002, .0002), .12), clamp=True)
    a = g.n("MixShader", None, Fac=f, i1=g.n("BsdfTransparent", None, Color=(.93, .94, .94, 1)).outputs[0], i2=g.n("BsdfGlossy", None, Color=(1, 1, 1, 1), Roughness=.03, Normal=bu.outputs[0]).outputs[0]).outputs[0]
    a = g.n("MixShader", None, Fac=g.math("GREATER_THAN", d, -.005), i1=a, i2=g.n("BsdfPrincipled", None, Base_Color=(.008, .008, .009, 1), Roughness=.35).outputs[0]).outputs[0]
    a = g.n("MixShader", None, Fac=g.math("GREATER_THAN", d, .0015), i1=a, i2=g.n("BsdfTransparent").outputs[0]).outputs[0]
    _m["headlens"] = g.done(a)
    _m["headlens"].cycles.emission_sampling = "NONE"
    return _m


def nose(cab):
    """all parts in the holes as one mesh, for every SUV the same"""
    with np.load(cab.C["cars"]["DIR"] + "/suv_nose.npz") as d:
        P = [(d[f"V{i}"], d[f"Q{i}"], str(n), d[f"L{i}"] if f"L{i}" in d.files else None) for i, n in enumerate(d["names"])]
    m = mats(cab)
    return cab.join("NOSE_suv", P, {n: m[n] for n in {p[2] for p in P}})


# ---------------------------------------------------------------- the files
def build(out):
    from people import carform as F
    from city import cabform
    os.makedirs(out, exist_ok=True)
    for q in os.listdir(OLD):                                              # everything else as it was
        t = f"{out}/{q}"
        if not q.startswith("suv") and not os.path.lexists(t):
            os.symlink(os.path.realpath(f"{OLD}/{q}"), t)
    tmp = out + "/raw"
    os.makedirs(tmp, exist_ok=True)
    paint0 = F.paint
    F.OUT, F.field, F.paint = tmp, lambda k: field(k), lambda k, *a: views(paint0(k, *a))
    F.build("suv")
    D = dict(np.load(tmp + "/suv.npz"))
    P = F.paint("suv")
    pads, W = 6, max(P["side"].w, P["front"].w + P["back"].w + P["top"].h + 18) + 12
    H, y2 = 2 * P["side"].h + max(P["front"].h, P["top"].w) + 24, P["side"].h + 12
    fr = P["front"]
    f, _ = field()
    for fine in (False, True):
        if fine:
            V, Q, N, uv = cabform.refine(D, f)
            D.update(V=V.astype("f4"), Q=Q.astype("i4"), N=N.astype("f4"), uv=uv.astype("f4"))
        X = D["V"][D["Q"]].astype(float)                                   # floor and walls of the holes take their colour from the front view, also where they look up or down
        c = X.mean(1)
        XZ = np.stack([np.abs(c[:, 0]), c[:, 2]], 1)
        m = (c[:, 1] > 2.0) & (np.minimum(np.minimum(shape(GRILLE, XZ), shape(INTAKE, XZ, .026)), sdf(POCKET, XZ) - .024) < .006)
        px, py = (-X[m][..., 0] - fr.b[0]) / (fr.b[1] - fr.b[0]), (fr.b[3] - X[m][..., 2]) / (fr.b[3] - fr.b[2])
        D["uv"][m] = np.stack([(pads + px * fr.w) / W, 1 - (y2 + py * fr.h) / H], -1)
        D["pane"] = cabform.panes("suv", D["V"].astype(float), D["N"].astype(float)).astype("f4")
        n = "suv" + ("_fine" if fine else "")
        np.savez(f"{out}/{n}.npz", **D)
        print(n, len(D["V"]), "points, nose ends at", round(float(D["V"][:, 1].max()), 3), flush=True)
    for e in ("a", "b", "col"):
        os.replace(f"{tmp}/suv_{e}.png", f"{out}/suv_{e}.png")
    G = {}
    ps = parts(D)
    for i, (v, q, m, l) in enumerate(ps):
        G[f"V{i}"], G[f"Q{i}"] = np.asarray(v, "f4"), np.asarray(q, "i4")
        if l is not None:
            G[f"L{i}"] = np.asarray(l, "f4")
    np.savez(f"{out}/suv_nose.npz", names=np.array([p[2] for p in ps]), **G)
    print("nose", sum(len(p[0]) for p in ps), "points,", len(ps), "parts", flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    build(a[0] if a else OUT)
