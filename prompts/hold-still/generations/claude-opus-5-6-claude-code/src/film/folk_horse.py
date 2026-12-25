"""The horse, plain numpy. Mesh and skeleton 'Horse Rig' by CreativeMachine (CC-BY), posed here. Metres, rest pose faces -Y, x>0 = its left, hooves on z=0, withers about 1.57 m."""
import numpy as np, os
from folk_human import E, axang, unit, islands
_all = {}; _c = _all.setdefault("old", {}); KIND = "old"
# builds: leg = thickness of the legs against LEAN below, neck and trunk = width against the stocky model, tuck = metres the belly is drawn up towards the flank, relief = strength of the muscles, head = size
KINDS = dict(old=None, lean=dict(leg=1., neck=.80, trunk=.93, tuck=.07, relief=.75, head=.95), slim=dict(leg=.95, neck=.73, trunk=.89, tuck=.09, relief=.9, head=.93), mid=dict(leg=1.04, neck=.85, trunk=.97, tuck=.05, relief=.7, head=.97), stout=dict(leg=1.09, neck=.91, trunk=1.01, tuck=.03, relief=.65, head=1.))
# height over the ground, width from the front, depth from the side (cm) of the leg of a riding horse
LEAN = dict(F=np.array([(0, 12.2, 14.0), (.02, 12.0, 13.5), (.06, 10.4, 12.2), (.09, 8.4, 9.8), (.115, 6.9, 8.4), (.14, 6.4, 8.2), (.19, 8.4, 10.4), (.23, 7.6, 9.6), (.28, 6.3, 8.3), (.35, 6.1, 8.1), (.41, 6.8, 8.6), (.46, 9.4, 10.2), (.50, 11.0, 11.7), (.54, 10.2, 11.5), (.58, 8.7, 11.2), (.64, 9.3, 12.8), (.70, 11.6, 15.8), (.76, 14.0, 19.8), (.82, 15.4, 24.8), (.90, 13.2, 35.7)]),
            H=np.array([(0, 11.6, 14.5), (.02, 11.4, 14.2), (.06, 10.0, 12.8), (.09, 8.1, 10.2), (.115, 6.6, 8.7), (.14, 6.3, 8.6), (.19, 8.3, 10.7), (.23, 7.3, 10.1), (.28, 6.1, 8.9), (.35, 6.1, 8.9), (.41, 6.8, 9.3), (.46, 8.3, 10.6), (.52, 10.9, 14.4), (.56, 10.7, 16.0), (.60, 9.8, 16.1), (.66, 9.6, 16.6), (.72, 12.2, 19.6), (.78, 15.8, 24.6), (.84, 18.8, 29.2), (.92, 20.4, 35.0)]))


def use(kind="old"):
    """from now on every function works with this build of horse"""
    global _c, KIND
    KIND = kind; _c = _all.setdefault(kind, {})
    import sys
    T = sys.modules.get("folk_tack")
    if T and T._t.get("kind") != kind: T._t.clear(); T._t["kind"] = kind


def solve(f, x, it=14):
    """small damped Gauss-Newton with numeric slopes"""
    r = f(x); lam = 1e-2; c = r @ r
    for _ in range(it):
        J = np.stack([(f(x + d) - r) / 1e-4 for d in np.eye(len(x)) * 1e-4], 1); A, g = J.T @ J, J.T @ r
        for _ in range(6):
            dx = -np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-6), g); r2 = f(x + dx); c2 = r2 @ r2
            if c2 < c: lam = max(lam * .3, 1e-7); break
            lam *= 5
        else: break
        done = c - c2 < 1e-6 * c; x, r, c = x + dx, r2, c2
        if done: break
    return x
#        short names for the bones we turn
B = dict(rib=3, sad=4, rump=5, tail1=6, tail2=7, n1=18, n2=19, n3=20, n4=21, head=22, scL=23, huL=24, raL=25, caL=26, paL=27, hoL=28, scR=30, huR=31, raR=32, caR=33, paR=34, hoR=35, feL=8, tiL=9, cbL=10, pbL=11, hbL=12, feR=13, tiR=14, cbR=15, pbR=16, hbR=17)
LEG = {"FL": ("scL", "huL", "raL", "caL", "paL", "hoL"), "FR": ("scR", "huR", "raR", "caR", "paR", "hoR"), "HL": ("feL", "tiL", "cbL", "pbL", "hbL"), "HR": ("feR", "tiR", "cbR", "pbR", "hbR")}


