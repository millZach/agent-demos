"""City: the front of our own building (we fall past it and climb it), its neighbours, shop fronts and their light. u runs from x = 30 to x = -30, v from the street up."""
from parts.city_house import *
from parts import city_mat as cm
W, GH, FH, NF, TOP = 60.0, 5.0, 3.0, 11, 38.85

def icicles(mb, fr, u, v, d, L, R=None):
    """hanging points of ice"""
    u, v, d, L = np.broadcast_arrays(*(np.asarray(x, float) for x in (u, v, d, L))); n = len(u)
    if not n: return
    R = .012 + .030 * L if R is None else R; a = np.arange(5) * 2 * math.pi / 5; lv = np.array([0, .35, .75]); rr = np.array([1, .62, .28]); P = np.concatenate([np.stack([fr.p(u + R * k * math.cos(q), v - L * z, d + R * k * math.sin(q)) for q in a], 1) for z, k in zip(lv, rr)] + [fr.p(u, v - L, d)[:, None]], 1); f = [(r * 5 + i, r * 5 + (i + 1) % 5, (r + 1) * 5 + (i + 1) % 5, (r + 1) * 5 + i) for r in (0, 1) for i in range(5)] + [(10 + i, 10 + (i + 1) % 5, 15, 15) for i in range(5)]
    mb.put(P.reshape(-1, 3), (np.arange(n)[:, None, None] * 16 + np.array(f)).reshape(-1, 4), 'slate', smooth=True)
def lived(mb, it, bulbs, fr, u0, u1, v, d1, r):
    """what people left on a balcony on the last evening: drifted snow with steps in it, a table, chairs, pots, bottles put to cool, small lights on the railing"""
    k = int(r.integers(999)); u = np.linspace(u0 - .012, u1 + .012, 34); d = np.linspace(.0, d1 + .015, 18); U, D = np.meshgrid(u, d, indexing='ij'); w = u1 - u0; um = (u0 + u1) / 2; h = .05 + .13 * fbm(U * 1.6 + k, D * 1.9, k, 3) + .12 * np.exp(-(d1 - .06 - D) / .13) + .09 * np.exp(-np.minimum(U - u0, u1 - U) / .12); door = np.exp(-((U - um) / .52) ** 4 - (D / .42) ** 4); h *= 1 - .80 * door; rim_ = np.clip(np.minimum(np.minimum(U - u0, u1 - U), d1 - D) / .07 + .15, 0, 1) ** .5
    for q in range(5): a, b = um + r.normal() * .24, r.uniform(.15, .70); h -= .055 * np.exp(-((U - a) / .055) ** 2 - ((D - b) / .12) ** 2)
    mb.grid(fr.p(U, v - .01 + (np.maximum(h, .012) + .012) * rim_, D), 'snow'); f = lambda a, b, c: tuple(fr.p(a, b, c)); s = -1 if r.random() < .5 else 1; z = r.random()
    def cap(a, b, c, R, H_): mb.rev([(R, 0), (R * 1.02, H_ * .35), (R * .82, H_ * .80), (R * .45, H_), (0, H_ * 1.03)], f(a, b, c), 'snow', 14)
    if z < .62:      # table and a chair
        a, c = um + s * w * .27, .52; tube(mb, [f(a, v, c), f(a, v + .70, c)], .02, 'metal', 6); mb.rev([(.27, 0), (.28, .02), (0, .022)], f(a, v + .70, c), 'metal', 18); cap(a, v + .72, c, .26, .13); e = a - s * .52; boxes(mb, fr, [(e - .19, e + .19, v + .43, v + .455, c - .19, c + .19), (e - s * .19 - .012, e - s * .19 + .012, v + .45, v + .86, c - .19, c + .19)], 'metal'); boxes(mb, fr, [(e + p_ - .012, e + p_ + .012, v, v + .44, c + o_ - .012, c + o_ + .012) for p_ in (-.17, .17) for o_ in (-.17, .17)], 'metal'); cap(e, v + .45, c, .185, .10)
        for q in range(int(r.integers(1, 4))): a_, c_ = a + r.normal() * .10, c + r.normal() * .08; it.rev([(.040, .06), (.040, .22), (.016, .29), (.015, .36), (.018, .365), (0, .37)], f(a_, v + .70, c_), 'slate', 9)
    if z > .45:      # pots, one with a small fir
        for q in range(int(r.integers(1, 4))):
            a, c, R = um - s * (w * .40 - q * .30), d1 - .24 - .06 * r.random(), r.uniform(.10, .15); it.rev([(R * .72, 0), (R, .24), (R * 1.08, .245), (R * 1.08, .28), (R * .9, .28), (0, .27)], f(a, v + .02, c), 'metal', 14)
            if r.random() < .5: H_ = r.uniform(.55, .95); [(it.rev([(R * 1.7 * (1 - g / 7), H_ * g / 7 - .03), (R * 1.1 * (1 - g / 7), H_ * g / 7 + H_ * .10), (.01, H_ * (g + 1.5) / 7)], f(a, v + .30, c), 'dark', 11, a0=g * .7, smooth=False), it.rev([(R * 1.25 * (1 - g / 7), H_ * g / 7 + .035), (R * .95 * (1 - g / 7), H_ * g / 7 + .06), (.01, H_ * (g + 1.5) / 7 + .012)], f(a, v + .30, c), 'snow', 7, a0=g * 1.9, smooth=True)) for g in range(7)]
            else: cap(a, v + .29, c, R * .98, .12); [tube(mb, [f(a, v + .3, c), f(a + r.normal() * .06, v + .52, c + r.normal() * .06), f(a + r.normal() * .13, v + .72, c + r.normal() * .13)], .007, 'dark', 4) for g in range(4)]
    if r.random() < .5:
        P = [(u0 + .02, d) for d in np.arange(.08, d1 - .1, .13)] + [(a, d1 - .05) for a in np.arange(u0 + .06, u1 - .03, .13)] + [(u1 - .02, d) for d in np.arange(.08, d1 - .1, .13)]
        for q, (a, c) in enumerate(P): bulbs.rev([(.0, -.018), (.013, -.006), (.012, .006), (0, .018)], f(a + r.normal() * .01, v + .93 - .05 * abs(math.sin(q * .8)), c + .02), 'slate', 6)
