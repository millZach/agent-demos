"""Things in the reef: kelp, jars on the coral shelves, the three dolls on their threads, sea star, anemone. things.put(sc, t, q)"""
import math

import bpy
import numpy as np

from common import move
from reef import place as pl
from reef import water
from reef.bl import CACHE, N, data, join, material, mesh, ss, tube
from reef.ground import leaf, sponge_material


# ------------------------------------------------------------------------------------------------ kelp
def swell(t, x, y, z):
    """how far the water has carried a plant at this height: slow to and fro, more higher up"""
    h = np.maximum(z - pl.SAND, 0)
    a = .055 * h**1.25
    return np.stack([a * (1.5 + np.sin(2*np.pi*t/5.2 + x*.55 + y*.3 - h*.35)), a * .45 * np.sin(2*np.pi*t/5.2 + x*.4 + 1.1 - h*.3), -.02 * h], -1)


class Kelp:
    """stems with long ruffled blades, each with a small float at its foot. Everything that is thrown with dice is drawn once; points(t) moves it"""
    NL, NW, REF = 34, 7, 16.7

    def __init__(self, places, seed=1):
        rng = np.random.default_rng(seed)
        self.stem, self.feet = [], []                                  # per stem: x, y, heights, phases
        ring, floats, B = [], [], []
        for (x, y, top, dens) in places:
            n = int((top - pl.SAND) / .02)
            z = np.linspace(pl.SAND - .02, top, n)
            r1, r2 = rng.uniform(0, 6, 2)
            k = np.maximum(z - pl.SAND, 0)
            rest = np.stack([x + .06*np.sin(z*2.1 + r1)*k**.5, y + .06*np.cos(z*1.7 + r2)*k**.5, z], 1)
            c = rest + swell(self.REF, x, y, z)
            V, F = tube(c, .0058*(1 - .5*np.linspace(0, 1, n)), 7)
            own = np.r_[np.repeat(np.arange(n), 7), 0, n - 1]
            ring.append((V - c[own], F, np.array([.2, .5, .1]), len(self.stem), own))
            self.stem.append((x, y, rest)); self.feet.append((r1, r2))
            s, side = rng.uniform(.10, .3), rng.uniform(0, 6)
            while s < (top - pl.SAND):
                i = min(int(s / .02), n - 2)
                side += 2.4 + rng.normal(0, .3)
                d = np.array([math.cos(side) + .75, math.sin(side)*.8 + .15, rng.uniform(.15, .8)]); d /= np.linalg.norm(d)
                L = rng.uniform(.30, .60) * (1 - .35 * s / (top - pl.SAND + .3))
                W = L * rng.uniform(.085, .135)
                u = np.linspace(0, 1, 9)
                V, F = tube(d*np.outer(u, [1, 1, 1])*.046, .0016 + .0072*np.sin(np.pi*np.clip(u*1.12 - .1, 0, 1))**.8, 8)
                floats.append((V, F, np.array([rng.random(), .8, .1]), len(self.stem) - 1, np.full(len(V), i)))
                droop = np.array([.50, .10, -1.25 + .75*rng.random()])
                ph = rng.uniform(0, 6)
                tw = rng.normal(0, 1)
                B.append((len(self.stem) - 1, i, *d, L, W, *droop, ph, tw, rng.random()))
                s += rng.uniform(.030, .068) / dens
        self.off = np.cumsum([0] + [len(q[2]) for q in self.stem])
        it = ring + floats
        self.stems = join([q[:3] for q in it])
        self.at = np.concatenate([self.off[q[3]] + q[4] for q in it])  # the place on a stem every point of stems and floats belongs to
        B = np.array(B); self.B = B
        self.root = self.off[B[:, 0].astype(int)] + B[:, 1].astype(int)
        nb, nl, nw = len(B), self.NL, self.NW
        I, K = np.meshgrid(np.arange(nl - 1), np.arange(nw - 1), indexing="ij")
        f = np.stack([I*nw + K, (I + 1)*nw + K, (I + 1)*nw + K + 1, I*nw + K + 1], -1).reshape(-1, 4)
        self.F = (f[None] + (np.arange(nb)*nl*nw)[:, None, None]).reshape(-1, 4)
        q, v = np.linspace(0, 1, nl), np.abs(np.linspace(-1, 1, nw))
        self.T = np.stack([np.repeat(B[:, 12], nl*nw), np.tile(v, nb*nl), np.tile(np.repeat(q, nw), nb)], 1)

    def lines(self, t):
        return np.concatenate([r + swell(t, x, y, r[:, 2]) for x, y, r in self.stem])

    def stem_points(self, t):
        return self.stems[0] + self.lines(t)[self.at]

    def blade_points(self, t):
        from reef import fast
        B = self.B
        out = np.empty((len(B)*self.NL*self.NW, 3), np.float32)
        fast.blades(self.lines(t)[self.root], B[:, 2:5].copy(), B[:, 5].copy(), B[:, 6].copy(), B[:, 7:10].copy(), B[:, 10].copy(), B[:, 11].copy(), float(t), self.NL, self.NW, out)
        return out


