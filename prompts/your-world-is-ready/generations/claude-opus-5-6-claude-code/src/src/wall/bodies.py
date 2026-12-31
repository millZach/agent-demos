"""How the bodies of nine rooms move (heron, beetles, angler, hare of wall; mole, mushrooms, snail, hermit, stick of wallc), with the tools of wallb/move.py.
Every function gets (o, seed, clk, L): o = Den (finds and hangs things), clk = when this one types and shuts, L = its lid. Everything is a function of the second alone.
What is copied from life stands at each animal."""
import numpy as np

from wallb import move as W
from wallb.move import Body, Rig, after, breath, flicker, goal, limb, on, rot, ss, sway, turn

Z = np.array([0, 0, 1.0])


class Den:
    """a finished room as wallb.move.Body wants it"""
    def __init__(self, coll):
        self.coll, self.name, self.forms = coll, coll.name, set()

    def find(self, name):
        return next((o for o in self.coll.all_objects if o.name.split(".")[0] == name), None)

    def all(self, *names):
        return [o for o in self.coll.all_objects if o.name.split(".")[0] in names]

    def on(self, f):
        W.MOVES[self.coll.name].append(f)


class Lid:
    """the lid as wallb.move.goal wants it: edge(t, x, y) = place of the upper edge; x along the edge, + = away from the camera; y = out behind the lid"""
    def __init__(self, rest, lean, clock, P):
        """P = all points of the lid in the room at rest"""
        M = np.array(rest)
        self.R, self.p, self.lean, self.clock = M[:3, :3], M[:3, 3], lean, clock
        q = (P - self.p) @ self.R
        self.h, self.w = float(q[:, 2].max()), float(np.abs(q[:, 0]).max())
        self.sx = 1.0 if self.R[1, 0] > 0 else -1.0
        self.sy = 1.0                                                                        # the lid shuts towards -y, so its back is always +y
        self.q = q

    def edge(self, t, x, z=None, y=0.):
        k = self.clock.lid(t)
        return self.R @ (rot((1, 0, 0), (90 + self.lean) * k) @ np.array([x * self.sx, y * self.sy, self.h if z is None else z])) + self.p

    def points(self, t):
        return (self.q @ rot((1, 0, 0), (90 + self.lean) * self.clock.lid(t)).T) @ self.R.T + self.p


def chain(J, K, target, G, R, w=None, turns=14):
    """a neck: joints J from the shoulder to the head at rest, the head turned by R, its point K comes to target. Returns the transforms of the pieces and of the head. What is still missing is stretched evenly"""
    J, K = np.asarray(J, float), np.asarray(K, float)
    n = len(J) - 1
    w = np.ones(n) if w is None else np.asarray(w, float)
    goal_ = np.asarray(target, float) - R @ (K - J[-1])
    T, end = [G] * n, on(G, J[-1])
    for _ in range(turns):
        e = goal_ - end
        if np.linalg.norm(e) < 1e-4:
            break
        e = e * min(1, .12 / np.linalg.norm(e))
        q = np.array([on(T[i], J[i]) for i in range(n)])
        A = np.concatenate([w[i] * _cross(end - q[i]) for i in range(n)], 1)              # d end = omega x (end - q)
        om = (A.T @ np.linalg.solve(A @ A.T + 2e-3 * np.eye(3), e)).reshape(n, 3) * w[:, None]
        S = (np.eye(3), np.zeros(3))
        new = []
        for i in range(n):
            a = np.linalg.norm(om[i])
            if a > 1e-9:
                p = on(S, q[i])
                S = after(turn(p, rot(om[i], np.degrees(a))), S)
            new.append(after(S, T[i]))
        T, end = new, on(new[-1], J[-1])
    e = goal_ - end
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(J, axis=0), axis=1))]
    T = [(A, b + e * (L[i] + L[i + 1]) / 2 / L[-1]) for i, (A, b) in enumerate(T)]
    return T, (R, np.asarray(target, float) - R @ K)


def _cross(v):
    x, y, z = v
    return np.array([[0, z, -y], [-z, 0, x], [y, -x, 0]])                                 # matrix M with omega x v = M omega


def away(clk, t, back, up=.12, on_lid=.045):
    """a hand that lies on the keys gets out of the way of the lid and comes to rest on it when it is shut"""
    a = float(ss(t, clk.start - .60, clk.start - .10) * (1 - ss(t, clk.end + .10, clk.end + .75)))
    return np.array([back * a, 0, up * a + on_lid * float(ss(t, clk.start, clk.end))])


def shear(ax, ay, z0):
    """leaning like grass: x and y move with the height over z0"""
    A = np.eye(3)
    A[0, 2], A[1, 2] = ax, ay
    return A, -np.array([ax, ay, 0]) * z0


def segs(P, r):
    return [(np.array(P[i], float), np.array(P[i + 1], float), r[i], r[i + 1]) for i in range(len(P) - 1)]


