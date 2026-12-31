"""Coat and trousers on a body that walks: the settled garment is taken as it is, the body goes on through its recording, the cloth swings after it.
    clothes.walk(p, M, v, looped, frames)  -> one array (frames, points, 3) for every piece of clothes.dress(p) that hangs on such a garment, None for the others
    ./W -p -m 3 -t 8 src/crowd2/gait.py n31 [frames=5] [yaw=180,20]     tries it with the recording people/ has stored -> out/crowd2/gait_<id>.jpg
A closed ring runs 2 to 3 rounds until it has found its swing, then the last round is kept and closed over 12 pictures. A take runs from its first to its last picture."""
import hashlib
import os
import pickle
import sys
import time

sys.path.insert(0, "/root/worlds/src")
from woman import env                                                     # noqa: F401
import numpy as np

from crowd2 import form, sew
from people.mocap import J
from crowd2.sew import _shellN, cKDTree, close, neighbours, skin, ss, steps

DIR = "/root/worlds/cache/crowd2/walk"
STEPS = "/root/worlds/cache/crowd2/steps"
E4 = np.array([0, 0, 0, 1.0])


def four(M):
    M = np.asarray(M, float)[..., :23, :3, :]
    return np.concatenate([M, np.broadcast_to(E4, M.shape[:-2] + (1, 4))], -2)


class Way:
    """the body at every moment: Z = the stance the garment was settled in, seq = pictures of the recording that follow each other"""

    def __init__(s, Z, M, seq, lead, fps=60.):
        s.Z, s.M, s.seq, s.lead, s.fps = four(Z), four(M), seq, lead, fps
        s.inv = np.linalg.inv(s.Z)

    def at(s, t):
        """(23, 4, 4) at t seconds, t < 0: on the way from the stance to the first picture"""
        if t < 0:
            k = 1 + t / s.lead
            k = k * k * (3 - 2 * k)
            return s.Z * (1 - k) + s.M[s.seq[0]] * k
        f = min(t * s.fps, len(s.seq) - 1.001)
        i = int(f)
        return s.M[s.seq[i]] * (1 - f + i) + s.M[s.seq[i + 1]] * (f - i)


def run(S, B, X, W, fig, way, layers=(), classes=None, hold=(), gap=.010, mu=.35, delta=None, ties=None, dt=1 / 1500., block=6, air=1.2, v=0., visc=(.5, .04), name="", cap=None, order=None, apart=None, arms=None):
    """arms = f(M4) -> (elbow, wrist, hip, neck) of every free arm: fronts and back stay on the body's side of it.  layers = list of dict(at = f(t) -> (X, N), gap, only): what lies below. hold = list of (points, strength): go with the body from where they lie. Returns X at every picture of way.seq"""
    t0 = time.time()
    n = len(X)
    X = X.copy()
    Xs = X.copy()
    V, X0 = np.zeros_like(X), X.copy()
    w = 1 / B["mass"]
    delta = delta or .72 * S["h"]
    sA, sB = neighbours(B["E"], n)
    TI, TL, TC = ties if ties is not None else (np.zeros((0, 2), np.int64), np.zeros(0), np.zeros(0))
    D, N, K = np.full(n, 9.), np.zeros((n, 3)), np.zeros(n, np.int64)
    pin = np.concatenate([np.asarray(q[0], np.int64) for q in hold]) if hold else np.zeros(0, np.int64)
    pk = np.concatenate([np.broadcast_to(np.asarray(q[1], float), (len(q[0]),)) for q in hold]) if hold else np.zeros(0)
    pw = np.concatenate([q[2] if len(q) > 2 else W[q[0]] for q in hold]) if hold else np.zeros((0, W.shape[1]))   # third entry: other weights (pocket bag on the hand)
    k_ = np.r_[0, np.cumsum([len(q[0]) for q in hold])].astype(int)
    bags = [(k_[j], k_[j + 1]) for j, q in enumerate(hold) if len(q) > 2]
    G = np.zeros((n, 3))
    Mold = way.at(-way.lead)
    T = way.lead + (len(way.seq) - 1) / way.fps
    out = np.zeros((len(way.seq), n, 3), "f4")
    done = -1
    cap0, wide = cap, np.zeros(n)
    if arms is not None:                                                    # neighbours of every point
        q = np.concatenate([B["E"], B["E"][:, ::-1], np.stack([np.arange(n)] * 2, 1)])
        q = q[np.argsort(q[:, 0], kind="stable")]
        nb_, at_ = q[:, 1], np.searchsorted(q[:, 0], np.arange(n))
    for b in range(int(np.ceil(T / dt / block)) + 1):
        t = b * block * dt - way.lead
        f = int(np.floor(t * way.fps + 1e-6))                               # the picture that has just been reached
        if t >= 0 and f > done and f < len(out):
            out[done + 1:f + 1] = X
            done = f
        M4 = way.at(t)
        M = M4[:, :3]
        geo = fig.geo(M)
        for pm, cm in classes or [(np.arange(n), np.arange(len(fig.b)))]:
            a_, n_, k_ = np.zeros(len(pm)), np.zeros((len(pm), 3)), np.zeros(len(pm), np.int64)
            skin(X[pm], *[g[cm] for g in geo], .05, a_, n_, k_)
            D[pm], N[pm], K[pm] = a_, n_, cm[k_]
        A = M4 @ way.inv
        inc = (M4 @ np.linalg.inv(Mold))[fig.b[K]]
        drag = (np.einsum("nab,nb->na", inc[:, :3, :3], X) + inc[:, :3, 3] - X) / block
        drag[D > .06] = 0
        Mold = M4
        near, nd, nn = [D < .035], [D - gap - (X * N).sum(1)], [N.copy()]
        below = []
        for u in layers:
            uv, un = u["at"](t, A)
            tr = cKDTree(uv)
            below.append((uv, un, tr))
            dd, ii = tr.query(X, distance_upper_bound=.05, workers=4)
            ok = np.isfinite(dd)
            ii = np.where(ok, ii, 0)
            m_ = un[ii]
            z = ((X - uv[ii]) * m_).sum(1)
            if u.get("only") is not None:
                ok &= u["only"]
            near.append(ok & (z > -.03) & (z < .03) & (dd < np.maximum(.028, np.abs(z) * 1.6)))
            nd.append(z - u["gap"] - (X * m_).sum(1)); nn.append(m_)
        if order is not None:
            for a_, b_, c_ in sew.layered(X, S["tri"], *order):
                near.append(a_); nd.append(b_); nn.append(c_)
        if arms is not None:
            wide = np.maximum(wide - .25 * block * dt, 0)                   # where an arm has pushed the cloth aside it may stay aside, and comes back slowly
            for e_, a_, h_, k_ in arms(M4):
                d_ = a_ - e_
                c_ = e_ + np.clip((X - e_) @ d_ / (d_ @ d_), -.12, 1.42)[:, None] * d_
                o_ = c_ - (h_ + (k_ - h_) * np.clip((c_[:, 2:] - h_[2]) / (k_[2] - h_[2]), -.3, 1)); o_[:, 2] = 0
                r_ = np.linalg.norm(o_, axis=1); o_ /= r_[:, None] + 1e-9
                v_ = X - c_
                al = (v_ * o_).sum(1)
                la = np.linalg.norm(v_ - al[:, None] * o_, axis=1)
                R_ = .062
                q = apart[1] & (la < R_) & (al > -R_ - .02) & (al < .16) & (r_ > .05)
                C_ = np.clip(-al - np.sqrt(np.clip(R_ ** 2 - la ** 2, 0, None)), -.004, None)
                near.append(q); nd.append(C_ + (X * o_).sum(1)); nn.append(-o_)
                wide[q & (C_ < .003)] = .24
            for _ in range(6):
                wide = np.maximum(wide, .93 * np.maximum.reduceat(wide[nb_], at_))
            if cap0 is not None:
                cap = np.maximum(cap0, wide)
        pr, m = close(X, delta + .003, sA, sB, 600000)
        if apart is not None and m:                                         # the swinging sleeve does not catch on fronts and back
            q = pr[:m]
            q = q[~((apart[0][q[:, 0]] & apart[1][q[:, 1]]) | (apart[1][q[:, 0]] & apart[0][q[:, 1]]))]
            pr, m = np.ascontiguousarray(q), len(q)
        G[:] = (0, -air * v, -9.81)                                          # who walks on the spot has the wind of the way in front
        tar = form.pose(A[:, :3], Xs[pin], pw) if len(pin) else np.zeros((0, 3))
        for a_, b_ in bags:                                                 # the hand may pass through the hip in the recording, the pocket never does
            for uv, un, tr in below:
                dd, ii = tr.query(tar[a_:b_], k=3)
                m_ = un[ii].mean(1); m_ /= np.linalg.norm(m_, axis=1)[:, None] + 1e-9
                z = np.einsum("nkc,nkc->nk", tar[a_:b_, None] - uv[ii], un[ii]).mean(1)
                tar[a_:b_] += m_ * np.where((z < .024) & (dd[:, 0] < .14), .024 - z, 0)[:, None]
        dm = 1 - dt * (air if t > 0 else 6.)
        steps(X, V, X0, w, B["E"], B["L"], B["co"], B["H"], B["C"], B["al"], TI, TL, TC, pr, m, delta, np.array(near), np.array(nd), np.array(nn), drag, mu, G, pin, tar, pk, dt, block, dm, np.asarray(visc, float))
        if cap is not None:                                                # never further from the body's own idea of the place than this
            c_ = form.pose(A[:, :3], Xs, W)
            e = X - c_
            l = np.linalg.norm(e, axis=1)
            q = np.clip(l - cap, 0, None) / np.maximum(l, 1e-6) * .3
            X -= e * q[:, None]
        if not np.isfinite(X).all():
            print(name, "BROKEN at", round(t, 3), flush=True)
            out[done + 1:] = out[max(done, 0)]
            break
    out[done + 1:] = X
    l = np.linalg.norm(X[B["E"][:, 0]] - X[B["E"][:, 1]], axis=1) / B["L"]
    print(f"   {name}: {len(out)} pictures in {time.time() - t0:.0f} s, stretch {np.percentile(l, [1, 50, 99]).round(3)}, deepest {D.min() * 1e3:.0f} mm", flush=True)
    return out


