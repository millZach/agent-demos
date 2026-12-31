"""Rock, coral shelves, sand and what grows on them. ground.put(sc, t, q)"""
import bpy
import numpy as np

from reef import place as pl
from reef import water
from reef.bl import N, data, join, material, mesh, normals, ss, tube


def rock_material(name="ROCK", rose=1.0, calm=1.0, flank=False):
    """calm < 1: less contrast, for the rocks in the distance. flank: finer grain and pits below the edge of the slab, where only the soft light of the water falls"""
    m, n = material(name)
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    nz = n.node("ShaderNodeNewGeometry").outputs["Normal"]
    up = n.sep(nz)[2]
    f = n.node("ShaderNodeAttribute", attribute_name="n")
    n0, n1, n2 = n.sep(f.outputs["Vector"])
    cav = n.attr("cav")
    grain = n.noise(p, 260, 5, .68)
    mid = n.noise(p, 62, 5, .62)
    # bare lime, old and grey-brown
    col = n.mix((.25, .205, .150), (.44, .385, .295), n.ramp(mid, .3, .72))
    # film of small algae on top, olive and brown
    turf = n.math("MULTIPLY", n.ramp(up, -.1, .75), n.ramp(n.math("ADD", n1, n.math("MULTIPLY", mid, .5)), -.05, .45))
    col = n.mix(col, n.mix((.075, .080, .030), (.20, .155, .062), n.ramp(grain, .35, .7)), n.math("MULTIPLY", turf, .85 * calm))
    # crusts of lime algae: rose, violet-grey, wine, each with its own pale growing edge
    v = n.node("ShaderNodeTexVoronoi", feature="F1")
    pw = n.vec("ADD", p, n.vec("SCALE", n.noise(p, 18, 4, .6, out=1), scale=.075))
    n.put(v.inputs["Vector"], pw); n.put(v.inputs["Scale"], 13.0)
    r = n.sep(v.outputs["Color"])
    e = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    n.put(e.inputs["Vector"], pw); n.put(e.inputs["Scale"], 13.0)
    kind = n.curve(r[0], [(0, (.40, .155, .185)), (.24, (.30, .175, .235)), (.45, (.48, .27, .27)), (.63, (.215, .080, .105)), (.80, (.40, .30, .33)), (1, (.52, .35, .28))])
    kind = n.mix(kind, (1, 1, 1), n.math("MULTIPLY", n.ramp(grain, .5, .85), .22))
    line = n.ramp(e.outputs["Distance"], .10, .02)
    kind = n.mix(kind, (.66, .52, .50), n.math("MULTIPLY", line, .45))
    has = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", n0, .8), n.math("ADD", n.math("MULTIPLY", r[1], .75), n.math("MULTIPLY", mid, .3))), .36, .50), n.math("MULTIPLY_ADD", turf, -.55, 1.0))
    col = n.mix(col, kind, n.math("MULTIPLY", has, .92 * rose))
    # sponge skins: a few ochre and dull orange patches in the lee
    v2 = n.node("ShaderNodeTexVoronoi", feature="SMOOTH_F1")
    n.put(v2.inputs["Vector"], pw); n.put(v2.inputs["Scale"], 5.2)
    sp = n.math("MULTIPLY", n.ramp(v2.outputs["Distance"], .26, .20), n.math("GREATER_THAN", n.sep(v2.outputs["Color"])[1], .66))
    col = n.mix(col, n.mix((.44, .16, .045), (.56, .32, .08), n.sep(v2.outputs["Color"])[2]), n.math("MULTIPLY", sp, .85))
    # holes are dark and full of silt, edges are worn pale
    col = n.mix(col, (.045, .038, .028), n.math("MULTIPLY", n.ramp(cav, -.0006, -.0050), .75 * calm))
    col = n.mix(col, (.66, .60, .52), n.math("MULTIPLY", n.ramp(cav, .0010, .0042), .38))
    # sand that lies on level places
    dust = n.math("MULTIPLY", n.ramp(up, .80, .97), n.ramp(n.math("ADD", n2, n.math("MULTIPLY", n1, .7)), .0, .5))
    col = n.mix(col, (.46, .40, .31), n.math("MULTIPLY", dust, .55))
    h = n.math("ADD", n.math("MULTIPLY", grain, .8), n.math("ADD", n.math("MULTIPLY", n.voro(p, 330), .35), n.math("MULTIPLY", has, .30)))
    if flank:
        low = n.ramp(n.sep(p)[2], pl.DESK - .035, pl.DESK - .085)
        pit = n.ramp(n.voro(n.vec("ADD", p, n.vec("SCALE", n.noise(p, 60, 2, out=1), scale=.012)), 105), .30, .10)
        speck = n.ramp(n.noise(p, 210, 4, .75), .36, .64)
        k = n.math("MULTIPLY", n.math("MULTIPLY_ADD", speck, 1.10, .68), n.math("MULTIPLY_ADD", pit, -.42, 1.0))
        col = n.mix(col, n.mix(col, n.comb(k, k, k), 1.0, "MULTIPLY"), low)
        h = n.math("ADD", h, n.math("MULTIPLY", low, n.math("SUBTRACT", n.math("MULTIPLY", speck, .9), n.math("MULTIPLY", pit, .8))))
    b = n.principled(Base_Color=col, Roughness=n.math("MULTIPLY_ADD", grain, .3, .58), IOR=1.18, Normal=n.bump(h, .0022, .9))
    water.finish(n, b)
    return m


