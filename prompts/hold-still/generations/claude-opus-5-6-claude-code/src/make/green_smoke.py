"""runs green.place in Blender with empty models (no library, little memory) and compares it with the version of 22:58"""
import bpy, sys, os, pickle, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film, green, green_was as old, green_bpy as B
green._all, green._tab = pickle.load(open('tmp/pop_trees3.pkl', 'rb')); old._all = green._all
for n in ('green_pick_lo', 'green_pick_hi'): bpy.data.collections.new(n)
def get(n):
    m = bpy.data.objects['green_forest_' + n].data; k = len(m.vertices); a = np.empty(k * 3, np.float32); m.vertices.foreach_get('co', a); s = np.empty(k * 3, np.float32); m.attributes['scl'].data.foreach_get('vector', s); i = np.empty(k, np.int32); m.attributes['idx'].data.foreach_get('value', i); return a.reshape(-1, 3), s.reshape(-1, 3), i
bad = 0
for t in (2.0, 3.5, 4.4, 21.0, 24.8, 26.5, 29.0, 31.5, 32.0, 4.6, 5.4, 8.2, 14.13, 16.0, 17.1, 20.3, 32.4, 33.5, 34.5, 35.5, 37.2, 38.1, 40.5, 41.6, 43.9):
    y = film.year(t); p = film.camera(t)[0]; near = 26. if t > 4.4 else 0.; far = 1400. if 4.6 <= t <= 15.35 else 330.; R = []
    for g in (old, green): g.place(y, tuple(p), near=near, far=far, t=t, skip=lambda F: film.out(F, y)); R.append([get(n) for n in ('lo', 'hi')])
    same = all(a.shape == b.shape and np.allclose(a, b, atol=1e-5) for q, w in zip(*R) for a, b in zip(q, w)); kept = t <= 4.4 or 21 <= t <= 32; bad += kept and not same; ok = all(np.isfinite(a).all() for q in R[1] for a in q); print(f't {t:5.2f}', 'drawn already' if kept else 'free         ', 'same' if same else 'different', '| light', len(R[0][0][2]), '->', len(R[1][0][2]), 'fine', len(R[0][1][2]), '->', len(R[1][1][2]), '' if ok else 'BROKEN NUMBERS', flush=True)
print('t wrong in the drawn stretches:', bad)
