"""A quick look without Blender: the hands posed, gripping and pressed exactly as in the film, on the real stones, in the sun with its shadow. Seconds, on the processor. For shapes and contact, not for skin.
  python hand/peek.py film 23.3,23.6,24.0 [w=960] [row=3] [out=peek]             our own eye at film times (take/path.py)
  python hand/peek.py lays R:3.705,30.29,-20 L:2.715,30.27,10 [t=23.5]            places to try (wrist x, y, turn[, bend]): our own eye, from above, from low, one row each
  python hand/peek.py pool 22.5,23.5,24.0          our own eye over the water with our whole image in it (farm only: needs alien/cache)
  python hand/peek.py view low_R,close_R,out_R,low_L,close_L,out_L,top [touch=1]   the resting hands of rim.json from close by; touch=1 paints what lies on the stone
  python hand/peek.py under R,L [t=3.9]             the raised hand from the palm side in raking light, with its paint: pads, creases, nail edges
writes look/hand/<out>.jpg"""
import math, os, pathlib, sys, time
import numpy as np, cv2
from numba import njit, prange
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT / "take"), str(ROOT / "src")]
import rim as RI
HO, S, A = RI.HO, RI.S, RI.A; SUN = S.unit(A(-.366, -.785, .5)); t0 = time.time()
@njit(fastmath=True, cache=True)
def raster(X, Y, Z, T, W, H, D, I, B, persp):
    """Nearest triangle in every pixel. X, Y in pixels, Z forward; keeps what is already in D (1 / Z, or -Z when not persp)."""
    for f in range(T.shape[0]):
        a, b, c = T[f, 0], T[f, 1], T[f, 2]
        if persp and (Z[a] < .02 or Z[b] < .02 or Z[c] < .02): continue
        x0, x1 = max(0, int(math.ceil(min(X[a], X[b], X[c]) - .5))), min(W - 1, int(math.floor(max(X[a], X[b], X[c]) - .5))); y0, y1 = max(0, int(math.ceil(min(Y[a], Y[b], Y[c]) - .5))), min(H - 1, int(math.floor(max(Y[a], Y[b], Y[c]) - .5)))
        if x0 > x1 or y0 > y1: continue
        d = (Y[b] - Y[c]) * (X[a] - X[c]) + (X[c] - X[b]) * (Y[a] - Y[c])
        if abs(d) < 1e-12: continue
        za, zb, zc = (1 / Z[a], 1 / Z[b], 1 / Z[c]) if persp else (-Z[a], -Z[b], -Z[c])
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((Y[b] - Y[c]) * (x + .5 - X[c]) + (X[c] - X[b]) * (y + .5 - Y[c])) / d; v = ((Y[c] - Y[a]) * (x + .5 - X[c]) + (X[a] - X[c]) * (y + .5 - Y[c])) / d; w = 1 - u - v
                if u < 0 or v < 0 or w < 0: continue
                z = u * za + v * zb + w * zc
                if z > D[y, x]:
                    D[y, x] = z; I[y, x] = f
                    if persp: B[y, x, 0] = u * za / z; B[y, x, 1] = v * zb / z; B[y, x, 2] = w * zc / z
