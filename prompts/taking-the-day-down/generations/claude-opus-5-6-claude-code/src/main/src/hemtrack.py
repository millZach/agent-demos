"""Where is the hem, and does the camera see it? python hemtrack.py <movement> [every=12] [t0=0]     per moment: hem at four places across (y / height), camera, how far the hem is ahead, how far down it is looked at (bottom of the picture: pitch - 19)"""
import glob, sys
import numpy as np
from layout import *
tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); fs = sorted(glob.glob(f'{DATA}/pull/{tag}/x_*.npy'))
for f in fs[::int(kv.get('every', 12))]:
    X = np.load(f, mmap_mode='r')[0]; k = int(f[-8:-4]); t = k / 60 + float(kv.get('t0', 0)); c = flight(t); out = []
    for off in (-200, 0, 150, 300):
        x = c['pos'][0] + off; i = np.abs(X[:, 0] - x).argmin(); d = np.hypot(X[i, 0] - c['pos'][0], X[i, 1] - c['pos'][1]); down = np.degrees(np.arctan2(X[i, 2] - c['pos'][2], X[i, 1] - c['pos'][1])); out.append(f"{X[i, 1]:5.0f}/{X[i, 2]:4.0f} ({X[i, 1]-c['pos'][1]:4.0f} m, {down:4.0f})")
    print(f"{t:5.2f} s  camera y {c['pos'][1]:5.0f} z {c['pos'][2]:4.0f} bottom {c['pitch']-19:4.0f} | " + ' | '.join(out))
