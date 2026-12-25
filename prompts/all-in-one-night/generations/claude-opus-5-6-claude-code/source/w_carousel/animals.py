"""carved animals of the north, soft solids with paint, real metres, forward +x, up z, pole through the origin. python in Blender. Cached as npz"""
import sys, os, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from tl import vn
import openvdb
ZM = .52; GOLD = (.83, .52, .14); DARK = (.03, .025, .03); IV = (.80, .72, .56)
class Vol:
    """distance field with a colour (rgb) and a kind (0 paint, 1 gold leaf, 2 gem/glass) per cell"""
    def __init__(s, lo, hi, v):
        s.lo = np.array(lo, float); s.v = v; s.n = np.ceil((np.array(hi, float) - s.lo) / v).astype(int) + 1; s.big = max(v * 7, .15)
        s.f = np.full(s.n, s.big, np.float32); s.c = np.zeros((*s.n, 4), np.float32); s.col = (.5, .5, .5); s.kind = 0.0
    def axes(s, sl=None): return [s.lo[i] + s.v * np.arange(*(sl[i].indices(s.n[i]) if sl else (0, s.n[i])), dtype=np.float32) for i in range(3)]
    def grid(s, sl=None): a = s.axes(sl); return a[0][:, None, None], a[1][None, :, None], a[2][None, None, :]
    def _box(s, lo, hi):
        a = np.clip(np.floor((np.asarray(lo) - s.lo) / s.v).astype(int), 0, s.n); b = np.clip(np.ceil((np.asarray(hi) - s.lo) / s.v).astype(int) + 1, 0, s.n)
        return None if (b <= a).any() else tuple(slice(i, j) for i, j in zip(a, b))
    def join(s, sl, d, k, col=None, kind=None):
        f = s.f[sl]; w = d < f; c = s.c[sl]; c[w] = (*(col or s.col), s.kind if kind is None else kind); s.c[sl] = c
        h = np.clip(k - np.abs(f - d), 0, None) / k * (np.maximum(f, d) < s.big * .99) if k > 0 else 0; s.f[sl] = np.minimum(f, d) - h * h * k * .25
    def cap(s, a, b, ra, rb=None, k=.04, sc=(1, 1, 1), **q):
        rb = ra if rb is None else rb; a = np.asarray(a, float); b = np.asarray(b, float); sc = np.asarray(sc, float); m = max(ra, rb) * sc.max() + s.big + k; sl = s._box(np.minimum(a, b) - m, np.maximum(a, b) + m)
        if sl is None: return
        X, Y, Z = s.grid(sl); A = a / sc; D = b / sc - A; L = max(D @ D, 1e-12); x, y, z = X / sc[0] - A[0], Y / sc[1] - A[1], Z / sc[2] - A[2]; t = np.clip((x * D[0] + y * D[1] + z * D[2]) / L, 0, 1)
        s.join(sl, ((np.sqrt((x - t * D[0]) ** 2 + (y - t * D[1]) ** 2 + (z - t * D[2]) ** 2) - (ra + (rb - ra) * t)) * sc.min()).astype(np.float32), k, **q)
    def ell(s, c, r, k=.04, **q): r = np.asarray(r, float); m = r.min(); s.cap(c, np.asarray(c, float) + 1e-6, m, None, k, r / m, **q)
    def chain(s, P, R, k=.04, **q):
        R = np.broadcast_to(R, len(P))
        for i in range(len(P) - 1): s.cap(P[i], P[i + 1], R[i], R[i + 1], k, **q)
    def both(s, P, R, k=.04, **q):
        P = np.asarray(P, float); s.chain(P, R, k, **q); s.chain(P * [1, -1, 1], R, k, **q)
    def layer(s, t, reg, col, kind=0.0, k=.008):
        """a cloth or strap of thickness t lying on the solid where reg(x,y,z) < 0"""
        g = s.grid(); b = getattr(s, 'base', s.f); d = np.maximum(b - t, np.broadcast_to(reg(*g), s.f.shape)).astype(np.float32); s.join((slice(None),) * 3, d, k, col, kind)
    def paint(s, reg, col, soft=.0, kind=0.0):
        g = np.broadcast_to(reg(*s.grid()), s.f.shape); w = np.clip(.5 - g / max(soft, 1e-5), 0, 1)[..., None]; s.c = s.c * (1 - w) + np.array([*col, kind], np.float32) * w
    def carve(s, fn): s.f = s.f + fn(*s.grid()).astype(np.float32)
    def mesh(s):
        g = openvdb.FloatGrid(float(s.big)); g.copyFromArray(np.ascontiguousarray(s.f)); P, Q = g.convertToQuads(0.0); i = np.clip(np.rint(P).astype(int), 0, s.n - 1)
        # colour a hair inside so the paint edge is clean
        return (P * s.v + s.lo).astype(np.float32), Q[:, ::-1].astype(np.int32), s.c[i[:, 0], i[:, 1], i[:, 2]]
