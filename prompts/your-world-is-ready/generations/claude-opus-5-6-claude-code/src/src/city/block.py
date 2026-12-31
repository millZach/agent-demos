"""block-out: simple boxes in the right places, to judge composition and light. Not used any more once scene.py builds the real thing."""
import math

import bpy
import numpy as np

from city import base, layout
from city.base import at, flank, front, plan, rng
from city.geo import Mesh, T, frame, inst
from city.nodes import mat


def straight(side, s0, s1, out=0.0):
    """like front(), for the part before the bend (s negative)"""
    x = 26.0 if side == "R" else -26.0
    return frame((x - (out if side == "R" else -out), plan.BEND_Y + (s1 if side == "R" else s0)), (1 if side == "R" else -1, 0))


def wall_frame(side, s0, s1, out=0.0):
    return (straight if s1 <= 0 else front)(side, s0, s1, out)


def sign_frame(kind, a, w, h):
    """matrix whose local x z plane carries the sign (0..w, 0..h), looking to -y"""
    if kind == "wall":
        side, s, z = a
        return wall_frame(side, s - w / 2, s + w / 2, .45) @ T(0, 0, z - h / 2)
    side, s, c, z = a
    if kind == "blade":
        c = -c
    x = c - w / 2 if side == "R" else -c - w / 2
    p, d, m = base.axis(side)
    o = p + d * (s - .3)
    return frame(o, d) @ T(x, 0, z - h / 2)


def sky(sc):
    w = bpy.data.worlds.new("SKY")
    sc.world = w
    w.use_nodes = True
    from city.nodes import G
    g = G(w.node_tree)
    d = g.n("ShaderNodeTexCoord").outputs["Generated"]
    from city.nodes import S
    v = S(g, d)
    c = g.ramp(v.z.max(0.0), [(0, (.16, .12, .105)), (.06, (.12, .115, .13)), (.2, (.055, .085, .15)), (.6, (.022, .042, .095)), (1, (.012, .025, .065))])
    b = g.n("ShaderNodeBackground")
    g.put(b.inputs[0], c)
    o = g.n("ShaderNodeOutputWorld")
    g.links.new(b.outputs[0], o.inputs[0])


def load(sc, t, q):
    sky(sc)
    m, g = mat("wall")
    g.out(g.principled(color=g.obcol, rough=.8))
    for k, h in layout.HOUSES.items():
        s0, s1 = h["s"]
        M = Mesh()
        M.box(0, s1 - s0, 0, h["depth"], 0, h["h"], m)
        r = rng(k)
        c = .12 + .1 * r.random()
        M.obj(k, sc, wall_frame(h["side"], s0, s1)).color = (c * 1.1, c, c * .9, 1)
    for side in "RL":
        r = rng("far", side)
        s = 126
        while s < 620:
            w, H = r.uniform(18, 40), r.uniform(20, 85)
            M = Mesh()
            M.box(0, w, 0, 25, 0, H, m)
            M.obj("far", sc, front(side, s, s + w)).color = (.12, .11, .11, 1)
            s += w
    M = Mesh()
    M.box(-9.5, 9.5, .6, 34, 0, 62, m)
    M.obj("tower", sc).color = (.10, .10, .11, 1)
    M = Mesh()
    M.add([(-10, 36, 0), (10, 36, 0), (45, 170, 0), (-46, 170, 0), (-10, 36, 26), (10, 36, 26), (45, 170, 26), (-46, 170, 26)], [[0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7], [4, 5, 6, 7]], m)
    M.obj("behind", sc).color = (.13, .11, .10, 1)
    # ground
    a, g = mat("asphalt")
    n = g.noise(g.pos, .35, 4)
    f = g.noise(g.pos, 60, 3)
    g.out(g.principled(color=(.022, .022, .024), rough=n.map(.4, .6, .05, .38), ior=1.33, normal=g.bump(f, .004, n.map(.4, .55, 0.0, 1.0))))
    M = Mesh()
    M.quad((-300, -120, 0), (300, -120, 0), (300, 700, 0), (-300, 700, 0), a, uv=None)
    M.obj("ground", sc)
    # signs
    S = dict(layout.SIGNS)
    for n, (kind, args, w, h, col, light) in S.items():
        e, g = mat("SIGN_" + n, light)
        g.out(g.emit(col, 1.0), haze=False)
        M = Mesh()
        M.quad((0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h), e)
        M.box(-.15, w + .15, .02, .5, -.15, h + .15, m)
        M.obj("S_" + n, sc, sign_frame(kind, args, w, h)).color = (.03, .03, .03, 1)
    for n, (w, h, x, y, z, col) in dict(earth=(18, 10.125, -9, 0, 9.44, (.05, .09, .16)), news=(19.4, 1.5, -9.7, -.3, 7.1, (.3, .14, .02)), chips=(15, 8, -7.5, 0, 21.2, (.7, .5, .1)),
                                        lobby=(14, 4.4, -7, .4, .2, (.7, .5, .3))).items():
        e, g = mat("SIGN_" + n, True)
        g.out(g.emit(col, 1.0), haze=False)
        M = Mesh()
        M.quad((0, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, h), e)
        M.obj("S_" + n, sc, T(x, y, z))
    # shop windows
    e, g = mat("shops", True)
    g.out(g.emit(g.obcol, 1.0), haze=False)
    for k, h in layout.HOUSES.items():
        M = Mesh()
        r = rng("shop", k)
        s0, s1 = h["s"]
        x = .6
        while x < s1 - s0 - 3:
            w = r.uniform(2.5, 5)
            M.quad((x, -.05, .4), (x + w, -.05, .4), (x + w, -.05, 3.3), (x, -.05, 3.3), e)
            x += w + r.uniform(.4, 1.5)
        M.obj("shop", sc, wall_frame(h["side"], s0, s1)).color = tuple(np.array([.9, .62, .34]) * r.uniform(.4, 1.1)) + (1,)
    people(sc)


def people(sc, n=330):
    r = rng("grey people")
    m, g = mat("grey people")
    g.out(g.principled(color=g.obcol, rough=.7))
    M = Mesh()
    M.lathe([(.0, 0), (.13, .02), (.15, .8), (.24, .9), (.26, 1.3), (.2, 1.46), (.07, 1.5), (.07, 1.56), (.11, 1.62), (.11, 1.72), (.0, 1.8)], (0, 0, 0), m, 12)
    a = M.mesh("figure")
    M.lathe([(.0, 2.25), (.3, 2.2), (.52, 2.02), (.55, 1.95), (.5, 1.97), (0, 2.2)], (.1, 0, 0), m, 10)
    b = M.mesh("figure2")
    done = []
    zones = [(-22, 11.5, -40, -33.4, .25), (-9, 9, -33, -24, .08), (-22, 11.5, -23.6, -13.4, .4), (-7, 7, -13, -3, .1), (-9.5, 9.5, -2.6, .2, .1), (22.6, 25.6, -24, -3, .07)]
    while len(done) < n:
        k = r.random()
        for z in zones:
            k -= z[4]
            if k < 0:
                break
        p = np.array([r.uniform(z[0], z[1]), r.uniform(z[2], z[3])])
        if any(np.hypot(*(p - q)) < .6 for q in done) or (abs(p[0]) < 1.5 and p[1] < -36):
            continue
        done.append(p)
        c = r.uniform(.01, .08)
        s = r.uniform(.92, 1.06)
        inst(sc, b if r.random() < .33 else a, T(p[0], p[1], .15 if not -33 < p[1] < -24 else 0, s=s), (c, c, c * 1.1, 1))
