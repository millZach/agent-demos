"""World 2 parts: wheels, pinions, bridges, balance, houses, people. All in local units; wheels have pitch radius 1 and stand on z = 0."""
from w2_kit import *
T_ = .10                       # wheel thickness for pitch radius 1
WHEEL = dict(add=1.0, ded=1.3, th=.46, pw=.6, root=.9); PINION = dict(add=.75, ded=1.6, th=.36, pw=.5, root=.75)

def teeth(N, add, ded, th, pw, root):
    """Cycloid-like watch tooth outline, pitch radius 1, a tooth centred on angle 0. Checked against its partners for overlap."""
    m = 2 / N; tp = TAU / N * th / 2; y = np.array([0, .3, .55, .75, .9, 1.0]); half = [(1 - ded * m, tp * root)] + [(1 + add * m * v, tp * max((1 - v * v) ** pw, .10)) for v in y]
    P = np.array([q for j in range(N) for c in [j * TAU / N] for q in [(r, c - a) for r, a in half] + [(r, c + a) for r, a in half[::-1]]]); return np.c_[P[:, 0] * np.cos(P[:, 1]), P[:, 0] * np.sin(P[:, 1])]
def mesh_phase(psi, N1, beta, N2):
    """Turn of wheel 2 (N2 teeth), standing in direction beta from wheel 1 (turned psi), so that its gap meets wheel 1's tooth."""
    f = ((beta - psi) / (TAU / N1)) % 1; return beta + PI - ((.5 - f) % 1) * TAU / N2

def tooth_band(g, N, z0, z1, rin, face, edge, side, bev, kw=WHEEL, rot=0.0, scale=1.0):
    P = teeth(N, **kw) @ rz(rot)[:2, :2].T * scale; n = len(P); I = offset(P, bev); a = np.arctan2(P[:, 1], P[:, 0]); C = np.c_[rin * np.cos(a), rin * np.sin(a)]; i = np.arange(n); j = (i + 1) % n
    L = [(P, z0), (P, z1 - bev), (I, z1), (C, z1)]
    for l, m in enumerate((side, edge, face)): V = np.r_[np.c_[L[l][0], np.full(n, L[l][1])], np.c_[L[l + 1][0], np.full(n, L[l + 1][1])]]; g.add(V, np.c_[i, j, n + j, n + i], m)
    return g
def screw(g, loc, r, mat='blue_p', ang=0.0, h=None, rot=None):
    h = r * .55 if h is None else h; R_ = np.eye(3) if rot is None else np.asarray(rot); loc = np.asarray(loc, float)
    g.lathe([[(r, 0), (r, h * .7)], [(r, h * .7), (r * .84, h)], [(r * .84, h), (0, h)]], mat, 14, loc, R_); g.box(loc + R_ @ [0, 0, h * .80], (r * 1.72, r * .26, h * .24), 'ink', rot=R_ @ rz(ang)); return g
def jewel(g, loc, r, rot=None, screws=3, plate=None):
    """Ruby bearing pressed into a gold setting, held by blued screws."""
    R_ = np.eye(3) if rot is None else np.asarray(rot); loc = np.asarray(loc, float)
    g.lathe([('gold_p', [(r * 1.75, 0), (r * 1.75, r * .28)]), ('gold_p', [(r * 1.75, r * .28), (r * 1.6, r * .42)]), ('gold_c', [(r * 1.6, r * .42), (r * 1.12, r * .42)]), ('gold_p', [(r * 1.12, r * .42), (r * .98, r * .26)])], None, 28, loc, R_)
    g.lathe([('ruby', [(r, r * .26), (r * .9, r * .48), (r * .55, r * .62), (r * .30, r * .58), (r * .22, r * .40)]), ('steel_p', [(r * .20, r * .36), (r * .20, r * .66), (r * .10, r * .80), (0, r * .84)])], None, 24, loc, R_)
    for j in range(screws): a = j * TAU / screws + .5; screw(g, loc + R_ @ [r * 2.05 * math.cos(a), r * 2.05 * math.sin(a), 0], r * .36, ang=a * 2.3, rot=R_)
    return g

