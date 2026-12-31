"""Puts the new heads, hair, hands (woman) and clothes, shoes, hats (clothes) on a moving skeleton: pieces of INTERFACE.md -> cloth run -> stored frames, in the same files as the old people.
people/person.py calls make() for everybody in cast2.READY.  plain = first pass (writes what the cloth run needs)."""
import importlib
import os
import time

import numpy as np

from people import anim, body, person, props
from crowd2 import bags
bags.install(vars(props))                                                 # the sewn bags of city take the place of the old ones
from people.mocap import J

NB = 23
PID = dict(top=person.TOP, bottom=person.BOTTOM, skin=person.SKIN, hair=person.HAIR, shoes=person.SHOE, hat=person.ON, bag=person.THING)
FIX = 9                                                                 # colours that never change
HB = [J["Head"], J["Neck"], J["Spine1"]]


def mod(name):
    try:
        m = importlib.import_module("crowd2." + name)
        if name == "hair2":                                            # long fair hair: many thin locks instead of a few broad ones
            m.LONG.setdefault("long fine", (430, 8, 3.2, 105, 480, .15, .25, -8, .40))
        return m
    except ModuleNotFoundError as e:
        if name not in str(e):
            raise
        return None


def flat(x):
    """one piece or lists of pieces -> list; the numbers in `on` count inside the list they came in"""
    if x is None:
        return []
    return [dict(x)] if isinstance(x, dict) else [dict(q) for q in x]


class Stand:
    """rough parts for tests while the real ones are being made: old head, old hands, old coat with a fine second skin fastened to it"""
    @staticmethod
    def head_mesh(p):
        q = dict(p, skin=(.5, .3, .2), browc=(.02, .01, .01), beard=0, lip=(.8, .6, .5), hair=None)
        V, Q, col, W, _ = body.head_mesh(q)
        col = col.copy(); col[:, :3] *= (.5, .3, .2)
        return dict(V=V, Q=Q, W=W, col=col, mat="skin", tint="skin")

    @staticmethod
    def hand_mesh(p, s, k, glove=None):
        V, Q, col, W = body.hand_mesh(p, s, {"phone": "phone", "pole": "grip", "cup": "grip"}.get(k, "relax"), 0)
        col = col.copy(); col[:, :3] *= (.5, .3, .2); col[:, 3] = 0
        return dict(V=V, Q=Q, W=W, col=col, mat="skin", tint="skin")

    @staticmethod
    def dress(p):
        """the old clothes in the right kind and colour"""
        from people import wear
        jeans, down = "jeans" in p["bottom"], "down" in p["top"]
        a, b = wear.bottom(p, "jeans" if jeans else "suit"), wear.top(p, "puffer" if down else "coat")
        A = dict(V=a["V"], Q=a["Q"], W=a["W"], uv=a["uv"], col=(.035, .050, .085) if jeans else (.030, .030, .034), mat="denim" if jeans else "cotton", tint="bottom", cloth=True, free=1 - a["pin"], limb=a["g"], stiff=.3, th=.003)
        B = dict(V=b["V"], Q=b["Q"], W=b["W"], uv=b["uv"], col=(.10, .035, .030) if down else (.040, .037, .036), mat="nylon" if down else "wool", tint="top", cloth=True, free=1 - b["pin"], limb=b["g"], stiff=b["stiff"], th=.006, quilt=b if down else None)
        out = [A, B] + [dict(V=x[0], Q=x[1], W=x[3], col=(.30, .29, .27) if p["shoes"] == "sneaker" else (.02, .015, .01), mat="shoe" if p["shoes"] == "sneaker" else "leather", tint="shoes") for x in (body.shoe_mesh(p, s, "sneaker" if p["shoes"] == "sneaker" else "dress") for s in (-1, 1))]
        if p.get("scarf"):
            h = wear.headpiece(p, "scarf", seed=p["seed"], edge=None)
            h = wear.tails(p, h, b)
            out.append(dict(V=h["V"], Q=h["Q"], W=h["W"], uv=h["uv"], col=(.16, .028, .020), mat="knit", tint=None, th=.004))
        if p.get("hat"):
            h = wear.headpiece(p, "beanie", seed=p["seed"])
            out.append(dict(V=h["V"] + (0, -.006, .056), Q=h["Q"], W=h["W"], uv=h["uv"], col=((.23, .17, .055), (.014, .015, .018), (.055, .06, .068), (.13, .018, .016), (.018, .030, .060))[p["seed"] % 5], mat="knit", tint="hat", th=.004))
        return out


def tried(real, stand, name):
    """the real part, or the rough one as long as the real one is not finished"""
    def f(*a):
        if real is not None and hasattr(real, name):
            try:
                return getattr(real, name)(*a)
            except Exception as e:
                print(f"   {name}: not ready ({type(e).__name__} {str(e)[:90]}), rough one instead", flush=True)
        return getattr(stand, name)(*a)
    return f


def hats_in_time(sec=60):
    """a knitted hat that is still being worked on may take minutes: after that the old one is taken"""
    h = mod("hats")
    if h is None or not hasattr(h, "piece") or getattr(h, "limited", False):
        return
    import signal
    real, kept = h.piece, {}

    def piece(p):
        k = (p.get("seed"), p.get("hat"))
        if k not in kept:
            def stop(*a):
                raise TimeoutError
            old = signal.signal(signal.SIGALRM, stop)
            signal.alarm(sec)
            try:
                kept[k] = real(p)
            except Exception as e:
                print(f"   hat of {p.get('head')} not ready ({type(e).__name__} {str(e)[:60]})", flush=True)
                kept[k] = None
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old)
        if kept[k] is None:
            raise AttributeError("hat")
        return [dict(q) for q in ([kept[k]] if isinstance(kept[k], dict) else kept[k])]
    h.piece, h.limited = piece, True


def moves(c):
    """walks now or later: only then the clothes need the cloth run; who stands wears them exactly as they were settled"""
    return isinstance(c["clip"], str) or c["clip"][0] == "go"


def coatnet(p, i):
    """the settled cloth of an overcoat as a net for the cloth run; everything of the coat is fastened to it"""
    import pickle
    f = f"/root/worlds/cache/crowd2/steps/{i}_coatcloth.pkl"
    if not os.path.exists(f):
        return None
    S, R, info = pickle.load(open(f, "rb"))
    T = np.asarray(S["tri"], int)
    V = np.asarray(R["V"], float)
    if len(V) == len(R["X"]) and np.allclose(V[:50], np.asarray(R["X"])[:50]):
        from crowd2 import form
        V = form.unpose(form.stand(p), np.asarray(R["X"], float), np.asarray(R["W"], float))
    top = V[:, 2].max()
    return dict(V=V, Q=np.concatenate([T, T[:, 2:]], 1), W=np.asarray(R["W"], float), col=(.1, .1, .1, 0), mat="clothes_wool", tint="top", cloth=True, show=False, stiff=.75, free=np.clip((top - .035 - V[:, 2]) / .03, 0, 1), tag="net")


def shod(p, i):
    """takes a pair that is finished"""
    sh = mod("shoes")
    if sh is not None and p["shoes"] not in sh.KIND:
        alt = [k for k in {"walking boot": ("ankle boot", "leather laceup"), "rubber boot": ("ankle boot", "leather laceup"), "ankle boot": ("leather laceup",)}.get(p["shoes"], ("sneaker",)) if k in sh.KIND]
        if alt:
            print(f"   {i}: {alt[0]} instead of {p['shoes']}", flush=True)
            return dict(p, shoes=alt[0], shoes0=p["shoes"])
    return p


def pieces(p, c):
    """everything somebody wears and is, in one list; `on` is turned into the piece itself"""
    out = []
    hats_in_time()

    def take(L, tag):
        L = flat(L)
        for q in L:
            q["tag"] = tag
            if q.get("on") is not None:
                q["on"] = L[q["on"]]
        out.extend(L)
    heads, hands, hair, clothes = mod("heads"), mod("hands"), mod("hair2"), mod("clothes")

    def bare(L):
        """skin without what lies inside sleeves and collar"""
        try:
            return [clothes.hide(p, q) if q.get("tint") == "skin" else q for q in flat(L)]
        except Exception as e:
            print(f"   {c['id']}: skin is not cut away ({type(e).__name__} {e})", flush=True)
            return L
    take(bare(tried(heads, Stand, "head_mesh")(p)), "head")
    for s, k in zip((-1, 1), p["hands"]):
        if k != "pocket":
            h_ = flat(tried(hands, Stand, "hand_mesh")(p, s, k, p.get("glove"))); b_ = flat(bare(h_))
            take([dict(q, whole=dict(o)) for q, o in zip(b_, h_)] if len(b_) == len(h_) else b_, "hand")          # the whole hand with its piece of forearm, for sleeves that are pushed up later (wristed)
    if hasattr(hair, "mass"):
        take([q for q in flat(hair.mass(p, p.get("hat"))) if p.get("hat") != "hood up"], "hair")      # under a hood only the strands at the forehead
    L = tried(clothes, Stand, "dress")(p)
    take([dict(q, no=n_) for n_, q in enumerate(flat(L))], "clothes")
    have = {q.get("tint") for q in flat(L)}
    miss = {k for k in ("top", "bottom", "shoes", "hat") if k not in have and (k != "hat" or p.get("hat") not in (None, "hood up"))}
    if miss:
        print(f"   {c['id']}: old {', '.join(sorted(miss))}", flush=True)
        take([q for q in Stand.dress(p) if q["tint"] in miss], "clothes")
    return out


PART = dict(clothes_wool="top", clothes_knit="under", clothes_scarf="scarf", clothes_suiting="bottom", clothes_denim="bottom", jackets_nylon="top", clothes_herringbone="top", clothes_shirt="under")


JACKETS = ("down jacket", "long down coat", "quilted vest", "leather jacket", "denim jacket open", "field jacket open", "parka", "yellow raincoat", "child coat")


def dyed(L, p):
    """the colours of cast2.WEAR: every garment keeps its own light and dark places"""
    cols = p.get("cols") or {}
    for q in L:
        if q["mat"].startswith("jackets_") or p["top"] in JACKETS and q.get("tint") == "top":
            if q.get("tint") == "top" and cols.get("top") is not None and len(q["V"]) > 40 and "fur" not in str(q.get("name")) + q["mat"]:      # sewn in black and dyed yellow: the worn places would shine more than any cloth can
                c = np.array(q["col"], float)
                new, r_ = np.asarray(cols["top"], float), c[:, :3] / np.maximum(np.median(c[:, :3], 0), .003)
                c[:, :3] = np.clip(new * np.where(r_ > 1, 1 + np.minimum(r_ - 1, 3) * .3, r_), .002, .62)
                q["col"] = c
            continue
        k = PART.get(q["mat"]) or (q.get("tint") if q.get("tint") in ("shoes", "hat") and q["mat"].split("_")[0] in ("shoes", "hats") else None)
        new = cols.get(k)
        if new is None or q.get("tint") == "skin":
            continue
        if k == "shoes":                                               # sole and laces keep their own
            continue
        c = np.array(q["col"], float)
        old = np.median(c[:, :3], 0)
        c[:, :3] = np.clip(c[:, :3] * (np.asarray(new) / np.maximum(old, .003)), .002, .8)
        q["col"] = c


# ---------------------------------------------------------------- fastened pieces
def neighbours(n, Q):
    E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)] + [Q[:, [(i + 1) % 4, i]] for i in range(4)])
    E = np.unique(E[E[:, 0] != E[:, 1]], axis=0)
    cnt = np.bincount(E[:, 0], minlength=n)
    st = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    nb = -np.ones((n, max(cnt.max(), 2)), int)
    nb[E[:, 0], np.arange(len(E)) - st[E[:, 0]]] = E[:, 1]
    return nb


