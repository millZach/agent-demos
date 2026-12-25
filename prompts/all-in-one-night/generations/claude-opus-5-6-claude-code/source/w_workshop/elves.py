"""small elves, about .11 high with their hats. Local axes: feet at 0, looking to -y. No faces: hats sit low, beards or backs"""
from wl import *
import toys, machine
SK, FUR, GLD = (.72, .43, .28), (.82, .78, .70), (.9, .6, .15)
F_ = np.arange(26.5, 35.01, 1 / 20.); FF = F_ * 60
ARM = .036
def part(g, *a, **k): g.ell(*a, **k)
def leg(g, x, c, y=0.0, lift=0.0):
    g.lathe([(.0052, .006), (.0056, .012), (.0060, .030)], (x, y, lift), "z", "cloth", 12, c=c, a=0.0); g.ell((x, y - .0030, .0042 + lift), (.0052, .0092, .0044), "cloth", c=(.10, .045, .02), a=0.0); g.tube([(x, y - .010, .0040 + lift), (x, y - .0145, .0062 + lift), (x, y - .0150, .0100 + lift)], [.0036, .0022, .0010], "cloth", 8, 0.0); g.C[-1] = np.broadcast_to(np.array((.10, .045, .02)), g.C[-1].shape); g.lathe([(.0058, .0085), (.0068, .0095), (.0066, .0120), (.0056, .0130)], (x, y, lift), "z", "fur", 12, c=FUR, a=0.0)
def body(g, coat, trim, hat, beard=None, hair=(.30, .13, .05), bend=1.0, seed=0, legs=True, trousers=(.16, .10, .06), apron=None):
    if legs: [leg(g, s * .0072, trousers) for s in (-1, 1)]
    fold = lambda t: 1 + .035 * np.cos(t * 7 + seed) + .02 * np.cos(t * 11)
    g.lathe([(.0150, .0225), (.0158, .0235), (.0150, .030), (.0128, .040), (.0122, .047), (.0126, .054), (.0112, .061), (.0066, .0665), (0, .0675)], (0, 0, 0), "z", "cloth", 28, c=coat, a=0.0, wob=fold); g.lathe([(.0146, .0215), (.0170, .0225), (.0172, .0255), (.0150, .0270)], (0, 0, 0), "z", "fur", 28, c=trim, a=0.0, wob=fold)
    g.lathe([(.0126, .0400), (.0136, .0405), (.0136, .0440), (.0126, .0445)], (0, 0, 0), "z", "cloth", 24, c=(.05, .025, .012), a=0.0); g.box((0, -.0138, .0422), (.0062, .0016, .0052), "gold", b=.0006); g.lathe([(.0070, .0625), (.0105, .0632), (.0108, .0670), (.0070, .0690)], (0, 0, 0), "z", "wool", 20, c=trim if beard else (.70, .05, .03), a=0.0)
    if apron: X = np.array([[(.0150 * k * math.sin(a), -.0150 * k * math.cos(a) - .0006, z) for a in np.linspace(-.8, .8, 9)] for k, z in ((1.04, .0285), (.92, .040), (.93, .054))]); g.grid(X, "cloth", c=apron, a=0.0)
    g.ell((0, -.0004, .0770), (.0108, .0108, .0110), "skin", c=SK, a=0.0, seg=18, rings=12); g.ell((0, .0012, .0775), (.0113, .0108, .0110), "wool", c=hair, a=0.0, seg=18, rings=12); g.ell((0, -.0112, .0758), (.0024, .0024, .0022), "skin", c=(.80, .36, .24), a=0.0, seg=10, rings=7)
    for s in (-1, 1): g.lathe([(0, 0), (.0030, .001), (.0026, .005), (.0004, .0105)], (s * .0098, 0, .0765), "z", "skin", 8, frames(np.array([[s * .9, .25, .55]]))[0] * np.array([1, .5, 1])[None], c=SK, a=0.0)
    if beard: g.ell((0, -.0078, .0660), (.0082, .0050, .0120), "wool", c=beard, a=0.0, nz=.12, seed=seed)
    # hat: brim of fur low over the eyes, a long bent cone, a bobble
    t = np.linspace(0, 1, 14); P = np.stack([.012 * bend * t ** 2.2, .006 * t ** 2, .0795 + .046 * t - .014 * t ** 3 * abs(bend)], 1); g.tube(P, .0114 * (1 - t ** 1.25) + .0014, "cloth", 18, 0.0); g.C[-1] = np.broadcast_to(np.array(hat), g.C[-1].shape); a = np.linspace(0, 2 * np.pi, 25); g.tube(np.stack([.0112 * np.cos(a), .0112 * np.sin(a), .0806 + .0008 * np.sin(a)], 1), .0033, "fur", 10, 0.0, True); g.C[-1] = np.broadcast_to(np.array(trim), g.C[-1].shape); g.ell(P[-1], .0042, "fur", c=trim, a=0.0, nz=.12, seed=seed, seg=12, rings=8)
