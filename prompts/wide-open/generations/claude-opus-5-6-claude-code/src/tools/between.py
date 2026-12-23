"""The missing pictures of a rough film, made from their neighbours along the picture's own motion: 30 a second becomes 60. Never for the final. On the farm:
  py/bin/python tools/between.py out/rough1_done 0 4759 [--jobs 12] [--test]
For every pair f, f+2 that lies in the folder it writes f+1 (jpg). --test: predicts even pictures from f-2 and f+2 and says how far off they are (the gap is twice as long there, so it is a hard test)."""
import argparse, os
import cv2
import numpy as np
from multiprocessing import Pool
p = argparse.ArgumentParser(); p.add_argument("dir"); p.add_argument("a", type=int); p.add_argument("b", type=int); p.add_argument("--jobs", type=int, default=12); p.add_argument("--test", action="store_true"); p.add_argument("--force", action="store_true"); a = p.parse_args(); G = 4 if a.test else 2


def warp(im, fl):
    h, w = fl.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(im, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def middle(A, B):
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1); ga, gb = cv2.cvtColor(A, 6), cv2.cvtColor(B, 6); f, r = dis.calc(ga, gb, None), dis.calc(gb, ga, None)
    def halfway(fl, sign):                                                   # the motion seen from the middle: carried half its own way, twice, so that edges sit where the thing is
        m = fl * .5
        for _ in range(3): m = warp(fl, -m * 1.0) * .5
        return m
    mf, mr = halfway(f, 1), halfway(r, -1); x, y = A.astype(np.float32), B.astype(np.float32)
    ca = [warp(x, -mf), warp(x, mr)]; cb = [warp(y, mf), warp(y, -mr)]           # both pictures brought to the middle, along the motion measured forwards and backwards
    bad = [cv2.GaussianBlur(np.abs(ca[i] - cb[i]).sum(2), (0, 0), 2.0) for i in (0, 1)]; w = 1 / (1 + (bad[0] / 6) ** 2), 1 / (1 + (bad[1] / 6) ** 2); s = (w[0] + w[1])[..., None]
    return np.clip(((ca[0] + cb[0]) * .5 * w[0][..., None] + (ca[1] + cb[1]) * .5 * w[1][..., None]) / s, 0, 255).astype(np.uint8), np.minimum(*bad)


def one(f):
    cv2.setNumThreads(1); out = f"{a.dir}/{f + G // 2:04d}.jpg"
    if not a.test and os.path.exists(out) and not a.force:
        return None
    A, B = cv2.imread(f"{a.dir}/{f:04d}.jpg"), cv2.imread(f"{a.dir}/{f + G:04d}.jpg"); m, bad = middle(A, B)
    if not a.test:
        cv2.imwrite(out + ".part.jpg", m, [1, 95]); os.replace(out + ".part.jpg", out); return f + 1, float(bad.mean()), 0.0
    t = cv2.imread(out).astype(np.float32); return f + 2, float(np.abs(m - t).mean()), float(np.abs((A.astype(np.float32) + B) / 2 - t).mean())


if __name__ == "__main__":
    have = {int(x[:4]) for x in os.listdir(a.dir) if x.endswith(".jpg") and x[:4].isdigit() and len(x) == 8}; todo = [f for f in range(a.a - a.a % 2, a.b, 2) if f in have and f + G in have and (not a.test or f + 2 in have)]
    todo = todo[::8] if a.test else todo
    with Pool(a.jobs) as pool:
        r = [x for x in pool.map(one, todo, chunksize=2) if x]
    r.sort(key=lambda x: -x[1]); print(f"{len(r)} pictures; mean {np.mean([x[1] for x in r]):.2f}" + (f" off, plain mixing {np.mean([x[2] for x in r]):.2f}" if a.test else " doubt") + "; worst:", " ".join(f"{x[0]}:{x[1]:.1f}" for x in r[:14]))
