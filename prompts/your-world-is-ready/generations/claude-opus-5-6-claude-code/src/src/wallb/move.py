"""Life in the six rooms. Everything is a function of the film's second t alone.

A room is built once at rest. Whatever moves is a small function f(t) that sets its things to second t, always starting from the rest form, so any order of seconds is right.
    from wallb.move import move
    coll = room_sloth.build(19.9, "draft", 0)
    move(coll, 20.6)            # the same room at another second, about .1 to .6 s instead of building it anew
"""
import numpy as np

CLICK, SHUT = 20.25, 21.75
MOVES = {}                                                                # name of the room's collection -> its functions
_REST = {}                                                                # weights and directions, shared by the copies of a room


def move(coll, t):
    """sets a room that was built by wallb to second t of the film"""
    for f in MOVES.get(coll.name, ()):
        f(float(t))
    return coll


# ------------------------------------------------------------ time
def ss(x, a=0., b=1.):
    k = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def sway(t, period, phase=0., k=.35):
    """-1..1, never quite the same twice"""
    w = 2 * np.pi * t / period + phase
    return float((np.sin(w) + k * np.sin(w * .618 + phase * 2.3) + k * .5 * np.sin(w * 1.732 + phase * .7)) / (1 + k * 1.2))


def breath(t, period, phase=0.):
    """0..1: in quicker than out, a short rest when the air is out"""
    f = (t / period + phase / 6.283) % 1
    return float(ss(f, 0, .40) * (1 - ss(f, .45, .92)))


class Clock:
    """when this one types, clicks and shuts its lid. s = number of its screen"""
    def __init__(self, s):
        from wall import screen as ws
        self.ws, self.s = ws, s
        self.keys = np.sort(np.random.default_rng(7 + s).uniform(19.05, 20.02, 9))
        self.off = float(np.random.default_rng(900 + s).uniform(-.29, .19))  # this room is so much later than the others; with the lag of screen.py never more than .3 s
        lag = .10 * float(np.random.default_rng(31 + s).random())
        self.start = SHUT - .30 + lag + self.off                              # the lid begins to come down
        self.end = SHUT + lag + self.off

    def own(self, t):
        """the second this room's laptop lives in"""
        return t - self.off * float(ss(t, 20.6, 21.1))

    def lid(self, t):
        return self.ws.lid(self.own(t), self.s)

    def tap(self, t, hand=None):
        """0..1: the hand is lifted just before it hits a key. hand 0 or 1: they take turns, both help each other at the click (0 only)"""
        k = self.keys if hand is None else self.keys[hand::2]
        a = np.exp(-((t - k + .070) / .036) ** 2).sum()
        if hand in (0, None):
            a += 1.7 * np.exp(-((t - CLICK + .115) / .055) ** 2)
        return float(min(a, 1.7))

    def wink(self, t, every=1.7):
        """0..1 lids closed, about every 1.7 s, a tenth of a second long"""
        r = np.random.default_rng(self.s + 50)
        k = 18.6 + every * (np.arange(5) + r.uniform(-.3, .3, 5))
        return min(1.0, float(np.exp(-((t - k) / .075) ** 2).sum()))

    def reach(self, t):
        """0 on the keys .. 1 at the upper edge of the lid"""
        return float(ss(t, self.start - .72, self.start - .06))

    def after(self, t):
        """0..1 when the lid is shut: the back straightens"""
        return float(ss(t, self.end + .12, self.end + 1.1))


# ------------------------------------------------------------ transforms: (A, b) means x -> A x + b
ONE = (np.eye(3), np.zeros(3))


def rot(axis, deg):
    a = np.radians(deg)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


def on(G, x):
    return G[0] @ np.asarray(x, float) + G[1]


def after(G, H):
    """first H, then G"""
    return G[0] @ H[0], G[0] @ H[1] + G[1]


def turn(pivot, R, G=ONE, shift=(0, 0, 0)):
    """a joint: turn by R round the pivot (a place of the rest form), then what the parent does"""
    p = np.asarray(pivot, float)
    return after(G, (R, p - R @ p + np.asarray(shift, float)))


def exhale(t, period, phase=0.):
    """0..1 while the air of `breath` goes out"""
    f = (t / period + phase / 6.283) % 1
    return float(ss(f, .42, .56) * (1 - ss(f, .70, 1.0)))


def flicker(t, seed=0, deep=.25):
    """light of a fire, about 1"""
    r = np.random.default_rng(seed)
    f, p, a = np.array([1.3, 2.7, 4.9, 8.3, 11.9]), r.uniform(0, 6.283, 5), np.array([.8, .7, .6, .45, .3])
    return 1 + deep * float((np.sin(6.283 * f * t + p) * a).sum() / a.sum() * 1.6)


