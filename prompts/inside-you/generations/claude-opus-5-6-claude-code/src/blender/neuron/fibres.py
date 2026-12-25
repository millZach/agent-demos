"""Fibres of other cells that touch the neuron: the basket net around the cell body, its brush around the start of the output fibre,
   and climbing fibres winding up the main branches. Also how deep every point lies in the crowd (soft shading for the browser).
   python fibres.py skeleton.npz surface2.npz fibres.npz"""
import sys, numpy as np; from scipy.spatial import cKDTree
k = np.load(sys.argv[1]); d = np.load(sys.argv[2]); rng = np.random.default_rng(11)
v, f = d['v'].astype('f8'), d['f']; SC, SR = np.array([0.6, 0, -12.5]), np.array([14.6, 12.6, 17.0])
near = (np.linalg.norm((v - SC) / SR, axis=1) < 2.1) | (cKDTree(k['pos'][k['r'] > 1.9]).query(v, distance_upper_bound=6.5)[0] < 6.5); idx = np.where(near)[0]; new = -np.ones(len(v), int); new[idx] = np.arange(len(idx)); g = new[f]; g = g[(g >= 0).all(1)]; p = v[idx]
n = np.zeros_like(p); c = np.cross(p[g[:, 1]] - p[g[:, 0]], p[g[:, 2]] - p[g[:, 0]])
for i in range(3): np.add.at(n, g[:, i], c)
n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; tree = cKDTree(p); ax = k['axon'].astype('f8'); strands, thick = [], []
for s in range(150):                                                  # the basket: down over the cell body, then a brush along the bare fibre
    a = rng.uniform(0, 2 * np.pi); q = SC + SR * np.array([np.cos(a) * 0.75, np.sin(a) * 0.75, rng.uniform(0.1, 0.8)]); w = rng.normal(0, 1, 3); line = []; lift = rng.uniform(0.22, 0.75)
    for step in range(230):
        j = tree.query(q)[1]; m = n[j]; q = p[j] * 0.45 + (q - m * ((q - p[j]) @ m)) * 0.55 + m * lift * 0.9
        if q[2] < ax[0, 2] - 7: break
        line.append(q.copy()); w = 0.90 * w + 0.42 * rng.normal(0, 1, 3); t = w * 0.75 + np.array([0, 0, -0.75]); t -= m * (t @ m); q = q + 0.62 * t / (np.linalg.norm(t) + 1e-9)
    if len(line) < 12: continue
    if rng.random() < 0.72:
        a = np.arctan2(line[-1][1] - ax[4, 1], line[-1][0] - ax[4, 0]); L = rng.uniform(5, 26); z0 = line[-1][2]
        for u in np.arange(0.5, L, 0.55): c0 = np.array([np.interp(-(z0 - u), -ax[:, 2], ax[:, i]) for i in range(3)]); a += rng.normal(0, 0.10); r = 1.0 + 2.6 * np.exp(-u / 6) + 0.6 * np.sin(u * 0.7 + s); line.append(c0 + np.array([np.cos(a) * r, np.sin(a) * r, 0]))
    line = np.array(line)
    for _ in range(5): line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])
    at = np.arange(len(line)) * 0.6; b = np.clip(np.sin(at * 2 * np.pi / rng.uniform(3.2, 5.5) + rng.uniform(0, 6)) - 0.55, 0, 1) / 0.45      # endings like beads on a string
    strands.append(line); thick.append(rng.uniform(0.10, 0.17) + rng.uniform(0.26, 0.44) * b ** 0.7)
pos, par, r = k['pos'].astype('f8'), k['par'], k['r'].astype('f8'); wide = np.where((r > 1.9) & (np.linalg.norm(pos, axis=1) > 6))[0]
for s in range(620):                                                  # finer strands along the trunks, with their own beads
    i = rng.choice(wide); t0 = pos[i] - pos[par[i]]; t0 /= np.linalg.norm(t0); t0 *= rng.choice([-1, 1]); q = pos[i] + rng.normal(0, 1, 3) * r[i]; w = rng.normal(0, 1, 3); line = []; lift = rng.uniform(0.16, 0.42)
    for step in range(int(rng.uniform(25, 90))):
        j = tree.query(q)[1]; m = n[j]; q = p[j] * 0.45 + (q - m * ((q - p[j]) @ m)) * 0.55 + m * lift * 0.9; line.append(q.copy())
        w = 0.88 * w + 0.45 * rng.normal(0, 1, 3); t = w * 0.6 + t0; t -= m * (t @ m); q = q + 0.6 * t / (np.linalg.norm(t) + 1e-9)
    line = np.array(line); jump = np.linalg.norm(np.diff(line, axis=0), axis=1); line = line[:np.argmax(np.append(jump, 9) > 1.6) + 1]
    if len(line) < 14: continue
    for _ in range(5): line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[:-2] + line[2:])
    at = np.arange(len(line)) * 0.6; b = np.clip(np.sin(at * 2 * np.pi / rng.uniform(2.8, 5) + rng.uniform(0, 6)) - 0.6, 0, 1) / 0.4
    strands.append(line); thick.append(rng.uniform(0.07, 0.13) + rng.uniform(0.20, 0.36) * b ** 0.7)
