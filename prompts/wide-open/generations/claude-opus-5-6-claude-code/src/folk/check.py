"""bash folk/py check.py who_kind ...    does the loop close, is anything torn or inside out? Numbers per part: largest and typical step between phases (mm), the step over the seam against the others, skin that comes through the cloth"""
import sys
import numpy as np
from scipy.spatial import cKDTree
import fcore as core
for a in sys.argv[1:]:
    D = np.load(f"/root/work/wideopen/folk/cache/{a}.npz"); print(a)
    for k in D.files:
        if k.endswith("_v"):
            v = D[k].astype(float); n = v.shape[0]; v = v.reshape(n, -1, 3); s = np.linalg.norm(np.roll(v, -1, 0) - v, axis=2) * 1000; acc = np.linalg.norm(np.roll(v, -1, 0) - 2 * v + np.roll(v, 1, 0), axis=2) * 1000; q = np.percentile(acc, 99, axis=1); print(f"   {k:14s} {v.shape[1]:7d} points  step most {s.max():5.0f}  typical {np.median(s):4.0f}   jerk 99% by phase: seam {max(q[0], q[-1]):4.0f}, rest {np.median(q[1:-1]):4.0f}, worst {q.max():4.0f} at {q.argmax()}   nan {np.isnan(v).sum()}")
