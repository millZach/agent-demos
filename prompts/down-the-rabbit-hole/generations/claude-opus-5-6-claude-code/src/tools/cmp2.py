"""cmp2.py out.jpg <dir a> <dir b> <width> <frames> : the same frames from two folders side by side, two pairs a row"""
import sys, numpy as np
from PIL import Image
o_, A, B, W, F = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), [int(x) for x in sys.argv[5].split(',')]; H = W * 9 // 16; o = Image.new('RGB', (W * 4 + 30, (H + 10) * -(-len(F) // 2)))
for k, f in enumerate(F):
    a, b = (Image.open(f'{d}/{f:05d}.jpg').convert('RGB') for d in (A, B)); d = np.abs(np.asarray(a, int) - np.asarray(b, int)).mean(2); print(f, 'mean', round(np.asarray(a).mean(), 1), '->', round(np.asarray(b).mean(), 1), 'change', round(d.mean(), 2), 'largest', round(d.max()))
    for j, i in enumerate((a, b)): o.paste(i.resize((W, H), Image.LANCZOS), (((k % 2) * 2 + j) * (W + 10), (k // 2) * (H + 10)))
o.save(o_, quality=90)
