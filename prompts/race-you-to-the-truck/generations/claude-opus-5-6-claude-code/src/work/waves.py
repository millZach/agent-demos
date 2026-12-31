"""waves.py: waves in the big puddle from the four wheels, his paws and the drops that fall back; deep-water waves with surface tension, exact in time, damped at the shore. Out: ../cache/pud_waves.npz (heights in metres, 48 pictures a second)"""
import numpy as np, scipy.fft as sf, course10 as C, sys, time
from PIL import Image
G = np.load("../cache/pud_ground.npy"); dx = .025; NX, NY = 1024, 256; s0 = 107.2 - 8.0; l0 = -3.2; s = s0 + dx * np.arange(NX); l = l0 + dx * np.arange(NY); i0, j0 = 320, 78
g = np.full((NX, NY), .05); g[i0:i0 + 385, j0:j0 + 101] = G; k_ = np.clip(-g / .012, 0, 1); mask = (1 - (1 - k_) * .30).astype(np.float32)          # on land waves die within a few steps
kx = 2 * np.pi * sf.fftfreq(NX, dx)[:, None]; ky = 2 * np.pi * sf.rfftfreq(NY, dx)[None]; K = np.sqrt(kx ** 2 + ky ** 2); K[0, 0] = 1e-6; d = .085; T = K * np.tanh(K * d); w = np.sqrt((9.81 + 7.3e-5 * K ** 2) * T); dt = 1 / 192.; damp = np.exp(-(2 * 2.2e-5 * K ** 2 + .25) * dt) * np.exp(-(K / 190) ** 8); c_, s_ = np.cos(w * dt) * damp, np.sin(w * dt) * damp; A, B = (T / w * s_), (-w / T * s_)
r = np.random.default_rng(9); SG, LG = s[:, None], l[None]; F = []          # forces: time from, time to, path, radius, strength
for f, lf, a in ((C.s_r1, C.l_r1, 1.0), (C.s_r2, C.l_r2, 1.0)):
    for o in (.57, -.57): F.append((lambda t, f=f, o=o: float(f(t)) + o, lambda t, lf=lf: float(np.asarray(lf(np.array([t]))).ravel()[0]), .046, a))
hits = []; q = np.arange(9.5, 14, .001); ph = np.interp(q, C.t, C.PH); sd = C.s_dog(q)
for off, ds, ls in ((C.DOWN["Left"], .26, -.075), (C.DOWN["Right"], .22, .075), (C.DOWN["Left"] + .42, -.30, -.06), (C.DOWN["Right"] + .42, -.38, .06)):
    for k in np.where(np.diff(np.floor(ph - off)) > 0)[0]:
        if 107.5 < sd[k] + ds < 116.6: hits.append((q[k], sd[k] + ds, float(np.asarray(C.l_dog(np.array([q[k]]))).ravel()[0]) + ls, .055, .040, .40))
for f, lf in ((C.s_r1, C.l_r1), (C.s_r2, C.l_r2), (C.s_dog, C.l_dog)):
    n = 900; a = r.uniform(107.8, 116.2, n); t0 = np.interp(a, f(q), q) + r.uniform(.12, .85, n); b = np.asarray(lf(t0)).ravel() + r.normal(0, .55, n)
    hits += [(t0[i], a[i] + r.uniform(0, 2.2), b[i], r.uniform(.013, .026), .010, r.uniform(.10, .38)) for i in range(n) if abs(b[i]) < 1.2]
for f, lf in ((C.s_r1, C.l_r1), (C.s_r2, C.l_r2)):          # the churned track behind each wheel
    n = 5200; a = r.uniform(107.4, 116.6, n); t0 = np.interp(a - .57 * r.choice([-1, 1], n), f(q), q) + r.exponential(.13, n); b = np.asarray(lf(t0)).ravel() + r.normal(0, .075, n) * (1 + 2.0 * np.clip(t0 - np.interp(a, f(q), q), 0, .5))
    hits += [(t0[i], a[i], b[i], r.uniform(.016, .042), .012, r.choice([-1, 1]) * r.uniform(.10, .62)) for i in range(n)]
