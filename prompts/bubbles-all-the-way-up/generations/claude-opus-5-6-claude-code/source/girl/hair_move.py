"""Her hair lives: long slow waves in the moving air of the cabin, every lock with its own time, and it comes after her head a moment later. A function of film time only.

    Locks(P, ...)     the movement of one hair object in plain numpy (no Blender, so that girl/body_see.py can use it as well). at(t) -> places, speeds (metres, metres a second), in the space of the resting head
    hair(st)          the same in Blender: writes girl_hair and girl_wisps once a picture, with their speed, from which Cycles makes the blur

How it is made. Some hundred hairs of the asset itself are taken as guides (well spread over the head). Each guide is an elastic rod that is fixed in the scalp: its way from its resting shape is a sum of four bending shapes, each with its own slowness (long bows about a second, short ones a tenth). Three things move it: the air of the cabin (slow swirls that run through the room), a slow wave of its own that runs from the root to the end, and her head: where the head goes, the ends stay behind and follow later. All other hairs follow their three nearest guides.
How far a hair may go is worked out from the room round it when the scene is loaded: close to skin, wool, hand, wire and bubble it hardly moves, in front of her face 3 mm at most. Nothing here knows the number of a point: new hair, new sweater, other face: it finds everything again by itself."""
import math, os, sys, time
import numpy as np
ROOT = os.environ.get("PLANCK", ".")
sys.path[:0] = [p for p in (f"{ROOT}/src", f"{ROOT}/girl") if p not in sys.path]
import body_move as B, place
f4 = np.float32
M = 4                                                      # bending shapes of a guide
T0, T1, STEP = 14., 30.2, 1 / 120                         # the movement is worked out once, from 14 to 30.2 s (body_move.LAST: afterwards she keeps her pose)
SLOW, HEAVY, SOFT = 1.15, .42, .13                         # seconds: how slowly a lock of 22 cm finds back into its shape; how heavy it is in the air; how much its own bending brakes it
FOLLOW = (.085, .34, .055)                                 # the same three for the push of her head: there a lock is livelier, it swings after her like a soft spring (once in about a second) and comes to rest
ENDS = (.011, .021)                                        # metres: how far the ends of long locks swing out at most (each its own amount between these)
FACE = .003                                                # metres: hairs in front of her face
SEEN = (20.4, 30.)                                         # when the camera sees her
ARC = np.array([8., 25, 50, 85, 130, 190, 260]) * 1e-3     # metres from the root: here hairs are compared with guides
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
shapes = lambda s: np.sin((np.arange(M) + .5) * math.pi * np.asarray(s)[..., None])


def arcs(P):
    """metres from the root for every point"""
    a = np.zeros(P.shape[:2], f4); np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1, out=a[:, 1:]); return a


def along(P, A, x):
    """places at x metres from the root (its end for a shorter hair): (hairs, len(x), 3)"""
    out = np.empty((len(P), len(x), 3), f4); r = np.arange(len(P)); m = P.shape[1]
    for k, q in enumerate(x):
        j = np.clip((A <= q).sum(1) - 1, 0, m - 2); a, b = A[r, j], A[r, j + 1]; u = np.clip((q - a) / np.maximum(b - a, 1e-7), 0, 1)[:, None]; out[:, k] = P[r, j] * (1 - u) + P[r, j + 1] * u
    return out


class Room:
    """how far it is to the next thing a hair must not touch, on a grid of 4 mm (rather too near than too far). things: (points, how much room it wants round it)"""
    def __init__(s, lo, hi, things, cell=.004, reach=9):
        s.lo, s.cell = np.asarray(lo, float) - .02, cell; s.n = np.ceil((np.asarray(hi) + .02 - s.lo) / cell).astype(int) + 1; s.D = np.full(s.n, reach * cell, f4)
        for X, gap in things:
            i = ((X - s.lo) / cell).astype(int); i = i[((i >= 0) & (i < s.n)).all(1)]; F = np.full(s.n, 1e6, f4); F[i[:, 0], i[:, 1], i[:, 2]] = 0
            for ax in range(3):
                G = F.copy()
                for o in range(1, reach + 1):
                    a, b = [slice(None)] * 3, [slice(None)] * 3; a[ax], b[ax] = slice(o, None), slice(None, -o); a, b = tuple(a), tuple(b); np.minimum(G[a], F[b] + f4(o * o), out=G[a]); np.minimum(G[b], F[a] + f4(o * o), out=G[b])
                F = G
            np.minimum(s.D, np.sqrt(F) * f4(cell) - f4(.5 * cell + gap), out=s.D)
    def __call__(s, X):
        i = np.clip(((X - s.lo) / s.cell).astype(int), 0, s.n - 1); return s.D[i[..., 0], i[..., 1], i[..., 2]]