def fur(v, amp, fx=9., fz=26., seed=1, lim=lambda x, y, z: 1.0):
    """tufts cut with a gouge: long waves along the body"""
    X, Y, Z = np.meshgrid(*v.axes(), indexing="ij"); m = v.f < .03; P = np.stack([X[m], Y[m], Z[m]], 1); w = vn(P, 4.0, seed, 2) * .22
    q = np.abs(np.sin((P[:, 2] + .45 * P[:, 0] + w) * fz + 2.2 * np.sin(P[:, 0] * fx + 5 * w))) ** .7; q += .5 * vn(P * [6, 22, 22], 1.0, seed + 3, 2); L = lim(P[:, 0], P[:, 1], P[:, 2]); v.f[m] += (amp * (1 - q) * L).astype(np.float32); s = v.c[m]; s[:, :3] *= (1 - .38 * np.clip(1 - q, 0, 1) * np.clip(L, 0, 1))[:, None]; v.c[m] = s
def eye(v, p, r=.021):
    for y in (1, -1): q = np.array(p) * [1, y, 1]; v.ell(q, (r * 1.3,) * 3, .004, col=DARK); v.ell(q + [.004, y * .009, .004], (r * .95,) * 3, .001, col=(.30, .13, .02), kind=2); v.ell(q + [.012, y * .020, .010], (r * .42,) * 3, 0, col=(.01, .01, .01), kind=2)
def tack(v, main, trim, zb=-.02, w=.30, top=.22, xs=(-.06, .10), chest=None, seat=True):
    """blanket, saddle, girth, breast strap with studs and stones"""
    v.base = v.f.copy(); sc = lambda x: .035 * np.abs(np.sin((x + .02) * 22))
    v.layer(.020, lambda x, y, z: np.maximum(np.maximum(np.abs(x) - w, z - ZM), zb - z - sc(x)), trim, 0); v.layer(.032, lambda x, y, z: np.maximum(np.maximum(np.abs(x) - (w - .022), z - ZM), zb + .035 - z - sc(x)), GOLD, 1); v.layer(.038, lambda x, y, z: np.maximum(np.maximum(np.abs(x) - (w - .042), z - ZM), zb + .058 - z - sc(x)), main, 0)
    v.layer(.030, lambda x, y, z: np.abs(x - .02) - .028, (.16, .05, .03)); v.layer(.040, lambda x, y, z: np.abs(np.abs(x - .02) - .024) - .005, GOLD, 1)
    if chest: # (x0, slope): strap round the chest
        x0, sl = chest
        for q, t, c, kd in ((.040, .026, main, 0), (.050, .032, GOLD, 1), (.030, .038, main, 0)): v.layer(t, lambda x, y, z, q=q: np.maximum(np.abs(z - (x - x0) * sl) - q, np.maximum(.20 - x, x - .58)), c, kd)
    if seat:
        for a, b, r, sc_, c, kd in (((-.13, 0, top + .01), (.13, 0, top + .01), .085, (1.1, 1.35, .55), (.33, .05, .04), 0), ((-.19, 0, top + .06), (-.21, 0, top + .16), .042, (.6, 2.6, 1), GOLD, 1), ((.17, 0, top + .05), (.21, 0, top + .13), .036, (.7, 1.9, 1), GOLD, 1)): v.cap(a, b, r, None, .012, sc_, col=c, kind=kd)
