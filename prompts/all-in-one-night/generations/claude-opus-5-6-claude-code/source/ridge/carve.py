"""the back of the sleigh as everybody sees it: box with a carved board, corner posts, iron, the slumped sack, reins to his hands. local axes of the sleigh"""
from santa import *; import sleigh, coat
from sleigh import paint, shell, tb, W
def scroll(cx, cz, r0, turns, a0, sgn, n=260): t = np.linspace(0, 1, n); a = a0 + sgn * turns * 2 * np.pi * t; r = r0 * (1 - t) ** 1.0 * .92 + r0 * .08; return np.stack([cx + r * np.cos(a), cz + r * np.sin(a)], 1)
def relief(nx=400, nz=200, X1=.655, Z0=.80):
    """height picture of the carving: moulding, a star rose in the middle, one long vine with rolled ends and leaves on each side"""
    x = np.linspace(-X1, X1, nx); topz = 1.455 + .085 * np.cos(np.clip(x / X1, -1, 1) * np.pi) ** 1.0 * .5 + .0425; v = np.linspace(0, 1, nz); Xg = np.repeat(x[:, None], nz, 1); Zg = Z0 + (topz - Z0)[:, None] * v[None]; H = np.zeros_like(Xg); dx = x[1] - x[0]; dz = (1.46 - Z0) / nz
    def stamp(P, w, h, sharp=.5):
        P = np.asarray(P); w = np.broadcast_to(w, len(P)); h = np.broadcast_to(h, len(P))
        for (px, pz), a, b in zip(P, w, h):
            i0, i1 = np.searchsorted(x, [px - a, px + a]); 
            if i1 <= i0: continue
            zz = Zg[i0:i1]; q = ((Xg[i0:i1] - px) ** 2 + (zz - pz) ** 2) / a ** 2; H[i0:i1] = np.maximum(H[i0:i1], b * np.clip(1 - q, 0, 1) ** sharp)
    def leaf(p, ang, L, wd, h, bend=.6):
        t = np.linspace(0, 1, 70); a = ang + bend * t; q = np.array(p) + np.stack([np.cumsum(np.cos(a)), np.cumsum(np.sin(a))], 1) * L / 70; stamp(q, wd * np.sin(np.pi * np.clip(t * .94 + .05, 0, 1)) ** .8 + .002, h * (1 - .35 * t), .6); return q
    for s in (-1, 1):
        f = lambda P: np.asarray(P) * (s, 1); main = spline([(.085, 1.10), (.16, 1.19), (.27, 1.21), (.36, 1.10), (.45, 1.02), (.535, 1.08), (.545, 1.19), (.485, 1.235), (.445, 1.18), (.475, 1.145)], 420); stamp(f(main), np.interp(np.linspace(0, 1, 420), [0, .5, .85, 1], [.020, .017, .013, .017]), .016); stamp(f(scroll(.215, 1.055, .085, 1.6, 1.9, 1)), np.linspace(.015, .010, 260), .015); stamp(f(scroll(.355, 1.285, .062, 1.5, -1.9, -1)), np.linspace(.013, .009, 260), .014); stamp(f(scroll(.365, .925, .055, 1.5, 1.4, 1)), np.linspace(.012, .008, 260), .013)
        for (px, pz), an, L, w_, b in (((.16, 1.19), 1.9, .12, .021, -.9), ((.20, 1.205), .9, .11, .019, .9), ((.27, 1.205), 1.5, .10, .018, -1.0), ((.335, 1.13), .2, .10, .019, .9), ((.39, 1.065), -2.2, .10, .018, -.9), ((.45, 1.02), -1.2, .10, .020, .9), ((.50, 1.035), -.2, .09, .018, 1.0), ((.545, 1.14), .4, .075, .016, .9), ((.11, 1.13), -1.5, .13, .020, .9), ((.30, 1.18), -1.9, .10, .017, .7), ((.42, 1.04), 1.2, .08, .015, -.8), ((.54, 1.19), 1.5, .10, .018, .5), ((.10, 1.02), -.6, .13, .019, -.5), ((.52, .98), -1.9, .09, .016, -.6)): stamp(f(leaf((px, pz), an, L, 0, 0, b)), w_ * np.sin(np.pi * np.clip(np.linspace(.05, .99, 70), 0, 1)) ** .8 + .002, .015 * (1 - .35 * np.linspace(0, 1, 70)), .6)
        for k in range(5): stamp(f([(.36 + .022 * k, 1.345 + .012 * np.sin(k))]), .0085, .011)
    for k in range(8): a = k * np.pi / 4 + np.pi / 8 * 0; L = .083 if k % 2 == 0 else .056; t = np.linspace(.18, 1, 50); stamp(np.stack([L * t * np.cos(a), 1.10 + L * t * np.sin(a)], 1), .017 * (1 - t) ** .8 + .0025, .020 * (1 - .4 * t), .55)
    stamp([(0, 1.10)], .020, .026); a = np.linspace(0, 2 * np.pi, 240); stamp(np.stack([.103 * np.cos(a), 1.10 + .103 * np.sin(a)], 1), .0075, .012)
    e = np.minimum(np.minimum(X1 - np.abs(Xg), Zg - Z0), (topz[:, None] - Zg)); H = np.maximum(H, .017 * np.exp(-((e - .022) / .013) ** 4)); H = np.maximum(H, .010 * np.exp(-((e - .047) / .0055) ** 4)); 
    for bx in np.arange(-.60, .601, .030):
        for zz in (Z0 + .066,): stamp([(bx, zz)], .0085, .009)
    m = (e > .058) & (H < .002); g = np.random.default_rng(2); tool = .0012 * np.sin(Xg * 480 + 2 * np.sin(Zg * 90)) * np.sin(Zg * 470 + 2 * np.sin(Xg * 70)); return Xg, Zg, H + np.where(m, tool, 0), H
