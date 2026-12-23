"""Looks for what an eye would catch in moving pictures but not in stills: python pops.py <dir> [step=2] [from] [to]

blip: a patch that differs from the picture before AND the one after, which agree with each other (a one-frame flash, a
hole, a missing piece). jump: a patch, or the whole picture, that changes far more than in the pictures around it (a
piece that pops in or out, a change of light where two render pieces meet). Prints the strongest, worst first.
"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

where, step = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 2
a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 3600)
W, H, C = 480, 270, 15


def load(f):
    p = where / ('%05d.png' % f)
    if not p.exists():
        return f, None
    im = Image.open(p).convert('RGB').resize((W, H), Image.BOX)
    v = np.asarray(im, np.float32).mean(2)
    return f, v


def patch(d):
    return np.abs(d.reshape(H // C, C, W // C, C).mean((1, 3)))


with Pool(12) as pool:
    got = dict(pool.map(load, range(a, b, step), chunksize=8))
have = [f for f in got if got[f] is not None]
blips, change, whole = [], {}, {}
for f in have:
    p, n = got.get(f - step), got.get(f + step)
    if p is not None:
        change[f] = patch(got[f] - p)
        whole[f] = got[f].mean() - p.mean()
    if p is not None and n is not None:
        d = np.minimum(patch(got[f] - p), patch(got[f] - n)) - patch(n - p)
        k = np.unravel_index(d.argmax(), d.shape)
        blips.append((float(d[k]), f, (int(k[1]) * C * 4, int(k[0]) * C * 4)))
jumps, steps = [], []
for f in change:
    near = [change[g] for g in (f - 2 * step, f - step, f + step, f + 2 * step) if g in change]
    if len(near) >= 3:
        d = change[f] - 1.6 * np.max(near, 0)
        k = np.unravel_index(d.argmax(), d.shape)
        jumps.append((float(d[k]), f, (int(k[1]) * C * 4, int(k[0]) * C * 4), int((d > 6).sum())))
        steps.append((abs(whole[f]) - 1.6 * max(abs(whole[g]) for g in (f - step, f + step) if g in whole), f, float(whole[f])))
dark = [(float(got[f].mean()), f) for f in have if got[f].mean() < 4]
print('%d pictures' % len(have))
print('blips (level, frame, at in 1080p):', *['\n  %5.1f  %05d  %s' % x for x in sorted(blips, reverse=True)[:14]])
print('jumps (level, frame, at, patches):', *['\n  %5.1f  %05d  %s  %d' % x for x in sorted(jumps, reverse=True)[:14]])
print('whole picture brighter or darker:', *['\n  %5.1f  %05d  by %.1f' % x for x in sorted(steps, reverse=True)[:8]])
print('nearly black:', dark[:10])
