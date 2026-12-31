"""The round paper chamber: walls, door, forest, lamps, shelves, cradle, desk, laptop. build(sc, t, q). build_move(sc, q): only desk, laptop and what stands on it, in grey surroundings"""
import os

import bpy
import numpy as np
from mathutils import Matrix

import motion as mo
import wingdef as WD
from common import film, move, post
from kit import *

ease = mo.ease

CEN = np.array([0, -1.0, 0.])
DOOR = dict(az=np.radians(58.), z=1.50, r=.74)
AMBER, WARM, CREAMY = (1., .60, .29), (1., .69, .41), (1., .81, .60)


# ------------------------------------------------------------ the shell
class Shell:
    def __init__(self):
        p = catmull([(2.12, -.02), (2.26, .45), (2.33, 1.0), (2.28, 1.55), (2.10, 2.03), (1.70, 2.43), (1.10, 2.72), (.50, 2.86), (.02, 2.90)], 30)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self.p, self.L, self.len = p, L, L[-1]
        t = unit(np.gradient(p, axis=0))
        self.nr, self.nz = -t[:, 1], t[:, 0]                       # inwards
        self.door_s = float(np.interp(DOOR["z"], p[:200, 1], L[:200]))

    def at(self, az, s, off=0.):
        r, z = np.interp(s, self.L, self.p[:, 0]), np.interp(s, self.L, self.p[:, 1])
        nr, nz = np.interp(s, self.L, self.nr), np.interp(s, self.L, self.nz)
        P0 = np.stack([r * np.cos(az), r * np.sin(az), z], -1)
        lump = .030 * noise(P0, 1.7, 5) + .014 * noise(P0, 5, 6)
        o = off + lump
        y = (r + nr * o) * np.sin(az)
        return np.stack([(r + nr * o) * np.cos(az), np.where(y < 0, y * LONG, y), z + nz * o], -1) + CEN

    def inward(self, az, s):
        nr, nz = np.interp(s, self.L, self.nr), np.interp(s, self.L, self.nz)
        return np.stack([nr * np.cos(az), nr * np.sin(az), nz], -1)

    def room_at(self, p):
        """metres from p to the line of the wall behind it (the paper sheets stand up to .032 in front of that line)"""
        q = np.asarray(p, float) - CEN
        y = q[1] / LONG if q[1] < 0 else q[1]
        s = np.linspace(0, self.len * .8, 300)
        w = self.at(np.full(300, np.arctan2(y, q[0])), s) - CEN
        i = np.argsort(w[:, 2])
        return float(np.interp(q[2], w[i, 2], np.hypot(w[:, 0], np.where(w[:, 1] < 0, w[:, 1] / LONG, w[:, 1]))[i]) - np.hypot(q[0], y))

    def door(self, az, s):
        """distance to the middle of the door along the wall, in metres"""
        r = np.interp(s, self.L, self.p[:, 0])
        d = (az - DOOR["az"] + np.pi) % (2 * np.pi) - np.pi
        return np.hypot(d * r, s - self.door_s)


CAMFAR = film.cam("moth", 15.25)[0]


LONG = 2.35                            # behind the moth the chamber is longer (egg-shaped), so that the camera stays inside until 15.25 s and the walls fill the picture


def m_paper(name="paper", light=1., scale=1.):
    """chewed wood: narrow curved bands, each from another plank, so each has another grey"""
    g = G(name)
    x = g.n("SeparateXYZ", out=None, Vector=g.uv())
    tone = g.attr("tone")
    U, V = x.outputs[0], x.outputs[1]
    C3 = lambda a, b, c: g.n("CombineXYZ", i0=a, i1=b, i2=c)
    warp = g.add(g.mul(g.noise(C3(g.mul(U, 3.2), g.mul(V, 9.), g.mul(tone, 50.)), 1., 3, .5), 2.4), g.mul(g.noise(C3(g.mul(U, 38.), g.mul(V, 60.), tone), 1., 3, .6), .55))
    y = g.add(g.mul(V, (74. if name == "paper" else 175.) * scale), warp)
    i, f = g.m_("FLOOR", y), g.m_("FRACT", y)
    stops = [(.0, (.20, .155, .12)), (.07, (.44, .40, .35)), (.18, (.56, .55, .53)), (.34, (.70, .685, .655)), (.50, (.62, .57, .49)), (.62, (.52, .515, .51)), (.74, (.80, .785, .75)), (.88, (.38, .35, .32)), (.95, (.26, .20, .155))]
    def col(k):
        w = g.n("TexWhiteNoise", dict(noise_dimensions="2D"), out=0, Vector=C3(k, g.m_("FLOOR", g.mul(tone, 997.)), 0.))
        return g.ramp(g.add(g.mul(w, .78), g.mul(tone, .22)), stops)
    c = g.mix(g.rng(f, .62, 1.), col(i), col(g.add(i, 1.)))
    b = g.noise(C3(g.mul(U, 14.), g.mul(V, 420.), g.mul(tone, 77.)), 1., 3, .6)
    fl = g.noise(C3(g.mul(U, 90.), g.mul(V, 260.), tone), 1., 4, .7)
    c = g.mix(.30, c, g.mix(1., c, g.ramp(b, [(.32, .60), (.68, 1.30)]), "MULTIPLY"))
    tuft = g.noise(g.v("MULTIPLY", g.pos(), (1, 1, 1)), 420., 3, .75)
    c = g.mix(.55, c, g.mix(1., c, g.ramp(tuft, [(.34, .62), (.66, 1.32)]), "MULTIPLY"))
    c = g.mix(.45, c, g.mix(1., c, g.ramp(fl, [(.33, .62), (.66, 1.28)]), "MULTIPLY"))
    big = g.noise(g.pos(), 1.3, 3)
    c = g.mix(1., c, g.ramp(big, [(.3, .145 * light), (.7, .275 * light)]), "MULTIPLY")
    if name == "paper":                                              # every mouthful of paper came from another plank: some patches are pale, some nearly brown
        c = g.mix(1., c, g.ramp(g.m_("FRACT", g.mul(tone, 13.7)), [(.0, (.76, .70, .63)), (.45, (.96, .94, .91)), (.8, (1.08, 1.08, 1.06)), (1., (1.26, 1.25, 1.21))]), "MULTIPLY")
    edge = g.mul(g.m_("ABSOLUTE", g.add(f, -.5)), -.18)
    crin = g.noise(C3(g.mul(U, 34.), g.mul(V, 55.), g.mul(tone, 9.)), 1., 5, .68)
    h = g.add(g.add(g.add(g.mul(b, .25), g.mul(fl, .45)), edge), g.add(g.mul(crin, 1.3), g.mul(tuft, .55)))
    s = g.bsdf(Base_Color=c, Roughness=.88, Specular_IOR_Level=.20, Normal=g.bump(h, .0016, .9))
    tl = g.n("BsdfTranslucent", Color=c)
    return g.out(g.n("MixShader", i0=.12, i1=s, i2=tl))


def m_nest():
    """wasp paper of the wall. uv: x along the sheet, y along the arcs (metres), so every stripe follows the scallop it lies in. Each stripe is one mouthful of wood: grey, cream or brown"""
    g = G("nest")
    x = g.n("SeparateXYZ", out=None, Vector=g.uv())
    tone, ed = g.attr("tone"), g.attr("edge")
    U, V = x.outputs[0], x.outputs[1]
    C3 = lambda a, b, c: g.n("CombineXYZ", i0=a, i1=b, i2=c)
    sd = g.mul(tone, 91.)
    wave = g.add(g.mul(g.add(g.noise(C3(g.mul(U, 9.), g.mul(V, 5.), sd), 1., 2, .5), -.5), 3.4), g.mul(g.add(g.noise(C3(g.mul(U, 42.), g.mul(V, 16.), sd), 1., 2, .5), -.5), 1.1))
    fray = g.mul(g.add(g.noise(C3(g.mul(U, 420.), g.mul(V, 90.), sd), 1., 3, .7), -.5), .55)
    y = g.add(g.add(g.mul(V, 128.), wave), fray)
    i, f = g.m_("FLOOR", y), g.m_("FRACT", y)
    stops = [(.0, (.150, .098, .062)), (.12, (.27, .195, .135)), (.26, (.37, .335, .30)), (.44, (.53, .515, .49)), (.58, (.45, .425, .395)), (.72, (.70, .655, .565)), (.86, (.86, .815, .72)), (1., (.60, .505, .39))]
    pid = g.m_("FLOOR", g.mul(tone, 997.))
    def col(k):                                                      # a wasp fetches several loads from the same plank: neighbours are often alike
        w = g.n("TexWhiteNoise", dict(noise_dimensions="2D"), out=0, Vector=C3(k, pid, 0.))
        w2 = g.n("TexWhiteNoise", dict(noise_dimensions="2D"), out=0, Vector=C3(g.m_("FLOOR", g.mul(k, .25)), pid, 7.))
        return g.ramp(g.add(g.mul(w, .56), g.mul(w2, .44)), stops)
    c = g.mix(g.rng(f, .80, 1.), col(i), col(g.add(i, 1.)))
    seam = g.rng(g.m_("ABSOLUTE", g.add(f, -.90)), .10, .02)          # a thin darker line where one load meets the next
    c = g.mix(g.mul(seam, .30), c, g.mix(1., c, (.45, .40, .36), "MULTIPLY"))
    fib = g.noise(C3(g.mul(U, 26.), g.mul(V, 1500.), sd), 1., 3, .65)
    fl = g.noise(C3(g.mul(U, 210.), g.mul(V, 520.), sd), 1., 4, .7)
    c = g.mix(.38, c, g.mix(1., c, g.ramp(fib, [(.32, .55), (.68, 1.38)]), "MULTIPLY"))
    c = g.mix(.32, c, g.mix(1., c, g.ramp(fl, [(.34, .60), (.66, 1.32)]), "MULTIPLY"))
    torn = g.rng(g.add(ed, g.mul(g.add(g.noise(C3(g.mul(U, 160.), g.mul(V, 40.), sd), 1., 3, .7), -.5), .10)), .945, .995)
    c = g.mix(g.mul(torn, .55), c, (.80, .755, .66))                  # the free edge is thin and frayed, paler
    big = g.noise(g.pos(), 1.3, 3)
    c = g.mix(1., c, g.ramp(big, [(.3, .160), (.7, .305)]), "MULTIPLY")
    h = g.add(g.add(g.mul(g.rng(f, 1., .72), .55), g.mul(fib, .40)), g.mul(fl, .50))
    s = g.bsdf(Base_Color=c, Roughness=.9, Specular_IOR_Level=.16, Normal=g.bump(h, .0011, .85))
    tl = g.n("BsdfTranslucent", Color=c)
    return g.out(g.n("MixShader", i0=g.add(.10, g.mul(torn, .20)), i1=s, i2=tl))


def m_fibre():
    g = G("paper fibre")
    c = g.mix(g.attr("tone"), (.070, .058, .046), (.19, .175, .15))
    return g.out(g.bsdf(Base_Color=c, Roughness=.8, Specular_IOR_Level=.2))


def strips(sh, name, mat, rng, q):
    """wasp paper: thousands of shell-shaped sheets in wavy rings. Each hangs from its upper edge and tilts away from the wall towards its lower edge, so a sheet lies clearly over the ring below
    (the tilt times the distance of the rings is more than the difference between neighbours: nothing passes through anything). The free edge is curled and torn, with fibres"""
    Vs, Fs, UV, To, Ed, HP, HT = [], [], [], [], [], [], []
    n0 = 0
    s, ring = -.02, 0
    TILT = .088
    while s < sh.len + .10:
        r = max(np.interp(min(s, sh.len), sh.L, sh.p[:, 0]), .05)
        az = rng.uniform(0, 1)
        end = az + 2 * np.pi
        j = 0
        while az < end:
            far = np.sin(az) < 0 and -np.sin(az) * r * LONG > 1.9        # behind the camera or at its side
            nu, nv = ((44, 8) if far else (84, 13)) if q == "still" else (30, 7)
            ln = rng.uniform(.21, .43) * (1 if r > .8 else .60)
            da = ln / (max(r, .14) * (np.hypot(np.sin(az), LONG * np.cos(az)) if np.sin(az) < 0 else 1.))
            deep = rng.uniform(.095, .155)                                 # how far the shell hangs down in its middle
            x = np.linspace(-1, 1, nu)
            v = np.linspace(0, 1, nv) ** .8
            sd = rng.uniform(0, 99)
            skew = rng.normal(0, .22)
            arc = np.clip(1 - np.abs(x) ** rng.uniform(1.9, 2.6), 0, 1) ** .72 * (1 + skew * x)
            xa = x * ln * .5
            e1 = np.stack([xa * 14, xa * 0 + sd, xa * 0], -1)
            low = deep * arc + .009 * noise(e1 * .5, 1., 4) + .0045 * noise(e1 * 4.5, 1., 5) + .0034 * noise(e1 * 13, 1., 6)
            top = -.045 + .012 * noise(e1 * .4, 1., 7)                       # upper edge, hidden under the ring above
            X, V = np.meshgrid(x, v, indexing="ij")
            dn = low[:, None] * V + top[:, None] * (1 - V)
            S = s + .030 * noise(np.array([[np.cos(az) * 2.2, np.sin(az) * 2.2, ring * .15]]), 1., 2)[0] - dn
            A = az + da * .5 + X * da * .5
            lift = rng.uniform(.0015, .0045) if rng.uniform() < .78 else rng.uniform(.006, .013)
            curl = np.clip(.75 + .9 * noise(e1 * .5, 1., 8), .1, 1.8)
            O = .0015 + (j % 2) * .0020 + TILT * np.clip(dn + .058, 0, 1) + lift * V ** 5 * curl[:, None] + .0007 * noise(np.stack([X * ln * 11, V * deep * 26, X * 0 + sd], -1).reshape(-1, 3), 1., 9).reshape(X.shape) * V
            rd = np.interp(S, sh.L, sh.p[:, 0])
            da_ = (A - DOOR["az"] + np.pi) % (2 * np.pi) - np.pi
            dd = np.maximum(np.hypot(da_ * rd, S - sh.door_s), 1e-6)
            k_ = np.maximum(1., (DOOR["r"] + .02) / dd)
            bad = (dd < DOOR["r"] + .005).mean() > .5
            A, S = DOOR["az"] + da_ * k_, sh.door_s + (S - sh.door_s) * k_
            P = sh.at(A, np.clip(S, -.02, sh.len - .004), O)
            if not bad:
                tn = rng.uniform(0, 1)
                Vs.append(P.reshape(-1, 3))
                Fs.append(grid(nu, nv, base=n0)[:, ::-1])
                UV.append(np.stack([X * ln * .5 + sd, deep * V + sd * .37], -1).reshape(-1, 2))
                To.append(np.full(nu * nv, tn))
                Ed.append(V.ravel())
                n0 += nu * nv
                if q == "still" and not far:                              # torn fibres stand out of the free edge
                    m = 34
                    u_ = rng.uniform(1, nu - 2, m)
                    i_ = u_.astype(int)
                    w_ = (u_ - i_)[:, None]
                    e0 = P[i_, -1] * (1 - w_) + P[i_ + 1, -1] * w_
                    dr = unit(P[i_, -1] - P[i_, -3])
                    sdw = unit(P[i_ + 1, -1] - P[i_, -1])
                    l_ = rng.uniform(.003, .013, (m, 1)) * rng.uniform(.4, 1, (m, 1))
                    d_ = unit(dr + sdw * rng.normal(0, .7, (m, 1)) + rng.normal(0, .25, (m, 3)))
                    HP.append(np.stack([e0 - dr * .002, e0 + d_ * l_ * .5, e0 + d_ * l_ + rng.normal(0, .0012, (m, 3))], 1))
                    HT.append(np.clip(rng.uniform(0, 1, m) * .7 + .3 * tn, 0, 1))
            az += da * rng.uniform(.52, .78)
            j += 1
        s += rng.uniform(.046, .062)
        ring += 1
    print("PAPER sheets", len(Vs), "points", n0, flush=True)
    if HP:
        hair("paper fibres", np.concatenate(HP), np.array([.00024, .00020, .00006]), m_fibre(), dict(tone=np.concatenate(HT)))
    return mesh(name, np.vstack(Vs), np.vstack(Fs), mat, np.vstack(UV), {"tone": np.concatenate(To), "edge": np.concatenate(Ed)})