def sand_material():
    m, n = material("SAND")
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    f = n.node("ShaderNodeAttribute", attribute_name="n")
    n0, n1, _ = n.sep(f.outputs["Vector"])
    v = n.node("ShaderNodeTexVoronoi", feature="F1")
    n.put(v.inputs["Vector"], p); n.put(v.inputs["Scale"], 900.0)
    r = n.sep(v.outputs["Color"])
    g = n.curve(r[0], [(0, (.30, .235, .160)), (.18, (.42, .35, .255)), (.55, (.50, .43, .32)), (.80, (.60, .53, .42)), (.93, (.22, .15, .10)), (.96, (.70, .66, .58)), (1, (.46, .26, .18))])
    col = n.mix(g, (.44, .375, .275), .35)
    col = n.mix(col, (.30, .25, .17), n.math("MULTIPLY", n.ramp(n.math("ADD", n0, n.math("MULTIPLY", n1, .5)), .0, .7), .55))
    c2 = n.node("ShaderNodeTexVoronoi", feature="F1")
    n.put(c2.inputs["Vector"], p); n.put(c2.inputs["Scale"], 150.0)
    q = n.sep(c2.outputs["Color"])
    bit = n.math("MULTIPLY", n.ramp(c2.outputs["Distance"], .30, .22), n.math("GREATER_THAN", q[0], .86))
    col = n.mix(col, n.mix((.68, .62, .54), (.20, .12, .09), n.math("GREATER_THAN", q[1], .6)), n.math("MULTIPLY", bit, .8))
    h = n.math("ADD", n.math("MULTIPLY", v.outputs["Distance"], -.6), n.math("ADD", n.math("MULTIPLY", n.noise(p, 120, 4, .6), 1.6), n.math("MULTIPLY", bit, .8)))
    b = n.principled(Base_Color=col, Roughness=.82, IOR=1.15, Normal=n.bump(h, .0014, .8))
    water.finish(n, b)
    return m


