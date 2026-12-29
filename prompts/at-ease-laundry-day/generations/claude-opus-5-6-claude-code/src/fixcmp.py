"""fixcmp.py <old folder> <new folder> <out.jpg>: every picture in <new> against the one in <old>: mean difference and the patch that differs most (grain apart), old | new | difference x8 for the six largest."""
import cv2, numpy as np, os, sys
from multiprocessing import Pool
A, B, O = sys.argv[1:4]
def one(n):
    cv2.setNumThreads(1); a, b = (cv2.imread(f'{d}/{n}') for d in (A, B)); s = lambda x: cv2.GaussianBlur(cv2.resize(x, (960, 540), interpolation=3).astype('f'), (0, 0), 1.5)
    d = np.abs(s(a) - s(b)).mean(2); q = cv2.resize(d, (48, 27), interpolation=cv2.INTER_AREA); j = np.unravel_index(q.argmax(), q.shape); return n, float(d.mean()), float(q.max()), (int(j[1]) * 53, int(j[0]) * 53)
if __name__ == '__main__':
    L = sorted(x for x in os.listdir(B) if x.endswith('.png'))
    with Pool(12) as p: R = p.map(one, L)
    for n, m, k, at in R[::max(1, len(R) // 24)]: print(n[:5], f'mean {m:.2f} patch {k:.1f} at {at}', end=' | ')
    r = []
    for n, m, k, (x, y) in sorted(R, key=lambda q: -q[2])[:6]:
        a, b = (cv2.imread(f'{d}/{n}') for d in (A, B)); x = min(max(0, x - 400), 2560 - 860); y = min(max(0, y - 220), 1440 - 480); c = [z[y:y + 480, x:x + 860] for z in (a, b)]; c.append(np.clip(np.abs(c[0].astype('f') - c[1]) * 8, 0, 255).astype(np.uint8)); cv2.putText(c[0], n[:5], (8, 34), 0, 1.1, (0, 255, 255), 2); r.append(np.hstack(c))
    cv2.imwrite(O, np.vstack(r), [1, 82])
