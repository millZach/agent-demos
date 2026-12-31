"""head, neck and collar of the movement without the card: ./W -p -m 1 -t 1 src/woman/peekhead.py out.ppm side|front|film 8.9 9.2 ...   (red: skin of the neck that taketuck moves)"""
import sys; sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np
from woman import take, pose, jaw
from woman.through import zbuf, fr, D
from common import film


def head(t, J, S, U, first, R):
    n = "head_up" if SW[0] < t < SW[1] else "head_click"; s = S[n]; v = s["v"].astype(float)
    if n == "head_up": v = v + (jaw.jawed(R[0], float(J["n"]["jaw"]) - R[1], R[2]) - R[0]) @ R[3].T * 1e-3
    M = [m @ i for m, i in zip((fr(J["Rh"], J["head"]), fr(J["Rn"], J["C7"]), fr(J["Rc"], J["T12"])), s["inv"])]; h = sum(s["w"][q][:, None] * (v @ M[q][:3, :3].T + M[q][:3, 3]) for q in range(3)); h[s["i"]] += U[n][int(round(t * 60)) - first] * 2e-6; return n, h


def both(t, J, S, U, first, R, N2, mk):
    """all skin of head and neck as moving.py draws it: before and after the yawn one net, while she yawns the head of one on the neck of the other"""
    global SW
    on, keep = SW[0] < t < SW[1], SW; SW = (98, 99); _, h = head(t, J, S, U, first, R); f = S["head_click"]["f"]; f = f[mk[f].all(1)]; SW = keep
    if not on: return h, f
    h = N2.click(h, J); g = S["head_up"]["f"]; SW = (0, 99); _, u = head(t, J, S, {"head_up": np.zeros((U["head_up"].shape[0], 1, 3), "f4")}, first, R); SW = keep; return np.concatenate([h, N2.up(u, J)]), np.concatenate([f, g[N2.stay(g)] + len(h)])


def setup():
    global SW
    S = {n: dict(np.load(f"{D}/skin_{n}.npz")) for n in ("head_click", "head_up")}; U = {n: np.load(f"{D}/tuck_{n}.npy", mmap_mode="r") for n in S}; jk = pose.at("up"); j0 = pose.numbers("up")["jaw"]; r = np.load(f"{env.CACHE}/head_up.npz")["rest"][np.load(f"{D}/low_head_up_0.220.npz")["i"]].astype(float); T = np.arange(8.6, 11.0, 1 / 60) + 1 / 120; a = np.array([take.body(t)["jaw"] for t in T]); i = np.flatnonzero(a > 2.6); SW = (T[i[0]], T[i[-1]]); return S, U, (r, j0, jaw.closing(r, j0, jk), jk["Rh"])


def main():
    out, view = sys.argv[1:3]; S, U, R = setup(); O = np.load(f"{D}/hoodie_take.npz"); Q = np.load(f"{D}/hoodie_take.npy", mmap_mode="r"); F, first = O["f"].astype(np.int64), int(O["first"]); W = H = 420; ims = []
    for t in sys.argv[3:]:
        t = float(t); J = take.at(t); J["n"] = take.numbers(t); n, h = head(t, J, S, U, first, R); X = Q[int(round(t * 60)) - first].astype(float) * float(O["unit"]) + O["mid"]; at = J["head"] + J["Rh"] @ [0, -.05, -.06]; z = dict(side=np.array([-1., 0, 0]), front=np.array([-.35, -1., 0]), left=np.array([1., 0, 0]), film=None)[view]
        if z is None: p, l, _ = film.cam("kitchen", t); z = at - np.array(p)
        z = z / np.linalg.norm(z); p = at - z * 1.2; x = np.cross(z, [0, 0, 1]); x /= np.linalg.norm(x); y = np.cross(z, x); f = 1500.
        def pr(V): q = V - p; d = q @ z; return np.stack([W / 2 + f * (q @ x) / d, H / 2 + f * (q @ y) / d, d], 1)
        Fh = S[n]["f"].astype(np.int64); c = h[Fh].mean(1); jk = pose.at("up" if n == "head_up" else "click"); v = S[n]["v"]; c = v[Fh].mean(1); a_, b_ = jk["C7"], jk["notch"]; u = np.clip((c - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1); mk = np.load(f"{D}/mask_{n}.npy") > -.03; Fh = Fh[mk[Fh].all(1)]
        Z, I = np.full((H, W), 99.), np.zeros((H, W), np.int64); zbuf(pr(h), Fh, Z, I); Zc, Ic = np.full((H, W), 99.), np.zeros((H, W), np.int64); zbuf(pr(X), F, Zc, Ic)
        def shade(V, T): q = V[T]; N = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; return .25 + .75 * np.abs(N @ (-z * .75 + x * .35 + np.array([0, 0, .5]))).clip(0, 1)
        moved = np.zeros(len(h)); moved[S[n]["i"]] = np.linalg.norm(U[n][int(round(t * 60)) - first] * 2e-6, axis=1) > .002; a, b = shade(h, Fh)[I], shade(X, F)[Ic]; col = np.where((moved[Fh].max(1)[I] > 0)[..., None], [1, .45, .4], [.95, .75, .6]); im = np.where((Z < Zc)[..., None], a[..., None] * col, b[..., None] * np.array([.6, .66, .75])); im[(Z > 90) & (Zc > 90)] = .1; ims.append((im * 255).clip(0, 255).astype("u1"))
    im = np.concatenate(ims, 1); open(out, "wb").write(b"P6 %d %d 255\n" % (im.shape[1], im.shape[0]) + im.tobytes())


if __name__ == "__main__": main()
