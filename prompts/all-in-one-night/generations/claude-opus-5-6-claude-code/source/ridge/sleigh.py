"""old wooden sleigh. local axes: y forward, z up, origin on the snow under the seat; pitched and placed by build.py"""
from deer import *
def shell(G, t):
    """thick sheet from a grid (n, m, 3)"""
    G = np.asarray(G, float); n, m, _ = G.shape; a = np.gradient(G, axis=0); b = np.gradient(G, axis=1); N_ = np.cross(a, b); N_ /= np.linalg.norm(N_, axis=2)[..., None] + 1e-9
    V = np.vstack([(G + N_ * t / 2).reshape(-1, 3), (G - N_ * t / 2).reshape(-1, 3)]); i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij"); q = (i * m + j).ravel(); o = n * m
    F = [np.stack([q, q + m, q + m + 1, q + 1], 1), np.stack([q + o, q + 1 + o, q + m + 1 + o, q + m + o], 1)]
    def edge(ix, flip): ix = np.asarray(ix); a, b = ix[:-1], ix[1:]; f = np.stack([a, b, b + o, a + o], 1); return f[:, ::-1] if flip else f
    F += [edge(np.arange(m), False), edge((n - 1) * m + np.arange(m), True), edge(np.arange(n) * m, True), edge(np.arange(n) * m + m - 1, False)]; return V, np.vstack(F)
def paint(name, col, wear=.5, wood=(.10, .055, .028)):
    n = N(name); ob = n("TexCoord").outputs["Object"]; gr = n("TexNoise", None, Vector=n("Mapping", None, Vector=ob, Scale=(2.2, 38, 38)), Scale=3, Detail=7, Roughness=.62).outputs[0]; big = n("TexNoise", None, Vector=ob, Scale=7, Detail=9, Roughness=.7).outputs[0]
    ed = n("NewGeometry").outputs["Pointiness"]; w = n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", ed, .5), 5.0), n.math("ADD", n.math("MULTIPLY", big, 1.0), n.math("MULTIPLY", gr, .55))); m = n.ramp(w, [(.86 + .25 * (1 - wear), 0.0), (.92 + .25 * (1 - wear), 1.0)])
    wd = n.ramp(gr, [(.3, tuple(x * .45 for x in wood)), (.7, wood)]); pc = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=n.ramp(big, [(.3, tuple(x * .55 for x in col)), (.7, col)]), Color2=(1, 1, 1))
    h = n.math("SUBTRACT", n.math("MULTIPLY", gr, .5), n.math("MULTIPLY", m, .6)); bp = n("Bump", None, Height=h, Strength=.45, Distance=.003)
    return n.out(n("BsdfPrincipled", None, Base_Color=n("MixRGB", None, Fac=m, Color1=pc, Color2=wd), Roughness=n.math("ADD", .28, n.math("ADD", n.math("MULTIPLY", m, .42), n.math("MULTIPLY", gr, .15))), Coat_Weight=.0, Normal=bp.outputs[0]))
