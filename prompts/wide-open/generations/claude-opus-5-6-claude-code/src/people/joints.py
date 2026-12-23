"""Heights of knees, ankles, toes and wrists over the mat, and whether holding hands arrive. python people/joints.py t ..."""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "../src")]
import numpy as np, cast
from body import IX
for t in map(float, sys.argv[1:]):
    row = []
    for k in cast.SEATS:
        W = cast.world(k, t); p = cast.person(k); z = {b: (W[IX[b]][:3, :3] @ p.J[b] + W[IX[b]][:3, 3])[2] - cast.MAT for b in ("shankR", "shankL", "footR", "footL", "toeR", "toeL", "handR", "handL")}; bad = {b: round(float(v), 3) for b, v in z.items() if v < (.045 if "shank" in b else .012)}
        if bad: row.append((k, bad))
    print(t, row)