def arm(g, coat, trim, mit, L=ARM):
    g.lathe([(0, .0050), (.0048, .0040), (.0062, 0), (.0056, -.010), (.0060, -(L - .010))], (0, 0, 0), "z", "cloth", 14, c=coat, a=0.0); g.lathe([(.0058, -(L - .011)), (.0074, -(L - .0105)), (.0074, -(L - .0065)), (.0050, -(L - .0055))], (0, 0, 0), "z", "fur", 14, c=trim, a=0.0); g.ell((0, 0, -L), (.0050, .0058, .0066), "wool", c=mit, a=0.0, seg=12, rings=8); g.ell((.0040, -.002, -L + .0025), (.0020, .0024, .0040), "wool", c=mit, a=0.0, seg=8, rings=6)
def quat(D):
    """turn local -z to the directions D (n,3); returns quaternions without sign jumps"""
    out = []; last = None
    for d in np.atleast_2d(D):
        q = Vector((0, 0, -1)).rotation_difference(Vector(d.tolist()).normalized())
        if last and last.dot(q) < 0: q.negate()
        last = q.copy(); out.append(q[:])
    return np.array(out)
class Elf:
    def __init__(s, W, M, i, pos, yaw, coat, hat, trim=FUR, mit=(.10, .22, .08), extra=None, hold=(None, None), **k):
        g = G(100 + i); body(g, coat, trim, hat, seed=i, **k)
        if extra: extra(g)
        s.o = g.obj(f"elf {i}", W, M, pos); s.o.rotation_euler = (0, 0, yaw); s.yaw = yaw; s.pos = np.array(pos, float); s.arms = []
        for j, sd in enumerate((-1, 1)):
            a = G(120 + i * 2 + j); arm(a, coat, trim, mit)
            if hold[j]: hold[j](a)
            o = a.obj(f"elf {i} arm {j}", W, M, (sd * .0118, 0, .0600)); o.parent = s.o; o.rotation_mode = "QUATERNION"; s.arms.append(o)
    def pose(s, j, d): s.arms[j].rotation_quaternion = quat(np.array(d, float))[0]
    def move(s, j, D, f=FF): bake(s.arms[j], "rotation_quaternion", f, quat(D), on=False)
    def lean(s, ax, v, f=FF): bake(s.o, "rotation_euler", f, np.asarray(v), idx=ax, on=False)
