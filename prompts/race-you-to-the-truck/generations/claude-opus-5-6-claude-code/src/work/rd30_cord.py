"""rd30_cord.py who : the drawcord in the hem of the riding jacket: close to the hem the cloth may leave its place by about 3 cm only (back) or 4.5 cm (front), 20 cm higher as far as the simulation let it; parts _1 _2 _3 of sim_ and simx_ (raw ones are kept as _raw)"""
import sys, os, shutil; sys.path.insert(0, "/root/collie/work"); sys.path.insert(0, os.environ["KIN"]); import numpy as np, ride, rd30_kin as K; D = "/root/collie/cache/rd30/"; who = sys.argv[1]; B = K.Body(who); z = np.load(D + "bind_%s_jacket.npz" % who); v, b = z["v"], z["border"]; C = np.asarray(ride.C.tau, float)
L = [np.where(b == i)[0] for i in range(len(z["lc"]))]; h = min((l for l in L if len(l) > 30 and np.ptp(v[l][:, 0]) > .22), key=lambda l: v[l][:, 2].mean()); st = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1)); aw = (np.isin(z["wi"], [i for q, i in B.ix.items() if q.startswith(("upperarm", "lowerarm", "wrist", "meta", "finger"))]) * z["ww"]).sum(1)
az = np.arctan2(v[:, 0], -v[:, 1]); ha = np.arctan2(v[h][:, 0], -v[h][:, 1]); o = np.argsort(ha); zh = np.interp(az, np.r_[ha[o] - 2 * np.pi, ha[o], ha[o] + 2 * np.pi], np.tile(v[h][o, 2], 3)); up = st((v[:, 2] - zh) / .20); near = .024 + .018 * st((v[:, 1] + .02) / .10); up = np.maximum(up, st((aw - .02) / .28)); lim = near
for i, f0 in ((1, 0), (2, 370), (3, 750)):
    p = [D + "%s_%s_jacket_%d" % (k, who, i) for k in ("sim", "simx")]
    for q in p:
        if not os.path.exists(q + "_raw.npy"): shutil.move(q + ".npy", q + "_raw.npy")
    of, x = np.load(p[0] + "_raw.npy"), np.load(p[1] + "_raw.npy"); m0 = m1 = 0
    for f in range(len(of)):
        d = of[f].astype(float) / 200000; m = np.linalg.norm(d, axis=1); s = up + (1 - up) * lim * np.tanh(m / lim) / np.maximum(m, 1e-9); a = K.lerp_args(who, float(np.interp((f0 + f) / 30, C, np.arange(len(C))))); a["tau"] = (f0 + f) / 30; R = B.solve(a)["R"]; A = np.einsum("nk,nkij->nij", z["ww"], R[z["wi"]]); x[f] -= np.einsum("nij,nj->ni", A, d * (1 - s)[:, None]).astype(np.float32); of[f] = np.round(d * s[:, None] * 200000).astype(np.int16); m0 = max(m0, m[h].max()); m1 = max(m1, (m * s)[h].max())
    np.save(p[0] + ".npy", of); np.save(p[1] + ".npy", x); print("CORD", who, i, "hem leaves its place at most mm: before %.0f after %.0f" % (m0 * 1000, m1 * 1000), "points held", int((up < .99).sum()), flush=True)
