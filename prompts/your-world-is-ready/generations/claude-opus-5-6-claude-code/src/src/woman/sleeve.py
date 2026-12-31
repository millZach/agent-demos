"""sleeve.py: after the stretch the slack of the right sleeve sits bunched round the elbow; when the arm comes down it tips over and lies on the forearm like the end of a short sleeve (10.65 to 11.0 s).
Here this part of the sleeve is spread into a soft tube, the arm stays inside. Runs once after takefinish.py; what was there before is kept in sleeve_before.npy.
  ./W -p -m 1 -t 2 src/woman/sleeve.py [rounds] [try]        try: writes hoodie_try.npy only"""
import os, sys, time
sys.path.insert(0, "/root/worlds/src")
from woman import env
import numpy as np, scipy.sparse as sp
from woman import take, nets
D = f"{env.CACHE}/take"; T0, T1 = (10.92, 11.12) if take.START else (10.54, 10.68)          # with the start the arm comes down later


def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def arm(J, s): return [(np.asarray(J["sh" + s]), np.asarray(J["el" + s]), .054, .047), (np.asarray(J["el" + s]), np.asarray(J["wr" + s]), .046, .036)]          # upper arm and forearm with the room the cloth needs
def out(X, bones):
    """nothing of the cloth may lie nearer to the bones than the arm is thick"""
    for a, b, r0, r1 in bones:
        d = b - a; u = np.clip((X - a) @ d / (d @ d), 0, 1); q = X - a - u[:, None] * d; n = np.linalg.norm(q, axis=1) + 1e-9; r = r0 + (r1 - r0) * u; X = X + q / n[:, None] * np.maximum(r - n, 0)[:, None]
    return X


def main(rounds, trying):
    t0 = time.time(); O = np.load(f"{D}/hoodie_take.npz"); p, keep = f"{D}/hoodie_take.npy", f"{D}/sleeve_before.npy"; Q = np.load(p); F, C, nm, a, unit, mid = O["f"], O["c"], [str(x) for x in O["names"]], int(O["first"]), float(O["unit"]), O["mid"]; k0 = int(T0 * 60) - a
    if os.path.exists(keep) and os.path.getmtime(keep) >= os.path.getmtime(f"{D}/hoodie_take.npz"): Q[k0:] = np.load(keep)                                    # a second run starts from the simulation again
    elif not trying: np.save(keep, Q[k0:])
    n = Q.shape[1]; m = C[:, 0, 5].astype(int) == nm.index("SR"); v = np.full(n, -1.); v[F[m].ravel()] = C[m][:, :, 1].ravel(); w = ss(.015, .07, v) * ss(.455, .37, v); w[v < 0] = 0; i = np.flatnonzero(w > 0); uu = np.zeros(n); uu[F[m].ravel()] = C[m][:, :, 0].ravel(); ph = 2 * np.pi * uu[i] / .477; vi = v[i]
    fold = .0085 * np.maximum(0, np.sin(2 * np.pi * (vi / .062 + .42 * np.sin(ph + .6) + .16 * np.sin(2 * ph)))) ** 1.5 * (.55 + .45 * np.sin(ph * 1 + vi * 21)) * ss(.05, .12, vi) * ss(.40, .30, vi)
    A = nets.neighbours(n, F).tocsr().astype("f8"); W = (sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A)[i]; e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(e, axis=0, return_counts=True); print("points", len(i), "| open edges among them", int(np.isin(u[c == 1], i).all(1).sum()), end=" | "); far = 0
    for k in range(k0, len(Q)):
        t = (k + a) / 60; g = float(ss(T0, T1, t))
        if g == 0: continue
        X = Q[k].astype(float) * unit + mid; Y = X.copy(); B = arm(take.at(t), "R"); wi = w[i, None]
        for r in range(rounds):
            Y[i] += .6 * wi * (W @ Y - Y[i])
            if r % 10 == 9: Y[i] += wi * (out(Y[i], B) - Y[i])
        for _ in range(3): Y[i] += .5 * wi * (W @ Y - Y[i]); Y[i] += wi * (out(Y[i], B) - Y[i])
        d = np.min(np.stack([np.linalg.norm(Y[i] - (b0 + np.clip((Y[i] - b0) @ (b1 - b0) / ((b1 - b0) @ (b1 - b0)), 0, 1)[:, None] * (b1 - b0)), axis=1) for b0, b1, *_ in B]), 0); pick = [out(Y[i], [(b0, b1, 9., 9.)]) - Y[i] for b0, b1, *_ in B]; near = [np.linalg.norm(q, axis=1) for q in pick]; N = np.where((near[0] > near[1])[:, None], pick[0], pick[1]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9          # away from the nearer bone
        Y[i] += N * (fold * np.clip(1.3 - d / .080, .2, 1))[:, None]                                    # a few soft slanting folds, only outwards
        Z = X[i] + g * (Y[i] - X[i]); far = max(far, float(np.linalg.norm(Z - X[i], axis=1).max())); Q[k, i] = np.round((Z - mid) / unit).clip(-32767, 32767)
    q = f"{D}/hoodie_try.npy" if trying else p; np.save(f"{D}/part_{os.getpid()}.npy", Q); os.replace(f"{D}/part_{os.getpid()}.npy", q); print(f"moved at most {far * 100:.1f} cm, {time.time() - t0:.0f} s -> {q}")


if __name__ == "__main__": main(int(sys.argv[1]) if len(sys.argv) > 1 else 200, "try" in sys.argv)