def backing(sh, mat):
    na, ns = 300, 110
    A, S = np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False), np.linspace(0, sh.len, ns), indexing="ij")
    P = sh.at(A, S, -.012).reshape(-1, 3)
    F = grid(na, ns, close_u=True)
    bad = (sh.door(A, S).ravel()[F] < DOOR["r"] + .012).any(1)
    return mesh("shell back", P, F[~bad], mat, np.stack([A * 2.2, S], -1).reshape(-1, 2), {"tone": np.full(len(P), .3)})


def door_rim(sh, mat, rng):
    """thick rolled rim of the round door, wound from the same paper"""
    a = np.linspace(0, 2 * np.pi, 420, endpoint=False)
    b = np.linspace(0, 2 * np.pi, 26, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    saw = (A * 9 + .8 * np.sin(A * 3) + B * .8) / (2 * np.pi) * 4 % 1.
    R = .060 * (1 + .16 * saw) + .010 * noise(np.stack([np.cos(A) * 6, np.sin(A) * 6, B * 1.5], -1).reshape(-1, 3), 1., 1).reshape(A.shape)
    rr = DOOR["r"] + .000 + R * np.cos(B) + .02 * noise(np.stack([np.cos(A) * 2, np.sin(A) * 2, A * 0], -1).reshape(-1, 3), 1., 4).reshape(A.shape)
    rm = np.interp(sh.door_s, sh.L, sh.p[:, 0])
    P = sh.at(DOOR["az"] + rr * np.cos(A) / rm, sh.door_s + rr * np.sin(A), R * np.sin(B) * 1.25 + .012)
    return mesh("door rim", P.reshape(-1, 3), grid(420, 26, True, True), mat, np.stack([B * .06 + np.floor(A * 9 / 6.2832 * 4) * .31, A * .74], -1).reshape(-1, 2), {"tone": (.35 + .5 * hsh(np.floor(A * 9 / 6.2832 * 4 + B * .1), 2.)).ravel()})


# ------------------------------------------------------------ outside
def forest(rng, q):
    """night outside the door: enormous trunks one behind the other in moonlit mist, paper houses stuck to them"""
    door = Shell().at(np.array([DOOR["az"]]), np.array([Shell().door_s]))[0]
    MOON = (.058, .076, .100)
    g = G("bark")
    p = g.pos()
    a = g.noise(g.v("MULTIPLY", p, (7., 7., 2.6)), 1., 7, .70, .9)
    f = g.noise(g.v("MULTIPLY", p, (34., 34., 9.)), 1., 5, .7)
    c = g.mix(g.rng(a, .35, .7), (.018, .018, .019), (.125, .125, .12))
    c = g.mix(g.rng(g.noise(p, 1.4, 5), .52, .68), c, (.085, .100, .080))                       # lichen
    mist = g.m_("SUBTRACT", 1., g.m_("EXPONENT", g.mul(g.m_("MAXIMUM", g.add(g.n("CameraData", out=2), -5.), 0.), -.060)))
    tr = g.bsdf(Base_Color=c, Roughness=.9, Specular_IOR_Level=.2, Normal=g.bump(g.add(a, g.mul(f, .35)), .07, 1.))
    bark = g.out(g.n("MixShader", i0=mist, i1=tr, i2=g.n("Emission", Color=MOON + (1,), Strength=.8)))
    bark.cycles.emission_sampling = "NONE"
    # angle from +Y to +X seen from the door, distance, radius
    trunks = [(15, 4.6, .50), (31.5, 6.6, .56), (46, 4.4, .50), (55, 8., .8), (23.5, 11.5, .58), (38.5, 12., .75), (9, 13., .9), (27.5, 17.5, .72), (20, 21., .85), (33.5, 23., .95), (47, 17., 1.), (25, 31., .8), (30, 36., .9), (42, 30., 1.2)]
    lights, houses, twigs = Bag(), Bag(), Bag()
    rng2 = np.random.default_rng(77)
    for i, (an_, d, r) in enumerate(trunks):
        c0 = door + d * np.array([np.sin(np.radians(an_)), np.cos(np.radians(an_)), 0])
        nu, nv = (560, 260) if d < 8 else (220, 90)
        z = np.linspace(-7, 17, nu)
        an = np.linspace(0, 2 * np.pi, nv, endpoint=False)
        Z, A = np.meshgrid(z, an, indexing="ij")
        flare = 1 + .9 * np.exp(-(Z + 6) / 2.2) - .010 * Z
        q_ = np.stack([np.cos(A) * 11 * r + i * 3, np.sin(A) * 11 * r, Z * 4.2], -1).reshape(-1, 3)
        q_ = q_ + .9 * np.stack([noise(q_, .6, 31), noise(q_, .6, 32), noise(q_, .6, 33)], 1)
        furrow = np.clip(1 - np.abs(noise(q_, 1., 5)) / .35, 0, 1) ** 1.4
        rr = r * flare * (1 + .10 * noise(np.stack([np.cos(A) * 1.6 + i * 9, np.sin(A) * 1.6, Z * .22], -1).reshape(-1, 3), 1., 2).reshape(A.shape)) - (.045 * furrow - .014 * noise(q_, 2.3, 6)).reshape(A.shape)
        bend = .10 * r * np.sin(Z * .3 + i * 2)
        mesh(f"trunk {i}", np.stack([c0[0] + rr * np.cos(A) + bend, c0[1] + rr * np.sin(A), Z], -1).reshape(-1, 3), grid(nu, nv, close_v=True)[:, ::-1], bark)
        toc = np.arctan2(door[1] - c0[1], door[0] - c0[0])
        nest = [(rng.uniform(-1.8, 6.5), rng.uniform(-1.35, 1.35)) for _ in range(int(9 + d * .8))]            # little villages
        for k in range(int(130 + 16 * d)):
            v_ = nest[rng.integers(0, len(nest))]
            hz, ha = v_[0] + rng.normal(0, .55), toc + np.clip(v_[1] + rng.normal(0, .40), -1.6, 1.6)
            h = .026 * np.exp(rng.uniform(0, 1.25)) * (1 + d * .012)
            rad0 = r * (1 + .9 * np.exp(-(hz + 6) / 2.2) - .010 * hz)
            rad0 *= 1 + .10 * noise(np.array([[np.cos(ha) * 1.6 + i * 9, np.sin(ha) * 1.6, hz * .22]]), 1., 2)[0]
            rr_ = rad0 + h * .42
            cc = np.array([c0[0] + rr_ * np.cos(ha) + .10 * r * np.sin(hz * .3 + i * 2), c0[1] + rr_ * np.sin(ha), hz])
            # every nest has its own shape between a pear, an onion and a long drop, hangs a little crooked and is held by a twig that grows out of the bark
            k1, k2 = rng2.uniform(0, 1), rng2.uniform(0, 1)
            pear = np.array([(.02, -1.25), (.30, -1.12), (.62, -.80), (.88, -.28), (.94, .20), (.78, .62), (.50, .92), (.24, 1.10), (.10, 1.24), (.02, 1.26)])
            onion = np.array([(.02, -.98), (.42, -.92), (.80, -.66), (1.05, -.20), (1.02, .22), (.76, .56), (.40, .80), (.18, 1.02), (.09, 1.24), (.02, 1.26)])
            drop = np.array([(.02, -1.52), (.20, -1.38), (.44, -1.02), (.66, -.42), (.78, .16), (.70, .60), (.46, .92), (.22, 1.10), (.10, 1.24), (.02, 1.26)])
            pr = (pear * (1 - k1) + onion * k1) * (1 - k2 ** 2) + drop * k2 ** 2
            pr = pr * (rng2.uniform(.88, 1.12), 1.)
            t0 = rng.uniform()
            tl = rot((np.cos(ha + 1.57), np.sin(ha + 1.57), 0), rng2.normal(0, 5)) @ rot((np.cos(ha), np.sin(ha), 0), rng2.normal(0, 5))
            top_ = cc + np.array([0, 0, 1.24 * h])
            hang = lambda V: (V - top_) @ tl.T + top_
            hb, wb = Bag(), rng2.uniform(.03, .075)
            lathe(hb, catmull(np.array(pr) * h, 4), cc, 20, None, t0, lambda a_, z_: 1 + wb * np.sin(z_ / h * 13 + a_ * .5))
            houses.add(hang(hb.V[0]), hb.F[0], t0, hb.U[0])
            out_ = np.array([np.cos(ha), np.sin(ha), 0])
            up_ = h * rng2.uniform(.35, 1.1)
            twig = [top_ - out_ * (h * .42 + .10) + (0, 0, up_ * .55), top_ - out_ * h * .30 + (0, 0, up_), top_ - out_ * h * .04 + (0, 0, up_ * .62), top_ + (0, 0, -.02 * h)]
            twigs.tube(resample(catmull(np.array(twig), 5), 12), np.linspace(.105, .050, 12) * h, 5, t0)
            pr = catmull(np.array(pr) * h, 4)
            for w in range(rng.integers(1, 4)):                                       # small round windows
                wa, wz = ha + rng.uniform(-1.1, 1.1) * .62, rng.uniform(-.6, .55) * h * .8
                rad = np.interp(wz, pr[:, 1], pr[:, 0])
                aa = np.linspace(0, 6.2832, 11)[:-1]
                rw = h * rng.uniform(.13, .22) * .85
                # the window lies in the skin of the nest and follows its curve: nothing sticks out at the edge
                za, wa_ = wz + np.append(0, np.sin(aa) * 1.15 * rw), wa + np.append(0, np.cos(aa) * rw / rad)
                ra_ = np.interp(za, pr[:, 1], pr[:, 0]) * (1 + wb * np.sin(za / h * 13 + wa_ * .5)) + .012 * h + .0008
                V = hang(np.stack([ra_ * np.cos(wa_), ra_ * np.sin(wa_), za], 1) + cc)
                lights.add(V, np.array([(0, 1 + j, 1 + (j + 1) % 10) for j in range(10)]), rng.uniform(.3, 1.) ** 1.3)
    g = G("far paper")
    z = g.n("SeparateXYZ", out=None, Vector=g.uv()).outputs[1]
    ton = g.attr("tone")
    c = g.ramp(ton, [(0, (.10, .088, .075)), (.5, (.16, .15, .135)), (1, (.23, .205, .17))])
    lit = g.rng(g.m_("FRACT", g.mul(ton, 7.31)), .45, 1.)
    body = g.mul(g.mul(g.m_("POWER", lit, 1.6), .23), g.mul(g.rng(g.n("LayerWeight", out=1, Blend=.4), .9, .05), g.rng(g.m_("ABSOLUTE", g.add(z, -.45)), .55, .0)))
    m = g.out(g.n("AddShader", i0=g.bsdf(Base_Color=c, Roughness=.95, Specular_IOR_Level=.1), i1=g.n("Emission", Color=(1., .40, .115, 1), Strength=body)))
    m.cycles.emission_sampling = "NONE"
    houses.done("houses", m)
    g = G("twig")
    mist2 = g.m_("SUBTRACT", 1., g.m_("EXPONENT", g.mul(g.m_("MAXIMUM", g.add(g.n("CameraData", out=2), -5.), 0.), -.060)))
    tw_ = g.out(g.n("MixShader", i0=mist2, i1=g.bsdf(Base_Color=g.mix(g.attr("tone"), (.060, .055, .050), (.17, .16, .145)), Roughness=.9), i2=g.n("Emission", Color=MOON + (1,), Strength=.8)))
    tw_.cycles.emission_sampling = "NONE"
    twigs.done("twigs", tw_)
    g = G("windows")
    m = g.out(g.n("Emission", Color=(1., .50, .17, 1), Strength=g.mul(g.attr("tone"), 3.4)))
    m.cycles.emission_sampling = "NONE"
    lights.done("windows", m)
    # night sky: mist that catches the moon, brightest low between the trunks
    g = G("night")
    x = g.n("SeparateXYZ", out=None, Vector=g.uv())
    d2 = g.m_("SQRT", g.add(g.m_("POWER", g.add(x.outputs[0], -.47), 2.), g.m_("POWER", g.mul(g.add(x.outputs[1], -.40), .75), 2.)))
    glow = g.m_("EXPONENT", g.mul(d2, -7.5))
    n = g.noise(g.v("MULTIPLY", g.uv(), (9, 5, 1)), 1., 5, .6)
    c = g.mix(glow, (.010, .015, .025), (.105, .138, .175))
    c = g.mix(1., c, g.ramp(n, [(.3, .72), (.7, 1.22)]), "MULTIPLY")
    m = g.out(g.n("Emission", Color=c, Strength=1.))
    m.cycles.emission_sampling = "NONE"
    ax = np.array([np.sin(np.radians(28)), np.cos(np.radians(28)), 0])
    sd = np.array([ax[1], -ax[0], 0])
    far = door + ax * 42
    V = np.array([far - sd * 45 + (0, 0, -14), far + sd * 45 + (0, 0, -14), far + sd * 45 + (0, 0, 32), far - sd * 45 + (0, 0, 32)])
    mesh("night", V, np.array([[0, 1, 2, 3]]), m, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float))
    # the moon stands low behind the door, a little to the right
    from mathutils import Vector
    l = bpy.data.lights.new("moon", "SUN")
    l.energy, l.color, l.angle = 1.1, (.55, .74, 1.), np.radians(1.2)
    o = link(bpy.data.objects.new("moon", l))
    o.rotation_euler = Vector((-.62, -1.50, -.36)).to_track_quat("-Z", "Y").to_euler()
    # through the window it reaches only the right end of the desk, a pale blue patch with a hard edge as soon as the camera is far enough away: it sinks before that
    dim_ = float(os.environ.get("MOTH_MOON", .22))

    def fade(t):
        l.energy = 1.1 * (1 - (1 - dim_) * ease(t, 14.75, 15.35))
    move.call(fade)
    for n in bpy.data.objects:
        if n.name.startswith(("trunk", "houses", "windows", "night", "twigs")):
            n.visible_shadow = False
    # moonlight that grazes the trunks from the left and from behind
    lamp("moon on trunks", door + ax * 9 - sd * 7 + np.array([0, 0, 6]), 1500, (.66, .80, 1.), 1.5, "AREA", door + ax * 7 + np.array([0, 0, .5]))
    lamp("moon on trunks 0", door - sd * 4.2 + ax * .4 + np.array([0, 0, 4.5]), 520, (.62, .78, 1.), 1.2, "AREA", door + ax * 6 + np.array([0, 0, .3]))
    lamp("moon on trunks 2", door + ax * 20 - sd * 10 + np.array([0, 0, 8]), 2600, (.66, .80, 1.), 2., "AREA", door + ax * 15 + np.array([0, 0, .5]))


