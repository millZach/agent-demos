"""The creases of the held cloth on a few pictures, for the fast film: python creaselook.py <movement> at=5.9,6.6,7.2 [as=<name>]     writes data/pull/<name>/x_*.npy (refined, with creases); then roll.py <name>"""
import glob, json, os, sys, time
import numpy as np, cv2, warp as wp
from layout import *
from land import *
import creases, filmprep as F
tag = sys.argv[1]; kv = dict(a.split('=', 1) for a in sys.argv[2:]); P = f'{DATA}/pull/{tag}'; O = f"{DATA}/pull/{kv.get('as', tag + '_c')}"; os.makedirs(O, exist_ok=True); [os.remove(f'{O}/{f}') for f in os.listdir(O)]; wp.config.quiet = True; wp.init(); dev = 'cuda:0'; t0 = time.time()
Q = dict(np.load(f'{P}/meta.npz')); fs = sorted(glob.glob(f'{P}/x_*.npy')); files = [min(fs, key=lambda p: abs(int(p[-8:-4]) / 60 - float(t))) for t in kv['at'].split(',')]; hold = [h for h in json.loads(str(Q['hold'])) if h.get('uv') and h.get('film') and h.get('horn')]; q = np.load(f'{P}/fan.npz'); Q.update(fan_r=q['r'], fan_p=q['p']); k_ = Q['back'].shape[0]; g_ = np.linspace(0, k_ - 1, 2 * k_ - 1, dtype=np.float32); gi, gj = np.meshgrid(g_, g_); par = Q['par']; Q = {k: cv2.remap(np.broadcast_to(Q[k], (k_, k_)).astype(np.float32), gi, gj, cv2.INTER_LINEAR) for k in ('back', 'side', 'along', 'fan_r', 'fan_p')}
q = F.refine(files, O, land(dev), dev, Q=Q, hold=hold)
for a, b in sorted(zip(q, files), key=lambda c: -int(c[0][-8:-4])): os.replace(a, f'{O}/' + os.path.basename(b).replace('x_', 'y_'))
for f in sorted(glob.glob(f'{O}/y_*.npy')): os.replace(f, f.replace('y_', 'x_'))
np.savez(f'{O}/meta.npz', back=Q['back'], side=Q['side'], hold=json.dumps(hold), par=par); print(f'{len(files)} pictures {time.time()-t0:.1f} s', flush=True)
