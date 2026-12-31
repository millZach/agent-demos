"""Gold wires from wafer to wafer, as hair curves. Near ones have ball bonds and leave the wafer in an arch, all sag softly."""
import hashlib
import os

import bpy
import numpy as np

from cosmos import cast
from cosmos.nodes import material

RAD = .0019                                                             # radius of one wire, in diameters of our wafer
SAG = np.array([.12, .25, -.96])
SAG = SAG / np.linalg.norm(SAG)


def ends(U, i, j, core):
    """where a wire from i to j starts on i, and the way it leaves. core 1: welded on near the middle, 0: on the rim"""
    x, n = U["x"][i], U["n"][i]
    d = U["x"][j] - x
    dn = np.sum(d * n, 1) / np.linalg.norm(d, axis=1)
    side = np.where((core > 0) & (np.abs(dn) < .90), 1.0, np.sign(dn))[:, None]      # main lines start on the face with the lights if they can
    flat = d - np.sum(d * n, 1)[:, None] * n
    flat /= np.linalg.norm(flat, axis=1)[:, None] + 1e-6
    R = U["size"][i][:, None] * .5
    at = np.where(core[:, None] > 0, .13, .955)
    return x + flat * R * at + n * side * .005 * R, n * side, flat * R


def paths(U, W, m, S, strand, bend=1.0):
    """S + 1 points on each wire of the choice m. strand 0 = the wire itself, others run beside it"""
    a, b, rw, core = W["a"][m], W["b"][m], W["rw"][m], W["core"][m]
    p0, n0, f0 = ends(U, a, b, core)
    p3, n3, f3 = ends(U, b, a, core)
    d = np.linalg.norm(p3 - p0, axis=1)[:, None]
    rs = np.modf(rw[:, :1] * 7.13 + strand * .6180 + np.arange(4)[None] * .377 * (strand + 1))[0]
    c = core[:, None]
    R0, R3 = np.linalg.norm(f0, axis=1)[:, None], np.linalg.norm(f3, axis=1)[:, None]
    h0 = np.minimum(d * .16, .55) * (.6 + rw[:, 1:2]) * (1 - c) + c * np.minimum(R0 * (.62 + .3 * rw[:, 1:2]), d * .4)
    h3 = np.minimum(d * .16, .55) * (.6 + rw[:, 2:3]) * (1 - c) + c * np.minimum(R3 * (.62 + .3 * rw[:, 2:3]), d * .4)
    way = p3 - p0
    p1, p2 = p0 + n0 * h0 + way * .22 * (1 - c) + c * f0 * .75, p3 + n3 * h3 - way * .22 * (1 - c) + c * f3 * .75
    s = np.linspace(0, 1, S + 1)
    s = (s * .6 + .4 * s * s * (3 - 2 * s))[None, :, None]                # more points near the ends, where it bends most
    P = (1 - s) ** 3 * p0[:, None] + 3 * s * (1 - s) ** 2 * p1[:, None] + 3 * s * s * (1 - s) * p2[:, None] + s ** 3 * p3[:, None]
    e1 = np.cross(way, [.3, .5, .81])
    e1 /= np.linalg.norm(e1, axis=1)[:, None] + 1e-6
    e2 = np.cross(way / d, e1)
    off = SAG[None] * (.05 + .10 * rw[:, 3:4] + .05 * (rs[:, :1] - .5) * (strand > 0)) * d * (1 - .45 * c)
    if strand:
        w = np.minimum(d * .045, .35)
        off = off + (e1 * (rs[:, 1:2] - .5) + e2 * (rs[:, 2:3] - .5)) * 2 * w
    return P + (4 * s * (1 - s)) ** 1.2 * off[:, None] * bend


# ---- the main lines are laid for the camera at 31.15 s: no disc may cut one of them in the picture
def front(U):
    """the discs that can hide a wire: middle, normal, radius; and the camera"""
    if "front" not in U:
        C = cast.cam_axes("wafer", 31.15)[0]
        d = np.linalg.norm(U["x"] - C, axis=1)
        size = U.get("was", U["size"])
        k = np.nonzero((size / d > .007) & (d > 2.6))[0]                # not the dark ones right before the lens: they may cover what they like
        U["front"] = C, k, U["x"][k].astype(float), U["n"][k].astype(float), size[k] * .5
    return U["front"]