# ------------------------------------------------------------ lamps in cloth
def m_cloth(name, col, thread=5200., dirt=.35):
    g = G(name)
    uv = g.uv()
    p = g.pos()
    x = g.n("SeparateXYZ", out=None, Vector=uv)
    wob = g.mul(g.noise(p, 40, 2), .012)
    w1 = g.n("TexWave", dict(wave_type="BANDS", bands_direction="X"), out=1, Vector=g.v("ADD", uv, g.n("CombineXYZ", i0=wob, i1=wob)), Scale=thread / 20, Distortion=.6, Detail=1.)
    w2 = g.n("TexWave", dict(wave_type="BANDS", bands_direction="Y"), out=1, Vector=g.v("ADD", uv, g.n("CombineXYZ", i0=wob, i1=wob)), Scale=thread / 20, Distortion=.6, Detail=1.)
    wv = g.m_("MULTIPLY", g.add(g.mul(w1, .5), .5), g.add(g.mul(w2, .5), .5))
    slub = g.noise(g.v("MULTIPLY", uv, (6, 60, 1)), 4., 4, .7)
    st = g.noise(p, 11, 4, .6)
    ton = g.attr("tone")
    c = g.mix(ton, col, tuple(np.array(col) * (.80, .62, .48)))
    c = g.mix(g.mul(g.rng(st, .45, .75), dirt), c, tuple(np.array(col) * (.42, .33, .26)))
    c = g.mix(1., c, g.ramp(g.add(g.mul(wv, .35), g.mul(slub, .65)), [(.22, .62), (.62, 1.10)]), "MULTIPLY")
    b = g.bump(g.add(g.mul(wv, .3), slub), .0010, .8)
    d = g.n("BsdfDiffuse", Color=c, Roughness=.5, Normal=b)
    t = g.n("BsdfTranslucent", Color=g.mix(1., g.n("Gamma", Color=c, Gamma=1.25), g.mix(g.rng(g.n("LayerWeight", out=1, Blend=.5), .10, .95), (1.25, 1.25, 1.25), (.080, .060, .046)), "MULTIPLY"), Normal=b)
    s = g.n("MixShader", i0=.62, i1=d, i2=t)
    sh = g.n("LightPath", out=1)
    return g.out(g.n("MixShader", i0=g.mul(sh, .93), i1=s, i2=g.n("BsdfTransparent")))


def cloth_lamp(bags, c, r, h, rng, kind, tie):
    """a lamp body wrapped in a square of cloth, gathered and tied. kind 0 hangs, 1 stands"""
    k = 112
    sd = rng.uniform(0, 99)
    if kind == 0:                                                       # tied at the top, the ends stand up like a flower
        pr = [(.02, -1.), (.42, -.97), (.76, -.78), (.97, -.38), (1.0, .05), (.86, .45), (.55, .78), (.26, .97), (.17, 1.06), (.26, 1.20), (.46, 1.38), (.60, 1.50)]
        neck = 1.05
    else:                                                               # laid over and tied round the foot
        pr = [(1.02, -1.), (.90, -.93), (.66, -.82), (.60, -.76), (.80, -.60), (.98, -.25), (1.0, .10), (.90, .50), (.66, .80), (.34, .96), (.02, 1.01)]
        neck = -.77
    p = catmull(np.array(pr) * (r, h / 2), 6)
    z = p[:, 1] / (h / 2)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    Z, A = np.meshgrid(z, a, indexing="ij")
    amp = .060 + .20 * np.exp(-np.abs(Z - neck) / .42)
    q3 = np.stack([np.cos(A) * 1.6 + sd, np.sin(A) * 1.6, Z * .35], -1).reshape(-1, 3)
    q4 = np.stack([np.cos(A) * 4.2 + sd, np.sin(A) * 4.2, Z * .30], -1).reshape(-1, 3)
    tw_ = rng.uniform(-.9, .9)
    q5 = np.stack([np.cos(A + Z * tw_) * 2.3 + sd, np.sin(A + Z * tw_) * 2.3, Z * .22], -1).reshape(-1, 3)
    crease = np.exp(-np.abs(noise(q5, 1.5, 6)) / .10)
    pl = (.55 * (1 - 2 * np.abs(noise(q4, 1., 2))) + .7 * noise(q3, 1.4, 1) + .95 * crease - .3).reshape(A.shape)
    R = p[:, 0][:, None] * (1 + amp * pl) + r * .02 * noise(q3 * 3, 1., 5).reshape(A.shape)
    ZZ = p[:, 1][:, None] + (h * .10 * noise(np.stack([np.cos(A) * 1.4, np.sin(A) * 1.4 + sd, A * 0], -1).reshape(-1, 3), 1.6, 3).reshape(A.shape)) * (np.clip((Z - 1.05) / .45, 0, 1) if kind == 0 else np.clip((-.8 - Z) / .2, 0, 1))
    V = np.stack([R * np.cos(A), R * np.sin(A), ZZ], -1).reshape(-1, 3) + c
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    uv = np.stack(np.broadcast_arrays(a[None] * r * 1.0, L[:, None]), -1).reshape(-1, 2)
    bags["cloth"][rng.integers(0, len(bags["cloth"]))].add(V, grid(len(p), k, close_v=True)[:, ::-1], rng.uniform(0, 1), uv)
    # string: three turns and a bow end
    ra = np.interp(neck, z[:40] if kind == 0 else z, p[:, 0][:40] if kind == 0 else p[:, 0]) * 1.10 + .002
    t = np.linspace(0, 2 * np.pi * 3, 90)
    tw = max(.0016, r * .022)
    S = np.stack([ra * np.cos(t), ra * np.sin(t), neck * h / 2 + (t / t.max() - .5) * tw * 6 + .001 * np.sin(t * 5)], 1) + c
    bags["string"].tube(S, tw, 7, rng.uniform())
    for sg in (-1, 1):
        e = np.array([(ra, 0, 0), (ra + r * .25, sg * r * .15, -r * .10), (ra + r * .30, sg * r * .30, -r * .45), (ra + r * .22, sg * r * .28, -r * .75)])
        bags["string"].tube(resample(catmull(e, 6), 14) @ rot((0, 0, 1), sd * 77).T + c + np.array([0, 0, neck * h / 2]), tw * .8, 6, .5)
    if kind == 0 and tie is not None:
        n = 30
        l = np.linspace(0, 1, n)[:, None]
        top = np.asarray(tie, float)
        st = c + np.array([0, 0, neck * h / 2])
        P = st * (1 - l) + top * l + np.stack([.004 * np.sin(l[:, 0] * 9 + sd), .004 * np.cos(l[:, 0] * 7 + sd), 0 * l[:, 0]], 1)
        bags["string"].tube(P, tw * .8, 6, .3)


def anchor(sh, x, y, neck, low=None):
    """where the string of a lamp is made fast. Under the dome: at the ceiling. Near the wall: on a wooden peg that sticks out of the wall. Returns the end of the string and the point of the wall (or None)"""
    dy = y - CEN[1]
    dy = dy / LONG if dy < 0 else dy
    rr, az = np.hypot(x, dy), np.arctan2(dy, x)
    s = np.linspace(sh.len * .30, sh.len - .01, 500)
    P = sh.at(np.full(500, az), s, .012) - CEN
    R = np.hypot(P[:, 0], np.where(P[:, 1] < 0, P[:, 1] / LONG, P[:, 1]))
    zc = float(np.interp(rr, R[::-1], P[::-1, 2]))
    if zc > 2.55 and low is None:
        return np.array([x, y, zc + .012]), None
    z = low or min(max(float(np.interp(rr + .085, R[::-1], P[::-1, 2])), neck + .035), zc - .012)
    k = np.abs(P[:, 2] - z).argmin()
    return np.array([x, y, z]), P[k] + CEN


def peg(pegs, wads, strings, top, wall, tw):
    """the end of a lamp string: a loop round a peg in the wall, or a knot in a wad of paper under the ceiling"""
    sd = float(top[0] * 31 + top[1] * 17)
    if wall is None:
        V, F = ball((0, 0, 0), 1., 10, 16)
        V = V * (.030, .030, .016) * (1 + .25 * noise(V * 1.4 + sd, 1., 3))[:, None]
        wads.add(V + top + (0, 0, .002), F, .4)
        return
    d = np.array([top[0] - wall[0], top[1] - wall[1], 0.])
    ln = max(np.linalg.norm(d), .02)
    d = unit(d)
    side = np.array([-d[1], d[0], 0])
    p = [wall - d * .03 + (0, 0, -.006), wall + d * ln * .45 + side * .003 + (0, 0, -.004), top + (0, 0, .001), top + d * .020 + (0, 0, .008), top + d * .030 + (0, 0, .034)]
    l = resample(catmull(np.array(p), 8), 26)
    pegs.tube(l, np.interp(np.linspace(0, 1, 26), [0, .5, .9, 1], [.0125, .0105, .0092, .0066]) * (1.35 if ln > .3 else 1.) * (1 + .10 * noise(l * 90 + sd, 1., 2)), 12, .5)
    a = np.linspace(0, 2 * np.pi * 2.2, 40)
    strings.tube(top + np.outer(np.cos(a) * .0122, side) + np.outer(np.sin(a) * .0122, (0, 0, 1.)) + np.outer((a / a.max() - .5) * tw * 5, d), tw * .8, 6, .3)
    V, F = ball((0, 0, 0), 1., 12, 18)
    V = V * .033 * (1 + .30 * noise(V * 1.5 + sd, 1., 3))[:, None]
    V = np.outer(V[:, 0], d) * .55 + np.outer(V[:, 1], side) + np.outer(V[:, 2], (0, 0, 1.))
    wads.add(V + wall + d * .004, F, .4)