def ring(X, F, extra=12):
    """X = F + extra pictures of a closed ring: the seam is blended"""
    w = np.linspace(0, 1, extra + 1)[1:, None, None]
    w = w * w * (3 - 2 * w)
    Y = X[:F].copy()
    Y[:extra] = X[F:F + extra] * (1 - w) + X[:extra] * w
    return Y


def turns(X, E, n_):
    """how every point of the net has turned: Xs -> X, from the points round it.  E = (a, b) both ways, n_ = normals (settled, now)"""
    Xs, a, b = X[0], *E
    d0, d1 = Xs[b] - Xs[a], X[1][b] - X[1][a]
    C = np.zeros((len(Xs), 3, 3))
    q = d1[:, :, None] * d0[:, None, :]
    for i in range(3):
        for j in range(3):
            C[:, i, j] = np.bincount(a, q[:, i, j], len(Xs))
    C += 6e-4 * n_[1][:, :, None] * n_[0][:, None, :]
    U, _, Vt = np.linalg.svd(C)
    s = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    U[:, :, 2] *= s[:, None]
    return U @ Vt


NAPE = (117,)                                                              # n17
FLAT = (121,)                                                              # n21: the skirt keeps its swing, dents smaller than a hand go
LAID = (175,)                                                              # n75: the ends of the scarf lie on the coat
CROSS = ()                                                                 # to come: 116 (n16: an arm swings in front of the belly, over the open front); off until it has been looked at
ARMS = [J[a + b] for a in ("Left", "Right") for b in ("Arm", "ForeArm", "Hand")]


class Hung:
    """points P (with weights) that hang on the net Xs (weights W): place and layer both count, so nothing goes over from the front to the sleeve"""

    def __init__(s, Xs, W, T, P, WP, k=7, only=None):
        T = np.asarray(T)[:, :3]
        e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
        s.E = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
        s.Xs, s.T, s.n0 = Xs, T, sew.normals(Xs, T)
        f = .06
        ok = np.arange(len(Xs)) if only is None else np.flatnonzero(only)
        d, i = cKDTree(np.concatenate([Xs, W * f], 1)[ok]).query(np.concatenate([P, WP * f], 1), k=k)
        i = ok[i]
        w = np.clip(1 - (d / (d[:, -1:] * 1.05 + 1e-6)), 0, 1) ** 2 + 1e-9
        s.i, s.w, s.d = i, w / w.sum(1, keepdims=True), P[:, None] - Xs[i]

    def at(s, X):
        R = turns((s.Xs, X), s.E, (s.n0, sew.normals(X, s.T)))
        return (((R[s.i] @ s.d[..., None])[..., 0] + X[s.i]) * s.w[..., None]).sum(1)


