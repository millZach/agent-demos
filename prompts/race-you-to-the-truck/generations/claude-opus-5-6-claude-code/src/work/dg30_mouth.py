"""dg30_mouth.py: the inside of his mouth: lips, gums, teeth, corner folds (all in the head's frame a right, b forward, c up; lower half in the jaw's own frame, turned by the open mouth).
build(add, hb): adds the pieces to dg30_parts.  lips(): points on the lip folds in bind space (for dg30_fur: where hair ends)"""
import numpy as np
import dg30_body as D
from dg30_body import *
from scipy.ndimage import gaussian_filter1d
hb = lambda P: to_bind(H0 + np.atleast_2d(P) @ HX.T, np.repeat(D.HW[None], len(np.atleast_2d(P)), 0)); rng = np.random.default_rng(5)
def J(P): P = np.asarray(P, float); b, c = D.jaw(P[..., 1], P[..., 2]); return np.stack([P[..., 0], b, c], -1)
I_ = lambda P: np.asarray(P, float)
def path(st, n):
    st = np.array(st, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(st[:, :3], axis=0), axis=1))]; return PchipInterpolator(l / l[-1], st)(np.linspace(0, 1, n))
def both(st): st = np.array(st, float); m = st[::-1].copy(); m[:, 0] *= -1; return np.concatenate([st, m[1:]]) if abs(st[-1, 0]) < 1e-9 else np.concatenate([st, m])          # right side from the back to the front, then the left side
# ---- where things run (right side, back to front).  lower: jaw frame
ROW = [(.0212, .060, -.0335), (.0205, .066, -.0335), (.0186, .080, -.0332), (.0168, .095, -.0328), (.0150, .1095, -.0324), (.0138, .120, -.0321), (.0128, .1285, -.0319), (.0122, .135, -.0318), (.0113, .1445, -.0318), (.0086, .1498, -.0320), (.0050, .1526, -.0321), (0, .1536, -.0322)]
LIP = [(.0282, .0610, -.0350), (.0270, .066, -.0350), (.0242, .080, -.0350), (.0222, .095, -.0347), (.0202, .1095, -.0343), (.0188, .120, -.0341), (.0176, .1285, -.0340), (.0167, .135, -.0341), (.0151, .1445, -.0344), (.0122, .1535, -.0348), (.0070, .1588, -.0350), (0, .1602, -.0351)]
UROW = [(.0250, .066, -.0245), (.0236, .080, -.0232), (.0206, .095, -.0222), (.0180, .110, -.0215), (.0162, .124, -.0208), (.0152, .1415, -.0205), (.0120, .1550, -.0208), (.0060, .1618, -.0212), (0, .1635, -.0213)]
ULIP = [(.0290, .0610, -.0430), (.0268, .0720, -.0392), (.0240, .0920, -.0348), (.0202, .1200, -.0318), (.0164, .1480, -.0294), (.0112, .1640, -.0268), (.0045, .1692, -.0250), (0, .1700, -.0246)]
CORNER = (.0287, .0565, -.0480)
def tube(P, rs, ru, up, no=20, sq=.85):
    """soft tube: rs sideways, ru up; up = direction"""
    T = nrm(np.gradient(P, axis=0)); S = nrm(np.cross(T, up)); U = np.cross(S, T); a = np.linspace(0, 2 * np.pi, no, endpoint=False); ca, sa = np.cos(a), np.sin(a); x, y = np.sign(ca) * np.abs(ca) ** sq, np.sign(sa) * np.abs(sa) ** sq; return P[:, None] + S[:, None] * (rs[:, None] * x[None])[..., None] + U[:, None] * (ru[:, None] * y[None])[..., None], np.tile(y, len(P))
def quads(r, c, loop=False): j = np.arange(c if loop else c - 1); i = np.arange(r - 1); I, K = np.meshgrid(i, j, indexing="ij"); a, b = I * c + K, I * c + (K + 1) % c; q = np.stack([a, b, b + c, a + c], -1).reshape(-1, 4); return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def out(v, f):
    """faces turned outwards"""
    c = v.mean(0); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); return f if (n * (v[f].mean(1) - c)).sum() > 0 else f[:, ::-1]
