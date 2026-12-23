"""Things that appear or vanish from one picture to the next, also when everything moves: follows the movement (optical flow) and looks at what cannot be explained by it. Slower and finer than pops.py.
  nice -n 10 py/bin/python lead/gone.py out/rough2_done 0 6441 2 [show 40] [sheet.jpg]"""
import sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
d, a, b, st = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); show = int(sys.argv[5]) if len(sys.argv) > 5 else 40; W, H = 40, 22
EXT = "png" if __import__("glob").glob(f"{d}/[0-9]*.png") else "jpg"
name = lambda f: f"{d}/{f:04d}.{EXT}"


def read(f):
    p = cv2.imread(name(f), cv2.IMREAD_REDUCED_COLOR_4); return None if p is None else cv2.resize(p, (320, 180), interpolation=cv2.INTER_AREA)


def rest(f):
    """What is left over when the movement from f to f + st is followed, both ways: cells of the smaller of both leftovers would hide a vanishing thing, so the larger one counts."""
    cv2.setNumThreads(1); p, q = read(f), read(f + st)
    if p is None or q is None: return None
    g, h = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY), cv2.cvtColor(q, cv2.COLOR_BGR2GRAY); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); X, Y = np.meshgrid(np.arange(320, dtype=np.float32), np.arange(180, dtype=np.float32)); out = []
    for u, v, gu, gv in ((p, q, g, h), (q, p, h, g)):
        fl = dis.calc(gu, gv, None); mx, my = X + fl[..., 0], Y + fl[..., 1]; w = cv2.remap(v, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        e = np.abs(cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.5) - cv2.GaussianBlur(u.astype(np.float32), (0, 0), 1.5)).max(2); e[(mx < 0) | (my < 0) | (mx > 319) | (my > 179)] = 0; out.append(cv2.resize(e, (W, H), interpolation=cv2.INTER_AREA))
    return np.maximum(*out)


if __name__ == "__main__":
    F = list(range(a, b + 1 - st, st))
    with ProcessPoolExecutor(20) as ex: D = list(ex.map(rest, F, chunksize=16))
    out = []; k = np.ones((3, 3), np.uint8)
    for i, x in enumerate(D):
        if x is None: continue
        n = [cv2.dilate(D[j], k) for j in (i - 3, i - 2, i - 1, i + 1, i + 2, i + 3) if 0 <= j < len(D) and D[j] is not None]
        s = x - 1.35 * np.maximum.reduce(n) - 4; hit = s > 0
        if hit.sum() >= 2: y, c = np.unravel_index(np.argmax(s), s.shape); out.append((float(s[hit].sum()), F[i], int(hit.sum()), float(x[y, c]), c / W, y / H))
    out.sort(reverse=True); print(f"{len(out)} steps with something unexplained")
    for z, f, n, v, x, y in out[:show]: print(f"{f} to {f + st} = {f / 60:.2f} s   score {z:.0f}   {n} cells   leftover {v:.0f} at {x:.2f} from the left, {y:.2f} from the top")
    if len(sys.argv) > 6:
        rows = []
        for z, f, n, v, x, y in out[:14]:
            r = []
            for g in (f - st, f, f + st, f + 2 * st):
                p = cv2.imread(name(g)); p = np.zeros((270, 480, 3), np.uint8) if p is None else cv2.resize(p, (480, 270), interpolation=cv2.INTER_AREA); cv2.circle(p, (int((x + .5 / W) * 480), int((y + .5 / H) * 270)), 26, (255, 255, 255), 1); cv2.putText(p, f"{g} {g / 60:.2f}s", (6, 18), 0, .5, (0, 0, 0), 3); cv2.putText(p, f"{g} {g / 60:.2f}s", (6, 18), 0, .5, (255, 255, 255), 1); r.append(p)
            rows.append(np.hstack(r))
        cv2.imwrite(sys.argv[6], np.vstack(rows), [1, 84])