def holdfasts(feet):
    """every plant holds on to the ground with a bundle of finger-like roots that fork and dig into the sand"""
    d = data("sand"); Z = d["V"][:, 2].reshape(1230, 1400)
    rng = np.random.default_rng(31)
    it = []
    for (x, y, top, dens), (r1, r2) in zip(KELP, feet):
        if abs(x) > 3.3 or not -2.5 < y < 5.1:
            continue
        ground = lambda X, Y: float(Z[int(np.clip((X + 3.4)/6.8*1229, 0, 1229)), int(np.clip((Y + 2.6)/7.8*1399, 0, 1399))])
        g = ground(x, y)
        big = .75 + .45*min((top - pl.SAND)/3, 1)                 # a tall plant needs a stronger foot
        k = max(g + .045*big - pl.SAND, 0)
        z0 = g + .045*big
        c0 = np.array([x + .06*np.sin(z0*2.1 + r1)*k**.5, y + .06*np.cos(z0*1.7 + r2)*k**.5, z0]) + swell(16.7, x, y, z0)
        s = np.linspace(0, 1, 12)
        n = int(rng.integers(13, 18))
        for i in range(n):
            a = 2*np.pi*(i + rng.uniform(-.35, .35))/n
            R = big*rng.uniform(.045, .085); h = rng.uniform(0, .030)*big
            out = np.array([math.cos(a), math.sin(a)])
            start = c0 - [0, 0, h]
            e = c0[:2] + out*R
            end = np.array([*e, ground(*e) - .008])
            mid = np.array([*(c0[:2] + out*R*rng.uniform(.45, .65)), max(start[2] - rng.uniform(0, .008)*big, g + .012)])
            L = ((1 - s)**2)[:, None]*start + (2*s*(1 - s))[:, None]*mid + (s**2)[:, None]*end
            L += (np.sin(s*np.pi)*np.sin(s*9 + i))[:, None]*np.array([-out[1], out[0], .3])*.005*big
            w = big*rng.uniform(.0030, .0046)*(1.15 - .55*s)*(1 + .12*np.sin(s*17 + i))
            it.append((*tube(L, w, 8), np.array([rng.uniform(.0, .45), .6, .1])))
            j = int(rng.integers(5, 8))                            # a fork
            a2 = a + rng.choice([-1, 1])*rng.uniform(.35, .7); e2 = L[j][:2] + np.array([math.cos(a2), math.sin(a2)])*R*.55
            q = np.linspace(0, 1, 8)[:, None]
            L2 = L[j]*(1 - q) + np.array([*e2, ground(*e2) - .008])*q + np.sin(q*np.pi)*[0, 0, .006]*big
            it.append((*tube(L2, w[j]*np.linspace(.85, .5, 8), 7), np.array([rng.uniform(.0, .45), .6, .1])))
    V, F, T = join(it)
    mesh("KELP_ROOTS", V, F, bpy.data.materials["KELP"], {"tone": T})


def kelp_material():
    m, n = material("KELP")
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    r, v, q = n.sep(a.outputs["Vector"])
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    c = n.curve(r, [(0, (.110, .072, .016)), (.4, (.165, .105, .022)), (.7, (.210, .125, .030)), (1, (.085, .070, .020))])
    c = n.mix(c, (.60, .55, .50), n.ramp(n.noise(p, 34, 4, .6), .42, .72), "MULTIPLY")
    c = n.mix(c, (.055, .038, .012), n.math("MULTIPLY", n.ramp(q, .72, 1.0), n.ramp(n.noise(p, 60, 3), .4, .6)))
    furry = n.ramp(n.math("ADD", n.noise(p, 90, 4, .7), n.math("MULTIPLY", n.voro(p, 160), -.2)), .52, .62)
    c = n.mix(c, (.42, .38, .30), n.math("MULTIPLY", furry, .38))                # white crusts of small animals
    b = n.principled(Roughness=n.math("MULTIPLY_ADD", furry, .25, .52), IOR=1.14, Normal=n.bump(n.noise(p, 210, 3), .0008, .6))
    leaf(n, b, c, .46)
    return m


