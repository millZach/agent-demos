"""Small things that appear, vanish or jump between two neighbouring pictures (a knee at the edge, a lamp, a leaf): finer than flash.py.
  nice -n 10 py/bin/python lead/pops.py out/rough2_done 0 6441 2 [show 40] [sheet.jpg]
Every picture becomes 48 x 27 cells. A cell counts when its colour changes much more in one step than that cell and its neighbours change in the steps before and after. Prints film frame, second, place, how much."""
import sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
d, a, b, st = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); show = int(sys.argv[5]) if len(sys.argv) > 5 else 40; W, H = 48, 27
EXT = "png" if __import__("glob").glob(f"{d}/[0-9]*.png") else "jpg"
name = lambda f: f"{d}/{f:04d}.{EXT}"


def cells(f):
    p = cv2.imread(name(f), cv2.IMREAD_REDUCED_COLOR_4)
    return None if p is None else cv2.resize(p, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)


if __name__ == "__main__":
    F = list(range(a, b + 1, st)); cv2.setNumThreads(1)
    with ProcessPoolExecutor(16) as ex: C = list(ex.map(cells, F, chunksize=32))
    D = [None if x is None or y is None else np.abs(y - x).max(2) for x, y in zip(C, C[1:])]; out = []; k = np.ones((5, 5), np.uint8)
    for i, x in enumerate(D):
        if x is None: continue
        n = [cv2.dilate(D[j], k) for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(D) and D[j] is not None]
        s = x - 1.6 * np.maximum.reduce(n) - 4; hit = s > 0; z = float(s[hit].sum())
        if hit.sum() >= 2: y, c = np.unravel_index(np.argmax(s), s.shape); out.append((z, F[i], int(hit.sum()), float(x[y, c]), c / W, y / H))
    out.sort(reverse=True); print(f"{len(out)} steps with something sudden")
    for z, f, n, v, x, y in out[:show]: print(f"{f} to {f + st} = {f / 60:.2f} s   score {z:.0f}   {n} cells   change {v:.0f} at {x:.2f} from the left, {y:.2f} from the top")
    if len(sys.argv) > 6:
        rows = []
        for z, f, n, v, x, y in out[:12]:
            r = []
            for g in (f - st, f, f + st, f + 2 * st):
                p = cv2.imread(name(g)); p = np.zeros((270, 480, 3), np.uint8) if p is None else cv2.resize(p, (480, 270), interpolation=cv2.INTER_AREA); cv2.circle(p, (int((x + .5 / W) * 480), int((y + .5 / H) * 270)), 26, (255, 255, 255), 1); cv2.putText(p, f"{g} {g / 60:.2f}s", (6, 18), 0, .5, (0, 0, 0), 3); cv2.putText(p, f"{g} {g / 60:.2f}s", (6, 18), 0, .5, (255, 255, 255), 1); r.append(p)
            rows.append(np.hstack(r))
        cv2.imwrite(sys.argv[6], np.vstack(rows), [1, 86])
