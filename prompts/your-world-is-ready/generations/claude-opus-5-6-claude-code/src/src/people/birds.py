"""Pigeons. pigeon(kind, seed, phase) -> mesh of one bird ("sit", "walk", "peck", "fly"), add(sc, t, q) = the flock that wheels over the square (birdplan.py).
Bird axes: +Y ahead, +X right, +Z up, origin under the middle of the body (sit) or in the middle of the body (fly). Real size: 33 cm long, 66 cm wing span."""
import math

import bpy
import numpy as np

from common import film, move, plan
from people import stuff
from people.body import Prims, fld, nets, smin
from people.props import tube
from people.stuff import N
from people.birdplan import FLOCK, WALKERS, state

_m = {}
TYPES = {  # body, head, wing, bars, tail
    "bar": ((.135, .145, .17), (.055, .062, .085), (.27, .28, .30), (.016, .016, .02), (.11, .12, .14)),
    "check": ((.10, .108, .13), (.045, .05, .07), (.12, .125, .14), (.018, .018, .022), (.09, .095, .11)),
    "dark": ((.028, .029, .034), (.02, .021, .026), (.032, .032, .037), (.012, .012, .014), (.03, .03, .034)),
    "red": ((.22, .12, .085), (.15, .06, .04), (.34, .24, .19), (.13, .05, .032), (.30, .24, .20)),
    "white": ((.58, .57, .55), (.55, .54, .52), (.60, .59, .57), (.30, .30, .31), (.55, .54, .53)),
}


def mat():
    if "p" in _m:
        try:
            _m["p"].name
            return _m["p"]
        except ReferenceError:
            _m.clear()
    g = N("PIGEON")
    c = g.attr("col")
    a = c.outputs["Alpha"]                                         # 1 = shining neck
    r = g.attr("rest").outputs["Vector"]
    n = g.noise(r, 300, 3)
    lw = g.n("LayerWeight", None, Blend=.4).outputs[1]
    iri = g.mixc(lw, (.02, .16, .09, 1), (.16, .03, .17, 1))
    col = g.mixc(g.math("MULTIPLY", a, .8), g.mixc(.35, c.outputs["Color"], g.mixc(1, c.outputs["Color"], g.n("ValToRGB", None, Fac=n).outputs[0], "MULTIPLY")), iri)
    p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=g.math("SUBTRACT", .62, g.math("MULTIPLY", a, .25)), Metallic=g.math("MULTIPLY", a, .45))
    p.inputs["Sheen Weight"].default_value = .15
    tl = g.n("BsdfTranslucent", None, Color=col)
    f = g.attr("thin").outputs["Fac"]
    m = g.done(g.n("MixShader", None, Fac=g.math("MULTIPLY", f, .30), i1=p.outputs[0], i2=tl.outputs[0]).outputs[0])
    _m["p"] = m
    return m


def feather(root, d, n, L, w, c0, c1, tip=.16, bend=0.0, camber=.10, band=None, k=9, blunt=.6):
    """one feather: from root along d (unit), n = its upper side. c0 colour, c1 colour of the tip"""
    u = np.linspace(0, 1, k)
    s = np.cross(d, n)
    wid = w * np.sqrt(np.clip(np.minimum(u / .10, 1), 0, 1)) * np.clip((1 - u) / (1 - blunt), 0, 1) ** .55
    wid[0] = w * .22
    wid = np.maximum(wid, w * .04)
    mid = root + np.outer(u * L, d) + np.outer(bend * L * u ** 2, n)
    a = np.stack([mid - s * (wid * .38)[:, None] - n * (camber * wid)[:, None] * .5, mid + n * (camber * wid)[:, None] * .5, mid + s * (wid * .62)[:, None] - n * (camber * wid)[:, None] * .5], 1)
    V = a.reshape(-1, 3)
    i = np.arange(k - 1)[:, None]
    j = np.arange(2)[None]
    Q = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], -1).reshape(-1, 4)
    t = np.clip((u - (1 - tip)) / .06, 0, 1)[:, None]
    c = np.asarray(c0) * (1 - t) + np.asarray(c1) * t
    if band:
        b = np.exp(-(((u - band[0]) / band[1]) ** 4))[:, None]
        c = c * (1 - b) + np.asarray(band[2]) * b
    c = c * (1 - .16 * np.abs(np.array([1, 0, 1]))[None, :, None]) if False else np.repeat(c[:, None], 3, 1) * np.array([.86, .72, .92])[None, :, None]
    return V, Q, c.reshape(-1, 3)


