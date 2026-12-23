import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from assets import crew, motion, orderly
from assets.pelican import body_matrix, V
o = crew._build('orderly_a', 1, None)
prev = None
for f in range(432, 446):
    st = crew.states(f / 60, 'A')
    s = st['orderly_a']; g = [x for x in s['grips'] if x[0] == -1][0]
    crew.put(o, s); b = o.bird
    holds = b.moved(o.garb.holds(-1), 'body')
    q = orderly.arm_lines(-1, holds, V(*g[1]), body_matrix(b.p), False, g[3])
    B = o.arms[-1].geometry(holds, V(*g[1]), body_matrix(b.p), False, g[3]); v = B.arrays()[0]
    hp = motion.hold_point(st['ours'], 1)
    print('ARM', f, 'k %.3f' % g[3], 'target', np.round(g[1], 3), 'hold', np.round(hp, 3), 'holds0', np.round(holds[0], 3), 'W', np.round(q['lead'][2], 3), 'face', np.round(np.ravel(q['face'])[:3], 2),
          'step %.4f' % (np.linalg.norm(v - prev, axis=1).max() if prev is not None and prev.shape == v.shape else -1)); prev = v
