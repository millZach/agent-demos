"""Town: the small models that are copied all over: roof tiles, lattices, paper windows, goods, street furniture. Each maker gets a mesh collector m.
Wall panels stand in the y-z plane, front +x, middle of the bottom edge at the origin, 1 m x 1 m, and are stretched to fit."""
from town_kit import *
from town_kit import _ringq
N1 = (1, 1, 1); TW, TC = .265, .235                  # tile column width, visible length of one tile
CREAM, WHITE = c3('ece2cc'), c3('e6e0d4'); BAM, BAMG, BAMD = c3('b89f66'), c3('8f9560'), c3('80694a'); STRAW_, ROPE = c3('bfa268'), c3('a08a5e'); IRONC = c3('34312f'); RED = c3('93392c'); STN = c3('928b80'); MUD = c3('b1935f')
def _prof(P): y = np.array(P); t = np.clip(np.abs(y + .095) / .045, 0, 1); return .010 * ((y - .04) / .09) ** 2 * (y > -.05) + .010 * (y <= -.05) + .034 * np.cos(t * np.pi / 2) ** 2
def tile(m, n, v, lod):
    """One column of pantiles, eave at x = 0, running up to x = -n * TC. The lowest tile has a turned-down edge and a round end with a crest."""
    n = int(n); rg = m.rg; y = np.array({'f': [-.1325, -.122, -.11, -.095, -.08, -.066, -.052, -.036, -.01, .03, .07, .105, .1325], 'm': [-.1325, -.113, -.095, -.077, -.05, 0, .07, .1325], 'c': [-.1325, -.095, -.05, .04, .1325]}[lod]); z = _prof(y); k = len(y)
    R = {'f': [(-TC - .012, .002), (-.016, .0262), (-.004, .0232), (0, .0145), (-.003, -.002)], 'm': [(-TC - .01, .002), (0, .025), (0, .025), (-.002, 0)], 'c': [(-TC - .01, .002), (0, .025), (0, .025), (-.002, 0)]}[lod]; R = np.array(R); r = len(R); i = np.arange(n)
    jx, jz, tl = rg.normal(0, .004, n), rg.normal(0, .002, n), rg.normal(0, .012, n); jx[0] = 0; V = np.empty((n, r, k, 3)); V[..., 0] = (-i * TC + jx)[:, None, None] + R[:, 0][None, :, None]; V[..., 1] = y; V[..., 2] = z + (R[:, 1][None, :, None] + jz[:, None, None]) + tl[:, None, None] * y
    a = (np.arange(k - 1)[None] + k * np.arange(r - 1)[:, None])
    if lod != 'f': a = a[[0, 2]]
    a = a.ravel(); Q = (np.stack([a, a + k, a + k + 1, a + 1], -1)[None] + (i * r * k)[:, None, None]).reshape(-1, 4); rn = np.repeat(rg.random(n), r * k); m.add(V, Q, None, TILE, N1, None, rn)
    lip = np.stack([np.c_[np.full(k, .002), y, z + .024], np.c_[np.full(k, .007), y, -.05 + .3 * z], np.c_[np.full(k, -.03), y, -.052 + .3 * z]]); m.sheet(lip[::-1], TILE, N1, rnd=rn[0], smooth=False)
    if lod == 'c': m.lathe([(.042, 0), (.042, .02), (0, .021)], TILE, N1, (.002, -.095, .012), 6, rot(0, math.pi / 2), smooth=False)
    else: m.lathe([(.043, -.01), (.043, .018), (.039, .022), (.033, .022), (.030, .013), (.016, .013), (.013, .019), (0, .021)], TILE, N1, (.003, -.095, .010), 14 if lod == 'f' else 8, rot(0, math.pi / 2))
def verge(m, n, lod):
    """Edge tiles along a gable: outside is +y."""
    n = int(n); O = np.array([(-.13, .012), (-.105, .044), (-.065, .066), (-.02, .052), (.012, .02), (.02, -.02), (.02, -.11), (0, -.113)]) if lod != 'c' else np.array([(-.12, .012), (-.065, .066), (.015, .02), (.02, -.11)]); k = len(O); i = np.arange(n); V = np.empty((n, 4, k, 3)); rn = np.repeat(m.rg.random(n), 4 * k)
    for j, (x, g) in enumerate(((-TC - .01, 0), (0, 1), (0, 1), (-.002, 0))): V[:, j, :, 0] = (-i * TC)[:, None] + x; V[:, j, :, 1] = O[:, 0] + .009 * g; V[:, j, :, 2] = O[:, 1] + .023 * g
    a = np.concatenate([np.arange(k - 1), 2 * k + np.arange(k - 1)]); m.add(V, (np.stack([a, a + k, a + k + 1, a + 1], -1)[None] + (i * 4 * k)[:, None, None]).reshape(-1, 4), None, TILE, N1, None, rn); m.lathe([(.05, 0), (.05, .02), (.04, .024), (.034, .016), (0, .02)], TILE, N1, (.004, -.065, .02), 10, rot(0, math.pi / 2))
def ridge(m, v):
    """One metre of ridge along y: a white mortar bed, flat tiles in layers, round tiles on top."""
    v = int(v); m.box(-.165, .165, -.5, .5, -.09, .012, PLASTER, c3('cfc7b8'), bv=0); z = .012
    for i in range(v):
        w = .155 - .011 * i + (.018 if i % 2 == 0 else 0); y = -.5 - m.rg.uniform(0, .14)
        while y < .5: y1 = min(y + .27, .5); m.box(-w, w, max(y, -.5), y1 - .003, z, z + .027, TILE, N1, bv=.006); y = y1
        m.box(-w + .02, w - .02, -.5, .5, z + .02, z + .036, PLASTER, c3('b9b1a3'), bv=0); z += .034
    for j in range(4): y = -.5 + .25 * j; m.tube([(0, y - .012, z + .012), (0, y + .012, z + .012), (0, y + .25, z + .008)], [.086, .084, .077], TILE, N1, 12)
def oni(m, v):
    """Ornament tile at the end of a ridge, facing +x."""
    H = [(.16, -.06), (.27, -.05), (.31, .02), (.27, .09), (.19, .13), (.155, .21), (.15, .31), (.125, .39), (.07, .44)] if int(v) % 2 == 0 else [(.13, -.06), (.23, -.03), (.25, .05), (.17, .10), (.17, .22), (.19, .33), (.10, .41), (.05, .50)]; O = H + [(0, H[-1][1] + .015)] + [(-a, b) for a, b in H[::-1]]
    m.prism(O, .07, TILE, N1, at=(-.02, 0, 0)); m.lathe([(.095, 0), (.095, .03), (.085, .04), (.074, .04), (.07, .024), (.04, .024), (.034, .036), (0, .042)], TILE, N1, (.045, 0, .25), 20, rot(0, math.pi / 2))
    for sg in (-1, 1): t = np.linspace(0, 8.5, 22); q = .062 * (1 - t / 11); m.tube(np.c_[np.full(22, .055), sg * (.225 - q * np.cos(t)), .03 + q * np.sin(t)], np.linspace(.017, .009, 22), TILE, N1, 6)
def rafters(m):
    """Underside of an overhanging roof, 1 m wide and 1 m of run back from the eave at x = 0; z = 0 is under the tiles."""
    for i in range(5): m.box(-1, 0, -.5 + .2 * i, -.303 + .2 * i, -.028, -.01, WOOD, N1, bv=0)
    for y in (-.36, 0, .36): m.box(-1, -.05, y - .026, y + .026, -.095, -.028, WOOD, N1)
    m.box(-.03, 0, -.5, .5, -.075, .004, WOOD, N1)
def shing(m, v):
    """One square metre of overlapping cedar boards; the eave is at x = 0."""
    for i in range(6):
        y = -.5 - m.rg.uniform(0, .1)
        while y < .5: w = m.rg.uniform(.09, .19); x = -i / 6 + m.rg.uniform(-.02, .012); m.raw((x - .13, max(-.5, y) + w / 2 - .003, .026 + m.rg.uniform(0, .006)), (.14, w / 2 - .003, .006), SHINGLE, N1, R=rot(m.rg.normal(0, .012), .075, m.rg.normal(0, .02)), bv=.002); y += w
def pebble(m, v): _rock(m, (0, 0, .05), .11, .6)
def _rock(m, at, r, sq=.7, col=STN, seed=None):
    t, p = np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 13)[:-1]; T, P = np.meshgrid(t, p, indexing='ij'); D = np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1); o = m.rg.uniform(0, 50); q = 1 + .22 * L.noise(D[..., 0] * 1.4 + o, D[..., 1] * 1.4 + D[..., 2]) + .1 * L.noise(D[..., 0] * 3 + o, D[..., 1] * 3 - D[..., 2] * 3); V = D * (r * q)[..., None] * np.array([1, m.rg.uniform(.7, 1.1), sq]); m.add(V.reshape(-1, 3) + np.asarray(at), _ringq(9, 12)[:, ::-1], None, STONE, col)
# ---------------------------------------------------------------- wall panels
def koshi(m, v):
    """Wooden lattice. a fine and even, b one thick bar then two short thin ones, c heavy, d very fine."""
    e = .001; m.box(-.03, .02, -.5, .5, 0, .04, WOOD, N1); m.box(-.03, .02, -.5, .5, .965, 1, WOOD, N1); [m.box(-.03, .02, s * .5 - .022, s * .5 + .022, 0, 1, WOOD, N1) for s in (-1, 1)]
    if v == 'b':
        for i in range(5): y = -.4 + .2 * i; m.box(-.018, .022, y - .02, y + .02, e, 1 - e, WOOD, N1); [m.box(-.012, .014, y + q - .011, y + q + .011, e, .74, WOOD, N1) for q in (.062, .118)]
        m.box(-.02, .012, -.5, .5, .735, .765, WOOD, N1)
    else:
        n, w = {'a': (15, .0125), 'c': (9, .026), 'd': (22, .008)}[v]
        for i in range(n): y = -.5 + (i + 1) / (n + 1) + m.rg.normal(0, .0012); m.box(-.012, .016 if v != 'c' else .035, y - w, y + w, e, 1 - e, WOOD, N1)
    for z in (.3, .62): m.box(-.026, -.010, -.5, .5, z, z + .022, WOOD, N1)
