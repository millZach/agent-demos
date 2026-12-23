"""Look at the plan of the land before building it.  python land/plan_map.py   look/far/plan.jpg: from above (left), and what the eye sees as plain shapes in slow light (right)."""
import sys, time, math, numpy as np, cv2
import shape as S, world
from pathlib import Path
O = Path(sys.argv[1] if len(sys.argv) > 1 else "look/far/plan.jpg"); O.parent.mkdir(parents=True, exist_ok=True); t = time.time()
dx = 1.6; y, x = np.meshgrid(np.arange(1500, 60, -dx), np.arange(-800, 800, dx), indexing="ij"); z, d = S.height(x, y, True); gy, gx = np.gradient(z, -dx, dx); n = np.stack([-gx, -gy, np.ones_like(z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = world.to_sun(22.0); sh = np.clip((n * L).sum(-1), 0, 1) * .8 + .2
c = np.stack([sh * .85, sh * .92, sh], -1); lev = np.clip(z / 170, 0, 1)[..., None]; c = c * (.75 + .25 * lev); c[d["river"] < 6] = (.8, .45, .1); th = world.seen_sun(np.stack([x, y, z], -1).reshape(-1, 3)).reshape(z.shape); c[np.abs(th) < .06] = (0, 0, 1)
for a in (-45, -20, 0, 20, 45): r = np.arange(60, 1600, .8); i, j = ((np.sin(math.radians(a)) * r + 800) / dx).astype(int), ((1500 - np.cos(math.radians(a)) * r) / dx).astype(int); k = (i >= 0) & (i < x.shape[1]) & (j >= 0) & (j < x.shape[0]); c[j[k], i[k]] = (.2, .7, .9)
for px, py, top, R, sd in S.PILLARS: cv2.circle(c, (int((px + 800) / dx), int((1500 - py) / dx)), max(2, int(R / dx)), (.2, .2, .9), -1)
cv2.imwrite(str(O), (np.clip(c, 0, 1) * 255).astype("u1"), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(O, c.shape, f"{time.time() - t:.0f} s")