# ------------------------------------------------------------------------------------------------ jars
def lathe(prof, nv=64, wob=0.0, rng=None):
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2*np.pi, nv, endpoint=False)
    r = prof[:, :1] * (1 + (wob * np.sin(a*2 + (rng.uniform(0, 6) if rng else 0))[None] if wob else 0))
    V = np.stack([r*np.cos(a), r*np.sin(a), np.broadcast_to(prof[:, 1:], (len(prof), nv))], -1).reshape(-1, 3)
    I, K = np.meshgrid(np.arange(len(prof) - 1), np.arange(nv), indexing="ij")
    return V, np.stack([I*nv + K, I*nv + (K + 1) % nv, (I + 1)*nv + (K + 1) % nv, (I + 1)*nv + K], -1).reshape(-1, 4)


def dense(P, n=90):
    """rounds a profile given by few points"""
    P = np.asarray(P, float)
    for _ in range(3):
        Q = np.empty((2*len(P), 2)); Q[0], Q[-1] = P[0], P[-1]
        Q[1:-1:2] = .75*P[:-1] + .25*P[1:]; Q[2:-1:2] = .25*P[:-1] + .75*P[1:]
        P = Q
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, l[-1], n)
    return np.stack([np.interp(s, l, P[:, 0]), np.interp(s, l, P[:, 1])], 1)


def glass_material():
    """old glass under water: light bends little, only its edges and the things that grow on it show it"""
    m, n = material("GLASS_WET")
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    face = n.node("ShaderNodeLayerWeight", {"Blend": .30}).outputs["Facing"]
    tint = n.mix((.90, .965, .945), (.40, .66, .58), n.math("POWER", face, 2.2))
    gl = n.node("ShaderNodeBsdfGlass", {"Color": tint, "Roughness": .02, "IOR": 1.13})
    n.put(gl.inputs["Normal"], n.bump(n.noise(p, 26, 2), .004, .5))
    lp = n.node("ShaderNodeLightPath")
    tr = n.node("ShaderNodeBsdfTransparent", {"Color": (.82, .92, .89)})
    clear = n.node("ShaderNodeMixShader"); n.put(clear.inputs[0], n.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))
    n.nt.links.new(water.finish(n, gl, False).outputs[0], clear.inputs[1]); n.nt.links.new(tr.outputs[0], clear.inputs[2])      # finish: rays bent by the glass know nothing of the water in front of it
    g = n.noise(p, 38, 6, .68)
    has = n.ramp(n.math("ADD", g, n.math("MULTIPLY", n.noise(p, 7, 2), .55)), .80, .90)
    film = n.math("MULTIPLY", n.ramp(g, .30, .75), .20)
    c = n.mix((.12, .125, .050), n.mix((.46, .22, .26), (.55, .47, .36), n.noise(p, 90, 3)), n.ramp(n.noise(p, 20, 3), .45, .58))
    b = n.principled(Base_Color=c, Roughness=.7, IOR=1.15, Normal=n.bump(n.noise(p, 300, 4, .7), .0016, .9))
    grown = water.finish(n, b, False)
    x = n.node("ShaderNodeMixShader"); n.put(x.inputs[0], n.math("MAXIMUM", has, film))
    n.nt.links.new(clear.outputs[0], x.inputs[1]); n.nt.links.new(grown.outputs[0], x.inputs[2])
    n.out(x)
    return m


def simple(name, col, rough=.5, bump=.0006, scale=200, ior=1.25, glow=None, sss=0):
    m, n = material(name)
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    r, r2, _ = n.sep(a.outputs["Vector"])
    c = col
    if isinstance(col, list):
        c = n.curve(r, [(i / max(len(col) - 1, 1), k) for i, k in enumerate(col)])
    c = n.mix(c, n.mix((.62, .6, .58), (1.15, 1.12, 1.1), n.noise(p, scale*.4, 4, .62)), .8, "MULTIPLY")
    b = n.principled(Base_Color=c, Roughness=n.math("MULTIPLY_ADD", n.noise(p, scale, 3), .3, rough - .15), IOR=ior, Normal=n.bump(n.noise(p, scale, 4, .6), bump, .7))
    if sss:
        n.put(b.inputs["Subsurface Weight"], .5); n.put(b.inputs["Subsurface Scale"], sss); n.put(b.inputs["Subsurface Radius"], (1, .5, .3))
    if glow:
        n.put(b.inputs["Emission Color"], glow[:3]); n.put(b.inputs["Emission Strength"], glow[3])
    water.finish(n, b)
    return m


