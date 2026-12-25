"""under the cellar: frozen ground cut by the glass, with lost things in it, and a mouse family that keeps its own Christmas"""
from wl import *
import hall
RG = hall.RG; CELL = hall.CELL; XD, ZD, WD, HD = .105, -.6800, .0660, .0560      # den: middle, floor, half width, height
def arch(n=40):
    """outline of the den seen from the front, closed: flat floor, round roof"""
    t = np.linspace(0, np.pi, n); a = np.stack([WD * np.cos(t), .010 + (HD - .010) * np.sin(t) ** .8], 1); b = np.stack([np.linspace(-WD, WD, 14), np.zeros(14)], 1); P = np.concatenate([a, [[-WD, .004]], b, [[WD, .004]], a[:1]]); P[:, 0] += .0022 * np.sin(np.arange(len(P)) * 1.9) * (P[:, 1] > .006); return P
def ground(W, M):
    r = np.random.default_rng(31); g = G(400); fl = []
    a = np.linspace(-np.pi / 2 - 1.75, -np.pi / 2 + 1.75, 900); z = np.linspace(CELL - .010, -.7815, 100); A_, Z = np.meshgrid(a, z); q = np.sqrt(np.maximum(RG ** 2 - Z * Z, 0)); X = np.stack([q * np.cos(A_), q * np.sin(A_), Z], -1); lump = vn(X, 22, 5, 4); X *= (1 - .012 * lump * S(0, .006, CELL - .010 - Z) - .0015)[..., None]
    h_, w_ = Z.shape; i, j = np.meshgrid(np.arange(h_ - 1), np.arange(w_ - 1), indexing="ij"); k = i * w_ + j; F = np.stack([k, k + w_, k + w_ + 1, k + 1], -1).reshape(-1, 4); x_, z_ = X[..., 0] - XD, X[..., 2] - ZD; inside = (np.abs(x_) < WD) & (z_ > 0) & (z_ < .010 + (HD - .010) * np.maximum(1 - (x_ / WD) ** 2, 0) ** .4); keep = ~inside.ravel()[F].any(1); low = (Z.ravel()[F].mean(1) + .012 * lump.ravel()[F].mean(1)) < -.738
    g.add(X.reshape(-1, 3), F[keep & ~low], "permafrost", True); g.add(X.reshape(-1, 3), F[keep & low], "ice", True); g.grid(np.array([[(q * math.cos(a_), q * math.sin(a_), CELL - .012) for a_ in np.linspace(0, 6.2832, 60)] for q in (.02, .3, .508)]), "earth", True); g.grid(np.array([[(math.sqrt(RG ** 2 - z_ ** 2) * math.cos(a_), math.sqrt(RG ** 2 - z_ ** 2) * math.sin(a_), z_) for a_ in np.linspace(np.radians(-5), np.radians(185), 60)] for z_ in np.linspace(CELL - .01, -.7815, 12)]), "earth", True)
    P = arch(); back = []
    for d, s in ((-.004, 1.06), (.004, 1.02), (.020, .99), (.045, .97), (.070, .92), (.088, .78), (.098, .45), (.100, .02)):
        x = XD + P[:, 0] * s; z = ZD + P[:, 1] * s + (1 - s) * .012; y0 = -np.sqrt(np.maximum(RG ** 2 - z * z - x * x, 0)); y1 = -.388 + .0 * x; w = S(.0, .05, d); back.append(np.stack([x, y0 * (1 - w) + y1 * w + d, z], 1))
    g.grid(np.array(back), "permafrost", True, flip=True)
    for i in range(330):                           # stones pressed against the glass, a ring of small ones around the den
        if i < 30: t = i / 30 * 2 * np.pi; n = np.array([XD + (WD + .006) * math.cos(t), 0, ZD + .018 + (.028 if math.sin(t) > 0 else .023) * math.sin(t)]); s = r.uniform(.0045, .0075)
        else:
            z = CELL - .012 - .165 * r.random() ** 1.35; a_ = -np.pi / 2 + r.normal(0, .95); q = math.sqrt(max(RG ** 2 - z * z, 0)); n = np.array([q * math.cos(a_), 0, z]); s = r.uniform(.006, .021) * (1.2 - .7 * (CELL - z) / .18)
            if a_ > .25 or a_ < -3.4 or (abs(n[0] - XD) < WD + s + .006 and ZD - s - .008 < z < ZD + HD + s + .004): continue
            n[1] = q * math.sin(a_)
        if i < 30: n[1] = -math.sqrt(RG ** 2 - n[0] ** 2 - n[2] ** 2)
        n /= np.linalg.norm(n); g.ell(n * (RG - s * .62), (s, s * r.uniform(.6, .9), s * .55), "stone", frames(n[None])[0] @ Rz(r.uniform(0, 6)), 12, 8, .32, i, 1.0 + 1.2 * r.random())
    def at(x, z, d=.004): n = np.array([x, -math.sqrt(RG ** 2 - x * x - z * z), z]); n /= np.linalg.norm(n); return n * (RG - d), frames(n[None])[0]
    # lost things: a cog wheel, coins, a key, a sleigh bell, a glass marble, a horseshoe, roots
    o, R_ = at(-.130, -.672, .006); c = gear(.026, 18, .006, 5, "brass", .24, .16); g.join(c, R_ @ Rz(.4) @ Rx(np.pi / 2), o)
    for x, z in ((-.215, -.650), (-.203, -.655), (-.222, -.662), (.262, -.655), (.275, -.660)): o, R_ = at(x, z); g.lathe([(0, -.0008), (.0062, -.0008), (.0066, 0), (.0062, .0008), (0, .0008)], o, "z", "gold", 20, R_ @ Rx(r.normal(0, .3)))
    o, R_ = at(-.045, -.655, .003); t = np.linspace(0, 6.28, 20); g.tube((R_ @ np.stack([.0062 * np.cos(t), .0062 * np.sin(t), 0 * t], 1).T).T + o, .0014, "iron", 7, .3, True); g.rod(o + R_ @ np.array([.006, 0, 0]), o + R_ @ np.array([.030, 0, 0]), .0014, "iron", 8); [g.box(o + R_ @ np.array([q, -.004, 0]), (.0028, .008, .0022), "iron", R_, .0003) for q in (.023, .029)]
    o, R_ = at(.205, -.690, .008); g.ell(o, .0105, "gold", nz=0, seg=24, rings=16); g.lathe([(.0106, -.0010), (.0114, 0), (.0106, .0010)], o, "z", "gold", 24, R_ @ Rx(1.2)); g.ell(at(.018, -.708, .006)[0], .0065, "paint", c=(.02, .20, .55), a=0.0, seg=20, rings=14)
    o, R_ = at(-.300, -.680, .003); t = np.linspace(-.9, 4.04, 26); g.tube((R_ @ np.stack([.017 * np.cos(t), .020 * np.sin(t), 0 * t], 1).T).T + o, .0030, "iron", 8, .4)
    for i in range(26):
        a_ = -np.pi / 2 + r.uniform(-1.2, 1.2); z = CELL - .012; P_ = []
        for k in range(8): q = math.sqrt(RG ** 2 - z * z) - .0015; P_.append((q * math.cos(a_), q * math.sin(a_), z)); z -= r.uniform(.004, .014); a_ += r.normal(0, .035)
        if abs(P_[0][0] - XD) > WD + .02 and abs(P_[-1][0] - XD) > WD + .02: g.tube(spline(P_, 30), np.linspace(.0024, .0004, 30), "log", 5)
    g.obj("frozen ground", W, M)
    # ---- the den: tree, spool as a table, a tin lid with cheese, a bed in a matchbox, stockings on a string, a lamp made of a thimble
    g = G(401); b = np.array([XD, -.374, ZD + .0006]); T = b + (.036, .020, 0)
    g.rod(T, T + (0, 0, .006), .0016, "log", 8)
    for i in range(6): v = i / 6; q = .0135 * (1 - v) ** .9 + .0012; z = .004 + .026 * v; g.lathe([(0, z + .010), (q * .5, z + .005), (q, z), (0, z + .002)], T, "z", "needles", 22, wob=lambda t, i=i: 1 + .16 * np.cos(t * 7 + i))
    for i in range(22): v = i / 22; a_ = i * 2.4; q = .0142 * (1 - v) ** .9 + .001; g.ell(T + (q * math.cos(a_), q * math.sin(a_), .0045 + .027 * v), .0013, ("gold", "paint", "lamplight")[i % 3], c=(.7, .02, .015), a=.5, seg=8, rings=6)
    g.ell(T + (0, 0, .0385), (.0020, .0010, .0024), "lamplight", a=.6, seg=6, rings=5)
    s = b + (-.0075, .002, 0); g.lathe([(0, 0), (.0098, 0), (.0098, .0018), (.0066, .0028), (.0066, .0076), (.0098, .0086), (.0098, .0104), (0, .0104)], s, "z", "pine", 24); g.lathe([(.0067, .0028), (.0082, .0030), (.0082, .0074), (.0067, .0076)], s, "z", "cloth", 24, c=(.5, .03, .02), a=0.0); fl.append((s + (0, 0, .0104), .0065, .0016)); g.ell(s + (.0040, -.003, .0118), (.0034, .0026, .0016), "paint", c=(.85, .55, .08), a=0.0, seg=6, rings=4, nz=.2)
    m = b + (-.042, .026, 0); g.box(m + (0, 0, .004), (.024, .034, .008), "paper", None, .0006, .5, (.55, .42, .28)); g.ell(m + (0, -.004, .0085), (.0100, .0120, .0036), "cloth", c=(.10, .16, .42), a=0.0, nz=.1); g.ell(m + (0, .0105, .0098), (.0085, .0045, .0030), "cloth", c=(.80, .78, .70), a=0.0)
    for x0, x1 in ((-.045, .015),): v = np.linspace(0, 1, 16); g.tube(np.stack([b[0] + x0 + (x1 - x0) * v, 0 * v + b[1] + .050, b[2] + .0440 - .006 * 4 * v * (1 - v)], 1), .0004, "raw", 5); [(g.ell((b[0] + x0 + (x1 - x0) * q, b[1] + .0495, b[2] + .0340 + .002 * abs(q - .5) * 4), (.0022, .0012, .0044), "cloth", c=c, a=0.0, seg=8, rings=6), g.ell((b[0] + x0 + (x1 - x0) * q - .0015, b[1] + .0495, b[2] + .0305 + .002 * abs(q - .5) * 4), (.0034, .0012, .0018), "cloth", c=c, a=0.0, seg=8, rings=6)) for q, c in ((.22, (.6, .02, .015)), (.5, (.03, .25, .07)), (.78, (.75, .5, .06)))]
    g.lathe([(.0050, 0), (.0044, .0060), (.0020, .0085), (0, .0088)], b + (-.004, .012, .0385), "z", "steel", 16); g.rod(b + (-.004, .012, .047), b + (-.004, .012, .058), .0003, "iron", 5); g.ell(b + (-.004, .012, .0390), .0032, "worklight", seg=12, rings=8); g.obj("mouse den", W, M)
    def mouse(k, col, scarf): e = G(410 + k); e.ell((0, 0, .0052), (.0046, .0054, .0054), "fur", c=col, a=0.0, nz=.04); e.ell((0, -.0028, .0118), (.0034, .0042, .0032), "fur", c=col, a=0.0); e.ell((0, -.0070, .0112), .0007, "paint", c=(.5, .1, .1), a=0.0, seg=6, rings=4); [(e.ell((q * .0030, -.0006, .0148), (.0026, .0008, .0026), "fur", c=(.60, .36, .32), a=0.0, seg=10, rings=6), e.ell((q * .0032, -.0050, .0068), (.0010, .0030, .0010), "fur", c=col, a=0.0, seg=6, rings=5), e.ell((q * .0024, -.0040, .0008), (.0014, .0030, .0009), "fur", c=(.60, .36, .32), a=0.0, seg=6, rings=5)) for q in (-1, 1)]; v = np.linspace(0, 1, 12); e.tube(np.stack([.004 * np.sin(v * 5), .005 + .013 * v, .0012 + 0 * v], 1), np.linspace(.0008, .0003, 12), "fur", 5, 0.0); e.C[-1] = np.broadcast_to(np.array((.60, .36, .32)), e.C[-1].shape); e.lathe([(.0030, 0), (.0040, .0006), (.0040, .0018), (.0030, .0022)], (0, -.001, .0086), "z", "cloth", 14, c=scarf, a=0.0); return e
    t = np.arange(26.5, 60.2, .1)
    for k, (p, yaw, c, sc, f) in enumerate((((.0075, .002, 0), -1.45, (.30, .22, .16), (.6, .02, .015), 5.0), ((-.0255, -.004, 0), 1.35, (.42, .36, .30), (.03, .25, .07), 3.7), ((.0205, -.006, 0), 2.6, (.24, .20, .18), (.75, .5, .06), 6.1))): o = mouse(k, c, sc).obj(f"mouse {k}", W, M, b + p); o.rotation_euler[2] = yaw; bake(o, "rotation_euler", t * 60, .05 * np.sin(t * f) + .05 * np.sin(t * f * .37 + k), idx=0)
    g = G(420); g.ell(m + (0, .009, .0125), (.0034, .0042, .0030), "fur", c=(.34, .27, .20), a=0.0); [g.ell(m + (q * .0030, .0115, .0146), (.0024, .0008, .0024), "fur", c=(.60, .36, .32), a=0.0, seg=8, rings=5) for q in (-1, 1)]; g.obj("mouse asleep", W, M); return fl
