"""Small parts of the listener: feelers, lip bristles, third eyelids, eyes, the wrist cord with its beads and ring. Centimetres, resting pose, standing place."""
from kit import *
from body import EYES, from_hand
from head import EYE, EYE_R, E_AX
def tube(C, r, sides=6, caps=True):
    """A round strand along the points C. r may change along it."""
    C = np.asarray(C, float); n = len(C); T = unit(np.gradient(C, axis=0)); r = np.broadcast_to(np.asarray(r, float), n); u = unit(np.cross(T[0], A(0, 0, 1) if abs(T[0, 2]) < .9 else A(1, 0, 0))); U = [u]
    for i in range(1, n): u = unit(U[-1] - np.dot(U[-1], T[i]) * T[i]); U.append(u)
    U = np.array(U); W = np.cross(T, U); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); V = (C[:, None] + r[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3); i = np.arange(n * sides).reshape(n, sides); j = np.roll(i, -1, 1); Q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    if caps: V = np.r_[V, C[:1], C[-1:]]; a, b = n * sides, n * sides + 1; Q = np.r_[Q, np.stack([np.full(sides, a), j[0], i[0], i[0]], 1), np.stack([np.full(sides, b), i[-1], j[-1], j[-1]], 1)]
    return V, Q
def join(L):
    """[(V, Q)] -> one V, Q and which piece each point came from."""
    o = 0; Vs, Qs, I = [], [], []
    for k, (V, Q) in enumerate(L): Vs.append(V); Qs.append(Q + o); I.append(np.full(len(V), k)); o += len(V)
    return np.concatenate(Vs), np.concatenate(Qs), np.concatenate(I)
def feelers(head):
    """The forty feelers, and for each point the root it stands on (head frame)."""
    L, roots = [], []; rng = np.random.default_rng(4)
    for q in head.feel:
        t = np.linspace(0, 1, 22); d = q["dir"]; down = A(0, -.45, -1) if q["root"][2] < 0 else A(0, -.8, -.45); down = unit(down - np.dot(down, d) * d); side = np.cross(d, down); w = rng.uniform(-.10, .10); C = q["root"] - d * .12 + q["len"] * (d * (t - .22 * q["bend"] * t ** 3)[:, None] + down * (q["bend"] * t ** 2.1)[:, None] + side * (w * np.sin(t * 2.6) * t)[:, None]); L.append(tube(C, q["r"] * (1 - .80 * t ** 1.15), 6)); roots.append(q["root"])
    V, Q, I = join(L); return V, Q, np.array(roots)[I]
def bristles(head, n=30):
    """Short stiff hairs under the lower lip."""
    rng = np.random.default_rng(8); L, roots = [], []; x = np.clip(rng.normal(0, .72, n), -1.6, 1.6); z = -17.55 - rng.uniform(0, 1.15, n) - .10 * x * x * .2; P = head._hit(np.stack([x, np.full(n, 17.), z], 1), np.repeat(A(0, -26, 0)[None], n, 0))
    P = snap(lambda q: head.form(q), P)
    for p in P: l = rng.uniform(.4, 1.05); d = unit(A(p[0] * .22, .8, -.75) + rng.normal(0, .16, 3)); t = np.linspace(0, 1, 6); L.append(tube(p - d * .08 + l * (d * t[:, None] + A(0, -.05, -.25) * (t ** 2)[:, None]), .011 * (1 - .8 * t), 4)); roots.append(p)
    V, Q, I = join(L); return V, Q, np.array(roots)[I]
def eye_axes(sd): return E_AX * (A(-1, 1, 1) if sd < 0 else 1)
def eyeball(sd, rings=110, seg=168):
    """A ball whose pole is the middle of the pupil. Also gives each point's place on the eye: outward, forward, up (unit)."""
    a = np.r_[np.linspace(0, 48, rings * 2 // 3), np.linspace(48, 180, rings // 3 + 1)[1:]] * math.pi / 180; a = a[1:-1]; p = np.linspace(0, 2 * np.pi, seg, endpoint=False); l = np.stack([np.sin(a)[:, None] * np.cos(p), np.repeat(np.cos(a)[:, None], seg, 1), np.sin(a)[:, None] * np.sin(p)], -1).reshape(-1, 3); m = len(a); i = np.arange(m * seg).reshape(m, seg); j = np.roll(i, -1, 1); l = np.r_[l, [(0, 1, 0), (0, -1, 0)]]
    Q = np.r_[np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), np.stack([np.full(seg, m * seg), i[0], j[0], j[0]], 1), np.stack([np.full(seg, m * seg + 1), j[-1], i[-1], i[-1]], 1)]; V = (l * EYE_R) @ eye_axes(sd) + EYE * A(sd, 1, 1) + EYES; return V, _out(V, Q, EYE * A(sd, 1, 1) + EYES), l
def _out(V, Q, c): N = normals(V, Q); return Q if ((V - c) * N).sum() > 0 else Q[:, ::-1]
def haw(sd, na=90, ne=60):
    """The third eyelid, parked in the inner corner: a thin wet fold whose free edge is a crescent beside the ring of the iris, so no bare ball shows there. Also gives how near a point is to that edge."""
    e = np.linspace(-54, 54, ne); L = []; G = []
    for up in (0, 1):
        t = np.linspace(0, 1, na) ** .7; E, T_ = np.meshgrid(e, t, indexing="ij"); C = np.clip(E, -40, 40); edge = -np.degrees(np.arccos(np.clip(math.cos(math.radians(43.2)) / np.cos(np.radians(C)), -1, 1))) - 3.8 * np.clip(1 - ((C + 4) / 13) ** 2, 0, 1) - .5 * np.sin(C * .31 + sd) - .3 * np.sin(C * .83 + 2 * sd); az = lerp(-168, edge, T_); thick = .050 * smooth(1., .90, T_)
        wr = np.exp(-((az + 62) / 9) ** 2) * (.030 * np.sin(az * .95 + 1.2 * np.sin(E * .11)) + .02 * np.sin(E * .5 + az * .2)); r = EYE_R + .012 + up * (thick + .004 + np.clip(wr, -.02, 1)); a, b = np.radians(az), np.radians(E); L.append(np.stack([r * np.sin(a) * np.cos(b), r * np.cos(a) * np.cos(b), r * np.sin(b)], -1)); G.append(np.stack([np.clip((edge - az) / 20, 0, 1), E / 54, np.full_like(E, up)], -1))
    i = np.arange(na * ne).reshape(ne, na); j = i + na * ne; g = lambda k: np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); s = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); Q = np.concatenate([g(i), g(j)[:, ::-1], s(j[:, 0], i[:, 0]), s(i[:, -1], j[:, -1]), s(i[0], j[0]), s(j[-1], i[-1])]); V = np.concatenate([q.reshape(-1, 3) for q in L]) @ eye_axes(sd) + EYE * A(sd, 1, 1) + EYES; return V, Q if sd > 0 else Q[:, ::-1], dict(soft=np.concatenate([q.reshape(-1, 3) for q in G]))
