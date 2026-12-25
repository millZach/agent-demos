"""spot.py skeleton.npz <node>: makes the twig straight, level and 0.52 um thick where the film's detailed bump sits, and notes place and turn.
   Film frame G: 1 unit = 100 nm, x along the twig, z up. p_G = 10 * Rz(-turn) * (p - spot)"""
import sys, numpy as np
f, i = sys.argv[1], int(sys.argv[2]); k = dict(np.load(f)); p, par, r = k['pos'].astype('f8'), k['par'], k['r'].astype('f8'); N = len(p); kids = [[] for _ in range(N)]
for j in range(1, N): kids[par[j]].append(j)
way = [i]; s = [0.0]
while way[0] > 0 and s[0] > -14: j = par[way[0]]; s.insert(0, s[0] - np.linalg.norm(p[j] - p[way[0]])); way.insert(0, j)
while kids[way[-1]] and s[-1] < 14: j = max(kids[way[-1]], key=lambda q: r[q]); s.append(s[-1] + np.linalg.norm(p[j] - p[way[-1]])); way.append(j)
way, s = np.array(way), np.array(s); c = p[i].copy(); a = np.abs(s) < 3.2; d = p[way[a][-1]] - p[way[a][0]]; d[2] = 0; d /= np.linalg.norm(d)
if d[0] < 0: d, s = -d, -s
FLAT, END = 2.6, 9.0; t = np.clip((END - np.abs(s)) / (END - FLAT), 0, 1); w = t * t * (3 - 2 * t); goal = c + s[:, None] * d; move = np.zeros((N, 3)); move[way] = (goal - p[way]) * w[:, None]
for j in range(1, N):                                                    # side twigs follow the place they grow from
    if move[j].any() or j in set(way[np.abs(s) < END]): continue
    if move[par[j]].any() and np.linalg.norm(p[j] - c) < 40: move[j] = move[par[j]] * 0.985
print('largest shift', np.linalg.norm(move, axis=1).max().round(2), 'um;', (np.linalg.norm(move, axis=1) > .01).sum(), 'nodes; side twigs within 2.6 um:', sum(len(kids[q]) > 1 for q in way[np.abs(s) < 2.6]))
p += move; r[way] = r[way] * (1 - w) + 0.52 * w; k['pos'] = p.astype('f4'); k['r'] = r.astype('f4'); k['spot'] = c.astype('f8'); k['turn'] = np.arctan2(d[1], d[0]); np.savez(f, **k); print('spot', c.round(3), 'turn', np.degrees(k['turn']).round(2))
