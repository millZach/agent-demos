import sys; sys.path[:0] = ["eye"]
import numpy as np, pinch, cv2
d = np.load("out/face/us.npz"); V, F = d["shirt_v"].astype(float) / 1e3, d["shirt_f"].astype(int); eye = np.array([.0, .20, .06])
W, stay, n = pinch.heal(V, F, eye); print("places", n, "faces taken away", (~stay).sum(), "largest move mm", (np.linalg.norm(W - V, axis=1).max() * 1e3).round(2))
def crumpled_in_sight(V, F):
    N, t = pinch.crumpled(V, F); m = V[F].mean(1); s = eye - m; s /= np.linalg.norm(s, axis=1, keepdims=True); return ((t < .7) & ((N * s).sum(1) > .1) & (m[:, 1] > -.02) & (m[:, 2] > -.26)).sum()
print("crumpled faces in sight before", crumpled_in_sight(V, F), "after", crumpled_in_sight(W, F[stay]))
# a small painter's picture of the shoulder before and after, light from the side
def pic(V, F, c, half=.034, n=620):
    N, A = pinch.normals(V, F); vn = np.zeros_like(V)
    for i in range(4): np.add.at(vn, F[:, i], N * A[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-15)[:, None]; w = eye - c; w /= np.linalg.norm(w); a = np.cross((0, 0, 1.), w); a /= np.linalg.norm(a); b = np.cross(w, a); m = V[F].mean(1); g = (np.linalg.norm(m - c, axis=1) < half * 1.6) & (N @ w > 0); G = F[g][np.argsort((m[g] - c) @ w)]; o = np.zeros((n, n), np.float32); L = .7 * a + .3 * b + .5 * w; L /= np.linalg.norm(L)
    for f in G:
        p = V[f] - c; q = np.stack([p @ a, -(p @ b)], 1) / half * n / 2 + n / 2; cv2.fillConvexPoly(o, np.round(q * 16).astype(np.int32), float(.25 + .6 * max(0, (vn[f].mean(0)) @ L)), shift=4)
    return o
R = []
for c in ((-.1437, .0044, -.1874), (-.0714, .055, -.216), (.1465, .018, -.204)):
    c = np.array(c); R.append(np.hstack([pic(V, F, c), np.ones((620, 8)), pic(W, F[stay], c)]))
cv2.imwrite("look/eye/_pinch.jpg", np.vstack(R) * 255)
