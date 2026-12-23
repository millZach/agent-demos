import os, sys, time; sys.path.insert(0, "/root/work/wideopen/src")
import finish
import numpy as np, cv2
from multiprocessing import Pool
src = finish.read("/root/work/wideopen/out/lidbase.exr"); h, w = 720, 1280
def one(t):
    y = finish.finish(cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA), t); y = (np.clip(y, 0, 1) * 255).astype(np.uint8)[..., ::-1].copy(); cv2.putText(y, f"{t}", (20, 60), 0, 1.4, (255, 255, 255), 2); return y
if __name__ == "__main__":                                            # timing of one big frame, step by step
    cv2.setNumThreads(1); big = cv2.resize(src, (2560, 1440)); finish.tone()
    for n, fn in (("swell", lambda: finish.swell(big, 28.2)), ("veil", lambda: finish.veil(big, .055)), ("lids", lambda: finish.lids(big, 27.5)), ("lids again", lambda: finish.lids(big, 27.6)), ("tone", lambda: finish.tone().applyRGB(big.copy()))):
        t = time.time(); fn(); print(f"{n} {time.time() - t:.2f} s", end=", ")
    print(flush=True)
    T = [float(x) for x in sys.argv[1].split(",")]
    with Pool(4) as p: tiles = p.map(one, T)
    n = 3; tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % n); os.makedirs("look/lead", exist_ok=True)
    cv2.imwrite("look/lead/lids.jpg", cv2.resize(np.vstack([np.hstack(tiles[i:i + n]) for i in range(0, len(tiles), n)]), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
