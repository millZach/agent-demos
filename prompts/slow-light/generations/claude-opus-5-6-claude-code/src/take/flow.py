"""How fast does everything in the picture itself move, and where does that change suddenly? The old film against the new one, every second picture of both, measured in the finished pictures (so animals, plants, shadows and passing rock count too, not only our own turning).
  python take/flow.py out/prev2/png out/mv1/png look/take/flow.jpg [--sheet look/take/flow_sheet.jpg]
Speed: how far the middle point of the picture's points goes, in per cent of the width per second; fast part: the 95th of 100 points. Jolt: how much the movement of the points differs from one pair of pictures to the next (middle of all points), the same unit; a smooth film has low, slow waves, a jerk is a spike.
Cover: how much of the picture changes its movement by more than 60 per cent of the width per second at once."""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(1); W, H = 480, 270
def pic(d, n): return cv2.resize(cv2.imread(str(pathlib.Path(d) / f"{n:04d}.png"), 0), (W, H), interpolation=cv2.INTER_AREA)
def flow(a, b): f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); a, b = (cv2.createCLAHE(4, (8, 8)).apply(q) for q in (a, b)); return f.calc(a, b, None)
def one(a):
    d, n = a; P = [pic(d, n + k) for k in (0, 2, 4)]; F, G = flow(P[0], P[1]), flow(P[1], P[2]); y, x = np.mgrid[0:H, 0:W].astype("f4"); G0 = cv2.remap(G, x + F[..., 0], y + F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)          # the next movement of the same point
    k = 100 / W * 15; v = np.hypot(*np.moveaxis(F, 2, 0)) * k; j = np.hypot(*np.moveaxis(G0 - F, 2, 0)) * k; j = cv2.GaussianBlur(j, (0, 0), 4); c = j > 60; w = np.unravel_index(j.argmax(), j.shape); return n, float(np.median(v)), float(np.percentile(v, 95)), float(np.median(j)), float(c.mean() * 100), (int(w[1]), int(w[0]))
def read(d):
    have = {int(f.stem) for f in pathlib.Path(d).glob("[0-9]*.png") if f.stem.isdigit()}; J = [(d, n) for n in range(1, 748, 2) if {n, n + 2, n + 4} <= have]
    with ProcessPoolExecutor(30) as ex: return sorted(ex.map(one, J, chunksize=4))
if __name__ == "__main__":
    A = [q for q in sys.argv[1:] if not q.startswith("--")]; X = [(d, read(d)) for d in A[:2]]; im = np.full((1230, 2400, 3), 255, "u1"); px = lambda t: int(90 + t * 2280 / 25); cols = ((60, 60, 230), (190, 110, 0))
    for k, (name, top) in enumerate((("speed of the middle point, % of the width per second", 200), ("speed of the fast part (95 of 100 points are slower)", 500), ("jolt: change of the movement within a fifteenth of a second", 60), ("how much of the picture is jolted by more than 60, in %", 40))):
        y0, h = 40 + k * 298, 235; cv2.putText(im, name, (90, y0 - 8), 0, .8, (0, 0, 0), 2, cv2.LINE_AA)
        for g in range(0, 5): y = y0 + h - h * g // 4; cv2.line(im, (90, y), (2370, y), (225, 225, 225), 1); cv2.putText(im, f"{top * g // 4}", (20, y + 8), 0, .7, (0, 0, 0), 1, cv2.LINE_AA)
        for s in range(26): cv2.line(im, (px(s), y0), (px(s), y0 + h), (215, 215, 215) if s % 5 else (150, 150, 150), 1); cv2.putText(im, str(s), (px(s) - 8, y0 + h + 22), 0, .6, (90, 90, 90), 1, cv2.LINE_AA)
        for (d, r), c in zip(X, cols):
            P, last = [], None
            for q in r:
                if last is not None and q[0] - last > 2: cv2.polylines(im, [np.array(P, "i4")], False, c, 3, cv2.LINE_AA); P = []
                P.append((px((q[0] + (1 if k < 2 else 2)) / 30), int(y0 + h - min(q[k + 1], top * 1.03) / top * h))); last = q[0]
            if P: cv2.polylines(im, [np.array(P, "i4")], False, c, 3, cv2.LINE_AA)
    cv2.putText(im, "red: the preview (old)   blue: the new way", (1600, 28), 0, .9, (0, 0, 0), 2, cv2.LINE_AA); cv2.imwrite(A[2], im, [1, 90]); worst = []
    for d, r in X:
        v, f, j, c = (np.array([q[k] for q in r]) for k in (1, 2, 3, 4)); t = np.array([(q[0] + 1) / 30 for q in r]); print(f"{d}: {len(r)} moments; speed: middle {np.median(v):.0f}, fastest {v.max():.0f} at {t[v.argmax()]:.2f} s; jolt: middle {np.median(j):.1f}, 99 % under {np.percentile(j, 99):.0f}, largest {j.max():.0f} at {t[j.argmax()]:.2f} s; moments with more than 5 % of the picture jolted: {(c > 5).sum()}")
        left = c.copy(); k = 0
        while left.max() > 3 and k < 14:
            i = int(left.argmax()); m = abs(t - t[i]) < .45; print(f"   {t[i]:5.2f} s: {c[i]:4.0f} % of the picture jolted, middle jolt {j[i]:.0f}, speed {v[i]:.0f}, fast part {f[i]:.0f}, worst place ({r[i][5][0] * 4}, {r[i][5][1] * 4}) of 1920; {int((c[m] > 3).sum())} moments in a row"); left[m] = 0; k += 1; worst.append((d, r[i][0]))