def bubble_room(X):
    """the same for the bubble on its whole way: it glides 2 cm towards the window"""
    a, b = np.array([0, .002, 0]), np.array([.0021, -.0215, .0008]); d = b - a; u = np.clip((X - a) @ d / (d @ d), 0, 1)[..., None]; return np.linalg.norm(X - a - u * d, axis=-1) - .0535


class Locks:
    def __init__(s, P, ng, room=None, seed=1, ends=ENDS, face=FACE, out=0., say=print):
        t_ = time.time(); s.P = P = np.ascontiguousarray(P, f4); n, m = P.shape[:2]; A = arcs(P); L = A[:, -1]; H = along(P, A, ARC); r = np.random.default_rng(seed)
        # ---- guides: hairs of the asset, each as far from all others as possible, long ones first
        few = r.choice(n, min(n, 9000), replace=False); few = few[L[few] >= np.percentile(L[few], 12)]; F = H[few].reshape(len(few), -1); g = [int(np.argmax(L[few]))]; d = ((F - F[g[0]]) ** 2).sum(1)
        for _ in range(min(ng, len(few)) - 1): g.append(int(np.argmax(d))); d = np.minimum(d, ((F - F[g[-1]]) ** 2).sum(1))
        g = few[g]; s.g = g; G = H[g]; s.L = Lg = L[g].astype(float); nk = min(3, len(g))
        # ---- every hair and its nearest guides
        w = (ARC[None] <= L[:, None]).astype(f4); w[:, 0] = 1; w /= w.sum(1, keepdims=True); G2 = (G ** 2).sum(2).T.astype(f4); Gf = G.reshape(len(g), -1).T; s.near = np.empty((n, nk), np.int32); s.w = np.empty((n, nk), f4)
        for a in range(0, n, 8192):
            q = slice(a, a + 8192); h, ww = H[q], w[q]; D = (ww * (h ** 2).sum(2)).sum(1)[:, None] - 2 * (h * ww[..., None]).reshape(len(h), -1) @ Gf + ww @ G2; j = np.argpartition(D, nk - 1, axis=1)[:, :nk]; e = 1 / (np.maximum(np.take_along_axis(D, j, 1), 0) + .004 ** 2) ** 1.5; s.near[q], s.w[q] = j, e / e.sum(1, keepdims=True)
        t1 = time.time()
        # ---- the movement of the guides
        Ag = A[g]; I = 16; u = (np.arange(I) + .5) / I; X = np.stack([along(P[g], Ag, [0.])[:, 0]] * I, 1).astype(float)
        for i in range(I): q = u[i] * Lg; j = np.clip((Ag <= q[:, None]).sum(1) - 1, 0, m - 2); k = np.arange(len(g)); f = ((q - Ag[k, j]) / np.maximum(Ag[k, j + 1] - Ag[k, j], 1e-7))[:, None]; X[:, i] = P[g][k, j] * (1 - f) + P[g][k, j + 1] * f
        s.solve(X, u, Lg, ends, r); t2 = time.time()
        # ---- how free each point is
        sg = np.minimum(A / np.maximum((s.w * Lg[s.near]).sum(1), .92 * L)[:, None], 1.09); far = np.interp(np.arange(len(s.tt)), np.arange(len(s.tt)), s.tt); seen = (far > SEEN[0]) & (far < SEEN[1]); x_ = np.linspace(0, 1.1, 23); a = s.a[seen][::6]; E = np.linalg.norm(np.einsum("sk,tgkc->tgsc", shapes(x_), a, optimize=True), axis=3).max(0)       # guide, place along it
        E = (s.w[:, :, None] * E[s.near]).sum(1); q = sg / x_[1]; j = np.minimum(q.astype(int), len(x_) - 2); k = np.arange(n)[:, None]; E = E[k, j] * (1 - (q - j)) + E[k, j + 1] * (q - j); E = np.maximum(E, 2e-4)
        c = np.minimum(room(P), bubble_room(P)) if room is not None else np.full((n, m), .03); free = np.clip(c / E, 0, 1)
        y = place.back(P.reshape(-1, 3).astype(float)).reshape(P.shape); before = ss(-50, -8, y[..., 1]) * ss(112, 84, np.abs(y[..., 0])) * ss(112, 74, y[..., 2]) * ss(-150, -118, y[..., 2]); free = np.minimum(free, 1 + before * (np.minimum(face / E, 1) - 1))
        if out: sx = np.sign(y[..., 0]) * before * ss(.1, .5, sg); m_ = place.matrix()[:3, 0]; s.P = P = (P + (sx * out)[..., None] * (m_ / np.linalg.norm(m_))).astype(f4)          # loose strands rest a little further out from the middle of her face
        for _ in range(3): free = np.minimum(free, np.concatenate([free[:, :1], (free[:, :-2] + 2 * free[:, 1:-1] + free[:, 2:]) / 4, free[:, -2:].mean(1, keepdims=True)], 1))          # no step along a hair, and never freer than allowed
        s.free = free; s.psi = (shapes(sg) * free[..., None]).astype(f4); s.E = E
        say(f"hair: {n} hairs, {len(g)} guides, found in {t1 - t_:.1f} s, movement {t2 - t1:.1f} s, room {time.time() - t2:.1f} s; the ends move {np.percentile((E * free)[:, -1], [10, 50, 90, 99]).round(4) * 1e3} mm at most", flush=True)

    def solve(s, X, u, L, ends, r):
        """X: 16 places along each guide. Fills s.tt (times), s.a, s.v (time, guide, shape, xyz)"""
        G, I = X.shape[:2]; pr = 2 / I * shapes(u); q4 = np.einsum("ik,gic->gkc", pr, np.concatenate([X, np.ones((G, I, 1))], 2)); s.tt = tt = np.arange(round((T1 - T0) / STEP) + 1) * STEP + T0; N = len(tt)
        k = (2 * np.arange(M) + 1) ** 2 / SLOW * (.22 / np.maximum(L, .06))[:, None] ** 1.2                        # how strongly each shape is pulled back (1/s)
        # the air: slow swirls that run through the cabin
        W = 14; a_ = np.random.default_rng(5); kv = unit(a_.normal(size=(W, 3))) * (2 * np.pi / a_.uniform(.32, .95, W))[:, None]; dr = a_.normal(size=(W, 3)); dr = unit(dr - kv * ((dr * kv).sum(1) / (kv ** 2).sum(1))[:, None]); om = 2 * np.pi / a_.uniform(4.0, 9.0, W); ph = a_.uniform(0, 6.283, W); am = a_.uniform(.7, 1.3, W) / math.sqrt(W / 2)
        answer = lambda w: k[..., None] - HEAVY * w ** 2 - 1j * w * (1 + SOFT * k[..., None])            # HEAVY D'' + (1 + SOFT k) D' + k D = speed of the air
        air = np.einsum("ik,giw->gkw", pr, np.exp(1j * (np.einsum("gic,wc->giw", X, kv) + ph))) / answer(om)
        # its own wave, from the root to the end
        O = 3; wo = 2 * np.pi / r.uniform(3.6, 8.0, (G, O)); po = r.uniform(0, 6.283, (G, O)); kap = r.uniform(1.2, 3.4, (G, O)); T = unit(X[:, -1] - X[:, I // 2]); e1 = unit(np.cross(T, r.normal(size=(G, 3)))); e2 = np.cross(T, e1); an = r.uniform(0, 6.283, (G, O)); do = np.cos(an)[..., None] * e1[:, None] + np.sin(an)[..., None] * e2[:, None]; ow = np.einsum("ik,gio->gko", pr, np.exp(1j * (kap[:, None] * u[None, :, None] + po[:, None]))) / answer(wo[:, None])
        a = np.empty((N, G, M, 3)); v = np.empty_like(a); da = dr * am[:, None]
        for i in range(0, N, 200):
            t = tt[i:i + 200]; e = np.exp(-1j * np.outer(t, om)); f = np.exp(-1j * t[:, None, None] * wo[None]) * .62                   # 0.62: how strong its own wave is beside the common air
            a[i:i + 200] = np.einsum("tw,gkw,wc->tgkc", e, air, da, optimize=True).real + np.einsum("tgo,gko,goc->tgkc", f, ow, do, optimize=True).real; v[i:i + 200] = np.einsum("tw,gkw,wc->tgkc", -1j * om * e, air, da, optimize=True).real + np.einsum("tgo,gko,goc->tgkc", -1j * wo[None] * f, ow, do, optimize=True).real
        seen = (tt > SEEN[0]) & (tt < SEEN[1]); x = shapes(np.array([1.])); big = np.linalg.norm(np.einsum("sk,tgkc->tgc", x, a[seen][::8], optimize=True), axis=2).max(0); want = r.uniform(*ends, G) * np.clip(L / .20, .15, 1.25) ** 1.1; f = (want / np.maximum(big, 1e-9))[None, :, None, None]; s.scale = f.ravel(); a *= f; v *= f
        # and her head: the ends stay where they are and come after
        Hm = np.array([B.head(t)[:3] for t in tt]); R = Hm[:, :, :3]; d1 = np.gradient(Hm, STEP, axis=0); d2 = np.gradient(d1, STEP, axis=0); loc = lambda D: np.einsum("tji,tjc->tic", R, D)
        slow, heavy, soft = FOLLOW; push = -(loc(d1) + heavy * loc(d2)); x_ = np.zeros((G, M, 3)); w_ = np.zeros((G, M, 3)); h = STEP / heavy; kk = k[..., None] * SLOW / slow; den = 1 / (1 + h * (1 + soft * kk) + h * STEP * kk)
        for i in range(N): w_ = (w_ + h * (q4 @ push[i].T - kk * x_)) * den; x_ = x_ + STEP * w_; a[i] += x_; v[i] += w_
        s.a, s.v = a.astype(f4), v.astype(f4)

    def guide(s, t):
        """the four shapes of every guide at film time t: places and speeds, smooth between the steps"""
        x = min(max((t - T0) / STEP, 0), len(s.tt) - 1.001); i = int(x); u = x - i; p, q, a, b = s.a[i], s.a[i + 1], s.v[i] * STEP, s.v[i + 1] * STEP; return p * f4((1 + 2 * u) * (1 - u) ** 2) + a * f4(u * (1 - u) ** 2) + q * f4(u * u * (3 - 2 * u)) + b * f4(u * u * (u - 1)), s.v[i] * f4(1 - u) + s.v[i + 1] * f4(u)

    def at(s, t):
        c = (s.w[:, :, None, None] * np.concatenate(s.guide(t), -1)[s.near]).sum(1); D = np.matmul(s.psi, c); return s.P + D[..., :3], D[..., 3:]


HAIR = (("girl_hair", dict(ng=640)), ("girl_wisps", dict(ng=40, face=.002, out=.0015)))
SOLID = (("girl_skin", 1, 0.), ("girl_knit_near", 3, .004), ("girl_knit_far", 5, .004), ("girl_hand_L", 3, .004), ("girl_hand_R", 3, .004), ("girl_wire", 1, .004))          # what a hair must not touch: every so many points of it, how much room it wants


def hair(st):
    import bpy
    O = bpy.data.objects; t_ = time.time(); get = lambda o: B.read(o.data, len(o.data.vertices)); names = [(n, g) for n, g in HAIR if n in O]
    if not names: return
    P = {n: (lambda d: B.read(d, len(d.points)).reshape(len(d.curves), -1, 3))(O[n].data) for n, _ in names}; box = np.concatenate([p.reshape(-1, 3)[::7] for p in P.values()]); room = Room(box.min(0), box.max(0), [(get(O[n])[::k], gap) for n, k, gap in SOLID if n in O])
    for n, g in names: d = O[n].data; q = Locks(P[n], room=room, **g); B.each_frame(st, lambda t, d=d, q=q: B.write(d, *(x.reshape(-1, 3) for x in q.at(t))))
    print(f"hair ready in {time.time() - t_:.1f} s", flush=True)
