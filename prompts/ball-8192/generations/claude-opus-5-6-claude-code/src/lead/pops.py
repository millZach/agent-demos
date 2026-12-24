"""pops.py <folder> <from> <to> : single pictures that stand out in a run of drawn pictures (every 2nd): brightness steps, and pictures that change much more than their neighbours (a pop lasts one step; a fast move lasts many)"""
import sys, os, cv2, numpy as np
from multiprocessing import Pool
cv2.setNumThreads(1); D, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = '/root/work/ball/shots/'
def rd(f):
    p = f'{R}{D}/{f:05d}.jpg'
    if f < 856: p = f'{R}final/{f:05d}.png'
    im = cv2.imread(p); return None if im is None else cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32)
if __name__ == '__main__':
    F = list(range(a, b, 2))
    with Pool(6) as P: I = P.map(rd, F, 8)
    ok = [i for i in range(len(F)) if I[i] is not None]; L = np.array([I[i].mean() if I[i] is not None else np.nan for i in range(len(F))]); d = np.array([np.nan] + [np.abs(I[i] - I[i - 1]).mean() if I[i] is not None and I[i - 1] is not None else np.nan for i in range(1, len(F))])
    dl = np.abs(np.diff(L, prepend=np.nan)) / L * 100; med = np.array([np.nanmedian(d[max(0, i - 5):i + 6]) if np.isfinite(d[max(0, i - 5):i + 6]).any() else np.nan for i in range(len(F))]); r = d / med
    print(D, a, b, 'pictures', len(ok), '| light steps in %:', [(F[i], round(F[i] / 60, 2), round(float(dl[i]), 1)) for i in np.argsort(-np.nan_to_num(dl))[:6]]); print('  stand out:', [(F[i], round(F[i] / 60, 2), round(float(r[i]), 2)) for i in np.argsort(-np.nan_to_num(r))[:8]])