def awning(mb, fr, u0, u1, v, out, drop, r):
    """a cloth roof over a shop window, snow on it"""
    p = fr.p; k = np.linspace(u0, u1, max(3, int((u1 - u0) / .5))); sag = .05 * np.abs(np.sin((k - u0) * math.pi / 1.0)); mb.grid(np.stack([p(k, v, .03), p(k, v - drop * .5 - sag * .6, out * .55), p(k, v - drop, out)]), 'dark', smooth=False); mb.grid(np.stack([p(k, v - drop, out), p(k, v - drop - .24 - .04 * (np.arange(len(k)) % 2), out + .01)]), 'dark', smooth=False)
    q = 1.0 if r.random() < .35 else r.uniform(.50, .80); snowslab(mb, p(u1, v - drop * q + .02, out * q + .02), p(u0, v - drop * q + .02, out * q + .02), p(u0, v + .02, .04), p(u1, v + .02, .04), .16, .35, int(r.integers(999)), .0, .05)
    for u in (u0, u1): tube(mb, [p(u, v - .9, .03), p(u, v - drop, out)], .014, 'metal', 4)
def escape(mb, fr, u0, u1, r):
    """iron stairs from floor to floor, landings of flat bars, snow on everything"""
    D = 1.08; w = u1 - u0
    for k in range(NF):
        v = GH + k * FH + .30; d = np.arange(.10, D, .085); z = 0 * d; boxes(mb, fr, np.stack([z + u0, z + u1, z + v - .035, z + v, d - .012, d + .012], -1), 'metal'); boxes(mb, fr, [(u0 + q * w - .02, u0 + q * w + .02, v - .08, v - .01, .02, D) for q in (0, .25, .5, .75, 1)] + [(u0, u1, v - .10, v + .02, D - .02, D + .015)], 'metal')
        n = int(w / .16); u = u0 + np.arange(n + 1) * w / n; z = 0 * u; boxes(mb, fr, np.stack([u - .008, u + .008, z + v, z + v + 1.0, z + D - .01, z + D + .006], -1), 'metal'); boxes(mb, fr, [(u0, u1, v + 1.0, v + 1.035, D - .025, D + .015), (u0, u1, v + .5, v + .52, D - .01, D + .006)] + [(u, u + .03, v + 1.0, v + 1.035, .02, D) for u in (u0, u1 - .03)] + [(u, u + .016, v, v + 1.0, q, q + .016) for u in (u0, u1 - .016) for q in np.arange(.15, D, .16)], 'metal')
        snowbars(mb, fr, [(u0, u1, v + 1.035, .05, D - .035, D + .02)], k=12, seed=k); snowbars(mb, fr, [(u0 + .02, u1 - .02, v, .10, .02, .40 + .1 * r.random())], k=14, seed=k + 20)
        if k == NF - 1: continue
        n = 13; s = np.arange(1, n) / n; a, b = (u0 + .7, u1 - .9) if k % 2 else (u1 - .7, u0 + .9); u = a + (b - a) * s; vv = v + FH * s; z = 0 * s; boxes(mb, fr, np.stack([u - .12, u + .12, vv - .02, vv + .012, z + .50, z + 1.0], -1), 'metal'); snowbars(mb, fr, np.stack([u - .12, u + .12, vv + .012, z + .055, z + .52, z + .98], -1), seed=k)
        for q in (.49, 1.0):
            P = fr.p([a, b, b, a], [v - .02, v + FH - .02, v + FH - .20, v - .20], q); mb.put(np.concatenate([P, P + fr.N * .02]), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4)], 'metal')
            if q == 1.0: tube(mb, [fr.p(a, v + .9, q), fr.p(b, v + FH + .9, q)], .017, 'metal', 5); [tube(mb, [fr.p(a + (b - a) * h, v + FH * h, q), fr.p(a + (b - a) * h, v + FH * h + .9, q)], .009, 'metal', 4) for h in np.linspace(0, 1, 9)]
