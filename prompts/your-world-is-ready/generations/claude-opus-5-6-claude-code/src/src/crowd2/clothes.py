"""Everything somebody wears, in one list.   dress(p) -> pieces of INTERFACE.md.   Finished people lie in cache/crowd2/clothes/<name>.npz and are only read.
    ./W -p -m 2 -t 6 src/crowd2/clothes.py n01 [n02 ...]      cuts, sews and settles again
Fourth number of col = distance to the next seam or edge, 0..1 = 0..40 mm (the materials draw the seam from it)."""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, "/root/worlds/src")
import numpy as np

DIR = "/root/worlds/cache/crowd2/clothes"
COL = {  # colours of single people: top, under, bottom, scarf, buttons
    "n01": dict(top=(.026, .028, .036), under=(.085, .030, .028), bottom=(.034, .034, .040), scarf=(.30, .27, .225), button=(.028, .018, .012)),
    "n02": dict(top=(.20, .05, .03), under=(.35, .33, .30), bottom=(.055, .085, .150), scarf=(.3, .3, .3), button=(.05, .05, .05)),
}
SOLID = dict(button="clothes_horn", hole="clothes_thread", lining="clothes_thread")


def piece(q, col, mat, tint, edge=False, **k):
    n = len(q["X"])
    a = np.asarray(q["seam"], float)
    if edge and "free" in q:                                                # hems are stitched too
        a = np.minimum(a, q["free"])
    a = np.clip(a / .04, 0, 1)
    c = np.broadcast_to(np.asarray(col, float), (n, 3))
    Q = np.asarray(q["Q"], int)
    if Q.shape[1] == 3:
        Q = np.concatenate([Q, Q[:, 2:]], 1)
    return dict(V=np.asarray(q["V"], "f4"), Q=Q.astype("i4"), W=np.asarray(q["W"], "f4"), uv=np.asarray(q["uv"], "f4"), col=np.concatenate([c, a[:, None]], 1).astype("f4"), mat=mat, tint=tint, **k)


def rest(q, M):
    """the place in the rest pose from the place as the person stands"""
    from crowd2 import form
    if "V" not in q or q.get("V") is q.get("X") or np.shares_memory(np.asarray(q["V"]), np.asarray(q["X"])) or np.allclose(q["V"][:50], q["X"][:50]):
        q = dict(q, V=form.unpose(M, q["X"], q["W"]))
    return q


def name(p):
    from crowd2 import cast2
    for i, q in cast2.CAST.items():
        if q is p or q.get("seed") == p.get("seed"):
            return i
    return "x" + hashlib.md5(json.dumps({k: str(v) for k, v in p.items()}, sort_keys=True).encode()).hexdigest()[:8]


def step(i, name, f):
    """a settled garment is kept in cache/crowd2/steps, KEEP=legs,sweater,scarf,coat in the surroundings takes it from there (only for work on details)"""
    import pickle
    os.makedirs(DIR + "/../steps", exist_ok=True)
    t = f"{DIR}/../steps/{i}_{name}.pkl"
    if name in os.environ.get("KEEP", "").split(",") and os.path.exists(t):
        return pickle.load(open(t, "rb"))
    r = f()
    pickle.dump(r, open(t, "wb"))
    return r


CLOTH = ("wool", "herringbone", "camel")                                  # p["cloth"]: which one the coat is made of; without the key: greys and browns of every third person are herringbone


def colours(p, i):
    c = dict(COL.get(i, COL["n01"]))
    c.update({k: v for k, v in (p.get("cols") or {}).items() if v is not None})
    t = np.asarray(c["top"], float)
    if p.get("cols") and i not in COL:                                      # buttons go with the coat
        c["button"] = tuple(np.clip(t.mean() * np.array([.9, .62, .45]) + np.array([.012, .008, .006]), .008, .16))
    grey = t.max() - t.min() < .055 and .02 < t.mean() < .20
    c["cloth"] = p.get("cloth") or ("herringbone" if grey and p.get("seed", 1) % 3 == 0 else "camel" if t[0] > .2 and t[2] < .5 * t[0] else "wool")
    return c