def tangents(V, nb):
    """two neighbours that lie opposite each other: their line turns with the cloth"""
    n, m = nb.shape
    D = V[np.maximum(nb, 0)] - V[:, None]
    D = D / np.maximum(np.linalg.norm(D, axis=2, keepdims=True), 1e-9)
    G = np.einsum("nia,nja->nij", D, D)
    ok = (nb >= 0)[:, :, None] & (nb >= 0)[:, None]
    G = np.where(ok, G, 9)
    k = G.reshape(n, -1).argmin(1)
    a, b = nb[np.arange(n), k // m], nb[np.arange(n), k % m]
    lone = (a < 0) | (b < 0) | (a == b)
    return np.where(lone, np.maximum(nb[:, 0], 0), a), np.where(lone, np.arange(n), b)


def frames(X, Q, ab):
    """axes of the cloth at every point: (n, 3, 3), columns"""
    N = body.normals(X, Q)
    t = X[ab[0]] - X[ab[1]]
    t = t - (t * N).sum(1, keepdims=True) * N
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return np.stack([t, np.cross(N, t), N], 2)


class Bound:
    """points X (normals N) that hang on a net V, Q: every one goes with the small patch of cloth round its nearest point"""
    K = 10

    def __init__(self, V, Q, X, N, limb=None, xlimb=None, ban=None):
        self.V, self.Q = V, Q
        n = len(V)
        nb = neighbours(n, Q)
        self.ab = tangents(V, nb)
        NV = body.normals(V, Q)
        near = np.zeros(len(X), int)
        for a in range(0, len(X), 2000):
            s = slice(a, a + 2000)
            d = np.sqrt(((X[s, None] - V[None]) ** 2).sum(2))
            d = d + .006 * (1 - np.abs(N[s] @ NV.T))
            if limb is not None:
                d = d + .05 * (xlimb[s, None] != limb[None])
            if ban is not None:
                d = d + 9.0 * ban[None]
            near[s] = d.argmin(1)
        r2 = np.concatenate([np.arange(n)[:, None], nb, np.where(nb[:, :, None] >= 0, nb[np.maximum(nb, 0)], -1).reshape(n, -1)], 1)
        r2 = np.sort(r2, 1)
        r2[:, 1:][r2[:, 1:] == r2[:, :-1]] = -1
        C = r2[near]
        if ban is not None:
            C = np.where((C >= 0) & ban[np.maximum(C, 0)], -1, C)
        d = np.where(C >= 0, np.linalg.norm(X[:, None] - V[np.maximum(C, 0)], axis=2), 1e3)
        o = np.argsort(d, 1)[:, :self.K]
        self.C = np.maximum(np.take_along_axis(C, o, 1), 0)
        d = np.take_along_axis(d, o, 1)
        far = np.minimum(d[:, -1:], .05) if d.shape[1] else .03
        far = np.where(d[:, -1:] > 1, np.where(d < 1, d, 0).max(1, keepdims=True) * 1.05, d[:, -1:]) + 1e-5
        w = np.clip(1 - d / far, 0, 1) ** 2 + 1e-9 * (d < 1)
        self.w = w / w.sum(1, keepdims=True)
        F0 = frames(V, Q, self.ab)
        self.d = np.einsum("nkba,nkb->nka", F0[self.C], X[:, None] - V[self.C])      # in the axes of each cloth point

    def at(self, X):
        """X = the net now -> the points now"""
        F = frames(X, self.Q, self.ab)
        return ((X[self.C] + np.einsum("nkab,nkb->nka", F[self.C], self.d)) * self.w[..., None]).sum(1)


def outward(V, Q, W, Z=None):
    """normals that look away from the middle of the body"""
    N = body.normals(V, Q)
    r = V - V.mean(0)
    r[:, 2] = 0
    return N * np.where((N * r).sum(1) < 0, -1, 1)[:, None]


def spread(D, known, nb, n=5, keep=.75):
    """a shift that is known at some points runs out softly into their surroundings"""
    D = D * known[:, None]
    ok = nb >= 0
    for _ in range(n):
        near = (D[np.maximum(nb, 0)] * ok[..., None]).sum(1) / np.maximum(ok.sum(1), 1)[:, None]
        D = np.where(known[:, None], D, near * keep)
    return D


def tuck(q, X):
    """where two layers of a coat lie on each other (closed fronts, collar) the inner one goes with the outer one: the cloth run does not keep them apart"""
    V, Q, n = q["X0"], q["Q"], len(q["X0"])
    nb = neighbours(n, Q)
    N = outward(V, Q, q["W"])
    trunk = np.isin(limbs(q["W"]), (0, 3, 4))
    inner = np.zeros(n, bool)
    for a in range(0, n, 1500):
        s = slice(a, min(a + 1500, n))
        d = V[None] - V[s, None]
        r = np.linalg.norm(d, axis=2)
        h = (d * N[s, None]).sum(2)
        inner[s] = ((r < .024) & (h > .0022) & (h > .62 * r) & trunk[None]).any(1)
    inner &= trunk
    if inner.sum() < 20:
        return X
    near = np.where(nb >= 0, inner[np.maximum(nb, 0)], False).sum(1) / np.maximum((nb >= 0).sum(1), 1)      # no single points
    inner = (inner & (near > .3)) | (near > .7)
    i = np.flatnonzero(inner)
    b = Bound(V, Q, V[i], N[i], None, None, ban=inner)
    far = np.linalg.norm(V[b.C[:, 0]] - V[i], axis=1) > .035
    i, k = i[~far], ~far
    known = np.zeros(n, bool); known[i] = True
    Y = X.copy()
    for f in range(len(X)):
        D = np.zeros((n, 3))
        D[i] = b.at(X[f])[k] - X[f][i]
        Y[f] = X[f] + spread(D, known, nb)
    print(f"   two layers: {len(i)} of {n} points go with the one outside, moved by {1000 * np.linalg.norm(Y - X, axis=2)[:, i].mean():.0f} mm", flush=True)
    return Y


def clear(L, jacket, walking=False):
    """nothing of the trousers comes through what is worn over them. In the stance: hoodie and jacket at least 4 mm outside; walking: they keep at least two thirds of the distance they had"""
    from scipy.spatial import cKDTree
    legs = [q for q in L if q["tag"] == "clothes" and q.get("tint") == "bottom" and q.get("show", True) is not False and len(q["V"]) > 1500]
    if not legs:
        return
    g = max(legs, key=lambda q: len(q["V"]))
    lm = limbs(g["W"])

    def side(X):
        """normals away from the leg or the belly they lie on"""
        N = body.normals(X, g["Q"])
        if "way_" not in g:
            r = np.zeros_like(X)
            for k in np.unique(lm):
                m = lm == k
                r[m] = X[m] - X[m].mean(0)
            r[:, 2] = 0
            g["way_"] = 1 if (N * r).sum() > 0 else -1
        return N * g["way_"]
    over_ = [q for q in L if q["tag"] == "clothes" and q.get("tint") in (("top", "under") if jacket else ("under",)) and q.get("show", True) is not False]
    if not over_:
        return
    zt = g["X0"][:, 2].max() + .02

    def shift(X, G, N, T, want, nb):
        i = np.flatnonzero((X[:, 2] < zt) & (want > 0))
        D = np.zeros_like(X)
        if len(i) == 0:
            return D
        d, j = T.query(X[i], distance_upper_bound=.05)
        ok = np.isfinite(d)
        i, j = i[ok], j[ok]
        h = ((X[i] - G[j]) * N[j]).sum(1)
        need = np.clip(want[i] - h, 0, .03)
        D[i] = N[j] * need[:, None]
        K = nb >= 0
        for _ in range(3):                                                # softly into the surroundings, never less than needed
            M_ = (D[np.maximum(nb, 0)] * K[..., None]).sum(1) / np.maximum(K.sum(1), 1)[:, None]
            D = np.where((np.linalg.norm(M_, axis=1) > np.linalg.norm(D, axis=1))[:, None], M_, D)
        return D
    if not walking:
        G = g["X0"]; N = side(G); T = cKDTree(G)
        for q in over_:
            q["nb_"] = neighbours(len(q["V"]), q["Q"])
            i = q["X0"][:, 2] < zt
            d, j = T.query(q["X0"][i], distance_upper_bound=.05)
            h = np.full(len(i), -1.0)
            ok = np.isfinite(d)
            k = np.flatnonzero(i)[ok]
            h[k] = ((q["X0"][k] - G[j[ok]]) * N[j[ok]]).sum(1)
            if q["pid"] != person.UNDER and not jacket:
                continue
            w = np.where(h > -.02, .004, -1.0)
            w[h < -.02] = -1
            q["X0"] = q["X0"] + shift(q["X0"], G, N, T, w, q["nb_"])
            q["gap_"] = np.where(h > -.02, np.clip(np.maximum(h, .004) * .66, .003, .016), -1.0)
        return
    for f in range(len(g["X"])):
        G = np.asarray(g["X"][f], float); N = side(G); T = cKDTree(G)
        for q in over_:
            if "gap_" in q and "X" in q:
                q["X"][f] = q["X"][f] + shift(np.asarray(q["X"][f], float), G, N, T, q["gap_"], q["nb_"])


def beneath(L, scarf_out=False):
    """the sweater stays under the coat: wherever it was inside in the stance (or came through by less than 6 mm; on the trunk below the neck by any amount up to 35 mm: n45's jacket was settled 26 mm inside the hoodie) it keeps 3 mm below the cloth in every picture. A hood that lies outside on the collar is left alone"""
    from scipy.spatial import cKDTree
    ok = lambda q, n: q["tag"] == "clothes" and q.get("show", True) is not False and "X" in q and len(q["V"]) > n and len(q["Q"])
    low = [q for q in L if ok(q, 200) and (PART.get(q["mat"]) == "under" or q.get("tint") == "under" or "knit" in q["mat"] or str(q.get("name")).startswith("hoodie"))]
    scarves = [q for q in L if ok(q, 200) and PART.get(q["mat"]) == "scarf" and not scarf_out]
    tops = [q for q in L if ok(q, 600) and q.get("tint") == "top" and not any(q is o for o in low)]
    if not tops or not (low or scarves):
        return
    way = []
    for g in tops:
        N, lm = body.normals(np.asarray(g["X0"], float), g["Q"]), limbs(g["W"]); r = np.zeros_like(N)
        for k in np.unique(lm):
            r[lm == k] = g["X0"][lm == k] - g["X0"][lm == k].mean(0)
        r[:, 2] = 0
        way.append(1 if (N * r).sum() > 0 else -1)

    def cover(get):
        G = [np.asarray(get(g), float) for g in tops]; N = np.concatenate([body.normals(x, g["Q"]) * w for x, g, w in zip(G, tops, way)]); G = np.concatenate(G)
        return {k: (cKDTree(G[on == k]), G[on == k], N[on == k]) for k in np.unique(on)}

    def high(X, lm, C):                                               # a sleeve is compared with a sleeve, the trunk with the trunk
        H, Nj = np.full(len(X), -1.0), np.zeros_like(X)
        for k, (T, G, N) in C.items():
            m = np.flatnonzero(lm == k)
            if len(m):
                d, j = T.query(X[m], distance_upper_bound=.035)
                fin = np.isfinite(d); j = np.where(fin, j, 0); v = X[m] - G[j]; h = (v * N[j]).sum(1); side = np.sqrt(np.maximum((v * v).sum(1) - h * h, 0))
                H[m] = np.where(fin & (side < .010), h, -1.0); Nj[m] = N[j]
        return H, Nj
    on = np.concatenate([limbs(g["W"]) for g in tops]); C = cover(lambda g: g["X0"]); S_ = []
    for q in low:
        lm = limbs(q["W"]); h0, _ = high(np.asarray(q["X0"], float), lm, C); nb = neighbours(len(q["V"]), q["Q"]); q["X"] = np.array(q["X"], "f4"); S_.append([q, (h0 < .006) | (q["W"][:, [J["Neck"], J["Neck1"], J["Head"]]].sum(1) < .1), nb, nb >= 0, 0, 0.0, lm])
    for q in scarves:                                                  # a scarf that hangs inside the open coat (n01) stays inside; one that lies on the coat is not touched
        lm = np.zeros(len(q["V"]), int); h0, _ = high(np.asarray(q["X0"], float), lm, C); near = h0 > -.5; ins = near & (h0 < .012)
        print(f"   scarf: {near.sum()} of {len(h0)} points at the coat, {ins.sum()} inside", flush=True)
        if near.sum() > 50 and ins.sum() > .6 * near.sum():
            nb = neighbours(len(q["V"]), q["Q"]); q["X"] = np.array(q["X"], "f4"); S_.append([q, q["W"][:, [J["Neck"], J["Neck1"], J["Head"]]].sum(1) < .1, nb, nb >= 0, 0, 0.0, lm])
    F = len(tops[0]["X"])
    for k in range(F):
        C = cover(lambda g: g["X"][k])
        for r in S_:
            q, may, nb, K = r[:4]; X = np.asarray(q["X"][k], float); h, Nj = high(X, r[6], C)
            need = np.where(may & (h > -.003), np.minimum(h + .003, .03), 0.0)
            if not (need > 0).any():
                continue
            r[4] += int((may & (h > .0005)).sum()); r[5] = max(r[5], float(h[may].max())); D = -Nj * need[:, None]
            for _ in range(3):
                M_ = (D[np.maximum(nb, 0)] * K[..., None]).sum(1) / np.maximum(K.sum(1), 1)[:, None]
                D = np.where((np.linalg.norm(M_, axis=1) > np.linalg.norm(D, axis=1))[:, None], M_, D)
            q["X"][k] = X + D * may[:, None]
    said = [f"{q.get('name') or q['mat']} {n / F:.0f} points a picture, by up to {1000 * w:.0f} mm" for q, _, _, _, n, w, _ in S_ if n]
    if said:
        print("   came through the coat, now beneath: " + "; ".join(said), flush=True)
    up = [J["LeftArm"], J["RightArm"]]
    if any((g["W"][:, up].sum(1) > .8).sum() > 100 for g in tops):       # the coat has sleeves: shoulder and upper arm of what is under it are never seen, only seen when they come through at the armhole (n45)
        for q in [r[0] for r in S_ if any(r[0] is c for c in scarves)]:      # the edge of the scarf next to the armhole of the coat
            A_ = np.concatenate([np.asarray(g["X0"], float)[g["W"][:, up].sum(1) > .3] for g in tops]); d = cKDTree(A_).query(np.asarray(q["X0"], float))[0]; a = (d < .05)[q["Q"]].any(1) & (np.asarray(q["W"])[:, J["Head"]][q["Q"]].mean(1) < .1)
            print(f"   scarf: {a.sum()} of {len(a)} faces next to the armhole left out", flush=True)
            if a.any() and a.mean() < .5:
                q["Q"] = np.asarray(q["Q"])[~a]
        for q in low:
            a = q["W"][:, up].sum(1)[q["Q"]].mean(1) > .12
            if a.any() and not a.all():
                q["Q"] = np.asarray(q["Q"])[~a]


def covered(L, p):
    """skin of neck and chest that lies under the coat is never seen, only seen when it comes through (n19: a light patch on the raincoat): out, except within 5 cm of an edge of the coat"""
    from scipy.spatial import cKDTree
    tops = [q for q in L if q["tag"] == "clothes" and q.get("tint") == "top" and q.get("show", True) is not False and "X" in q and len(q["V"]) > 600]
    if not tops:
        return
    P, E = [], []
    for g in tops:
        e = np.sort(np.concatenate([np.asarray(g["Q"])[:, [i, (i + 1) % 4]] for i in range(4)]), 1); e = e[e[:, 0] != e[:, 1]]; u, n = np.unique(e, axis=0, return_counts=True); x = np.asarray(g["X"][0], float)
        P.append(x); E.append(x[np.unique(u[n == 1])])
    P, E = np.concatenate(P), np.concatenate(E); TP, TE = cKDTree(P), cKDTree(E) if len(E) else None
    hand = [j for n, j in J.items() if "Hand" in n or "ForeArm" in n]
    for q in L:
        if q.get("tint") != "skin" or "X" not in q or q["tag"] == "clothes":
            continue
        x = np.asarray(q["X"][0], float); W = np.asarray(q["W"]); d, j = TP.query(x); far = TE.query(P[j])[0] if TE is not None else np.full(len(x), 1.0)
        v = (d < .04) & (far > .05) & (W[:, hand].sum(1) < .1) & (W[:, J["Head"]] < .3)
        if p["top"] == "yellow raincoat":                                  # closed up to the chin, sewn of panels whose edges lie everywhere
            v |= (W[:, J["Head"]] < .5) & (W[:, hand].sum(1) < .1)
        a = v[q["Q"]].all(1)
        if a.any():
            print(f"   skin under the coat left out: {a.sum()} of {len(a)} faces of {q['mat']}, edges of the coat {len(E)} of {len(P)} points", flush=True); q["Q"] = np.asarray(q["Q"])[~a]


ATOP = tuple(x for x in os.environ.get("ATOP", "n05").split(",") if x)       # their scarf lies OVER a closed coat; the rule for the scarf inside an open coat (beneath) pressed n05's into the down jacket and cut it at the armholes: it looked torn


def atop(L, id, gap=.005):
    """a scarf that lies on a closed coat stays on it: wherever a point comes nearer than `gap` to the cloth or into it, it is lifted, both layers and the fringe together and softly all round"""
    if id not in ATOP:
        return False
    from scipy.spatial import cKDTree
    on = [q for q in L if q["tag"] == "clothes" and q.get("show", True) is not False and "X" in q and len(q["V"]) > 100]
    S_ = [q for q in on if PART.get(q["mat"]) == "scarf"]
    g = max([q for q in on if q.get("tint") == "top"], key=lambda q: len(q["V"]))
    N0 = body.normals(np.asarray(g["X0"], float), g["Q"]); r = (g["X0"] - g["X0"].mean(0)) * (1, 1, 0); way = 1 if (N0 * r).sum() > 0 else -1
    P0 = np.concatenate([q["X0"] for q in S_]); at = np.cumsum([0] + [len(q["X0"]) for q in S_]); d, near = cKDTree(P0).query(P0, k=48); w = np.exp(-(d / .012) ** 2); w /= w.sum(1)[:, None]; wide = d < .014
    may = np.clip((P0[:, 2].max() - .03 - P0[:, 2]) / .03, 0, 1)                      # the loop at the neck stays as it was settled
    n = np.zeros(2); worst = 0.0
    for q in S_:
        q["X"] = np.array(q["X"], "f4")
    for f in range(len(g["X"])):
        G = np.asarray(g["X"][f], float); N = body.normals(G, g["Q"]) * way; Y = np.concatenate([q["X"][f] for q in S_]).astype(float)
        e, j = cKDTree(G).query(Y, k=8); u = np.exp(-(e / .012) ** 2) + 1e-9; v = ((Y[:, None] - G[j]) * N[j]).sum(-1); h = (v * u).sum(1) / u.sum(1); h = np.minimum(h, v[:, 0])
        need = np.where(e[:, 0] < .035, np.clip(gap - h, 0, .03), 0) * may; n += ((h[may > .5] < 0).sum(), (may > .5).sum()); worst = max(worst, need.max())
        lift = np.where(wide, need[near], 0).max(1)
        D = (N[j] * u[..., None]).sum(1); D /= np.maximum(np.linalg.norm(D, axis=1), 1e-9)[:, None]
        for _ in range(3):
            lift = (lift[near] * w).sum(1); D = (D[near] * w[..., None]).sum(1)
        D /= np.maximum(np.linalg.norm(D, axis=1), 1e-9)[:, None]; Y = Y + D * lift[:, None]
        for q, a, b in zip(S_, at, at[1:]):
            q["X"][f] = Y[a:b]
    print(f"   {id}: scarf lies over the coat, {n[0] / max(n[1], 1):.1%} of its points were in the cloth, lifted by at most {1000 * worst:.0f} mm", flush=True)
    if os.environ.get("DUMP"):
        import pickle
        pickle.dump([{k: q.get(k) for k in ("X0", "Q", "W", "mat", "tint", "name", "tag", "col", "V")} | dict(X=np.asarray(q["X"], "f4")[::8]) for q in on], open(os.environ["DUMP"], "wb"))
    return True


def beside(q, o):
    """a scarf that lies on or in the coat goes with the coat where it touches it"""
    V, n = q["X0"], len(q["X0"])
    b = Bound(o["X0"], o["Q"], V, body.normals(V, q["Q"]), limbs(o["W"]), np.zeros(n, int))
    gap = np.array([np.linalg.norm(o["X0"] - v, axis=1).min() for v in V])
    c = np.clip((.035 - gap) / .020, 0, 1)
    nb = neighbours(n, q["Q"])
    ok = nb >= 0
    for _ in range(6):
        c = .5 * c + .5 * (c[np.maximum(nb, 0)] * ok).sum(1) / np.maximum(ok.sum(1), 1)
    print(f"   scarf goes with the coat: {(c > .5).mean():.0%}", flush=True)
    return np.stack([x + (b.at(y) - x) * c[:, None] for x, y in zip(q["X"], o["X"])])


# ---------------------------------------------------------------- the person
def limbs(W):
    """0 trunk, 1 left arm, 2 right arm, 3 left leg, 4 right leg"""
    g = np.zeros((len(W), 5))
    for n, j in J.items():
        k = (3 if n.startswith("Left") else 4) if any(x in n for x in ("Leg", "Foot", "Toe")) else (1 if n.startswith("Left") else 2) if ("Arm" in n or "Hand" in n) else 0
        g[:, k] += W[:, j]
    return g.argmax(1)


def grips(p, c):
    """poles, cups and phones go exactly where the fingers of the new hands close: the wrist turns until the thing stands as it should"""
    from people import props
    hands = mod("hands")
    props.GRIP.clear()
    h = c.get("hold")
    if not hasattr(hands, "hold") or not isinstance(h, dict):
        return h
    h = {k: dict(v) for k, v in h.items()}
    for s, k in zip((-1, 1), p["hands"]):
        n = "Left" if s < 0 else "Right"
        g = hands.hold(p, k)
        if g is None:
            continue
        props.GRIP[k] = np.asarray(g[0], float)
        if k in ("pole", "cup") and "rot" in h.get(n, {}):
            R = np.asarray(h[n]["rot"], float)
            up = props.tiltm(8, 0) @ np.array([0, 0, 1.0]) if k == "pole" else np.array([0, 0, 1.0])
            h[n]["rot"] = R @ anim.fromto(np.asarray(g[1], float) @ R, up).T
    return h


def smooth(y, n, loop):
    """running mean of 2n+1 frames, twice"""
    k = np.ones(2 * n + 1) / (2 * n + 1)
    for _ in range(2):
        y = np.convolve(np.concatenate([y[-n:], y, y[:n]]) if loop else np.pad(y, n, mode="edge"), k, "valid")
    return y


def ground(S, M, L, looped, v):
    """puts the shoes that are really worn on the ground: anim.solve only knows the bare foot. Who stands has both soles flat; who walks rolls, with the lowest sole on the ground"""
    sh = [q for q in L if (q.get("tint") == "shoes" or str(q["mat"]).startswith("shoes_")) and q.get("show", True) is not False]      # the rubber sole has no tint
    if not sh:
        return M
    M = M.copy()
    F, z = len(M), np.array([0, 0, 1.0])
    T, P = M[:, :23, :, :3].copy(), np.einsum("fjab,jb->fja", M[:, :23, :, :3], S[:23]) + M[:, :23, :, 3]
    V, W = np.concatenate([np.asarray(q["V"], float) for q in sh]), np.concatenate([np.asarray(q["W"], float)[:, :23] for q in sh])
    feet = []
    for n in ("Left", "Right"):
        f, t = J[n + "Foot"], J[n + "ToeBase"]
        m = W[:, f] + W[:, t] > .98
        x, w = V[m], W[m]
        k = x[:, 2] < x[:, 2].min() + .012
        x, w = x[k], w[k]
        i = np.random.default_rng(1).permutation(len(x))[:260]
        i = np.unique(np.concatenate([i, np.argsort(x[:, 1])[:12], np.argsort(-x[:, 1])[:12], np.argsort(x[:, 0])[:12], np.argsort(-x[:, 0])[:12]]))
        feet.append((f, t, x[i], w[i][:, t]))

    def sole(T, P):
        r = []
        for f, t, x, wt in feet:
            a = np.einsum("fab,nb->fna", T[:, f], x - S[f]) + P[:, f][:, None]
            b = np.einsum("fab,nb->fna", T[:, t], x - S[t]) + P[:, t][:, None]
            r.append((a * (1 - wt)[:, None] + b * wt[:, None])[..., 2].min(1))
        return np.stack(r, 1)
    h = sole(T, P)
    was = h.min(1)
    dz = -smooth(h.min(1), 6 if looped else 15, looped)
    P[:, :, 2] += dz[:, None]
    A = np.stack([P[:, f] for f, *_ in feet], 1)                        # ankles, on the way
    vel = np.gradient(A[..., :2], axis=0) * 60
    if looped:
        vel[..., 1] += v
    sp = np.linalg.norm(vel, axis=2)
    want = A.copy()
    for i, (f, t, x, wt) in enumerate(feet):
        hi = h[:, i] + dz
        if looped:
            c = (hi < .022) & (sp[:, i] < .9)
        else:
            c = (hi < .075) & (np.stack([smooth(sp[:, i], 4, False)]).min(0) < .16)
        c = smooth(c.astype(float), 5 if looped else 8, looped)
        if not looped:                                                 # flat on the ground while it carries or rests
            for j in (f, t):
                n = T[:, j, :, 2]
                T[:, j] = anim.fromto(n, n * (1 - c)[:, None] + z * c[:, None]) @ T[:, j]
        P[:, t] = P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f])
        want[:, i, 2] = c                                              # kept for below
    h = sole(T, P)
    for i in range(2):
        c = want[:, i, 2].copy()
        d = -h[:, i] * np.maximum(c, h[:, i] < 0)
        want[:, i] = A[:, i]
        want[:, i, 2] += np.maximum(smooth(d, 2, looped), -h[:, i])
    if not looped:                                                       # setting off: one of the two soles is always on the ground
        m = np.min([h[:, i] + want[:, i, 2] - A[:, i, 2] for i in range(2)], 0)
        m = smooth(m, 3, False)
        P[:, :, 2] -= m[:, None]
        want[:, :, 2] -= m[:, None]
    slip, turned, up = 0.0, np.zeros((2, F), bool), [None, None]
    go_ = smooth(np.linalg.norm(np.gradient(P[:, 0, :2], axis=0), axis=1) * 60, 6, looped)
    thr = .16 + .55 * np.clip((go_ - .25) / .35, 0, 1)                      # who walks rolls over the foot, who stands does not
    if not looped:                                                       # nor does it turn: only a real pivot over 14 degrees stays
        for i, (f, t, x, wt) in enumerate(feet):
            q = resting(want[:, i], h[:, i])
            a = np.unwrap(np.arctan2(-T[:, f, 0, 1], T[:, f, 1, 1]))
            for u, w_ in runs(q):                                       # who turns on the spot sets the foot down anew every 11 degrees
                now = np.median(a[u:min(u + 12, w_)])
                k = u + 12
                while k < w_ - 12:
                    if abs(a[k] - now) > .19 and not (i and turned[0][max(k - 12, 0):k + 13].any()):      # one foot after the other
                        q[k - 7:k + 8] = False
                        turned[i][k - 7:k + 8] = True
                        now = np.median(a[k + 8:min(k + 20, w_)])
                        k += 20
                    k += 1
            b = held(a, q)
            for j in (f, t):
                T[:, j] = anim.axis((0, 0, 1), np.degrees(b - a)) @ T[:, j]
        P[:, [t for _, t, *_ in feet]] = np.stack([P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f]) for f, t, *_ in feet], 1)
    touch = [touching(T[:, f], T[:, t], want[:, i], S[f], S[t], x, wt, looped, v, thr) for i, (f, t, x, wt) in enumerate(feet)]
    C = [q[4] for q in touch] if looped else carries(*touch, turned)
    for i, (f, t, x, wt) in enumerate(feet):                              # and does not turn on the ground either, also not in the middle of a bend
        q = np.zeros(len(C[i]) + 1, bool)
        q[1:] |= C[i]
        q[:-1] |= C[i]
        if not looped:
            q &= ~turned[i]
        a = np.unwrap(np.arctan2(-T[:, f, 0, 1], T[:, f, 1, 1]))
        b = held(np.concatenate([a] * 3), q)[F:2 * F] if looped else held(a, q)
        for j in (f, t):
            T[:, j] = anim.axis((0, 0, 1), np.degrees(b - a)) @ T[:, j]
        P[:, t] = P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f])
    touch = [touching(T[:, f], T[:, t], want[:, i], S[f], S[t], x, wt, looped, v, thr) for i, (f, t, x, wt) in enumerate(feet)]
    for i in range(2):                                                   # a sole that carries does not move over the ground, not by a millimetre
        want[:, i], s_, up[i] = planted(want[:, i], touch[i], C[i], looped, turned[i])
        slip = max(slip, s_)
    want[:, :, 2] -= np.maximum(np.minimum(up[0], up[1]), 0)[:, None]      # never both feet in the air
    if not looped:
        P = upright(S, T, P, want, go_)
    leg = np.linalg.norm(S[J["LeftLeg"]] - S[J["LeftUpLeg"]]) + np.linalg.norm(S[J["LeftFoot"]] - S[J["LeftLeg"]])
    up_ = taller(P, want, leg, looped, go_)
    reach = .998 if not looped and len(up_) and np.ptp(up_) == 0 else .995         # who stands may have a straighter leg than who walks
    P[:, :, 2] += up_[:, None]
    dz = dz + up_
    k = 10 if not looped and np.ptp(up_) == 0 and go_.max() < .5 else 6          # who walks comes up again between two steps

    def deep(which):                                                      # hips come down where a leg would be too short (which: share of each leg that counts)
        low = np.zeros(F)
        for i, n in enumerate(("Left", "Right")):
            a = P[:, J[n + "UpLeg"]]
            ho = ((a - want[:, i])[:, :2] ** 2).sum(1)
            low = np.maximum(low, ((a - want[:, i])[:, 2] - np.sqrt(np.maximum((leg * reach) ** 2 - ho, .01))) * which[i])
        r = np.concatenate([low[-k:], low, low[:k]]) if looped else np.pad(low, k, mode="edge")
        low = smooth(np.lib.stride_tricks.sliding_window_view(r, 2 * k + 1).max(1), k // 2, looped)
        return np.minimum(low, np.maximum(dz, 0) + .07)                   # nobody goes down on their knees for a foot that is too far away
    low = np.zeros(F)
    if os.environ.get("HEEL", "1") != "0" and (looped or go_.max() > .4):      # first the leg in front says how high the hips are, then the foot behind lifts its heel by what is still missing
        on = np.ones(F) if looped else np.clip((go_ - .2) / .3, 0, 1)
        fr = np.stack([-T[:, 0, 1, 0], T[:, 0, 0, 0]], 1)
        fr /= np.linalg.norm(fr, axis=1)[:, None]
        back = [np.clip(np.sum((P[:, J[n + "UpLeg"]] - want[:, i])[:, :2] * fr, 1) / (.12 * leg), 0, 1) * on for i, n in enumerate(("Left", "Right"))]
        low = deep([1 - b for b in back])
        P[:, :, 2] -= low[:, None]
        want = heel(S, T, P, want, feet, leg, back, reach, looped)
    l_ = deep([np.ones(F)] * 2)
    P[:, :, 2] -= l_[:, None]
    low = low + l_
    if (low - np.maximum(dz, 0)).max() > .06:
        print("   LOOK hips low at", [round(k / 60 - 1 - 3, 1) for k in range(0, F, 10) if (low - np.maximum(dz, 0))[k] > .06][:20], flush=True)
    for i, n in enumerate(("Left", "Right")):
        f, t = J[n + "Foot"], J[n + "ToeBase"]
        T, P = anim.bend(S, T, P, J[n + "UpLeg"], J[n + "Leg"], f, want[:, i], knee=True)
        P[:, t] = P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f])
    print(f"   ground: soles were {1000 * was.min():.0f} .. {1000 * was.max():.0f} mm high, hips down by at most {1000 * low.max():.0f} mm, slip taken out {1000 * slip:.0f} mm", flush=True)
    M[:, :23, :, :3], M[:, :23, :, 3] = T, P - np.einsum("fjab,jb->fja", T, S[:23])
    return M


