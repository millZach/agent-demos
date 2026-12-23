"""Light or shadow that goes on or off with a thing in ONE step (a lamp, a hidden object, a layer), also when it is soft. On the farm:
  nice -n 10 py/bin/python lead/switch.py out/final_done 0 6441 [jobs 20] [OUT.jpg]
From each picture to the next: the movement is taken out (optical flow), what is left is blurred (only soft light stays), and the step is compared with the 7 steps before and after. (After an idea of the film Between Beats.)
wide = mean of what is left over the whole picture, top = its strongest soft spot (99.5 %), area = percent of the picture above 1.5 of 255. Prints steps that stand out; with OUT.jpg a sheet: before, after, what is left x 12."""
import sys, os, cv2, numpy as np
from multiprocessing import Pool
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); J = int(sys.argv[4]) if len(sys.argv) > 4 else 20; OUT = sys.argv[5] if len(sys.argv) > 5 else ""
W, H = 960, 540; FLOOR = np.array([.05, .5, .6])
def read(f):
    g = cv2.imread(f"{d}/{f:04d}.png")
    return None if g is None else cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA)
def left(p, q):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(q.mean(-1).astype(np.uint8), p.mean(-1).astype(np.uint8), None)
    r = q.astype(np.float32) - cv2.remap(p.astype(np.float32), xx + v[..., 0], yy + v[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    out = (xx + v[..., 0] < 0) | (xx + v[..., 0] > W - 1) | (yy + v[..., 1] < 0) | (yy + v[..., 1] > H - 1); r[out] = 0          # what comes in from outside is no light
    return cv2.GaussianBlur(np.clip(r, -40, 40), (0, 0), 10)
def chunk(fr):
    cv2.setNumThreads(1); p = read(fr[0]); R = []
    for f in fr:
        q = read(f + 1)
        if p is None or q is None: R.append((f, np.nan, np.nan, np.nan))
        else: m = np.abs(left(p, q)).max(-1)[12:-12, 12:-12]; R.append((f, float(m.mean()), float(np.percentile(m, 99.5)), 100 * float((m > 1.5).mean())))
        p = q
    return R
def sheet(f):
    p, q = read(f), read(f + 1); l = left(p, q); c = lambda x, t: cv2.putText(np.clip(cv2.resize(x, (640, 360)), 0, 255).astype(np.uint8).copy(), t, (8, 22), 0, .6, (255, 255, 255), 2)
    return np.hstack([c(p, str(f)), c(q, str(f + 1)), c(128 + 12 * l, f"left x12, most {np.abs(l).max():.1f}")])
if __name__ == "__main__":
    F = list(range(a, b)); 
    with Pool(J) as P: V = np.array(sum(P.map(chunk, [F[k:k + 12] for k in range(0, len(F), 12)], chunksize=1), []))
    f, v = V[:, 0].astype(int), V[:, 1:]; hit = []
    for i in range(len(f)):
        near = v[max(0, i - 7):i + 8]; near = np.delete(near, min(i, 7), 0); near = near[~np.isnan(near[:, 0])]
        if len(near) < 6 or np.isnan(v[i, 0]): continue
        m = np.median(near, 0); z = (v[i] - m) / (1.48 * np.median(np.abs(near - m), 0) + FLOOR + .12 * m)
        if z.max() > 5: hit.append((z.max(), f[i], v[i], m))
    hit.sort(key=lambda x: -x[0]); print(int((~np.isnan(v[:, 0])).sum()), "steps looked at,", len(hit), "stand out")
    for z, k, x, m in hit[:60]: print(f"{k} to {k + 1} = {k / 60:.2f} s   score {z:.0f}   wide {x[0]:.2f} (usual {m[0]:.2f})   top {x[1]:.1f} ({m[1]:.1f})   area {x[2]:.1f} % ({m[2]:.1f})")
    if OUT and hit:
        with Pool(min(12, len(hit))) as P: cv2.imwrite(OUT, np.vstack(P.map(sheet, [k for _, k, _, _ in hit[:12]])), [1, 90])