def balls(C, R, rng, squash=(.6, 1), nu=12, nv=18):
    a, b = np.linspace(0, np.pi, nu), np.linspace(0, 2*np.pi, nv, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    S = np.stack([np.sin(A)*np.cos(B), np.sin(A)*np.sin(B), np.cos(A)], -1).reshape(-1, 3)
    I, K = np.meshgrid(np.arange(nu - 1), np.arange(nv), indexing="ij")
    f = np.stack([I*nv + K, (I + 1)*nv + K, (I + 1)*nv + (K + 1) % nv, I*nv + (K + 1) % nv], -1).reshape(-1, 4)
    it = []
    for c, r in zip(C, R):
        q = S * [1, rng.uniform(*squash), rng.uniform(*squash)]
        q = q * (1 + (.10*np.sin(S @ rng.normal(0, 2, 3) + 1) if squash[0] < .95 else 0*S[:, 0]))[:, None]
        t = rng.uniform(0, 6); q = np.stack([q[:, 0]*np.cos(t) - q[:, 1]*np.sin(t), q[:, 0]*np.sin(t) + q[:, 1]*np.cos(t), q[:, 2]], 1)
        it.append((c + r*q, f, np.array([rng.random(), rng.random(), 0.])))
    return join(it)


def claw():
    """a crab claw, 5 cm: hand, fixed finger, moving finger with teeth"""
    s = np.linspace(0, 1, 26)
    a = tube(np.stack([.028*s, .0*s, .004*np.sin(s*3)], 1), .0095*np.sin(np.pi*np.clip(s*.86 + .10, 0, 1))**.6, 16)
    b = tube(np.stack([.022 + .032*s, .004 + .010*np.sin(s*2.6), .0*s], 1), .0052*(1 - s**1.6)**.6*(1 + .14*np.sin(s*40)) + .0004, 12)
    c = tube(np.stack([.022 + .029*s, -.005 - .010*np.sin(s*2.9), .0*s], 1), .0042*(1 - s**1.6)**.6*(1 + .14*np.sin(s*36)) + .0004, 12)
    return join([a, b, c])


JARS = [  # x, y, upper limit for the foot, height, width, kind, what is in it. Feet are set down on the rock by ground_at
    (-1.36, .62, -.3, .20, .070, 0, "pebbles"), (-1.54, .74, -.3, .25, .058, 1, "pearls"), (-1.72, .92, .1, .15, .062, 2, "claw"), (-1.88, 1.02, .1, .21, .055, 1, "light"),
    (-2.05, 1.12, .5, .19, .066, 0, "pearls"), (-2.22, 1.24, .5, .24, .060, 1, "pebbles"), (-1.14, .66, -.6, .15, .055, 2, "light"),
    (1.44, .68, -.4, .22, .066, 1, "claw"), (1.58, .82, .0, .16, .064, 2, "pebbles"), (1.76, .90, .0, .24, .058, 0, "light"), (1.42, .90, .0, .19, .056, 1, "pearls"), (2.02, 1.00, .2, .17, .062, 2, "pearls"),
    (2.42, 1.42, .7, .21, .062, 1, "pebbles"), (2.62, 1.46, .7, .17, .066, 0, "claw"), (1.12, .60, -.6, .16, .060, 2, "pearls")]


def heights(names):
    """top surfaces of rocks for putting things down"""
    V, NZ = [], []
    from reef.bl import normals
    for k in names:
        d = data("rock_" + k)
        V.append(d["V"]); NZ.append(normals(d["V"].astype(float), d["F"])[:, 2])
    return np.concatenate(V), np.concatenate(NZ)


def ground_at(H, x, y, zmax, r=.05):
    V, NZ = H
    m = (np.hypot(V[:, 0] - x, V[:, 1] - y) < r) & (V[:, 2] < zmax)
    if not m.any():
        return None
    top = V[m, 2].max()
    k = m & (V[:, 2] > top - .06) & (NZ > .4)
    return float(np.percentile(V[k, 2], 80)) if k.any() else float(top)


def jars(H, rng):
    glass, stones, pearls, claws, lights, lids = [], [], [], [], [], []
    for (x, y, zmax, h, w, kind, inside) in JARS:
        z = ground_at(H, x, y, zmax)
        if z is None:
            continue
        r = w
        if kind == 0:
            pr = [(0, .004), (r*.6, .004), (r*.98, .006), (r, .03), (r, h*.62), (r*.93, h*.74), (r*.62, h*.84), (r*.55, h*.90), (r*.66, h*.95), (r*.66, h), (r*.58, h), (r*.50, h*.93)]
        elif kind == 1:
            pr = [(0, .010), (r*.5, .008), (r*.95, .004), (r, .02), (r*.98, h*.45), (r*.86, h*.60), (r*.40, h*.72), (r*.34, h*.92), (r*.46, h*.95), (r*.46, h), (r*.37, h), (r*.27, h*.92)]
        else:
            pr = [(0, .006), (r*.7, .004), (r*.98, .008), (r*1.05, h*.3), (r*1.02, h*.62), (r*.84, h*.82), (r*.80, h*.88), (r*.92, h*.92), (r*.92, h), (r*.83, h), (r*.75, h*.90)]
        inn = [(max(a - .0045, 0), b + (.0045 if b < h*.2 else 0)) for a, b in pr[:-3]]
        prof = dense(np.array(pr + inn[::-1]), 150)
        V, F = lathe(prof, 72, .006, rng)
        an = rng.normal(0, .07, 2); az = rng.uniform(0, 6)
        M = np.array([[1, 0, an[0]], [0, 1, an[1]], [-an[0], -an[1], 1]])
        P = lambda q: (np.asarray(q) @ M.T) + [x, y, z - .004]
        glass.append((P(V), F))
        if inside in ("pebbles", "pearls"):
            C, R = [], []
            rr = (.0085, .015) if inside == "pebbles" else (.0050, .0085)
            for _ in range(70 if inside == "pebbles" else 170):
                a, q = rng.uniform(0, 6.28), (r - .016)*rng.uniform(0, 1)**.5
                C.append([q*np.cos(a), q*np.sin(a), 0]); R.append(rng.uniform(*rr))
            C, R = np.array(C), np.array(R)
            zz = np.full(len(C), .010) + R
            for i in range(len(C)):                          # drop them one after the other
                d = np.hypot(*(C[:i, :2] - C[i, :2]).T) if i else np.zeros(0)
                s = (R[:i] + R[i])*.92
                hit = d < s
                if hit.any():
                    zz[i] = max(zz[i], (zz[:i][hit] + np.sqrt(s[hit]**2 - d[hit]**2)).max())
            C[:, 2] = zz
            ok = C[:, 2] < h*.62
            (stones if inside == "pebbles" else pearls).append(balls(P(C[ok]), R[ok], rng, (.6, 1) if inside == "pebbles" else (.96, 1)))
        elif inside == "claw":
            V, F, _ = claw()
            V = V*1.25
            for k, (dx, dz, up) in enumerate(((0, .040, 1.2), (.010, .022, .3))):
                c, s = np.cos(up), np.sin(up)
                q = np.stack([V[:, 0]*c - V[:, 2]*s - .02, V[:, 1] + dx, V[:, 0]*s + V[:, 2]*c + dz], 1)
                claws.append((P(q), F, np.array([rng.random(), 0, 0])))
        else:
            C = np.stack([rng.normal(0, r*.30, 9), rng.normal(0, r*.30, 9), h*rng.uniform(.12, .55, 9)], 1)
            lights.append(balls(P(C), rng.uniform(.0030, .0052, 9), rng, (.8, 1), 8, 12))
        if kind != 1:                                          # a flat stone or a shell as a lid
            q = balls([[0, 0, 0]], [1], rng, (.85, 1), 20, 40)
            lids.append((P(q[0]*[r*.85, r*.82, .0085] + [r*.05, 0, h + .006]), q[1], np.array([rng.random(), 0, 0])))
    V, F, _ = join(glass)
    mesh("JARS", V, F[:, ::-1] if False else F, glass_material())
    for nm, it, mat in (("JAR_STONES", stones, simple("JAR_STONE", [(.16, .13, .10), (.34, .30, .24), (.24, .11, .08), (.42, .39, .34), (.12, .14, .13)], .5)),
                        ("JAR_PEARLS", pearls, simple("JAR_PEARL", [(.70, .64, .56), (.62, .56, .58), (.74, .70, .62), (.52, .50, .50)], .28, .0001, 200, 1.5)),
                        ("JAR_CLAWS", claws, simple("JAR_CLAW", [(.40, .10, .035), (.48, .17, .06)], .42, .0005, 260, 1.3)),
                        ("JAR_LIGHTS", lights, simple("JAR_LIGHT", (.7, .8, .6), .4, .0001, 100, 1.2, (.55, 1.0, .62, 1.5))),
                        ("JAR_LIDS", lids, simple("JAR_LID", [(.30, .25, .19), (.44, .30, .24), (.24, .20, .18)], .6, .0012, 120))):
        if it:
            V, F, A = join(it)
            mesh(nm, V, F, mat, {"tone": A})


# ------------------------------------------------------------------------------------------------ dolls
def doll_profile(h):
    k = [(0, 0), (.20, 0), (.232, .012), (.262, .10), (.292, .24), (.285, .38), (.225, .53), (.178, .60), (.170, .635), (.196, .70), (.214, .78), (.196, .88), (.130, .965), (.05, .998), (0, 1.0)]
    return dense(np.array(k)*h, 150)


DOLLS = (("person", .050, .372, .062, -22), ("moth", .080, .420, -.010, -26), ("cuttle", .110, .475, -.050, -18))      # height, x right of the shell, m towards the animal, turn


def doll_stand(k, h, x, m, turn, foot, t):
    """4x4 of a doll at second t: it stands on the rock, rocks a little in the swell and once more when the shell claps"""
    clap = max(t - 17.27, 0)
    kick = .055*math.exp(-clap/.42)*math.sin(2*np.pi*(3.4 - 10*h)*clap) if clap > 0 else 0
    lean = np.array([.020 + .010*math.sin(2*np.pi*t/5.2 + x*9) + kick, .012 + .006*math.sin(2*np.pi*t/4.1 + m*20) - .5*kick, 1.0])
    zax = lean/np.linalg.norm(lean)
    d = np.array([math.sin(math.radians(turn - 12)), -1, 0]); xax = -(d - zax*(d @ zax)); xax /= np.linalg.norm(xax)      # the painted front looks to the camera side
    M = np.eye(4); M[:3, :3] = np.stack([xax, np.cross(zax, xax), zax], 1); M[:3, 3] = foot
    return M


def dolls(desk_z):
    """person, moth, cuttlefish: wood, turned, painted. They stand on the rock"""
    im = {k: bpy.data.images.load(f"{CACHE}/doll_{k}.png", check_existing=True) for k in ("person", "moth", "cuttle")}
    for k, h, x, m, turn in DOLLS:
        r = .20*h
        zz = [desk_z(x + r*math.cos(a), m + r*math.sin(a)) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)] + [desk_z(x, m)]
        foot = pl.shell(x, m); foot[2] = max(zz) - .0025
        V, F = lathe(doll_profile(h), 110)
        uv = np.stack([np.tile(np.arange(110)/110, 150), V[:, 2]/h], 1)
        ob = mesh("DOLL_" + k.upper(), V, F, doll_material(k, im[k]), {"tone": np.stack([uv[:, 0], uv[:, 1], 0*uv[:, 0]], 1)})
        move.obj(ob, lambda t, a=(k, h, x, m, turn, foot): doll_stand(*a, t))


