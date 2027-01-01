"""fine surface of trail and forest road: hollows, lumps from a scanned mud, wheel ruts, small pans that hold rain water -> lib/trail30.npz
run once on the processor: ../blender/blender -b -P trail30.py"""
import os, sys, time, heapq; os.environ["FPS"] = "120"; os.environ.setdefault("GAPW", "8"); T0 = time.time()
sys.argv = ["x", "--", "--frames", "1-1", "--size", "640x360", "--spp", "1", "--open", "--noown", "--exr", "--nat", "--cpu", "--out", "/tmp/x"]
p_ = "/root/collie/work/scene22.py"; s_ = open(p_, encoding="utf-8").read(); k_ = s_.index("if SCAN:\n    # wet leaves, needles and bits of twig on the trail"); sys.path.insert(0, "/root/collie/work"); __file__ = p_; exec(compile(s_[:k_], p_, "exec")); print("ground built %.0f s" % (time.time() - T0), flush=True)
LIFT = .035; sm = C.smooth
_RW, _LW = _WR.copy(), _WL.copy()
def _trail_z0(s, l):          # the trail's base shape without the old rut and the old regular waves
    s, l = np.asarray(s, float), np.asarray(l, float); w = np.where(l > 0, np.interp(s, ss, _RW), np.interp(s, ss, _LW)); q = np.clip(np.abs(l) / w, 0, 1); pd = sm((s - C.S_PUD0) / 1.2) * (1 - sm((s - C.S_PUD1 + 1.2) / 1.2)); rd = sm((s - 249) / 5)
    return C.at(s)[:, 2] + np.where(s > C.S_LIP + .3, C.kick(s), 0) * (1 - sm((np.abs(l) - .55) / 1.05)) + C.bank(s, l) - .10 * pd * (1 - q ** 4) + (.07 * (q ** 2.2 - .55) * (1 - sm((s - C.S_LIP + C.KICK_L + 1) / 1) * (1 - sm((s - C.S_LIP - 9) / 2)))) * (1 - rd) + rd * (.055 * (1 - (np.minimum(np.abs(l), 4.6) / 2.3) ** 2 * .75) - .035)
