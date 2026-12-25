"""ice ceiling, hanging ice, pressure ridge, snow plain, fir, tent"""
from mats import *
RG = .784
def yk(x): return .27 + .10 * np.sin(2.3 * x + .5) + .03 * np.sin(6.1 * x)
def ridge(x, y): d = (y - yk(x)); return np.exp(-(d / .085) ** 2) * (.62 + .55 * fb2(x, y, 3.1, 2, 21))
def ridge2(x, y): d = (x * .8 + y * .6) - .50; return np.exp(-(d / .045) ** 2) * ss(-.62, -.30, y) * (.7 + .5 * fb2(x, y, 4, 2, 22))
def clue_d(x, y):
    c = (CLUE[0] + CLUE[1]) / 2; L = np.linalg.norm(CLUE[1] - CLUE[0]) / 2; u = (x - c[0]) * _cd[0] + (y - c[1]) * _cd[1]; w = (x - c[0]) * _cn[0] + (y - c[1]) * _cn[1]
    return np.hypot(np.abs(np.abs(w) - GAUGE / 2), np.maximum(np.abs(u) - L, 0)), np.hypot(np.maximum(np.abs(w) - GAUGE / 2, 0), np.maximum(np.abs(u) - L, 0))
from mats import _cd, _cn
from lib import _h
def worley(x, y, sc, seed):
    X_, Y_ = x * sc, y * sc; ix, iy = np.floor(X_).astype(np.int64), np.floor(Y_).astype(np.int64); r = np.full(np.shape(x), 9.0)
    with np.errstate(over="ignore"):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): h = _h(ix + a, iy + b, 0 * ix, seed); px, py = ix + a + (h & np.uint32(1023)) / 1023., iy + b + ((h >> np.uint32(10)) & np.uint32(1023)) / 1023.; r = np.minimum(r, (X_ - px) ** 2 + (Y_ - py) ** 2)
    return r
def zb(x, y, fine=True):
    r = .282 - .052 * y / .73 + .020 * fb2(x, y, 2.4, 3, 1) - .085 * np.maximum(ridge(x, y), 0) - .040 * np.maximum(ridge2(x, y), 0)
    d1, d2 = clue_d(x, y); flat = np.exp(-(d2 / .05) ** 2)
    if fine:
        cup = np.abs(fb2(x, y, 9, 3, 2)); wx, wy = x + .012 * fb2(x, y, 11, 2, 8), y + .012 * fb2(x, y, 11, 2, 9); r = r + (.006 * (.5 - cup) - .0105 * np.minimum(worley(wx, wy, 13, 4), 1.1) - .0045 * np.minimum(worley(wx, wy, 31, 6), 1.1) + .0045 + .0055 * fb2(x, y, 34, 5, 3)) * (1 - .8 * flat); w = fb2(x, y, 3, 3, 40); r = r + .010 * np.exp(-(w / .025) ** 2) * (1 - flat)
        r = r + .0065 * np.exp(-(d1 / .0042) ** 2)
        h = np.hypot(x - HOLE[0], y - HOLE[1]); r = r + .045 * (1 - ss(HOLE_R * .8, HOLE_R * 1.15, h))
    return r
_T = {}
def zq(x, y):
    """height of the ceiling at one point, from a table (fast)"""
    if "t" not in _T: g = np.linspace(-.8, .8, 520); a, b = np.meshgrid(g, g, indexing="ij"); _T["t"] = zb(a, b)
    u, v_ = (x + .8) / 1.6 * 519, (y + .8) / 1.6 * 519; i, j = int(np.clip(u, 0, 518)), int(np.clip(v_, 0, 518)); u -= i; v_ -= j; t = _T["t"]; return t[i, j] * (1 - u) * (1 - v_) + t[i + 1, j] * u * (1 - v_) + t[i, j + 1] * (1 - u) * v_ + t[i + 1, j + 1] * u * v_