SEG = [("Hips", "Neck", .5, .435), ("Head", "Head", 0, .07)] + [(s_ + a, s_ + b, k, w) for s_ in ("Left", "Right") for a, b, k, w in (("UpLeg", "Leg", .43, .142), ("Leg", "Foot", .43, .043), ("Foot", "ToeBase", .5, .014), ("Arm", "ForeArm", .5, .027), ("ForeArm", "Hand", .45, .017), ("Hand", "Hand", 0, .006))]


def balance(M, P, S):
    """where the weight of a body is over its feet: ahead 0 = heels, 1 = tips of the toes (people stand at .35 to .55); side 0 = left ankle, 1 = right ankle; the way (metres) it would have to go to lie well"""
    ws = sum(w for *_, w in SEG)
    C = sum(w * (P[:, J[a]] * (1 - k) + P[:, J[b]] * k) for a, b, k, w in SEG) / ws
    y = M[:, J["LeftFoot"], :2, 1] + M[:, J["RightFoot"], :2, 1]                # where the feet look
    y = y / np.maximum(np.linalg.norm(y, axis=1), 1e-6)[:, None]
    f = M[:, J["Spine1"], :2, 1]
    f = f / np.maximum(np.linalg.norm(f, axis=1), 1e-6)[:, None]
    C = C[:, :2] + f * .435 * .025 / ws                                        # the spine runs behind the middle of the chest
    A, B = P[:, J["LeftFoot"], :2], P[:, J["RightFoot"], :2]
    a, b = np.einsum("fa,fa->f", A - C, y), np.einsum("fa,fa->f", B - C, y)
    long = 1.02 * np.linalg.norm(S[J["LeftToeBase"]] - S[J["LeftFoot"]]) + .12   # sole: 5 cm behind the ankle to 7 cm before the ball
    back, front = np.minimum(a, b) - .05, np.maximum(a, b) - .05 + long
    x = np.stack([y[:, 1], -y[:, 0]], 1)
    l, r = np.einsum("fa,fa->f", A - C, x), np.einsum("fa,fa->f", B - C, x)
    return dict(ahead=-back / (front - back), side=-l / np.where(np.abs(r - l) < .05, .05, r - l), apart=np.linalg.norm(A - B, axis=1), back=back, front=front, l=l, r=r, y=y, x=x)