def gem(v, P, r=.024, col=(.35, .02, .55)):
    for p in P:
        for y in (1, -1): q = np.array(p) * [1, y, 1]; v.ell(q, (r * 1.45,) * 3, 0, col=GOLD, kind=1); v.ell(q + [0, y * r * .8, 0], (r,) * 3, 0, col=col, kind=2)
def snap(v, x, z, y0=.6):
    """y of the surface at (x, z), coming from the side"""
    i = int(round((x - v.lo[0]) / v.v)); k = int(round((z - v.lo[2]) / v.v)); r = v.f[i, :, k]; w = np.where(r < 0)[0]; return (v.lo[1] + v.v * w[-1]) if len(w) else 0.
def gems(v, XZ, **q): gem(v, [(x, snap(v, x, z), z) for x, z in XZ], **q)
def reindeer(vx, coat=(.20, .105, .055), pale=(.66, .56, .43), main=(.30, .015, .10), trim=(.10, .02, .22)):
    v = Vol((-1.1, -.55, -1.0), (1.35, .55, 1.5), vx); v.col = coat; v.chain([(-.44, 0, .02), (-.1, 0, -.045), (.22, 0, -.03), (.40, 0, .02)], [.205, .225, .235, .20], .08)
    v.chain([(.40, 0, .05), (.60, 0, .26), (.74, 0, .47)], [.18, .135, .105], .08, col=pale); v.chain([(.46, 0, -.12), (.64, 0, .08), (.76, 0, .30)], [.10, .085, .05], .07, col=pale)
    v.chain([(.80, 0, .54), (.92, 0, .49), (1.08, 0, .39), (1.13, 0, .365)], [.105, .088, .062, .056], .05, col=coat); v.ell((1.165, 0, .385), (.030, .034, .026), .012, col=DARK); v.chain([(.86, 0, .435), (1.07, 0, .325)], [.055, .036], .03, col=pale)
    v.both([(.76, .085, .60), (.70, .19, .645), (.675, .235, .625)], [.030, .038, .012], .015, col=coat); eye(v, (.885, .072, .555))
    B = np.array([(.80, .045, .62), (.70, .12, .74), (.55, .25, .90), (.50, .36, 1.08), (.62, .40, 1.27), (.74, .36, 1.36)]); v.both(B, [.030, .028, .026, .024, .019, .009], .02, col=GOLD, kind=1)
    for a, b, c in ((B[1], (.86, .13, .84), (.98, .10, .92)), (B[1], (.90, .10, .77), (1.03, .07, .83)), (B[3], (.36, .40, 1.17), (.32, .38, 1.28)), (B[2] * .5 + B[3] * .5, (.40, .36, .97), (.33, .40, 1.03)), (B[4], (.50, .44, 1.36), (.50, .43, 1.45)), (B[4], (.72, .44, 1.40), (.76, .44, 1.47))): v.both([a, b, c], [.021, .017, .007], .018, col=GOLD, kind=1)
    v.both([(.34, .11, -.06), (.52, .13, -.24), (.70, .13, -.30)], [.12, .072, .046], .06); v.both([(.70, .13, -.30), (.60, .13, -.52), (.50, .13, -.62)], [.044, .032, .034], .02, col=pale); v.both([(.50, .13, -.62), (.44, .13, -.67)], [.043, .040], .008, col=DARK)
    v.both([(-.42, .10, -.02), (-.34, .135, -.27), (-.64, .13, -.44)], [.17, .10, .050], .06); v.both([(-.64, .13, -.44), (-.78, .13, -.70), (-.86, .13, -.80)], [.046, .033, .036], .02, col=pale); v.both([(-.86, .13, -.80), (-.92, .13, -.84)], [.045, .042], .008, col=DARK)
    v.chain([(-.62, 0, .10), (-.72, 0, .16), (-.76, 0, .10)], [.055, .050, .02], .03, col=pale); fur(v, .0065, 9., 60., lim=lambda x, y, z: np.clip((z + .45) * 5, .15, 1) * np.where((z > .62), .1, 1) * np.where((x > .85) & (z > .3), .25, 1)); v.paint(lambda x, y, z: np.maximum(z + .17 + .06 * np.sin(x * 9), np.abs(x) - .5), pale, .05)
    tack(v, main, trim, chest=(.10, .35)); gems(v, [(.30, .07), (.40, .10), (-.21, .04), (.23, .02), (0.02, .02)])
    # collar with bells
    for q, t, c, kd in ((.034, .022, main, 0), (.040, .016, GOLD, 1)): v.layer(t, lambda x, y, z, q=q: np.maximum(np.abs((x - .55) * .68 + (z - .20) * .73) - q, .1 - x), c, kd)
    for y in np.linspace(-.12, .12, 5): v.ell((.70 - 1.6 * y * y, y, .085 + 2.0 * y * y), (.030,) * 3, 0, col=GOLD, kind=1)
    return v
