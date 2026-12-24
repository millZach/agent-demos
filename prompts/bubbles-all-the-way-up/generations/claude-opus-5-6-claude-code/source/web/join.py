"""Grains and soap -> one picture.   PYTHONPATH=lib py/bin/python web/join.py <from s> <to s> [fps=60] [size=2560x1440] [soap=out/web/soap] [out=out/web/film] [piece=1/2] [layers=1] [share=1] [moving=1] [layer=back] [every=1]
Light is added up: the grains shine, the soap only mirrors. layers=1: before 51.4 s, while the place galaxy still lies in the middle, writes <out>_back and <out>_front instead of <out>.
share=1: until 50.9 s part of the grains is drawn by galaxy (look.mine). moving=1: grains on the moving foam (soap from web/soap/place.py), 0: on the still one (soap from web/place.py)."""
import os, sys, time, numpy as np
from splat import *
t0, t1 = float(sys.argv[1]), float(sys.argv[2]); kw = dict(x.split("=", 1) for x in sys.argv[3:]); fps = int(kw.get("fps", 60)); W, H = map(int, kw.get("size", "2560x1440").split("x")); soap, out = kw.get("soap", "out/web/soap"), kw.get("out", "out/web/film"); i, n = map(int, kw.get("piece", "1/1").split("/")); LAY = int(kw.get("layers", 1))
fr = [f for f in range(round(t0 * fps), round(t1 * fps)) if f % int(kw.get("every", 1)) == 0]; fr = fr[len(fr) * (i - 1) // n:len(fr) * i // n]; web = Web(W, H, fps, float(kw.get("blur", .5)), share=bool(int(kw.get("share", 1))), moving=bool(int(kw.get("moving", 1)))); miss = 0; tt = time.time()
ONLY = [kw["layer"]] if kw.get("layer") else ["back", "front"]
for f in fr:
    t = f / fps; tf = time.time()
    if LAY and t < 51.4 - 1e-6:
        for l in ONLY: save(f"{out}_{l}/{f:05d}.exr", web.frame(t, l)); print(f"FRAME {f:05d} t {t:.3f} {time.time() - tf:.1f} s", flush=True); tf = time.time()
        continue
    g = web.frame(t); s = f"{soap}/{f:05d}.exr"
    if os.path.exists(s):
        x = np.nan_to_num(read(s), nan=0., posinf=60.); x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC).clip(0) if x.shape[1] != W else x; g[..., :3] += x[..., :3]; g[..., 3] = np.maximum(g[..., 3], x[..., 3].clip(0, 1))
    elif t >= 52.2 - 1e-6: miss += 1
    save(f"{out}/{f:05d}.exr", g); print(f"{'GRAINS' if os.path.exists(s) else 'FRAME'} {f:05d} t {t:.3f} {time.time() - tf:.1f} s", flush=True)       # with soap the card's line counts (tools/night.py)
print(f"{len(fr)} frames joined, {(time.time() - tt) / max(len(fr), 1):.2f} s each, without soap {miss}")
