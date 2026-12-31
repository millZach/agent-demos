"""legs62.py OUT N0 N1: repairs on finished pictures raw/f62 -> raw/OUT (only pictures that change are written)
 in the approved film one calf of each rider is a flat, pale patch (touch.py had turned a white leg into skin). At 2560x1440 the sharpener drew a white line around it.
 1 find the patch by colour inside the rider's box (masks mr18)   2 smooth its size over time, so that no picture is left out   3 skin as on the other leg, darker towards both sides, no line"""
import sys, os, functools, cv2, numpy as np; from multiprocessing import Pool
R = "/root/collie/raw/"; f32 = np.float32; W, H = 2560, 1440; K_ = cv2.getStructuringElement
@functools.lru_cache(None)
def man(n):
    """1457 to 1492: both riders touch in the mask, so the man's box comes from his yellow jacket"""
    x = cv2.imread(R + "f62/%04d.jpg" % n)
    if x is None: return None
    z = cv2.cvtColor(cv2.GaussianBlur(x[380:570, 1150:1285], (0, 0), 1.5).astype(f32) / 255, cv2.COLOR_BGR2HSV); m = ((z[..., 0] > 50) & (z[..., 0] < 72) & (z[..., 1] > .42) & (z[..., 2] > .7)).astype(np.uint8); m[:, :8] = 0; nc, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if nc < 2: return None
    j = 1 + int(np.argmax(st[1:, 4])); jx, jy = 1150 + st[j][0], 380 + st[j][1]; return np.array([jx, jy - 27., 90., 156.]) if st[j][4] > 900 else None
def boxes(n):
    s = .8 * n; k = int(np.floor(s + 1e-6)); r = []
    for q in (k, k + 1):
        m = cv2.imread(R + "mr18/%04d.png" % (q + 1))
        if m is None: r.append([]); continue
        m = m[..., 2]; h, w = m.shape; f = W / w; e = (h * f - H) / 2; nc, lb, st, _ = cv2.connectedComponentsWithStats((m > 100).astype(np.uint8), connectivity=8); r.append(sorted([[st[j][0] * f, st[j][1] * f - e, st[j][2] * f, st[j][3] * f] for j in range(1, nc) if st[j][3] * f > 90], key=lambda b: -b[3])[:3])
    o = []
    for a in r[0]:
        c = [b for b in r[1] if abs(b[0] + b[2] / 2 - a[0] - a[2] / 2) < 90 and abs(b[3] - a[3]) < .25 * a[3]]
        o.append((np.array(a) * (1 - (s - k)) + np.array(c[0]) * (s - k)) if c else np.array(a))
    if 1457 <= n <= 1492 and not any(b[3] < 200 and b[2] < 130 for b in o) and man(n) is not None: o = [b for b in o if b[3] > 200] + [man(n)]
    return o
def zone(b):
    x, y, w, h = b; return max(int(x - .05 * h), 0), max(int(y + .54 * h), 0), min(int(x + w + .05 * h), W), min(int(y + .90 * h), H)