def build(p, i, h=1.0):
    """all my own parts for one person, from the inside to the outside"""
    from crowd2 import coat, form, knit, legs
    c = colours(p, i)
    form.recorded(p)
    out, M = [], form.stand(p)
    lay, hang = [], None
    t0 = time.time()
    if p.get("bottom") in legs.KIND:
        S, R, fig, info = step(i, "legs", lambda: legs.make(p, p["bottom"], h=.0135 * h))
        jeans = "jeans" in p["bottom"]
        bm = "clothes_denim" if jeans else "clothes_tights" if p["bottom"] in ("leggings", "skirt tights") else "clothes_suiting"
        belt = legs.waistbelt(S, R) if str(p.get("under")).startswith("shirt") and not jeans else None
        for q in legs.finish(S, R, info):
            out.append(piece(rest(q, M), c["bottom"], bm, "bottom", edge=jeans, net="legs"))
        lay.append(dict(V=R["V"], T=S["tri"], W=R["W"], gap=.003))
    top, und = p.get("top") or "", p.get("under") or ""
    mine = top in coat.STYLE
    if und in ("sweater", "shirt", "shirt tie") and (mine or p.get("sweater_shown")):
        if und == "sweater":
            P, S, R, fig = step(i, "sweater", lambda: knit.make_sweater(p, under=lay, h=.0145 * h))
        else:
            P, S, R, fig = step(i, "shirt", lambda: knit.make_shirt(p, under=lay, tie="tie" in und, h=.0145 * h))
        K = dict(knit=("clothes_knit", c["under"]), shirt=("clothes_shirt", c.get("shirt", (.62, .63, .66))), shirtbutton=("clothes_horn", (.5, .5, .48)), tie=("clothes_tie", c.get("tie", (.055, .010, .016))))
        if und != "sweater" and belt:                                        # tucked into the trousers, belt over the edge
            for q in belt[0]:
                out.append(piece(rest(q, M), (.018, .011, .007) if q["kind"] == "belt" else (.55, .52, .46), "clothes_horn" if q["kind"] == "belt" else "clothes_metal", None))
            q = P[0]
            q = cut_away(q, belt[1](q["X"]) > -.010)
            P[0] = dict(q, X=belt[2](q["X"]))
            P[0]["V"] = form.unpose(M, P[0]["X"], q["W"])
        for q in P:
            q = rest(q, M)
            if len(q["X"]) > 300:                                           # the back is under the coat
                q = cut_away(q, q["X"][:, 1] - form.pose(M, np.array([[0, 0, 1.3 * p["H"] / 1.8]]), np.eye(23)[[3]])[0, 1] > -.03)
            m, col = K[q["kind"]]
            out.append(piece(q, col, m, None))
        lay = [dict(V=R["V"], T=S["tri"], W=R["W"], gap=.004)] + lay
        if p.get("scarf") == "hanging":
            q, S2, R2, topn = step(i, "scarf", lambda: knit.scarf(p, fig, [dict(X=R["X"], T=S["tri"], W=R["W"])], seed=p.get("seed", 4)))
            hang = (len(out), q)
            for x in q:
                out.append(piece(rest(x, M), c["scarf"], "clothes_scarf", None))
            lay = [dict(topn, gap=.004, loose=True, after=0. if p.get("seed") == 101 else 1.30)] + lay          # the coat falls first, then the scarf comes in between
    if mine:
        kept = f"{DIR}/../steps/{i}_coatcloth.pkl"
        if "coat" not in os.environ.get("KEEP", "") and os.path.exists(kept):
            os.remove(kept)
        P, S, R, fig = coat.make(p, h=(.0150 if top != "suit jacket" else .0135) * h, under=lay, kept=kept)
        mat = "clothes_suiting" if top == "suit jacket" else "clothes_herringbone" if c["cloth"] == "herringbone" else "clothes_wool"
        for q in P:
            k = q["kind"]
            if k == "wrist":
                q = rest(dict(q, V=q["X"]), M)
                out.append(dict(V=q["V"].astype("f4"), Q=q["Q"].astype("i4"), W=q["W"].astype("f4"), uv=q["uv"].astype("f4"), col=np.asarray(q["col"], "f4"), mat=q["mat"], tint="skin"))
                continue
            col = c["button"] if k == "button" else np.array(c["top"]) * .22 + .003 if k == "lining" else np.array(c["top"]) * .5 if k == "hole" else c["top"]
            out.append(piece(rest(q, M), col, SOLID.get(k, mat), None if k in ("button", "lining") else "top", net="coat", **({"hangs": "body"} if q.get("tag") == "belt" else {})))
        if hang and p.get("seed") != 101:                                    # nothing of the scarf comes through collar, shoulders and fronts
            for k, x in enumerate(under_coat(p, hang[1], P, S, R, M)):
                out[hang[0] + k] = piece(rest(x, M), c["scarf"], "clothes_scarf", None)
        if p.get("scarf") in ("twice", "blanket"):
            full, plain = [knit.surface(P)], [knit.surface([q for q in P if q.get("tag") not in ("border", "stand", "belt")])]
            low = [full, plain]
            if "open" in top or top == "suit jacket":                        # it falls into the opening, onto what is worn there
                w_ = dict(X=form.pose(M, lay[0]["V"], lay[0]["W"]), T=lay[0]["T"], W=lay[0]["W"])
                low = [plain + [w_], full + [w_], plain]
            out += over(p, i, c, low, M, fig)
    print(f"{i}: {top}, {und}, {p.get('bottom')}, {p.get('scarf')}, {c['cloth']}: {len(out)} pieces, {sum(len(q['V']) for q in out)} points, {time.time() - t0:.0f} s", flush=True)
    return out