def _frame(m, t=.032, d=.016): [m.box(-d, d, s * (.5 - t / 2) - t / 2, s * (.5 - t / 2) + t / 2, 0, 1, WOOD, N1) for s in (-1, 1)]; m.box(-d, d, -.5, .5, 0, .03, WOOD, N1); m.box(-d, d, -.5, .5, .972, 1, WOOD, N1)
def shoji(m, g):
    _frame(m); m.box(-.01, .012, -.47, .47, .03, .2, WOOD, N1); m.box(-.016, .016, -.47, .47, .2, .222, WOOD, N1); G = np.stack(np.meshgrid(np.linspace(-.47, .47, 5), np.linspace(.2, .975, 6)), -1); m.sheet(np.concatenate([np.full(G.shape[:2] + (1,), -.004), G], -1), PAPER, CREAM, ex=float(g))
    for y in (-.235, 0, .235): m.box(-.003, .008, y - .006, y + .006, .2, .975, WOOD, N1, bv=0)
    for z in np.linspace(.2, .975, 8)[1:-1]: m.box(-.003, .007, -.47, .47, z - .0035, z + .0035, WOOD, N1, bv=0)
def door(m, g):
    _frame(m, .045, .018); m.box(-.01, .008, -.46, .46, .03, .30, WOOD, N1); m.box(-.018, .018, -.46, .46, .30, .33, WOOD, N1); G = np.stack(np.meshgrid(np.linspace(-.46, .46, 4), np.linspace(.32, .975, 4)), -1); m.sheet(np.concatenate([np.full(G.shape[:2] + (1,), -.012), G], -1), PAPER, CREAM, ex=float(g))
    for i in range(12): y = -.42 + .0763 * i; m.box(-.008, .010, y - .009, y + .009, .33, .975, WOOD, N1, bv=0)
    m.box(-.010, .006, -.46, .46, .64, .652, WOOD, N1); m.box(.012, .022, .36, .39, .44, .52, IRON, IRONC)
def mushi(m):
    """Low upper windows with thick plaster bars."""
    m.box(-.10, -.08, -.5, .5, 0, 1, DARK, c3('1a1512'), bv=0); t = np.linspace(0, 1, 6)
    for i in range(8): y = -.5 + (i + .5) / 8; m.tube(np.c_[np.full(6, -.005), np.full(6, y), t], .034 + .003 * np.sin(t * 9 + i), PLASTER, N1, 8, False)
def board(m, v):
    """Upright boards, rain-worn, with thin battens (v = b)."""
    y = -.5
    while y < .499: w = min(m.rg.uniform(.13, .24), .5 - y); w = .5 - y if .5 - y - w < .06 else w; m.box(-.02, m.rg.uniform(-.004, .004), y, y + w - .004, 0, 1, WOOD, N1); y += w; v == 'b' and m.box(-.01, .018, y - .02, y + .014, 0, 1, WOOD, N1)
def clap(m):
    """Lapped level boards held by upright strips."""
    for i in range(5): m.raw((0, 0, (i + .5) / 5), (.006, .5, .108), WOOD, N1, R=rot(0, .06), bv=.002)
    for y in (-.33, .0, .33): m.box(.006, .03, y - .014, y + .014, 0, 1, WOOD, N1)
def sudare(m, v):
    """Hanging bamboo blind; the top edge is at the origin, 1 m wide, 1 m long."""
    c = {'0': BAM, '1': BAMD, '2': BAMG}[v]
    for i in range(76): z = -.02 - i * .01285; m.raw((m.rg.normal(0, .001), 0, z), (.0022, .5, .0044), BAMBOO, c, R=rot(0, m.rg.normal(0, .2), m.rg.normal(0, .0025)), bv=0)
    for y in (-.4, -.14, .14, .4): m.box(-.004, .004, y - .003, y + .003, -1, 0, CLOTH, c3('5a4632'), bv=0)
    m.box(-.012, .012, -.51, .51, -.02, .008, BAMBOO, BAMD); m.box(-.01, .01, -.505, .505, -1.008, -.99, BAMBOO, BAMD); m.box(-.005, .006, -.5, .5, -.075, -.02, CLOTH, c3('6d6b45'), bv=0)
def sudarer(m): m.tube([(0, -.5, -.07), (0, 0, -.075), (0, .5, -.07)], .062, BAMBOO, BAM, 10); [m.tube([(0, y, 0), (.066, y, -.05), (.03, y, -.14), (-.05, y, -.10), (0, y, 0)], .004, CLOTH, c3('9b3a2a'), 4) for y in (-.3, .3)]
def koran(m, v):
    """Balcony railing, 1 m long, .8 m high."""
    m.tube([(0, -.5, .8), (0, .5, .8)], .032, WOOD, N1, 8) if v == 'a' else m.box(-.03, .03, -.5, .5, .77, .82, WOOD, N1); m.box(-.018, .018, -.5, .5, .42, .46, WOOD, N1); m.box(-.03, .03, -.5, .5, .06, .12, WOOD, N1); m.box(-.03, .03, -.03, .03, 0, .77, WOOD, N1)
    if v == 'b': [m.box(-.01, .01, y - .012, y + .012, .12, .77, WOOD, N1, bv=0) for y in np.linspace(-.44, .44, 9) if abs(y) > .05]
# ---------------------------------------------------------------- goods. Every maker works round a point `at`
GLZ = [c3('d8d2c2'), c3('7f9a86'), c3('3a2a22'), c3('8a5a34'), c3('2d3f63'), c3('b9a88a'), c3('5d6a4a'), c3('c9c0b0'), c3('6b2f22')]
POT = [[(.0, 0), (.035, 0), (.05, .02), (.075, .07), (.08, .085), (.074, .085), (.045, .03), (0, .02)],                    # bowl
       [(0, 0), (.04, 0), (.06, .04), (.065, .09), (.045, .14), (.018, .17), (.016, .20), (.026, .215), (.018, .215)],      # sake bottle
       [(0, 0), (.07, 0), (.10, .05), (.125, .14), (.12, .22), (.085, .27), (.07, .28), (.082, .30), (.07, .30), (.06, .26)],     # jar
       [(0, 0), (.05, 0), (.055, .01), (.05, .10), (.054, .12), (.048, .12), (.044, .02), (0, .015)],                       # cup
       [(0, 0), (.05, 0), (.06, .012), (.13, .03), (.135, .036), (.125, .035), (.05, .018), (0, .016)],                    # plate
       [(0, 0), (.045, 0), (.05, .02), (.075, .10), (.07, .18), (.03, .25), (.028, .30), (.05, .33), (.04, .33)]]          # vase
def pot(m, at, j=None, s=1.0, col=None, k=18): j = m.rg.integers(len(POT)) if j is None else j; P = np.array(POT[j]) * s; c = GLZ[m.rg.integers(len(GLZ))] if col is None else col; d = GLZ[m.rg.integers(len(GLZ))]; m.lathe(P, GLAZE, [d if (j in (1, 2, 5) and i > len(P) - 5) else c for i in range(len(P))], at, k, ex=m.rg.uniform(0, .35))
def fishy(m, at, yaw=0.0, l=.32, kind=0):
    c1, c2 = ((c3('b9b8b0'), c3('3e4d5c')), (c3('d8937c'), c3('b8402f')), (c3('c9b98f'), c3('6d5b36')))[kind]; x = np.linspace(0, 1, 9); r = np.array([.02, .09, .135, .15, .14, .11, .07, .035, .03]) * l * (1.35 if kind == 1 else .8); R = rot(yaw) @ rot(0, math.pi / 2)
    m.lathe(np.c_[r, (x - .5) * l], GLAZE, [np.array(c1) * .55 + np.array(c2) * .45] * 9, at, 8, R, .18, (.42, 1, 1)); q = l * .13; m.add(np.array([(l * .47, 0, 0), (l * .62, q, 0), (l * .57, 0, .002), (l * .62, -q, 0)]) @ rot(yaw).T + np.asarray(at), [(0, 1, 2, 3)][:0], [(0, 1, 2), (0, 2, 3)], GLAZE, c2, ex=.25, smooth=False)
def roll(m, at, l=.36, r=.045, col=None, R=None, ex=None): c = np.array(CLOTHS[m.rg.integers(1, 9)]) * m.rg.uniform(.8, 1.5) if col is None else col; m.tube([(-l / 2, 0, 0), (0, 0, 0), (l / 2, 0, 0)], r, CLOTH, c, 10, True, m.rg.choice([0, 0, 4, 5, 6]) if ex is None else ex, None, R, at)
def basket(m, at, r=.24, h=.16, col=STRAW_, k=18): m.lathe([(r * .75, 0), (r * .9, h * .5), (r, h), (r * 1.05, h + .015), (r * .97, h + .02), (r * .9, h * .9), (r * .72, .03), (0, .03)], STRAW, col, at, k)
def ball(m, at, r, col, mat=GLAZE, sq=.9, ex=.3, k=8): t = np.linspace(-1, 1, 6) * np.pi / 2; m.lathe(np.c_[np.cos(t) * r, np.sin(t) * r * sq], mat, col, at, k, ex=ex)
def heap(m, at, r, n, s, col, sq=.9, ex=.3):
    for i in range(n): a, q = m.rg.uniform(0, 6.28), r * math.sqrt(m.rg.random()); ball(m, (at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[2] + s * .6 + (1 - q / r) * s * 2.0 * m.rg.uniform(.5, 1)), s * m.rg.uniform(.85, 1.12), np.array(col) * m.rg.uniform(.75, 1.25), sq=sq, ex=ex)
