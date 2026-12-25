"""the still parts of the gingerbread town, each piece in its own process: python3 static.py [name ...] writes static/<bag>.npz. town() facts (places, heights) are used by build.py too"""
import sys, os, time as tmod; sys.path[:0] = ["/root/work/christmas/w_ginger", "/root/work/christmas/common"]; T0_ = tmod.time()
from law import *
from parts import *
from geo import T
import geo, zlib, functools, multiprocessing as mp
RG = .7852
say = lambda *a: print(f"[{tmod.time() - T0_:5.1f}]", *a, flush=True)
# ================================================================ the hill
sp = lambda x, w=.035: w * np.logaddexp(0, x / w)
def h0(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); z = -.380 + .640 * (sp(y + .345) - sp(y - .125)); z = z + .060 * S(.28, .72, np.abs(x)) * S(-.40, .30, y) + .15 * S(.30, .74, y) + .020 * S(-.54, -.36, y) * pn(np.stack([x.ravel(), y.ravel()], 1), 4.2, 5).reshape(x.shape); return z
def pdist(x, y, P):
    """distance to a line, position along it and the nearest point"""
    P = np.asarray(P, float); Q = np.stack([x, y], -1); d = np.full(x.shape, 1e9); near = np.zeros(Q.shape); al = np.zeros(x.shape); sd = np.zeros(x.shape); L = 0
    for a, b in zip(P[:-1], P[1:]):
        ab = b - a; l = np.linalg.norm(ab); w = Q - a; t = np.clip((w @ ab) / (l * l), 0, 1); q = a + t[..., None] * ab; e = np.linalg.norm(Q - q, axis=-1); m = e < d; d = np.where(m, e, d); near[m] = q[m]; al = np.where(m, L + t * l, al); sd = np.where(m, np.sign(ab[0] * w[..., 1] - ab[1] * w[..., 0]), sd); L += l
    return d, al, near, sd
def curve(P, n=14):
    P = np.asarray(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = P[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3))
    return np.array(o + [P[-2]])
CH, CHA, CHS = np.array([.028, .052]), math.radians(-37), 1.20                    # church: middle of the tower front, turn, size
cdir = np.array([-math.sin(CHA), math.cos(CHA)])
STREET = curve([(.020, .042), (-.016, -.006), (-.030, -.085), (.012, -.18), (.042, -.27), (.018, -.36), (-.022, -.45), (-.010, -.56), (.030, -.72)])
LANE = curve([(-.018, -.445), (.06, -.462), (.146, -.468), (.235, -.445), (.315, -.405)]); LANE2 = curve([(-.030, -.085), (-.10, -.075), (-.19, -.10), (-.30, -.07), (-.42, -.115)]); LANE3 = curve([(.04, -.25), (.12, -.185), (.24, -.175), (.36, -.165), (.48, -.20)])
CREEK = curve([(.165, -.335), (.158, -.39), (.146, -.47), (.128, -.58), (.135, -.74)]); POND = (-.315, -.475, .185, .108); SQ = (-.165, -.165, .105)
# houses: x, y, turn (0 looks at us), w, l, wall, roof angle, style, extras
P_H = [
 (.355, -.285, -.42, .175, .135, .088, .80, "snow", dict(deco=2, name="bakery")), (-.505, -.235, .55, .125, .115, .072, .92, "almond", dict(porch=True, deco=2, dcol=(.30, .020, .018))), (.200, -.085, -.30, .112, .110, .080, .95, "biscuit", dict(deco=2, dcol=(.045, .14, .075), porch=True)),
 (.505, -.120, -.62, .120, .115, .074, .90, "almond", dict(deco=1, timber=True)), (-.148, .040, .22, .102, .100, .078, 1.0, "choc", dict(deco=2, dcol=(.33, .10, .025))), (-.455, -.010, .42, .118, .110, .078, .85, "snow", dict(deco=2, timber=True)), (-.615, -.075, .75, .105, .100, .068, .90, "choc", dict(deco=1)),
 (.395, .040, -.35, .108, .105, .078, .98, "snow", dict(deco=2, dcol=(.055, .11, .19))), (.590, .055, -.70, .105, .100, .070, .90, "biscuit", dict(deco=1)), (-.300, .175, .25, .100, .098, .074, .95, "biscuit", dict(deco=1, dcol=(.26, .020, .016))), (-.520, .175, .45, .100, .095, .070, .92, "snow", dict(deco=1)),
 (.330, .225, -.30, .096, .092, .072, 1.0, "almond", dict(deco=1)), (.505, .230, -.45, .092, .090, .066, .95, "snow", dict(deco=1)), (-.145, .225, .12, .094, .090, .076, 1.05, "snow", dict(deco=1)), (.625, -.235, -.85, .082, .080, .054, .92, "snow", dict(deco=1))]
CLK = (-.300, -.005)
PLOTS = [(x, y, max(w, l) * .66, None) for x, y, a, w, l, *_ in P_H] + [(*(CH + cdir * q), .135, -.078) for q in (.03, .13, .24, .36)] + [(*CLK, .055, None), (*SQ, None)]
FAR = []; r_ = np.random.default_rng(4)
for _ in range(900):
    x, y = r_.uniform(-.7, .7), r_.uniform(.29, .68)
    if math.hypot(x, y) > .665 or any(math.hypot(x - q[0], y - q[1]) < .115 for q in FAR) or any(math.hypot(x - q[0], y - q[1]) < q[2] + .055 for q in PLOTS): continue
    FAR.append((x, y)); 
    if len(FAR) >= 19: break
say("far houses", len(FAR)); PLOTS += [(x, y, .05, None) for x, y in FAR]
_lev = [(x, y, r, float(h0(np.array([x]), np.array([y]))[0]) - .004 if z is None else z) for x, y, r, z in PLOTS]
CLUE = (np.array([(.030, -.345), (.036, -.295), (.031, -.245), (.018, -.200), (.004, -.160)]), .0215)
FEET = []
def height(x, y, full=False):
    x = np.asarray(x, float); y = np.asarray(y, float); z = h0(x, y); XY = np.stack([x.ravel(), y.ravel()], 1); nz = lambda f, k: pn(XY, f, k).reshape(x.shape)
    for px, py, r, lz in _lev: w = S(r + .050, r + .002, np.hypot(x - px, y - py)); z = z * (1 - w) + lz * w
    z = z + .0042 * nz(22, 1) + .0020 * nz(60, 2) + .0014 * nz(140, 3) + .0050 * S(.25, .6, nz(9, 31)) * nz(34, 32); st = np.zeros(x.shape); crumbs = np.zeros(x.shape)
    for P, hw_ in ((LANE2, .024), (LANE3, .024), (LANE, .024), (STREET, .040)):
        d, al, q, sd = pdist(x, y, P); lv = h0(q[..., 0], q[..., 1])
        for px, py, r, lz in _lev: w = S(r + .055, r - .002, np.hypot(q[..., 0] - px, q[..., 1] - py)); lv = lv * (1 - w) + lz * w
        dn = d + .004 * nz(40, 9); w = S(hw_ + .020, hw_ - .004, dn); z = z * (1 - w) + (lv - .005 + .0012 * nz(75, 4) + .0006 * nz(190, 6)) * w + .0062 * np.exp(-((dn - hw_ - .009) / .0065) ** 2) * (1 + .5 * nz(50, 7)); st = np.maximum(st, S(hw_ + .006, hw_ - .008, dn))
    d, al, q, sd = pdist(x, y, CREEK); w = S(.036, .014, d + .005 * nz(35, 11)); z = np.where(w > 0, z * (1 - w) + np.minimum(z, -.404 - .010 * S(-.45, -.70, y)) * w, z)
    px, py, a, b = POND; ro = np.sqrt(((x - px) / a) ** 2 + ((y - py) / b) ** 2) + .05 * nz(16, 12); w = S(1.22, .98, ro); z = z * (1 - w) - .400 * w
    if full:
        d, al, q, sd = pdist(x, y, CLUE[0]); Lc = np.linalg.norm(np.diff(CLUE[0], axis=0), axis=1).sum(); e = S(0, .014, al) * S(Lc, Lc - .014, al) * (d < .05)
        g = np.exp(-(np.abs(d - CLUE[1]) / .0042) ** 4); crumbs = np.maximum(crumbs, e * np.exp(-(np.abs(d - CLUE[1]) / .0046) ** 4) * (.95 + .3 * nz(130, 23))); z = z + e * (-.0100 * g + .0034 * np.exp(-((d - CLUE[1] - .0066) / .0024) ** 2) + .0018 * np.exp(-((d - CLUE[1] + .0066) / .0024) ** 2))
        for fx, fy, fr in FEET: m = (np.abs(x - fx) < .012) & (np.abs(y - fy) < .012); z = np.where(m, z - .0030 * np.exp(-((np.hypot(x - fx, y - fy) / fr) ** 4)) + .0009 * np.exp(-(((np.hypot(x - fx, y - fy) - fr * 1.4) / (fr * .4)) ** 2)), z)
        for hx, hy, ha, hw2, hl in HB: c_, s_ = math.cos(ha), math.sin(ha); u = (x - hx) * c_ + (y - hy) * s_; v = -(x - hx) * s_ + (y - hy) * c_; dd = np.hypot(np.maximum(np.abs(u) - hw2 / 2, 0), np.maximum(np.abs(v) - hl / 2, 0)); m = (dd < .06); z = np.where(m, z + .0075 * np.exp(-dd / .009) * (1 - .8 * st), z); crumbs = np.where(m, np.maximum(crumbs, .55 * np.exp(-dd / .011) * S(.0, .5, nz(120, 21) + .15)), crumbs)
        return z, st, crumbs
    return z
Z = lambda x, y: float(height(np.array([x], float), np.array([y], float))[0])
HB = [(x, y, a, w, l) for x, y, a, w, l, *_ in P_H] + [(*(CH + cdir * .235), CHA, .20, .33), (*CLK, .18, .075, .075)]
def trail(P, step=.0125, w=.0042):
    P = resample(curve(P, 8), step); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    for i, (p, q) in enumerate(zip(P, t)): sg = 1 if i % 2 else -1; FEET.append((p[0] - q[1] * w * sg, p[1] + q[0] * w * sg, .0029))
trail([(-.165, -.36), (-.115, -.30), (-.12, -.25), (-.15, -.215)]); trail([(.30, -.385), (.245, -.335), (.17, -.29), (.10, -.24)]); trail([(-.10, -.12), (-.105, -.06), (-.118, -.02)]); trail([(-.44, -.34), (-.46, -.31), (-.475, -.30)]); trail([(.21, -.16), (.16, -.20), (.10, -.215)])
def rim(th):
    """radius on the ground plan where the ground meets the glass"""
    r = np.full(th.shape, .70)
    for _ in range(14): z = height(r * np.cos(th), r * np.sin(th)); r = .5 * r + .5 * np.sqrt(np.maximum(RG ** 2 - z ** 2, .05))
    return r
