"""m48.py OUT K0 K1 : the missing odd steps (48 a second) of the approved film, made exactly like its even ones: half2.py (rest of the running blur), soft join at film picture 643, glare2.py (bright wet ground a little darker).
raw/OUT/%04d.jpg by step.   Without the truck; that comes with trk48."""
import sys, os, cv2, numpy as np; from multiprocessing import Pool
R = "/root/collie/raw/"; O, K0, K1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(R + O, exist_ok=True); LUM = np.array([.114, .587, .299], np.float32); S_, M_ = .09, 15
B = [0, 61, 127, 191, 251, 319, 364, 412, 487, 535, 598, 647, 719, 783, 847, 911, 957]; P = "xa1L xa2L xa3L xc4L xc5L xc6L xc7L xu1L xu2L xu3L xv8L xa9L xh10L xd11L xd12L xf13L".split()
CN, CF, KN, VN, S, SIG, CO = .46, .9, .55, .40, .65, 46., .25
def part(k): return P[int(np.searchsorted(np.array(B) * 2, k, side="right")) - 1]
def half(n, k):
    rd = lambda q: cv2.imread(R + n + "/%04d.jpg" % q) if os.path.exists(R + n + "/%04d.jpg" % q) else None; x = rd(k); h, w = x.shape[:2]; sm = lambda z: cv2.cvtColor(cv2.resize(z, (w // 3, h // 3), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); g = sm(x); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F = []
    for s, q in ((1, k + 1), (-1, k - 1)):
        y = rd(q)
        if y is not None: F.append(s * dis.calc(g, sm(y), None))
    fl = sum(F) / len(F); fl = cv2.GaussianBlur(fl, (0, 0), 3); fl = cv2.resize(fl, (w, h), interpolation=cv2.INTER_LINEAR) * 3; L = np.linalg.norm(fl, axis=-1, keepdims=True); fl = fl * np.minimum(1, 70 / np.maximum(L, 1e-3)); X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); lin = (x.astype(np.float32) / 255) ** 2.2; acc = np.zeros_like(lin)
    for t in np.linspace(-S_, S_, M_): acc += cv2.remap(lin, X - fl[..., 0] * float(t), Y - fl[..., 1] * float(t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / M_          # linear light
def top(k):
    c = cv2.imread(R + "c18s/%04d.png" % (k + 1))
    if c is None: return np.nan
    g = cv2.resize(c[..., 1], (240, 136), interpolation=cv2.INTER_AREA); n = np.nonzero((g > 110).sum(1) >= 5)[0]; return n[0] / 136 if len(n) else np.nan
def glare(x, k, y0):
    c = cv2.imread(R + "c18s/%04d.png" % (k + 1))
    if c is None or not np.isfinite(y0): return x
    h, w = x.shape[:2]; s = (w // 4, h // 4); g = cv2.resize(c[..., 1], s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; m = cv2.imread(R + "mr18/%04d.png" % (k + 1))
    if m is not None: q = cv2.resize(m, s, interpolation=cv2.INTER_AREA).max(-1).astype(np.float32) / 255; g = g * (1 - cv2.GaussianBlur(cv2.dilate(q, np.ones((5, 5), np.uint8)), (0, 0), 1.5).clip(0, 1))
    a = x.astype(np.float32) / 255; L = (a @ LUM); l4 = cv2.resize(L, s, interpolation=cv2.INTER_AREA); z = SIG / 4; b = cv2.GaussianBlur(l4 * g, (0, 0), z) / (cv2.GaussianBlur(g, (0, 0), z) + 1e-3)
    v = ((np.arange(s[1], dtype=np.float32) / s[1] - y0) / max(.05, VN * (1 - y0))).clip(0, 1); cap = (CF + (CN - CF) * v ** .7)[:, None]; kk = cap * KN; Z = np.where(b > kk, kk + (cap - kk) * (1 - np.exp(-(b - kk) / (cap - kk))), b); G = Z / np.maximum(b, 1e-3)
    ms = cv2.GaussianBlur(g, (0, 0), 3) * S; G = 1 + (G - 1) * ms; up = lambda q_: cv2.resize(q_, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]; G, Bl = up(G), up(np.maximum(Z, 1e-3)); y = a * G; l = (y @ LUM)[..., None]; e = CO * (1 - G) / .4
    y = y * ((np.maximum(l, 1e-3) / np.maximum(Bl, .05)).clip(.3, 1.0) ** e); y = y * (1 + (np.array([.945, 1.0, .985], np.float32) - 1) * ((1 - G) / .35).clip(0, 1)); return (y * 255 + .5).clip(0, 255).astype(np.uint8)
def one(t):
    k, y0 = t; cv2.setNumThreads(1); f = k / 2; w = (f - 642) / 5
    if 0 < w < 1: w = w * w * (3 - 2 * w); lin = (1 - w) * half("xv8L", k) + w * half("xa9L", k)
    else: lin = half(part(k), k)
    x = np.clip(lin ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8); cv2.imwrite(R + O + "/%04d.jpg" % k, glare(x, k, y0) if f <= 940 else x, [1, 97]); return k
if __name__ == "__main__":
    st = int(os.environ.get("STEP", 2)); ks = [k for k in range(K0, K1 + 1, st)]; j = np.arange(-4, 5); hn = np.hanning(11)[1:-1]; hn /= hn.sum()
    with Pool(int(os.environ.get("N", 18))) as p:
        A = sorted({min(max(k + 2 * d, k % 2), 1913 + k % 2) for k in ks for d in range(-6, 7)}); T = dict(zip(A, p.map(top, A, chunksize=8))); par = {}
        for q in (0, 1):
            a_ = [k for k in A if k % 2 == q]
            if a_: v = np.array([T[k] for k in a_], float); ok = np.isfinite(v); v2 = np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok]) if ok.any() else v; par[q] = (dict(zip(a_, v2)), dict(zip(a_, ok)), a_)
        def sm(k): d, ok, a_ = par[k % 2]; return float(sum(h * d[min(max(k + 2 * int(i), a_[0]), a_[-1])] for h, i in zip(hn, j))) if ok[k] else np.nan
        r = p.map(one, [(k, sm(k)) for k in ks], chunksize=4)
    print(O, len(r), "pictures")
