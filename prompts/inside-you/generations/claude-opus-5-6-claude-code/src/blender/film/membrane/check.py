"""blender -b --factory-startup -t 8 -P film/membrane/check.py : numbers in motion. Ions and messenger against the receptor, lipids of the front rows against each other, steps from picture to picture."""
import sys; sys.path[:0] = ['/root/work/insideyou/film', '/root/work/insideyou/lead']; sys.argv = ['x']
import numpy as np, stage, bpy, path, scene_membrane as sc; from mathutils.kdtree import KDTree; sys.modules['stage'] = stage; stage.start(); sc.build(stage); Z = sc.Z
def co(o): q = o.data.vertices; v = np.empty(len(q) * 3, 'f4'); q.foreach_get('co', v); return v.reshape(-1, 3).astype(float)
def tree(P): t = KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance(); return t
old = None; worst = [9, 9, 9, 9]; big = [0, 0, 0]
for f in np.arange(244, 352, 3):
    t = f / 24; sc.at(stage, t); h = Z['hero']; q, o = sc.hero_turn(t); v = sc.turn(np.tile(q, (len(h['v']), 1)), co(h['o'])) + o; P = sc.ions(t); d = np.linalg.norm(P[:, None] - v[None], axis=2).min(1); lip = Z['lip'][0]; F = np.vstack([co(x) for x, i in lip['parts'] if x.name.startswith(('on_head', 'on_chol')) and x.name.endswith('_1')]); T = tree(F); g = np.array([T.find_n(p, 2)[1][2] for p in F[::3]]); inside = P[(np.abs(P[:, 1] - path.RECEPTOR[1]) < .2)]; e = np.array([T.find(p)[2] for p in P]); b = co(Z['bind']['o']); m = co(Z['free']['mess']); bd = np.linalg.norm(b[:, None] - v[None], axis=2).min(1); fd = np.linalg.norm(m[:, None] - v[None], axis=2).min(1)
    worst = [min(a, b_) for a, b_ in zip(worst, (d.min(), g.min(), e.min(), fd.min()))]
    if f % 12 == 4 or d.min() < .0032 or e.min() < .0045: print(f'{t:.2f} ion to receptor {d.min():.4f} ion to head {e.min():.4f} heads apart {g.min():.4f} bound to receptor {bd.round(4)} free messenger to receptor {fd.min():.4f}', flush=True)
    A, B = sc.ions(t), sc.ions(t + 1 / 24); big[0] = max(big[0], np.linalg.norm(B - A, axis=1).max())
print('smallest: ion-receptor, head-head, ion-head, messenger-receptor', np.round(worst, 4), 'largest ion step per picture', big[0].round(4))