def rotv(v, ax, a):
    ax = ax / np.linalg.norm(ax)
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * (ax @ v) * (1 - math.cos(a))


def wing(side, elev, ext, sweep, twist, T, rng, out, bendup=.10):
    """elev: degrees of the arm over the horizon, ext 0..1 folded to stretched"""
    col, _, wc, bar, _ = T
    s = side
    S = np.array([s * .030, .040, .022])
    e, sw = math.radians(elev), math.radians(sweep)
    fold = 1 - ext
    # arm bones in the plane of the wing: x outwards, y ahead; then turned round the length of the bird (elevation) and round x (twist)
    a1 = math.radians(-18 - 40 * fold) + sw                       # humerus goes out and back
    a2 = math.radians(30 + 38 * fold) + sw                        # ulna out and ahead
    a3 = math.radians(-6 - 75 * fold) + sw                        # hand out (stretched) or back (folded)
    dirp = lambda a: np.array([math.cos(a), math.sin(a), 0.0])
    p0 = np.zeros(3)
    p1 = p0 + .048 * dirp(a1)
    p2 = p1 + .058 * dirp(a2)
    p3 = p2 + .040 * dirp(a3)
    R = np.array([[math.cos(e), 0, -math.sin(e)], [0, 1, 0], [math.sin(e), 0, math.cos(e)]])
    tw = math.radians(twist)
    X = np.array([[1, 0, 0], [0, math.cos(tw), -math.sin(tw)], [0, math.sin(tw), math.cos(tw)]])
    M = R @ X
    fl = np.array([s, 1, 1.0])

    def put(V):
        return (V @ M.T) * fl + S
    up = np.array([0, 0, 1.0])

    def add(V, Q, c, thin=1.0):
        out.append((put(V), Q if s > 0 else Q[:, ::-1], c, thin))
    dkt = np.array(wc) * .30
    grey = np.array(wc) * .72
    for i in range(10):                                            # primaries, fan from back to outwards
        t = i / 9
        root = p2 + (p3 - p2) * (.05 + .95 * t)
        a = a3 + math.radians(-84 + 78 * t ** .9 - 6 * fold * t)
        spread = rng.normal(0, .012)
        d = dirp(a + spread)
        n = rotv(up, d, math.radians(-10))
        L = (.112 + .042 * math.sin(math.pi * min(t * .62 + .18, 1)) ** 1.0) * (1 - .10 * (t > .95))
        add(*feather(root + up * (.0010 * (9 - i)), d, n, L, .0315 - .006 * t, grey, dkt, .34, bendup * (.5 + t), .08, k=12, blunt=.80 - .10 * t))
    for i in range(11):                                            # secondaries
        t = i / 10
        root = p1 + (p2 - p1) * t
        a = (a2 - math.radians(92 - 6 * t)) * (1 - .25 * fold) + .25 * fold * math.radians(-90)
        d = dirp(a + rng.normal(0, .015))
        add(*feather(root + up * (.0010 * (10 - i) + .001), d, up, .098 - .006 * t, .027, np.array(wc) * .95, np.array(bar), .20, .03, .10, blunt=.75))
    for i in range(5):                                             # feathers between elbow and body
        t = i / 4
        root = p0 + (p1 - p0) * t
        add(*feather(root + up * .002, dirp(math.radians(-88) + .1 * t), up, .085 + .01 * t, .026, wc, np.array(wc) * .8, .1, .02, .1, blunt=.7))
    rows = [(.056, .021, 14, .0046, True), (.040, .019, 14, .0078, False), (.026, .017, 13, .0105, False)]
    for L, w, n_, z, isbar in rows:                                # coverts: rows of short feathers like roof tiles
        P = [p0, p1, p2, p3]
        for i in range(n_):
            t = i / (n_ - 1) * 2.96
            k = int(min(t, 2))
            root = P[k] + (P[k + 1] - P[k]) * (t - k) + np.array([0, .003, 0])
            a = np.interp(t, [0, 1, 2, 3], [math.radians(-92), a2 - math.radians(95), (a2 + a3) / 2 - math.radians(88), a3 - math.radians(40)])
            c = np.array(wc) * rng.uniform(.92, 1.05)
            tipc = np.array(bar) if (isbar and t < 2.05) else c * .9
            add(*feather(root + up * z, dirp(a + rng.normal(0, .03)), rotv(up, dirp(a), math.radians(0)), L * (1 - .12 * (t > 2)), w, c, tipc, .30 if isbar else .1, -.05, .14, k=6, blunt=.75))
    # the arm itself, feathered smooth
    V, Q = tube(np.array([p0 + (0, .004, 0), p1 + (0, .006, 0), p2 + (.0, .006, 0), p3]) + up * .004, [.013, .011, .0085, .004], 9)
    out.append((put(V), Q if s > 0 else Q[:, ::-1], np.tile(np.array(wc) * .95, (len(V), 1)), 0.0))


