"""Is the film smooth?  py/bin/python tools/check.py out/done/r1 0 2999 --step 2 [--sheet look/lead/sheet.jpg --every 60]
For every picture between two others: brightness, jump of brightness, and flicker (what differs from BOTH neighbours in the same direction after they are moved onto it along the picture's own motion).
Prints a line for each second, the worst places, and a sheet of small pictures with their film time."""
import argparse, os, sys
import cv2
import numpy as np
from multiprocessing import Pool
p = argparse.ArgumentParser(); p.add_argument("d"); p.add_argument("a", type=int); p.add_argument("b", type=int); p.add_argument("--step", type=int, default=1); p.add_argument("--sheet"); p.add_argument("--every", type=int, default=60); p.add_argument("--cols", type=int, default=6); p.add_argument("--wide", type=int, default=420); p.add_argument("--jobs", type=int, default=12); a = p.parse_args()
name = lambda f: next((q for q in (f"{a.d}/{f:04d}.{e}" for e in ("jpg", "png")) if os.path.exists(q)), None); fr = [f for f in range(a.a - a.a % a.step, a.b + 1, a.step) if name(f)]


def small(f, w=480):
    x = cv2.imread(name(f)); return cv2.resize(x, (w, round(w * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA)


def one(i):
    cv2.setNumThreads(1); f = fr[i]; x = small(f); l = float(cv2.cvtColor(x, 6).mean()) / 255; r = [f, l, 0, 0, 0]
    if 0 < i < len(fr) - 1 and fr[i - 1] == f - a.step and fr[i + 1] == f + a.step:
        g = cv2.cvtColor(x, 6); h, w = g.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); W = []; m = []
        for j in (fr[i - 1], fr[i + 1]):
            y = small(j); m.append(cv2.cvtColor(y, 6).mean() / 255); fl = flow.calc(g, cv2.cvtColor(y, 6), None); W.append(cv2.remap(y.astype(np.float32), xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        u, v = x - W[0], x - W[1]; k = np.where(np.sign(u) == np.sign(v), np.minimum(np.abs(u), np.abs(v)), 0).max(-1); k = cv2.GaussianBlur(k, (0, 0), 1.2); r[2] = l - (m[0] + m[1]) / 2; r[3] = float((k > 6).mean() * 100); r[4] = float(k.max())
    return r


if __name__ == "__main__":
    with Pool(a.jobs) as pool:
        t = np.array(pool.map(one, range(len(fr)), chunksize=6))
    print("  s     bright  jump(max)  flicker %(max)  strongest")
    for s in sorted({int(f // 60) for f in t[:, 0]}):
        q = t[t[:, 0] // 60 == s]; print(f"{s:4d}   {q[:, 1].mean():.3f}   {np.abs(q[:, 2]).max():.4f}   {q[:, 3].max():6.2f}   {q[:, 4].max():5.0f}")
    print("brightness jumps over .01:", [(int(f), round(j, 3)) for f, _, j, _, _ in t if abs(j) > .01][:30]); w = t[np.argsort(-t[:, 3])][:12]; print("most flicker:", [(int(x[0]), round(x[3], 1)) for x in w if x[3] > .3])
    miss = [f for f in range(a.a - a.a % a.step, a.b + 1, a.step) if not name(f)]; print("missing:", len(miss), miss[:12])
    if a.sheet:
        T = []
        for f in range(a.a, a.b + 1, a.every):
            if name(f):
                x = small(f, a.wide); cv2.putText(x, f"{f / 60:.2f} s  {f}", (8, 20), 0, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(x, f"{f / 60:.2f} s  {f}", (8, 20), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); T.append(x)
        while len(T) % a.cols:
            T.append(np.zeros_like(T[0]))
        os.makedirs(os.path.dirname(a.sheet) or ".", exist_ok=True); cv2.imwrite(a.sheet, np.vstack([np.hstack(T[i:i + a.cols]) for i in range(0, len(T), a.cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("sheet", a.sheet)
