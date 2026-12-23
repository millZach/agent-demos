"""compares the end of every piece with the start of the next one (from lead/jumps.py): what is missing, and what stands somewhere else"""
import json, os, re, collections
O = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0]
def load(s): p = f'out/joins/{s}.json'; return json.load(open(p)) if os.path.exists(p) else None
for a, b, c in zip(O, O[1:], CUT):
    A, B = load(a), load(b)
    if not A or not B: print(f'== {c} {a} | {b}: not there yet'); continue
    A, B = A['last'], B['first']; both = set(A) & set(B); mv = []
    for k in both:
        x, y = A[k], B[k]; d = sum((p - q) ** 2 for p, q in zip(x[:3], y[:3])) ** .5; r = max(abs(p - q) for p, q in zip(x[5:], y[5:])); r = min(r, abs(r - 6.283))
        if d > .003 or r > .003 or x[4] != y[4]: mv.append((d + r, f'{k}: moved {d:.3f} m, turned {r:.3f}, points/power {x[4]} -> {y[4]}'))
    g = lambda s: collections.Counter(re.sub(r'[\d.]+$', '', k) for k in s)
    print(f'== {c} {a} | {b}: {len(both)} the same, {len(mv)} of them changed'); [print('   ', m) for _, m in sorted(mv, reverse=True)[:14]]
    print('    only before:', dict(g(set(A) - set(B)).most_common(30))); print('    only after: ', dict(g(set(B) - set(A)).most_common(30)))