def zt(x, y, fine=True):
    r = .402 + .010 * fb2(x, y, 2.0, 3, 5) + .012 * (y / .7) + .060 * np.maximum(ridge(x, y), 0) + .020 * np.maximum(ridge2(x, y), 0)
    if fine:
        s = fb2(x * .8 + y * .5, (y * .8 - x * .5) * 3.2, 7, 4, 6); r = r + .0055 * s + .0016 * fb2(x, y, 40, 3, 7); d1, d2 = clue_d(x + .02, y); 
        h = np.hypot(x - HOLE[0], y - HOLE[1]); r = r + .006 * np.exp(-((h - HOLE_R * 1.7) / .010) ** 2) - .03 * (1 - ss(HOLE_R * .8, HOLE_R * 1.2, h))
    return r
def disk(f, nr, nt, rg=RG, pw=1.0):
    a = np.linspace(0, 2 * np.pi, nt, endpoint=False); q = (np.linspace(0, 1, nr) ** pw); R1 = np.full(nt, .72)
    for _ in range(12): z = f(R1 * np.cos(a), R1 * np.sin(a)); R1 = .5 * R1 + .5 * np.sqrt(np.maximum(rg ** 2 - z ** 2, .01))
    x = np.outer(q, R1 * np.cos(a)); y = np.outer(q, R1 * np.sin(a)); z = f(x, y); V = np.stack([x, y, z], -1).reshape(-1, 3); V[-nt:, 2] = np.sign(V[-nt:, 2]) * np.sqrt(np.maximum(rg ** 2 - R1 ** 2, 0)); return V, grid(nr, nt, True), V[-nt:]
def slab(q, size, thick):
    V, F = rbox((size * q.uniform(.6, 1), size * q.uniform(.45, .9), thick), thick * .35, 9)
    for _ in range(5):
        a = q.uniform(0, 6.28); n = np.array([np.cos(a), np.sin(a), q.normal() * .35]); n = unit(n); d = size * q.uniform(.38, .75); V = V - np.maximum(0, V @ n - d)[:, None] * n
    o = q.uniform(0, 50, 3); V = V + norm_of(V, F) * (fbm(V * 45 + o, 4) * .0035 + fbm(V * 14 + o, 2) * .005)[:, None]; return V, F
def icicle(q, L, r0, kind):
    n = int(np.clip(L / .0032, 9, 64)); m = 9 if r0 < .004 else 13; s = np.linspace(0, 1, n) ** .9; ph = q.uniform(0, 6.28, 5)
    pr = np.maximum(1 - s, 0) ** (.62 if kind else .85) * .84 + np.exp(-s * (L / .010 + 4)) * .30; rip = 1 + .07 * np.sin(s * L / .0042 * 2.2 + ph[0]) * (.5 + .5 * np.sin(s * 9 + ph[1]))
    r = r0 * pr * rip; a = np.linspace(0, 2 * np.pi, m, endpoint=False); bx = np.sin(s * 3 + ph[2]) - np.sin(ph[2]); by = np.sin(s * 2.4 + ph[3]) - np.sin(ph[3]); A, S = np.meshgrid(a, s); P = np.stack([np.cos(A), np.sin(A), S * L / r0 * .22], -1)
    k = 1 + (.55 if kind else .30) * fbm(P * 1.5 + q.uniform(0, 99, 3), 3); R_ = r[:, None] * k; b = L * (.05 if kind else .025); V = np.stack([R_ * np.cos(A) + (bx * b)[:, None], R_ * np.sin(A) + (by * b)[:, None], -S * L], -1).reshape(-1, 3)
    V = np.concatenate([V, [[bx[-1] * b, by[-1] * b, -L - r0 * .12]]]); e = (n - 1) * m; j = np.arange(m); return (V, np.concatenate([grid(n, m, True)[:, ::-1], np.stack([e + (j + 1) % m, e + j, np.full(m, e + m), np.full(m, e + m)], -1)])), np.append(S.ravel(), 1.0)
