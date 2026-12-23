"""Stretched or torn places in the danced clothes: py/bin/python people/spikes.py [seat ...]     per garment: worst edge (times its first length), how many over 1.8, when, and the fastest point (m/s)"""
import sys, os, numpy as np, core
for k in [int(x) for x in sys.argv[1:]] or range(2, 10):
    d = np.load(f"people/cache/body_{k}_late.npz"); T = np.load(f"assets/people_move/{k}_T.npy")
    for n in map(str, d["clothes"]):
        f = f"assets/people_move/{k}_{n}.npy"
        if len(d[f"{n}_f"]) and os.path.exists(f):
            X = np.load(f, mmap_mode="r"); E = core.edges(d[f"{n}_f"]); L0 = np.median([np.linalg.norm(X[i][E[:, 0]] - X[i][E[:, 1]], axis=1) for i in range(0, len(X), 40)], 0); w = []
            ok = L0 > .006
            for i in range(0, len(X), 6):
                r = np.linalg.norm(X[i][E[ok, 0]] - X[i][E[ok, 1]], axis=1) / L0[ok]; w.append((r.max(), int((r > 1.8).sum())))
            w = np.array(w); j = int(w[:, 0].argmax()); v = [np.linalg.norm(X[i + 1] - X[i], axis=1).max() * 30 for i in range(0, len(X) - 1, 3)]; print(k, n, f"worst {w[j, 0]:.1f} at {T[j * 6]:.1f} s, over 1.8: {int(w[:, 1].max())} of {ok.sum()}, fastest point {max(v):.1f} m/s at {T[int(np.argmax(v)) * 3]:.1f} s", flush=True)