def heel(S, T, P, want, feet, leg, back, reach, looped):
    """the foot behind rolls over its ball: where its leg would get too long the heel comes up, as in every real step, and not the hips down (they hung 25 to 50 mm too low at every step, all knees were bent). The ball stays where it is, so nothing slides. Turns T of the foot, gives the new way of the ankles"""
    want, g = want.copy(), np.radians(np.arange(0, 33.0))
    for i, (f, t, *_) in enumerate(feet):
        n = "Left" if f == J["LeftFoot"] else "Right"
        hip, d = P[:, J[n + "UpLeg"]], want[:, i] - (want[:, i] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f]))      # d: ball -> ankle
        ball = want[:, i] - d
        x = T[:, f, :, 0] * (1, 1, 0)
        x /= np.linalg.norm(x, axis=1)[:, None]
        c, s = np.cos(-g)[None, :, None], np.sin(-g)[None, :, None]
        r = d[:, None] * c + np.cross(x, d)[:, None] * s + (np.sum(x * d, 1)[:, None] * x)[:, None] * (1 - c)
        far = np.linalg.norm(ball[:, None] + r - hip[:, None], axis=2)
        k = np.where((far <= leg * reach).any(1), (far <= leg * reach).argmax(1), far.argmin(1))
        q = np.degrees(g[k]) * back[i]
        w = np.concatenate([q[-4:], q, q[:4]]) if looped else np.pad(q, 4, mode="edge")
        q = smooth(np.lib.stride_tricks.sliding_window_view(w, 9)[:, 2:7].max(1), 2, looped)
        R = np.stack([anim.axis(x[j], np.array([-q[j]]))[0] for j in range(len(q))])
        T[:, f] = R @ T[:, f]
        want[:, i] = ball + np.einsum("fab,fb->fa", R, d)
        print(f"   heel {n}: up by at most {q.max():.0f} degrees", flush=True)
    return want