def lamps(sh, rng, shelf_spots, t):
    # a weak light from the camera's side for the moment in which the roof of the wings closes: without it the hind body between them is a black hole
    fill = lamp("fill back", (-.25, -3.2, 1.0), 1., (1., .80, .60), .9, "AREA", (0, -.8, .75))
    fill.visible_camera = fill.visible_glossy = False
    watts = float(os.environ.get("MOTH_FILL", 7.))

    def fills(t):
        fill.data.energy = watts * ease(t, 15.36, 15.50)
    move.call(fills)
    legs = float(mo.switch("MOTH_LEGLIGHT", "1.2", "0"))         # W: a low narrow light on the two hind legs that carry the moth, from the camera's side. It stays under the wings and is out before they come down
    # "out height aim-out aim-height spread": how far left and right they stand, how high, where they look. From above they light the floor too, so that one sees her feet stand on it and throw a shadow. Low (.55 .10 .33 .085 .42) they shone under the desk on the paper wall, and only the feet were bright
    xo, zo, xa, za, sp = (float(v) for v in mo.switch("MOTH_LEGLAMP", ".55 .42 .33 .10 .42", ".55 .10 .33 .085 .42").split())
    beams = []
    for i, x in enumerate((-1, 1)) if legs else ():
        l_ = lamp(f"leg light {i}", (.03 + xo * x, -1.72, zo), legs, (1., .74, .50), .12, "AREA", (.03 + xa * x, -.76, za))
        l_.data.spread = sp
        l_.visible_camera = l_.visible_glossy = False
        beams.append(l_)

    def beam(t):
        for l_ in beams:
            l_.data.energy = legs * ease(t, 13.45, 13.90) * (1 - ease(t, 14.80, 15.15))
    if legs:
        move.call(beam)
    # light cue: while the screen is open the two strong lamps are low, so that the screen is the bright thing in the room. They come up while the wings open
    cue = lambda t: .19 + .51 * ease(t, 12.65, 13.85)
    cols = [(.80, .66, .43), (.78, .58, .29), (.74, .55, .32), (.68, .62, .49), (.85, .76, .56)]
    ms = [m_cloth(f"cloth {i}", c) for i, c in enumerate(cols)]
    bags = dict(cloth=[Bag() for _ in cols], string=Bag())
    # place (x, y, z), radius, height, power (W), colour
    H = [  # the big ones that make the light of the picture
        ((-1.22, -1.62, 2.30), .150, .33, 62., CREAMY), ((.20, -1.40, 2.52), .115, .25, 2., CREAMY), ((-1.42, .10, 1.55), .10, .22, 13., CREAMY), ((1.42, -.52, 1.58), .100, .22, 30., CREAMY),
        ((1.86, -.72, 2.10), .115, .26, 3.0, WARM), ((.10, .32, 2.40), .110, .24, 2.0, WARM), ((-1.02, .34, 2.10), .105, .24, 1.1, WARM), ((.72, -.28, 2.46), .085, .19, 1.4, AMBER)]
    more = [(-.42, .62, 2.12, .075), (-.62, .10, 2.35, .06), (-1.45, .02, 2.02, .085), (-1.62, -.42, 2.16, .06), (.52, .50, 2.40, .055), (.46, .06, 2.52, .07), (1.98, -.30, 1.90, .07), (-.10, -.22, 2.60, .06),
            (1.35, .22, 2.28, .05), (-1.78, -2.35, 1.98, .085), (1.80, -2.45, 1.92, .09), (1.42, -3.25, 2.12, .07), (-1.62, -3.45, 1.98, .075), (.80, -2.95, 2.46, .06), (-1.50, -1.62, 2.42, .055), (1.70, -1.55, 2.30, .06), (1.06, -.75, 2.50, .075), (-1.15, -.36, 2.36, .07), (-.30, .88, 1.92, .055), (-.85, .72, 1.90, .06), (1.92, -1.02, 2.02, .08), (-1.80, .02, 1.72, .055), (.32, .86, 2.13, .045), (-.15, .55, 2.48, .05), (-1.30, .40, 2.32, .045)]
    for x, y, z, r in more:
        H.append(((x, y, z), r, r * rng.uniform(2., 2.7), .8 * (r / .07) ** 2 * rng.uniform(.5, 1.1), [AMBER, WARM, AMBER][rng.integers(0, 3)]))
    S = []
    for (x, y, z), r in shelf_spots:
        S.append(((x, y, z + r * 1.05), r, r * 2.1, .8 * (r / .07) ** 2 * rng.uniform(.5, 1.1), [AMBER, WARM][rng.integers(0, 2)]))
    n = 0
    pegs, wads, none = Bag(), Bag(), dict(cloth=[Bag() for _ in cols], string=Bag())
    for kind, L in ((0, H), (1, S)):
        for c, r, h, w, col in L:
            c = np.array(c)
            top = None
            gone = kind == 0 and n in (3, 32)                                # 3: only its light is left (behind the right wing). 32: hung inside the wall
            if kind == 0:
                jx, jy = rng.normal(0, .03), rng.normal(0, .03)
                neck = c[2] + 1.05 * h / 2
                # lamp 2 hangs on a wooden arm, low: its string would cross the big lantern and seem to run into the open wing
                top, wall = anchor(sh, c[0], c[1], neck, neck + .055 if n == 2 else None)
                if wall is None:
                    top, _ = anchor(sh, c[0] + jx, c[1] + jy, neck)
                if not gone:
                    peg(pegs, wads, bags["string"], top, wall, max(.0016, r * .022))
            cloth_lamp(none if gone else bags, c, r, h, rng, kind, top)
            if kind == 1:                                                   # a wooden floor in the tied foot: through the open foot the light burned a white disc into the board
                lathe(pegs, np.array([(.001, -.005), (.57, -.005), (.60, 0), (.57, .005), (.001, .005)]) * (r, r) + (0, 0), c + (0, 0, -.76 * h / 2), 36, None, .3)
            if n == 0:                                                       # the main lamp has a dark cap, its light falls down onto the wings
                # it stands outside the cloth: inside it lit only the half before its own plane, a hard white wedge at the lower right
                aim = np.array([.10, -.78, 1.05])
                at = c + unit(aim - c) * (r + .06)
                w = w * (np.linalg.norm(aim - at) / np.linalg.norm(aim - c)) ** 2
                o = lamp("lamp key", at, w, col, .24, "AREA", tuple(aim), None, 118)
                move.num(o.data, "energy", lambda t, w=w: w * cue(t))
                o.visible_camera = False
                o = lamp(f"lamp {n}", c + (0, 0, -.10 * r), 3.4, col, r * .5)
                move.num(o.data, "energy", lambda t: 2.2 + 6.5 * cue(t))
            else:
                o = lamp(f"lamp {n}", c + (rng.normal(0, .12 * r), rng.normal(0, .12 * r), (-.40 if kind == 0 else .15) * r), w, col, r * .32)          # standing on a shelf: high up, otherwise it burns a white disc into the board
                if w > 20:
                    move.num(o.data, "energy", lambda t, w=w: w * cue(t))
                elif n == 2:                                                 # stands behind the left wing until 15.1 s and lights it from there. When the wings fold one sees the lantern itself: burnt out with 13 W
                    move.num(o.data, "energy", lambda t, w=w: w + (4.5 - w) * ease(t, 14.90, 15.12))
            o.visible_camera = False                                         # nobody looks into the light itself: through the opening below one sees glowing cloth
            n += 1
    pegs.done("pegs", m_wood("peg wood", (.20, .125, .068), (.42, .29, .17), .6, 2.))
    wads.done("wads", bpy.data.materials["paper"])
    for b, m in zip(bags["cloth"], ms):
        b.done("lamp " + m.name, m)
    g = G("string")
    c = g.mix(g.attr("tone"), (.36, .26, .16), (.55, .45, .32))
    tw = g.n("TexWave", dict(bands_direction="DIAGONAL"), out=1, Vector=g.uv(), Scale=60.)
    bags["string"].done("string", g.out(g.bsdf(Base_Color=c, Roughness=.85, Normal=g.bump(tw, .0008, .8))))
    print("LAMPS", n, flush=True)


# ------------------------------------------------------------ shelves and what stands on them
def m_wood(name, a, b, rough=.45, scale=1., coat=0., along=0):
    """growth rings cut lengthwise: contour lines of a stretched soft field, pores, stains"""
    g = G(name)
    p = g.obj()
    st = [3.4, 3.4, 3.4]
    st[along] = .42
    q = g.v("MULTIPLY", p, tuple(np.array(st) * scale))
    n = g.noise(q, 1., 3, .45, .25)
    r = g.m_("FRACT", g.mul(n, 15.))
    r = g.mul(g.rng(r, 0., .80), g.rng(r, 1., .90))
    st2 = [330., 330., 330.]
    st2[along] = 9.
    f = g.noise(g.v("MULTIPLY", p, tuple(np.array(st2) * scale)), 1., 4, .7)
    big = g.noise(p, 3.2, 4, .6)
    c = g.mix(g.add(g.mul(r, .55), g.mul(big, .35)), a, b)
    c = g.mix(.55, c, g.mix(1., c, g.ramp(f, [(.36, .42), (.60, 1.20)]), "MULTIPLY"))
    dirt = g.noise(p, 8, 5, .65)
    c = g.mix(g.mul(g.rng(dirt, .5, .72), .55), c, tuple(np.array(a) * .42))
    ro = g.add(rough, g.mul(g.add(g.noise(p, 26, 5, .7), -.5), .45))
    m = g.out(g.bsdf(Base_Color=c, Roughness=ro, Coat_Weight=coat, Coat_Roughness=.14, Normal=g.bump(g.add(g.mul(r, .20), g.mul(f, .80)), .00022, .8)))
    if name == "desk wood":                                              # from far away and flat the right end mirrors the blue forest behind the window, a pale patch with a hard edge. While the open wings hide the desk its wood gets dull
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        dull = lambda t: 1 - .88 * ease(t, 14.3, 14.9)
        gloss = b.inputs["Specular IOR Level"].default_value
        move.num(b.inputs["Specular IOR Level"], "default_value", lambda t: gloss * dull(t))
        move.num(b.inputs["Coat Weight"], "default_value", lambda t: coat * dull(t))
    return m


def shelves(sh, rng, paper, q):
    """ledges of pulp that grow out of the wall. Returns places for lamps"""
    bag = Bag()
    spots, things = [], []
    # angle from, to (degrees), height, depth
    for a0, a1, z, dep in ((95, 138, 1.98, .20), (100, 150, 1.52, .23), (92, 146, 1.08, .24), (2, 26, 1.86, .20), (-6, 27, 1.34, .24), (150, 169, 1.90, .16), (178, 197, 1.42, .22), (181, 199, 1.92, .17), (-26, -12, 1.62, .20)):
        n, k = 60, 9
        a = np.radians(np.linspace(a0, a1, n))
        s = np.interp(z, sh.p[:200, 1], sh.L[:200])
        d = dep * np.sin(np.linspace(0, np.pi, n)) ** .35 * (1 + .12 * noise(np.stack([a * 5, a * 0 + z, a * 0], 1), 1., 3))
        cross = [(0, -.13), (.25, -.085), (.6, -.045), (.90, -.032), (1.0, -.018), (1.0, -.004), (.95, 0.004), (.5, 0), (0, 0.004)]
        P = []
        for u, h in cross:
            w = sh.at(a, np.full(n, s), 0.)
            i = sh.inward(a, np.full(n, s))
            i[:, 2] = 0
            i = unit(i)
            q_ = w + i * (d * u)[:, None]
            q_[:, 2] = z + h * (1 + .3 * noise(np.stack([a * 6, a * 0 + u, a * 0 + z], 1), 1., 5)) + .006 * noise(np.stack([a * 9, a * 0 + u * 3, a * 0 + z], 1), 1., 7)
            P.append(q_)
        P = np.stack(P, 1)
        if a0 == 100:                                                    # the blanket lies here, its loose end hangs over the front edge
            i = np.hypot(P[:, 4, 0] + .81, P[:, 4, 1] - .95).argmin()
            ang = np.arctan2(CEN[1] - P[i, 4, 1], CEN[0] - P[i, 4, 0])
            FOLD[:] = [P[i, 4] * (1, 1, 0) - .070 * np.array([np.cos(ang), np.sin(ang), 0]) + (0, 0, P[i, 5:8, 2].max() + .003), ang]
        bag.add(P.reshape(-1, 3), grid(n, len(cross)), .35 + .3 * rng.uniform(), np.stack(np.broadcast_arrays((a * 2.2)[:, None], np.linspace(0, .35, len(cross))[None]), -1).reshape(-1, 2))
        L = (a1 - a0) * np.pi / 180 * 2.1
        x = .10
        while x < L - .10:
            f = x / L
            i = int(f * (n - 1))
            pt = (P[i, 7] * .75 + P[i, 5] * .25) if rng.uniform() < .5 else P[i, 7]
            r = rng.uniform(.035, .078)
            kind = rng.choice(["lamp", "jar", "jar", "jar", "seed", "book", "none"], p=[.27, .17, .14, .10, .14, .12, .06])
            if kind == "lamp":
                spots.append((tuple(pt), r))
                x += r * 2.3
            else:
                w = {"jar": rng.uniform(.028, .045), "seed": .05, "book": .10, "none": .04}[kind]
                things.append((kind, pt, w, np.arctan2(CEN[1] - pt[1], CEN[0] - pt[0])))
                x += w * 2.1 + .015
    bag.done("shelves", paper)
    things = [x for x in things if np.linalg.norm(np.asarray(x[1]) - FOLD[0]) > .165]
    blanket(*FOLD)
    return spots, things


def m_glass(name, col, rough=.02):
    g = G(name)
    gl = g.n("BsdfGlass", Color=col, Roughness=rough, IOR=1.46)
    tp = g.n("BsdfTransparent", Color=tuple(np.array(col) ** .5))
    lp = g.n("LightPath", out=None)
    f = g.m_("MAXIMUM", lp.outputs[1], g.mul(lp.outputs[2], 1.))
    return g.out(g.n("MixShader", i0=f, i1=gl, i2=tp))


def shelf_things(things, rng, mats, q, sh=None):
    glass, honey, seeds, books, corks = Bag(), Bag(), Bag(), Bag(), Bag()
    HP, HC = [], []
    for kind, p, w, ang in things:
        p = np.asarray(p, float) + (0, 0, .002)
        if kind == "jar":
            h = w * rng.uniform(1.9, 2.9)
            pr = [(.02, 0), (.92, 0), (1., .06), (1., .62), (.90, .78), (.62, .88), (.60, .96), (.70, 1.0), (.66, 1.0), (.55, .96), (.57, .87), (.84, .765), (.94, .60), (.94, .08), (.02, .05)]
            lathe(glass, catmull(np.array(pr) * (w, h), 3), p, 40)
            f = rng.uniform(.25, .75)
            lathe(honey, np.array([(.02, .055 * h), (.90 * w, .055 * h), (.932 * w, .10 * h), (.932 * w, .60 * h * f + .1 * h), (.90 * w, .60 * h * f + .105 * h), (.02, .60 * h * f + .102 * h)]), p, 32, None, rng.uniform())
            lathe(corks, np.array([(.02, .93 * h), (.54 * w, .93 * h), (.60 * w, 1.10 * h), (.55 * w, 1.13 * h), (.02, 1.13 * h)]), p, 20, None, rng.uniform())
        elif kind == "seed":                                              # dry heads on stalks in a small pot
            h = .055
            lathe(corks, np.array([(.02, 0), (.75, 0), (.95, .3), (1., .7), (.85, 1.), (.75, 1.), (.85, .7), (.02, .3)]) * (.034, h), p, 26, None, .1)
            for _ in range(rng.integers(4, 8)):
                d = unit(np.array([rng.normal(0, .35), rng.normal(0, .35), 1.]))
                l = rng.uniform(.10, .20)
                e = p + (0, 0, h * .5) + d * l + np.array([0, 0, -.02])
                m_ = p + (0, 0, h * .5) + d * l * .5 + rng.normal(0, .004, 3)
                rr = rng.uniform(.010, .018)
                tone = rng.uniform(.3, 1)
                free = sh.room_at(e) if sh is not None else 1.
                if free < .012:                                              # would stand completely inside the paper wall: nobody sees it
                    continue
                if free < .036 + rr:                                         # leans into the paper: head on this side, stem behind the sheet, so the head seemed to float
                    v = np.array([np.cos(ang), np.sin(ang), 0.]) * (.036 + rr - free) * 1.15
                    e = e + v
                    m_ = m_ + v * .5
                st = resample(catmull([p + (0, 0, h * .4), m_, e], 8), 14)
                seeds.tube(st, np.linspace(.0022, .0017, 14), 7, .62)              # thinner ones get lost in front of the wall, then the heads seem to float
                pr = catmull(np.array([(.1, -1.1), (.75, -.75), (1., 0), (.85, .7), (.45, .95), (.75, 1.12), (.80, 1.2), (.1, 1.1)]) * rr, 3)
                lathe(seeds, pr, e, 20, None, tone, lambda a_, z_: 1 + .06 * np.cos(a_ * 9))
        elif kind == "book":
            z = 0
            for _ in range(rng.integers(3, 8)):
                th = rng.uniform(.004, .009)
                box(books, p + (rng.normal(0, .004), rng.normal(0, .004), z + th / 2), (rng.uniform(.15, .19), rng.uniform(.11, .14), th), .0012, rot((0, 0, 1), np.degrees(ang) + 90 + rng.normal(0, 5)), rng.uniform())
                z += th + .0006
    glass.done("jars", m_glass("jar glass", (.93, .95, .90)))
    g = G("nectar")
    c = g.ramp(g.attr("tone"), [(0, (.55, .17, .02)), (.5, (.78, .42, .08)), (1, (.40, .06, .02))])
    honey.done("nectar", g.out(g.bsdf(Base_Color=c, Roughness=.15, Subsurface_Weight=.6, Subsurface_Radius=(.03, .012, .004), Subsurface_Scale=1.)))
    corks.done("corks", m_wood("cork", (.20, .115, .06), (.34, .21, .12), .8, 2.))
    seeds.done("seed heads", m_wood("seed", (.17, .11, .06), (.36, .26, .15), .8, 3.))
    books.done("sheets", mats["leafwood"])


