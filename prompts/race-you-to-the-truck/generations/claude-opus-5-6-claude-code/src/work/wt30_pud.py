"""wt30_pud.py: the surface of the big puddle: each wheel ploughs a furrow with a bow wave on both sides, water closes behind it, waves run to the banks and come back, falling drops make craters; stirred mud and bubbles of foam. Runs on the processor (about a minute).
  ../cache/venv/bin/python wt30_pud.py          needs cache/wt30_hits_600.npy (HITS=1 wt30_make.py 600-800); writes cache/wt30/pud_h.npy (heights, one picture each 1/60 s), pud_m.npy (stirred mud) and pud.npz (grid, bubbles)"""
import os; os.environ["DEV"] = "cpu"; import sys, math, time; sys.path.insert(0, "/root/collie/work"); import numpy as np, torch, wt30_make as W; C = W.C; torch.set_num_threads(8); ts = time.time()
N0, N1 = 520, 800; dx = .01; NX, NY = 2048, 512; S0, L0 = 102.0, -2.56; s = S0 + dx * np.arange(NX); l = L0 + dx * np.arange(NY); r = np.random.default_rng(3)
gr = np.load("/root/collie/cache/pud_ground.npy"); I0, J0, MX, MY = int(round((107.2 - S0) / dx)), int(round((-1.25 - L0) / dx)), 961, 251          # ground below the water line, .025 m grid from 107.2, -1.25
import cv2; big = cv2.resize(gr.T.astype(np.float32), None, fx=1, fy=1); q = np.meshgrid(np.arange(MX) * dx / .025, np.arange(MY) * dx / .025); GR = cv2.remap(gr.T.astype(np.float32), q[0].astype(np.float32), q[1].astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).T
g = np.full((NX, NY), .06, np.float32); g[I0:I0 + MX, J0:J0 + MY] = GR; k_ = np.clip(-g / .014, 0, 1); mask = torch.tensor(1 - (1 - k_) * .16).float(); dep = torch.tensor(np.clip(-g, 0, 1)).float()
kx = 2 * np.pi * np.fft.fftfreq(NX, dx)[:, None]; ky = 2 * np.pi * np.fft.rfftfreq(NY, dx)[None]; K = np.sqrt(kx ** 2 + ky ** 2); K[0, 0] = 1e-6; Tk = K * np.tanh(K * .085); w = np.sqrt((9.81 + 7.3e-5 * K ** 2) * Tk); dt = 1 / 240.; damp = np.exp(-(2 * 6e-6 * K ** 2 + .35 + 7.5 * (K / 55) ** 2 / (1 + (K / 55) ** 2)) * dt) * np.exp(-(K / 300) ** 8); F = lambda x: torch.tensor(x).float(); c_, A, B = F(np.cos(w * dt) * damp), F(Tk / w * np.sin(w * dt) * damp), F(-w / Tk * np.sin(w * dt) * damp)
def rough(k, x):
    q = np.random.default_rng(k); f = np.exp(q.uniform(math.log(1.5), math.log(75), 30)); return (np.sin(np.multiply.outer(x, f) + q.uniform(0, 6.28, 30)) / f ** .30).sum(-1) / (1 / f ** .6).sum() ** .5
wheels = []; pas = {}
for p in (W.MAN, W.WOMAN):
    for off, pw in ((.60, 1.0), (-.60, .72)): wheels.append((p, off, pw))
def splat(P, a, b, rad, amp):
    """many small round pushes at once: places a, b (metres), radius, strength"""
    if not len(a): return
    i, j = np.round((a - S0) / dx).astype(int), np.round((b - L0) / dx).astype(int); R = int(math.ceil(rad.max() * 3 / dx)); o = np.arange(-R, R + 1); ok = (i > R) & (i < NX - R - 1) & (j > R) & (j < NY - R - 1); i, j, a, b, rad, amp = (x[ok] for x in (i, j, a, b, rad, amp)); ii, jj = i[:, None, None] + o[None, :, None], j[:, None, None] + o[None, None, :]; v = amp[:, None, None] * np.exp(-((S0 + dx * ii - a[:, None, None]) ** 2 + (L0 + dx * jj - b[:, None, None]) ** 2) / (2 * rad[:, None, None] ** 2)); P.view(-1).index_add_(0, torch.tensor((ii * NY + jj).ravel()), torch.tensor(v.ravel()).float())
ev = []          # pushes: time, s, l, radius, strength
for p, off, pw in wheels:
    n = 5000; a = r.uniform(107.4, 116.6, n); tw = np.interp(a - off, p._sv, W.tg); t = tw + r.exponential(.16, n); b = p.lf(t).ravel() + r.normal(0, 1, n) * (.045 + .22 * np.clip(t - tw, 0, .6)); ev.append(np.stack([t, a, b, r.uniform(.011, .032, n), r.normal(0, 1, n) * .0040 * pw * np.exp(-(t - tw) / .45)], 1))
