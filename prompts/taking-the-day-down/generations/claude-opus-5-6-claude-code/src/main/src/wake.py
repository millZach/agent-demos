"""The waves the hem leaves behind on the lake. For every spot of water: the moment the silk leaves it for the last time, read from the maps "silk straight above" of all pictures. The crests then run along the hem by themselves, whatever way it moved.
python wake.py <name of the film folder>     after filmprep.py and before drawing; writes data/film_<name>/wake.npz (read by scene.py and filmcomp.py)"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
from layout import *
from cover import lake_dist, ramp
from noise import gnoise

SPEED = 310.          # metres a second: about how fast the hem goes over the lake; turns time into the distance behind the hem
WAVES = [(16., .060, .60), (9.5, .070, .55), (5.6, .050, .50), (3.1, .030, .45)]          # length in metres, steepness, after how many seconds it has died down to a third


def main(tag):
    t0 = time.time(); B = f'{DATA}/film_{tag}'; q = np.load(f'{B}/film.npz'); x0, y0, sx, sy, d = [float(v) for v in q['near']]; times = q['times']; n = len(times); io = ThreadPoolExecutor(8); big = lambda a: a[::-1].astype(np.float32)
    first = big(cv2.imread(f'{B}/near_0001.png', 0)) / 255 > .5; ny, nx = first.shape; x, y = np.meshgrid((x0 + (np.arange(nx) + .5) * d).astype(np.float32), (y0 + (np.arange(ny) + .5) * d).astype(np.float32)); lake = lake_dist(x, y) < 12; j, i = np.nonzero(lake); J, I = slice(max(j.min() - 60, 0), j.max() + 60), slice(max(i.min() - 60, 0), i.max() + 60); x, y, lake = x[J, I], y[J, I], lake[J, I]          # with a margin, so that distances are right
    inner = lambda m: cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) * d; read = lambda k: ((big(cv2.imread(f'{B}/near_{k:04d}.png', 0))[J, I] / 255 > .5), big(cv2.imread(f'{B}/low_{k:04d}.png', 0))[J, I] / 4)
    m, low = read(1); left = np.where(m, 1e6, times[0] - inner(~m) / SPEED).astype(np.float32); much = np.where(m, 0, .8).astype(np.float32); ahead = {}; count = 0
    for k in range(1, n):
        for a in range(k + 1, min(k + 9, n + 1)): ahead.setdefault(a, io.submit(read, a))
        m2, low2 = ahead.pop(k + 1).result(); gone = m & ~m2; left[~m & m2] = 1e6
        if gone.any():
            a, b = inner(m)[gone], inner(~m2)[gone]; left[gone] = times[k - 1] + (times[k] - times[k - 1]) * a / np.maximum(a + b, 1e-6); h = cv2.erode(low, np.ones((7, 7), np.uint8))[gone]; much[gone] = np.maximum(1 - ramp(h, 1., 3.5), .25 * (1 - ramp(h, 4., 9.))); count += int(gone.sum())
        m, low = m2, low2
    left = np.where(m, times[-1] + inner(m) / SPEED, left).astype(np.float32); much = np.where(m, .8, much).astype(np.float32); left[left > 1e5] = times[-1] + 9.
    left = cv2.GaussianBlur(left, (0, 0), 2. / d); slow = cv2.GaussianBlur(left, (0, 0), 5. / d); gy, gx = np.gradient(slow, d); gx, gy = gx * SPEED, gy * SPEED; g = np.hypot(gx, gy); c = np.minimum(1, 1.6 / np.maximum(g, 1e-6)); gx, gy = gx * c, gy * c; much = cv2.GaussianBlur(much, (0, 0), 5. / d) * (g < 6)          # where it was slow the crests stand closer, up to a point
    e = lambda w, sd: np.clip(.62 + .75 * gnoise(x / w, y / w, sd), 0, 1.35); f = lambda w, sd: 5.5 * gnoise(x / w, y / w, sd); one = np.dstack([left, much, gx, gy]).astype(np.float32); two = np.dstack([e(46., 61), e(33., 62), f(60., 63), f(44., 64)]).astype(np.float32)
    waves = [(2 * np.pi / l, 2 * np.sqrt(9.81 * 2 * np.pi / l), s, tau) for l, s, tau in WAVES]; np.savez(f'{B}/wake.npz', area=np.array([x0 + I.start * d, y0 + J.start * d, x.shape[1] * d, x.shape[0] * d]), one=one, two=two, waves=np.array(waves), speed=SPEED)
    w = lake & (left > times[0]) & (left < times[-1]); print(f'wake: {x.shape[1]} x {x.shape[0]} spots, {count/1e6:.2f} M times a spot was left; hem on the water at {(much[w] > .6).mean():.0%} of the places it left; slope {np.percentile(g[w], [5, 50, 95]).round(2)}; {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main(sys.argv[1])