def bear(vx, coat=(.78, .73, .62), main=(.10, .03, .30), trim=(.33, .03, .05)):
    v = Vol((-1.15, -.55, -.95), (1.30, .55, .75), vx); v.col = coat; v.chain([(-.48, 0, .06), (-.10, 0, .0), (.26, 0, .02), (.44, 0, .10)], [.275, .275, .265, .235], .10)
    v.chain([(.44, 0, .13), (.66, 0, .22), (.82, 0, .30)], [.215, .175, .145], .10); v.chain([(.84, 0, .33), (.98, 0, .29), (1.13, 0, .235)], [.135, .092, .065], .06); v.ell((1.195, 0, .262), (.034, .040, .028), .012, col=DARK); v.cap((.99, 0, .20), (1.12, 0, .165), .045, .035, .02, col=(.55, .45, .38)); v.layer(.002, lambda x, y, z: np.maximum(np.abs(z - (.215 - .10 * (x - 1.05))) - .006, 1.03 - x), DARK)
    v.both([(.78, .105, .44), (.765, .125, .47)], [.050, .044], .02); v.both([(.80, .115, .465), (.805, .118, .468)], [.026, .026], 0, col=(.30, .20, .19)); eye(v, (.955, .077, .355), .018)
    v.both([(.36, .15, -.04), (.50, .17, -.32), (.58, .17, -.60)], [.17, .115, .088], .07); v.both([(.58, .17, -.66), (.68, .17, -.70)], [.088, .070], .03); v.both([(-.46, .15, -.0), (-.38, .175, -.34), (-.62, .17, -.58)], [.21, .135, .088], .07); v.both([(-.62, .17, -.64), (-.52, .17, -.69)], [.085, .070], .03)
    for x0, z0 in ((.735, -.725), (-.465, -.715)):
        for d in (-.036, -.012, .012, .036): v.both([(x0 - 3 * d * d * 4, .17 + d, z0), (x0 + .035 - 12 * d * d, .17 + d, z0 - .025)], [.014, .006], .003, col=DARK)
    v.ell((-.76, 0, .12), (.06, .055, .06), .04); fur(v, .0045, 12., 70., 5, lambda x, y, z: np.where(x > .9, .2, 1) * np.clip((z + .72) * 6, .1, 1)); tack(v, main, trim, -.05, .31, .28, chest=(-.08, .30)); gems(v, [(.33, .11), (.44, .14), (-.21, .03), (.23, .03), (0.02, .03)], col=(.02, .25, .10))
    for q, t, c, kd in ((.036, .026, trim, 0), (.042, .018, GOLD, 1)): v.layer(t, lambda x, y, z, q=q: np.maximum(np.abs((x - .62) * .85 + (z - .20) * .5) - q, .1 - x), c, kd)
    return v
