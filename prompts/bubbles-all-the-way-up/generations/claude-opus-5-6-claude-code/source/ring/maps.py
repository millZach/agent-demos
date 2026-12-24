"""Pictures for the giant and its ring.  py/bin/python ring/maps.py [planet] [ring] [noise]      needs out/ring/clouds.png, out/ring/ring.png (ring/bake.py) and out/storm_s2.npy (lead/storm.py)
-> out/ring/giant_0..5.png  the planet as in still 2, made real: colour of the soap film with the same weather x its own clouds, every one 4 times coarser than the one before
   out/ring/profile.png     the ring by distance: optical depth / 2.5, two shades; every line twice as soft as the one before
   out/ring/noise.png       waves of one size that repeat at the edges"""
import os, sys, time, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ringnum import *
from ringnum import _s
import scipy.fft as F
t0 = time.time(); O = f"{ROOT}/out/ring"; W = 6144; H = W // 2; parts = sys.argv[1:] or ["planet", "ring", "noise"]; rng = np.random.default_rng(3)
def png(name, a, bits=16): a = np.clip(a, 0, 1); cv2.imwrite(f"{O}/{name}.png", (a * 65535 + .5).astype(np.uint16) if bits == 16 else (a * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
# ---------------------------------------------------------------- colour of a film of water, thickness in nanometres -> linear light
l = np.arange(390, 731, 5.); gs = lambda x, m, a, b: np.exp(-.5 * ((x - m) * np.where(x < m, a, b)) ** 2)
XYZ = np.stack([1.056 * gs(l, 599.8, .0264, .0323) + .362 * gs(l, 442., .0624, .0374) - .065 * gs(l, 501.1, .0490, .0382), .821 * gs(l, 568.8, .0213, .0247) + .286 * gs(l, 530.9, .0613, .0322), 1.217 * gs(l, 437., .0845, .0278) + .681 * gs(l, 459., .0385, .0725)])
RGB = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]) @ XYZ; nm = np.arange(20, 260.); film = np.sin(2 * np.pi * 1.33 * .96 * nm[:, None] / l[None]) ** 2 @ RGB.T / RGB.sum(1)
QUIET = [(0., 47.), (.09, 58.), (.21, 82.), (.40, 104.), (.60, 119.), (.74, 132.), (.84, 147.), (.91, 163.), (.96, 176.), (.988, 189.), (1., 199.)]          # as in lead/soap.py
# ---------------------------------------------------------------- the planet
if "planet" in parts:
    eq = np.load(f"{ROOT}/out/storm_s2.npy").astype(np.float32); h, w = eq.shape; lon = ((np.arange(W) + .5) / W - .5) * 2 * np.pi; lat = (.5 - (np.arange(H) + .5) / H) * np.pi
    def unit(v): v = np.array(v, float); return v / np.linalg.norm(v)
    PD, VW, SD = unit((-.36, -1, .20)), unit((.38, -1, -.12)), unit((.96, -.17, .22)); NH = unit(PD + VW); p_ = unit(np.cross(PD, (0, 0, 1))); u_ = unit(np.cross(p_, PD)); PO = unit(u_ * np.cos(np.radians(3)) - PD * np.sin(np.radians(3)) + p_ * .17); LAT = PO - 2 * PO.dot(NH) * NH; LAT = unit(LAT - LAT.dot(VW) * VW); E_ = unit(np.cross(LAT, NH)); right = unit(np.cross(-VW, (0, 0, 1))); flip = np.sign(E_ @ right); print("east in still 2 is", "right" if flip > 0 else "left")
    g = .55 * np.sin(lat) + .45 * lat; X = ((.5 + flip * lon / (2 * np.pi)) % 1) * w - .5; Y = (.5 - .318 * g) * h - .5          # in still 2 the planet covers .344 of the weather's width; here .318, so that it closes once round the globe
    pad = np.concatenate([eq[:, -4:], eq, eq[:, :4]], 1); e = cv2.remap(pad, np.tile((X + 4).astype(np.float32), (H, 1)), np.tile(Y.astype(np.float32)[:, None], (1, W)), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    k = _s(np.abs(np.degrees(lat)), 62, 80)[:, None]; e = e * (1 - k) + e.mean(1, keepdims=True) * k
    th = np.interp(e, *zip(*QUIET)); c = np.stack([np.interp(th, nm, film[:, i]) for i in range(3)], -1)
    cl = cv2.imread(f"{O}/clouds.png", cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535; cl = np.clip(cv2.resize(cl[..., :3], (W, H), interpolation=cv2.INTER_CUBIC), 0, 1)
    a = c * (.25 + .75 * cl / np.percentile(cl, 97)); y = (a @ [.2126, .7152, .0722])[..., None]; a = np.clip(y + (a - y) * .80, 0, None) * .92; print("planet: mean", a.mean((0, 1)).round(3), "97 %", np.percentile(a, 97, axis=(0, 1)).round(3))
    to = lambda x: np.where(x < .0031308, 12.92 * x, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055); a = np.clip(a, 0, 1).astype(np.float32)
    for i in range(6): b = cv2.resize(a, (max(W >> (2 * i), 4), max(H >> (2 * i), 2)), interpolation=cv2.INTER_AREA) if i else a; png(f"giant_{i}", to(b)[..., ::-1], 8)
    cv2.imwrite(f"{ROOT}/look/ring/map_giant.jpg", (to(cv2.resize(a, (1600, 800), interpolation=cv2.INTER_AREA))[..., ::-1] * 255).astype(np.uint8))
# ---------------------------------------------------------------- the ring
if "ring" in parts:
    q = cv2.imread(f"{O}/ring.png", cv2.IMREAD_UNCHANGED); q = q[q.shape[0] // 2].reshape(q.shape[1], -1)[:, 0].astype(float) / 65535; n = len(q); r = RIN + (np.arange(n) + .5) / n * (ROUT - RIN); dx = (ROUT - RIN) / n
    def soft(v, s):
        f = np.fft.rfftfreq(3 * n, dx); m = np.concatenate([v[::-1], v, v[::-1]]); return np.fft.irfft(np.fft.rfft(m) * np.exp(-2 * (np.pi * f * s) ** 2), 3 * n)[n:2 * n]
    tau = -.34 * np.log(1 - .985 * np.clip(q, 0, 1)); lane = _s(r, LANE[0] - .004, LANE[0] + .002) * (1 - _s(r, LANE[1] - .003, LANE[1] + .005)); tau = tau * (1 - lane) + LANE[2] * (.75 + .5 * q / max(q[(r > LANE[0]) & (r < LANE[1])].mean(), .05) * .5) * lane          # the ship's thin lane
    out_ = r > LANE[1]; tau = np.where(out_ & (r < 2.29), np.maximum(tau, .10), tau); gp = np.abs(r - GAP[0]) / GAP[1]; tau = tau * _s(gp, .93, 1.07) + .10 * np.exp(-((gp - 1.35) / .28) ** 2) * (r < 2.29)          # the small moon's gap, its edges a little denser
    s1 = soft(rng.standard_normal(n), .010); s2 = soft(rng.standard_normal(n), .0016) + .6 * soft(rng.standard_normal(n), .004) * 1.6; s1, s2 = (v / v.std() for v in (s1, s2)); base = soft(tau, .0007); K = 9; img = np.zeros((K, n, 3))
    for i in range(K):
        s = 0 if i == 0 else .0009 * np.sqrt(4. ** i - 1); img[i, :, 0], img[i, :, 1], img[i, :, 2] = (soft(v, s) if s else v for v in (base / 2.5, .5 + s1 / 6, .5 + s2 / 6))
    png("profile", img[::-1, :, ::-1]); np.save(f"{O}/profile.npy", np.stack([r, base]).astype(np.float64)); print("ring: depth in the lane", base[(r > 2.04) & (r < 2.058)].mean().round(3), "mean", base[(r > 1.27) & (r < 2.29)].mean().round(3), "most", base.max().round(3))
    v = np.clip(np.tile(base[None], (60, 1)) / 1.2, 0, 1); cv2.imwrite(f"{ROOT}/look/ring/map_ring.jpg", cv2.resize((v * 255).astype(np.uint8), (1600, 60), interpolation=cv2.INTER_AREA))
# ---------------------------------------------------------------- waves of one size
if "noise" in parts:
    g = np.random.default_rng(3); g.standard_normal(2 * 16384)          # exactly these draws and this FFT: the blocks of ice lie where this picture puts them, and the approved sketch was made with it
    f = np.fft.rfft2(g.standard_normal((TILE, TILE)).astype(np.float32)); k = np.hypot(np.fft.fftfreq(TILE, 1 / TILE)[:, None], np.fft.rfftfreq(TILE, 1 / TILE)[None]); z = np.fft.irfft2(f * np.exp(-((k - WAVES) / (.36 * WAVES)) ** 2), s=(TILE, TILE)); z /= z.std(); png("noise", .5 + z / 7); np.save(f"{O}/noise.npy", z.astype(np.float16))
print(f"maps ready {time.time() - t0:.1f} s")
