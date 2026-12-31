"""wall.py <glob> ... : brightness (x1000) of the wall behind INK (0..0.17, 0..0.14 of the whole picture from the top left) and of the whole picture, per picture"""
import glob, sys, os
import numpy as np
import OpenImageIO as oiio
for g in sys.argv[sys.argv.index("--") + 1:]:
    print("SET", g)
    out = []
    for p in sorted(glob.glob(g)):
        i = oiio.ImageInput.open(p); s = i.spec(); v = np.asarray(i.read_image(0, 0, 0, 3, oiio.FLOAT), np.float32).reshape(s.height, s.width, 3); i.close()
        v = np.clip(v, 0, 4); H, W = v.shape[:2]
        if W < .5 * s.full_width or W < 400:
            a = v
        else:
            a = v[:int(.14 * H), :int(.17 * W)]
        out.append(f"{os.path.basename(p)[:-4]}:{a.mean() * 1000:.1f}/{v.mean() * 1000:.1f}")
    print("  ", *out, flush=True)