def daikon(m, at, yaw, l=.36, col=c3('e6e2d2'), leaf=True):
    R = rot(yaw); m.tube([(-l * .5, 0, 0), (-l * .3, 0, 0), (l * .25, .004, 0), (l * .42, 0, 0), (l * .6, 0, .004)], [.03, .036, .034, .022, .004], GLAZE, col, 8, True, .3, None, R, at)
    if leaf: [m.sheet(np.array([[(-l * .5, 0, 0), (-l * .5, .006, 0)], [(-l * .75, y * .5, .03), (-l * .75, y * .5 + .03, .035)], [(-l * 1.05, y, .01), (-l * 1.05, y + .012, .012)]]) @ R.T + np.asarray(at), LEAF, c3('5f7a35')) for y in (-.05, -.02, .02, .05)]
def brella(m, at, r=.62, col=c3('9a3b2e'), R=None, handle=.8, band=c3('e6dcc4')):
    """Open paper umbrella; the origin is the tip of the shaft."""
    z = lambda q: -.42 * (q / r) ** 1.25 * r * .8; c_ = np.array(col); P = [0, .11, .11, .3, .56, .56, .70, .70, .96, .96, 1]; C = [c_ * .5, c_ * .5, c_, c_, c_, band, band, c_, c_, c_ * .5, c_ * .5]; P2 = [(q * r, z(q * r)) for q in P]; m.lathe(P2, PAPER, C, at, 40, R, smooth=False); R_ = np.eye(3) if R is None else R; a = np.asarray(at, float)
    for t in np.linspace(0, 2 * np.pi, 20, endpoint=False): u = np.array([math.cos(t), math.sin(t), 0]); m.beam(R_ @ (u * .03 + (0, 0, -.02)) + a, R_ @ (u * r * .98 + (0, 0, z(r * .98) - .008)) + a, .006, .008, BAMBOO, BAM, bv=0)
    m.tube([(0, 0, .05), (0, 0, -.3), (0, 0, -handle)], .012, BAMBOO, BAMD, 7, R=R, at=at); m.lathe([(.05, -.02), (.035, .03), (.0, .05)], CLOTH, np.array(col) * .4, at, 10, R)
def hat(m, at, r=.24, R=None): m.lathe([(r, 0), (r * .96, .012), (r * .5, .085), (r * .12, .13), (0, .135)], STRAW, c3('c9ae74'), at, 20, R)
def lamp(m, at, r=.14, h=.34, col=c3('f1e2c0'), g=.8, crest=True):
    """Ribbed paper lantern; the origin is the top of the hanging loop."""
    q = 1 if m.kq == 1 else 2 if m.kq > .5 else 4; k, n = (20, 14, 0, 8)[q - 1], 44 // q + 1; t = np.linspace(-1, 1, n); w = np.cos(np.arange(n) * q * np.pi / 2) * (q < 4); q = r * (1 - np.abs(t) ** 2.6 * .42) * (1 + .022 * w); z = -(.06 + h / 2) + t * h / 2; e = g * (.42 + .85 * np.exp(-((t + .2) / .55) ** 2)) * (1 + .16 * w); m.lathe(np.c_[q, z], PAPER, np.asarray(col)[None] * (1 + .10 * w[:, None]), at, k, ex=np.repeat(e, k)); a = np.asarray(at, float)
    for zz in (-.06 - h, -.06): m.lathe([(r * .60, -.016), (r * .62, .0), (r * .60, .022), (r * .5, .022), (r * .5, -.016)], WOOD, c3('2a2320'), a + (0, 0, zz), 14)
    m.tube([(0, 0, 0), (0, 0, -.045)], .003, IRON, IRONC, 4); m.beam(a + (-r * .55, 0, -.04), a + (r * .55, 0, -.04), .008, .008, IRON, IRONC)
    if crest:
        for s in (0, math.pi):          # a dark crest painted on two sides
            for (cy, cz, rr) in ((0, .036, .026), (.031, -.018, .026), (-.031, -.018, .026)): u, v = np.meshgrid(np.linspace(0, 1, 3), np.linspace(0, 2 * np.pi, 11)); y, w = cy + rr * u * np.cos(v), cz + rr * u * np.sin(v); x = np.sqrt(np.maximum((r * 1.02) ** 2 - y * y, 0)) - .3 * w * w / h; m.sheet(np.stack([x, y, w - .06 - h / 2], -1) @ rot(s).T + a, CLOTH, c3('5a3426') if col[1] > .4 else c3('e8dcc0'))
def lampw(m): lamp(m, (0, 0, 0), g=.62, crest=False)
def lampk(m): lamp(m, (0, 0, 0), .15, .37, g=.62)
def lampr(m): lamp(m, (0, 0, 0), .19, .42, c3('b05f4c'), .36, False)
def lampl(m): lamp(m, (0, 0, 0), .115, .5, c3('efe0bd'), .55)
def lampb(m): lamp(m, (0, 0, 0), .27, .62, c3('f0dfb8'), .55)
def _table(m, w=1.8, d=.75, h=.62, tilt=.16):
    """Sloping display table, front +x. Returns R and a function from table coordinates (x to the front, y across) to a point on it."""
    for y in (-w / 2 + .1, w / 2 - .1): m.box(-d / 2 + .02, -d / 2 + .08, y - .03, y + .03, 0, h + .02, WOOD, c3('6b533d')); m.box(d / 2 - .1, d / 2 - .04, y - .03, y + .03, 0, h - .08, WOOD, c3('6b533d')); m.box(-d / 2 + .04, d / 2 - .06, y - .015, y + .015, .15, .19, WOOD, c3('6b533d'))
    R = rot(0, tilt); f = lambda x, y, z=0.0: R @ np.array([x, y, z]) + (0, 0, h)
    for i in range(5): x = -d / 2 + (i + .5) * d / 5; m.raw(f(x, 0, -.012), (d / 10 - .003, w / 2, .012), WOOD, c3('8a6e50'), R=R)
    m.raw(f(d / 2, 0, .01), (.012, w / 2, .035), WOOD, c3('7c6248'), R=R); return R, f
def _tray(m, f, R, x, y, a, b, col=c3('a08058'), h=.05):
    m.raw(f(x, y, .008), (a / 2, b / 2, .006), WOOD, col, R=R)
    for q, (u, v) in (((a / 2, 0), (.006, b / 2)), ((-a / 2, 0), (.006, b / 2)), ((0, b / 2), (a / 2, .006)), ((0, -b / 2), (a / 2, .006))): m.raw(f(x + q[0], y + q[1], h / 2), (u, v, h / 2), WOOD, col, R=R)