def trunk(T, neck, headtilt, standing, h=.0036):
    """body, neck, head, beak. neck = where the head is"""
    body, hd, wc, bar, tail = T
    P = Prims()
    A = lambda a, b, r0, r1=None, g=0: P.add(0, a, b, r0, r1, (1, 0, 0), g)
    A((0, .050, .0), (0, -.030, .002), (.044, .047), (.040, .038))
    A((0, -.030, .002), (0, -.105, .006), (.036, .032), (.017, .011))
    A((0, .060, .002), (0, .078, .012), (.034, .038), (.028, .030))
    n = np.array(neck, float)
    b = np.array([0, .078, .014])
    m = (b + n) / 2 + np.array([0, .006, -.004])
    A(b, m, .029, .0195, 1); A(m, n, .0195, .0155, 1)
    f = np.array([0, math.cos(headtilt), math.sin(headtilt)])
    A(n - f * .002, n + f * .010, (.0150, .0165), (.0125, .0135), 2)
    A(n + f * .018 + (0, 0, -.002), n + f * .036 + (0, 0, -.0045), (.0045, .0042), (.0018, .0020), 3)
    A(n + f * .019 + (0, 0, .001), n + f * .024 + (0, 0, .000), (.0042, .0034), None, 4)
    fn = fld(P, .0055)
    V, Q = nets(fn, (-.06, -.14, -.065), (.06, max(.16, n[1] + .06), max(.08, n[2] + .04)), h, 3)
    from people.body import dist
    g = P.arrays()[7][dist(P, V).argmin(1)]
    c = np.tile(np.array(body), (len(V), 1))
    c = c * np.where(V[:, 2:3] < -.01, 1.12, 1)
    c[(V[:, 1] < -.045) & (V[:, 2] > .0)] = np.array([.42, .42, .42]) if T is not TYPES["dark"] else body
    al = np.zeros(len(V))
    al[g == 1] = np.clip((V[g == 1, 2] - .015) / .02, 0, 1)
    c[g == 1] = np.array(hd) * 1.2
    c[g == 2] = hd
    c[g == 3] = (.03, .026, .026); c[g == 4] = (.50, .48, .46)
    e = np.abs(np.abs(V[:, 0]) - .0135) < .004
    q = np.linalg.norm(np.stack([V[:, 1] - (n + f * .0055)[1], V[:, 2] - (n + f * .0055)[2] - .0025], 1), axis=1)
    c[e & (q < .0042) & (g == 2)] = (.55, .12, .02)
    c[e & (q < .0022) & (g == 2)] = (.005, .005, .005)
    return V, Q, c, al