def nets(p, i, M, v, looped, frames=None):
    """runs trousers and coat of person i over the recording M (pictures, 23.., 3, 4), 60 a second. {name: (settled net, weights, triangles, X at every asked picture)}"""
    Z = form.stand(p)
    F = len(M)
    if looped:
        e = np.abs(four(M)[:, :, :3, :3] - four(Z)[None, :, :3, :3]).max((1, 2, 3))
        k = int(e.argmin())
        rounds = int(np.ceil(100 / F))
        seq = (k + np.arange((rounds + 1) * F + 14)) % F
        base = rounds * F
    else:
        k, seq, base = 0, np.arange(F + 1).clip(0, F - 1), 0
    way = Way(Z, M, seq, .15 if looped else .7)
    if not looped:                                                          # stands quietly for a moment before the first picture
        seq = np.r_[np.zeros(30, int), seq]; base = 30
        way.seq = seq
    ask = np.arange(F) if frames is None else np.asarray(frames)
    r = {}

    def cut(X):
        if looped:
            Y = np.roll(ring(X[base:], F), k, axis=0)                       # picture 0 of the ring first again
        else:
            Y = X[base:base + F]
        return Y[ask]
    layers = []
    f = f"{STEPS}/{i}_legs.pkl"
    if os.path.exists(f):
        S, R, fig, info = pickle.load(open(f, "rb"))
        fig.__dict__.setdefault("bars", None)
        K = info["K"]
        B = sew.build(S, rho=K["rho"], bend=K["bend"], shear=K["shear"])
        Xl, Wl = np.asarray(R["X"], float), np.asarray(R["W"], float)
        waist = np.unique(np.concatenate([S["edge"][(a + s, "waist")] for a in "FB" for s in "RL"]))
        h = Xl[:, 2]
        top = Xl[waist, 2].mean()
        band = np.flatnonzero(h > top - .09)
        XX = run(S, B, Xl, Wl, fig, way, hold=[(waist, .3), (band, .05)], gap=.0035, mu=.30, v=v if looped else 0, name=f"{i} trousers", cap=.07)
        r["legs"] = (Xl, Wl, S["tri"], cut(XX))
        T_ = np.asarray(S["tri"], np.int64)

        def legs(t, A, XX=XX, T_=T_, Xl=Xl, Wl=Wl):
            if t <= 0:
                X = form.pose(A[:, :3], Xl, Wl)
                k_ = np.clip(1 + t / way.lead, 0, 1)
                X = X * (1 - k_) + XX[0] * k_
            else:
                q = min(t * 60, len(XX) - 1.001); a = int(q)
                X = XX[a] * (1 - q + a) + XX[a + 1] * (q - a)
            return X, sew.normals(X, T_)
        layers.append(dict(at=legs, gap=.0035))
    f = f"{STEPS}/{i}_coatcloth.pkl"
    if os.path.exists(f):
        from crowd2 import coat
        S, R, info = pickle.load(open(f, "rb"))
        st = info["st"]
        fig = sew.Figure(p, coat.pads(p, st["pad"])).span()
        B = sew.build(S, rho=st["rho"], bend=st["bend"], shear=10)
        Xc, Wc = np.asarray(R["X"], float), np.asarray(R["W"], float)
        classes, neck, pn = coat.touch(S, fig)
        body = (pn == "F") | (pn == "B")
        for g, gp in (("sweater", .004), ("shirt", .004), ("scarf", .004)):
            f = f"{STEPS}/{i}_{g}.pkl"
            if not os.path.exists(f) or (g == "scarf" and p.get("scarf") != "hanging") or (g in ("sweater", "shirt") and not str(p.get("under")).startswith(g)):
                continue
            q = pickle.load(open(f, "rb"))
            if g == "scarf":
                u = dict(X=np.asarray(q[3]["X"], float), W=q[3]["W"], N=q[3]["N"])
            else:
                u = dict(X=np.asarray(q[2]["X"], float), W=q[2]["W"], N=sew.normals(q[2]["X"], q[1]["tri"]))

            def lay(t, A, u=u):
                m = np.einsum("nj,jab->nab", u["W"], A[:, :3])
                N = np.einsum("nab,nb->na", m[..., :3], u["N"])
                return np.einsum("nab,nb->na", m[..., :3], u["X"]) + m[..., 3], N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)
            layers.append(dict(at=lay, gap=gp, only=body if g == "scarf" else None))
        low = np.zeros(S["n"], bool)
        q = np.array([n[0] in "OU" for n in S["names"]])[S["panel"]] & (S["p2"][:, 1] < -info["cap"] - .07)
        low[S["weld"][q]] = True
        cap = np.where(body, .018 + (.21 if looped else .17) * np.clip((Xc[neck, 2].mean() - .26 - Xc[:, 2]) / .60, 0, 1) ** 1.2, .040)   # chest and back ride on the body, only the skirt swings: otherwise folds grow from step to step
        cap = np.maximum(cap, .018 + .04 * np.clip(Wc[:, ARMS].sum(1) / .3, 0, 1) * body)   # round the armhole it gives way to the arm
        L = B["L"]
        l0 = np.linalg.norm(Xc[B["E"][:, 0]] - Xc[B["E"][:, 1]], axis=1)
        if st["belt"]:                                                      # drawn in by the belt: the lengths it has found stay
            B["L"] = np.minimum(L, np.maximum(l0, .8 * L))
        ties = coat.tied(p, S, st, info)
        hold = [(neck, .12)]
        from people import body as B0
        sk = B0.skeleton(p)
        for s_, n_, h_ in zip("LR", ("Left", "Right"), p.get("hands") or ("", "")):
            if h_ != "pocket" or p.get("top") == "wool coat closed":            # short and buttoned: it hangs on its buttons, the hand does not pull it along
                continue
            e, a = [Z[J[n_ + b], :, :3] @ sk[J[n_ + b]] + Z[J[n_ + b], :, 3] for b in ("ForeArm", "Hand")]
            d = (a - e) / np.linalg.norm(a - e)
            q = Xc - a
            t_ = q @ d
            q = np.flatnonzero((pn == "F") & (t_ > .02) & (t_ < .13) & (np.linalg.norm(q - np.outer(t_, d), axis=1) < .062))
            print(f"   {i}: {len(q)} points of the pocket go with the hand", flush=True)
            if len(q) > 5:
                hw = np.zeros((len(q), Wc.shape[1])); hw[:, J[n_ + "Hand"]] = 1.
                hold.append((q, .012, hw))

        def arms(M4):
            at = lambda b: M4[J[b], :3, :3] @ sk[J[b]] + M4[J[b], :3, 3]
            return [(at(n_ + "ForeArm"), at(n_ + "Hand"), at("Hips"), at("Neck")) for n_, h_ in zip(("Left", "Right"), p.get("hands") or ("", "")) if h_ != "pocket"]
        XX = run(S, B, Xc, Wc, fig, way, layers, classes, hold, mu=.15, gap=.010 if st["rho"] > .4 else .0065, v=v if looped else 0, ties=ties, name=f"{i} coat", cap=cap, apart=(low, body), order=coat.lapped(S, st, info), arms=arms if p.get("seed") in CROSS else None)
        safe = XX.copy()
        try:
            free = [n_ for n_, h_ in zip(("Left", "Right"), p.get("hands") or ("", "")) if h_ != "pocket"]
            for f_ in range(base, min(base + F + 14, len(XX))) if looped else [base + int(q_) for q_ in ask]:
                M4 = way.at(f_ / way.fps)
                A = M4 @ way.inv
                X_, moved = np.asarray(XX[f_], float), np.zeros(len(XX[f_]), bool)
                for n_ in free:                                                 # a hand that swings past presses the skirt in and never comes through it
                    e, a = [M4[J[n_ + b], :3, :3] @ sk[J[n_ + b]] + M4[J[n_ + b], :3, 3] for b in ("ForeArm", "Hand")]
                    d0 = sk[J[n_ + "Hand"]] - sk[J[n_ + "ForeArm"]]
                    d = M4[J[n_ + "Hand"], :3, :3] @ (d0 / np.linalg.norm(d0))
                    o = a + d * .08 - (M4[J["Hips"], :3, :3] @ sk[J["Hips"]] + M4[J["Hips"], :3, 3]); o[2] = 0
                    o /= np.linalg.norm(o) + 1e-9
                    v = X_ - a
                    c = v - np.clip(v @ d, .0, .165)[:, None] * d
                    al = c @ o
                    la = np.linalg.norm(c - al[:, None] * o, axis=1)
                    need = al + .036 * (1 - ss(la, .012, .050))
                    w_ = 1 - ss(la, .030, .085)
                    m = body & (need > 0) & (al < .07) & (w_ > 0)
                    X_[m] -= (need[m] * w_[m])[:, None] * o
                    moved |= m
                pressed = body if not looped and len(hold) > 1 else moved       # and what a hand has pressed into the clothes below comes out again
                if pressed.any():
                    k_ = np.flatnonzero(pressed)
                    for _ in range(2):
                        for u in layers:
                            uv, un = u["at"](f_ / way.fps, A)
                            dd, ii = cKDTree(uv).query(X_[k_], k=3, workers=4)
                            m_ = un[ii].mean(1); m_ /= np.linalg.norm(m_, axis=1)[:, None] + 1e-9
                            z = np.einsum("nkc,nkc->nk", X_[k_][:, None] - uv[ii], un[ii]).mean(1)
                            ok = (dd[:, 0] < .10) & (z < u["gap"]) & (z > -.10)
                            X_[k_] += m_ * (np.where(ok, u["gap"] - z, 0))[:, None]
                    XX[f_] = X_
        except Exception as e_:                                             # never worth a stopped night: then the coat stays as it swung
            print(f"   {i}: hands not cleared ({type(e_).__name__} {e_})", flush=True)
            XX = safe
        r["coat"] = (Xc, Wc, S["tri"], cut(XX))
    return r