f = "/root/collie/cache/wt30_hits_600.npy"
if os.path.exists(f): h_ = np.load(f); rt = W.axes(W.T([112.]))[1][0].numpy(); gd = W.GD.numpy(); d = h_[:, 4]; ev.append(np.stack([h_[:, 0], 112 + h_[:, 1:4] @ gd, h_[:, 1:4] @ rt, np.clip(.0045 + 1.6 * d, .007, .020), -np.clip(d / .003, 0, 3) ** 1.6 * .00030], 1)); print("falling drops that make craters:", len(h_), flush=True)
for tm, side, s_, l_, _ in W.steps():
    if W.P0 - .1 < s_ < W.P1 + .2:
        ev.append(np.array([[tm, s_, l_, .055, -.030], [tm + .03, s_ + .04, l_, .045, -.016]])); p_ = W.ahead(s_, l_, side)
        if p_: ev.append(np.array([[tm - .017, p_[0], p_[1], .050, -.006]]))          # the ring wave round the crown one sees
ev = np.concatenate(ev); ev = ev[np.argsort(ev[:, 0])]; h = torch.zeros(NX, NY); p = torch.zeros(NX, NY); t0, t1 = N0 / 60, N1 / 60; steps = int(round((t1 - t0) / dt)); H, hi = [], int(np.searchsorted(ev[:, 0], t0)); LG = torch.tensor(l).float()
RG = [[(rough(10 * i + sd + 1, s) * .85 + .85).clip(0, 2.2).astype(np.float32) for sd in (0, 1)] for i in range(4)]
for m in range(steps + 1):
    t = t0 + m * dt
    if m % 4 == 0: H.append(h[I0:I0 + MX, J0:J0 + MY].numpy().copy())
    for i, (pt, off, pw) in enumerate(wheels):
        for sub in (0, .5):
            x = float(np.interp(t - sub * dt, W.tg, pt._sv)) + off
            if not 107.0 < x < 117.2: continue
            i0 = int((x - .09 - S0) / dx); i1 = i0 + 19; sg = torch.tensor(s[i0:i1]).float()[:, None]; u = LG[None] - float(pt.lf(np.array([t]))[0]) - .010 * torch.tensor(rough(90 + i, s[i0:i1])).float()[:, None]; gw = .72 * torch.exp(-((sg - x) / .032) ** 2) * torch.exp(-(u / .16) ** 6); rg = torch.where(u > 0, torch.tensor(RG[i][0][i0:i1])[:, None], torch.tensor(RG[i][1][i0:i1])[:, None]); D_ = dep[i0:i1]; tgt = -torch.minimum(D_ * .85, torch.tensor(.062)) * torch.exp(-(u / .040) ** 2) * pw ** .5 + .021 * pw * rg * torch.exp(-((u.abs() - .090) / .026) ** 2) * (D_ / .06).clamp(0, 1); h[i0:i1] = h[i0:i1] * (1 - gw) + tgt * gw; p[i0:i1] -= .0045 * pw * torch.exp(-((sg - x) / .032) ** 2) * torch.exp(-((u.abs() - .05) / .03) ** 2)
    j = int(np.searchsorted(ev[:, 0], t + dt))
    if j > hi: e = ev[hi:j]; splat(p, e[:, 1], e[:, 2], e[:, 3], e[:, 4]); hi = j
    p *= mask; h *= mask; Hf, Pf = torch.fft.rfft2(h), torch.fft.rfft2(p); h, p = torch.fft.irfft2(Hf * c_ + Pf * A, s=h.shape), torch.fft.irfft2(Pf * c_ + Hf * B, s=h.shape)