def gilt():
    """old gold leaf on the raised parts, dark green paint in the ground, both worn through to grey wood where hands and boots touched"""
    n = N("carved board"); ob = n("TexCoord").outputs["Object"]; r = n("Attribute", dict(attribute_name="rel")).outputs["Fac"]; hi = n("Attribute", dict(attribute_name="edge")).outputs["Fac"]; no = lambda s, d=6, q=.65, v=ob: n("TexNoise", None, Vector=v, Scale=s, Detail=d, Roughness=q).outputs[0]
    grain = no(3, 7, .62, n("Mapping", None, Vector=ob, Scale=(2.0, 30, 34))); big, mid = no(6, 9, .7), no(42, 7, .7); m = n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=n.math("ADD", r, n.math("MULTIPLY", n.math("SUBTRACT", mid, .5), .0040)), From_Min=.0030, From_Max=.0050).outputs[0]
    wear = n.ramp(n.math("ADD", n.math("ADD", n.math("MULTIPLY", big, .75), n.math("MULTIPLY", mid, .45)), n.math("MULTIPLY", hi, .30)), [(.80, 0.0), (.88, 1.0)]); gold = n("BsdfPrincipled", None, Base_Color=n.ramp(mid, [(.3, (.34, .17, .040)), (.7, (.72, .43, .13))]), Metallic=.55, Roughness=n.math("ADD", .28, n.math("MULTIPLY", big, .28))); green = n("BsdfPrincipled", None, Base_Color=n.ramp(big, [(.3, (.006, .026, .016)), (.7, (.016, .062, .036))]), Roughness=.42); wood = n("BsdfPrincipled", None, Base_Color=n.ramp(grain, [(.3, (.045, .026, .015)), (.7, (.17, .11, .066))]), Roughness=.75); bp = n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", grain, .6), n.math("MULTIPLY", wear, -.5)), Strength=.5, Distance=.0022).outputs[0]
    for q in (gold, green, wood): n.put(q, "Normal", bp)
    dirt = n("MapRange", None, Value=n.math("ADD", r, n.math("MULTIPLY", mid, .004)), From_Min=.0015, From_Max=.0075).outputs[0]; s = n("MixShader", None, Fac=m, i1=green, i2=gold); return n.out(n("MixShader", None, Fac=wear, i1=s, i2=wood))