KINDS = ['pottery', 'fish', 'cloth', 'tea', 'umbrella', 'veg', 'sweets', 'hats', 'lanterns']
def _fill(m, kind, f, R, w, d, rows):
    rg = m.rg
    if kind == 'pottery':
        for i in range(rows):
            y = -w / 2 + .1
            while y < w / 2 - .08:
                j = rg.integers(6); s = rg.uniform(.8, 1.25); x = -d / 2 + (i + .5) * d / rows
                if j in (0, 3, 4) and rg.random() < .75: c = GLZ[rg.integers(len(GLZ))]; [pot(m, f(x + rg.normal(0, .005), y, .025 * q * s), j, s, c) for q in range(rg.integers(2, 6))]
                else: pot(m, f(x, y), j, s)
                y += (.17, .15, .27, .13, .29, .17)[j] * s + .03
    elif kind == 'fish':
        for i in range(3):
            y = -w / 2 + (i + .5) * w / 3; _tray(m, f, R, 0, y, d * .86, w / 3 - .05); k = rg.integers(3); n = 5 if k == 1 else 8
            m.raw(f(0, y, .02), (d * .41, w / 6 - .035, .004), LEAF, c3('4f6f38'), R=R); [fishy(m, f(-d * .36 + d * .72 * (q + .5) / n, y + rg.normal(0, .008), .045), math.pi / 2 + rg.normal(0, .08), rg.uniform(.34, .42) if k != 1 else .4, k) for q in range(n)]
    elif kind == 'cloth':
        for i in range(rows):
            for y in np.arange(-w / 2 + .06, w / 2 - .04, .098): x = -d / 2 + (i + .5) * d / rows; roll(m, f(x, y, .045), d / rows * .92, .045); rg.random() < .45 and roll(m, f(x, y + .049, .125), d / rows * .9, .043)
    elif kind == 'tea':
        for i in range(4):
            y = -w / 2 + (i + .5) * w / 4
            if i % 2: basket(m, f(.05, y), .2, .09); ball(m, f(.05, y, .06), .17, c3('4d5f2c'), STRAW, .45, k=14)
            else: pot(m, f(-.12, y - .08), 2, 1.25, GLZ[2 + rg.integers(2)]); pot(m, f(-.1, y + .16), 2, .95); [m.lathe([(0, 0), (.045, 0), (.045, .11), (.047, .112), (.047, .14), (0, .142)], GLAZE, GLZ[rg.integers(len(GLZ))], f(.18, y - .14 + .1 * q), 12, ex=.3) for q in range(4)]
    elif kind == 'umbrella':
        for i in range(7): c = [c3('9a3b2e'), c3('30466e'), c3('d6c49a'), c3('6d3d5f'), c3('4e6b4a')][rg.integers(5)]; m.tube([f(-d * .45, -w / 2 + .12 + i * w / 7.5, .05), f(d * .2, -w / 2 + .12 + i * w / 7.5, .05), f(d * .5, -w / 2 + .12 + i * w / 7.5, .05)], [.018, .045, .02], PAPER, c, 12)
    elif kind == 'veg':
        for i in range(5):
            y = -w / 2 + (i + .5) * w / 5; j = (i + rg.integers(2)) % 6; basket(m, f(.0, y), .19, .10) if j not in (0, 4) else None
            if j == 0: [daikon(m, f(-.05, y - .14 + .07 * (q % 5), .035 + .06 * (q // 5)), rg.normal(math.pi, .06)) for q in range(9)]
            elif j == 1: heap(m, f(0, y, .05), .14, 16, .042, c3('d4742c'))
            elif j == 2: heap(m, f(0, y, .04), .12, 6, .085, c3('8fa860'), .85, .5)
            elif j == 3: heap(m, f(0, y, .04), .12, 5, .085, c3('5b6b3a'), .62, .4)
            elif j == 4: [daikon(m, f(-.05, y - .14 + .05 * (q % 7), .02 + .04 * (q // 7)), rg.normal(math.pi, .1), .26, c3('cf6a2a')) for q in range(12)]
            else: heap(m, f(0, y, .05), .13, 12, .045, c3('3f2a4a'), 1.3, .1)
    elif kind == 'sweets':
        C = [c3('e9b9bd'), c3('eee6d6'), c3('a9b984'), c3('c08a55'), c3('7a4a3a')]
        for i in range(3):
            for j in range(4):
                x, y = -d / 2 + (i + .5) * d / 3, -w / 2 + (j + .5) * w / 4; _tray(m, f, R, x, y, d / 3 - .03, w / 4 - .04, c3('6e3a2a') if (i + j) % 2 else c3('b08e62'), .035); c = C[rg.integers(5)]; g = rg.random() < .35
                for a in range(3):
                    for b in range(6):
                        p = (x - .07 + .07 * a, y - .165 + .066 * b)
                        if g and a == 0: [ball(m, f(p[0] - .02 + .048 * q, p[1], .035), .024, C[q], k=8) for q in range(3)]; m.beam(f(p[0] - .06, p[1], .035), f(p[0] + .17, p[1], .035), .004, .004, BAMBOO, BAM, bv=0)
                        elif not g: ball(m, f(*p, .028), .029, np.array(c) * rg.uniform(.9, 1.1), sq=.7, ex=.45)
    elif kind == 'hats':
        for i in range(rows):
            for y in np.arange(-w / 2 + .25, w / 2 - .1, .42): [hat(m, f(-d / 2 + (i + .5) * d / rows, y, .03 * q), .2, R) for q in range(rg.integers(1, 5))]
    elif kind == 'lanterns':
        for i, y in enumerate(np.arange(-w / 2 + .2, w / 2, .36)): lamp(m, f(0, y, .4 + .06 * (i % 2)), .13, .26, (c3('f1e2c0'), c3('b04a35'), c3('dfc9a0'))[i % 3], .5)
def counter(m, kind, v):
    """What stands in front of a shop: 1.8 m wide, .75 m deep."""
    if kind == 'sweets': m.box(-.35, .35, -.9, .9, 0, .55, WOOD, c3('6b4a36')); [m.box(.35, .365, -.9 + .3 * i, -.62 + .3 * i, .06, .5, WOOD, c3('7e5a41')) for i in range(6)]; R = rot(0, .1); _fill(m, kind, lambda x, y, z=0.0: R @ np.array([x, y, z]) + (0, 0, .6), R, 1.75, .7, 3); m.raw((0, 0, .575), (.37, .92, .015), WOOD, c3('8a6a4c'), R=R); [m.lathe([(.17, .12 * q), (.17, .12 * q + .11), (.165, .12 * q + .115), (.0, .12 * q + .118)], WOOD, c3('b1906a'), (-.2, .72, .6), 22) for q in range(3)]; return
    if kind == 'umbrella':
        C = [c3('9a3b2e'), c3('30466e'), c3('d9c9a2'), c3('6d3d5f'), c3('5a7a58')]; o = int(v)
        for i, (y, z, t) in enumerate(((-.62, 1.05, .9), (.05, .62, 1.15), (.72, 1.2, .8))): brella(m, (.1 + .1 * (i == 1), y, z), .6, C[(i + o) % 5], rot(m.rg.normal(0, .4), t), .72)
        m.lathe([(.17, 0), (.2, .4), (.205, .42), (.19, .42), (.16, .03), (0, .03)], WOOD, c3('7c5f43'), (-.15, -.1, 0), 18); [m.tube([(-.15, -.1, .05), (-.15 + .1 * math.cos(q), -.1 + .1 * math.sin(q), .75), (-.15 + .13 * math.cos(q), -.1 + .13 * math.sin(q), .95)], [.01, .035, .012], PAPER, C[int(q * 2) % 5], 10) for q in np.arange(0, 6, .8)]; return
    R, f = _table(m, tilt=.22 if kind in ('fish', 'veg') else .12); _fill(m, kind, f, R, 1.72, .7, 3 if kind == 'pottery' else 2)
    if kind == 'pottery': [pot(m, (.0 + .1 * i, -.75 + .5 * i, 0), 2, m.rg.uniform(1.1, 1.6)) for i in range(4)]
    if kind == 'fish': m.lathe([(.24, 0), (.27, .24), (.28, .25), (.255, .25), (.24, .2), (0, .2)], WOOD, c3('8a6c4e'), (.52, .55, 0), 22)
    if kind == 'veg': basket(m, (.55, -.5, 0), .27, .22); heap(m, (.55, -.5, .14), .2, 14, .06, c3('d0762e')); basket(m, (.58, .15, 0), .24, .2); heap(m, (.58, .15, .12), .17, 8, .09, c3('90a65e'), .85, .5)
def shelf(m, kind, v):
    """Shelves against the back wall of a shop, 1.8 m wide, 1.7 m high, front +x."""
    for y in (-.9, 0, .9): m.box(-.18, .16, y - .018, y + .018, 0, 1.75, WOOD, c3('5b4635'))
    for z in (.32, .72, 1.12, 1.5):
        m.box(-.18, .17, -.9, .9, z - .022, z, WOOD, c3('6b533d'))
        if kind in ('fish', 'umbrella', 'veg', 'sweets'): [(basket(m, (0, y, z), .13, .14) if m.rg.random() < .4 else pot(m, (0, y, z), None, 1.0)) for y in np.arange(-.75, .85, .3)]
        elif kind == 'lanterns': [lamp(m, (.02, y, z + .37), .1, .24, c3('ecdcb8'), .45, False) for y in (-.7, -.42, -.18, .18, .42, .7)] if z < 1.4 else None
        else: _fill(m, kind, lambda x, y, zz=0.0, z=z: np.array([x, y, z + zz]), np.eye(3), 1.72, .3, 1)
def fishrack(m, v):
    """Poles with split fish drying in the sun."""
    for y in (-1.5, 1.5): [m.beam((s * .55, y, 0), (-s * .05, y, 1.9), .05, .05, WOOD, c3('7d6c58')) for s in (-1, 1)]
    for x, z in ((0, 1.78), (.24, 1.2), (-.24, 1.2)): m.tube([(x, -1.75, z), (x, 0, z - .03), (x, 1.75, z)], .022, BAMBOO, BAMD, 7); [m.lathe(np.c_[np.array([.012, .05, .062, .05, .02, .035]), -np.array([.0, .06, .14, .22, .3, .36])], GLAZE, np.array((c3('b49a70'), c3('a88d6a'), c3('97907c'))[m.rg.integers(3)]) * m.rg.uniform(.8, 1.2), (x, y, z - .02), 7, rot(m.rg.normal(0, .35)), .4, (.25, 1, 1)) for y in np.arange(-1.6, 1.62, .125)]
def wood_(m, v):
    """Stacked firewood, 1.6 m wide, 1.1 m high, cut ends to +x."""
    z, i = .06, 0
    while z < 1.1:
        for y in np.arange(-.8 + (.06 if i % 2 else 0), .78, .118): r = m.rg.uniform(.045, .064); m.tube([(-.2, y, z), (.2 + m.rg.uniform(-.03, .03), y, z)], r, WOOD, c3('8a7055') if m.rg.random() < .7 else c3('b39670'), 6)
        z += .098; i += 1
    [m.box(-.12, .12, s * .86 - .03, s * .86 + .03, 0, 1.3, WOOD, c3('6f5a45')) for s in (-1, 1)]
def bale(m):
    """Rice bale lying along y."""
    m.lathe([(.0, -.36), (.15, -.355), (.21, -.33), (.225, -.2), (.232, 0), (.225, .2), (.21, .33), (.15, .355), (0, .36)], STRAW, STRAW_, (0, 0, .22), 18, rot(0, 0, math.pi / 2)); [m.lathe([(.228, y - .012), (.243, y), (.228, y + .012)], STRAW, c3('8c7442'), (0, 0, .22), 18, rot(0, 0, math.pi / 2)) for y in (-.24, -.12, 0, .12, .24)]
def bales(m): [_at(m, bale, (0, y, 0), 0) for y in (-.8, 0, .8)]; [_at(m, bale, (0, y, .4), 0) for y in (-.4, .4)]; _at(m, bale, (0, 0, .8), 0)
def _at(m, f, at, yaw, *a):
    """Run a maker at another place in the same model."""
    old = m.fr; R0_, o0 = m.FR[old]; m.FR.append((R0_ @ rot(yaw), R0_ @ np.asarray(at, float) + o0)); m.fr = len(m.FR) - 1; f(m, *a); m.fr = old
def sbarrel(m, v='0'):
    """Straw-wrapped sake barrel."""
    m.lathe([(0, 0), (.25, 0), (.29, .06), (.31, .28), (.29, .5), (.26, .56), (.22, .57), (0, .565)], STRAW, c3('d3bd88'), k=22); [m.lathe([(r, z - .013), (r + .018, z), (r, z + .013)], STRAW, ROPE, k=22) for r, z in ((.292, .1), (.31, .2), (.311, .36), (.296, .47))]; u, w = np.meshgrid(np.linspace(-.17, .17, 7), np.linspace(-.13, .13, 5)); t = u / .315; m.sheet(np.stack([.322 * np.cos(t), .322 * np.sin(t), .28 + w], -1), CLOTH, (c3('e6dcc6'), c3('a33a2c'), c3('2c4168'))[int(v)], np.stack([u, w, u * 0], -1).reshape(-1, 3), 1 + int(v))
def komo(m): [_at(m, sbarrel, (0, y, 0), 0, str(i % 3)) for i, y in enumerate((-.64, 0, .64))]; [_at(m, sbarrel, (0, y, .57), 0, str((i + 1) % 3)) for i, y in enumerate((-.32, .32))]
def tub(m, r=.3, h=.55, col=c3('7a6148'), water=True):
    m.lathe([(r * .86, 0), (r, h), (r, h), (r - .025, h), (r - .025, h), (r * .84, h * .8), (0, h * .8)], WOOD, col, k=20, smooth=False); [m.lathe([(r * (.86 + .14 * z / h) + .002, z - .018), (r * (.86 + .14 * z / h) + .01, z), (r * (.86 + .14 * z / h) + .002, z + .018)], BAMBOO, BAMG, k=20) for z in (h * .22, h * .75)]
    if water: m.lathe([(r * .9, h * .86), (0, h * .86)], IRON, c3('1a2326'), k=20)
def pail(m): tub(m, .13, .19, c3('a08258'), False); m.beam((-.125, 0, .17), (-.125, 0, .30), .03, .015, WOOD, c3('a08258')); m.beam((.125, 0, .17), (.125, 0, .30), .03, .015, WOOD, c3('a08258')); m.beam((-.14, 0, .29), (.14, 0, .29), .025, .02, WOOD, c3('8d7049'))
def firetub(m):
    """Rain barrel with a pyramid of fire buckets on a board: stood in front of every town house."""
    m.box(-.4, .4, -.42, .42, 0, .1, STONE, STN); _at(m, tub, (0, 0, .1), 0, .36, .66, c3('6d5743')); m.box(-.42, .42, -.44, .44, .77, .80, WOOD, c3('7b644c')); [_at(m, pail, (0, y, .80), .4) for y in (-.27, 0, .27)]; [_at(m, pail, (0, y, .985), .1) for y in (-.135, .135)]; _at(m, pail, (0, 0, 1.17), .7)
def bench(m, v):
    """Low bench with a red felt cloth, 1.5 m along y."""
    for y in (-.6, .6): m.box(-.2, -.14, y - .03, y + .03, 0, .38, WOOD, c3('5d4735')); m.box(.14, .2, y - .03, y + .03, 0, .38, WOOD, c3('5d4735')); m.box(-.2, .2, y - .02, y + .02, .26, .31, WOOD, c3('5d4735'))
    for i in range(4): m.box(-.25 + .125 * i, -.13 + .125 * i, -.78, .78, .38, .41, WOOD, c3('8a6c50'))
    if v == '1':
        y = np.linspace(-.7, .7, 19); X = np.array([-.262, -.262, -.262, -.255, -.1, .1, .255, .262, .262, .262]); Z = np.array([.17, .28, .38, .418, .419, .419, .418, .38, .28, .17]); G = np.empty((10, 19, 3)); hang = np.array([1, .6, .1, 0, 0, 0, 0, .1, .6, 1]); G[..., 1] = y; G[..., 0] = X[:, None] + np.sign(X)[:, None] * hang[:, None] * .014 * np.sin(y * 17 + X[:, None] * 3); G[..., 2] = Z[:, None]; m.sheet(G, CLOTH, c3('93332a'), np.zeros((190, 3)) + 9)
def bench_(m, v): bench(m, v); _at(m, _tea, (.02, .35, .42), .3)
def _tea(m): m.box(-.11, .11, -.16, .16, 0, .012, WOOD, c3('3a221c')); pot(m, (0, -.06, .012), 3, .7, GLZ[1]); pot(m, (.02, .07, .012), 3, .7, GLZ[0])
def inuya(m):
    """Curved bamboo guard that keeps splashes off the wall, 1 m along y; the wall is at x = 0."""
    t = np.linspace(0, 1, 7); X, Z = .42 * (1 - t) ** 1.7 + .02, .86 * np.sin(t * math.pi / 2) ** .9
    for i in range(14): y = -.5 + (i + .5) / 14; m.tube(np.c_[X, np.full(7, y), Z + .01], .017, BAMBOO, np.array(BAM) * m.rg.uniform(.75, 1.1), 6)
    for j in (1, 3, 5): m.tube([(X[j] + .018, -.5, Z[j] + .01), (X[j] + .018, .5, Z[j] + .01)], .014, BAMBOO, BAMD, 6)
def komay(m):
    """Low wooden fence in front of a house, 1 m along y."""
    [m.box(-.035, .035, y - .035, y + .035, 0, .74, WOOD, N1) for y in (-.47,)]; [m.box(-.02, .02, y - .02, y + .02, 0, .66, WOOD, N1) for y in np.linspace(-.35, .45, 8)]; m.box(-.03, .03, -.5, .5, .5, .55, WOOD, N1); m.box(-.03, .03, -.5, .5, .14, .19, WOOD, N1)
def battari(m): m.box(0, .42, -.75, .75, .40, .44, WOOD, N1); [m.box(.33, .38, y - .03, y + .03, 0, .4, WOOD, N1) for y in (-.6, .6)]
# ---- plants
def _pot(m, r=.16, h=.2, c=None): m.lathe([(0, 0), (r * .7, 0), (r * .78, .02), (r, h), (r * 1.08, h), (r * 1.08, h + .02), (r * .95, h + .02), (r * .93, h - .03), (0, h - .03)], GLAZE, GLZ[m.rg.integers(1, len(GLZ))] if c is None else c, k=16, ex=.4); return h - .03
def _leaves(m, C, n, s, col, up=.3, flower=None):
    """n small leaves on the points C."""
    rg = m.rg; k = len(C) * n; o = np.repeat(np.asarray(C, float), n, 0) + rg.normal(0, s * .9, (k, 3)); d = rg.normal(0, 1, (k, 3)); d[:, 2] = np.abs(d[:, 2]) * .6 + up; d /= np.linalg.norm(d, axis=1)[:, None]; a = np.cross(d, rg.normal(0, 1, (k, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; l = s * rg.uniform(.7, 1.3, (k, 1)); V = np.stack([o, o + d * l * .5 + a * l * .28, o + d * l, o + d * l * .5 - a * l * .28], 1).reshape(-1, 3); q = np.arange(k * 4).reshape(-1, 4); m.add(V, q, None, LEAF, col, None, np.repeat(rg.random(k), 4), smooth=False)
    if flower is not None: f = rg.random(len(C)) < .75; _leaves(m, np.asarray(C)[f] + (0, 0, s * .6), 5, s * .8, flower, .6)
def plant(m, v):
    rg = m.rg; v = int(v)
    if v == 0: z = _pot(m, .2, .13); P = np.array([(0, 0, z), (.03, .02, z + .1), (-.03, .05, z + .19), (.05, .02, z + .29), (.10, -.02, z + .36)]); m.tube(P, [.028, .024, .02, .014, .008], WOOD, c3('6a5240'), 7); [_leaves(m, p + rg.normal(0, 1, (14, 3)) * (.07, .07, .015), 14, .035, c3('3f5a32'), .8) for p in ((.14, .02, z + .28), (-.13, .05, z + .21), (.09, -.03, z + .41))]
    elif v == 1: z = _pot(m); _leaves(m, rg.normal(0, 1, (60, 3)) * (.09, .09, .06) + (0, 0, z + .17), 12, .045, c3('4c6b33'), .3, c3('c95a78'))
    elif v == 2:
        z = _pot(m, .18, .24)
        for i in range(26): a, l = rg.uniform(0, 6.28), rg.uniform(.35, .6); t = np.linspace(0, 1, 5); q = np.c_[.05 * math.cos(a) + t * t * l * .45 * math.cos(a), .05 * math.sin(a) + t * t * l * .45 * math.sin(a), z + l * (t - .35 * t * t)]; w = .014 * (1 - t) ** .6; s = np.array([-math.sin(a), math.cos(a), 0]); m.sheet(np.stack([q - s * w[:, None], q + s * w[:, None]], 1), LEAF, c3('57763c'))
        _leaves(m, rg.normal(0, 1, (5, 3)) * (.1, .1, .03) + (0, 0, z + .42), 7, .07, c3('54408a'), .5)
    elif v == 3:
        z = _pot(m, .17, .22); [m.tube([(x, y, z), (x * .9, y * .9, z + 1.0)], .008, BAMBOO, BAM, 5) for x, y in ((.1, 0), (-.05, .09), (-.05, -.09))]; [m.lathe([(.1, zz), (.106, zz + .006), (.1, zz + .012)], BAMBOO, BAM, k=14) for zz in (z + .35, z + .75)]; t = np.linspace(0, 1, 70); C = np.c_[.12 * np.cos(t * 19), .12 * np.sin(t * 19), z + .05 + t * .95]; _leaves(m, C, 5, .06, c3('557a3a'), .1); [m.lathe([(.004, 0), (.012, .02), (.035, .04), (.037, .042), (.0, .025)], CLOTH, (c3('4d62a8'), c3('b8557e'))[i % 2], C[j] * (1.25, 1.25, 1), 10, rot(rg.uniform(0, 6), 1.2)) for i, j in enumerate(range(6, 70, 8))]
    elif v == 4: z = _pot(m, .26, .3, c3('4a3a30')); [m.tube([(0, 0, z), (.02 * i - .04, .03 * i - .05, z + .5), (.05 * i - .1, .08 * i - .12, z + 1.1 + .1 * i)], [.014, .011, .006], BAMBOO, c3('6f8045'), 6) for i in range(5)]; C = np.concatenate([np.c_[rg.normal(.05 * i - .08, .1, 26), rg.normal(.07 * i - .11, .1, 26), rg.uniform(z + .45, z + 1.3 + .1 * i, 26)] for i in range(5)]); _leaves(m, C, 6, .075, c3('72914a'), -.1)
    else: z = _pot(m, .24, .26, c3('6b4c38')); _leaves(m, rg.normal(0, 1, (110, 3)) * (.14, .14, .13) + (0, 0, z + .3), 14, .035, c3('3e5a30'), .2)
def pots(m, v):
    """A row of potted plants along y, 1.2 m."""
    for i, y in enumerate((-.45, -.02, .42)): _at(m, plant, (m.rg.uniform(-.05, .05), y, 0), m.rg.uniform(0, 6), (int(v) * 2 + i * (1 + int(v) % 2)) % 6)
def broom(m): m.tube([(0, 0, .3), (.25, 0, 1.45)], .012, BAMBOO, BAM, 6); [m.tube([(0, 0, .32), (.02 * math.cos(a) - .04, .06 * math.sin(a), .16), (.05 * math.cos(a) - .08, .13 * math.sin(a), 0)], .004, STRAW, c3('7d6640'), 4, False) for a in np.linspace(0, 6.28, 26)]
def crate(m, v):
    """Wooden box, cloth bundle or basket pile for corners."""
    v = int(v)
    if v == 0:
        for z in (0, .4): x = m.rg.uniform(-.04, .04); [m.box(x - .25, x + .25, s * .3 - .012, s * .3 + .012, z + .02, z + .38, WOOD, c3('9a7c58')) for s in (-1, 1)]; [m.box(x + s * .25 - .012, x + s * .25 + .012, -.3, .3, z + .02 + .12 * i, z + .13 + .12 * i, WOOD, c3('9a7c58')) for s in (-1, 1) for i in range(3)]; m.box(x - .24, x + .24, -.29, .29, z + .02, z + .04, WOOD, c3('8b6e4e'))
    elif v == 1: basket(m, (0, 0, 0), .3, .34); basket(m, (.05, .1, .2), .27, .3, c3('a98c56')); basket(m, (.1, -.55, 0), .24, .2)
    elif v == 2: [_sack(m, (x, y, z), a) for x, y, z, a in ((0, -.3, 0, .2), (0, .32, 0, 1.8), (0, .02, .3, .9))]
    else: [ (basket(m, (0, 0, z), .22, .2, c3('9c8250'))) for z in (0, .12, .24)]; m.tube([(-.1, .5, 0), (-.18, .55, 1.9)], .03, BAMBOO, BAMG, 8); m.tube([(-.02, .42, 0), (-.14, .4, 2.2)], .026, BAMBOO, BAM, 8)
def _sack(m, at, a): m.lathe([(0, 0), (.2, .02), (.26, .12), (.25, .24), (.16, .33), (.06, .36), (.08, .41), (.05, .43)], STRAW, c3('b9a47a'), at, 14, rot(a), squash=(1, .78, 1))
def cart(m, v):
    """Two-wheeled handcart; the shafts point to +x and rest on the ground."""
    c = c3('715741'); R = rot(0, .11); q = lambda x, y, z: R @ np.array([x, y, z]) + (0, 0, .62)
    for y in (-.36, .36): m.beam(q(-1.1, y, 0), q(2.1, y, -.02), .06, .075, WOOD, c)
    for x in np.arange(-1.0, .95, .16): m.raw(q(x, 0, .05), (.072, .45, .012), WOOD, c3('8a7055'), R=R)
    m.beam(q(2.05, -.45, 0), q(2.05, .45, 0), .05, .05, WOOD, c)
    for s in (-1, 1):
        y = s * .56; t = np.linspace(0, 2 * np.pi, 29); RR = rot(0, 0, math.pi / 2); m.lathe([(.50, -.03), (.56, -.03), (.56, -.03), (.575, -.026), (.575, .026), (.56, .03), (.56, .03), (.50, .03), (.50, -.03)], WOOD, c3('5d4838'), (0, y, .575), 32, RR, smooth=False); m.lathe([(.0, -.1), (.05, -.1), (.08, -.05), (.08, .05), (.05, .1), (0, .1)], WOOD, c3('4d3b2f'), (0, y, .575), 14, RR)
        for a in np.linspace(0, 2 * np.pi, 12, endpoint=False): m.beam((.06 * math.cos(a), y, .575 + .06 * math.sin(a)), (.51 * math.cos(a), y, .575 + .51 * math.sin(a)), .03, .035, WOOD, c3('6b533f'))
    m.beam((0, -.6, .575), (0, .6, .575), .05, .05, WOOD, c)
    if v == '1': [_at(m, bale, q(x, 0, .06), .0) for x in (-.8, -.33, .14)]; _at(m, bale, q(-.55, 0, .42), 0)
    elif v == '2': [_at(m, sbarrel, q(x, y, .06), 1.0, str(i % 3)) for i, (x, y) in enumerate(((-.75, 0), (-.1, 0)))]
    elif v == '3': [_at(m, crate, q(x, 0, .06), 0, '1') for x in (-.7,)]; _at(m, crate, q(.2, .1, .06), 1.5, '0')
def andon(m, v):
    """Street lantern on a wooden post with a little roof."""
    c = c3('4a3a30'); m.box(-.16, .16, -.16, .16, 0, .14, STONE, STN); m.box(-.05, .05, -.05, .05, .1, 1.55, WOOD, c); m.box(-.17, .17, -.17, .17, 1.5, 1.55, WOOD, c)
    [m.box(a * .14 - .015, a * .14 + .015, b * .14 - .015, b * .14 + .015, 1.55, 2.02, WOOD, c) for a in (-1, 1) for b in (-1, 1)]
    for a in range(4): R = rot(a * math.pi / 2); m.sheet(np.array([[(.135, y, z) for y in (-.13, 0, .13)] for z in (1.56, 1.8, 2.0)]) @ R.T, PAPER, CREAM, ex=.95); [m.beam(R @ np.array([.142, y, 1.55]), R @ np.array([.142, y, 2.01]), .008, .008, WOOD, c, bv=0) for y in (-.045, .045)]; m.beam(R @ np.array([.142, -.13, 1.78]), R @ np.array([.142, .13, 1.78]), .008, .008, WOOD, c, bv=0)
    m.lathe([(.36, 2.02), (.36, 2.05), (.16, 2.17), (.05, 2.22), (.045, 2.26), (0, 2.28)], SHINGLE if v == '0' else TILE, c3('6d5f52') if v == '0' else c3('5a6068'), k=4, R=rot(math.pi / 4), smooth=False)
def toro(m):
    """Stone lantern."""
    c = STN; m.lathe([(.30, 0), (.30, .1), (.24, .16), (.13, .2), (.12, .5), (.14, .54), (.12, .58), (.12, .86), (.2, .92), (.27, .98), (.27, 1.04)], STONE, c, k=6, smooth=False); [m.box(a * .13 - .035, a * .13 + .035, b * .13 - .035, b * .13 + .035, 1.04, 1.32, STONE, c) for a in (-1, 1) for b in (-1, 1)]; m.box(-.09, .09, -.09, .09, 1.05, 1.3, PAPER, CREAM, ex=.8, bv=0); m.lathe([(.18, 1.30), (.40, 1.33), (.42, 1.38), (.26, 1.46), (.10, 1.56), (.06, 1.58), (.09, 1.64), (.07, 1.70), (.0, 1.76)], STONE, c, k=6, smooth=False)
def railw(m, v):
    """1.6 m of wooden railing on a low kerb, along y."""
    m.box(-.13, .13, -.8, -.02, -.12, .14, STONE, STN, bv=.02); m.box(-.12, .13, -.01, .8, -.12, .135, STONE, c3('867f74'), bv=.02); m.box(-.055, .055, -.055, .055, .1, 1.0, WOOD, N1, bv=.008); m.lathe([(.062, 0), (.065, .03), (.05, .06), (.03, .085), (0, .1)], IRON, IRONC, (0, 0, 1.0), 10)
    m.box(-.03, .03, -.8, .8, .82, .89, WOOD, N1, bv=.008); m.box(-.02, .02, -.8, .8, .5, .56, WOOD, N1); m.box(-.028, .028, -.8, .8, .2, .27, WOOD, N1)
    if v == '1': [m.box(-.012, .012, y - .014, y + .014, .27, .5, WOOD, N1) for y in np.linspace(-.7, .7, 9)]
def rails(m, v='0'):
    """1.6 m of low stone railing."""
    m.box(-.15, .15, -.8, .8, -.12, .12, STONE, STN, bv=.02); m.box(-.09, .09, -.09, .09, .1, .78, STONE, STN, bv=.02); m.box(-.12, .12, -.12, .12, .76, .84, STONE, STN, bv=.02); m.box(-.055, .055, -.8, .8, .48, .62, STONE, c3('9a9387'), bv=.015); m.box(-.05, .05, -.8, .8, .2, .3, STONE, STN, bv=.015)
def railb(m):
    """Bamboo fence for village and quiet terraces, 1.6 m."""
    [m.tube([(0, y, -.1), (m.rg.normal(0, .02), y, .75 + m.rg.uniform(0, .1))], .028, BAMBOO, BAMG, 7) for y in (-.78, 0)]; [m.tube([(s * .03, -.82, z), (s * .03, .82, z + m.rg.normal(0, .015))], .018, BAMBOO, BAM, 6) for z, s in ((.62, 1), (.34, -1))]; [m.beam((-.03, y - .3, .05), (.03, y + .3, .72), .012, .02, BAMBOO, BAM, bv=0) for y in (-.4, .4)]; [m.beam((.03, y + .3, .05), (-.03, y - .3, .72), .012, .02, BAMBOO, BAM, bv=0) for y in (-.4, .4)]
def pole(m): m.tube([(0, 0, -.1), (.01, 0, 1.5), (-.02, .01, 3.2), (.01, 0, 4.8)], [.045, .042, .036, .028], BAMBOO, BAMG, 9)
def rackp(m): [m.beam((0, y, 0), (0, y, 2.05), .06, .06, WOOD, c3('7a6552')) for y in (-1.5, 1.5)]; [m.beam((0, y, 1.95), (.0, y + s * .16, 2.12), .035, .035, WOOD, c3('7a6552')) for y in (-1.5, 1.5) for s in (-1, 1)]; m.tube([(0, -1.8, 2.09), (0, 0, 2.05), (0, 1.8, 2.09)], .02, BAMBOO, BAM, 7)
def straw(m):
    """Round straw stack on a pole."""
    t = np.linspace(0, 2 * np.pi, 41); Z = np.array([0, .3, .9, 1.35, 1.5, 1.9, 2.3, 2.55]); Rr = np.array([.62, .7, .72, .78, .8, .52, .22, .07]); G = np.stack([(Rr[:, None] * (1 + .05 * np.sin(t * 9 + Z[:, None] * 4))) * np.cos(t), (Rr[:, None] * (1 + .05 * np.sin(t * 9 + Z[:, None] * 4))) * np.sin(t), np.repeat(Z[:, None], 41, 1)], -1); G[:, -1] = G[:, 0]; m.sheet(G, THATCH, c3('a8956c'), np.stack([np.repeat(Z[:, None], 41, 1), np.repeat((t * .7)[None], 8, 0), G[..., 0] * 0], -1).reshape(-1, 3), 1, 0.0); m.tube([(0, 0, 2.2), (0, 0, 3.1)], .035, WOOD, c3('77624a'), 6)
    a = m.rg.uniform(0, 6.28, 240); r = m.rg.uniform(.68, .82, 240); z = m.rg.uniform(.05, 1.5, 240); [m.tube([(q * math.cos(b), q * math.sin(b), h), ((q + .1) * math.cos(b), (q + .1) * math.sin(b), h - .2)], .005, STRAW, STRAW_, 3, False) for q, b, h in zip(r, a, z)]
def tools(m): [m.tube([(0, y, 0), (-.35, y + .05, 1.6)], .016, WOOD, c3('8d7354'), 6) for y in (-.4, -.12, .2)]; m.box(-.02, .16, -.47, -.33, 0, .02, IRON, IRONC); [m.box(0, .02, -.2 + .05 * i, -.185 + .05 * i, 0, .26, IRON, IRONC) for i in range(4)]; m.lathe([(.18, 0), (.2, .02), (.2, .04)], IRON, IRONC, (0, .2, 0), 10, rot(0, 1.2)); hat(m, (-.3, .5, 1.1), .22, rot(0, 1.35))
def net_(m):
    """Fishing net hung over two poles, sagging, with cork floats."""
    [m.tube([(0, y, 0), (0, y * 1.02, 2.0)], .035, WOOD, c3('7c6a55'), 7) for y in (-1.6, 1.6)]; m.tube([(0, -1.8, 1.9), (0, 0, 1.86), (0, 1.8, 1.9)], .025, BAMBOO, BAMD, 7); u, v = np.linspace(-1.55, 1.55, 34), np.linspace(0, 1, 15); f = lambda a, b: np.array([.12 + .35 * b * b + .05 * math.sin(a * 4), a * (1 - .1 * b), 1.88 - 1.55 * b * (1 - .12 * math.cos(a * 2))])
    for i in range(-14, 34):
        for sgn in (1, -1): P = [f(u[j], v[k]) for k in range(15) for j in [(i + k) if sgn > 0 else (33 - i - k)] if 0 <= j < 34]; len(P) > 2 and m.tube(P, .004, CLOTH, c3('6f6a52'), 3, False)
    [ball(m, f(a, 1.0), .04, c3('a5703f'), k=7) for a in np.linspace(-1.5, 1.5, 12)]
def crab(m): r, h = .3, .26; [m.lathe([(r, z - .008), (r + .008, z), (r, z + .008)], WOOD, c3('6e5a42'), k=16) for z in (.01, h / 2, h)]; [m.tube([(r * math.cos(a), r * math.sin(a), 0), (r * math.cos(a + .3), r * math.sin(a + .3), h), (.08 * math.cos(a + .3), .08 * math.sin(a + .3), h + .03)], .006, STRAW, c3('7c6d50'), 4, False) for a in np.linspace(0, 6.28, 16)]; [m.tube([(r * math.cos(a), r * math.sin(a), 0), (r * math.cos(a - .3), r * math.sin(a - .3), h)], .005, STRAW, c3('7c6d50'), 4, False) for a in np.linspace(0, 6.28, 16)]
def coil(m): t = np.linspace(0, 6.28 * 6, 100); m.tube(np.c_[(.2 + .025 * np.sin(t * .37)) * np.cos(t), (.2 + .025 * np.cos(t * .41)) * np.sin(t), .02 + .017 * t / 6.28], .016, STRAW, ROPE, 6)
def bollard(m): m.tube([(0, 0, -.2), (0, 0, .5)], .09, WOOD, c3('6a5a4a'), 10); t = np.linspace(0, 6.28 * 3, 40); m.tube(np.c_[.102 * np.cos(t), .102 * np.sin(t), .2 + .02 * t / 6.28 * 1.6], .015, STRAW, ROPE, 6)
def dpost(m): m.lathe([(.12, -7.5), (.12, -.6), (.125, -.2), (.115, .1), (.12, .46), (.09, .5), (0, .5)], WOOD, [c3('3d4430'), c3('3d4430'), c3('5a5243'), c3('6f604f'), c3('7f7160'), c3('8a7b68'), c3('8a7b68')], k=12)
def stall(m, kind, col):
    """Market stall with a cloth roof, 2.6 m along y, open to +x."""
    c = c3('75604a'); [m.beam((x, y, 0), (x, y, z), .06, .06, WOOD, c) for x, z in ((.75, 2.15), (-.75, 2.45)) for y in (-1.25, 1.25)]; [m.beam((x, -1.4, z), (x, 1.4, z), .05, .05, WOOD, c) for x, z in ((.75, 2.15), (-.75, 2.45))]; [m.beam((-1.0, y, 2.5), (1.05, y, 2.09), .04, .04, WOOD, c) for y in (-1.25, 0, 1.25)]
    x, y = np.linspace(-1.05, 1.15, 12), np.linspace(-1.45, 1.45, 25); X, Y = np.meshgrid(x, y); Z = 2.545 - (X + 1.0) * .2 - .05 * (1 - np.cos(Y / 1.25 * 2 * np.pi)) * .5 + .008 * np.sin(Y * 23 + X * 4); C = np.array(CLOTHS[int(col)]); m.sheet(np.stack([X, Y, Z], -1), CLOTH, C, np.stack([Y, X, X * 0], -1).reshape(-1, 3), 4); q = np.linspace(0, .28, 5); Y2, Q = np.meshgrid(y, q); m.sheet(np.stack([1.15 + .012 * np.sin(Y2 * 14) * Q * 6, Y2, 2.115 - Q + .008 * np.sin(Y2 * 23)], -1), CLOTH, C * .9, np.stack([Y2, Q, Q * 0], -1).reshape(-1, 3), 4)
    _at(m, counter, (.35, -.02, 0), 0, kind, '0'); _at(m, shelf, (-.55, 0, 0), 0, kind, '0') if kind in ('pottery', 'cloth', 'tea') else _at(m, crate, (-.5, .5, 0), 0, '0'); [lamp(m, (1.0, yy, 2.08), .12, .28, c3('f1e2c0') if i % 2 else c3('b04a35'), .7) for i, yy in enumerate((-1.2, 1.2))]
def sign(m, v):
    """Hanging shop sign, no writing: a board with a carved crest. Front +x and back."""
    c = c3('5a4231') if v != '1' else c3('8f7250'); m.box(-.018, .018, -.2, .2, -.86, -.12, WOOD, c); [m.tube([(0, y, 0), (0, y, -.12)], .005, IRON, IRONC, 4) for y in (-.14, .14)]; m.box(-.03, .03, -.24, .24, -.14, -.10, WOOD, c3('3d2f27'))
    for s in (-1, 1): R = rot(0, s * math.pi / 2); m.lathe([(.135, 0), (.135, .012), (.115, .014), (.112, .004), (0, .004)], WOOD, c3('b99a55'), (s * .018, 0, -.40), 22, R); [m.lathe([(.042, 0), (.036, .012), (0, .014)], WOOD, c3('c7a862'), (s * .02, .05 * math.sin(a), -.40 + .05 * math.cos(a)), 10, R) for a in (0, 2.09, 4.19)]; m.lathe([(.06, 0), (.05, .012), (0, .014)], WOOD, c3('b99a55'), (s * .018, 0, -.70), 4, R @ rot(math.pi / 4), smooth=False)
def gate(m):
    """Plank door that closes the gap between two houses, 1 x 2 m."""
    for i in range(5): m.box(-.012, .012, -.5 + .2 * i, -.304 + .2 * i, .03, 1.75 + m.rg.uniform(-.01, .01), WOOD, N1)
    [m.box(.012, .035, -.48, .48, z, z + .08, WOOD, N1) for z in (.3, 1.4)]; [m.box(-.05, .05, s * .5 - .045, s * .5 + .045, 0, 2.0, WOOD, N1) for s in (-1, 1)]; m.box(-.16, .2, -.62, .62, 2.0, 2.05, SHINGLE, c3('7b6f62')); m.box(-.05, .05, -.56, .56, 1.9, 2.0, WOOD, N1)
def swall(m, v):
    """One square metre of fitted field stones, front +x."""
    z = 0.0
    while z < .999:
        dz = min(m.rg.uniform(.19, .32), 1 - z); dz = 1 - z if 1 - z - dz < .12 else dz; y = -.5 - m.rg.uniform(0, .2)
        while y < .5: w = m.rg.uniform(.2, .46); a, b = max(y, -.5), min(y + w, .5); b - a > .05 and m.raw((-.06 + m.rg.uniform(-.015, .035), (a + b) / 2, z + dz / 2), (.13, (b - a) / 2 - .006, dz / 2 - .006), STONE, np.array(STN) * m.rg.uniform(.75, 1.12), R=rot(m.rg.normal(0, .03), m.rg.normal(0, .04), m.rg.normal(0, .02)), bv=.035); y += w
        z += dz
def pegs(m, v):
    """Peg rail with everyday things, 1.7 m wide; the wall is at x = 0, the rail 2 m up."""
    m.box(0, .03, -.85, .85, 1.94, 2.02, WOOD, c3('5b4635')); q = 0
    for y in np.linspace(-.72, .72, 6):
        m.tube([(.02, y, 1.97), (.09, y, 1.99)], .009, WOOD, c3('4a382c'), 5); j = (q + int(v) * 2) % 6; q += 1; c = np.array(CLOTHS[m.rg.integers(1, 8)])
        if j in (0, 3): u, w = np.meshgrid(np.linspace(-.13, .13, 7), np.linspace(0, 1, 7)); m.sheet(np.stack([.07 + .02 * np.sin(u * 40 + q), y + u * (.45 + .55 * w), 1.97 - w * m.rg.uniform(.5, .85)], -1), CLOTH, c, np.stack([u, w, u * 0], -1).reshape(-1, 3), int(m.rg.choice([0, 4, 5])))
        elif j == 1: hat(m, (.04, y, 1.80), .21, rot(0, math.pi / 2 - .1))
        elif j == 2: _at(m, lambda m_: basket(m_, (0, 0, 0), .15, .12), (.17, y, 1.70), 0); m.tube([(.09, y, 1.98), (.17, y - .13, 1.83)], .004, STRAW, ROPE, 4); m.tube([(.09, y, 1.98), (.17, y + .13, 1.83)], .004, STRAW, ROPE, 4)
        elif j == 4: t = np.linspace(0, 6.28 * 3, 40); m.tube(np.c_[.07 + .012 * np.sin(t * .4), y + .10 * np.sin(t), 1.82 + .15 * np.cos(t)], .010, STRAW, ROPE, 5)
        else: [m.tube([(.08, y + a, 1.97), (.07, y + a, 1.55)], .012, STRAW, c3('9c8450'), 5) for a in (-.05, 0, .05)]; [ball(m, (.08, y + a, 1.52 - .05 * i), .035, c3('cfc2a2'), k=7) for i, a in enumerate((-.05, 0, .05, -.03, .03))]
def step(m): m.box(-.22, .22, -.55, .55, -.05, .17, STONE, STN, bv=.035)
def sandals(m): [m.lathe([(.045, 0), (.05, .01), (.045, .022), (0, .022)], STRAW, c3('b99c62'), (x, y, 0), 10, squash=(2.5, 1, 1)) for x, y in ((0, -.06), (.01, .06), (.0, .3), (.03, .42))]
def ladder(m): [m.tube([(0, y, 0), (-.7, y, 3.4)], .032, BAMBOO, BAMG, 7) for y in (-.2, .2)]; [m.tube([(-.7 * t, -.25, 3.4 * t), (-.7 * t, .25, 3.4 * t)], .018, BAMBOO, BAM, 6) for t in np.linspace(.08, .95, 10)]
def well(m):
    """Village well with a small roof and a bucket."""
    [m.raw((.62 * math.cos(a), .62 * math.sin(a), .22 + .3 * j), (.10, .19, .14), STONE, STN, R=rot(a), bv=.03) for j in range(2) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False) + j * .3]; [m.beam((0, y, 0), (0, y, 2.2), .1, .1, WOOD, c3('6f5a47')) for y in (-.85, .85)]; m.beam((0, -.95, 1.95), (0, .95, 1.95), .08, .08, WOOD, c3('6f5a47')); [m.raw((s * .42, 0, 2.28), (.5, 1.25, .025), SHINGLE, c3('7d7164'), R=rot(0, s * .5)) for s in (-1, 1)]; m.tube([(0, 0, 1.9), (0, 0, 1.0)], .012, STRAW, ROPE, 5); _at(m, pail, (0, 0, .72), 0)
def vent(m):
    """Smoke box on a ridge: small roof on slatted sides, 1.2 m along y."""
    m.box(-.35, .35, -.55, .55, -.3, .12, WOOD, c3('5a4838')); [m.box(s * .33 - .02, s * .33 + .02, y - .02, y + .02, .1, .5, WOOD, c3('4d3d30')) for s in (-1, 1) for y in np.linspace(-.5, .5, 7)]; m.box(-.25, .25, -.5, .5, .1, .5, DARK, c3('15110e'), bv=0)
def chim(m):
    """Bath house chimney: plastered brick with an iron cowl, 5 m."""
    m.lathe([(.42, 0), (.40, 1.0), (.36, 3.6), (.40, 3.65), (.40, 3.85), (.33, 3.9), (.30, 4.6), (.34, 4.65), (.34, 4.8), (.24, 4.8), (.22, 4.2)], STONE, [c3('8d6a55')] * 3 + [c3('7a6f66')] * 8, k=14); [m.lathe([(.405 - .012 * z * .9, z - .025), (.425 - .012 * z * .9, z), (.405 - .012 * z * .9, z + .025)], IRON, IRONC, k=14) for z in (.8, 1.8, 2.8)]
def tuft(m, v): rg = m.rg; [m.sheet(np.array([[(x0, y0, -.02), (x0 + .012, y0, -.02)], [(x0 + dx * .4, y0 + dy * .4, h * .7), (x0 + dx * .4 + .01, y0 + dy * .4, h * .7)], [(x0 + dx, y0 + dy, h * .9), (x0 + dx + .002, y0 + dy, h * .9)]]), LEAF, c3('76803f') if rg.random() < .6 else c3('a08c4c')) for x0, y0, dx, dy, h in zip(rg.normal(0, .05, 22), rg.normal(0, .05, 22), rg.normal(0, .08, 22), rg.normal(0, .08, 22), rg.uniform(.08, .26, 22))]
def fringe(m, v):
    """Loose straw ends for the edge of a thatched roof: .5 m along y, pointing +x and down."""
    rg = m.rg; [m.tube([(-.1, y, z), (rg.uniform(.0, .045), y + rg.normal(0, .012), z - rg.uniform(.02, .11))], rg.uniform(.0016, .0034), STRAW, np.array(c3('a08a60')) * rg.uniform(.5, 1.1), 3, False) for y, z in zip(rg.uniform(-.27, .27, 200), rg.uniform(-.02, .36, 200))]
def bed(m, v):
    """One raised row of a vegetable garden, .8 m wide, 3.2 m along y. 0 cabbages, 1 leeks, 2 radish tops, 3 beans on canes, 4 fresh soil."""
    v = int(v); rg = m.rg; y, x = np.meshgrid(np.linspace(-1.6, 1.6, 17), np.linspace(-.46, .46, 7), indexing='ij'); z = .17 * np.clip(1 - (np.abs(x) / .46) ** 3, 0, 1) * np.clip((1.62 - np.abs(y)) / .16, 0, 1) - .05 + .02 * L.noise(x * 9 + v * 7, y * 9); m.sheet(np.stack([x, y, z], -1)[::-1], SOIL, c3('5e4a3a'))
    if v == 0:
        for yy in np.arange(-1.38, 1.4, .46):
            for xx in (-.2, .2): _leaves(m, [(xx, yy, .13)] * 2, 8, .20, c3('5c7256'), .25); ball(m, (xx, yy, .19), .085, c3('8a9c74'), LEAF, .9, 0, 7)
    elif v == 1: [m.tube([(xx + rg.normal(0, .02), yy, .08), (xx + rg.normal(0, .04), yy + rg.normal(0, .03), .30), (xx + rg.normal(0, .10), yy + rg.normal(0, .08), rg.uniform(.42, .6))], [.012, .011, .003], LEAF, c3('5a7050') if rg.random() < .7 else c3('7d8a5c'), 4, False) for yy in np.arange(-1.45, 1.5, .085) for xx in (-.17, .17)]
    elif v == 2: _leaves(m, [(xx, yy, .14) for yy in np.arange(-1.42, 1.45, .24) for xx in (-.2, .2)], 9, .17, c3('566b3a'), .75)
    elif v == 3:
        for yy in np.arange(-1.4, 1.45, .4): [m.tube([(s * .3, yy, 0), (-s * .04, yy + .02, 1.55)], .011, BAMBOO, BAM, 4) for s in (-1, 1)]; _leaves(m, [(s * .3 * (1 - t), yy + rg.normal(0, .06), .1 + 1.35 * t) for t in np.linspace(0, .95, 8) for s in (-1, 1)], 4, .10, c3('4f6638'), .2)
        m.tube([(0, -1.5, 1.45), (0, 1.5, 1.45)], .012, BAMBOO, BAM, 4)
    else: _leaves(m, [(xx, yy, .13) for yy in np.arange(-1.4, 1.42, .2) for xx in (-.2, 0, .2)], 3, .05, c3('71834f'), .6)
def brush(m, v):
    """Fence of bundled twigs, 1.6 m along y, about 1.1 m high, tied between bamboo rails."""
    rg = m.rg; [m.tube([(rg.normal(0, .022), y, -.12), (rg.normal(0, .03), y + rg.normal(0, .03), .55), (rg.normal(0, .045), y + rg.normal(0, .05), rg.uniform(.92, 1.16))], [.013, .011, .004], WOOD, c3('6a5a4b') * rg.uniform(.7, 1.3) if 0 else np.array(c3('6a5a4b')) * rg.uniform(.7, 1.3), 4, False) for y in np.arange(-.8, .8, .021)]
    [m.tube([(s * .05, -.82, z), (s * .05, .82, z)], .016, BAMBOO, BAMD, 5) for s in (-1, 1) for z in (.3, .8)]; m.tube([(0, -.8, -.2), (0, -.8, 1.12)], .04, WOOD, c3('5d4d40'), 6)
def daikon_rack(m):
    """White radishes hung to dry on poles, 3.2 m along y."""
    rg = m.rg; [m.beam((s * .5, y, 0), (-s * .05, y, 1.75), .05, .05, WOOD, c3('78675a')) for y in (-1.45, 1.45) for s in (-1, 1)]
    for x, z in ((0, 1.62), (.2, 1.15), (-.2, 1.15)):
        m.tube([(x, -1.62, z), (x, 0, z - .03), (x, 1.62, z)], .02, BAMBOO, BAMD, 6)
        for y in np.arange(-1.3, 1.32, .125): l = rg.uniform(.28, .38); m.tube([(x + .02, y, z - .02), (x + .03, y, z - .07), (x + .03 + rg.normal(0, .01), y, z - l * .7), (x + .03, y + rg.normal(0, .01), z - l)], [.012, .030, .028, .004], GLAZE, np.array(c3('d8d0bb')) * rg.uniform(.85, 1.05), 6, False, .5); _leaves(m, [(x, y, z + .03)], 3, .09, c3('77804f'), -.2)
def rider(m): c = c3('75624f'); [m.beam((s * -.12, .0, .42), (s * .85, 0, -.62), .11, .11, WOOD, c) for s in (-1, 1)]
MAKERS = {k: v for k, v in globals().items() if callable(v) and getattr(v, '__module__', '') == __name__ and not k.startswith('_')}
