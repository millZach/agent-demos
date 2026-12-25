"""steps.py <folder> [first last]: finds a step of light in any part of the picture: brightness in 8 x 5 fields, the change between two neighbours against the changes before and after"""
import sys, glob, os, numpy as np; from PIL import Image
f = sorted(glob.glob(sys.argv[1] + '/[0-9]*.png')); f = [x for x in f if 'part' not in x]; n = np.array([int(os.path.basename(x)[:5]) for x in f])
if len(sys.argv) > 3: k = (n >= int(sys.argv[2])) & (n <= int(sys.argv[3])); f = [x for x, y in zip(f, k) if y]; n = n[k]
a = np.array([np.asarray(Image.open(x).convert('L').resize((8, 5), Image.BOX), float) for x in f]); d = np.diff(a, axis=0); r = []
for i in range(1, len(d) - 1):
    if n[i - 1] + 3 != n[i + 2]: continue
    e = np.abs(d[i] - (d[i - 1] + d[i + 1]) / 2); r.append((e.max(), n[i], n[i + 1], np.unravel_index(e.argmax(), e.shape)))
r.sort(reverse=True); print(len(f), 'pictures', n[0], 'to', n[-1], 'missing', sorted(set(range(n[0], n[-1] + 1)) - set(n.tolist()))[:20]); [print('%d to %d: step %.1f of 255 in field row %d column %d' % (b, c, e, *w)) for e, b, c, w in r[:8]]