N = len(pos); kids = [[] for _ in range(N)]
for i in range(1, N): kids[par[i]].append(i)
def climb(k0, turn, far):                                             # follows the thickest way, winding round it
    global strands
    c = [k0]
    while kids[c[-1]] and len(c) < far: c.append(max(kids[c[-1]], key=lambda j: r[j]))
    q, rr = pos[c], r[c]; s = np.linspace(0, len(c) - 1, len(c) * 3); q = np.stack([np.interp(s, np.arange(len(c)), q[:, i]) for i in range(3)], 1); rr = np.interp(s, np.arange(len(c)), rr)
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t, [0.1, 1, 0]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a); w = np.cumsum(rng.normal(0.045 * turn, 0.05, len(s)))
    o = np.cos(w)[:, None] * a + np.sin(w)[:, None] * b; bead = np.clip(np.sin(s * 1.25 + 1.3 * np.sin(s * 0.17)) - 0.45, 0, 1) / 0.55; h = 0.27 + 0.42 * bead ** 0.8; strands.append(q + o * (rr * 1.04 + h * 1.05)[:, None]); thick.append(h); return c
main = [climb(j, t, 330) for j, t in zip(kids[0], (1, -1))]
for c in main:
    for m in range(24, len(c), 26):
        side = [j for j in kids[c[m]] if j != (c[m + 1] if m + 1 < len(c) else -1)] or [j for q in c[m:m + 20] for j in kids[q] if j not in c]
        if side: climb(max(side, key=lambda j: r[j]), rng.choice([-1, 1]), 120)
# parallel fibres run through all fans; they bend round branches, never through them
rg = np.random.default_rng(2); near_ = cKDTree(pos); fib = []; bad = 0
def clear(p):
    for _ in range(80):
        e, j = near_.query(p, k=8, workers=2); q = p[:, None] - pos[j]; q[..., 1] *= 0.15; m = q / (np.linalg.norm(q, axis=2)[..., None] + 1e-6); short = np.clip(r[j] + 1.3 - e, 0, 3); s = (m * short[..., None]); s = s[np.arange(len(p)), short.argmax(1)]
        if short.max() < 0.15: break
        g = p + s * 0.8; h = g.copy(); h[1:-1] = 0.5 * g[1:-1] + 0.25 * (g[:-2] + g[2:]); h[:, 1] = p[:, 1]; p = h
    e, j = near_.query(p, k=8, workers=2); return p, float((r[j] + 0.35 - e).max())
for i in range(70):
    y = np.linspace(-60, 460, 1300); x = rg.uniform(-285, 285); z = rg.uniform(90, 300); p, deep = clear(np.stack([x + 5 * np.sin(y * 0.021 + i) + 2 * np.sin(y * 0.07 + 2 * i), y, z + 5 * np.sin(y * 0.017 + 2 * i)], 1))
    if deep > 0.02: bad += 1; continue
    fib.append(p)
print('parallel fibres', len(fib), 'left out because no free way was found:', bad)
cut = np.cumsum([0] + [len(s) for s in strands]); np.savez(sys.argv[3], p=np.concatenate(strands).astype('f4'), r=np.concatenate(thick).astype('f4'), cut=cut, par=np.array(fib, 'f4'))
at = d['spine_at']; T = cKDTree(at); many = np.array([len(q) for q in T.query_ball_point(at[::40], 7.0, workers=2)]); T2 = cKDTree(at[::40]); q = many[T2.query(at, k=4, workers=2)[1]].mean(1); front = np.clip((13 - at[:, 1]) / 26, 0, 1)
deep = np.clip((q - np.percentile(q, 8)) / (np.percentile(q, 95) - np.percentile(q, 8)), 0, 1); shade = np.clip(1 - 0.62 * deep * (1 - 0.65 * front) - 0.20 * (1 - front), 0.12, 1); np.save(sys.argv[3].replace('.npz', '_shade.npy'), (shade * 255).astype('u1'))
print(len(strands), 'strands', cut[-1], 'points; shade', shade.min().round(2), shade.mean().round(2), shade.max().round(2))