def cord(arm, z0=-6.3, pitch=.62, turns=3):
    """Three turns of plaited thread round the right wrist: strands, two clay beads, one bone ring."""
    m = 260 * turns; t = np.linspace(0, turns, m); f = lambda P: arm.field(P); a = 2 * np.pi * (t - .25); z = z0 + pitch * (t - turns / 2) + .16 * np.sin(a + .6) + .07 * np.sin(a * 2.3); C = np.stack([4.2 * np.cos(a), 3.6 * np.sin(a), z], 1); k = np.linspace(0, 1, 44)
    d = f((C[:, None] * lerp(A(.2, .2, 1), A(1, 1, 1), k[None, :, None])).reshape(-1, 3)).reshape(m, -1); i = np.argmax(d > .19, 1); s = np.clip((.19 - d[np.arange(m), i - 1]) / (d[np.arange(m), i] - d[np.arange(m), i - 1]), 0, 1); C = C * lerp(A(.2, .2, 1), A(1, 1, 1), lerp(k[i - 1], k[i], s)[:, None]); from_ = C.copy()
    from scipy.ndimage import gaussian_filter1d as gf; C = gf(C, 7, axis=0, mode="nearest"); over = np.clip(.17 - f(C), 0, None); N = unit(C * A(1, 1, 0)); C = C + N * gf(over, 5)[:, None]; T = unit(np.gradient(C, axis=0)); N = unit(N - (N * T).sum(1, keepdims=True) * T); W = np.cross(T, N); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; strands = []
    for j in range(3): h = L * 2 * np.pi / 1.35 + 2 * np.pi * j / 3; strands.append(tube(C + W * (.155 * np.sin(h))[:, None] + N * (.062 * np.sin(2 * h))[:, None], .082, 7))
    at = lambda deg, turn: np.argmin(np.abs(t - (turn + .25 + deg / 360))); beads = []
    e0, e1 = C[4], C[-5]; c0 = (e0 + e1) / 2; Nk = unit(N[4] + N[-5]); Wk = unit(e1 - e0); Tk = np.cross(Nk, Wk); h = np.linspace(0, 5.6, 240); q = 2 * np.pi * h; half = np.linalg.norm(e1 - e0) / 2 + .27         # the three turns are bound together on the palm side, both ends hang loose
    strands.append(tube(c0 + Wk * (half * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .8)[:, None] + Nk * (.30 * np.sin(q))[:, None] + Tk * ((h - 2.8) * .135)[:, None], .072, 6))
    for o, l, b in ((-.35, 2.3, .5), (.30, 1.7, -.4)):
        k = np.linspace(0, 1, 60); ax = c0 + Wk * o - Wk * l * k[:, None] + Tk * (b * k ** 2 + .1)[:, None] + Nk * (.26 + .22 * np.sin(np.pi * k) - .10 * k)[:, None]
        for j in range(3): h = k * l * 2 * np.pi / 1.35 + 2 * np.pi * j / 3; strands.append(tube(ax + Tk * ((.155 + .16 * smooth(.72, 1, k)) * np.sin(h))[:, None] + Nk * (.06 * np.sin(2 * h))[:, None], .078 * (1 - .3 * k), 6))
    for deg, turn, r, sq, sdv in ((66, 1, .50, .86, 1), (43, 1, .43, .92, 2)):                    # two clay beads, pressed by hand, not quite round
        i = at(deg, turn); V, Q = ball_mesh(28, 40); e = V @ A(0, 0, 1); V = V * (1 + .05 * noise(V * 1.7 + sdv, 1.0, sdv)[:, None]); hole = np.exp(-((1 - np.abs(e)) / .10) ** 2); V = V * (1 - .22 * hole[:, None]); B_ = np.stack([N[i], W[i], T[i]]); beads.append(((V * A(r, r, r * sq)) @ B_ + C[i] + N[i] * (r * .55), Q))
    i = at(98, 1); n = unit(T[i] * .42 + N[i] * .91); u = unit(np.cross(W[i], n)); w = np.cross(n, u); q = np.linspace(0, 2 * np.pi, 72, endpoint=False); K = 16; b = np.linspace(0, 2 * np.pi, K, endpoint=False); R, r = .66, .155 * (1 + .10 * np.sin(q * 3 + 1)); ctr = C[i] + N[i] * .13
    rad = np.cos(q)[:, None] * u + np.sin(q)[:, None] * w; V = (ctr + rad * R)[:, None] + (rad[:, None] * np.cos(b)[None, :, None] + n * np.sin(b)[None, :, None] * .8) * r[:, None, None]; g = np.arange(72 * K).reshape(72, K); g1, g2 = np.roll(g, -1, 0), np.roll(g, -1, 1); ring = (V.reshape(-1, 3), np.stack([g, g1, np.roll(g1, -1, 1), g2], -1).reshape(-1, 4)); ring = (ring[0], ring[1] if (normals(*ring) * (V - (ctr + rad * R)[:, None]).reshape(-1, 3)).sum() > 0 else ring[1][:, ::-1])
    st = join(strands)[:2]; bd = join(beads)[:2]; return {"cord": (from_hand(st[0]), st[1]), "beads": (from_hand(bd[0]), bd[1]), "ring": (from_hand(ring[0]), ring[1])}