def heavier(v, h, W):
    """the army horse of 1913 is stockier than the model: thicker neck, bigger head, wide chest, ordinary barrel"""
    s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); q = v.copy(); y, z = v[:, 1], v[:, 2]; up = s(.62, .95, z); q[:, 0] *= 1 + up * (-.05 + .16 * s(-.25, -.60, y)); nk = W[:, 18:22].sum(1); hd = W[:, 22]; C = h[[18, 19, 20, 21, 22]]; best = np.full(len(v), 9.); foot = np.zeros_like(v)
    for a, b in zip(C[:-1], C[1:]): t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]; p = a + (b - a) * t; d = np.linalg.norm(v - p, axis=1); m = d < best; best[m] = d[m]; foot[m] = p[m]
    q += (v - foot) * [.10, .17, .17] * nk[:, None]; q += (v - h[22]) * [.03, .075, .075] * hd[:, None]; return q


def lean(v, h, W, part, blur, P):
    """riding horse instead of draft horse: thin dry legs, slim neck, drawn-up belly. v already sewn and in metres"""
    s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); q = v.copy(); z = v[:, 2]; up = [B[x] for l in LEG.values() for x in l[:2]]; leg = W[:, [B[x] for l in LEG.values() for x in l[1:]]].sum(1); leg[part == 1] = 1; low = np.where(z < .78, 1., np.where(z > .93, 0., 1 - s(.78, .93, z))) * np.clip(leg * 1.4, 0, 1)
    for f, T in LEAN.items():
        for sg in (1, -1):
            m = (z < .95) & (v[:, 0] * sg > 0) & ((v[:, 1] < -.1) if f == "F" else (v[:, 1] > .1)) & ((leg > .3) | (z < .75)); i = np.flatnonzero(m); g = np.arange(.0, .96, .015); C = []
            for zz in g: k = i[np.abs(z[i] - zz) < .014]; k = k if len(k) > 5 else i[np.argsort(np.abs(z[i] - zz))[:12]]; a, b = v[k][:, :2].min(0), v[k][:, :2].max(0); C.append([*(a + b) / 2, *(b - a)])
            C = np.array(C)
            for _ in range(2): C[1:-1] = C[1:-1] * .5 + (C[2:] + C[:-2]) * .25
            c = np.stack([np.interp(z[i], g, C[:, j]) for j in range(4)], 1); fx = np.interp(z[i], T[:, 0], T[:, 1]) * .01 * P["leg"] / c[:, 2]; fy = np.interp(z[i], T[:, 0], T[:, 2]) * .01 * P["leg"] / c[:, 3]; k = low[i]
            q[i, 0] = c[:, 0] + (v[i, 0] - c[:, 0]) * (1 + (np.clip(fx, .5, 1.1) - 1) * k); q[i, 1] = c[:, 1] + (v[i, 1] - c[:, 1]) * (1 + (np.clip(fy, .55, 1.1) - 1) * k)
    D = q - v; r = v.copy(); nk = W[:, 18:22].sum(1); hd = W[:, 22]; tr = W[:, [0, 1, 2, 3, 4, 5]].sum(1); y = v[:, 1]; Cn = h[[18, 19, 20, 21, 22]]; best = np.full(len(v), 9.); foot = np.zeros_like(v)
    for a, b in zip(Cn[:-1], Cn[1:]): t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]; p = a + (b - a) * t; d = np.linalg.norm(v - p, axis=1); m = d < best; best[m] = d[m]; foot[m] = p[m]
    r += (v - foot) * (np.array([P["neck"], P["neck"] * .5 + .5, P["neck"] * .5 + .5]) - 1) * nk[:, None]; body = np.clip(1 - nk - hd - np.clip(leg - W[:, up].sum(1), 0, 1), 0, 1) * s(.80, 1.0, z); r[:, 0] += v[:, 0] * (P["trunk"] - 1) * body; und = np.clip((1.22 - z) / .34, 0, 1) * tr; r[:, 2] += P["tuck"] * und * (.25 + .75 * s(-.25, .20, y)) * s(-.45, -.25, y); r += (v - h[22]) * (P["head"] - 1) * hd[:, None]; E_ = r - v; E_[part == 1] = 0; E_ = blur(E_, 18, np.where(part == 1, 0, .5)); return v + D + E_


