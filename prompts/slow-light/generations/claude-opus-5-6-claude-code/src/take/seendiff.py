"""What would be thinned although it is seen, if a film ran with an old list (take_seen.npz) on the land of today?   python take/seendiff.py old.npz new.npz"""
import sys
import numpy as np
a, b = np.load(sys.argv[1]), np.load(sys.argv[2]); un = lambda m: np.unpackbits(m).astype(bool) if m.ndim == 1 else m
for s in "ABCDEF":
    o = []; free = 0
    for k in (q for q in b.files if q.startswith(s + "/")):
        if k not in a.files or a[k].shape != b[k].shape: free += 1; continue
        x, y = un(a[k]), un(b[k]); m = int((y & ~x).sum()); o.append((m, len(y.ravel()), k.split("/", 1)[1], b[k].ndim))
    o.sort(reverse=True); print(s, f"{free} things of another size (stay whole), {len(o)} of the same size; seen now but thinned with the old list:", ", ".join(f"{n} {m} of {t} {'tiles' if d == 2 else 'points'}" for m, t, n, d in o[:9] if m))
