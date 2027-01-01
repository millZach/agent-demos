"""dev.py IN OUT [FILES...]      develops the scene's linear pictures (raw/IN/*.exr) like a small action camera would: metering, white balance, soft shoulder, a little edge fall-off -> raw/OUT/*.jpg
env: ADAPT = how far the exposure follows the meter (1 = fully; .8 = dark places stay a little darker, bright ones brighter; REF = exposure it leans to; both only together with SM), MID = brightness of the metered mean (.17), WP = brightness that becomes white (7), CON = contrast (1.10), SATU = colour (1.12), VIG = edge fall-off (.10), HAZE = share of milky light taken out (0), FIX = one fixed exposure for all, BL = light that spills over in the lens (0), SHP = crispness as cameras add it (0), GRAIN = noise of the sensor in steps of 255 (0)
MET_OUT=file: only meter the pictures and write the values down; MET_IN=file,file: the exposure of the whole film comes from such lists, so that two machines can each develop their own share with the very same exposure"""
import os, sys, json; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, numpy as np
from multiprocessing import Pool
E = os.environ.get; R = "/root/collie/raw/"; I, O = sys.argv[1], sys.argv[2]; os.makedirs(R + O, exist_ok=True); MID, WP, CON, SATU, VIG = float(E("MID", .17)), float(E("WP", 7)), float(E("CON", 1.10)), float(E("SATU", 1.12)), float(E("VIG", .10)); LY = np.array([.0722, .7152, .2126], np.float32); WB = np.array([float(v) for v in E("WB", "1,1,1").split(",")], np.float32)
import OpenEXR
def rd(f):
    with OpenEXR.File(R + I + "/" + f) as e: c = e.channels(); k = "RGB" if "RGB" in c else ("RGBA" if "RGBA" in c else None); x = c[k].pixels[..., :3] if k else np.stack([c[q].pixels for q in "RGB"], -1)
    return fill(x[..., ::-1].astype(np.float32).clip(0, 60), f)
SPOTS = json.load(open("/root/collie/cache/spots.json")) if os.path.exists("/root/collie/cache/spots.json") else {}
def fill(x, f):
    """one of two pale pebbles in the puddle beside the road (together they looked like a pair of eyes) is filled with the water right above and below it; places from spots30.py"""
    if f[:-4] not in SPOTS and str(int(f[:-4]) if f[:-4].isdigit() else "") not in SPOTS: return x
    cx, cy, rx, ry = SPOTS[str(int(f[:-4]))]; x = x.copy(); k = x.shape[1] / 2560; cx, cy, rx, ry = cx * k, cy * k, rx * k, ry * k; t, b = int(cy - ry - 2), int(cy + ry + 3); l, r = int(cx - rx - 6), int(cx + rx + 7); dn = x[b:b + 4, l:r].mean(0); up = .5 * x[t - 2:t, l:r].mean(0) + .5 * dn; u = np.linspace(0, 1, b - t, dtype=np.float32)[:, None, None]
    Y, X = np.mgrid[t:b, l:r].astype(np.float32); m = np.clip(2.2 - 1.6 * np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2), 0, 1)[..., None]; x[t:b, l:r] = x[t:b, l:r] * (1 - m) + (up[None] * (1 - u) + dn[None] * u) * m; return x
def meter(x):          # centre-weighted, bright sky counts little, as in every camera
    s = cv2.resize(x, (96, 54), interpolation=cv2.INTER_AREA) @ LY; h, w = s.shape; Y, X = np.mgrid[0:h, 0:w]; W = np.exp(-(((X - w / 2) / (w * .42)) ** 2 + ((Y - h * .55) / (h * .42)) ** 2)); l = np.log(np.clip(s, 1e-4, None)); m = np.average(l, weights=W); l = np.minimum(l, m + 1.6); return float(np.average(l, weights=W))
