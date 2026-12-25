"""where does a flaw come from: one picture of roll.py raw, its distances, finished with and without the added blur.  ../py/bin/python src/green_raw.py <number> x0 x1 y0 y1 <folder> <folder> -> out/raw.png"""
import os, sys, json, shutil, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cv2, finish, roll_finish as R
from multiprocessing import Pool
def job(a):
    src, bl, n = a; d = f'tmp/fz_{src}{bl}'; os.makedirs(d, exist_ok=True); shutil.copy(f'out/{src}/{n}.exr', d); i = json.load(open(f'out/{src}/{n}.json')); i['blur'] = bl; json.dump(i, open(f'{d}/{n}.json', 'w')); M = [tuple(x) for x in sorted(json.load(open(f'out/{src}/meter.json')))]; K = dict(R.K); K.update(out=d, procs=1, year=0); print(src, bl, R.one((f'{d}/{n}.exr', M, K)), flush=True); return f'{d}/{n}.jpg'
if __name__ == '__main__':
    n = sys.argv[1]; x0, x1, y0, y1 = map(int, sys.argv[2:6]); F = sys.argv[6:]; J = [(s, b, n) for s in F for b in (0, 1)]
    with Pool(4) as p: P = p.map(job, J, chunksize=1)
    r = []
    for s in F:
        a, m = finish.read(f'out/{s}/{n}.exr'); f = a.shape[1] / 1280; c = lambda q: q[int(y0 * f):int(y1 * f), int(x0 * f):int(x1 * f)]
        r += [c((np.clip(a * 1.6, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]), np.repeat(c((np.clip(np.log10(np.maximum(m * 2e5, 1)) / 5.3, 0, 1) * 255).astype(np.uint8))[..., None], 3, 2)] + [c(cv2.imread(q)) for q, j in zip(P, J) if j[0] == s]
    cv2.imwrite('out/raw.png', np.concatenate([cv2.resize(x, (1600, 1600 * (y1 - y0) // (x1 - x0)), interpolation=cv2.INTER_NEAREST) for x in r]))