def make(c, se, M):
    import extra; gold = bpy.data.materials["sleigh gold"]; red = bpy.data.materials["sleigh red"]; wood = bpy.data.materials["sleigh wood"]; iron = bpy.data.materials["sleigh iron"]
    def add(name, a, mat): o = quads(name, a[0], a[1], c, mat); o.parent = se; return o
    Xg, Zg, H, R = relief(); y0 = -.80; lean = lambda z: -.10 * (z - .8) ** 1.0; nx, nz = Xg.shape; V = np.stack([Xg, y0 + lean(Zg) - H, Zg], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing="ij"); a = (i * nz + j).ravel(); F = np.stack([a, a + nz, a + nz + 1, a + 1], 1); o = add("carved board", (V, F), gilt()); fattr(o, "rel", R); lap = np.zeros_like(R); lap[1:-1, 1:-1] = (4 * R[1:-1, 1:-1] - R[2:, 1:-1] - R[:-2, 1:-1] - R[1:-1, 2:] - R[1:-1, :-2]); fattr(o, "edge", np.clip(lap / .0012, 0, 1))
    if normals(V, F)[:, 1].mean() > 0: F = F[:, ::-1]; o2 = o; me = o.data; me.flip_normals()
    top = np.stack([Xg[:, -1], np.full(nx, y0) + lean(Zg[:, -1]) + .008, Zg[:, -1] + .004], 1)[::6]; add("board rail", tb(top, .021, 16), gold); add("board inside", shell(np.array([[(x, y0 + .022 + lean(z), z) for x in np.linspace(-.65, .65, 21)] for z in np.linspace(.80, 1.44, 9)]), .012), wood)
    for s in (-1, 1):                                                  # turned corner posts with a ball on top
        z = np.linspace(.70, 1.72, 150); u = (z - .70) / 1.02; r = .030 + .006 * np.sin(u * 40) * (np.abs(u - .5) < .28) + .010 * np.exp(-((u - .20) / .02) ** 2) + .012 * np.exp(-((u - .80) / .018) ** 2) + .008 * np.exp(-((u - .755) / .010) ** 2) - .010 * np.exp(-((u - .845) / .018) ** 2); r = np.where(u > .87, np.maximum(np.sqrt(np.clip(.040 ** 2 - ((u - .932) * 1.02) ** 2, 1e-7, 1)), .015 * (u < .92)), r); r = np.where(u > .9705, .0001, r); z = np.minimum(z, .70 + 1.02 * .9705); r[0] = .002; P = np.stack([np.full(150, s * .672), y0 + lean(z), z], 1); a = np.linspace(0, 2 * np.pi, 28, endpoint=False); V = (P[:, None] + r[:, None, None] * np.stack([np.cos(a), np.sin(a), 0 * a], 1)[None]).reshape(-1, 3); i, j = np.meshgrid(np.arange(149), np.arange(28), indexing="ij"); F = np.stack([i * 28 + j, i * 28 + (j + 1) % 28, (i + 1) * 28 + (j + 1) % 28, (i + 1) * 28 + j], -1).reshape(-1, 4); add(f"corner post {s}", (V, F), gold)
        for zz in (.93, 1.33): add(f"iron strap {s} {zz}", shell(np.array([[(s * x, y0 + lean(z) - .020 - .004 * np.cos((x - .60) * 18), z) for x in np.linspace(.545, .70, 9)] for z in np.linspace(zz - .017, zz + .017, 4)]), .004), iron)
    add("foot board", shell(np.array([[(x, y, .735) for x in np.linspace(-.60, .60, 21)] for y in np.linspace(-1.10, -.80, 6)]), .030), wood)
    for s in (-1, 1): add(f"foot iron {s}", tb(np.array([(s * .46, -1.06, .72), (s * .50, -1.00, .42), (s * .555, -.95, .12)]), .014), iron)
    sk = np.load(HERE + "tmp/sack.npz"); X = sk["X"]; F = sk["F"]; R0 = sk["P"]; w_ = 1.25; TW = 1.02 * np.array([[math.cos(w_), -math.sin(w_), 0], [math.sin(w_), math.cos(w_), 0], [0, 0, 1.0]])
    if (normals(X, F) * (X - [0, 0, .4])).sum() < 0: F = F[:, ::-1]
    import back; X = X @ TW.T; X2, R2, F2 = back.fine(X, R0, F, c) if len(X) < 12000 else (X, R0, F); T_ = np.array([.315, -.485, .875]); o = add("sack", (X2 + T_, F2), extra.burlap()); K = 140; Np = int(sk["N"]); row = sk["row"]; q = X[row == int(.80 * (K - 1))]; ct = q.mean(0); u_, s_, vt = np.linalg.svd(q - ct); rr = np.linalg.norm(q - ct, axis=1).max() + .005; ax_ = vt[2]
    q1 = X[row == int(.86 * (K - 1))].mean(0) + T_; add("sack dark inside", torus(ring3(ct + T_ + (q1 - ct - T_) * .25, ax_, .018, .018, 24)[0], .018, 8), pbr("sack inside", (.02, .012, .007), .95))
    for k, dz in enumerate((-.013, 0, .012)): L, _ = ring3(ct + T_ + ax_ * dz, ax_, rr, rr, 60); V, G = torus(L, .0075, 10); add(f"sack rope {k}", (V, G), M["leather"])
    L = spline([ct + T_ + ax_ * 0 + (rr, -.01, 0), ct + T_ + (rr + .02, -.05, -.06), ct + T_ + (rr - .01, -.07, -.16), ct + T_ + (rr + .015, -.075, -.23)], 40); add("sack rope end", tb(L, .006, 10), M["leather"])
