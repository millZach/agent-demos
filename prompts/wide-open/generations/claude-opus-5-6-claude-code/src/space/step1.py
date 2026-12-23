"""Runs on the laptop (PIL, numpy): things that stand in the picture for one to three frames only.   python space/step1.py DIR FROM TO
Like blink.py, but for frames one by one: a patch counts when it differs from the picture before and after it while these agree. Also writes DIR/hits.jpg: before, with, after for the strongest eight."""
import os, sys, numpy as np
from PIL import Image, ImageDraw
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = [f for f in range(a, b + 1) if os.path.exists(f"{d}/{f:04d}.jpg")]; X = {f: np.asarray(Image.open(f"{d}/{f:04d}.jpg").convert("RGB").resize((40, 23), Image.BOX)).astype(float) for f in F}; out = []
for n in (1, 2, 3):
    for f in F:
        ks = [f - 1, *range(f, f + n + 1)]
        if any(k not in X for k in ks): continue
        p, q = X[f - 1], X[f + n]; mid = np.mean([X[k] for k in range(f, f + n)], 0); s = np.abs(mid - (p + q) / 2).max(-1) - 1.2 * np.abs(p - q).max(-1); y, x = np.unravel_index(s.argmax(), s.shape); out.append((float(s.max()), f, n, (x + .5) / 40, (y + .5) / 23, int((s > 8).sum())))
out.sort(reverse=True); seen = []; print(len(F), "pictures")
for s, f, n, x, y, m in out:
    if any(abs(f - g) < 4 and abs(x - u) < .15 and abs(y - v) < .2 for g, _, u, v in seen): continue
    seen.append((f, n, x, y)); print(f"{f} to {f + n - 1}  at {x:.2f} {y:.2f}  strength {s:.0f}  patches {m}")
    if len(seen) == 8: break
S = Image.new("RGB", (3 * 480, 270 * len(seen)))
for i, (f, n, x, y) in enumerate(seen):
    for j, k in enumerate((f - 1, f, f + n)):
        im = Image.open(f"{d}/{k:04d}.jpg").convert("RGB").resize((480, 270)); D = ImageDraw.Draw(im); D.text((4, 2), str(k), fill=(255, 255, 255)); D.ellipse((x * 480 - 26, y * 270 - 26, x * 480 + 26, y * 270 + 26), outline=(255, 255, 0)); S.paste(im, (j * 480, i * 270))
S.save(f"{d}/hits.jpg", quality=88)
