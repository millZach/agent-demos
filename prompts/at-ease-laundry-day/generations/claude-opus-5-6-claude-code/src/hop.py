"""hop.py <folder> <first> <last> <out.npy>: jumps that STAY, one picture to the next. Every picture is explained by moving the one before it along (optical flow);
what is left over in a patch, minus the most that is left over there in the two pictures before and after, is a hop. boil.py and check_jump.py only find single odd pictures.
2026-12-29: found the Heron's head changing its lean where one drawing program ended and the next began."""
import cv2, numpy as np, sys
from multiprocessing import Pool
F = sys.argv[1]; a0, b0 = int(sys.argv[2]), int(sys.argv[3])
rd = lambda g: cv2.GaussianBlur(cv2.resize(cv2.imread(f'{F}/{g:05d}.png'), (960, 540), interpolation=3), (0, 0), 1.5)
def left(a, b):
    ga, gb = cv2.cvtColor(a, 6), cv2.cvtColor(b, 6); f = cv2.DISOpticalFlow_create(1).calc(gb, ga, None); h, w = ga.shape; X, Y = np.meshgrid(np.arange(w), np.arange(h))
    m = cv2.remap(a, (X + f[..., 0]).astype('f'), (Y + f[..., 1]).astype('f'), 1, borderMode=1).astype('f'); d = np.abs(m - b).mean(2) / (8 + .5 * (m + b).mean(2)) * 30
    return cv2.resize(d, (24, 14), interpolation=cv2.INTER_AREA)
def part(q):
    cv2.setNumThreads(1); o = []; p = rd(q[0] - 1)
    for g in q: x = rd(g); o.append(left(p, x)); p = x
    return o
if __name__ == '__main__':
    G = list(range(max(2, a0), b0 + 1)); C = [G[i:i + 24] for i in range(0, len(G), 24)]
    with Pool(24) as p: W = np.array(sum(p.map(part, C, 1), []))
    N = len(W); R = np.full_like(W, 0)
    for d in (-2, -1, 1, 2):
        i = np.arange(N) + d; ok = (i >= 0) & (i < N); R[ok] = np.maximum(R[ok], W[i[ok]])
    E = (W - R).reshape(N, -1); j = E.argmax(1); e = E.max(1); np.save(sys.argv[4], np.stack([G, e, (j % 24) * 40, (j // 24) * 39], 1)); print('median', np.median(e).round(2), 'p99', np.percentile(e, 99).round(2))
    for k in np.argsort(-e)[:int(sys.argv[5]) if len(sys.argv) > 5 else 40]: print(G[k], round(float(e[k]), 1), (int(j[k] % 24) * 40, int(j[k] // 24) * 39), end=' | ')