KEEP = []        # (x, y, radius, longest ice allowed there)
def build_ice(c):
    I_ = ice_under(); H = ice_hang(); SN = snow_mat()
    V, F, rim = disk(zb, 330, 1100); o = quads("ice ceiling", V, F, c, I_); x, y = V[:, 0], V[:, 1]; th = np.clip(np.maximum(ridge(x, y), 0) * 1.0 + np.maximum(ridge2(x, y), 0) * .8, 0, 1); q = o.data.attributes.new("thick", "FLOAT", "POINT"); q.data.foreach_set("value", th.astype(np.float32))
    V, F, top = disk(zt, 260, 900); quads("snow plain", V, F[:, ::-1], c, SN)
    nt = 1100; a = np.linspace(0, 2 * np.pi, nt, endpoint=False); ta = np.interp(a, np.linspace(0, 2 * np.pi, 901), np.append(top[:, 2], top[0, 2])); u = np.linspace(0, 1, 26); z = rim[:, 2][None] * (1 - u[:, None]) + ta[None] * u[:, None]; r = np.sqrt(RG ** 2 - z ** 2); V = np.stack([r * np.cos(a), r * np.sin(a), z], -1).reshape(-1, 3)
    o = quads("ice against the glass", V, grid(26, nt, True), c, ice_cut()); q = o.data.attributes.new("v", "FLOAT", "POINT"); q.data.foreach_set("value", np.repeat(u, nt).astype(np.float32))
    w = 1 + .5 * gn(np.stack([np.cos(a) * 9, np.sin(a) * 9, a * 0], -1), 5); P = np.concatenate([rim, rim[:2]]); n = N("wet edge"); quads_ = tub(P, .0016 * np.append(w, w[:2]), 6, False); B().add(quads_).build("wet edge", c, wet(n, glow(n, n("BsdfGlossy", None, Color=(.8, 1, .95), Roughness=.08), (.10, .42, .36), .35)))
    # broken blocks of the pressure ridge, under and over the ice
    q = np.random.default_rng(5); lo = B("thick", "s", "rnd"); hi = B()
    for i in range(330):
        x = q.uniform(-.70, .70); y = yk(x) + q.normal() * .045; r = np.hypot(x, y)
        if r > .66: continue
        size = q.uniform(.012, .042); under = i % 3 > 0; size = size if under or i % 9 == 0 else size * .62; VF = slab(q, size, size * (q.uniform(.16, .32) if under else q.uniform(.10, .22))); M = euler(q.normal() * .75, q.normal() * .75, q.uniform(0, 6.28))
        z = zq(x, y) - q.uniform(-.004, .024) if under else zt(np.array([x]), np.array([y]))[0] + q.uniform(-.006, .012); V = VF[0] @ M.T + (x, y, z)
        if np.linalg.norm(V, axis=1).max() > .775: continue
        (lo if under else hi).add((V, VF[1]), thick=.45, s=.55, rnd=q.random())
    for i in range(70):
        y = q.uniform(-.45, .25); x = (.50 - y * .6) / .8 + q.normal() * .02; size = q.uniform(.008, .022); VF = slab(q, size, size * .28); M = euler(q.normal() * .8, q.normal() * .8, q.uniform(0, 6.28)); under = i % 2; z = (zb if under else zt)(np.array([x]), np.array([y]))[0]; V = VF[0] @ M.T + (x, y, z)
        if np.linalg.norm(V, axis=1).max() < .775: (lo if under else hi).add((V, VF[1]), thick=.35, s=.5, rnd=q.random())
    lo.build("ridge blocks under", c, I_); hi.build("ridge blocks over", c, block_mat())
    # hanging ice
    q = np.random.default_rng(8); b = B("s", "rnd", "a"); done = 0; pts = []
    def one(x, y, L, r0, kind, tilt=.05):
        nonlocal done
        d1, d2 = clue_d(np.array([x]), np.array([y])); 
        if d2[0] < .035: return
        if d2[0] < .09 or (y < -.35 and -.42 < x < -.18): L = min(L, .022); r0 = min(r0, .003)
        for kx, ky, kr, kl in KEEP:
            if (x - kx) ** 2 + (y - ky) ** 2 < kr * kr: L = min(L, kl); r0 = min(r0, .0045)
        if L < .004: return
        z = zq(x, y) + .0065 + r0 * .8; e_ = .0065 + r0 * .8; L = L + e_; r = np.hypot(x, y)
        if r * r + (z - .01) ** 2 > .765 ** 2: return
        VF, s = icicle(q, L, r0, kind); M = euler(q.normal() * tilt, q.normal() * tilt, q.uniform(0, 6.28)); b.add((VF[0] @ M.T + (x, y, z), VF[1]), s=s, rnd=q.random(), a=ss(e_ * .7, e_ + min(L * .38, .030), s * L)); done += 1; pts.append((x, y, z, L))
    n0 = 0
    while n0 < 1150:
        a = q.uniform(0, 6.28); r = np.sqrt(q.random()) * .72; x, y = r * np.cos(a), r * np.sin(a); den = .25 + .75 * ss(-.1, .35, fb2(np.array([x]), np.array([y]), 4.5, 3, 31)[0])
        if q.random() > den: continue
        n0 += 1; L = np.exp(q.normal(np.log(.030), .68)); front = ss(-.62, -.35, y); L = min(L, .15) * (.45 + .55 * front); one(x, y, L, np.clip(L * q.uniform(.09, .19), .0016, .0110), 0)
    for i in range(22):                                      # curtains of grown together ice
        a = q.uniform(-1.4, 3.6); r = q.uniform(.10, .64); x0, y0 = r * np.cos(a) + .03, r * np.sin(a) * .85; ang = q.uniform(0, 3.14); cv = q.normal() * 6; Lc = q.uniform(.05, .15); n = int(Lc / .0052); hL = q.uniform(.035, .10) * (.4 + .6 * ss(-.55, -.15, y0)); o1 = q.uniform(0, 50)
        for j in range(n): u = (j / n - .5) * Lc; aa = ang + cv * u; L = hL * (1 - (2 * j / n - 1) ** 4) * (.62 + .9 * float(fbm(np.array([[u * 60 + o1, 1.3, .7]]), 2)[0]) + .25 * (j % 5 == 0)); one(x0 + u * np.cos(aa), y0 + u * np.sin(aa), max(L, .006), q.uniform(.0040, .0062), 0, .025)
    for i in range(46):                                      # large ones
        a = q.uniform(-.9, 2.6); r = q.uniform(.12, .66); x, y = r * np.cos(a) + .05, r * np.sin(a) * .9; L = q.uniform(.10, .24) * (.5 + .5 * ss(-.55, -.15, y)); one(x, y, L, q.uniform(.0075, .0150), i % 2, .035)
        for _ in range(q.integers(4, 9)): l2 = L * q.uniform(.12, .55); one(x + q.normal() * .013, y + q.normal() * .013, l2, np.clip(l2 * .09, .0016, .007), 0)
    for x, y, L in ((.30, .10, .36), (.50, .02, .30), (.17, .20, .27), (.60, .22, .33), (.41, .33, .42), (.02, .38, .30), (-.20, .33, .26), (-.52, .22, .30)): one(x, y, L, .0095, 1, .03)
    print("hanging ice pieces", done); b.build("hanging ice", c, H); np.save("/root/work/christmas/w_ice/ice_pts.npy", np.array(pts))
