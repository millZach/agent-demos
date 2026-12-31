"""reads the dog recordings (AI4Animation SIGGRAPH 2018, CC BY-NC 4.0) and gives world positions of every joint.   python bvh.py  -> list of the fastest runs and the best jumps"""
import zipfile, numpy as np, sys
Z = "/root/collie/dl/mocap/MotionCapture.zip"
def load(name):
    L = zipfile.ZipFile(Z).read(name).decode("latin1").replace("\r", "").split("\n"); J, par, off, ch, st = [], [], [], [], []; i = 0
    while not L[i].startswith("MOTION"):
        w = L[i].split()
        if w and w[0] in ("ROOT", "JOINT"): J.append(w[1]); par.append(st[-1] if st else -1); off.append(None); ch.append([]); cur = len(J) - 1
        elif w and w[0] == "End": J.append(J[cur] + "_end"); par.append(st[-1]); off.append(None); ch.append([]); cur = len(J) - 1
        elif w and w[0] == "{": st.append(cur)
        elif w and w[0] == "}": st.pop(); cur = st[-1] if st else -1
        elif w and w[0] == "OFFSET": off[cur] = list(map(float, w[1:4]))
        elif w and w[0] == "CHANNELS": ch[cur] = w[2:]
        i += 1
    n = int(L[i + 1].split()[1]); dt = float(L[i + 2].split()[2]); D = np.array([list(map(float, x.split())) for x in L[i + 3:i + 3 + n] if x.strip()]); return J, par, np.array(off, float), ch, D, dt
def rot(ax, a):
    c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    return np.stack([np.stack(r, -1) for r in {"X": ((o, z, z), (z, c, -s), (z, s, c)), "Y": ((c, z, s), (z, o, z), (-s, z, c)), "Z": ((c, -s, z), (s, c, z), (z, z, o))}[ax]], -2)
def fk(name):
    J, par, off, ch, D, dt = load(name); n = len(D); P = np.zeros((n, len(J), 3)); R = np.zeros((n, len(J), 3, 3)); k = 0
    for j in range(len(J)):
        r = np.broadcast_to(np.eye(3), (n, 3, 3)).copy(); t = np.broadcast_to(off[j], (n, 3)).copy()
        for c in ch[j]:
            v = D[:, k]; k += 1
            if c.endswith("position"): t[:, "XYZ".index(c[0])] = v + (0 if par[j] < 0 else 0)
            else: r = r @ rot(c[0], np.radians(v))
        if par[j] < 0: P[:, j], R[:, j] = t, r
        else: P[:, j] = P[:, par[j]] + np.einsum("nij,nj->ni", R[:, par[j]], t); R[:, j] = R[:, par[j]] @ r
    return J, par, P / 100., R, dt                      # metres, y is up
def look(name):
    J, par, P, R, dt = fk(name); r = P[:, 0]; w = max(1, int(.25 / dt)); v = np.linalg.norm((r[2 * w:] - r[:-2 * w])[:, [0, 2]], axis=1) / (2 * w * dt)
    feet = [i for i, x in enumerate(J) if x.endswith("_end") and any(s in x for s in ("Hand", "Foot", "Leg", "Toe", "Paw", "Ankle", "Wrist"))]; low = P[:, feet, 1].min(1) if feet else P[..., 1].min(1); g = np.percentile(low, 5); return name, len(P), dt, len(J), float(v.max()) if len(v) else 0, int(v.argmax() + w) if len(v) else 0, float((low - g).max()), int(low.argmax()), float(r[:, 1].max() - np.median(r[:, 1])), int(r[:, 1].argmax()), float(np.median(r[:, 1]))
if __name__ == "__main__":
    from multiprocessing import Pool
    N = sorted(zipfile.ZipFile(Z).namelist()); J, par, P, R, dt = fk(N[7]); print([(a, J[par[i]] if par[i] >= 0 else "-") for i, a in enumerate(J)], dt)
    with Pool(24) as p: A = p.map(look, N)
    print("fastest"); [print("  %-24s %6d pictures  %.1f m/s at %d" % (a[0], a[1], a[4], a[5])) for a in sorted(A, key=lambda a: -a[4])[:10]]
    print("all four feet highest"); [print("  %-24s lowest foot %.2f m up at %d, body +%.2f m at %d (usual %.2f)" % (a[0], a[6], a[7], a[8], a[9], a[10])) for a in sorted(A, key=lambda a: -a[6])[:12]]