def under_coat(p, L, P, S, R, M):
    """presses the scarf in where it lies outside the coat or comes through the collar at the nape. L = pieces of the scarf, P = pieces of the coat, S, R = its net"""
    from scipy.spatial import cKDTree
    from crowd2 import form, sew
    from people import body as B0
    n = np.r_[0, np.cumsum([len(q["X"]) for q in L])]
    X = np.concatenate([np.asarray(q["X"], float) for q in L])
    X0 = X.copy()
    XC, NC = R["X"], sew.normals(R["X"], S["tri"])
    e = np.concatenate([S["edge"][(a + b, c)] for a, b, c in (("F", "R", "edge"), ("F", "L", "edge"), ("F", "R", "roll"), ("F", "L", "roll")) if (a + b, c) in S["edge"]])
    free = np.zeros(len(XC), bool); free[e] = True                           # the open edges in front: beside them the scarf is seen
    tr = cKDTree(XC)
    st = next((q for q in P if q.get("tag") == "stand"), None)
    J = form.J
    sk = B0.skeleton(p)
    A = M[J["Neck"], :, :3] @ sk[J["Neck"]] + M[J["Neck"], :, 3]
    Rz = M[J["Spine1"], :, :3]
    loc = lambda x: (x - A) @ Rz
    for it in range(5):
        d = np.zeros_like(X)
        dd, i = tr.query(X, k=3)
        nm = NC[i].mean(1); nm /= np.linalg.norm(nm, axis=1)[:, None] + 1e-9
        z = np.einsum("nkc,nkc->nk", X[:, None] - XC[i], NC[i]).mean(1)
        m = (dd[:, 0] < .035) & (z > -.004) & (z < .03) & ~free[i].any(1)
        d[m] = -nm[m] * (z[m] + .005)[:, None]
        if st is not None:                                                   # the collar stands behind the neck
            k = len(st["X"]) // 3
            f, c = loc(st["X"][:k]), loc(st["X"][2 * k:])
            q = loc(X)
            pf, pq = np.arctan2(f[:, 0], -f[:, 1]), np.arctan2(q[:, 0], -q[:, 1])   # 0 = behind
            o = np.argsort(pf)
            g = lambda v: np.interp(pq, pf[o], v[o])
            rf, zf, rc, zc = g(np.hypot(f[:, 0], f[:, 1])), g(f[:, 2]), g(np.hypot(c[:, 0], c[:, 1])), g(c[:, 2])
            r = np.hypot(q[:, 0], q[:, 1])
            lim = rc + (rf - rc) * np.clip((q[:, 2] - zc) / np.maximum(zf - zc, .004), 0, 1) - .008
            b = (np.abs(pq) < 1.9) & (q[:, 2] > zc - .004) & (q[:, 2] < zf + .007) & (r > lim) & (r < lim + .05)
            u = np.stack([q[:, 0], q[:, 1], 0 * r], 1) / np.maximum(r, 1e-6)[:, None]
            d[b] = -(u[b] * (r - lim)[b][:, None]) @ Rz.T
        if it < 4:                                                           # softly, the neighbours go along
            _, j = cKDTree(X).query(X, k=10)
            s_ = d[j].mean(1)
            d = np.where(np.linalg.norm(s_, axis=1)[:, None] > np.linalg.norm(d, axis=1)[:, None], s_, d)
        X = X + d
    print(f"   scarf under the coat: {int((np.linalg.norm(X - X0, axis=1) > .001).sum())} of {len(X)} points pressed in, at most {np.linalg.norm(X - X0, axis=1).max() * 1000:.0f} mm", flush=True)
    r = []
    for a, b, q in zip(n[:-1], n[1:], L):
        q = dict(q, X=X[a:b]); q.pop("V", None)
        r.append(q)
    return r


def over(p, i, c, low, M, fig=None):
    """scarf that is worn over coat or jacket"""
    from crowd2 import knit, sew
    if fig is None:
        fig = sew.Figure(p); fig.at(1.0)
    grounds = low if isinstance(low[0], list) else [low]

    def f():
        for calm in (0., 12., 40.):                                          # many layers on each other: if it tangles, once more on another ground, then more calmly
            for k, g in enumerate(grounds):
                r = knit.scarf(p, fig, g, kind=p["scarf"], seed=p.get("seed", 4), calm=calm)
                if not r[3]["tangled"]:
                    return r
                print(f"   {i}: scarf tangled (ground {k}, calm {calm:.0f}), once more", flush=True)
        return r
    q, S2, R2, _ = step(i, "scarfover", f)
    return [piece(rest(x, M), c["scarf"], "clothes_scarf", None) for x in q]


def cut_away(q, keep):
    Q = np.asarray(q["Q"])
    Q = Q[keep[Q].any(1)]
    us = np.unique(Q)
    m = np.zeros(len(keep), int)
    m[us] = np.arange(len(us))
    n = len(keep)
    return {k: (m[Q] if k == "Q" else v[us] if isinstance(v, np.ndarray) and len(v) == n else v) for k, v in q.items()}


VER = 9                                                                 # one higher = everybody is sewn again


def sig(p):
    """what somebody wears and how they stand: if this changes, dress() sews again by itself"""
    t = {k: str(p.get(k)) for k in ("H", "sex", "w", "age", "top", "under", "bottom", "scarf", "cols", "cloth", "coat", "shoes", "hands")}
    f = f"/root/worlds/cache/crowd2/stance_{p.get('seed')}.npy"
    s = hashlib.md5(open(f, "rb").read()).hexdigest() if os.path.exists(f) else ""
    if p.get("scarf") == "hanging" and p.get("seed") != 101 and p.get("top") not in (None, "down jacket"):
        s += "narrow scarf"
    from crowd2 import coat
    if p.get("top") in coat.STYLE and p.get("seed") != 101:                  # 23:55: what was sewn anew (coats without scarf that hang open stay)
        s += "fronts in order" if coat.STYLE[p["top"]].get("closed") else ""
        s += "scarf pressed in" if p.get("scarf") == "hanging" else "scarf over it" if p.get("scarf") else ""
        s += "n28" if p.get("seed") == 128 else ""
        s += "back closed, ironed" if p.get("seed") == 116 else ""
        s += "front not pulled 3" if p.get("seed") in coat.FREE else ""
        s += "wrist in the pocket" if "pocket" in (p.get("hands") or ()) else ""
    return hashlib.md5((json.dumps(t, sort_keys=True) + s + str(VER)).encode()).hexdigest()


def fresh(i, p):
    f = f"{DIR}/{i}.npz"
    if not os.path.exists(f):
        return False
    with np.load(f) as d:
        return "sig" in d.files and str(d["sig"]) == sig(p)


