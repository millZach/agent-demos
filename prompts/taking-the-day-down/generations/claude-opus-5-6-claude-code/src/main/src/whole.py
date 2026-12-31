"""Is every picture of a film there, complete, and as bright as its neighbours?   python whole.py <dir> <from> <to>     ends with "all whole" or says what is wrong"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); cv2.setNumThreads(1)


def one(k):
    p = f'{d}/p_{k:04d}.png'
    if not os.path.exists(p): return k, 'missing', 0
    q = open(p, 'rb').read()
    if q[-8:-4] != b'IEND': return k, 'cut off', 0
    im = cv2.imdecode(np.frombuffer(q, np.uint8), 1)
    if im is None or im.shape != (1440, 2560, 3): return k, 'cannot be read or has another size', 0
    return k, '', float(im.mean())


with ThreadPoolExecutor(12) as io: R = list(io.map(one, range(a, b + 1)))
bad = [(k, w) for k, w, _ in R if w]; m = np.array([v for *_, v in R]); s = np.abs(m[1:-1] - (m[:-2] + m[2:]) / 2) if len(m) > 2 else np.zeros(1); i = int(s.argmax()); print(f'{len(R)} pictures, brightness {m.min():.1f} to {m.max():.1f}, largest step against the neighbours {s.max():.3f} at picture {a + 1 + i}'); print('all whole' if not bad and s.max() < .15 else f'WRONG: {bad[:12]}')
