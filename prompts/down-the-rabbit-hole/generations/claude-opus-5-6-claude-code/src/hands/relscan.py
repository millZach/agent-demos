import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grip as gr, motion as mo
H = gr.H; MX = np.diag([-1., 1, 1, 1])
for rel in ((3.90, 4.0), (3.96, 4.06), (4.0, 4.12), (4.04, 4.16), (4.10, 4.2), (4.14, 4.26), (4.2, 4.32)):
    mo.LREL = rel; r, l, J, _ = mo.take_jar(); o = []
    for i in range(234, 270, 2):
        M, _ = H.pose(l[i]); p = H.skin(M, gr.vS, gr.wS); Q = np.linalg.inv(MX @ J[i] @ MX); s = gr.sd(p @ Q[:3, :3].T + Q[:3, 3]) * 1e3; o.append('%.1f' % s.min() + 'htimrl'[0 if gr.dS[s.argmin()] < 4 else 1 + [k for k, d in enumerate(mo.DIG) if gr.dS[s.argmin()] in H.ch[d]][0]])
    print(rel, ' '.join(o))
