# glint.py <in folder> <out folder> <last G> <first G> <step> <x> <y>: the sun's reflection in the Ox's glass is a flat white disc in the last seconds; give it a soft warm glow.
# Followed backwards from (x, y) in the last picture, centre to parts of a pixel; pictures in which it is not there are left as they are (not written). Prints where it was and how big.
import sys, os, numpy as np
from PIL import Image
import cv2      # PYTHONPATH=/work/atease/pylib
src, dst, last, first, step, x, y = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]), *map(float, sys.argv[6:8]); os.makedirs(dst, exist_ok=True); v = np.zeros(2); p = np.array([y, x]); lost = 0; W = int(os.environ.get('WIN', 40)); got = {}; blob = {}
for g in range(last, first - 1, -step):
    f = f'{src}/{g:05d}.png'
    if not os.path.exists(f): lost += 1; continue
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32); Z = (a.shape[0] / 1080) ** 2; q = p + v * (1 + lost); y0, x0 = np.maximum(np.round(q).astype(int) - W, 0); c = a[y0:y0 + 2 * W, x0:x0 + 2 * W]
    m = c.min(2) > 244; n, l = cv2.connectedComponents(m.astype(np.uint8), connectivity=4); best = None
    for i in range(1, n):
        k = l == i; s = k.sum(); yy, xx = np.nonzero(k); d = max(np.ptp(yy), np.ptp(xx)) + 1
        if 4 * Z <= s <= 260 * Z and s > .22 * d * d: e = np.hypot(yy.mean() + y0 - q[0], xx.mean() + x0 - q[1]); c = (e, s, yy.mean() + y0, xx.mean() + x0, yy + y0, xx + x0); best = c if best is None or e < best[0] else best      # .22: blurred or bent it is a short stroke, not a disc
    if best is None: lost += 1; print(g, 'not there'); continue
    n = np.array(best[2:4]); v = (n - p) / (1 + lost) if got else v; p = n; lost = 0; got[g] = (*n, best[1]); blob[g] = best[4:]
if not got: sys.exit('nothing found')
# size runs smoothly over time, so the glow does not pump
G = np.array(sorted(got)); R = np.sqrt(np.array([got[g][2] for g in G]) / np.pi); w = 18 // step
S = np.array([np.median(R[max(0, i - w):i + w + 1]) for i in range(len(G))]); fade = np.clip((G - G[0]) / 20., 0, 1) if G[0] > first else np.ones(len(G))
for g, r, u in zip(G, S, fade):
    a = np.asarray(Image.open(f'{src}/{g:05d}.png').convert('RGB')).astype(np.float32) / 255; h, wd = a.shape[:2]; cy, cx = got[g][:2]; yy, xx = np.mgrid[:h, :wd].astype(np.float32); yy -= cy; xx -= cx; d = np.hypot(xx, yy); k = h / 1080
    t = np.arctan2(yy, xx); core = np.exp(-(d / (r * 1.4)) ** 2 * .5); halo = .42 * np.exp(-(d / (r * 3.2))) + .10 * np.exp(-(d / (r * 11)) )
    ray = sum(.24 * np.exp(-(np.abs(np.cos(b) * yy - np.sin(b) * xx) / (r * .28)) ** 2 * .5) * np.exp(-d / (r * 4.5)) for b in (.35, 1.92))      # two thin crossed streaks, as in a real lens
    out = a.copy(); disc = d < r * 1.7; b = np.zeros((h, wd), np.uint8); b[blob[g]] = 1; disc |= cv2.dilate(b, np.ones((5, 5), np.uint8)) > 0
    ring = (d >= r * 1.9) & (d < r * 2.8) & ~disc; out[disc] = out[disc] * (1 - u) + u * a[ring].mean(0) if ring.any() else out[disc]      # the flat disc out, the light in
    lit = (np.clip(1.15 * core + halo + ray, 0, 1.2) * u)[..., None] * np.array([1., .93, .80], np.float32) * np.where(core[..., None] > .55, 1.08, 1.); out = 1 - (1 - out) * (1 - np.clip(lit, 0, 1))
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{dst}/{g:05d}.png', compress_level=1)
gap = [g for g in range(int(G[0]), int(G[-1]) + 1, step) if g not in got]; print('between them without it (would blink):', gap or 'none'); print(len(G), 'pictures with the sun in the glass:', G[0], 'to', G[-1]); print([(int(g), round(float(got[g][1]), 1), round(float(got[g][0]), 1), round(float(s), 1)) for g, s in zip(G, S)][::max(1, len(G) // 12)])
