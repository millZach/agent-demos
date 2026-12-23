"""Fades the raw pictures of a place into a second version of the same pictures, so that a step in the light becomes a slow change nobody sees.
  py/bin/python tools/soften.py blood 826 861 out/final_clean/blood [--dry]       picture 826 is nearly all old, 861 all new; 862 follows without a step
Keeps the old ones in out/final_before/<place>/, writes the mixed ones to out/final/<place>/ and takes the joined pictures away, so that src/film.py joins them again."""
import os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, OpenEXR
H = "/root/work/beats"; place, a, b, new = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; dry = "--dry" in sys.argv; old, keep = f"{H}/out/final/{place}", f"{H}/out/final_before/{place}"; os.makedirs(keep, exist_ok=True)
miss = [f for f in range(a, b + 1) if not (os.path.exists(f"{new}/{f:04d}.exr") and (os.path.exists(f"{old}/{f:04d}.exr") or os.path.exists(f"{keep}/{f:04d}.exr")))]
if miss: sys.exit(f"not drawn yet: {miss}")
def one(f):
    n = f"{f:04d}.exr"
    if not os.path.exists(f"{keep}/{n}"): shutil.copy2(f"{old}/{n}", f"{keep}/{n}")
    u = (f - a + 1) / (b - a + 1); w = u * u * u * (u * (6 * u - 15) + 10)
    with OpenEXR.File(f"{keep}/{n}") as x, OpenEXR.File(f"{new}/{n}") as y:
        k = "RGBA" if "RGBA" in x.channels() else "RGB"; p, q = x.channels()[k].pixels.astype(np.float32), y.channels()[k].pixels.astype(np.float32); m = (p * (1 - w) + q * w).astype(np.float16)
        if not dry:
            OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {k: m}).write(f"{old}/.{n}"); os.replace(f"{old}/.{n}", f"{old}/{n}")
            if os.path.exists(f"{H}/out/final/done/{f:04d}.png"): os.remove(f"{H}/out/final/done/{f:04d}.png")
    g = lambda v: " ".join("%.4f" % c for c in v[..., :3].reshape(-1, 3).astype(np.float64).mean(0)); return f"{f} new part {w:.3f}   old {g(p)}   new {g(q)}   mixed {g(m)}"
with ThreadPoolExecutor(8) as ex:
    for l in ex.map(one, range(a, b + 1)): print(l, flush=True)