def walk(p, i, M, v, looped, L, sig, frames=None, only=None):
    """only = numbers in the list of frames: just these are handed out (for a quick look, the run itself is kept whole)"""
    key = hashlib.md5(np.asarray(M, float)[..., :23, :3, :].round(3).tobytes() + f"{sig}{v:.3f}{looped}{None if frames is None else list(frames)}10{'b' if p.get('top') == 'wool coat closed' and 'pocket' in (p.get('hands') or ()) else ''}{'arm 1' if p.get('seed') in CROSS else ''}".encode()).hexdigest()
    os.makedirs(DIR, exist_ok=True)
    f = f"{DIR}/{i}.npz"
    if os.path.exists(f) and str(np.load(f)["key"]) == key:
        d = np.load(f)
        r = {n: tuple(d[f"{n}{c}"] for c in "XWTY") for n in ("legs", "coat") if n + "X" in d.files}
    else:
        r = nets(p, i, M, v, looped, frames)
        t = f"{DIR}/{i}.{os.getpid()}.npz"
        np.savez(t, key=key, **{f"{n}{c}": q for n, z in r.items() for c, q in zip("XWTY", z)})
        os.replace(t, f)
    F = len(M) if frames is None else len(frames)
    if p.get("seed") != 101:
        r = {n: (*z[:3], calm(z[3], looped)) for n, z in r.items()}
    beside = lambda k, d: (k + d) % F if looped else np.clip(k + d, 0, F - 1)
    ext, turns_ = np.arange(F), 1 if frames is not None else 3              # a ring is kept 60 times a second, a take 20 times
    if only is not None:                                                    # with two pictures on either side: a hand presses softly in and out
        only = np.asarray(only, int)
        ext = np.unique(np.concatenate([beside(only, d) for d in range(-2 * turns_, 2 * turns_ + 1)]))
        r = {n: (*z[:3], z[3][ext]) for n, z in r.items()}
        frames = (np.arange(len(M)) if frames is None else np.asarray(frames))[ext]
    place = {int(k): n for n, k in enumerate(ext)}
    time_ = [np.array([place.get(int(beside(k, d)), place[int(k)]) for k in ext]) for d in (-1, 1)] + [turns_]
    Z = form.stand(p)
    out, smooth = [], {}
    for q in L:
        g = q.get("net")
        if g not in r:
            out.append(None)
            continue
        Xs, W, T, Y = r[g]
        if g == "coat" and p.get("seed") != 101:                            # what an arm has crumpled finer than the net can carry
            if g not in smooth:
                smooth[g] = np.stack([sew.iron(np.asarray(y, float), np.asarray(T, np.int64)[:, :3]) for y in Y]).astype("f4")
            Y = smooth[g]
            if p.get("seed") in FLAT:
                if g + " flat" not in smooth:
                    smooth[g + " flat"] = flat(p, M if frames is None else np.asarray(M)[np.asarray(frames)], Z, np.asarray(Xs, float), np.asarray(W, float), T, Y)
                Y = smooth[g + " flat"]
        WP = np.asarray(q["W"], float)[:, :23]
        near = np.asarray(W, float)[:, ARMS].sum(1) < .5 if q.get("hangs") == "body" else None    # a belt never goes with a sleeve
        h = Hung(np.asarray(Xs, float), np.asarray(W, float), T, form.pose(Z, np.asarray(q["V"], float), WP), WP, only=near)
        out.append(np.stack([h.at(np.asarray(y, float)) for y in Y]).astype("f4"))
    before = [None if y is None else y.copy() for y in out]
    try:
        out_of(p, M, Z, L, out, frames, time_)
        if not all(y is None or np.isfinite(y).all() for y in out):
            raise ValueError("not finite")
    except Exception as e:                                                  # a detail at the pocket, never worth a stopped night
        print(f"   {i}: pocket not cleared ({type(e).__name__} {e})", flush=True)
        out = before
    if p.get("seed") in LAID:
        try:
            laid(p, i, M, Z, L, out, frames, time_)
        except Exception as e:
            print(f"   {i}: scarf stays as it was ({type(e).__name__} {e})", flush=True)
    return out if only is None else [None if y is None else y[[place[int(k)] for k in only]] for y in out]


