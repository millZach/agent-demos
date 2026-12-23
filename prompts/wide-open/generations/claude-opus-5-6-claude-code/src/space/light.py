"""Does the light swing? Mean brightness (0..255) of the whole picture and of the forest (a strip under the horizon, sky and water left out) frame by frame.  python space/light.py DIR [a b]"""
import sys, os, glob, numpy as np
from PIL import Image
d = sys.argv[1]; a, b = (int(v) for v in (sys.argv[2:4] or (1876, 2016))); F = sorted(int(os.path.basename(f)[:4]) for f in glob.glob(f"{d}/[0-9]*.jpg")); F = [f for f in F if a <= f <= b]; W, G, M = [], [], []
for f in F:
    x = np.asarray(Image.open(f"{d}/{f:04d}.jpg").convert("RGB").resize((480, 270), Image.BOX)).astype(float); y = x @ (.2126, .7152, .0722); green = (x[..., 1] > x[..., 2] * 1.02) & (x[..., 1] > x[..., 0] * .80); green[:70] = False; dark = y < 26; dark[:120] = False; W.append(y.mean()); G.append(y[green].mean() if green.sum() > 300 else np.nan); M.append(np.percentile(y[green], 90) if green.sum() > 300 else np.nan)
W, G = np.array(W), np.array(G); step = F[1] - F[0] if len(F) > 1 else 1; k = max(1, round(18 / step))
for f, w, g, m in zip(F, W, G, M): print(f, "picture %5.1f" % w, "forest %5.1f" % g, "its bright tenth %5.1f" % m)
if len(F) > k + 2: print("largest change of the whole picture within .3 s: %.1f %%" % (100 * np.nanmax(np.abs(W[k:] / W[:-k] - 1))), "| of the forest: %.1f %%" % (100 * np.nanmax(np.abs(G[k:] / G[:-k] - 1))), "| forest from %.0f to %.0f" % (np.nanmin(G), np.nanmax(G)))
