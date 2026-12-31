"""Where does vprep.py have to lift the cloth, and how much?  CPU=1 tools/run.sh .venv/bin/python src/v_lift.py <big> fine=<name> [every=8] [since=13.2] [until=16.9]"""
import sys, time
import numpy as np, warp as wp
from layout import *
from land import *
import filmprep as FP
wp.config.quiet = True; wp.init(); dev = 'cpu'; kv = dict(a.split('=', 1) for a in sys.argv[2:]); L = land(dev, pre='canopy_', dilate=dict(village=1)); B = land(dev); t0 = time.time()
z = np.load(f"{DATA}/pull/{kv['fine']}/fine.npz"); band = z['band']
for k in range(round(float(kv.get('since', 13.2)) * 30), round(float(kv.get('until', 16.9)) * 30) + 1, int(kv.get('every', 8))):
    Y = np.load(f"{DATA}/pull/{kv['fine']}/f_{2 * k:04d}.npy"); y = wp.array(np.ascontiguousarray(Y), dtype=wp.vec3, device=dev); c = wp.zeros(Y.shape[:2], dtype=float, device=dev); wp.launch(FP.under, (Y.shape[0] - 1, Y.shape[1] - 1), [y, L, .12, c], device=dev); c = c.numpy(); j, i = np.unravel_index(c.argmax(), c.shape); p = Y[j, i]
    n = [(c > a).sum() for a in (.3, 1, 3)]; in_ = np.nonzero((c > 1) & (band < .5)); q = Y[in_] if len(in_[0]) else np.zeros((0, 3)); print(f'{k / 30:.2f} s  most {c.max():.2f} m at {p.round(0)} row {j} col {i} band {band[j, i]:.2f} | squares lifted over .3/1/3 m: {n} | over 1 m away from the rim: {len(q)}' + (f', x {q[:, 0].min():.0f}..{q[:, 0].max():.0f} y {q[:, 1].min():.0f}..{q[:, 1].max():.0f}' if len(q) else ''), flush=True)
print(f'{time.time() - t0:.0f} s')