W = .62
def dash_profile(): return spline([(1.05, .84), (1.45, .86), (1.82, .98), (2.04, 1.18), (2.17, 1.40), (2.30, 1.58), (2.46, 1.66), (2.60, 1.62), (2.65, 1.52), (2.59, 1.44), (2.50, 1.46), (2.48, 1.53)], 80)
def make(c, e, M):
    red = paint("sleigh red", (.20, .012, .010), .55); green = paint("sleigh green", (.015, .055, .030), .5); [(setattr(q.inputs["Specular IOR Level"], "default_value", .10)) for q in green.node_tree.nodes if q.type == "BSDF_PRINCIPLED"]; gold = paint("sleigh gold", (.42, .22, .05), .6); iron = pbr("sleigh iron", (.10, .09, .085), .42, .9); wood = paint("sleigh wood", (.12, .065, .03), 1.0)
    def add(name, a, mat): o = quads(name, a[0], a[1], c, mat); o.parent = e; return o
    D_ = dash_profile(); nb = 7                                    # front: seven boards side by side, arched at the top
    for b in range(nb):
        u = np.linspace(-1 + 2 * b / nb + .004, -1 + 2 * (b + 1) / nb - .004, 7); G = []
        for i, (y, z) in enumerate(D_): k = ss(20, 69, i); G.append([(x * W, y, z + .07 * k * (1 - x * x)) for x in u])
        add(f"sleigh front {b}", shell(np.array(G), .022), red)
    for x in (-1, 1):                                              # side panels follow the front curve and sweep up to the seat
        ys = np.linspace(-.80, 2.05, 90); top = np.interp(ys, [-.80, -.55, -.2, .25, .6, 1.0, 1.4, 1.75, 1.98, 2.05], [1.47, 1.50, 1.47, 1.28, 1.08, 1.00, 1.04, 1.18, 1.36, 1.44]); top = np.convolve(np.pad(top, 6, mode="edge"), np.ones(13) / 13, "valid"); d = np.interp(ys, D_[:44, 0], D_[:44, 1]); bot = np.where(ys < 1.05, .80, d - .02); v = np.linspace(0, 1, 26)
        G = np.stack([np.broadcast_to((x * (W + .012 + .05 * np.outer(np.ones(90), v ** 1.5))), (90, 26)), np.outer(ys, np.ones(26)), bot[:, None] + (top - bot)[:, None] * v], -1); add(f"sleigh side {x}", shell(G, .024), green)
        rail = np.stack([np.full(90, x * (W + .062)), ys, top + .012], 1); add(f"sleigh rail {x}", (lambda o: (np.array(o[0]), o[1]))(tb(rail, .022)), gold)
        rn = spline([(-1.35, .10), (-1.0, .035), (0, .03), (1.6, .03), (2.25, .08), (2.72, .30), (2.98, .70), (3.02, 1.05), (2.90, 1.27), (2.72, 1.28), (2.64, 1.15), (2.73, 1.06)], 120); R3 = np.stack([np.full(120, x * .56), rn[:, 0], rn[:, 1] + .02], 1); add(f"sleigh runner {x}", band(R3 + (0, 0, .03), (1, 0, 0), .055, .05, False), wood); add(f"sleigh runner iron {x}", band(R3, (1, 0, 0), .042, .014, False), iron)
        for y in (-.8, .15, 1.1): add(f"sleigh post {x} {y}", tb(np.array([(x * .56, y, .06), (x * .55, y + .02, .45), (x * .50, y, .80)]), .022), iron); add(f"sleigh stay {x} {y}", tb(np.array([(x * .56, y + .35, .06), (x * .53, y + .12, .55), (x * .50, y, .78)]), .012), iron)
    for y in (-.8, .15, 1.1): add(f"sleigh beam {y}", tb(np.array([(-.6, y, .79), (.6, y, .79)]), .035), wood)
    add("sleigh floor", shell(np.array([[(x * W, y, .83) for x in np.linspace(-1, 1, 9)] for y in np.linspace(-.80, 1.1, 14)]), .03), wood)
    add("sleigh seat", shell(np.array([[(x * W, y, z) for x in np.linspace(-1, 1, 9)] for y, z in [(.32, .84), (.33, 1.2), (.33, 1.36), (.30, 1.385), (0, 1.385), (-.14, 1.385)]]), .03), wood)
    add("sleigh back", shell(np.array([[(x * W, -.15 - .05 * v, 1.36 + .12 * v + .05 * v * (1 - x * x)) for x in np.linspace(-1, 1, 15)] for v in np.linspace(0, 1, 9)]), .03), red)
    add("sleigh front rail", tb(np.array([(x * W, D_[47][0] - .06, D_[47][1] + .07 * (1 - x * x) + .045) for x in np.linspace(-1, 1, 24)]), .013), iron)
def tb(P, r, sides=12):
    P = np.asarray(P, float); P = spline(P, 40) if len(P) < 20 else P; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.cross(T[0], [.3, .2, .93]); V = []; r = np.broadcast_to(r, len(P)); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for p, t, q in zip(P, T, r): n = n - t * (n @ t); n /= np.linalg.norm(n); V.append(p + q * (np.outer(np.cos(a), n) + np.outer(np.sin(a), np.cross(t, n))))
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); a = i * sides + j; b = i * sides + (j + 1) % sides; F = np.stack([a, b, b + sides, a + sides], -1).reshape(-1, 4); m = len(P) * sides
    V = np.vstack(V + [P[:1], P[-1:]]); k = np.arange(sides); F = np.vstack([F, np.stack([np.full(sides, m), (k + 1) % sides, k, k], 1), np.stack([np.full(sides, m + 1), m - sides + k, m - sides + (k + 1) % sides, m - sides + (k + 1) % sides], 1)])
    return V, F