im = bpy.data.images.load(PH + "tex/brown_mud_03_disp_2k.jpg"); im.colorspace_settings.name = "Non-Color"; _w = im.size[0]; DISP = np.empty(_w * _w * 4, np.float32); im.pixels.foreach_get(DISP); DISP = DISP.reshape(_w, _w, 4)[:, :, 0]; DISP = DISP.reshape(512, _w // 512, 512, _w // 512).mean((1, 3)); DISP -= DISP.mean(); print("scan relief: spread %.3f" % DISP.std(), flush=True); DISP /= DISP.std()
def bil(a, y, x):          # tiled look-up
    h, w = a.shape; y, x = y % h, x % w; i, j = y.astype(np.int64), x.astype(np.int64); u, v = y - i, x - j; i1, j1 = (i + 1) % h, (j + 1) % w; i, j = i % h, j % w; return (a[i, j] * (1 - v) + a[i, j1] * v) * (1 - u) + (a[i1, j] * (1 - v) + a[i1, j1] * v) * u
def vn(s, l, ws, wl, seed):          # smooth noise, spread 1; ws, wl = size of a bump along and across
    a = np.random.default_rng(seed).normal(0, 1, (257, 257)); y, x = s / (ws / 2), l / (wl / 2) + 131.7
    i, j = np.floor(y).astype(np.int64), np.floor(x).astype(np.int64); u, v = y - i, x - j; c = lambda t: (((-.5 * t + 1) * t - .5) * t, (1.5 * t - 2.5) * t * t + 1, ((-1.5 * t + 2) * t + .5) * t, (.5 * t - .5) * t * t); cu, cv = c(u), c(v); o = 0
    for m in range(4):
        for n in range(4): o = o + cu[m] * cv[n] * a[(i + m - 1) % 257, (j + n - 1) % 257]
    return o * 1.25
_pn0 = pnoise0
def pnoise0(p, k, seed=3): return vn(p[:, 0], p[:, 1], 6.28 / k, 6.28 / k, seed) if k > 12 else _pn0(p, k, seed)          # no regular weave
def smap(q, l):          # where the riders' wheels go
    m = np.argsort(q["s"], kind="stable"); s = q["s"][m]; return s, l[m]
R1s, R1l = smap(C.R1, C.l_r1(C.tau)); R2s, R2l = smap(C.R2, C.l_r2(C.tau))
_g = np.random.default_rng(811); TRK = [("m", .0105), ("w", .0100)] + [(( _g.uniform(-.34, .34), _g.uniform(.05, .14), _g.uniform(.25, .8), _g.uniform(0, 6.3), _g.uniform(.02, .06), _g.uniform(1.1, 2.6), _g.uniform(0, 6.3)), d) for d in (.012, .010, .009, .007)]
def rut(s, l, road):
    h, G = 0 * s, 0 * s
    for i, (q, d) in enumerate(TRK):
        if q == "m": c = np.interp(s, R1s, R1l)
        elif q == "w": c = np.interp(s, R2s, R2l)
        else: a0, a1, w1, p1, a2, w2, p2 = q; c = a0 + a1 * np.sin(w1 * s + p1) + a2 * np.sin(w2 * s + p2)
        x = (l - c) / .027; on = sm((vn(s, 0 * s + 3.1 * i, 3.2, 9., 90 + i) + 1.15) / .9) if i > 1 else sm((vn(s, 0 * s + 3.1 * i, 2.1, 9., 90 + i) + 1.9) / 1.2)
        g = np.exp(-np.abs(x) ** 3.2) * on; lip = np.exp(-((np.abs(l - c) - .043) / .013) ** 2) * on * (.55 + .45 * np.tanh(vn(s, l, .16, .5, 120 + i))); h = np.minimum(h, -d * g) + .38 * d * lip * (g < .2); G = np.maximum(G, g)
    if road is not None:          # two ruts of cars
        for c, d in ((-.78, .034), (.82, .038)):
            c_ = c + .10 * np.sin(s * .21 + c * 5) + .04 * np.sin(s * .83 + c); x = np.abs(l - c_) / .20; g = np.exp(-x ** 3); h = h - d * g * (.65 + .35 * np.tanh(vn(s, 0 * s, 3.0, 9., 140 + int(c > 0)))) * road + .014 * np.exp(-((np.abs(l - c_) - .30) / .07) ** 2) * road * (1 + .5 * vn(s, l, .5, .5, 143)); G = np.maximum(G, .75 * g * road)
    return h, G
# pans that hold water: place, half length, half width, depth
_g = np.random.default_rng(4242); PAN = []
def pans(n, s0, s1, lw, a0, a1, b0, b1, d0, d1, gap, no=()):
    k = 0
    for _ in range(20000):
        s, l, a = _g.uniform(s0, s1), _g.normal(0, lw), _g.uniform(a0, a1)
        if abs(l) > 2.2 * lw or any(x0 < s < x1 for x0, x1 in no) or any((s - q[0]) ** 2 + (1.7 * (l - q[1])) ** 2 < (gap + a + q[2]) ** 2 for q in PAN): continue
        PAN.append((s, l, a, _g.uniform(b0, b1), _g.uniform(d0, d1), _g.integers(1 << 30))); k += 1
        if k == n: break
    print("pans", k, "of", n, flush=True)
_no = ((101, 121.5), (147.5, 173)); pans(52, 15, 243, .26, .18, .46, .10, .23, .012, .028, .60, _no); pans(34, 15, 243, .30, .09, .20, .06, .13, .008, .016, .30, _no)
pans(26, 251, 336, 1.7, .30, 1.10, .20, .55, .025, .055, .55); pans(34, 251, 336, 2.3, .10, .32, .08, .24, .012, .026, .30)
def surface(S, U, wid0, wid1, road):
    """S rows, U columns (-1..1 of half width + .5 m)"""
    ns, nc = len(S), len(U); W = np.where(U[None] > 0, wid0[:, None], wid1[:, None]); L = U[None] * (W + .5); SS_ = np.repeat(S[:, None], nc, 1); s, l, w = SS_.ravel(), L.ravel(), W.ravel(); E = np.abs(l) - w; Q = C.at(s, l); n = len(s)
    inn = np.clip(l, -w + 1e-4, w - 1e-4); pz = np.concatenate([trail_z(s[i:i + 200000], inn[i:i + 200000]) for i in range(0, n, 200000)]); g = np.zeros(n); m = np.nonzero(E > -.02)[0]; chunk = [m[i:i + 8000] for i in range(0, len(m), 8000)]
    gg = np.concatenate([ground(Q[c, :2])[0] for c in chunk]); tt = np.concatenate([trail_only(Q[c, :2]) for c in chunk]); hh = np.concatenate([halfw(trail_s(Q[c, :2])) for c in chunk]); g[m] = gg + .12 * sm((tt - hh) / .6) * (1 - sm((tt - 2.6) / 3.0)); print("base %.0f s" % (time.time() - T0), flush=True)
    pudz = sm((s - 103.6) / 1.6) * (1 - sm((s - 118.6) / 1.6)); ramp = sm((s - (C.S_LIP - C.KICK_L - 1.2)) / .8) * (1 - sm((s - C.S_LIP + .05) / .25)); calm = (1 - pudz * (1 - .85 * sm((pud_d(s, l) - .06) / .35))) * (1 - .9 * ramp * (1 - sm((np.abs(l) - .85) / .25)))
    rd = sm((s - 249) / 5) if road else 0 * s; r, G = rut(s, l, rd); X, Y = Q[:, 0], Q[:, 1]; T_ = 2.0; dsp = bil(DISP, Y / T_ * 512 - .5, X / T_ * 512 - .5)
    lum = .0085 * (1 - .5 * rd) * vn(s, l, .75, .5, 31) + .0050 * vn(s, l, .30, .24, 32) + .0026 * vn(s, l, .12, .10, 33) + .0070 * dsp * (1 - .45 * rd)
    big = .0140 * vn(s, l, 2.1, 1.0, 30) * (1 - .72 * rd) + .0045 * rd * vn(s, l, 1.1, .9, 34)
    z = pz + LIFT + (big + lum * (1 - .55 * G) + r) * calm
    for (ps, pl, a, b, d, sd) in PAN:
        q = np.nonzero((np.abs(s - ps) < 2.4 * a + .15) & (np.abs(l - pl) < 2.4 * b + .15))[0]
        if len(q) == 0: continue
        x, y = (s[q] - ps) / a, (l[q] - pl) / b; f0 = (np.abs(x) ** 2.4 + np.abs(y) ** 2.4) ** (1 / 2.4) - 1 + .20 * vn(s[q], l[q], 1.0 * a + .08, .9 * b + .08, sd % 997); f = f0 + .045 * vn(s[q], l[q], .11, .10, sd % 991)
        i0 = np.argmin((s - ps - .62 * a) ** 2 + (l - pl) ** 2); lev = pz[i0] + LIFT + .3 * big[i0] - .004; t = lev + np.where(f < 0, -d * sm(-f / .55) - .05 * d, .010 * sm(f / .20) + .004) + .0012 * dsp[q] + .0010 * vn(s[q], l[q], .05, .05, 35); k = 1 - sm((f0 - .10) / 1.05); z[q] = z[q] * (1 - k) + t * k
    X_ = np.maximum(E, 0); u = sm(X_ / .26); z = np.where(E > 0, z * (1 - u) + (g + .014 + .35 * lum) * u - .07 * (X_ > .46), z); Zg = z.reshape(ns, nc); print("relief %.0f s" % (time.time() - T0), flush=True)
    return Zg, G.reshape(ns, nc), E.reshape(ns, nc), L
def pud_all(S, L):
    o = np.full(L.shape, 9.0); m = (S > 104.5) & (S < 119.6); o[m] = pud_d(np.repeat(S[m][:, None], L.shape[1], 1).ravel(), L[m].ravel()).reshape(L[m].shape) if m.any() else 0; return o
def floor():
    """forest floor in 6 cm steps beside the trail and along his way through the ferns: duff, humps, hollows"""
    G6 = .06; x0, y0 = lo[0] + 20, lo[1] + 20; nx6, ny6 = int((hi[0] - lo[0] - 40) / G6), int((hi[1] - lo[1] - 40) / G6); pth = np.concatenate([C.at(np.arange(1, C.S[-1] - 1, .25))[:, :2]]); hwp = halfw(np.arange(1, C.S[-1] - 1, .25)) + .5; dp = C.dog[(C.s_d > C.S_A - 2) & (C.s_d < C.S_P + 2)][::4, :2]
    M = np.zeros((nx6, ny6), bool)
    for P, R in ((pth, hwp + 2.4), (dp, np.full(len(dp), 2.6))):
        for (px, py), r in zip(P, R):
            i, j, k = int((px - x0) / G6), int((py - y0) / G6), int(r / G6); a, b = np.ogrid[-k:k + 1, -k:k + 1]; i0, j0 = max(i - k, 0), max(j - k, 0); sl0, sl1 = M[i0:i + k + 1, j0:j + k + 1].shape; M[i0:i + k + 1, j0:j + k + 1] |= (a * a + b * b <= k * k)[:sl0, :sl1]
    i, j = np.nonzero(M); P = np.stack([x0 + i * G6, y0 + j * G6], 1); n = len(P); print("floor points", n, "%.0f s" % (time.time() - T0), flush=True); ch = [np.arange(a, min(a + 16000, n)) for a in range(0, n, 16000)]
    from concurrent.futures import ThreadPoolExecutor as TP
    with TP(6) as ex: g = np.concatenate(list(ex.map(lambda c: ground(P[c])[0], ch))); td = np.concatenate(list(ex.map(lambda c: trail_only(P[c]), ch))); hw_ = np.concatenate(list(ex.map(lambda c: halfw(trail_s(P[c])), ch))); dd = np.concatenate(list(ex.map(lambda c: np.sqrt((((P[c][:, None] - dp[None, ::4]) ** 2).sum(-1)).min(1)), ch)))
    e = td - hw_; x, y = P[:, 0], P[:, 1]; rel = .024 * vn(x, y, 1.1, 1.1, 501) + .013 * vn(x, y, .50, .50, 502) + .0075 * vn(x, y, .24, .24, 503) + .0040 * vn(x, y, .13, .13, 504); soft = sm((e - .30) / .5); z = g + .12 * sm(e / .6) * (1 - sm((e - 2.0) / 3.6)) + .014 + rel * soft + .035 * (1 - sm((dd - .5) / 1.4)) * soft; z -= .075 * (1 - sm((e - .30) / .16))
    np.savez("/root/collie/lib/floor30.npz", x0=x0, y0=y0, g=G6, i=i.astype(np.int32), j=j.astype(np.int32), z=z.astype(np.float32), e=e.astype(np.float32), n=np.array([nx6, ny6])); print("floor done %.0f s" % (time.time() - T0), flush=True)
if __name__ and os.environ["PART"] == "C": floor()
elif __name__:
    sl_x = lambda q, w: np.interp(q, ss, w); k = os.environ["PART"]
    S_, U_, rd = (np.arange(2.0, 250.06, .025), np.linspace(-1, 1, 129), False) if k == "A" else (np.arange(250.0, C.S[-1] - 1.25, .04), np.linspace(-1, 1, 301), True)
    w0, w1 = sl_x(S_, _WR), sl_x(S_, _WL); Zg, G, E, L = surface(S_, U_, w0, w1, rd)
    np.savez("/root/collie/cache/trail30_%s.npz" % k, LIFT=LIFT, PAN=np.array([q[:5] for q in PAN]), S=S_, U=U_, PUD=pud_all(S_, L), WR=w0, WL=w1, Z=Zg, G=G, E=E); print("done %.0f s" % (time.time() - T0), Zg.shape, flush=True)