def canine(vx, coat, belly, sock, tail, tip, main, trim, wolf=False):
    v = Vol((-1.45, -.5, -.95), (1.25, .5, .95), vx); v.col = coat; g = 1.08 if wolf else 1.0; v.chain([(-.44, 0, .04), (-.12, 0, .0), (.20, 0, -.04), (.40, 0, .03)], np.array([.165, .165, .205, .175]) * g, .08); v.chain([(.40, 0, .06), (.56, 0, .20), (.68, 0, .33)], np.array([.16, .13, .11]) * g, .08)
    v.chain([(.38, 0, -.10), (.55, 0, .04), (.68, 0, .22)], [.10, .09, .06], .06, col=belly); z = .0 if not wolf else -.03; v.ell((.76, 0, .40 + z), (.135, .125, .115), .05); v.chain([(.83, 0, .385 + z), (.98, 0, .34 + z), (1.09, 0, .315 + z)], [.085, .052, .034] if not wolf else [.095, .066, .046], .04); v.ell((1.13, 0, .33 + z), (.024, .026, .022), .008, col=DARK)
    v.chain([(.80, .0, .315 + z), (.97, 0, .275 + z), (1.05, 0, .265 + z)], [.065, .032, .022], .02, col=belly); v.both([(.74, .095, .34 + z), (.80, .085, .33 + z)], [.055, .04], .03, col=belly)
    e = 1.0 if not wolf else .78; v.both([(.70, .075, .47 + z), (.675, .105, .47 + z + .12 * e), (.665, .118, .47 + z + .205 * e)], [.056, .042, .010], .02, sc=(.65, 1, 1)); v.both([(.722, .080, .49 + z), (.70, .106, .49 + z + .10 * e), (.69, .114, .49 + z + .16 * e)], [.034, .024, .006], 0, col=DARK, sc=(.65, 1, 1)); eye(v, (.868, .068, .435 + z), .016)
    w = 1.25 if wolf else 1.0; v.both([(.34, .095, -.06), (.55, .11, -.22), (.78, .11, -.30)], np.array([.11, .062, .042]) * w, .05); v.both([(.78, .11, -.30), (.96, .11, -.44), (1.04, .11, -.46)], np.array([.040, .034, .036]) * w, .02, col=sock); v.both([(-.42, .085, .0), (-.36, .115, -.22), (-.66, .11, -.38)], np.array([.145, .085, .045]) * w, .05); v.both([(-.66, .11, -.38), (-.90, .11, -.60), (-.99, .11, -.62)], np.array([.042, .034, .036]) * w, .02, col=sock)
    T = np.array(tail, float); n = len(T); v.chain(T[:-1], np.interp(np.arange(n - 1) / (n - 1), [0, .2, .6, 1], [.045, .085, .125, .09]) * (.8 if wolf else 1.), .05); v.chain(T[-2:], [.095 * (.8 if wolf else 1), .015], .05, col=tip)
    fur(v, .007, 9., 62., 8 + wolf, lambda x, y, z: np.where(x > .86, .2, 1) * np.where(z > .55, .3, 1)); v.paint(lambda x, y, z: np.maximum(z + .13 + .04 * np.sin(x * 11), np.abs(x) - .45), belly, .05); tack(v, main, trim, -.02, .27, .185, chest=(.06, .35)); gems(v, [(.29, .08), (.37, .105), (-.18, .05), (.20, .05), (0.02, .05)], col=(.02, .12, .45))
    for q, t, c, kd in ((.028, .022, main, 0), (.034, .016, GOLD, 1)): v.layer(t, lambda x, y, z, q=q: np.maximum(np.abs((x - .52) * .7 + (z - .17) * .72) - q, .1 - x), c, kd)
    return v
