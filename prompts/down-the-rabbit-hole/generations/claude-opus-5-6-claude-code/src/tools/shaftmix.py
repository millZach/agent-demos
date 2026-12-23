"""mixes the two light tests (off, constant) into any course of the light over time and measures how the sleeves brighten.
shaftmix.py measure | shaftmix.py write <curve> <out dir>"""
import sys, os, numpy as np, OpenImageIO as oiio
os.chdir('/root/work/alice'); sys.path.insert(0, 'src/film'); import comp as K
A, B = 'out/film/shaft0', 'out/film/shaft1'; F = [f for f in range(52, 169, 4) if os.path.exists(f'{A}/{f:05d}.exr') and os.path.exists(f'{B}/{f:05d}.exr')]
st = lambda x: np.clip(x, 0, 1); s5 = lambda x: st(x) ** 3 * (st(x) * (6 * st(x) - 15) + 10); s3 = lambda x: st(x) ** 2 * (3 - 2 * st(x))
C = dict(now=lambda f: st((f - 60) / 72), s5_132=lambda f: s5((f - 60) / 72), s3_132=lambda f: s3((f - 60) / 72), s5_150=lambda f: s5((f - 60) / 90), s3_150=lambda f: s3((f - 60) / 90), s5_140=lambda f: s5((f - 60) / 80), p2=lambda f: s3((f - 60) / 76) ** 1.5)
def read(p):
    ib = oiio.ImageBuf(p); n = list(ib.spec().channelnames); a = np.nan_to_num(ib.get_pixels(oiio.FLOAT)); i = [next(i for i, x in enumerate(n) if x.endswith('Combined.' + c)) for c in 'RGB']; return ib, a, i
if sys.argv[1] == 'measure':
    print('frame  ' + '  '.join(f'{k:>8}' for k in C) + '   (mean of the lit tenth of the picture, display value 0..255 after exposure)')
    prev = None
    for f in F:
        _, a, i = read(f'{A}/{f:05d}.exr'); _, b, _ = read(f'{B}/{f:05d}.exr'); a, b = a[..., i], b[..., i]; W = np.array([.3, .59, .11]); d = (b - a) @ W; t = f / 60
        m = d >= np.percentile(d, 90); ev = float(K.EV[f]); r = []
        for k, w in C.items():
            c = a + (b - a) * float(w(np.float64(f))); l = (np.maximum(c[m], 0) * 2.0 ** ev); y = l / (l + .25) * 1.25; r.append(255 * float(np.mean(np.clip(y, 0, 1) ** (1 / 2.2))))
        print(f'{f:5d}  ' + '  '.join(f'{x:8.1f}' for x in r), '   on/off light on it %.4f / %.4f' % (float((b[m] @ W).mean()), float((a[m] @ W).mean())), flush=True)
else:
    w = C[sys.argv[2]]; o = sys.argv[3]; os.makedirs(o, exist_ok=True)
    for f in F:
        n = oiio.ImageBuf(f'{A}/{f:05d}.exr').nsubimages; names, px = [], []
        for q in range(n):
            x, y = oiio.ImageBuf(f'{A}/{f:05d}.exr', q, 0), oiio.ImageBuf(f'{B}/{f:05d}.exr', q, 0); a, b = x.get_pixels(oiio.FLOAT), y.get_pixels(oiio.FLOAT); light = 'Combined' in x.spec().channelnames[0]
            names += list(x.spec().channelnames); px.append(a + (b - a) * float(w(np.float64(f))) if light else a)
        c = np.concatenate(px, -1).astype(np.float32); s = oiio.ImageSpec(c.shape[1], c.shape[0], c.shape[2], oiio.FLOAT); s.channelnames = tuple(names); u = oiio.ImageBuf(s); u.set_pixels(oiio.ROI(0, c.shape[1], 0, c.shape[0], 0, 1, 0, c.shape[2]), c); u.write(f'{o}/{f:05d}.exr')
