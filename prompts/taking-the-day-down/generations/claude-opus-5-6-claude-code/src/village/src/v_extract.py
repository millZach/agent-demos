"""A few pictures of a film as a small folder for Forge.  python src/v_extract.py <film> 13,31 <new name> <TDD on the other machine>      makes data/ex/film_<new> out of links; tar -h it"""
import glob, os, shutil, sys
import numpy as np
from layout import *
name, picks, new, there = sys.argv[1], [int(v) for v in sys.argv[2].split(',')], sys.argv[3], sys.argv[4]; B, D = f'{DATA}/film_{name}', f'{DATA}/ex/film_{new}'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D); T = f'{there}/data/film_{new}'; q = dict(np.load(f'{B}/film.npz')); base = np.load(f'{B}/base.npy'); N = len(q['files']); near = [picks[int(np.argmin([abs(k + 1 - p) for p in picks]))] for k in range(N)]
q['files'] = np.array([f'{T}/x_{p:04d}.npy' for p in near]); np.savez(f'{D}/film.npz', **q); np.save(f'{D}/base.npy', np.array([f'{T}/b_{p:04d}.npy' for p in near]))
for p in picks: os.symlink(str(base[p - 1]), f'{D}/b_{p:04d}.npy'); [os.symlink(f'{B}/{s}', f'{D}/{s}') for s in (f'x_{p:04d}.npy', f'f_{p:04d}.npy', f'shape_{p:04d}.npz')]
if 1 not in picks: os.symlink(f'{B}/shape_{picks[0]:04d}.npz', f'{D}/shape_0001.npz')
for f in glob.glob(f'{B}/*'):
    b = os.path.basename(f)
    if b[:2] in ('x_', 'f_') or b.startswith('shape_') or b in ('film.npz', 'base.npy'): continue
    os.symlink(f, f'{D}/{b}')
print(sum(os.path.getsize(os.path.realpath(f'{D}/{f}')) for f in os.listdir(D)) / 1e6, 'MB')
