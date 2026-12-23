import sys, time; sys.path.insert(0, "src")
import numpy as np, cv2, finish
f = 330; x = finish.read(f"out/speed/room/{f:04d}.exr"); t0 = time.time(); a = finish.finish(x.copy(), f / 60); print("finish", round(time.time() - t0, 1), "s"); g = finish.grain; finish.grain = lambda y, f, k=0: y; b = finish.finish(x.copy(), f / 60); finish.grain = g
d = (a - b) * 255; print("grain: middle grey", d[(b[..., 1] > .4) & (b[..., 1] < .6)].std().round(2), "black bars", d[:100].std().round(3), "bright", d[b[..., 1] > .9].std().round(2))
c = lambda y: cv2.resize((np.clip(y[560:830, 1180:1660], 0, 1) * 255 + .5).astype(np.uint8), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST); cv2.imwrite("look/lead/grain.jpg", np.hstack([c(b), c(a)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