def fir(c, x, y, h=.150):
    q = np.random.default_rng(4); z0 = float(zt(np.array([x]), np.array([y]))[0]); b = B("rnd", "h"); up = np.array([0, 0, 1.0]); lean = np.array([.05, .02, 0])
    zz = np.linspace(-.106, h, 26); P = np.stack([x + lean[0] * zz + .0022 * np.sin(zz * 40), y + lean[1] * zz, z0 + zz], -1); r = np.interp(zz, [-.106, -.09, 0, h], [.0072, .0066, .0050, .0007]); b.add(tub(P, r, 10), 0, rnd=.5)
    N1, N2, S1, S2 = [], [], [], []; zl = np.arange(.020, h * .98, .0062)
    for z in zl + q.normal(size=len(zl)) * .0018:
        k = np.clip(1 - z / h, 0, 1); L = (.066 * k ** .80 + .005); m = int(4 + 3 * k)
        for a in np.linspace(0, 6.28, m, endpoint=False) + q.uniform(0, 6) + q.normal(size=m) * .25:
            L1 = L * q.uniform(.55, 1.12); s = np.linspace(0, 1, 10); d = np.array([np.cos(a), np.sin(a), 0]); B0 = np.array([x + lean[0] * z, y + lean[1] * z, z0 + z]); dr_ = q.uniform(.34, .62) * (.55 + .6 * k); Q = B0 + np.outer(s * L1, d) + np.outer(L1 * (-dr_ * s + (dr_ * .72) * s ** 2.6 + .10 * (1 - k) * s), up); Q = Q + np.outer(np.sin(s * 5 + a * 3) * s * L1 * .05, [-d[1], d[0], 0]); b.add(tub(Q, np.linspace(.0013, .0004, 10), 5), 0, rnd=q.random()); tw = [(Q, 1.0)]
            for sd in (-1, 1):
                for u in np.arange(.18, .97, .10): p = Q[int(u * 9)]; dd = unit(d * .8 + sd * np.array([-d[1], d[0], 0]) * q.uniform(.5, .95) - up * q.uniform(.05, .35)); l_ = L1 * .46 * (1.08 - u) * q.uniform(.7, 1.2); tt = np.linspace(0, 1, 5); tw.append((p + np.outer(tt * l_, dd) + np.outer(tt ** 2 * l_ * .16, up), .8))
            for i_, (T, w) in enumerate(tw):
                n = max(6, int(np.linalg.norm(T[-1] - T[0]) / .00040)); u = q.random(n) * (len(T) - 1); i = np.minimum(u.astype(int), len(T) - 2); p = T[i] + (T[i + 1] - T[i]) * (u - i)[:, None]; t = unit(T[i + 1] - T[i]); rad = unit(q.normal(size=(n, 3)) + (0, 0, .4)); rad = unit(rad - t * (rad * t).sum(1)[:, None]); dr = unit(t * .85 + rad); N1.append(p); N2.append(dr * q.uniform(.0038, .0066, n)[:, None])
                if q.random() < (.72 if i_ == 0 else .42): o_ = int(q.integers(0, 2)) if len(T) > 6 else 0; S1.append(T[o_:]); S2.append(w)
    p = np.concatenate(N1); d = np.concatenate(N2); w = unit(np.cross(d, q.normal(size=d.shape))) * .00042; n = len(p); V = np.concatenate([p - w, p + w, p + d]); b.add((V, np.stack([np.arange(n), np.arange(n) + n, np.arange(n) + 2 * n], -1)), 1, rnd=np.tile(q.random(n), 3))
    sn = B(); nz = lambda V, F: F[(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2] * sgn) > -2e-7]
    VF = tub(np.array([[0, 0, 0], [.01, 0, 0], [.02, 0, 0]]), .003, 7); c_ = np.cross(VF[0][VF[1][:14, 1]] - VF[0][VF[1][:14, 0]], VF[0][VF[1][:14, 2]] - VF[0][VF[1][:14, 0]]); sgn = np.sign((c_[:, 2] * (VF[0][VF[1][:14]].mean(1)[:, 2])).sum())
    for T, w in zip(S1, S2):
        L = np.linalg.norm(T[-1] - T[0]); k = len(T); s = np.linspace(0, 1, k); VF = tub(T + (0, 0, .0016), np.maximum(q.uniform(.0030, .0062) * np.sin(np.clip(s * 1.0 + .10, 0, 1) * np.pi) ** .6 * min(1, L / .02) * (1 + .5 * np.sin(s * 9 + q.uniform(0, 6))), .0002), 7); V = VF[0]; V = V + (norm_of(V, VF[1]) * (fbm(V * 260, 2) * .0012)[:, None]); V[:, 2] = np.where(V[:, 2] > np.interp(np.arange(len(V)) / 7, np.arange(k), T[:, 2]) + .0016, V[:, 2], V[:, 2] * .35 + .65 * (np.interp(np.arange(len(V)) / 7, np.arange(k), T[:, 2]) + .0012)); sn.add((V, nz(V, VF[1])))
    V, F = sph((.030, .028, .007), 30, 12); V = V * (1 + .3 * fbm(V * 60, 3)[:, None]); sn.add((V + (x, y, z0), F)); sn.build("fir snow", c, snow_mat("fir snow"))
    q = np.random.default_rng(21)
    def root(P0, d, L, r, dep):                                 # roots under the ice
        n = 14; P = [P0]; d = np.array(d, float)
        for i in range(n): d = unit(d + q.normal(size=3) * .22 + (0, 0, -.13)); p_ = P[-1] + d * L / n; p_[2] = min(p_[2], zq(p_[0], p_[1]) - .006 - .010 * min(i / 5, 1)) if i > 1 else p_[2]; P.append(p_)
        P = np.array(P); b.add(tub(P, np.linspace(r, r * .25, n + 1), 6), 2, rnd=q.random(), h=0)
        if dep:
            for i in range(3, n + 1, 2 if dep > 1 else 3): root(P[i], unit(d * .4 + q.normal(size=3) * .8), L * q.uniform(.25, .5), r * .45, dep - 1)
    B0 = P[0] + 0; b.add((rock(3, .014, 20, 14, 5, .5)[0] * (1.1, 1.1, .8) + B0 + (0, 0, .004), rock(3, .014, 20, 14, 5, .5)[1]), 2, rnd=.2)
    for a in np.linspace(0, 6.28, 11, endpoint=False): root(B0 + np.array([np.cos(a), np.sin(a), -.2]) * .008, (np.cos(a), np.sin(a), q.uniform(-1.9, -.55)), q.uniform(.05, .10), .0026, 2)
    n = N("fir needles"); r = attr(n, "rnd"); cc = n.ramp(r, [(0, (.030, .085, .040)), (1, (.11, .22, .085))]); nd = off(n.out(n("MixShader", None, Fac=.2, i1=n("BsdfPrincipled", None, Base_Color=cc, Roughness=.42), i2=glow(n, n("BsdfTranslucent", None, Color=cc), cc, .55))))
    b.build("frozen fir", c, [plain("fir bark", (.10, .065, .04), .85, dry=True), nd, plain("fir roots", (.42, .29, .17), .8, dirt=.35)])
