"""Every bridge in L.bridges(). walk_z() is the walking level, for anyone who stands on one."""
from castle_gates import *
from castle_keep import stonebase
import layout as L
RISE = dict(canal=.62, moat=.35, islet=1.5, long=3.0, path=.35)            # height of the arch in metres; people_cast.py walks the same curve

def span(B): a, b = np.array(B['a'], float), np.array(B['b'], float); return a, b, float(np.hypot(*(b - a)[:2])), math.atan2(b[1] - a[1], b[0] - a[0])
def walk_z(B, u):
    """Height of the deck at u = 0 (end a) .. 1 (end b)."""
    a, b, ln, _ = span(B); u = np.asarray(u, float); return a[2] + (b[2] - a[2]) * u + RISE[B['kind']] * 4 * u * (1 - u)
def giboshi(acc, P, r, lod, mat='bronze'):
    """Onion-shaped bronze caps on round posts."""
    a = Acc(170); a.lathe((0, 0, 0), np.array([(1.16, -1.9), (1.20, -1.8), (1.20, -.2), (1.30, -.1), (1.30, .1), (1.05, .25), (.74, .5), (.70, .75), (1.0, .95), (1.30, 1.45), (1.34, 1.85), (1.16, 2.35), (.72, 2.8), (.30, 3.1), (.12, 3.45), (0, 3.6)])[:: 1 if lod == 0 else 2] * r, mat, 16 if lod == 0 else 8, tint=.5); acc.stamp(a, P)