def brisket(v, F, part, blur):
    """between the forelegs the skin of the model lies in torn folds: smooth it where it looks down or inwards"""
    for it in (8, 6):
        fn = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); nn = np.zeros_like(v)
        for q in range(3): np.add.at(nn, F[:, q], fn)
        nn = unit(blur(unit(nn), 3, np.full(len(v), .5))); x, y, z = v.T; c = lambda a: np.clip(a, 0, 1)
        k = c((.90 - z) / .06) * c((z - .64) / .08) * c((.21 - np.abs(x)) / .04) * c((y + .95) / .06) * c((-.32 - y) / .08) * c((np.maximum(-nn[:, 2], -nn[:, 0] * np.sign(x)) + .10) / .35) * (part == 0); v = blur(v, it, .6 * blur(k[:, None], 2, np.full(len(v), .5))[:, 0])
    return v


def base():
    if "b" in _c: return _c["b"]
    d = np.load("/root/work/holdstill/folk/out/horse_raw.npz"); v, h, t = d["v"].astype(float), d["h"].astype(float), d["t"].astype(float); hL, hR = (h[28] + h[12]) / 2, (h[35] + h[17]) / 2; left = unit((hL - hR) * [1, 1, 0]); fwd = np.cross(left, [0, 0, 1.]); o = (hL + hR) / 2; o[2] = v[:, 2].min()
    if (h[22] - h[6]) @ fwd < 0: fwd = -fwd
    M = np.stack([left, -fwd, [0, 0, 1.]]); f = lambda p: (p - o) @ M.T
    v, h, t = f(v), f(h), f(t); y = v[:, 1]; wz = v[(np.abs(v[:, 0]) < .3) & (np.abs(y - h[18][1] - 1.0) < 1.2)][:, 2].max(); k = 1.57 / 10.25 * .877; v, h, t = v * k, h * k, t * k
    par = d["par"].tolist(); W = d["w"].astype(np.float32); W /= W.sum(1, keepdims=True); F = d["f"]; part = np.zeros(len(v), int); part[F[d["s"] == 1].ravel()] = 1
    key = np.round(np.c_[v, part * 9.] * 5000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); n = len(first); cnt = np.bincount(inv, minlength=n)          # the file is cut along its texture seams: sew it together
    W = np.stack([np.bincount(inv, W[:, j], n) for j in range(W.shape[1])], 1) / cnt[:, None]; v = v[first]; part = part[first]; mat = d["s"]; F = inv[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, mat = F[ok], mat[ok]
    if np.linalg.det(M) < 0: F = F[:, ::-1]
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); W0 = W.copy(); soft = np.clip((v[:, 2] - .50) / .25, 0, 1) * np.clip((v[:, 1] - h[22][1] - .10) / .12, 0, 1)          # neck, chest, belly and rump: soft joints; legs and head stay crisp
    def blur(W, it, k):
        ei, ej = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; deg = np.bincount(ei, minlength=n)[:, None]
        for _ in range(it): W = W + k[:, None] * (np.stack([np.bincount(ei, W[ej, j], n) for j in range(W.shape[1])], 1) / np.maximum(deg, 1) - W)
        return W
    v0 = v.copy(); q = heavier(v, h, W0); D = q - v; D[part == 1] = 0; D = blur(D, 25, np.where(part == 1, 0, .5)); v = v + D
    fn_ = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); nn_ = np.zeros_like(v)
    for q in range(3): np.add.at(nn_, F[:, q], fn_)
    nn_ = unit(nn_); one_ = np.where(part == 1, 0, .5); S_ = blur(v, 12, one_); g_ = ((v - S_) * nn_).sum(1); g_ -= blur(g_[:, None], 70, one_)[:, 0]; trunk = W0[:, [0, 1, 2, 3, 4, 5, 18, 19, 20, 21, 23, 24, 30, 31, 8, 13]].sum(1); g_ = g_ * np.clip(trunk * 1.2 - .1, 0, 1) * (KINDS[KIND]["relief"] * (1 - .55 * W0[:, 18:22].sum(1)) if KINDS[KIND] else 1.15) + g_ * np.clip(1 - trunk, 0, 1) * .45; g_[part == 1] = 0; g_ = np.clip(g_, -.013, .010); g_ = blur(g_[:, None], 2, one_)[:, 0]; v = v + nn_ * g_[:, None]; v = lean(v, h, W0, part, blur, KINDS[KIND]) if KINDS[KIND] else v; v = brisket(v, F, part, blur) if KINDS[KIND] and not os.environ.get("FOLK_TORN") else v; D = v - v0; _c["cut"] = float(np.abs(g_).max())      # muscles, elbows and folds of the chest a little stronger than on the model
    _c["warp"] = lambda p: p + D[((v0 - p) ** 2).sum(1).argmin()]
    W = blur(W, 60, soft * .6); W = blur(W, 4, np.full(n, .5)); W = (W / W.sum(1, keepdims=True)).astype(np.float32); isl = islands(n, F); ids, ni = np.unique(isl, return_counts=True); fn = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); nn = np.zeros_like(v)
    for q in range(3): np.add.at(nn, F[:, q], fn)
    _c["b"] = dict(v=v, F=F, W=W, h=h, t=t, par=par, part=part, mat=mat, isl=isl, ids=ids, n=ni, nn=unit(nn), det=np.linalg.det(M)); return _c["b"]


