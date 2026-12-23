"""What in the birds' poses jumps from one frame to the next, without rendering: blender -b --factory-startup --python film/jumps.py -- <from> <to> [names]"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from assets import crew, motion


def flat(o, at=''):
    if isinstance(o, dict):
        return {k2: v2 for k, v in o.items() for k2, v2 in flat(v, at + '.' + str(k)).items()}
    if isinstance(o, (bool, int, float, np.floating, np.integer)):
        return {at: float(o)}
    if isinstance(o, (tuple, list, np.ndarray)):
        return {k2: v2 for i, v in enumerate(o) for k2, v2 in flat(v, at + '[%d]' % i).items()}
    return {}


a = sys.argv[sys.argv.index('--') + 1:]
lo, hi = int(a[0]), int(a[1])
S = {f: {n: flat(s) for n, s in crew.states(f / 60, 'A' if f < 2376 else 'B').items() if s} for f in range(lo - 2, hi + 2)}
found = []
for f in range(lo, hi):
    for n in S[f]:
        if n not in S[f - 1]:
            found.append((9.0, f, n, 'appears', 0, 0)); continue
        for k, v in S[f][n].items():
            try:
                p, q, r = S[f - 1][n][k], S[f - 2][n][k], S[f + 1][n][k]
            except KeyError:
                continue
            jump = abs(v - p) - 2.5 * max(abs(p - q), abs(r - v))
            if jump > 0.004:
                found.append((jump, f, n, k, p, v))
        for k in set(S[f - 1][n]) ^ set(S[f][n]):
            found.append((5.0, f, n, 'only on one side: ' + k, 0, 0))
print('spans', {n: [(round(x, 2), round(y, 2)) for x, y in s] for n, s in motion._hold_spans().items()})
for j in sorted(found, key=lambda j: (-j[0]))[:60]:
    print('JUMP %.3f frame %d (%.2f s) %s %s %.3f -> %.3f' % (j[0], j[1], j[1] / 60, *j[2:]))
print('DONE', len(found))
