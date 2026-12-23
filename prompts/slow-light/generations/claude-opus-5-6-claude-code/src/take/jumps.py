"""Do our own bones ever jump?  python take/jumps.py [other root]     (system Python, in a root with a bones table)
For every bone the way of its middle from one row of the table to the next; a bone that covers far more than in the rows before and after has flipped. And what of it could be seen: straight, as a shadow."""
import os, pathlib, subprocess, sys
import numpy as np
R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent).resolve(); sys.path[:0] = [str(R / "take"), str(R / "src")]
import path, bones, late
B = bones.Bones(); T, P = B.track.T, B.track.P; hz = 1 / (T[1] - T[0]); v = np.linalg.norm(np.diff(P, axis=0), axis=2); calm = np.maximum(np.median(np.stack([np.roll(v, k, 0) for k in (-3, -2, -1, 1, 2, 3)]), 0), .002); k = (v > .06 * 60 / hz) & (v > 2.5 * calm) & (T[:-1, None] > 0); i, j = np.nonzero(k); o = {}
for a, b in zip(i, j): o.setdefault(round(float(T[a]), 2), []).append((bones.NAMES[b], round(float(v[a, b]) * 100)))
print(f"{R.name}: {len(T)} rows, {hz:.0f} a second; rows with a jump: {len(o)}")
for t, q in sorted(o.items()): print(f"  {t:5.2f} s:", ", ".join(f"{n} {c} cm" for n, c in sorted(q, key=lambda x: -x[1])[:6]))
def turned():
    """Turning of each bone from row to row, degrees: a flip about its own length does not move its middle."""
    M = B.M[..., :3, :3]; c = np.clip((np.einsum("tbij,tbij->tb", M[:-1], M[1:]) - 1) / 2, -1, 1); return np.degrees(np.arccos(c))
a = turned(); near = np.maximum(np.median(np.stack([np.roll(a, k, 0) for k in (-3, -2, -1, 1, 2, 3)]), 0), .5); k = (a > 12 * 60 / hz) & (a > 3 * near) & (T[:-1, None] > 0); i, j = np.nonzero(k); o = {}
for q, b in zip(i, j): o.setdefault(round(float(T[q]), 2), []).append((bones.NAMES[b], round(float(a[q, b]))))
print("rows in which a bone turns suddenly:", len(o))
for t, q in sorted(o.items()): print(f"  {t:5.2f} s:", ", ".join(f"{n} {c} deg" for n, c in sorted(q, key=lambda x: -x[1])[:6]))
