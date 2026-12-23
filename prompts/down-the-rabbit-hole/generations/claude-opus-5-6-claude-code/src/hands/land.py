import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grip as gr, motion as mo
H = gr.H; tr = mo.brace()[:2]
for s, t in zip('RL', tr):
    for i in (45, 52, 59, 77, 119):
        q = t[i]; M, _ = H.pose(q); p = H.skin(M, gr.vS, gr.wS); w = M[3][2, 3]; lo = [p[gr.dS == b][:, 2].min() for b in (3, *[H.ch[d][-1] for d in mo.DIG])]
        print(s, i + 1, 'wrist z %.3f' % w, 'lowest below wrist mm: palm, tips', ((np.array(lo) - w) * 1e3).round(1), 'angles', {d[:1]: np.round(q[d]).astype(int).tolist() for d in mo.DIG[1:]})