HP = None
def _row(a): return height(a[0], a[1], True)
def ground(n=575):
    g = np.linspace(-1, 1, n); a, b = np.meshgrid(g, g); m = np.abs(a) > np.abs(b); r = np.where(m, a, b); th = np.where(m, np.pi / 4 * b / np.where(a == 0, 1, a), np.pi / 2 - np.pi / 4 * a / np.where(b == 0, 1, b)); u, v = r * np.cos(th), r * np.sin(th); ang = np.arctan2(v, u)
    tab = np.linspace(-np.pi, np.pi, 1441); R_ = np.interp(ang, tab, rim(tab)); x, y = u * R_, v * R_; z, st, cr = HP(x, y) if HP else height(x, y, True); lim = np.sqrt(np.maximum(RG ** 2 - x * x - y * y, 0)); rr = np.hypot(u, v); z = np.where(rr > .995, np.clip(z, -lim, lim), z)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"); q = i * n + j; F = np.stack([q, q + 1, q + n + 1, q + n], -1).reshape(-1, 4); V = np.stack([x, y, z], -1).reshape(-1, 3); k = B("sugar"); k.add(V, F, st.ravel(), cr.ravel()); return rim
TASKS = {}
def task(f): TASKS[f.__name__] = f; return f
def cake(nt=1080, nv=220):
    """the hill cut through where it lies against the glass: open crumb, brown skins, cream squeezed against the glass"""
    q = int(nt * .87); fr = np.linspace(-1.80, 1.80, q); bk = np.linspace(1.80, 2 * np.pi - 1.80, nt - q + 2)[1:]; th = -np.pi / 2 + np.r_[fr, bk]; nt = len(th); rr = rim(th); zt = -np.sqrt(np.maximum(RG ** 2 - rr ** 2, 0)); zt = np.where(height(rr * np.cos(th), rr * np.sin(th)) > 0, -zt, zt); f = np.linspace(0, 1, nv) ** 1.12; lat0 = np.arcsin(np.clip(zt / RG, -1, 1)); kq = np.exp(-np.linspace(-2.6, 2.6, 121) ** 2); ls_ = np.convolve(np.pad(lat0, 60, mode='wrap'), kq / kq.sum(), 'valid'); lat = ls_[None, :] * (1 - f[:, None]) + (-np.pi / 2 + .02) * f[:, None] + (lat0 - ls_)[None, :] * (1 - f[:, None]) ** 14; TH = np.broadcast_to(th, lat.shape)      # a notch at the top fades out quickly below
    D = np.stack([np.cos(lat) * np.cos(TH), np.cos(lat) * np.sin(TH), np.sin(lat)], -1).reshape(-1, 3); z = D[:, 2] * RG; st_ = D * [1, 1, 5.0]; zz = z + .0075 * pn(D, 3.0, 31) + .0050 * pn(D, 9, 32) + .0026 * pn(st_, 16, 33) + .0014 * pn(st_, 47, 34)
    lay = [(9, "s"), (-.4085, "p"), (-.470, "j"), (-.4765, "c"), (-.500, "p"), (-.562, "h"), (-.584, "d"), (-.640, "c"), (-.662, "p"), (-.722, "h")]; wt = {k: np.zeros(len(z)) for k in "scpjhd"}
    cs = np.stack([np.cos(th), np.sin(th)], 1); thick = .021 + .013 * pn(cs, 5, 61) + .010 * pn(cs, 17, 62) + .005 * pn(cs, 52, 63); zr_ = np.broadcast_to(zt - np.maximum(thick, .007), lat.shape).reshape(-1); top0 = zr_; lay[1] = (top0, "p"); crust = np.zeros(len(z))
    for i, (top, k) in enumerate(lay):
        lo = lay[i + 1][0] if i + 1 < len(lay) else -9; wt[k] += S(top + .0012, top - .0012, zz) * (1 - S(lo + .0012, lo - .0012, zz))
        if k == "p":
            for b_, sg, w_ in ((top, 1, .0034), (lo, -1, .0050)): crust = np.maximum(crust, S(w_, w_ * .35, np.abs(zz - b_ + sg * w_ * .6)) * (.35 + .65 * S(-.35, .25, pn(D, 14, 64 + i))))
    for c_, hw_, k2 in ((-.330, .0095, "c"), (-.3435, .0030, "j"), (-.236, .0100, "c"), (-.2500, .0035, "h"), (-.120, .0095, "c"), (.0, .010, "c")):
        hw = hw_ * (1 + .35 * pn(D, 11, 66)); g_ = S(hw + .0012, hw - .0012, np.abs(zz - c_)) * S(.006, .012, top0 - zz); [wt.__setitem__(q_, wt[q_] * (1 - g_)) for q_ in wt]; wt[k2] = wt[k2] + g_; crust = np.maximum(crust * (1 - g_), S(.0040, .0014, np.abs(np.abs(zz - c_) - hw - .0022)) * .8 * S(.012, .02, top0 - zz))
    # air holes: round pits of every size, a little flattened
    r = np.random.default_rng(811); P3 = D.reshape(-1, 3) * RG; m = 13000; t_ = r.uniform(-1.85, 1.85, m) - np.pi / 2; sl = r.uniform(-1, .25, m); cl = np.sqrt(1 - sl ** 2); C = np.c_[cl * np.cos(t_), cl * np.sin(t_), sl] * RG; rad = np.clip(np.exp(r.normal(math.log(.0046), .38, m)), .0036, .0110); G3 = P3.reshape(nv, nt, 3); pt = np.zeros((nv, nt)); la = np.arcsin(sl); th0 = -np.pi / 2 - 1.80
    for t0, l0, c0, r0 in zip(t_, la, C, rad):
        j0, j1 = np.searchsorted(th, (t0 - r0 / (RG * math.cos(l0) + 1e-3), t0 + r0 / (RG * math.cos(l0) + 1e-3))); j0, j1 = max(j0 - 1, 0), min(j1 + 1, nt)
        if j1 - j0 < 2: continue
        jm = (j0 + j1) // 2; i0, i1 = np.searchsorted(-lat[:, jm], (-l0 - 1.6 * r0 / RG, -l0 + 1.6 * r0 / RG)); i0, i1 = max(int(i0) - 3, 0), min(int(i1) + 3, nv)
        if i1 - i0 < 7: continue
        pass; d2 = (((G3[i0:i1, j0:j1] - c0) * (1, 1, 1.35)) ** 2).sum(-1); np.maximum(pt[i0:i1, j0:j1], np.sqrt(np.maximum(r0 * r0 - d2, 0)), out=pt[i0:i1, j0:j1])
    pit = pt.reshape(-1); rag = np.abs(pn(D, 62, 41)) + .5 * np.abs(pn(D, 95, 42))
    sm = S(.10, .45, pn(D * [1, 1, 2.2], 7, 48)); lump = np.maximum(pn(D, 26, 44), 0)      # where cream is pressed flat against the glass
    dep = wt["p"] * (.0028 + .62 * pit + .0010 * rag + .0010 * pn(D, 12, 43)) + wt["d"] * (.0034 + .75 * pit + .0030 * rag) + wt["c"] * (1 - sm) * (.0018 + .0034 * lump) + wt["h"] * (.0010 + .0018 * lump) + wt["s"] * (.0004 + .0026 * np.maximum(pn(D, 45, 46), 0) + .0046 * S(.10, .5, pn(D, 26, 47)) + .0012 * rag) + wt["j"] * .0003
    V = D * (RG - .0006 - np.clip(dep, 0, .015))[:, None]; i, j = np.meshgrid(np.arange(nv - 1), np.arange(nt - 1), indexing="ij"); q = i * nt + j; k = Bag("cake"); k.add(V, np.stack([q, q + nt, q + nt + 1, q + 1], -1).reshape(-1, 4), np.clip(wt["d"] + crust * wt["p"] * .62, 0, 1), wt["j"] - wt["s"], np.stack([wt["p"] + wt["d"], wt["c"] + wt["s"], wt["h"]], 1))
    # crumbs that lie on the glass and the line where sugar touches it
    v = np.linspace(-.022, 1, 26); H = .002 + .012 * S(.0, .6, fbm(np.stack([np.cos(th), np.sin(th)], 1) * RG, 9, 3, 50)) + .012 * np.maximum(pn(np.stack([np.cos(th), np.sin(th)], 1), 40, 51), 0); H *= 1 + 1.6 * S(.1, .7, np.sin(th)); H = H + .0050 * np.maximum(pn(np.stack([np.cos(th), np.sin(th)], 1), 110, 53), 0); hh = v[:, None] * H[None, :]; la = np.arcsin(np.clip((zt[None, :] + hh) / RG, -1, 1)); tk = .0050 * np.clip(1 - v[:, None], 0, 1) ** .8 * (1 + .5 * pn(cs, 60, 52)[None, :]) + .0002
    A = np.stack([np.cos(la) * np.cos(th), np.cos(la) * np.sin(th), np.sin(la)], -1); m = len(v); q = (np.arange(m - 1)[:, None] * nt + np.arange(nt - 1)[None, :]).ravel(); F = np.stack([q, q + 1, q + nt + 1, q + nt], 1); B("sugar").add((A * RG).reshape(-1, 3), F, 0, 0); B("sugar").add((A * (RG - tk)[..., None]).reshape(-1, 3), F[:, ::-1], 0, 0)
TASKS['cake'] = cake
def one_house(i):
    x, y, a, w, l, hw, p, st, ex = P_H[i]; ex = dict(ex); name = ex.pop("name", ""); near = y < -.03; LOD[0] = 1.0 if near else 1.35; lit = 1.5 if name else (1.0 if RNG.random() < .80 else 0.0); house(T(x, y, Z(x, y) - .002) @ Rz(a), w, l, hw, p, st, lit=lit, dly=.38 if name else .40 + 1.0 * RNG.random(), s=.0026 if near else .0036, lod=1.05 if near else 1.55, chim=not name, **ex)
def far_house(i):
    LOD[0] = 2.0
    x, y = FAR[i]; k = float(RNG.uniform(.62, .86)) * (1 - .15 * S(.4, .65, y)); house(T(x, y, Z(x, y) - .002) @ Rz(-x * .9 + U_(-.25, .25)) @ Sc(k), U_(.098, .125), U_(.09, .12), U_(.066, .086), U_(.85, 1.08), str(RNG.choice(["snow", "snow", "almond", "biscuit", "choc"])), lit=.8 if RNG.random() < .4 else 0, dly=.6 + 1.1 * RNG.random(), s=.0070, lod=3.0, deco=0 if RNG.random() < .6 else 1)