FOLD = []


def blanket(p, ang):
    """a silk blanket, folded six times, its last layer hangs over the edge of the shelf. p = place on the shelf, ang = where the room is"""
    ey = np.array([np.cos(ang), np.sin(ang), 0])
    ex = np.array([-ey[1], ey[0], 0])
    L, r = [], .0056
    for k in range(6):
        z, d = .004 + k * 2 * r, 1 if k % 2 == 0 else -1
        L += [(d * y, z) for y in np.linspace(-.066, .058 if k < 5 else .066, 9)]
        if k < 5:
            L += [(d * .062 + d * r * 1.25 * np.sin(a), z + r - r * np.cos(a)) for a in np.linspace(.35, np.pi - .35, 6)]
    # the last layer runs to the back; a loose end comes over the top to the front and down
    zt = L[-1][1]
    L += [(-.072, zt + .005), (-.064, zt + .0105), (-.02, zt + .0112), (.03, zt + .0112), (.058, zt + .009), (.0745, zt - .004), (.080, zt - .030), (.0815, zt - .062), (.0835, zt - .096)]
    L = resample(catmull(np.c_[np.array(L), np.zeros(len(L))], 6), 260)[:, :2]
    nu, nv = 70, len(L)
    x = np.linspace(-1, 1, nu)
    X, J = np.meshgrid(x, np.arange(nv), indexing="ij")
    s = J / nv
    k3 = lambda a, b, c: np.stack([a, b, c], -1).reshape(-1, 3)
    nz = lambda a, b, sd: noise(k3(a, b, a * 0), 1., sd).reshape(X.shape)
    w = .122 * (1 + .025 * noise(k3(s * 14, s * 0, s * 0), 1., 3).reshape(X.shape))
    Y = L[J, 0] + .0040 * nz(X * 1.6, s * 14, 4)
    Z = L[J, 1] + (.0010 + .0028 * s) * nz(X * 1.9, s * 9, 5) + .0009 * nz(X * 7, s * 30, 6)
    hang = np.clip((s - .93) / .07, 0, 1)
    Y += hang * .006 * np.sin(X * 7 + 1.2 * nz(X * 2, s * 0, 7))                   # small folds where it hangs
    Z += np.clip(.0025 - Z, 0, 1) * (Y < .07)
    P = np.asarray(p) + (X * w)[..., None] * ex + Y[..., None] * ey + Z[..., None] * np.array([0, 0, 1.])
    g = G("blanket silk")
    sx = g.n("SeparateXYZ", out=None, Vector=g.uv())
    a, b = sx.outputs[0], sx.outputs[1]
    st = g.add(g.mul(g.rng(b, .945, .950), g.rng(b, .972, .967)), g.mul(g.rng(b, .980, .982), g.rng(b, .990, .988)))
    c = g.mix(g.noise(g.uv(), 9., 3), (.50, .385, .235), (.62, .50, .33))
    c = g.mix(g.mul(st, .9), c, (.27, .060, .022))
    weave = g.noise(g.v("MULTIPLY", g.uv(), (900, 260, 1)), 1., 2)
    o = mesh("blanket", P.reshape(-1, 3), grid(nu, nv), g.out(g.bsdf(Base_Color=c, Roughness=g.add(.30, g.mul(weave, .18)), Specular_IOR_Level=.55, Sheen_Weight=.35, Sheen_Roughness=.35, Subsurface_Weight=.10, Subsurface_Radius=(.01, .006, .003), Normal=g.bump(weave, .00025, .6))), np.stack([X * .5 + .5, s], -1).reshape(-1, 2))
    m = o.modifiers.new("thick", "SOLIDIFY")
    m.thickness, m.offset = .0030, 0


# ------------------------------------------------------------ cradle with the caterpillar
def cradle(sh, rng, q):
    from animal import Loft, fur, m_fur
    c = np.array([1.50, -.22, 1.90])
    ax = unit(np.array([-.72, .66, .0]))                                  # head end towards the middle of the picture
    sd = np.array([-ax[1], ax[0], 0])
    up = np.array([0, 0, 1.])
    # cloth boat
    nu, nv = 120, 60
    U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    wd = .128 * (1 - np.abs(U) ** 2.6) + .010
    an = V * 1.50
    gather = 1 + .10 * np.cos(V * 26 + 2 * np.sin(U * 3)) * np.abs(U) ** 3
    X = U * .285
    Y = wd * np.sin(an) * gather
    Z = -.105 * (1 - np.abs(U) ** 3) * np.cos(an) * gather + .095 * np.abs(U) ** 2.2 + .012 * np.abs(V) ** 6
    nz = .006 * noise(np.stack([U * 4, V * 3, U * 0], -1).reshape(-1, 3), 1.6, 3).reshape(U.shape)
    P = c + X[..., None] * ax + (Y + nz)[..., None] * sd + (Z + nz)[..., None] * up
    mesh("cradle", P.reshape(-1, 3), grid(nu, nv), m_cloth("cradle silk", (.74, .69, .58), 5200, .25), np.stack([X, V * .15], -1).reshape(-1, 2), {"tone": np.full(nu * nv, .15)})
    b = Bag()
    zc = float(anchor(sh, c[0], c[1], 0.)[0][2])
    for e in (-1, 1):
        k = c + ax * e * .285 + up * .10
        top = np.array([c[0] + ax[0] * e * .10, c[1] + ax[1] * e * .10, zc])
        for j in range(4):
            l = np.linspace(0, 1, 24)[:, None]
            o = rng.normal(0, .010, 3)
            b.tube(k + (top + o - k) * l + np.stack([.003 * np.sin(l[:, 0] * 11 + j * 2), .003 * np.cos(l[:, 0] * 9 + j), l[:, 0] * 0], 1), .0011, 5, .8)
        t = np.linspace(0, 6.2832 * 4, 80)
        b.tube(k + np.stack([.013 * np.cos(t), .013 * np.sin(t), (t / t.max() - .5) * .018], 1), .0016, 6, .6)
    g = G("silk thread")
    b.done("cradle strings", g.out(g.bsdf(Base_Color=(.70, .62, .48), Roughness=.6)))
    # the caterpillar: lies in the cradle, front third raised over the edge
    f = lambda x, y, z: c + ax * x + sd * y + up * z
    line = [f(-.185, 0, .030), f(-.125, .003, -.012), f(-.045, .0, -.030), (f(.035, -.004, -.014)), f(.095, -.012, .030), f(.128, -.022, .088), f(.142, -.036, .142), f(.156, -.056, .178)]
    seg = 11.5

    def bulge(s, ph):
        x = np.clip(s, 0, 1) * seg
        k = np.abs(np.sin(x * np.pi)) ** .42
        fold = np.exp(-(((x % 1) - .62) / .09) ** 2)
        side = np.exp(-((np.abs(ph) - 1.75) / .22) ** 2)
        return .845 + .165 * k - .030 * fold + .040 * side * k
    from animal import unit as _u
    L = Loft(line, [.018, .046, .052, .053, .052, .050, .044, .030], [.018, .044, .050, .051, .050, .048, .042, .029], X=unit(np.cross(line[-1] - line[0], up)), n=240, bulge=bulge)
    nu, nv = (420, 160) if q == "still" else (200, 80)
    s, ph = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-np.pi, np.pi, nv, endpoint=False), indexing="ij")
    P, N, T = L.at(s.ravel(), ph.ravel())
    P = P + N * (.0010 * noise(P, 90, 2) + .0005 * noise(P, 260, 3))[:, None]
    g = G("caterpillar")
    sp = g.attr("sp", 1)
    x = g.n("SeparateXYZ", out=None, Vector=sp)
    n1 = g.noise(g.pos(), 45, 4)
    n2 = g.noise(g.pos(), 420, 3)
    c1 = g.mix(g.rng(n1, .3, .7), (.30, .44, .115), (.47, .58, .22))
    c1 = g.mix(g.rng(x.outputs[1], .55, .95), c1, (.55, .66, .42))                          # paler back
    c1 = g.mix(g.mul(g.rng(x.outputs[2], .55, .95), .7), c1, (.16, .26, .060))               # folds between the rings
    c1 = g.mix(g.rng(n2, .60, .72), c1, (.66, .72, .50))
    k = g.bsdf(Base_Color=c1, Roughness=g.rng(n1, .3, .7, .30, .48), Subsurface_Weight=.55, Subsurface_Radius=(.012, .016, .005), Subsurface_Scale=1., Normal=g.bump(n2, .0004, .6), Coat_Weight=.12, Coat_Roughness=.2)
    x_ = s.ravel() * seg
    fold = 1 - np.abs(np.sin(x_ * np.pi)) ** .5
    mesh("caterpillar", P, grid(nu, nv, close_v=True), g.out(k), None, {"sp": np.stack([s.ravel(), np.cos(ph.ravel()) * .5 + .5, fold], 1)})
    # warts with bristles: five rows
    rng2 = np.random.default_rng(4)
    warts = Bag()
    R, Nn, Tt = [], [], []
    for i in range(10):
        for a in (-1.95, -1.15, -.42, .42, 1.15, 1.95):
            ss_ = np.array([(i + 1.0) / seg])
            p_, n_, t_ = L.at(ss_, np.array([a]))
            warts.add(*__import__("animal").ball(p_[0] - n_[0] * .001, .0050, 8, 12), rng2.uniform())
            R.append(p_[0] + n_[0] * .003)
            Nn.append(n_[0])
            Tt.append(t_[0])
    g = G("wart")
    warts.done("warts", g.out(g.bsdf(Base_Color=g.mix(g.attr("tone"), (.70, .24, .035), (.80, .42, .07)), Roughness=.35, Subsurface_Weight=.3, Subsurface_Radius=(.01, .004, .001))))
    R, Nn, Tt = np.repeat(np.array(R), 4, 0), np.repeat(np.array(Nn), 4, 0), np.repeat(np.array(Tt), 4, 0)
    fm = m_fur()
    fur("caterpillar bristles", R, Nn, unit(rng2.normal(0, 1, Nn.shape)), .024, (.20, .15, .07), (.75, .66, .42), 5, .0014, .00016, fm, rng2, k=5, clump=.1, lift=1.0, sag=0, wild=.4)
    # head: a round capsule, two small groups of eyes, jaws, a leaf in the feet
    h, hd = L.c[-1] + L.T[-1] * .012, L.T[-1]
    fwd = unit(np.array([-1.55, -1.0, .10]))                                # looks at the pointer in the upper middle of the picture
    x1 = unit(np.cross(fwd, up))
    u1 = np.cross(x1, fwd)
    M = np.stack([x1, fwd, u1], 1)
    ball = __import__("animal").ball
    cap = Bag()
    for e in (-1, 1):
        cap.add(*ball(h + M @ np.array([.0105 * e, .004, .003]), 1, 26, 34, (.0215, .0215, .0275), M), .4)
    cap.add(*ball(h + M @ np.array([0, .018, -.017]), 1, 14, 18, (.012, .008, .007), M), .7)
    for e in (-1, 1):
        cap.tube(resample(catmull([h + M @ np.array([.013 * e, .021, -.016]), h + M @ np.array([.017 * e, .027, -.021]), h + M @ np.array([.018 * e, .030, -.027])], 5), 8), np.linspace(.0024, .0009, 8), 8, .9)
    g = G("capsule")
    c2 = g.mix(g.attr("tone"), (.32, .42, .13), (.50, .36, .13))
    c2 = g.mix(g.rng(g.noise(g.pos(), 160, 4), .5, .7), c2, (.20, .22, .07))
    cap.done("caterpillar head", g.out(g.bsdf(Base_Color=c2, Roughness=.24, Coat_Weight=.4, Coat_Roughness=.08, Subsurface_Weight=.25, Subsurface_Radius=(.006, .008, .003))))
    ey = Bag()
    for e in (-1, 1):
        for a in np.linspace(-1.1, 1.4, 5):
            d = unit(np.array([.72 * e + .22 * np.cos(a) * e, .66, -.18 + .26 * np.sin(a)]))
            ey.add(*ball(h + M @ (np.array([.0105 * e, .004, .001]) + d * np.array([.0215, .0215, .0275]) * 1.0), .0025, 10, 12))
    g = G("small eye")
    ey.done("caterpillar eyes", g.out(g.bsdf(Base_Color=(.006, .005, .005), Roughness=.07)))
    legs = Bag()
    for i, s0 in enumerate((.90, .845, .785)):
        for e in (-1, 1):
            p_, n_, t_ = L.at(np.array([s0]), np.array([np.pi - .55 * e]))
            q0 = p_[0]
            q1, q2 = q0 + n_[0] * .016 + fwd * .003, q0 + n_[0] * .024 + fwd * .012
            legs.tube(resample(catmull([q0 - n_[0] * .004, q1, q2], 6), 10), np.linspace(.0068, .0014, 10), 10, .5)
    legs.done("caterpillar legs", bpy.data.materials["capsule"])
    # leaf held in front of the mouth, half eaten
    g = G("leaf")
    lu = g.n("SeparateXYZ", out=None, Vector=g.uv())
    vv = g.m_("ABSOLUTE", g.add(lu.outputs[1], -.5))
    rib = g.rng(vv, .0, .035, 1., 0.)
    wv = g.n("TexWave", dict(bands_direction="X"), out=1, Vector=g.n("CombineXYZ", i0=g.add(lu.outputs[0], g.mul(vv, -.7)), i1=0., i2=0.), Scale=4.2)
    r2 = g.rng(wv, .90, .99)
    lc = g.mix(g.noise(g.pos(), 60, 4), (.045, .115, .020), (.095, .190, .035))
    lc = g.mix(g.m_("MAXIMUM", rib, g.mul(r2, .7)), lc, (.24, .34, .12))
    s1 = g.bsdf(Base_Color=lc, Roughness=.42, Normal=g.bump(g.m_("MAXIMUM", rib, r2), .0008, .6))
    lm = g.out(g.n("MixShader", i0=.35, i1=s1, i2=g.n("BsdfTranslucent", Color=(.16, .32, .04, 1))))
    n_, m_ = 90, 44
    U, V = np.meshgrid(np.linspace(0, 1, n_), np.linspace(-1, 1, m_), indexing="ij")
    w = .040 * np.sin(np.pi * np.clip(U, .001, 1) ** .8) ** .8 * (1 + .05 * np.sin(U * 90))
    o = h + M @ np.array([.0, .030, -.030])
    a1, b1 = unit(M @ np.array([.30, .35, -.88])), unit(M @ np.array([.95, .0, .32]))
    nn = np.cross(a1, b1)
    Pp = o + (U * .15 - .03)[..., None] * a1 + (V * w)[..., None] * b1 + ((V ** 2) * .010 - .10 * (U - .3) ** 2 * .25)[..., None] * nn
    F = grid(n_, m_)
    ctr = np.stack([U, V], -1).reshape(-1, 2)[F].mean(1)
    bite = np.zeros(len(F), bool)
    for bu, bv, br in ((.02, .55, .18), (.16, 1.05, .17), (.30, .95, .12), (.03, -.2, .10), (.42, 1.1, .10)):
        bite |= np.hypot((ctr[:, 0] - bu) * 1.0, (ctr[:, 1] - bv) * .30) < br * (.9 + .1 * np.sin(ctr[:, 1] * 60)) * .55
    mesh("leaf", Pp.reshape(-1, 3), F[~bite], lm, np.stack([U, V * .5 + .5], -1).reshape(-1, 2))


