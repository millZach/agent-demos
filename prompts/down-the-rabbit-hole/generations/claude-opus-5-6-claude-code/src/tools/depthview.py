"""depthview.py <frame.exr> <out.jpg> [grade module] : the distance layers of one frame side by side: averaged, first ray, old repair, new blend (near = light)"""
import sys, importlib, numpy as np; sys.path.insert(0, '/root/work/alice/src/film')
G = importlib.import_module(sys.argv[3] if len(sys.argv) > 3 else 'grade'); import OpenImageIO as oiio; from PIL import Image; import time
p = sys.argv[1]; first = oiio.ImageBuf(p); m = z = None
for i in range(first.nsubimages):
    ib = first if i == 0 else oiio.ImageBuf(p, i, 0)
    for k, n in enumerate(ib.spec().channelnames):
        if 'Mist' in n: m = np.clip(np.nan_to_num(np.ascontiguousarray(ib.get_pixels(oiio.FLOAT)[..., k]).astype(np.float32), nan=1.0), 0, 1) * np.float32(70)
        elif 'Depth' in n: z = np.clip(np.nan_to_num(np.ascontiguousarray(ib.get_pixels(oiio.FLOAT)[..., k]).astype(np.float32), nan=70.0, posinf=70.0), 0, 70)
old = G.calm(G.mend(m.copy()), 70.0); G.clear(m[:64, :64], z[:64, :64], z[:64, :64], 70.0); t = time.time(); new = G.calm(G.clear(m, z, G.calm(z, 70.0), 70.0), 70.0); print('clear', round(time.time() - t, 2), 's')
v = lambda d: (255 * np.clip(1 - np.log2(np.maximum(d, .4) / .4) / 5, 0, 1)).astype(np.uint8)
o = np.concatenate([np.concatenate([v(m), v(z)], 1), np.concatenate([v(old), v(new)], 1)], 0); Image.fromarray(o).save(sys.argv[2], quality=88)
print('zero-ish', round(float((m <= .03).mean()), 4), 'difference old to new over 10 %', round(float((np.abs(old - new) > .1 * new).mean()), 4))