def ball_mesh(m, n):
    a = np.linspace(0, np.pi, m + 1)[1:-1]; p = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.stack([np.sin(a)[:, None] * np.cos(p), np.sin(a)[:, None] * np.sin(p), np.repeat(np.cos(a)[:, None], n, 1)], -1).reshape(-1, 3); k = len(a); i = np.arange(k * n).reshape(k, n); j = np.roll(i, -1, 1); V = np.r_[V, [(0, 0, 1), (0, 0, -1)]]; Q = np.r_[np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), np.stack([np.full(n, k * n), i[0], j[0], j[0]], 1), np.stack([np.full(n, k * n + 1), j[-1], i[-1], i[-1]], 1)]; return V, Q          # faces outwards for a right-handed frame
if __name__ == "__main__":
    from arm import Arm; t = time.time(); arm = Arm(); V, Q = mesh(arm.field, A(-14, -10, -20), A(15, 9, 20), .16, lmax=4, say="wrist"); c = cord(arm); to = lambda P: from_hand(P); S = Scene([(to(V), Q, (.36, .33, .30)), (*c["cord"], (.45, .45, .44)), (*c["beads"], (.30, .15, .09)), (*c["ring"], (.55, .50, .40))], ndir=50); w = from_hand(A(0, 0, -4)); R = from_hand(np.eye(3)) - from_hand(np.zeros((3, 3))); pics = []
    for e in (A(0, 40, 6), A(-30, 26, 8), A(28, 28, -4)): pics.append(S.view(persp(w + e @ R, w, 24, R[2]), 760, 760, sun=tuple(A(.6, .75, .5) @ R), bg=(.05, .06, .09)))
    sheet("look/alien/_cord.jpg", pics, 3); print(f"{time.time() - t:.0f} s")