def wheel(N, style, m='brass', spoke=None, side=None):
    """style: barrel (a whole disc with stepped streets), s5 (five curved spokes), a4 (four bevelled arms), c6 (six round windows), rim (open), spring (open barrel with the mainspring in it)."""
    g = G(); t, b = T_, .010; side = side or m; f, p, s = f'{m}_c', f'{m}_p', f'{side}_s'; mo = 2 / N; r1 = 1 - 1.3 * mo - .035; tooth_band(g, N, 0, t, r1, f, p, s, b * min(1, 48 / N))
    groove = lambda r, w=.010, d=.010: [(p, [(r + w, t), (r + w * .6, t - d)]), ('ink', [(r + w * .6, t - d), (r - w * .6, t - d)]), (p, [(r - w * .6, t - d), (r - w, t)])]
    spoke = spoke or m; ri = {'barrel': 0, 's5': .66, 'a4': .70, 'c6': 0, 'rim': .72, 'spring': .70}[style]
    runs = groove(r1 - .008, .008)
    if style == 'barrel':
        runs += [(f, [(r1 - .016, t), (.700, t)]), (p, [(.700, t), (.688, t + .014)]), (f, [(.688, t + .014), (.430, t + .014)]), (p, [(.43, t + .014), (.418, t + .028)]), (f, [(.418, t + .028), (.19, t + .028)]), (p, [(.19, t + .028), (.175, t + .05)]), ('steel_c', [(.175, t + .05), (.09, t + .05)])]
    elif style == 'c6':
        runs += [(f, [(r1 - .016, t), (.745, t)]), (p, [(.745, t), (.735, t - .012)])]; holes = [circ(.175, 28) + [.48 * math.cos(a), .48 * math.sin(a)] for a in np.arange(6) * TAU / 6]
        g.plate(circ(.737, 96), t * .2, t - .012, f'{spoke}_c', .010, f'{spoke}_p', holes=holes); runs += [(p, [(.245, t - .012), (.235, t + .016)]), (f, [(.235, t + .016), (.12, t + .016)])]
    else:
        runs += [(f, [(r1 - .016, t), (ri + .030, t)])] + groove(ri + .022, .008) + [(f, [(ri + .014, t), (ri + b, t)]), (p, [(ri + b, t), (ri, t - b)]), (s, [(ri, t - b), (ri, 0)])]
        k = 5 if style == 's5' else 4 if style == 'a4' else 0; u = np.linspace(0, 1, 14); rr = .16 + u * (ri - .13)
        for j in range(k):
            a = j * TAU / k + (.75 * u ** 1.4 if style == 's5' else 0 * u); hw = (.050 + .050 * (2 * u - 1) ** 4 + .012 * (1 - u)) if style == 's5' else (.075 - .035 * np.sin(u * PI) + .05 * u ** 8)
            g.plate(arm(np.c_[rr * np.cos(a), rr * np.sin(a)], hw), t * .15, t - .006, f'{spoke}_s', .012, f'{spoke}_p')
            if style == 'a4': screw(g, (.62 * math.cos(a[0]), .62 * math.sin(a[0]), t - .006), .028, ang=a[0] + .6)
        if style == 'spring':         # wound blued ribbon, hooked on the arbor and on the drum wall
            runs += [(s, [(ri, .012), (.10, .012)])]; q = np.linspace(0, 1, 620); an = q * TAU * 9.5; rr = .185 + .50 * q ** .86; h = .011; cs, sn = np.cos(an), np.sin(an); n = len(q); i = np.arange(n - 1); P = lambda r_, z_: np.c_[r_ * cs, r_ * sn, np.full(n, z_)]
            for a_, b_ in ((P(rr + h, .014), P(rr + h, .088)), (P(rr + h, .088), P(rr - h, .088)), (P(rr - h, .088), P(rr - h, .014))): g.add(np.r_[a_, b_], np.c_[i, i + 1, n + i + 1, n + i], 'blue_p', True)
        if style != 'rim': runs += [(p, [(.27, 0), (.27, t)]), (p, [(.27, t), (.258, t + .012)]), (f, [(.258, t + .012), (.11, t + .012)])]
    g.lathe(runs, f, 96); return g
def arbor(h=.34, r=.07, ruby=True):
    """Steel staff that carries a wheel, with its top pivot and jewel."""
    g = G(); g.lathe([('steel_c', [(r * 1.5, 0), (r * 1.5, .155)]), ('steel_p', [(r * 1.5, .155), (r * 1.25, .17)]), ('steel_p', [(r * .8, .17), (r * .8, h * .8), (r * .62, h * .84), (r * .62, h)]), ('steel_p', [(r * .62, h), (r * .3, h + .03), (0, h + .035)])], None, 24)
    for z in (.20, .235): g.lathe([('gold_p', [(r * .8, z), (r * .98, z + .006), (r * .98, z + .014), (r * .8, z + .02)])], None, 24)
    return g

def bridge(W_, L=1.28, text='', metal='nickel', swan=False):
    """A cock: foot outside the wheel at x = -L, striped arm, round head over the arbor with the jewel. Underside at z = 0, thickness .07."""
    g = G(); x = np.r_[-L - .20 * np.cos(np.linspace(0, 1.1, 12)), np.linspace(-L - .04, -.04, 24), .20 * np.cos(np.linspace(1.1, 0, 12))]; foot, head = np.sqrt(np.maximum(.20 ** 2 - (x + L) ** 2, 0)), np.sqrt(np.maximum(.20 ** 2 - x ** 2, 0)); neck = np.where((x > -L) & (x < 0), .095 + .055 * np.abs(2 * (x + L) / L - 1) ** 2.2, 0)
    hw = np.maximum((foot ** 6 + head ** 6 + neck ** 6) ** (1 / 6), .004); y = .09 * np.sin(np.clip((x + L) / L, 0, 1) * PI); P = arm(np.c_[x, y], hw)
    g.plate(P, 0, .07, f'{metal}_g', .014, f'{metal}_p', f'{metal}_s'); jewel(g, (0, 0, .07), .058)
    g.lathe([('steel_p', [(.078, .0705), (.068, .0755), (.0, .0755)])], None, 24, (-L + .02, 0, 0)); screw(g, (-L + .02, 0, .0745), .056, 'steel_p' if metal == 'gun' else 'blue_p', ang=1.1); [g.lathe([('steel_p', [(.017, .0705), (.017, .078), (.010, .084), (0, .085)])], None, 12, (-L + sx, sy, 0)) for sx, sy in ((.17, .062), (-.095, -.085))]
    g.cyl((-L - .03, 0, -.52), .115, .52, f'{metal}_s', 20)
    if text: g.text(text, .085, 'ink', (-L * .52, .075, .0706), rz(.03))
    if swan: g.tube([(.16 * math.cos(a) * (1 + .5 * k), .16 * math.sin(a) * (1 + .5 * k), .085) for k, a in zip(np.linspace(0, 1, 20), np.linspace(.6, 4.2, 20))], np.linspace(.012, .022, 20), 'blue_p', 6)
    return g

def balance():
    """Balance wheel, radius 1: two arms, gold timing screws on the rim, roller under it."""
    g = G(); g.lathe([('gold_c', [(1.0, 0), (1.0, .11)]), ('gold_p', [(1.0, .11), (.985, .125)]), ('gold_c', [(.985, .125), (.86, .125)]), ('gold_p', [(.86, .125), (.845, .11)]), ('gold_c', [(.845, .11), (.845, 0)])], None, 96)
    for j in range(3): a = j * TAU / 3; u = np.linspace(.08, .87, 10); g.plate(arm(np.c_[u * math.cos(a), u * math.sin(a)], .055 + .05 * (2 * np.linspace(0, 1, 10) - 1) ** 4), .02, .085, 'gold_s', .014, 'gold_p')
    for j in range(16):
        a = (j + .5) * TAU / 16; R_ = facing((math.cos(a), math.sin(a), 0)); g.lathe([('gold_p', [(.026, 0), (.026, .035)]), ('gold_p', [(.05, .035), (.05, .09)]), ('gold_p', [(.05, .09), (.04, .10), (0, .10)])], None, 10, (np.cos(a) * .995, np.sin(a) * .995, .06), R_)
    g.lathe([('steel_p', [(.15, .0), (.15, .14)]), ('steel_c', [(.15, .14), (.06, .14)]), ('steel_p', [(.045, .14), (.045, .34), (0, .36)])], None, 28); return g
