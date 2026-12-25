"""small cloth solver on the card (position based, all constraints at once). python3 drape.py in.npz out.npz grow bend steps
in: P start, F quads, pin, SDF grid f lo v; out: X"""
import sys, numpy as np, torch, time
def pairs(F, n):
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); d = np.unique(np.sort(np.concatenate([F[:, [0, 2]], F[:, [1, 3]]]), 1), axis=0)
    adj = [[] for _ in range(n)]; [(adj[a].append(b), adj[b].append(a)) for a, b in e.tolist()]; near = set(map(tuple, d.tolist())) | set(map(tuple, e.tolist())); B = set()
    for q in adj:
        for i in range(len(q)):
            for j in range(i):
                k = (min(q[i], q[j]), max(q[i], q[j]))
                if k not in near: B.add(k)
    return e, d, np.array(sorted(B))
def solve(P, F, pin, f, lo, v, grow=.1, bend=.15, steps=260, it=24, thick=.006, grav=9.81, damp=.985, stretch=1.0, growz=None, seed=1, selfr=.0, iso=0.0):
    D = "cuda"; T = lambda a, t=torch.float32: torch.tensor(np.asarray(a), dtype=t, device=D); n = len(P); e, d, b = pairs(F, n); C = np.concatenate([e, d, b]); g = 1 + (np.asarray(grow) if np.ndim(grow) else np.full(n, grow)); L = np.linalg.norm(P[C[:, 0]] - P[C[:, 1]], axis=1) * (g[C[:, 0]] + g[C[:, 1]]) / 2; w = np.r_[np.full(len(e), stretch), np.full(len(d), stretch * .45), np.full(len(b), bend)]
    X = T(P); X0 = X.clone(); V = torch.zeros_like(X); i, j = T(C[:, 0], torch.long), T(C[:, 1], torch.long); L, w = T(L), T(w)[:, None]; free = 1 - T(pin)[:, None]; cnt = torch.zeros(n, 1, device=D).index_add_(0, i, w).index_add_(0, j, w) + 1e-6; G = T(f)[None, None]; lo_, sz = T(lo), T((np.array(f.shape) - 1) * v); dt = 1 / 120; X += torch.randn(X.shape, device=D, generator=torch.Generator(D).manual_seed(seed)) * .0006 * free
    def sdf(p): q = (p - lo_) / sz * 2 - 1; return torch.nn.functional.grid_sample(G, q[None, None, None][..., [2, 1, 0]], align_corners=True, padding_mode="border")[0, 0, 0, 0] - iso
    for s in range(steps):
        O = X.clone(); V = V * damp; V[:, 2] -= grav * dt; X = X + V * dt * free
        for k in range(it):
            q = X[j] - X[i]; l = q.norm(dim=1, keepdim=True) + 1e-9; c = q * (1 - L[:, None] / l) * .5 * w; A = torch.zeros_like(X).index_add_(0, i, c).index_add_(0, j, -c); X = X + A / cnt * 1.35 * free
            if k % 4 == 3 or k == it - 1:
                m = sdf(X); h = m < thick; h &= free[:, 0] > 0; p = X[h]
                if len(p): E = .004; N = torch.stack([sdf(p + torch.eye(3, device=D)[a] * E) - sdf(p - torch.eye(3, device=D)[a] * E) for a in range(3)], 1); N = N / (N.norm(dim=1, keepdim=True) + 1e-9); q = X.clone(); q[h] = p + N * (thick - m[h])[:, None]; t = O[h] - q[h]; t = t - N * (t * N).sum(1, keepdim=True); q[h] += t * .35; X = q
        V = (X - O) / dt; sp = V.norm(dim=1, keepdim=True); V = V * torch.clamp(2.5 / (sp + 1e-9), max=1)
    return X.cpu().numpy().astype(float), float(V.norm(dim=1).mean())
if __name__ == "__main__":
    d = np.load(sys.argv[1]); t = time.time(); kw = {k: (float(v) if "." in v else int(v)) for k, v in (x.split("=") for x in sys.argv[3:])}; X, sp = solve(d["P"], d["F"], d["pin"], d["f"], d["lo"], float(d["v"]), **({"grow": d["grow"]} if "grow" in d and "grow" not in kw else {}), **kw)
    np.savez(sys.argv[2], X=X, **{k: d[k] for k in d.files if k not in ("f",)}); print("cloth points", len(X), round(time.time() - t, 1), "s, left speed", round(sp, 4), "moved mm", np.round(np.percentile(np.linalg.norm(X - d["P"], axis=1), [5, 50, 95, 100]) * 1000, 1))
