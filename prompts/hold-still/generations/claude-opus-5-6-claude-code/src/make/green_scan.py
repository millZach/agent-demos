"""laser scan -> points within R of our tree, ground, tree list. python green_scan.py cut|trees"""
import numpy as np, sys, laspy, os, time
D = '/root/work/holdstill/dl'; X0, Y0, R = 343308.9, 4049899.35, 330.       # centre of the real stem, found in the scan
if sys.argv[1] == 'cut':
    out = []
    for t in ('11SLA4349', '11SLA4350'):
        with laspy.open(f'{D}/{t}.laz') as f:
            h = f.header; print(t, h.mins, h.maxs, h.point_count, flush=True)
            for p in f.chunk_iterator(2_000_000):
                x, y = np.asarray(p.x), np.asarray(p.y); m = (np.abs(x - X0) < R) & (np.abs(y - Y0) < R)
                if m.any(): out.append(np.stack([x[m] - X0, y[m] - Y0, np.asarray(p.z)[m], np.asarray(p.classification)[m], np.asarray(p.intensity)[m], np.asarray(p.return_number)[m]], 1).astype(np.float32))
    a = np.concatenate(out); np.save('scan.npy', a); print(a.shape, a.min(0), a.max(0), np.unique(a[:, 3], return_counts=True))
