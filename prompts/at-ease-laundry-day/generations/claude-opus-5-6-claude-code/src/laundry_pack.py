"""Laundry movement small enough to travel: every second picture, steps of 0.4 mm, only the changes. pack: <folder> <out.npz.zst>; back: laundry_pack.py back <file> <folder>"""
import glob, io, json, os, sys, numpy as np, subprocess
from concurrent.futures import ProcessPoolExecutor
def one(f):
    P = np.load(f); Q = np.round(P[::2].astype(np.int32) / 4).astype(np.int16); D = Q.copy(); D[2:] = Q[2:] - 2 * Q[1:-1] + Q[:-2]; D[1] = Q[1] - Q[0]
    b = D.transpose(1, 2, 0).copy().view(np.uint8).reshape(-1, 2); return os.path.basename(f)[:-4], P.shape, subprocess.run(['zstd', '-q', '-15', '-c'], input=np.concatenate([b[:, 0], b[:, 1]]).tobytes(), stdout=subprocess.PIPE).stdout
def back(n, shape, z):
    N = len(range(0, shape[0], 2)); b = np.frombuffer(subprocess.run(['zstd', '-q', '-d', '-c'], input=z, stdout=subprocess.PIPE).stdout, np.uint8); h = len(b) // 2
    D = np.stack([b[:h], b[h:]], 1).copy().view(np.int16).reshape(shape[1], shape[2], N).transpose(2, 0, 1).astype(np.int32)
    Q = D.copy(); v = np.cumsum(D[1:], 0); Q = np.concatenate([D[:1], D[:1] + np.cumsum(v, 0)])
    P = np.empty(shape, np.int16); P[::2] = Q * 4; m = P[2::2].shape[0]; P[1:2 * m:2] = ((P[0:2 * m - 1:2].astype(int) + P[2:2 * m + 1:2]) // 2)
    if shape[0] % 2 == 0: P[-1] = P[-2]
    return P
if __name__ == '__main__':
    if sys.argv[1] == 'back':
        Z = np.load(sys.argv[2], allow_pickle=False); os.makedirs(sys.argv[3], exist_ok=True)
        for n in Z['names']: np.save(f'{sys.argv[3]}/{n}.npy', back(n, tuple(Z[n + '_shape']), Z[n].tobytes())); open(f'{sys.argv[3]}/{n}.json', 'w').write(str(Z[n + '_json']))
    else:
        F = sorted(glob.glob(sys.argv[1] + '/*.npy')); O = {}
        with ProcessPoolExecutor(12) as ex: R = list(ex.map(one, F))
        for n, sh, z in R: O[n], O[n + '_shape'], O[n + '_json'] = np.frombuffer(z, np.uint8), sh, open(f'{sys.argv[1]}/{n}.json').read()
        np.savez(sys.argv[2], names=[r[0] for r in R], **O)
        w = max((np.abs(back(n, sh, z).astype(int) - np.load(f)).max(), n) for (n, sh, z), f in zip(R, F)); print('PACK', os.path.getsize(sys.argv[2]) // 1000000, 'MB, largest difference', w[0] / 10, 'mm in', w[1])