def cut_material():
    """the sand behind the glass, seen from the side as in an aquarium (only from 18.7 s on): thin layers of paler and darker grains, bits of shell. No sun reaches this face;
    until 12-30 it was a nearly black bar over the whole width. The bright sand above lets some light seep into the first centimetres"""
    m, n = material("SAND_CUT")
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    x, _, z = n.sep(p)
    d = n.sep(n.node("ShaderNodeAttribute", attribute_name="deep").outputs["Vector"])[0]
    lay = n.noise(n.comb(n.math("MULTIPLY", x, 1.3), n.math("MULTIPLY", d, 70.0), 0.0), 1.0, 4, .62)
    col = n.mix((.31, .25, .165), (.60, .53, .41), n.ramp(lay, .34, .64))
    col = n.mix(col, (.17, .125, .085), n.math("MULTIPLY", n.ramp(n.noise(n.comb(n.math("MULTIPLY", x, .9), n.math("MULTIPLY", d, 46.0), 7.0), 1.0, 3, .5), .60, .70), .6))
    v = n.node("ShaderNodeTexVoronoi", feature="F1")
    n.put(v.inputs["Vector"], p); n.put(v.inputs["Scale"], 420.0)
    col = n.mix(col, n.mix((.25, .19, .13), (.78, .72, .62), n.sep(v.outputs["Color"])[0]), .30)
    c2 = n.node("ShaderNodeTexVoronoi", feature="F1")
    n.put(c2.inputs["Vector"], p); n.put(c2.inputs["Scale"], 85.0)
    q = n.sep(c2.outputs["Color"])
    bit = n.math("MULTIPLY", n.ramp(c2.outputs["Distance"], .30, .22), n.math("GREATER_THAN", q[0], .80))
    col = n.mix(col, n.mix((.74, .68, .60), (.26, .15, .11), n.math("GREATER_THAN", q[1], .65)), n.math("MULTIPLY", bit, .85))
    seep = n.math("MULTIPLY_ADD", n.math("EXPONENT", n.math("MULTIPLY", d, -1 / SEEP[1])), SEEP[0], SEEP[2])
    b = n.principled(Base_Color=col, Roughness=.85, IOR=1.15)
    n.put(b.inputs["Emission Color"], n.vec("SCALE", n.mix(col, (.72, 1.0, .92), 1.0, "MULTIPLY"), scale=seep))
    n.put(b.inputs["Emission Strength"], 1.0)
    water.finish(n, b)
    return m


SEEP = (.38, .035, .10)                                       # light in the sand just under the surface, metres until a third of it is left, light far below


def spots(V, N_, rng, n, keep):
    """random places on a mesh where keep is true"""
    i = np.where(keep)[0]
    i = rng.choice(i, min(n, len(i)), replace=False)
    return V[i], N_[i]


def basis(N_, rng):
    a = rng.normal(size=N_.shape)
    a -= N_ * np.einsum("ij,ij->i", a, N_)[:, None]
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    return a, np.cross(N_, a)


def tufts(P, N_, rng, blades=16, tall=(.010, .030), seg=5, bend=(0.35, .15)):
    """soft little algae: every blade a narrow bent strip"""
    n = len(P)
    nb = n * blades
    o = np.repeat(P, blades, 0); nn = np.repeat(N_, blades, 0)
    a, b = basis(nn, rng)
    sc = np.repeat(rng.uniform(*tall, n), blades) * rng.uniform(.5, 1.2, nb)
    o = o + (a * rng.normal(0, .35, (nb, 1)) + b * rng.normal(0, .35, (nb, 1))) * sc[:, None] - nn * .001
    lean = nn + a * rng.normal(0, .45, (nb, 1)) + b * rng.normal(0, .45, (nb, 1)) + np.array([bend[0], bend[1], .3])
    lean /= np.linalg.norm(lean, axis=1, keepdims=True)
    side = np.cross(lean, rng.normal(size=(nb, 3))); side /= np.linalg.norm(side, axis=1, keepdims=True)
    curl = np.cross(side, lean) * rng.normal(0, .55, (nb, 1)) + np.array([bend[0], bend[1], -.1]) * .8
    s = np.linspace(0, 1, seg)
    c = o[:, None] + sc[:, None, None] * (s[None, :, None] * lean[:, None] + (s**2)[None, :, None] * curl[:, None] * .6)
    w = (sc * rng.uniform(.045, .10, nb))[:, None, None] * (np.sin(np.pi * (s * .82 + .16))**.7)[None, :, None] * side[:, None]
    V = np.stack([c - w, c + w], 2).reshape(-1, 3)
    k = np.arange(nb)[:, None] * seg * 2 + np.arange(seg - 1)[None] * 2
    F = np.stack([k, k + 1, k + 3, k + 2], -1).reshape(-1, 4)
    tone = np.repeat(np.stack([np.repeat(rng.random(n), blades), rng.random(nb)], 1), seg * 2, 0)
    ts = np.tile(np.repeat(s, 2), nb)
    return V, F, np.concatenate([tone, ts[:, None]], 1)


