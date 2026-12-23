"""The plaited cord on the right wrist: three uneven turns of silver plant thread, two clay beads, one bone ring, loose ends, stray fibres.
Made at several heights on the forearm so that it can slide a little with the lift of the arm:  python hand/cord.py   writes lab/cord.npz (hand frame, cm)"""
from sculpt import *
from scipy.ndimage import gaussian_filter1d as gf
SLIDE = (-4.6, -6.0, -7.6, -9.4)                                                               # height of the middle turn on the arm
def tube(C, r, sides=7):
    C = np.asarray(C, float); n = len(C); T = unit(np.gradient(C, axis=0)); r = np.broadcast_to(np.asarray(r, float), n); u = unit(np.cross(T[0], A(0, 0, 1) if abs(T[0, 2]) < .9 else A(1, 0, 0))); U = [u]
    for i in range(1, n): u = unit(U[-1] - np.dot(U[-1], T[i]) * T[i]); U.append(u)
    U = np.array(U); W = np.cross(T, U); a = np.linspace(0, 2 * np.pi, sides, endpoint=False); V = (C[:, None] + r[:, None, None] * (U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3); i = np.arange(n * sides).reshape(n, sides); j = np.roll(i, -1, 1); Q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); V = np.r_[V, C[:1], C[-1:]]; a, b = n * sides, n * sides + 1
    return V, np.r_[Q, np.stack([np.full(sides, a), j[0], i[0], i[0]], 1), np.stack([np.full(sides, b), i[-1], j[-1], j[-1]], 1)]
def join(L):
    o = 0; Vs, Qs, I = [], [], []
    for k, (V, Q) in enumerate(L): Vs.append(V); Qs.append(Q + o); I.append(np.full(len(V), k)); o += len(V)
    return np.concatenate(Vs), np.concatenate(Qs), np.concatenate(I)
def ball(m, n):
    a = np.linspace(0, np.pi, m + 1)[1:-1]; p = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.stack([np.sin(a)[:, None] * np.cos(p), np.sin(a)[:, None] * np.sin(p), np.repeat(np.cos(a)[:, None], n, 1)], -1).reshape(-1, 3); k = len(a); i = np.arange(k * n).reshape(k, n); j = np.roll(i, -1, 1); V = np.r_[V, [(0, 0, 1), (0, 0, -1)]]; return V, np.r_[np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4), np.stack([np.full(n, k * n), i[0], j[0], j[0]], 1), np.stack([np.full(n, k * n + 1), j[-1], i[-1], i[-1]], 1)]
