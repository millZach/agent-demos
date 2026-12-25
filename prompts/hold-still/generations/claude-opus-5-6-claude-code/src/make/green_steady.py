"""does the foliage of the second tip grow without jumps? two pictures of the film (1/60 s) one after the other: what comes or goes and how large it is then, how far things turn, move and change colour.  python src/green_steady.py [seconds...]"""
import sys; T = [float(x) for x in sys.argv[1:]] or [5.8, 6.0, 6.2, 6.5, 6.8, 7.5, 8.5, 9., 9.3, 9.8, 10.2, 10.8, 11.3, 12.]; sys.argv = ['x']
import numpy as np, film
from green_tip2 import film_state
from green_bpy_free import dirs
key = lambda q: np.round(q['h'] if 'h' in q else q['tint'] * 3.1 + q['pos'][:, 0] * 0, 9)
full = {'spray': .9, 'plume': .8, 'bough': .8, 'limb': .8}; worst = {}
for t in T:
    A = [film_state(film.age(film.year(t + k / 60)))[1] for k in (0, 1)]; P, yaw, pit, lens = film.camera(t); H = A[1]['H']; out = []
    for n in full:
        a, b = [s.get(n) for s in A]
        if a is None or b is None or not len(a['pos']) or not len(b['pos']): continue
        see = lambda q: np.degrees(np.arctan2(P[2] - q['pos'][:, 2], np.hypot(P[0], P[1]))) + pit < np.degrees(np.arctan(11 / lens))          # not below the picture's edge
        ka, kb = key(a), key(b); ua, ia = np.unique(ka, return_index=True); ub, ib = np.unique(kb, return_index=True); c, x, y = np.intersect1d(ua, ub, return_indices=True); x, y = ia[x], ib[y]; new = np.setdiff1d(ib, y); old = np.setdiff1d(ia, x); va, vb = see(a), see(b); new = new[vb[new]]; old = old[va[old]]; k = vb[y]; x, y = x[k], y[k]
        if not len(x): continue
        d = np.abs(a['scl'][x] - b['scl'][y]); w = np.degrees(np.arccos(np.clip((dirs(a)[x] * dirs(b)[y]).sum(1), -1, 1))); m = np.linalg.norm(a['pos'][x] - b['pos'][y], axis=1); p = lambda v: '%.3f/%.3f' % (np.percentile(v, 99), v.max()) if len(v) else '-'
        out.append(f"  {n}: {len(y)} seen, new {len(new)} ({p(b['scl'][new])}), gone {len(old)} ({p(a['scl'][old])}); 99 %/most: size {p(d)}, turn {p(w)} deg, move {p(m)} m, brown {p(np.abs(a['brown'][x] - b['brown'][y]))}, olive {p(np.abs(a['olive'][x] - b['olive'][y]))}")
    print(f't {t} H {H:.1f}\n' + '\n'.join(out), flush=True)