def tuft_material():
    m, n = material("TURF")
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    r, r2, s = n.sep(a.outputs["Vector"])
    c = n.curve(r, [(0, (.085, .095, .028)), (.3, (.17, .135, .045)), (.55, (.24, .085, .060)), (.75, (.10, .12, .045)), (.9, (.30, .13, .14)), (1, (.20, .19, .08))])
    c = n.mix(c, n.mix((.5, .5, .5), (1.5, 1.4, 1.2), s), 1.0, "MULTIPLY")
    c = n.mix(c, (1.3, 1.3, 1.3), n.math("MULTIPLY", r2, .5), "MULTIPLY")
    b = n.principled(Base_Color=c, Roughness=.5, IOR=1.2)
    leaf(n, b, c, .45)
    return m


def leaf(n, b, col, amount):
    """thin leaf: part of the light comes through"""
    from reef.water import group
    x = n.nt.nodes.new("ShaderNodeGroup"); x.node_tree = group()
    c = n.mix(col, x.outputs[0], 1.0, "MULTIPLY")
    n.put(b.inputs["Base Color"], c)
    tr = n.node("ShaderNodeBsdfTranslucent", {"Color": n.mix(c, (1.7, 1.5, .8), 1.0, "MULTIPLY")})
    mx = n.node("ShaderNodeMixShader"); n.put(mx.inputs[0], amount)
    n.nt.links.new(b.outputs[0], mx.inputs[1]); n.nt.links.new(tr.outputs[0], mx.inputs[2])
    e = n.node("ShaderNodeEmission", {"Color": x.outputs[1]})
    ad = n.node("ShaderNodeAddShader")
    n.nt.links.new(mx.outputs[0], ad.inputs[0]); n.nt.links.new(e.outputs[0], ad.inputs[1])
    n.out(ad)
    n.owner.cycles.emission_sampling = "NONE"


def fingers(P, N_, rng, count=(4, 9), tall=(.03, .08), r=(.004, .008), skip=None):
    """little finger sponges: groups of round stubs with a hole at the top"""
    it = []
    for j, (p, nn) in enumerate(zip(P, N_)):
        g = rng.random()
        for _ in range(rng.integers(*count)):
            a, b = basis(nn[None], rng)
            h, rr = rng.uniform(*tall), rng.uniform(*r)
            d = nn + a[0] * rng.normal(0, .35) + [0, 0, .5]
            d /= np.linalg.norm(d)
            o = p + a[0] * rng.uniform(0, .02) + b[0] * rng.uniform(-.015, .015) - nn * .006
            s = np.linspace(0, 1, 16)
            bend = a[0] * rng.normal(0, .25)
            L = o + h * (s[:, None] * d + (s**2)[:, None] * bend)
            R = rr * (1.15 - .25 * s + .12 * np.sin(s * 14 + rng.uniform(0, 6)))
            L = np.vstack([L, L[-1] + d * rr * .35, L[-1] + d * rr * .42, L[-1] + d * rr * .1])
            R = np.r_[R, R[-1] * .80, R[-1] * .48, R[-1] * .34]
            V, F = tube(L, R, 14)
            tone = np.array([g, rng.random(), 0.])
            if skip is None or not skip[j]:
                it.append((V, F, tone))
    return join(it)


def without(V, F, A, bad, blades, seg=5):
    """tufts without the bad ones, the others keep their places"""
    v, f = np.repeat(~bad, blades * seg * 2), np.repeat(~bad, blades * (seg - 1))
    new = np.cumsum(v) - 1
    return V[v], new[F[f]].astype(np.int32), A[v]


def sponge_material():
    m, n = material("SPONGE")
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    r, r2, _ = n.sep(a.outputs["Vector"])
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    c = n.curve(r, [(0, (.52, .19, .045)), (.35, (.56, .36, .09)), (.6, (.36, .10, .085)), (.8, (.42, .30, .36)), (1, (.58, .42, .26))])
    pore = n.voro(p, 420)
    c = n.mix(c, (.45, .4, .4), n.ramp(pore, .30, .12, 0, .8), "MULTIPLY")
    b = n.principled(Base_Color=c, Roughness=.7, IOR=1.15, Normal=n.bump(n.math("ADD", pore, n.noise(p, 600, 3)), .0009, .9), Subsurface_Weight=.35, Subsurface_Scale=.005, Subsurface_Radius=(1, .5, .3))
    water.finish(n, b)
    return m


