"""fin62.py OUT N0 N1: the finished pictures, 2560x1440, 60 a second (raw/OUT/%04d.jpg by 60ths of a second).
 1 sharpened picture (raw/UP) where things stand or move slowly; what rushes past keeps a real running blur (sharpened picture drawn along its movement, mixed with the approved one)
 2 the small faraway truck stays the approved 3D one, only a little crisper
 3 his snout and paws, drawn at this size and rate (raw/OWN), soft, bright and coloured to fit the picture
 4 last colour step and sensor noise as in the approved film
env: UP, SRC (approved pictures at 60 a second), OWN, N programs, M0 M1 KEEP B B0 B1 (mix), T0 T1 truck width in points where the sharpened one takes over, GR noise"""
import sys, os, json, glob, cv2, numpy as np; from multiprocessing import Pool
E = os.environ.get; R = E("RAW", "/root/collie/raw/"); CA = E("CACHE", "/root/collie/cache/"); W, H = 2560, 1440; Z = 4 / 3; UP, SRC, OWN = E("UP", "up60"), E("SRC", "n61"), E("OWN", "own60"); f32 = np.float32
M0, M1, KEEP, B, B0, B1, T0, T1, GR, US = (float(E(k, d)) for k, d in (("M0", 12), ("M1", 50), ("KEEP", .42), ("B", .32), ("B0", 8), ("B1", 34), ("T0", 230), ("T1", 330), ("GR", 1.12), ("US", .45)))
OG, OW, SHA, SATF, GAMF, CONF = 1.0, np.array([.90, 1.0, 1.07], f32), .28, 1.25, 1.07, 1.03; WH, WS, WE, WN, NR = .27, 1.1 * Z, 2.4 * Z, 4.5 * Z, 300 * Z
def rd(d, k, fl=1): return cv2.imread(R + d + "/%04d.jpg" % k, fl)
def crop(x): c = (x.shape[0] - 1080) // 2; return x[c:c + 1080]
def small(x): return cv2.cvtColor(cv2.resize(x, (640, 360), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
def G(x, z): return cv2.GaussianBlur(x, (0, 0), z)
def sm(v, a, b): t = ((v - a) / (b - a)).clip(0, 1); return t * t * (3 - 2 * t)
def flow(a, b, c):
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f = []
    if c is not None: f.append(d.calc(b, c, None))
    if a is not None: f.append(-d.calc(b, a, None))
    return G(sum(f) / len(f), 3) * 4.0
os.environ["FPS"] = "48"; sys.path.insert(0, "/root/collie/work"); _av = sys.argv; sys.argv = ["x"]; import course10 as C; sys.argv = _av
CP, CR, CL_, DG, FL = np.asarray(C.cam_pos, float), np.asarray(C.cam_rot, float), np.asarray(C.lens, float), np.asarray(C.dog, float), np.asarray(C.fly_d, float); EY = np.asarray(C.eye, float); FL = np.convolve(np.pad(FL, 3, mode="edge"), np.ones(7) / 7, "valid"); GD = 1 - np.clip(FL * 1.5, 0, 1)
def bet(A_, s): i = min(max(int(s), 0), len(A_) - 2); w = min(max(s - i, 0), 1); return A_[i] * (1 - w) + A_[i + 1] * w
def turn(s): R_ = bet(CR, s); u, _, v = np.linalg.svd(R_); return u @ v
def ground(s):
    """movement of the ground under him in points of the final size for one 60th of a second (360x640x2); 0 above the horizon, in the air and on the truck"""
    k = bet(GD, s) * float(np.linalg.norm(bet(CP, s) - bet(EY, s)) < .3) * float(s < 1868); o = np.zeros((360, 640, 2), f32)
    if k <= 0: return o, 0.
    i = int(round(s)); d0, d1 = DG[max(i - 6, 0)], DG[min(i + 6, len(DG) - 1)]; h = d1 - d0; L = np.hypot(h[0], h[1]); 
    if L < .05: return o, 0.
    sl = h[2] / L; e = h[:2] / L; nr = np.array([-e[0] * sl, -e[1] * sl, 1.0]); nr /= np.linalg.norm(nr); p0 = bet(DG, s); R0, c0, f0 = turn(s), bet(CP, s), bet(CL_, s) / 36 * 640; x, y = np.meshgrid(np.arange(640) - 319.5, np.arange(360) - 179.5); d = np.stack([x / f0, -y / f0, -np.ones_like(x)], -1) @ R0.T; dn = d @ nr; t = ((p0 - c0) @ nr) / np.where(dn < -1e-3, dn, -1e-3); ok = (dn < -.004) & (t > 0) & (t < 60); P = c0 + d * t[..., None]; q = []
    for u in (s - .4, s + .4): Q = (P - bet(CP, u)) @ turn(u); f = bet(CL_, u) / 36 * 640; z = np.maximum(-Q[..., 2], .05); q.append(np.stack([Q[..., 0] / z * f, -Q[..., 1] / z * f], -1))
    o = np.where(ok[..., None], np.clip(q[1] - q[0], -90, 90), 0).astype(f32) * 4; return o, k
def isground(s):
    k = int(round(s)); c = cv2.imread(R + "c18s/%04d.png" % (k + 1))
    if c is None: return np.zeros((360, 640), f32)
    h = c.shape[0]; e = int(round((h - c.shape[1] * 9 / 16) / 2)); g = cv2.resize(c[e:h - e, :, 1] if e > 0 else c[..., 1], (640, 360), interpolation=cv2.INTER_AREA).astype(f32) / 255; m = cv2.imread(R + "mr18/%04d.png" % (k + 1))
    if m is not None: h = m.shape[0]; e = int(round((h - m.shape[1] * 9 / 16) / 2)); m = cv2.resize(m[e:h - e] if e > 0 else m, (640, 360), interpolation=cv2.INTER_AREA).max(-1).astype(f32) / 255; g = g * (1 - G(cv2.dilate(m, np.ones((5, 5), np.uint8)), 2).clip(0, 1))
    return G(g, 5).clip(0, 1)
def truck():
    J = {}
    for p in glob.glob(CA + "t30_?.json"): J.update({2 * int(k): v["truck"] for k, v in json.load(open(p)).items()})
    for p in glob.glob(CA + "t31_?.json"): J.update({int(k): v["truck"] for k, v in json.load(open(p)).items()})
    ks = np.array(sorted(J)); b = np.array([J[k] for k in ks]) * np.array([1.5, 1088 / 704, 1.5, 1088 / 704]); m = np.load(CA + "trkcurve.npy"); s = np.stack([np.interp(ks / 2, m[:, 0], m[:, 1]), np.interp(ks / 2, m[:, 0], m[:, 2])], 1); b = b + np.concatenate([s, s], 1); return ks, (b - np.array([0, 4, 0, 4])) * Z
TK, TB = truck()
def soft0(al, c, ws, X):
    a = al[..., 0]; h, w = a.shape; b = G(cv2.resize(a, (480, int(round(h * 480 / w))), interpolation=cv2.INTER_AREA), 1.0); o = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); o = cv2.resize(G(cv2.dilate(o, np.ones((3, 3), np.uint8)), .8), (w, h), interpolation=cv2.INTER_LINEAR)
    s = np.minimum(a, o); k = a - s; f = np.where(a > 1e-3, s / np.maximum(a, 1e-3), 0)[..., None].astype(f32); pm = c * al; e = 1.2 * Z
    ps, pk, s2, k2 = G(pm * f, ws), G(pm * (1 - f), ws + e), G(s, ws), G(k, ws + e); A = (s2 + WH * k2).clip(0, 1); C = (ps + WH * pk + .02 * G(pm, 6 * Z)) / np.maximum(A + .02 * G(a, 6 * Z), 1e-4)[..., None]; we = max(ws, WE); s3 = G(s, we) if we > ws else s2; return (s3 + WH * k2).clip(0, 1)[..., None], C
def soft(al, c):
    A, C = soft0(al, c, WS, 0); h, w = al.shape[:2]; m = al[:, int(w * .42):int(w * .58), 0].mean(1); r = np.nonzero(m > .25)[0]; tip = r[0] if len(r) else h; k = (((np.arange(h, dtype=f32) - tip) / NR).clip(0, 1) ** 1.2)[:, None, None]
    if k.max() <= 0: return A, C
    A2, C2 = soft0(al, c, WN, 0); P = C * A * (1 - k) + C2 * A2 * k; A3 = A * (1 - k) + A2 * k; return A3, P / np.maximum(A3, 1e-3)
def fin(y): y = y.clip(0, 1) ** (1 / 2.2); g = (y @ np.array([.114, .587, .299], f32))[..., None]; y = (g + (y - g) * SATF).clip(0, 1) ** (1 / GAMF); return ((y - .36) * CONF + .36).clip(0, 1)
def noise(x, n):
    r = np.random.Generator(np.random.SFC64(n)); k = np.array([.25, .5, .25], f32); so = lambda z: cv2.sepFilter2D(z, -1, k, k); y = x @ np.array([.0722, .7152, .2126], f32); a = r.standard_normal((H, W), f32); fine = (a * .30 + so(a) * 1.9) * 1.08; amp = GR * (.0075 + .017 * np.exp(-((y - .22) / .24) ** 2)); c = np.stack([cv2.resize(so(so(r.standard_normal((H * 3 // 4, W * 3 // 4), f32))), (W, H), interpolation=cv2.INTER_LINEAR) for _ in range(3)], -1) * 2.35; return x + (amp * fine * .62)[..., None] + (amp * .55)[..., None] * c
ST = [117 * i for i in range(22)] + [2575]
def load_u(n):
    if E("UP"): return rd(UP, n)
    h = [i for i, a in enumerate(ST) if a <= n <= a + 124]; x = [rd("up60_%02d" % i, n) for i in h]
    if any(v is None for v in x): return None
    if len(x) == 1: return x[0].astype(f32)
    w = float(sm(np.float32(n - ST[h[1]]), 1.5, 6.5)); return x[0].astype(f32) * (1 - w) + x[1].astype(f32) * w
def lum(f): x = cv2.imread(R + "v20_h/%04d.jpg" % f); return float(cv2.resize(x, (96, 54), interpolation=cv2.INTER_AREA)[24:].mean() / 255)
def mixed(n):
    S = crop(rd(SRC, n)); L = cv2.resize(S, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(f32) / 255; U = load_u(n)
    if U is None: raise SystemExit("no sharpened picture %d" % n)
    U = U.astype(f32) / 255; a, c = rd(SRC, n - 1) if n > 0 else None, rd(SRC, n + 1); f = flow(None if a is None else small(crop(a)), small(S), None if c is None else small(crop(c))); fg, kg = ground(.8 * n); kg = kg * isground(.8 * n) * sm(np.linalg.norm(fg, axis=-1), 14, 36) if kg > 0 else np.zeros((360, 640), f32); f = f * (1 - kg[..., None]) + fg * kg[..., None]; f = cv2.resize(f.astype(f32), (W, H), interpolation=cv2.INTER_LINEAR); m = np.linalg.norm(f, axis=-1); w = (1 - (1 - KEEP) * sm(m, M0, M1))[..., None]; b = B * sm(m, B0, B1); U, L = U ** 2.2, L ** 2.2
    if B > 0 and b.max() > .02:
        X, Y = np.meshgrid(np.arange(W, dtype=f32), np.arange(H, dtype=f32)); fx, fy = f[..., 0] * b, f[..., 1] * b; o = np.zeros_like(U); tp = 13
        for t in np.linspace(-.5, .5, tp): o += cv2.remap(U, X + fx * f32(t), Y + fy * f32(t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        U = o / tp
    s = .8 * n
    if TK[0] <= s <= TK[-1] and s >= 1598:          # the faraway truck: approved picture, a little crisper
        t = np.array([np.interp(s, TK, TB[:, i]) for i in range(4)]); wd = t[2] - t[0]; k = 1 - sm(wd, T0, T1)
        if k > 0:
            ex, ey, fe = .13 * wd + 6, .13 * (t[3] - t[1]) + 6, .10 * wd + 5; X0, X1, Y0, Y1 = (int(v) for v in (max(0, t[0] - ex - fe), min(W, t[2] + ex + fe), max(0, t[1] - ey - fe), min(H, t[3] + ey + fe)))
            if X1 > X0 + 2 and Y1 > Y0 + 2: yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(f32); d = np.minimum(np.minimum(xx - (t[0] - ex - fe), t[2] + ex + fe - xx), np.minimum(yy - (t[1] - ey - fe), t[3] + ey + fe - yy)); q = (sm(d, 0, fe) * k)[..., None].astype(f32); z = L[Y0:Y1, X0:X1]; z = (z + US * (z - G(z, 1.6))).clip(0, 1); w[Y0:Y1, X0:X1] = w[Y0:Y1, X0:X1] * (1 - q); L[Y0:Y1, X0:X1] = L[Y0:Y1, X0:X1] * (1 - q) + z * q
    return U * w + L * (1 - w)
def one(t):
    n, g = t; cv2.setNumThreads(1); o = R + O_ + "/%04d.jpg" % n
    if os.path.exists(o) and not E("AGAIN"): return 0
    y = mixed(n); p = R + OWN + "/%04d.png" % n; q = cv2.imread(p, -1) if os.path.exists(p) else None; hit = q is not None and q[..., 3].max() > 0
    if hit:
        r0 = max(0, int(np.nonzero(q[..., 3].any(1))[0][0]) - 120); q = q[r0:]; al, c = soft(q[..., 3:].astype(f32) / 255, (q[..., :3].astype(f32) / 255) ** 2.2); c = c * OG * f32(g) * OW; c = np.where(c > .30, .30 + (1 - np.exp(-(c - .30) / .35)) * .35, c); sh = np.zeros((H, W), f32); sh[r0:] = al[..., 0]; sh = G(np.roll(sh, int(16 * Z), 0), 22 * Z); y = y * (1 - SHA * sh[..., None]); y[r0:] = y[r0:] * (1 - al) + c * al
    y = noise(fin(y).astype(f32), n); cv2.imwrite(o + ".tmp.jpg", (y * 255 + .5).clip(0, 255).astype(np.uint8), [1, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); os.replace(o + ".tmp.jpg", o); return 2 if hit else 1
if __name__ == "__main__":
    O_, A, Bn = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(R + O_, exist_ok=True); st = int(E("STEP", 1)); LC = CA + "lum20h.npy"
    with Pool(int(E("N", 14))) as p:
        if not os.path.exists(LC): L = np.array(p.map(lum, range(1080), chunksize=8)); np.save(LC, L)
        L = np.load(LC); k = np.hanning(27)[1:-1]; k /= k.sum(); L = np.convolve(np.pad(L, 12, mode="edge"), k, "valid"); g = ((L / .16) ** .6).clip(.62, 1.6); ns = list(range(A, Bn + 1, st)); r = p.map(one, [(n, float(np.interp(.4 * n, np.arange(1080), g))) for n in ns], chunksize=2)
    print(O_, "made", sum(x > 0 for x in r), "with snout or paws", sum(x == 2 for x in r))