def flat(p, M, Z, Xs, W, T, Y, passes=70):
    """the skirt of a long coat: what the cloth has moved against its settled shape is spread over about a hand's breadth, so the swing stays and dents go"""
    from people import body as B0
    A = (four(M) @ np.linalg.inv(four(Z)))[:, J["Hips"]]
    Ai = np.linalg.inv(A)
    T = np.asarray(T, np.int64)[:, :3]
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    from scipy.sparse import coo_matrix
    n = len(Xs)
    C = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
    C = C.multiply(1 / np.maximum(np.asarray(C.sum(1)), 1)).tocsr()
    sk, Zf = B0.skeleton(p), four(Z)
    at = lambda b: Zf[J[b], :3, :3] @ sk[J[b]] + Zf[J[b], :3, 3]
    w = ss(at("Hips")[2] + .16 - Xs[:, 2], 0, .16) * (1 - ss(W[:, ARMS].sum(1), .1, .4))
    for n_, h_ in zip(("Left", "Right"), p.get("hands") or ("", "")):
        if h_ == "pocket":                                                  # what hangs on the hand in the pocket stays with it
            w *= ss(np.linalg.norm(Xs - at(n_ + "Hand"), axis=1), .10, .22)
    w = (.6 * w)[:, None]
    out = np.empty_like(Y)
    for f in range(len(Y)):
        D = np.asarray(Y[f], float) @ Ai[f, :3, :3].T + Ai[f, :3, 3] - Xs
        for _ in range(passes):
            D += (C @ D - D) * w
        out[f] = (Xs + D) @ A[f, :3, :3].T + A[f, :3, 3]
    d = np.linalg.norm(out - Y, axis=2)
    print(f"   skirt: dents taken out, points move {np.percentile(d[:, w[:, 0] > .3], 50) * 1e3:.0f} mm in the middle, at most {d.max() * 1e3:.0f}", flush=True)
    return out


def laid(p, i, M, Z, L, out, frames, time_, gap=.024, deep=.042, cell=.01):
    """the hanging ends of a big scarf: how far each point stands in front of the coat is drawn together until the ends lie on the coat as it is in this picture.
    Points keep their order from the inside to the outside, so nothing of the scarf goes through itself"""
    from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter, minimum_filter
    from people import body as B0
    ks = [k for k, q in enumerate(L) if q["mat"] == "clothes_scarf"]
    coat_ = [k for k, q in enumerate(L) if q.get("net") == "coat" and out[k] is not None]
    main = max(coat_, key=lambda k: len(L[k]["V"]))
    sk, ask = B0.skeleton(p), np.arange(len(M)) if frames is None else np.asarray(frames)
    Mf = four(M)[ask]; A = Mf @ np.linalg.inv(four(Z))
    X = [(form.pose(Z, np.asarray(L[k]["V"], float), np.asarray(L[k]["W"], float)[:, :23]), np.asarray(L[k]["W"], float)[:, :23]) for k in ks]
    n_ = np.cumsum([0] + [len(x) for x, _ in X])
    trunk = {k: np.asarray(L[k]["W"], float)[:, ARMS].sum(1) < .3 for k in coat_}
    x0, z0, shape = -.36, -.86, (72, 100)
    def field(x, z, d, best, lost):                                         # rows across, columns upwards; empty cells are filled from beside
        a, b = ((x - x0) / cell).astype(int), ((z - z0) / cell).astype(int)
        ok = (a >= 0) & (a < shape[0]) & (b >= 0) & (b < shape[1])
        G = np.full(shape, lost); best.at(G, (a[ok], b[ok]), d[ok])
        G = (maximum_filter if best is np.maximum else minimum_filter)(G, 5)
        full = G != lost
        v, s_ = np.where(full, G, 0), full.astype(float)
        out_, have = np.zeros(shape), np.zeros(shape, bool)
        for sg in (2., 5., 12., 40.):
            u, c = gaussian_filter(v, sg, mode="nearest"), gaussian_filter(s_, sg, mode="nearest")
            m = ~have & (c > .3 if sg < 40 else True)
            out_[m] = (u / np.maximum(c, 1e-9))[m]; have |= m
        return gaussian_filter(out_, 1.)
    look = lambda G, x, z: map_coordinates(G, [np.clip((x - x0) / cell - .5, 0, shape[0] - 1), np.clip((z - z0) / cell - .5, 0, shape[1] - 1)], order=1)
    P, F_, D, was, now = [], [], [], [], []
    for f in range(len(ask)):
        fw = Mf[f, J["Spine1"], :3, :3] @ np.array([0, 1., 0]); fw[2] = 0; fw /= np.linalg.norm(fw)
        sd = np.cross(fw, [0, 0, 1.]); o = Mf[f, J["Neck"], :3, :3] @ sk[J["Neck"]] + Mf[f, J["Neck"], :3, 3]
        y = np.concatenate([out[k][f][trunk[k]] for k in coat_]).astype(float) - o
        y = y[(y @ fw) > -.05]
        G = field(y @ sd, y[:, 2], y @ fw, np.maximum, -9.)
        S = np.concatenate([form.pose(A[f][:, :3], x, w) for x, w in X]); q = S - o
        x, z, d = q @ sd, q[:, 2], q @ fw
        d = d - look(G, x, z)
        g = ss(-z, .09, .24)
        m = z < -.12
        lo = look(field(x[m], z[m], d[m], np.minimum, 9.), x, z)
        hi = look(field(x[m], z[m], d[m], np.maximum, -9.), x, z)
        k_ = np.minimum(1., deep / np.maximum(hi - lo, .02))
        e = (1 - g) * d + g * (gap + k_ * np.maximum(d - lo, 0))
        P.append(S); F_.append(fw); D.append(e - d)
        t = z < -.35
        was.append(d[t].mean()); now.append(e[t].mean())
    D = np.array(D)
    for _ in range(2 * time_[2]):
        D = .25 * D[time_[0]] + .5 * D + .25 * D[time_[1]]
    R = (np.array(P) + D[..., None] * np.array(F_)[:, None]).astype("f4")
    if not np.isfinite(R).all():
        raise ValueError("not finite")
    for a, k in enumerate(ks):
        out[k] = R[:, n_[a]:n_[a + 1]]
    print(f"   {i}: ends of the scarf {np.mean(was) * 100:.0f} cm in front of the coat before, {np.mean(now) * 100:.1f} cm now (most {max(now) * 100:.1f})", flush=True)