def _to(a, b):
    """smallest turn that brings direction a to b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -.9999:
        return rot(np.cross(a, (.3, .5, .8)), 180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def _bone(a, b, a2, b2, R0):
    """rest bone a-b comes to a2-b2 and is stretched along itself if it must"""
    d, e = b - a, b2 - a2
    k = np.linalg.norm(e) / np.linalg.norm(d)
    u = d / np.linalg.norm(d)
    A = _to(R0 @ d, e) @ R0 @ (np.eye(3) + (k - 1) * np.outer(u, u))
    return A, a2 - A @ a


def arm(S, E, H, target, G=ONE, hand=None, most=1.22):
    """two bones and a hand: shoulder S, elbow E, wrist H at rest. The wrist goes to target; G moves the shoulder; hand = turn of the hand in the room.
    returns the transforms of upper arm, fore arm, hand"""
    S, E, H, T = (np.asarray(x, float) for x in (S, E, H, target))
    S2 = on(G, S)
    l1, l2 = np.linalg.norm(E - S), np.linalg.norm(H - E)
    d = T - S2
    D = np.linalg.norm(d)
    full = (l1 + l2) * .995
    k = min(max(D / full, 1.), most)
    if D > full * k:                                                        # too far away even for a stretched arm
        T = S2 + d * full * k / D
        D = full * k
    l1, l2 = l1 * k, l2 * k
    D = max(D, abs(l1 - l2) * 1.02 + 1e-6)
    u = (T - S2) / np.linalg.norm(T - S2)
    pole = G[0] @ (E - (S + (H - S) * ((E - S) @ (H - S)) / ((H - S) @ (H - S))))   # the elbow stays on its side
    pole = pole - u * (pole @ u)
    pole = pole / max(np.linalg.norm(pole), 1e-9)
    x = (D * D + l1 * l1 - l2 * l2) / (2 * D)
    E2 = S2 + u * x + pole * np.sqrt(max(l1 * l1 - x * x, 0))
    R = np.eye(3) if hand is None else hand
    return _bone(S, E, S2, E2, G[0]), _bone(E, H, E2, T, G[0]), (R, T - R @ H)


def goal(clk, L, t, K, x, y=.022, lift=.10, dz=.008):
    """where the tip K of a hand is at second t: on the keys, then in an arc to the point x of the upper edge of the lid L, then down with it"""
    r = clk.reach(t)
    return np.asarray(K, float) * (1 - r) + (L.edge(t, x, y=y) + np.array([0, 0, dz])) * r + np.array([0, 0, lift * np.sin(np.pi * r)])


def limb(S, E, H, K, target, G=ONE, R=None, most=1.22):
    """like arm(), but the tip K of the hand goes to the target. R turns the hand"""
    R = np.eye(3) if R is None else R
    return arm(S, E, H, np.asarray(target, float) - R @ (np.asarray(K, float) - np.asarray(H, float)), G, R, most)


# ------------------------------------------------------------ bodies
class Rig:
    """bones = {name: [(a, b, radius a, radius b), ...]}; the first one stands still. Every point follows the bones near it, near in units of their thickness"""
    def __init__(self, bones, sharp=7, apart=()):
        """apart = [({"f1", "h1"}, {"still"}), ...]: these two sets never share a point, where they only lie against each other (a hand that rests on a knee)"""
        self.bones, self.sharp, self.apart = bones, sharp, apart

    def _sides(self, W):
        n = list(self.bones)
        for A, B in self.apart:
            a, b = [n.index(x) for x in A], [n.index(x) for x in B]
            yield a, b, W[:, a].sum(1), W[:, b].sum(1)

    def cut(self, V, F):
        """which faces stay: those that glue two such sets together go"""
        W, keep = self._near(V), np.ones(len(F), bool)
        for _, _, wa, wb in self._sides(W):
            s, both = (wa >= wb)[F], (np.minimum(wa, wb) > .02)[F].any(1)
            keep &= ~(both & s.any(1) & ~s.all(1))
        return keep

    def weights(self, P):
        W = self._near(P)
        for a, b, wa, wb in list(self._sides(W)):
            W[np.ix_(wa >= wb, b)] = 0
            W[np.ix_(wa < wb, a)] = 0
        W[W < .004] = 0
        return W / W.sum(1, keepdims=True)

    def _near(self, P):
        P = np.asarray(P, "f4")
        W = np.empty((len(P), len(self.bones)), "f4")
        for i, segs in enumerate(self.bones.values()):
            best = np.full(len(P), 1e9, "f4")
            for a, b, ra, rb in segs:
                a, d = np.asarray(a, "f4"), np.asarray(b, "f4") - np.asarray(a, "f4")
                k = np.clip(((P - a) @ d) / max(float(d @ d), 1e-12), 0, 1)
                q = P - a - k[:, None] * d
                best = np.minimum(best, np.sqrt((q * q).sum(1)) / (ra + (rb - ra) * k))
            W[:, i] = 1 / (np.maximum(best, .25) ** self.sharp + 1e-9)
        return W / W.sum(1, keepdims=True)

    def bend(self, P, W, T):
        """T = {bone: (A, b)}"""
        out = P.copy()
        for i, n in enumerate(self.bones):
            if n not in T:
                continue
            w = W[:, i]
            k = np.nonzero(w > 0)[0]
            if len(k):
                A, b = T[n]
                p = P[k]
                out[k] += w[k, None] * (p @ (A - np.eye(3)).T.astype("f4") + b.astype("f4"))
        return out


def swell(P, c, r, up=(0, 0, 0)):
    """directions in which a chest at c with half axes r widens, strongest at its skin"""
    q = (np.asarray(P, float) - c) / r
    d = np.linalg.norm(q, axis=1, keepdims=True)
    n = q / np.maximum(d, 1e-6) / np.asarray(r)
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) + np.asarray(up, float)
    return (n * np.exp(-np.maximum(d - .6, 0) ** 2 * 2.2) * ss(d, .05, .5)).astype("f4")


def rest_of(ob):
    """the points of a mesh or of hair, and for hair how many points a hair has"""
    d = ob.data
    A, k = (d.vertices, "co") if ob.type == "MESH" else (d.points, "position")
    P = np.empty(len(A) * 3, "f4")
    A.foreach_get(k, P)
    return P.reshape(-1, 3), (1 if ob.type == "MESH" else len(A) // max(len(d.curves), 1))


def put(ob, P):
    d = ob.data
    if ob.type == "MESH":
        d.vertices.foreach_set("co", P.astype("f4").ravel())
        d.update()
    else:
        d.points.foreach_set("position", P.astype("f4").ravel())
        d.update_tag()


class Body:
    """hangs things of a room on a rig. pose(t) -> {bone: transform}; chests = [(middle, half axes, metres, f(t) 0..1)]"""
    def __init__(self, room, rig, pose, chests=()):
        self.room, self.rig, self.pose, self.chests = room, rig, pose, chests
        self.last = (None, None)

    def at(self, t):
        if self.last[0] != t:
            self.last = (t, self.pose(t))
        return self.last[1]

    def hang(self, name, anchor=None, before=None, bone=None, tag=""):
        """the thing follows the bones. anchor: (n,3) places whose bones the points follow, for stiff pieces. before(P, t): own movement first. bone: everything follows this one"""
        ob = name if not isinstance(name, str) else self.room.find(name)
        if ob is None:
            return
        base = ob.name.split(".")[0]
        shared = base in self.room.forms and anchor is None and before is None and bone is None    # the same form in every copy of the room
        key = (self.room.name, base, tag, len(ob.data.vertices) if ob.type == "MESH" else len(ob.data.points))
        if not shared or key not in _REST:
            P, k = rest_of(ob)
            Q = P if anchor is None else np.asarray(anchor, "f4")
            if k > 1:                                                       # a hair follows its root
                Q = P[::k]
            if bone:
                W = np.zeros((len(Q), len(self.rig.bones)), "f4")
                W[:, list(self.rig.bones).index(bone)] = 1
            else:
                W = self.rig.weights(Q)
            D = [swell(Q, c, r) * a for c, r, a, _ in self.chests]
            if k > 1:
                W, D = np.repeat(W, k, 0), [np.repeat(d, k, 0) for d in D]
            busy = W[:, 0] < .999
            for d in D:
                busy |= np.abs(d).max(1) > 2e-5
            if before is not None:
                busy[:] = True
            i = np.nonzero(busy)[0]
            rest = (P, i, W[i], [d[i] for d in D])
            if shared:
                _REST[key] = rest
        else:
            rest = _REST[key]
        P, i, W, D = rest
        if ob.data.users > 1 or ob.data.get("moved"):                       # every copy of the room needs its own form now
            ob.data = ob.data.copy()
        ob.data["moved"] = 1

        def f(t):
            p = P[i]
            if before is not None:
                p = before(p, t).astype("f4")
            for d, (_, _, _, g) in zip(D, self.chests):
                p = p + d * np.float32(g(t))
            out = P.copy()
            out[i] = self.rig.bend(p, W, self.at(t))
            put(ob, out)
        self.room.on(f)