def taller(P, want, leg, looped, go_):
    """nobody walks on bent knees: the legs of the recorded people were a little shorter than ours, the leg that carries stood at 20 to 37 degrees in the middle of the step (real: 8 to 20). The hips come up until it is about 14; where a leg would get too long they come down again, as they do in a real step"""
    k = np.array([J["LeftUpLeg"], J["RightUpLeg"]])
    d = want - P[:, k]
    ahead = np.linalg.norm(d[..., :2], axis=2)
    one = np.where(want[:, 0, 2] < want[:, 1, 2], 0, 1)
    r = np.arange(len(P))
    mid = ahead[r, one] < .13
    a_ = min(1.0, go_.max() / .9)                                          # whoever goes slowly (n25, .6 m/s) goes too
    walk = np.ones(len(P)) if looped else np.clip((go_ - .45 * a_) / (.35 * a_), 0, 1) * (go_.max() > .4)
    m = mid & (walk > .9)
    if m.sum() < 5:                                                      # who only stands: the leg that carries is nearly straight (6 to 8 degrees), they stood with 12 to 23
        u = float(np.clip(np.median((np.sqrt(np.maximum((leg * .9978) ** 2 - ahead ** 2, .01)) + d[..., 2]).min(1)), 0, .03))
        print(f"   taller: hips up by {1000 * u:.0f} mm while standing", flush=True)
        return np.full(len(P), u) if u > .002 else np.zeros(len(P))
    miss = np.sqrt(np.maximum((leg * np.cos(np.radians(float(os.environ.get("TALL", 7))))) ** 2 - ahead[r, one] ** 2, .01)) + d[r, one, 2]
    u = float(np.clip(np.median(miss[m]), 0, .06 if looped else .07))
    print(f"   taller: hips up by {1000 * u:.0f} mm while walking", flush=True)
    s, q = 0.0, walk < .1
    if not looped and q.sum() > 60:                                      # who waits and then goes: also while they wait (n21 stood with 30 degrees)
        s = float(np.clip(np.median((np.sqrt(np.maximum((leg * .995) ** 2 - ahead ** 2, .01)) + d[..., 2]).min(1)[q]), 0, .06))
        print(f"   taller: hips up by {1000 * s:.0f} mm while waiting", flush=True)
    return s + (u - s) * smooth(walk, 14, looped)


def upright(S, T, P, want, go_):
    """who stands has the middle of the body over the feet: the recordings leave the hips up to 16 cm ahead of the ankles, that looks like leaning back. The hips go back until they are 6 cm ahead, and sideways as far as the weight lies outside of both feet"""
    still = 1 - np.clip((go_ - .12) / .25, 0, 1)
    P2 = P.copy()
    P2[:, [J["LeftFoot"], J["RightFoot"]]] = want
    q = balance(np.concatenate([T, P2[..., None]], 3), P2, S)
    k = still > .9
    if not k.any():
        return P
    ahead = ((P2[:, J["Hips"], :2] - want[:, :, :2].mean(1)) * q["y"]).sum(1)
    back = float(np.clip(min(np.median(ahead[k]) - .06, np.median(((q["ahead"] - .42) * (q["front"] - q["back"]))[k])), 0, .075))
    over = np.maximum(q["l"] - .015, 0) + np.minimum(q["r"] + .015, 0)                # left ankle right of the weight, or right ankle left of it
    over = np.where(q["r"] - q["l"] > .02, over, 0)
    side_ = smooth(np.clip(over, -.075, .075) * still, 22, False)
    d = q["x"] * side_[:, None] - q["y"] * (back * smooth(still, 10, False))[:, None]
    d = np.stack([smooth(d[:, 0], 6, False), smooth(d[:, 1], 6, False)], 1)
    P = P.copy()
    P[:, :, :2] += d[:, None]
    print(f"   upright: hips back by {100 * back:.0f} cm, sideways by at most {100 * np.abs(side_).max():.0f} cm", flush=True)
    return P


def runs(m):
    e = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(m).astype(int), [0]])))
    return list(zip(e[::2], e[1::2]))


def held(a, q):
    """a turn (radians) that stays the same as long as the foot carries (q); in between it goes over softly, with half of what the recording does on the way"""
    b, R = a.copy(), runs(q)
    for u, w in R:
        b[u:w] = np.median(a[u:w])
    for (_, w0), (u1, _) in zip(R[:-1], R[1:]):
        g = np.linspace(0, 1, u1 - w0 + 2)
        k = g * g * (3 - 2 * g)
        b[w0 - 1:u1 + 1] = b[w0 - 1] * (1 - k) + b[u1] * k + (a[w0 - 1:u1 + 1] - (a[w0 - 1] * (1 - g) + a[u1] * g)) * .5
    return b


def resting(A, h):
    """pictures in which this foot of somebody who stands carries or rests (ankle A, height h)"""
    v = np.linalg.norm(np.gradient(A[:, :2], axis=0), axis=1) * 60
    c = smooth(v, 2, False) < .16
    for a, b in runs(~c):
        if b - a < 7 and a > 0 and b < len(c):
            c[a:b] = True
    for a, b in runs(c):
        if b - a < 8 and a > 0 and b < len(c):
            c[a:b] = False
    return c


def touching(Tf, Tt, A, Sf, St, x, wt, looped, v, thr):
    """where the sole is (pictures, points, 3) seen from the ground, how high its lowest point, how the part that touches moves, how fast, and in which pictures it carries"""
    F = len(A)
    toe = A + np.einsum("fab,b->fa", Tf, St - Sf)
    X = (np.einsum("fab,nb->fna", Tf, x - Sf) + A[:, None]) * (1 - wt)[None, :, None] + (np.einsum("fab,nb->fna", Tt, x - St) + toe[:, None]) * wt[None, :, None]
    n = 3 if looped else 1
    X = np.concatenate([X] * n)
    X[..., 1] += (v * np.arange(len(X)) / 60)[:, None]                    # as seen from the ground
    z = X[..., 2]
    zl = z.min(1)
    zz = np.minimum(z[1:] - zl[1:, None], 1) + np.minimum(z[:-1] - zl[:-1, None], 1)
    w = np.exp(-zz / .004)
    w /= w.sum(1, keepdims=True)
    D = X[1:] - X[:-1]
    if looped:
        for k in range(1, n):                                            # the seam of the ring
            D[k * F - 1, :, :2] = D[(k * F - 1) % F - 1, :, :2] if F > 2 else 0
    u = (D[..., :2] * w[..., None]).sum(1)                              # how the touching part moves in one picture
    sp = np.linalg.norm(u, axis=1) * 60
    sp = np.convolve(np.pad(sp, 2, mode="edge"), np.ones(5) / 5, "valid")
    if looped:
        c = (np.maximum(zl[1:], zl[:-1]) < .020) & (sp < .75)
    else:
        c = (np.maximum(zl[1:], zl[:-1]) < .030) & (sp < thr[1:])
    for a, b in runs(~c):                                               # a twitch is no step
        if b - a < (4 if looped else 7) and a > 0 and b < len(c):
            c[a:b] = True
    for a, b in runs(c):
        if b - a < (4 if looped else 8) and a > 0 and b < len(c):
            c[a:b] = False
    return X, zl, u, sp, c


def carries(one, two, turned):
    """somebody who walks always has one foot on the ground: where both seem to fly, the old one carries until the new one is the slower of the two; while one is set down anew for a turn the other one carries"""
    C, V = [one[4].copy(), two[4].copy()], [one[3] + one[1][1:] * 12, two[3] + two[1][1:] * 12]
    off = [t[1:] | t[:-1] for t in turned]
    for i in (0, 1):
        C[i][off[i]] = False
        V[i] = V[i] + 9.0 * off[i]
        for a, b in runs(off[i]):                                          # a little longer than the turn itself
            C[1 - i][max(a - 2, 0):b + 2] |= ~off[1 - i][max(a - 2, 0):b + 2]
    for a, b in runs(~(C[0] | C[1])):
        was = [i for i in (0, 1) if a > 0 and C[i][a - 1]]
        then = [i for i in (0, 1) if b < len(C[0]) and C[i][b]]
        if not was and not then:
            continue
        i, j = (was or then)[0], (then or was)[0]
        if i == j:
            C[i][a:b] = True
            continue
        k = a + int(np.argmin([V[i][a:a + n].sum() + V[j][a + n:b].sum() for n in range(b - a + 1)]))
        C[i][a:k] = True
        C[j][k:b] = True
    return C


def planted(A, touch, c, looped, turned):
    """the way of one ankle A (pictures, 3), changed so that the part of the sole which touches the ground stands still (touch = touching(), c = when it carries); between two places the foot is lifted. Gives the new way and the largest slip that was taken out"""
    X, zl, u, *_ = touch
    F, N, c = len(A), len(X), c.copy()
    if not looped:
        c &= ~(turned[1:] | turned[:-1])
    off, known, R = np.zeros((N, 2)), np.zeros(N, bool), runs(c)
    if not R:
        return A, 0.0, zl[F:2 * F] if looped else zl
    worst = 0.0
    for a, b in R:
        o = np.concatenate([[[0, 0]], np.cumsum(-u[a:b], 0)])
        o = o - (o.max(0) + o.min(0)) / 2
        off[a:b + 1] = o
        known[a:b + 1] = True
        if not looped or F <= a < 2 * F:
            worst = max(worst, np.ptp(o, axis=0).max())
    lift = np.zeros(N)
    k = np.flatnonzero(known)
    off[:k[0]], off[k[-1]:] = off[k[0]], off[k[-1]]
    cen = X[..., :2].mean(1) + off
    for (a0, b0), (a1, b1) in zip(R[:-1], R[1:]):                        # the way through the air
        g = np.linspace(0, 1, a1 - b0 + 1)
        g_ = g * g * (3 - 2 * g)
        off[b0:a1 + 1] = off[b0] * (1 - g_)[:, None] + off[a1] * g_[:, None]
        if not looped:
            far = np.linalg.norm(cen[a1] - cen[b0])
            top = np.clip(.010 + .16 * far, .012, .045) * np.sin(np.pi * g) ** .8
            lift[b0:a1 + 1] = np.maximum(top - np.maximum(zl[b0:a1 + 1], 0), 0) if far > .012 or turned[b0:a1].any() else 0
    if not looped and lift.any():
        lift = np.convolve(np.pad(lift, 2, mode="edge"), np.ones(5) / 5, "valid") * (~known | (lift > 0))
    n_ = np.arange(N)                                                      # what carries lies exactly on the ground, what flies keeps its height over it
    down = np.interp(n_, n_[known], -zl[known])
    lift = np.maximum(lift, 0) + np.maximum(down, -zl)
    for (a0, b0), (a1, b1) in zip(R[:-1], R[1:]):                          # and does not scrape
        if np.linalg.norm(cen[a1] - cen[b0]) > .05:
            g = np.linspace(0, 1, a1 - b0 + 1)
            lift[b0:a1 + 1] += np.maximum(.013 * np.sin(np.pi * g) ** .5 - zl[b0:a1 + 1] - lift[b0:a1 + 1], 0)
    if looped:
        off, lift, zl = off[F:2 * F], lift[F:2 * F], zl[F:2 * F]
    return A + np.concatenate([off, lift[:, None]], 1), worst, zl + lift


ROOMY = float(os.environ.get("ROOMY", 5))                                    # mm of air between hand and cuff, 0 = as the tailor cut it


