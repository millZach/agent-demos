"""Test of vprep.sunk without the card."""
import sys, numpy as np, warp as wp
wp.config.quiet = True; wp.init()
from layout import *
from land import *
import vprep as VP
L = land('cpu'); d = sys.argv[1]; last = None
for t in map(float, sys.argv[2].split(',')):
    X = np.load(f'{d}/x_{round(t * 30) * 2:04d}.npy'); Y, m = VP.sunk(X, L, (353, 673)); s = (slice(293, 414, 5), slice(613, 734, 5)); g = heights(L, X[s][..., 0].ravel(), X[s][..., 1].ravel()).reshape(X[s].shape[:2]); a, b = X[s][..., 2] - g, Y[s][..., 2] - g; print(f'{t}: let down {m:.0f}; before', a[12].round().astype(int).tolist(), 'after', b[12].round().astype(int).tolist(), 'highest', a.max().round(), b.max().round(), 'closest to the ground', round(float(b.min()), 1))