def escape_wheel(N=16):
    g = G(); P = []
    for j in range(N):
        a = j * TAU / N; P += [((r), a + d * TAU / N) for r, d in ((.76, .02), (.78, .30), (.965, .60), (1.0, .66), (.985, .80), (.80, .72), (.765, .85))]
    P = np.array(P); P = np.c_[P[:, 0] * np.cos(P[:, 1]), P[:, 0] * np.sin(P[:, 1])]; g.plate(P, 0, .07, 'steel_c', .012, 'steel_p', 'steel_s', holes=[circ(.60, 64)])
    for j in range(5): a = j * TAU / 5; u = np.linspace(.08, .64, 6); g.plate(arm(np.c_[u * math.cos(a), u * math.sin(a)], .045), .01, .062, 'steel_s', .010, 'steel_p')
    g.cyl((0, 0, 0), .15, .11, 'steel_c', 24, .012); g.cyl((0, 0, .11), .05, .16, 'steel_p', 12); return g
def pallet():
    """Pallet fork: pivot at the origin, fork towards +x, two ruby stones towards -x."""
    g = G(); u = np.linspace(0, 1, 12); g.plate(arm(np.c_[u * .95, 0 * u], .075 - .035 * u), 0, .07, 'steel_s', .012, 'steel_p')
    for s in (1, -1):
        g.plate(arm(np.c_[.90 + u * .24, s * (.02 + .10 * np.sin(u * 1.4))], .030), 0, .07, 'steel_s', .008, 'steel_p'); g.plate(arm(np.c_[-.05 - .42 * np.sin(u * 1.2), s * (.66 * u)], .070 - .02 * u)[::1], 0, .07, 'steel_s', .012, 'steel_p'); g.box((-.50, s * .68, .0), (.28, .085, .095), 'ruby', rot=rz(s * .45), bev=.008)
    g.cyl((0, 0, 0), .12, .10, 'steel_c', 20, .01); g.cyl((0, 0, .1), .045, .13, 'steel_p', 12); return g

# ------------------------------------------------------------------ the town. 1 unit = one wheel radius; a storey is .07
FH = .070
def window(g, c, rot, w, h, rng, sill=True, arch=False):
    """Window on a wall: c = centre of its foot on the wall, rot takes +y to the outward normal."""
    c = np.asarray(c, float); wr = rng.random(); q = np.array([[-w / 2, .0016, 0], [w / 2, .0016, 0], [w / 2, .0016, h], [-w / 2, .0016, h]])[::-1]; g.quad(q @ rot.T + c, 'win', wr); t = w * .13
    for dx, dz, sx, sz in ((-w / 2, 0, t, h), (w / 2, 0, t, h), (0, h, w + t * 2, t), (0, h * .56, w, t * .55), (0, 0, t * .55, h)): g.box(c + rot @ [dx, .0025, dz], (sx, .006, sz), 'trim', rot=rot)
    if sill: g.box(c + rot @ [0, .004, -t * .9], (w + t * 3, .014, t * .9), 'wall', rot=rot)
def sides(w, d): return [(np.array([0, d / 2, 0]), rz(0), w), (np.array([0, -d / 2, 0]), rz(PI), w), (np.array([w / 2, 0, 0]), rz(-PI / 2), d), (np.array([-w / 2, 0, 0]), rz(PI / 2), d)]
def railing(g, pts, h=.030, mat='brass_s', step=None, r=.0016):
    pts = np.asarray(pts, float); g.tube(pts + [0, 0, h], r, mat, 4); g.tube(pts + [0, 0, h * .5], r * .7, mat, 3)
    for p in pts[::step or 1]: g.box(p, (r * 2, r * 2, h), mat)