def doll_material(k, im):
    m, n = material("DOLL_" + k)
    a = n.sep(n.node("ShaderNodeAttribute", attribute_name="tone").outputs["Vector"])
    # u from the object is not continuous over the seam: the seam lies at the back, 1 of 110 columns
    t = n.node("ShaderNodeTexImage", {"Vector": n.comb(a[0], a[1], 0)}, image=im, interpolation="Cubic", extension="EXTEND")
    p = n.vec("ADD", n.node("ShaderNodeTexCoord").outputs["Object"], (.1*len(k), 0, 0))
    wood = n.noise(n.vec("MULTIPLY", p, (1, 1, .12)), 420, 4, .6)
    c = n.mix(t.outputs[0], (.80, .75, .68), n.math("MULTIPLY", wood, .35), "MULTIPLY")
    wear = n.ramp(n.noise(p, 75, 5, .7), .60, .67)
    c = n.mix(c, n.mix((.42, .29, .17), (.27, .18, .10), wood), n.math("MULTIPLY", wear, .75))
    c = n.mix(c, (.13, .14, .06), n.math("MULTIPLY", n.ramp(n.noise(p, 38, 4, .65), .60, .78), .5))
    b = n.principled(Base_Color=c, Roughness=n.math("MULTIPLY_ADD", wear, .35, .30), IOR=1.30, Normal=n.bump(n.math("ADD", wood, n.math("MULTIPLY", wear, -.9)), .0003, .6))
    water.finish(n, b)
    return m


