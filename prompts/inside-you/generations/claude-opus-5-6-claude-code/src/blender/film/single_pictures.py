# finds single pictures and whole runs that sit wrongly beside their neighbours: fields of 80 x 80 pixels, each picture against the middle of its two neighbours on each side; compared with how much its surroundings do that anyway
# use: python single.py [folder of the scenes] ; needs no film
import sys, os, glob, numpy as np
from multiprocessing import Pool
from PIL import Image
R = sys.argv[1] if len(sys.argv) > 1 else '/root/work/insideyou/film/final'
def one(p): a = np.asarray(Image.open(p).convert('RGB').resize((320, 180), Image.BOX), 'f4'); return a.reshape(18, 10, 32, 10, 3).mean((1, 3))
if __name__ == '__main__':
    with Pool(48) as P:
        for f in ('fan', 'spine', 'membrane', 'branch'):
            L = sorted(glob.glob(f'{R}/{f}/[0-9]*[0-9].png')); a = np.stack(P.map(one, L, chunksize=4)); nr = np.array([int(os.path.basename(p)[:-4]) for p in L]); d = np.zeros_like(a); d[2:-2] = (-a[:-4] + 4 * a[1:-3] - 6 * a[2:-2] + 4 * a[3:-1] - a[4:]) / 6
            e = np.abs(d).mean(3).reshape(len(a), -1); s = np.sort(e, 1)[:, -58:].mean(1); m = np.array([np.median(np.r_[s[max(0, i - 9):max(0, i - 3)], s[i + 4:i + 10]]) for i in range(len(s))]); q = s / np.maximum(m, .08); i = [k for k in np.argsort(-q)[:14]]
            print(f, len(a), 'pictures; the ten fields with the largest difference, against the surroundings:', ' '.join(f'{nr[k]}:{s[k]:.2f}/{m[k]:.2f}' for k in sorted(i) if q[k] > 1.8))