def fox(vx): return canine(vx, (.55, .165, .030), (.80, .72, .58), (.05, .03, .03), [(-.56, 0, .10), (-.72, 0, .12), (-.92, 0, .02), (-1.12, 0, .06), (-1.28, 0, .26)], (.85, .80, .68), (.03, .12, .16), (.30, .02, .16))
def wolf(vx): return canine(vx, (.235, .235, .27), (.66, .64, .62), (.55, .53, .52), [(-.58, 0, .08), (-.76, 0, .02), (-.94, 0, -.10), (-1.10, 0, -.16), (-1.26, 0, -.12)], (.09, .09, .11), (.32, .02, .04), (.10, .03, .26), True)
def hare(vx, coat=(.60, .54, .47)):
    v = Vol((-1.0, -.5, -.95), (1.2, .5, 1.05), vx); v.col = coat; v.chain([(-.36, 0, .02), (-.05, 0, .02), (.22, 0, .0), (.36, 0, .06)], [.235, .215, .175, .150], .09); v.chain([(.36, 0, .10), (.52, 0, .28), (.60, 0, .38)], [.13, .105, .10], .08); v.ell((.68, 0, .44), (.155, .115, .115), .05); v.ell((.80, 0, .40), (.075, .070, .060), .05, col=(.80, .75, .66)); v.ell((.872, 0, .425), (.020, .024, .016), .008, col=(.45, .16, .16))
    v.both([(.60, .050, .53), (.44, .085, .74), (.27, .10, .90), (.21, .10, .95)], [.030, .058, .046, .012], .02, sc=(1, .55, 1)); v.both([(.585, .080, .57), (.445, .115, .755), (.30, .128, .885)], [.016, .036, .014], 0, col=(.62, .33, .32), sc=(1, .55, 1)); v.both([(.245, .10, .93), (.20, .10, .96)], [.030, .010], .01, col=DARK, sc=(1, .55, 1)); eye(v, (.735, .098, .475), .022)
    v.both([(.30, .085, -.06), (.48, .10, -.22), (.72, .10, -.22)], [.10, .058, .040], .05); v.both([(.72, .10, -.22), (.88, .10, -.30)], [.040, .040], .02, col=(.80, .75, .66)); v.both([(-.32, .10, -.02), (-.14, .16, -.24), (-.46, .16, -.38)], [.20, .125, .055], .05); v.both([(-.46, .16, -.38), (-.72, .16, -.58), (-.88, .16, -.66)], [.052, .046, .040], .03, col=(.80, .75, .66))
    v.ell((-.60, 0, .13), (.105, .095, .105), .02, col=(.86, .83, .76)); fur(v, .006, 10., 62., 12, lambda x, y, z: np.where(x > .74, .3, 1) * np.where(z > .6, .2, 1)); v.paint(lambda x, y, z: np.maximum(z + .11, np.abs(x) - .5), (.80, .75, .66), .06); tack(v, (.40, .10, .02), (.03, .10, .13), .0, .26, .205, chest=(.02, .35)); gems(v, [(.27, .09), (.34, .12), (-.17, .07), (.20, .06), (0.02, .06)], col=(.55, .02, .06))
    # a big bow round the neck
    for q, t, c, kd in ((.030, .024, (.30, .015, .24), 0),): v.layer(t, lambda x, y, z: np.maximum(np.abs((x - .47) * .7 + (z - .22) * .72) - q, .1 - x), c, kd)
    v.both([(.585, .03, .14), (.60, .13, .19), (.60, .16, .09), (.585, .03, .12)], [.028, .040, .040, .024], .02, col=(.30, .015, .24)); v.ell((.60, 0, .13), (.035,) * 3, .005, col=GOLD, kind=1); return v
