"""Stars mirrored in the lake belong on dark water only: where the shore already shows white through it, their points are taken away.
python tools/shore.py <folder> <new folder> <from> <to> [first film picture]      p_XXXX.png; the other pictures of the folder are linked over. Works at any size."""
import os as _o; [_o.environ.setdefault(k, "1") for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")]
import os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

cv2.setNumThreads(1); src, dst, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(dst, exist_ok=True); ss = lambda v, p, q: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, np.float32) - p) / (q - p), 0, 1))


def one(k):
    n = f'p_{k:04d}.png'; v = cv2.imread(f'{src}/{n}'); z = v.shape[1] / 1920; e = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(r * z)) + 1,) * 2); f = v.astype(np.float32); g = f.max(2)
    calm = np.dstack([cv2.GaussianBlur(cv2.morphologyEx(v[..., c], cv2.MORPH_OPEN, e(3)), (0, 0), 1.2 * z) for c in range(3)]).astype(np.float32); base = cv2.GaussianBlur(calm, (0, 0), 7 * z); light, blue = base.max(2), base[..., 0] - base[..., 2]
    p = (((g - calm.max(2)) > 7) & (f[..., 2] - f[..., 0] < 14)).astype(np.uint8); _, lab, q, _ = cv2.connectedComponentsWithStats(p, connectivity=8); ok = (np.maximum(q[:, 2], q[:, 3]) <= 11 * z) & (q[:, 4] <= 45 * z * z); ok[0] = False          # points only: no ripples, no hems, nothing golden
    point = cv2.dilate(ok[lab].astype(np.uint8), e(1)).astype(np.float32) * float(ss(k, a, a + (b - a) * .3)); y = np.arange(v.shape[0], dtype=np.float32)[:, None] / z; w = cv2.GaussianBlur(point, (0, 0), .7 * z) * ss(light, 26, 44) * ss(blue, 10, 20) * ss(y, 590, 625); w = np.clip(w * 1.4, 0, 1)[..., None]
    o = f * (1 - w) + calm * w; cv2.imwrite(f'{dst}/{n}', (o + (np.random.default_rng(k).random((*w.shape[:2], 1)) - .5) * (w > 0)).clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); return k, int((w[..., 0] > .3).sum())


for f in os.listdir(src):
    if not (f[:2] == 'p_' and a <= int(f[2:6]) <= b) and not os.path.exists(f'{dst}/{f}'): os.link(f'{src}/{f}', f'{dst}/{f}')
with ThreadPoolExecutor(4) as io: r = list(io.map(one, range(a, b + 1)))
print('points of the picture calmed:', ', '.join(f'{k}: {n}' for k, n in r[::max(1, len(r) // 12)]))