H = np.array(H); lim = .038; H = lim * np.tanh(H / lim); wet = GR < -.02
for n in (600, 640, 660, 690, 705, 720, 735, 750, 790): a = H[n - N0][wet]; sl = np.diff(H[n - N0], axis=0)[wet[1:]] / dx; print("n %d height rms %.1f mm, max %.1f mm, slope rms %.3f" % (n, a.std() * 1e3, np.abs(a).max() * 1e3, sl.std()), flush=True)
sv = lambda nm, x: (np.save(W.OUTD + "/tmp_" + nm, x), os.replace(W.OUTD + "/tmp_" + nm, W.OUTD + "/" + nm))          # never change a file that a running Blender reads
sv("pud_h.npy", H.astype(np.float16))
# mud stirred up by the wheels: clouds that widen and slowly thin out
S2, L2 = np.meshgrid(107.2 + dx * np.arange(MX), -1.25 + dx * np.arange(MY), indexing="ij"); nz = lambda k, a, b: W.noise(k, W.T(a), W.T(b)).numpy(); tur = nz(0, S2 / .22, L2 / .13) * .5 + nz(1, S2 / .09, L2 / .06) * .3 + nz(2, S2 / .035, L2 / .03) * .2; Mu = np.zeros((N1 - N0 + 1, MX, MY), np.uint8); base = np.clip(.10 + .10 * nz(3, S2 / .7, L2 / .5), 0, 1)
for n in range(N0, N1 + 1):
    t = n / 60; m = base.copy()
    for pt, off, pw in wheels:
        age = t - np.interp(S2[:, 0] - off, pt._sv, W.tg); lw = pt.lf(np.interp(S2[:, 0] - off, pt._sv, W.tg)); a = np.clip(age, 0, None)[:, None]; m = np.maximum(m, (age[:, None] > 0) * np.exp(-a / 5) * pw * np.exp(-(np.abs((L2 - lw[:, None]) + .07 * tur * np.minimum(1, a / .3 + .3)) / (.105 + .30 * np.sqrt(a))) ** 1.7) * np.clip(.80 + .55 * tur, 0, 1.2))
    Mu[n - N0] = (np.clip(m, 0, 1) * 255).astype(np.uint8)
sv("pud_m.npy", Mu)
# foam: clusters of bubbles beside the furrows, along the shore, single bubbles where big drops fell
cl = []
for p, off, pw in wheels:
    n = 105; a = r.uniform(107.6, 116.4, n); sd = r.choice([-1., 1.], n); tw = np.interp(a - off, p._sv, W.tg); t = tw + r.uniform(.05, .32, n); b = p.lf(tw) + sd * np.abs(.05 + r.normal(0, .075, n)); cl += list(zip(t, a, b, sd * r.uniform(.03, .30, n), r.integers(2, 26, n) * (r.random(n) < .75) + 1, r.lognormal(-.35, .7, n)))
sh = np.argwhere(np.abs(GR + .006) < .0045)
for q in sh[r.integers(0, len(sh), 90)]: cl.append((r.choice([0., 10.9, 11.4, 11.8]) + r.uniform(0, .5), 107.2 + dx * q[0] + r.normal(0, .02), -1.25 + dx * q[1], 0., int(r.integers(3, 20)), r.uniform(1.5, 6) if True else 0))
B_ = []
for t, a, b, v, m, life in cl:
    i = np.arange(m); rm = r.lognormal(math.log(.0017), .3); rad = np.clip(rm * r.lognormal(0, .45, m), .0006, .0072); el = r.uniform(1.2, 3.2); rr = 1.35 * rm * np.sqrt(i + .3) * 1.25; an = i * 2.39996 + r.uniform(0, 6.28); B_.append(np.stack([t + r.uniform(0, .05, m), a + rr * np.cos(an) * el, b + rr * np.sin(an) / el ** .4, np.full(m, v), rad, np.where(t < 1, 60, life * r.lognormal(0, .5, m))], 1))
if os.path.exists(f): z = h_[(h_[:, 4] > .0030)]; z = z[r.random(len(z)) < min(1, 700 / max(len(z), 1))]; m = len(z); B_.append(np.stack([z[:, 0] + .03, 112 + z[:, 1:4] @ gd, z[:, 1:4] @ rt, 0 * z[:, 0], np.clip(z[:, 4] * r.uniform(.5, 1.1, m), .001, .006), r.lognormal(-1.3, .6, m)], 1))
B_ = np.concatenate(B_).astype(np.float32); ij = np.clip(((B_[:, 1:3] - [107.2, -1.25]) / dx).round().astype(int), 0, [MX - 1, MY - 1]); B_ = B_[GR[ij[:, 0], ij[:, 1]] < -.004]; np.savez(W.OUTD + "/tmp_pud.npz", ground=GR.astype(np.float32), bub=B_, n0=N0, n1=N1, z=W.PZ + W.ORG[2]); os.replace(W.OUTD + "/tmp_pud.npz", W.OUTD + "/pud.npz"); print("bubbles %d, DONE %.0f s" % (len(B_), time.time() - ts))
v = [];
for n in (650, 690, 705, 735): x = H[n - N0]; e = np.gradient(x, dx, axis=0); q = np.gradient(x, dx, axis=1); v.append((np.clip(110 + 330 * e + 160 * q, 0, 255) * (GR < 0) + 40 * (GR >= 0)).T)
cv2.imwrite("/root/collie/raw/wt30_waves.jpg", np.vstack(v).astype(np.uint8))
