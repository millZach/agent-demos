"""onoffcmp.py <dir> : how much of the picture gets lighter or darker, and by how much, when the thing is there or not (raw light, 32 x 18 fields, in stops)"""
import sys, os, glob, numpy as np, OpenImageIO as oiio
d = sys.argv[1]
def rd(p):
    ib = oiio.ImageBuf(p); n = list(ib.spec().channelnames); a = np.nan_to_num(ib.get_pixels(oiio.FLOAT)); g = lambda e: next(i for i, x in enumerate(n) if x.endswith('Combined.' + e)); return np.minimum(a[..., [g('R'), g('G'), g('B')]], 2.0) @ np.array([.3, .59, .11])
for p in sorted(glob.glob(d + '/*_on.exr')):
    q = p.replace('_on.exr', '_off.exr')
    if not os.path.exists(q): continue
    a, b = rd(p), rd(q); h, w = a.shape; k = 20; s = lambda x: x[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k).mean((1, 3)); A, B = s(a), s(b); e = 1.5e-3; j = np.log2(A + e) - np.log2(B + e)
    y, x = np.unravel_index(np.argmax(np.abs(j)), j.shape); u = np.abs(a - b) > np.maximum(.15 * b, 2e-3)
    print('%-22s whole picture %+.3f stops | middle field %+.3f | tenths %+.3f %+.3f | largest %+.2f at field (%d,%d) of (%d,%d) | fields over 0.1 stop %2d %% | pixels changed %.1f %%' % (os.path.basename(p)[:-7], np.log2(a.mean() / b.mean()), np.median(j), np.percentile(j, 10), np.percentile(j, 90), j[y, x], x, y, j.shape[1], j.shape[0], 100 * (np.abs(j) > .1).mean(), 100 * u.mean()))