def lowlip(n=420):
    full = path(both([(CORNER[0], .0572, -.0312)] + LIP), n); b = full[:, 1]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(full, axis=0), axis=1))]; back = sm((.112 - b) / .025); bump = np.clip(np.sin(2 * np.pi * s / .0041 + .8 * np.sin(s * 420)), 0, 1) ** 1.3 * (.6 + .5 * noise(np.stack([s, 0 * s, 0 * s], 1), 300, 3)).clip(.2, 1.2) * back * .0013; ru = np.interp(b, [.057, .070, .10, .145, .160], [.0030, .0040, .0042, .0037, .0032]) + .0005 * noise(full, 90, 4) + .0003 * noise(full, 260, 5) + bump; rs = np.interp(b, [.057, .075, .145, .160], [.0022, .0028, .0025, .0024]) + .4 * bump; P, y = tube(full, rs, ru, np.array([0, 0, 1.0]), 22); P[..., 2] += (bump * .5)[:, None]; return J(P), y, b
def uplip(n=360):
    full = path(both([CORNER] + ULIP), n); b = full[:, 1]; ru = np.interp(b, [.056, .075, .12, .165], [.0030, .0032, .0028, .0022]) + .0002 * noise(full, 140, 6); rs = np.interp(b, [.056, .075, .165], [.0022, .0024, .0020]); P, y = tube(full, rs, ru, np.array([0, 0, 1.0]), 18); return P, y, b
def lips(): return np.concatenate([hb(lowlip()[0].reshape(-1, 3)), hb(uplip()[0].reshape(-1, 3))])
# ---- teeth: profile of the crown seen from the side (place -1 back .. 1 front, height 0..1)
def cusps(y, L):
    h = np.zeros_like(y)
    for c, w0, w1, H in L: d = np.where(y < c, (c - y) / w0, (y - c) / w1); h = np.maximum(h, H * np.clip(1 - d, 0, 1) ** .82)
    return h
PRE = [(.02, .86, .74, 1.0), (-.66, .32, .5, .44), (-.90, .10, .3, .24), (.74, .4, .24, .30)]; CARN = [(-.02, .50, .34, 1.0), (.52, .40, .46, .74), (-.62, .36, .5, .40), (-.88, .12, .3, .26)]; MOL = [(.35, .6, .6, 1.0), (-.45, .5, .6, .72)]; PM1 = [(.1, 1.0, .85, 1.0)]
def blade(length, height, thick, prof, ny=46, nt=11):
    """flattened crown: x along the row, y outwards, z up; the base goes on 3.5 mm down into the gum"""
    y = np.linspace(-1, 1, ny); h = gaussian_filter1d(cusps(np.linspace(-1, 1, ny), prof), 1.1, mode="nearest"); base = np.clip(1 - np.abs(y) ** 3.2, 0, 1) ** .5; t = np.r_[np.linspace(-1, 1, nt), np.linspace(1, -1, nt)[1:]]; side = np.r_[np.ones(nt), -np.ones(nt - 1)]; side[nt - 1] = 0; V = np.empty((ny, len(t), 3))
    for k, (tt, sd) in enumerate(zip(t, side)): z = np.where(tt > 0, h * height * tt, .0035 * tt); th = np.where(tt > 0, 1 - .86 * tt ** 1.25, 1.0); V[:, k, 0] = y * length / 2 * (1 - .10 * max(-tt, 0) ** 1.0); V[:, k, 1] = sd * thick / 2 * base * th * (1.10 if 0 <= tt < .35 else 1.0); V[:, k, 2] = z
    V[:, :, 1] = gaussian_filter1d(V[:, :, 1], .8, axis=1, mode="nearest"); return V, np.clip(np.tile(t, (ny, 1)), 0, 1) * h[:, None]