def save(i, L, p=None):
    os.makedirs(DIR, exist_ok=True)
    d = {"n": len(L)}
    if p is not None:
        d["sig"] = sig(p)
    for k, q in enumerate(L):
        for a, v in q.items():
            if v is not None:
                d[f"{k}/{a}"] = v
    t = f"{DIR}/{i}.{os.getpid()}.npz"
    np.savez(t, **d)
    os.replace(t, f"{DIR}/{i}.npz")


def load(i):
    with np.load(f"{DIR}/{i}.npz") as d:
        out = []
        for k in range(int(d["n"])):
            q = {a.split("/", 1)[1]: d[a] for a in d.files if a.startswith(f"{k}/")}
            q = {a: (str(v) if v.dtype.kind == "U" else v.item() if v.ndim == 0 else v) for a, v in q.items()}
            q.setdefault("tint", None)
            out.append(q)
    return out


def dress(p, new=False, only=False):
    """coat, trousers ... from here, jacket (wallc), shoes and hat (city). A part that does not exist yet is left out and named in the log."""
    i = name(p)
    if new or not fresh(i, p):
        save(i, build(p, i), p)
    L = load(i)
    if "pocket" in (p.get("hands") or ()) and p.get("seed") != 101:
        try:
            own = np.mean([np.asarray(q["col"], float)[:, :3].mean(0) for q in L if q.get("net") == "coat" and len(q["V"]) > 3000], 0)
            L = [slim_wrist(p, q, own) if q.get("tint") == "skin" and str(q["mat"]).startswith("hands") else q for q in L]
        except Exception as e:
            print(f"dress {i}: wrist stays as it is ({type(e).__name__} {e})", flush=True)
        from crowd2 import gait
        if not os.path.exists(f"/root/worlds/cache/crowd2/walk/{i}.npz"):    # who walks gets this in walk()
            try:
                L = gait.stood(p, i, L)
            except Exception as e:
                print(f"dress {i}: coat stays as it was sewn ({type(e).__name__} {e})", flush=True)
    if only:
        return L
    import importlib
    for m, f, want in (("jackets", "make", p.get("top") not in ("overcoat open", None)), ("shoes", "pair", p.get("shoes")), ("hats", "piece", p.get("hat"))):
        if not want:
            continue
        try:
            r = getattr(importlib.import_module("crowd2." + m), f)(p)
        except (ModuleNotFoundError, AttributeError) as e:
            print(f"dress {i}: {m}.{f} is not there yet ({e})", flush=True)
            continue
        r = [r] if isinstance(r, dict) else list(r)
        if m == "shoes":
            try:
                r = [in_leg(p, q, L, r) for q in r]
            except Exception as e:
                print(f"dress {i}: shafts not cut ({type(e).__name__} {e})", flush=True)
        if m == "jackets" and p.get("seed") in BELL:
            try:
                r = drawn_in(p, i, r, L)
            except Exception as e:
                print(f"dress {i}: back of the jacket stays as it was ({type(e).__name__} {e})", flush=True)
        n = len(L)
        for q in r:
            if q.get("on") is not None:
                q = dict(q, on=q["on"] + n)
            L.append(q)
        if m == "jackets" and p.get("scarf"):
            L += outside(p, i, r)
    return L


BELL = (145,)                                                              # n45: the back of the jacket stood off like a bell


