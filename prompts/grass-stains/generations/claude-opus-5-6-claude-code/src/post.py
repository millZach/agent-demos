"""Grass Stains: turns linear EXR frames into phone footage.
python post.py <in_dir> <out_dir> --size 2560x1440 [--frames 0:1440] [--workers 6]
Two passes: measure every frame (the phone's light meter), then draw with exposure and white balance that follow late, like a phone. A single picture meters itself."""
import os, OpenEXR
import cv2, numpy as np, sys, argparse, glob, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camera as C
from timeline import FPS
cv2.setNumThreads(1)
OVER = 1.05; READOUT = 0.52; SUN = np.array([np.sin(np.radians(20)) * np.cos(np.radians(9)), np.cos(np.radians(20)) * np.cos(np.radians(9)), np.sin(np.radians(9))])
LUM = np.array([0.0722, 0.7152, 0.2126], "f4")                              # BGR
def load(p):
    c = OpenEXR.File(p, separate_channels=False).channels(); x = (c["RGB"] if "RGB" in c else c["RGBA"]).pixels[..., 2::-1]
    return np.nan_to_num(x[..., :3].astype("f4"), nan=0, posinf=500, neginf=0).clip(0, 500)
def meter(p):
    x = cv2.resize(load(p), (64, 36), interpolation=cv2.INTER_AREA); l = x @ LUM; yy, xx = np.mgrid[-1:1:36j, -1:1:64j]; w = np.exp(-(xx ** 2 / 0.55 + yy ** 2 / 0.7)) + 0.18
    lo = np.log2(np.clip(l, 1e-4, 6.0)); return float((lo * w).sum() / w.sum()), [float(v) for v in (x.reshape(-1, 3).clip(0, 3) * w.reshape(-1, 1)).sum(0) / w.sum()]
def spread(nw, nh, W, H, keep={}):
    """Where every pixel sits on a coarse grid whose first and last points lie on the first and last pixels."""
    if (nw, nh, W, H) not in keep: keep[nw, nh, W, H] = tuple(q.astype("f4") for q in np.meshgrid(np.linspace(0, nw - 1, W), np.linspace(0, nh - 1, H)))
    return keep[nw, nh, W, H]
