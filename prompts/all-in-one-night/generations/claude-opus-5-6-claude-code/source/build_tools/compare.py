"""twelve pictures over the whole film, rebuilt scenes against the preview the owner approved: 16 x 9 fields and brightness; sheet with pairs (left approved, right new)"""
import os, subprocess, numpy as np; from PIL import Image, ImageDraw; from concurrent.futures import ThreadPoolExecutor as T
C = "/root/work/christmas/"; P = C + "film/tmp/preview/"; O = C + "film/tmp/compare/"; os.makedirs(O, exist_ok=True); F = [102, 1332, 2286, 2500, 2720, 2900, 3050, 3180, 3300, 3400, 3480, 3540]
def draw(f): return subprocess.run(["gpu", "blender", "-b", "--factory-startup", "-t", "12", "--python-exit-code", "3", "-P", P + "snap/film/film.py", "--", "--frames", f"{f}:{f + 1}:1", "--out", O, "--root", P + "snap/", "--w", "1920", "--samples", "96", "--blur", "1", "--fmt", "png8"], stdout=open(O + f"{f}.txt", "w"), stderr=subprocess.STDOUT, env={**os.environ, "WHO": "christmas", "LIGHT": "1"}).returncode
with T(16) as ex: print(list(ex.map(draw, F)))
g = lambda im: np.asarray(im.resize((320, 180), Image.BOX), np.float32).reshape(9, 20, 16, 20, 3).mean((1, 3, 4)); S = Image.new("RGB", (1920, 540 * len(F))); out = []; bad = 0
for i, f in enumerate(F):
    try: a, b = (Image.open(f"{d}film_{f:04d}.png").convert("RGB") for d in (P, O))
    except OSError as e: out.append(f"{f} MISSING {e}"); bad += 1; continue
    A, B = g(a), g(b.resize(a.size)); d = np.abs(A - B); w = "" if d.max() < 12 + .10 * A.max() and abs(A.mean() - B.mean()) < 1.2 + .03 * A.mean() else "  DIFFERENT"; bad += bool(w); out.append(f"{f / 60:5.1f} s  brightness {A.mean():.1f} / {B.mean():.1f}  largest field difference {d.max():.1f}{w}"); [S.paste(x.resize((960, 540), 3), (960 * k, 540 * i)) for k, x in enumerate((a, b))]; ImageDraw.Draw(S).text((8, 540 * i + 6), f"{f / 60:.1f} s   left: approved, right: new", fill=(255, 255, 0))
S.save(C + "build/compare.jpg", quality=88); out.append("SAME" if not bad else f"{bad} pictures DIFFERENT"); open(C + "build/compare.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
