"""Separate tool (needs scipy), not run by the film: works out where people have worn footpaths and writes terrain_paths.npy.
Everyone walks the cheapest way to the grand stair, round water, houses and trees; ground already walked on is cheaper, so ways join up."""
import sys, os, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import numpy as np, layout as L, terrain_map as T
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from terrain_lib import n3, ss
S = 2.0; xs, ys = np.arange(-336, 345, S), np.arange(-270, 200, S); nx, ny = len(xs), len(ys); X, Y = np.meshgrid(xs, ys); x, y = X.ravel(), Y.ravel(); z = T.ground(x, y); Z = z.reshape(ny, nx); e, l = L.edge(x, y), L.lake(x, y); r, a = L.polar(x, y); w = L.in_town(a)
cost = 1 + .9 * n3(x / 14, y / 14, 0, 61) + .5 * n3(x / 5, y / 5, 0, 62); cost = np.maximum(cost, .35); gy, gx = np.gradient(Z, S); cost += 9 * np.maximum(np.hypot(gx, gy).ravel() - .12, 0) ** 1.2; cost += 60 * (T.in_house(x, y, 1.1)) + 4000 * (l < 2.6) + 4000 * (e < 7) + 6 * ss(14, 7, e) + 4000 * (L.outfall(x, y) < 1.0) + 4000 * ((L.river(x, y) < L.river_width(r) / 2 + 1.5) & (r < 212)) + 4000 * (r < 189) * (w > .6) + 500 * (r < 150) * (w <= .6); TR = L.trees()
for tx, ty in zip(TR['x'], TR['y']): cost += 3.5 * (np.abs(x - tx) + np.abs(y - ty) < 2.6)
dr = np.hypot((x - L.RICE[0]) / 58, (y - L.RICE[1]) / 78); cost += 30 * (dr < 1.05); cost += 8 * (np.hypot(x - L.TEMPLE[0], y - L.TEMPLE[1]) < 60)
def node(px, py, rad=9):
    d = np.hypot(x - px, y - py); k = np.where((d < rad) & (cost < 40))[0]; return int(k[np.argmin(d[k])]) if len(k) else None
extra = []
for b in L.bridges():      # a bridge is a cheap jump between its ends
    if b['kind'] == 'path': p, q = node(*b['a'][:2]), node(*b['b'][:2]); extra.append((p, q, np.hypot(x[p] - x[q], y[p] - y[q]) * .6))
G = lambda c: _graph(c)
def _graph(c):
    I, J, W = [], [], []; idx = np.arange(nx * ny).reshape(ny, nx)
    for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)): p = idx[:ny - dy, max(0, -dx):nx - max(0, dx)].ravel(); q = p + dx + dy * nx; d = S * math.hypot(dx, dy); I.append(p); J.append(q); W.append((c[p] + c[q]) / 2 * d)
    I += [np.array([m[0] for m in extra])]; J += [np.array([m[1] for m in extra])]; W += [np.array([m[2] for m in extra])]; I, J, W = map(np.concatenate, (I, J, W)); return coo_matrix((np.r_[W, W], (np.r_[I, J], np.r_[J, I])), shape=(nx * ny,) * 2).tocsr()
root = node(*L.from_polar(195, L.GRAND_STAIR)); goals = []; H = L.houses()
for hx, hy, yaw, d, k, rr in zip(H['x'], H['y'], H['yaw'], H['d'], H['kind'], L.polar(H['x'], H['y'])[0]):
    if rr > 192: goals.append((node(hx + math.cos(yaw) * (d / 2 + 2.2), hy + math.sin(yaw) * (d / 2 + 2.2)), 1))
for s, _ in L.STAIRS[1:-1]: goals.append((node(*L.from_polar(194, s)), 6))
goals += [(node(*p), 8) for p in ((-123.5, -66), (-131.5, -87), (-280, -9), (154, -172), (163, -181))] + [(node(d[0], d[1]), 3) for d in L.DOCKS] + [(node(*p), 2) for p in ((155, -30), (160, 5), (165, -80), (-215, -150), (-20, -205), (95, -190), (-150, -165), (205, -112), (262, 78), (-255, 60))]
goals = [g for g in goals if g[0] is not None]; use = np.zeros(nx * ny); c = cost.copy()
for it in range(3):
    dist, pre = dijkstra(_graph(c), indices=root, return_predecessors=True); use[:] = 0
    for g, m in goals:
        n = g
        while n != root and n >= 0 and np.isfinite(dist[g]): use[n] += m; n = pre[n]
    c = np.where(use > 0, np.maximum(cost * .55, .3), cost)
P = np.c_[x, y].copy(); on = np.where((use > 0) & (pre >= 0))[0]; fixed = {g for g, _ in goals} | {m for b in extra for m in b[:2]}
for _ in range(7):      # round off the corners of the grid
    acc, cnt = np.zeros_like(P), np.zeros(len(P)); np.add.at(acc, on, P[pre[on]]); np.add.at(cnt, on, 1); u = use[on]; np.add.at(acc, pre[on], P[on] * u[:, None]); np.add.at(cnt, pre[on], u); tot = np.maximum(cnt, 1e-9)[:, None]; N = acc / tot; up = np.zeros_like(P); up[on] = P[pre[on]]; dn = np.zeros_like(P); dc = np.zeros(len(P)); np.add.at(dn, pre[on], P[on] * u[:, None]); np.add.at(dc, pre[on], u); k = on[dc[on] > 0]; k = np.array([q for q in k if q not in fixed]); P[k] = .5 * P[k] + .25 * up[k] + .25 * dn[k] / dc[k][:, None]
jump = {(b[0], b[1]) for b in extra} | {(b[1], b[0]) for b in extra}; seg = [(*P[n], *P[pre[n]], .42 + .19 * math.sqrt(min(use[n], 40))) for n in on if (n, pre[n]) not in jump]; np.save(T.PATHS, np.array(seg, 'f4')); print(len(seg), 'pieces,', round(sum(math.hypot(s[0] - s[2], s[1] - s[3]) for s in seg)), 'm; unreachable', sum(not np.isfinite(dist[g]) for g, _ in goals), 'of', len(goals))
