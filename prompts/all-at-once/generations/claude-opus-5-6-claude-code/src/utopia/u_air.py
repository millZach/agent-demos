# ---------------------------------------------------------------- mist on the low ground and clouds that drift between the worlds (real volumes)
def m_cloud(name, cell, lo, hi, thick, drift=(3., -1.2, 0.)):
    """a cloud cut into thin soft layers: no grain, the same in every picture; bright where it is thin towards the sun"""
    m, g, o = mat(name); st = g.attr("st", "GEOMETRY", "Vector"); P = g.n("ShaderNodeNewGeometry").outputs["Position"]; tv = g.n("ShaderNodeValue"); CLOCK.append(tv.outputs[0]); q = g.v("ADD", P, g.vec(*(g.m("MULTIPLY", tv.outputs[0], -c) for c in drift)))
    def dens(p, e): n = g.n("ShaderNodeTexNoise", i={"Vector": g.v("MULTIPLY", p, (1., 1., 1.7)), "Scale": 1. / cell, "Detail": 7., "Roughness": .60}).outputs[0]; return g.ramp(g.m("SUBTRACT", n, g.m("MULTIPLY", g.m("POWER", g.v("LENGTH", e), 2.), .34)), lo, hi)
    d = dens(q, st); d2 = dens(g.v("ADD", q, tuple(SUN * cell * .45)), g.v("ADD", st, (0, 0, .12))); lit = g.m("EXPONENT", g.m("MULTIPLY", d2, -1.7)); f, hz = haze_of(g, HOME); mu = g.m("MAXIMUM", g.v("DOT_PRODUCT", g.sc(g.n("ShaderNodeNewGeometry").outputs["Incoming"], -1.), tuple(SUN)), 0.)
    c = g.mix(lit, (.30, .33, .40), g.v("ADD", (1.35, 1.10, .86), g.sc((2.4, 1.5, .8), g.m("POWER", mu, 14.)))); c = g.mix(f, c, hz); al = g.m("SUBTRACT", 1., g.m("EXPONENT", g.m("MULTIPLY", d, -thick))); lp = g.n("ShaderNodeLightPath"); al = g.m("MULTIPLY", al, g.m("SUBTRACT", 1., g.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))); g.L(g.n("ShaderNodeMixShader", i={0: al, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: g.n("ShaderNodeEmission", i={0: c}).outputs[0]}).outputs[0], o.inputs[0]); return m
def cloud(c, half, m, n=12):
    """layers that stand across the line of sight"""
    c = np.array(c, float); half = np.array(half, float); e = np.array(old_at(10.)[0]); f = c - e; f[2] = 0; f /= np.linalg.norm(f); rt = np.array([f[1], -f[0], 0]); V, F, U = [], [], []
    for k in range(n):
        s = (k + .5) / n * 2 - 1
        for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)): V.append(c + rt * x * half[0] + f * s * half[1] + np.array([0, 0, z * half[2]])); U.append((x, s, z))
        F.append([4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3])
    mesh("cloud", V, F, (m,), dict(st=U), smooth=False)
def clouds():
    for c, h, cell, th in CLOUDS: cloud(c, h, m_cloud("cloud", cell, .30, .62, th))
CLOUDS = [(at(10., 24., 4.6, 520.), (210., 40., 30.), 85., .16), (at(10., 40., 17., 1150.), (420., 130., 80.), 190., .22), (at(10., -31., 8.6, 1650.), (600., 110., 70.), 200., .26), (at(10., -40., 19.5, 3000.), (800., 200., 130.), 330., .25),
    (at(10., 11., 16.6, 3300.), (620., 160., 100.), 260., .20), (at(10., -5., 10.4, 5600.), (1500., 300., 170.), 480., .22), (at(10., 19., 8., 5200.), (1300., 300., 200.), 450., .25)]
"clouds" in OFF or clouds()
