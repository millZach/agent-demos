"""Made-up frames 1640 to 1759 across the join at 1698, with four planted faults, to test finish.py, check.py and film.sh."""
import os, sys, numpy as np, OpenEXR
R = "/root/work/wideopen/out/fake"; yy, xx = np.mgrid[0:360, 0:640].astype(np.float32); r = np.random.default_rng(1)
for f in range(1640, 1760):
    p = "room" if f < 1698 else "space"; os.makedirs(f"{R}/{p}", exist_ok=True); a = np.arctan2(yy - 180, xx - 320) + f * .01
    x = (.16 + .14 * np.sin(a * 14))[..., None] * np.array([.9, .5, .25] if p == "room" else [.2, .3, .8], np.float32)
    if f == 1655: continue                                   # missing
    if f == 1735: x = x * 0                                  # black
    if f == 1745: x = x * 1.8                                # flash
    if f in (1750, 1751): x = last                           # stands still
    last = x; OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": x.astype(np.float16)}).write(f"{R}/{p}/{f:04d}.exr")
print("made")