STOOL = [float(x) for x in (mo.switch("MOTH_STOOL", "3 272 .10 .12") or "").split()]      # "legs angle radius forward", empty: the stool of the approved pictures
# ------------------------------------------------------------ desk, stool, laptop, dolls, cup
def desk(rng, q, mats):
    b = Bag()
    # top: one old slab with a wavy natural edge towards the moth
    nu, nv = 200, 90
    x = np.linspace(-.665, .665, nu)
    cross = [(-1, -.052), (-1.0, -.030), (-.997, -.012), (-.990, -.004), (-.975, -.0008), (-.94, 0), (.94, 0), (.98, -.001), (1., -.008), (1., -.050), (.9, -.056), (-.9, -.056), (-1, -.052)]
    C = np.array(cross)
    front = -.352 + .012 * noise(np.stack([x * 3, x * 0, x * 0], 1), 1., 3) + .003 * noise(np.stack([x * 22, x * 0, x * 0], 1), 1., 4)
    P = []
    for u, z in resample(C, 90):
        y = np.where(u < 0, front * -u + .02 * (1 + u), .395 * u + .02 * (1 - u))
        P.append(np.stack([x * (1 - .006 * (z < -.03)), y, np.full(nu, .80 + z) + .0010 * noise(np.stack([x * 6, x * 0 + u * 2, x * 0], 1), 1., 5)], 1))
    P = np.stack(P, 1)
    b.add(P.reshape(-1, 3), grid(nu, 90))
    for e in (0, nu - 1):
        c = P[e].mean(0)
        b.add(np.vstack([c[None], P[e]]), np.array([(0, 1 + i, 1 + (i + 1) % 90) + (0,) for i in range(90)])[:, [0, 1, 2, 2]])
    b.done("desk top", mats["desk"])
    b = Bag()
    for sx in (-1, 1):
        for y in (-.25, .30):
            l = resample(catmull([(sx * .56, y, .76), (sx * .575, y, .40), (sx * .60, y * 1.04, .0)], 10), 30)
            b.tube(l, .030 + .004 * noise(l, 9, 2), 14)
        l = resample(np.array([(sx * .575, -.25, .33), (sx * .575, .30, .35)], float), 20)
        b.tube(l, .017, 10)
    b.done("desk legs", mats["desk"])
    # stool
    b = Bag()
    c = np.array([.03, -.690, 0])
    pr = [(.02, .455), (.150, .455), (.172, .465), (.180, .480), (.176, .496), (.160, .503), (.02, .496)]
    lathe(b, catmull(pr, 5), c, 72, None, 0., lambda a, z: 1 + .010 * np.sin(a * 3 + 1) + .004 * np.sin(a * 11))
    n_, a_, r_, y_ = STOOL or (4, 0., .185, 0.)                 # legs, how far it is turned, how far the feet stand from the middle, how far these feet move to the front
    for a in np.radians((40, 135, 220, 315)) if not STOOL else np.radians(a_ + np.arange(n_) * 360 / n_):
        d = np.array([np.cos(a), np.sin(a), 0])
        l = resample(catmull([c + d * min(.115, r_ * .75) + (0, 0, .462), c + d * (.62 * r_ + .035 if STOOL else .150) + (0, y_ * .5, .24), c + d * r_ + (0, y_, 0)], 8), 24)
        b.tube(l, .017, 12)
    b.done("stool", mats["stool"])


def m_lacquer():
    """dark red lacquer, polished by use: rubbed through to the wood at the edges, fine circular scratches, dust and prints"""
    g = G("lacquer")
    p = g.obj()
    e = g.n("NewGeometry", out=7)
    n = g.noise(p, 90, 5, .65)
    c = g.mix(g.noise(p, 6, 3), (.060, .0095, .0055), (.105, .020, .0095))
    worn = g.rng(g.add(e, g.mul(g.add(n, -.5), .12)), .530, .575)
    c = g.mix(worn, c, (.23, .115, .050))
    sc = g.noise(g.v("MULTIPLY", p, (30, 900, 900)), 1., 2, .5)
    fp = g.noise(p, 38, 4, .6)
    dust = g.rng(g.noise(p, 2600, 2, .5), .70, .76)
    r = g.add(g.add(.16, g.mul(g.rng(fp, .45, .7), .20)), g.mul(worn, .3))
    c = g.mix(g.mul(dust, .35), c, (.35, .30, .24))
    return g.out(g.bsdf(Base_Color=c, Roughness=r, Coat_Weight=.55, Coat_Roughness=g.add(.06, g.mul(g.rng(fp, .4, .7), .16)), Normal=g.bump(g.add(g.mul(n, .3), g.mul(sc, .7)), .00005, .7)))


def m_silk():
    """oiled silk in front of the picture: clear where the clip is, glowing like a lantern towards the frame, threads both ways.
    While the clip still fills the film picture nothing of the silk lies over it (k = 0), otherwise the picture would change when it gets its edges"""
    g = G("oiled silk")
    kv, lv = g.n("Value", out=None), g.n("Value", out=None)
    move.num(kv.outputs[0], "default_value", lambda t: ease(t, 10.0, 11.6))
    move.num(lv.outputs[0], "default_value", lit)
    k = kv.outputs[0]
    uv = g.uv()                                                       # metres from the middle of the clip
    x = g.n("SeparateXYZ", out=None, Vector=uv)
    X, Y = x.outputs[0], x.outputs[1]
    w = g.mul(g.noise(uv, 30, 2), .004)
    slubx = g.noise(g.v("MULTIPLY", uv, (30, 1500, 1)), 1., 3, .6)
    sluby = g.noise(g.v("MULTIPLY", uv, (1500, 30, 1)), 1., 3, .6)
    tx = g.m_("SINE", g.mul(g.add(X, w), 6.2832 / .00052))
    ty = g.m_("SINE", g.mul(g.add(Y, w), 6.2832 / .00058))
    weave = g.add(g.mul(tx, .5), g.mul(ty, .5))                        # -1..1
    slub = g.add(g.rng(slubx, .52, .75), g.rng(sluby, .54, .78))
    # distance outside the clip (rounded rectangle)
    R = post.RADIUS * post.scale("moth")
    dx = g.m_("MAXIMUM", g.add(g.m_("ABSOLUTE", X), -(.150 - R)), 0.)
    dy = g.m_("MAXIMUM", g.add(g.m_("ABSOLUTE", Y), -(.084375 - R)), 0.)
    d = g.m_("MAXIMUM", g.add(g.m_("SQRT", g.add(g.mul(dx, dx), g.mul(dy, dy))), -R), 0.)
    outside = g.rng(d, .0002, .0016)
    veil = g.m_("MAXIMUM", outside, k)                                 # how much of the weave lies over the clip
    glow = g.m_("EXPONENT", g.mul(d, -16.))
    cloud = g.noise(uv, 14, 4, .6)
    e = g.mul(g.mul(outside, g.add(g.mul(glow, .44), .060)), g.add(.55, g.mul(cloud, .9)))
    e = g.mul(e, g.add(g.add(1., g.mul(weave, .30)), g.mul(slub, .45)))
    # the lantern light comes from above: it fades slowly down the sides and is weak below the clip, where the small gray lines of the app stand. No edge anywhere
    low = g.rng(g.add(Y, g.mul(g.add(g.noise(uv, 7, 3), -.5), .045)), -.100, .045, .15, 1.)
    e = g.mul(g.mul(e, low), lv.outputs[0])
    clear = g.add(1., g.mul(veil, g.add(g.add(-.07, g.mul(weave, .045)), g.mul(slub, -.07))))
    tr = g.n("BsdfTransparent", Color=g.n("CombineColor", i0=clear, i1=clear, i2=g.m_("POWER", clear, 1.3)))
    em = g.n("Emission", Color=(1., .60, .27, 1), Strength=e)
    s = g.n("AddShader", i0=tr, i1=em)
    gl = g.n("BsdfGlossy", Color=(1, .95, .88, 1), Roughness=.22, Normal=g.bump(g.add(g.mul(weave, .5), slub), .00012, .7))
    fr = g.mul(g.n("Fresnel", IOR=1.33), g.add(g.mul(outside, .42), g.mul(k, .10)))
    m = g.out(g.n("MixShader", i0=fr, i1=s, i2=gl))
    m.cycles.emission_sampling = "FRONT"
    return m


def lit(t):
    """the screen goes out in the moment the lid is shut"""
    return 1 - ease(t, mo.SHUT - .012, mo.SHUT + .022)


def away(o, on):
    """a piece of the screen that is not there yet (or no more) waits 100 m further down"""
    def f(t):
        z = 0. if on(t) else -100.
        if o.location[2] != z:
            o.location = (0, 0, z)
    move.call(f)


ONE_CLIP = False


def clip_shown():
    """function second -> file for the film. The kitchen's pictures move as soon as its folder holds enough of them (60 between 9.75 and 12.75 s; every second one is enough).
    With only a few there it is one picture all the time, because single ones would flash"""
    inner = post.INNER["moth"]
    d = f"{os.environ.get('WORLDS_CLIPS', post.ROOT + '/cache/clips')}/{inner}"
    a, b = film.frame(film.EDGE["moth"]), film.frame(film.LID["moth"])
    have = np.array(sorted(int(n[1:6]) for n in (os.listdir(d) if os.path.isdir(d) else []) if len(n) == 10 and n[0] == "f" and n[1:6].isdigit() and n.endswith(".exr")), int)
    k = int(((have >= a) & (have <= b)).sum())
    print(f"SCREEN of the moth's laptop: {k} pictures of the {inner} from {a} to {b} in {d}: {'they move' if k >= 60 else 'one picture all the time'}", flush=True)
    if k < 60:
        one = f"{d}.exr" if os.path.exists(f"{d}.exr") else f"{post.ROOT}/cache/clips/{inner}.exr"
        return lambda t: one
    return lambda t: f"{d}/f{have[max(int(np.searchsorted(have, film.frame(t), side='right')) - 1, 0)]:05d}.exr"


