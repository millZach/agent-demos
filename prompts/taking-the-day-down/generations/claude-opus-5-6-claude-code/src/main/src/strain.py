"""How tight is the silk while the horns hold it? python strain.py <movement> [t0=0]     per moment and horn: how deep the hem hangs between the horns seen from above, the angle of the V at each horn, how much of the length of the threads is used up from the hem to 300 and 900 m ahead"""
import glob, json, sys
import numpy as np
from layout import *
import thorns
tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); P = f'{DATA}/pull/{tag}'; fs = sorted(glob.glob(f'{P}/x_*.npy')); Q = np.load(f'{P}/meta.npz'); back = Q['back']; W = np.array([.150, .989]); A = np.array([.989, -.150]); ids = list(thorns.HORNS)
for t in [float(q) for q in kv.get('at', '1.4,1.8,2.2,2.6,3.0,3.4,3.8,4.1').split(',')]:
    f = min(fs, key=lambda p: abs(int(p[-8:-4]) / 60 - t)); X = np.load(f); H = X[0]; c = H[:, :2] @ A; s = H[:, :2] @ W; out = []
    for m, n in enumerate(ids):
        q = thorns.tip(m); cc, ss = q[:2] @ A, q[:2] @ W; h_ = [h for h in json.loads(str(Q['hold'])) if h.get('uv') and h['name'] == n]; i = int(round(h_[0]['uv'][1])) if h_ else np.abs(c - cc).argmin(); row = lambda d: np.abs(back[:, i] - d).argmin(); use = []
        for d in (300, 900): j = row(d); L = np.linalg.norm(np.diff(X[:j + 1, i], axis=0), axis=1).sum(); use.append(np.linalg.norm(X[j, i] - X[0, i]) / back[j, i])
        l, r = np.abs(c - (cc - 45)).argmin(), np.abs(c - (cc + 45)).argmin(); a = np.degrees(np.arctan2(45, s[l] - s[i])) + np.degrees(np.arctan2(45, s[r] - s[i])); out.append(f'{n}: hem {s[i]-ss:4.0f} z {H[i,2]-q[2]:4.0f} V {a:4.0f} used {use[0]:.2f} {use[1]:.2f}')
    q = thorns.tip(0); i = np.abs(c - q[:2] @ A).argmin(); wings = [f'{off}: {s[np.abs(c - (c[i] + off)).argmin()] - s[i]:.0f}/{H[np.abs(c - (c[i] + off)).argmin(), 2]:.0f}' for off in (-300, -200, -100, -50, 50, 100, 200, 300)]
    print(f'{t:.1f} s | ' + ' | '.join(out) + ' | hem ahead/height at ' + ' '.join(wings), flush=True)
