"""numbers on the motion: planted feet, sudden jumps per bone, clearance. cache/venv/bin/python check.py"""
import numpy as np
from gait import *
RT, g = run(); M = g['M']; fr = g['frames'].astype(int); b = g['ball']; c = g['contact']
for s in (0, 1):
    i = 0; worst = 0; n = 0; L = []
    while i < len(fr):
        if c[i, s]:
            j = i
            while j + 1 < len(fr) and c[j + 1, s]: j += 1
            worst = max(worst, np.ptp(b[i:j + 1, s, :2], 0).max()); L.append(j - i + 1); n += 1; i = j
        i += 1
    print('LR'[s], 'stances', n, 'frames each', L, 'worst slip mm', round(worst * 1000, 3))
# second difference of every bone origin and rotation, relative to the pelvis: a pop shows up as one tall spike
P = M[:, :, :3, 3]; a = np.linalg.norm(np.diff(P, 2, axis=0), axis=2) * 1000; R_ = M[:, :, :3, :3]; dR = np.einsum('tbji,tbjk->tbik', R_[:-1], R_[1:]); ang = np.degrees(np.arccos(np.clip((np.trace(dR, axis1=2, axis2=3) - 1) / 2, -1, 1)))
o = np.argsort(-a.max(0))[:10]; print('largest jumps mm/frame^2:', [(BONES[k], round(a[:, k].max(), 1), int(fr[a[:, k].argmax() + 1])) for k in o])
o = np.argsort(-ang.max(0))[:14]; print('fastest turns deg/frame:', [(BONES[k], round(ang[:, k].max(), 1), int(fr[ang[:, k].argmax()])) for k in o])
st = np.array([s[0] for s in g['steps']]); print('steps per second', np.round(1 / np.diff(st), 2)); print('steps', g['steps'][:3], len(g['steps'])); print('swings', g['swings'])
v = np.linalg.norm(np.diff(g['pel'][:, :2], axis=0), axis=1) * 60; print('speed m/s', v[::10].round(2)); print('path', [(int(f), *p[:2].round(2)) for f, p in zip(fr[::12], g['pel'][::12])]); e = M[:, BI['earL5'], :3, 3]; print('ear tip x range', e[:, 0].min(), 'lantern x min', g['hand'][:, 0].min(), 'swing', np.abs(g['th']).max(0))
print('over', g['over'], 'tightest fold', g['fold'])
print('lowest hock above floor', [round(float((M[:, BI['meta' + s], 2, 3] - g['gz']).min()), 3) for s in 'LR'])