def screen(sc, LID, inv, q):
    """the post as common/post.py lays it out (post.put), but every state of it is there from the start and only the one of this second is in its place"""
    w = "moth"
    k = post.scale(w)
    root = bpy.data.objects.new("SCREEN", None)
    sc.collection.objects.link(root)
    ink, dim = post._emit("POST_INK", post.INK), post._emit("POST_DIM", post.DIM)
    W, H = post.SCREEN[0] * k, post.SCREEN[1] * k
    post._mesh("POST_PLATE", [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], [(0, 1, 2, 3)], post._emit("POST_PLATE", post.PLATE), w, 0, root)
    W, H = post.CLIP * k, post.CLIP * k * 9 / 16
    P = post.rounded(0, 0, W, H, post.RADIUS * k)
    cm = post._clip_material(w, move.NOW[0])
    post._mesh("POST_CLIP", P, [tuple(range(len(P)))], cm, w, .0001, root, [(p[0] / W + .5, p[1] / H + .5) for p in P])
    im = next((n.image for n in cm.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
    if im is not None:
        shown = clip_shown() if ONE_CLIP else lambda t: post.clip_picture(w, t)

        def clip(t):
            p = shown(t)
            if im.filepath != p:
                im.filepath = p
                im.reload()
        move.call(clip)
    # caption: what is written already, then letter by letter, and the text cursor behind the last one
    E, em = post.EMS[w], post.EMS[w] * k * .98
    x0 = -post.CLIP / 2 * k
    adv = em * post.ADVANCE[w]
    post._signs(w, post.CAPTION[:post.READY], x0, post.CAP_Y * k, em, ink, root, .0001, name="POST_CAPTION")
    typed = lambda t: post.typed(w, t) - post.READY
    for i, c in enumerate(post.CAPTION[post.READY:]):
        have = set(o.name for o in bpy.data.objects)
        post._signs(w, c, x0 + adv * (post.READY + i), post.CAP_Y * k, em, ink, root, .0001, name=f"POST_LETTER_{i}")
        for o in [o for o in bpy.data.objects if o.name not in have]:
            away(o, lambda t, i=i: typed(t) > i)
    cw = E * .075 * k
    cx = x0 + adv * post.READY + E * .14 * k
    y = lambda f: (post.CAP_Y + E * f) * k
    cur = post._mesh("POST_CURSOR", [(cx, y(-.22)), (cx + cw, y(-.22)), (cx + cw, y(.82)), (cx, y(.82))], [(0, 1, 2, 3)], post._emit("POST_BLUE_LINE", (.05, .30, 1.0)), w, .0001, root)
    U = post.frame(w)[1]

    def cursor(t):
        s_ = t - film.EDGE[w]
        on = t < film.CLICK[w] and (s_ < post.KEYS[-1] + .35 or (s_ - post.KEYS[-1]) % 1.06 < .53)
        cur.location = tuple(U * adv * typed(t) + (0, 0, 0. if on else -100.))
    move.call(cursor)
    for line, y_ in zip(post.GRAY[w], post.GRAY_Y):
        post.write(w, line, x0, y_ * k, post.GRAY_EM * k, dim, root, .0001, name="POST_GRAY")
    lx, ly, ls = (q_ * k for q_ in post.LOGO)
    for q_ in (1.0, .62, .26):
        a = post.rounded(lx, ly, ls * q_, ls * q_, ls * q_ * .16, 6)
        b = post.rounded(lx, ly, ls * q_ - ls * .15, ls * q_ - ls * .15, max(ls * q_ * .16 - ls * .06, ls * .01), 6)
        m = len(a)
        if q_ > .3:
            post._mesh("POST_LOGO", a + b, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], ink, w, .0001, root)
        else:
            post._mesh("POST_LOGO", a, [tuple(range(m))], ink, w, .0001, root)
    # the button: blue, pressed, done
    bx, by, bw, bh = (q_ * k for q_ in post.BUTTON)
    for n, (col, z, word, on) in enumerate(((post.BLUE, 1., "Post", lambda c: c < 0), ((.010, .095, .52), .965, "Post", lambda c: 0 <= c < .13), ((.045, .047, .052), 1., "Posted", lambda c: c >= .13))):
        have = set(o.name for o in bpy.data.objects)
        post._mesh(f"POST_BUTTON_{n}", post.rounded(bx, by, bw * z, bh * z, bh * z * .5), [tuple(range(56))], post._emit(f"POST_BUTTON_{n}", col), w, .0001, root)
        post.write(w, word, bx, by - .0032 * k * z, .0088 * k * z, ink, root, .0002, name=f"POST_WORD_{n}", align="CENTER")
        for o in [o for o in bpy.data.objects if o.name not in have]:
            away(o, lambda t, on=on: on(t - film.CLICK[w]))
    # the point of light
    at0 = post.pointer(w, 11.1)
    have = set(o.name for o in bpy.data.objects)
    post._soft_disc(w, at0, .0042 * k, (9, 7.6, 5.4), .0003, root)
    V = post.frame(w)[2]
    for o in [o for o in bpy.data.objects if o.name not in have]:
        def light(t, o=o):
            p = post.pointer(w, t)
            M = mo.lid_frame(t)
            d = (0, 0, -100.) if p is None else U * (p[0] - at0[0]) + V * (p[1] - at0[1])
            N = np.eye(4)
            N[:3, 3] = d
            return M @ N
        move.obj(o, light)
    for m in bpy.data.materials:
        if m.name.startswith(("POST_", "POINTER")):
            for n in m.node_tree.nodes:
                if n.type == "EMISSION":
                    v = n.inputs[1].default_value
                    move.num(n.inputs[1], "default_value", lambda t, v=v: v * lit(t))
    root.parent = LID
    root.matrix_parent_inverse = inv


def laptop(sc, rng, q, mats):
    lac = m_lacquer()
    C, U, V, N, clip = post.frame("moth")
    hs = .1475
    H = C - V * hs - N * .004                                          # hinge line
    LID = bpy.data.objects.new("LID", None)
    sc.collection.objects.link(LID)
    inv = Matrix.Translation(H).inverted()

    def on_lid(o):
        o.parent = LID
        o.matrix_parent_inverse = inv
    M = np.stack([U, V, N], 1)
    P = lambda u, v, n: C + U * u + V * v + N * n
    w, h = .2085, .1305
    b = Bag()
    bw = .0165
    for c, s in (((0, h + bw / 2 - .001, 0), (2 * w + 2 * bw, bw, .0125)), ((0, -h - bw / 2 + .001, 0), (2 * w + 2 * bw, bw, .0125)), ((w + bw / 2 - .001, 0, 0), (bw, 2 * h + .001, .0121)), ((-w - bw / 2 + .001, 0, 0), (bw, 2 * h + .001, .0121))):
        box(b, P(*(np.array(c) + (0, 0, -.0012))), s, .0022, M, 0., 3)
    box(b, P(0, 0, -.0080), (2 * w + 1.6 * bw, 2 * h + 1.6 * bw, .0050), .0018, M, 0., 3)
    on_lid(b.done("lid frame", lac))
    # silk
    nu, nv = 60, 40
    a, c = np.meshgrid(np.linspace(-w - .002, w + .002, nu), np.linspace(-h - .002, h + .002, nv), indexing="ij")
    sag = .0010 + .0006 * noise(np.stack([a * 9, c * 9, a * 0], -1).reshape(-1, 3), 1., 3).reshape(a.shape)
    Q = C + a[..., None] * U + c[..., None] * V + sag[..., None] * N
    F = grid(nu, nv)
    on_lid(mesh("silk", Q.reshape(-1, 3), F, m_silk(), np.stack([a, c], -1).reshape(-1, 2)))
    # stitches that hold the silk in the frame
    st = Bag()
    for u in np.arange(-w + .004, w - .003, .0075):
        for sg in (-1, 1):
            j = rng.normal(0, .0006)
            st.tube(resample(np.array([P(u + j, sg * (h - .0035), .0018), P(u + .001, sg * (h - .0005), .0030), P(u + .0015 - j, sg * (h + .004), .0053)]), 6), .00045, 5, rng.uniform())
    for v in np.arange(-h + .004, h - .003, .0075):
        for sg in (-1, 1):
            j = rng.normal(0, .0006)
            st.tube(resample(np.array([P(sg * (w - .0035), v + j, .0018), P(sg * (w - .0005), v + .001, .0030), P(sg * (w + .004), v + .0015 - j, .0050)]), 6), .00045, 5, rng.uniform())
    on_lid(st.done("stitches", bpy.data.materials["string"] if "string" in bpy.data.materials else lac))
    screen(sc, LID, inv, q)
    # what the bright screen gives to collar, face and desk. The light sits on the lid, sinks with it and goes out with it
    gl = lamp("screen glow", mo._C + mo._N * .010, 1., (1., .70, .40), (.30, .17), "AREA", mo._C + mo._N * 1.)
    on_lid(gl)
    gl.visible_camera = gl.visible_glossy = False
    power = float(os.environ.get("MOTH_GLOW", .55))

    def glow(t):
        gl.data.energy = power * lit(t)
    move.call(glow)

    def lid(t):
        M = np.eye(4)
        M[:3, 3] = H
        return mo.lid_frame(t) @ M
    move.obj(LID, lid)
    # base
    b = Bag()
    zb = .8005
    y1, y0 = H[1] - .008, H[1] - .008 - .300
    box(b, (0, (y0 + y1) / 2, zb + .0075), (.450, y1 - y0, .0150), .0030, None, 0., 3)
    for sx in (-.15, .15):                                               # wooden hinge rolls
        l = np.array([(sx - .035, H[1], H[2]), (sx + .035, H[1], H[2])])
        b.tube(resample(l, 6), .0062, 16)
    b.done("laptop base", lac)
    k = Bag()
    soft = {k_: Bag() for _, k_ in mo.TAPS}                                # keys that go down while we look
    top = zb + .0150
    pitch = .0268
    for r_ in range(5):
        for c_ in range(15):
            x = (c_ - 7) * pitch + (r_ % 2 - .5) * .006
            y = y1 - .026 - r_ * .0262
            w_ = .0226 if not (r_ == 4 and 4 <= c_ <= 9) else .0268
            box(soft.get((r_, c_), k), (x, y, top + .0020 + rng.normal(0, .00012)), (w_, .0222, .0060), .0022, rot((rng.normal(), rng.normal(), 0), rng.normal(0, .5)), rng.uniform(), 2)
    g = G("keys")
    col = g.mix(g.attr("tone"), (.42, .33, .215), (.56, .46, .32))
    p = g.obj()
    grime = g.rng(g.noise(p, 55, 4), .4, .7)
    col = g.mix(g.mul(grime, .45), col, (.20, .13, .075))
    km = g.out(g.bsdf(Base_Color=col, Roughness=g.add(.28, g.mul(grime, .25)), Subsurface_Weight=.15, Subsurface_Radius=(.004, .002, .001), Normal=g.bump(g.noise(g.v("MULTIPLY", p, (80, 900, 900)), 1., 3), .0001, .5)))
    k.done("keys", km)

    def sink(r_c):
        j = [i for i, (_, q_) in enumerate(mo.TAPS) if q_ == r_c]

        def f(t):
            M = np.eye(4)
            M[2, 3] = -mo.DOWN * sum(mo.press(t, i) for i in j)
            return M
        return f
    for r_c, b_ in soft.items():
        move.obj(b_.done("keys %d %d" % r_c, km), sink(r_c))
    # carved letters: the moth's own signs
    V_, F_, SV = [], [], {}
    code = "qwertyuiopasdfghjklzxcvbnm0123456789" * 3
    i = 0
    for r_ in range(5):
        for c_ in range(15):
            if r_ == 4 and 4 <= c_ <= 9:
                continue
            x, y = (c_ - 7) * pitch + (r_ % 2 - .5) * .006, y1 - .026 - r_ * .0262
            v, f = post._strokes(post.moth_sign(code[i]), x, y - .0035, .0105)
            i += 1
            if (r_, c_) in soft:
                SV[r_, c_] = ([(a_, b_, top + .00512) for a_, b_ in v], f)
                continue
            F_ += [tuple(k_ + len(V_) for k_ in q_) for q_ in f]
            V_ += [(a_, b_, top + .00512) for a_, b_ in v]
    g = G("sign ink")
    im = g.out(g.bsdf(Base_Color=(.045, .022, .012), Roughness=.6))
    for r_c, (V_, F_) in [(None, (V_, F_))] + list(SV.items()):
        me = bpy.data.meshes.new("signs")
        me.from_pydata(V_, [], F_)
        me.materials.append(im)
        o = link(bpy.data.objects.new("signs", me))
        if r_c:
            move.obj(o, sink(r_c))
    # touchpad: polished shell inlay
    b = Bag()
    box(b, (0, y0 + .066, top + .0002), (.145, .098, .0014), .0006, None, .5)
    g = G("pad")
    pc = g.mix(g.noise(g.obj(), 25, 4), (.145, .082, .045), (.215, .130, .072))
    pad = b.done("touchpad", g.out(g.bsdf(Base_Color=pc, Roughness=g.rng(g.noise(g.obj(), 40, 4), .35, .7, .20, .42), Coat_Weight=.2)))

    def give(t):                                                          # the pad gives a little under the foot
        M = np.eye(4)
        M[2, 3] = -.0009 * mo.click(t)
        return M
    move.obj(pad, give)
    return LID


def small_things(rng, q, mats):
    """dolls, cup, a few scales and crumbs on the desk"""
    # dolls: turned wood, painted. The person (solid, 5 cm) and the new one, a moth (8 cm)
    z = .8012
    prof = catmull([(.02, 0), (.30, 0), (.335, .02), (.355, .10), (.365, .24), (.340, .38), (.275, .52), (.225, .585), (.215, .62), (.235, .70), (.240, .78), (.215, .89), (.140, .97), (.02, 1.)], 6)
    for name, pos, h, turn in (("doll person", (-.318, .060), .050, 24), ("doll moth", (-.385, .030), .082, 18)):
        b = Bag()
        lathe(b, prof * h, (0, 0, 0), 96)
        g = G(name)
        x = g.n("SeparateXYZ", out=None, Vector=g.v("SCALE", g.obj(), s=1 / h))
        X, Y, Z = x.outputs
        ln = lambda v, c, w: g.rng(g.m_("ABSOLUTE", g.add(v, -c)), w, w * .7)
        el = lambda cx, cz, rx, rz: g.m_("SQRT", g.add(g.m_("POWER", g.m_("DIVIDE", g.add(X, -cx), rx), 2.), g.m_("POWER", g.m_("DIVIDE", g.add(Z, -cz), rz), 2.)))
        front = g.m_("LESS_THAN", Y, .02)
        on = lambda f: g.mul(front, f)
        if name == "doll person":
            c = g.mix(g.rng(Z, .60, .615), (.21, .22, .24), (.050, .024, .014))                    # grey hood below, dark curls above
            c = g.mix(on(g.rng(el(0, .760, .150, .130), 1.02, .97)), c, (.60, .33, .21))            # face
            for e in (-1, 1):
                r = el(.062 * e, .765, .046, .040)
                c = g.mix(on(g.mul(g.rng(r, 1.05, .95), g.rng(r, .72, .82))), c, (.03, .02, .02))     # glasses
                c = g.mix(on(g.rng(el(.062 * e, .765, .012, .013), 1.1, .8)), c, (.02, .012, .01))
            c = g.mix(on(g.rng(el(0, .690, .028, .008), 1.1, .8)), c, (.35, .10, .07))
            c = g.mix(on(g.mul(ln(X, .0, .012), g.rng(Z, .58, .56))), c, (.42, .42, .43))
            c = g.mix(on(g.rng(el(0, .36, .16, .12), 1.02, .98)), c, (.15, .155, .17))
        else:
            c = g.mix(g.rng(Z, .60, .615), (.30, .090, .030), (.62, .48, .32))
            for e in (-1, 1):
                c = g.mix(on(g.rng(el(.30 * e, .24, .20, .34), 1.02, .98)), c, (.45, .27, .15))      # folded wings
                r = el(.19 * e, .30, .085, .085)
                c = g.mix(on(g.rng(r, 1.05, .98)), c, (.012, .010, .010))
                c = g.mix(on(g.rng(r, .74, .68)), c, (.62, .33, .05))
                c = g.mix(on(g.rng(r, .42, .36)), c, (.010, .008, .008))
                c = g.mix(on(g.rng(el(.105 * e, .770, .070, .062), 1.04, .96)), c, (.010, .008, .008))    # black eyes
                c = g.mix(on(g.rng(el(.092 * e, .795, .014, .012), 1.1, .8)), c, (.8, .78, .7))
                c = g.mix(on(g.mul(g.rng(g.m_("ABSOLUTE", g.add(g.add(Z, -.86), g.mul(g.m_("ABSOLUTE", X), -.55))), .010, .006), g.rng(X, 0, .01) if e > 0 else g.rng(X, 0, -.01))), c, (.10, .045, .02))
            c = g.mix(on(g.mul(ln(Z, .545, .012), .9)), c, (.70, .55, .36))
        p = g.obj()
        wearf = g.rng(g.noise(p, 300, 4, .7), .60, .68)
        c = g.mix(g.mul(wearf, .7), c, (.42, .26, .13))
        seam = g.mul(ln(Z, .50, .006), 0. if name == "doll person" else 1.)
        c = g.mix(seam, c, (.03, .015, .01))
        o = b.done(name, g.out(g.bsdf(Base_Color=c, Roughness=.32, Coat_Weight=.5, Coat_Roughness=.12, Normal=g.bump(g.noise(p, 700, 3), .00005, .8))))
        o_ = np.array([*pos, z])

        def stand(t, o_=o_, turn=turn, e=1. if name == "doll moth" else 1.35):
            M = np.eye(4)
            M[:3, :3] = rot((.8, .6, 0), .55 * e * mo.knock(t, mo.SHUT, 7.5 * e)) @ rot((0, 0, 1), turn)
            M[:3, 3] = o_
            return M
        move.obj(o, stand)
    # cup: thin turned bowl, nectar inside
    b = Bag()
    pr = catmull([(.02, 0), (.62, 0), (.68, .05), (.62, .10), (.80, .30), (.98, .62), (1.0, .95), (.985, 1.), (.965, .985), (.945, .62), (.76, .32), (.02, .16)], 5) * (.036, .078)
    c = np.array([*mo.CUP, .8010])
    lathe(b, pr, c, 72, None, 0., lambda a, z_: 1 + .008 * np.sin(a * 2 + 1) + .003 * np.sin(z_ * 900))
    g = G("glaze")
    p = g.obj()
    n = g.noise(p, 45, 5)
    z_ = g.n("SeparateXYZ", out=None, Vector=p).outputs[2]
    gc = g.mix(g.rng(g.add(z_, g.mul(n, .022)), .842, .850), (.26, .155, .085), (.50, .49, .42))
    gc = g.mix(g.rng(g.noise(p, 480, 3), .62, .70), gc, (.14, .085, .05))
    cup = b.done("cup", g.out(g.bsdf(Base_Color=gc, Roughness=g.rng(z_, .84, .855, .65, .18), Coat_Weight=.3, Normal=g.bump(n, .0004, .4))))
    b = Bag()
    lathe(b, np.array([(.0002, .001), (.0335, .001), (.0346, .0018)]), c + (0, 0, .054), 48)
    g = G("cup nectar")
    nectar = b.done("cup nectar", g.out(g.bsdf(Base_Color=(.36, .115, .018), Roughness=.05, Subsurface_Weight=.4, Subsurface_Radius=(.02, .008, .002))))

    def rock(t, slow=1.):                                                  # rocks a little when the lid falls shut
        a = -.30 * mo.knock(t, mo.SHUT, 8. * slow)
        R = rot((.385, .923, 0), a)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R, c - R @ c
        return M
    move.obj(cup, rock)
    move.obj(nectar, lambda t: rock(t, .93))
    # fallen scales on desk and laptop
    n = 420
    x, y = rng.normal(.05, .34, n), rng.normal(-.12, .20, n)
    ok = (np.abs(x) < .63) & (y > -.34) & (y < .38)
    x, y = x[ok], y[ok]
    n = len(x)
    ok = ~((np.abs(x) < .24) & (y > -.355))
    x, y = x[ok], y[ok]
    n = len(x)
    a = rng.uniform(0, 6.28, n)
    l, w = rng.uniform(.0010, .0026, n), rng.uniform(.0006, .0013, n)
    q4 = np.array([(-1, -1), (1, -.7), (1, .7), (-1, 1)])
    P = np.zeros((n, 4, 3))
    P[..., 0] = x[:, None] + q4[None, :, 0] * l[:, None] * np.cos(a)[:, None] - q4[None, :, 1] * w[:, None] * np.sin(a)[:, None]
    P[..., 1] = y[:, None] + q4[None, :, 0] * l[:, None] * np.sin(a)[:, None] + q4[None, :, 1] * w[:, None] * np.cos(a)[:, None]
    P[..., 2] = .8018 + rng.uniform(0, .0012, (n, 4))
    g = G("scales")
    sc_ = g.ramp(g.attr("tone"), [(0, (.10, .045, .02)), (.4, (.32, .13, .05)), (.7, (.55, .42, .28)), (1, (.7, .6, .45))])
    mesh("fallen scales", P.reshape(-1, 3), np.arange(n * 4).reshape(n, 4), g.out(g.bsdf(Base_Color=sc_, Roughness=.5)), None, {"tone": np.repeat(rng.uniform(0, 1, n), 4)})


def dust(rng, q):
    """wing dust in the air: small flakes that turn. 900 float about all the time. 1700 sit on the wings and are shaken off by the shiver and the opening.
    The air from under the shutting lid blows the ones in front of the laptop away, through the last line of light"""
    import animal
    n = 900
    P0 = np.stack([rng.uniform(-1.7, 1.9, n), rng.uniform(-2.0, .7, n), rng.uniform(.5, 2.5, n)], 1)
    v = np.stack([noise(P0, .9, 1), noise(P0, .9, 2), noise(P0, .9, 3) * .6 - .3], 1) * .05
    a, b = unit(rng.normal(0, 1, (n, 3))), unit(rng.normal(0, 1, (n, 3)))
    front = np.array([0, -.34, .83])
    near = P0 - front
    puff = unit(near * (1, 1, .8) + (0, -.05, .06)) * (.13 * np.exp(-(np.linalg.norm(near, axis=1) / .28) ** 2))[:, None]
    wake = unit((P0 - (.0, -.9, 1.3)) * (.4, 1., .3) + rng.normal(0, .25, (n, 3))) * (.16 * np.exp(-(np.linalg.norm(P0 - (0, -.9, 1.3), axis=1) / 1.1) ** 2))[:, None]

    def air(t):
        k1 = 1 - np.exp(-max(t - mo.SHUT + .06, 0) / .16)
        k2 = mo.ease(t, 13.05, 14.7)
        return P0 + v * (t - 12) + puff * k1 * mo.ease(t, mo.SHUT - .06, mo.SHUT + .10) + wake * k2
    # flakes from the wings: where they sit, when they let go, how fast they are then
    m = 1700
    wi = rng.integers(0, 4, m)
    X, Y = np.empty(m), np.empty(m)
    for i in range(4):
        w = "HFHF"[i]
        k = np.nonzero(wi == i)[0]
        x0, x1, y0, y1 = WD.BOX[w]
        c = np.stack([rng.uniform(x0, x1, len(k) * 6), rng.uniform(y0, y1, len(k) * 6)], 1)
        c = c[WD.inside(c, WD.outline(w))][:len(k)]
        X[k], Y[k] = c[:, 0], c[:, 1]
    u = rng.uniform(0, 1, m)
    tb = np.round(np.where(u < .22, 12.86 + .28 * u / .22, 13.10 + .72 * np.maximum((u - .22) / .78, 0) ** .9) * 60) / 60
    zz = [animal.wing_shape("HFHF"[i], X[wi == i], Y[wi == i], (1, 1, -1, -1)[i]) + .0015 for i in range(4)]

    def sit(t):
        B = animal.state(t)
        P = np.empty((m, 3))
        for i in range(4):
            k = wi == i
            P[k] = B["W"](B["wings"][i].put(X[k], Y[k], zz[i]))
        return P
    Pb, Vb = np.empty((m, 3)), np.empty((m, 3))
    for t_ in np.unique(tb):
        k = tb == t_
        A, B_ = sit(float(t_) - .004)[k], sit(float(t_) + .004)[k]
        Pb[k], Vb[k] = (A + B_) / 2, (B_ - A) / .008
    Vb = Vb * .42 + rng.normal(0, .16, (m, 3)) + (0, 0, .05)
    sp = np.linalg.norm(Vb, axis=1, keepdims=True)
    Vb = Vb * 1.5 / (sp + 1.5)
    drift = np.stack([noise(Pb, .9, 1), noise(Pb, .9, 2), noise(Pb, .9, 3) * .6 - .8], 1) * .05
    tau = rng.uniform(.18, .42, m)[:, None]

    def shed(t):
        s_ = np.maximum(t - tb, 0)[:, None]
        P = Pb + Vb * tau * (1 - np.exp(-s_ / tau)) + drift * np.maximum(s_ - tau * (1 - np.exp(-s_ / tau)), 0)
        k = tb > t
        if k.any():
            P[k] = sit(t)[k]
        return P
    a2, b2 = unit(rng.normal(0, 1, (m, 3))), unit(rng.normal(0, 1, (m, 3)))
    # no flake may ever come close to the lens
    ok1, ok2 = np.ones(n, bool), np.ones(m, bool)
    for t_ in np.arange(9.7, 18.8, .35):
        cam = film.cam("moth", t_)[0]
        ok1 &= np.linalg.norm(air(t_) - cam, axis=1) > .55
        if t_ > 13.9:
            ok2 &= np.linalg.norm(shed(float(t_)) - cam, axis=1) > .55
    ok = np.concatenate([ok1, ok2])
    a, b = np.vstack([a, a2]), np.vstack([b, b2])
    b = unit(np.cross(a, b))
    N = len(ok)
    s = rng.lognormal(np.log(.00075), .50, N)[:, None]
    ax, om = unit(rng.normal(0, 1, (N, 3))), rng.uniform(.6, 3.2, N)
    a, b, s, ax, om = a[ok], b[ok], s[ok], ax[ok], om[ok]
    turn = lambda V, t: V * np.cos(om * t)[:, None] + np.cross(ax, V) * np.sin(om * t)[:, None] + ax * (ax * V).sum(1, keepdims=True) * (1 - np.cos(om * t))[:, None]

    def f(t):
        P = np.vstack([air(t), shed(t)])[ok]
        A, B_ = turn(a, t - 12.3) * s * 1.5, turn(b, t - 12.3) * s
        return np.stack([P - A, P - B_, P + A, P + B_], 1).reshape(-1, 3)
    g = G("dust")
    c = g.ramp(g.attr("tone"), [(0, (.45, .25, .12)), (1, (.85, .74, .56))])
    mt = g.out(g.n("MixShader", i0=.5, i1=g.n("BsdfDiffuse", Color=c), i2=g.n("BsdfTranslucent", Color=c)))
    n = len(a)
    o = mesh("dust", f(move.NOW[0]), np.arange(n * 4).reshape(n, 4), mt, None, {"tone": np.repeat(rng.uniform(0, 1, n), 4)})
    o.visible_shadow = False
    move.pts(o, f)


def plain(sc, q):
    """grey surroundings in the size of the real room, for judging movement"""
    g = G("grey room")
    p = g.pos()
    m = g.out(g.bsdf(Base_Color=g.mix(g.rng(g.noise(p, 1.6, 2), .4, .6), (.17, .17, .175), (.23, .23, .235)), Roughness=.9))
    a = np.linspace(0, 2 * np.pi, 97)[:-1]
    pr = np.array([(.01, 0), (1.2, 0), (2.28, 0), (2.38, .10), (2.40, .6), (2.36, 1.4), (2.1, 2.2), (1.5, 2.8), (.7, 3.1), (.01, 3.15)])
    pr = resample(catmull(np.column_stack([pr, pr[:, 0]]), 8), 60)[:, :2]
    P = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a) * np.where(np.sin(a) < 0, LONG + .25, 1.), pr[:, 1:] * np.ones(96)], -1) + CEN
    mesh("grey room", P.reshape(-1, 3), grid(60, 96, close_v=True), m)
    lamp("soft light", (-1.3, -2.3, 2.55), 46, (1., .93, .84), 1.1, "AREA", (.0, -.7, 1.0)).visible_camera = False
    lamp("soft light 2", (1.2, .3, 2.5), 14, (.80, .90, 1.), 1.0, "AREA", (.0, -.6, 1.1)).visible_camera = False
    if os.environ.get("MOTH_CAM") == "side":                              # the side camera sees the side the film never lights
        lamp("side light", (-1.32, .22, 2.12), 42, (1., .96, .90), .9, "AREA", (-.05, -.45, 1.0)).visible_camera = False