def _far(P, a, b, ra, rb):
    """distance of points from a round cone, in units of its thickness"""
    d = b - a
    k = np.clip((P - a) @ d / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(P - a - k[:, None] * d, axis=1) / (ra + (rb - ra) * k)


# ------------------------------------------------------------ rooms
def heron(o, seed, clk, L):
    """a heron stands like a post, only the crop goes up and down; then a stab, faster than one sees it, and the neck goes back into its S. The neck does all the work, the foot never moves"""
    TIP, Y, S = np.array([-.82, 1.10, -.365]), 1.10, 1.10
    G = lambda P: TIP + (np.asarray(P, float) - TIP) * S
    p = lambda *q: G([(x, Y, z) for x, z in q])
    neck = p((-.17, -.02), (-.275, -.030), (-.345, .035), (-.375, .135), (-.435, .215), (-.530, .215), (-.600, .130), (-.640, .010), (-.668, -.110), (-.684, -.185))
    r = np.array([.098, .070, .052, .043, .039, .036, .033, .030, .0275, .026]) * S
    body = p((-.21, -.045), (-.10, .005), (.05, .020), (.20, -.020), (.32, -.075), (.40, -.110))
    J = neck[[1, 2, 3, 4, 5, 6, 7, 9]]
    HEAD = neck[-1]
    leg = G([(.075, Y - .04, -.245), (.098, Y - .04, -.375), (.085, Y - .04, -.52), (.03, Y - .04, -1.02)])
    bones = {"still": segs(leg[1:], [.03, .02, .02]), "body": segs(body, np.array([.10, .14, .15, .122, .10, .10]) * S) + segs([(.0, Y, -.10), leg[0]], [.12, .05]) + segs(neck[:2], r[:2])}
    ks = [1, 2, 3, 4, 5, 6, 7, 9]
    for i in range(7):
        a, b = ks[i], ks[i + 1]
        bones[f"n{i}"] = segs(neck[a:b + 1], r[a:b + 1])
    bones["head"] = [(HEAD, TIP, .036, .02)]
    rig, ph = Rig(bones), seed * 1.9 + .4
    hip = leg[1]

    def pose(t):
        rch, w, k = clk.reach(t), clk.after(t), clk.tap(t)
        lean = .5 * sway(t, 5.3, ph) - 7.0 * rch * (1 - .75 * w)                            # tips forward over the one leg to reach
        bd = turn(hip, rot((0, 1, 0), lean) @ rot((1, 0, 0), .35 * sway(t, 6.7, ph + 1)))
        T = goal(clk, L, t, TIP + (.012 * sway(t, 3.1, ph), .010 * sway(t, 2.3, ph + 2) * (1 - rch), .050 * k), -.04, .012, .10, .004)
        T = T + np.array([.10, 0, .26]) * w                                                  # afterwards the neck comes up again
        nod = -14 * k * .5 + 26 * rch * (1 - w) - 10 * w
        n, h = chain(J, TIP, T, bd, rot((0, 0, 1), 3 * sway(t, 4.1, ph)) @ rot((0, 1, 0), nod), [.4, .7, 1, 1, 1, 1, 1])
        return dict(body=bd, head=h, **{f"n{i}": q for i, q in enumerate(n)})
    B = Body(o, rig, pose, [(G((-.02, Y, -.01)), np.array([.24, .16, .17]), .007, lambda t: breath(t, 3.4, ph)), (neck[1], np.array([.12, .09, .10]), .006, lambda t: breath(t, 1.7, ph + 1))])
    for n in ("HERON", "HERON_FEATHERS", "HERON_NECK", "HERON_PLUMES"):
        B.hang(n)
    B.hang("LEGS", before=None)
    for ob in o.all("BILL", "EYE"):
        B.hang(ob, bone="head")
    return [("head", TIP)], pose


def beetles(o, seed, clk, L):
    """a swarm that holds a shape: every beetle crawls a few millimetres on its own, the arm stretches because more climb into it, some lose their hold and drop to the floor"""
    Y, ph = 1.22, seed * 2.1 + 1
    a = lambda s: [np.array(q) for q in ((-.10, Y + s * .235, .05), (.12, Y + s * .285, -.315), (.475, Y + s * .135, -.385), (.632, Y + s * .108, -.385))]
    hip = np.array([-.42, Y, -.56])
    bones = {"still": segs([(-.40, Y - .10, -.585), (.07, Y - .155, -.585), (.10, Y - .16, -.80), (.03, Y - .16, -1.10), (.19, Y - .175, -1.15)], [.125, .082, .07, .055, .05])
             + segs([(-.40, Y + .10, -.585), (.07, Y + .155, -.585), (.10, Y + .16, -.80), (.03, Y + .16, -1.10), (.19, Y + .175, -1.15)], [.125, .082, .07, .055, .05]),
             "back": segs([(-.42, Y, -.56), (-.50, Y, -.36), (-.44, Y, -.12), (-.24, Y, .08), (-.02, Y, .13)], [.19, .18, .185, .17, .10]),
             "head": segs([(.03, Y, .13), (.15, Y, .13), (.30, Y, .10)], [.09, .12, .10])}
    for n, s in (("a", -1), ("b", 1)):
        S, E, H, K = a(s)
        bones[n + "u"], bones[n + "f"], bones[n + "h"] = [(S, E, .098, .06)], [(E, H, .06, .038)], [(H, K, .045, .025)]
    rig = Rig(bones)

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        lean = 1.0 * sway(t, 4.9, ph) + 23 * r * (1 - .85 * w)
        bk = turn(hip, rot((0, 1, 0), lean) @ rot((1, 0, 0), .8 * sway(t, 6.3, ph + 1)))
        hd = turn((.02, Y, .13), rot(Z, 7 * sway(t, 3.9, ph + 2)) @ rot((0, 1, 0), 3 * sway(t, 2.9, ph) - 14 * r * (1 - w) + 3 * clk.tap(t)), bk)
        out = dict(back=bk, head=hd)
        for n, s in (("a", -1), ("b", 1)):
            S, E, H, K = a(s)
            k = clk.tap(t, (s + 1) // 2)
            T = K + Z * .034 * k + np.array([.012 * sway(t, 1.9, ph + s), .014 * sway(t, 2.3, ph + 2 * s), 0]) * (1 - r)
            if s < 0:
                T = goal(clk, L, t, T, -.10, .040, .12, .012)
                R = rot((0, 1, 0), -10 * k - 4 * r)
            else:
                T, R = T + away(clk, t, -.26), rot((0, 1, 0), -10 * k)
            out[n + "u"], out[n + "f"], out[n + "h"] = limb(S, E, H, K, T, bk, R, 1.45)
        return out
    B = Body(o, rig, pose, [(np.array([-.36, Y, -.05]), np.array([.26, .26, .30]), .012, lambda t: breath(t, 3.9, ph))])
    B.hang("CORE")
    ob = o.find("HEAP")
    n = len(ob.data.vertices)
    q = np.random.default_rng(seed + 5)
    ang, f, p0, z0 = q.uniform(0, 6.283, (n, 2)), q.uniform(.25, .8, n), q.uniform(0, 6.283, n), np.zeros(n)
    d = np.stack([np.cos(ang[:, 0]), np.sin(ang[:, 0]) * np.cos(ang[:, 1]), np.sin(ang[:, 1])], 1) * q.choice([0, 1, 1, 2.2], n)[:, None] * .0036
    d[-60:, 2] = 0
    drop, late = np.arange(n) >= n - 26, q.uniform(0, 1.3, n)

    def crawl(P, t):
        P = P + d * (np.sin(6.283 * f * t + p0) + .4 * np.sin(6.283 * f * 2.3 * t + 2 * p0))[:, None]
        u = (t + late[drop]) % 1.3                                                          # falls, lies, is replaced by the next one
        P[drop, 2] = np.maximum(P[drop, 2] + .12 - 4.9 * u ** 2, -1.185)
        return P
    P = W.rest_of(ob)[0]
    near = np.min([_far(P, *s) for k in bones for s in bones[k]], 0)
    B.hang(ob, before=crawl, anchor=np.where(((near > 1.75) | drop)[:, None], np.array([[-.40, Y - .10, -.585]]), P))     # those on desk, chair and floor and those that fall do not follow the arm
    return [("ah", a(-1)[3])], pose


def angler(o, seed, clk, L):
    """a deep sea angler hangs in the water and hardly moves, a stroke of the tail now and then, fins row slowly; only the rod is quick: it flicks the lure like bait. For the lid she glides forward and hooks it with the lure"""
    Y, ph = 1.30, seed * 1.4 + .8
    O = np.array([-.50, Y, .03])
    R0 = rot((0, 1, 0), 13)
    G = lambda P: np.asarray(P, float) @ R0.T + O
    rod = G([(.300, 0, .33), (.340, -.02, .46), (.45, -.10, .575), (.60, -.22, .580), (.70, -.32, .465), (.735, -.36, .315)])
    K = G((.741, -.36, .275))
    bones = {"still": [((-1, 9, 0), (0, 9, 0), .1, .1)], "fish": [(G((-.65, 0, 0)), G((.45, 0, 0)), .2, .35), (rod[0], rod[1], .03, .02)],
             "r0": segs(rod[1:3], [.02, .02]), "r1": segs(rod[2:4], [.02, .02]), "r2": segs(rod[3:], [.02, .02, .02]), "lure": [(K + (0, 0, .03), K - (0, 0, .1), .03, .03)]}
    rig = Rig(bones)
    J = np.array([rod[1], rod[2], rod[3], rod[5]])

    def pose(t):
        r, w, k = clk.reach(t), clk.after(t), clk.tap(t)
        go = float(ss(t, clk.start - 1.05, clk.start - .05))
        at = np.array([.010 * sway(t, 6.1, ph) + .66 * go, .008 * sway(t, 7.3, ph + 1), .014 * sway(t, 5.2, ph + 2) + .10 * go])
        at = at + np.array([-.18, 0, .02]) * w
        fish = turn(O, rot((0, 1, 0), 1.2 * sway(t, 5.9, ph) + 3 * go - 2 * w) @ rot(Z, 1.5 * sway(t, 8.1, ph)), shift=at)
        free = on(fish, K) + np.array([.02 * sway(t, 1.3, ph), .02 * sway(t, 1.1, ph + 2), .012 * sway(t, .9, ph + 1) - .03 * k])
        T = goal(clk, L, t, free, -.12, .05, .10, -.01) if r > 0 else free
        T = T + np.array([-.14, 0, .22]) * w
        n, h = chain(J, K, T, fish, rot((0, 1, 0), 9 * sway(t, 1.7, ph) - 10 * k), [.5, 1, 1])
        return dict(fish=fish, r0=n[0], r1=n[1], r2=n[2], lure=h)

    def swim(P, t, up=1.0):
        """a wave runs from the middle to the tail"""
        s = np.clip((-.45 - P[:, 0]) / .75, 0, 1.3)
        go = float(ss(t, clk.start - 1.15, clk.start - .7) * (1 - ss(t, clk.start - .2, clk.start + .3)))
        P = P.copy()
        P[:, 1] += (s ** 1.6 * (.030 + .055 * go) * np.sin(2 * np.pi * t * .55 + 5.5 * go * (t - clk.start) - 2.6 * s + ph)).astype("f4")
        return P

    def fins(P, t):
        P = swim(P, t)
        side = np.abs(P[:, 1] - Y) - .24
        a = np.clip(side / .15, 0, 1) * np.clip((P[:, 0] + 1.0) / .1, 0, 1)
        P[:, 2] += a * .030 * np.sin(2 * np.pi * t * .8 - 14 * P[:, 0] + ph) + a * .02 * np.sin(2 * np.pi * t * .8 + ph)
        return P
    B = Body(o, rig, pose, [(G((.05, 0, -.10)), np.array([.36, .32, .34]), .008, lambda t: breath(t, 4.8, ph))])
    B.hang("ANGLER", bone="fish", before=swim)
    B.hang("ANGLER_FINS", bone="fish", before=fins)
    for ob in o.all("TEETH", "EYE", "MALE", "MALE_FINS"):
        B.hang(ob, bone="fish")
    rod_ = np.arange(len(o.find("ROD").data.vertices))
    B.hang("ROD")
    for ob in o.all("LURE", "LURE_THREADS"):
        B.hang(ob, bone="lure")
    for ob in o.all("HALO"):                                                                # the glow stays inside the box
        P1 = W.rest_of(ob)[0]
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        ob.data["moved"] = 1

        def glow(t, ob=ob, P1=P1):
            Q = P1 + (on(B.at(t)["lure"], K) - K)
            Q[:, 0], Q[:, 2], Q[:, 1] = np.clip(Q[:, 0], -2.12, 2.12), np.clip(Q[:, 2], -1.18, 1.18), np.maximum(Q[:, 1], .02)
            W.put(ob, Q)
        o.on(glow)
    lamp = o.find("LUREFLAME")
    if lamp is not None:
        p = np.array(lamp.location)

        def light(t):
            lamp.location = on(B.at(t)["lure"], p)
        o.on(light)
    return [("lure", K + (0, 0, .03))], pose


def hare(o, seed, clk, L):
    """an old hare that does not know what to write: quick shallow breath, ears that turn one by one to a sound, a nose that never rests. The paws stay where they are"""
    Y, ph = 1.28, seed * 1.1 + .5
    H = np.array([-.262, Y, .150])
    f = np.array([.955, 0, -.295]); f /= np.linalg.norm(f)
    ears = {}
    for q in (-1, 1):
        root = H + np.array([-.024, q * .026, .070])
        ears[q] = (root, root + np.array([-.13, q * .06, .33]))
    bones = {"still": segs([(-.560, Y, -.46), (-.555, Y, -.70)], [.2, .2]) + [((-.435, Y + q * .125, -.615), (-.2, Y + q * .13, -.76), .16, .05) for q in (-1, 1)]
             + [((-.345, Y + q * .088, -.31), (-.16, Y + q * .03, -.375), .04, .03) for q in (-1, 1)],
             "trunk": segs([(-.545, Y, -.36), (-.525, Y, -.27), (-.455, Y, -.09), (-.40, Y, .0)], [.17, .16, .125, .095]) + [((-.405, Y + q * .088, -.045), (-.375, Y + q * .088, -.20), .06, .046) for q in (-1, 1)],
             "head": [(H - f * .05, H + f * .15, .085, .045)], "el": [(ears[-1][0], ears[-1][1], .035, .05)], "er": [(ears[1][0], ears[1][1], .035, .05)]}
    rig = Rig(bones)

    def pose(t):
        tr = turn((-.55, Y, -.45), rot((0, 1, 0), .7 * sway(t, 4.7, ph) - 1.2 * float(ss(t, 21.2, 22.3))) @ rot((1, 0, 0), .5 * sway(t, 5.9, ph + 1)))
        look = 5 * sway(t, 5.1, ph + 2) - 13 * float(ss(t, 21.55, 21.95))                    # it hears the others shut their lids and lifts its head to the side
        hd = turn((-.39, Y, .03), rot(Z, look) @ rot((0, 1, 0), 1.4 * sway(t, 3.3, ph) - 6 * float(ss(t, 21.6, 22.0)) + .35 * np.sin(t * 6.283 * 5.5)), tr)
        twitch = lambda s: float(np.exp(-((t - 18.9 - s) / .09) ** 2) + np.exp(-((t - 20.45 + s) / .09) ** 2))
        up = float(ss(t, 21.50, 21.75))
        el = turn(ears[-1][0], rot(Z, 9 * sway(t, 3.7, ph) + 24 * twitch(.3) + 18 * up) @ rot((0, 1, 0), 2 * sway(t, 2.9, ph) + 13 * up), hd)
        er = turn(ears[1][0], rot(Z, 8 * sway(t, 4.3, ph + 3) - 20 * twitch(-.25) - 12 * up) @ rot((0, 1, 0), 2 * sway(t, 3.1, ph + 1) + 16 * up), hd)
        return dict(trunk=tr, head=hd, el=el, er=er)
    B = Body(o, rig, pose, [(np.array([-.51, Y, -.25]), np.array([.19, .19, .24]), .0060, lambda t: breath(t, .95, ph))])
    for n in ("HARE", "HARE_EARS", "FUR"):
        B.hang(n)
    for ob in o.all("EYE", "WHISKERS"):
        B.hang(ob, bone="head")
    return [], pose


def mole(o, seed, clk, L):
    """a star-nosed mole: the star touches ten times a second, always a hair's breadth on; the heavy body behind it only breathes. The far hand is a shovel: it goes over the edge and presses the lid down"""
    ph = seed * 1.3 + .2
    HAND = {-1: np.array([.075, .655, -.355]), 1: np.array([.40, 1.50, -.355])}
    SP = [(-1.02, 1.42, -.92), (-1.10, 1.42, -.62), (-1.10, 1.41, -.28), (-.98, 1.38, .05), (-.76, 1.33, .27), (-.50, 1.27, .345), (-.26, 1.19, .275), (-.07, 1.115, .150), (.08, 1.05, .035)]
    SR = [.34, .42, .445, .43, .39, .325, .245, .172, .118]
    SN = [(.08, 1.05, .035), (.185, 1.000, -.060), (.275, .952, -.148), (.40, .885, -.27)]
    bones = {"still": segs([SP[0], (-1.1, 1.42, -.8)], [.40, .44]) + [((-.86, 1.40 + s * .33, -.72), (-.5, 1.4 + s * .38, -1.02), .30, .15) for s in (-1, 1)],
             "trunk": segs(SP[1:7], SR[1:7]) + [((-.60, 1.26 + s * .30, .05), (-.42, 1.26 + s * .30, .02), .25, .22) for s in (-1, 1)], "head": segs(SP[6:], SR[6:]), "snout": segs(SN, [.112, .080, .066, .10])}
    A = {}
    for n, s in (("a", -1), ("b", 1)):
        y, hy = 1.26 + s * .30, HAND[s][1]
        S, E, H = np.array([-.42, y + s * .06, -.06]), np.array([-.20, (y + hy) / 2 + s * .07, -.23]), np.array([HAND[s][0] - .14, hy, -.335])
        yaw = np.radians(-14 * s - 6)
        d = np.array([np.cos(yaw), np.sin(yaw), 0])
        A[s] = (S, E, H, HAND[s] + d * .20 + (0, 0, -.02))
        bones[n + "u"], bones[n + "f"], bones[n + "h"] = [(S, E, .19, .15)], [(E, H, .15, .09)], [(H, HAND[s] + d * .06, .09, .13), (HAND[s] + d * .06, HAND[s] + d * .38, .15, .16)]
    rig = Rig(bones)
    r_ = np.random.default_rng(seed + 3)
    feel = r_.uniform(-1, 1, (60, 3))

    def nose(t):
        u = t * 9.5
        i = int(np.floor(u)) % 60
        k = float(ss(u % 1, 0, .55))
        p = (feel[i] * (1 - k) + feel[(i + 1) % 60] * k) * (.022, .026, .0)
        return p + Z * .017 * np.sin(np.pi * k)

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        gone = away(clk, t, -.30, .22, .02)
        lean = 1.0 * sway(t, 6.9, ph) + 5 * r * (1 - w)
        tr = turn((-1.05, 1.42, -.75), rot((0, 1, 0), lean) @ rot((1, 0, 0), .8 * sway(t, 8.3, ph)))
        hd = turn((-.26, 1.19, .275), rot((0, 1, 0), 1.6 * sway(t, 3.7, ph) - 13 * r * (1 - .5 * w)) @ rot(Z, 2 * sway(t, 4.9, ph + 1)), tr)
        dn = nose(t) * (1 - r) + gone * (1.2, 0, .8)
        sn = turn((.08, 1.05, .035), rot((0, 1, 0), 1.5 * sway(t, 1.3, ph) - 16 * r * (1 - .6 * w)), hd, dn)
        out = dict(trunk=tr, head=hd, snout=sn)
        for n, s in (("a", -1), ("b", 1)):
            S, E, H, K = A[s]
            k = clk.tap(t, (s + 1) // 2)
            T = K + Z * .035 * k + np.array([.006 * sway(t, 3.1, ph + s), .006 * sway(t, 2.7, ph), 0])
            if s > 0:
                T, R = goal(clk, L, t, T, .10, .070, .20, .04), rot((0, 1, 0), -8 * k - 6 * r - 8 * clk.lid(t))
            else:
                T, R = T + away(clk, t, -.06, .03, 0) - np.array([0, .09, 0]) * r, rot((0, 1, 0), -9 * k)
            out[n + "u"], out[n + "f"], out[n + "h"] = limb(S, E, H, K, T, tr, R, 1.35)
        return out
    B = Body(o, rig, pose, [(np.array([-.85, 1.36, -.25]), np.array([.46, .46, .60]), .013, lambda t: breath(t, 2.6, ph))])
    B.hang("MOLE"); B.hang("FUR")
    for n in ("HANDS", "NAILS"):
        ob = o.find(n)
        if ob is not None:
            B.hang(ob)
    for ob in o.all("STAR", "WHISKERS"):
        B.hang(ob, bone="snout")
    for ob in o.all("EYE"):
        B.hang(ob, bone="head")
    return [("bh", A[1][3])], pose


def mushrooms(o, seed, clk, L):
    """nothing walks here: it grows. Slow swelling, caps nod late after every knock; the arm pushes itself out towards the lid as mycelium does, only a thousand times faster"""
    Y, ph = 1.20, seed * 1.6 + .3
    HANDS = {-1: np.array([-.18, .99, -.372]), 1: np.array([-.20, 1.30, -.372])}
    bones = {"still": segs([(1.0, Y, -.72), (.98, Y, -.60)], [.35, .30]) + [((.92, Y + s * .16, -.70), (.28, Y + s * .19, -.66), .19, .125) for s in (-1, 1)] + [((.28, Y + s * .19, -.66), (.24, Y + s * .19, -1.05), .125, .085) for s in (-1, 1)],
             "back": segs([(1.08, Y, -.50), (1.10, Y, -.12), (.98, Y, .16), (.76, Y, .33), (.55, Y, .36)], [.28, .28, .27, .23, .16]) + [((.76, Y + s * .28, .28), (.66, Y + s * .30, .28), .16, .15) for s in (-1, 1)],
             "head": segs([(.42, Y, .33), (.26, Y, .25), (.12, Y, .19), (-.06, Y, .06)], [.11, .16, .19, .09])}
    A = {}
    for n, s in (("a", -1), ("b", 1)):
        h = HANDS[s]
        S, E, H = np.array([.70, Y + s * .33, .20]), np.array([.55, Y + s * .39, -.22]), np.array([.16, (Y + s * .22 + h[1]) / 2, -.335])
        A[s] = (S, E, H, h + (-.09, 0, -.01))
        bones[n + "u"], bones[n + "f"], bones[n + "h"] = [(S, E, .115, .095)], [(E, H, .095, .06)], [(H, h + (.06, 0, .027), .06, .05), (h + (.06, 0, .027), h + (-.10, 0, 0), .05, .06)]
    rig = Rig(bones)

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        bk = turn((1.02, Y, -.60), rot((0, 1, 0), .6 * sway(t, 7.1, ph) - 15 * r * (1 - .7 * w)) @ rot((1, 0, 0), .7 * sway(t, 8.7, ph + 1)))
        hd = turn((.45, Y, .33), rot(Z, 4 * sway(t, 6.1, ph)) @ rot((0, 1, 0), 2 * sway(t, 4.3, ph + 1) + 9 * r * (1 - w) - 2 * clk.tap(t - .05)), bk)
        out = dict(back=bk, head=hd)
        for n, s in (("a", -1), ("b", 1)):
            S, E, H, K = A[s]
            k = clk.tap(t, (s + 1) // 2)
            T = K + Z * .030 * k + np.array([.008 * sway(t, 2.9, ph + s), .008 * sway(t, 2.6, ph + 2 * s), 0])
            if s < 0:
                T, R = goal(clk, L, t, T, -.10, .040, .14, .05), rot((0, 1, 0), 8 * k + 7 * r)
            else:
                T, R = T + away(clk, t, .36, .14, .06), rot((0, 1, 0), 8 * k)
            out[n + "u"], out[n + "f"], out[n + "h"] = limb(S, E, H, K, T, bk, R, 1.6)
        return out
    B = Body(o, rig, pose, [(np.array([.90, Y, -.02]), np.array([.36, .38, .40]), .012, lambda t: breath(t, 5.8, ph)), (np.array([.12, Y, .20]), np.array([.22, .20, .22]), .007, lambda t: breath(t, 5.8, ph + .8))])
    for n in ("MYCELIUM", "FUZZ", "FINGERS"):
        B.hang(n)
    ob = o.find("COLONY")
    P0 = W.rest_of(ob)[0]
    near = np.exp(-(np.maximum(np.abs(P0[:, 0] - .5) - .85, 0) / .1) ** 2)                 # those on the walls stay
    B.hang(ob, anchor=np.where((near < .5)[:, None], np.array([[1.0, Y, -.72]]), P0))
    ob = o.find("SPORES")
    if ob is not None:
        S0, i = W.rest_of(ob)[0], np.arange(len(ob.data.vertices))
        p = np.random.default_rng(4).uniform(0, 6.283, (len(i), 3))

        def drift(t):
            Q = S0 + np.stack([.035 * np.sin(.7 * t + p[:, 0]), .03 * np.sin(.6 * t + p[:, 1]), .04 * np.sin(.5 * t + p[:, 2])], 1)
            W.put(ob, Q)
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        o.on(drift)
    return [("ah", A[-1][3])], pose


def snail(o, seed, clk, L):
    """a snail: a slow wave through the foot, eyes on stalks that go out and shrink back, feelers that touch and flinch. The neck gets long and thin, the head lays itself over the edge and its weight pulls the lid down; the house follows last"""
    ph = seed * 1.8 + .6
    LINE = np.array([(-1.62, 1.62, -.955), (-1.36, 1.56, -.90), (-1.05, 1.48, -.84), (-.76, 1.40, -.74), (-.52, 1.33, -.53), (-.36, 1.28, -.26), (-.23, 1.23, -.02), (-.06, 1.18, .095), (.12, 1.13, .055), (.235, 1.10, -.055)])
    RAD = np.array([.030, .080, .130, .175, .215, .210, .182, .155, .140, .108])
    H = LINE[-1]
    K = H + np.array([.085, 0, -.125])
    E = {-1: H + np.array([(-.03, -.055, .08), (.105, -.095, .265), (.335, -.095, .225)]), 1: H + np.array([(-.03, .055, .08), (.075, .115, .30), (.310, .135, .285)])}
    F = {-1: np.array([(.300, 1.055, -.130), (.365, 1.000, -.165), (.425, .945, -.371)]), 1: np.array([(.300, 1.145, -.130), (.385, 1.185, -.150), (.492, 1.205, -.318)])}
    bones = {"still": segs(LINE[:4], np.maximum(RAD[:4], .1)), "s1": segs(LINE[3:6], RAD[3:6]), "n0": segs(LINE[5:7], RAD[5:7]), "n1": segs(LINE[6:8], RAD[6:8]), "n2": segs(LINE[7:9], RAD[7:9]), "head": segs(LINE[8:], RAD[8:]) + [(H, K, .10, .07)],
             "ea": segs(E[-1], [.04, .025, .035]), "eb": segs(E[1], [.04, .025, .035]), "fa": segs(F[-1], [.026, .018, .022]), "fb": segs(F[1], [.026, .018, .022])}
    rig = Rig(bones)
    J = LINE[[5, 6, 7, 8]]
    M = np.array([-.62, 1.30, -.45])

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        s1 = shear(.010 * sway(t, 6.7, ph) + .10 * r * (1 - .5 * w), .008 * sway(t, 5.9, ph + 1), -.80)
        free = K + np.array([.014 * sway(t, 4.3, ph), .020 * sway(t, 3.7, ph + 1), .012 * sway(t, 3.1, ph) + .02 * clk.tap(t)])
        T = goal(clk, L, t, free, -.02, .046, .10, .012) + np.array([-.10, 0, .16]) * w
        nod = 2.5 * sway(t, 3.9, ph) + 4 * clk.tap(t) - 14 * r * (1 - clk.lid(t)) + 8 * clk.lid(t) * (1 - w)
        n, h = chain(J, K, T, s1, rot(Z, 5 * sway(t, 4.7, ph)) @ rot((0, 1, 0), nod), [.6, 1, 1])
        out = dict(s1=s1, n0=n[0], n1=n[1], n2=n[2], head=h)
        for q, n_ in ((-1, "ea"), (1, "eb")):
            long = 1 + .10 * sway(t, 2.7, ph + q) - .35 * float(np.exp(-((t - clk.end - .05) / .16) ** 2)) - .12 * float(np.exp(-((t - 20.27 - .05 * q) / .12) ** 2))      # the bang of the lid: they shrink back
            R = rot(Z, 9 * sway(t, 3.3, ph + 2 * q)) @ rot((0, 1, 0), 7 * sway(t, 2.9, ph + q)) * long
            out[n_] = turn(E[q][0], R, h)
        for q, n_ in ((-1, "fa"), (1, "fb")):
            k = clk.tap(t, (q + 1) // 2)
            R = rot((0, 1, 0), -13 * k - 80 * r * (1 - .25 * w) + 4 * sway(t, 1.9, ph + q)) @ rot(Z, 6 * sway(t, 2.3, ph + 3 * q)) * (1 - .10 * k - .5 * r * (1 - .5 * w))                                # pulled in as soon as something is in the way
            out[n_] = turn(F[q][0], R, h)
        return out

    def home(t):
        r, w = clk.reach(t - .18), clk.after(t - .15)
        return turn(M, rot((0, 1, 0), .8 * sway(t - .25, 6.7, ph) + 5 * r * (1 - w)) @ rot((1, 0, 0), .8 * sway(t, 5.9, ph)), shift=(.02 * r * (1 - w), 0, 0))
    B = Body(o, rig, pose, [(np.array([-.45, 1.30, -.45]), np.array([.35, .25, .30]), .008, lambda t: breath(t, 7.0, ph))])
    B.hang("SNAIL")
    ob = o.find("EYES")
    P = W.rest_of(ob)[0]
    B.hang(ob, anchor=np.where((P[:, 1] < H[1])[:, None], E[-1][2][None], E[1][2][None]))
    hr = Rig({"still": [((9, 9, 9), (9, 9, 10), .1, .1)], "house": [((-.6, 1.2, 0), (-.5, 1.2, .1), .5, .5)]})
    HB = Body(o, hr, lambda t: dict(house=home(t)))
    for n in ("HOUSE", "HOUSE_FRAMES", "HOUSE_PANES", "CHIMNEY", "POT"):
        HB.hang(n, bone="house")
    sm = o.find("SMOKE")
    if sm is not None:
        curl = lambda P, t: P + (np.clip((P[:, 2:3] - .63) / .75, 0, 1) ** 1.3 * np.array([[1.0, .4, 0]]) * .07 * np.sin(2.2 * t - 5 * P[:, 2:3])).astype("f4")
        HB.hang(sm, bone="house", before=curl)
    return [("head", K)], pose


def hermit(o, seed, clk, L):
    """a hermit crab: one antenna always whips, eyes and mouth feet never rest, the small claw picks at the keys. For the lid the whole animal heaves itself forward, box and all, in two jerks as crabs walk; the feet stay"""
    Y, ph = 1.17, seed * 1.2 + .9
    S, E, H, K = (np.array(q) for q in ((.33, Y + .11, -.13), (.17, Y + .29, -.03), (.06, Y + .25, -.085), (-.190, Y + .105, -.372)))
    EYE = {-1: ((.135, Y - .040, -.005), (-.005, Y - .076, .200)), 1: ((.135, Y + .040, -.005), (.015, Y + .082, .228))}
    tips = []
    for s in (-1, 1):
        for q, (kx, tx) in enumerate(((.42, .285), (.70, .60))):
            tips.append(((tx + .03, Y + s * (.54 - .02 * q), -.42), (tx - .06, Y + s * (.455 - .01 * q), -.616), .04, .02))
    bones = {"still": [tips[0], tips[2]], "hind": [tips[1], tips[3]], "big": [((.18, .745, -.18), (-.05, .725, -.29), .10, .15), ((-.05, .725, -.29), (-.285, .75, -.37), .14, .04)], "body": [((.12, Y, -.05), (.60, Y, -.10), .12, .20), ((.36, .95, -.13), (.34, .86, -.12), .07, .075)]
             + [((.42, Y + s * .14, -.13), (.45, Y + s * .5, -.10), .06, .05) for s in (-1, 1)] + [((.55, Y + s * .14, -.13), (.72, Y + s * .47, -.07), .06, .05) for s in (-1, 1)],
             "u": [(S, (.27, Y + .25, -.10), .05, .055), ((.27, Y + .25, -.10), E, .055, .058)], "f": [(E, H, .06, .055)], "h": [(H, (-.09, Y + .165, -.225), .055, .055), ((-.09, Y + .165, -.225), K, .05, .025)],
             "ea": [(EYE[-1][0], EYE[-1][1], .022, .026)], "eb": [(EYE[1][0], EYE[1][1], .022, .026)]}
    rig = Rig(bones)

    def heave(t):
        s = clk.start
        return .55 * float(ss(t, s - .80, s - .52)) + .45 * float(ss(t, s - .40, s - .10)) - .80 * float(ss(t, s + .06, clk.end))          # goes back as the lid comes towards it

    def pose(t):
        r, k, g = clk.reach(t), clk.tap(t), heave(t)
        bd = turn((.55, Y, -.45), rot((0, 1, 0), .5 * sway(t, 4.1, ph) - 5 * g), shift=np.array([-.37 * g + .003 * sway(t, 3.1, ph), 0, .05 * g + .004 * sway(t, 5.3, ph)]))
        T = goal(clk, L, t, K + Z * .040 * k + np.array([.012 * sway(t, 1.7, ph), .012 * sway(t, 2.1, ph + 1), 0]), .02, .034, .12, .022)
        u, f, h = limb(S, E, H, K, T, bd, rot((0, 1, 0), 9 * k + 42 * r), 1.55)
        big = turn((.25, .755, -.135), rot((0, 1, 0), 1.2 * sway(t, 3.9, ph + 1) + 5 * np.sin(np.pi * min(g, 1))), shift=(-.16 * g, -.05 * g, .02 * np.sin(np.pi * min(g, 1))))
        step_ = float(ss(g, .15, .95))
        out = dict(body=bd, big=big, hind=(np.eye(3), np.array([-.21 * step_, 0, .05 * np.sin(np.pi * step_)])), u=u, f=f, h=h)          # the hind feet follow with one step
        for q, n in ((-1, "ea"), (1, "eb")):
            out[n] = turn(EYE[q][0], rot((0, 1, 0), 8 * sway(t, 1.9, ph + q)) @ rot((1, 0, 0), 6 * sway(t, 2.3, ph + 2 * q)), bd)
        return out
    B = Body(o, rig, pose)
    B.hang("CRAB"); B.hang("BRISTLES")
    ob = o.find("EYES")
    P = W.rest_of(ob)[0]
    B.hang(ob, anchor=np.where((P[:, 1] < Y)[:, None], np.array([EYE[-1][1]]), np.array([EYE[1][1]])))

    def whip(P, t):
        root = np.array([.12, Y, .0])
        d = np.linalg.norm(P - root, axis=1)
        a = np.clip(d - .10, 0, 1) ** 1.4
        s = np.where(P[:, 1] < Y, 0, 1.9)
        Q = P.copy()
        Q[:, 2] += (a * (.16 * np.sin(4.1 * t + s - 3 * d + ph) + .05 * np.sin(9.7 * t + 2 * s))).astype("f4")
        Q[:, 0] += (a * .10 * np.sin(3.3 * t + 2 * s - 2 * d)).astype("f4")
        Q[:, 1] += (a * .08 * np.sin(2.7 * t + s - 2 * d + 1)).astype("f4")
        return Q
    B.hang("FEELERS", bone="body", before=whip)
    for n in ("RADIO", "CLOTH", "SLATS", "DIAL", "KNOBS", "VALVES"):
        B.hang(n, bone="body")
    lamp = o.find("radio_valves")
    if lamp is not None:
        p = np.array(lamp.location)

        def light(t):
            lamp.location = on(B.at(t)["body"], p)
        o.on(light)
    return [("h", K)], pose


def stick(o, seed, clk, L):
    """a stick insect rocks from side to side like a twig in the wind, legs stay planted. The front legs are feelers: they lift high, hang in the air a moment and come down slowly"""
    Y, ph = 1.12, seed * 1.5 + .1
    leg = {}
    for s in (-1, 1):
        leg[("a", s)] = [np.array(q) for q in ((-.34, Y + s * .02, .50), (-.10, Y + s * .30, .07), (.40 + .05 * s, Y + s * .085 - .03, -.37))]
        leg[("m", s)] = [np.array(q) for q in ((-.74, Y + s * .025, .52), (-.52, Y + s * .40, .02), (.02, Y + s * .33, -.408))]
        leg[("h", s)] = [np.array(q) for q in ((-.99, Y + s * .025, .14), (-.62, Y + s * .37, -.36), (-.70 + .10 * s, Y + s * .30, -1.165))]
    p = lambda *q: [(x, Y, z) for x, z in q]
    bones = {"still": segs(p((-1.40, -1.02), (-1.22, -.985), (-1.08, -.88)), [.03] * 3), "abd": segs(p((-1.08, -.88), (-1.035, -.70), (-1.03, -.45), (-1.03, -.20), (-1.01, .04)), [.035] * 5),
             "tho": segs(p((-1.01, .04), (-.985, .22), (-.90, .40), (-.76, .525), (-.58, .575), (-.41, .55), (-.30, .485)), [.036] * 7), "head": segs(p((-.285, .475), (-.215, .405), (-.13, .30)), [.03, .04, .03])}
    for (n, s), (a, b, c) in leg.items():
        nm = n + ("l" if s < 0 else "r")
        d = (c - b) / np.linalg.norm(c - b)
        bones[nm + "u"], bones[nm + "f"], bones[nm + "t"] = [(a + (b - a) * .06, b, .016, .017)], [(b, c - d * .10, .015, .011)], [(c - d * .10, c + (.045, 0, 0), .010, .010)]
    rig = Rig(bones, sharp=9)

    def pose(t):
        r, w = clk.reach(t), clk.after(t)
        x, y = .012 * sway(t, 3.7, ph) + .11 * r * (1 - .7 * w), .026 * sway(t, 2.1, ph + 1, .5)
        ab = shear(.6 * x, .7 * y, -.88)
        th = after(turn((-1.01, Y, .04), rot((0, 1, 0), 4 * r * (1 - w) + .6 * sway(t, 4.9, ph)), ab), shear(.3 * x, .5 * y, .04))
        hd = turn((-.29, Y, .48), rot(Z, 7 * sway(t, 3.1, ph)) @ rot((0, 1, 0), 3 * sway(t, 2.7, ph) - 8 * r * (1 - w)), th)
        out = dict(abd=ab, tho=th, head=hd)
        for (n, s), (a, b, c) in leg.items():
            nm = n + ("l" if s < 0 else "r")
            T, R = c, np.eye(3)
            if n == "a":
                k = clk.tap(t, (s + 1) // 2)
                T = c + Z * .055 * k
                if s < 0:
                    T, R = goal(clk, L, t, T, -.10, .036, .20, .012), np.eye(3)
                else:
                    T = T + away(clk, t, -.26, .20, .045)
            out[nm + "u"], out[nm + "f"], out[nm + "t"] = limb(a, b, c - (c - b) / np.linalg.norm(c - b) * .10, c, T, th, R, 1.25)
        return out
    B = Body(o, rig, pose)
    B.hang("STICK")
    for ob in o.all("EYES"):
        B.hang(ob, bone="head")

    def feel(P, t):
        d = np.clip(P[:, 0] + .20, 0, 1)
        s = np.where(P[:, 1] < Y, 0, 2.2)
        Q = P.copy()
        Q[:, 2] += (d ** 1.3 * .13 * (np.sin(2.6 * t + s + ph) + .3 * np.sin(6.1 * t + s) - 1.2 * d * 0)).astype("f4") + (d * .28 * clk.reach(t)).astype("f4")
        Q[:, 1] += (d ** 1.3 * .10 * np.sin(2.1 * t + 2 * s)).astype("f4")
        return Q
    B.hang("ANTENNAE", bone="head", before=feel)
    return [("alt", leg[("a", -1)][2])], pose


def flames(o, seed):
    """candles: the flame leans and stretches, its lamp goes with it"""
    for n, ob in enumerate(o.all("FLAME")):
        P = W.rest_of(ob)[0]
        z0, h = P[:, 2].min(), np.ptp(P[:, 2])
        if ob.data.users > 1:
            ob.data = ob.data.copy()

        def f(t, ob=ob, P=P, z0=z0, h=h, n=n):
            u = ((P[:, 2] - z0) / h)[:, None]
            Q = P + u ** 1.6 * h * np.array([[.16 * sway(t, .61, n + seed), .12 * sway(t, .53, n + 2 + seed), 0]])
            Q[:, 2] = z0 + (Q[:, 2] - z0) * (1 + .13 * (flicker(t, n + 7 * seed, .5) - 1))
            W.put(ob, Q)
        o.on(f)
    for n, ob in enumerate(o.all("mole_candle", "mole_stub", "mole_desk")):
        e = [None]

        def g(t, ob=ob, n=n, e=e):
            if e[0] is None:                                                               # after gain(): only the ratio changes
                e[0] = ob.data.energy
            ob.data.energy = e[0] * flicker(t, n + 7 * seed, .09)
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        o.on(g)


ALL = {f.__name__: f for f in (heron, beetles, angler, hare, mole, mushrooms, snail, hermit, stick)}
