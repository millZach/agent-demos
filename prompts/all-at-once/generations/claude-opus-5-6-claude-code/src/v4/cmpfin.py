"""venv/bin/python v4/cmpfin.py [STATE] : every even picture of the final against the approved preview picture of the same moment; every odd one against the middle of its neighbours (light only). Also decodes every file fully. STATE = file with the pictures already found good, so that a second call only looks at new ones."""
import cv2, os, sys, glob, json, numpy as np
from multiprocessing import Pool
cv2.setNumThreads(1); os.environ["OPENCV_LOG_LEVEL"] = "ERROR"
K = {"f": ("v4/fv/%04d.jpg", "v4/pv2/%04d.jpg", range(2366), (1440, 2560)), "v": ("utopia/fv/%05d.jpg", "utopia/pv/%05d.jpg", range(96, 996), (1440, 2560)), "r": ("utopia/fvr/%05d.jpg", "utopia/pvr/%05d.jpg", range(193), None)}
def one(a):
    k, i = a; F, P, _, S = K[k]; f = F % i
    if not (os.path.exists(f) and os.path.getsize(f)): return None
    if open(f, "rb").read()[-2:] != b"\xff\xd9": return [k, i, "CUT OFF", 0]
    A = cv2.imread(f)
    if A is None or (S and A.shape[:2] != S) or (k == "r" and A.shape[0] != (4800 if i > 132 else 3200)): return [k, i, "BROKEN", 0]
    m = round(float(A[::4, ::4].mean()), 3)
    if i % 2: return [k, i, "", m]
    B = cv2.imread(P % (i // 2))
    if B is None: return [k, i, "NO PARTNER", m]
    z, thr, big, lim = (11, 40, 250, 4.) if k == "f" else (7, 16, 60, 1.5)          # the finest moss follows the picture size
    W = (B.shape[1], B.shape[0]) if k != "r" else (1600, 1600); A, B = (cv2.blur(cv2.resize(X, W, interpolation=cv2.INTER_AREA).astype(np.float32), (z, z)) for X in (A, B)); D = np.abs(A - B).max(2); n, l, st, c = cv2.connectedComponentsWithStats((D > thr).astype(np.uint8)); L = sorted([(int(s[4]), int(s[0]), int(s[1])) for s in st[1:] if s[4] > big])[::-1]
    return [k, i, "" if not L and D.mean() < lim else f"DIFFERS mean {D.mean():.2f} largest {D.max():.0f} patches {len(L)} {L[:2]}", m, round(float(D.mean()), 2), round(float(D.max()))]
if __name__ == "__main__":
    os.nice(5); T = sys.argv[1] if len(sys.argv) > 1 else None; old = json.load(open(T)) if T and os.path.exists(T) else {}; J = [(k, i) for k in K for i in K[k][2] if f"{k}{i}" not in old]
    with Pool(32) as p: R = [r for r in p.map(one, J, chunksize=4) if r]
    for r in R:
        if not r[2]: old[f"{r[0]}{r[1]}"] = r[3:]
    if T: json.dump(old, open(T, "w"))
    print("new", len(R), "good in all", len(old), {k: sum(q[0] == k for q in old) for k in K}); E = [v for v in old.values() if len(v) > 1]
    if E: print("even ones against the preview: mean", round(float(np.mean([v[1] for v in E])), 2), "worst mean", max(v[1] for v in E), "worst spot", max(v[2] for v in E))
    [print(r) for r in [r for r in R if r[2]][:25]]
    for k in "fvr":          # an odd picture must have the light between its neighbours
        X = [(abs(old[f"{k}{i}"][0] - (old[f"{k}{i-1}"][0] + old[f"{k}{i+1}"][0]) / 2), i) for i in K[k][2] if i % 2 and all(f"{k}{j}" in old for j in (i - 1, i, i + 1))]
        if X: print(k, "odd ones", len(X), "largest light difference to the middle of the neighbours", [(round(a, 2), i) for a, i in sorted(X)[::-1][:4]])
