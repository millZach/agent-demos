# usage: python r/scanf.py   -- scans f24/<shot> frames: unreadable, wrong size, dark, pops, and difference from the reviewed draft frames in d24
import glob, os, sys
import numpy as np
from PIL import Image
want = dict(nothing=228, planet=216, crowd=168, time=192, dive=18, swap=168, home=168)
def small(f, size=(108, 135)):
    im = Image.open(f); im.load()
    return im.size, np.asarray(im.convert('RGB').resize(size, Image.BILINEAR), dtype=np.float32) / 255.
for s, n in want.items():
    fs = sorted(glob.glob('f24/%s/*.png' % s))
    names = [os.path.basename(f) for f in fs]
    miss = [i for i in range(n) if '%04d.png' % i not in names]
    bad, mean, dif, dd = [], [], [], []
    prev = None
    for f in fs:
        try:
            sz, a = small(f)
        except Exception as e:
            bad.append((os.path.basename(f), str(e)[:40])); continue
        if sz != (1080, 1350): bad.append((os.path.basename(f), sz))
        mean.append(a.mean())
        dif.append(0. if prev is None else float(np.abs(a - prev).mean()))
        prev = a
        g = 'd24/%s/%s' % (s, os.path.basename(f))
        if os.path.exists(g):
            dd.append(float(np.abs(a - small(g)[1]).mean()))
        else:
            dd.append(-1)
    mean, dif, dd = np.array(mean), np.array(dif), np.array(dd)
    pops = []
    for i in range(2, len(dif) - 2):
        nb = np.median(np.r_[dif[max(1, i - 6):i - 1], dif[i + 2:i + 7]])
        if dif[i] > .02 and dif[i] > 4 * nb + .01 and dif[i + 1] > 4 * nb + .01:
            pops.append(i)
    dark = [i for i in range(len(mean)) if mean[i] < .02]
    far = [(int(i), round(float(dd[i]), 3)) for i in np.argsort(-dd)[:5]]
    print('%-8s frames %d/%d missing %s bad %s' % (s, len(fs), n, miss[:5], bad[:5]))
    print('   mean %.3f..%.3f dark %s' % (mean.min(), mean.max(), dark[:12]))
    print('   biggest frame-to-frame %s' % [(int(i), round(float(dif[i]), 3)) for i in np.argsort(-dif)[:5]])
    print('   one-frame pops %s' % pops)
    print('   vs draft: median %.3f, furthest %s' % (float(np.median(dd[dd >= 0])) if (dd >= 0).any() else -1, far))