def canine(L, r, bend, nt=22, no=20):
    t = np.r_[np.linspace(-.22, 0, 4)[:-1], np.linspace(0, 1, nt)]; a = np.linspace(0, 2 * np.pi, no, endpoint=False); tt = np.clip(t, 0, 1); R = r * (np.clip(1 - tt ** 1.75, 0, 1) ** .78 + .055) * np.where(t < 0, .96, 1); ax = np.stack([bend[0] * tt ** 1.9, bend[1] * tt ** 1.7, L * t], 1); T = nrm(np.gradient(ax, axis=0)); e1 = nrm(np.cross(np.array([0, 1.0, 0]), T)); e2 = np.cross(T, e1); return ax[:, None] + R[:, None, None] * (1.16 * np.cos(a)[None, :, None] * e1[:, None] + .88 * np.sin(a)[None, :, None] * e2[:, None]), np.repeat(tt[:, None], no, 1)
IV, YE = A(.62, .58, .49), A(.47, .385, .255)
def build(add):
    def put(V, h, F, pos, tan, outw, lean, jaw, kind="blade"):
        """local (along the row, outwards, up) -> head"""
        up = np.array([0, 0, 1.0 if jaw else -1.0]); tan, outw = nrm(np.array(tan, float)), nrm(np.array(outw, float)); u = nrm(up + outw * lean); o = nrm(outw - u * (outw @ u)); P = np.array(pos) + V[..., 0:1] * tan + V[..., 1:2] * o + V[..., 2:3] * u; P = P.reshape(-1, 3); P = J(P) if jaw else P; hh = h.ravel(); root = 1 - sm((hh - .02) / .50); col = IV * (1 - root)[:, None] + YE * root[:, None]; col = col * (1 + .045 * noise(P, 420, 7) + .05 * noise(P, 90, 8))[:, None]; v = hb(P); add("tooth", v, out(v, F), D.HW, col=col)
    def row(st, jaw, teeth, inc, can, seed):
        r_ = np.random.default_rng(seed); pc = path(st, 500)
        for sg in (1, -1):
            for b, L, H, th, prof in teeth: i = np.abs(pc[:, 1] - b).argmin(); t = nrm(pc[min(i + 6, 499)] - pc[max(i - 6, 0)]); n = np.array([t[1], -t[0], 0]); n = n * np.sign(n[0]); m = np.array([sg, 1, 1]); V, h = blade(L * r_.uniform(.96, 1.04), H * r_.uniform(.94, 1.06), th, prof); put(V, h, quads(*V.shape[:2]), pc[i] * m, t * m, n * m, .20 if jaw else .10, jaw)
            for b, x, W, H in inc: i = np.abs(pc[:, 0] - x).argmin(); t = nrm(pc[min(i + 6, 499)] - pc[max(i - 6, 0)]); n = np.array([t[1], -t[0], 0]); n = n * np.sign(n[1] + 1e-9); m = np.array([sg, 1, 1]); V, h = blade(W, H, .0030, [(0, 1.0, 1.0, 1.0), (.62, .5, .38, .86), (-.62, .38, .5, .86)], 22, 9); put(V, h, quads(*V.shape[:2]), pc[i] * m, t * m, n * m, .16, jaw)
            b, L, r, out_, back = can; i = np.abs(pc[:, 1] - b).argmin(); V, h = canine(L, r, (-back, 0)); t = np.array([0, 1.0, 0]); V[..., 1] += out_ * np.clip(h, 0, 1) ** 1.3; put(V, h, quads(*V.shape[:2], True), pc[i] * np.array([sg, 1, 1]), t * np.array([sg, 1, 1]), np.array([sg, 0, 0]), .16, jaw)
    LT = [(.1350, .0042, .0036, .0028, PM1), (.1284, .0074, .0060, .0034, PRE), (.1198, .0092, .0070, .0038, PRE), (.1092, .0108, .0082, .0043, PRE), (.0946, .0172, .0108, .0056, CARN), (.0812, .0084, .0046, .0058, MOL), (.0744, .0044, .0028, .0042, MOL)]; UT = [(.1310, .0044, .0036, .0028, PM1), (.1215, .0088, .0060, .0035, PRE), (.1110, .0104, .0070, .0040, PRE), (.0960, .0176, .0100, .0062, CARN), (.0800, .0110, .0050, .0080, MOL)]
    row(ROW, True, LT, [(0, .0020, .0036, .0052), (0, .0055, .0040, .0056), (0, .0088, .0044, .0060)], (.1448, .0145, .0027, .0026, .0042), 1); row(UROW, False, UT, [(0, .0024, .0044, .0062), (0, .0070, .0048, .0066), (0, .0112, .0054, .0076)], (.1415, .0148, .0028, .0010, .0042), 2)
    # gums: a rounded ridge that rises in small arches between the teeth; pink with black patches
    def gum(st, jaw, places, n=620):
        full = path(both(st), n); sgn = 1 if jaw else -1; pc = np.abs(full[:, 0]); b = full[:, 1]; near = np.full(n, 9.0); L_ = np.full(n, .004)
        for q, L in places: d = (np.abs(b - q[1]) + np.abs(pc - q[0])) / (L / 2) if q[1] > .147 else np.abs(b - q[1]) / (L / 2); m = d < near; near[m] = d[m]; L_[m] = L
        arch = sm((np.clip(near, 0, 1.15) - .45) / .7) * .0019; collar = (1 - sm((near - .5) / .6)) * .0007; full[:, 2] += sgn * (arch - .0022); ru = np.full(n, .0046); rs = np.interp(b, [.06, .10, .15], [.0040, .0036, .0030]) + collar; P, y = tube(full, rs, ru, np.array([0, 0, 1.0]), 26, .95); P = P + (.00035 * noise(P.reshape(-1, 3), 260, 9) + .0002 * noise(P.reshape(-1, 3), 700, 10)).reshape(n, 26, 1) * np.array([.6, .6, 1]); P = P.reshape(-1, 3); k = noise(P, 105, 11) + .55 * noise(P, 260, 12) + .30 * noise(P, 620, 13); blk = sm((k + .02) / .30); pink = A(.36, .175, .168) * (1 + .10 * noise(P, 200, 14))[:, None]; col = pink * (1 - blk)[:, None] + A(.016, .012, .013) * blk[:, None]; v = hb(J(P) if jaw else P); f = quads(n, 26, True); add("gum", v, out(v, f), D.HW, col=col)
    lp = path(ROW, 500); up_ = path(UROW, 500); at = lambda pc, b: pc[np.abs(pc[:, 1] - b).argmin()]; atx = lambda pc, x: pc[np.abs(pc[:, 0] - x).argmin()]
    gum(ROW, True, [(at(lp, b), L) for b, L, *_ in LT] + [(at(lp, .1448), .0070)] + [(atx(lp, x), .0040) for x in (.0020, .0055, .0088)]); gum(UROW, False, [(at(up_, b), L) for b, L, *_ in UT] + [(at(up_, .1415), .0072)] + [(atx(up_, x), .0048) for x in (.0024, .0070, .0112)])
    # lips: black wet folds of bare skin
    LC = A(.0125, .0105, .0110)
    for P, y, b in (lowlip(), uplip()): n, no = P.shape[:2]; P = P.reshape(-1, 3); v = hb(P); add("lip", v, out(v, quads(n, no, True)), D.HW, col=LC * (1 + .25 * noise(P, 150, 15) + .15 * noise(P, 500, 16)).clip(.5, 1.6)[:, None])
    # corner of the mouth: a fold stretched between the jaws
    lo = path([(CORNER[0], .0572, -.0312)] + LIP[:5], 60); lo = J(lo); hi = path([CORNER] + ULIP[:4], 60)
    for sg in (1, -1):
        v_ = np.linspace(-1, 1, 34); k_ = np.linspace(0, 1, 26); Vv, Kk = np.meshgrid(v_, k_, indexing="ij"); s = Kk * (.16 + .62 * np.abs(Vv) ** 1.7); gt = lambda Y: np.stack([np.interp(s, np.linspace(0, 1, 60), Y[:, i]) for i in range(3)], -1); t = (Vv + 1)[..., None] / 2; P = gt(lo) * (1 - t) + gt(hi) * t; P[..., 0] -= .0042 * (1 - Vv ** 2) * (.4 + .6 * Kk) + .0007 * np.sin(9 * Vv + 5 * Kk); P[..., 1] -= .0030 * (1 - Kk) * (1 - Vv ** 2); P = P.reshape(-1, 3) * np.array([sg, 1, 1]); add("lip", hb(P), quads(34, 26), D.HW, col=LC * .9)