def tailfan(T, fan, pitch, out, rng):
    *_, tail = T
    for i in range(12):
        t = i / 11 * 2 - 1
        a = math.radians(-90 + t * fan)
        d = np.array([-math.cos(a) * -1, math.sin(a), 0.0])
        d = np.array([d[0], d[1] * math.cos(pitch), -d[1] * math.sin(pitch) * -1])
        d /= np.linalg.norm(d)
        n = np.array([-.25 * t, 0, 1.0]); n -= (n @ d) * d; n /= np.linalg.norm(n)
        out.append((*feather(np.array([t * .012, -.095, .006 + .0012 * (6 - abs(i - 5.5))]), d, n, .112, .021, np.array(tail) * 1.3, np.array(tail) * .22, .24, .02, .08, blunt=.8), 1.0))


def feet(out, back, z0=-.045, stand=None):
    red = (.34, .06, .05)
    for s in (-1, 1):
        if back:                                                   # tucked up and back under the tail
            pts = [(s * .016, -.012, -.036), (s * .015, -.045, -.036), (s * .015, -.075, -.026)]
            V, Q = tube(pts, [.0042, .0026, .0024], 6); out.append((V, Q, np.tile(red, (len(V), 1)), 0.0))
            for k in (-1, 0, 1):
                V, Q = tube([pts[-1], (s * .015 + k * .006, -.092, -.028), (s * .015 + k * .008, -.104, -.034)], [.0022, .0018, .0008], 5); out.append((V, Q, np.tile(red, (len(V), 1)), 0.0))
        else:
            x, y = s * .020, stand[0 if s < 0 else 1]
            V, Q = tube([(s * .018, .008, -.034), (x, .004 + y * .5, z0 + .034), (x, .000 + y, z0 + .005)], [.0085, .0030, .0026], 6); out.append((V, Q, np.tile(red, (len(V), 1)), 0.0))
            for a, l in ((-28, .027), (0, .031), (28, .026), (180, .014)):
                a = math.radians(a)
                V, Q = tube([(x, y, z0 + .005), (x + math.sin(a) * l * .5, y + math.cos(a) * l * .5, z0 + .0045), (x + math.sin(a) * l, y + math.cos(a) * l, z0 + .001)], [.0026, .0022, .0010], 5)
                out.append((V, Q, np.tile(red, (len(V), 1)), 0.0))


