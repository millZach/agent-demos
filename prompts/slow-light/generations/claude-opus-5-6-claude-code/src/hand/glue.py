"""The seam at the elbow in the water stays shut. Light needs time in this film, so every bone of our image is shown at its own moment: the bones of one arm stand a few centimetres apart, the alien's skin and mine bridge that in different ways, and the elbow opened like a sleeve. Here my skin is carried at the seam by the alien's own bone weights, exactly where its skin is, and lets go of it softly further down the arm.
Plain numpy, centimetres.  Test without Blender:  python hand/glue.py [21.5,22,22.5,23,23.6,24.3]"""
import numpy as np
BONES = ("arm1", "arm2", "fore1", "fore2", "fore3"); SEAM = -46.8; LONG = 15.; ROUND = 48
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class Glue:
    def __init__(s, V, theirs, W, side, S):
        """V: my resting skin (body space, cm). theirs, W: points of the alien's resting skin round the elbow and their weights for BONES."""
        F = np.array([1 if side == "R" else -1, 1, 1.]); s.names = [f"{b}_{side}" for b in BONES]; h = lambda X: (np.asarray(X, float) * F - S.WRIST) @ S.R_H.T; q = h(V); z = q[:, 2]; t = h(theirs); W = np.asarray(W, float); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
        def weights(p):
            """Those of the four nearest points of their skin, the nearer the more."""
            o = np.empty((len(p), len(BONES)))
            for a in range(0, len(p), 512): d = ((p[a:a + 512, None] - t[None]) ** 2).sum(2); n = np.argpartition(d, 4, 1)[:, :4]; w = 1 / (np.take_along_axis(d, n, 1) + 1e-3); o[a:a + 512] = (W[n] * w[..., None]).sum(1) / w.sum(1)[:, None]
            return o
        s.i = np.where(z < SEAM + .8)[0]; s.X = np.asarray(V, float)[s.i]; s.w = weights(q[s.i]); s.on = smooth(SEAM - 1.8, SEAM, z[s.i])[:, None]          # my points under and at their edge
        g = np.arange(ROUND) * 2 * np.pi / ROUND; band = np.where(abs(z - SEAM) < .7)[0]; ang = np.arctan2(q[band, 1], q[band, 0]); s.r = np.array([band[np.argmin(np.abs((ang - a + np.pi) % (2 * np.pi) - np.pi) + .02 * abs(z[band] - SEAM))] for a in g]); s.Xr = np.asarray(V, float)[s.r]; s.wr = weights(q[s.r])          # a ring of my points right at the edge
        s.j = np.where((z > SEAM - 1.8) & (z < SEAM + LONG))[0]; a = (np.arctan2(q[s.j, 1], q[s.j, 0]) % (2 * np.pi)) / (2 * np.pi) * ROUND; s.a0 = a.astype(int) % ROUND; s.a1 = (s.a0 + 1) % ROUND; s.u = (a - np.floor(a))[:, None]; s.far = (1 - smooth(SEAM, SEAM + LONG, z[s.j]))[:, None]; back = np.full(len(z), -1); back[s.j] = np.arange(len(s.j)); s.both = back[s.i]
    def carried(s, X, w, M): m = np.stack([np.asarray(M[n], float)[:3] for n in s.names]); H = np.einsum("nb,bij->nij", w, m); return np.einsum("nij,nj->ni", H[..., :3], X) + H[..., 3]
    def move(s, P, M):
        """P: my skin in this pose, M: how each bone moved (4x4, cm). Changes P."""
        D = s.carried(s.Xr, s.wr, M) - P[s.r]; D = (np.roll(D, 1, 0) + 2 * D + np.roll(D, -1, 0)) / 4; s.gap = float(np.linalg.norm(D, axis=1).max()); d = D[s.a0] * (1 - s.u) + D[s.a1] * s.u; at = s.carried(s.X, s.w, M) - P[s.i]; side = np.where(s.both[:, None] >= 0, d[s.both], at); under = at * (1 - s.on) + side * s.on
        P[s.j] += (d * s.far).astype(P.dtype); m = s.both >= 0; P[s.i[m]] -= (d * s.far)[s.both[m]].astype(P.dtype); P[s.i] += under.astype(P.dtype); return P
def round_elbow(X, side, S):
    """Which points of the alien's skin are needed (X in cm)."""
    F = np.array([1 if side == "R" else -1, 1, 1.]); q = (np.asarray(X, float) * F - S.WRIST) @ S.R_H.T; return np.where((np.asarray(X)[:, 0] * F[0] > 30) & (abs(q[:, 0]) < 12) & (abs(q[:, 1]) < 12) & (q[:, 2] > -60) & (q[:, 2] < -44))[0]
