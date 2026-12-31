"""Ground under a line in the direction of the pull: python ground.py x0 [y from] [y to] [step]"""
import sys, numpy as np, warp as wp
from layout import *
from land import *
wp.config.quiet = True; wp.init(); L = land('cuda:0'); C = land('cuda:0', pre='canopy_'); a = [float(v) for v in sys.argv[1:]]; y = np.arange(a[1] if len(a) > 1 else -900, (a[2] if len(a) > 2 else 2600) + 1, a[3] if len(a) > 3 else 100, dtype=np.float32)
for x0 in (a[0] - 200, a[0], a[0] + 200): x = np.full_like(y, x0); print(f'x {x0:5.0f}: ' + ' '.join(f'{int(q)}:{h:.0f}/{c:.0f}' for q, h, c in zip(y, heights(L, x, y), heights(C, x, y))), flush=True)