def bridge(acc, B, lod):
    """Built from end a along x, heights measured from a. lod 0 close, 1 middle, 2 far."""
    a, b, ln, _ = span(B); w, kind = B['w'], B['kind']; s0 = (b[2] - a[2] + 4 * RISE[kind]) / ln; z = lambda x: np.where(np.asarray(x, float) < 0, s0 * np.asarray(x, float), walk_z(B, np.maximum(x, 0) / ln) - a[2]); xl = -24.6 if kind == 'long' else 0.0; full = ln - xl; red = kind in ('canal', 'islet', 'long'); m = 'red' if red else 'wood'; hw = w / 2; ch = .012 if lod == 0 else 0; rg = np.random.default_rng(int(ln * 100)); sl = lambda x: (z(np.asarray(x) + .01) - z(np.asarray(x) - .01)) / .02
    arc = lambda n, x0=0.0, x1=ln: np.linspace(x0 + xl, x1, n); path = lambda x, y, dz: np.c_[x, np.full(len(x), y), z(x) + dz]; na = (33 if lod == 0 else 17) * (2 if kind == 'long' else 1)
    # deck planks laid across
    pw = .235 if kind != 'path' else .19; n = int(full / pw) if lod < 2 else int(full / 1.2); x = xl + (np.arange(n) + .5) * full / n; T = np.c_[np.ones(n), np.zeros(n), sl(x)]; dw = w - .04 + (rg.uniform(-.05, .05, n) if kind == 'path' else 0); acc.boxes(np.c_[x, rg.normal(0, .004, n), z(x) - .035 + rg.normal(0, .003, n)], np.c_[np.full(n, full / n * np.sqrt(1 + sl(x) ** 2).mean() - (.014 if lod < 2 else 0)), np.full(n, w) * 0 + dw, np.full(n, .07)], frame(T), 'woodg', ch)
    # beams that carry it
    gh, gw = (.42, .28) if kind != 'long' else (.55, .34); Y = np.array([-hw + .3, 0, hw - .3]) if w < 5 else np.linspace(-hw + .35, hw - .35, 5); xs = arc(na, -.5, ln + .5); xs = np.clip(xs, 0, ln) if kind in ('moat',) else xs
    for y in Y: acc.sweeps(path(xs, y, -.07 - .10 - gh / 2), rect(gw, gh), m if red else 'wood', vert=True)
    k = max(int(full / 1.15), 3); xc = xl + (np.arange(k) + .5) * full / k; acc.boxes(np.c_[xc, 0 * xc, z(xc) - .13], (.17, w + .36, .16), frame(np.c_[np.ones(k), 0 * xc, sl(xc)]), m, ch); acc.boxes(np.r_[[(q, s * (hw + .19), z(q) - .13) for q in xc for s in (-1, 1)]], (.185, .03, .175), None, 'tipw' if red else 'copper')
    if red and lod < 2:
        for s in (-1, 1): acc.sweeps(path(arc(na), s * (hw + .02), -.10), rect(.05, .30), 'red', vert=True)
    if kind == 'path':                                                     # plain country bridge: log beams, light rail
        px = np.linspace(.3, ln - .3, max(int(ln / 1.9), 3) + 1); 
        for s in (-1, 1): acc.tubes(np.stack([np.c_[px, np.full(len(px), s * (hw - .08)), z(px) - .3], np.c_[px + rg.normal(0, .02, len(px)), s * (hw - .08) + rg.normal(0, .02, len(px)), z(px) + .95 + rg.uniform(-.03, .05, len(px))]], 1), .062, 'woodg', 9); acc.tubes(path(arc(9, .05, ln - .05), s * (hw - .08), .86), .048, 'woodg', 8, scale=1 + .06 * np.sin(np.arange(9) * 2.0)); acc.tubes(path(arc(9, .15, ln - .15), s * (hw - .08), .46), .040, 'woodg', 8)
        trestles(acc, [ln / 2] if ln > 9 else [], z, w, -2.6, 'woodg', lod); return
    # railings
    r = dict(canal=.085, islet=.09, long=.11, moat=.12)[kind]; H = dict(canal=.92, islet=.95, long=1.1, moat=1.0)[kind]; np_ = max(int(round(full / dict(canal=2.1, islet=2.1, long=2.4, moat=2.4)[kind])), 2); px = np.linspace(xl + .10, ln - .10, np_ + 1); big = np.ones(len(px), bool)
    if len(px) > 5: big = np.arange(len(px)) % 2 == 0; big[-1] = True
    for s in (-1, 1):
        y = s * (hw - .10); P0 = np.c_[px, np.full(len(px), y), z(px) - .30]; acc.tubes(np.stack([P0[big], P0[big] + UP * (H + .52)], 1), r, m, 14 if lod == 0 else 7); giboshi(acc, P0[big] + UP * (H + .52), r, lod)
        if (~big).any(): acc.boxes(P0[~big] + UP * (H + .25) / 2, (.12, .12, H + .25), None, m, ch)
        acc.sweeps(path(arc(na, .02, ln - .02), y, .09), cham(.15, .15, .02), m, vert=True); acc.sweeps(path(arc(na, .02, ln - .02), y, H * .56), rect(.075, .12), m, vert=True)
        g = .055 if kind != 'moat' else .065; acc.tubes(path(arc(na, .02, ln - .02), y, H), g, m, 10 if lod == 0 else 6)
        q = (px[1:] + px[:-1]) / 2; q = np.r_[q, px[:-1] + (px[1] - px[0]) * .25, px[:-1] + (px[1] - px[0]) * .75] if lod == 0 else q; acc.boxes(np.c_[q, np.full(len(q), y), z(q) + H * .33], (.075, .06, H * .52), None, m); acc.boxes(np.c_[q[:np_], np.full(np_, y), z(q[:np_]) + H * .78], (.10, .07, H * .32), None, m)
        if lod == 0: acc.lathe((0, 0, 0), [(0, 0), (0, .001)], m, 3); a4 = Acc(171); a4.lathe((0, 0, 0), [(.034, 0), (.030, .014), (0, .022)], 'bronze', 8, (0, 1, 0)); acc.stamp(a4, np.r_[[(q_, y + s_ * .06, z(q_) + hh) for q_ in px[1:-1] for s_ in (1,) for hh in (.09,)]], rotz(0)) if len(px) > 2 else None; xb = px[big]; bb = np.stack([np.c_[xb + e, np.full(len(xb), y), z(xb + e) + H] for e in (-.17, .17)], 1); acc.tubes(bb, g * 1.16, 'bronze', 10)
    if kind == 'canal' and lod < 2:                                        # stone sills and slanting struts from the banks
        for e, sg in ((0, 1), (ln, -1)): acc.boxes([(e - sg * .35, yy, -.42) for yy in np.linspace(-hw, hw, 4)], (1.0, w / 3 - .02, .75), None, 'ashlar', .04); acc.beams([(e + sg * .25, y, -1.55) for y in Y], [(e + sg * ln * .30, y, float(z(e + sg * ln * .30)) - .60) for y in Y], .22, .24, m); acc.boxes([(e + sg * .18, 0, -1.6)], (.5, w + .3, .4), None, 'ashlar', .04)
        acc.boxes([(e, 0, float(z(e)) - .70) for e in (ln * .30, ln * .70)], (.24, w + .1, .22), None, m, ch)
    if kind == 'moat': trestles(acc, [2.9, 5.6], z, w, -5.4, 'wood', lod, 4)
    if kind == 'islet':                                                    # stone landing on the lake shore, two steps down to the path
        for x0, x1, zt in ((-1.5, .25, -.02), (-2.3, -1.5, -.30), (-3.1, -2.3, -.58)): m3 = 3; acc.boxes([((x0 + x1) / 2, yy, zt - .9) for yy in (np.arange(m3) - 1) * (w + .9) / m3], (x1 - x0 - .015, (w + .9) / m3 - .015, 1.8), None, 'ashlar', .03)
        acc.boxes([(ln + .4, 0, -.5)], (1.4, w + .8, .96), None, 'ashlar', .04)
    if kind == 'islet': trestles(acc, np.linspace(ln * .14, ln * .86, 6), z, w, -4.4, 'red', lod)
    if kind == 'long': longframe(acc, ln, z, w, lod, b[2] - a[2])
