"""How much every frame differs from the one before, and strips of frames to look at. python tools/motion.py <folder> <out.jpg> [strip starts, frames] [frames in a strip]
A sudden jump shows as a frame that changes far more than the frames next to it; flicker shows as brightness that goes up and down from frame to frame."""
import sys, os, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
D, OUT = sys.argv[1:3]; F = sorted(f for f in os.listdir(D) if f.endswith('.png') and 'tmp' not in f); num = np.array([int(f[1:5]) for f in F])
def load(f): return cv2.resize(cv2.imread(f'{D}/{f}'), (135, 240), interpolation=cv2.INTER_AREA).astype('f4')
with ThreadPoolExecutor(8) as ex: G = np.stack(list(ex.map(load, F)))
n = len(F); d = np.abs(G - np.roll(G, 1, 0)).mean((1, 2, 3)); b = G.mean((1, 2, 3)); T = num / 60.
print(n, 'frames; seam last->first', d[0].round(2), 'after it', d[1:4].round(2), 'before it', d[-3:].round(2))
med = np.array([np.median(np.concatenate([d[max(1, i - 6):i], d[i + 1:i + 7]])) for i in range(1, n)]); r = d[1:] / (med + .4); top = [i + 1 for i in np.argsort(-r)[:14]]; print('biggest jumps next to their neighbours (time s: change / usual):', '  '.join(f'{T[i]:.2f}: {d[i]:.1f}/{med[i - 1]:.1f}' for i in sorted(top)))
f2 = np.abs(b[1:-1] - (b[:-2] + b[2:]) / 2); top = np.argsort(-f2)[:10] + 1; print('biggest brightness wobbles (of 255):', '  '.join(f'{T[i]:.2f}: {f2[i - 1]:.2f}' for i in sorted(top)))
print('brightness each second', ' '.join(f'{b[(T >= s) & (T < s + 1)].mean():.0f}' for s in range(30))); print('change each second    ', ' '.join(f'{d[1:][(T[1:] >= s) & (T[1:] < s + 1)].mean():.1f}' for s in range(30)))
if len(sys.argv) > 3:
    k = int(sys.argv[4]) if len(sys.argv) > 4 else 12; rows = []
    for s in sys.argv[3].split(','):
        i0 = int(np.argmin(np.abs(num - int(s)))); row = []
        for i in range(i0, i0 + k): p = cv2.imread(f'{D}/{F[i % n]}'); p = cv2.resize(p, (180, 320), interpolation=cv2.INTER_AREA); cv2.putText(p, f'{T[i % n]:.2f}', (4, 14), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1, cv2.LINE_AA); row.append(p)
        rows.append(np.hstack(row))
    cv2.imwrite(OUT, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
