"""take_jar over time: how deep the skin goes into the jar and which fingers touch, both hands. Also wrist bend limits of every clip."""
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grip as gr, motion as mo
H = gr.H; MX = np.diag([-1., 1, 1, 1]); r, l, J, info = mo.take_jar(); bad = 0
for i in range(24, 330, 3):
    out = '%5.2f s ' % (i / 60)
    deep = 0
    for tag, tr, X in (('R', r, np.eye(4)), ('L', l, MX)):
        M, _ = H.pose(tr[i]); p = H.skin(M, gr.vS, gr.wS); Q = np.linalg.inv(X @ J[i] @ X); s = gr.sd(p @ Q[:3, :3].T + Q[:3, 3]) * 1e3; t = [s[gr.dS == H.ch[d][-1]].min() for d in mo.DIG]
        out += ' %s deepest %6.2f tips %s |' % (tag, s.min(), ' '.join('%5.1f' % x for x in t)); bad += s.min() < -2; deep = min(deep, s.min())
    if i % 48 == 0 or (deep < -2 and (bad < 8 or i % 12 == 0)): print(out)
print('frames deeper than 2 mm:', bad)
for n, f in mo.CLIPS.items():
    for tag, tr in zip('RL', f()[:2]):
        w = []; e = []; L = []
        for q in tr[::6]: M, B = H.pose(q); a = M[2][:3, 1] @ M[3][:3, 1]; w.append(np.degrees(np.arccos(np.clip(a, -1, 1)))); e.append(np.degrees(np.arccos(np.clip(M[0][:3, 1] @ M[1][:3, 1], -1, 1)))); L.append(np.linalg.norm(M[0][:3, 3] - mo.S0))
        P = np.array([q['wrist'] for q in tr]); a = np.linalg.norm(np.diff(P, 2, axis=0), axis=1) * 3600; print('%-9s %s wrist bend %3.0f..%3.0f  elbow %3.0f..%3.0f  shoulder shift %.0f mm  peak accel %.0f m/s2' % (n, tag, min(w), max(w), min(e), max(e), max(L) * 1e3, a.max()))
