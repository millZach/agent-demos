"""bad.py <folder under raw/> [since=<minutes>] ...   looks at every EXR picture there: not a number, all black, large black tiles, size, brightness against its neighbours. Run with our Blender's python (it has OpenImageIO):
blender/blender -b --factory-startup -noaudio -t 4 --python-use-system-env --python tools/bad.py -- rough rough_real"""
import glob
import os
import re
import sys
import time

import numpy as np
import OpenImageIO as oiio

a = sys.argv[sys.argv.index("--") + 1:]
o = dict(x.split("=") for x in a if "=" in x)
since = time.time() - 60 * float(o.get("since", 1e6))
t0, all_, wrong = time.time(), 0, 0
for r in [x for x in a if "=" not in x]:
    for d in sorted(glob.glob(f"/root/worlds/raw/{r}/*")):
        for kind in "wf":
            L, size = {}, {}
            for p in sorted(glob.glob(f"{d}/{kind}*.exr")):
                m = re.fullmatch(kind + r"(\d{5})\.exr", os.path.basename(p))
                if not m or os.path.getmtime(p) < since:
                    continue
                n = int(m[1])
                i = oiio.ImageInput.open(p)
                if not i:
                    print("  CANNOT READ", p)
                    wrong += 1
                    continue
                s = i.spec()
                q = np.asarray(i.read_image(0, 0, 0, min(3, s.nchannels), "half"), np.float32).reshape(s.height, s.width, -1)
                i.close()
                size.setdefault((s.width, s.height), []).append(n)
                nan = int((~np.isfinite(q)).sum())
                h, w = s.height // 8 * 8, s.width // 8 * 8
                b = np.nan_to_num(q[:h, :w].mean(2)).reshape(8, h // 8, 8, w // 8)
                L[n] = (float(np.nan_to_num(q).mean()), int((b.max((1, 3)) <= 0).sum()), nan)
            if not L:
                continue
            k = sorted(L)
            msg = []
            for j, n in enumerate(k):
                near = [L[x][0] for x in k[max(0, j - 3):j + 4] if x != n and abs(x - n) <= 6]
                m = float(np.median(near)) if near else L[n][0]
                if L[n][2] or L[n][0] < 1e-5 or near and not .8 < (L[n][0] + 1e-6) / (m + 1e-6) < 1.25 and abs(L[n][0] - m) > .004:
                    msg.append(f"{kind}{n:05d} ({n / 60:.2f} s): brightness {L[n][0]:.4f}, neighbours {m:.4f}, broken values {L[n][2]}")
            tiles = [L[n][1] for n in k]
            all_ += len(k)
            wrong += len(msg)
            print(f"{r}/{os.path.basename(d)} {kind}: {len(k)} pictures {k[0] / 60:.2f}-{k[-1] / 60:.2f}, sizes {({s: len(v) for s, v in size.items()})}, black tiles of 64: {min(tiles)}-{max(tiles)}" + ("" if msg else ", all fine"))
            for x in msg[:12]:
                print("    ", x)
print(f"{all_} pictures, {wrong} to look at, {time.time() - t0:.0f} s")