def build_move(sc, q):
    rng = np.random.default_rng(3)
    m_ = lambda n, c, r: (lambda g: g.out(g.bsdf(Base_Color=c, Roughness=r)))(G(n))
    mats = dict(desk=m_wood("desk wood", (.085, .046, .024), (.185, .108, .058), .42, 1., .10), stool=m_("stool wood", (.15, .09, .05), .5))
    plain(sc, q)
    desk(rng, q, mats)
    laptop(sc, rng, q, mats)
    small_things(np.random.default_rng(31), q, mats)
    dust(np.random.default_rng(41), q)
    w = bpy.data.worlds.new("grey air")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .05, .055, 1)


def build(sc, t, q):
    rng = np.random.default_rng(3)
    sh = Shell()
    paper = m_paper()
    mats = dict(desk=m_wood("desk wood", (.085, .046, .024), (.185, .108, .058), .42, 1., .10), stool=m_wood("stool wood", *(((.10, .058, .030), (.21, .130, .072)) if not STOOL else ((.040, .023, .013), (.085, .052, .030))), .5, 1.4, 0., 2),
                leafwood=m_wood("leaf wood", (.34, .235, .135), (.50, .37, .225), .6, 2.))
    strips(sh, "paper strips", m_nest(), np.random.default_rng(8), q)
    backing(sh, m_paper("paper back", .35))
    door_rim(sh, paper, rng)
    # floor: trodden paper
    n, k = 120, 160
    r = np.linspace(.0, 2.45, n)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    R, A = np.meshgrid(r, a, indexing="ij")
    P = np.stack([R * np.cos(A), R * np.sin(A) * np.where(np.sin(A) < 0, LONG, 1.), R * 0], -1) + CEN
    P[..., 2] = .006 * noise(P.reshape(-1, 3), 3, 2).reshape(R.shape) + .004 * noise(P.reshape(-1, 3), 11, 3).reshape(R.shape) - .004
    ring = np.floor(R / .11 + .35 * noise(P.reshape(-1, 3), 1.6, 8).reshape(R.shape))
    Ff = grid(n, k, close_v=True)
    mesh("floor", P.reshape(-1, 3), Ff, m_paper("floor paper", .60), np.stack([A * 1.6 + ring * 3.1, R], -1).reshape(-1, 2), {"tone": hsh(ring, 4.).ravel()})
    forest(np.random.default_rng(21), q)
    spots, things = shelves(sh, np.random.default_rng(14), paper, q)
    lamps(sh, np.random.default_rng(17), spots, t)
    shelf_things(things, np.random.default_rng(15), mats, q, sh)
    cradle(sh, rng, q)
    desk(rng, q, mats)
    laptop(sc, rng, q, mats)
    small_things(np.random.default_rng(31), q, mats)
    dust(np.random.default_rng(41), q)
    w = bpy.data.worlds.new("night air")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.0016, .0024, .0038, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.