def pebbles(P, N_, rng, size=(.004, .016)):
    """stones and bits of shell on the sand"""
    it = []
    a = np.linspace(0, np.pi, 7); b = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    S = np.stack([np.sin(A) * np.cos(B), np.sin(A) * np.sin(B), np.cos(A)], -1).reshape(-1, 3)
    I, K = np.meshgrid(np.arange(6), np.arange(10), indexing="ij")
    F = np.stack([I * 10 + K, (I + 1) * 10 + K, (I + 1) * 10 + (K + 1) % 10, I * 10 + (K + 1) % 10], -1).reshape(-1, 4)
    n = len(P)
    r = np.exp(rng.uniform(np.log(size[0]), np.log(size[1]), n))
    flat = rng.random(n) < .5
    ax, bx = basis(N_, rng)
    VV = []
    for i in range(n):
        q = S * (1 + .22 * np.sin(S @ rng.normal(0, 2.2, 3) + rng.uniform(0, 6)))[:, None] * [1, rng.uniform(.55, 1), .18 if flat[i] else rng.uniform(.45, .8)]
        t = N_[i] + .35 * rng.normal(size=3) * (1 if flat[i] else .5); t /= np.linalg.norm(t)
        x = ax[i] - t * (ax[i] @ t); x /= np.linalg.norm(x)
        VV.append(P[i] + r[i] * (q[:, :1] * x + q[:, 1:2] * np.cross(t, x) + q[:, 2:] * t) + t * r[i] * .08)
    m = len(S)
    V = np.concatenate(VV)
    F = (F[None] + np.arange(n)[:, None, None] * m).reshape(-1, 4)
    tone = np.repeat(np.stack([rng.random(n), rng.random(n), flat * 1.0], 1), m, 0)
    return V, F, tone


def pebble_material():
    m, n = material("PEBBLES")
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    r, r2, fl = n.sep(a.outputs["Vector"])
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    stone = n.curve(r, [(0, (.13, .11, .09)), (.3, (.30, .25, .19)), (.55, (.22, .10, .08)), (.75, (.40, .36, .30)), (1, (.17, .17, .15))])
    sh = n.curve(r, [(0, (.72, .66, .58)), (.35, (.62, .42, .32)), (.6, (.78, .74, .68)), (.8, (.42, .22, .22)), (1, (.70, .58, .42))])
    c = n.mix(n.mix(stone, sh, fl), (.55, .5, .45), n.math("MULTIPLY", n.ramp(n.noise(p, 300, 4, .6), .4, .7), .6), "MULTIPLY")
    b = n.principled(Base_Color=c, Roughness=n.mix((.7, .7, .7), (.42, .42, .42), fl), IOR=1.25, Normal=n.bump(n.noise(p, 700, 3), .0004, .6))
    water.finish(n, b)
    return m


HOLLOW = [((-.138, -.405, -.562), .086, .098)]               # place, radius, how far out


def filled(V):
    """a hollow in the front of the slab had an edge as straight as a ruler, it read as a seam of the texture. It is pushed out softly here,
    after the planting, so that everything that grows keeps its place"""
    V = V.astype(float).copy()
    for c, r, far in HOLLOW:
        c = np.array(c); out = -np.array([*film_dir()])
        V += out * (far * np.exp(-(np.linalg.norm(V - c, axis=1) / r)**2))[:, None]
    return V


def film_dir():
    from common import film
    a, b = film.cam("reef", 18.2)[:2]
    d = np.array(b) - np.array(a); d[2] = 0
    return d / np.linalg.norm(d)


def behind_dolls(P):
    """True for growth that stands behind the heads of the dolls in the picture at 16.7, where it reads as horns or a crown"""
    from common import film
    cam = film.cam("reef", 16.7)[0]
    bad = np.zeros(len(P), bool)
    for x, m, h, r in ((.372, .062, .055, .030), (.420, -.010, .085, .036), (.475, -.050, .110, .062)):
        a = pl.shell(x, m); a[2] = pl.DESK + .02 + h*.7                  # about the head
        d = a - cam; far = np.linalg.norm(d); d = d/far
        q = P - cam; s = q @ d
        off = np.linalg.norm(q - s[:, None]*d, axis=1)*far/np.maximum(s, .05)      # as seen at the distance of the doll
        bad |= (off < r) & (s > far + .02) & (s < far + .60)
    return bad


