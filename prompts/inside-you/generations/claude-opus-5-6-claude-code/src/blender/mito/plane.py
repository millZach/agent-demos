"""Depth inside the membranes on a cut plane, as a picture for the cut-face material. python plane.py <field dir> <view json> <out png>"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, json, numpy as np; from concurrent.futures import ThreadPoolExecutor; from skimage.io import imsave
FD, VW, OUT = sys.argv[1:4]; M = json.load(open(FD + '/meta.json')); H = M['h']; lo = np.array(M['lo']); CEN = np.array([800., 60, 20]); C = json.load(open(VW)); D = np.load(FD + '/inner.npy', mmap_mode='r'); B = np.load(FD + '/body.npy', mmap_mode='r')
for k, c in enumerate(C['cuts']):
    N = np.array(c['normal'], float); N /= np.linalg.norm(N); P = np.array(c['point'], float); u = np.cross(N, [0.12, 0.93, 0.35]); u /= np.linalg.norm(u); w = np.cross(N, u); o = np.array(C.get('centre', C['camera']['target']), float); o = o - ((o - P) @ N) * N; W = C.get('cap_width', 22); nx, ny = 4096, 4096
    img = np.zeros((ny, nx), np.uint8)
    def row(r):
        y = (np.arange(*r) + .5) / ny - .5; x = (np.arange(nx) + .5) / nx - .5; q = (o + (x[None, :, None] * u + y[:, None, None] * w) * W) * 100 + CEN; g = np.clip((q - lo) / H, 0, np.array(D.shape) - 1.01).reshape(-1, 3); i = g.astype(int); f = (g - i).astype(np.float32)
        def tri(F): return sum(np.asarray(F[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c_]) * np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c_ - f[:, 2]) for a in (0, 1) for b in (0, 1) for c_ in (0, 1))
        d, b = tri(D), tri(B); t = np.where(b > -11, -b / M['t_om'], d / M['t_im']); img[r[0]:r[1]] = (np.clip(t, 0, 1) * 255).reshape(-1, nx)
    with ThreadPoolExecutor(8) as ex: list(ex.map(row, [(r, min(r + 64, ny)) for r in range(0, ny, 64)]))
    imsave(OUT.replace('.png', '%d.png' % k), img[::-1], check_contrast=False); json.dump(dict(o=o.tolist(), u=u.tolist(), w=w.tolist(), width=W), open(OUT.replace('.png', '%d.json' % k), 'w'))