def calm(Y, looped, a=.030, b=.060):
    """a point that is thrown to and fro for a single picture (it lies far from the middle of the picture before and after) goes back between them; every swing stays"""
    Y = np.array(Y, "f4")
    if len(Y) < 5:
        return Y
    for _ in range(3):
        m = (np.roll(Y, 1, 0) + np.roll(Y, -1, 0)) / 2
        d = np.linalg.norm(Y - m, axis=2)
        if not looped:
            d[[0, -1]] = 0
        w = ss(d, a, b)
        w[(d < np.roll(d, 1, 0)) | (d < np.roll(d, -1, 0))] = 0             # only the picture that is thrown, not the two beside it
        if w.max() < .01:
            break
        Y += (m - Y) * w[..., None].astype("f4")
    return Y


def soft(D, time_):
    """pushes (pictures, points, 3): each lasts one picture longer on both sides and fades in and out"""
    b, a, n = time_
    for _ in range(n):
        C = np.stack([D[b], D, D[a]])
        k = np.linalg.norm(C, axis=3).argmax(0)
        D = np.take_along_axis(C, k[None, ..., None], 0)[0]
    for _ in range(n):
        D = .25 * D[b] + .5 * D + .25 * D[a]
    return D


def stood(p, i, L):
    """who only stands: the settled coat gets the same last look as in a walk (crumples ironed, layers in their order at the pocket)"""
    f = f"{STEPS}/{i}_coatcloth.pkl"
    if p.get("seed") == 101 or not os.path.exists(f):
        return L
    S, R, _ = pickle.load(open(f, "rb"))
    Z = form.stand(p)
    Xs, Ws, T = np.asarray(R["X"], float), np.asarray(R["W"], float), np.asarray(S["tri"], np.int64)[:, :3]
    Y, out = sew.iron(Xs, T), []
    P = [form.pose(Z, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23]) for q in L]
    for q, x in zip(L, P):
        if q.get("net") == "coat":
            near = Ws[:, ARMS].sum(1) < .5 if q.get("hangs") == "body" else None
            x = Hung(Xs, Ws, T, x, np.asarray(q["W"], float)[:, :23], only=near).at(Y)
        out.append(x[None].astype("f4") if q.get("net") in ("coat", "legs") else None)
    out_of(p, four(Z)[None], Z, L, out, None, (np.zeros(1, int), np.zeros(1, int), 1), swing=False)
    if not all(y is None or np.isfinite(y).all() for y in out):
        raise ValueError("not finite")
    return [q if y is None else dict(q, V=form.unpose(Z, np.asarray(y[0], float), np.asarray(q["W"], float)[:, :23]).astype("f4")) for q, y in zip(L, out)]


def seen_from(H, o, cell=.008):
    """points of a hand as seen from the body: per cell of 8 mm the innermost one.  (tree of the cells, depth along o, side direction)"""
    e = np.array([-o[1], o[0], 0.])
    c = np.stack([H @ e, H[:, 2]], 1)
    k, j = np.unique(np.floor(c / cell).astype(int), axis=0, return_inverse=True)
    lo = np.full(len(k), 9e9)
    np.minimum.at(lo, j.ravel(), H @ o)
    return cKDTree((k + .5) * cell), lo, e


def press(x, eye, o, gap, most=.11):
    """cloth between body and hand goes in where the hand is, softly round it"""
    tr, lo, e = eye
    d, i = tr.query(np.stack([x @ e, x[:, 2]], 1), k=5)
    need = x @ o - lo[i].min(1) + gap
    w = 1 - ss(d[:, 0], .010, .055)
    return x - (np.where((need > 0) & (need < most), need, 0) * w)[:, None] * o


