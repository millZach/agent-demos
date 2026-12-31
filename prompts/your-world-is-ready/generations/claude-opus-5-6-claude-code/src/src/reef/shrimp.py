"""The pointer of the cuttlefish: a small pale shrimp, seen from the side. post.py calls
    shrimp.put(sc, place, direction, normal, length, t, root)
Clear body with a milky core, the dark line of the gut, black eyes on stalks, long feelers, ten thin legs, beating swimmerets.
It shines faintly by itself, so that it stays visible in front of the screen."""
import math

import bpy
import numpy as np


def _tube(P, R, nv=10, flat=1.0):
    from reef.bl import tube
    V, F = tube(P, R, nv, up=(0, 1, 0))
    return V, F


def _body(t):
    """shrimp of length 1 (nose at +x .5, tail at -.5), back to +z, seen from +y. list of (V, F, tone(core, dark, shine))"""
    it = []
    beat = 2 * math.pi * t * 5.0
    flex = .05 * math.sin(2 * math.pi * t * 1.3)
    n = 120
    s = np.linspace(0, 1, n)                                          # 0 front of the shield .. 1 tail
    # middle line: straight shield, the tail bends down behind the hump
    ang = -.10 + np.interp(s, [0, .36, .50, .66, .84, 1], [.0, .02, .22, .62, .78 + flex, .42 + flex])
    d = np.stack([-np.cos(ang), 0 * s, -np.sin(ang)], 1)
    P = np.vstack([[0, 0, 0], np.cumsum((d[1:] + d[:-1]) / 2 / (n - 1), 0)]) * .86
    P += [.36, 0, .07]
    H = np.interp(s, [0, .05, .18, .34, .40, .52, .68, .84, .93, 1], [.018, .046, .078, .084, .074, .076, .058, .038, .024, .012])
    seg = np.zeros(n)
    for a in (.385, .475, .565, .655, .745, .835):                     # edges of the plates of the tail
        seg += .0045 * np.exp(-np.clip((s - a) / .035, 0, 9)) * (s >= a)
    H = H + seg
    V, F = _tube(P, H, 28)
    V[:, 1] *= .62
    it.append((V, F, (0., 0., 0.)))
    # milky core and liver, gut line
    k = slice(6, 104)
    Vc, Fc = _tube(P[k] + [0, 0, -.006], H[k] * np.interp(s[k], [0, .2, .36, .45, 1], [.50, .66, .62, .50, .45]), 16)
    Vc[:, 1] *= .55
    it.append((Vc, Fc, (1., 0., .3)))
    g = P[30:112] + np.stack([0 * s[30:112], 0 * s[30:112], H[30:112] * .50], 1)
    it.append((*_tube(g, .0048 + .0016 * np.sin(s[30:112] * 60), 7), (0., 1., .1)))
    q = np.linspace(0, 1, 16)
    # nose spike
    it.append((*_tube(np.stack([.34 + .16 * q, 0 * q, .092 + .030 * q - .012 * q * q], 1), .0085 * (1 - q) + .0008, 7), (.3, 0., .2)))
    # tail fan
    e, dl = P[-1], d[-1]
    up = np.array([-dl[2], 0, dl[0]])
    for a, L, w in ((.0, .13, .016), (.30, .145, .030), (-.30, .140, .030), (.62, .125, .028), (-.62, .12, .028)):
        dd = dl * math.cos(a) + up * math.sin(a)
        c = e + np.outer(q * L, dd)
        V, F = _tube(c, w * np.sin(np.pi * np.clip(q * .86 + .06, 0, 1))**.7 + .0008, 10)
        V[:, 1] = V[:, 1] * .16 + .010 * a
        it.append((V, F, (.35, .0, .45)))
    for sy in (-1, 1):
        # eyes on short stalks
        o = np.array([.345, sy * .030, .088])
        it.append((*_tube(o + np.outer(q, [.040, sy * .022, .014]), .0085, 8), (.5, 0., .2)))
        a, b = np.meshgrid(np.linspace(0, np.pi, 10), np.linspace(0, 2 * np.pi, 14, endpoint=False), indexing="ij")
        S = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3)
        I, K = np.meshgrid(np.arange(9), np.arange(14), indexing="ij")
        f = np.stack([I * 14 + K, (I + 1) * 14 + K, (I + 1) * 14 + (K + 1) % 14, I * 14 + (K + 1) % 14], -1).reshape(-1, 4)
        it.append((S * .0195 + o + [.047, sy * .026, .017], f, (0., 2., 0.)))
        # long feelers, sweeping back, and a short pair
        r = np.linspace(0, 1, 44)
        w = .02 * np.sin(r * 7 - beat * .25 + sy)
        it.append((*_tube(np.stack([.355 + .20 * np.sin(r * 2.5) - .62 * r**2, sy * (.03 + .10 * r), .050 + .20 * r - .10 * r * r + w * r], 1), .0034 * (1 - r) + .0007, 5), (.6, 0., .6)))
        for j in (0, 1):
            it.append((*_tube(np.stack([.36 + .17 * q, sy * (.02 + .03 * q), .070 + (.055 - .07 * j) * q + .02 * np.sin(q * 3)], 1), .0036 * (1 - q) + .0007, 5), (.6, 0., .5)))
        # five walking legs, folded under the shield
        for j in range(5):
            x = .27 - j * .046
            k = .012 * math.sin(beat * .3 + j)
            L = np.array([[x, sy * .030, .010], [x + .030, sy * .062, -.045], [x - .015 + k, sy * .066, -.095], [x - .055 + k, sy * .052, -.118]])
            c = np.stack([np.interp(q * 3, np.arange(4), L[:, m]) for m in range(3)], 1)
            c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
            it.append((*_tube(c, .0056 * (1 - .8 * q) + .0006, 6), (.45, 0., .35)))
        # five swimmerets, beating one after the other
        for j in range(5):
            i = int(n * (.42 + .085 * j))
            dn = np.array([d[i][2], 0, -d[i][0]]); dn = dn if dn[2] < 0 else -dn
            a = .55 * math.sin(beat - j * .9) - .15
            dd = dn * math.cos(a) + d[i] * math.sin(a)
            c = P[i] + dn * H[i] * .7 + np.outer(q * .078, dd) + np.array([0, sy * .020, 0])
            V, F = _tube(c, .0125 * np.sin(np.pi * np.clip(q * .82 + .12, 0, 1)) + .0008, 8)
            V[:, 1] = (V[:, 1] - sy * .020) * .3 + sy * .020
            it.append((V, F, (.4, 0., .4)))
    return it