class Horse:
    def __init__(s, size=1.0): s.b = base(); s.size = size; s.L = [np.eye(3)] * len(s.b["h"]); s.root = np.zeros(3); s.R0 = np.eye(3); s.fk()

    def fk(s, only=None):
        h, par = s.b["h"], s.b["par"]; n = len(h)
        if only is None: s.G = [None] * n; s.P = np.zeros((n, 3))
        for i in (range(n) if only is None else only):
            p = par[i]
            if p < 0: s.G[i] = s.R0 @ s.L[i]; s.P[i] = h[i] + s.root
            else: s.G[i] = s.G[p] @ s.L[i]; s.P[i] = s.G[p] @ (h[i] - h[p]) + s.P[p]
        return s

    def set(s, **kw):
        s.L = list(s.L)
        for n, m in kw.items(): s.L[B[n]] = m if hasattr(m, "shape") else E(*m)
        return s.fk()

    def hoof(s, leg):
        """middle of the ground face of a hoof now"""
        i = B[LEG[leg][-1]]; h, t = s.b["h"][i], s.b["t"][i]; c = s.sole(leg); return s.G[i] @ (c - h) + s.P[i], s.G[i]

    def sole(s, leg):
        k = "sole" + leg
        if k not in _c:
            v = s.b["v"]; i = B[LEG[leg][-1]]; m = (s.b["W"][:, i] > .8) & (v[:, 2] < .012); _c[k] = np.array([v[m, 0].mean(), v[m, 1].mean(), 0.])
        return _c[k]

    def plant(s, leg, at, ground=0., tilt=np.eye(3), lift=0., bend=None):
        """turn the joints of one leg a little until the sole stands flat at `at` (x, y in the horse's own frame)"""
        ch = [B[n] for n in LEG[leg]]; front = leg[0] == "F"; L0 = [s.L[i] for i in ch]; tg = np.array([at[0], at[1], ground + lift])
        soft = np.array([7, 7, 4, 9, 5, 5.]) if front else np.array([3, 6, 5, 6, 6.]); side = np.array([20, 20, 5, 30, 20, 20.]) if front else np.array([4, 30, 20, 20, 20.]); n = len(ch); want = np.zeros(n) if bend is None else np.asarray(bend, float)
        def go(q):
            for i, l0, a, b_ in zip(ch, L0, q[:n], q[n:]): s.L[i] = l0 @ E(a, b_)
            s.fk(ch); p, G = s.hoof(leg); return p, G
        def f(q): p, G = go(q); return np.concatenate([(p - tg) * 900, (G @ tilt.T - np.eye(3)).ravel() * 25, (q[:n] - want) * soft * .06, q[n:] * side * .06])
        s.L = list(s.L); x = solve(f, np.zeros(2 * n)); go(x); s.fk(); return float(np.linalg.norm(s.hoof(leg)[0] - tg))

    def mats(s): return np.stack([np.c_[g, p - g @ j] for g, p, j in zip(s.G, s.P, s.b["h"])])

    def skin(s, v, W): q = np.einsum("nb,bij->nij", W, s.mats()); return (np.einsum("nij,nj->ni", q[..., :3], v) + q[..., 3]) * s.size

    def points(s): return s.skin(s.b["v"], s.b["W"])


# ---- coat: colours at every point, worked out in the rest pose ---------------------------------------------------
def fbm(p, s, seed=0):
    r = np.random.default_rng(seed); o = np.zeros(len(p))
    for i in range(14): d = unit(r.normal(size=3)); f = s * r.uniform(.5, 2.2); o += np.sin(p @ d * f * 6.28 + r.uniform(0, 6.28) + 1.3 * np.sin(p @ unit(r.normal(size=3)) * f * 4.1)) / 14 ** .5
    return o


def head_frame():
    """poll, muzzle, axis of the head in the rest pose"""
    b = base(); m = b["W"][:, 22] > .5; v = b["v"]; hi = v[m]; muz = hi[hi[:, 1] < np.quantile(hi[:, 1], .06)].mean(0); poll = b["h"][22].copy(); poll[0] = muz[0] = 0; return poll, muz, unit(muz - poll)


