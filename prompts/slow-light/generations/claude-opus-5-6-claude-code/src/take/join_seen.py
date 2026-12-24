"""The stretch that was drawn again (section R) keeps every piece of land in full that the finished film kept in the sections it lies in (C, D and E): then a mountain behind us throws the same shadow on the far wall on both sides of a joint.
System Python, after python take/unseen.py R:   python take/join_seen.py"""
import os, pathlib
import numpy as np
f = pathlib.Path(__file__).resolve().parent.parent / "tex" / "take_seen.npz"; z = np.load(f); d = {k: z[k] for k in z.files}; more = {}
for k in [k for k in d if k.startswith("R/")]:
    n = k[2:]; old = d[k]; new = old.copy()
    for s in "CDE":
        q = d.get(f"{s}/{n}")
        if q is not None and q.shape == old.shape: new = new | q
    a, b = (int(np.unpackbits(x).sum()) if x.dtype == np.uint8 else int(x.sum()) for x in (old, new)); d[k] = new
    if a != b: more[n] = (a, b)
g = f.with_suffix(".part.npz"); np.savez_compressed(g, **d); os.replace(g, f); print(len(more), "pieces keep more:", ", ".join(f"{n} {a} -> {b}" for n, (a, b) in sorted(more.items(), key=lambda q: q[1][0] - q[1][1])[:12]))
