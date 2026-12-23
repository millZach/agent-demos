"""frames_ok.py <folder> <from> <to> <step> : is every picture there, readable, not black, and does none jump out of the row? Prints what to look at."""
import sys, os, numpy as np, cv2; from concurrent.futures import ThreadPoolExecutor
D, a, b, st = sys.argv[1], *map(int, sys.argv[2:5]); cv2.setNumThreads(1)
def one(f):
    for e in ('jpg', 'png'):
        p = f'{D}/{f:05d}.{e}'
        if os.path.exists(p):
            i = cv2.imread(p, cv2.IMREAD_REDUCED_COLOR_4 if e == 'jpg' else cv2.IMREAD_COLOR); return None if i is None else cv2.resize(i, (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32)
F = list(range(a, b, st)); L = list(ThreadPoolExecutor(12).map(one, F)); miss = [f for f, x in zip(F, L) if x is None]; print('pictures', len(F) - len(miss), 'missing', len(miss), miss[:12])
ok = [(f, x) for f, x in zip(F, L) if x is not None]; m = np.array([x.mean() for _, x in ok]); print('dark', [f for (f, _), v in zip(ok, m) if v < 8], 'white', [f for (f, _), v in zip(ok, m) if v > 235])
if len(ok) > 5:
    X = np.stack([x for _, x in ok]); mid = np.abs(X[1:-1] - .5 * (X[:-2] + X[2:])).mean((1, 2, 3)); s = np.array([np.median(mid[max(0, i - 8):i + 9]) for i in range(len(mid))]); r = mid / (s + .6); k = np.argsort(-r)[:10]; print('jumps out of the row most (times the usual):', [(ok[i + 1][0], round(float(r[i]), 1)) for i in sorted(k) if r[i] > 1.8]); dm = np.abs(np.diff(m)); print('largest step in brightness', round(float(dm.max()), 2), 'at', ok[int(dm.argmax())][0])