RED, GRN, BLU, OCH, PLU, TEA = (.42, .018, .016), (.022, .13, .045), (.025, .06, .22), (.62, .33, .05), (.18, .03, .12), (.02, .17, .17)
def make(W, M):
    r = np.random.default_rng(17); t = F_
    # 1 the one at the lever, from the side: hangs back on it with all their weight, flies back when it gives way, looks up, throws an arm up
    k = 1.25; a = machine.lever_angle(t); K = machine.LEVER + np.stack([machine.GRIP * np.sin(a), 0 * a, machine.HUB + machine.GRIP * np.cos(a)], 1); e = Elf(W, M, 1, (0, 0, 0), np.pi / 2, RED, GRN, legs=False, beard=None, hair=(.45, .20, .05), mit=(.75, .70, .60), bend=.9); e.o.scale = (k, k, k)
    ln = -.30 - .10 * S(27.4, 28.5, t) + .014 * np.sin(t * 17) * S(27, 28, t) * (1 - S(28.9, 29.0, t)) - .34 * np.exp(-((t - 29.24) / .17) ** 2) + .30 * S(29.35, 29.85, t); X = []; TH = []
    for i in range(len(t)):
        R0 = Rz(np.pi / 2) @ Rx(ln[i]); sl = R0 @ np.array([0, 0, .060 * k]); g_ = K[i]; z = max(ZF + .0004, g_[2] - .041 - sl[2]); dz = g_[2] - z - sl[2]; h = math.sqrt(max(.0445 ** 2 - dz ** 2 - .021 ** 2, .00004)); X.append((g_[0] - h - sl[0], K[i, 1] - .025, z)); TH.append(R0)
    X = np.array(X); w = np.exp(-.5 * (np.arange(-3, 4) / 1.2) ** 2); w /= w.sum(); X = np.stack([np.convolve(np.pad(X[:, q], 3, mode="edge"), w, "valid") for q in range(3)], 1); bake(e.o, "location", FF, X, on=False); e.lean(0, ln); up = S(29.72, 30.02, t)
    for j, sd in enumerate((-1, 1)):
        D = np.stack([TH[i].T @ (K[i] + (0, -.004 * sd, .006 * sd) - X[i] - TH[i] @ (np.array([sd * .0118, 0, .060]) * k)) for i in range(len(t))]); D /= np.linalg.norm(D, axis=1)[:, None]
        if j == 0: J = np.stack([-.50 + .10 * np.sin(t * 9 + 1), .42 + .22 * np.sin(t * 9), 0 * t + .85], 1); D = D * (1 - up[:, None]) + J / np.linalg.norm(J, axis=1)[:, None] * up[:, None]
        e.move(j, D)
    for s in (-1, 1):                              # feet stay near the floor: the legs turn against the lean, kick while they hang
        g = G(140 + s); leg(g, 0, (.16, .10, .06), 0, -.030); o = g.obj("elf 1 leg", W, M, (s * .0072, 0, .030)); o.parent = e.o; bake(o, "rotation_euler", FF, -ln * .75 + (s * .20 + .16 * np.sin(t * 7.5 + s * 1.4)) * (1 - S(28.9, 29.1, t)) + s * .16 * S(29.0, 29.2, t), idx=0, on=False)
    # 2 the painter on a high stand at the first station
    P, R_ = machine.fr_at(machine.STAT["paint"] - .074); o = P + R_[:, 1] * .084; zf = P[2] - .052; yaw = math.atan2(R_[0, 1], -R_[1, 1]) + np.pi
    def brush(g): g.rod((0, -.004, -.036), (0, -.022, -.050), .0011, "raw", 7); g.ell((0, -.0250, -.0525), (.0022, .0036, .0026), "paint", c=(.65, .02, .015), a=0.0)
    def palette(g): g.ell((0, -.006, -.040), (.0105, .0080, .0012), "raw", nz=.15); [g.ell((.006 * math.cos(q), -.006 + .0045 * math.sin(q), -.0388), .0018, "paint", c=c, a=0.0, seg=8, rings=5) for q, c in zip((0, 1.3, 2.6, 4), ((.65, .02, .015), (.9, .5, .03), (.02, .3, .08), (.02, .1, .5)))]
    e = Elf(W, M, 2, (o[0], o[1], zf), yaw, BLU, RED, apron=(.70, .60, .42), beard=(.80, .76, .70), bend=-1.0, hold=(brush, palette)); u = t * 4.2; e.move(0, np.stack([.10 + .18 * np.sin(u), -1.0 + 0 * u, -.10 + .28 * np.sin(u * .5 + .6)], 1)); e.pose(1, (-.2, -.75, -.55)); e.lean(0, -.07 + .025 * np.sin(u * .5)); e.lean(2, yaw + .06 * np.sin(u * .5))
    g = G(150); c = np.array([o[0], o[1], 0]); Rw = Rz(yaw); g.boxes([c + Rw @ np.array([x, 0, zf - .003]) for x in (-.022, 0, .022)], (.021, .056, .0055), Rw, .0008, "oak"); [g.beam(c + Rw @ np.array([sx * .028, sy * .022, zf - .006]), c + Rw @ np.array([sx * .036, sy * .028, ZF]), .0065, .0065, "beam", .001) for sx in (-1, 1) for sy in (-1, 1)]; [g.beam(c + Rw @ np.array([-.034, sy * .026, q]), c + Rw @ np.array([.034, sy * .026, q]), .004, .005, "beam", .0008) for sy in (-1, 1) for q in np.arange(ZF + .035, zf - .02, .042)]
    # 3 the wrapper turns the crank of the paper rolls, standing on a box
    P, R_ = machine.fr_at(machine.STAT["wrap"]); ck = P + R_[:, 1] * .064 + (0, 0, .024); o = P + R_[:, 1] * .100 + R_[:, 0] * .004; yaw = math.atan2(R_[0, 1], -R_[1, 1]) + np.pi; e = Elf(W, M, 3, (o[0], o[1], ZF + .042), yaw, GRN, OCH, apron=None, hair=(.60, .36, .10), bend=1.1); g.box((o[0], o[1], ZF + .021), (.052, .044, .042), "pine", Rz(yaw), .0015); [g.box((o[0], o[1], ZF + q), (.0535, .0455, .006), "oak", Rz(yaw), .001) for q in (.006, .036)]
    cr = G(151); cr.lathe([(0, 0), (.005, 0), (.005, .006), (0, .006)], (0, 0, 0), "y", "gold", 16); cr.beam((0, .005, 0), (.0150, .005, 0), .003, .005, "steel", .0006); cr.rod((.0150, .003, 0), (.0150, .020, 0), .0026, "oak", 10); co = cr.obj("crank", W, M, ck - R_[:, 1] * .010); w_ = 2.4 * run(t); yw = math.atan2(R_[1, 0], R_[0, 0]); bake(co, "rotation_euler", FR, np.stack([0 * FR, -2.4 * run(FR / 60), 0 * FR + yw], 1)); c0 = ck - R_[:, 1] * .010; H = c0[None] + R_[:, 1][None] * .015 + .0150 * (np.cos(w_)[:, None] * R_[:, 0][None] + np.sin(w_)[:, None] * np.array([[0, 0, 1.0]])); sh = np.array([o[0], o[1], ZF + .042]) + Rz(yaw) @ np.array([.0118, 0, .060]); e.move(1, (H - sh) @ Rz(yaw)); e.pose(0, (-.5, -.6, -.5)); e.lean(0, -.10 + .03 * np.sin(w_))
    # 4 the oiler on the plinth beside the small wheel
    def can(g): g.lathe([(0, 0), (.0080, 0), (.0080, .009), (.0020, .015), (0, .015)], (0, -.006, -.046), "z", "copper", 16); g.tube([(0, -.006, -.033), (-.004, -.014, -.022), (-.008, -.024, -.018)], [.0016, .0012, .0008], "copper", 6)
    e = Elf(W, M, 4, (.392, -.078, ZF + .031), np.pi * 1.04, OCH, BLU, hold=(None, can), hair=(.05, .03, .02), bend=-.8); e.move(1, np.stack([.55 + 0 * t, -.35 + .06 * np.sin(t * 2.1), .10 + .16 * np.sin(t * 1.05)], 1)); e.pose(0, (-.55, -.1, -.8)); e.lean(1, -.06 + .02 * np.sin(t * 1.05))
    # 5 the carpenter behind the bench, hammer up slowly, down fast
    b0 = np.array([.385, -.585, ZF]); [g.box(b0 + (s * .055, q, .022), (.010, .010, .044), "beam") for s in (-1, 1) for q in (-.016, .016)]; g.box(b0 + (0, 0, .047), (.150, .050, .008), "oak", b=.0015); g.box(b0 + (0, .0, .012), (.120, .030, .005), "pine")
    def hammer(g): g.rod((0, .010, -.037), (0, -.034, -.041), .0014, "raw", 7); g.box((0, -.033, -.0415), (.0055, .0055, .015), "iron", b=.0008)
    e = Elf(W, M, 5, (b0[0] - .008, b0[1] + .044, ZF), .10, PLU, RED, beard=(.55, .24, .07), apron=(.30, .15, .06), hold=(hammer, None), bend=1.0); u = (t * 1.15) % 1; h = np.where(u < .7, S(0, .7, u), 1 - ((u - .7) / .13).clip(0, 1) ** 2); e.move(0, np.stack([.15 + 0 * t, -1.0 + .30 * h, -.42 + 1.05 * h], 1)); e.pose(1, (.35, -.8, -.45)); e.lean(0, -.12 + .06 * h)
    toys.K["rocking"](q := toys.new(9)); q.names = ["raw"] * len(q.names); g.join(q, Rz(.25), b0 + (-.020, -.008, .051), 1.3); [g.box(b0 + p, d, m, Rz(a_), .0008, None, c) for p, d, m, a_, c in (((.040, -.010, .055), (.026, .010, .008), "oak", .3, None), ((.058, .010, .053), (.030, .003, .002), "steel", -.4, None), ((.022, .014, .0535), (.014, .012, .005), "raw", .8, None))]; g.lathe([(0, 0), (.007, 0), (.0075, .010), (.0060, .010), (.0060, .002)], b0 + (.062, -.012, .051), "z", "paint", 14, c=(.06, .16, .30), a=0.0); [g.rod(b0 + (.062, -.012, .054), b0 + (.062 + r.normal(0, .005), -.012 + r.normal(0, .004), .074), .0009, "raw", 6) for _ in range(5)]
    for i in range(70): a_ = r.uniform(0, 6.28); w0 = r.uniform(.0010, .0022); p = b0 + (r.normal(-.02, .04), abs(r.normal(0, .030)) - .012, .001); p = p if np.linalg.norm(p) < .765 else p * (1, .95, 1) - (.02, 0, 0); v = np.linspace(0, 7, 14); g.tube(np.stack([w0 * np.cos(v), w0 * np.sin(v), v * .0006], 1) @ Rx(1.3).T @ Rz(a_).T + p, .0005, "raw", 4)
    # 6 the sleeper on the sacks, breathing
    e = Elf(W, M, 6, (-.376, -.588, ZF + .0055), 0, TEA, RED, beard=(.78, .74, .68), bend=1.2); e.o.rotation_euler = (-1.18, 0, 1.25); e.pose(0, (.75, -.45, -.5)); e.pose(1, (-.75, -.45, -.5)); br = 1 + .022 * np.sin(t * 2.0); bake(e.o, "scale", FF, np.stack([br, br, 0 * t + 1], 1), on=False)
    # 7 the stoker: from the coal to the fire door and back
    def shovel(g): g.rod((.006, .012, -.026), (.012, -.036, -.047), .0014, "raw", 7); g.box((.0135, -.046, -.0520), (.018, .024, .0020), "iron", Rx(.35), .0008); [g.ell((.0135 + r.normal(0, .004), -.046 + r.normal(0, .005), -.048), .0042, "coal", nz=.4, seed=k, seg=7, rings=5) for k in range(5)]
    e = Elf(W, M, 7, (-.357, -.338, -.594), 0, (.12, .10, .09), RED, hold=(shovel, None), beard=(.12, .06, .03), apron=(.10, .05, .03), bend=.7); u = (t / 2.6) % 1; tw = S(0, .30, u) - S(.55, .90, u); e.lean(2, np.pi - .55 + 1.35 * tw); e.move(0, np.stack([.25 + 0 * t, -.55 - .08 * np.exp(-((u - .36) / .07) ** 2), -.75 + .45 * np.exp(-((u - .36) / .09) ** 2)], 1)); e.move(1, np.stack([-.45 + 0 * t, -.70 - .2 * np.exp(-((u - .36) / .07) ** 2), -.60 + .25 * np.exp(-((u - .36) / .09) ** 2)], 1)); e.lean(0, -.18 + .10 * np.cos(u * 2 * np.pi))
    # 8 the carrier pushes a cart round the first gallery
    q = np.radians(37 - 3.6 * (t - 26.5)); rr = .640; e = Elf(W, M, 8, (0, 0, 0), 0, RED, (.75, .70, .62), trim=(.05, .16, .06), legs=False, hair=(.20, .09, .04), bend=1.0); X = np.stack([rr * np.cos(q), rr * np.sin(q), .0015 + .0016 * np.abs(np.sin(t * 5.4))], 1); bake(e.o, "location", FF, X); e.lean(2, q + 0.0); e.lean(0, 0 * t - .14); [e.pose(j, (.05, -.85, -.35)) for j in (0, 1)]
    for s in (-1, 1): g2 = G(160 + s); leg(g2, 0, (.10, .07, .05), 0, -.030); o = g2.obj("elf 8 leg", W, M, (s * .0072, 0, .030)); o.parent = e.o; bake(o, "rotation_euler", FF, .52 * s * np.sin(t * 5.4), idx=0, on=False)
    ca = G(162); ca.box((0, 0, .016), (.034, .046, .005), "oak"); [ca.beam((s * .014, .022, .016), (s * .014, .036, .046), .003, .003, "oak") for s in (-1, 1)]; ca.rod((-.018, .036, .046), (.018, .036, .046), .0018, "brass", 8); [ca.lathe([(0, -.002), (.0085, -.002), (.0085, .002), (0, .002)], (s * .017, y_, .0085), "x", "brass", 18) for s in (-1, 1) for y_ in (-.014, .014)]; zz = .0185
    for k, (w0, d0, h0, c1, c2) in enumerate((toys.GIFTS[0], toys.GIFTS[6], toys.GIFTS[2], toys.GIFTS[3])): toys.gift(ca, w0 * 1.25, d0 * 1.25, h0 * 1.1, c1, c2, bow=k == 3, R=Rz(.2 * (-1) ** k), o=(0, 0, zz)); zz += h0 * 1.1
    c_ = ca.obj("cart", W, M); ahead = .066 / rr; bake(c_, "location", FF, np.stack([rr * np.cos(q - ahead), rr * np.sin(q - ahead), 0 * t + .0015], 1)); bake(c_, "rotation_euler", FF, q - ahead, idx=2)
    # 9 on the ladder at the shelves, reaching
    a_ = np.radians(148); d = np.array([math.cos(a_), math.sin(a_), 0]); p = d * .594 + (0, 0, .062); yaw = math.atan2(d[0], -d[1]); e = Elf(W, M, 9, p, yaw, GRN, RED, hold=(None, lambda g: toys_in(g, "teddy", (0, -.006, -.052))), bend=-1.0); e.move(1, np.stack([.75 + .15 * np.sin(t * 1.3), -.35 + 0 * t, .55 + .30 * np.sin(t * 1.3)], 1)); e.pose(0, (-.15, -.62, .55)); e.lean(1, .05 * np.sin(t * 1.3))
    # 10 the reader of letters at the end of the glass tube
    a_ = np.radians(176); d = np.array([math.cos(a_), math.sin(a_), 0]); p = d * .618 + (0, 0, .0012)
    def letter(g): g.box((0, -.010, -.040), (.024, .0006, .030), "paper", Rx(-.5), .0002, 0, (.88, .82, .68)); [g.box((0, -.0106, -.030 - .004 * k), (.017 - .004 * (k == 4), .0003, .0010), "iron", Rx(-.5), .0001) for k in range(5)]
    e = Elf(W, M, 10, p, 0, OCH, GRN, hold=(letter, None), beard=(.85, .82, .76), bend=.9); e.o.rotation_euler = (0, 0, 1.15); e.move(0, np.stack([.35 + 0 * t, -.85 + 0 * t, -.20 + .12 * np.sin(t * .9)], 1)); e.pose(1, (-.35, -.80, -.35)); e.lean(0, -.05 + .02 * np.sin(t * .9))
    g.obj("elf furniture", W, M)
def toys_in(g, k, o, s=.9): q = toys.new(3); toys.K[k](q); g.join(q, np.eye(3), o, s)