def drawn_in(p, i, r, L, free=.042, more=.018):
    """a jacket whose back stands off the body: what is farther off than a loose jacket hangs is drawn back to the body, evenly over the net. Shell, hem, pockets and buttons go along"""
    from crowd2 import form, sew
    from people import body as B0
    from people.mocap import J
    from scipy.sparse import coo_matrix
    from scipy.spatial import cKDTree
    M = form.stand(p)
    geo = sew.Figure(p).at(1.0)
    net = next(q for q in r if q.get("name") == "net")
    V, W = np.asarray(net["V"], float), np.asarray(net["W"], float)[:, :23]
    X = form.pose(M, V, W); n = len(X)
    T = np.asarray(net["Q"], np.int64)
    E = np.concatenate([T[:, [a, (a + 1) % T.shape[1]]] for a in range(T.shape[1])]); E = np.unique(np.sort(E[E[:, 0] != E[:, 1]], 1), axis=0)
    C = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
    C = C.multiply(1 / np.maximum(np.asarray(C.sum(1)), 1)).tocsr()
    ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    neck = (M[J["Neck"], :, :3] @ B0.skeleton(p)[J["Neck"]] + M[J["Neck"], :, 3])[2]
    arms = W[:, [J[a + b_] for a in ("Left", "Right") for b_ in ("Arm", "ForeArm", "Hand")]].sum(1)
    w = ss(neck - X[:, 2], .10, .30) * (1 - ss(arms, .15, .45))
    Y, D, N, K = X.copy(), np.zeros(n), np.zeros((n, 3)), np.zeros(n, np.int64)
    sew.skin(Y, *geo, 9., D, N, K); was = D.copy()
    for _ in range(7):
        N[:, 2] = 0; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        far = np.maximum(D - free, 0)
        G = -N * ((far - more * (1 - np.exp(-far / more))) * w)[:, None]
        for _ in range(25):
            G = .4 * G + .6 * (C @ G)
        Y = Y + G
        sew.skin(Y, *geo, 9., D, N, K)
    d = Y - X
    for _ in range(12):                                                     # and no step where it begins
        d = .5 * d + .5 * (C @ d)
    U, NU = [], []                                                          # trousers and hoodie stay inside, where the cloth was drawn in
    a_ = np.linalg.norm(d, axis=1); w_in = w * ss(a_, .004, .018)
    for q in [q for q in L if q.get("tint") == "bottom" or str(q["mat"]) in ("clothes_denim", "clothes_suiting")] + [q for q in r if q.get("name") == "hoodie"]:
        if len(q["V"]) > 1000:
            Q = np.asarray(q["Q"], np.int64)
            x = form.pose(M, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23])
            U.append(x); NU.append(sew.normals(x, np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]]) if Q.shape[1] == 4 else Q))
    U, NU = np.concatenate(U), np.concatenate(NU); tu = cKDTree(U)
    for k_ in range(10):
        Y = X + d
        h, j = tu.query(Y, k=6)
        o = NU[j].mean(1); o[:, 2] *= .2; o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9
        z = np.einsum("nkc,nc->nk", Y[:, None] - U[j], o).min(1)
        e = o * (np.where((h[:, 0] < .06) & (z > -.06), np.clip(.010 - z, 0, .02), 0) * w_in)[:, None]
        if np.abs(e).max() < 1e-3:
            break
        for _ in range(3):
            e = np.where(np.linalg.norm(e, axis=1)[:, None] > 1e-5, .7 * e + .3 * (C @ e), .5 * (C @ e))
        d = d + e
    print(f"dress {i}: {int((z < .002)[w_in > .5].sum())} points of the jacket still under trousers or hoodie", flush=True)
    sew.skin(X + d, *geo, 9., D, N, K)
    m = w > .5
    print(f"dress {i}: back of the jacket at most {was[m].max() * 100:.0f} cm off the body before, {D[m].max() * 100:.0f} cm now, nearest {D[m].min() * 1000:.0f} mm (was {was[m].min() * 1000:.0f})", flush=True)
    tr = cKDTree(X)
    out = []
    for q in r:
        nm = str(q.get("name"))
        if nm.startswith("hood") or nm == "cords" or q.get("W") is None:
            out.append(q); continue
        w_ = np.asarray(q["W"], float)[:, :23]
        x = form.pose(M, np.asarray(q["V"], float), w_)
        h, j = tr.query(x, k=4)
        g = 1 / (h + 1e-3); g /= g.sum(1, keepdims=True)
        out.append(dict(q, V=form.unpose(M, x + (d[j] * g[..., None]).sum(1), w_).astype(np.asarray(q["V"]).dtype)))
    return out


def slim_wrist(p, q, own):
    """the piece of wrist that goes on inside the pocket: thinner and closer to the body towards its end, so that it does not come through the front in a step,
    and in the colour of the coat (own): where the recording leads the hand through the cloth, nothing of the skin is seen"""
    from crowd2 import form
    from people import body as B0
    from people.mocap import J
    M, sk = np.asarray(form.stand(p), float), B0.skeleton(p)
    W = np.asarray(q["W"], float)[:, :23]
    at = lambda b: M[J[b], :3, :3] @ sk[J[b]] + M[J[b], :3, 3]
    n = max(("Left", "Right"), key=lambda n: W[:, [J[n + "Hand"], J[n + "ForeArm"]]].sum())
    a, e, hip = at(n + "Hand"), at(n + "ForeArm"), at("Hips")
    d0 = sk[J[n + "Hand"]] - sk[J[n + "ForeArm"]]
    d = M[J[n + "Hand"], :3, :3] @ (d0 / np.linalg.norm(d0))
    X = form.pose(M, np.asarray(q["V"], float), W)
    u = (X - a) @ d
    o = a - hip; o[2] = 0; o -= (o @ d) * d; o /= np.linalg.norm(o) + 1e-9
    keep = u < u.max() - .015                                               # and ends 17 mm behind the mouth
    k = np.clip((u - u.max() + .036) / .020, 0, 1); k = (k * k * (3 - 2 * k))[:, None]
    m = (u > u.max() - .038) & keep
    c = a + d * u[:, None]
    c += ((X[m] - c[m]).max(0) + (X[m] - c[m]).min(0)) / 2                  # the middle of the hand there
    X = c + (X - c) * (1 - .55 * k) - o * (.014 * k)
    col = np.array(q["col"], "f4")
    t = np.clip((u - u.max() + .043) / .004, 0, 1)[:, None]                  # from the mouth of the pocket on
    col[:, :3] = col[:, :3] * (1 - t) + own * .8 * t
    q, Q = dict(q, V=form.unpose(M, X, W).astype("f4"), col=col), np.asarray(q["Q"])
    q["Q"] = Q[keep[Q].all(1)]
    return cut_away(q, keep)


