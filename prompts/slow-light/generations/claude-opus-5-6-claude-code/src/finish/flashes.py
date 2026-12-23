"""Takes short flashes out of the pool in the finished pictures.

Where a star's mirror image comes out from behind a rock it runs through the small ripples of the shore, is drawn out into a white line for one or two pictures
and is a quiet dot after that. At 60 pictures a second this reads as a flicker. This script finds, around the places listed below, what is bright in a picture
but absent before and after it (at the place where the mirrored sky has moved to) and puts the dark water of the same picture there, with its grain.
A star that is there before or after stays.

  python finish/flashes.py out/final1/png out/final1/png_before --sheet out/final1/chk/flashes.jpg

The untouched pictures are kept in the second folder, and a second run starts from them again."""
import argparse, os, shutil
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")                    # many processes at once: one thread each
import cv2, numpy as np

# picture, x, y, and for a longer one how many pictures before and after are looked at
SPOTS = [(1155, 527, 960), (1170, 1920, 1064), (1186, 334, 988), (1187, 332, 969), (1188, 335, 961), (1188, 304, 985), (1189, 522, 1179), (1190, 505, 1183), (1194, 2060, 977),
         (1197, 2034, 1089), (1201, 2103, 977), (1206, 427, 975), (1207, 360, 944), (1208, 110, 920), (1208, 91, 940), (1209, 97, 910), (1213, 2194, 833), (1215, 2168, 953), (1216, 2123, 1121), (1219, 2390, 767),
         (1227, 349, 882), (1229, 2225, 1005), (1230, 2205, 992), (1231, 2205, 978), (1232, 2212, 968), (1232, 418, 902), (1234, 2253, 853), (1235, 389, 851), (1236, 2540, 598), (1253, 371, 925),
         (1292, 2480, 309), (1292, 2460, 330), (1293, 2475, 302), (1296, 2466, 328), (1307, 2425, 434), (1307, 161, 399), (1315, 2533, 358)]
SPOTS += [(1232, 72, 1022, 7), (1233, 63, 1020, 7), (1234, 54, 1017, 7), (1235, 46, 1018, 7), (1236, 41, 1016, 7)]              # a bright star that shows for five pictures in the gap between two rocks
HALF = (30, 27)                                                  # half the width and height of the place around a spot in which a flash must have its brightest point
R = 150                                                          # half the size of the piece that is worked on
W = np.array([.0722, .7152, .2126], "f4")

def lum(im): return im.astype("f4") @ W

def way(p, q, x, y):
    """How the small lights of the water near x, y move from picture p to picture q, from points followed there and back. Only near ones, because the view is wide and the sky does not move alike everywhere."""
    P, Q = (np.clip(v * 3, 0, 255).astype("u1") for v in (p, q)); m = cv2.erode((cv2.GaussianBlur(p, (0, 0), 12) < 70).astype("u1"), np.ones((9, 9), "u1")); o = dict(winSize=(41, 41), maxLevel=3)
    for far in (320, 480, 700, 1000):
        n = np.zeros_like(m); n[max(0, y - far):y + far, max(0, x - far):x + far] = 1; c = cv2.goodFeaturesToTrack(P, 300, .02, 10, mask=m & n)
        if c is None or len(c) < 14: continue
        n, s, _ = cv2.calcOpticalFlowPyrLK(P, Q, c, None, **o); r, t, _ = cv2.calcOpticalFlowPyrLK(Q, P, n, None, **o); g = (s[:, 0] > 0) & (t[:, 0] > 0) & (np.linalg.norm(r - c, axis=2)[:, 0] < 1)
        if g.sum() < 12: continue
        M, i = cv2.estimateAffinePartial2D(c[g], n[g], ransacReprojThreshold=2.5)
        if M is not None and i.sum() >= 9: return M
    return None

def excess(read, f, x, y, n=3):
    """How much brighter each point near x, y is than the brighter of 'before' and 'after'; before and after are the darkest of n pictures each."""
    c = lum(read(f)); h, w = c.shape; x0, y0 = max(0, x - R), max(0, y - R); box = np.s_[y0:min(h, y + R), x0:min(w, x + R)]; side = []; sure = True
    for s in (-1, 1):
        lo = None
        for k in range(1, n + 1):
            q = lum(read(f + s * k)); M = way(c, q, x, y); sure &= M is not None; q = cv2.dilate(q, np.ones((9, 9), "u1"))
            q = cv2.warpAffine(q, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) if M is not None else cv2.dilate(q, np.ones((25, 25), "u1")); lo = q[box] if lo is None else np.minimum(lo, q[box])
        side.append(lo)
    return c[box] - np.maximum(*side), box, sure

