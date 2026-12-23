"""World 1: an ocean with the sky underneath it. The water hangs above us, 5.5 m over the way in; below there is only air, clouds and islands that grow downwards. The sun stands in the sky below and ahead."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import look, clock, way, wkit, flight, parts, hello
folk = parts.get("folk")                                    # the happy people (folk/api.py); worlds/folk.py is only kept for the fawns
from shapes import M, mesh, grid, tube, join, curve, sphere, swarm, fbm

TOP = 5.5                                                   # height of the water's skin
PATH = [(0, 0, 0), (.45, 8, .4), (-.2, 17.5, 1.15), (.2, 26, 1.6)]
EXIT = (3, 4, 0)
SUN = (-52, 34)                                             # azimuth, height: it shines down through the water


def water_look(m, s, near=9.0, far=70.0):
    """Whatever swims goes blue with the distance through the water."""
    p = m.v("SUBTRACT", m.pos(), tuple(float(v) for v in Vector(wkit.PLACE[1]) + Vector((0, 13, TOP)))); d = m.v("LENGTH", p); k = m.step(d, near, far, 0, .93)      # by its place, not by the distance to the camera: the flower looks in from another world
    x, y, z = m.xyz(m.obj()); return m.blend(k, s, m.glow((.035, .46, .60), .9))


def ripple(m, v, t, scale=1.0):
    """The net of light under water."""
    w = m.noise(v, .35 * scale, 2, color=True); q = m.v("ADD", v, m.v("SCALE", w, scale=1.6 / scale)); q = m.v("ADD", q, m.vec(m.mul(t, .5), m.mul(t, .35), m.mul(t, .8)))
    c = m.cells(q, .55 * scale, "SMOOTH_F1"); a = m.cells(m.v("ADD", q, (3.1, 1.7, .4)), .62 * scale); return m.add(m.pow(c, 3.0), m.mul(m.pow(a, 3.2), 1.2))


def clock_value(m):
    """Film seconds as a socket (keyed by animate)."""
    n = m.nt.nodes.new("ShaderNodeValue"); n.name = "t"; CLOCKS.append(m.nt); return n.outputs[0]


CLOCKS = []


def whale(name, col, seed=0):
    """A great friendly whale, 13 m, swimming along +y, belly towards -z. One body, two long fins, tail."""
    n, k = 96, 56; s = np.linspace(0, 1, n); y = 6.6 - 13.2 * s
    w = np.interp(s, [0, .015, .05, .13, .26, .40, .58, .76, .90, 1], [.0, .32, .78, 1.28, 1.62, 1.58, 1.10, .55, .23, .12]); h = np.interp(s, [0, .015, .05, .13, .26, .40, .58, .76, .90, 1], [.0, .22, .55, 1.02, 1.42, 1.50, 1.15, .66, .34, .20])
    zc = np.interp(s, [0, .1, .3, .6, 1], [-.25, -.12, 0, .12, .34]); ker = np.array([1, 4, 6, 4, 1]) / 16
    for _ in range(3):
        w[2:-2] = np.convolve(w, ker, "valid"); h[2:-2] = np.convolve(h, ker, "valid"); zc[2:-2] = np.convolve(zc, ker, "valid")
    th = np.linspace(0, 2 * np.pi, k + 1)[:-1]; ct, st = np.cos(th), np.sin(th); A, Y = np.meshgrid(th, y); S = np.meshgrid(th, s)[1]
    bel = np.clip(-np.sin(A), 0, 1); low = 1 + .16 * bel * np.exp(-((S - .22) / .16) ** 2); X = np.outer(w, np.sign(ct) * np.abs(ct) ** .92); Z = np.outer(h, np.sign(st) * np.abs(st) ** .92) * low + zc[:, None]
    groove = np.clip(-np.sin(A) - .15, 0, 1) ** .5 * np.clip(1 - np.abs(S - .24) / .24, 0, 1) ** .5; X, Z = X * (1 - .014 * groove * (.5 + .5 * np.sin(A * 34))), Z * (1 - .014 * groove * (.5 + .5 * np.sin(A * 34)))
    mouth = np.exp(-((Z - zc[:, None] + .05 + .55 * np.clip(S - .02, 0, .2) / .2 * 1.0) / .045) ** 2) * (S < .19) * (S > .004); X = X * (1 - .07 * mouth)
    V = [np.stack([X, Y, Z], -1).reshape(-1, 3)]; F = [grid(k, n, True)]

    def fin(root, out, length, chord, sweep, thick, m=26, c=20, bumps=0.0, curl=0.0, side=1):
        u = np.linspace(0, 1, m); a = np.linspace(0, 2 * np.pi, c + 1)[:-1]; ch = chord * np.interp(u, [0, .12, .45, .8, .95, 1], [.85, 1, .92, .62, .30, .04]); lead = bumps * np.abs(np.sin(u * 26)) * (1 - u) ** .3
        P = np.asarray(root)[None] + np.asarray(out)[None] * (u * length)[:, None] + np.array([0, -sweep, 0])[None] * (u ** 1.7)[:, None] + np.array([0, 0, curl])[None] * (u ** 2)[:, None]
        yy = np.cos(a)[None] * ch[:, None] * .5 + np.clip(np.cos(a), 0, 1)[None] * lead[:, None]; zz = np.sin(a)[None] * thick * (ch[:, None] / chord) * (.6 + .4 * np.cos(a))[None]
        nrm = np.cross(np.asarray(out), [0, 1, 0]); nrm = nrm / np.linalg.norm(nrm); return (P[:, None] + yy[..., None] * np.array([0, 1, 0]) + zz[..., None] * nrm).reshape(-1, 3), grid(c, m, True)
    for sd in (-1, 1):
        o = np.array([sd * .80, -.28, -.50]); V_, F_ = fin((sd * 1.15, 2.6, -.75), o / np.linalg.norm(o), 4.1, 1.05, 1.2, .16, bumps=.07, curl=.5, side=sd); V.append(V_); F.append(F_)
        o = np.array([sd * .93, -.30, .0]); V_, F_ = fin((sd * .02, -6.25, .34), o / np.linalg.norm(o), 2.3, 1.25, .9, .10, curl=.18); V.append(V_); F.append(F_)
    V_, F_ = fin((0, -1.9, 1.42), (0, -.62, .78), .75, 1.1, .3, .12); V.append(V_); F.append(F_)
    V, F, part = join(list(zip(V, F))); r = np.random.default_rng(seed)
    m = M("worlds1_whale"); t = clock_value(m); q = m.obj(); x, yy, z = m.xyz(q); n1 = m.noise(q, .8, 6, .6); base = m.mix(m.step(m.add(z, m.mul(m.sub(n1, .5), 1.6)), -.75, -.25), (.21, .28, .32), (.014, .028, .048)); base = m.mix(m.mul(m.step(m.noise(q, 5.0, 5, .7), .58, .70), .5), base, (.5, .62, .68))
    base = m.mix(m.mul(m.step(m.cells(q, 7.0), .10, .05), m.step(m.noise(m.v("ADD", q, (5, 1, 2)), .9, 2), .55, .65)), base, (.75, .80, .78)); lines = m.f("SINE", m.mul(x, 30.0)); base = m.mix(m.mul(m.mul(m.step(lines, .1, -.7), m.step(z, -.30, -.70)), m.mul(m.step(yy, 1.2, 2.6), .75)), base, (.05, .08, .10)); light = ripple(m, m.pos(), t, .8)
    s_ = m.skin(base, .62, Normal=m.bump(m.add(m.noise(q, 6.0, 5, .6), m.mul(lines, m.mul(m.step(z, -.35, -.75, 0, .5), m.step(yy, .6, 2.6)))), .05), Coat_Weight=.0); ad = m.nt.nodes.new("ShaderNodeAddShader"); nz = m.xyz(m.n("NewGeometry", out="Normal"))[2]
    m.nt.links.new(s_, ad.inputs[0]); m.nt.links.new(m.glow(m.mix(.4, base, (.5, .95, .9)), m.mul(m.mul(light, m.step(nz, .35, -.45)), .85)), ad.inputs[1]); mat = m.out(water_look(m, ad.outputs[0], 11, 60))
    o = mesh(name, V, F, col, mat)
    for sd in (-1, 1):                                     # the eye
        V_, F_ = sphere(16, 10); e = mesh(name + "_eye", V_ * .085 + np.array([sd * 1.235, 4.55, -.42]), F_, col, wkit.surface("worlds1_eye", (.02, .015, .012), .05, Coat_Weight=1.0)[0]); e.parent = o
    sk = o.shape_key_add(name="Basis"); up = o.shape_key_add(name="up"); dn = o.shape_key_add(name="down"); yy_ = V[:, 1]; bend = np.clip((2.0 - yy_) / 9.0, 0, 1.2) ** 2; fl = (part == 1) | (part == 3)
    for kk, sg in ((up, 1), (dn, -1)):
        W = V.copy(); W[:, 2] += sg * bend * 1.5; W[fl, 2] += sg * -.55 * np.clip((np.abs(V[fl, 0]) - 1.1) / 3, 0, 1.4); kk.data.foreach_set("co", W.ravel())
    return o


def fish(name, col, c1, c2, c3, tall=.40, long=1.0):
    """A bright reef fish, unit length, swimming along +y."""
    n, k = 22, 16; s = np.linspace(0, 1, n); y = .5 - s * .82; h = tall * np.interp(s, [0, .06, .2, .42, .7, .9, 1], [.02, .34, .78, 1, .62, .20, .17]) * .5; w = h * .36 + .004; th = np.linspace(0, 2 * np.pi, k + 1)[:-1]
    V = [np.stack([np.outer(w, np.cos(th)), np.repeat(y[:, None], k, 1), np.outer(h, np.sin(th))], -1).reshape(-1, 3) * [1, long, 1]]; F = [grid(k, n, True)]

    def flat(P, Q):
        P, Q = np.asarray(P, float), np.asarray(Q, float); m = len(P); u = np.linspace(0, 1, 5); g = P[None] + (Q - P)[None] * u[:, None, None]; g[..., 0] += .008 * np.sin(u * 3)[:, None]; return g.reshape(-1, 3) * [1, long, 1], grid(m, 5)
    a = np.linspace(0, 1, 9); V_, F_ = flat(np.stack([0 * a, -.30 - .02 * np.abs(a - .5), (a - .5) * .15 * tall * 2], 1), np.stack([0 * a, -.50 - .10 * np.abs(a * 2 - 1) ** 1.4, (a - .5) * .95 * tall], 1)); V.append(V_); F.append(F_)
    yy = np.linspace(.18, -.24, 9); V_, F_ = flat(np.stack([0 * yy, yy, np.interp(-yy + .5, s * .82, h) * .95], 1), np.stack([0 * yy, yy - .10, np.interp(-yy + .5, s * .82, h) + .13 * tall * np.sin(np.linspace(.35, 2.9, 9)) * 2], 1)); V.append(V_); F.append(F_)
    yy = np.linspace(-.02, -.24, 7); V_, F_ = flat(np.stack([0 * yy, yy, -np.interp(-yy + .5, s * .82, h) * .95], 1), np.stack([0 * yy, yy - .10, -np.interp(-yy + .5, s * .82, h) - .11 * tall * np.sin(np.linspace(.5, 2.9, 7)) * 2], 1)); V.append(V_); F.append(F_)
    for sd in (-1, 1):
        b = np.linspace(0, 1, 5); V_, F_ = flat(np.stack([sd * .07 * tall * 2 + 0 * b, .16 - .05 * b, -.03 - .03 * b], 1), np.stack([sd * (.17 + .05 * np.sin(b * 3)), .06 - .10 * b, -.06 - .10 * b], 1)); V.append(V_); F.append(F_)
        V_, F_ = sphere(8, 6); V.append(V_ * .022 + [sd * (.052 * tall / .4 + .002), .335 * long, .035]); F.append(F_)
    V, F, part = join(list(zip(V, F))); ob = M(name); q = ob.attr("p", vec=True); x, yq, z = ob.xyz(q); band = ob.f("SINE", ob.add(ob.mul(yq, 17.0), ob.mul(ob.noise(q, 3, 2), 3.0))); body = ob.mix(ob.step(band, .1, .5), c1, c2); body = ob.mix(ob.step(z, -.02, -.14 * tall * 2.5), body, c3); body = ob.mix(ob.step(ob.attr("fin"), .4, .6), body, c3); body = ob.mix(ob.step(ob.attr("fin"), 1.5, 1.6), body, (.005, .005, .006))
    fin = np.where(part == 0, 0, 1).astype(float); fin[(part == 5) | (part == 7)] = 2
    mat = ob.out(water_look(ob, ob.leaf(body, body, .22, .22), 9, 55)); return mesh(name, V, F, col, mat, attrs=dict(p=V, fin=fin))


def tree(name, col, seed, leafc=((.05, .22, .02), (.16, .42, .04)), flower=None, h=6.0):
    """A broad tree, root at the origin, about h m high."""
    r = np.random.default_rng(seed); parts, ends = [], []

    def grow(p, d, L, R, dep):
        pts = [p]; q = p; dd = d
        for _ in range(4):
            dd = dd + r.normal(0, .13, 3) + [0, 0, .04]; dd /= np.linalg.norm(dd); q = q + dd * L / 4; pts.append(q)
        parts.append(tube(curve(pts, 7), np.linspace(R, R * .62, 7), 7 if dep < 2 else 5)[:2])
        if dep >= 3:
            ends.append(q); return
        if dep >= 2:
            ends.append(q)
        for k in range(r.integers(3, 5)):
            a = r.uniform(0, 6.28); s = r.uniform(.5, .95); e1 = np.cross(dd, [.3, .5, .8]); e1 /= np.linalg.norm(e1); e2 = np.cross(dd, e1); nd = dd * math.cos(s) + (e1 * math.cos(a) + e2 * math.sin(a)) * math.sin(s); grow(pts[-1] if k < 2 else pts[-2], nd, L * r.uniform(.6, .8), R * .58, dep + 1)
    grow(np.zeros(3), np.array([0, 0, 1.0]), h * .34, h * .035, 0); Vb, Fb, _ = join(parts); ends = np.array(ends); m = 26 * len(ends); c = ends[r.integers(0, len(ends), m)] + r.normal(0, .085 * h, (m, 3)) * [1, 1, .75]; a = r.normal(0, 1, (m, 3)); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(a, r.normal(0, 1, (m, 3))); b /= np.linalg.norm(b, axis=1, keepdims=True)
    s = h * .022 * r.uniform(.7, 1.4, (m, 1)); Vl = np.stack([c - a * s, c + b * s * .55, c + a * s, c - b * s * .55], 1).reshape(-1, 3); Fl = np.arange(4 * m).reshape(-1, 4); V, F, pt = join([(Vb, Fb), (Vl, Fl)])
    bark = wkit.surface(name + "_bark", (.10, .062, .038), .85)[0]; l = M(name + "_leaf"); t = l.attr("tone"); lc = l.mix(t, *leafc)
    if flower:
        lc = l.mix(l.step(t, .62, .66), lc, flower)
    tone = np.concatenate([np.zeros(len(Vb)), np.repeat(r.random(m), 4)]); return mesh(name, V, F, col, [bark, l.out(l.leaf(lc, l.mix(.4, lc, (.45, .62, .05)), .5, .5))], smooth=False, attrs=dict(tone=tone), matid=np.concatenate([np.zeros(len(Fb)), np.ones(m)]))


def island(name, col, seed, size=20.0):
    """A lump of land that hangs: rock above, garden below. Built the right way up (garden on top, +z) and turned over when placed."""
    n, k = 150, 230; r = np.random.default_rng(seed); u = np.linspace(0, 1, n); th = np.linspace(0, 2 * np.pi, k + 1)[:-1]; prof = np.interp(u, [0, .12, .3, .42, .47, .55, .7, .85, 1], [0, .45, .85, 1, 1.02, .92, .62, .30, .02]); hh = np.interp(u, [0, .12, .3, .42, .47, .55, .7, .85, 1], [.16, .15, .10, .03, -.03, -.20, -.55, -.95, -1.5])
    X = prof[:, None] * np.cos(th); Y = prof[:, None] * np.sin(th); Z = np.repeat(hh[:, None], k, 1); P = np.stack([X, Y, Z], -1).reshape(-1, 3); nn = fbm(P * 2.1 + seed * 7, 5, seed); big = fbm(P * [1.1, 1.1, .5] + seed * 3, 3, seed + 9); rock = np.repeat(np.clip((u - .40) / .1, 0, 1), k); flute = fbm(np.stack([np.tile(np.cos(th), n) * 5.5, np.tile(np.sin(th), n) * 5.5, np.repeat(hh, k) * .9 + seed], 1), 5, seed + 4, .6, ridge=True); step_ = np.abs(((np.repeat(hh, k) * 7 + .6 * nn) % 1.0) - .5) * 2
    crag = fbm(P * [2.6, 2.6, 1.7] + .35 * nn[:, None] + seed * 5, 6, seed + 21, .58, ridge=True); lay = (np.repeat(hh, k) * 8.5 + .9 * nn + 1.6 * big) % 1.0; ledge = np.clip(lay / .82, 0, 1) ** 1.6 * np.clip((1 - lay) / .18, 0, 1)      # broken crags, and layers that stick out like shelves
    down = np.clip((u - .45) / .55, 0, 1); down = np.repeat(down * (1 - down) * 4, k); spire = fbm(np.stack([P[:, 0] * 1.9, P[:, 1] * 1.9, 0 * P[:, 0] + seed], 1), 3, seed + 31)
    P[:, :2] *= (1 + .38 * big + .16 * nn * rock + .12 * flute * rock + .26 * crag * rock + .085 * ledge * rock * (.5 + nn))[:, None]; P[:, 2] += .07 * nn * (1 - rock) + .10 * nn * rock + .10 * big * (1 - rock) + .62 * spire * down; lean = np.repeat(np.clip((u - .45) / .55, 0, 1) ** 1.5, k); P[:, 0] += lean * r.uniform(-.30, .30); P[:, 1] += lean * r.uniform(-.30, .30); P *= size
    m = M(name); q = m.obj(); nz = m.xyz(m.n("NewGeometry", out="Normal"))[2]; g = m.attr("green"); nq = m.noise(q, .35, 6, .6); rk = m.ramp(m.noise(m.v("MULTIPLY", q, (.10, .10, .75)), 1.0, 7, .65), [(.25, (.20, .13, .09)), (.42, (.55, .36, .22)), (.55, (.74, .60, .44)), (.68, (.42, .27, .18)), (.85, (.82, .72, .56))]); rk = m.mix(m.mul(m.step(m.noise(q, .5, 7, .7), .52, .64), .8), rk, (.16, .30, .05)); gr = m.mix(nq, (.07, .24, .025), (.34, .55, .06)); c = m.mix(m.step(m.add(g, m.mul(m.sub(nq, .5), 1.5)), .40, .62), rk, gr)
    o = mesh(name, P, grid(k, n, True)[:, ::-1], col, m.out(m.skin(c, .85, Normal=m.bump(m.add(m.noise(q, 1.4, 8, .68), m.mul(m.step(m.cells(m.v("ADD", m.v("MULTIPLY", q, (1, 1, 2.6)), m.v("SCALE", m.noise(q, .8, 5, color=True), scale=1.6)), .42), .5, .05), -.0)), .95))), attrs=dict(green=1 - rock)); top = P[: int(n * .42) * k]; rim = P[int(n * .44) * k: int(n * .50) * k]; return o, top[r.integers(6 * k, len(top), 400)], rim[r.integers(0, len(rim), 260)]


def cloud_mat(name, tint=(1, .97, .94), fine=.055):
    m = M(name); nz = m.attr("h"); w = m.n("LayerWeight", .35, out="Facing"); q = m.obj(); d = m.noise(q, fine, 7, .66); a = m.mul(m.step(nz, .18, .42), m.step(m.add(w, m.mul(m.sub(d, .5), 1.5)), .95, .35))
    s = m.blend(.45, m.n("BsdfDiffuse", tint, 1.0, Normal=m.bump(d, .16 / fine, .8)), m.n("BsdfTranslucent", tint)); ad = m.nt.nodes.new("ShaderNodeAddShader"); m.nt.links.new(s, ad.inputs[0]); m.nt.links.new(m.glow((.80, .90, 1.0), .16), ad.inputs[1]); s = ad.outputs[0]; return m.out(m.blend(a, m.n("BsdfTransparent"), s))


def puff_mat(name):
    """A heap of cloud: seven skins, each thinner and more torn than the one inside it, so that the edge is wisps and not a wall."""
    m = M(name); q = m.obj(); sh = m.attr("h"); w = m.n("LayerWeight", .5, out="Facing"); d = m.noise(m.v("ADD", q, m.v("SCALE", m.noise(q, 2.0, 3, color=True), scale=.35)), 2.7, 9, .68); a = m.step(m.sub(m.sub(d, m.mul(sh, .62)), m.mul(m.pow(w, 2.5), .45)), .02, .20); a = m.mul(a, m.sub(1.0, m.mul(sh, .35))); z = m.xyz(q)[2]
    s = m.blend(.5, m.n("BsdfDiffuse", (1, .985, .96), 1.0, Normal=m.bump(d, .10, .5)), m.n("BsdfTranslucent", (1, .97, .94))); ad = m.nt.nodes.new("ShaderNodeAddShader"); m.nt.links.new(s, ad.inputs[0]); m.nt.links.new(m.glow(m.mix(m.step(z, -.3, .6), (.46, .58, .86), (1, .97, .92)), .22), ad.inputs[1]); return m.out(m.blend(a, m.n("BsdfTransparent"), ad.outputs[0]))


def shell_gate(col, at, exit_pose, gates):
    """A great scallop of mother-of-pearl with its hinge at the back. It opens like a smile; the skin of light in its mouth is the next world."""
    objs = []; n, k = 60, 141; BACK = 2.5; u = np.linspace(0, 1, n); a = np.linspace(-1, 1, k); U, A = np.meshgrid(u, a, indexing="ij"); ang = A * 1.45; rib = np.abs(np.sin(ang * 11)); R = 4.1 * U * (1 + .045 * rib * U + .015 * np.sin(A * 9)) * (1 - .10 * np.abs(A) ** 3)
    dome = .95 * np.sin(np.pi * U ** .75 * .92) * (1 - .55 * np.abs(A) ** 2.2) + .10 * rib * U ** .8 + .02 * np.sin(U * 40) * U; half = n * k
    P = np.stack([R * np.sin(ang), -R * np.cos(ang), dome], -1).reshape(-1, 3); P2 = P - np.array([0, 0, .10]) * (1 - .3 * U.reshape(-1, 1)); g = grid(k, n); e = np.arange(k) + (n - 1) * k; V = np.concatenate([P, P2]); F = np.concatenate([g, g[:, ::-1] + half, np.stack([e[:-1], e[1:], e[1:] + half, e[:-1] + half], 1)])
    m = M("worlds1_pearl"); q = m.obj(); lw = m.n("LayerWeight", .5, out="Facing"); film = m.add(m.mul(lw, 1.3), m.add(m.mul(m.noise(q, .8, 4), 1.5), m.mul(m.attr("grow"), .8))); irid = m.ramp(m.f("FRACT", film), [(0, (.98, .72, .74)), (.25, (.98, .90, .74)), (.5, (.62, .93, .82)), (.75, (.66, .74, .98)), (1, (.98, .72, .74))]); inner = m.skin(m.mix(.5, (.95, .90, .86), irid), .16, Metallic=.35, Coat_Weight=.8, Coat_Roughness=.06, Normal=m.bump(m.noise(q, 3, 3), .02))
    outc = m.mix(m.step(m.f("SINE", m.add(m.mul(m.attr("grow"), 52.0), m.mul(m.noise(q, 1.2, 3), 5.0))), -.3, .9), (.86, .36, .26), (.98, .80, .62)); outer = m.skin(m.mix(m.mul(m.step(m.noise(q, 2.2, 7, .7), .5, .72), .7), outc, (.42, .46, .30)), .62, Normal=m.bump(m.noise(q, 6, 7, .72), .07)); mat = m.out(m.blend(m.attr("inside"), outer, inner))
    piv = bpy.data.objects.new("worlds1_gate", None); col.objects.link(piv); piv.matrix_world = exit_pose; hin = []
    for sd in (1, -1):
        W, Q = V.copy(), F
        if sd < 0:
            W[:, 2] *= -1; Q = F[:, ::-1]
        o = mesh(f"worlds1_shell{sd}", W, Q, col, mat, attrs=dict(grow=np.concatenate([U.ravel()] * 2), inside=np.concatenate([np.zeros(half), np.ones(half)]))); h = bpy.data.objects.new(f"worlds1_hinge{sd}", None); col.objects.link(h); h.parent = piv; h.location = (0, BACK, 0); o.parent = h; hin.append((h, sd))
    kk, nr = 96, 18; rr = np.linspace(0, 1, nr); th = np.linspace(0, 2 * np.pi, kk + 1)[:-1]; G = np.stack([np.outer(rr, np.sin(th)) * 2.75, .45 * np.outer(rr ** 2, np.sin(th) ** 2), np.outer(rr, np.cos(th))], -1).reshape(-1, 3)
    w = M("worlds1_window"); r_ = w.attr("r"); wav = w.noise(w.obj(), 2.2, 3); film = w.skin(w.ramp(w.f("FRACT", w.add(w.mul(r_, 2.2), wav)), [(0, (1, .7, .72)), (.33, (1, .93, .72)), (.66, (.6, .95, .85)), (1, (1, .7, .72))]), .1, Metallic=.6, Coat_Weight=1.0); f = w.step(w.add(r_, w.mul(w.sub(wav, .5), .16)), .98, .86)
    win = mesh("worlds1_window", G, grid(kk, nr, True), col, w.out(w.blend(f, film, w.blend(w.mul(.03, w.attr("film", "OBJECT")), wkit.portal(w.nt), w.n("BsdfGlossy", (1, 1, 1), .05)))), attrs=dict(r=np.repeat(rr, kk))); win.parent = piv; win["film"] = 1.0; gates.append(win)
    return dict(piv=piv, hinges=hin, window=win, back=BACK)


def greeters(col):
    """A little boat hanging from a living balloon, a great jellyfish; a woman and a child who have been waiting for us."""
    import world2
    r = np.random.default_rng(8); root = bpy.data.objects.new("worlds1_balloon", None); col.objects.link(root); b = world2.boat("worlds1_boat", col, 9, ((1, .62, .16), (.98, .93, .80))); me = b.data
    keep = [p.index for p in me.polygons if p.material_index != 2]                     # no sail: it hangs from the balloon
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 2 or (f.material_index == 1 and max(abs(v.co.x) for v in f.verts) < .07 and abs(f.calc_center_median().y) < 1.7)], context="FACES"); bm.to_mesh(me); bm.free(); b.parent = root; b.scale = (1.15, .95, 1.1)
    n, k = 46, 120; u = np.linspace(0, 1, n); th = np.linspace(0, 2 * np.pi, k + 1)[:-1]; rr = 1.55 * np.sin(np.pi * .60 * u) / math.sin(np.pi * .5) * (1 - .10 * np.clip(u - .85, 0, 1) / .15); zz = 1.25 * np.cos(np.pi * .60 * u); rib = 1 + .035 * np.abs(np.sin(8 * th)) * u[:, None] + .05 * np.sin(16 * th) * np.clip(u[:, None] - .85, 0, 1) / .15
    V = np.stack([rr[:, None] * np.cos(th) * rib, rr[:, None] * np.sin(th) * rib, zz[:, None] + .07 * np.sin(24 * th) * np.clip(u[:, None] - .85, 0, 1) / .15], -1).reshape(-1, 3); m = M("worlds1_jelly"); q = m.obj(); x, y, z = m.xyz(q); an = m.f("ARCTAN2", y, x); st = m.step(m.f("SINE", m.mul(an, 16.0)), .2, .9); w = m.n("LayerWeight", .4, out="Facing"); cc = m.mix(st, m.mix(m.step(z, -.2, 1.1), (1, .42, .30), (1, .78, .36)), (.98, .22, .42)); body = m.leaf(cc, cc, .15, .7); jm = m.out(m.blend(m.add(.42, m.mul(w, .5)), m.n("BsdfTransparent", (1, .90, .84)), body)); bell = mesh("worlds1_bell", V, grid(k, n, True), col, jm); bell.parent = root; bell.location = (0, 0, 3.9)
    parts = []
    for i in range(22):                                     # its arms, trailing down round the ropes
        a = i * 2 * np.pi / 22; L = r.uniform(1.0, 2.3) * (.42 if math.sin(a) > .55 else 1); t = np.linspace(0, 1, 16); P = np.stack([(1.45 - .25 * t) * math.cos(a) + .09 * np.sin(6 * t + i), (1.45 - .25 * t) * math.sin(a) + .09 * np.cos(5 * t + i), 3.45 - L * t], 1); parts.append(tube(P, .028 * (1 - .8 * t) + .004, 5)[:2])
    Va, Fa, _ = join(parts); o = mesh("worlds1_arms", Va, Fa, col, jm); o.parent = root; parts = [tube(np.array([[sx * .62, sy, .62], [sx * .8, sy * 1.0, 2.2], [sx * 1.0, sy * .9, 3.75]]), .014, 6)[:2] for sx in (-1, 1) for sy in (-1.0, 1.0)]; Va, Fa, _ = join(parts); o = mesh("worlds1_ropes", Va, Fa, col, wkit.surface("worlds1_rope", (.45, .32, .18), .8)[0]); o.parent = root
    P = []
    for i, (p, yaw, kind, size, tone, cloth, sk, ph) in enumerate((((.06, -.42, .42), 6, "jump", 1.0, (.30, .155, .085), ((1, .80, .16), (.98, .36, .22)), .7, 0), ((-.14, .62, .42), -8, "jump", .70, (.42, .24, .15), ((.98, .95, .88), (.95, .20, .30)), .2, .35))):
        f = folk.person(f"worlds1_p{i}", col, 10 + i, tone, cloth=cloth, kind=kind, size=size, skirt=sk, curly=(1.4, .7)[i]); f.parent = root; f.location = p; f.rotation_euler = (0, 0, math.radians(yaw)); P.append((f, ph))
    wkit.reflector("worlds1_face", col, (-1.3, 6.2, 3.3), (0, 0, 1.75), 3.4, 27).parent = root      # light from the clouds on their faces: the sun stands behind them
    root.location = (-2.75, 19.2, -.55); root.rotation_euler = (0, 0, math.radians(200)); return dict(root=root, people=P)


def build(q="final"):
    CLOCKS.clear(); c = wkit.collection("worlds1"); r = np.random.default_rng(1); H = dict(col=c, path=PATH, exit=EXIT, gates=[])
    # ---- the sky below and the deep water above
    o, m, nt, colr, em = wkit.sky(1, c, [(-1, (.055, .22, .62)), (-.55, (.12, .38, .80)), (-.15, (.42, .70, .95)), (-.015, (.92, .96, 1.0)), (.02, (.30, .82, .86)), (.22, (.03, .50, .66)), (.7, (.012, .28, .52)), (1, (.01, .18, .40))], 1.0)
    wkit.sun(1, c, SUN[0], SUN[1], 6.5, (1, .94, .82), .8)
    mm = [nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix")]; a_, b_ = map(math.radians, SUN); mm[0].operation = "DOT_PRODUCT"; mm[0].inputs[1].default_value = (math.sin(a_) * math.cos(b_), math.cos(a_) * math.cos(b_), math.sin(b_)); nt.links.new(nt.nodes["dir"].outputs[0], mm[0].inputs[0])      # the bright place in the water where the sun stands
    mm[1].interpolation_type = "SMOOTHERSTEP"; mm[1].inputs[1].default_value, mm[1].inputs[2].default_value = .935, 1.0; nt.links.new(mm[0].outputs["Value"], mm[1].inputs[0]); mm[2].data_type = "RGBA"; nt.links.new(mm[1].outputs[0], mm[2].inputs[0]); nt.links.new(colr, mm[2].inputs[6]); mm[2].inputs[7].default_value = (2.1, 2.5, 2.2, 1); nt.links.new(mm[2].outputs[2], em.inputs[0])
    # the water's skin
    n = 420; g = np.linspace(-1, 1, n); s = np.sign(g) * np.abs(g) ** 1.9 * 380; X, Y = np.meshgrid(s, s + 0); X = X.ravel(); Y = Y.ravel() + 13; keep = np.hypot(X, Y - 0) < 408; near = np.exp(-(np.hypot(X, Y - 13) / 130) ** 2)
    def waves(t):
        z = 0
        for k, (L, a, A) in enumerate(((23, .3, .34), (13.5, 1.2, .22), (8.1, -.5, .15), (4.7, 2.1, .085), (2.9, .9, .05), (1.8, -1.4, .028))):
            w = 2 * math.pi / L; om = math.sqrt(9.8 * w) * .8; ph = w * (X * math.sin(a) + Y * math.cos(a)) + om * t + k * 1.7; z = z + A * (np.sin(ph) + .28 * np.sin(2 * ph + .6)) * (near if L < 9 else 1)
        return z
    F = grid(n, n); F = F[keep[F].all(1)]; wm = M("worlds1_water"); q_ = wm.pos(); t = clock_value(wm); lp = wm.path("Is Shadow Ray"); h = wm.add(wm.mul(wm.noise(wm.v("ADD", q_, wm.vec(wm.mul(t, .6), wm.mul(t, .4), wm.mul(t, .5))), 1.1, 4, .55), 1.0), wm.mul(wm.noise(wm.v("ADD", q_, wm.vec(wm.mul(t, -.9), wm.mul(t, .7), 0.0)), 3.6, 3), .28))
    glass = wm.n("BsdfGlass", (.93, 1, 1), .0, 1.33, Normal=wm.bump(h, .055)); mat = wm.out(wm.blend(wm.f("MAXIMUM", lp, wm.path("Is Diffuse Ray")), glass, wm.n("BsdfTransparent", (.86, .97, .97))))
    w = mesh("worlds1_water", np.stack([X, Y, waves(0) + TOP], 1), F[:, ::-1], c, mat); w.shape_key_add(name="Basis"); H["waves"] = []
    for i, tt in enumerate(np.arange(41.0, 46.6, .25)):                                    # the swell itself, worked out every quarter second
        k = w.shape_key_add(name=f"w{i}"); k.data.foreach_set("co", np.stack([X, Y, waves(tt) + TOP], 1).ravel()); H["waves"].append(tt)
    H["water"] = w
    # ---- life in the water
    H["whales"] = []
    for i, (p, yaw, pit, rol, sc, sp) in enumerate((((5.6, 21, TOP + .95), -16, -5, 12, 1.0, 3.2), ((-9.5, 26, TOP + 5.6), 28, -4, -10, .82, 2.8), ((15, 44, TOP + 8), -20, 5, 8, 1.15, 2.5), ((-24, 62, TOP + 12), 60, 0, 0, 1.0, 2.4), ((-3.0, 14.5, TOP + 2.2), 18, -6, -6, .36, 3.0))):
        if i == 0:
            a = whale("worlds1_whale0", c); a0 = a
        else:
            a = a0.copy(); a.data = a0.data; c.objects.link(a)
            for ch in list(a0.children):
                e = ch.copy(); e.parent = a; c.objects.link(e)
        H["whales"].append((a, p, yaw, pit, rol, sc, sp))
    kinds = [fish("worlds1_f0", c, (1, .30, .01), (1, .78, .10), (1, .95, .75), .40), fish("worlds1_f1", c, (.98, .82, .03), (.95, .92, .55), (.03, .10, .55), .62, .9), fish("worlds1_f2", c, (.02, .16, .80), (.03, .55, .95), (1, .75, .05), .46), fish("worlds1_f3", c, (.95, .06, .22), (1, .45, .50), (1, .85, .75), .36), fish("worlds1_f4", c, (.05, .75, .62), (.65, .95, .35), (.95, .35, .65), .5)]
    P, Yw, Ve, Wh = [], [], [], []
    for (cx, cy, cz, sx, sy, sz, cnt, k, yaw, sp) in ((-3.6, 9, 1.5, 2.6, 4, .8, 260, 0, 24, 2.0), (3.4, 12, 1.2, 2.2, 5, .7, 230, 1, -14, 2.2), (-6, 21, 1.8, 3, 5, 1.0, 260, 2, 40, 2.4), (6.5, 27, 2.2, 3.5, 5, 1.2, 260, 3, -40, 2.0), (.5, 22, 1.4, 3, 5, .6, 200, 4, 5, 2.6), (-13, 34, 3, 6, 8, 2, 320, 0, 60, 2), (14, 36, 3, 6, 8, 2, 320, 2, -50, 2), (0, 46, 4, 9, 9, 2, 420, 1, 80, 2), (-20, 12, 3, 6, 9, 2, 300, 3, 20, 2), (18, 8, 3, 5, 9, 2, 300, 4, 0, 2)):
        d = r.normal(0, 1, (cnt, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d *= r.uniform(.25, 1, (cnt, 1)) ** .5; p = np.array([cx, cy, TOP + cz]) + d * [sx, sy, sz]; p[:, 2] = np.maximum(p[:, 2], TOP + .75); y_ = np.radians(yaw) + d[:, 0] * .5 + r.normal(0, .10, cnt); P.append(p); Yw.append(-y_); Ve.append(np.stack([np.sin(y_), np.cos(y_), 0 * y_], 1) * sp); Wh.append(np.where(r.random(cnt) < .93, k, r.integers(0, 5, cnt)))
    P, Yw, Ve, Wh = map(np.concatenate, (P, Yw, Ve, Wh)); swarm("worlds1_fish", c, kinds, P, yaw=Yw, scale=r.uniform(.28, .62, len(P)), vel=Ve, sway=np.stack([.05 + 0 * Yw, 0 * Yw, .03 + 0 * Yw], 1), sway_hz=r.uniform(1.6, 2.6, len(P)), sway_rot=.22, which=Wh, t0=44.6, seed=2)
    # shafts of light in the water come from the ripples on the whales; the air below has clouds and islands
    n = 330; g = np.linspace(-1, 1, n); s = np.sign(g) * np.abs(g) ** 1.35 * 400; X2, Y2 = np.meshgrid(s, s); X2, Y2 = X2.ravel(), Y2.ravel() + 0; keep = np.hypot(X2, Y2) < 395; big = fbm(np.stack([X2 / 95, Y2 / 95, 0 * X2], 1), 2, 40); h = fbm(np.stack([X2 / 42, Y2 / 42, 0 * X2 + .3], 1), 6, 41, .52, billow=True); hh = np.clip(.42 - h * 1.1 + big * .75, 0, 1.4); F = grid(n, n); F = F[keep[F].all(1) & (hh[F].max(1) > .12)]
    cm = cloud_mat("worlds1_cloud"); mesh("worlds1_deck", np.stack([X2, Y2, -74 + 30 * hh ** .9], 1), F, c, cm, attrs=dict(h=hh))
    puffs = []; cp = puff_mat("worlds1_puff")
    for i in range(5):                                     # single heaps of cloud
        V_, F_ = sphere(84, 54); rr_ = np.random.default_rng(i + 60); L = [(np.array([rr_.normal(0, .55), rr_.normal(0, .35), rr_.normal(.1, .14)]), rr_.uniform(.35, .7)) for _ in range(9)]; f = np.max([1.0 / (1e-3 + np.linalg.norm(np.cross(V_, b), axis=1) * 0 + 1) * (V_ @ b + np.sqrt(np.maximum((V_ @ b) ** 2 - b @ b + s_ * s_, 0))) for b, s_ in L], 0); f = np.maximum(f, .3); W = V_ * f[:, None]; W[:, 2] = np.where(W[:, 2] < -.22, -.22 + (W[:, 2] + .22) * .2, W[:, 2]); W += V_ * (.24 * fbm(W * 2.4 + i * 9, 6, i, .58, billow=True))[:, None]; N_ = V_ * .7 + W / np.linalg.norm(W, axis=1, keepdims=True) * .3; SH = 7; puffs.append(mesh(f"worlds1_puff{i}", np.concatenate([W + N_ * .20 * (j / SH) for j in range(SH)]), np.concatenate([F_ + j * len(W) for j in range(SH)]), c, cp, attrs=dict(h=np.repeat(np.arange(SH) / SH, len(W)))))
    P = np.array([(-34, 60, -13), (42, 80, -18), (-75, 120, -10), (90, 150, -6), (10, 130, -26), (-20, 32, -24), (30, 34, -30), (-120, 200, 0), (150, 220, 2), (20, 230, -8), (-60, 20, -30), (65, 10, -28)], float); PS = np.array([11, 15, 22, 28, 20, 9, 10, 40, 46, 40, 14, 16.0]); P = P * [1.25, 1.35, 1.1]; P[:, 2] = np.minimum(P[:, 2], TOP - 2 - 1.08 * PS); swarm("worlds1_puffs", c, puffs, P, yaw=r.uniform(0, 6, len(P)), scale=PS,      # (none may reach into the water above: it would be cut off flat)
         vel=(.5, .1, 0), t0=44, seed=3)
    # ---- islands hanging down
    trees = [tree(f"worlds1_tree{i}", c, i, h=6, flower=f) for i, f in enumerate((None, (1, .35, .45), (1, .72, .12), None))]; TP, TS, VP, VS = [], [], [], []
    for i, (p, size, yaw) in enumerate((((13, 33, -3.0), 5.5, 0), ((-24, 52, -8), 12, 2), ((38, 84, -12), 20, 1), ((-70, 120, -14), 30, 4), ((-7.5, 15, -9.5), 3.6, 3), ((95, 170, -20), 42, 5))):
        o, top, rim = island(f"worlds1_isle{i}", c, i, size); R = np.array((Matrix.Rotation(math.pi, 3, "X") @ Matrix.Rotation(yaw, 3, "Z"))); o.location = p; o.rotation_euler = Matrix(R.tolist()).to_euler(); m_ = int(24 + size * 2.2); TP.append(top[:m_] @ R.T + p); VP.append(rim[: int(60 + size * 3)] @ R.T + p); VS.append(np.full(len(VP[-1]), .35 + size / 26) * r.uniform(.5, 1.3, len(VP[-1]))); TS.append(np.full(m_, 1.0 * size / 30 + .22) * r.uniform(.6, 1.2, m_))
    TP, TS = np.concatenate(TP), np.concatenate(TS); swarm("worlds1_trees", c, trees, TP, roll=np.full(len(TP), math.pi), yaw=r.uniform(0, 6, len(TP)), scale=TS, seed=4)
    vm = M("worlds1_vine"); tn = vm.attr("tone"); vc = vm.mix(vm.step(tn, .80, .84), vm.mix(tn, (.05, .20, .02), (.25, .48, .05)), (1, .42, .62)); vmat = vm.out(vm.leaf(vc, None, .5, .5)); vines = []
    for i in range(3):
        rr_ = np.random.default_rng(80 + i); L_ = 1.0; mm_ = 190; t_ = rr_.random(mm_) ** .8; cx = .05 * np.sin(t_ * 5 + i); cc = np.stack([cx + rr_.normal(0, .045, mm_) * (1.2 - t_), rr_.normal(0, .045, mm_) * (1.2 - t_), -t_ * L_ * 2.4], 1); a_ = rr_.normal(0, 1, (mm_, 3)); a_ /= np.linalg.norm(a_, axis=1, keepdims=True); b_ = np.cross(a_, rr_.normal(0, 1, (mm_, 3))); b_ /= np.linalg.norm(b_, axis=1, keepdims=True); s_ = rr_.uniform(.03, .06, (mm_, 1)); vines.append(mesh(f"worlds1_vine{i}", np.stack([cc - a_ * s_, cc + b_ * s_ * .6, cc + a_ * s_, cc - b_ * s_ * .6], 1).reshape(-1, 3), np.arange(4 * mm_).reshape(-1, 4), c, vmat, smooth=False, attrs=dict(tone=np.repeat(rr_.random(mm_), 4))))
    VP, VS = np.concatenate(VP), np.concatenate(VS); swarm("worlds1_vines", c, vines, VP, yaw=r.uniform(0, 6, len(VP)), scale=VS, seed=6)
    H["folk"] = greeters(c)
    H["shell"] = shell_gate(c, PATH[-1], wkit.pose(PATH[-1], *EXIT), H["gates"])
    H["clocks"] = list(CLOCKS)
    P_ = wkit.pose; H["views"] = [P_((-1.6, 11.5, .4), -8, 6), P_((0, 6, 1), 25, 12), P_((-2, 4, 1), -35, 10), P_((3, 10, -2), 10, 2), P_((-4, 0, 2), 14, 16), P_((2, -6, 1.5), 0, 5), P_((8, 14, 0), -30, 8), P_((-6, 20, 2), 40, 6), P_((0, 12, 2.5), 0, 20), P_((5, 0, -4), 20, -6)]
    return H


def animate(H, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); T = fr / 60
    for nt in H["clocks"]:
        wkit.keys(nt, 'nodes["t"].outputs[0].default_value', fr, T)
    E = way.ENTER[2] / 60; win = H["shell"]["window"]
    if win: wkit.keys(win, '["film"]', fr, np.array([1 - clock.smoother(E - 1.1, E - .12, t) for t in T]))      # the shine on its window dies away as we come near: at the gate it was a pale veil that went in one picture
    tt = np.array(H["waves"]); 
    for i in range(len(tt)):
        w = np.interp(T, tt, np.eye(len(tt))[i])
        if w.max() > 0 or True:
            wkit.keys(H["water"].data.shape_keys, f'key_blocks["w{i}"].value', fr, w)
    ph = 2 * math.pi * T / 4.2; b = np.sin(ph); sk = H["whales"][0][0].data.shape_keys; wkit.keys(sk, 'key_blocks["up"].value', fr, np.clip(b, 0, 1)); wkit.keys(sk, 'key_blocks["down"].value', fr, np.clip(-b, 0, 1))
    for (o, p, yaw, pit, rol, sc, sp) in H["whales"]:
        d = wkit.pose((0, 0, 0), yaw, pit, rol); f = d.to_3x3() @ Vector((0, 1, 0)); L = np.array([Vector(p) + f * sp * (t - 44.6) + Vector((0, 0, .14 * math.sin(2 * math.pi * t / 4.2 + 1.2))) for t in T]); wkit.keys(o, "location", fr, L); o.rotation_euler = d.to_euler(); o.scale = (sc,) * 3
    g = H["folk"]; wkit.keys(g["root"], "location", fr, np.array([[-2.75 + .10 * math.sin(1.1 * t), 19.2 + .25 * (t - 44.6), -.55 + .09 * math.sin(2.3 * t)] for t in T]))
    def turn(t):                                            # the boat turns with us, so that they keep looking at us
        c = flight.along(PATH, EXIT, min(.68, max(0, way.gone(1, t * 60) / way.length(1)))); return math.radians(200 + .75 * (((math.degrees(math.atan2(-(c[0][3] + 2.75), c[1][3] - 19.2)) % 360) + 6) - 200))
    wkit.keys(g["root"], "rotation_euler", fr, np.array([[0, 0, turn(t)] for t in T]))
    for o, ph in g["people"]:
        hello.dance(o, fr, ph + T / hello.P, folk)
    s = H["shell"]; op = np.array([clock.smoother(way.ENTER[1] / 60 + .05, way.ENTER[2] / 60 - .40, t) for t in T])
    A = np.radians(2 + 37 * op)
    for h, sd in s["hinges"]:
        wkit.keys(h, "rotation_euler", fr, np.stack([-sd * A, 0 * A, 0 * A], 1))
    wkit.keys(s["window"], "scale", fr, np.stack([1 + 0 * A, 1 + 0 * A, (s["back"] * np.tan(A) + .18 * op) * .98 + .01], 1))