def trestles(acc, X, z, w, foot, m, lod, posts=2):
    """Pile trestles with cross ties, feet dark from the water."""
    for x in X:
        y = np.linspace(-w / 2 + .3, w / 2 - .3, posts); t = float(z(x)) - .62; lean = np.sign(y) * .16 * (np.abs(y) > w / 2 - .4); acc.tubes(np.stack([np.c_[np.full(posts, x), y + lean, np.full(posts, foot)], np.c_[np.full(posts, x), y, np.full(posts, t)]], 1), .15, m, 10 if lod == 0 else 6); acc.boxes([(x, 0, t + .02)], (.28, w + .3, .26), None, m, .02); h = t - foot
        zz = t - min(h * .30, 1.1); acc.boxes([(x + .12, 0, zz)], (.10, w + .1, .20), None, m, .01); h > 3 and w > 3.4 and acc.beams([(x - .1, -w / 2 + .3, zz - 1.5)], [(x - .1, w / 2 - .3, zz)], .08, .18, m, up=(1, 0, 0))
def longframe(acc, ln, z, w, lod, dz):
    """The long bridge hangs over open air: laminated timber arches spring from the cliff under the rim (17 m short of end a) and from the other island, posts and braces carry the deck; the deck runs on down to the ground."""
    xa, za, xb, zb, xc = -17.6, -16.4, ln + 1.2, dz - 6.6, 22.0; zc = float(z(xc)) - 1.05; arch = lambda x: np.where(np.asarray(x, float) < xc, zc - (zc - za) * (np.clip(xc - np.asarray(x, float), 0, None) / (xc - xa)) ** 2.05, zc - (zc - zb) * (np.clip(np.asarray(x, float) - xc, 0, None) / (xb - xc)) ** 2.05); n = 57 if lod < 2 else 19; x = np.linspace(xa, xb, n); ribs = [-w / 2 + .42, w / 2 - .42]; dx = 2.05
    s = np.arange(xa + 1.4, xb - 1.0, dx); top = z(s) - .62; bot = arch(s) + .16; ok = top - bot > .12; m = len(s)
    for y in ribs:
        for k in range(3 if lod < 2 else 1): acc.sweeps(np.c_[x, np.full(n, y), arch(x) - .34 * k], cham(.42, .325 if lod < 2 else 1.0, .02), 'red', vert=True)
        acc.beams(np.c_[s, np.full(m, y), bot][ok], np.c_[s, np.full(m, y), top][ok], .24, .24, 'red', up=(1, 0, 0), ch=.015 if lod == 0 else 0)
        for i in range(m - 1):                                             # braces lean towards the crown; long posts get a tie half way
            if top[i] - bot[i] > .9 and top[i + 1] - bot[i + 1] > .5 and lod < 2:
                lo, hi = (i, i + 1) if s[i] < xc else (i + 1, i); acc.beams([(s[lo], y, bot[lo])], [(s[hi], y, top[hi])], .13, .17, 'red', up=(0, 1, 0))
                if min(top[i] - bot[i], top[i + 1] - bot[i + 1]) > 3.4: acc.beams([(s[i], y, (top[i] + bot[i]) / 2)], [(s[i + 1], y, (top[i + 1] + bot[i + 1]) / 2)], .12, .18, 'red')
        if lod < 2: c = np.arange(xa + 2, xb - 1, 1.6); acc.boxes(np.c_[c, np.full(len(c), y), arch(c) - .34], (.09, .47, 1.08), None, 'iron')
        t = np.arange(-23.0, xa + .8, 2.3); f = -13.4 + 0 * t; acc.beams(np.c_[t, np.full(len(t), y), f], np.c_[t, np.full(len(t), y), z(t) - .62], .28, .28, 'red', up=(1, 0, 0))      # posts standing on the rim
    acc.beams(np.c_[s, np.full(m, ribs[0] - .3), arch(s) - .75], np.c_[s, np.full(m, ribs[1] + .3), arch(s) - .75], .22, .22, 'red')
    if lod < 2:
        for i, j in ((0, 1), (1, 0)): acc.beams(np.c_[s[:-1], np.full(m - 1, ribs[i]), arch(s[:-1]) - .75], np.c_[s[1:], np.full(m - 1, ribs[j]), arch(s[1:]) - .75], .12, .14, 'red')
        q = s[top - bot > 1.6]; acc.beams(np.c_[q, np.full(len(q), ribs[0]), arch(q) + .3], np.c_[q, np.full(len(q), ribs[1]), z(q) - .75], .11, .15, 'red', up=(1, 0, 0)); acc.beams(np.c_[q, np.full(len(q), ribs[1]), arch(q) + .3], np.c_[q, np.full(len(q), ribs[0]), z(q) - .75], .11, .15, 'red', up=(1, 0, 0))
    foot = Acc(172); stonebase(foot, 1.2, w / 2 + .9, -4.6, 1.0, .8, .12 if lod < 2 else .8, .8, 60, .8); acc.stamp(foot, [(xa - .4, 0, za - .3)]); acc.boxes([(-24.9 - i * .5, yy, float(z(-24.6)) - .1 - .17 * i - .75) for i in range(4) for yy in (-1.5, 0, 1.5)], (.52, 1.48, 1.5), None, 'ashlar', .03); end = Acc(173); stonebase(end, 1.3, w / 2 + .9, -5.5, -.55, .5, .12 if lod < 2 else .8, .8, 60, .8); acc.stamp(end, [(ln + 1.5, 0, dz)])