def coat(kind="bay", socks=None, blaze=None, seed=0):
    """(n, 3) colours + (n) shine. kind bay, dark, black, brown; socks {leg: height in m}; blaze None, 'star', 'strip', 'blaze'"""
    b = base(); v, nn = b["v"], b["nn"]; r = np.random.default_rng(seed); C = {"bay": ((.036, .0145, .0070), (.008, .0065, .0055)), "brown": ((.021, .0105, .0062), (.0075, .006, .005)), "dark": ((.0130, .0080, .0055), (.0065, .0055, .005)), "black": ((.0085, .0070, .0062), (.0055, .005, .0048))}[kind]; body, dark = np.array(C[0]), np.array(C[1])
    poll, muz, ax = head_frame(); al = (v - poll) @ ax / np.linalg.norm(muz - poll); hd = b["W"][:, 22] > .5; z = v[:, 2]; n1 = fbm(v, 2.2, seed); n2 = fbm(v, 9., seed + 1); k = np.clip((.80 - z + .06 * n1) / .26, 0, 1) * (~hd); k = np.maximum(k, np.where(hd, np.clip((al - .78 + .03 * n2) / .2, 0, 1) * .85, 0)); k = np.maximum(k, np.clip((b["W"][:, 6] + b["W"][:, 7]) * 1.2, 0, 1))
    c = body * (1 + .16 * n1 + .07 * n2)[:, None] * (1 + .35 * np.clip((1.0 - z) / .35, 0, 1) * np.clip((z - .75) / .1, 0, 1))[:, None]; c = c * (1 - k)[:, None] + dark * k[:, None]; white = np.zeros(len(v)); mark = np.zeros(len(v))
    for l, hgt in (socks or {}).items():
        i = LEG[l]; w = b["W"][:, [B[x] for x in i[-4:]]].sum(1) > .5; white = np.maximum(white, w * np.clip((hgt + .012 - z + .018 * n2) / .032, 0, 1))
    if blaze:
        side = np.abs(v[:, 0]); up = unit(np.cross(ax, [1., 0, 0])); up = up * np.sign(up[2]); fr = np.clip((nn @ up - .25) / .2, 0, 1) * hd; wd = {"star": .032 * np.clip(1 - np.abs(al - .30) / .075, 0, 1) ** .5, "strip": .013 * np.clip((al - .20) / .05, 0, 1) * np.clip((.82 - al) / .10, 0, 1) + .014 * np.clip(1 - np.abs(al - .30) / .09, 0, 1), "blaze": (.021 + .007 * np.sin(al * 9 + seed)) * np.clip((al - .17) / .09, 0, 1) * np.clip((.90 - al) / .16, 0, 1)}[blaze]; mark = fr * np.clip((wd * (1 + .22 * fbm(v, 26., seed + 5)) - side + .006 * n1) / .016 + .45, 0, 1) * np.clip(wd / .010, 0, 1)
    hoof = b["part"] == 1; c = c * (1 - white)[:, None] + np.array((.42, .38, .33)) * (1 - .25 * np.clip((.10 - z) / .1, 0, 1))[:, None] * white[:, None]; hc = np.where((white[:, None] > .5) | (fbm(v, 6, seed + 3) > .6)[:, None], (.30, .25, .20), (.19, .155, .125)); c[hoof] = hc[hoof] * (1 + .15 * np.sin(z[hoof] * 900))[:, None]
    dust = np.clip((.40 - z) / .40, 0, 1) ** 1.6 * np.clip(.55 + .55 * n1, 0, 1) * (~hoof * .24); c = c * (1 - dust)[:, None] + np.array((.21, .145, .095)) * dust[:, None]; return np.clip(c, .002, 1), np.where(hoof, .5, .43 + .32 * dust), hoof, mark


def flow():
    """direction of the hair on the unposed horse"""
    b = base(); v, W = b["v"], b["W"]; poll, muz, ax = head_frame(); hd = W[:, 22:23]; nk = W[:, 18:22].sum(1, keepdims=True); leg = W[:, [i for l in LEG.values() for i in (B[x] for x in l[1:])]].sum(1, keepdims=True); f = hd * ax + nk * np.array([0, .62, -.78]) + leg * np.array([0, .12, -1.]); f = f + np.clip(1 - hd - nk - leg, 0, 1) * np.array([0, .84, -.54]); return unit(f)