def find(n):
    cv2.setNumThreads(1); x = cv2.imread(R + "f62/%04d.jpg" % n); o = []
    if x is None: return n, o
    for b in boxes(n):
        x0, y0, x1, y1 = zone(b); h = b[3]
        if x1 - x0 < 12 or y1 - y0 < 12: continue
        zy = y0; y0 = max(int(b[1] + .34 * h), 0); y1 = min(int(b[1] + .97 * h), H); zy -= y0
        c = cv2.GaussianBlur(x[y0:y1, x0:x1], (0, 0), 1.2); z = cv2.cvtColor(c.astype(f32) / 255, cv2.COLOR_BGR2HSV); p = ((z[..., 0] > 9) & (z[..., 0] < 35) & (z[..., 1] > .28) & (z[..., 1] < .74) & (z[..., 2] > .60)).astype(np.uint8); w = (z[..., 1] < .34) & (z[..., 2] > .72) if 1459 <= n <= 1500 and h < 215 else None          # the man's calf stayed white after the landing
        if w is not None: w[:zy] = False; w[int(zy + .36 * h):] = False; p = np.maximum(p, w.astype(np.uint8)); p[:, :int(.47 * w.shape[1])] = 0          # only the right leg is wrong here
        p = cv2.morphologyEx(p, cv2.MORPH_CLOSE, K_(2, (5, 5))); nc, lb, st, ce = cv2.connectedComponentsWithStats(p, connectivity=8); best = []
        for j in range(1, nc):
            if st[j][4] < .0007 * h * h or st[j][3] < .035 * h or st[j][2] > (.24 if w is not None else .16) * h or (lb[zy:] == j).sum() < .35 * st[j][4]: continue
            best.append(j)
        for i, j in enumerate(sorted(best, key=lambda j: -st[j][4])[:2]):
            if i and (st[j][4] < .003 * h * h or n < 1515): continue          # the other leg is real skin until the landing is over
            X, Y, Wd, Hd, A = st[j]; o.append(dict(h=h, x=x0 + X, y=y0 + Y, w=Wd, t=Hd, a=int(A), cx=x0 + ce[j][0], cy=y0 + ce[j][1], bx=b[0] + b[2] / 2, by=b[1], m=np.packbits(lb[Y:Y + Hd, X:X + Wd] == j), sh=(Hd, Wd)))
    return n, o
RW = np.array([[32, 42, 73], [43, 55, 92], [51, 68, 107], [57, 79, 128], [72, 98, 158], [84, 113, 176]], f32); RM = np.array([[47, 60, 80], [58, 76, 107], [68, 90, 132], [77, 101, 154], [87, 114, 178], [92, 120, 186]], f32)          # the natural leg from its dark inner side to the lit outer side: woman, man
def line(a, vx, vy):
    L = float(np.hypot(vx, vy))
    if L < 2.5: return a
    m = int(np.ceil(L)) | 1; k = np.zeros((m + 2, m + 2), f32); c = (m + 1) / 2
    for s in np.linspace(-.5, .5, 4 * m): X, Y = c + s * vx, c + s * vy; i, j = int(X), int(Y); fx, fy = X - i, Y - j; k[j, i] += (1 - fx) * (1 - fy); k[j, min(i + 1, m + 1)] += fx * (1 - fy); k[min(j + 1, m + 1), i] += (1 - fx) * fy; k[min(j + 1, m + 1), min(i + 1, m + 1)] += fx * fy
    return cv2.filter2D(a, -1, k / k.sum(), borderType=cv2.BORDER_REPLICATE)
