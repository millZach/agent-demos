"""Where an orderly's outstretched wing has its feathered side turned by wing_blade's rule: blender -b ... --python film/flips.py -- <from> <to> <A|B>"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from assets import crew, orderly, geo
from assets.pelican import body_matrix, V
from assets.geo import catmull, norm
a = sys.argv[sys.argv.index('--') + 1:]
birds = {n: crew._build(n, 1, None) for n in ('orderly_a', 'orderly_b')}
for f in range(int(a[0]), int(a[1])):
    st = crew.states(f / 60, a[2])
    for n, o in birds.items():
        s = st.get(n)
        if not s:
            continue
        b, live = o.bird, [x for x in s.get('grips', ()) if x[3] > 0.02]
        if live:
            crew.put(o, dict(s, grips=[]))
        for side, target, how, k in live:
            q = orderly.arm_lines(side, b.moved(o.garb.holds(side), 'body'), V(*target), body_matrix(b.p), how == 'work', k)
            A, Z = catmull(q['lead'], 48), catmull(q['low'], 48)
            c = Z - A; C = c / np.maximum(np.linalg.norm(c, axis=1), 1e-5)[:, None]
            N = norm(np.cross(norm(np.gradient(A, axis=0)), C))
            print('F %d %s %s %+d %s k %.2f sum %.2f natural %d' % (f, a[2], n, side, how, k, np.sum(N @ q['face']), int(np.sign(np.sum(N @ q['face'])) == -side)))
print('DONE')
