"""spots30.py A B [X Y]      two pale pebbles in the puddle beside the road look like a pair of eyes: follows one of them from the last picture B (there at X, Y) back to A and writes where it is -> cache/spots.json;  dev.py then fills that small spot with the water right above and below it"""
import json, sys, os, cv2, numpy as np; from concurrent.futures import ThreadPoolExecutor
import OpenEXR
A, B = int(sys.argv[1]), int(sys.argv[2]); x, y = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (1041., 983.); R = "/root/collie/raw/film6f/"; LY = np.array([.2126, .7152, .0722], np.float32); W = 90
def patch(n, cx, cy):
    f = R + "%04d.exr" % n
    if not os.path.exists(f): return None
    with OpenEXR.File(f) as e: c = e.channels(); k = "RGB" if "RGB" in c else ("RGBA" if "RGBA" in c else None); a = c[k].pixels[..., :3] if k else np.stack([c[q].pixels for q in "RGB"], -1)
    x0, y0 = int(cx) - W, int(cy) - W; return (a[max(y0, 0):y0 + 2 * W, max(x0, 0):x0 + 2 * W].astype(np.float32) @ LY), max(x0, 0), max(y0, 0)
out, v, miss = {}, np.zeros(2), 0; pool = ThreadPoolExecutor(8); ahead = {n: pool.submit(patch, n, x, y) for n in range(B, A - 1, -1)} if B - A < 400 else {}
T = None
for n in range(B, A - 1, -1):
    q = patch(n, x + v[0], y + v[1]) if T is None or abs(v).max() > 2 else ahead[n].result()
    if q is None: miss += 1; continue
    p, x0, y0 = q; g = cv2.GaussianBlur(p, (0, 0), 1.2); bg = cv2.GaussianBlur(p, (0, 0), 7); d = g - bg; px, py = x + v[0] - x0, y + v[1] - y0; r = 7; ix, iy = int(round(px)), int(round(py))
    if iy - r < 0 or ix - r < 0 or iy + r + 1 > d.shape[0] or ix + r + 1 > d.shape[1]: print(n, "out of sight"); break
    s = d[iy - r:iy + r + 1, ix - r:ix + r + 1]; m = s.max(); k = np.clip(s - .45 * m, 0, None); k /= k.sum() + 1e-9; Y, X = np.mgrid[-r:r + 1, -r:r + 1]; nx, ny = x0 + ix + (k * X).sum(), y0 + iy + (k * Y).sum(); rel = m / max(float(bg[iy, ix]), 1e-6)
    if rel < .12: print(n, "too faint", round(rel, 2)); break
    v = np.array([nx - x, ny - y]) * .8; x, y = nx, ny; out[n] = [round(float(x), 2), round(float(y), 2), 6.5, 4.5]
print(len(out), "found,", miss, "not there yet; first", min(out), out[min(out)], "last", max(out), out[max(out)]); json.dump(out, open("/root/collie/cache/spots.json", "w"))