def make(H, z0):
    turns, m = 3, 780; t = np.linspace(0, turns, m); a = 2 * np.pi * (t - .25); rng = np.random.default_rng(5); lo = np.array([.0, .62, 1.30, 1.72]) - .86; z = z0 + np.interp(t, [0, 1, 2, 3], lo) + .20 * np.sin(a + .6) + .11 * np.sin(a * 1.37 + 2) + .05 * np.sin(a * 3.1); ra = np.linspace(1.2, 5.2, 70); d = A(1, 0, 0) * np.cos(a)[:, None] + A(0, 1, 0) * (np.sin(a) * .86)[:, None]; d = unit(d); mid = A(0, 0, 0)
    f = H.field(((d[:, None] * ra[None, :, None]) + (A(0, 0, 1) * z[:, None])[:, None]).reshape(-1, 3)).reshape(m, -1); lift = .20; i = np.argmax(f > lift, 1); s = (lift - f[np.arange(m), i - 1]) / np.maximum(f[np.arange(m), i] - f[np.arange(m), i - 1], 1e-6); r = lerp(ra[i - 1], ra[i], s); r = gf(np.maximum(gf(r, 16, mode="nearest"), r), 9, mode="nearest")          # bridges hollows between tendons like a taut cord
    C = d * r[:, None] + A(0, 0, 1) * z[:, None]; T = unit(np.gradient(C, axis=0)); N = unit(d - (d * T).sum(1, keepdims=True) * T); W = np.cross(T, N); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; L = L / L[-1] * 52.0; strands, fz = [], []
    for j in range(3):
        h = L * 2 * np.pi / 1.22 + 2 * np.pi * j / 3; w = 1 + .10 * np.sin(L * 1.9 + j) + .06 * np.sin(L * 5.3 + 2 * j); S_ = C + W * (.142 * w * np.sin(h))[:, None] + N * (.058 * np.sin(2 * h))[:, None]; strands.append(tube(S_, .076 * w, 7))
    e0, e1 = C[4], C[-5]; c0 = (e0 + e1) / 2; Nk = unit(N[4] + N[-5]); Wk = unit(e1 - e0); Tk = np.cross(Nk, Wk); h = np.linspace(0, 4.4, 200); q = 2 * np.pi * h; half = np.linalg.norm(e1 - e0) / 2 + .24; strands.append(tube(c0 + Wk * (half * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .8)[:, None] + Nk * (.28 * np.sin(q) + .02)[:, None] + Tk * ((h - 2.2) * .135)[:, None], .066, 6))
    sgn = np.sign(Wk[2]) or 1; tails = []
    for o, l, b in ((-.30, 1.9, .42), (.26, 1.25, -.30)):                                      # the two loose ends: they hang, so they swing with the arm (see api.py)
        k = np.linspace(0, 1, 40); ax = c0 + Wk * o * .6 - A(0, 0, 1) * (l * k)[:, None] + Tk * (b * k ** 1.6 + .08)[:, None] + Nk * (.24 + .10 * np.sin(np.pi * k))[:, None]
        for j in range(3): hh = k * l * 2 * np.pi / 1.22 + 2 * np.pi * j / 3; tails.append(tube(ax + Tk * ((.142 + .20 * smooth(.70, 1, k)) * np.sin(hh))[:, None] + Nk * (.055 * np.sin(2 * hh) + .06 * j * smooth(.7, 1, k))[:, None], .070 * (1 - .45 * k), 6))
    at = lambda deg, turn: np.argmin(np.abs(t - (turn + .25 + deg / 360))); beads = []
    for deg, tn, r_, sq, sdv in ((74, 1, .43, .84, 1), (50, 1, .37, .92, 2)):
        i = at(deg, tn); V, Q = ball(26, 40); e = V[:, 2]; V = V * (1 + .07 * noise(V * 1.6 + sdv, 1.0, sdv) + .018 * noise(V * 5 + sdv, 1.0, sdv + 4))[:, None]; V = V * (1 - .26 * np.exp(-((1 - np.abs(e)) / .10) ** 2))[:, None]; beads.append(((V * A(r_, r_, r_ * sq)) @ np.stack([N[i], W[i], T[i]]) + C[i] + N[i] * (r_ * .42), Q))
    i = at(104, 1); n = unit(T[i] * .40 + N[i] * .92); u = unit(np.cross(W[i], n)); w = np.cross(n, u); q = np.linspace(0, 2 * np.pi, 80, endpoint=False); K = 16; b = np.linspace(0, 2 * np.pi, K, endpoint=False); R, r_ = .56, .125 * (1 + .14 * np.sin(q * 2 + 1) + .05 * np.sin(q * 7)); ctr = C[i] + N[i] * .10; rad = np.cos(q)[:, None] * u + np.sin(q)[:, None] * w; V = (ctr + rad * R)[:, None] + (rad[:, None] * np.cos(b)[None, :, None] + n * np.sin(b)[None, :, None] * .8) * r_[:, None, None]; g = np.arange(80 * K).reshape(80, K); g1 = np.roll(g, -1, 0); ring = (V.reshape(-1, 3), np.stack([g, g1, np.roll(g1, -1, 1), np.roll(g, -1, 1)], -1).reshape(-1, 4))
    if (normals(*ring) * (V - (ctr + rad * R)[:, None]).reshape(-1, 3)).sum() < 0: ring = (ring[0], ring[1][:, ::-1])
    ff = np.random.default_rng(9); nf = 900; i = ff.integers(8, m - 8, nf); u = np.linspace(0, 1, 5); ang = ff.uniform(-1.5, 1.5, nf); l = ff.gamma(2.2, .085, nf).clip(.05, .75); d0 = unit(N[i] * np.cos(ang)[:, None] + W[i] * np.sin(ang)[:, None] + T[i] * ff.normal(0, .9, nf)[:, None]); cur = unit(ff.normal(0, 1, (nf, 3))); fz = (C[i] + W[i] * (.13 * np.sin(ang))[:, None] + N[i] * (.06 * np.cos(ang))[:, None])[:, None] + d0[:, None] * (l[:, None] * u)[..., None] + cur[:, None] * (l[:, None] * .45 * u ** 2)[..., None]
    def thread(L, sides, dark=None):
        T = []
        for k, (V, Q) in enumerate(L):
            m_ = (len(V) - 2) // sides; ax = V[:-2].reshape(m_, sides, 3).mean(1); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ax, axis=0), axis=1))]; o = np.stack([np.repeat(al + 3.7 * k, sides), np.tile(np.arange(sides) / sides, m_), np.zeros(m_ * sides)], 1); T.append(np.r_[o, [[al[0] + 3.7 * k, 0, 1], [al[-1] + 3.7 * k, 0, .6]]])
        return np.concatenate(T).astype("f4")
    st, bd, tl = join(strands), join(beads), join(tails); ts = np.r_[thread(strands[:3], 7), thread(strands[3:], 6)]; tt = thread(tails, 6)
    Vs = st[0]; ax_ = np.concatenate([np.repeat(V[:-2].reshape(-1, sd_, 3).mean(1), sd_, 0).tolist() + [V[-2].tolist(), V[-1].tolist()] for (V, Q), sd_ in zip(strands, (7, 7, 7, 6))]); j_ = near(ax_, C)[1]; ii = np.clip((j_ * (m - 1)).astype(int), 0, m - 1); up_ = ((Vs - C[ii]) * N[ii]).sum(1); ts[:, 2] = np.maximum(ts[:, 2], smooth(.045, -.075, up_))          # shadowed and dirty where one strand dives under another
    tb = np.concatenate([np.stack([np.full(len(V), k), smooth(.55, .95, np.abs(((V - V.mean(0)) @ T[at(d_, 1)])) / (r_ * .8)), np.zeros(len(V))], 1) for k, ((V, Q), d_, r_) in enumerate(zip(beads, (74, 50), (.43, .37)))]).astype("f4"); return dict(cord=st[:2], beads=bd[:2], ring=ring, tails=tl[:2], fuzz=fz, knot=c0, out=Nk, thread=dict(cord=ts, beads=tb, ring=np.zeros((len(ring[0]), 3), "f4"), tails=tt))
if __name__ == "__main__":
    t = time.time(); H = Hand("R"); d = {}; P = [make(H, z) for z in SLIDE]
    for k in ("cord", "beads", "ring", "tails"): d[k + "/v"] = np.stack([p[k][0] for p in P]).astype("f4"); d[k + "/q"] = P[0][k][1].astype("i4"); d[k + "/thread"] = P[1]["thread"][k]
    d["fuzz"] = np.stack([p["fuzz"] for p in P]).astype("f4"); d["knot"] = np.stack([p["knot"] for p in P]); d["out"] = np.stack([p["out"] for p in P]); np.savez(CACHE / "cord.npz", slide=np.array(SLIDE), **d); print("cord", {k: v.shape for k, v in d.items() if k.endswith("/v")}, f"{time.time() - t:.0f} s")