def owl(vx):
    W, GR = (.80, .77, .70), (.20, .19, .22); v = Vol((-1.05, -.85, -.95), (.95, .85, 1.15), vx); v.col = W; v.chain([(-.32, 0, -.20), (-.08, 0, .0), (.22, 0, .24), (.34, 0, .42)], [.20, .26, .245, .20], .10); v.ell((.44, 0, .66), (.225, .245, .215), .06)
    for y in (1, -1): v.ell((.60, y * .095, .67), (.055, .112, .118), .012, col=(.88, .84, .74)); v.ell((.655, y * .088, .69), (.030, .046, .046), .003, col=DARK); v.ell((.672, y * .088, .69), (.028, .036, .036), .001, col=(.75, .38, .02), kind=2); v.ell((.694, y * .088, .69), (.014, .018, .018), 0, col=(.01, .01, .01), kind=2); v.chain([(.56, y * .10, .80), (.50, y * .19, .90), (.45, y * .23, .94)], [.040, .032, .008], .02, col=GR)
    v.chain([(.665, 0, .64), (.715, 0, .60), (.705, 0, .54)], [.028, .024, .007], .005, col=GOLD, kind=1)
    # wings, half open, three rows of long feathers
    for y in (1, -1):
        v.chain([(.20, y * .20, .38), (.0, y * .40, .52), (-.20, y * .56, .46)], [.10, .075, .045], .05, col=W)
        for j, (n, L, sp) in enumerate(((9, .72, 1.0), (8, .52, .75), (7, .34, .55))):
            for i in range(n):
                t = i / (n - 1); r = np.interp(t, [0, .5, 1], [0, 1, 2]); a = np.array([.18, .21, .36]) * (1 - min(r, 1)) + np.array([.0, .40, .50]) * min(r, 1); a = a * (1 - max(r - 1, 0)) + np.array([-.20, .56, .45]) * max(r - 1, 0); an = np.radians(-62 + 50 * t); b = a + np.array([-np.cos(an) * .8, .30 * t * sp, np.sin(an) * .78]) * L * (.85 + .25 * t); o = np.array([0, .014 * j, .012 * j]); a, b = (a + o) * [1, y, 1], (b + o) * [1, y, 1]; m = a + (b - a) * .82; v.chain([a, m], [.030, .036], .006, col=W if (i + j) % 2 else (.55, .52, .50), sc=(1, .5, 1)); v.chain([m, b], [.036, .012], .004, col=GR, sc=(1, .5, 1))
    for i in range(7): t = (i - 3) / 3; v.chain([(-.40, .05 * t, -.24), (-.66, .16 * t, -.42), (-.80, .22 * t, -.52)], [.05, .042, .012], .006, col=W if i % 2 else (.45, .42, .42), sc=(1, 1, .5))
    v.both([(.0, .12, -.16), (.06, .13, -.40)], [.115, .060], .04); v.both([(.06, .13, -.40), (.08, .13, -.56)], [.036, .032], .01, col=GOLD, kind=1)
    for a in (-.5, 0, .5): v.both([(.08, .13, -.56), (.08 + .15 * np.cos(a), .13 + .15 * np.sin(a), -.585), (.08 + .19 * np.cos(a), .13 + .19 * np.sin(a), -.625)], [.028, .021, .006], .006, col=GOLD, kind=1)
    v.chain([(-.20, 0, -.62), (.42, 0, -.62)], [.055, .055], .0, col=(.16, .07, .03)); fur(v, .012, 14., 34., 20, lambda x, y, z: np.where((x > .55) | (np.abs(y) > .3), .12, 1) * (z > -.5))
    v.paint(lambda x, y, z: np.maximum(np.maximum(np.sin((z - .8 * x) * 38 + 2.5 * np.cos(y * 26)) + .35, np.abs(y) - .27), np.maximum(z - .45, -.3 - z)) * .02, GR, .012); tack(v, (.05, .03, .26), (.30, .02, .05), -.06, .21, .235, chest=None); gems(v, [(-.13, .02), (.15, .02), (0.02, .02)]); return v
