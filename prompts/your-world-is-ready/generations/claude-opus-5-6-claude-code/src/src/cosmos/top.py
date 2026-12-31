"""The big chip of `silicon` seen from above, made small for our wafer:   ./W -m 1 -t 2 src/cosmos/top.py
cache/silicon/big_top_*.exr -> cache/cosmos/top_c.exr (RGB colour, A roughness), top_m.exr (R metal, G height over its surroundings, B how finely lined). 4 % at each side are left out (loops of wire)"""
import numpy as np
import OpenImageIO as oi

from cosmos import exr

S, C, W, H = "/root/worlds/cache/silicon", "/root/worlds/cache/cosmos", 1280, 1152


def get(name):
    b = oi.ImageBuf(f"{S}/big_top_{name}.exr")
    w, h = b.spec().width, b.spec().height
    x, y = int(w * .04), int(h * .04)
    b = oi.ImageBufAlgo.cut(b, oi.ROI(x, w - x, y, h - y, 0, 1, 0, 3))
    return oi.ImageBufAlgo.resize(b, filtername="box", roi=oi.ROI(0, W, 0, H, 0, 1, 0, 3)).get_pixels(oi.FLOAT)


c, m, h = get("color"), get("mr"), get("height")[..., 0]
print("colour", c.mean((0, 1)), np.percentile(c, [5, 50, 95]), "metal", m[..., 0].mean(), "rough", m[..., 1].mean(), "height", h.min(), h.max())
lum = c @ np.array([.25, .6, .15])
near = oi.ImageBuf(oi.ImageSpec(W, H, 1, "float"))
near.set_pixels(oi.ROI(0, W, 0, H), np.ascontiguousarray(h[..., None], np.float32))
far = oi.ImageBufAlgo.make_kernel("gaussian", 41, 41)
low = oi.ImageBufAlgo.convolve(near, far).get_pixels(oi.FLOAT).reshape(H, W)
fine = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])) + np.abs(np.diff(lum, axis=0, prepend=lum[:1]))
exr.write(C + "/top_c.exr", np.dstack([c, m[..., 1]]))
exr.write(C + "/top_m.exr", np.dstack([m[..., 0], h - low, fine, np.ones_like(h)]))
v = np.clip(np.concatenate([c * 2.0, np.repeat(m[..., :1], 3, 2)], 1), 0, 1) ** (1 / 2.2)
o = oi.ImageBuf(oi.ImageSpec(2 * W, H, 3, "uint8"))
o.set_pixels(oi.ROI(0, 2 * W, 0, H), v.astype(np.float32))
o.write("/root/worlds/out/cosmos/top.jpg")