_rw = np.random.default_rng(4); _wk = _rw.uniform(6, 60, 14); _wp = _rw.uniform(0, 6.28, 14); _wa = 1 / np.sqrt(_wk); _wa /= np.sqrt((_wa ** 2).sum() / 2)
def rough_(x, k): return float((_wa * np.sin(_wk * x + _wp + 1.7 * k)).sum())
hits.sort(); h = np.zeros((NX, NY), np.float32); p = np.zeros((NX, NY), np.float32); T0, T1 = 10.35, 14.2; out = []; t0_ = time.time(); n = int(round((T1 - T0) / dt)); act = []; hi = 0
def blob(P, a, b, rad, amp):
    i = int(round((a - s0) / dx)); j = int(round((b - l0) / dx)); R = int(np.ceil(rad * 3.5 / dx)) + 1
    if i - R < 0 or i + R >= NX or j - R < 0 or j + R >= NY: return
    P[i - R:i + R + 1, j - R:j + R + 1] += amp * np.exp(-((SG[i - R:i + R + 1] - a) ** 2 + (LG[:, j - R:j + R + 1] - b) ** 2) / (2 * rad ** 2)).astype(np.float32)
wheel = float(sys.argv[1]) if len(sys.argv) > 1 else 2.6
for m in range(n + 1):
    t = T0 + m * dt
    if m % 4 == 0: out.append(h[i0:i0 + 385, j0:j0 + 101].copy())
    P = np.zeros((NX, NY), np.float32)
    for kq, (fs, fl, rad, a) in enumerate(F):
        x = fs(t)
        if s[0] + 1 < x < s[-1] - 1: blob(P, x, fl(t) + .016 * rough_(x * .4, kq + 3), rad * (1 + .22 * np.clip(rough_(x * .7, kq + 1), -1.5, 1.5)), wheel * a * max(.15, 1 + .75 * rough_(x, kq)))
    while hi < len(hits) and hits[hi][0] <= t: act.append(hits[hi]); hi += 1
    act = [q_ for q_ in act if t < q_[0] + q_[4] + dt]
    for q_ in act: blob(P, q_[1], q_[2], q_[3], q_[5] * (2.6 if q_[4] > .02 else 1.0) * 1.25)
    p -= P * dt; p *= mask; h *= mask; H, Q = sf.rfft2(h, workers=8), sf.rfft2(p, workers=8); h, p = sf.irfft2(H * c_ + Q * A, s=h.shape, workers=8).astype(np.float32), sf.irfft2(Q * c_ + H * B, s=h.shape, workers=8).astype(np.float32)
o = np.array(out); lim = .040; o2 = lim * np.tanh(o / lim); sl = np.diff(o2, axis=1) / dx; wet = G < -.02
for t in (10.8, 11.1, 11.35, 11.6, 11.8, 12.2, 12.8, 13.5): i = int(round((t - T0) * 48)); a = o2[i][wet]; print("t %.2f  height rms %.1f mm, max %.1f mm, slope rms %.3f" % (t, a.std() * 1e3, np.abs(a).max() * 1e3, sl[i][wet[1:]].std()))
np.savez("../cache/pud_waves.npz", h=o2.astype(np.float16), t0=T0, rate=48.0); print(o2.shape, "%.0f s" % (time.time() - t0_)); im = []
for t in (10.9, 11.2, 11.4, 11.6, 11.9, 12.4): i = int(round((t - T0) * 48)); im.append(np.clip(128 + 420 * np.gradient(o2[i], dx, axis=1) + 200 * np.gradient(o2[i], dx, axis=0), 0, 255) * (G < 0) + 60 * (G >= 0))
Image.fromarray(np.vstack([x.T for x in im]).astype(np.uint8)).resize((385 * 3, 101 * 6 * 3)).save("../cache/waves.png")