def build(c, mats, amber=cm.AMBER):
    r = rng('front'); ice = None
    with NewMat('c_ice') as m: p = nd('ShaderNodeNewGeometry', 'Position'); m.out(surf((.34, .40, .46), .14, 0, None, None, .6))
    cloth = cm.plain('c_cloth', (.085, .024, .020), .85, 0, .3, 5.0); mt = dict(mats, slate=m.m, dark=cloth); mb = MB(cm.OWN, 1.2); mb.smoke = []; bulbs = MB(); it = MB(); rb = rng('front', 'lived'); F = Fr((30, FACADE_Y, 0), (0, 1)); uc = np.arange(24) * 2.5 + 1.25; ww = 1.22
    # street floor: shops, a door in the middle
    g = [(u, 3.5) for u in np.arange(6) * 4.6 + 3.0] + [(30 - 1.0, 2.0)] + [(60 - u, 3.5) for u in (np.arange(6) * 4.6 + 3.0)[::-1]]; openings(mb, F, W, 0, GH, g, [(.55, 3.0)], 0, r, 2, .35)
    for k, (u, w) in enumerate(g): awning(mb, F, u - w / 2 - .15, u + w / 2 + .15, 3.95, 1.5 if w > 3 else 1.9, .75, r) if w < 3 or r.random() < .75 else None
    # eleven floors above
    v0 = [GH + k * FH + .82 for k in range(NF)]; openings(mb, F, W, GH, 38.0, [(u, ww) for u in uc], [(v, 2.0 if k == 0 else 1.92 if k < 10 else 1.72) for k, v in enumerate(v0)], 0, r, 3, .24, soft=9)
    for v, o in ((GH, .30), (GH + FH, .14), (GH + 4 * FH, .14), (GH + 7 * FH, .14), (GH + 10 * FH, .22)):
        profile(mb, F, 0, W, [(0, v - .30), (.4 * o, v - .26), (.45 * o, v - .12), (o, v - .06), (o, v), (0, v + .03)], 'trim'); snowbars(mb, F, [(0, W, v + .005, .11, 0, o + .01)], k=70, seed=int(v)); n = int(W / 1.0 * o * 5); u = r.uniform(0, W, n); icicles(mb, F, u, v - .05, o - .02, r.uniform(.04, .30, n) * (.5 + 1.2 * vn(u * .4, 0 * u, 3)))
    for u in np.arange(0, 60.1, 5.0): boxes(mb, F, [(max(0, u - .36), min(W, u + .36), GH + FH + .05, GH + 10 * FH - .32, -.02, .13), (max(0, u - .44), min(W, u + .44), GH + FH + .03, GH + FH + .5, -.02, .19), (max(0, u - .44), min(W, u + .44), GH + 10 * FH - .75, GH + 10 * FH - .28, -.02, .20)], 'trim'); snowbars(mb, F, [(max(0, u - .43), min(W, u + .43), GH + FH + .5, .07, .10, .19)], seed=int(u))
    quoins(mb, F, W, .2, 37.8, r)
    # cornice
    profile(mb, F, 0, W, [(0, 37.75), (.08, 37.80), (.10, 38.10), (.16, 38.14), (.18, 38.36), (.27, 38.44), (.31, 38.62), (.34, 38.66), (.34, 38.80), (0, 38.82), (-.35, 38.82)], 'trim'); u = np.arange(.15, W, .32); z = 0 * u; boxes(mb, F, np.stack([u - .08, u + .08, z + 38.16, z + 38.36, z, z + .29], -1), 'trim'); snowbars(mb, F, [(0, W, 38.80, .15, -.32, .345)], k=90, seed=2); n = 150; u = r.uniform(0, W, n); icicles(mb, F, u, 38.67, .325, r.uniform(.05, .42, n) * (.4 + 1.3 * vn(u * .5, 0 * u, 8)))
    # balconies on the left of the fall, iron stairs on the right
    for x, fl_ in ((-3.75, range(1, 10)), (-1.25, (2, 5)), (-13.75, (1, 3, 5, 7, 9)), (-11.25, (2, 4, 6, 8)), (13.75, (1, 2, 4, 5, 7, 8)), (16.25, (3, 6, 9)), (-21.25, range(1, 10)), (23.75, range(1, 10, 2)), (3.75, (7,))):
        for k in fl_: v = GH + k * FH + .72; rail(mb, F, 30 - x - .98, 30 - x + .98, v, 0, .92, r, False, .12); snowbars(mb, F, [(30 - x - .98, 30 - x + .98, v + 1.02, .05, .835, .90)], k=8); lived(mb, it, bulbs, F, 30 - x - .98, 30 - x + .98, v, .92, rb); n = 7; icicles(mb, F, 30 - x + r.uniform(-.95, .95, n), v - .17, .88, r.uniform(.06, .38, n)); r.random() < .4 and [tube(mb, [F.p(30 - x + q, v, .5), F.p(30 - x + q + .05, v + .35, .45), F.p(30 - x + q - .02, v + .62, .5)], .02, 'metal', 4) for q in (-.4, .1)]
    escape(mb, F, 20.6, 25.0, r)
    for u in (17.45, 42.55, 2.5, 57.5): tube(mb, F.p([u, u], [.3, 37.7], .10), .055, 'metal', 8); boxes(mb, F, [(u - .09, u + .09, v, v + .05, 0, .17) for v in np.arange(2, 37, 2.9)], 'metal')
    n = 420; k, j = r.integers(0, 24, n), r.integers(0, NF, n); icicles(mb, F, uc[k] + r.uniform(-.7, .7, n), np.array(v0)[j] - .125, .13, r.uniform(.04, .26, n))
    ob = mb.obj('front', c, mt, (0, 0, 92)); it.obj('balcony_things', c, dict(mt, dark=cm.plain('c_firgreen', (.016, .030, .017), .8, 0, .5, 14.0), slate=cm.plain('c_bottle', (.008, .020, .010), .12, 0, .2), metal=cm.plain('c_pot', (.115, .055, .034), .8, 0, .5, 9.0)), (0, 0, 92)); bulbs.obj('fairy', c, dict(mt, slate=glow('c_fairy', (1, .60, .25), 26)), (0, 0, 92)); print(f'[city] own front {len(ob.data.vertices) / 1e3:.0f}k points')
    # side walls and the houses next door
    for i, (s, w, fl_, rf) in enumerate(((1, 16, 9, 'side'), (-1, 14, 10, 'side'), (1, 15, 8, 'mansard'), (-1, 17, 9, 'side'))): x = s * (30.05 + w / 2 + (16.05 if i == 2 else 14.05 if i == 3 else 0)); house(('own', i), w=w, d=13, floors=fl_, roof=rf, lod=0 if i < 2 else 1, sides=(1, 1), balc=.08 if i < 2 else 0, base=2, back=False).obj('own_side', c, mats, (x, FACADE_Y - 6.5, 92), math.pi)
    # shop fronts across the street
    mb = MB(.4, 1.0); fr = Fr((0, -7.0, 0), (0, -1))
    for x0, n in ((-40.2, 5), (16.8, 5)):
        for k in range(n): u = x0 + 1.2 + k * 4.9; r.random() < .8 and awning(mb, fr, u, u + 3.4, 3.9, 1.35, .7, r)
    mb.obj('awnings', c, mt, (0, 0, 92))
    for x, y, aim, w in ((-26, -7.6, -10.5, 420), (-19, -7.6, -10.5, 420), (22, -7.6, -10.5, 420), (31, -7.6, -10.5, 420), (-27, -36.4, -33.4, 380), (-17, -36.4, -33.4, 380), (-8.5, -36.4, -33.4, 420), (1.0, -36.2, -33.4, 300), (9.5, -36.4, -33.4, 420), (19, -36.4, -33.4, 380), (28, -36.4, -33.4, 380)): L = lamp('shop', c, (x, y, 94.7), 'AREA', (x, aim, 92), w * .42, 1.0, (1, .70, .38), spread=140); L.data.shape = 'RECTANGLE'; L.data.size = 3.2; L.data.size_y = .8; L.visible_camera = False; L.visible_glossy = False