# ------------------------------------------------------------------------------------------------ sea star, anemone
def star(center, up_z, size=.075):
    """five arms that lie on what is under them, rows of blunt spines"""
    rng = np.random.default_rng(6)
    na, nr = 260, 46
    a = np.linspace(0, 2*np.pi, na, endpoint=False); s = np.linspace(0, 1, nr)
    A, S = np.meshgrid(a, s, indexing="ij")
    k = np.round((A)/(2*np.pi/5)); da = A - k*2*np.pi/5
    ln = np.array([1.0, .93, 1.05, .97, .90, 1.0])[k.astype(int)]
    edge = size*ln*(.30 + .70*np.exp(-(np.abs(da)/.215)**1.35))
    bend = .20*np.sin(k*2.3 + 1)*(S**1.8)
    R = edge*S
    th = A + bend*np.exp(-(np.abs(da)/.4)**2)
    h = size*.20*np.sqrt(np.maximum(1 - S**2.2, 0))*(.42 + .58*np.exp(-(R/size/.42)**1.6))*(1 - .15*np.abs(da)/.63) + size*.045*np.exp(-(da*R/size/.030)**2)*(1 - S)
    top = np.stack([R*np.cos(th), R*np.sin(th), h], -1)
    V = top.reshape(-1, 3)
    I, K = np.meshgrid(np.arange(na), np.arange(nr - 1), indexing="ij")
    F = np.stack([I*nr + K, I*nr + K + 1, ((I + 1) % na)*nr + K + 1, ((I + 1) % na)*nr + K], -1).reshape(-1, 4)[:, ::-1]
    V[:, 2] = np.maximum(V[:, 2], .0006)
    ids = rng.choice(np.where((V[:, 2] > .0035))[0], 900, replace=False)
    C, Rr = V[ids], .0011*rng.uniform(.6, 1.25, 900)
    sp = balls(C, Rr, rng, (.8, 1), 6, 8)
    items = [(V, F, np.stack([S, np.abs(da), 0*S], -1).reshape(-1, 3)), (sp[0], sp[1], np.tile([.5, .2, 1.], (len(sp[0]), 1)))]
    V, F, T = join(items)
    drape = np.array([up_z(*(center + q)) for q in V[::1, :2]]) if up_z else 0
    V = V + [center[0], center[1], 0]
    V[:, 2] += drape
    m, n = material("STAR")
    t = n.node("ShaderNodeAttribute", attribute_name="tone")
    s_, d_, k_ = n.sep(t.outputs["Vector"])
    p = n.node("ShaderNodeNewGeometry").outputs["Position"]
    c = n.mix((.46, .115, .035), (.60, .25, .08), n.noise(p, 130, 4, .65))
    c = n.mix(c, (.26, .055, .035), n.ramp(n.noise(p, 40, 3), .45, .7))
    c = n.mix(c, (.72, .52, .34), n.math("MULTIPLY", k_, .8))
    b = n.principled(Base_Color=c, Roughness=.5, IOR=1.25, Normal=n.bump(n.voro(p, 700), .0008, .9), Subsurface_Weight=.3, Subsurface_Scale=.004, Subsurface_Radius=(1, .4, .2))
    water.finish(n, b)
    mesh("SEA_STAR", V, F, m, {"tone": T})