def paint(x, d, n=0, big=True):
    """x picture (float 0..255), d one patch"""
    h = d["h"]; r1 = max(3, int(round(.019 * h))); r2 = max(6, int(round((.095 if n < 1364 and big else .055) * h))); pad = r2 + 14 + int(max(abs(d.get("v", (0, 0))[0]), abs(d.get("v", (0, 0))[1])) / 2); Hd, Wd = d["sh"]; x0, y0 = d["x"] - pad, d["y"] - pad; x1, y1 = d["x"] + Wd + pad, d["y"] + Hd + pad; P = np.zeros((y1 - y0, x1 - x0), np.uint8); P[pad:pad + Hd, pad:pad + Wd] = np.unpackbits(d["m"])[: Hd * Wd].reshape(Hd, Wd)
    a, b, c, e = max(0, -x0), max(0, -y0), max(0, x1 - W), max(0, y1 - H); P = P[b:P.shape[0] - e, a:P.shape[1] - c]; x0, y0, x1, y1 = x0 + a, y0 + b, x1 - c, y1 - e; q = x[y0:y1, x0:x1]; s = cv2.GaussianBlur(q, (0, 0), 1.0); z = cv2.cvtColor(s / 255, cv2.COLOR_BGR2HSV); hue, S_, V = z[..., 0], z[..., 1], z[..., 2]; el = lambda r: K_(2, (2 * r + 1, 2 * r + 1)); hh, ww = P.shape
    if P.sum() < 20: return x
    near, far = cv2.dilate(P, el(r1)) > 0, cv2.dilate(P, el(r2)) > 0; pale = (V > .34) & (S_ < .42) | (V > .48) & (hue > 5) & (hue < 40) & (S_ < .80); ring = near & ~(P > 0) & pale; glow = (n < 1364) & far & ~near & (V > (.27 if n < 1364 else .33)) & (S_ < .30) & (np.arange(ww)[None] < np.nonzero(P.any(0))[0].mean()) & (hue > 90) & (hue < 270)
    gx, gy = cv2.Sobel(cv2.GaussianBlur(V, (0, 0), 1), cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(cv2.GaussianBlur(V, (0, 0), 1), cv2.CV_32F, 0, 1, scale=.125); g = np.hypot(gx, gy)[near]; w_ = float(np.clip(.45 / max(np.percentile(g, 97), .02), 2, 16)); sa = float(np.clip(w_ / 3.4, 1.15, 4.5))          # how soft the edges are here
    A = cv2.morphologyEx(((P > 0) | ring).astype(np.uint8), cv2.MORPH_CLOSE, el(2)); D = cv2.dilate(A, el(2 + int(round(w_ * .35)))); m = cv2.inpaint(q.clip(0, 255).astype(np.uint8), D * 255, 4, cv2.INPAINT_TELEA).astype(f32); m = cv2.GaussianBlur(m, (0, 0), 1.2) * D[..., None] + q * (1 - D[..., None]); dm = cv2.GaussianBlur(D.astype(f32), (0, 0), 1.0)[..., None]; base = q * (1 - dm) + m * dm
    B = cv2.dilate(P, el(max(1, int(round(r1 * .33))))); B = (cv2.GaussianBlur(B.astype(f32), (0, 0), 1.6) > .5).astype(np.uint8); ys = np.nonzero(B.any(1))[0]
    if len(ys) < 5: return x
    xl = np.array([np.nonzero(B[y])[0][0] for y in ys], float); xr = np.array([np.nonzero(B[y])[0][-1] for y in ys], float); k = np.ones(9) / 9; sm = lambda v: np.convolve(np.pad(v, 4, mode="edge"), k, "valid"); xl, xr = sm(xl), sm(xr); Y = np.arange(hh); c_, hw = np.interp(Y, ys, (xl + xr) / 2), np.interp(Y, ys, (xr - xl) / 2 + .7); u = ((np.arange(ww, dtype=f32)[None] - c_[:, None]) / np.maximum(hw[:, None], 2)).clip(-1.2, 1.2); u = -u if d["cx"] < d["bx"] - .02 * h else u; v = ((Y - ys[0]) / max(ys[-1] - ys[0], 1)).clip(0, 1)[:, None]
    t = np.where(u < .42, .10 + .82 * np.clip((u + 1.05) / 1.47, 0, 1) ** 1.25, .92 - .55 * np.clip((u - .42) / .65, 0, 1) ** 1.6); t = t * np.interp(v, [0, .12, .42, .8, 1], [.62, .88, 1.0, .86, .70]); R_ = RW if big else RM; ti = (t * 5).clip(0, 4.999); i = ti.astype(int); fr = (ti - i)[..., None]; new = (R_[i] * (1 - fr) + R_[i + 1] * fr).astype(f32)
    if n >= 1460 and big: new = new * np.array([.98, 1.07, .97], f32)
    vx, vy = d.get("v", (0, 0)); al = line(cv2.GaussianBlur(B.astype(f32), (0, 0), sa), vx, vy)[..., None]; ok = ~far; hp = q - s; sd = float(np.std(hp[ok])) if ok.sum() > 200 else 3.; rg = np.random.Generator(np.random.SFC64(n * 7 + int(h))); no = cv2.GaussianBlur(rg.standard_normal((hh, ww), f32), (0, 0), .7); no = no / max(float(no.std()), 1e-3) * min(sd, 5.) * 1.2
    if glow.any(): G = cv2.GaussianBlur(cv2.dilate(glow.astype(np.uint8), el(1)).astype(f32), (0, 0), 2.5)[..., None] * .85; l = (base @ np.array([.114, .587, .299], f32))[..., None]; base = base * (1 - G) + l * np.array([.62, .84, 1.28], f32) * .86 * G
    o = base * (1 - al) + new * al + no[..., None] * np.maximum(al, dm * .8); x[y0:y1, x0:x1] = o; return x
def do(a):
    n, ds, out = a; cv2.setNumThreads(1); x = cv2.imread(R + "f62/%04d.jpg" % n).astype(f32)
    for d in ds: x = paint(x, d, n, d["big"])
    cv2.imwrite(R + out + "/%04d.jpg" % n, (x + .5).clip(0, 255).astype(np.uint8), [1, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); return n
def tracks(F):
    """patches of one leg over time; gaps of up to 6 pictures and outliers in size are filled from the neighbour, moved with the rider"""
    T = []
    for n, o in F:
        for d in o:
            if n < 1459 and n > 1440: continue          # behind the bandana
            t = next((t for t in T if n - t[-1][0] <= 7 and abs(t[-1][1]["h"] - d["h"]) < .22 * d["h"] and abs((d["cx"] - d["bx"]) - (t[-1][1]["cx"] - t[-1][1]["bx"])) < .13 * d["h"] and abs((d["cy"] - d["by"]) - (t[-1][1]["cy"] - t[-1][1]["by"])) < .13 * d["h"]), None)
            if t is None: t = []; T.append(t)
            t.append((n, d))
    return [t for t in T if len(t) >= 6]
if __name__ == "__main__":
    out, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(R + out, exist_ok=True); BX = {}
    with Pool(int(os.environ.get("N", 10))) as P:
        F = P.map(find, range(A, B + 1), 4); T = tracks(F); J = {}
        for t in T:
            ns = np.array([n for n, _ in t]); ar = np.array([d["a"] / d["h"] ** 2 for _, d in t]); md = np.array([np.median(ar[abs(ns - n) <= 6]) for n in ns]); good = {n: d for (n, d), a, m in zip(t, ar, md) if .72 * m < a < 1.4 * m}; miss = 0
            for n in range(ns[0], ns[-1] + 1):
                d = good.get(n)
                if d is None and good:
                    k = min(good, key=lambda q: abs(q - n)); g = good[k]; bb = boxes(n); bb = [b for b in bb if abs(b[3] - g["h"]) < .2 * g["h"]]; miss += 1
                    if not bb: continue
                    b = min(bb, key=lambda b: abs(b[0] + b[2] / 2 - g["bx"])); d = dict(g); d["x"] = int(round(g["x"] + b[0] + b[2] / 2 - g["bx"])); d["y"] = int(round(g["y"] + b[1] - g["by"]))
                d = dict(d); d["big"] = t[0][1]["h"] > 250 if ns[0] < 1440 else (abs(ns[0] - 1463) < 40 and t[0][1]["h"] > 250) or t[0][1]["h"] > 190; bb = [min(boxes(q) or [[0, 0, 0, 0]], key=lambda b: abs(b[0] + b[2] / 2 - d["bx"]) + abs(b[3] - d["h"])) for q in (n - 1, n + 1)]; v = np.array([(bb[1][0] + bb[1][2] / 2 - bb[0][0] - bb[0][2] / 2) / 2, (bb[1][1] - bb[0][1]) / 2]); d["v"] = tuple(np.clip(v * .8, -34, 34)) if abs(bb[0][3] - bb[1][3]) < .12 * d["h"] and np.abs(v).max() < 80 else (0, 0); J.setdefault(n, []).append(d)
            if miss > .34 * (ns[-1] - ns[0] + 1): print("left alone:", end=" "); [J[n].pop() for n in range(ns[0], ns[-1] + 1) if J.get(n)]
            print("leg from %d to %d, rider %d to %d high, patch %d to %d points, %d pictures filled in" % (ns[0], ns[-1], t[0][1]["h"], t[-1][1]["h"], min(d["a"] for _, d in t), max(d["a"] for _, d in t), miss), flush=True)
        J = {n: ds for n, ds in J.items() if ds}; print(len(P.map(do, [(n, ds, out) for n, ds in sorted(J.items())], 4)), "pictures written")
