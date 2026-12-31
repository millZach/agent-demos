"""joins.py DIR OUTTAG [JOIN ...]    finished film pictures raw/DIR (from 0): for every place where a new part starts: how much changes that movement does not explain (against the neighbours), and sheets cache/OUTTAG_1.jpg ... with the pictures f-2 f-1 | f f+1"""
import sys, cv2, numpy as np; from multiprocessing import Pool
d = "/root/collie/raw/" + sys.argv[1]; tag = sys.argv[2]; J = [int(a) for a in sys.argv[3:]] or [61, 127, 191, 251, 319, 364, 412, 487, 535, 598, 647, 719, 783, 847, 911, 957]
def im(f): return cv2.imread(d + "/%04d.jpg" % f)
def small(f): return cv2.resize(cv2.cvtColor(im(f), cv2.COLOR_BGR2GRAY), (480, 272), interpolation=cv2.INTER_AREA)
def res(f):
    cv2.setNumThreads(1); a, b = small(f - 1), small(f); fl = cv2.calcOpticalFlowFarneback(b, a, None, .5, 4, 21, 3, 7, 1.5, 0); y, x = np.mgrid[0:272, 0:480].astype(np.float32); w = cv2.remap(a, x + fl[..., 0], y + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); e = np.abs(w.astype(np.float32) - b)[8:-8, 8:-8]; return f, float(e.mean()), float(np.percentile(e, 99)), float(b.mean()) - float(a.mean())
if __name__ == "__main__":
    fs = sorted({f + k for f in J for k in range(-6, 7) if 1 <= f + k <= 1079})
    with Pool(8) as p: r = {q[0]: q[1:] for q in p.map(res, fs, chunksize=4)}
    for f in J:
        n = [r[f + k] for k in range(-6, 7) if k and f + k in r]; m = np.median([q[0] for q in n]); m9 = np.median([q[1] for q in n]); q = r[f]; print("join %4d (%.2f s)  change %.2f, neighbours %.2f, ratio %.2f | strongest 1%% %.0f / %.0f | light %+.1f" % (f, f / 24, q[0], m, q[0] / m, q[1], m9, q[2]))
    rows = []
    for f in J:
        row = []
        for k in (-2, -1, 0, 1):
            x = cv2.resize(im(f + k), (640, 363), interpolation=cv2.INTER_AREA); cv2.putText(x, "%d%s" % (f + k, " NEW" if k == 0 else ""), (8, 26), 0, .8, (0, 0, 0), 4); cv2.putText(x, "%d%s" % (f + k, " NEW" if k == 0 else ""), (8, 26), 0, .8, (0, 255, 255), 2); row.append(x)
        rows.append(np.hstack(row))
    for i in range(0, len(rows), 4): cv2.imwrite("/root/collie/cache/%s_%d.jpg" % (tag, i // 4 + 1), cv2.resize(np.vstack(rows[i:i + 4]), None, fx=.76, fy=.76, interpolation=cv2.INTER_AREA), [1, 90])
    print("sheets", (len(rows) + 3) // 4)