def roomy(top, hand, b, along, axis, wr, keep):
    """a cuff that is narrower than the hand it lies on gets wider: round the axis, in fields of 15 degrees and 10 mm, the layers of the sleeve go outward until the innermost one is ROOMY mm off the skin; from 7 cm before the wrist on, soft"""
    def polar(X):
        s = along(X); o = X - axis(s); u = axis(np.array([wr + .01, wr - .05])); u = (u[0] - u[1]) / np.linalg.norm(u[0] - u[1])
        e = np.cross(u, [0, 0, 1.0]); e = np.cross(u, [0, 1.0, 0]) if np.linalg.norm(e) < .2 else e; e /= np.linalg.norm(e); g = np.cross(u, e)
        return s, np.arctan2(o @ g, o @ e), np.hypot(o @ g, o @ e), o
    if not hand:
        return 0
    s0, s1, A_ = wr - .07, wr + keep + .012, 24
    n = int(np.ceil((s1 - s0) / .01)); skin, cloth = np.zeros((n, A_)), np.full((n, A_), np.inf)
    for q in hand:
        s, a, r, _ = polar(q["X0"]); m = (s > s0) & (s < s1) & (r < .09)
        np.maximum.at(skin, (((s[m] - s0) / .01).astype(int).clip(0, n - 1), ((a[m] + np.pi) / (2 * np.pi) * A_).astype(int) % A_), r[m])
    for q in top:
        k = q["W"][:, b].sum(1) > .6; s, a, r, _ = polar(q["X0"]); m = k & (s > s0) & (s < s1) & (r < .12)
        np.minimum.at(cloth, (((s[m] - s0) / .01).astype(int).clip(0, n - 1), ((a[m] + np.pi) / (2 * np.pi) * A_).astype(int) % A_), r[m])
    near = lambda G, fn: (lambda H: np.stack([fn(H[max(j - 1, 0):j + 2], 0) for j in range(n)]))(fn(np.stack([np.roll(G, j, 1) for j in (-1, 0, 1)]), 0))      # a field with its neighbours
    inner = near(np.where(np.isfinite(cloth), cloth, 9.), np.min)
    need = np.where((inner < 1) & (skin > 0), skin + ROOMY / 1000 - inner, 0).clip(0, .020)
    need = near(need, np.max); k_ = np.array([.25, .5, .25])                                                              # first to the neighbours, then soft: nowhere less than needed, also not at the hem
    need = sum(w * np.roll(need, j, 1) for w, j in zip(k_, (-1, 0, 1))); p_ = np.pad(need, ((1, 1), (0, 0)), mode="edge"); need = .25 * p_[:-2] + .5 * p_[1:-1] + .25 * p_[2:]
    if need.max() < .001:
        return 0
    for q in top:
        k = np.clip((q["W"][:, b].sum(1) - .3) / .4, 0, 1); i = np.flatnonzero(k > 0); s, a, r, o = polar(q["X0"][i])
        y, x = np.clip((s - s0) / .01 - .5, 0, n - 1.001), ((a + np.pi) / (2 * np.pi) * A_ - .5) % A_; y0, x0 = y.astype(int), x.astype(int) % A_; fy, fx = y - y0, x - np.floor(x); x1 = (x0 + 1) % A_
        d = (need[y0, x0] * (1 - fx) + need[y0, x1] * fx) * (1 - fy) + (need[y0 + 1, x0] * (1 - fx) + need[y0 + 1, x1] * fx) * fy
        out_ = np.maximum(r - np.minimum(np.minimum(inner[y0, x0], inner[y0, x1]), np.minimum(inner[y0 + 1, x0], inner[y0 + 1, x1])), 0)
        d *= np.exp(-out_ / np.maximum(1.6 * d, 1e-4))                      # what lies further out gives way less, the order of the layers stays
        d *= k[i] * np.clip((s - s0 + .01) / .03, 0, 1) * (r < .12)
        q["add"] = (i, o / np.maximum(np.linalg.norm(o, axis=1), 1e-4)[:, None] * d[:, None])
    return float(need.max())


STAY = dict(n83=("Right",))                                                # that wrist hangs inside the flap of the coat, a shorter sleeve would end before the hand begins


def wristed(L, S, Z, M, stay=(), keep0=.028):
    """jackets were cut with sleeves that reach 6 to 15 cm over the hand, and the hand came through their side: in the stance the sleeve is pushed up until it ends 28 mm past the wrist and is laid round the forearm. Only hands that hang (with a bag too): where the wrist is bent more than 20 degrees (strap of a backpack, phone, umbrella, food) the long sleeve falls right and a shorter one shows the end of the forearm.
    A sleeve whose hand is in the pocket stays as it is. Gives back the sides that were changed. Moves X0, W and V of everything on that arm in the same way, so what is bound to the net stays bound."""
    done = []
    B, note = [q for q in L if q["tag"] == "clothes" and q.get("tint") not in ("bottom", "shoes", "skin", "scarf")], []
    st = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    for s_ in ("Left", "Right"):
        b = [J[s_ + n] for n in ("Arm", "ForeArm", "Hand")]
        if not any(q["tag"] == "hand" and q["W"][:, b[2]].mean() > .3 for q in L):       # in the pocket no hand is drawn (a stub alone says nothing: n57 has one and the hand hangs)
            note.append(f"{s_} in the pocket")
            continue
        a, e, w = (Z[j, :, :3] @ S[j] + Z[j, :, 3] for j in b)
        d = Z[b[2], :, :3] @ (S[b[2]] - S[b[1]]) / np.linalg.norm(S[b[2]] - S[b[1]])
        r_ = (S[b[2]] - S[b[1]]) / np.linalg.norm(S[b[2]] - S[b[1]])
        bent = np.degrees(np.arccos(np.clip(((M[:, b[1], :, :3] @ r_) * (M[:, b[2], :, :3] @ r_)).sum(1), -1, 1))); bent = float(np.percentile(bent, 60)); keep = keep0
        if bent > 20 or s_ in stay:
            note.append(f"{s_} stays (wrist bent {bent:.0f})")
            continue
        N = np.stack([a, e, w, w + .24 * d]); Ln = np.linalg.norm(np.diff(N, axis=0), axis=1); at = np.r_[0, np.cumsum(Ln)]; wr = at[2]

        def along(X):
            t = np.stack([np.clip((X - N[i]) @ (N[i + 1] - N[i]) / Ln[i] ** 2, 0 if i else -1, 1) for i in range(3)])
            C = N[:3, None] + t[..., None] * np.diff(N, axis=0)[:, None]
            r = np.linalg.norm(X - C, axis=2); k = np.exp(-(r - r.min(0)) / .006); k /= k.sum(0)          # soft from bone to bone, else the elbow gets a step
            return (k * (at[:3, None] + t * Ln[:, None])).sum(0)

        def axis(s):
            return np.stack([np.interp(s, at, N[:, j]) for j in range(3)], 1) + np.minimum(s, 0)[:, None] * (e - a) / Ln[0]
        P = [(q, q["W"][:, b].sum(1)) for q in B]
        X = np.concatenate([q["X0"][k > .6] for q, k in P]); G = np.concatenate([q["W"][k > .6][:, b] / k[k > .6, None] for q, k in P])
        if len(X) < 100:
            continue
        sx = along(X); end = np.percentile(sx, 99.7); more = end - wr - keep
        if more < .008 or end - wr > .20:
            continue
        lo = np.arange(at[1] - .08, end + .012, .012); o = X - axis(sx); c = np.zeros((len(lo), 3)); have = np.zeros(len(lo), bool)
        for i, y in enumerate(lo):
            m = np.abs(sx - y) < .012
            if m.sum() > 12:
                c[i], have[i] = (o[m].min(0) + o[m].max(0)) / 2, True
        c = np.stack([np.interp(lo, lo[have], c[have, j]) for j in range(3)], 1)
        c = np.stack([np.convolve(np.pad(c[:, j], 2, mode="edge"), np.ones(5) / 5, "valid") for j in range(3)], 1)
        gs = np.arange(-.05, end + .02, .012); gw = np.stack([[G[np.abs(sx - y) < .016, j].mean() if (np.abs(sx - y) < .016).any() else np.nan for y in gs] for j in range(3)], 1)
        ok = np.isfinite(gw[:, 0])
        for q, k in P:
            i = np.flatnonzero(k > .3)
            if not len(i):
                continue
            X = q["X0"][i]; s = along(X); f = st((k[i] - .3) / .4)
            t = np.clip((s - .10) / (end - .10), 0, 1.05); D = more * (.55 * t + .45 * t * t) * f                          # little at the shoulder, all of it at the cuff
            g = st((s - at[1] + .06) / (wr - at[1] - .01)) * f
            off = X - axis(s) - np.stack([np.interp(s, lo, c[:, j]) for j in range(3)], 1) * g[:, None]
            q["X0"][i] = axis(s - D) + off
            W = np.stack([np.interp(s - D, gs[ok], gw[ok, j]) for j in range(3)], 1); W /= W.sum(1, keepdims=True)
            q["W"][np.ix_(i, b)] = q["W"][np.ix_(i, b)] * (1 - f[:, None]) + W * k[i, None] * f[:, None]
            A = np.einsum("nj,jab->nab", q["W"][i], Z)
            q["V"][i] = np.linalg.solve(A[:, :, :3], (q["X0"][i] - A[:, :, 3])[..., None])[..., 0]
        for q in L:                                                          # skin that was cut away under the long sleeve comes back, up to 4.5 cm inside the new cuff
            o = q.get("whole")
            if o is None or q["W"][:, b].sum(1).mean() < .5:
                continue
            V, W = np.asarray(o["V"], float), np.asarray(o["W"], float); W = np.concatenate([W, np.zeros((len(V), 26 - W.shape[1]))], 1) if W.shape[1] < 26 else W; Q = np.asarray(o["Q"], int); Q = np.concatenate([Q, Q[:, 2:]], 1) if Q.shape[1] == 3 else Q
            f_ = (S[b[2]] - S[b[1]]) / np.linalg.norm(S[b[2]] - S[b[1]]); m = (V - S[b[2]]) @ f_ > keep - .045; Q = Q[m[Q].all(1)]; u = np.unique(Q); at_ = np.zeros(len(V), int); at_[u] = np.arange(len(u))
            col = np.asarray(o["col"], float); col = np.broadcast_to(col, (len(V), col.shape[-1])); col = np.concatenate([col, np.zeros((len(V), 4 - col.shape[1]))], 1)
            q.update(V=V[u], W=W[u], Q=at_[Q], col=col[u].copy(), X0=anim.skin(V[u], W[u], Z[None])[0], uv=None if o.get("uv") is None else np.asarray(o["uv"])[u])
        wide = roomy([q for q, k in P], [q for q in L if q.get("whole") is not None and q["W"][:, b].sum(1).mean() > .5], b, along, axis, wr, keep) if ROOMY else 0
        for q, k in P:
            if "add" in q:
                i, D = q.pop("add"); q["X0"][i] += D; A = np.einsum("nj,jab->nab", q["W"][i], Z)
                q["V"][i] = np.linalg.solve(A[:, :, :3], (q["X0"][i] - A[:, :, 3])[..., None])[..., 0]
        sk = [q for q in L if q["tag"] == "hand" and q["W"][:, b[2]].mean() > .3]                               # the last 5 cm go exactly as the skin under them (same weights), softly over another 5 cm: however the wrist bends, cuff and hand do not cut into each other
        Xs, Ws = np.concatenate([q["X0"] for q in sk]), np.concatenate([q["W"] for q in sk])
        for q, k in P:
            sq = along(q["X0"]); f = st((sq - (wr + keep - .10)) / .05) * st((k - .3) / .4); i = np.flatnonzero(f > 0)
            if not len(i):
                continue
            G_ = np.zeros((len(i), q["W"].shape[1]))
            for j in range(0, len(i), 2000):
                D2 = ((q["X0"][i[j:j + 2000], None] - Xs[None]) ** 2).sum(2); n6 = np.argpartition(D2, 12, axis=1)[:, :12]; w6 = 1 / (np.take_along_axis(D2, n6, 1) + 1e-4); w6 /= w6.sum(1, keepdims=True); G_[j:j + 2000] = (Ws[n6] * w6[..., None]).sum(1)
            q["W"][i] = q["W"][i] * (1 - f[i, None]) + G_ / G_.sum(1, keepdims=True) * q["W"][i].sum(1, keepdims=True) * f[i, None]
            A = np.einsum("nj,jab->nab", q["W"][i], Z)
            q["V"][i] = np.linalg.solve(A[:, :, :3], (q["X0"][i] - A[:, :, 3])[..., None])[..., 0]
        done.append(s_)
        note.append(f"{s_} {100 * (end - wr):.0f} cm over the wrist, {100 * np.linalg.norm(c[np.abs(lo - wr).argmin()]):.1f} cm beside it, wrist bent {bent:.0f} -> {1000 * keep:.0f} mm, cuff wider by {1000 * wide:.0f} mm")
    print("   sleeves pushed up: " + (", ".join(note) or "none"), flush=True)
    return done


def unspiked(L):
    """what is worn under a jacket is pushed below it point by point, and some points are bound to the wrong half of the net: they stood out as spikes (n78 8 cm). Cloth does not stretch: a point half of whose edges are 1.7 times and 3 cm longer than in the stance goes back between its neighbours"""
    note = []
    for q in L:
        if q["tag"] != "clothes" or "X" not in q or not str(q.get("name")).startswith(("hoodie", "sweater")):
            continue
        Q, X, n = q["Q"], q["X"], len(q["V"]); e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0); a, b = e.T; deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)
        cut = np.linalg.norm(q["X0"][a] - q["X0"][b], axis=1); hit = 0
        for f in range(len(X)):
            for _ in range(8):
                d = np.linalg.norm(X[f][a] - X[f][b], axis=1); bad = (d > 1.7 * cut) & (d > cut + .03)
                w = np.bincount(np.r_[a[bad], b[bad]], minlength=n) / deg; p = np.flatnonzero(w >= .5)
                if not len(p):
                    break
                if not hit:
                    q["X"] = X = np.array(X)
                hit += len(p); ok = w < .5; S_, c_ = np.zeros((n, 3)), np.zeros(n)
                for i, j in ((a, b), (b, a)):
                    k = ok[j]; np.add.at(S_, i[k], X[f][j[k]]); np.add.at(c_, i[k], 1)
                p = p[c_[p] > 0]; X[f][p] = S_[p] / c_[p, None]
        if hit:
            note.append(f"{q.get('name')} {hit}")
    if note:
        print("   single points laid back between their neighbours: " + ", ".join(note), flush=True)


