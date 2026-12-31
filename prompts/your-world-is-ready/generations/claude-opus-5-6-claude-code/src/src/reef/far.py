"""The others: more of its kind in the blue distance, each in front of its own open shell. far.put(sc, t, q)"""
import math

import bpy
import numpy as np

from common import move
from reef import place as pl
from reef import skin, water
from reef.animal import Pose, stride
from reef.bl import N, data, join, material, mesh, ss, tube

# x, y of the shell, height of the desk top, turn of the screen (degrees, 0 looks at us), size, part of the time
SPOTS = [(-3.30, 4.70, -.13, 62, .92, .3), (3.75, 4.25, -.08, -58, .95, 1.1), (1.70, 8.6, .06, 48, 1.0, 2.0), (.55, 6.55, .42, -62, .95, 2.7), (-.95, 10.3, .88, 58, 1.0, 3.3),
         (4.25, 5.2, .72, -80, .9, 4.4), (-6.2, 9.2, .72, 55, 1.05, 5.1), (2.80, 11.5, 1.18, -48, 1.05, 5.8), (-3.0, 5.9, .48, 100, .85, 6.4)]


# what second of the film's own clock each has at 16.7. Their shells do not move: with the length of our place (-.8 to +1.8 s, see clock) nobody may come past 16.1, where two arms go to the lid
DAYS = (13.40, 12.77, 13.05, 12.90, 14.25, 14.05, 18.5, 12.45, 13.72)
TURN, WIDE = 18.90, .4


def clock(t):
    """seconds of their day since 16.7. In the wall of boxes (after 18.75) nobody has enough of the day left before the lid would have to shut: the clock slows down, turns within .4 s and runs back. They only type,
    and typing backwards looks like typing. Until 18.75 exactly as before (the easing looks .14 s ahead)"""
    u = min(max((t - TURN)/WIDE, 0), 1)
    return .8*(t - 16.7) - 1.6*(WIDE*(u**3 - u**4/2) + max(t - TURN - WIDE, 0))


def eased(f, rate=15, shift=0):
    """f(t) for the distance: worked out only at full fifteenths of a second and laid through a cubic B-spline. Depends on t alone; four neighbours are kept. shift: so that not all nine are worked out in the same picture.
    Nine poses three times a picture cost more than the large animal in front"""
    kept = {}

    def at(n):
        if n not in kept:
            while len(kept) > 5:
                kept.pop(next(iter(kept)))
            kept[n] = np.asarray(f((n - shift)/rate), np.float32)
        return kept[n]

    def g(t):
        x = round(t*rate + shift, 7); n = math.floor(x); u = x - n
        a, b, c, d = (at(n + i) for i in (-1, 0, 1, 2))
        w = np.float32([(1 - u)**3/6, (3*u**3 - 6*u*u + 4)/6, (-3*u**3 + 3*u*u + 3*u + 1)/6, u**3/6])
        return w[0]*a + w[1]*b + w[2]*c + w[3]*d
    return g