def mend(im, F, box, x, y):
    y0, x0 = box[0].start, box[1].start; p = im[box].astype("f4"); l = lum(p); h, w = l.shape; n, L = cv2.connectedComponents((F > 7).astype("u1"), connectivity=8); hit = []; every = np.zeros((h, w), "u1")
    for j in range(1, n):
        m = L == j; v = np.where(m, F, 0); t = np.unravel_index(int(v.argmax()), v.shape)
        if v.max() > 26 and abs(t[1] + x0 - x) <= HALF[0] and abs(t[0] + y0 - y) <= HALF[1]: hit.append(m); every |= cv2.dilate(m.astype("u1"), np.ones((7, 7), "u1"))
    for m in hit:
        g = cv2.dilate(m.astype("u1"), np.ones((7, 7), "u1")); ring = (cv2.dilate(g, np.ones((15, 15), "u1")) > 0) & (every == 0)
        if not ring.any(): continue
        level = float(np.median(l[ring])); ok = ((every == 0) & (np.abs(l - level) < 12)).astype("f4"); s = 4.
        while cv2.GaussianBlur(ok, (0, 0), s)[g > 0].min() < .02 and s < 30: s *= 1.4                                                    # wider, until every point of the gap has water within reach
        fill = cv2.GaussianBlur(p * ok[..., None], (0, 0), s) / np.maximum(cv2.GaussianBlur(ok, (0, 0), s), 1e-4)[..., None]; Y, X = np.where(g > 0); Y0, Y1, X0, X1 = Y.min(), Y.max() + 1, X.min(), X.max() + 1; best = None
        for dy in range(-Y0, h - Y1 + 1, 6):                                                                                              # grain of a quiet place beside it
            for dx in range(-X0, w - X1 + 1, 6):
                q = l[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx]
                if every[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx].any(): continue
                v = float(q.max() - q.min()) + 2 * abs(float(np.median(q)) - level)
                if best is None or v < best[0]: best = (v, dy, dx)
        new = fill.copy()
        if best is not None: _, dy, dx = best; q = p[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx]; new[Y0:Y1, X0:X1] += q - cv2.GaussianBlur(q, (0, 0), 3)
        al = cv2.GaussianBlur(g.astype("f4"), (0, 0), 1.3)[..., None]; p = p * (1 - al) + new * al
    if hit: im[box] = np.clip(np.rint(p), 0, 255).astype(im.dtype)
    return int(sum(m.sum() for m in hit))

def one(job):
    d, keep, f, spots = job; cv2.setNumThreads(2)
    def read(i): p = f"{keep}/{i:04d}.png"; return cv2.imread(p if os.path.exists(p) else f"{d}/{i:04d}.png")
    im = read(f); n = []; E = [excess(read, *t) for t in spots]
    for (_, x, y, *_), (F, box, sure) in zip(spots, E): n.append(f"{mend(im, F, box, x, y)}{'' if sure else '?'}")
    cv2.imwrite(f"{d}/{f:04d}.part.png", im, [cv2.IMWRITE_PNG_COMPRESSION, 3]); return f, n

def row(job):
    d, keep, f, x, y, k = job; X, Y = min(max(0, x - 80), 2400), min(max(0, y - 55), 1330); r = np.hstack([cv2.imread(p)[Y:Y + 110, X:X + 160] for p in [f"{keep}/{f:04d}.png"] + [f"{d}/{i:04d}.png" for i in (f - 1, f, f + 1)]]).copy(); r[:, ::160] = 90; r[:, 159:161] = 255; cv2.putText(r, f"{f} {x},{y} {k}", (4, 13), 0, .42, (120, 255, 255), 1, cv2.LINE_AA); return r

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("png"); ap.add_argument("before"); ap.add_argument("--sheet"); A = ap.parse_args(); os.makedirs(A.before, exist_ok=True); by = {}
    for s in SPOTS: by.setdefault(s[0], []).append(s)
    for f in by:
        if not os.path.exists(f"{A.before}/{f:04d}.png"): shutil.copy2(f"{A.png}/{f:04d}.png", f"{A.before}/{f:04d}.png")
    for n in os.listdir(A.before):                                                                                                        # no longer in the list: back to what it was
        if int(n[:4]) not in by: shutil.copy2(f"{A.before}/{n}", f"{A.png}/{n[:4]}.part.png"); os.replace(f"{A.png}/{n[:4]}.part.png", f"{A.png}/{n}")
    with ProcessPoolExecutor(min(32, os.cpu_count() or 4)) as ex:
        T = list(ex.map(one, [(A.png, A.before, f, s) for f, s in by.items()]))
        for f, _ in T: os.replace(f"{A.png}/{f:04d}.part.png", f"{A.png}/{f:04d}.png")                                                    # a new file each time, so that linked copies stay as they are
        print(len(T), "pictures changed; points taken out:", ", ".join(f"{f}: {'+'.join(n)}" for f, n in T))
        if A.sheet:                                                                                                                       # each spot: as it was | before, now, after
            T = list(ex.map(row, [(A.png, A.before, f, x, y, k) for f, n in T for (_, x, y, *_), k in zip(by[f], n)]))
            while len(T) % 3: T.append(np.zeros_like(T[0]))
            os.makedirs(os.path.dirname(A.sheet) or ".", exist_ok=True); cv2.imwrite(A.sheet, np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [1, 90])