def pigeon(kind="sit", seed=0, phase=0.0):
    """mesh. kind: sit, walk, peck, fly (phase = part of the wing beat, 0 = wings highest)"""
    rng = np.random.default_rng(seed)
    T = TYPES[["bar", "check", "bar", "dark", "bar", "check", "red", "white"][int(rng.integers(8)) if seed % 9 else 0]]
    parts = []
    if kind == "fly":
        V, Q, c, al = trunk(T, (0, .118, .034), -.15, False)
        parts.append((V, Q, c, 0.0))
        w = 2 * math.pi * phase
        elev = 20 + 58 * math.cos(w)
        ups = max(0.0, -math.sin(w))                                # 1 in the middle of the up stroke
        for s in (-1, 1):
            wing(s, elev, 1 - .62 * ups, 10 - 14 * math.sin(w) - 16 * ups, (-14 if math.sin(w) > 0 else 26) * abs(math.sin(w)), T, rng, parts, bendup=.16 * max(math.sin(w), 0) - .05 * ups)
        tailfan(T, 36, math.radians(14), parts, rng)
        feet(parts, True)
        z = 0.0
    else:
        nk = dict(sit=(0, .086, .078), walk=(0, .100, .076), peck=(0, .132, -.052))[kind]
        V, Q, c, al = trunk(T, nk, dict(sit=-.1, walk=-.1, peck=-1.0)[kind], True)
        parts.append((V, Q, c, 0.0))
        for s in (-1, 1):                                           # folded wing: long feathers along the back, tiles over them
            wc, bar = np.array(T[2]), np.array(T[3])
            for i in range(9):
                t = i / 8
                d = np.array([-s * (.10 + .12 * (1 - t)), -1, -.04 - .10 * t]); d /= np.linalg.norm(d)
                n = np.array([s * (.55 + .45 * t), .05, .75 - .4 * t]); n -= (n @ d) * d; n /= np.linalg.norm(n)
                parts.append((*feather(np.array([s * (.030 + .012 * t), .006 - .012 * t, .030 - .030 * t]) + n * .0012 * (8 - i), d, n, .135 - .045 * t, .022, wc * .7, wc * .28, .45, .0, .1), 1.0))
            for row, (y0, L) in enumerate(((-.012, .062), (.012, .056), (.034, .048), (.052, .036))):
                for i in range(7):
                    t = i / 6
                    a = math.radians(12 + 88 * t)
                    p = np.array([s * (.0425 * math.sin(a) + .004), y0, .003 + .043 * math.cos(a)])
                    n = np.array([s * math.sin(a), .12, math.cos(a)]); n /= np.linalg.norm(n)
                    d = np.array([-s * .12 * (1 - t), -1, .05 - .10 * t]); d -= (d @ n) * n; d /= np.linalg.norm(d)
                    isb = row in (0, 1)
                    isb = isb and .15 < t < .95
                    parts.append((*feather(p + n * (.003 + .0012 * row), d, n, L, .024, wc * rng.uniform(.90, 1.06), bar if isb else wc * .86, .17 if isb else .06, -.06, .06, k=8, blunt=.80), .3))
        tailfan(T, 5, math.radians(4), parts, rng)
        z0 = -.092
        feet(parts, False, z0, {"sit": (0, 0), "walk": (.022, -.022), "peck": (.006, -.008)}[kind])
        z = -z0
    V, Q, C, H, at = [], [], [], [], 0
    first = True
    for v, q, c, th in parts:
        V.append(v); Q.append(np.asarray(q) + at); H.append(np.full(len(v), th))
        a = al[:, None] if first else np.zeros((len(v), 1))
        C.append(np.concatenate([c, a], 1)); at += len(v)
        first = False
    V = np.concatenate(V)
    if kind == "peck":                                              # leans forward
        a = math.radians(-20)
        V = V @ np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]])
        z = z - V[:, 2].min() - .092 if False else -V[:, 2].min()
    V = V + (0, 0, z)
    me = stuff.mesh(f"pigeon_{kind}", V, np.concatenate(Q), [mat()], np.zeros(sum(len(q) for q in Q)), dict(col=("FLOAT_COLOR", np.concatenate(C)), rest=("FLOAT_VECTOR", V)))
    a = me.attributes.new("thin", "FLOAT", "POINT")
    a.data.foreach_set("value", np.concatenate(H).astype("f4"))
    return me


# ---------------------------------------------------------------- the flock
BEATS = 24