def put(sc, t, q="draft"):
    rng = np.random.default_rng(12)
    R = rock_material()
    grow_v, spong = [], []
    for name in ("desk", "left", "right", "back"):
        d = data("rock_" + name)
        V, F = d["V"], d["F"]
        mat = rock_material("ROCK_FAR", .8, .42) if name == "back" else rock_material("ROCK_DESK", flank=True) if name == "desk" else R
        mesh("ROCK_" + name.upper(), filled(V) if name == "desk" else V, F, mat, {"n": d["n"][:, :3], "cav": d["cav"]})
        N_ = normals(V.astype(float), F)
        if name == "back":                                            # bushes that break the outlines in the distance
            for k, tall, bl in ((2600, (.05, .13), 9), (420, (.10, .24), 14)):
                P, NN = spots(V, N_, rng, k, (N_[:, 2] > .05) & (V[:, 1] < 9))
                grow_v.append(tufts(P, NN, rng, bl, tall, 6))
            continue
        P0 = pl.to_shell(V)
        under = (np.abs(P0[:, 0]) < .335) & (P0[:, 1] > -.10) & (P0[:, 1] < .46) & (P0[:, 2] > -.10) if name == "desk" else np.zeros(len(V), bool)
        n1 = d["n"][:, 1] + .5 * d["n"][:, 0]
        k = 1500 if name == "desk" else 1700
        P, NN = spots(V, N_, rng, k, (N_[:, 2] > -.1) & (n1 > .02) & ~under)
        grow_v.append(without(*tufts(P, NN, rng, 15, (.007, .024) if name == "desk" else (.012, .040)), behind_dolls(P), 15))
        P, NN = spots(V, N_, rng, 14 if name == "desk" else 26, (N_[:, 2] > -.3) & (N_[:, 2] < .8) & (n1 < .1) & ~under)
        spong.append(fingers(P, NN, rng, skip=behind_dolls(P)))
    V, F, A = join(grow_v)
    mesh("TURF", V, F, tuft_material(), {"tone": A})
    V, F, A = join(spong)
    mesh("SPONGES", V, F, sponge_material(), {"tone": A})
    S = sand_material()
    d = data("sand")
    mesh("SAND", d["V"], d["F"], S, {"n": np.pad(d["n"], ((0, 0), (0, 1)))})
    V = d["V"].astype(float)
    d2 = data("sand_far")
    F2 = d2["F"][(d2["V"][d2["F"]][:, :, 1] > pl.GLASS + .02).all(1)]                 # nothing in front of the glass
    k = 1400                                                          # the cut through the sand, seen through the glass
    f0 = d["V"][::k]
    sk = np.concatenate([f0, f0 * [1, 1, 0] + [0, 0, pl.SAND - .25]]); m_ = len(f0); i = np.arange(m_ - 1)
    deep = np.zeros((2 * m_, 3)); deep[m_:, 0] = f0[:, 2] - (pl.SAND - .25)          # metres below the surface
    mesh("SAND_CUT", sk, np.stack([i, i + m_, i + m_ + 1, i + 1], 1), cut_material(), {"deep": deep}, smooth=False)
    mesh("SAND_FAR", d2["V"], F2, S, {"n": np.pad(d2["n"], ((0, 0), (0, 1)))})
    # stones and shells, more of them around the rocks and in the hollows
    near = np.exp(-np.minimum(np.minimum(np.hypot(V[:, 0] - .1, V[:, 1]), np.hypot(V[:, 0] + 1.5, V[:, 1] - .7)), np.hypot(V[:, 0] - 1.6, V[:, 1] - .7)) / .55)
    pr = near + .10 + .15 * np.maximum(d["n"][:, 0], 0)
    i = rng.choice(len(V), 5200 if q != "draft" else 3000, replace=False, p=pr / pr.sum())
    N_ = np.tile([0., 0, 1], (len(i), 1))
    PV, PF, PA = pebbles(V[i], N_, rng, (.0022, .0085))
    i = rng.choice(len(V), 420, replace=False, p=pr**1.6 / (pr**1.6).sum())
    V2, F2, A2 = pebbles(V[i], N_[:420], rng, (.008, .034))
    V, F, A = join([(PV, PF, PA), (V2, F2, A2)])
    mesh("PEBBLES", V, F, pebble_material(), {"tone": A})