def hidden(U, P, but=None):
    """how far (part of its distance) each point must come towards the camera to stand before all discs: 1 = it is seen"""
    C, k, c, n, R = front(U)
    v = P - C
    out = np.ones(P.shape[:-1])
    for q in range(len(k)):
        den = v @ n[q]
        th = ((c[q] - C) @ n[q]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
        m = (th > .02) & (th < .9995)
        if but is not None:
            m &= but != k[q]
        if not m.any():
            continue
        m[m] = np.linalg.norm(C + v[m] * th[m][:, None] - c[q], axis=1) < R[q] * 1.03
        out[m] = np.minimum(out[m], th[m] * (1 - .05 * R[q] / np.linalg.norm(c[q] - C)))
    return out


def plan(U):
    """where each main line is welded on: near the core on the side that we see; if another disc hides that place, on a pad at the rim"""
    W = U["wires"]
    if "ra" in W:
        return W
    C = front(U)[0]
    M = np.nonzero(W["core"] > 0)[0]
    rims = 0
    for a, b, s in (("a", "b", "a"), ("b", "a", "b")):
        W["s" + s], W["r" + s], W["t" + s] = np.ones(len(W["a"])), np.full(len(W["a"]), .13), np.zeros(len(W["a"]))
        i = W[a][M]
        W["s" + s][M] = np.where(np.sum(U["n"][i] * (C - U["x"][i]), 1) >= 0, 1.0, -1.0)
        open_ = np.ones(len(M), bool)
        for fr, th in [(.13, 0.0)] + [(.90, q) for q in (0, .35, -.35, .7, -.7, 1.05, -1.05, 1.45, -1.45, 1.9, -1.9, 2.4, -2.4, 3.1)]:
            q = M[open_]
            if not len(q):
                break
            keep = W["r" + s][q].copy(), W["t" + s][q].copy()
            W["r" + s][q], W["t" + s][q] = fr, th
            p, n, f = main_ends(U, W, q, s)
            ok = hidden(U, p + n * .03 * np.linalg.norm(f, axis=1)[:, None], W[a][q]) > .999
            W["r" + s][q], W["t" + s][q] = np.where(ok, fr, keep[0]), np.where(ok, th, keep[1])
            rims += int(ok.sum()) if fr > .5 else 0
            open_[np.nonzero(open_)[0][ok]] = False
    print("main lines", len(M), "welded on at a rim", rims, flush=True)
    return W


def main_ends(U, W, m, side):
    i, j = (W["a"][m], W["b"][m]) if side == "a" else (W["b"][m], W["a"][m])
    n = U["n"][i]
    d = U["x"][j] - U["x"][i]
    flat = d - np.sum(d * n, 1)[:, None] * n
    flat /= np.linalg.norm(flat, axis=1)[:, None] + 1e-6
    th = W["t" + side][m][:, None]
    flat = np.cos(th) * flat + np.sin(th) * np.cross(n, flat)
    R = U["size"][i][:, None] * .5
    s = W["s" + side][m][:, None]
    return U["x"][i] + flat * R * W["r" + side][m][:, None] + n * s * .005 * R, n * s, flat * R


def corners(P):
    d = np.diff(P, axis=1)
    d /= np.linalg.norm(d, axis=2)[..., None] + 1e-12
    return np.degrees(np.arccos(np.clip(np.sum(d[:, 1:] * d[:, :-1], 2), -1, 1)))


def round_off(P, most=8.0):
    """gold wire bends, it has no corners: evens out the lines that turn by more than so many degrees at one point, only round that point"""
    P = P.copy()
    S = P.shape[1]
    for _ in range(150):
        a = np.pad(corners(P), ((0, 0), (1, 1)))
        m = a.max(1) > most
        if not m.any():
            break
        w = np.zeros((int(m.sum()), S))
        for o in range(-10, 11):                                         # how much each point is moved: most at the corner
            w = np.maximum(w, np.roll(a[m] > most, o, 1) * (1 - abs(o) / 11))
        w[:, :2] = w[:, -2:] = 0
        q = P[m]
        mid = q.copy()
        mid[:, 1:-1] = (q[:, :-2] + q[:, 1:-1] + q[:, 2:]) / 3
        P[m] = q + (mid - q) * w[..., None]
    return P


def before(U, P):
    """brings the parts of the lines that a disc hides forward, along the line of sight: in the picture at 31.15 s nothing moves, but the wire runs before the disc.
    Seen from elsewhere the detour has to be a soft bow too, never a kink: so it is widened first and then evened out"""
    C = front(U)[0]
    S = P.shape[1]
    j = np.arange(S)
    far = np.abs(j[:, None] - j[None])
    wide = far <= 11
    G_ = np.exp(-.5 * (far / 5.0) ** 2)
    G_ /= G_.sum(1)[:, None]
    ends_ = soft(0, 8, np.minimum(j, S - 1 - j))
    need = np.zeros(P.shape[:2])                                         # how far forward each point has to come at least (logarithm)
    E = need.copy()
    for _ in range(12):
        l = np.log(hidden(U, C + (P - C) * np.exp(E)[..., None])) * (ends_ > .3)
        if l.min() > -1e-4:
            break
        need = np.where(l < -1e-4, np.minimum(need, E + l), need)
        E = np.min(np.where(wide[None], np.minimum(need, 0)[:, :, None] * 1.02, 0.0), 1) @ G_.T * ends_
    return C + (P - C) * np.exp(E)[..., None]


def main_paths(U, W, m, S, strand):
    """main lines: from the middle of one wafer in an arch over its rim, sagging, over the rim of the next one to its middle. They never cut through either"""
    a, b, rw = W["a"][m], W["b"][m], W["rw"][m]
    plan(U)
    p0, n0, f0 = main_ends(U, W, m, "a")
    p3, n3, f3 = main_ends(U, W, m, "b")
    way = p3 - p0
    d = np.linalg.norm(way, axis=1)[:, None]
    lift = lambda n, w: np.sum(n * w, 1)[:, None] / d                     # 1: the other one stands straight over this face, below 0: behind it

    def out(p, n, f, w, r, at):
        pad = at[:, None] > .5                                          # from a pad at the rim: a low, short arch
        R = np.linalg.norm(f, axis=1)[:, None]
        u = np.clip((lift(n, w) - .1) / .5, 0, 1)
        q1 = p + f * .09 + n * R * (.24 + .08 * r)
        q2 = p + f * .45 + n * R * (.42 + .14 * r)
        rim = p + f * (1.12 + .1 * r) + n * R * (.40 + .12 * r)
        free = p + w * np.minimum(.30, 1.2 * R / d) + n * R * .55
        q3 = rim * (1 - u) + free * u
        return np.where(pad, p + f * .03 + n * R * .13, q1), np.where(pad, p + f * .14 + n * R * .24, q2), np.where(pad, p + f * .40 + n * R * .26, q3)
    k = np.modf(rw * 3.7 + strand * .618)[0]
    a1, a2, a3 = out(p0, n0, f0, way, k[:, :1], W["ra"][m])
    b1, b2, b3 = out(p3, n3, f3, -way, k[:, 1:2], W["rb"][m])
    e1 = np.cross(way, [.3, .5, .81])
    e1 /= np.linalg.norm(e1, axis=1)[:, None] + 1e-6
    e2 = np.cross(way / d, e1)
    gap = b3 - a3
    g = np.linalg.norm(gap, axis=1)[:, None]
    dev = (e1 * (k[:, 2:3] - .5) + e2 * (k[:, 3:] - .5)) * .10 * g * (1 if strand else .4)
    sag = SAG[None] * g * (.05 + .06 * rw[:, 3:4])
    if strand:                                                          # the second wire is welded on beside the first
        t0, t3 = np.cross(n0, f0) * .075, np.cross(n3, f3) * .075
        p0, a1, a2, a3 = p0 + t0, a1 + t0, a2 + t0, a3 + t0
        p3, b1, b2, b3 = p3 - t3, b1 - t3, b2 - t3, b3 - t3
    K = np.stack([p0, a1, a2, a3, a3 + gap * .33 + sag * .85 + dev, a3 + gap * .67 + sag * .85 + dev, b3, b2, b1, p3], 1)
    # one soft line through all points (centripetal Catmull-Rom)
    K = np.concatenate([2 * K[:, :1] - K[:, 1:2], K, 2 * K[:, -1:] - K[:, -2:-1]], 1)
    t = np.concatenate([np.zeros((len(K), 1)), np.cumsum(np.maximum(np.linalg.norm(np.diff(K, axis=1), axis=2), 1e-5) ** .5, 1)], 1)
    o = np.linspace(0, 1, S + 1)
    P = np.zeros((len(K), S + 1, 3))
    for i in range(len(K)):
        x = t[i, 1] + (t[i, -2] - t[i, 1]) * o
        j = np.clip(np.searchsorted(t[i], x, side="right") - 1, 1, K.shape[1] - 3)
        T = [t[i, j + q][:, None] for q in (-1, 0, 1, 2)]
        Q = [K[i, j + q] for q in (-1, 0, 1, 2)]
        x = x[:, None]
        A1 = (T[1] - x) / (T[1] - T[0]) * Q[0] + (x - T[0]) / (T[1] - T[0]) * Q[1]
        A2 = (T[2] - x) / (T[2] - T[1]) * Q[1] + (x - T[1]) / (T[2] - T[1]) * Q[2]
        A3 = (T[3] - x) / (T[3] - T[2]) * Q[2] + (x - T[2]) / (T[3] - T[2]) * Q[3]
        B1 = (T[2] - x) / (T[2] - T[0]) * A1 + (x - T[0]) / (T[2] - T[0]) * A2
        B2 = (T[3] - x) / (T[3] - T[1]) * A2 + (x - T[1]) / (T[3] - T[1]) * A3
        P[i] = (T[2] - x) / (T[2] - T[1]) * B1 + (x - T[1]) / (T[2] - T[1]) * B2
    # worked out once for each cast of wafers, then read
    C, k, c, n, R = front(U)
    key = hashlib.md5(b"4" + b"".join(np.round(q, 5).astype(np.float32).tobytes() for q in (P, C, c, n, R))).hexdigest()[:12]
    f = f"/root/worlds/cache/cosmos/lines_{key}.npy"
    if os.path.exists(f):
        return np.load(f)
    P = round_off(P)
    for _ in range(3):
        P = round_off(before(U, P))
    P = before(U, P)
    np.save(f"{f}.{os.getpid()}.npy", P)
    os.replace(f"{f}.{os.getpid()}.npy", f)
    return P


def strands(flow):
    return np.clip(np.round(1 + 1.15 * np.log2(np.maximum(flow, 1) / 45)), 1, 9)


def surface(blue=0.0, lit=0.0, sun=1.0, close=False, foot=0.0):
    """lit: how much the web itself glows (0 until 31.5 s). foot: the steep part of a main line right above its weld mirrors black space and was lost before a dark wafer:
    there it keeps at least so much warm gold, brighter in the middle of the round wire (needs Web(..., feet=True))"""
    m, g = material("GOLDWEB")
    blue, lit, sun = g.num(blue), g.num(lit), g.num(sun)
    tg, wf = g.attr("tg"), g.attr("wf", "Fac")
    glow = g.attr("wg", "Fac")
    # round polished metal: what it mirrors is computed from the real normal. The sun (small, very bright), a wide soft gleam round it,
    # and faint light from the other side, otherwise black space
    V, N = g.geo("Incoming"), g.geo("Normal")
    R = g.vec("REFLECT", g.scale(V, -1.0), N)
    c1 = g.dot(R, tuple(cast.SUN)).max(0.0)
    c2 = g.dot(R, tuple(cast.unit(np.array([.55, -.45, .70])))).max(0.0)
    env = c1 ** 120 * 26 + c1 ** 14 * 1.5 + c1 ** 3 * .30 + c2 ** 9 * .55 + c2 ** 2 * .06 + .045
    thin = g.attr("th", "Fac")                                          # finer than about 2 picture points: no small lights on it, or it falls into dashes
    env = g.mix(thin, env, c1 ** 14 * .5 + c1 ** 3 * .25 + c2 ** 2 * .10 + .13)
    if foot:
        env = env.max(g.attr("ft", "Fac") * (g.dot(N, V).max(0.0) ** 1.5 * .34 + .06) * g.num(foot))
    c = g.scale((1.0, .66, .25), env * sun)
    if close:                                                            # close over our own wafer its lights and its bright metal show in the gold
        P = g.geo("Position")
        _, _, rz = g.sep(R)
        x, y, z = g.sep(P)
        x, y = x + 2 / cast.CHIPS, y - cast.aspect() / cast.CHIPS
        near = (-((x * x + y * y + z * z * 2.0).sqrt() * 3.2)).exp()
        low = (rz * -1.0).max(0.0)
        band = g.noise(g.vadd(P, g.scale(R, .12)), 60, 3, .6)            # the chips, stretched along the round wire
        c = g.vadd(c, g.scale((1.0, .70, .34), (low ** 2.5 * .34 + low ** 12 * .7) * near * (band * 1.5 + .25)))
        c = g.vadd(c, g.scale((1.0, .72, .36), (1 - rz.abs()) ** 4 * near * .16))   # the bright rim of the horizon
    c = g.vadd(c, g.scale((1.0, .80, .52), glow * lit))
    if not isinstance(blue, (int, float)) or blue > 0:
        c = g.mixc(blue, c, g.scale((.10, .34, 1.0), g.dot(c, (.3, .5, .2)) * 1.3))
    # wires thinner than a picture point are drawn wider and more transparent
    g.out(g.add(g.clear(g.scale((1, 1, 1), 1 - wf)), g.emission(c, wf)))
    return m


def line_mesh(sc, name, P, count, wg, mat, unit=1.0):
    """hair curves: P all points one after the other, count: points of each curve"""
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves(count.astype(np.int32).tolist())
    cu.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    if cu.attributes.get("radius") is None:
        cu.attributes.new("radius", "FLOAT", "POINT")
    end = np.cumsum(count)
    first, last = np.zeros(len(P), bool), np.zeros(len(P), bool)
    first[end - count], last[end - 1] = True, True
    i = np.arange(len(P))
    t = P[np.where(last, i, i + 1).clip(0, len(P) - 1)] - P[np.where(first, i, i - 1).clip(0)]
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    cu.attributes.new("tg", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", t.astype(np.float32).ravel())
    cu.attributes.new("wg", "FLOAT", "POINT").data.foreach_set("value", np.repeat(wg, count).astype(np.float32))
    for k in ("wf", "th"):
        cu.attributes.new(k, "FLOAT", "POINT")
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    ob.scale = (unit,) * 3
    ob.visible_shadow = False
    sc.collection.objects.link(ob)
    return ob


def soft(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


class Web:
    """all wires that are ever in the picture. Their ways never change. From picture to picture each point gets its width and how much of it one sees"""

    def __init__(self, sc, U, mat, looks, fpx, unit=1.0, want=1.5, most=9, fine=1.0, feet=False):
        """looks: [(place of the camera, how much each wafer is in the picture 0..1)] at many seconds"""
        W = U["wires"]
        self.fpx, self.want, self.fine = fpx, want, fine
        self.a, self.b = W["a"], W["b"]
        self.mid = ((U["x"][self.a] + U["x"][self.b]) / 2).astype(np.float32)
        self.ln = np.linalg.norm(U["x"][self.a] - U["x"][self.b], axis=1).astype(np.float32)
        most_ = np.zeros(len(self.a), np.float32)
        for pos, vis in looks:
            most_ = np.maximum(most_, self.long(pos) * (np.maximum(vis[self.a], vis[self.b]) > 0))
        main = W["core"] > 0
        P, count, wi, st_ = [], [], [], []
        for st in (0, 1):                                                # the main lines
            q = np.nonzero(main & (most_ > 9) & ((st == 0) | (W["rad"] > .004)))[0]
            if len(q):
                p = main_paths(U, W, q, 120, st)
                P.append(p.reshape(-1, 3)), count.append(np.full(len(q), 121)), wi.append(q), st_.append(np.full(len(q), st))
        if P:
            near_own = np.concatenate([np.linalg.norm(p.reshape(-1, 121, 3), axis=2).min(1) for p in P]) < 1.6
        ns = np.minimum(strands(W["flow"]), np.maximum(1, np.ceil(most_ / 160)))
        lo = 0
        for hi, S in ((14, 2), (45, 5), (160, 12), (600, 32), (1e9, 90)):
            k = (most_ > lo) & (most_ <= hi) & ~main
            lo = hi
            for st in range(1 if hi <= 160 else most):
                q = np.nonzero(k & (ns > st))[0]
                if len(q):
                    p = paths(U, W, q, S, st)
                    P.append(p.reshape(-1, 3)), count.append(np.full(len(q), S + 1)), wi.append(q), st_.append(np.full(len(q), st))
        self.P, count, self.wi, self.st = np.concatenate(P).astype(np.float32), np.concatenate(count), np.concatenate(wi), np.concatenate(st_)
        n = len(count)
        self.ro = np.repeat(np.arange(n), count)
        self.start = np.cumsum(count) - count
        self.rad = W["rad"][self.wi].astype(np.float32)[self.ro]
        self.main, self.dim = main[self.wi], W["dim"][self.wi].astype(np.float32)
        ours = (self.a[self.wi] == 0) | (self.b[self.wi] == 0)
        self.ours = ours & self.main
        # thin lines of others that pass right before our wafer (laid for 31.15 s) would cut across it while it fills the picture
        self.late = np.zeros(n, bool)
        if self.main.any():
            self.late[:len(near_own)] = near_own & ~ours[:len(near_own)]
        self.late |= self.ours & (W["rad"][self.wi] < .004)
        self.out = np.linalg.norm(self.P - U["x"][0].astype(np.float32), axis=1)       # how far from the middle of our wafer
        fl = np.log2(np.maximum(W["flow"][self.wi], 1)) / 12
        self.ob = line_mesh(sc, "WEB", self.P, count, np.where(self.main, .9, .25 + fl), mat, unit)
        if feet:                                                         # 1 from the weld to where the wire bends over (.4 of the wafer's radius), 0 from .8 on. Not on our own wafer: there its lights shine in the gold
            ft = np.zeros(len(self.P), np.float32)
            for j in np.nonzero(self.main)[0]:
                o = slice(self.start[j], self.start[j] + count[j])
                s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.P[o], axis=0), axis=1))]
                for i, way in ((self.a[self.wi[j]], s), (self.b[self.wi[j]], s[-1] - s)):
                    if i:
                        ft[o] = np.maximum(ft[o], 1 - soft(.4, .8, way / (U["size"][i] * .5)))
            self.ob.data.attributes.new("ft", "FLOAT", "POINT").data.foreach_set("value", ft)
        print("wires", int((most_ > 0).sum()), "strands", n, "points", len(self.P), flush=True)

    def long(self, pos):
        """length of each wire in the picture, in points"""
        near = np.maximum(np.linalg.norm(self.mid - np.asarray(pos, np.float32), axis=1) - self.ln * .5, .3)
        return self.fpx * self.ln / near * self.fine

    def set(self, pos, vis, even=0.0, own=1.0, late=1.0, dim=None, solid=0.0):
        """vis: how much each wafer is in the picture. A wire is drawn if one of its ends is. even 0: main lines bright, the rest dim; 1: all alike.
        own: 0 = the wires of our own wafer are not there yet, then the gold runs out from our core. dim: a number for each point.
        solid: 1 = thin ones that pass close to the lens are whole wires, not half seen"""
        l = self.long(pos)
        see = np.maximum(vis[self.a], vis[self.b])[self.wi].astype(np.float32)
        l = l[self.wi]
        s = np.where(self.main, soft(9, 15, l), np.where(self.st > 0, np.clip(l / 160 - self.st, 0, 1), 1.0) * (self.dim * (1 - even) + even)) * see
        s = s * np.where(self.late, late, 1.0)
        dist = np.linalg.norm(self.P - np.asarray(pos, np.float32), axis=1)
        rp = self.rad * self.fpx / dist                                   # half width in picture points
        slim = np.minimum(rp, 3 + .12 * (rp - 3).clip(0)) if solid > 0 else rp     # bundles that fly past the lens stay lines, else they are brown bands
        rp = np.where(self.main[self.ro], rp, rp + (slim - rp) * solid) if solid > 0 else rp
        r = np.maximum(rp, self.want / 2)
        sp = s.astype(np.float32)[self.ro]
        if solid > 0:
            sp = sp + (np.where(self.main, 1.0, see)[self.ro] - sp) * (soft(1.2, 3.5, rp) * solid * ~self.main[self.ro])
        wf = np.minimum(rp / r, 1) * sp.astype(np.float32)
        if dim is not None:
            wf = wf * dim
        if own < 1:                                                      # they do not fade in all along at once: the gold runs out from our core to the others
            o = self.ours[self.ro]
            tip = np.linalg.norm(pos) * .95 * own / (1.0001 - own)        # in the picture the tip goes from the core to the rim in about .25 s, however far the camera is by then
            wf[o] *= 1 - soft(.72 * tip, tip + 1e-6, self.out[o])
        top = np.maximum.reduceat(wf, self.start)
        k = np.where(self.main, 1.0, np.clip((top - .04) / .03, 0, 1) * (1 - even) + even)       # the very faintest are left away
        wf = wf * k.astype(np.float32)[self.ro]
        on = ((top * k) > .003)[self.ro]
        A = self.ob.data.attributes
        A["radius"].data.foreach_set("value", (r * dist / self.fpx * on).astype(np.float32))
        A["wf"].data.foreach_set("value", wf.astype(np.float32))
        A["th"].data.foreach_set("value", np.maximum(np.clip((2.1 - 2 * rp) / .9, 0, 1), solid * .8 * ~self.main[self.ro]).astype(np.float32))
        self.ob.data.update_tag()