def plain_life(c):
    """camp on the ice over the fishing hole"""
    q = np.random.default_rng(6); x0, y0 = HOLE; z = lambda x, y: float(zt(np.array([x]), np.array([y]))[0]); b = B("rnd", "h"); T0 = np.array([x0 - .075, y0 + .055, 0]); T0[2] = z(T0[0], T0[1]) - .002; M = euler(0, 0, -.55)
    L, wd, h = .036, .026, .044; n, m = 26, 21; s = np.linspace(-1, 1, n); t = np.linspace(-1, 1, m); S, T = np.meshgrid(s, t, indexing="ij"); prof = 1 - np.abs(T) ** .92; sag = .0035 * np.cos(S * np.pi / 2) * prof; V = np.stack([S * L * (1 + .06 * (1 - prof)), T * wd, prof * h - sag + .0006 * np.sin(S * 14 + T * 5)], -1).reshape(-1, 3); b.add((V @ M.T + T0, grid(n, m)), 0, rnd=.5)
    for sx in (-1, 1):                                          # ends of the tent, front one open
        for sg in (-1, 1): e = np.array([[sx * L * .99, 0, h * .99], [sx * L * 1.02, sg * wd * .99, 0], [sx * L * (1.05 if sx < 0 else 1.32), sg * (.0 if sx < 0 else wd * .72), 0], [sx * L * 1.0, 0, h * .97]]); b.add((e @ M.T + T0, [[0, 1, 2, 3]]), 0, rnd=.3)
    for sx in (-1, 1): b.add(tub(np.array([[sx * L * 1.02, 0, -.004], [sx * L * 1.02, 0, h * 1.10]]) @ M.T + T0, .0009, 6), 1)
    for sx in (-1, 1):
        for sg in (-1, 1): p = np.array([[sx * L * .98, sg * wd * .3, h * .7], [sx * L * 1.25, sg * wd * 1.7, 0]]) @ M.T + T0; p[1, 2] = z(p[1, 0], p[1, 1]); b.add(tub(p, .00035, 4), 1); b.add(tub(np.array([p[1] + (0, 0, .004), p[1] - (0, 0, .004)]), .0007, 5), 1)
    fp = np.array([x0 - .135, y0 + .02, 0]); fp[2] = z(fp[0], fp[1]); b.add(tub(np.array([fp - (0, 0, .01), fp + (0, 0, .075)]), .0010, 7), 1); u, w = np.meshgrid(np.linspace(0, 1, 18), np.linspace(0, 1, 7), indexing="ij"); V = np.stack([u * -.030, u * .008, .073 - w * .017 * (1 - .0 * u)], -1).reshape(-1, 3) + fp; b.add((V, grid(18, 7)), 2, h=u.ravel(), rnd=.4)
    for i, (dx, a) in enumerate(((.035, .10), (.0405, -.06))):   # skis standing in the snow
        p = np.array([x0 + dx + .02, y0 + .085, 0]); p[2] = z(p[0], p[1]); s = np.linspace(-.008, .056, 16); Q = p + np.stack([s * a, 0 * s, s], -1); Q[-4:, 1] += np.array([.0005, .0018, .004, .007]); V, F = tub(Q, 1.0, 6); C = np.repeat(Q, 6, 0); C = np.concatenate([C, Q[:1], Q[-1:]]); b.add((C + (V - C) * (.0016, .0005, .0005), F), 3, rnd=i)
    for i, (dx, dy) in enumerate(((.060, .015), (.082, -.012), (.052, -.045))):   # sleeping dogs, noses under their tails
        a = np.linspace(0, 5.2, 24); p = np.array([x0 + dx, y0 + dy, 0]); p[2] = z(p[0], p[1]) + .0025; Q = p + np.stack([.0062 * np.cos(a + i) * 1.15, .0062 * np.sin(a + i), .0012 * np.sin(a / 5.2 * np.pi)], -1); r = np.interp(a, [0, .5, 1.2, 3.2, 4.0, 5.2], [.0022, .0036, .0046, .0050, .0026, .0014]); VF = tub(Q, r, 12); V = VF[0] + norm_of(*VF) * (fbm(VF[0] * 700, 2) * .0007)[:, None]; b.add((V, VF[1]), 4, rnd=i / 3)
        for e in (-1, 1): b.add((np.array([[-.0009, 0, 0], [.0009, 0, 0], [0, .0009, 0], [0, 0, .0026]]) + Q[1] + (.0012 * e, 0, r[1] * .8), [[0, 1, 3], [1, 2, 3], [2, 0, 3]]), 4, rnd=i / 3)
    lp = np.array([x0 - .030, y0 + .030, 0]); lp[2] = z(lp[0], lp[1]); b.add((rev([(0, .0032), (.0014, .0034), (.0016, .0026), (.0064, .0026), (.0068, .0030), (.0088, .0010), (.0096, .0008)], 12, "z")[0] + lp, rev([(0, 1)] * 7, 12, "z")[1]), 5); a = np.linspace(0, np.pi, 9); b.add(tub(lp + np.stack([.0028 * np.cos(a), 0 * a, .0088 + .0032 * np.sin(a)], -1), .0003, 4), 1)
    b.add((rbox((.0075, .005, .0045), .0008, 3)[0] @ euler(0, 0, .5).T + lp + (.02, .028, .004), rbox((1, 1, 1), .1, 3)[1]), 3, rnd=.5); st = lp + (.021, .026, .0092); b.add((rev([(0, .0015), (.0022, .0016), (.0022, .0012), (.0006, .0011)], 10, "z")[0] + st, rev([(0, 1)] * 4, 10, "z")[1]), 2)
    k = 46; a = np.linspace(0, 1, k); fx = x0 + .02 + a * .40 + .01 * np.sin(a * 9); fy = y0 - .02 + a * .36
    for i in range(k): 
        if i % 2 or np.hypot(fx[i], fy[i]) > .6: continue
    n = N("tent cloth"); P = n("TexCoord").outputs["Object"]; f = noise(n, P, 90, 5); cl = mixc(n, f, (.42, .26, .12), (.62, .42, .22)); tent = off(n.out(n("MixShader", None, Fac=.45, i1=n("BsdfDiffuse", None, Color=cl), i2=n("BsdfTranslucent", None, Color=cl))))
    lam, _ = emit("camp lantern glass", (1.0, .50, .16), 14, True); o = b.build("camp", c, [tent, plain("camp wood", (.16, .10, .055), .7, dry=True), plain("flag red", (.42, .02, .02), .7, dry=True), plain("skis", (.13, .055, .025), .4, dry=True), plain("dog fur", (.20, .17, .15), .9, dry=True, dirt=.4), lam])
    g = GN("flag in the wind"); h_ = g.attr("h"); t = g.time; on = h_ * 1.0; g.offset(on * (t * 2.3).sin() * .002, on * ((t * 4.1 - h_ * 6.0).sin() * .0055 + (t * 2.7 - h_ * 3.0).sin() * .003), on * ((t * 3.3 - h_ * 4.0).sin() * .0022 - on * .004)); g.on(o)
    lamp("camp lantern", c, tuple(lp + (0, 0, .012)), .020, WARM, .003); lamp("tent light", c, tuple(T0 + np.array([.004, 0, .020])), .035, WARM, .004)
    # fishing line with a red glass ball
    zz = np.linspace(.40, .035, 40); P = np.stack([np.full(40, x0), np.full(40, y0), zz], -1); fl = B("h", "ph", "amp"); hh = np.clip((.27 - zz) / .235, 0, 1); V, F = tub(P, .00055, 5, False); fl.add((V, F), 0, h=np.repeat(hh, 5), ph=1.0, amp=.011)
    fl.add((sph(.0092, 28, 18)[0] + (x0, y0, .020), sph(1, 28, 18)[1]), 1, h=1, ph=1.0, amp=.011); fl.add((rev([(.0, .0028), (.0026, .0027), (.0032, .0016)], 12, "z")[0] + (x0, y0, .0285), rev([(0, 1)] * 3, 12, "z")[1]), 2, h=1, ph=1.0, amp=.011)
    return fl.build("fishing line", c, [plain("line", (.55, .50, .42), .6), plain("red glass ball", (.55, .008, .010), .22, metal=.55, dirt=.1, Coat_Weight=1.0), G_["brass"]])
