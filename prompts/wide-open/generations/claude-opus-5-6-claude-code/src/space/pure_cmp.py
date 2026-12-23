"""Compares film frames written by space/pure.py:  py/bin/python space/pure_cmp.py ALONE.pkl[,ALONE2.pkl ...] LONG.pkl [all]      says what stands, shines or is set differently. Nothing counted: things smaller than a thousandth of a degree, lamps without light"""
import sys, pickle, collections, numpy as np
A = {}
for f in sys.argv[1].split(","): A.update(pickle.load(open(f, "rb")))
B = pickle.load(open(sys.argv[2], "rb")); full = "all" in sys.argv; bad = 0
ang = lambda size, p, e: np.degrees(size / np.maximum(np.linalg.norm(p - e, axis=-1), .01))
for f in sorted(set(A) & set(B)):
    L = collections.OrderedDict()
    for k in (0, 1, 2):
        a, b = A[f][k], B[f][k]; e = a["eye"][:3, 3]
        if np.abs(a["eye"] - b["eye"]).max() > 1e-5: L["our eyes"] = np.abs(a["eye"] - b["eye"]).max()
        for n in sorted(set(a["lamps"]) | set(b["lamps"])):
            x, y = a["lamps"].get(n), b["lamps"].get(n); w = [0 if z is None else z[1] for z in (x, y)]
            if max(w) < 1e-6: continue
            if x is None or y is None: L[f"lamp {n}, only in the {'long' if x is None else 'short'} run"] = f"{max(w):.3g} W, {np.linalg.norm(np.array((x or y)[5:21]).reshape(4, 4)[:3, 3] - e):.3g} m away, shines on {(x or y)[-1]}"
            elif max(abs(p - q) for p, q in zip(x[1:21], y[1:21])) > 1e-4 * max(1, w[0]) or x[21:] != y[21:]: L[f"lamp {n}"] = f"{w[0]:.4g} / {w[1]:.4g} W, moved {np.abs(np.array(x[5:21]) - np.array(y[5:21])).max():.3g}"
        for n in sorted(set(a["things"]) | set(b["things"])):
            x, y = a["things"].get(n, {}), b["things"].get(n, {})
            for kind in sorted((set(x) | set(y)) - {"radius"}):
                p, q = x.get(kind), y.get(kind); big = max(ang(np.linalg.norm(z[2] - z[1]), (z[1] + z[2]) / 2, e) for z in (p, q) if z)
                if big < 1e-3: continue
                if not p or not q: L[f"thing {n} ({kind}), only in the {'long' if not p else 'short'} run"] = f"{big:.3g} degrees wide"
                elif p[0] != q[0]: L[f"thing {n} ({kind})"] = f"{p[0]} / {q[0]} points"
                else:
                    d = ang(np.linalg.norm(p[3] - q[3], axis=1), p[3], e).max()
                    if d > 1e-3: L[f"thing {n} ({kind})"] = f"moved up to {d:.3g} degrees"
                    if "radius" in x and "radius" in y and np.abs(x["radius"][3] - y["radius"][3]).max() > 1e-6 + 1e-4 * x["radius"][2]: L[f"thing {n} radius"] = np.abs(x["radius"][3] - y["radius"][3]).max()
        for n in sorted(set(a["copies"]) | set(b["copies"])):
            Q = []
            for z in (a["copies"].get(n), b["copies"].get(n)):
                if z is None: z = np.zeros((0, 16))
                M = z[:, 3:15].reshape(-1, 3, 4); size = np.linalg.norm(M[:, :, :3], axis=1).max(1) * z[:, 15] if len(z) else np.zeros(0); Q.append(z[ang(size, M[:, :, 3], e) > 1e-3] if len(z) else z)
            p, q = Q
            if len(p) != len(q): L[f"copies {n}"] = f"{len(p)} / {len(q)}"
            elif len(p):
                d = ang(np.linalg.norm(p[:, [6, 10, 14]] - q[:, [6, 10, 14]], axis=1), p[:, [6, 10, 14]], e).max(); s = np.abs(p[:, 3:15].reshape(-1, 3, 4)[:, :, :3] - q[:, 3:15].reshape(-1, 3, 4)[:, :, :3]).max()
                if d > 1e-3 or s > 1e-3: L[f"copies {n}"] = f"moved up to {d:.3g} degrees, turned or grown {s:.3g}"
        for n in sorted(set(a["moving"]) & set(b["moving"]), key=str):
            x, y = a["moving"][n], b["moving"][n]
            if n[2].endswith("rotation_quaternion") and abs(x + y) < 1e-5: continue          # q and -q are the same turn
            if abs(x - y) > 1e-4 * max(1, abs(x)): L[f"value {n[1]} {n[2]}[{n[3]}]"] = f"{x:.5g} / {y:.5g}"
        if k == 1:
            m = {(n[1]) for n in set(a["moving"]) | set(b["moving"])}
            for key in ("static", "scene"):
                for n in sorted(set(a[key]) & set(b[key]), key=str):
                    if a[key][n] != b[key][n] and "bpy_struct" not in str(a[key][n]): L[f"set {n}"] = f"{a[key][n]} / {b[key][n]}"
            if full:
                for n in sorted(set(a["moving"]) ^ set(b["moving"]), key=str): L[f"(key only in one run) {n[1]} {n[2]}[{n[3]}]"] = ""
    bad += len(L); print(f"--- film {f} (own {A[f][1]['own']:.2f}): " + ("the same" if not L else f"{len(L)} differences"))
    C = collections.Counter()
    for n, v in L.items():
        k = n.split("_")[0]; C[k] += 1          # "thing maloca", "thing butterfly": three of each are enough to know
        if full or C[k] <= 3: print("   ", n, ":", v)
print("ALL THE SAME" if not bad else f"{bad} differences")
