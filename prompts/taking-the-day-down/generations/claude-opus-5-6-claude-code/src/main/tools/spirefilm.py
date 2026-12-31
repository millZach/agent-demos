"""Puts the new spire (src/spire.py) into a prepared film without preparing it again: a new folder data/film_<new> with links to everything of data/film_<old>, except the rock that goes, the land that steps back and the spire itself.
SHOT=ridge FLY=whole .venv/bin/python tools/spirefilm.py g4 g5 [data/spire.npz]"""
import os, sys, numpy as np
sys.path.insert(0, 'src'); from layout import DATA
from spire import goes, lower
old, new = (f'{DATA}/film_{n}' for n in sys.argv[1:3]); q = np.load(sys.argv[3] if len(sys.argv) > 3 else f'{DATA}/spire.npz'); os.makedirs(new, exist_ok=True)
for n in os.listdir(old):
    if os.path.lexists(f'{new}/{n}'): os.remove(f'{new}/{n}')
    if not n.startswith('rock_C_thorns'): os.symlink(f'{old}/{n}', f'{new}/{n}')
def put(n, a): p = f'{new}/{n}'; os.path.lexists(p) and os.remove(p); np.save(p, a)
for n in sorted(os.listdir(old)):
    if not n.endswith('_v.npy') or 'thorns' in n: continue
    v = np.load(f'{old}/{n}'); stem = n[:-6]
    if n.startswith('land_'): w = lower(v, q['landcut']); m = np.abs(w - v).max(1) > 1e-4; m.any() and (put(n, w), print(f'  {n}: {m.sum()} points step back'))
    if n.startswith('rock_'):
        f = np.load(f'{old}/{stem}_f.npy'); g = goes(v[f].mean(1), q['gone'])
        if g.any(): f = f[~g]; used, i = np.unique(f, return_inverse=True); put(n, v[used]); put(stem + '_f.npy', i.reshape(-1, 3).astype(np.int32)); put(stem + '_up.npy', np.load(f'{old}/{stem}_up.npy')[used]); print(f'  {stem}: {g.sum()} triangles go')
put('rock_C_thorns_v.npy', q['V']); put('rock_C_thorns_f.npy', q['F']); put('rock_C_thorns_up.npy', q['up']); open(f'{new}/spire', 'w').write('src/spire.py\n'); print('done')