def wings(seed):
    """points of one flying bird at 24 places of the wing beat, from the file once they are made"""
    import os
    f = f"/root/worlds/cache/people/fly_{seed}.npy"
    if os.path.exists(f):
        return np.load(f)
    P = []
    for k in range(BEATS):
        me = pigeon("fly", seed, k / BEATS)
        v = np.zeros(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", v)
        P.append(v.reshape(-1, 3))
        bpy.data.meshes.remove(me)
    n = {len(p) for p in P}
    if len(n) > 1:
        print(f"pigeon {seed}: {n} points, does not move its wings", flush=True)
        P = [p for p in P if len(p) == len(P[0])][:1]
    np.save(f, np.stack(P))
    return np.stack(P)


def add_film(sc, t):
    """the flock and the birds on the ground from picture to picture"""
    from mathutils import Euler, Matrix
    from people.things import real
    for b in FLOCK:
        P = wings(int(b["seed"]))
        o = bpy.data.objects.new("pigeon", pigeon("fly", int(b["seed"]), 0.0))
        sc.collection.objects.link(o)

        def flap(t_, b=b, P=P):
            k = state(b, real(t_))[3] * len(P)
            i = int(k) % len(P)
            return P[i] + (k - int(k)) * (P[(i + 1) % len(P)] - P[i])

        def way(t_, b=b):
            pos, v, bank, _ = state(b, real(t_))
            return Matrix.Translation(pos) @ Euler((math.radians(9), math.radians(bank), math.atan2(-v[0], v[1])), "XYZ").to_matrix().to_4x4()
        move.pts(o, flap)
        move.obj(o, way)
    for i, (x, y, yaw, k) in enumerate(WALKERS):
        o = bpy.data.objects.new("pigeon", pigeon(k, 40 + i))
        sc.collection.objects.link(o)

        def step(t_, i=i, x=x, y=y, yaw=yaw, k=k):
            """walks in small jerks with a nodding body, pecks in between, or sits and turns a little"""
            u = real(t_) + 3 + i * .7
            a, go, nod = yaw, 0.0, 0.0
            if k == "walk":
                s = u * 2.6                                                 # steps
                go = .055 * (s + .13 * math.sin(2 * math.pi * s))
                nod = 2.5 * math.sin(2 * math.pi * s)
                a = yaw + 25 * math.sin(.5 * u + i)
            elif k == "peck":
                s = (u * 1.4) % 4                                            # three times down, then a look round
                nod = 16 * (s > 3) * math.sin(math.pi * (s - 3)) + (s <= 3) * 7 * math.sin(math.pi * (s % 1)) ** 2
            else:
                a = yaw + 9 * math.sin(.6 * u) + 5 * math.sin(1.7 * u)
            h = math.radians(yaw)
            return Matrix.Translation((x - math.sin(h) * go, y + math.cos(h) * go, plan.KERB)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Rotation(math.radians(nod), 4, "X")
        move.obj(o, step)
    print(f"pigeons: {len(FLOCK)} fly, {len(WALKERS)} on the ground", flush=True)


def add(sc, t, q="draft"):
    if move.FILM[0]:
        return add_film(sc, t)
    cam = film.cam("city", t % film.END)[0]
    n = 0
    for b in FLOCK:
        pos, v, bank, ph = state(b, t)
        if pos[1] < cam[1] - 1:
            continue
        o = bpy.data.objects.new("pigeon", pigeon("fly", int(b["seed"]), ph))
        from mathutils import Euler
        o.location = pos
        o.rotation_euler = Euler((math.radians(9), math.radians(bank), math.atan2(-v[0], v[1])), "XYZ")
        if math.dist(pos, cam) < 26:                                 # motion blur: flight and wing beat
            e = 1 / 240
            m2 = pigeon("fly", int(b["seed"]), ph + b["beat"] * e)
            k = len(o.data.vertices)
            if len(m2.vertices) == k:
                P0, P1 = np.zeros(k * 3, "f4"), np.zeros(k * 3, "f4")
                o.data.vertices.foreach_get("co", P0); m2.vertices.foreach_get("co", P1)
                if "velocity" not in o.data.attributes:
                    stuff.velocity(o.data, (P1 - P0) / e)
            q = [state(b, t + k_) for k_ in (-1 / 60, 1 / 60)]
            stuff.keys(o, (tuple(q[0][0]), None), (tuple(q[1][0]), None))
        n += 1
        sc.collection.objects.link(o)
    for i, (x, y, yaw, k) in enumerate(WALKERS):
        o = bpy.data.objects.new("pigeon", pigeon(k, 40 + i))
        o.location = (x, y, plan.KERB)
        o.rotation_euler = (0, 0, math.radians(yaw))
        sc.collection.objects.link(o)
    print(f"pigeons in the air: {n}", flush=True)