def met(f): return meter(rd(f))
BL = float(E("BL", 0))
def bloom(x, b):
    """a little light spills over the edges of bright things in every small lens; b = share of the light that does"""
    h, w = x.shape[:2]; o = 0
    for s_, w_ in ((3, .45), (12, .30), (48, .25)): k = max(1, int(s_ // 3)); q = cv2.resize(x, (w // k, h // k), interpolation=cv2.INTER_AREA) if k > 1 else x; q = cv2.GaussianBlur(q, (0, 0), s_ * w / 2560 / k + .3); o = o + w_ * (cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR) if k > 1 else q)
    return x * (1 - b) + o * b
def dev(x, ex):
    h, w = x.shape[:2]; x = (bloom(x, BL) if BL > 0 else x) * WB * ex; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((X - w / 2) / (w / 2)) ** 2 + ((Y - h / 2) / (h / 2)) ** 2; x = x * (1 - VIG * r2 / 2)[..., None]
    y = (x @ LY)[..., None]; f = lambda v: v * (1 + v / WP ** 2) / (1 + v); a = f(x); b = x * (f(y) / np.maximum(y, 1e-5)); z = (.55 * a + .45 * b).clip(0, 1)          # colour fades towards white, as film and sensors do
    z = np.where(z <= .0031308, z * 12.92, 1.055 * np.maximum(z, 1e-6) ** (1 / 2.4) - .055); p = .42; z = np.where(z < p, p * (z / p) ** CON, 1 - (1 - p) * ((1 - z).clip(0, 1) / (1 - p)) ** CON); l = (z @ LY)[..., None]; return (l + (z - l) * SATU).clip(0, 1)
SHP, GRAIN = float(E("SHP", 0)), float(E("GRAIN", 0))
def camera_(z, n):
    """what every small camera does to its picture: a little crisper on edges (limited, so no pale seams) and fine noise, more of it in the dark, a new pattern in every picture"""
    if SHP: l = (z @ LY); d = l - cv2.GaussianBlur(l, (0, 0), 1.15 * z.shape[1] / 2560); z = z + (np.clip(d * SHP, -.045, .045))[..., None]
    if GRAIN:
        r = np.random.default_rng(1000 + n); h, w = z.shape[:2]; g = cv2.GaussianBlur(r.standard_normal((h, w), np.float32), (0, 0), .55); g /= g.std(); q = cv2.resize(r.standard_normal((h // 2, w // 2, 3), np.float32), (w, h), interpolation=cv2.INTER_LINEAR); q /= q.std(); l = (z @ LY).clip(0, 1); a = (.45 + 1.1 * np.sqrt(l.clip(0, 1)) * (1 - l) * 1.6) * GRAIN / 255; z = z + (g[..., None] + .35 * q) * a[..., None]
    return z.clip(0, 1)
def one(t): f, ex = t; z = dev(rd(f), ex); z = camera_(z, int(f[:-4])) if SHP or GRAIN else z; cv2.imwrite(R + O + "/" + f[:-4] + ".jpg", (z * 255 + .5).astype(np.uint8), [1, 96, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111]); return round(ex, 2)
if __name__ == "__main__":
    fs = sys.argv[3:] or sorted(x for x in os.listdir(R + I) if x.endswith(".exr"))
    with Pool(int(E("N", 14))) as p:
        if E("MET_IN"): M = {}; [M.update({int(k): v for k, v in json.load(open(f_)).items()}) for f_ in E("MET_IN").split(",")]; q = np.array(sorted(M)); L = np.array([M[n] for n in q])
        else: q = np.array([int(f[:-4]) if f[:-4].isdigit() else k for k, f in enumerate(fs)]); L = np.array(p.map(met, fs, chunksize=2))
        if E("MET_OUT"): json.dump({int(n): float(v) for n, v in zip(q, L)}, open(E("MET_OUT"), "w")); print(len(L), "metered"); sys.exit()
        SM = int(E("SM", 0))
        if E("SKIP"):          # SKIP="1034-1090,1440-1475": here a black dog fills the picture and would fool the meter; the exposure goes straight on from the pictures before and after
            bad = np.zeros(len(q), bool)
            for r_ in E("SKIP").split(","): a_, b_ = map(int, r_.split("-")); bad |= (q >= a_) & (q <= b_)
            if bad.any() and not bad.all(): L = np.interp(q, q[~bad], L[~bad])
        REF = float(np.log(MID / float(E("REF", 10.0))))          # SM = half width in pictures of the slow exposure
        if SM: k = np.hanning(2 * SM + 3)[1:-1]; k /= k.sum(); L = np.concatenate([np.convolve(np.pad(z_, SM, mode="edge"), k, "valid") for z_ in np.split(L, np.flatnonzero(np.diff(q) > 5) + 1)])          # every unbroken piece of the film for itself
        AD = float(E("ADAPT", 1.0)); L = REF + (L - REF) * AD if AD != 1 else L
        ex = MID / np.exp(L) if not E("FIX") else np.full(len(L), float(E("FIX"))); X_ = dict(zip(q.tolist(), ex)); ex = [X_[int(f[:-4])] for f in fs] if E("MET_IN") else ex; r = p.map(one, list(zip(fs, ex)), chunksize=2); print(O, len(r), "exposure %.2f to %.2f" % (min(r), max(r)), r if len(r) < 13 else "")
