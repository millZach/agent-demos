"""rd30_crease.py : creases of a packed nylon rain jacket on back, shoulders and upper sleeves while they ride: long drag lines across the back and small crumple, fixed to the cloth, two sets that come and go slowly; added to the fine sheet (stage3/rd30_fine_<who>.npy); gone at the change-over to the finish"""
import sys, os; sys.path.insert(0, "/root/collie/work"); sys.path.insert(0, os.environ["KIN"]); import numpy as np, ride, rd30_kin as K; S = "/root/collie/cache/rd30/stage3/"; st = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1)); end = int(np.floor(float(ride.C.tau[4900]) * 30)) - 15
for who in ("woman", "man"):
    z = np.load(S + "rd30_%s.npz" % who); nm = [str(n) for n in z["names"]]; i = [k for k, n in enumerate(nm) if n.endswith("jacket")][0]; v = z["v"][z["start"][i]:z["start"][i + 1]].astype(float); B = K.Body(who); f = S + "rd30_fine_%s.npy" % who; raw = f[:-4] + "_raw.npy"
    if not os.path.exists(raw): os.rename(f, raw)
    q = np.load(raw); assert q.shape[1] == len(v), (q.shape, len(v)); sh, el, nk = B.J("upperarm01.R"), B.J("lowerarm01.R"), B.J("neck01"); hem = np.percentile(v[np.abs(v[:, 0]) < .12][:, 2], .5); arm = st((np.abs(v[:, 0]) - sh[0] + .01) / .05); front = st((v[:, 1] - .03) / .05) * (1 - arm)
    d_arm = np.clip(((np.c_[np.abs(v[:, 0]), v[:, 1:]] - sh) @ (el - sh)) / ((el - sh) @ (el - sh)), 0, 2); m = (1 - .75 * front) * st((v[:, 2] - hem - .05) / .10 + arm) * st((nk[2] + .005 - v[:, 2]) / .03) * (1 - arm * st((d_arm - .75) / .5)); rng = np.random.default_rng(31 if who == "woman" else 47)
    def field(lx, lz, n):
        k = np.stack([rng.normal(0, 1, n) * 2 * np.pi / lx, rng.normal(0, 1, n) * 2 * np.pi / lx, rng.choice([-1, 1], n) * rng.uniform(.65, 1.35, n) * 2 * np.pi / lz], 1); p = rng.uniform(0, 6.283, n); a = np.zeros(len(v))
        for c, d in zip(k, p): a += np.sin(v @ c + d)
        a /= np.sqrt(n / 2); return np.clip(1 - np.abs(a) / .85, 0, 1) ** 1.6
    long_ = [field(.26, .085, 14) * field(.40, .22, 8) ** .5 for _ in range(2)]; small = [field(.055, .055, 22) for _ in range(2)]; mass = (np.abs(v[:, 0]) < 9); print("CREASE", who, "points", len(v), "with creases", int((m > .3).sum()))
    H = [m * (4.6 * a + 1.3 * b) for a, b in zip(long_, small)]; o = q.copy(); most = 0          # millimetres
    for t in range(min(len(q), end + 15)):
        w = .5 + .5 * np.sin(6.283 * .21 * t / 30 + (0 if who == "woman" else 2)); h = (H[0] * (.35 + .65 * w) + H[1] * (.35 + .65 * (1 - w))) * (1 - st((t - end + 12) / 12)); r = q[t] / 10.0 + h; most = max(most, r.max()); o[t] = np.round(np.clip(r * 10, -127, 127)).astype(np.int8)
    np.save(f, o); print("CREASE", who, "added mm: middle %.2f, 95 %% %.2f; highest place altogether %.1f; from frame %d on unchanged %s" % (np.median(H[0][m > .5]), np.percentile(H[0], 95), most, end, np.array_equal(o[end:], q[end:])), o.shape, flush=True)