def tris(q): q = q.astype(np.int64); return np.concatenate([q[:, [0, 1, 2]], q[q[:, 2] != q[:, 3]][:, [0, 2, 3]]])
def normals(P, T): n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.stack([sum(np.bincount(T[:, k], n[:, j], len(P)) for k in range(3)) for j in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
class Side:
    """One hand: put(I, world) -> skin points in metres."""
    def __init__(s, n):
        s.n = n; s.f, s.touch, z = RI.flesh(n); s.q = z["skin/q"].astype(np.int64); s.T = tris(s.q if n == "R" else s.q[:, ::-1]); s.start = RI.table()[n]["start"]; a = s.q.ravel(); b = np.roll(s.q, -1, 1).ravel(); m = a != b; s.near = HO.table(a[m], b[m], len(s.f.V)); s.stone = HO.stone(n, HO.which()[0]); s.col = np.full((len(s.f.V), 3), (.21, .135, .10)); s.nv = (S.from_hand(z["nails/v"].astype(float)) * s.touch.F).astype("f4"); s.nw = z["nails/who"]; s.nT = tris(z["nails/q"] if n == "R" else z["nails/q"][:, ::-1]); s.digits = [str(d) for d in z["digits"]]
    def put(s, I, W):
        I = HO.grip(s.touch, I, s.stone, W, s.n, s.start); P = s.f.points(I); R = W[:3, :3]; o = W[:3, 3] * 100; Q = P @ R.T.astype("f4") + o.astype("f4")
        if I["gap"] < 3: Q = HO.pressed(Q, s.near, s.q if s.n == "R" else s.q, s.stone, -1 if s.n == "L" else 1)
        N = np.empty_like(s.nv)
        for i, d in enumerate(s.digits): j = np.where(s.nw == i)[0]; N[j] = s.f.stiff(s.nv[j], I, digit=d)
        s.last = I; return Q * .01, (N @ R.T + o) * .01
class Body:
    """The alien's light copy (alien/cache, only on the farm) in any pose, without its own grey hands."""
    def __init__(s):
        s.parts = []; C = dict(body=(.20, .15, .125), head=(.42, .33, .26), halo_R=(.95, .42, .12), halo_L=(.95, .42, .12))
        for f in ("rest", "head"):
            z = np.load(ROOT / "alien" / "cache" / f"listener_low_{f}.npz", allow_pickle=True); s.bones = [str(b) for b in z["bones"]]
            for n in z["names"]:
                v, i, w, T = z[f"{n}/v"].astype(float), z[f"{n}/i"], z[f"{n}/w"].astype(float), tris(z[f"{n}/q"]); lead = np.array([b[:2] in ("f1", "f2", "t1", "t2") or b[:4] == "hand" for b in s.bones])[i[np.arange(len(v)), w.argmax(1)]] if n == "body" else np.zeros(len(v), bool); s.parts.append((v, i, w, T[~lead[T].all(1)], np.full((len(v), 3), C[str(n)])))
    def put(s, M, W):
        B = np.stack([M[b] for b in s.bones]); o = []
        for v, i, w, T, c in s.parts:
            Q = np.zeros_like(v)
            for k in range(i.shape[1]): m = B[i[:, k]]; Q += w[:, k:k + 1] * (np.einsum("nij,nj->ni", m[:, :3, :3], v) + m[:, :3, 3])
            o.append(((Q @ W[:3, :3].T) * .01 + W[:3, 3], T, c, 3))
        return o
def stones():
    """The two stones and the finely made rim near them, as one mesh in metres."""
    P, T, C, n = [], [], [], 0; z, g = np.load(ROOT / "tex" / "walk_stones.npz"), np.load(ROOT / "tex" / "walk_pool.npz")
    for q, k in [(z, k) for k in sorted({q.split("/")[0] for q in z.files if q.startswith("stone_")})] + [(g, "rim_near")]:
        v = q[k + "/co"].astype(float); m = (np.abs(v[:, 0] - 3.17) < 1.1) & (np.abs(v[:, 1] - 30.3) < .8)
        if not m.any(): continue
        t = tris(q[k + "/face"]); t = np.concatenate([t, q[k + "/tri"].astype(np.int64)]) if k + "/tri" in q.files else t; t = t[m[t].any(1)]; u = np.unique(t); r = np.zeros(len(v), np.int64); r[u] = np.arange(len(u)); P.append(v[u]); T.append(r[t] + n); C.append(np.full((len(u), 3), (.52, .44, .35))); n += len(u)
    return np.concatenate(P), np.concatenate(T), np.concatenate(C)
def shoot(parts, cam, f, W, H, touch=False, place=False):
    """parts: (points, triangles, colours, kind) ... cam: 4x4, looks along -Z. Returns a picture."""
    P = np.concatenate([p[0] for p in parts]); own = len(parts); k = np.cumsum([0] + [len(p[0]) for p in parts]); T = np.concatenate([p[1] + k[i] for i, p in enumerate(parts)]); C = np.concatenate([p[2] for p in parts]); N = np.concatenate([p[4] if len(p) > 4 and p[4] is not None else normals(p[0], p[1]) for p in parts]); kind = np.concatenate([np.full(len(p[1]), p[3]) for p in parts])
    q = (P - cam[:3, 3]) @ cam[:3, :3]; z = -q[:, 2]; zz = np.where(np.abs(z) < 1e-6, 1e-6, z); D = np.zeros((H, W)); I = np.full((H, W), -1, np.int64); B = np.zeros((H, W, 3)); raster(W / 2 + f * q[:, 0] / zz, H / 2 - f * q[:, 1] / zz, z, T, W, H, D, I, B, True); hit = I >= 0; t = T[I[hit]]; b = B[hit][:, :, None]; p = (P[t] * b).sum(1); n = (N[t] * b).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); c = (C[t] * b).sum(1); v = S.unit(cam[:3, 3] - p) if False else (cam[:3, 3] - p) / np.linalg.norm(cam[:3, 3] - p, axis=1, keepdims=True); n = np.where((n * v).sum(1, keepdims=True) < -.2, -n, n)
    sx = S.unit(np.cross(A(0, 0, 1), SUN)); sy = np.cross(SUN, sx); M = 2600; a, bb = P @ sx, P @ sy; pa, pb = p @ sx, p @ sy; x0, y0 = pa.min() - .02, pb.min() - .02; s_ = M / max(pa.max() - x0 + .02, pb.max() - y0 + .02, .05); SD = np.full((M, M), -1e9); SI = np.full((M, M), -1, np.int64); raster((a - x0) * s_, (bb - y0) * s_, -(P @ SUN), T, M, M, SD, SI, np.zeros((1, 1, 3)), False)
    bias = .0012 + 1.5 / s_; x, y, zs = (pa - x0) * s_, (pb - y0) * s_, p @ SUN + bias; lit = np.mean([zs > SD[np.clip((y + j).astype(int), 0, M - 1), np.clip((x + i).astype(int), 0, M - 1)] for i in (-1.2, 0, 1.2) for j in (-1.2, 0, 1.2)], 0)
    sun = np.clip(n @ SUN, 0, 1) * lit; sky = .5 + .5 * n[:, 2]; rim_ = (1 - np.clip((n * v).sum(1), 0, 1)) ** 4; col = c * (sun[:, None] * A(3.0, 2.75, 2.4) + sky[:, None] * A(.10, .125, .17) + .035) + (rim_ * .02)[:, None]
    if touch: d = np.full(len(p), 9.0); m = kind[I[hit]] == 1; d[m] = parts_gap(p[m]); col = np.where((d < .035)[:, None], A(.9, .12, .05) * (.25 + .75 * sky[:, None]), np.where((d < .25)[:, None] & m[:, None], A(.8, .65, .08) * (.2 + .8 * sky[:, None]), col))
    o = np.zeros((H, W, 3)) + A(.018, .028, .045); o[hit] = col; o = o / (o + .55) * 1.25; im = (np.clip(o, 0, 1) ** (1 / 2.2) * 255).astype("u1")[:, :, ::-1].copy()
    if not place: return im
    z_ = np.full((H, W), -99.0); z_[hit] = p[:, 2]; return im, z_
_g = {}
def parts_gap(p): return np.minimum(_g["R"].stone.at(p * 100), _g["L"].stone.at(p * 100))
def main():
    a = sys.argv[1:]; what, which = a[0], a[1].split(","); o = dict(x.split("=", 1) for x in a[1:] if "=" in x); W = int(o.get("w", 960)); H = W * 9 // 16 if what in ("film", "pool") else W; which = [] if what == "lays" else which; sides = o.get("side", "RL"); G = _g; G.update({n: Side(n) for n in "RL"}); st = stones(); st = (*st, 0, normals(st[0], st[1])); print(f"loaded {time.time() - t0:.1f} s", flush=True); pics = []
    def both(info, W4):
        o_ = [st]
        for n in sides: P, N = G[n].put(info[n], W4[n]); o_ += [(P, G[n].T, G[n].col, 1), (N, G[n].nT, np.full((len(N), 3), .05), 2)]
        return o_
    def free(name, n, wr, parts):
        sg = 1 if n == "R" else -1; at = wr + A(0, .15, -.01); d = dict(low=(-.85 * sg, .25, .13), close=(-.25 * sg, .28, .85), out=(.8 * sg, .30, .16), front=(-.25 * sg, .9, .22), eye=(-.55 * sg, .30, .60))[name] if name != "top" else (0, .001, 1); at = A(3.17, 30.45, -6.4) if name == "top" else at; e = at + S.unit(A(*d)) * (1.0 if name == "top" else .62); z = S.unit(e - at); x = S.unit(np.cross(A(0, 0, 1) if name != "top" else A(0, 1, 0), z)); c = np.eye(4); c[:3, 0], c[:3, 1], c[:3, 2], c[:3, 3] = x, np.cross(z, x), z, e; return shoot(parts, c, W * (45 if name not in ("low", "out") else 60) / 36, W, H, int(o.get("touch", 0)))
    if what == "pool":                                                                   # our own eye over the water, with the image in it: the body late by twice our height / 4 m/s
        import path; BO = Body(); Wz = -6.5
        def world(t): b = path.body(t); h = math.radians(b["heading"]); M = np.eye(4); M[:2, :2] = [[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]]; M[:3, 3] = b["at"]; I = {}; B_ = S.pose(I, **{k: x for k, x in b["values"].items() if k in S.STAND}); return I, M, B_, b
        for t in map(float, which):
            c = np.array(path.matrix(t), float); k = time.time(); hi = c[2, 3] - Wz; I, M, B_, b = world(t - .13); direct = both({n: I[n] for n in "RL"}, dict(R=M, L=M)); im, z_ = shoot(direct, c, W / 2, W, H, 0, True); m = c.copy(); m[2, :3] *= -1; m[2, 3] = 2 * Wz - c[2, 3]
            I, M, B_, b = world(t - 2 * hi / 4.0); st_ = (st[0], st[1][(st[0][st[1]][:, :, 2] > Wz).all(1)], st[2], 0, st[4]); hands = both(I, dict(R=M, L=M))[1:]; wet = shoot([st_, *hands, *BO.put(B_, M)], m, W / 2, W, H); im = np.where((z_ < Wz)[:, :, None], (wet * .82).astype("u1"), im)
            j = I["R"]; e = [math.degrees(math.acos(np.clip(S.unit(I[n]["S"] - I[n]["E"]) @ S.unit(I[n]["E"] + I[n]["Rf"] @ (I[n]["W0"] - I[n]["E0"]) - I[n]["E"]), -1, 1))) if "S" in I[n] else 0 for n in "RL"]; cv2.putText(im, f"{t:.2f} s  {hi:.2f} m over the water  elbows R {e[0]:.0f} L {e[1]:.0f}", (10, 22), 0, .55, (255, 255, 255), 1, cv2.LINE_AA); pics.append(im); print(f"{t:.2f} s: {time.time() - k:.1f} s", flush=True)
    elif what == "lays":
        import path; t = float(o.get("t", 23.5)); b = path.body(t - .12); h = math.radians(b["heading"]); M = np.eye(4); M[:2, :2] = [[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]]; M[:3, 3] = b["at"]; o["row"] = 3
        for w in a[1:]:
            if "=" in w: continue
            n, c = w.split(":"); c = [float(x) for x in c.split(",")]; _, q, say = RI.fit(n, RI.wish(n, *c)); G[n].start = q["start"]; I = {}; S.pose(I, **RI.values(b["values"], b["at"], b["heading"], sides=n, table_={n: q})); P, N = G[n].put(I[n], M); parts = [st, (P, G[n].T, G[n].col, 1), (N, G[n].nT, np.full((len(N), 3), .05), 2)]
            f_ = shoot(parts, np.array(path.matrix(t), float), W / 2, W, W * 9 // 16, int(o.get("touch", 0))); pad = np.zeros((W, W, 3), "u1"); pad[W * 7 // 32:W * 7 // 32 + f_.shape[0]] = f_; cv2.putText(pad, w, (10, 24), 0, .7, (255, 255, 255), 1, cv2.LINE_AA); pics += [pad, free("close", n, A(*q["hand"]), parts), free("low", n, A(*q["hand"]), parts)]; print(w, say.split("\n")[2], flush=True)
    elif what == "film":
        import path; MO = RI._own("motion")
        def world(t): b = path.body(t); h = math.radians(b["heading"]); M = np.eye(4); M[:2, :2] = [[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]]; M[:3, 3] = b["at"]; I = {}; S.pose(I, **{k: x for k, x in b["values"].items() if k in S.STAND}); return I, M
        for t in map(float, which):
            E = path.eye(t)[0]; info, W4 = {}, {}
            for n in "RL":
                te = t - .25
                for _ in range(4): I, M = world(te); w = (HO.frame(I[n])[1] @ M[:3, :3].T) * .01 + M[:3, 3]; te = t - np.linalg.norm(w - E) / 4.0
                info[n], W4[n] = I[n], M
            c = np.array(path.matrix(t), float); k = time.time(); im = shoot(both(info, W4), c, W / 2, W, H, int(o.get("touch", 0))); cv2.putText(im, f"{t:.2f} s  gap R {G['R'].last['gap']:.1f}  L {G['L'].last['gap']:.1f} cm", (10, 22), 0, .55, (255, 255, 255), 1, cv2.LINE_AA); pics.append(im); print(f"{t:.2f} s: {time.time() - k:.1f} s", flush=True)
    elif what == "under":
        global SUN
        import path; b = path.body(float(o.get("t", 3.9))); v = {k: x for k, x in b["values"].items() if k in S.STAND}; mir = A(-1, 1, 1)
        for k in ("hand", "point", "back", "elbow"): v[k + "_L"] = tuple(np.asarray(v[k + "_R"], float) * mir)
        for k in ("fingers", "spread", "wrist", "curl"):
            if k + "_R" in v: v[k + "_L"] = v[k + "_R"]
        I = {}; S.pose(I, **v); W4 = np.eye(4)
        for n in which:
            F = A(1 if n == "R" else -1, 1, 1); Rh, wr = HO.frame(I[n]); w = lambda q: Rh @ ((np.asarray(q, float) @ S.R_H) * F); at = (wr + w((0, 0, 17))) * .01; e = at + w(S.unit(A(.12, -1, .10))) * .95; SUN = S.unit(w((.85, -.62, .25))); z = S.unit(e - at); x = S.unit(np.cross(w((0, 0, 1)), z)); c = np.eye(4); c[:3, 0], c[:3, 1], c[:3, 2], c[:3, 3] = x, np.cross(z, x), z, e
            P, N = G[n].put(I[n], W4); q = np.load(ROOT / "assets" / f"hand_{n}.npz"); own, mark = q["skin/at_own"].astype(float), q["skin/at_mark"].astype(float); col = np.full((len(P), 3), (.105, .062, .050)); k = np.clip(own[:, 1:2], 0, 1); col = col * (1 - k) + A(.200, .138, .117) * k; k = np.clip(mark[:, 2:3], 0, 1) * .88; col = col * (1 - k) + A(.016, .0095, .009) * k; im = shoot([(P, G[n].T, col * 2.2, 1), (N, G[n].nT, np.full((len(N), 3), .06), 2)], c, W * 62 / 36, W, H); cv2.putText(im, n, (10, 22), 0, .6, (255, 255, 255), 1, cv2.LINE_AA); pics.append(im)
    else:
        W4 = np.eye(4); W4[:3, 3] = RI.RIM; I = {}; S.pose(I, **RI.values(RI.leaning())); parts = both(I, dict(R=W4, L=W4))
        for v in which:
            name, n = (v.split("_") + ["R"])[:2]; im = free(name, n, A(*RI.table()[n]["hand"]), parts); cv2.putText(im, v, (10, 22), 0, .6, (255, 255, 255), 1, cv2.LINE_AA); pics.append(im)
    r = int(o.get("row", 3))
    cv_done(pics, r, o)
def cv_done(pics, r, o):
     pics += [np.zeros_like(pics[0])] * (-len(pics) % r); im = np.vstack([np.hstack(pics[i:i + r]) for i in range(0, len(pics), r)]); f = ROOT / "look" / "hand" / f"{o.get('out', 'peek')}.jpg"; cv2.imwrite(str(f), im, [1, 90]); print(f, im.shape, f"{time.time() - t0:.0f} s")
if __name__ == "__main__": main()