def rotz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def put(sc, t, q="draft"):
    H, M = data("far_head"), data("far_mantle")
    m = skin.material("SKIN")
    from reef.bl import normals
    up, lo = data("shell_upper"), data("shell_lower")
    S = []
    for d in (up, lo):                                                    # thinned valves: 1500 columns, 520 rows, two sides
        V = d["V"]; k = 520*1500
        i = (np.arange(0, 520, 13)[:, None]*1500 + np.arange(0, 1500, 12)[None]).ravel()
        a, b = len(np.arange(0, 520, 13)), len(np.arange(0, 1500, 12))
        I, K = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing="ij")
        f = np.stack([I*b + K, I*b + K + 1, (I + 1)*b + K + 1, (I + 1)*b + K], -1).reshape(-1, 4)
        S.append(join([(V[i], f, d["aux"][i]), (V[i + k], f[:, ::-1], d["aux"][i + k])]))
    shm = bpy.data.materials.get("SHELL")
    for j, (x, y, z, turn, size, late) in enumerate(SPOTS):
        # each is somewhere in its own office day: they type; one of them (6) has just shut its shell and stretches
        day = DAYS[j]
        R = rotz(np.radians(turn + 38))
        put_ = lambda V, R=R, size=size, at=np.array([x, y, z + .015]): (V - pl.HINGE) @ R.T * size + at
        hv, mv = H["V"], M["V"]
        def cheap(V, s):
            c = V*14
            return np.stack([np.sin(c[:, 0]*.5 + s)*.5, np.sin(c[:, 0] + 2*np.sin(c[:, 1]*1.3 + s))*.5, np.sin(c[:, 0]*2.7 + 3*np.sin(c[:, 1]*2 + s))*.4, .3 + .25*np.sin(c[:, 0]*2)*np.sin(c[:, 1]*2), .2 + 0*c[:, 0], 0*c[:, 0], .5 + 0*c[:, 0], .5 + 0*c[:, 0]], 1).astype(np.float32)
        P = Pose(day)
        c1, m1 = skin.pattern_head(hv, H["aux"], cheap(hv, j), P)
        c2, m2 = skin.pattern_mantle(mv, M["aux"], cheap(mv, j), P)
        dim = .55 + .3*(j % 3)/2
        c1[:, 0] *= dim; c2[:, 0] *= dim
        a = mesh(f"FAR_HEAD_{j}", hv, H["F"], m, {"rest": hv, "chro": c1, "misc": m1})
        b = mesh(f"FAR_MANTLE_{j}", mv, M["F"][:, ::-1], m, {"rest": mv + [-3, 0, 0], "chro": c2, "misc": m2})
        now = {}
        def body(t, day=day, now=now):
            t = round(t, 6)
            if t not in now:
                while len(now) > 3:
                    now.pop(next(iter(now)))
                now[t] = Pose(day + clock(t), stay=day > 17)
            return now[t]
        move.pts(a, eased(lambda t, body=body, put_=put_: put_(body(t).head(hv, H["W"], H["pap"])), shift=j/9))
        move.pts(b, eased(lambda t, body=body, put_=put_: put_(body(t).mantle(mv, M["aux"], M["pap"])), shift=j/9))
        U, V_, N_ = pl.U, pl.V, pl.Nn
        A = S[0][0]; B = S[1][0]
        mesh(f"FAR_SHELL_{j}", *join([(put_(pl.HINGE + A[:, :1]*U + A[:, 1:2]*V_ + A[:, 2:]*N_), S[0][1]), (put_(pl.HINGE - B[:, :1]*U + B[:, 1:2]*pl.NH + B[:, 2:]*pl.Z), S[1][1])])[:2], shm, {"aux": np.concatenate([S[0][2], S[1][2]])})
        # the lit picture: every one of them made another world
        w, h = .17, .17*9/16
        Q = [pl.screen(a, b, .004) for a, b in ((-w, -h), (w, -h), (w, h), (-w, h))]
        mesh(f"FAR_SCREEN_{j}", put_(np.array(Q)), np.array([[0, 1, 2, 3]]), screen(j), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def screen(j):
    m, n = material(f"FAR_SCREEN_{j}")
    uv = n.node("ShaderNodeUVMap").outputs[0]
    pal = [((.55, .34, .12), (.05, .03, .02)), ((.20, .42, .55), (.03, .05, .08)), ((.42, .50, .22), (.03, .05, .02)), ((.62, .55, .45), (.10, .06, .05)), ((.50, .20, .12), (.03, .02, .03))][j % 5]
    c = n.mix(pal[1], pal[0], n.ramp(n.noise(n.vec("ADD", uv, (j*3.1, 0, 0)), 3.4, 3, .5), .35, .65))
    from reef.water import group
    x = n.nt.nodes.new("ShaderNodeGroup"); x.node_tree = group()
    e = n.node("ShaderNodeEmission", {"Color": n.vec("ADD", n.vec("MULTIPLY", c, x.outputs[0]), x.outputs[1]), "Strength": 1.0})
    n.out(e); m.cycles.emission_sampling = "NONE"
    return m