class Balls:
    """squashed little balls where near wires are welded on"""

    def __init__(self, sc, U, mat, unit=1.0):
        W = U["wires"]
        P, N, R, H, I = [], [], [], [], []
        plan(U)
        for side in ("a", "b"):
            m = np.nonzero(W["core"] > 0)[0]
            i = W[side][m]
            p, n, f = main_ends(U, W, m, side)
            big = W["rad"][m] * 2.7
            two = W["rad"][m] > .004
            q = p + np.cross(n, f) * .075 * (1 if side == "a" else -1)
            rim = W["r" + side][m] > .5                                  # a round gold pad under those at the rim
            for z, k, r, h in ((p, big > 0, 1.0, .55), (q, two, 1.0, .55), (p, rim, 2.4, .07), (q, rim & two, 2.4, .07)):
                P.append(z[k]), N.append(n[k]), R.append(big[k] * r), H.append(np.full(int(k.sum()), h)), I.append(i[k])
        P, N, R, H, self.i = (np.concatenate(q) for q in (P, N, R, H, I))
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        v = np.array([q.co[:] for q in bm.verts])
        f = np.array([[q.index for q in w.verts] for w in bm.faces])
        bm.free()
        t = cast.unit(np.cross(N, [.31, .52, .79]))
        b = np.cross(N, t)
        self.off = R[:, None, None] * (v[None, :, :1] * t[:, None] + v[None, :, 1:2] * b[:, None] + H[:, None, None] * (v[None, :, 2:] + .6) * N[:, None])
        self.mid, self.x, self.last = P[:, None], U["x"][self.i], None
        F = (f[None] + np.arange(len(P))[:, None, None] * len(v)).reshape(-1, 3)
        me = bpy.data.meshes.new("BALLS")
        me.from_pydata((self.mid + self.off).reshape(-1, 3).tolist(), [], F.tolist())
        me.shade_smooth()
        me.materials.append(mat)
        self.ob = bpy.data.objects.new("BALLS", me)
        self.ob.scale = (unit,) * 3
        sc.collection.objects.link(self.ob)

    def set(self, pos, own=1.0):
        k = np.where(self.i == 0, own, 1.0) * (1 - soft(28, 34, np.linalg.norm(self.x - pos, axis=1)))
        if self.last is not None and np.array_equal(k, self.last):
            return
        self.last = k
        me = self.ob.data
        me.attributes["position"].data.foreach_set("vector", (self.mid + self.off * k[:, None, None]).astype(np.float32).ravel())
        me.update_tag()
        me.update()


def gold():
    """the balls: the same computed gold as the wires, and the light of the chips that they sit on from below. In real mirrors they would be black holes before the bright core"""
    m, g = material("GOLD")
    n = g.noise(g.geo("Position"), 900, 3)
    V, N = g.geo("Incoming"), g.geo("Normal")
    R = g.vec("REFLECT", g.scale(V, -1.0), N)
    c1 = g.dot(R, tuple(cast.SUN)).max(0.0)
    c2 = g.dot(R, tuple(cast.unit(np.array([.55, -.45, .70])))).max(0.0)
    face = g.dot(N, V).max(0.0)
    env = c1 ** 60 * 9 + c1 ** 12 * 1.2 + c1 ** 3 * .34 + c2 ** 7 * .60 + c2 ** 2 * .12 + (1 - face) ** 2 * .22 + .10
    g.out(g.add(g.bsdf(Base_Color=(1.0, .72, .34), Metallic=1.0, Roughness=.22 + n * .15), g.emission((1.0, .66, .25), env)))
    return m
