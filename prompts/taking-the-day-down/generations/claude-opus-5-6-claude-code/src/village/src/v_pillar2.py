import sys, numpy as np, warp as wp
from layout import *
from land import *
wp.config.quiet = True; wp.init(); L = land('cpu'); P = f'{DATA}/pull/{sys.argv[1]}/x_'
for t in (13.2, 13.6, 14, 14.4, 14.8, 15.2, 15.6, 16, 16.4, 16.8):
    X = np.load(f'{P}{round(t * 30) * 2:04d}.npy'); g = heights(L, X[..., 0].ravel().astype(np.float32), X[..., 1].ravel().astype(np.float32)).reshape(X.shape[:2]); a = X[..., 2] - g; k = (np.abs(X[..., 0] - 230) < 450) & (X[..., 1] > 2900) & (X[..., 1] < 4300); b = np.where(k, a, -1); o = np.argsort(-b.ravel())[:20000]; pts = []
    for q in o:
        p = X.reshape(-1, 3)[q]
        if b.ravel()[q] > 25 and all(np.hypot(*(p[:2] - s[1][:2])) > 120 for s in pts): pts.append((b.ravel()[q], p, divmod(int(q), X.shape[1])))
        if len(pts) > 5: break
    print(f'{t:.1f}', ' | '.join(f'+{h:.0f} m at {p.round(0).tolist()} {ji}' for h, p, ji in pts), flush=True)