def grid(cam, f, W, H, w2, h2, dt=0.0):
    """Where each output pixel looks in the wider render: rolling shutter and a little barrel distortion."""
    n = 12; u, v = np.meshgrid(np.linspace(0, W - 1, W // n), np.linspace(0, H - 1, H // n)); F = C.FOCAL / C.SENSOR * W; x, y = (u - (W - 1) / 2) / F, -(v - (H - 1) / 2) / F; r2 = x * x + y * y; k = 1 + 0.012 * r2 - 0.010 * r2 * r2; d = np.stack([x * k, y * k, -np.ones_like(x)], -1)
    t = (v / (H - 1) - 0.5) * READOUT * 6 + 3 + dt * 6; i = np.clip(np.floor(t).astype(int), 0, 5); a = (t - i)[..., None, None]; R = cam["Rsub"][f].astype(float); Q = R[i] * (1 - a) + R[i + 1] * a; e = np.einsum("ji,hwjk,hwk->hwi", cam["R"][f].astype(float), Q, d)
    F2 = C.FOCAL / OVER / C.SENSOR * w2; X = (w2 - 1) / 2 + F2 * e[..., 0] / -e[..., 2]; Y = (h2 - 1) / 2 - F2 * e[..., 1] / -e[..., 2]; g = lambda q: cv2.remap(q.astype("f4"), *spread(q.shape[1], q.shape[0], W, H), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return g(X), g(Y)
SHUTTER = 0.125                                                               # part of a frame: 1/240 s, a phone an hour before sunset
def shutter(x, cam, f, W, H, w2, h2):
    """Rolling shutter, and the smear of a fast turn of the phone: several moments of one exposure, only as many as the turn needs."""
    g = [grid(cam, f, W, H, w2, h2, d) for d in (-SHUTTER / 2, SHUTTER / 2)]; far = float(max(np.abs(g[1][0] - g[0][0]).max(), np.abs(g[1][1] - g[0][1]).max())); n = int(min(np.ceil(far / 1.6), 15))
    if n <= 1: X, Y = grid(cam, f, W, H, w2, h2); return cv2.remap(x, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0)
    y = 0
    for d in (np.arange(n) + 0.5) / n - 0.5: X, Y = grid(cam, f, W, H, w2, h2, d * SHUTTER); y = y + cv2.remap(x, X, Y, cv2.INTER_LINEAR if n > 3 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0) / n
    return y.astype("f4")
def box(x, r): return cv2.blur(x, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)
def guided(l, r, eps): m = box(l, r); v = box(l * l, r) - m * m; a = v / (v + eps); return box(a, r) * l + box(m * (1 - a), r)
VEIL = 0.16
def veil(e, W, H, k):
    """The soft light a low sun throws over a phone lens, also from just outside the picture: strongest towards the sun, gone when it is behind the lens."""
    F = C.FOCAL / C.SENSOR * 64; v, u = np.mgrid[0:36, 0:64]; d = np.stack([(u - 31.5) / F, -(v - 17.5) / F, -np.ones((36, 64))], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); a = np.degrees(np.arccos(np.clip(d @ e, -1, 1))); c = np.degrees(np.arccos(np.clip(-e[2], -1, 1)))
    g = k * (np.exp(-a / 11.0) + 0.16 * np.exp(-a / 45.0)) * np.clip((78 - c) / 30, 0, 1); return cv2.resize(g.astype("f4"), (W, H), interpolation=cv2.INTER_CUBIC)[..., None] * np.array([0.72, 0.93, 1.10], "f4")
def sunglow(x, e, W, H):
    """The disc is far brighter than the render's 500, so its spread over the sensor is drawn here, as much as is not hidden behind the robot or a leaf."""
    F = C.FOCAL / C.SENSOR * W; s = W / 2560; cx, cy = W / 2 + F * e[0] / -e[2], H / 2 - F * e[1] / -e[2]; R = int(26 * s)
    if not (-R < cx < W + R and -R < cy < H + R): return x
    x0, x1, y0, y1 = int(max(cx - R, 0)), int(min(cx + R, W)), int(max(cy - R, 0)), int(min(cy + R, H)); q = x[y0:y1, x0:x1] @ LUM
    if q.size == 0: return x
    full = np.pi * (F * np.radians(0.27)) ** 2; vis = min(float((q > 12).sum()) / max(full, 1), 1.0)
    if vis <= 0: return x
    yy, xx = np.mgrid[0:H // 4, 0:W // 4]; r = np.hypot(xx * 4 + 1.5 - cx, yy * 4 + 1.5 - cy) / s; g = 26 * np.exp(-(r / 34) ** 2) + 5.0 * np.exp(-r / 60) + 0.9 * np.exp(-r / 190); a = np.arctan2(yy * 4 - cy, xx * 4 - cx); g += 1.6 * np.exp(-r / 150) * (np.abs(np.cos(3 * a + 0.4)) ** 60)
    return x + cv2.resize((g * vis).astype("f4"), (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array([0.80, 0.95, 1.0], "f4")
def flare(x, cam, f, W, H):
    s = W / 2560; small = cv2.resize(x, (W // 8, H // 8), interpolation=cv2.INTER_AREA); hot = np.clip(small - 2.2, 0, 60); g = lambda q, sg: cv2.GaussianBlur(q, (0, 0), sg * s / 8 * (W / W), borderType=cv2.BORDER_CONSTANT)
    b = 0.030 * g(hot, 60) + 0.020 * g(hot, 220) + 0.016 * g(hot, 620); M = cv2.getRotationMatrix2D((W / 16, H / 16), 0, 1)
    k = np.zeros((61, 61), "f4"); [cv2.line(k, (30, 30), (int(30 + 29 * np.cos(a)), int(30 + 29 * np.sin(a))), 1.0, 1) for a in np.radians([62, 242, 55, 235, 70])]; k = cv2.GaussianBlur(k, (0, 0), 1.2) * np.exp(-np.hypot(*np.mgrid[-30:31, -30:31]) / 13).astype("f4"); k /= k.sum(); b += 0.020 * cv2.filter2D(hot, -1, k)      # smudge on the lens
    x = x + cv2.resize(b.astype("f4"), (W, H), interpolation=cv2.INTER_LINEAR) * np.array([0.86, 0.97, 1.05], "f4"); e = cam["R"][f].astype(float).T @ SUN; x = x + veil(e, W, H, VEIL)
    if e[2] < -0.2: x = sunglow(x, e, W, H)
    if e[2] < -0.2:                                                          # the small mirrored ghosts of a phone lens
        F = C.FOCAL / C.SENSOR * W; sx, sy = F * e[0] / -e[2], -F * e[1] / -e[2]; vis = np.clip(1.25 - max(abs(sx) / (W / 2), abs(sy) / (H / 2)) , 0, 0.25) * 4; seen = min(float(hot.max()) / 12, 1) * vis
        if seen > 0.02:
            for q, r, c, o in ((-1.0, 17, (0.42, 1.0, 0.52), 0.34), (-0.62, 34, (0.9, 0.5, 0.25), 0.035), (-0.36, 13, (0.5, 0.9, 1.0), 0.07), (0.42, 52, (0.6, 0.8, 1.0), 0.020)):
                cx, cy = W / 2 + q * sx, H / 2 + q * sy; R = r * s * 3; x0, x1, y0, y1 = int(max(cx - R, 0)), int(min(cx + R, W)), int(max(cy - R, 0)), int(min(cy + R, H))
                if x1 > x0 and y1 > y0: yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(xx - cx, yy - cy) / (r * s); x[y0:y1, x0:x1] += ((1 / (1 + np.exp((d - 1) * 7))) * o * seen)[..., None].astype("f4") * np.array(c, "f4")
    return x
def green(y):
    """Foliage as a phone shows it: less lime. Works on yellow-greens only, so wood, coat and sky keep their colour."""
    b, g, r = y[..., 0], y[..., 1], y[..., 2]; sky = np.clip((b - r) / np.maximum(b, 1e-4) * 1.4, 0, 1) * np.clip((b - g) / np.maximum(b, 1e-4) * 6, 0, 1); k = np.clip((g - np.maximum(r * 0.92, b)) / np.maximum(g, 1e-4) * 5.0, 0, 1) * np.clip((g - b) / np.maximum(g, 1e-4) * 1.6, 0, 1); l = y @ LUM; out = y + (l[..., None] - y) * (0.30 * sky)[..., None]
    out[..., 2] *= 1 - 0.10 * k; out[..., 0] += (l - b) * 0.16 * k; out[..., 1] += (l - g) * 0.10 * k; return out * (l / np.maximum(out @ LUM, 1e-5))[..., None]
def draw(job):
    p, out, f, ev, wb, W, H = job; cam = draw.cam if hasattr(draw, "cam") else dict(np.load(C.CACHE + "camera.npz")); draw.cam = cam; x = load(p); h2, w2 = x.shape[:2]; x = shutter(x, cam, f, W, H, w2, h2)
    s = W / 2560; x = x * np.array(wb, "f4") * 2.0 ** ev; x = flare(x, cam, f, W, H); l = np.maximum(x @ LUM, 1e-5); lo = np.log2(l); base = guided(lo, max(int(46 * s), 2), 0.55); mid = np.log2(0.17)
    b2 = mid + (base - mid) * np.where(base < mid, 0.86, 0.80); det = (lo - base) * 1.03; n = 2.0 ** (b2 + det); x = x * (n / l)[..., None]       # phones lift shadows and hold the sky
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14; y = x * 0.80; y = np.clip((y * (a * y + b)) / (y * (c * y + d) + e), 0, 1); g = (y @ LUM)[..., None]; y = np.clip(g + (y - g) * (1.04 - 0.35 * np.clip((g - 0.75) * 4, 0, 1)), 0, 1); y = green(y); y = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-6) ** (1 / 2.4) - 0.055).astype("f4")
    r = np.random.default_rng(1000 + f); amp = 0.0085 * (1.15 - (y @ LUM)); nz = r.normal(0, 1, (H, W)).astype("f4"); nz = cv2.GaussianBlur(nz, (0, 0), 0.75 * max(s, .5)) * 1.7; cn = cv2.resize(r.normal(0, 1, (H // 5, W // 5, 3)).astype("f4"), (W, H), interpolation=cv2.INTER_LINEAR); y = y + (nz * amp)[..., None] + cn * amp[..., None] * 0.45
    q = y @ LUM; hi = q - cv2.GaussianBlur(q, (0, 0), 1.25 * max(s, 0.5)); y = y + np.clip(hi * 0.62, -0.075, 0.075)[..., None]; vg = 1 - 0.07 * (((np.arange(W) - W / 2) / (W / 2)) ** 2 + ((np.arange(H)[:, None] - H / 2) / (W / 2)) ** 2).astype("f4"); y = np.clip(y * vg[..., None], 0, 1)
    cv2.imwrite(out + ".part.png", (y * 255 + 0.5).astype("u1"), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(out + ".part.png", out); return f
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--size", default="2560x1440"); ap.add_argument("--workers", type=int, default=6); ap.add_argument("--still", action="store_true"); ap.add_argument("--bias", type=float, default=0.0); a = ap.parse_args(); W, H = map(int, a.size.split("x")); os.makedirs(a.dst, exist_ok=True)
    F = sorted(glob.glob(a.src + "/[0-9]*.exr")); F = [p for p in F if ".part" not in p]; fr = np.array([int(os.path.basename(p)[:4]) for p in F]); t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        m = list(ex.map(meter, F, chunksize=4)); lv = np.array([q[0] for q in m]); col = np.array([q[1] for q in m]); target = np.log2(0.20); ev = (target - lv) * 0.72 + 1.15 * 0.28; gw = col.mean(1, keepdims=True) / np.maximum(col, 1e-4)
        if not a.still and len(F) > 4:                                       # late and smooth, about half a second behind
            k = 1 - np.exp(-np.diff(fr, prepend=fr[0]) / (FPS * 0.45)); e2, g2 = ev[:3].mean(), gw[:3].mean(0); E, Gw = [], []
            e1, g1 = e2, g2
            for i in range(len(F)): e1 = e1 + (ev[i] - e1) * k[i]; e2 = e2 + (e1 - e2) * k[i]; g1 = g1 + (gw[i] - g1) * k[i] * 0.4; g2 = g2 + (g1 - g2) * k[i] * 0.4; E.append(e2); Gw.append(g2)
            ev, gw = np.array(E), np.array(Gw)
        wb = 1 + (gw - 1) * 0.30; wb /= (wb @ LUM)[:, None]; json.dump(dict(frames=fr.tolist(), ev=ev.tolist(), wb=wb.tolist()), open(a.dst + "/exposure.json", "w"))
        for f in ex.map(draw, [(p, f"{a.dst}/{f:04d}.png", int(f), float(e + a.bias), [float(v) for v in w], W, H) for p, f, e, w in zip(F, fr, ev, wb)], chunksize=2): pass
    print(f"{len(F)} frames in {time.time() - t0:.1f} s, exposure {ev.min():.2f} to {ev.max():.2f}")
if __name__ == "__main__": main()