def walrus(vx):
    C, D = (.30, .155, .125), (.17, .085, .075); v = Vol((-1.35, -.65, -.85), (1.15, .65, .95), vx); v.col = C; v.chain([(-.85, 0, -.32), (-.50, 0, -.14), (-.12, 0, .0), (.22, 0, .06), (.42, 0, .22)], [.12, .22, .285, .305, .25], .12); v.chain([(.42, 0, .24), (.56, 0, .44), (.64, 0, .54)], [.235, .20, .175], .10); v.ell((.78, 0, .50), (.115, .15, .10), .05, col=(.45, .27, .21)); v.both([(.80, .065, .485), (.82, .070, .47)], [.082, .070], .02, col=(.50, .31, .24)); v.ell((.86, 0, .565), (.045, .055, .030), .02, col=D)
    v.both([(.83, .068, .43), (.875, .080, .20), (.84, .088, .0)], [.034, .029, .008], .006, col=IV); eye(v, (.735, .125, .625), .018)
    for y in (1, -1):
        for i in range(5):
            for j in range(3): v.cap((.872, y * (.035 + .024 * i), .505 - .028 * j), (.93 + .01 * i, y * (.045 + .042 * i), .470 - .045 * j), .0055, .003, 0, col=IV)
    v.both([(.30, .24, -.10), (.42, .36, -.34), (.62, .44, -.48), (.74, .45, -.50)], [.10, .085, .070, .02], .05, col=D, sc=(1, 1, .8)); v.both([(-.86, .05, -.34), (-1.05, .17, -.36), (-1.22, .26, -.26)], [.08, .075, .03], .04, col=D, sc=(1, 1, .6))
    X, Y, Z = v.grid(); 
    fur(v, .007, 4., 15., 30, lambda x, y, z: np.where(x > .7, .15, 1)); tack(v, (.02, .13, .13), (.36, .03, .08), -.02, .30, .345, chest=(-.12, .32)); gems(v, [(.34, .16), (.44, .19), (-.20, .06), (.22, .06), (.02, .06)], col=(.60, .28, .01))
    for q, t, c, kd in ((.034, .024, (.36, .03, .08), 0), (.040, .018, GOLD, 1)): v.layer(t, lambda x, y, z, q=q: np.maximum(np.abs((x - .52) * .75 + (z - .36) * .66) - q, np.maximum(.1 - x, x - .80)), c, kd)
    return v
ALL = dict(reindeer=reindeer, bear=bear, fox=fox, hare=hare, owl=owl, walrus=walrus, wolf=wolf, white_reindeer=lambda x: reindeer(x, (.70, .66, .60), (.86, .82, .74), (.02, .12, .17), (.26, .02, .20)), brown_bear=lambda x: bear(x, (.17, .080, .040), (.40, .17, .02), (.02, .10, .10)))
def get(name, vx=.010):
    import hashlib; h = hashlib.md5((open(os.path.abspath(__file__)).read() + name + str(vx)).encode()).hexdigest()[:8]; p = f"{H}/cache/{name}_{h}.npz"
    if not os.path.exists(p):
        P, Q, C = ALL[name](vx).mesh(); np.savez(p + ".tmp.npz", P=P, Q=Q, C=C.astype(np.float16)); os.replace(p + ".tmp.npz", p)
    d = np.load(p); return d["P"], d["Q"], d["C"]
if __name__ == "__main__":
    n = sys.argv[sys.argv.index("--") + 1]; P, Q, C = get(n); print(n, len(P), len(Q), P.min(0), P.max(0))