def make(c, plain=True):
    t0 = time.time()
    p = shod(c["p"], c["id"])
    c = dict(c, p=p, hold=grips(p, c))
    form = mod("form")
    S = body.skeleton(p)
    clip, looped = person.motion(c)
    h_ = c.get("hold")
    if callable(h_):
        h_ = h_(len(clip["R"]))
    M, v = anim.solve(p, clip, looped, h_, c.get("lean", 0), None, c.get("head"), rest=c.get("rest"))
    L = pieces(p, c)
    M = person.extra(ground(S, M, L, looped, v), p, S)
    B = form.body(p)
    for q in L:
        q["V"], q["Q"] = np.asarray(q["V"], float), np.asarray(q["Q"], int)
        if q["Q"].shape[1] == 3:
            q["Q"] = np.concatenate([q["Q"], q["Q"][:, 2:]], 1)
        if q.get("W") is None:
            q["W"] = body.weights(B, q["V"])
        W = np.asarray(q["W"], float)
        q["W"] = np.concatenate([W, np.zeros((len(W), 26 - W.shape[1]))], 1) if W.shape[1] < 26 else W
        col = np.asarray(q["col"], float)
        col = np.broadcast_to(col, (len(q["V"]), col.shape[-1])).copy()
        q["col"] = col if col.shape[1] == 4 else np.concatenate([col, np.zeros((len(col), 1))], 1)
        q.setdefault("uv", None)
        q["pid"] = PID.get(q.get("tint"), FIX) if not str(q["mat"]).startswith("shoes_") else person.SHOE
    dyed(L, p)
    f0 = f"/root/worlds/cache/crowd2/stance_{p['seed']}.npy"
    Z = np.load(f0) if os.path.exists(f0) else form.stand(p)
    Z = np.concatenate([Z[:23], np.tile(np.eye(3, 4), (3, 1, 1))])
    if p.get("hat") == "hood up":
        z0 = S[J["Head"]][2]
        for q in L:
            if q["tag"] == "clothes" and q.get("tint") not in ("bottom", "shoes", "skin"):
                k = np.clip((q["V"][:, 2] - z0 + .015) / .05, 0, 1) * (np.hypot(q["V"][:, 0] - S[J["Head"]][0], q["V"][:, 1] - S[J["Head"]][1]) < .20)
                k = (k * k * (3 - 2 * k))[:, None]
                X_ = anim.skin(q["V"], q["W"], Z[None])[0]
                q["W"] = q["W"] * (1 - k)
                q["W"][:, J["Head"]] += k[:, 0]
                A_ = np.einsum("nj,jab->nab", q["W"], Z)
                q["V"] = np.linalg.solve(A_[:, :, :3], (X_ - A_[:, :, 3])[..., None])[..., 0]                           # stays where it was settled, only turns with the head from now on
    for q in L:
        q["X0"] = anim.skin(q["V"], q["W"], Z[None])[0]                    # as it was settled
    led = float(c.get("led", os.environ.get("LED", 1 if c["id"][0] == "n" else 0)))      # sleeves end at the wrist and go with the arm; the four special people (x01 to x04) are cut to measure
    led_ = wristed(L, S, Z, M, STAY.get(c["id"], ())) if led and p["top"] in JACKETS else []
    T_ = [q for f in c.get("things", []) for q in f(p, c)]                 # umbrella, phone, bags
    bags.lay(T_, L, Z, S)                                                  # bags lie on the coat, long hair falls behind a rucksack
    cl = [q for q in L if q.get("cloth")] if moves(c) else []
    if plain and not cl:
        print(f"{c['id']}: stands, no cloth run needed, {time.time() - t0:.1f} s", flush=True)
        return
    if plain:
        problem(c, p, B, M, v, looped, cl, Z)
        print(f"{c['id']}: cut (new), {len(cl)} cloth pieces, {len(M)} frames, {time.time() - t0:.1f} s", flush=True)
        if os.path.exists(f"{person.DIR}/{c['id']}.npz"):
            return
    step = person.STEP * (1 if moves(c) else 2)                            # who only stands is kept 10 times a second
    M_all = M
    if not looped:
        M = M[person.PRE::step]
    F = len(M)
    E4 = np.tile(np.eye(4), (len(Z), 1, 1))
    E4[:, :3] = Z
    M4 = np.tile(np.eye(4), (F, M.shape[1], 1, 1))
    M4[:, :, :3] = M
    MZ = (M4 @ np.linalg.inv(E4))[:, :, :3]                                 # from the stance to every frame

    if moves(c):                                                            # coat and trousers over the whole walk, by the tailor
        Y = mod("clothes").walk(p, np.asarray(M_all, float), v, looped, None if looped else range(person.PRE, len(M_all), step))
        own = {q["no"]: q for q in L if "no" in q}
        assert len(Y) == len(own), f"{len(Y)} pieces from the tailor, {len(own)} here"
        for n_, y in enumerate(Y):
            if y is not None:
                assert y.shape == (F, len(own[n_]["V"]), 3), f"piece {n_}: {y.shape}"
                own[n_]["X"] = np.asarray(y, "f4")
        print(f"   {c['id']}: {sum(y is not None for y in Y)} of {len(Y)} pieces swing", flush=True)

    def carried(q):
        """clothes turn out of the stance they were settled in: no swelling where an arm swings; everything else out of the rest pose"""
        return anim.skin(q["X0"], q["W"], MZ) if q["tag"] == "clothes" else anim.skin(q["V"], q["W"], M)
    f_ = f"/root/worlds/cache/people/cloth/{c['id']}.npz"
    sim = np.load(f_) if not plain and cl and os.path.exists(f_) else None
    for q in L:                                                             # sleeves stay on the arm: the cloth run lets them hang behind it, then the hand stands alone
        if "no" in q and "X" in q and q.get("tint") != "bottom":
            k = q["W"][:, [J[s_ + n_] for s_ in ("Left", "Right") for n_ in ("Arm", "ForeArm", "Hand")]].sum(1)
            k = np.clip((k - .45) / .45, 0, 1)
            k = k * k * (3 - 2 * k)
            m = k > 0
            if m.any():
                q["X"] = np.array(q["X"], "f4")
                q["X"][:, m] = q["X"][:, m] * (1 - k[m])[None, :, None] + carried(dict(q, X0=q["X0"][m], W=q["W"][m])) * k[m][None, :, None]
    for k, q in enumerate(cl):
        X = carried(q)
        if sim is not None and f"c{k}" in sim.files:
            Y = sim[f"c{k}"].astype("f4") * float(sim[f"s{k}"]) + sim[f"o{k}"].astype("f4")
            if Y.shape == X.shape:
                X = Y
            else:
                print(f"{c['id']}: cloth {k} is from an older cut, left out", flush=True)
        if sim is not None and p.get("hat") == "hood up":                    # a hood that is up stays on the head as it was settled, in the cloth run it slips off
            h = np.clip((q["W"][:, J["Head"]] - .05) / .45, 0, 1)
            h = (h * h * (3 - 2 * h))[None, :, None]
            X = X * (1 - h) + carried(q) * h
        if sim is not None and led_:                                         # the sleeves of a jacket go with the arm, as those of a coat: in the cloth run they slid behind the hand
            k_ = q["W"][:, [J[s_ + n_] for s_ in led_ for n_ in ("Arm", "ForeArm", "Hand")]].sum(1)
            k_ = np.clip((k_ - .45) / .45, 0, 1)
            k_ = (k_ * k_ * (3 - 2 * k_) * led)[None, :, None]
            X = X * (1 - k_) + carried(q) * k_
        if sim is not None and q["tag"] == "net":
            X = tuck(q, X)
        q["X"] = person.quilt(X, dict(cloth=q["quilt"], uv=q["uv"], col=q["col"], Q=q["Q"]), p) if q.get("quilt") else X
    clear(L, p["top"] in JACKETS)                                            # hoodie and jacket lie over the waistband, settled ...
    out = []
    for q in L:
        if q.get("show", True) is False:
            continue
        if q.get("on") is not None and "X" in q["on"]:
            o = q["on"]
            b = Bound(o["X0"], o["Q"], q["X0"], body.normals(q["X0"], q["Q"]), limbs(o["W"]), limbs(q["W"]))
            q["X"] = np.stack([b.at(x) for x in o["X"]])
            arm = [J[s_ + n_] for s_ in ("Left", "Right") for n_ in ("Arm", "ForeArm", "Hand")]
            if sim is not None and "open" in p["top"] and str(q.get("name")).startswith(("hood", "sweater", "cord")):      # what shows in the opening of the jacket, collar and hood go with the body; sides, back and sleeves with the jacket. Bound to its net all round, the two halves were torn apart when the jacket swung open (n78, n86: edges of 26 cm)
                h = np.clip((q["W"][:, arm].sum(1) - .5) / .4, 0, 1)
                if str(q.get("name")).startswith(("hoodie", "sweater")):
                    t_ = q["X0"][h == 0]; x_ = q["X0"] - t_.mean(0); nk = q["X0"] - t_[t_[:, 2] > t_[:, 2].max() - .03].mean(0)      # middle of the trunk, middle of the collar
                    side = np.clip((np.degrees(np.abs(np.arctan2(x_[:, 0], x_[:, 1]))) - 50) / 40, 0, 1) * np.clip((np.linalg.norm(nk, axis=1) - .13) / .06, 0, 1)      # the collar goes with neck and hood
                    h = np.maximum(h, side)
                h = (h * h * (3 - 2 * h))[None, :, None]
                q["X"] = q["X"] * h + carried(q) * (1 - h)
            if q["tag"] == "clothes" and (o["W"][:, arm].sum(1) > .8).sum() < 40 < (q["W"][:, arm].sum(1) > .8).sum():     # a hoodie under a vest: the vest has no sleeves to lead those of the hoodie, they hung up to 12 cm beside the arm (n15)
                h = np.clip((q["W"][:, arm].sum(1) - .35) / .45, 0, 1)
                h = (h * h * (3 - 2 * h))[None, :, None]
                q["X"] = q["X"] * (1 - h) + carried(q) * h
                print(f"   {c['id']}: sleeves of {q.get('name')} go with the arm, not with the vest", flush=True)
        elif "X" not in q:
            q["X"] = carried(q)
            nets = [o for o in L if o["tag"] == "clothes" and o.get("tint") == "top" and o.get("no") is not None and "X" in o] if q["tag"] == "clothes" and q.get("tint") == "scarf" and moves(c) else []
            if nets:
                q["X"] = beside(q, max(nets, key=lambda o: len(o["V"])))
        out.append(q)
    if moves(c) and p["top"] in JACKETS:                                     # ... and at every step
        clear(L, True, True)
    out_ = atop(L, c["id"])
    beneath(L, out_)
    if sim is not None and "open" in p["top"]:
        unspiked(L)
    covered(out, p)
    over(T_, L, Z, S)
    for q in T_:
        q["X"] = anim.skin(q["X1"], q["W"], MZ) if "X1" in q else anim.skin(q["V"], q["W"], M)
        q["tag"], q["pid"] = "thing", q.get("pid", person.THING)
        q["th"] = q.get("thick", 0)
        out.append(q)
    sh = [q for q in out if q["pid"] == person.SHOE]
    if sh:
        z = np.concatenate([q["X"][:, :, 2] for q in sh], 1)
        lr = np.concatenate([q["V"][:, 0] for q in sh]) > 0
        z = np.stack([z[:, ~lr].min(1), z[:, lr].min(1)], 1)
        fps_ = 60 // step
        w = z[: 7 * fps_] if not looped else z
        low = w.min(1)
        note = f"soles: lowest {1000 * low.min():.0f} mm, both feet over the ground by at most {1000 * low.max():.0f} mm" + ("" if looped or c["clip"][0] == "go" else f", left {1000 * w[3 * fps_, 0]:.0f} right {1000 * w[3 * fps_, 1]:.0f} mm at 0.0")
        print(f"   {c['id']} {note}" + ("   LOOK" if low.min() < -.012 or low.max() > .02 else ""), flush=True)
    store(c, p, S, M, v, looped, out, bags.hair(strands(p), T_, Z), t0, 60 if looped else 60 // step)


def over(things, L, Z, S):
    """bags and straps lie on the outermost cloth of the settled coat (stance) and go with it; props only knows the bare body"""
    if not any("lie" in q for q in things):
        return
    arm = [J[s + n] for s in ("Left", "Right") for n in ("Arm", "ForeArm", "Hand")]
    P, W = [], []
    for q in L:
        if q["tag"] == "clothes" and q.get("show", True) is not False and q.get("tint") not in ("shoes", "bottom", "hat", "hair") and len(q["V"]) > 60:
            m = (q["W"][:, arm].sum(1) < .6) & (q["W"][:, [J["Head"], J["Neck"]]].sum(1) < .35)
            P.append(q["X0"][m]); W.append(q["W"][m])
    P, W = np.concatenate(P), np.concatenate(W)
    at = lambda n: Z[J[n], :, :3] @ S[J[n]] + Z[J[n], :, 3]
    hip, top = at("Hips"), at("Neck")
    up = (top - hip) / np.linalg.norm(top - hip)
    m = (P - top) @ up < .015                                              # collar and hood stand beside the strap, it does not climb over them
    P, W = P[m], W[m]
    top = hip + (top - hip) * .74
    ax = top - hip
    bodies = []
    for q in things:
        if q.get("lie", ("",))[0] != "body":
            continue
        X = anim.skin(q["V"], q["W"], Z[None])[0]
        e = np.asarray(q["lie"][1], float)
        k = [i for i in range(3) if abs(e[i]) < .5]
        lo, hi = X[:, k].min(0) + .01, X[:, k].max(0) - .01
        m = ((P[:, k] > lo) & (P[:, k] < hi)).all(1) & (P @ e > 0)
        d = np.clip((P[m] @ e).max() + .003 - (X @ e).min() if m.any() else 0.0, -.06, .16)
        q["X1"] = X + e * d
        bodies.append((X.mean(0), e * d))
    for q in things:
        if q.get("lie", ("",))[0] != "strap":
            continue
        n = q["lie"][1]
        X = anim.skin(q["V"], q["W"], Z[None])[0]
        m = len(X) // n
        R, rest = X[:m * n].reshape(m, n, 3), X[m * n:]
        c = R.mean(1)
        a = hip + ax * np.clip((c - hip) @ ax / (ax @ ax), 0, 1)[:, None]
        o = c - a
        far = np.linalg.norm(o, axis=1)
        o /= far[:, None]
        wid = max(.022, np.linalg.norm(R - c[:, None], axis=2).max() + .004)
        t, w1 = np.full(m, np.nan), q["W"][:m * n].reshape(m, n, -1)[:, 0].copy()
        for i in range(m):
            h = (P - a[i]) @ o[i]
            side_ = np.linalg.norm(P - a[i] - h[:, None] * o[i], axis=1)
            j = np.flatnonzero((side_ < wid) & (h > .04) & (h < far[i] + .14))
            if len(j):
                t[i] = h[j].max()
                near = j[h[j] > t[i] - .012]
                w1[i] = W[near].mean(0)
        ok = np.flatnonzero(~np.isnan(t))
        if len(ok) < 3:
            continue
        inner = np.linalg.norm(R - a[:, None], axis=2).min(1) - far                  # the under side of the strap is nearer than its middle
        d = np.interp(np.arange(m), ok, (t - far - inner)[ok] + .002)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        d = (d[None] + .45 * np.abs(run[:, None] - run[None])).min(1)          # a strap under load has no narrow peaks
        need = d.copy()
        for _ in range(3):
            e_ = np.pad(d, 1, mode="edge")
            d = np.maximum((e_[:-2] + 2 * e_[1:-1] + e_[2:]) / 4, need)
        w_ = np.pad(w1, ((2, 2), (0, 0)), mode="edge")
        w1 = sum(w_[k:k + m] for k in range(5)) / 5
        D = o * d[:, None]
        for x, sh in bodies:                                               # its ends hang on the bag, wherever that went
            k = np.clip((np.linalg.norm(c - x, axis=1) - .10) / .10, 0, 1)
            if (k < 1).any() and np.abs(sh[0]) > 0:
                D = D * k[:, None] + sh * (1 - k)[:, None]
        q["X1"] = np.concatenate([(R + D[:, None]).reshape(-1, 3)] + ([rest + D[[0, -1]]] if len(rest) == 2 else [rest] if len(rest) else []))
        w1 = np.repeat(w1, n, 0)
        q["W"] = np.concatenate([w1] + ([w1[[0, -1]]] if len(rest) == 2 else [q["W"][m * n:]] if len(rest) else []))


def strands(p):
    hair = mod("hair2")
    r = {}
    if hair is None:
        return r
    for l in (0, 1):
        try:
            h = hair.grow(p, p.get("hat"), level=l)
        except Exception as e:
            print("no strands:", type(e).__name__, e, flush=True)
            return {}
        if h is None or not len(h["P"]):
            continue
        for k in ("P", "r", "col", "W"):
            r[f"h{l}{k}"] = np.asarray(h[k], "f4")
    return r


def save(id, p, M, parts, v=0.0, looped=False, fps=20, hair=None):
    """for whoever builds a person completely alone (the special ones): parts = pieces with X (frames, points, 3) in metres, feet on z = 0, looks to +Y, besides Q, V (rest place), col, mat, pid; M = (frames, 26, 3, 4).
    writes cache/crowd2/A/<id>.npz, people/person.load finds it there"""
    keep, person.DIR = person.DIR, "/root/worlds/cache/crowd2/A"
    try:
        store(dict(id=id), p, body.skeleton(p), M, v, looped, parts, strands(p) if hair is None else hair, time.time(), fps)
    finally:
        person.DIR = keep


def store(c, p, S, M, v, looped, parts, hair, t0, fps=60):
    qs, ms, cs, us, Xs, ps, rs, at = [], [], [], [], [], [], [], 0
    names = sorted({q["mat"] for q in parts})
    for q in parts:
        X, V, Q, cc = q["X"], q["V"], np.asarray(q["Q"], int), np.asarray(q["col"], float)
        uv = q["uv"] if q.get("uv") is not None else np.zeros((len(V), 2))
        if q.get("th"):
            q2, ids = person.rim(V, Q, q["th"])
            if len(ids):
                N = np.stack([body.normals(X[f], Q)[ids] for f in range(len(X))])
                X = np.concatenate([X, X[:, ids] - N * q["th"]], 1)
                Q = np.concatenate([Q, q2])
                cc, uv, V = np.concatenate([cc, cc[ids]]), np.concatenate([uv, uv[ids]]), np.concatenate([V, V[ids]])
        qs.append(Q + at); ms.append(np.full(len(Q), names.index(q["mat"]))); cs.append(cc); us.append(uv[:, :2]); Xs.append(X.astype("f4")); rs.append(V); ps.append(np.full(len(V), q["pid"]))
        at += len(V)
    X, rest, ps = np.concatenate(Xs, 1), np.concatenate(rs), np.concatenate(ps).astype("i4")
    F = len(X)
    lo, hi = X.min((0, 1)), X.max((0, 1))
    sc = (hi - lo).max() / 65000
    QQ, MM = np.concatenate(qs), np.concatenate(ms)
    vm = np.zeros(len(rest), "i4")
    for a in range(4):
        vm[QQ[:, a]] = MM
    lods = {}
    for n_, (fine, wide) in ((1, (.010, .021)), (2, (.028, .052))):
        cell = np.where(np.isin(ps, (person.SKIN, person.HAIR, person.ON, FIX)), fine, wide)
        cell = np.where(ps == person.THING, fine * 1.4, cell)
        cell = np.where((ps == person.THING) & np.isin(vm, [k for k, x in enumerate(names) if x == "plastic"]), .0035, cell)      # shaft and handle of an umbrella stay whole at every distance
        if n_ == 1:                                                   # skin and eyes keep their shape, lashes would melt into one black hole
            cell = np.where(np.isin(vm, [k for k, x in enumerate(names) if x in ("heads_skin", "heads_eye")]), .004, cell)
        nl = ~np.isin(MM, [k for k, x in enumerate(names) if x == "heads_lash"])
        i_, q_, m_ = person.coarse(rest, QQ[nl], ps, vm, cell)
        lods[f"i{n_}"], lods[f"q{n_}"], lods[f"m{n_}"] = person.whole(i_, q_, MM[nl][m_].astype("i2"), QQ, MM, person.handles(rest, QQ, MM, names, ps))
    DIR = person.DIR
    os.makedirs(DIR, exist_ok=True)
    xf = f"{c['id']}.{os.getpid()}.npy"
    np.save(f"{DIR}/{xf}", np.round((X - lo) / sc - 32500).astype("i2"))
    np.savez(f"{DIR}/{c['id']}.tmp.npz", pid=ps.astype("i1"), **lods, **hair, q=QQ.astype("i4"), mat=MM.astype("i2"), names=np.array(names), col=np.concatenate(cs).astype("f4"), uv=np.concatenate(us).astype("f4"),
             rest=rest.astype("f4"), Mh=M[:, HB].astype("f4"), lo=lo, sc=sc, xf=xf, frames=F, v=v, loop=looped, take0=person.T0, H=p["H"], fps=fps, new=True,
             way=(np.zeros((F, 2)) if looped else (M[:, 0, :2, :3] @ S[0] + M[:, 0, :2, 3])).astype("f4"))
    os.replace(f"{DIR}/{c['id']}.tmp.npz", f"{DIR}/{c['id']}.npz")
    person.clean(c["id"], xf)
    print(f"{c['id']}: new, {X.shape[1]} points ({len(lods['i1'])}, {len(lods['i2'])}), {F} frames, {v:.2f} m/s, {time.time() - t0:.1f} s", flush=True)


def problem(c, p, B, M, v, looped, cl, Z):
    """net, bones, pins and how far each point stays from the body, for people/drape.py"""
    H = p["H"]
    b, p0, d, Ln, u, vv, r, g = B.arrays()
    out = dict(M=M.astype("f4"), v=v, looped=looped, bone=b, p0=p0, p1=p0 + d * Ln[:, None], u=u, w=vv, r=r, g=g, n=len(cl), H=H, press=np.zeros((0, 7), "f4"), kinds=np.array([q["pid"] for q in cl]), new=True)
    BZ = body.Prims([(r_[0], Z[r_[0], :, :3] @ r_[1] + Z[r_[0], :, 3], Z[r_[0], :, :3] @ r_[2] + Z[r_[0], :, 3], Z[r_[0], :, :3] @ r_[3], *r_[4:]) for r_ in B.rows])
    for k, q in enumerate(cl):
        V = q["V"]
        n = len(V)
        gap = np.concatenate([body.dist(BZ, q["X0"][a:a + 4000]).min(1) for a in range(0, n, 4000)])
        out[f"X{k}"] = q["X0"].astype("f4")
        lim = np.asarray(q["limb"], int) if q.get("limb") is not None else limbs(q["W"])
        free = np.broadcast_to(np.asarray(q.get("free", 1.0), float), (n,))
        out[f"V{k}"], out[f"Q{k}"], out[f"W{k}"] = V.astype("f4"), q["Q"].astype("i4"), q["W"].astype("f4")
        out[f"pin{k}"], out[f"g{k}"], out[f"off{k}"] = (1 - free).astype("f4"), lim.astype("i4"), np.clip(gap, .0015, .025).astype("f4")
        out[f"o{k}"] = np.array([q.get("stiff", .5), 0.0, 0.0, 0.0])
        print(f"   cloth {k}: {n} points, edge {np.linalg.norm(V[q['Q'][:, 0]] - V[q['Q'][:, 1]], axis=1).mean() * 1000:.0f} mm, {100 * (free < .5).mean():.0f} % fixed, distance to the body {np.percentile(gap, (2, 50, 98)).round(3)}", flush=True)
    os.makedirs("/root/worlds/cache/people/cloth_in", exist_ok=True)
    np.savez(f"/root/worlds/cache/people/cloth_in/{c['id']}.npz", **out)