def in_leg(p, q, L, pair):
    """the shaft of a boot under trousers: narrower from the hem upwards and cut off 9 cm above it. It is never seen there, but would come through in a step"""
    legs = [x for x in L if x.get("net") == "legs" and len(x["V"]) > 500]
    if not legs or p.get("bottom") in ("leggings", "skirt tights") or "rubber" in str(p.get("shoes")):
        return q
    T = np.concatenate([np.asarray(x["V"], float) for x in legs])
    V, k = np.array(q["V"], float), np.ones(len(q["V"]), bool)
    for sg in (-1, 1):
        t, m = T[T[:, 0] * sg > 0], np.flatnonzero(V[:, 0] * sg > 0)
        if not len(t) or not len(m):
            continue
        low = t[t[:, 2] < t[:, 2].min() + .06]
        hem = np.percentile(low[:, 2], 40)
        k[m] = V[m, 2] < hem + .090
        up = m[V[m, 2] > hem - .005]
        ring = t[(t[:, 2] > hem + .01) & (t[:, 2] < hem + .09)]
        if len(up) and len(ring) > 20:                                      # towards the middle of the trouser leg
            c = (ring[:, :2].min(0) + ring[:, :2].max(0)) / 2
            B = np.concatenate([np.asarray(x["V"], float) for x in pair])   # the middle of the whole boot, not of a lace
            B = B[(B[:, 0] * sg > 0) & (B[:, 2] > hem - .01) & (B[:, 2] < hem + .05)]
            own = (B[:, :2].min(0) + B[:, :2].max(0)) / 2 if len(B) > 8 else V[up, :2].mean(0)
            c = c * .3 + own * .7
            w = np.clip((V[up, 2] - hem + .005) / .05, 0, 1)
            V[up, :2] = c + (V[up, :2] - c) * (1 - .34 * w * w * (3 - 2 * w))[:, None]
    q = dict(q, V=V.astype(np.asarray(q["V"]).dtype))
    if k.all() or k[np.asarray(q["Q"])].any(1).sum() < 12:                  # nothing to cut, or a small part (hook, buckle) that would vanish
        return q
    return cut_away(q, k)


def walk(p, M, v=0., looped=True, frames=None):
    """for people who walk: M = the recording (pictures, bones, 3, 4) at 60 a second, frames = which pictures are wanted (None = all).
    One entry for every piece of dress(p), in the same order: array (pictures, points, 3) = where the piece is, or None = carry it from the stance as before.
    30 s once for a ring, 2 to 3 min for a whole take, then from the file (cache/crowd2/walk)."""
    from crowd2 import gait
    i = name(p)
    return gait.walk(p, i, M, v, looped, dress(p), sig(p), frames)


def hide(p, q):
    """a piece of skin (head with neck, hand with forearm) without what lies inside the clothes: 4 cm up the sleeve, 8 mm below the edge of sweater or shirt collar"""
    from people import body as B0
    from people.mocap import J
    V, W = np.asarray(q["V"], float), np.asarray(q["W"], float)
    S = B0.skeleton(p)
    keep = np.ones(len(V), bool)
    L = dress(p)
    for a in ("Left", "Right"):
        me = W[:, J[a + "ForeArm"]] + W[:, J[a + "Hand"]] > .5
        if not me.any():
            continue
        e, d = S[J[a + "ForeArm"]], S[J[a + "Hand"]] - S[J[a + "ForeArm"]]
        l = np.linalg.norm(d); d = d / l
        s = []
        for x in L:
            if x.get("tint") == "top" and x.get("show", True) is not False:
                P = np.asarray(x["V"], float)[np.asarray(x["W"])[:, [J[a + "ForeArm"], J[a + "Hand"]]].sum(1) > .6] - e
                t = P @ d
                r_ = P - np.outer(t, d)
                o_ = np.linalg.norm(r_, axis=1) < .10
                s.append(np.stack([t, np.arctan2(r_[:, 2], r_[:, 1])], 1)[o_])
        s = np.concatenate(s) if s else np.zeros((0, 2))
        if len(s) > 30:                                                     # the edge of the sleeve round the arm: its highest place counts
            b = ((s[:, 1] + np.pi) / (2 * np.pi) * 16).astype(int).clip(0, 15)
            edge = [s[b == j, 0].max() for j in range(16) if (b == j).sum() > 3]
            keep &= ~(me & ((V - e) @ d < np.percentile(edge, 12) - .045))
    if (W[:, [J["Neck"], J["Head"]]].sum(1) > .5).any():
        K = [np.asarray(x["V"], float) for x in L if x["mat"] in ("clothes_knit", "clothes_shirt")]
        if K:
            K = np.concatenate(K)
            o, d = S[J["Neck"]], S[J["Head"]] - S[J["Neck"]]
            d = d / np.linalg.norm(d)
            f = np.array([0, 1., 0]) - d[1] * d; f /= np.linalg.norm(f); r = np.cross(f, d)
            z = lambda P: ((P - o) @ d, np.arctan2((P - o) @ r, (P - o) @ f), np.hypot((P - o) @ r, (P - o) @ f))
            h, an, ra = z(K)
            top = np.full(36, np.nan)
            b = ((an + np.pi) / (2 * np.pi) * 36).astype(int).clip(0, 35)
            for j in range(36):
                m = (b == j) & (ra < .095)
                if m.sum() > 2:
                    top[j] = h[m].max()
            g = np.flatnonzero(~np.isnan(top))
            if len(g) > 6:
                x = np.arange(36)
                top = np.interp(x, np.r_[g - 36, g, g + 36], np.tile(top[g], 3))
                hv, av, _ = z(V)
                keep &= ~(hv < np.interp((av + np.pi) / (2 * np.pi) * 36 - .5, x, top, period=36) - .008)
    if keep.all():
        return q
    Q = np.asarray(q["Q"])
    return cut_away(dict(q, V=V, W=W, Q=Q[keep[Q].all(1)]), np.ones(len(V), bool))


def outside(p, i, r):
    """scarf over a jacket of wallc: settled once, then read"""
    f = f"{i}_scarf"
    if not fresh(f, p):
        from crowd2 import form, knit
        M = form.stand(p)
        q = dict(p, scarf=p["scarf"] if p["scarf"] != "hanging" else "twice")
        save(f, over(q, i, colours(p, i), [knit.surface([x for x in r if x.get("show", True)], M)], M), p)
    return load(f)