def _material():
    m = bpy.data.materials.get("SHRIMP")
    if m:
        return m
    from reef.bl import N
    m = bpy.data.materials.new("SHRIMP")
    n = N(m).clear()
    a = n.node("ShaderNodeAttribute", attribute_name="tone")
    core, dark, thin = n.sep(a.outputs["Vector"])
    p = n.attr("rest", "Vector")
    face = n.node("ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"]
    dots = n.ramp(n.voro(p, 24), .22, .14)                             # few red dots, as young shrimps have them
    pale = n.mix((.92, .80, .66), (.98, .93, .84), core)
    col = n.mix(pale, (.80, .22, .10), n.math("MULTIPLY", dots, .75))
    col = n.mix(col, (.23, .10, .05), n.math("MINIMUM", dark, 1.0))
    col = n.mix(col, (.004, .004, .005), n.math("GREATER_THAN", dark, 1.5))
    b = n.principled(Base_Color=col, Roughness=.22, IOR=1.36, Subsurface_Weight=.5, Subsurface_Scale=.002, Subsurface_Radius=(1, .6, .4))
    n.put(b.inputs["Emission Color"], n.mix(col, (1.0, .86, .68), .3))
    n.put(b.inputs["Emission Strength"], n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("MINIMUM", dark, 1.0)), n.math("MULTIPLY_ADD", face, .60, .42)))
    # how much is seen of each part: skin only at its edge, core milky, eyes solid
    see = n.math("MULTIPLY_ADD", n.math("POWER", face, 1.8), .78, .13)
    see = n.math("MAXIMUM", see, n.math("MULTIPLY", core, .50))
    see = n.math("MAXIMUM", see, n.math("MULTIPLY", dots, .75))
    see = n.math("MAXIMUM", see, n.math("MINIMUM", n.math("MULTIPLY", dark, .8), 1.0))
    x = n.node("ShaderNodeMixShader")
    n.put(x.inputs[0], see)
    n.nt.links.new(n.node("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1])
    n.nt.links.new(b.outputs[0], x.inputs[2])
    n.out(x)
    m.cycles.emission_sampling = "NONE"
    return m


def put(sc, place, direction, normal, length, t, root):
    from reef.bl import join, mesh
    z0, d = np.asarray(normal, float), np.asarray(direction, float)
    z0 = z0 / np.linalg.norm(z0)
    d = d - z0 * (d @ z0)
    d = d / max(np.linalg.norm(d), 1e-9)
    up = np.cross(z0, d)                                               # on the screen, square to the way it swims
    if up[2] < 0:                                                      # the back stays up, whichever way it swims
        up = -up
    y = np.cross(up, d)
    # it swims in front of the pearl: the middle of its body half a body thickness off
    k = length / 1.0
    o = np.asarray(place, float) + z0 * (.0030 + .062 * k)
    it = _body(t)
    V, F, T = join(it)
    P = o + k * (V[:, :1] * d + V[:, 1:2] * y + V[:, 2:] * up)
    # triangles and quads must look outwards also when the body is mirrored
    if np.dot(np.cross(d, y), up) < 0:
        tri = F[:, 2] == F[:, 3]
        G = F[:, ::-1].copy()
        G[tri] = F[tri][:, [1, 0, 2, 3]]
        F = G
    ob = mesh("POINTER_SHRIMP", P, F, _material(), {"tone": T, "rest": V})
    ob.parent = root
    ob.matrix_parent_inverse = root.matrix_world.inverted()
    return ob


FLIGHT = .30                                       # seconds from the smack of the tentacle until it is behind the rim of the shell


_g = np.linspace(-2.5, 2.5, 41)
CALM = list(zip(.16 * _g, np.exp(-_g * _g / 2) / np.exp(-_g * _g / 2).sum()))


def roll(d):
    """its back stays up, whichever way it swims. While it turns past straight down it rolls over (half a turn between 28 degrees before and 28 after), it does not flip in one picture"""
    x = min(max(math.degrees(math.atan2(-d[0], -d[1])) / 56 + .5, 0), 1)
    return math.pi * x * x * (3 - 2 * x)


def way(t):
    """where the shrimp is on the screen (u, v in metres), which way it looks and how far off the pearl it is. Until the click it follows the pointer of the app (post.pointer).
    Then the tentacle smacks down beside it, and it does what shrimps do: it snaps its tail under and shoots off backwards, away from the blow, in two flicks. None: not there"""
    from common import film, post
    c = film.CLICK["reef"]
    if t <= c:
        p = post.pointer("reef", t)
        if p is None:
            return None
        keys = post.PATHS["reef"]
        at = lambda x: post._path(keys, min(max(x, keys[0][0]), c))    # without the small bobbing
        # it looks where it swims, in the mean of about .3 s: over .06 s it whipped round by up to 30 degrees from one picture to the next wherever the way comes to rest (14.2, 14.75, 15.45 s)
        d = sum(w * (at(t + x + .01) - at(t + x - .01)) for x, w in CALM) / .02 + .04 * np.array([-.86, -.51])      # when it slows down it turns to the shell
        return p, d / np.linalg.norm(d), 0.0, 0.0
    a = t - c
    if a > FLIGHT:
        return None
    a = max(a - .008, 0)
    p0, d0, _, _ = way(c)
    x = a / FLIGHT
    far = .16 * (1 - math.exp(-a / .055)) * .55 + .16 * .45 * (1 - math.exp(-max(a - .13, 0) / .06))      # two flicks
    back = np.array([.86, .51])                                        # to the upper right, over the edge of the picture and out past the rim
    return p0 + back * far * 2.05, d0 * (1 - x) - back * x + 1e-9, .012 * math.sin(min(a / .10, 1) * math.pi / 2) + .03 * x * x, min(a / .05, 1) * (1 - .35 * x)


def put_film(sc, root, on):
    """the same shrimp for the film: built once, moved through move.pts. on(t): is the screen lit. When it is not there it waits 100 m away"""
    from common import move, post
    from reef import place as pl
    from reef.bl import join, mesh
    from mathutils import Matrix
    k = .017 * post.scale("reef")
    z0 = np.asarray(pl.Nn, float)
    rest = {}

    def points(t):
        w = way(t) if on(t) else None
        if w is None:
            if "V" not in rest:
                rest["V"], rest["F"], rest["T"] = join(_body(13.5))
            return pl.C + rest["V"] * k + [0, 0, -100.0]
        p, d2, off, curl = w
        d = pl.U * d2[0] + pl.V * d2[1]; d = d / np.linalg.norm(d)
        a = roll(d2)
        up = np.cross(z0, d) * math.cos(a) + z0 * math.sin(a)
        y = np.cross(up, d)
        V = join(_body(t))[0]
        if curl > 0:                                                   # the tail snaps under
            s = np.clip(.05 - V[:, 0], 0, None); a = curl * 3.2 * s
            r = .05 - V[:, 0]
            m = V[:, 0] < .05
            V = V.copy()
            x, z = V[m, 0].copy(), V[m, 2].copy()
            c, q = np.cos(a[m]), np.sin(a[m])
            V[m, 0] = .05 - r[m] * c - (z) * q * .6
            V[m, 2] = z * c - r[m] * q * .9
        o = pl.C + pl.U * p[0] + pl.V * p[1] + z0 * (.0006 + .0030 + .062 * k + off)
        return o + k * (V[:, :1] * d + V[:, 1:2] * y + V[:, 2:] * up)

    rest["V"], rest["F"], rest["T"] = join(_body(13.5))
    F = rest["F"]
    # on the screen it always swims so that its back is up; whether the body is mirrored by that is the same for all of its way to the right
    d = pl.U; up = np.cross(z0, d); up = up if up[2] > 0 else -up; y = np.cross(up, d)
    if np.dot(np.cross(d, y), up) < 0:
        tri = F[:, 2] == F[:, 3]
        G = F[:, ::-1].copy()
        G[tri] = F[tri][:, [1, 0, 2, 3]]
        F = G
    ob = mesh("POINTER_SHRIMP", rest["V"], F, _material(), {"tone": rest["T"], "rest": rest["V"]})
    H = Matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    ob.matrix_world = H                                               # places are given in the world: while it is there the lid stands still
    move.pts(ob, points)
    return ob
