"""Retouch: a rock rib under the silk below the summit throws a small shadow of its own that reads as a dark smudge on the bright cloth. It is lifted to the light of the cloth around it, folds and grain stay.
python dodge.py <dir in> <dir out> [test=1,121,297]      the place is fixed on the mountain and followed through the flight of the camera"""
import glob, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import flight, cam_axes

AT = np.array([814., 3963., 374.]); RX, RY = 40., 46.


def spot(k):
    c = flight((k - 1) / 60); r, u, f = cam_axes(c); v = AT - np.array(c['pos']); z = v @ f; h = 18 / c['lens']; return 1280 + 1280 * (v @ r) / (h * z), 720 - 1280 * (v @ u) / (h * z)


def one(job):
    src, dst, k = job; im = cv2.imread(src); cx, cy = spot(k); x, y, R = int(round(cx)), int(round(cy)), 150; q = im[y - R:y + R, x - R:x + R].astype(np.float32); X, Y = np.meshgrid(np.arange(x - R, x + R) - cx, np.arange(y - R, y + R) - cy); lin = (q / 255)**2.2; G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)
    warm = (G(lin[..., 2], 1.5) > 1.35 * G(lin[..., 0], 1.5)).astype(np.uint8); silk = cv2.morphologyEx(warm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))); silk = G(cv2.erode(silk, np.ones((5, 5), np.uint8)).astype(np.float32), 1.5)          # the silk with its grey spot, not the blue night beside it
    e = np.sqrt((X / RX)**2 + (Y / RY)**2); w = np.clip((1.3 - e) / .6, 0, 1); w = w * w * (3 - 2 * w); ring = warm * silk * ((e > .95) & (e < 2.4)) * np.exp(-(X**2 + Y**2) / (2 * 62.**2)); m = np.maximum(G(ring.astype(np.float32), 26.), 1e-4)[..., None]; around = G((lin * ring[..., None]).astype(np.float32), 26.) / m; here = G(lin * silk[..., None], 4.) / np.maximum(G(silk, 4.), 1e-3)[..., None]          # every colour by itself: the shadow is bluer than the cloth
    gain = G(np.clip(around / np.maximum(here, 1e-3), .9, 3.), 2.)**(.9 * w * silk)[..., None]; im[y - R:y + R, x - R:x + R] = np.round(np.clip((lin * gain)**(1 / 2.2) * 255, 0, 255)).astype(np.uint8); cv2.imwrite(dst, im); return k, round(cx), round(cy), round(float(gain.max()), 2)


if __name__ == '__main__':
    a, b = sys.argv[1:3]; kv = dict(q.split('=', 1) for q in sys.argv[3:]); os.makedirs(b, exist_ok=True); L = sorted(glob.glob(f'{a}/p_*.png')); want = [int(v) for v in kv['test'].split(',')] if 'test' in kv else None; jobs = [(p, f'{b}/{os.path.basename(p)}', int(os.path.basename(p)[2:6])) for p in L]; jobs = [j for j in jobs if (want is None and not os.path.exists(j[1])) or (want and j[2] in want)]; cv2.setNumThreads(1)
    with ThreadPoolExecutor(8) as io: R = list(io.map(one, jobs))
    print(len(R), 'pictures', R[:: max(1, len(R) // 6)])