# ------------------------------------------------------------------ materials
def _base(name, rough, sheen=0.0, heather=.16, nap=(500, .0005), wet=.55, seam=(.0018, .0014, .55), sheenr=.5, drops=.5, spec=.5):
    """col from the points; mix of colours, nap, seams as a groove, wet where it looks up"""
    from people import stuff
    g = stuff.N(name)
    c = g.attr("col")
    col, al = c.outputs["Color"], c.outputs["Alpha"]
    rest_ = g.attr("rest").outputs["Vector"]
    geo = g.n("NewGeometry")
    nz = g.n("SeparateXYZ", None, Vector=geo.outputs["Normal"]).outputs[2]
    d = g.math("MULTIPLY", al, .04)                                          # metres to the seam
    f1, f2, big = g.noise(rest_, 850, 2), g.noise(rest_, 190, 3), g.noise(rest_, 6, 3)
    k = g.math("ADD", 1 - heather * 1.1, g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", f1, 1.4), g.math("ADD", f2, g.math("MULTIPLY", big, .6))), heather * .75))
    v = g.n("VectorMath", dict(operation="SCALE"), i0=col, Scale=k).outputs[0]
    gr = g.ramp(d, 0., seam[0])                                              # 0 in the seam
    v = g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.ramp(d, 0., seam[0], seam[2], 1.)).outputs[0]
    soak = g.math("MULTIPLY", g.ramp(nz, .30, .90), g.ramp(g.math("ADD", big, g.math("MULTIPLY", g.noise(rest_, 60, 3, .7), .5)), .60, .95), clamp=True)
    soak = g.math("MULTIPLY", soak, wet)
    v = g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.math("SUBTRACT", 1.0, g.math("MULTIPLY", soak, .55))).outputs[0]
    r = g.math("SUBTRACT", g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", f2, .5), .12)), g.math("MULTIPLY", soak, .22), clamp=True)
    b1 = g.n("Bump", None, Strength=1, Distance=seam[1], Height=g.ramp(d, 0., seam[0] * 2.2))
    b2 = g.n("Bump", None, Strength=.8, Distance=nap[1], Height=g.math("ADD", g.noise(rest_, nap[0], 2), g.math("MULTIPLY", g.noise(rest_, 70, 3), 1.2)), Normal=b1.outputs[0])
    p = g.n("BsdfPrincipled", None, Base_Color=v, Roughness=r, IOR=1.45, Normal=b2.outputs[0])
    p.inputs["Specular IOR Level"].default_value = spec
    if sheen:
        p.inputs["Sheen Weight"].default_value, p.inputs["Sheen Roughness"].default_value = sheen, sheenr
    if drops:                                                               # beads of rain that stand on the nap
        vo = g.n("TexVoronoi", None, Vector=rest_, Scale=210)
        dr = g.math("MULTIPLY", g.ramp(vo.outputs[0], .30, .16), g.math("MULTIPLY", g.ramp(nz, .15, .75), g.ramp(g.noise(rest_, 35, 2), .50, .66)), clamp=True)
        p.inputs["Coat Roughness"].default_value = .06
        g.t.links.new(g.math("MULTIPLY", dr, drops), p.inputs["Coat Weight"])
        bc = g.n("Bump", None, Strength=1, Distance=.0012, Height=g.ramp(vo.outputs[0], .30, .02))
        g.t.links.new(bc.outputs[0], p.inputs["Coat Normal"])
    return g, p, d, rest_, v, b2


def wool():
    g, p, *_ = _base("clothes_wool", .92, .22, .30, (420, .0008), .6)
    return g.done(p.outputs[0])


def herringbone():
    """columns 13 mm wide, the slanted lines turn at each"""
    g, p, d, rest_, v, b = _base("clothes_herringbone", .90, .16, .22, (420, .0006), .55)
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    x = g.math("DIVIDE", uv.outputs[0], .026)
    zig = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("ADD", x, 40.)), .5))         # 0..0.5
    li = g.math("SINE", g.math("ADD", g.math("MULTIPLY", uv.outputs[1], 1500), g.math("MULTIPLY", zig, 39)))
    col_ = g.math("GREATER_THAN", g.math("FRACT", g.math("ADD", x, 40.)), .5)
    k = g.math("ADD", g.math("ADD", .84, g.math("MULTIPLY", li, .26)), g.math("MULTIPLY", col_, .24))
    g.t.links.new(g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=k).outputs[0], p.inputs["Base Color"])
    return g.done(p.outputs[0])


def shirt_():
    g, p, *_ = _base("clothes_shirt", .72, .0, .05, (900, .00015), .3, seam=(.0009, .0008, .72), drops=0)
    return g.done(p.outputs[0])


def tie_():
    g, p, d, rest_, v, b = _base("clothes_tie", .42, .25, .08, (1200, .0001), .1, seam=(.0010, .0004, .8), drops=0)
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    s = g.math("FRACT", g.math("MULTIPLY", g.math("ADD", g.math("ADD", uv.outputs[0], uv.outputs[1]), 5.), 38))
    g.t.links.new(g.mixc(g.ramp(s, .74, .78), v, (.20, .19, .17, 1)), p.inputs["Base Color"])
    return g.done(p.outputs[0])


def suiting():
    g, p, *_ = _base("clothes_suiting", .74, .08, .14, (900, .00025), .4, seam=(.0012, .0009, .6))
    return g.done(p.outputs[0])