def anemone(center, size=.055, seed=3, count=150):
    rng = np.random.default_rng(seed)
    it, G = [], []
    s = np.linspace(0, 1, 18)
    REF = 16.7
    bend = lambda t, a: np.stack([.30 + .22*np.sin(2*np.pi*t/5.2 + a*.3), .12*np.sin(2*np.pi*t/3.7 + a), 0*a], -1)
    it.append((*tube(np.stack([0*s, 0*s, s*size*.75], 1), size*(.42 + .10*np.cos(s*5)), 30), np.array([0, 0, 0.])))
    for i in range(count):
        r = size*.46*math.sqrt((i + .5)/count); a = i*2.39996
        o = np.array([r*math.cos(a), r*math.sin(a), size*.72])
        out = r/(size*.46)
        d = np.array([math.cos(a)*(.25 + 1.1*out), math.sin(a)*(.25 + 1.1*out), 1.15 - .75*out]); d /= np.linalg.norm(d)
        L = size*rng.uniform(.65, 1.05)
        sway = bend(REF, np.array(a))
        q = np.linspace(0, 1, 16)
        c = o + L*(q[:, None]*d + (q**2)[:, None]*(sway + rng.normal(0, .18, 3) + [0, 0, .10]) + (np.sin(q*6 + i)*.03*q)[:, None]*np.array([-d[1], d[0], 0]))
        w = size*.036*(1 - .45*q + .55*np.exp(-((q - .93)/.07)**2)); w[-1] *= .35
        V, F = tube(c, w, 9)
        qq = np.r_[np.repeat(q, 9), 0, 1]
        it.append((V, F, np.stack([np.full(len(V), rng.random()), qq, np.ones(len(V))], 1)))
        G.append(np.stack([L*qq**2, np.full(len(V), a)], 1))
    V, F, T = join(it)
    G = np.concatenate([np.zeros((len(it[0][0]), 2)), *G])
    m = bpy.data.materials.get("ANEMONE")
    if not m:
        m, n = material("ANEMONE")
        a = n.node("ShaderNodeAttribute", attribute_name="tone")
        r_, q_, k_ = n.sep(a.outputs["Vector"])
        c = n.curve(q_, [(0, (.17, .12, .065)), (.5, (.30, .23, .12)), (.82, (.44, .36, .22)), (.90, (.46, .17, .27)), (1, (.60, .25, .38))])
        c = n.mix((.24, .10, .065), c, k_)
        b = n.principled(Base_Color=c, Roughness=.35, IOR=1.2, Subsurface_Weight=.7, Subsurface_Scale=.006, Subsurface_Radius=(1, .6, .4))
        water.finish(n, b)
    V = V + center
    move.pts(mesh("ANEMONE", V, F, m, {"tone": T}), lambda t: V + G[:, :1]*(bend(t, G[:, 1]) - bend(REF, G[:, 1])))


