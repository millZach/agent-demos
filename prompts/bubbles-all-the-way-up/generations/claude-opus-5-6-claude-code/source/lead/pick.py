"""Which walls of the foam lie under a place in the picture?   py/bin/python lead/pick.py foam x,y[,radius in pixels] [camera: ax,ay,az, lx,ly,lz in mm, lens, roll]
Prints the number of every wall there, how far it is, and what it mirrors. Give a number to still1.py or still5.py as dim=<number>[,...] and that wall gets so thin that it vanishes."""
import sys, numpy as np
name = sys.argv[1]; x, y, *r = map(float, sys.argv[2].split(",")); r = r[0] if r else 20.; c = list(map(float, sys.argv[3].split(","))) if len(sys.argv) > 3 else [18.6, -62, -6.2, 0, 5, 0, 72, 6]; at, look, lens, roll = np.array(c[:3]), np.array(c[3:6]), c[6], np.radians(c[7])
z = np.load(f"out/wet_{name}.npz"); V, Q, W = z["V"] * 1e3, z["Q"], z["A"].astype(np.int64) * 100000 + z["B"].astype(np.int64)
f = look - at; f = f / np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); s, u = s * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - s * np.sin(roll)
place = lambda X: (1280 + ((X - at) @ s) / ((X - at) @ f) * lens / 36 * 2560, 720 - ((X - at) @ u) / ((X - at) @ f) * lens / 36 * 2560)
uk, k = np.unique(W, return_inverse=True); full = Q.astype(np.int64) * len(uk) + k[:, None]; ids, inv = np.unique(full, return_inverse=True); inv = inv.reshape(Q.shape); q = V[Q]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); vn = np.stack([np.bincount(inv.ravel(), np.repeat(fn[:, j], 4), len(ids)) for j in range(3)], 1); vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-20      # smooth directions, each wall by itself
px, py = place(q.mean(1)); near = np.hypot(px - x, py - y) < r + 14; q = q[near]; n = vn[inv[near]]; w = W[near]; wet = z["inw"][Q[near]]; X, N, K, D = [], [], [], []
for a in np.linspace(.04, .96, 12):
    for b in np.linspace(.04, .96, 12): c4 = ((1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b); X.append(sum(q[:, i] * c4[i] for i in range(4))); N.append(sum(n[:, i] * c4[i] for i in range(4))); D.append(sum(wet[:, i] * c4[i] for i in range(4))); K.append(w)
X, N, K, D = np.concatenate(X), np.concatenate(N), np.concatenate(K), np.concatenate(D); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-20; px, py = place(X); i = (np.hypot(px - x, py - y) < r) & (D < 1); X, N, K, px, py = X[i], N[i], K[i], px[i], py[i]; e = X - at; t = e @ f; e = e / np.linalg.norm(e, axis=1)[:, None]; o = e - 2 * (e * N).sum(1)[:, None] * N
P = np.array([-.36, -1, .20]); P /= np.linalg.norm(P); S = np.cross(P, (0, 0, 1.)); S /= np.linalg.norm(S); U = np.cross(S, P); tip = np.radians(3); pole = U * np.cos(tip) - P * np.sin(tip) + S * .17; pole /= np.linalg.norm(pole); a = np.degrees(np.arccos(np.clip(o @ P, -1, 1))); b = np.degrees(np.arcsin(np.clip(o @ pole, -1, 1))); disc = a < 15.7; ring = (np.abs(b) < 2.) & (a < 38) & ~disc
box = lambda m: f"{px[m].min():.0f}-{px[m].max():.0f}, {py[m].min():.0f}-{py[m].max():.0f}" if m.any() else "-"
print("wall        distance  planet %  where (x, y)               ring %  where")
for k in sorted(set(K), key=lambda k: t[K == k].min()): m = K == k; print(f"{k:<11} {t[m].mean():8.2f} {100 * disc[m].mean():9.1f}  {box(m & disc):<26} {100 * ring[m].mean():6.1f}  {box(m & ring)}")
