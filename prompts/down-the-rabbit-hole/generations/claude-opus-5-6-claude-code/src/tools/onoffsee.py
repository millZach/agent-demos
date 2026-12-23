"""onoffsee.py <dir> <name,name,...> <out.jpg> : with, without and the difference, brightened"""
import sys, numpy as np, OpenImageIO as oiio; from PIL import Image, ImageDraw
d, names, dst = sys.argv[1:4]
def rd(p):
    ib = oiio.ImageBuf(p); n = list(ib.spec().channelnames); a = np.nan_to_num(ib.get_pixels(oiio.FLOAT)); g = lambda e: next(i for i, x in enumerate(n) if x.endswith('Combined.' + e)); return a[..., [g('R'), g('G'), g('B')]]
rows = []
for n in names.split(','):
    a, b = rd(f'{d}/{n}_on.exr'), rd(f'{d}/{n}_off.exr'); tm = lambda x: np.clip(np.clip(x, 0, None) * 5 / (np.clip(x, 0, None) * 5 + .6) * 1.4, 0, 1) ** (1 / 2.2); w = np.array([.3, .59, .11]); r = np.log2(a @ w + 1.5e-3) - np.log2(b @ w + 1.5e-3); k = np.zeros(a.shape); k[..., 0] = np.clip(r, 0, 1); k[..., 2] = np.clip(-r, 0, 1); k[..., 1] = .25 * np.abs(np.clip(r, -1, 1))
    im = Image.fromarray((np.concatenate([tm(a), tm(b), k], 1) * 255).astype(np.uint8)); ImageDraw.Draw(im).text((8, 6), n + '   with | without | difference (red: lighter with it, blue: darker with it, full = 1 stop)', fill=(255, 255, 0)); rows.append(im)
o = Image.new('RGB', (rows[0].width, sum(r.height for r in rows))); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height
o.save(dst, quality=90)
