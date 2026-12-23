"""New sleeves for the stranger's late scene, without a simulation: the shirt is cut at the armholes and each sleeve is one piece of cloth from the armhole
(which moves with the simulated shirt) to a cuff that hangs on the upper arm. Cloth that is too long for the way it has to go lies in folds.
  py/bin/python face/sleeve.py            out/face/man_late_raw.npz (as baked by man.py) -> out/face/man_late.npz      about 20 s"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face"]
import numpy as np
import man, dance, longer, waist
from man import IX, MAN, smoothv

NT, NU = 112, 30; CUFF = .180; RC = .054


def turnlow(A, k, axis):
    """a round blur over a closed loop, k points wide"""
    n = A.shape[axis]; f = np.fft.rfft(A, axis=axis); s = [1] * A.ndim; s[axis] = -1; return np.fft.irfft(f * np.exp(-.5 * (2 * np.pi * np.arange(f.shape[axis]) / n * k) ** 2).reshape(s), n, axis=axis)


def pieces(F, cut, R):
    """of the faces to cut away only the one large piece at each shoulder; small ones elsewhere would be holes"""
    out = np.zeros(len(F), bool)
    for sg in (1, -1):
        left = cut & (np.sign(R[F].mean(1)[:, 0]) == sg)
        while left.any():
            i = np.flatnonzero(left); s = np.zeros(len(R), bool); s[F[i[np.argmax(sg * R[F[i]].mean(1)[:, 0] + .5 * R[F[i]].mean(1)[:, 2])]]] = True; n = 0
            while s.sum() != n:
                n = s.sum(); f = left & s[F].any(1); s[F[f]] = True
            if f.sum() > 60:
                out |= f; break
            left &= ~f
        print("cut at", "RL"[sg < 0], out.sum(), "of", cut.sum(), flush=True)
    return out


def hemrows(F, R, k):
    """the lowest k rows of the shirt: it was as long as a nightshirt"""
    E = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); u, c = np.unique(E[:, 0].astype(np.int64) * len(R) + E[:, 1], return_counts=True); u = u[c == 1]; b = np.unique(np.r_[u // len(R), u % len(R)]); low = np.zeros(len(R), bool); low[b[R[b, 2] < .95]] = True; out = np.zeros(len(F), bool)
    for _ in range(k):
        f = low[F].any(1); out |= f; low[F[f]] = True
    return out


def rays(O, D, R, F):
    """nearest hit of rays (outwards) with a mesh: triangle, weights, distance"""
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; A, B, C = R[T[:, 0]], R[T[:, 1]], R[T[:, 2]]; e1, e2 = B - A, C - A; tri, w, dist = [], [], []
    for o, d in zip(O, D):
        p = np.cross(d, e2); det = (e1 * p).sum(1); det = np.where(np.abs(det) < 1e-14, 1e-14, det); s = o - A; u = (s * p).sum(1) / det; q = np.cross(s, e1); v = (q * d).sum(1) / det; t = (q * e2).sum(1) / det; ok = (u > -.001) & (v > -.001) & (u + v < 1.001) & (t > .02); t = np.where(ok, t, 9); i = int(t.argmin()); tri.append(T[i]); w.append((1 - u[i] - v[i], u[i], v[i])); dist.append(t[i])
    return np.array(tri), np.array(w), np.array(dist)


FORE = ([0, .10, .22, .34, .48, .62, .76, .90, 1.0], [43, 44, 44.8, 44, 40.5, 35.5, 30.5, 27, 26])       # thickness of a forearm from elbow to wrist, mm, without the beads the model had


def even(u, r):
    """what every point of the forearm has to be multiplied with so that its outline is one long curve"""
    x = np.linspace(0, 1, 27); own = np.array([r[np.abs(u - q) < .03].mean() for q in x]); return np.clip(np.interp(u, *FORE) / 1000 / np.interp(u, x, own), .8, 1.25)


def arms(D, W):
    """a turned forearm gets thin when points are carried by two bones: give every point its own distance from the bone back"""
    for S in "RL":
        a, b = MAN.J["fore" + S], MAN.J["hand" + S]; L = np.linalg.norm(b - a); e = (b - a) / L; R = D[f"arm{S}_r"].astype(float); s = (R - a) @ e; r = np.linalg.norm(R - a - s[:, None] * e, axis=1); r = r * even(s / L, r); X = D[f"arm{S}_x"].astype(np.float64) * 1e-4; M = W[:, IX["fore" + S]]; N = W[:, IX["hand" + S]]; A = np.einsum("fij,j->fi", M[:, :3, :3], a) + M[:, :3, 3]; B = np.einsum("fij,j->fi", N[:, :3, :3], b) + N[:, :3, 3]; E = B - A; E /= np.linalg.norm(E, axis=1, keepdims=True)
        q = X - A[:, None]; t = np.einsum("fni,fi->fn", q, E); o = q - t[..., None] * E[:, None]; now = np.linalg.norm(o, axis=2); k = np.clip(r / np.maximum(now, 1e-4), .8, 1.6); w = smoothv(-.005, .050, t) * smoothv(.93, .76, s / L) * smoothv(-.012, .035, s); X = X + o * ((k - 1) * w)[..., None]; D[f"arm{S}_x"] = np.clip(np.round(X * 1e4), -32767, 32767).astype(np.int16); print(f"arm{S}: thickness was {now[:, (s > .06) & (s < .2)].mean() / r[(s > .06) & (s < .2)].mean():.2f} of its own", flush=True)


def sit():
    raw = f"{HERE}/out/face/man_sit_raw.npz"
    if not os.path.exists(raw):
        os.replace(f"{HERE}/out/face/man_sit.npz", raw)
    d = np.load(raw); D = {k: d[k] for k in d.files}; arms(D, np.stack([man.bones(t) for t in D["T"]])); t = f"{HERE}/out/face/.man_sit.npz"; np.savez(t, **D); os.replace(t, f"{HERE}/out/face/man_sit.npz"); print("sit: done")


def main():
    clk = time.time(); raw = f"{HERE}/out/face/man_late_raw.npz"; d = np.load(raw); D = longer.grow({k: d[k] for k in d.files}); R, F = D["shirt_r"].astype(float), D["shirt_f"]; X = D["shirt_x"].astype(np.float32) * 1e-4; T = D["T"]; n = len(T); drop = np.zeros(len(R), bool); W = np.stack([man.bones(t) for t in T]); arms(D, W); print(f"read {time.time() - clk:.0f} s", flush=True)
    names = [str(x) for x in D["names"]]
    for S in "RL":
        a, h = MAN.J["arm" + S], MAN.J["hand" + S]; e = (h - a) / np.linalg.norm(h - a); up = np.cross(e, [0, 1., 0]); up *= np.sign(up[2]); fw = np.cross(up, e); fw *= np.sign(fw[1]); th = 2 * np.pi * np.arange(NT) / NT; dirs = np.cos(th)[:, None] * up + np.sin(th)[:, None] * fw
        # where the seam runs: at the top on the shoulder joint, below where the torso begins
        S_ = np.linspace(-.01, .10, 23); dist = np.stack([rays(a + s * e + 0 * dirs, dirs, R, F)[2] for s in S_]); s0 = np.array([S_[min(len(S_) - 1, int(np.argmax(dist[:, i] < .092)) if (dist[:, i] < .092).any() else len(S_) - 1)] for i in range(NT)]); s0 = turnlow(np.maximum(s0, .0), 6, 0) + .004; print(S, "seam from", np.round(s0.min(), 3), "to", np.round(s0.max(), 3), "hit", np.round(dist.min(), 3), flush=True)
        t0, w0, d0 = rays(a + s0[:, None] * e, dirs, R, F); t1, w1, d1 = rays(a + (s0[:, None] - .022) * e, dirs, R, F); L0 = np.einsum("fijk,ij->fik", X[:, t0], w0); L1 = np.einsum("fijk,ij->fik", X[:, t1], w1)
        L0, L1 = turnlow(L0, 1.6, 1), turnlow(L1, 3., 1); al = (R - a) @ e; q = R - a - al[:, None] * e; r = np.linalg.norm(q, axis=1); ang = np.arctan2(q @ fw, q @ up) % (2 * np.pi); sm = np.interp(ang, np.r_[th, 2 * np.pi], np.r_[s0, s0[0]]); dm = np.interp(ang, np.r_[th, 2 * np.pi], np.r_[d0, d0[0]]); drop |= (np.sign(R[:, 0]) == np.sign(a[0])) & (al > sm + .010) & (r < np.maximum(dm + .012, .085)) & (r < .125)
        # the arm in every frame
        M = W[:, IX["arm" + S]]; J = np.einsum("fij,j->fi", M[:, :3, :3], a) + M[:, :3, 3]; E, U, V = [np.einsum("fij,j->fi", M[:, :3, :3], v) for v in (e, up, fw)]; rise = np.clip(E[:, 2], 0, 1); s1 = CUFF - .030 * rise ** 2; g = np.array([0, 0, -1.]) - np.einsum("fi,i->f", E, np.array([0, 0, -1.]))[:, None] * E
        # the cuff turns so that the cloth is not wrung
        ph = np.zeros(n); c0 = L0.mean(1); q = L0 - c0[:, None]; qu, qv = np.einsum("fik,fk->fi", q, U), np.einsum("fik,fk->fi", q, V); ph = np.angle(((qu + 1j * qv) * np.exp(-1j * th)).sum(1)); ph = np.unwrap(ph); ph = np.array([np.average(ph, weights=np.exp(-.5 * ((np.arange(n) - i) / 4.) ** 2)) for i in range(n)]) * .8; cs, sn = np.cos(th[None] + ph[:, None]), np.sin(th[None] + ph[:, None])
        ring = cs[..., None] * U[:, None] + sn[..., None] * V[:, None]; C1 = J + s1[:, None] * E + .008 * g; P1 = C1[:, None] + RC * ring * (1 + .05 * np.sin(2 * th + 1.) + .035 * np.sin(3 * th + 2.2 + (S == "L")))[None, :, None]
        way = np.linalg.norm(P1 - L0, axis=2, keepdims=True); T0 = L0 - L1; T0 /= np.linalg.norm(T0, axis=2, keepdims=True) + 1e-9; T0 = .55 * T0 + .45 * E[:, None]; T0 = turnlow(T0, 5., 1); T0 *= way * .9; T1 = E[:, None] * way * .8; u = np.linspace(0, 1, NU)[None, :, None, None]; B = lambda x: x[:, None]
        P = (2 * u ** 3 - 3 * u ** 2 + 1) * B(L0) + (u ** 3 - 2 * u ** 2 + u) * B(T0) + (-2 * u ** 3 + 3 * u ** 2) * B(P1) + (u ** 3 - u ** 2) * B(T1)
        sk = D[f"arm{S}_r"].astype(float); sa = (sk - a) @ e; sr = np.linalg.norm(sk - a - sa[:, None] * e, axis=1); prof = np.array([sr[np.abs(sa - x) < .012].max() if (np.abs(sa - x) < .012).any() else .056 for x in np.linspace(0, .24, 17)]) + .0045; prof[:2] = np.maximum(prof[:2], .058)

        def out(P):
            """nothing goes through the arm"""
            q = P - J[:, None, None]; s = np.einsum("fuik,fk->fui", q, E); o = q - np.maximum(s, 0)[..., None] * E[:, None, None]; r = np.linalg.norm(o, axis=3); need = np.interp(np.maximum(s, 0), np.linspace(0, .24, 17), prof); k = np.maximum(0, need - r); k *= smoothv(-.06, -.01, s); return P + o / (r[..., None] + 1e-6) * k[..., None]
        for i in range(10):
            P = out(P); m = P.copy(); m[:, 1:-1] = .5 * P[:, 1:-1] + .125 * (P[:, :-2] + P[:, 2:]) + .125 * (np.roll(P, 1, 2)[:, 1:-1] + np.roll(P, -1, 2)[:, 1:-1]); P = m
        P = out(P)
        # folds: cloth that has too little way to go lies in waves; the rest falls in soft long ones
        du = np.gradient(P, axis=1); dt = np.roll(P, -1, 2) - np.roll(P, 1, 2); N = np.cross(du, dt); N /= np.linalg.norm(N, axis=3, keepdims=True) + 1e-9; mid = P.mean(2, keepdims=True); N *= np.sign(np.einsum("fuik,fuik->f", N, P - mid))[:, None, None, None]
        length = np.linalg.norm(np.diff(P, axis=1), axis=3).sum(1); full = np.linalg.norm((a + CUFF * e + RC * dirs) - np.einsum("ijk,ij->ik", R[t0], w0), axis=1) * 1.06; slack = np.clip(1 - length / full, 0, .5); slack = turnlow(slack, 5., 1); uu = np.linspace(0, 1, NU)[:, None]; seed = 0. if S == "R" else 2.1
        wob = .9 * np.sin(2 * th + .7 + seed) + .55 * np.sin(5 * th + 1.9 * seed) + .4 * np.sin(3 * th - 1.1); waves = np.sin(2 * np.pi * 4.2 * uu + 1.5 * wob + 2.2 * np.sin(2 * np.pi * uu * .8 + th)); lam = .17 / 4.2; amp = np.minimum(.0085, lam / np.pi * np.sqrt(slack + 1e-9)) * .85
        longs = np.sin(6 * th + 2.1 * uu + seed) * .55 + np.sin(9 * th - 1.6 * uu + 1.3 + seed) * .35 + np.sin(4 * th + 3 * uu + 2.6) * .5; env = np.sin(np.pi * np.clip(uu * .93 + .05, 0, 1)) ** .7; end = smoothv(.0, .16, uu)
        off = amp[:, None] * (waves * env)[None] + (.0019 * longs * end)[None] + .0022; hem = -.0011 * np.exp(-((uu - .865) / .018) ** 2) + .0006 * smoothv(.88, .92, uu); P = P + N * (off + hem[None])[..., None]; P = out(P)
        # the cuff is turned in
        inn = P[:, -1:] - ring[:, None] * .0032 - E[:, None, None] * .001; inn2 = P[:, -3:-2] - ring[:, None] * .0040; far = J + (s1 - .040)[:, None] * E; plug = far[:, None, None] + .026 * ring[:, None]; P = np.concatenate([P, inn, inn2, plug], 1); nu = NU + 3        # plug: inside, the cloth lies on the arm, so nobody looks through
        I = (np.arange(nu)[:, None] * NT + np.arange(NT)[None]); Q = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)
        if np.einsum("ij,ij->i", np.cross(P[0].reshape(-1, 3)[Q[:, 1]] - P[0].reshape(-1, 3)[Q[:, 0]], P[0].reshape(-1, 3)[Q[:, 3]] - P[0].reshape(-1, 3)[Q[:, 0]]), N[0].reshape(-1, 3)[np.minimum(Q[:, 0], NU * NT - 1)]).mean() < 0:
            Q = Q[:, ::-1]
        t2 = np.abs(th - np.pi); rest = np.zeros((nu, NT, 3)); rest[..., 0] = t2 * .068 + (3. if S == "L" else 2.); un = np.r_[np.linspace(0, 1, NU), 1.01, .96, .8]; rest[..., 2] = 1.47 - .165 * un[:, None]
        name = "sleeve" + S; D[name + "_x"], D[name + "_f"], D[name + "_r"] = np.clip(np.round(P.reshape(n, -1, 3) * 1e4), -32767, 32767).astype(np.int16), Q.astype(np.int32), rest.reshape(-1, 3).astype(np.float32); names = [x for x in names if x != name] + [name]; print(f"{name}: slack up to {slack.max():.2f}, longest way {length.max():.3f} m, shortest {length.min():.3f}, turn {np.degrees(ph.min()):.0f} to {np.degrees(ph.max()):.0f}, {time.time() - clk:.0f} s", flush=True)
    keep = ~pieces(F, drop[F].any(1), R); keep &= ~hemrows(F, R, 5); G = F[keep]; used = np.unique(G); new = -np.ones(len(R), int); new[used] = np.arange(len(used)); D["shirt_f"], D["shirt_x"], D["shirt_r"] = new[G].astype(np.int32), D["shirt_x"][:, used], D["shirt_r"][used]; D["names"] = np.array(names); dance.dance(D, W, NU * NT); dance.tempo(D); waist.tuck(D); t = f"{HERE}/out/face/.man_late.npz"; np.savez(t, **D); os.replace(t, f"{HERE}/out/face/man_late.npz"); print(f"shirt keeps {keep.sum()} of {len(F)} faces, {time.time() - clk:.0f} s")


if __name__ == "__main__":
    sit() if "sit" in sys.argv else main()