def out_of(p, M, Z, L, out, frames, time_, swing=True):
    """last look at the drawn coat: a free hand presses the skirt in, the coat stays outside sweater, trousers and hanging scarf"""
    from people import body as B0
    from crowd2 import hands
    names = ("Left", "Right")
    kind = dict(zip(names, p.get("hands") or ("", "")))
    sides, free = [n for n in names if kind[n] == "pocket"], [n for n in names if kind[n] != "pocket" and swing]      # who stands was sewn with the hands where they are
    coat_ = [k for k, q in enumerate(L) if q.get("net") == "coat" and out[k] is not None]
    if not coat_ or p.get("seed") == 101:
        return
    tri = lambda Q: np.concatenate([np.asarray(Q)[:, :3], np.asarray(Q)[:, [0, 2, 3]]])
    legs = [k for k, q in enumerate(L) if q.get("net") == "legs" and out[k] is not None]
    low = [k for k in legs if len(L[k]["V"]) > 1200] + [k for k, q in enumerate(L) if len(q["V"]) > 1200 and q["mat"] in ("clothes_knit", "clothes_shirt")]
    sc = [k for k, q in enumerate(L) if q["mat"] == "clothes_scarf"] if p.get("scarf") == "hanging" else []
    sk, ask = B0.skeleton(p), np.arange(len(M)) if frames is None else np.asarray(frames)
    A = four(M)[ask] @ np.linalg.inv(four(Z))
    rest = lambda q: (form.pose(Z, np.asarray(q["V"], float), np.asarray(q["W"], float)[:, :23]), np.asarray(q["W"], float)[:, :23])
    rest_ = {k: rest(L[k]) for k in low + sc if out[k] is None}
    T = {k: tri(L[k]["Q"]) for k in low + sc}
    main = max(coat_, key=lambda k: len(L[k]["V"]))
    trunk = {k: np.asarray(L[k]["W"], float)[:, ARMS].sum(1) < .3 for k in coat_}
    H = {}
    for n in free:
        h = hands.hand_mesh(p, -1 if n == "Left" else 1, kind[n])
        H[n] = [rest(q) for q in (h if isinstance(h, list) else [h])]
    at = lambda M_, n, b: M_[J[n + b], :3, :3] @ sk[J[n + b]] + M_[J[n + b], :3, 3]
    tips = []                                                               # the end of a wrist inside its pocket
    for q in L:
        if str(q["mat"]).startswith("hands") and q.get("tint") == "skin" and sides:
            x, w = rest(q)
            n = max(names, key=lambda n: w[:, [J[n + "Hand"], J[n + "ForeArm"]]].sum())
            if n in sides:
                a, e = at(four(Z), n, "Hand"), at(four(Z), n, "ForeArm")
                u = (x - a) @ (a - e) / np.linalg.norm(a - e)
                m = u > u.max() - .024
                tips.append((n, x[m], w[m]))
    late = []
    give = []                                                               # sweater, shirt: where a hand presses the coat in they give way with it
    for k, q in enumerate(L):
        if q["mat"] in ("clothes_knit", "clothes_shirt", "clothes_shirtbutton") and out[k] is None:
            x, w = rest(q)
            give.append((k, w[:, ARMS].sum(1) < .3))
            out[k] = np.stack([form.pose(a_[:, :3], x, w) for a_ in A]).astype("f4")
    fringe = []                                                             # threads and ends of a hanging scarf stay behind the coat
    for k in sc:
        if out[k] is None:
            x, w = rest_[k]
            fringe.append(k)
            out[k] = np.stack([form.pose(a_[:, :3], x, w) for a_ in A]).astype("f4")
    Tm = tri(L[main]["Q"])
    moved, seen = set(), []

    def press_in(f, eyes):
        for n, a, o, eye in eyes:
            for k in coat_ + legs:
                y = out[k][f]
                m = np.flatnonzero((np.linalg.norm(y - a, axis=1) < .27) & (trunk[k] if k in trunk else True))
                if len(m):
                    y[m] = press(np.asarray(y[m], float), eye, o, .006 if k in trunk else .014)
            for k, on in give:
                y = out[k][f]
                m = np.flatnonzero((np.linalg.norm(y - a, axis=1) < .27) & on)
                if len(m):
                    x = press(np.asarray(y[m], float), eye, o, .012)
                    if np.abs(x - y[m]).max() > 1e-4:
                        moved.add(k)
                    y[m] = x

    gap_, deep = (.012, .12) if swing else (.003, .03)
    hand_ = {k: out[k].copy() for k in coat_ + legs + [k for k, _ in give]} if free else {}
    for f in range(len(ask)):
        M_ = four(M[ask[f]])
        hip = M_[J["Hips"], :3, :3] @ sk[J["Hips"]] + M_[J["Hips"], :3, 3]
        eyes = []
        for n in free:
            a = at(M_, n, "Hand")
            o = a - hip; o[2] = 0
            r = np.linalg.norm(o)
            if r > .42 or a[2] > hip[2] + .22:                              # far from the clothes
                continue
            o /= r + 1e-9
            h = np.concatenate([form.pose(A[f][:, :3], *z) for z in H[n]])
            eyes.append((n, a, o, seen_from(h, o)))
        press_in(f, eyes)
        seen.append((M_, hip, eyes))
    for k, y in hand_.items():
        m = np.flatnonzero((np.abs(out[k] - y).max(2) > 1e-5).any(0))
        if len(m) and len(y) > 1:
            out[k][:, m] = y[:, m] + soft(out[k][:, m] - y[:, m], time_)
    for f, (M_, hip, eyes) in enumerate(seen):
        if hand_:                                                           # what the fading has left over
            press_in(f, eyes)
        G, N = [], []
        for k in low + sc:
            x = np.asarray(out[k][f], float) if out[k] is not None else form.pose(A[f][:, :3], *rest_[k])
            G.append(x); N.append(sew.normals(x, T[k]))
        G, N = np.concatenate(G), np.concatenate(N)
        c = np.stack([at(M_, n, "Hand") for n in sides]) if sides else np.zeros((0, 3))
        tr = cKDTree(G)
        for k in coat_:
            y = out[k][f]
            by = np.linalg.norm(y[:, None] - c, axis=2).min(1) < .22 if sides else np.zeros(len(y), bool)
            m = np.flatnonzero(by | (trunk[k] & (len(y) > 800) & swing))
            if not len(m):
                continue
            x, by = np.asarray(y[m], float), by[m]
            for _ in range(2):
                dd, ii = tr.query(x, k=4, workers=4)
                n = N[ii].mean(1); ln = np.linalg.norm(n, axis=1); n /= ln[:, None] + 1e-9
                z = np.einsum("nkc,nkc->nk", x[:, None] - G[ii], N[ii]).mean(1)
                x += n * np.where(by & (z < gap_) & (z > -deep) & (dd[:, 0] < deep), gap_ - z, np.where((ln > .6) & (z < .004) & (z > -.035) & (dd[:, 0] < .035), .004 - z, 0))[:, None]
            y[m] = x
        for n, a, o, eye in eyes:
            for k in fringe:
                y = out[k][f]
                m = np.flatnonzero(np.linalg.norm(y - a, axis=1) < .27)
                if len(m):
                    y[m] = press(np.asarray(y[m], float), eye, o, .013)
        if fringe or sides:
            y = np.asarray(out[main][f], float)
            nm, j = sew.normals(y, Tm), np.flatnonzero(trunk[main])
            tm = cKDTree(y[j])
        if sides:                                                           # at the pocket sweater and trousers lie under the coat, never through it
            for k in [k for k, _ in give] + legs:
                m = np.flatnonzero(np.linalg.norm(out[k][f][:, None] - c, axis=2).min(1) < .20)
                if not len(m):
                    continue
                x = np.asarray(out[k][f][m], float)
                dd, ii = tm.query(x, k=3, workers=4)
                n = nm[j[ii]].mean(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
                z = np.einsum("nkc,nkc->nk", x[:, None] - y[j[ii]], nm[j[ii]]).max(1)
                w = np.where((dd[:, 0] < .05) & (z > -.007) & (z < .06), z + .007, 0) * (1 - ss(dd[:, 0], .03, .05))
                if w.max() > 1e-4:
                    moved.add(k)
                    out[k][f][m] = x - n * w[:, None]
        if p.get("seed") in NAPE:                                           # below the collar at the back nothing of the sweater comes through
            y = np.asarray(out[main][f], float); j_ = np.flatnonzero(trunk[main]); n_ = sew.normals(y, Tm); t_ = cKDTree(y[j_])
            bk = -(M_[J["Spine2"] if "Spine2" in J else J["Spine1"], :3, :3] @ np.array([0, 1., 0]))
            for k in [k for k, _ in give]:
                x = np.asarray(out[k][f], float)
                dd, ii = t_.query(x, k=3, workers=4)
                n = n_[j_[ii]].mean(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
                z = np.einsum("nkc,nkc->nk", x[:, None] - y[j_[ii]], n_[j_[ii]]).max(1)
                w = np.where((n @ bk > .25) & (z > -.008) & (z < .05), z + .008, 0) * (1 - ss(dd[:, 0], .025, .045))
                if w.max() > 1e-4:
                    moved.add(k)
                    out[k][f] = x - n * w[:, None]
        if fringe:
            for k in fringe:
                x = np.asarray(out[k][f], float)
                dd, ii = tm.query(x, k=3, workers=4)
                n = nm[j[ii]].mean(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
                z = np.einsum("nkc,nc->nk", x[:, None] - y[j[ii]], n).mean(1)
                out[k][f] = x - n * (np.where((dd[:, 0] < .022) & (z > -.004) & (z < .03), z + .004, 0) * (1 - ss(dd[:, 0], .014, .022)))[:, None]
        for n, x, w in tips:                                                # the pocket lies over the hand
            h = form.pose(A[f][:, :3], x, w)
            o = h.mean(0) - hip; o[2] = 0; o /= np.linalg.norm(o) + 1e-9
            eye = seen_from(h, -o)
            for k in coat_:
                y = out[k][f]
                m = np.flatnonzero((np.linalg.norm(y - h.mean(0), axis=1) < .12) & trunk[k])
                if len(m):
                    y[m] = press(np.asarray(y[m], float), eye, -o, .004, .012)   # only a little: more would fold the edge of the front open
        for n, a, o, eye in eyes:                                           # is a finger still behind the cloth?
            y = out[main][f][trunk[main]]
            y = y[np.linalg.norm(y - a, axis=1) < .2]
            if len(y):
                d, i_ = eye[0].query(np.stack([y @ eye[2], y[:, 2]], 1))
                z = y @ o - eye[1][i_]
                z = np.where((d < .006) & (z < .11), z, 0)
                late.append((float(z.max()), f, n, int((z > .005).sum())))
    for k, _ in give:
        if k not in moved:                                                  # never touched: carried by the body as before
            out[k] = None
    if free:
        bad = sorted([q for q in late if q[0] > .005], reverse=True)
        print(f"   hands and coat: at most {max([q[0] for q in late] + [0]) * 1e3:.0f} mm of a hand left behind the cloth" + (f", more than 5 mm in {len(bad)} of {len(ask)} pictures: " + ", ".join(f"{q[1]} {q[2]} {q[0] * 1e3:.0f} mm {q[3]} points" for q in bad[:8]) if bad else ""), flush=True)


if __name__ == "__main__":
    from crowd2 import cast2, clothes, peek
    from PIL import Image
    gait_walk, DIR = walk, "/root/worlds/cache/crowd2/walk_test"              # own folder: the runs of people keep theirs
    o = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
    n, yaws = int(o.get("frames", 5)), [float(x) for x in o.get("yaw", "180,20").split(",")]
    for i in [a for a in sys.argv[1:] if "=" not in a]:
        p = dict(cast2.CAST[i])
        if o.get("want"):
            p.update(p["want"]); clothes.name = lambda q, i=i: i + "w"
        L = clothes.dress(p)
        d = np.load(f"/root/worlds/cache/people/cloth_in/{i}.npz")
        M, loop = d["M"], bool(d["looped"])
        fr = np.arange(len(M)) if loop else np.arange(60, len(M), 3)
        pick = np.array([float(x) for x in o["at"].split(",")]) * (60 if loop else 20) if o.get("at") else np.linspace(0, len(fr), n, endpoint=False)
        pick = np.clip(pick.astype(int), 0, len(fr) - 1); t0 = time.time()
        Y = gait_walk(p, i, M, float(d["v"]), loop, L, clothes.sig(p), None if loop else fr, only=pick)
        fr = fr[pick]
        print(f"   handed out in {time.time() - t0:.0f} s", flush=True)
        A = (four(M)[fr] @ np.linalg.inv(four(form.stand(p))))[:, :, :3]
        from crowd2 import hands
        for s, k in zip((-1, 1), p["hands"]):
            if k != "pocket":
                h = hands.hand_mesh(p, s, k); h = h if isinstance(h, list) else [h]
                for q in h:
                    L.append(clothes.hide(p, dict(q, tint="skin"))); Y.append(None)
        P = []
        for q, y in zip(L, Y):
            if q.get("show", True) is False:
                continue
            W = np.asarray(q["W"], float)[:, :23]
            c = np.asarray(q["col"], float); c = np.broadcast_to(c, (len(q["V"]), c.shape[-1]))[:, :3]
            c = np.clip(c * 2.2, .02, .8)
            if q.get("tint") == "skin":
                sk_ = (c[:, 0] > c[:, 2] * 1.35)[:, None]                     # what is painted like the coat is shown like the coat
                c = np.where(sk_, c * .3 + np.array([.8, .1, .05]) * .7, c)
            P.append((form.pose(form.stand(p), np.asarray(q["V"], float), W), W, np.asarray(q["Q"], int), c, y))
        rows = []
        for yaw in yaws:
            r = []
            for f in range(len(fr)):
                D = [(np.asarray(y[f], float) if y is not None else form.pose(A[f], X, W), Q, c) for X, W, Q, c, y in P]
                mid = form.pose(A[f], np.array([[0, 0, 1.0]]), np.eye(23)[[0]])[0]
                D = [(X - np.r_[mid[:2], 0], Q, c) for X, Q, c in D]
                peek.show("_g" + i, D, yaws=(yaw,), px=float(o.get("px", 560)), box=(-.5, .5, float(o.get("z0", -.05)), float(o.get("z1", 1.6))))
                r.append(np.asarray(Image.open(f"/root/worlds/out/crowd2/_g{i}.jpg")))
            rows.append(np.concatenate(r, 1))
        Image.fromarray(np.concatenate(rows, 0)).save(f"/root/worlds/out/crowd2/gait_{i}.jpg", quality=90)
        print("GAIT", i, len(M), loop, float(d["v"]), flush=True)