def turns(m, n, S):
    """The turns of one arm (n = R or L) from m(bone) = how that bone moved: {E0, E, W0, Rf, z0, t, Rs, digits, angles, slip, moved}, centimetres."""
    F = np.array([1 if n == "R" else -1, 1, 1.]); E0, W0, z0 = S.ELBOW * F, S.WRIST * F, S.Z_H * F; f1, f3, h = m(f"fore1_{n}"), m(f"fore3_{n}"), m(f"hand_{n}"); R1, Rh = f1[:3, :3], h[:3, :3]; t = S.twist_of(R1.T @ f3[:3, :3], z0) / .82; Rf = R1 @ S.rot(z0, -.08 * t); E = S.app(f1, E0); dig, ang = {}, {}
    for d, J in S.JOINTS.items():
        pt = [S.from_hand(j) * F for j in J]; up = (np.asarray(S.UPS[d], float) @ S.R_H) * F; last = Rh; rec = []; g = []; side = {"f1": 1, "f2": -1, "t1": 1, "t2": -1}[d] * F[0]
        for k in range(3):
            R = m(f"{d}_{k + 1}_{n}")[:3, :3]; q = last.T @ R; last = R; ax = S.unit(np.cross(up, S.unit(pt[k + 1] - pt[k]))); rec.append((pt[k], q)); g.append(S.twist_of(q, ax))
            if k == 0: sp = S.twist_of(q, up) * side
        dig[d] = rec; ang[d] = (*g, sp)
    return dict(E0=E0, E=E, W0=W0, Rf=Rf, z0=z0, t=t, Rs=S.rot(z0, -t) @ Rf.T @ Rh, digits=dig, angles=ang, slip=S.app(h, W0) - (E + Rf @ (W0 - E0)), moved={f"{b}_{n}": m(f"{b}_{n}") for b in BONES})
def clean(M):
    """4x4 in metres -> centimetres, turned without shearing (between two moments the matrices are mixed)."""
    q = np.array(M, float); q[:3, 3] *= 100; U, _, V = np.linalg.svd(q[:3, :3]); q[:3, :3] = U @ V; return q
if __name__ == "__main__":
    import pathlib, sys, time; R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / q) for q in ("hand", "take", "src")]; import rim, bones, join, fur; S = rim.S; t0 = time.time(); B = bones.Bones(); Z = np.load(R / "alien" / "cache" / "listener_fine_rest.npz"); V = Z["body/v"].astype(float); names = [str(b) for b in Z["bones"]]; hands = {}
    for n in "RL":
        f, _, _ = rim.flesh(n); k = round_elbow(V, n, S); w = np.stack([np.where(np.array([names[i] == f"{b}_{n}" for i in range(len(names))])[Z["body/i"][k]], Z["body/w"][k], 0).sum(1) for b in BONES], 1); hands[n] = (f, Glue(f.V, V[k], w, n, S), k, w / np.maximum(w.sum(1, keepdims=True), 1e-9)); print(n, len(k), "of their points, at least", round(float((w.sum(1) / Z["body/w"][k].sum(1)).min()), 3), "of their weight known;", len(hands[n][1].i), "+", len(hands[n][1].j), "of mine", f"{time.time() - t0:.1f} s", flush=True)
    for t in [float(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "20.6,21.5,22,22.5,23,23.6,24.3,25").split(",")]:
        M = B.at(B.moments(t, "mirror")); m = lambda b: clean(M[bones.NAMES.index(b)]); out = []
        for n in "RL":
            f, g, k, w = hands[n]; I = turns(m, n, S); F = np.array([1 if n == "R" else -1, 1, 1.]); H = np.einsum("nb,bij->nij", w, np.stack([I["moved"][f"{b}_{n}"][:3] for b in BONES])); T = np.einsum("nij,nj->ni", H[..., :3], V[k]) + H[..., 3]; zt = join.to_hand(V[k], n)[:, 2]; edge = T[abs(zt + 46.8) < .35]; zm = join.to_hand(f.V, n)[:, 2]; near = np.where((zm > -52) & (zm < -42))[0]; res = []
            for P in (f.points(I), g.move(f.points(I), I["moved"])): d = np.sqrt((((edge[:, None] - P[near][None]) ** 2).sum(2)).min(1)); res.append(f"{np.median(d) * 10:4.1f} / {d.max() * 10:5.1f}")
            out.append(f"{n}: bones apart {np.linalg.norm(I['slip']):5.1f} cm, edge of their skin from mine before {res[0]} mm, now {res[1]} mm")
        print(f"{t:5.2f} s  " + "   ".join(out), flush=True)
    print(f"all {time.time() - t0:.1f} s   (middle / largest distance to my nearest point; my points lie about 1 mm apart)")