def knit_():
    g, p, d, rest_, v, b = _base("clothes_knit", .95, .20, .22, (300, .0008), .2, seam=(.0020, .0016, .6), drops=0)
    uv = g.n("SeparateXYZ", None, Vector=g.attr("uv2").outputs["Vector"])
    w = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", uv.outputs[0], 620)))
    r = g.math("ABSOLUTE", g.math("SINE", g.math("ADD", g.math("MULTIPLY", uv.outputs[1], 760), g.math("MULTIPLY", w, 1.3))))
    h = g.math("ADD", w, g.math("MULTIPLY", r, .4))
    bu = g.n("Bump", None, Strength=1, Distance=.0016, Height=h, Normal=b.outputs[0])
    g.t.links.new(bu.outputs[0], p.inputs["Normal"])
    g.t.links.new(g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=g.ramp(h, .1, 1.1, .62, 1.08)).outputs[0], p.inputs["Base Color"])
    return g.done(p.outputs[0])


def scarf_():
    g, p, *_ = _base("clothes_scarf", .96, .30, .26, (260, .0011), .25, seam=(.0010, .0006, .8), drops=.2)
    return g.done(p.outputs[0])


def denim():
    g, p, d, rest_, v, b = _base("clothes_denim", .86, .06, .26, (700, .0004), .45, seam=(.0016, .0014, .55), drops=.2)
    # lighter beside the seams where the cloth stands up, thread 2.5 mm beside them
    worn = g.math("MULTIPLY", g.math("MULTIPLY", g.ramp(d, .0012, .0035), g.ramp(d, .0130, .0045)), g.ramp(g.noise(rest_, 55, 3), .35, .62))
    lum = g.n("RGBToBW", None, Color=v).outputs[0]
    up = lambda a, b_: g.n("VectorMath", dict(operation="ADD"), i0=g.n("VectorMath", dict(operation="SCALE"), i0=v, Scale=a).outputs[0], i1=(b_, b_, b_)).outputs[0]
    c = g.mixc(g.math("MULTIPLY", worn, .60), v, up(1.9, .006))
    th = g.math("MULTIPLY", g.ramp(d, .0022, .0028), g.ramp(d, .0042, .0036))
    c = g.mixc(g.math("MULTIPLY", th, .60), c, g.mixc(g.ramp(lum, .045, .085), up(1.5, .004), (.24, .125, .042, 1)))
    g.t.links.new(c, p.inputs["Base Color"])
    return g.done(p.outputs[0])


def horn():
    from people import stuff
    g = stuff.N("clothes_horn")
    c = g.attr("col").outputs["Color"]
    r = g.attr("rest").outputs["Vector"]
    k = g.n("VectorMath", dict(operation="SCALE"), i0=c, Scale=g.ramp(g.noise(r, 130, 4), .3, .7, .6, 2.2)).outputs[0]
    return g.done(g.n("BsdfPrincipled", None, Base_Color=k, Roughness=.24, IOR=1.55).outputs[0])


def thread():
    from people import stuff
    g = stuff.N("clothes_thread")
    return g.done(g.n("BsdfPrincipled", None, Base_Color=g.attr("col").outputs["Color"], Roughness=.8).outputs[0])


def tights():
    g, p, *_ = _base("clothes_tights", .62, .35, .06, (1500, .0001), .3, seam=(.0009, .0006, .7), sheenr=.25, drops=0)
    return g.done(p.outputs[0])


def metal():
    from people import stuff
    g = stuff.N("clothes_metal")
    return g.done(g.n("BsdfPrincipled", None, Base_Color=g.attr("col").outputs["Color"], Roughness=.28, Metallic=1.).outputs[0])


MATS = {"clothes_tights": tights, "clothes_metal": metal, "clothes_herringbone": herringbone, "clothes_shirt": shirt_, "clothes_tie": tie_, "clothes_wool": wool, "clothes_suiting": suiting, "clothes_knit": knit_, "clothes_scarf": scarf_, "clothes_denim": denim, "clothes_horn": horn, "clothes_thread": thread}

if __name__ == "__main__":
    from crowd2 import cast2, form, peek
    C = {"clothes_wool": 3.5, "clothes_herringbone": 3.5, "clothes_shirt": .8, "clothes_tie": 4., "clothes_suiting": 3.5, "clothes_knit": 2., "clothes_scarf": 1.6, "hands_skin": 1.5, "clothes_denim": 2., "clothes_horn": 6.}
    who = sys.argv[1:]
    if who[:1] == ["all"]:                                                  # all but these, every second one with all/0, all/1
        who = [q for q in cast2.CAST if q not in ("n01", "n02")]
    for i in who:
        i, _, a = i.partition(":")                                          # n06:want = what the person gets later; n06:top=wrap coat,scarf=twice
        p = dict(cast2.CAST[i])
        if a == "want":
            p.update(p["want"])
        elif a:
            p.update(dict(x.replace("_", " ").split("=") for x in a.split(",")))
        if a:
            L = build(p, i + "w")
            save(i + "w", L)
            i += "w"
        else:
            L = dress(p, new=True, only=True)
        M = form.stand(p)
        D = [(form.pose(M, q["V"].astype(float), q["W"].astype(float)), q["Q"], q["col"][:, :3] * C.get(q["mat"], 2.)) for q in L]
        peek.show("dress_" + i, D, yaws=(180, 135, 90, 0), px=560)