def leaves_under_star(c, z0):
    """a few cut pieces of kelp under the sea star: the paperwork"""
    rng = np.random.default_rng(9)
    it = []
    for i in range(5):
        a = np.radians(-38 + rng.normal(0, 9)); w, l = .052, .078
        x, y = np.meshgrid(np.linspace(-w, w, 26), np.linspace(-l, l, 36), indexing="ij")
        x = x*(1 + .02*np.sin(y*170 + i)); y = y*(1 + .02*np.sin(x*190 + i))
        z = .0011*i + .0022 + .0030*np.sin(x*36 + i*1.4)*np.sin(y*29 + i) + .020*np.clip((np.abs(x) + np.abs(y) - .098)/.03, 0, 1)**2*(i > 2) + .002
        P = np.stack([x*np.cos(a) - y*np.sin(a) + rng.normal(0, .005), x*np.sin(a) + y*np.cos(a) + rng.normal(0, .005), z], -1).reshape(-1, 3)
        I, K = np.meshgrid(np.arange(25), np.arange(35), indexing="ij")
        F = np.stack([I*36 + K, (I + 1)*36 + K, (I + 1)*36 + K + 1, I*36 + K + 1], -1).reshape(-1, 4)
        it.append((P + [c[0], c[1], z0], F, np.tile([rng.random(), .3, .3], (len(P), 1))))
    V, F, T = join(it)
    mesh("PAPERWORK", V, F, bpy.data.materials["KELP"], {"tone": T})


KELP = ([(-2.05, 2.35, 3.2, 1.0), (-1.62, 2.65, 3.2, .9), (-2.65, 2.75, 3.2, 1.0), (-1.52, 3.5, 3.2, .8), (-3.0, 3.3, 3.2, .9), (-2.9, 1.2, 3.2, 1.0), (-1.98, .28, .30, 1.2), (-2.05, .02, -.05, 1.3), (-1.86, .10, -.30, 1.3),
         (2.20, 2.40, 3.2, 1.0), (2.75, 2.7, 3.2, .9), (1.75, 2.95, 3.2, .8), (3.2, 3.2, 3.2, 1.0), (3.0, 1.3, 3.2, 1.0), (2.02, .25, .05, 1.2), (2.05, -.02, -.25, 1.4), (-2.03, -.35, -.45, 1.4)]
        + [(-4.4, 4.4, 3.4, .55), (-3.9, 5.2, 3.4, .5), (-5.1, 5.6, 3.4, .5), (-2.9, 6.6, 3.4, .45), (4.6, 4.2, 3.4, .55), (5.2, 5.0, 3.4, .5), (4.1, 5.9, 3.4, .45), (3.4, 6.9, 3.4, .45), (5.8, 6.4, 3.4, .5),
           (-6.6, 7.4, 3.4, .4), (-5.2, 8.6, 3.4, .4), (7.0, 7.9, 3.4, .4), (6.0, 9.4, 3.4, .4), (-3.2, 10.2, 3.4, .35), (3.6, 11.2, 3.4, .35)])


def put(sc, t, q="draft"):
    rng = np.random.default_rng(21)
    k = Kelp(KELP)
    m = kelp_material()
    move.pts(mesh("KELP_STEMS", k.stems[0], k.stems[1], m, {"tone": k.stems[2]}), k.stem_points)
    move.pts(mesh("KELP_BLADES", np.zeros((len(k.T), 3)), k.F, m, {"tone": k.T}), k.blade_points)
    holdfasts(k.feet)
    H = heights(("left", "right"))
    jars(H, rng)
    D = heights(("desk",))
    near = D[0][(D[1] > .2)]
    from mathutils.kdtree import KDTree
    kd = KDTree(len(near[::6]))
    for i, p in enumerate(near[::6]):
        kd.insert((p[0], p[1], 0), i)
    kd.balance()
    pts = near[::6]
    def zat(x, y):
        g = kd.find_n((x, y, 0), 5)
        w = np.array([1/(k[2] + .002) for k in g]); z = np.array([pts[k[1]][2] for k in g])
        z = z[z > z.max() - .05] if len(z) else z
        return float((z * w[:len(z)]).sum() / w[:len(z)].sum()) if len(z) == len(w) else float(z.max())
    dolls(lambda x, m_: zat(*pl.shell(x, m_)[:2]))
    c = pl.shell(.415, .215)[:2]
    z0 = np.mean([zat(c[0] + a, c[1] + b) for a in (-.04, 0, .04) for b in (-.05, 0, .05)]) + .002
    leaves_under_star(c, z0)
    star(c, lambda x, y: z0 + .0085, .062)
    for (x, m_, s, k) in ((-.44, .02, .050, 3), (-.36, -.16, .040, 5), (.24, -.30, .045, 7)):
        p = pl.shell(x, m_)
        anemone(np.array([p[0], p[1], zat(p[0], p[1]) - .006]), s, k)