def chimney_pot(g, c, h, r): g.box(c, (r * 2.8, r * 2.8, h), 'wall'); g.box(np.add(c, (0, 0, h)), (r * 3.4, r * 3.4, h * .12), 'cap'); g.cyl(np.add(c, (0, 0, h * 1.1)), r * .8, h * .45, 'iron', 8)
def house(seed, w, d, fl, kind, balcony=False, shop=False, bay=False):
    rng = np.random.default_rng(seed); g = G(); H = fl * FH; plinth = .012; g.box((0, 0, 0), (w + .014, d + .014, plinth), 'bronze_s'); g.box((0, 0, plinth), (w, d, H), 'wall')
    for sx in (-1, 1):
        for sy in (-1, 1): g.box((sx * w / 2, sy * d / 2, plinth), (.010, .010, H), 'trim')
    for f in range(1, fl + 1): g.box((0, 0, plinth + f * FH - .005), (w + .010, d + .010, .0055), 'trim' if f == fl else 'wall')
    g.box((0, 0, plinth + H - .002), (w + .024, d + .024, .008), 'cap' if seed % 3 == 0 else 'trim', top=1.02)
    for o, R_, L in sides(w, d):
        k = max(1, int(round(L / .043))); xs = (np.arange(k) + .5) / k * L - L / 2
        for f in range(fl):
            z = plinth + f * FH + FH * .26
            for j, x in enumerate(xs):
                if f == 0 and j == k // 2:
                    g.box(o + R_ @ [x, .002, plinth], (.024, .006, FH * .62), 'paint', rot=R_, col=(.16, .07, .045, 1)); g.quad(np.array([[-.008, .0058, .030], [.008, .0058, .030], [.008, .0058, .040], [-.008, .0058, .040]])[::-1] @ R_.T + o + R_ @ [x, 0, plinth], 'win', .03)
                    g.box(o + R_ @ [x, .012, plinth + FH * .68], (.036, .024, .003), 'roof', rot=R_); g.box(o + R_ @ [x, .010, 0], (.032, .020, plinth * .5), 'bronze_s', rot=R_)
                elif f == 0 and shop: window(g, o + R_ @ [x, 0, plinth + FH * .16], R_, L / k * .78, FH * .56, rng, False); g.box(o + R_ @ [x, .014, plinth + FH * .78], (L / k * .9, .030, .0025), 'cloth', rot=R_ @ rx(-.45), col=((.45, .10, .07, 1), (.55, .46, .30, 1), (.13, .22, .18, 1))[seed % 3])
                elif not (bay and f > 0 and j == k // 2 and L >= w - 1e-6): window(g, o + R_ @ [x, 0, z], R_, min(.024, L / k * .62), FH * .52, rng)
        if bay and L >= w - 1e-6 and fl > 2:
            bh = (fl - 1.6) * FH; c = o + R_ @ [0, .009, plinth + FH]; g.box(c, (.046, .022, bh), 'cap', rot=R_)
            for f in range(fl - 2): window(g, c + R_ @ [0, .011, f * FH + FH * .22], R_, .034, FH * .54, rng, False)
            g.box(c + [0, 0, bh], (.054, .028, .012), 'roof', rot=R_, top=.5)
        if balcony and L >= w - 1e-6:
            for f in range(1, fl, 2): z = plinth + f * FH; g.box(o + R_ @ [0, .012, z], (L * .8, .026, .003), 'bronze_s', rot=R_); p = np.array([[-L * .4, 0, 0], [-L * .4, .024, 0], [-L * .2, .024, 0], [0, .024, 0], [L * .2, .024, 0], [L * .4, .024, 0], [L * .4, 0, 0]]) @ R_.T + o + [0, 0, z + .003]; railing(g, p, .022, 'iron', r=.0011)
    z = plinth + H + .006
    if kind == 'mansard':
        mh = FH * .9; V = lambda s1, s2, za, zb: s1
        g.box((0, 0, z), (w + .012, d + .012, mh), 'roof', top=(.80, .76)); g.box((0, 0, z + mh), (w * .82 + .008, d * .78 + .008, .004), 'cap'); g.box((0, 0, z + mh + .004), (w * .80, d * .76, .022), 'roof', top=(.45, .05))
        for o, R_, L in sides(w, d)[:4]:
            k = max(1, int(round(L / .060)))
            for x in (np.arange(k) + .5) / k * L * .84 - L * .42: c = o + R_ @ [x, -.012, z + mh * .16]; g.box(c, (.026, .030, mh * .52), 'wall', rot=R_); window(g, c + R_ @ [0, .015, mh * .06], R_, .016, mh * .38, rng, False); g.box(c + [0, 0, mh * .52], (.032, .036, .012), 'roof', rot=R_, top=(.1, 1))
        top = z + mh + .012
    elif kind == 'gable':
        rh = w * .62; a, b_ = w / 2 + .012, d / 2 + .012; V = np.array([[-a, -b_, 0], [a, -b_, 0], [a, b_, 0], [-a, b_, 0], [0, -b_, rh], [0, b_, rh]]) + [0, 0, z]; g.add(V, [np.array([[1, 2, 5, 4], [3, 0, 4, 5]]), ], 'roof'); g.add(V, np.array([[0, 1, 4], [2, 3, 5]]), 'wall'); g.tube([V[4], V[5]], .0035, 'cap', 5)
        for s, R_ in ((1, rz(0)), (-1, rz(PI))): window(g, (0, s * b_, z + rh * .18), R_, .024, rh * .42, rng); g.tube([(-a, s * b_, z), (0, s * b_, z + rh), (a, s * b_, z)], .003, 'cap', 4)
        for s in (-1, 1): c = np.array([s * w * .24, 0, z + rh * .34]); R_ = rz(-s * PI / 2); g.box(c, (.028, w * .30, .030), 'wall', rot=R_); window(g, c + R_ @ [0, w * .15, .004], R_, .018, .022, rng, False); g.box(c + [0, 0, .030], (.034, w * .34, .012), 'roof', rot=R_, top=(.1, 1))
        top = z + rh * .6
    elif kind == 'saw':
        k = max(2, int(round(w / .07)))
        for j in range(k): x0, x1 = -w / 2 + j * w / k, -w / 2 + (j + 1) * w / k; V = np.array([[x0, -d / 2, 0], [x1, -d / 2, 0], [x1, d / 2, 0], [x0, d / 2, 0], [x0, -d / 2, .045], [x0, d / 2, .045]]) + [0, 0, z - .004]; g.add(V, np.array([[1, 2, 5, 4]]), 'roof'); g.add(V, np.array([[0, 1, 4], [2, 3, 5]]), 'wall'); [g.quad(np.array([[x0 - .001, -d / 2 + (i + .06) * d / 4, z + .004], [x0 - .001, -d / 2 + (i + .94) * d / 4, z + .004], [x0 - .001, -d / 2 + (i + .94) * d / 4, z + .036], [x0 - .001, -d / 2 + (i + .06) * d / 4, z + .036]])[::-1], 'win', rng.random()) for i in range(4)]
        top = z + .02
    elif kind == 'tank':
        g.box((0, 0, z - .002), (w * .98, d * .98, .003), 'iron'); railing(g, np.array([[-1, -1, 0], [0, -1, 0], [1, -1, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [-1, 1, 0], [-1, 0, 0], [-1, -1, 0]]) * [w * .48, d * .48, 1] + [0, 0, z], .022, 'iron', r=.0011); c = np.array([w * .12, d * .05, z])
        for a in np.arange(4) * TAU / 4 + .78: g.box(c + [.028 * math.cos(a), .028 * math.sin(a), 0], (.004, .004, .034), 'iron')
        g.lathe([('rose_s', [(.034, 0), (.034, .052)]), ('bronze_s', [(.036, .052), (.030, .062), (0, .076)])] + [('iron', [(.034, q), (.0355, q + .001), (.0355, q + .003), (.034, q + .004)]) for q in (.008, .024, .042)], None, 18, c + [0, 0, .034]); top = z + .0
    if kind != 'tank' or True:
        for s in ([1, -1] if w > .11 else [1]): chimney_pot(g, (s * w * .30, -d * .22 * s, top - .03), .050 + .012 * rng.random(), .0075)
    g.tube([(w / 2 + .004, d / 2 - .012, z), (w / 2 + .004, d / 2 - .012, plinth)], .0022, 'rose_s', 5); return g
def tower(seed, r, fl, top='dome', body='wall'):
    """Four kinds, so no two neighbours match: domed stair tower, brick tower with a cone, square clock tower, copper lantern tower. Windows stand in plain columns."""
    rng = np.random.default_rng(seed); g = G(); H = fl * FH
    def finial(z, s=1.0): g.lathe([('brass_s', [(.008 * s, z), (.004 * s, z + .012), (.008 * s, z + .020), (.002 * s, z + .030), (0, z + .060)])], None, 8)
    if top == 'clock':
        w = r * 1.80; g.box((0, 0, 0), (w * 1.14, w * 1.14, .014), 'bronze_s'); g.box((0, 0, .014), (w, w, H), body); z1 = .014 + (fl - 1.25) * FH; g.box((0, 0, z1), (w * 1.08, w * 1.08, .007), 'cap')
        for sx in (-1, 1):
            for sy in (-1, 1): g.box((sx * w / 2, sy * w / 2, .014), (.013, .013, H), 'trim')
        for o, R_, L in sides(w, w):
            for f in range(1, fl - 1): window(g, o + R_ @ [0, 0, .014 + f * FH + FH * .22], R_, .022, FH * .50, rng)
            c = o + R_ @ [0, .001, z1 + .048]; F = facing(R_ @ np.array([0, 1.0, 0])); g.lathe([('cap', [(.036, -.001), (.036, .006), (.031, .007)]), ('enamel', [(.031, .004), (0, .004)])], None, 24, c, F); g.box(c + R_ @ [0, .0060, 0], (.0032, .0015, .025), 'ink', rot=R_); g.box(c + R_ @ [.008, .0060, -.0016], (.018, .0015, .0034), 'ink', rot=R_)
        z = .014 + H; g.box((0, 0, z), (w * 1.18, w * 1.18, .008), 'cap'); g.box((0, 0, z + .008), (w * 1.10, w * 1.10, .030), 'roof', top=.66); g.box((0, 0, z + .038), (w * .70, w * .70, r * 2.0), 'roof', top=.05); finial(z + .036 + r * 2.0); return g
    g.cyl((0, 0, 0), r * 1.14, .014, 'bronze_s', 20); g.lathe([(body, [(r, .014), (r * .95, H)])], None, 24)
    for f in range(1, fl):
        for j in range(3): a = j * TAU / 3 + seed; q = r * (1 - .05 * (f + .5) / fl) * math.cos(PI / 24); window(g, (q * math.sin(a) * 1.01, q * math.cos(a) * 1.01, .014 + f * FH + FH * .22), rz(-a), .024, FH * .52, rng, False)
    z = H + .012; g.lathe([('cap', [(r * .95, z - .012), (r * 1.14, z), (r * 1.14, z + .005), (r * .70, z + .005)])], None, 24); z += .005
    if top == 'dome': u = np.linspace(0, PI / 2, 10); g.lathe([('roof', [(r * 1.04 * math.cos(q), z + r * 1.20 * math.sin(q)) for q in u[:-1]] + [(0, z + r * 1.20)])], None, 24); finial(z + r * 1.17)
    elif top == 'cone': g.lathe([('roof', [(r * 1.20, z - .002), (r * .55, z + r * 1.3), (0, z + r * 3.2)])], None, 14, smooth=False); finial(z + r * 3.1, .7)
    else:          # open lantern with a bell
        a = np.linspace(0, TAU, 25); railing(g, np.c_[r * 1.08 * np.cos(a), r * 1.08 * np.sin(a), np.full(25, z)], .022, 'iron', 3, .0011)
        for b in np.arange(6) * TAU / 6: g.box((r * .72 * math.cos(b), r * .72 * math.sin(b), z), (.0075, .0075, .072), 'cap', rot=rz(b))
        g.ball((0, 0, z + .040), r * .34, 'bronze_s', 12, 1.1); z += .072; g.lathe([('cap', [(r * .92, z), (r * .92, z + .005)]), ('roof', [(r * .92, z + .005), (r * .70, z + .030), (r * .30, z + .052), (0, z + .085)])], None, 20); finial(z + .080, .8)
    return g
def lamp_post(h=.085):
    g = G(); g.lathe([('iron', [(.007, 0), (.007, .006), (.0028, .012), (.002, h)])], None, 8); g.lathe([('brass_p', [(.002, h), (.006, h + .002), (.006, h + .004)]), ('lamp', [(.0055, h + .004), (.0072, h + .012), (.0055, h + .018)]), ('iron', [(.0078, h + .018), (.002, h + .025), (0, h + .031)])], None, 8); g.box((0, 0, h * .84), (.018, .0015, .0015), 'iron'); return g
SKIN = (.42, .25, .16, 1)
def person(pose, seed, H=.046):
    """About 1.75 m tall in the scale where a storey is 2.7 m. Jointed enough to read at eight pixels."""
    rng = np.random.default_rng(seed); g = G(); k = H / 1.78; cs = [(.10, .12, .16, 1), (.24, .15, .09, 1), (.30, .25, .17, 1), (.08, .08, .08, 1), (.34, .09, .06, 1), (.50, .45, .35, 1), (.12, .18, .14, 1)]; sh, tr, cap = (cs[i] for i in rng.choice(7, 3, replace=False)); P = lambda *a: np.array(a, float) * k
    limb = lambda pts, r, c: g.tube([P(*q) for q in pts], np.array(r) * k, 'paint', 5, col=c, caps=True); lean = {'push': .30, 'oil': .42, 'reach': .05, 'carry': .06, 'hammer': .22, 'pull': -.28, 'walk': .05}.get(pose, 0.0); hip, nk = (0, 0, .92), (lean * .62, 0, 1.46)
    st = {'walk': .22, 'push': .30, 'carry': .18, 'pull': .26, 'hammer': .16}.get(pose, .05)
    if pose == 'sit': hip = (0, 0, .50); nk = (.02, 0, 1.04); [limb([(0, s * .10, .50), (.42, s * .11, .50), (.44, s * .11, .06)], [.085, .07, .055], tr) for s in (1, -1)]; g.box(P(-.02, 0, 0), np.array([.36, .36, .42]) * k, 'paint', col=(.22, .14, .08, 1))
    else: limb([(0, .10, .94), (st * .55 + .04, .11, .50), (st, .11, .04)], [.095, .07, .055], tr); limb([(0, -.10, .94), (-st * .35, -.11, .50), (-st, -.11, .04)], [.095, .07, .055], tr); [g.box(P(x + .05, s * .11, 0), np.array([.26, .10, .09]) * k, 'paint', col=(.03, .025, .02, 1)) for x, s in ((st, 1), (-st, -1))]
    limb([hip, ((hip[0] + nk[0]) / 2, 0, (hip[2] + nk[2]) / 2 + .02), nk], [.155, .175, .12], sh); hd = np.array([nk[0] + lean * .16 + .02, 0, nk[2] + .20]); g.ball(hd * k, .105 * k, 'paint', 8, 1.15, SKIN); g.lathe([[(.125, .05), (.12, .12), (0, .17)]], 'paint', 8, hd * k, None, cap, scale=k); g.box((hd + [.10, 0, .05]) * k, np.array([.14, .16, .02]) * k, 'paint', col=cap)
    if rng.random() < .5: g.box(P(hip[0] + .15 + lean * .2, 0, hip[2] - .32), np.array([.03, .30, .62]) * k, 'paint', col=(.36, .30, .22, 1))
    sh_ = np.array([nk[0], 0, nk[2] - .08]); arms = {'stand': [(.06, .24, -.62), (.06, -.24, -.62)], 'walk': [(.28, .22, -.52), (-.24, -.22, -.52)], 'push': [(.52, .16, -.22), (.52, -.16, -.22)], 'oil': [(.56, .10, -.30), (.46, -.18, -.40)], 'reach': [(.42, .16, .52), (.36, -.14, .40)], 'carry': [(.40, .20, -.32), (.40, -.20, -.32)], 'hammer': [(.44, .10, .36), (.30, -.18, -.36)], 'pull': [(.58, .08, .02), (.54, -.08, -.04)], 'sit': [(.36, .18, -.34), (.36, -.18, -.34)]}[pose]
    for s, a in zip((1, -1), arms): e = sh_ + np.array(a); mid = sh_ + np.array(a) * .5 + [-.04, s * .10, -.06]; limb([sh_ + [0, s * .17, 0], mid, e], [.062, .052, .042], sh); g.ball(e * k, .05 * k, 'paint', 6, col=SKIN)
    e = sh_ + np.array(arms[0])
    if pose == 'oil': g.cyl((e + [.02, 0, -.14]) * k, .10 * k, .18 * k, 'rose_s', 8); g.tube([(e + [.06, 0, .0]) * k, (e + [.34, 0, -.02]) * k, (e + [.50, 0, -.14]) * k], .016 * k, 'brass_s', 4)
    if pose == 'carry': g.box((e * [1, 0, 1] + [.10, 0, -.08]) * k, np.array([.36, .46, .30]) * k, 'paint', col=(.30, .20, .11, 1))
    if pose == 'hammer': g.tube([(e + [-.04, 0, -.08]) * k, (e + [.10, 0, .34]) * k], .02 * k, 'paint', 4, col=(.30, .19, .1, 1)); g.box((e + [.10, 0, .30]) * k, np.array([.26, .10, .12]) * k, 'steel_s')
    if pose == 'reach': g.tube([(e + [-.02, 0, -.9]) * k, (e + [.10, 0, 1.1]) * k], .018 * k, 'paint', 4, col=(.30, .19, .1, 1)); g.box((e + [.12, 0, 1.1]) * k, np.array([.24, .14, .16]) * k, 'paint', col=(.55, .50, .40, 1))
    return g
def barrel_(c=(.24, .14, .07, 1), oil=False):
    g = G(); p = [(.0095, 0), (.0115, .008), (.012, .015), (.0115, .022), (.0095, .030)]; g.lathe([p, [(.0095, .030), (.0085, .0285), (0, .0285)]], 'paint', 12, col=c)
    for z, r in ((.005, .0109), (.0235, .0113)): g.lathe([('iron', [(r - .001, z), (r + .0007, z + .0005), (r + .0007, z + .003), (r - .001, z + .0035)])], None, 12)
    return g
def crates(seed):
    rng = np.random.default_rng(seed); g = G()
    for x, y, z, s in ((0, 0, 0, .026), (.030, .004, 0, .024), (.012, .002, .026, .022), (-.004, .030, 0, .020)):
        a = rng.uniform(-.25, .25); c = (.30 * rng.uniform(.7, 1.2), .20, .11, 1); g.box((x, y, z), (s, s, s), 'paint', rot=a, col=c); [g.box((x, y, z + q * s), (s * 1.06, s * 1.06, s * .12), 'paint', rot=a, col=(.22, .14, .075, 1)) for q in (.02, .86)]
    return g
def cart():
    g = G(); wd = (.27, .17, .09, 1); g.box((0, 0, .016), (.066, .032, .003), 'paint', col=wd)
    for s in (-1, 1): g.box((0, s * .0155, .019), (.066, .002, .014), 'paint', col=wd); [g.lathe([('iron', [(.0115, -.0015), (.0115, .0015)]), ('iron', [(.0115, .0015), (.009, .0015)]), ('paint', [(.009, .0005), (0, .0012)])], None, 12, (x, s * .0195, .0115), rx(-s * PI / 2)) for x in (-.02, .022)]
    for x, y in ((-.018, 0), (.004, .004), (.020, -.004)): g.put(barrel_(), (x, y, .019), scale=.8)
    g.tube([(-.033, .010, .02), (-.062, .010, .034)], .0014, 'iron', 4); g.tube([(-.033, -.010, .02), (-.062, -.010, .034)], .0014, 'iron', 4); return g
def tram(seed=0):
    rng = np.random.default_rng(seed); g = G(); c = ((.40, .055, .040, 1), (.05, .16, .13, 1), (.46, .27, .07, 1))[seed % 3]; L, w = .150, .050; g.box((0, 0, .010), (L * .96, w * .8, .008), 'iron'); g.box((0, 0, .018), (L, w, .026), 'gloss', col=c); g.box((0, 0, .044), (L * .96, w * .92, .026), 'gloss', col=(.50, .44, .33, 1)); g.box((0, 0, .070), (L * 1.02, w * 1.06, .006), 'gloss', col=(.62, .56, .45, 1), bev=.002); g.box((0, 0, .076), (L * .80, w * .50, .008), 'gloss', col=c, top=.90); [g.box((x, 0, .084), (.012, w * .30, .004), 'bronze_s') for x in (-L * .25, 0, L * .25)]
    for s, R_ in ((1, rz(0)), (-1, rz(PI))):
        for x in np.linspace(-L * .40, L * .40, 7): window(g, np.array([x, s * w * .46, .047]), R_, .015, .019, rng, False)
        g.box((0, s * w * .5, .0425), (L, .002, .003), 'brass_p'); [g.lathe([('iron', [(.008, -.002), (.008, .002)]), ('steel_s', [(.008, .002), (0, .002)])], None, 12, (x, s * w * .42, .008), rx(-s * PI / 2)) for x in (-L * .32, -L * .2, L * .2, L * .32)]
    for s, R_ in ((1, rz(-PI / 2)), (-1, rz(PI / 2))): window(g, np.array([s * L * .481, 0, .046]), R_, .030, .020, rng, False); g.ball((s * L * .505, 0, .031), .0042, 'lamp', 8)
    g.tube([(-.01, 0, .085), (-.034, 0, .118)], .0012, 'iron', 4); return g
def laundry(seed, L=.20):
    rng = np.random.default_rng(seed); g = G(); u = np.linspace(-1, 1, 13); zc = .112 - .012 * (1 - u * u); g.tube(np.c_[u * L / 2, 0 * u, zc], .0008, 'iron', 3); [g.box((s * L / 2, 0, 0), (.003, .003, .114), 'iron') for s in (-1, 1)]; x = -L * .42; pal = [(.62, .58, .50, 1), (.50, .13, .09, 1), (.16, .23, .32, 1), (.60, .47, .22, 1), (.20, .29, .22, 1), (.55, .50, .44, 1)]
    while x < L * .40:
        w, h = rng.uniform(.012, .028), rng.uniform(.022, .046); z = .112 - .012 * (1 - (2 * (x + w / 2) / L) ** 2); k = 5; s = np.linspace(0, 1, k); sway = rng.uniform(-.008, .008)
        V = np.array([[x + w * a, sway * b + .003 * math.sin(a * 9 + seed) * b, z - h * b] for b in (0, .5, 1) for a in s]); i, j = np.meshgrid(range(2), range(k - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); g.add(V, np.c_[i * k + j, i * k + k + j, i * k + k + j + 1, i * k + j + 1], 'cloth', True, 0.0, pal[rng.integers(6)]); x += w + rng.uniform(.004, .010)
    return g
def ladder(h=.20, w=.016): g = G(); [g.box((s * w / 2, 0, 0), (.0022, .0022, h), 'iron') for s in (-1, 1)]; [g.box((0, 0, z), (w, .0016, .0016), 'iron') for z in np.arange(.008, h, .011)]; return g
def rail_arc(a0, a1, r=1.0, n=9, h=.042):
    a = np.linspace(a0, a1, n); g = G(); railing(g, np.c_[r * np.cos(a), r * np.sin(a), 0 * a], h, 'brass_s', 2, .0016); return g
def crane():
    g = G(); g.box((0, 0, 0), (.05, .05, .012), 'iron'); g.cyl((0, 0, .012), .010, .10, 'bronze_s', 10); g.box((0, 0, .112), (.040, .030, .030), 'wall'); g.box((0, 0, .142), (.046, .036, .008), 'roof', top=.6)
    A, B = np.array([.01, 0, .13]), np.array([.16, 0, .225])
    for s in (-1, 1): g.tube([A + [0, s * .009, 0], B + [0, s * .003, 0]], .0022, 'brass_s', 4); g.tube([A + [0, s * .009, .020], B + [0, s * .003, .004]], .0016, 'brass_s', 4); [g.tube([A + (B - A) * q + [0, s * .009 * (1 - q * .6), .0], A + (B - A) * (q + .1) + [0, s * .009 * (1 - q * .6), .020 * (1 - q * .8)]], .0011, 'brass_s', 3) for q in np.arange(0, .9, .1)]
    g.tube([B, B - [0, 0, .10]], .0009, 'iron', 3); g.lathe([('steel_p', [(.016, 0), (.016, .006)]), ('steel_c', [(.016, .006), (.005, .006)])], None, 14, B - [0, 0, .11]); g.tube([A + [0, 0, .03], (-.02, 0, .185), B], .0009, 'iron', 3); return g
def stack(seed=0):
    """A riveted factory chimney, 1 unit tall."""
    g = G(); g.lathe([('bronze_s', [(.105, 0), (.105, .05)]), ('bronze_s', [(.105, .05), (.075, .075)]), ('brick' if seed % 2 else 'iron', [(.066, .075), (.046, .93)]), ('bronze_s', [(.046, .93), (.058, .95), (.058, .985)]), ('bronze_s', [(.058, .985), (.044, .985)]), ('ink', [(.044, .985), (.042, .90), (0, .90)])], None, 20, col=(.30, .135, .09, 1))
    for z in (.30, .78): r = .066 - .020 * (z - .075) / .855; g.lathe([('bronze_s' if seed % 2 else 'brass_s', [(r - .001, z), (r + .0025, z + .001), (r + .0025, z + .012), (r - .001, z + .013)])], None, 20)
    for s in (-1, 1): g.tube([(s * .010, -.070 * 1.0, .08), (s * .010, -.052, .93)], .0018, 'steel_s', 4)
    for z in np.arange(.10, .92, .022): g.box((0, -(.0705 - .0185 * (z - .08) / .85), z), (.020, .002, .002), 'steel_s')
    g.lathe([('bronze_s', [(.085, .60), (.085, .606)]), ('bronze_s', [(.085, .606), (.052, .606)])], None, 20); a = np.linspace(0, TAU, 21); railing(g, np.c_[.083 * np.cos(a), .083 * np.sin(a), np.full(21, .606)], .034, 'brass_s', 2, .0014); return g
def pipe_run(seed):
    rng = np.random.default_rng(seed); g = G(); y = .010
    for j, (m, r) in enumerate((('rose_s', .0075), ('brass_s', .0055), ('steel_s', .0045))): g.tube([(-.16, y, 0), (-.16, y, .022), (-.14, y, .030), (.14, y, .030), (.16, y, .022), (.16, y, 0)], r, m, 8); [g.lathe([(m, [(r, -.004), (r * 1.7, -.004), (r * 1.7, .004), (r, .004)])], None, 10, (x, y, .030), ry(PI / 2)) for x in (-.10, .02, .11)]; y += .021
    g.tube([(0, .010, .030), (0, .010, .050)], .002, 'iron', 4); a = np.linspace(0, TAU, 13)[:-1]; g.tube(np.c_[.012 * np.cos(a), .010 + .012 * np.sin(a), np.full(12, .050)], .0016, 'paint', 4, True, col=(.42, .07, .05, 1)); return g
def gauge():
    g = G(); g.cyl((0, 0, 0), .004, .05, 'brass_s', 8); R_ = rx(PI / 2 - .5); c = np.array([0, 0, .062]); g.lathe([('brass_p', [(.020, -.006), (.020, .004), (.0175, .006)]), ('enamel', [(.0175, .003), (0, .003)])], None, 24, c, R_); g.box(c + R_ @ [.003, .003, .0035], (.016, .0016, .0008), 'ink', rot=R_ @ rz(.8)); [g.box(c + R_ @ [.0145 * math.cos(q), .0145 * math.sin(q), .0032], (.0040, .0012, .0006), 'ink', rot=R_ @ rz(q)) for q in np.linspace(-.7, 3.84, 10)]; return g
def spare_gears(seed):
    rng = np.random.default_rng(seed); g = G(); z = 0
    for j in range(4): m = ('brass', 'steel', 'rose', 'bronze')[(seed + j) % 4]; g.put(wheel((18, 24, 30)[(seed + j) % 3], ('rim', 'a4')[j % 2] if j < 3 else 'c6', m), (rng.uniform(-.006, .006), rng.uniform(-.006, .006), z), rz(rng.uniform(0, 6)), .034 * rng.uniform(.8, 1.1)); z += .0037
    return g
def big_screw(m='blue_p'): g = G(); g.lathe([('steel_c', [(.074, 0), (.074, .004)]), ('steel_p', [(.074, .004), (.068, .008), (.05, .008)])], None, 28); screw(g, (0, 0, .004), .052, m, .4, .030); return g

def library(W):
    """Everything small, by name."""
    H = {'m0': house(1, .140, .110, 4, 'mansard', balcony=True, shop=True), 'm1': house(2, .115, .105, 5, 'mansard', bay=True), 'm2': house(3, .170, .120, 3, 'mansard', shop=True), 'g0': house(4, .100, .130, 4, 'gable', balcony=True), 'g1': house(5, .120, .110, 3, 'gable', shop=True), 'g2': house(6, .090, .115, 5, 'gable', bay=True),
         't0': tower(7, .052, 5), 't1': tower(8, .044, 6, 'cone', 'brick'), 't2': tower(13, .052, 6, 'clock'), 't3': tower(14, .048, 5, 'lantern', 'roof'), 's0': house(9, .240, .150, 2, 'saw'), 's1': house(10, .180, .130, 2, 'saw', shop=True), 'k0': house(11, .120, .120, 4, 'tank', balcony=True), 'k1': house(12, .100, .100, 6, 'tank', bay=True)}
    P = {f'p{j}': person(q, 50 + j) for j, q in enumerate(('stand', 'walk', 'push', 'oil', 'reach', 'carry', 'hammer', 'pull', 'sit', 'walk', 'stand', 'oil'))}
    X = {'lamp': lamp_post(), 'barrel': barrel_(), 'barrel2': barrel_((.09, .10, .11, 1)), 'crates': crates(1), 'crates2': crates(2), 'cart': cart(), 'tram0': tram(0), 'tram1': tram(1), 'tram2': tram(2), 'wash0': laundry(1), 'wash1': laundry(2), 'wash2': laundry(3), 'ladder': ladder(), 'crane': crane(), 'pipes': pipe_run(1), 'gauge': gauge(), 'spare0': spare_gears(0), 'spare1': spare_gears(1), 'screw': big_screw(), 'stack0': stack(0), 'stack1': stack(1),
         'jewel': jewel(G(), (0, 0, 0), .05), 'railo': rail_arc(0, TAU / 16, .93), 'raili': rail_arc(0, TAU / 16, .69), 'railm': rail_arc(0, TAU / 16, .675)}
    a = np.linspace(0, TAU, 97); tr = G(); [tr.tube(np.c_[r * np.cos(a[:-1]), r * np.sin(a[:-1]), np.full(96, .006)], .0022, 'steel_p', 4, True) for r in (.728, .752)]; [tr.box((.74 * math.cos(q), .74 * math.sin(q), 0), (.040, .008, .003), 'paint', rot=q, col=(.16, .10, .06, 1)) for q in np.arange(120) * TAU / 120]; X['track'] = tr
    parts = {k: g.obj(W, k, proto=True) for k, g in {**H, **P, **X}.items()}
    return parts, sorted(H), sorted(P, key=lambda s: int(s[1:]))