for i in range(len(P_H)): TASKS[f"house{i}"] = lambda i=i: one_house(i)
for i in range(len(FAR)): TASKS[f"far{i}"] = lambda i=i: far_house(i)
def church():
    """origin: middle of the tower front on the ground, front towards -y"""
    tw, th_, w, l, hw, p, y0 = .088, .300, .172, .272, .128, .92, .058
    FT = frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); dr = arch(0, 0, .042, .068, .5); w1 = arch(0, .114, .036, .070, .7); bel = lambda c=0: arch(c, .238, .034, .046, .3)
    slab(B("ginger"), rect(-tw / 2, 0, tw / 2, th_), FT, .008, .0019, holes=[dr, w1, bel()], b=.0032); window(FT, w1, "red", 1.0, .16, .0027, 2, hot=(0, .134), s=.0013)
    for k, (O, X, Nn) in enumerate([((tw / 2, tw / 2, 0), (0, 1, 0), (1, 0, 0)), ((-tw / 2, tw / 2, 0), (0, -1, 0), (-1, 0, 0)), ((0, tw, 0), (-1, 0, 0), (0, 1, 0))]):
        FS = frame(O, X, (0, 0, 1), Nn); w2 = arch(-.017 if k == 0 else .017, .114, .024, .070, .7); slab(B("ginger"), rect(-tw / 2, 0, tw / 2, th_), FS, .008, .0022, holes=[bel()] + ([w2] if k < 2 else []), b=.0032); swags(FS, -tw / 2 + .003, tw / 2 - .003, .296, 5, .007); swags(FS, -tw / 2 + .003, tw / 2 - .003, .211, 5, .0075)
        if k < 2: window(FS, w2, "red", .9, .30 + .35 * k, .0023, 2, hot=w2.mean(0), s=.0014)
        pipe(B("icing"), app(FS, np.c_[resample(bel(), .003, True)[:-1], np.full(len(resample(bel(), .003, True)) - 1, .001)]), .0021, 8, closed=True, bead=.2)
    pipe(B("icing"), app(FT, np.c_[resample(bel(), .003, True)[:-1], np.full(len(resample(bel(), .003, True)) - 1, .001)]), .0022, 8, closed=True, bead=.2)
    pipe(B("icing"), app(FT, np.c_[resample(dr[1:].tolist() + [dr[0]], .003), np.full(len(resample(dr[1:].tolist() + [dr[0]], .003)), .0012)]), .0034, 10, bead=.28, blen=.006); pipe(B("candy"), app(FT, np.c_[resample(np.array([(.028, 0), (.028, .040), (.024, .058), (.013, .073), (0, .081), (-.013, .073), (-.024, .058), (-.028, .040), (-.028, 0)]), .003), np.full(len(resample(np.array([(.028, 0), (.028, .040), (.024, .058), (.013, .073), (0, .081), (-.013, .073), (-.024, .058), (-.028, .040), (-.028, 0)]), .003)), .0022)]), .0030, 14, noise=.05, cf=cane_col(.0095))
    # two doors that stand open, chocolate
    for sg in (-1, 1):
        half = [(0, 0), (.0205, 0), (.0205, .040), (.017, .053), (.009, .062), (0, .0665)]; Md = T(sg * .0212, -.002, 0) @ Rz(sg * -1.95) @ (np.eye(4) if sg < 0 else np.eye(4)); X = Md[:3, :3] @ np.array([-sg, 0, 0]); Y = Md[:3, :3] @ np.array([0, -1, 0]); o = np.array([(.0212 - a, b) for a, b in half][::-1]); slab(B("matt"), o, frame(Md[:3, 3], X, (0, 0, 1), np.cross(X, (0, 0, 1)) * 1.0), .0040, .0016, back=True, c=(.080, .028, .012))
        for zz in (.016, .046): pipe(B("gold"), [Md[:3, 3] + X * a + np.array([0, 0, zz]) + np.cross(X, (0, 0, 1)) * .0004 for a in (.001, .008, .014)], .0011, 6)
    for e in (-1, 1):
        for y in (0, tw): pipe(B("icing"), [(e * tw / 2, y, z) for z in np.linspace(-.002, th_, 40)], .0042, 12, bead=.28, blen=.0075, noise=.16)
    for z in (.214, th_ + .001): pipe(B("icing"), [(-tw / 2, 0, z), (0, -.001, z), (tw / 2, 0, z), (tw / 2 + .001, tw / 2, z), (tw / 2, tw, z), (-tw / 2, tw, z), (-tw / 2 - .001, tw / 2, z)], .0040 if z > .2 else .0032, 11, closed=True, ridges=7, amp=.13, twist=900., noise=.12)
    swags(FT, -tw / 2 + .003, tw / 2 - .003, .211, 5, .0075); swags(FT, -tw / 2 + .003, tw / 2 - .003, .296, 5, .007); [gumdrop((x, -.0035, .0895), .0042, RED) for x in (-.034, .034)]
    slab(B("biscuit"), rect(-.043, -.043, .043, .043), T(0, tw / 2, .2255), .005, .006); slab(B("biscuit"), rect(-.040, -.04, .040, .17), T(0, tw / 2 - .002, .002), .005, .006)      # belfry floor and church floor
    # piped ornament on the tower: dots over the arches, a row of red sweets, bricks of icing at the corners, a snowflake
    def dots(M, o, off, st, r): c0 = o.mean(0); Q = resample(o, st, True)[:-1]; Q = Q + (Q - c0) / np.linalg.norm(Q - c0, axis=1)[:, None] * off; [pearl(app(M, [(*q, .0014)])[0], r * U_(.8, 1.15), (.86, .84, .80)) for q in Q if q[1] > c0[1] - .012]
    FSS = [frame((sg * tw / 2, tw / 2, 0), (0, sg, 0), (0, 0, 1), (sg, 0, 0)) for sg in (1, -1)]; dots(FT, w1, .0070, .0072, .0017)
    for M_ in [FT] + FSS:
        for i in range(7): pearl(app(M_, [(-.033 + i * .011, .2215, .0022)])[0], .0030, RED if i % 2 == 0 else (.84, .81, .74))
        for i, z in enumerate(np.arange(.012 if M_ is not FT else .122, .206, .0125)):
            for sg in (-1, 1): ln = .0105 if i % 2 else .0065; pipe(B("icing"), app(M_, [(sg * (tw / 2 - .0045), z, .0006), (sg * (tw / 2 - .0045 - ln * .5), z + U_(-.0003, .0003), .0010), (sg * (tw / 2 - .0045 - ln), z, .0006)]), .0017, 7, noise=.2)
    for M_ in FSS:
        c0 = np.array([0, .060]); pipe(B("icing"), app(M_, [(-tw / 2, .1015, .0), (0, .1015, .001), (tw / 2, .1015, 0)]), .0030, 10, ridges=6, amp=.13, twist=800.)
        for i in range(6):
            a = i * np.pi / 3 + .52; d = np.array([math.cos(a), math.sin(a)]); n_ = np.array([-d[1], d[0]]); pipe(B("icing"), app(M_, [(*(c0 + d * q), .0011) for q in (.002, .012, .0245)]), .0015, 7, noise=.2); pearl(app(M_, [(*(c0 + d * .0265), .0016)])[0], .0022, (.86, .84, .80))
            for q, w_ in ((.010, .0055), (.0165, .0062)): pipe(B("icing"), app(M_, [(*(c0 + d * (q + w_ * .8) + n_ * w_), .0010), (*(c0 + d * q), .0014), (*(c0 + d * (q + w_ * .8) - n_ * w_), .0010)]), .0011, 6, noise=.2)
        pearl(app(M_, [(*c0, .0024)])[0], .0034, RED)
    # spire: eight sides with icing that runs down
    r0, zs, H = .0605, th_ + .002, .205; N8 = 96
    slab(B("ginger"), rect(-tw / 2 - .008, -tw / 2 - .008, tw / 2 + .008, tw / 2 + .008), T(0, tw / 2, zs + .004), .007, .0026, back=True); icing(B("icing"), roofmap((0, tw / 2, zs + .0045), (0, -1, -.0001), (0, 0, 1), (1, 0, 0), tw / 2 + .008, .02, .006), tw / 2 + .008, tw / 2 + .008, .06, .0050, .0018, 9, (.003, .015), (.002, .004), .003); icing(B("icing"), roofmap((0, tw / 2, zs + .0045), (1, 0, -.0001), (0, 0, 1), (0, 1, 0), tw / 2 + .008, .02, .006), tw / 2 + .008, tw / 2 + .008, .06, .0050, .0018, 9, (.003, .015), (.002, .004), .003); icing(B("icing"), roofmap((0, tw / 2, zs + .0045), (-1, 0, -.0001), (0, 0, 1), (0, 1, 0), tw / 2 + .008, .02, .006), tw / 2 + .008, tw / 2 + .008, .06, .0050, .0022, 9, (.003, .015), (.002, .004), .003)
    oct_ = lambda a: math.cos(np.pi / 8) / np.cos((a + np.pi / 8) % (np.pi / 4) - np.pi / 8)
    with at(T(0, tw / 2, zs + .006)):
        g = np.linspace(0, 1, 64); prof = np.c_[r0 * (1 - g) ** 1.04 + .0012, H * g]; revolve(B("ginger"), prof, N8, wav=lambda a, m: oct_(a), noise=.0011, e=.02, rr=.55)
        for k in range(8):                                                                       # almond tiles, row over row, from below
            t2 = k * np.pi / 4; X = np.array([-math.sin(t2), math.cos(t2), 0])
            for i in range(13):
                f = .030 + i * .046; ap = (r0 * (1 - f) ** 1.04 + .0012) * math.cos(np.pi / 8); wd = ap * math.tan(np.pi / 8) * 2 * .90; m = max(1, int(round(wd / .0104))); dn = np.array([math.cos(t2) * r0 / H, math.sin(t2) * r0 / H, -1.0]); dn /= np.linalg.norm(dn); Nn = np.cross(X, dn); Nn = Nn if Nn @ [math.cos(t2), math.sin(t2), 0] > 0 else -Nn
                for j in range(m + i % 2):
                    u = (j + .5 - .5 * (i % 2)) * wd / m - wd / 2
                    if abs(u) > wd / 2 - .002 or RNG.random() < .02: continue
                    D2 = dn * math.cos(.15) + Nn * math.sin(.15); N2 = Nn * math.cos(.15) - dn * math.sin(.15); put(B("almond"), ALM[int(RNG.integers(6))], frame(np.array([math.cos(t2) * ap, math.sin(t2) * ap, H * f]) + X * u + Nn * .0014, D2, np.cross(N2, D2), N2) @ Rz(U_(-.16, .16)) @ Sc((U_(.88, 1.02), U_(.84, 1.0), 1.0)))
        g = np.linspace(0, 1, 170); a = np.linspace(0, 2 * np.pi, 152, endpoint=False); A = np.c_[np.cos(a), np.sin(a)]; low = .50 + .10 * pn(A, 1.7, 61) + .06 * pn(A, 5, 62); r2 = np.random.default_rng(12)
        for q in r2.uniform(0, 2 * np.pi, 17): low = np.minimum(low, .50 - r2.uniform(.02, .34) * np.exp(-((np.angle(np.exp(1j * (a - q)))) / .085) ** 2 * 1.0) + (1 - np.exp(-((np.angle(np.exp(1j * (a - q)))) / .085) ** 2)) * .2)
        G2, A2 = np.meshgrid(g, a, indexing="ij"); e = (G2 - low[None, :]) * H; base = (r0 * (1 - G2) ** 1.04 + .0012) * (1 + (oct_(A2) - 1) * .8); rr = base + np.where(e > 0, .0056 * rnd_prof(np.maximum(e, 0), .008, 2), -.004) * (1 - .45 * G2) + .0008 * pn(np.c_[(A2 * 3).ravel(), (G2 * 9).ravel()], 2, 63).reshape(e.shape) + .0014 * np.exp(-((e - .004) / .004) ** 2)
        V = np.stack([rr * np.cos(A2), rr * np.sin(A2), H * G2 + .002], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(169), np.arange(152), indexing="ij"); x = i * 152 + j; y = i * 152 + (j + 1) % 152; B("icing").add(V, np.stack([x, y, y + 152, x + 152], -1).reshape(-1, 4), closed=True)
        for i in range(8):
            t = (i + .5) * np.pi / 4; g = np.linspace(0, .97, 40); q = r0 * (1 - g) ** 1.04 + .0030; pipe(B("icing"), np.c_[q * np.cos(t), q * np.sin(t), H * g], .0026 * (1 - .45 * g), 9, bead=.32, blen=.0062)
        blob(B("candy"), (0, 0, H + .006), .0068, 16, .02, c=(.50, .012, .012)); pipe(B("candy"), [(0, 0, H), (0, 0, H + .02), (0, 0, H + .030)], .0013, 7, c=GOLD); star_biscuit(T(0, 0, H + .038) @ Rz(.35) @ Rx(np.pi / 2), .0145, .0042)
    # nave
    with at(T(0, y0 + l / 2, 0)):
        gb = np.array([(-w / 2, 0), (w / 2, 0), (w / 2, hw), (0, hw + w / 2 * math.tan(p)), (-w / 2, hw)]); FR = frame((0, -l / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); ls = [arch(sg * .0655, .034, .022, .066, .8) for sg in (-1, 1)]; slab(B("ginger"), gb, FR, .008, .0022, holes=ls + [rect(-.035, 0, .035, .07)], b=.0034); [window(FR, o, "red", .9, .50 + .16 * i, .0021, 2, hot=o.mean(0), s=.0014) for i, o in enumerate(ls)]
        swags(FR, -w / 2 + .003, w / 2 - .003, hw + .001, 8, .008)
        for sd in (-1, 1):
            FS = frame((sd * w / 2, 0, 0), (0, sd, 0), (0, 0, 1), (sd, 0, 0)); xs = [(-1.5 + i) * l / 4.15 for i in range(4)]; os = [arch(x, .028, .031, .080, .8) for x in xs]; slab(B("ginger"), rect(-l / 2, 0, l / 2, hw + .004), FS, .008, .0023, holes=os, b=.0034)
            for i, o in enumerate(os): k = i if sd > 0 else 3 - i; window(FS, o, "red", 1.0 - .06 * k, .36 + .24 * k, .0025, 3, hot=(xs[i], .052), s=.0013)
            for i in range(5):
                x = -l / 2 + l * i / 4 * .985 + .002; q = app(FS, [(x, 0, .0065)])[0]
                with at(T(*q), Rz(math.pi / 2)): rbox_at((0, 0, .046), (.0125, .013, .094), "ginger"); blob(B("icing"), (0, 0, .096), (.0092, .0088, .0058), 14, .15, flat=.3); gumdrop((0, 0, .1005), .0052, RED if i % 2 else (.60, .58, .54))
            swags(FS, -l / 2 + .004, l / 2 - .004, hw * .965, 12, .0078); pipe(B("icing"), app(FS, [(x, .006, .003) for x in np.linspace(-l / 2, l / 2, 60)]), .0052, 10, bead=.35, blen=.009, noise=.25)
        slab(B("ginger"), gb, frame((0, l / 2, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), .008, .005, b=.0035)
        zr, L, half = roof(w, l, hw, p, oh=.010, eave=.014, style="almond", s=.0020, snow=.40, lod=.85)
        for y in np.linspace(-half + .055, half - .004, 13): gumdrop((0, y, zr + .0105), .0052, RED if int(y * 1000) % 2 else (.62, .60, .56))
    # little roof over the door: here the drop hangs
    mp = roofmap((0, .002, .1045), (0, -.88, -.475), (0, -.475, .88), (1, 0, 0), .034, .495, .006); hs = .039; sheet(B("ginger"), lambda U: poly_sd(U, rect(-hs, 0, hs, .034)) + .0006 * pn(U, 90, 7), (-hs - .003, -.002, hs + .003, .037), .0018, lambda e, U: -.0025 + .0025 * rnd_prof(e, .0025, 3), mp, lambda e, U: -.0025 - .0025 * rnd_prof(e, .0025, 3)); icing(B("icing"), mp, hs + .001, .0345, .034, .0066, .0014, 9, (.003, .012), (.0018, .0034), .003, seed=77)
    for sg in (-1, 1): pipe(B("candy"), [(sg * .036, .000, .066), (sg * .036, -.012, .076), (sg * .036, -.025, .088)], .0022, 12, noise=.04, cf=cane_col(.0085))
    # steps
    for i in range(3): rbox_at((0, -.010 - .011 * i, .0010 - .0045 * i), (.066 + .012 * i, .016, .0065), "biscuit", U_(-.03, .03)); 
    for sg in (-1, 1): cane((sg * .046, -.022, -.004), .058, .0033, .009, yaw=0 if sg > 0 else math.pi); fir((sg * .066, -.012, -.004), .046, 1, 1.0, balls=5)
    # one burnt match and the wreath over the door
    pipe(B("matt"), [(.047, -.046, -.004), (.060, -.055, -.0035), (.073, -.062, -.003)], .0014, 6, c=(.42, .26, .12)); pipe(B("matt"), [(.0725, -.0617, -.003), (.081, -.066, -.001)], [.0014, .0022], 7, c=(.012, .010, .010))
CZ = Z(*CH) - .001; CM = T(CH[0], CH[1], CZ) @ Rz(CHA) @ Sc(CHS)
@task
def church_():
    with at(CM): church()
CZ = Z(*CH) - .001; CM = T(CH[0], CH[1], CZ) @ Rz(CHA) @ Sc(CHS); tw = .074; TH = .235; CLM = T(CLK[0], CLK[1], Z(*CLK) - .002) @ Rz(.16); pz = TH + tw / 2 * math.tan(1.02) + .012; VANE = CLM @ T(0, 0, pz + .036); HANDS = CLM @ frame((0, -tw / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)) @ T(0, .197, .0072)
bx, by, ba, bw, bl, bh = P_H[0][:6]; BM = T(bx, by, Z(bx, by) - .002) @ Rz(ba); SIGN = BM @ T(-bw / 2 - .001 - .021, -bl / 2 - .002 - .0105, .066 + .0025); sx, sy = SQ[:2]; sz = Z(sx, sy); bcx, bcy = .1465, -.468; za, zb_ = Z(bcx - .055, bcy), Z(bcx + .055, bcy); zm = (za + zb_) / 2; px, py, a_, b_ = POND; ICEZ = -.3905
p0, p1 = np.array([-.405, -.085, 0]), np.array([-.330, -.062, 0]); z0, z1 = Z(*p0[:2]), Z(*p1[:2]); LN = np.stack([p0 + (p1 - p0) * q + [0, 0, z0 + (z1 - z0) * q + .046 - .020 * q * (1 - q)] for q in np.linspace(0, 1, 12)])
POSTS = [(.104, -.312, 2.9, 1, .55), (-.040, -.195, 0, 1, .7), (-.080, -.395, .3, 0, 0), (.088, -.112, 2.8, 1, .62), (-.205, -.345, .5, 0, 0), (.255, -.345, 2.6, 1, .95), (-.36, -.105, .2, 0, 0)]
LAMPS = [(T(x, y, Z(x, y)) @ Rz(w_) @ T(.017, 0, .066), l_, d_) for x, y, w_, l_, d_ in POSTS]
@task
def clock():
    with at(CLM):
        for k in range(4):
            with at(Rz(k * np.pi / 2)):
                FT = frame((0, -tw / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); o = [arch(0, .105, .018, .036, .3)] if k < 2 else []; slab(B("ginger"), rect(-tw / 2, 0, tw / 2, TH), FT, .008, .0024, holes=o, b=.0034); [window(FT, q, "amber", .8, 1.9, .002, 1) for q in o]; pipe(B("icing"), [(-tw / 2, -tw / 2, z) for z in np.linspace(0, TH, 30)], .0038, 10, bead=.3, blen=.0072)
                for z in (.092, .160, TH): pipe(B("icing"), app(FT, [(-tw / 2, z, .0), (0, z, .001), (tw / 2, z, 0)]), .0032, 9, ridges=6, amp=.13, twist=800.)
                swags(FT, -tw / 2 + .003, tw / 2 - .003, .158, 4, .007); swags(FT, -tw / 2 + .003, tw / 2 - .003, .089, 4, .006)
                if k in (0, 1, 3):
                    with at(FT @ T(0, .197, .001)):
                        revolve(B("biscuit"), [(0, .0045), (.024, .0045), (.0285, .0038), (.0305, .0012), (.029, -.002)], 48, e=np.repeat([.02, .01, .003, 0, 0], 48), noise=.0004); revolve(B("icing"), [(0, .0058), (.021, .0058), (.0235, .0050), (.0240, .0036)], 40, noise=.0005); pipe(B("candy"), np.c_[.0265 * np.cos(np.linspace(0, 2 * np.pi, 40, endpoint=False)), .0265 * np.sin(np.linspace(0, 2 * np.pi, 40, endpoint=False)), np.full(40, .0050)], .0022, 10, closed=True, noise=.04, cf=cane_col(.0098))
                        for i in range(12): a = i * np.pi / 6; q = .0188; pipe(B("matt"), [(q * math.cos(a), q * math.sin(a), .0062), ((q - (.0045 if i % 3 == 0 else .0024)) * math.cos(a), (q - (.0045 if i % 3 == 0 else .0024)) * math.sin(a), .0062)], .0009 if i % 3 == 0 else .0006, 6, c=(.045, .016, .008))
        door(frame((0, -tw / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0, .027, .050, (.05, .12, .10)); roof(tw, tw, TH, 1.02, oh=.010, eave=.010, style="almond", s=.0024, snow=.45)
        pz = TH + tw / 2 * math.tan(1.02) + .012; pipe(B("candy"), [(0, 0, pz - .004), (0, 0, pz + .012), (0, 0, pz + .034)], .0014, 7, c=GOLD); VANE = CLM @ T(0, 0, pz + .036)
        for a in (0, np.pi / 2): pipe(B("candy"), [(-.011 * math.cos(a), -.011 * math.sin(a), pz + .018), (0, 0, pz + .018), (.011 * math.cos(a), .011 * math.sin(a), pz + .018)], .0008, 6, c=GOLD)
@task
def bakery():
    with at(BM):
        FR = frame((0, -bl / 2, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); chimney(.045, .02, bh + .030, .052, .020)
        for i in range(7):                                                                       # striped awning over the shop front
            x = -.062 + i * .0207; c = (.50, .014, .016) if i % 2 == 0 else (.84, .80, .74); mp = roofmap((x, -bl / 2 - .001, .073), (0, -.88, -.47), (0, -.47, .88), (1, 0, 0), .028, .49, .006); sheet(B("matt"), lambda U: np.maximum(np.maximum(np.abs(U[:, 0]) - .0104, -U[:, 1]), U[:, 1] - .028 - .0085 * np.sqrt(np.maximum(1 - (U[:, 0] / .0104) ** 2, 0))), (-.0106, 0, .0106, .038), .0014, lambda e, U: .0009 * rnd_prof(e, .001, 2) + .0008 * np.sin(U[:, 0] * 280), mp, lambda e, U: -.0009 * rnd_prof(e, .001, 2) + .0008 * np.sin(U[:, 0] * 280), c=c)
        for sg in (-1, 1): cane((sg * .072, -bl / 2 - .030, -.002), .064, .0030, 0)
        rbox_at((-.045, -bl / 2 - .017, .012), (.050, .018, .020), "biscuit"); rbox_at((-.045, -bl / 2 - .017, .0235), (.056, .022, .004), "biscuit")
        for i in range(6): blob(B("biscuit"), (-.066 + i * .0085, -bl / 2 - .017 + U_(-.003, .003), .0285), (.0058, .0036, .0036), 10, .1, c=(.8, .55, .35), rr=.5)
        for i in range(3): gumdrop((.030 + i * .011, -bl / 2 - .014, .0), .0050, SWEET[i])
        with at(T(-bw / 2 - .001, -bl / 2 - .002, .066)): pipe(B("candy"), [(0, 0, 0), (-.012, -.006, .004), (-.024, -.012, .003)], .0012, 7, c=BLACK)
        # log pile of cinnamon at the side
        for r in range(4):
            for i in range(5 - r): cinnamon(T(-bw / 2 - .016, -.040 + i * .0135 + r * .0068, .006 + r * .0108) @ Rx(U_(0, 6)), U_(.028, .034), .0062)
@task
def square():
    sx, sy = SQ[:2]; sz = Z(sx, sy); fir((sx - .012, sy + .018, sz), .185, 0, .9, balls=46, star=True)
    a = np.linspace(0, 2 * np.pi, 44, endpoint=False)
    for i, t in enumerate(a[::2]): p = (sx - .012 + .070 * math.cos(t), sy + .018 + .066 * math.sin(t)); gumdrop((*p, Z(*p)), .0058, sweet())
@task
def stalls():
    def stall(x, y, yaw, c, goods):
        z = Z(x, y)
        with at(T(x, y, z), Rz(yaw)):
            for ex in (-1, 1): cane((ex * .025, -.012, 0), .046, .0021, 0); cane((ex * .025, .014, 0), .052, .0021, 0)
            rbox_at((0, -.006, .010), (.048, .017, .020), "ginger"); rbox_at((0, -.006, .0215), (.053, .021, .0035), "biscuit")
            mp = roofmap((0, .018, .056), (0, -.94, -.34), (0, -.34, .94), (1, 0, 0), .036, .35, .006); sh = lambda U: np.maximum(np.abs(U[:, 0]) - .030, np.maximum(-U[:, 1], U[:, 1] - .040 - .0042 * np.abs(np.sin(U[:, 0] / .0075 * np.pi / 1))))
            cl = lambda e, U: np.where((np.floor(U[:, 0] / .0075) % 2 == 0)[:, None], np.asarray(c), (.84, .80, .73)); sheet(B("matt"), sh, (-.031, 0, .031, .047), .0014, lambda e, U: .0008 * rnd_prof(e, .001, 2) + .0010 * np.cos(U[:, 0] / .0075 * np.pi), mp, lambda e, U: -.0008 * rnd_prof(e, .001, 2) + .0010 * np.cos(U[:, 0] / .0075 * np.pi), cf=cl)
            icing(B("icing"), roofmap((0, .018, .0578), (0, -.94, -.34), (0, -.34, .94), (1, 0, 0), .036, .35, .006), .028, .016, .036, .0040, .0018, 6, (.003, .010), (.002, .0034), .005); goods()
    def g1():
        for i in range(9): gumdrop((-.020 + (i % 5) * .0098, -.011 + (i // 5) * .009, .0235), .0040, SWEET[i % 7])
    def g2():
        for i in range(6): 
            with at(T(-.019 + i * .0077, -.007 + U_(-.002, .002), .0262), Rx(U_(-.3, .3)), Ry(1.2)): revolve(B("biscuit"), [(.0018, .001), (.0032, .0021), (.0050, .0012), (.0052, -.0008), (.0034, -.0019), (.0018, -.001)], 12, c=(.85, .6, .4))
    def g3():
        for i in range(5): star_biscuit(T(-.018 + i * .009, -.012, .029) @ Rx(np.pi / 2 - .25), .0054, .0022)
        for i in range(4): blob(B("candy"), (-.016 + i * .011, -.002, .0262), .0034, 12, .03, c=SWEET[(i * 2) % 7])
    def g4():
        for i in range(5): cane((-.019 + i * .0092, -.006, .023), .012, .0013, .003, yaw=U_(-.5, .5))
    stall(-.235, -.225, .32, (.50, .014, .016), g1); stall(-.165, -.262, .05, (.06, .20, .075), g2); stall(-.088, -.215, -.55, (.55, .25, .03), g3); stall(-.255, -.140, .85, (.12, .24, .42), g4)
@task
def people():
    def man(x, y, yaw=0., h=.034, pose=0, girl=False, scarf=RED, lean=0.): gingerman(T(x, y, Z(x, y) - .0015) @ Rz(yaw) @ Rx(lean), h, pose, girl, scarf)
    man(-.200, -.262, .5, .034, 1, False, (.05, .16, .30)); man(-.128, -.296, -.3, .033, 0, True, (.50, .30, .03)); man(-.112, -.292, .2, .024, 1, False, RED); man(-.060, -.245, .9, .034, 2, True, (.06, .22, .08)); man(-.058, -.418, .15, .035, 1, False, (.10, .10, .32)); man(.265, -.375, -.5, .035, 0, False, (.75, .72, .66)); man(-.100, -.045, .1, .033, 0, True, RED); man(.115, -.205, -.2, .033, 2, False, (.45, .20, .03)); man(.128, -.200, -.2, .023, 0, True, (.50, .02, .10)); man(-.440, -.335, .4, .034, 0, True, (.55, .32, .05)); man(-.052, -.005, .6, .033, 1, False, (.06, .20, .16))
def br_out(k): x = np.linspace(-.066, .066, 25); top = .010 + .017 * np.cos(x / .066 * np.pi / 2) + k; t = np.linspace(np.pi, 0, 17); return np.concatenate([np.c_[x, top][::-1], [(-.066, -.032), (-.0285, -.032)], np.c_[.0285 * np.cos(t), -.020 + .030 * np.sin(t)], [(.0285, -.032), (.066, -.032)]])
@task
def stairs():
    Q = resample(STREET, .0100); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    for i in range(4, 17):
        p, d = Q[i], t[i]; yaw = math.atan2(d[1], d[0]) + np.pi / 2; z = Z(*p) - .0030; w_ = .062 + U_(-.003, .003)
        with at(T(*p, z + .0010), Rz(yaw + U_(-.03, .03)), Rx(U_(-.02, .02))): rbox(B("biscuit"), (w_, .0135, .0190), .0024, 8, .0010, np.array([1, .95, .85]) * U_(.75, 1.1)); blob(B("icing"), (U_(-.012, .012), .0035, .0088), (.020 + U_(-.010, .006), .0036, .0020), 16, .35)
        for sg in (-1, 1):
            q = p + sg * .0385 * np.array([-d[1], d[0]])
            if i % 2: cane((*q, Z(*q) - .002), .026, .0019, 0)
    for sg in (-1, 1): pipe(B("matt"), [(*(Q[i] + sg * .0385 * np.array([-t[i][1], t[i][0]])), Z(*(Q[i] + sg * .0385 * np.array([-t[i][1], t[i][0]]))) + (.024 if i % 2 else .0185)) for i in range(4, 17)], .0011, 7, c=RED, step=.002)
@task
def wall():
    c0 = CH + cdir * .045; R0 = .150
    def ring(a0, a1, R0, c0, rows, top):
        n = max(3, int((a1 - a0) * R0 / .0205))
        for r in range(rows):
            for i in range(n + (r % 2)):
                a = a0 + (a1 - a0) * (i + .5 - .5 * (r % 2)) / n; p = c0 + (R0 + .0011 * (rows - r)) * np.array([math.cos(a), math.sin(a)]); z = top - .0055 - .0112 * r
                if z < Z(*p) - .012 or pdist(p[:1], p[1:], STREET)[0][0] < .044: continue
                with at(T(*p, z), Rz(a + U_(-.05, .05)), Rx(U_(-.05, .05))): rbox(B("ginger"), (.0125, .0192, .0102), .0020, 5, .0008, rr=U_(.2, 1))
        A_ = np.linspace(a0, a1, 70); P = np.stack([c0[0] + (R0 - .001) * np.cos(A_), c0[1] + (R0 - .001) * np.sin(A_), 0 * A_ + top + .0010], 1); ok = pdist(P[:, 0], P[:, 1], STREET)[0] > .040
        for g in np.split(np.arange(len(P)), np.flatnonzero(np.diff(ok.astype(int))) + 1):
            if ok[g[0]] and len(g) > 6: pipe(B("icing"), P[g], .0062, 11, noise=.30, bead=.25, blen=.013); [pipe(B("icing"), [P[k], P[k] + np.array([math.cos(A_[k]) * .0068, math.sin(A_[k]) * .0068, -.004]), P[k] + np.array([math.cos(A_[k]) * .0078, math.sin(A_[k]) * .0078, -U_(.010, .024)])], [.0030, .0026, .0030], 8) for k in g[2:-2:3]]
    ring(-2.75, -.42, .150, c0, 6, Z(*CH) + .001)
    for k in (1, 2, 7): x, y = P_H[k][:2]; rr = max(P_H[k][3:5]) * .66 + .006; ring(-2.5, -.65, rr, np.array([x, y]), 4, Z(x, y) + .001)
@task
def bridge():
    with at(T(bcx, bcy, zm), Rz(.03)):
        for sg in (-1, 1): slab(B("ginger"), br_out(.010), frame((0, sg * .024, 0), (-sg if sg > 0 else 1, 0, 0), (0, 0, 1), (0, sg, 0)), .007, .0020, back=True, b=.003); x = np.linspace(-.066, .066, 40); pipe(B("icing"), np.c_[x, np.full(40, sg * .0205), .0215 + .017 * np.cos(x / .066 * np.pi / 2)], .0036, 11, bead=.30, blen=.0078, noise=.2); t = np.linspace(np.pi, 0, 26); pipe(B("icing"), np.c_[.0295 * np.cos(t), np.full(26, sg * .0246), -.019 + .031 * np.sin(t)], .0021, 8, bead=.2)
        x = np.linspace(-.068, .068, 60); yv = np.linspace(-.021, .021, 20); X, Y = np.meshgrid(x, yv); V = np.c_[X.ravel(), Y.ravel(), (.0105 + .017 * np.cos(X / .068 * np.pi / 2)).ravel()]; V[:, 2] += .0010 * pn(V, 90, 5); i, j = np.meshgrid(np.arange(19), np.arange(59), indexing="ij"); q = (i * 60 + j).ravel(); B("sugar").add(V, np.stack([q, q + 1, q + 61, q + 60], 1), .8, 0)
        for sg in (-1, 1): [gumdrop((ex * .066, sg * .0205, .013), .0060, RED) for ex in (-1, 1)]
@task
def ice():
    px, py, a_, b_ = POND; kk = lambda U: (np.sqrt(((U[:, 0] - px) / a_) ** 2 + ((U[:, 1] - py) / b_) ** 2) + .05 * pn(U, 16, 12) - 1.13) * .11
    r_ = np.random.default_rng(8); scr = [curve(np.stack([px + a_ * q * np.cos(np.linspace(t0, t0 + dt, 7)) + ox, py + b_ * q * np.sin(np.linspace(t0, t0 + dt, 7)) + oy], 1), 5) for q, t0, dt, ox, oy in zip(r_.uniform(.35, .85, 26), r_.uniform(0, 6.28, 26), r_.uniform(.5, 2.2, 26), r_.uniform(-.02, .02, 26), r_.uniform(-.01, .01, 26))]
    def icecol(U): d = np.full(len(U), 1.0); [np.minimum(d, pdist(U[:, 0], U[:, 1], c)[0], out=d) for c in scr]; return S(.0013, .0004, d)
    g = np.linspace(-1, 1, 270); X, Y = np.meshgrid(px + a_ * 1.15 * g, py + b_ * 1.15 * g); U = np.c_[X.ravel(), Y.ravel()]; ok = (kk(U) <= .004) & (np.hypot(U[:, 0], U[:, 1]) < .6765); i, j = np.meshgrid(np.arange(269), np.arange(269), indexing="ij"); q = (i * 270 + j).ravel(); F = np.stack([q, q + 1, q + 271, q + 270], 1); F = F[ok[F].all(1)]; use = np.unique(F); ix = np.zeros(len(U), int); ix[use] = np.arange(len(use)); U = U[use]; ic = icecol(U); ICEZ = -.3905; B("ice").add(np.c_[U, ICEZ - .0004 * ic + .0003 * pn(U, 20, 3)], ix[F], 1.0, ic)
    # the frozen pond cut through at the glass: a thick pane of clear sugar
    th = np.linspace(-np.pi, -.2, 1500); rz = lambda zz_: np.sqrt(RG ** 2 - zz_ ** 2); e_ = np.c_[np.cos(th), np.sin(th)] * rz(ICEZ); inn = kk(e_) <= .004; th = th[inn]; hv = np.linspace(0, 1, 9); lowz = -.4075 - .0035 * np.maximum(pn(np.c_[np.cos(th), np.sin(th)], 30, 5), 0); zz_ = ICEZ + .0002 + (lowz - ICEZ)[:, None] * hv[None, :]; rr_ = rz(zz_) - .0012 - .0022 * (1 - hv) ** 6 - .0010 * np.maximum(pn(np.stack([np.repeat(th * .78, 9), zz_.ravel()], 1), 55, 6), 0).reshape(-1, 9); V = np.stack([np.cos(th)[:, None] * rr_, np.sin(th)[:, None] * rr_, zz_], -1).reshape(-1, 3); q = (np.arange(len(th) - 1)[:, None] * 9 + np.arange(8)[None, :]).ravel(); F = np.stack([q, q + 1, q + 10, q + 9], 1); F = F[(np.abs(np.diff(th))[q // 9] < .01)]; B("ice").add(V, F, 1.0, .62)
    if len(th): inner = np.c_[np.cos(th), np.sin(th)] * .655; V = np.stack([np.c_[np.cos(th) * (rz(ICEZ) - .0034), np.sin(th) * (rz(ICEZ) - .0034), np.full(len(th), ICEZ + .0002)], np.c_[inner, np.full(len(th), ICEZ + .0001)]], 1).reshape(-1, 3); q = np.arange(len(th) - 1) * 2; F = np.stack([q, q + 2, q + 3, q + 1], 1); F = F[np.abs(np.diff(th)) < .01]; B("ice").add(V, F, 1.0, .35)
    r3 = np.random.default_rng(91)                                                               # sugar blown together where the pane ends at the glass
    for t0, sg in ((th[0], 1), (th[-1], -1)):
        for i in range(13): t1 = t0 + sg * (r3.uniform(-.030, .085) if i else 0); q = r3.uniform(.735, .775) * (1 if i else 1); k_ = float(np.clip(1 - abs(t1 - t0) / .10, .25, 1)); zq = ICEZ + .001; rq = math.sqrt(max(.779 ** 2 - zq * zq, 0)) - r3.uniform(.004, .040); blob(B("sugar"), (rq * math.cos(t1), rq * math.sin(t1), zq), (.020 * k_ * r3.uniform(.7, 1.2), .017 * k_ * r3.uniform(.7, 1.2), .0085 * k_), 16, .25, rr=0.0)
    C2 = resample(CREEK, .004); tn = np.gradient(C2, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; wv = np.linspace(-.030, .030, 18); V = np.concatenate([np.c_[p[0] - t[1] * wv, p[1] + t[0] * wv, np.full(18, -.3975 - .010 * S(-.45, -.70, p[1]))] for p, t in zip(C2, tn)]); V[:, 2] += .0008 * pn(V, 40, 9); q = (np.arange(len(C2) - 1)[:, None] * 18 + np.arange(17)[None, :]).ravel(); F = np.stack([q, q + 1, q + 19, q + 18], 1); F = F[(np.linalg.norm(V, axis=1) < .783)[F].all(1)]; B("ice").add(V, F, 1.0, 0.0)
@task
def edges():
    for P, off, st in ((STREET, .053, .0155), (LANE2, .034, .017), (LANE3, .034, .017)):
        Q = resample(P, st); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        for i, (p, d) in enumerate(zip(Q, t)):
            for sg in (-1, 1):
                q = p + sg * off * np.array([-d[1], d[0]]) + RNG.normal(0, .0012, 2)
                if np.hypot(*q) > .69 or (P is STREET and i < 12) or min(np.hypot(q[0] - bcx, q[1] - bcy), 1) < .075 or pdist(q[:1], q[1:], CREEK)[0][0] < .03 or RNG.random() < .05: continue
                if any(o is not P and pdist(q[:1], q[1:], o)[0][0] < w_ for o, w_ in ((STREET, .050), (LANE, .030), (LANE2, .028), (LANE3, .028))): continue
                z = Z(*q)
                if i % 4 == 0: gumdrop((*q, z), .0058, SWEET[(i // 4 + (sg > 0)) % 7])
                else: blob(B("icing"), (*q, z + .0012), (.0050, .0050, .0042), 12, .10); blob(B("icing"), (*q, z + .0050), (.0018, .0018, .0022), 7, .1)
@task
def fences():
    pretzel_fence([(-.60, -.31), (-.545, -.335), (-.475, -.335)], Z); pretzel_fence([(-.42, -.30), (-.385, -.255), (-.385, -.20)], Z); pretzel_fence([(.48, -.335), (.54, -.30), (.585, -.24)], Z); pretzel_fence([(.265, -.02), (.29, .03), (.295, .08)], Z); pretzel_fence([(-.545, .06), (-.48, .07), (-.40, .085)], Z); pretzel_fence([(.09, -.31), (.125, -.285), (.175, -.275)], Z, .018)
@functools.lru_cache
def tree_places():
    def free(x, y, r):
        if np.hypot(x, y) > (.745 if y > -.36 else .705) - r * .45: return False
        if y < -.40 and abs(x) < .50 and r > .016: return False
        if y < -.52 and abs(x) < .46: return False
        if y < -.30 and .16 < x < .47: return False
        if y < -.20 and x < 0 and r > .024 and x > -.50: return False
        if -.36 < y < -.22 and -.30 < x < -.04 and r > .0145: return False
        if -.29 < y < -.24 and -.27 < x < -.06: return False
        if -.67 < x < -.53 and -.10 < y < .10: return False
        if y < -.30 and x > .42: return False
        for px, py, pr, _ in PLOTS:
            if np.hypot(x - px, y - py) < pr * .92 + r: return False
        for P, w in ((STREET, .058), (LANE, .036), (LANE2, .038), (LANE3, .038), (CREEK, .036)):
            if pdist(np.array([x]), np.array([y]), P)[0][0] < w + r: return False
        if ((x - POND[0]) / (POND[2] * 1.12 + r)) ** 2 + ((y - POND[1]) / (POND[3] * 1.15 + r)) ** 2 < 1: return False
        if (np.hypot(x, y) + r) ** 2 + float(h0(np.array([x]), np.array([y]))[0]) ** 2 > .772 ** 2 or x * x + y * y + (float(h0(np.array([x]), np.array([y]))[0]) + r / .30 * 1.2) ** 2 > .772 ** 2: return False
        q = np.array([x, y]) - CH; v = q @ cdir; u = q @ np.array([cdir[1], -cdir[0]]); return not (-.06 < v < .42 and abs(u) < .125 + r)
    TR = []; TREES = []; r_ = np.random.default_rng(31)
    for h, n, cond in ((.150, 22, lambda x, y: abs(x) > .56 and y > -.42), (.135, 14, lambda x, y: abs(x) > .33 and y > -.45), (.105, 26, lambda x, y: y > -.5), (.075, 34, lambda x, y: True), (.048, 34, lambda x, y: y < .2)):
        k = 0
        for _ in range(4000):
            a = r_.uniform(0, 6.28); q = .72 * math.sqrt(r_.random()); x, y = q * math.cos(a), q * math.sin(a); r = h * .30
            if cond(x, y) and free(x, y, r) and all(np.hypot(x - u, y - v) > (r + w) * .92 for u, v, w in TR): TR.append((x, y, r)); k += 1; TREES.append((x, y, h * r_.uniform(.82, 1.18), int(r_.random() < .30), 1.0 if y < -.05 else (1.35 if y < .2 else 1.9), r_.uniform(-.05, .05), int(r_.random() < .16) * 14))
            if k >= n: break
    return TREES
def trees(j):
    for i, (x, y, h, st, lo, le, ba_) in list(enumerate(tree_places()))[j::12]:
        q = np.random.default_rng(500 + i).random(); P = (x, y, Z(x, y))
        if st == 0 and q < (.36 if y < .12 else .16) and h > .055: star_stack(P, h * .92, max(lo, 1.0), le)
        elif q > .88 and h < .125 and y < .15: cut_fir(P, h * 1.02, max(lo, 1.0), -x * .7 + (q - .94) * 7)
        elif .80 < q <= .88 and h < .10: meringue(P, h * .86, max(lo, 1.0), le)
        else: fir(P, h, st, lo, le, balls=ba_)
for j in range(12): TASKS[f"trees{j}"] = lambda j=j: trees(j)
@task
def posts():
    for x, y, yaw, *_ in POSTS:
        with at(T(x, y, Z(x, y)), Rz(yaw)):
            pipe(B("candy"), np.c_[0 * np.arange(20), 0 * np.arange(20), np.linspace(-.005, .070, 20)], .0025, 12, 4, .22, 260., noise=.05, c=BLACK, step=.0018); t = np.linspace(np.pi, -.2, 16); pipe(B("candy"), np.c_[.0085 + .0085 * np.cos(t), 0 * t, .070 + .0085 * np.sin(t)], .0019, 9, c=BLACK, noise=.05); revolve(B("candy"), [(.006, -.003), (.0062, .001), (.004, .004), (.0024, .006)], 14, c=BLACK); blob(B("icing"), (.0088, 0, .0812), (.0060, .0034, .0024), 12, .2)
def on(x, y, yaw=0., dz=0.): return T(x, y, Z(x, y) + dz) @ Rz(yaw)
@task
def stories():
    # small things people left behind (runs inside build.py)
    # 1 snowman of meringue
    with at(on(-.505, -.375, .5)):
        for z, r in ((.012, .0165), (.035, .0125), (.053, .0088)): blob(B("icing"), (0, 0, z), (r, r, r * .92), 20, .06)
        for a_ in (-1, 1): pipe(B("candy"), [(a_ * .010, 0, .036), (a_ * .020, -.003, .043), (a_ * .028, -.004, .052)], .0010, 6, c=(.20, .065, .016)); pearl((a_ * .0032, -.0082, .0552), .0010, BLACK)
        pipe(B("tint"), [(0, -.0082, .0530), (.001, -.0130, .0522), (.001, -.0175, .0518)], [.0017, .0012, .0004], 7, c=(.75, .22, .02)); [pearl((0, -.0125 - .002 * k, .040 - .011 * k), .0014, BLACK) for k in range(2)]; blob(B("matt"), (0, 0, .0605), (.0105, .0105, .0014), 14, .05, c=(.06, .022, .010)); revolve_at = T(0, 0, .061)
        with at(revolve_at): revolve(B("matt"), [(.0070, 0), (.0066, .008), (0, .0085)], 16, c=(.06, .022, .010))
    # 2 ladder of pretzel sticks on the almond house, a bucket of sweets
    x, y, a_ = P_H[1][:3]
    with at(on(x, y, a_)):
        for sx_ in (.030, .048): pipe(B("candy"), [(sx_, -.092, -.002), (sx_, -.077, .045), (sx_, -.062, .092)], .0016, 8, c=(.20, .065, .016))
        for k in range(7): f = (k + .7) / 7.4; pipe(B("candy"), [(.028, -.092 + .030 * f - .001, .094 * f), (.050, -.092 + .030 * f - .001, .094 * f)], .0011, 7, c=(.22, .075, .02))
        with at(T(.064, -.088, 0)): revolve(B("tin"), [(.0060, 0), (.0078, .012), (.0083, .0124), (.0074, .0120), (.0056, .001)], 18); [pearl((U_(-.004, .004), U_(-.004, .004), .0115), .0030, sweet()) for _ in range(7)]
    # 3 laundry of fruit leather
    for p, z in ((p0, z0), (p1, z1)): pipe(B("candy"), [(*p[:2], z - .004), (*p[:2], z + .025), (*p[:2], z + .050)], .0017, 8, c=(.20, .065, .016))
    pipe(B("matt"), LN, .0005, 5, c=(.6, .55, .45))
    # 4 cat of liquorice on the ridge of the biscuit house
    x, y, a_, w_, l_, hw_, p_ = P_H[2][:7]
    with at(on(x, y, a_), T(0, -.030, hw_ + w_ / 2 * math.tan(p_) + .016), Rz(1.2)):
        blob(B("matt"), (0, 0, .0055), (.0052, .0040, .0070), 14, .04, c=BLACK); blob(B("matt"), (.0008, -.0010, .0135), (.0040, .0036, .0034), 12, .03, c=BLACK); [pipe(B("matt"), [(s_ * .0023 + .0008, -.001, .0155), (s_ * .0030 + .0008, -.001, .0185)], [.0014, .0003], 5, c=BLACK) for s_ in (-1, 1)]; pipe(B("matt"), [(-.004, .002, .001), (-.009, .003, .000), (-.012, .001, .004), (-.011, 0, .009)], .0010, 6, c=BLACK)
    # 5 sugar mouse with a string tail
    with at(on(.300, -.452, -2.3)): blob(B("tint"), (0, 0, .0042), (.0085, .0050, .0052), 16, .03, flat=.2, c=(.85, .42, .45)); pipe(B("tint"), [(.006, 0, .004), (.0112, 0, .0032)], [.0036, .0008], 9, c=(.85, .42, .45)); [blob(B("tint"), (.0035, s_ * .0030, .0088), (.0011, .0020, .0022), 8, .03, c=(.85, .42, .45)) for s_ in (-1, 1)]; pipe(B("matt"), curve([(-.008, 0, .003), (-.016, .003, .001), (-.024, -.002, .001), (-.031, .003, .001)] if False else [(-.008, 0), (-.016, .003), (-.024, -.002), (-.031, .003)]) @ np.array([[1, 0, 0], [0, 1, 0]]) + [0, 0, .0015], .0006, 5, c=(.6, .5, .4))
    # 6 a big biscuit with a bite taken out, crumbs beside it
    with at(on(.492, -.392, -.34, .022), Rx(1.12)):
        an = np.linspace(0, 2 * np.pi, 60, endpoint=False); q = .034 * (1 + .035 * np.cos(an * 16)); o = np.c_[q * np.cos(an), q * np.sin(an)]; bite = [np.c_[.0115 * np.cos(an) + x_, .0115 * np.sin(an) + y_] for x_, y_ in ((.022, .026), (.006, .036), (.034, .012))]; slab(B("biscuit"), o, np.eye(4), .0085, .0017, holes=bite, back=True, wob=.0008); [pearl((.017 * math.cos(k * 1.05), .017 * math.sin(k * 1.05), -.0002), .0012, (.05, .02, .01), "matt") for k in range(6)]
    for _ in range(60): q = np.array([.485, -.420]) + RNG.normal(0, .017, 2); (blob(B("biscuit"), (*q, Z(*q) + .0006), np.array([U_(.0008, .0030)] * 3) * [1, U_(.6, 1), .7], 7, .35) if np.hypot(*q) < .69 else None)
    # 7 tin star cutter half sunk in the slope, 8 icing nozzle that serves as the well
    with at(on(-.585, -.275, .4, .004), Ry(.28), Rx(1.25)):
        k = np.arange(10) * np.pi / 5 + np.pi / 2; q = np.where(np.arange(10) % 2 == 0, .030, .0150); P = resample(np.c_[q * np.cos(k), q * np.sin(k)], .0022, True)[:-1]; m = len(P); V = np.concatenate([np.c_[P * f, np.full(m, z)] for f, z in ((1, -.008), (1, .008), (1.05, .0085), (.975, .0088), (.970, -.008))]); i, j = np.meshgrid(np.arange(4), np.arange(m), indexing="ij"); x = i * m + j; y = i * m + (j + 1) % m; B("tin").add(V, np.stack([x, y, y + m, x + m], -1).reshape(-1, 4))
    with at(on(-.075, -.300, 0, -.003)): revolve(B("tin"), [(.0135, 0), (.0140, .0015), (.0130, .002), (.0105, .016), (.0062, .036), (.0050, .040), (.0042, .0395), (.0085, .016)], 40, wav=lambda a, m: 1 + .16 * np.cos(6 * a) * ((m == 5) | (m == 6)) + .05 * np.cos(6 * a) * (m == 4)); blob(B("icing"), (0, 0, .0405), (.0042, .0042, .0048), 14, .2); [pipe(B("icing"), [(0, 0, .041), (.0050 * math.cos(q), .0050 * math.sin(q), .038), (.0075 * math.cos(q), .0075 * math.sin(q), .030 - .006 * (q % 2))], [.0030, .0020, .0024], 8) for q in (.4, 2.6, 4.4)]
    # 9 sledge with parcels, pulled by the man near the lower street
    with at(on(-.082, -.388, -.12)):
        for sg in (-1, 1): pipe(B("candy"), curve([(-.018 * 0 + sg * .0085, .016), (sg * .0085, 0), (sg * .0085, -.014), (sg * .0085, -.020)]) @ np.array([[1, 0, 0], [0, 1, 0]]) + np.c_[np.zeros(43), np.zeros(43), np.interp(np.arange(43), [0, 28, 42], [.0012, .0012, .010])], .0011, 7, c=RED)
        rbox_at((0, 0, .0070), (.021, .032, .0024), "biscuit"); rbox_at((-.002, .005, .0140), (.014, .014, .0115), "tint", .2, (.55, .03, .05)); rbox_at((.003, -.007, .0125), (.011, .010, .0085), "tint", -.3, (.10, .30, .16)); rbox_at((-.001, .004, .0235), (.009, .008, .0070), "tint", .5, (.85, .80, .70))
        pipe(B("gold"), [(-.0095, .005, .0140), (-.002, .005, .0202), (.0055, .005, .0140)], .0009, 5); pipe(B("matt"), [(0, -.018, .010), (.008, -.026, .013), (.018, -.032, .017)], .0005, 5, c=(.6, .5, .35))
    # 10 half-built igloo of sugar cubes
    with at(on(-.245, -.360, .2)):
        for r in range(4):
            n_ = 11 - r; 
            for k in range(n_):
                t = .6 + (k + .5 * (r % 2)) * 2 * np.pi / n_
                if r >= 2 and (k * 7 + r) % 11 > 6 - r: continue
                q = .025 * (1 - .12 * r * r / 3); rbox_at((q * math.cos(t), q * math.sin(t), .0052 + r * .0092), (.0100, .0135, .0090), "crystal", t + U_(-.06, .06), (.80, .79, .76), .0010, 3, nz=.0007)
        [rbox_at((.044 + U_(-.006, .008), -.012 + k * .011, .0045), (.0100, .0130, .0090), "crystal", U_(0, 3), (.80, .79, .76), .0010, 3) for k in range(3)]
    # 11 bench at the pond with a forgotten scarf, 12 coffee beans as stones, 13 star anise, 14 dried orange slices, hazelnuts
    with at(on(-.150, -.372, .5)): rbox_at((0, 0, .0125), (.034, .010, .0028), "biscuit"); [rbox_at((s_ * .012, 0, .006), (.003, .009, .012), "matt", 0, (.08, .028, .012)) for s_ in (-1, 1)]; rbox_at((0, .0055, .021), (.034, .0024, .009), "biscuit"); pipe(B("matt"), [(.004, .006, .0262), (.006, .001, .0160), (.007, -.006, .0150), (.008, -.0075, .007)], .0026, 7, flat=.35, c=(.10, .28, .16))
    def bean(p, s_=.0052):
        with at(T(*p), rot()):
            for sg in (-1, 1): blob(B("candy"), (0, sg * s_ * .34, 0), (s_, s_ * .36, s_ * .52), 12, .03, c=(.045, .017, .008))
    for x, y in [(.095, -.335), (.105, -.350), (.085, -.352), (.205, -.390), (.215, -.405), (-.095, -.38), (.36, -.43), (.375, -.425), (-.415, -.40), (-.43, -.392), (.445, -.29), (-.33, -.30), (-.342, -.312), (.115, -.52), (.18, -.55), (.095, -.585), (.21, -.53)]: bean((x, y, Z(x, y) + .0022), U_(.0045, .0068))
    for x, y, r in [(.43, -.395, .0135), (-.56, -.40, .012), (.255, -.49, .011), (.10, -.63, .013), (-.35, -.245, .010), (.44, -.03, .011), (-.12, -.585, .0125)]: anise(on(x, y, U_(0, 6), .003) @ Rx(U_(-.35, -.1)), r)
    def orange(M, r=.020):
        with at(M):
            revolve(B("candy"), [(0, .0012), (r * .90, .0012), (r, .0022), (r * 1.03, 0), (r, -.0022), (r * .9, -.0012), (0, -.0012)], 40, c=(.62, .20, .015), noise=.0008)
            for k in range(9): a_ = k * 2 * np.pi / 9; u = np.linspace(-.27, .27, 5); P = [(r * .13 * math.cos(a_), r * .13 * math.sin(a_), .0016)] + [(r * .80 * math.cos(a_ + q), r * .80 * math.sin(a_ + q), .0016) for q in u]; blob(B("candy"), (r * .50 * math.cos(a_), r * .50 * math.sin(a_), .0015), .001, 6, .1, c=(.7, .3, .03)); pipe(B("candy"), np.array(P + [P[0]]), r * .045, 6, c=(.80, .36, .04), noise=.2)
    orange(on(.445, -.318, -.6, .016) @ Rx(1.18), .0185); orange(on(-.405, -.275, .5, .013) @ Rx(1.1), .0155); orange(on(.625, -.10, -1.0, .016) @ Rx(1.2), .019)
    for x, y in [(.415, -.375), (.428, -.385), (.418, -.392), (-.60, -.19), (.30, -.18)]: blob(B("matt"), (x, y, Z(x, y) + .004), (.0062, .0062, .0066), 14, .05, c=(.30, .125, .042))
    # 15 the house that is not finished: no roof yet, one roof piece leans on the wall
    with at(on(-.630, .090, .8)):
        hw_ = .066; w_ = .1; l_ = .09
        for k, (O, X, Nn, wd) in enumerate([((0, -l_ / 2, 0), (1, 0, 0), (0, -1, 0), w_), ((w_ / 2, 0, 0), (0, 1, 0), (1, 0, 0), l_), ((-w_ / 2, 0, 0), (0, -1, 0), (-1, 0, 0), l_)]):
            o = np.array([(-wd / 2, 0), (wd / 2, 0), (wd / 2, hw_), (-wd / 2, hw_)]) if k else np.array([(-wd / 2, 0), (wd / 2, 0), (wd / 2, hw_), (0, hw_ + .058), (-wd / 2, hw_)]); slab(B("ginger"), o, frame(O, X, (0, 0, 1), Nn), .008, .0026, holes=[rect(-.012, 0, .012, .042) if k == 0 else rect(-.010, .022, .010, .046)], back=True)
        slab(B("ginger"), rect(-.05, 0, .05, .075), frame((.005, -.082, -.002), (1, 0, 0), (0, .42, .907), (0, -.907, .42)), .007, .0026, back=True)
    # 16 two sugar birds on the fence, 17 parcels at doors, 18 wreaths on doors
    for x, y, a_ in ((-.535, -.336, .4), (-.515, -.336, 2.2), (.543, -.297, 1.0)):
        with at(on(x, y, a_, .0245)): blob(B("tint"), (0, 0, .0030), (.0048, .0030, .0032), 12, .03, c=(.16, .32, .55)); blob(B("tint"), (.0042, 0, .0062), .0023, 10, .02, c=(.20, .38, .60)); pipe(B("tint"), [(-.004, 0, .0035), (-.0095, 0, .0050)], [.0018, .0010], 6, c=(.12, .25, .45)); pipe(B("tint"), [(.006, 0, .0062), (.0086, 0, .0058)], [.0008, .0002], 5, c=(.8, .4, .05))
    for k in (1, 2, 4, 5, 7):
        x, y, a_, w_, l_, hw_ = P_H[k][:6]
        with at(on(x, y, a_), T(0, -l_ / 2 - .0052, min(.050, hw_ * .74) * .66), Rx(np.pi / 2)): q = np.linspace(0, 2 * np.pi, 20, endpoint=False); pipe(B("green"), np.c_[.0066 * np.cos(q), .0066 * np.sin(q), 0 * q], .0022, 9, 5, .25, 600., closed=True); [pearl((.0066 * math.cos(v), .0066 * math.sin(v), .0022), .0010, RED) for v in (0.4, 1.7, 2.9, 4.3, 5.5)]
        with at(on(x, y, a_), T(w_ * .36, -l_ / 2 - .015, .005)): rbox_at((0, 0, 0), (.012, .011, .010), "tint", .3, sweet()); rbox_at((.002, 0, .0078), (.008, .008, .006), "tint", -.2, (.8, .76, .68))
    # 19 rolling pin far behind like a fallen log, bigger than the houses
    with at(T(.30, .575, float(h0(np.array([.30]), np.array([.575]))[0]) + .055), Rz(-.35), Ry(np.pi / 2)): revolve(B("cinnamon"), [(0, -.20), (.012, -.198), (.014, -.17), (.010, -.145), (.028, -.140), (.030, -.13), (.030, .13), (.028, .14), (.010, .145), (.014, .17), (.012, .198), (0, .20)], 40, rr=.95)
@task
def grains():
    # coarse sugar on the ground, in the drifts and on the street
    n_ = 13000; q = RNG.normal(0, 1, (n_, 2)); ang = RNG.uniform(0, 6.28, n_); rd = .69 * np.sqrt(RNG.random(n_)); X = rd * np.cos(ang); Y = rd * np.sin(ang); keep = (Y < .30); X, Y = X[keep], Y[keep]; zz = height(X, Y); ro = np.sqrt(((X - POND[0]) / POND[2]) ** 2 + ((Y - POND[1]) / POND[3]) ** 2); keep = ro > 1.22; X, Y, zz = X[keep], Y[keep], zz[keep]; sz_ = np.exp(RNG.normal(-6.75, .32, len(X)))
    VV, FF, k = [], [], 0
    for x, y, z, s_ in zip(X, Y, zz, sz_): V, F, E = CRY[int(RNG.integers(3))]; VV.append(app(T(x, y, z + s_ * .15) @ rot() @ Sc(s_), V)); FF.append(F + k); k += len(V)
    B("crystal").add(np.concatenate(VV), np.concatenate(FF), 1, .5, (.86, .86, .88))
    # pearls and sprinkles somebody spilled on the square
    for _ in range(90): q = np.array([-.03, -.335]) + RNG.normal(0, (.030, .018), 2); pipe(B("tint"), app(on(*q, U_(0, 6), .0010), [(-.0022, 0, 0), (0, 0, 0), (.0022, 0, 0)]), .0007, 5, c=np.array(sweet()) * 1.2, noise=0)
HERE = "/root/work/christmas/w_ginger/static"
def run(nm):
    t = tmod.time(); Bag.all.clear(); CUR[:] = [np.eye(4)]; LOD[0] = 1.0; RNG.bit_generator.state = np.random.default_rng(zlib.crc32(nm.encode())).bit_generator.state; TASKS[nm](); lim_ = .7848 if nm in ("cake", "ground") else .7815
    for b in Bag.all.values(): b.V = [v * np.minimum(1, lim_ / np.maximum(np.linalg.norm(v, axis=1), 1e-6))[:, None].astype(np.float32) for v in b.V]
    d = {f"{k}|{j}": v for k, b in Bag.all.items() if b.V for j, v in zip("VFERC", b.arrays())}; np.savez(f"{HERE}/{nm}.tmp.npz", **d); os.replace(f"{HERE}/{nm}.tmp.npz", f"{HERE}/{nm}.npz"); return nm, tmod.time() - t, sum(len(v) for k, v in d.items() if k.endswith("|F"))
if __name__ == "__main__":
    os.makedirs(HERE, exist_ok=True); want = [n for n in TASKS if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]; big = ["ground", "church_", "cake", "ice", "clock", "stories", "edges"]; want.sort(key=lambda n: big.index(n) if n in big else 99)
    if not sys.argv[1:] or "ground" in sys.argv[1:]:
        with mp.get_context("fork").Pool(36) as p:
            def HP(x, y): q = p.map(_row, list(zip(np.array_split(x, 144), np.array_split(y, 144))), 1); return [np.concatenate([k[i] for k in q]) for i in range(3)]
            Bag.all.clear(); ground(); b = Bag.all["sugar"]; np.savez(f"{HERE}/ground.npz", **{f"sugar|{j}": v for j, v in zip("VFERC", b.arrays())}); say("ground")
    with mp.get_context("fork").Pool(24, maxtasksperchild=4) as p: R_ = list(p.imap_unordered(run, want))
    R_.sort(key=lambda q: -q[1]); print("slowest", [(a, round(b, 1)) for a, b, c in R_[:8]]); print("most triangles", [(a, c) for a, b, c in sorted(R_, key=lambda q: -q[2])[:14]]); say("static done", sum(q[2] for q in R_))
