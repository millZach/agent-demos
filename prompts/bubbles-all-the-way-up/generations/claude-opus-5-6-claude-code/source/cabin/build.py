"""Builds assets/cabin.blend from nothing.   tools/b cpu cabin/build.py            (needs cabin/sim/*.npz from cabin/sim.py and cabin/tex/*.png from cabin/draw.py)"""
import bpy, sys, os, math, glob
bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
sys.path.insert(0, f"{ROOT}/cabin")
import numpy as np
from shapes import *
import mats as M
from things import *
R = np.random.default_rng(11)
def sim(k): return dict(np.load(f"{ROOT}/cabin/sim/{k}.npz"))

# ------------------------------------------------------------------ colours
BONE, SAGE, MOSS, CREAM, HAZE = (.47, .44, .37), (.255, .300, .255), (.165, .200, .175), (.56, .53, .45), (.235, .310, .300)
BLUE, RUST, CLAY = (.105, .165, .235), (.25, .105, .062), (.36, .225, .16)
dark = M.flat("dark", (.018, .019, .019)); panelG = M.paint("panel sage", (.27, .325, .275), old=(.40, .40, .35)); panelL = M.paint("panel sage striped", (.27, .325, .275), old=(.40, .40, .35), bands=[(-2., .142, (.62, .585, .49), .97, .80), (.735, .792, (.085, .135, .175)), (.803, .817, (.30, .115, .065))], touched=[(X0, 1.05, .80, .26), (X0, 1.30, .20, .30), (X0, .15, .05, .30), (X0, .62, .45, .25)]); panelC = M.paint("panel cream", (.52, .50, .43), chips=.6); panelW = M.paint("panel white", (.64, .62, .54), chips=.6); panelD = M.paint("panel moss", (.15, .185, .165), chips=.7); rib = M.paint("rib", (.34, .36, .33), chips=.75, rough=.38)
padC = M.cloth("pad bone", BONE, weave=4400., dirt=.45); padW = M.cloth("pad white", (.60, .575, .50), weave=4400., dirt=.45); padS = M.cloth("pad sage", SAGE, weave=4400., dirt=.45); padH = M.cloth("pad haze", HAZE, weave=4400., dirt=.40); padM = M.cloth("pad moss", MOSS, weave=4400., dirt=.35); steel = M.metal("steel"); worn = M.metal("worn steel", (.52, .50, .46), .24, .3); alu = M.metal("aluminium", (.58, .58, .57), .38, .4); brass = M.metal("brass", (.44, .32, .16), .36, .6)
rail = M.paint("rail", (.13, .20, .23), under=(.55, .54, .51), chips=.4, primer=(.30, .28, .24)); rubber = M.plastic("rubber", (.022, .022, .023), .62, .5); strapO = M.cloth("strap olive", (.16, .165, .12), weave=2600., sheen=.15); strapG = M.cloth("strap grey", (.20, .20, .19), weave=2600., sheen=.15); strapB = M.cloth("strap blue", (.07, .10, .15), weave=2600., sheen=.15)
bagO = M.cloth("bag blue", BLUE, (.155, .215, .285), weave=9000., sheen=.45, dirt=.3, back=RUST, rough=.62, thick=.0, pucker=.42, crumple=.45, stitch=(.30, .33, .36)); lin = M.cloth("bag lining", RUST, weave=5200., sheen=.4, dirt=.3, pucker=.9, crumple=.35, stitch=(.40, .22, .14)); OAT, INK, SAND, BRICK = (.46, .41, .325), (.165, .205, .240), (.43, .31, .23), (.40, .195, .125); wool = M.knit("blanket", [(0, OAT), (.10, INK), (.16, OAT), (.20, SAND), (.27, OAT), (.31, INK), (.37, OAT), (.44, BRICK), (.52, OAT), (.56, INK), (.60, OAT), (.67, SAND), (.75, OAT), (.79, INK), (.85, OAT), (.92, BRICK), (1.00, OAT), (1.05, INK), (1.10, OAT), (1.22, OAT)])
oak = M.wood("board"); tapeM = M.tape("tape"); cot = M.cloth("pocket canvas", (.30, .27, .21), weave=4200., dirt=.5); cotB = M.cloth("pocket blue", (.13, .185, .22), weave=4200., dirt=.4)
white = M.plastic("white plastic", (.55, .53, .47), .4, .5)

room = Pile("room"); fix = Pile("fittings"); soft = Pile("soft"); RIBS = [-.33, .63, 1.59, 2.29, 2.95]; HX, HZ, HR = .52, -.03, .43


# ------------------------------------------------------------------ the dark box behind everything, ribs, corners
def outline(off): return perimeter(off=off)
P, N = outline(-.085); Pb = np.stack([np.stack([P[:, 0], np.full(len(P), y), P[:, 1]], 1) for y in (Y0 - .02, 1.3, Y1 + .06)]); room.add(dark, grid(Pb, wrap=True))
def holed(outer, cx, cz, r, y, k=3):
    """a wall in the plane y between a round hole and a closed outline (n, 2)"""
    a = np.arctan2(outer[:, 1] - cz, outer[:, 0] - cx); c = np.stack([cx + r * np.cos(a), cz + r * np.sin(a)], 1); Q = np.stack([c + (outer - c) * t for t in np.linspace(0, 1, k)]); return grid(np.stack([Q[..., 0], np.full(Q.shape[:2], y), Q[..., 1]], -1), wrap=True)
room.add(dark, holed(P, HX, HZ, HR, Y1 + .055)); room.add(panelW, holed(outline(-.02)[0], 0, 0, .52, Y0 - .002, 6), id=.3)
for y in RIBS:                                                   # ribs run round the whole room
    p, n = perimeter(off=.006); p, n = np.concatenate([p, p[:2]]), np.concatenate([n, n[:2]]); C = np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1); q = ribbon(C, np.stack([n[:, 0], 0 * n[:, 0], n[:, 1]], 1), .056, .020, 6); q.put(edge=np.clip((q.at["side"] - .6) * 2.2, 0, 1), id=R.random()); room.add(rib, q)
    for i in range(3, len(p) - 3, 3):
        for s in (-.016, .016):
            if R.random() < .93: fix.add(steel, bolt(.0045, .0028, 0).move(aim((p[i, 0] + n[i, 0] * .010, y + s, p[i, 1] + n[i, 1] * .010), (n[i, 0], 0, n[i, 1]), (0, 1, 0)) @ turn("z", R.uniform(0, 360))), id=R.random())
def corner(q, y0, y1, mat, off=.0, **k):
    """the long rounded corner q (0 top right, 1 top left, 2 bottom left, 3 bottom right) between two ribs"""
    c = ((X1 - RC, Z1 - RC), (X0 + RC, Z1 - RC), (X0 + RC, Z0 + RC), (X1 - RC, Z0 + RC))[q]; a = np.linspace(q * 90 + 1.8, q * 90 + 88.2, 17) * math.pi / 180; r = RC - off; y = np.linspace(y0, y1, 4); e = np.zeros((4, 17)); e[0] = e[-1] = .8; e[:, 0] = e[:, -1] = .8; V = np.stack([np.broadcast_to(c[0] + r * np.cos(a), (4, 17)), np.broadcast_to(y[:, None], (4, 17)), np.broadcast_to(c[1] + r * np.sin(a), (4, 17))], -1); g = grid(V).put(edge=e.ravel()); room.add(mat, g, id=R.random(), **k)
for b in range(4):
    for q in range(4): corner(q, RIBS[b] + .032, RIBS[b + 1] - .032, [panelG, panelC, panelG, panelC, panelD][int(R.integers(0, 5))])


# ------------------------------------------------------------------ panels and pads
def plate(w, a, b, sx, sy, mat, th=.016, screws=True, deg=0., h=0.):
    m = on(w, a, b, h - th / 2, deg + R.normal(0, .12)); room.add(mat, rbox(sx, sy, th, .0045, 3).move(m), id=R.random())
    if screws:
        nx, ny = max(2, int(sx / .19)), max(2, int(sy / .19)); T = [(i / (nx - 1) - .5, s) for i in range(nx) for s in (-.5, .5)] + [(s, j / (ny - 1) - .5) for j in range(1, ny - 1) for s in (-.5, .5)]
        for u, v in T:
            if R.random() < .95: fix.add(steel if R.random() < .85 else brass, bolt(.0055, .003, int(R.random() < .12)).move(m @ move(u * (sx - .036), v * (sy - .036), th / 2) @ turn("z", R.uniform(0, 360))), id=R.random())
PADS = {}
def padded(w, a, b, sx, sy, key, mat, h=-.012, flipx=False):
    d = sim(key); P = d["P"]; sz = (P[-1, 0, 0] - P[0, 0, 0], P[0, -1, 1] - P[0, 0, 1]); S = size(sx / sz[0] * (-1 if flipx else 1), sy / sz[1], .92); u = np.stack([d["u"], d["v"]], -1); g = grid(P, uv=u, seam=d["seam"]).move(S).move(on(w, a, b, h)); PADS[w, round(a, 2), b > 0] = g.V.copy(); soft.add(mat, g, id=R.random())
    e = np.concatenate([P[:, 0], P[1:, -1], P[-2::-1, -1], P[-1, -2:0:-1]]) if False else np.array([[-sx / 2, -sy / 2], [sx / 2, -sy / 2], [sx / 2, sy / 2], [-sx / 2, sy / 2]]) * .994; c = soften(np.concatenate([e, e[:2]]), 2, .012); L = np.concatenate([c, np.full((len(c), 1), .004)], 1) @ on(w, a, b, h)[:3, :3].T + on(w, a, b, h)[:3, 3]; soft.add(mat, tube(L, .0045, 7), id=R.random(), seam=.35)      # piping round the pad
BAY = [(-.30, .60), (.66, 1.56), (1.62, 2.26), (2.32, 2.92)]; mid = lambda b: sum(BAY[b]) / 2; wide = lambda b: BAY[b][1] - BAY[b][0]
UP, LO, HH = .445, -.445, .85
plate("L", mid(0), UP, wide(0), HH, panelL); plate("L", mid(0), LO, wide(0), HH, panelC); plate("L", mid(1), UP, wide(1), HH, panelL); padded("L", mid(1), LO, wide(1), HH, "padA", padC); plate("L", mid(2), UP, wide(2), HH, panelC); padded("L", mid(2), LO, wide(2), HH, "padC", padS); padded("L", mid(3), UP, wide(3), HH, "padD", padC); padded("L", mid(3), LO, wide(3), HH, "padC", padC, flipx=True)
padded("R", mid(0), UP, wide(0), HH, "padA", padS); plate("R", mid(0), LO, wide(0), HH, panelW); plate("R", mid(1), UP, wide(1), HH, panelW); padded("R", mid(1), LO, wide(1), HH, "padB", padW); padded("R", mid(2), UP, wide(2), HH, "padD", padS); plate("R", mid(2), LO, wide(2), HH, panelW); padded("R", mid(3), UP, wide(3), HH, "padC", padW); padded("R", mid(3), LO, wide(3), HH, "padD", padW, flipx=True)
COL = [-.70, .05, .80]
for b in range(4):
    for i, x in enumerate(COL):
        kt = [["m", "m", "m"], ["l", "l", "m"], ["pC", "m", "l"], ["pF", "pF", "m"]][b][i]; kb = [["l", "m", "l"], ["pE", "l", "l"], ["m", "pF", "m"], ["pF", "l", "pC"]][b][i]
        for w, k in (("T", kt), ("B", kb)):
            if k[0] == "p": z_ = [padC, padS, padM][int(R.integers(0, 3))]; padded(w, mid(b), x, wide(b), .73, "pad" + k[1], z_ if w == "B" else [padS, padH, padM][i])
            else: plate(w, mid(b), x, wide(b), .73, ([panelW, panelC, panelW, panelG] if b < 2 else [panelG, panelC, panelG, panelD])[int(R.integers(0, 4))])
            if k == "l":                                         # a locker door with a recessed latch and hinges
                m = on(w, mid(b), x, .004); room.add(panelC if R.random() < .5 else panelG, rbox(wide(b) * .86, .60, .02, .007, 3).move(m), id=R.random()); fix.add(rubber, rbox(.10, .034, .006, .003).move(m @ move(0, -.22, .010))); fix.add(worn, tube(spline([(-.035, 0, 0), (-.030, 0, .014), (.030, 0, .014), (.035, 0, 0)], 14), .004, 8).move(m @ move(0, -.22, .012)))
                for s in (-1, 1): fix.add(steel, tube([(-.03, 0, 0), (.03, 0, 0)], .006, 10).move(m @ move(s * wide(b) * .28, .302, .010)))
padded("K", -.62, .455, 1.08, .92, "padB", padH, h=-.004); padded("K", -.62, -.49, 1.08, .92, "padA", padH, h=-.004)


# ------------------------------------------------------------------ hatch and corridor
def rect(cx, cz, w, h, r=.045):
    """a rounded rectangle as a closed outline, evenly spaced"""
    c = []
    for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))): a = np.linspace(q * 90, q * 90 + 90, 9) * math.pi / 180; c.append(np.stack([cx + sx * (w / 2 - r) + r * np.cos(a), cz + sz * (h / 2 - r) + r * np.sin(a)], 1))
    c = np.concatenate(c); c = np.concatenate([c, c[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); out = []
    for i in range(len(c) - 1): k = max(1, int((L[i + 1] - L[i]) / .03)); out.append(c[i] + (c[i + 1] - c[i]) * np.arange(k)[:, None] / k)
    return np.concatenate(out)
room.add(panelD, holed(outline(.05)[0], HX, HZ, HR + .03, Y1 + .010, 6), id=.5)
cv = np.linspace(0, math.pi / 2, 9); room.add(panelD, grid(np.stack([np.stack([outline(-.004 + .11 * (1 - math.cos(t)))[0][:, 0], np.full(len(P), Y1 - .10 + .108 * math.sin(t)), outline(-.004 + .11 * (1 - math.cos(t)))[0][:, 1]], 1) for t in cv]), wrap=True).flip(), id=.42)
panelH = M.paint("hatch plate", (.235, .285, .265), chips=.6, rough=.36, old=(.40, .40, .35), touched=[(HX - .47, Y1, HZ + .10, .24), (HX + .05, Y1, HZ - .50, .30), (HX, Y1, .56, .34), (HX + .5, Y1, HZ - .1, .22)]); rc = rect(HX + .05, HZ + .03, 1.12, 1.92); pl = holed(rc, HX, HZ, HR + .02, Y1 - .006, 7); room.add(panelH, pl, id=.55); q = np.concatenate([rc, rc[:2]]); room.add(panelH, tube(np.stack([q[:, 0], np.full(len(q), Y1 - .003), q[:, 1]], 1), .0045, 8, False, edge=.9), id=.55)
for u in np.linspace(0, len(rc), 27)[:-1].astype(int): e = rc[u] + (np.array([HX + .05, HZ + .03]) - rc[u]) / np.linalg.norm(np.array([HX + .05, HZ + .03]) - rc[u]) * .024; fix.add(steel, bolt(.006, .003).move(on("K", e[0], e[1], .006) @ turn("z", R.uniform(0, 360))), id=R.random())
ring = soften([(HR + .075, 0), (HR + .075, .018), (HR + .055, .030), (HR + .012, .034), (HR, .022), (HR - .004, -.06), (HR - .004, -.14)], 2, .3); fix.add(alu, lathe(np.concatenate([ring, np.exp(-((ring[:, 0:1] - HR - .008) / .02) ** 2) * .8], 1), 96).move(on("K", HX, HZ)))
fix.add(rubber, tube(np.stack([(HR + .003) * np.cos(np.linspace(0, TAU, 90)), (HR + .003) * np.sin(np.linspace(0, TAU, 90)), np.full(90, .030)], 1), .009, 8, False).move(on("K", HX, HZ)))
for i in range(18):
    a = TAU * i / 18 + .1; fix.add(steel, bolt(.008, .005, 1).move(on("K", HX, HZ) @ move((HR + .062) * math.cos(a), (HR + .062) * math.sin(a), .026) @ turn("z", R.uniform(0, 60))), id=R.random())
cr = .60; cy = np.linspace(Y1 + .02, 6.2, 9); a = np.linspace(0, TAU, 40, endpoint=False); V = np.stack([np.stack([HX + cr * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6, np.full(40, y), HZ + cr * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6], 1) for y in cy]); room.add(panelG, grid(V, wrap=True), id=.7); room.add(panelC, holed(V[-1][:, [0, 2]], HX, HZ, .02, 6.2, 4), id=.2)
for y in (3.55, 4.25, 4.95, 5.65):
    C = np.stack([HX + (cr - .02) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6, np.full(40, y), HZ + (cr - .02) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6], 1); C = np.concatenate([C, C[:2]]); n = np.stack([HX - C[:, 0], 0 * C[:, 0], HZ - C[:, 2]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); room.add(rib, ribbon(C, n, .07, .05, 5), id=R.random())


# ------------------------------------------------------------------ rails, straps, cables
def handrail(w, a, b, L, deg=0., h=.055, r=.0125, mat=rail):
    m = on(w, a, b, 0, deg); c = soften([(-L / 2, 0, 0), (-L / 2, 0, h), (L / 2, 0, h), (L / 2, 0, 0)], 4, .12); t = np.linspace(-1, 1, len(c)); fix.add(mat, tube(c, r, 14, wear=.95 * np.exp(-((c[:, 0] / (L * .33)) ** 4)).repeat(14) if False else 0.).move(m))
    p = fix.d[mat][-1]; q = (p.V - m[:3, 3]) @ m[:3, 0]; p.put(wear=np.clip(1.05 - (np.abs(q) / (L * .36)) ** 4, 0, 1) * .95, id=R.random())
    for s in (-1, 1): fix.add(mat, lathe([(r * 2.3, 0), (r * 2.3, .004, .8), (r * 1.4, .007), (r, .012)][0:1] and np.array([(r * 2.3, 0, 0), (r * 2.3, .003, .9), (r * 2.0, .006, .4), (r, .010, 0)]), 20).move(m @ move(s * L / 2, 0, 0)), id=R.random())
def strap(P, N, w, mat, th=.0018, **k): soft.add(mat, ribbon(P, N, w, th, 6), id=R.random(), **k)
handrail("L", .15, .02, .60); handrail("R", 1.05, .0, .70); handrail("T", 1.10, .43, .60); handrail("B", .30, -.32, .55); handrail("K", .52, .56, .50); handrail("T", 2.3, -.33, .5, 90); handrail("L", 1.05, .845, .5)
def cables(path, k, mats, seed, spread=.016, n=90, r=(.0035, .0075), ties=.17):
    g = np.random.default_rng(seed); C = spline(path, n); T, N = frames(C); B = np.cross(T, N); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); s = np.linspace(0, L, n)
    for i in range(k):
        a, q = g.uniform(0, TAU), spread * math.sqrt(g.random()); f = g.uniform(.5, 1.6, 4); u = q * np.cos(a + .6 * np.sin(s * f[0] * 3 + a)) + .006 * np.sin(s * f[1] * 9 + a); v = q * np.sin(a + .6 * np.sin(s * f[2] * 3 + a)) + .006 * np.sin(s * f[3] * 8); fix.add(mats[int(g.integers(0, len(mats)))], tube(C + N * u[:, None] + B * v[:, None], g.uniform(*r), 8), id=g.random())
    for t in np.arange(ties * .6, L, ties):
        i = int(np.clip(t / L * n, 2, n - 3)); a = np.linspace(0, TAU * 1.02, 26); rr = spread * .92 + .0045; soft.add(strapG if g.random() < .7 else strapB, ribbon(C[i] + rr * (np.cos(a)[:, None] * N[i] + .85 * np.sin(a)[:, None] * B[i]), np.cos(a)[:, None] * N[i] + np.sin(a)[:, None] * B[i], .014, .0016, 5), id=g.random())
cab = [rubber, M.plastic("cable grey", (.22, .22, .21), .5), M.plastic("cable rust", (.26, .085, .045), .5), M.plastic("cable blue", (.055, .10, .15), .5), M.plastic("cable cream", (.45, .42, .35), .5)]
cables([(X0 + .10, -.30, Z1 - .12), (X0 + .095, .4, Z1 - .115), (X0 + .10, 1.3, Z1 - .125), (X0 + .09, 2.2, Z1 - .11), (X0 + .11, 2.93, Z1 - .13)], 8, cab, 1); cables([(X1 - .10, -.30, Z0 + .11), (X1 - .11, .8, Z0 + .12), (X1 - .10, 2.0, Z0 + .11), (X1 - .11, 2.93, Z0 + .12)], 6, cab, 2)


def junction(x, y, z, sx, sz, seed):
    g = np.random.default_rng(seed); m = move(x, y, z); fix.add(panelD, rbox(sx, .10, sz, .010, 3).move(m), id=g.random()); fix.add(alu, rbox(sx * .86, .006, sz * .80, .002, 2).move(m @ move(0, -.052, 0)), id=g.random()); [fix.add(steel, bolt(.0045, .003).move(aim((x + u * sx * .36, y - .055, z + v * sz * .32), (0, -1, 0)))) for u in (-1, 1) for v in (-1, 1)]; fix.add(rubber, lathe([(.034, 0, .3), (.034, .012, .6), (.028, .022, .5), (.026, .034)], 28).move(aim((x, y - .050, z), (0, -1, 0))))
junction(X0 + .115, 2.915, Z1 - .13, .13, .12, 1); junction(X1 - .115, 2.915, Z0 + .12, .13, .12, 2)
# narrow profiles close the gaps between the panels; a pale bumper strip runs round at half height
bumper = M.plastic("bumper", (.60, .57, .48), .6, .55)
for w in "LR":
    for b in range(4):
        L_ = wide(b) + .012
        for v in (-.876, 0., .876): fix.add(alu if v else bumper, rbox(L_, .017 if v else .034, .012, .0035, 2).move(on(w, mid(b), v, -.006 if v else -.012)), id=R.random())
for w in "TB":
    for b in range(4):
        for x in (-1.074, -.325, .425, 1.174): fix.add(alu, rbox(wide(b) + .012, .015, .012, .0035, 2).move(on(w, mid(b), x, -.008)), id=R.random())


# ------------------------------------------------------------------ the sleeping place on the left wall
BM = on("L", 1.24, -.34, .055); d = sim("bag"); PB = d["P"]; n, m = PB.shape[:2]; L = np.linspace(0, 1.62, n); u = np.stack(np.meshgrid(L, np.linspace(0, 1.3, m), indexing="ij"), -1); obj("sleeping bag", grid(PB, wrap=True, uv=u, seam=d["seam"] * .5, near=np.exp(-(np.min(np.abs(np.arange(n)[:, None] - d["rows"][None]), 1) * 1.62 / n) / .032)[:, None].repeat(m, 1)).flip().move(BM), bagO, sub=1)
def tail(o, t, n_, w, mat, L, seed):
    """the loose end of a strap: leaves along t, curls away along n_"""
    g = np.random.default_rng(seed); t, n_ = np.asarray(t, float), np.asarray(n_, float); b_ = np.cross(t, n_); u = np.linspace(0, 1, 26); k = g.uniform(1.3, 2.6) * np.sign(g.normal() + .8); a_ = k * u ** 1.4; dp = (np.cos(a_)[:, None] * t + np.sin(a_)[:, None] * n_ + (g.normal(0, .25) * u)[:, None] * b_) * L / 25; P_ = o + np.cumsum(dp, 0); N_ = np.cos(a_)[:, None] * n_ - np.sin(a_)[:, None] * t; soft.add(mat, ribbon(P_, N_, w, .0019, 6), id=g.random())
def bagstrap(a, H, Y, w=.038, seed=0):
    C = np.stack([a + .03 * (Y + .1), Y, H], 1); T = np.gradient(C, axis=0); N = np.cross((1, 0, 0), T); N /= np.linalg.norm(N, axis=1, keepdims=True); W3 = lambda v: v @ BM[:3, :3].T; soft.add(strapO, ribbon(C, N, w, .002, 6).move(BM), id=R.random()); i = 15; t_ = T[i] / np.linalg.norm(T[i]); fix.add(worn, rbox(.054, .036, .006, .002).move(BM @ mat4((1, 0, 0), t_, N[i], C[i] + N[i] * .0045))); fix.add(steel, tube(np.array([(-.022, 0, .009), (.022, 0, .009)]), .0032, 8).move(BM @ mat4((1, 0, 0), t_, N[i], C[i]))); tail((C[i] + N[i] * .008) @ BM[:3, :3].T + BM[:3, 3], W3(-t_), W3(N[i]), w * .97, strapO, .13 + .05 * R.random(), seed)
    for s_ in (0, -1): fix.add(steel, rbox(.055, .040, .006, .0025).move(BM @ move(C[s_][0], C[s_][1], -.040)))
def over(P, a, Y):
    """height of a surface under a strap"""
    H = []
    for y in Y: k = (np.abs(P[..., 1] - y) < .022) & (np.abs(P[..., 0] - a - .03 * (P[..., 1] + .1)) < .03); H.append(P[..., 2][k].max() if k.any() else np.nan)
    return np.array(H)
def ends(H):
    ok = ~np.isnan(H); lo, hi = np.flatnonzero(ok)[[0, -1]]; H = np.where(np.isnan(H), -.03, H); H[:lo] = np.linspace(-.035, H[lo] * .55, lo) if lo else H[:lo]; H[hi + 1:] = np.linspace(H[hi] * .55, -.035, len(H) - hi - 1); return np.convolve(np.pad(H, 2, "edge"), np.ones(5) / 5, "valid") + .004
YS = np.linspace(-.40, .40, 46)
for i, (a, z) in enumerate(d["straps"][1:]): bagstrap(a, ends(over(PB, a, YS)), YS, seed=i + 3)
d = sim("flap"); q = d["P"]; n, m = q.shape[:2]; i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij"); rim = np.minimum(np.minimum(i, n - 1 - i), np.minimum(j, m - 1 - j)) * .52 / n; li = np.flatnonzero(d["seam"][:, m // 2] > 0); RS = .52 / n; ds = np.min(np.abs(np.arange(n)[:, None] - np.concatenate([[0], li, [n - 1]])[None]), 1) * RS; th = .004 + .026 * np.sqrt(np.clip(rim / .05, 0, 1)) * np.sqrt(np.clip(ds / .045, 0, 1))[:, None]; q[..., 2] += th / 2; f = shell(q, th, uv=np.stack([i * RS, j * RS], -1), seam=np.exp(-ds / .006)[:, None].repeat(m, 1) * .5, near=np.exp(-ds / .032)[:, None].repeat(m, 1)).move(BM); k = (n - 1) * (m - 1); up_ = normals(q)[n // 2, m // 2, 2] > 0; a_ = Part(f.V, f.Q[:k], UQ=f.UQ[:k]); a_.at = f.at; b_ = Part(f.V, f.Q[k:], UQ=f.UQ[k:]); b_.at = f.at; obj("bag flap", b_ if up_ else a_, bagO, sub=1); obj("bag flap lining", a_ if up_ else b_, lin, sub=1); QF = q + normals(q) * (th[..., None] / 2) * (1 if up_ else -1)
d = sim("blanket"); obj("blanket", shell(d["P"], .007, uv=np.stack([d["u"], d["v"]], -1)).move(BM), wool, sub=1); q = d["P"]; g = np.random.default_rng(6); yarn = M.cloth("fringe", (.40, .345, .265), weave=3000., sheen=.6, fuzz=.8)
for j in range(1, q.shape[1] - 1):                               # fringe on the free end
    if j % 2: o = q[-1, j]; dr = o - q[-4, j]; dr /= np.linalg.norm(dr); v = dr * .011; p_ = [o - dr * .004]; [p_.append(p_[-1] + v * .55 + g.normal(0, .0026, 3)) for _ in range(5)]; soft.add(yarn, tube(spline(p_, 14), np.linspace(.0026, .0017, 14), 6).move(BM), id=g.random())

H = np.fmax(over(PB, .33, YS), over(QF, .33, YS)); toyup = .232 * np.exp(-((YS - .235) / .060) ** 4); bagstrap(.33, np.maximum(ends(H), toyup), YS, seed=1)
d = sim("pillow"); q = d["P"]; q[..., 2] += .008; u = np.stack([d["u"], d["v"]], -1); tick = M.cloth("pillow ticking", (.56, .53, .46), weave=5200., dirt=.35, sheen=.4, stripes=(.036, .42, (.15, .20, .26))); PM_ = BM @ move(-.105, .088, .235) @ turn("y", -16) @ turn("x", 14) @ turn("z", 74); obj("pillow", [grid(q, uv=u), grid(q * (1, 1, -.85), uv=u).flip()], tick, sub=1).data.transform(Matrix(PM_.tolist()))

# the shelf board over the bed, with a lip and a bungee
SY0, SY1, SZ = 1.30, 2.86, .035; fix.add(oak, rbox(.135, SY1 - SY0, .018, .004, 3, (1, 6, 1)).move(move(X0 + .070, (SY0 + SY1) / 2, SZ)), id=.4); fix.add(oak, rbox(.014, SY1 - SY0, .046, .004, 3, (1, 6, 1)).move(move(X0 + .140, (SY0 + SY1) / 2, SZ + .015)), id=.7); [fix.add(panelW, rbox(sx, .003, sz, .001, 2).move(move(X0 + x_, SY0 - .0012, SZ + z_)), id=.35) for sx, sz, x_, z_ in ((.134, .0175, .070, 0), (.0135, .0455, .140, .015))]          # its sawn end is painted: it looks away from the lamp, bare wood was black there


# ------------------------------------------------------------------ drawings
def sheet(name, w, h, W, a, b, deg, image, curl, seed, hh=.0012, pad=None):
    g = np.random.default_rng(seed); n, k = 26, 34; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij"); x, y = (u - .5) * w, (v - .5) * h; z = .0022 * np.sin(u * 4 + seed) * np.sin(v * 5 + 1) + .0013 * np.sin(u * 9 - v * 7 + seed); z = z - z.min() + .0005
    for (cx, cy), c in zip(((0, 0), (1, 0), (1, 1), (0, 1)), curl):
        if c > 0: dx, dy = (cx - .5) * w - x, (cy - .5) * h - y; s = np.maximum(0, .085 - (np.abs(dx) + np.abs(dy)) * .72); z = z + c * s ** 2 * 130 * .085; x = x - np.sign(cx - .5) * s ** 2 * c * 3; y = y - np.sign(cy - .5) * s ** 2 * c * 3
    m = on(W, a, b, hh, deg); zc = np.zeros((n, k))
    if pad is not None:                                          # taped on a soft pad: lie on its bulges
        q = np.concatenate([pad, np.ones((len(pad), 1))], 1) @ np.linalg.inv(m).T; q = q[(np.abs(q[:, 0]) < w * .75) & (np.abs(q[:, 1]) < h * .75)]; d2 = (x.reshape(-1, 1) - q[:, 0]) ** 2 + (y.reshape(-1, 1) - q[:, 1]) ** 2; g2 = np.exp(-d2 / (2 * .022 ** 2)); low = (g2 @ q[:, 2]) / g2.sum(1); near = q[d2.argmin(1), 2]; zc = (low + max(0, (near - low).max()) + .0005).reshape(n, k); z = z + zc
    obj(name, shell(np.stack([x, y, z], -1), .0004, uv=np.stack([u, v], -1)).move(m), M.paper(name, image))
    for (cx, cy), c in zip(((0, 0), (1, 0), (1, 1), (0, 1)), curl):
        if c <= .02: t = np.linspace(-.026, .026, 9); C = np.stack([t, 0 * t, z[-cx, -cy] - zc[-cx, -cy] + .0008 + .0006 * np.cos(t * 60)], 1); fix.add(tapeM, ribbon(C, (0, 0, 1), .019, .0003, 4).move(m @ move((cx - .5) * (w - .012), (cy - .5) * (h - .012), .001 + zc[-cx, -cy]) @ turn("z", (45 if (cx - .5) * (cy - .5) < 0 else -45) + g.normal(0, 14))), id=g.random())
pics = sorted(glob.glob(f"{ROOT}/cabin/tex/draw_*.png")); im = [bpy.data.images.load(p) for p in pics]; pick = lambda i: im[i % len(im)] if im else None
sheet("drawing 1", .297, .21, "L", 1.13, .50, 3, pick(0), (0, .0, .9, .0), 1); sheet("drawing 2", .21, .297, "L", 1.46, .36, -4, pick(1), (.15, 0, 0, 0), 2); sheet("drawing 3", .297, .21, "L", 1.80, .60, 2, pick(2), (0, .7, 0, 0), 3); sheet("drawing 4", .297, .21, "L", 1.86, .27, -3, pick(3), (0, 0, 0, .5), 4); sheet("drawing 5", .21, .297, "L", 2.16, .46, 5, pick(4), (0, .6, 0, 0), 5); sheet("drawing 6", .18, .15, "L", 1.17, .24, -7, pick(5), (0, 0, .7, 0), 6); sheet("drawing 7", .297, .21, "L", 2.61, .655, 4, pick(6), (0, 0, 0, .35), 7, pad=PADS["L", round(mid(3), 2), True])


# ------------------------------------------------------------------ the lamp: the only one in the room
LP, LD = np.array([.24, 2.42, .22]), np.array([-.84, -.42, -.10]); LD /= np.linalg.norm(LD); enamel = M.paint("lamp enamel", (.13, .20, .17), chips=.9, rough=.3, under=(.30, .28, .25)); inner = M.shade("lamp inside", (.80, .76, .66), (1., .46, .12), .56); LM = aim(LP, LD)
out = soften([(.016, -.060), (.022, -.052), (.026, -.034), (.052, .000), (.066, .026), (.068, .030)], 2, .3); fix.add(enamel, lathe(np.concatenate([out, (out[:, 1:] > .024) * .9], 1), 56).move(LM)); fix.add(inner, (lambda q: q.put(mid=np.clip(1 - np.hypot(q.V[:, 0], q.V[:, 1]) / .066, 0, 1)))(lathe(np.stack([out[::-1, 0] - .0014, out[::-1, 1]], 1), 56)).move(LM)); fix.add(worn, tube(np.stack([.0675 * np.cos(np.linspace(0, TAU, 60)), .0675 * np.sin(np.linspace(0, TAU, 60)), np.full(60, .030)], 1), .0016, 8, False).move(LM)); fix.add(steel, lathe([(.0, -.085), (.012, -.085), (.014, -.078), (.014, -.060), (.017, -.056)][::1], 24).move(LM))
bulb = lathe([(.0, .018), (.010, .016), (.0175, .008), (.020, -.003), (.017, -.014), (.011, -.026), (.010, -.040)][::-1], 28).move(LM); hot = M.glow("bulb", (1., .62, .30), 2.6, 0.); bo = obj("bulb", bulb, hot); bo.visible_shadow = False; bo.visible_diffuse = False
base = np.array([.075, Y1 - .035, .53]); back_ = LP - LD * .083; neck = spline([base, base + (.00, -.12, .035), base + (.05, -.30, .02), back_ - LD * .15 + (.02, .04, .10), back_ - LD * .05 + (0, 0, .012), back_], 170); fix.add(steel, tube(neck, .0056 + .0007 * np.sin(np.arange(170) * 1.5), 12)); fix.add(rubber, lathe([(.036, 0, .5), (.036, .012, .8), (.030, .020, .3), (.012, .026), (.009, .036)], 32).move(on("K", base[0], base[2])))
l = bpy.data.lights.new("reading lamp", "POINT"); l.energy = 4.2; l.shadow_soft_size = .016; l.color = (1., .70, .43); lo = bpy.data.objects.new("reading lamp", l); lo.location = LP + LD * .002; coll().objects.link(lo)
l = bpy.data.lights.new("reading lamp spill", "POINT"); l.energy = .95; l.shadow_soft_size = .05; l.color = (1., .66, .38); lo = bpy.data.objects.new("reading lamp spill", l); lo.location = LP - LD * .05 + np.array([.03, -.02, .085]); lo.visible_glossy = False; coll().objects.link(lo)
l = bpy.data.lights.new("corridor lamp", "AREA"); l.energy = .16; l.size = .25; l.color = (1., .87, .72); co = bpy.data.objects.new("corridor lamp", l); co.location = (HX + .46, 5.3, HZ + .35); co.rotation_euler = Vector((-.7, .5, -.5)).to_track_quat("-Z", "Y").to_euler(); coll().objects.link(co)


c_ = [base + (.0, .020, .010), base + (-.03, .024, .10), base + (-.05, .026, .26), base + (-.02, .025, .36), base + (.10, .02, .42)]; C = spline(c_, 70); C[:, 1] = Y1 - .0075; fix.add(cab[4], tube(C, .0032, 8)); [fix.add(steel, rbox(.018, .008, .007, .0025, 2).move(on('K', C[i][0], C[i][2], .006, 90 * (i > 45)))) for i in (12, 30, 48)]


# ------------------------------------------------------------------ the plant on the right wall, reaching for the window
leafM = M.leaf("leaf", (.085, .150, .062), (.145, .215, .088)); stemM = M.plastic("stem", (.19, .25, .08), .45, .3); pot = M.plastic("pot", (.34, .155, .095), .7, .5); soil = M.flat("soil", (.035, .022, .014), 1.)
def blade(L, W, curl, cup, seed):
    n, k = 18, 11; t, s = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, k), indexing="ij"); w = W / 2 * np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** .62), 0, 1) ** .85 * (1 + .25 * (1 - t) ** 3); y = t * L; x = s * w; a = curl * t; z = -L * (1 - np.cos(a)) / max(abs(curl), .05) * np.sign(curl + 1e-6) * .8 + cup * np.abs(s) ** 1.6 * w + .02 * L * np.sin(t * 9 + seed) * s; y = y - .12 * L * np.abs(s) ** 2 * (1 - t) ** 4; return grid(np.stack([x, y, z], -1), uv=np.stack([s * .5 + .5, t], -1)).flip()
PP = np.array([.90, 2.86, -.66]); grow = np.array([-.34, -1., .30]); grow /= np.linalg.norm(grow); PM = aim(PP, grow)
fix.add(pot, lathe(soften([(0, -.10), (.048, -.10), (.052, -.094), (.068, .02), (.074, .022), (.074, .040), (.069, .040), (.066, .02)], 2, .2), 40).move(PM)); fix.add(soil, lathe([(0, .022), (.03, .024), (.067, .018)][::-1], 30).move(PM))
AIMS = {0: (.34, 1.75, -.16), 1: (.22, 2.05, -.34), 11: (.40, 1.95, -.02), 3: (.30, 2.3, -.20)}; light = np.array([-.12, -.47, .10]); VINES = [1.45, 1.25, 1.05, .92, .80, .66, .52, .40, .30, .26, .74, 1.12]
for i, Ls in enumerate(VINES):
    g = np.random.default_rng(40 + i); a = i * 2.4; s = PP + PM[:3, 0] * .035 * math.cos(a) + PM[:3, 1] * .035 * math.sin(a) + grow * .02; side = PM[:3, 0] * math.cos(a) + PM[:3, 1] * math.sin(a); k = 10; q = [s]; v = grow * .7 + side * .75; v /= np.linalg.norm(v)
    for j in range(k):
        tg = np.array(AIMS[i]) if i in AIMS and j < k * .8 else light; to = tg - q[-1]; to /= np.linalg.norm(to); v = v * .74 + to * .26 + g.normal(0, .15, 3); v /= np.linalg.norm(v); e = q[-1] + v * Ls / k; e[0] = min(e[0], X1 - .05); q.append(e)
    C = spline(q, 90); fix.add(stemM, tube(C, np.linspace(.0032, .0016, 90), 7)); T, N = frames(C, g.normal(0, 1, 3)); nl = int(Ls / .072) + 2
    for j in range(nl):
        t = int(np.clip((j + .8) / nl * 89, 2, 88)); b = np.cross(T[t], N[t]); sd = b * (1 if j % 2 else -1) + N[t] * g.normal(0, .5); up = light - C[t]; up /= np.linalg.norm(up); up = up + g.normal(0, .30, 3); y = sd * .8 + T[t] * .55; y /= np.linalg.norm(y); y = y - up * (y @ up) / (up @ up) * .75; y /= np.linalg.norm(y); z = up - y * (up @ y); z /= np.linalg.norm(z); x = np.cross(y, z); Lp = g.uniform(.02, .05); e = C[t] + y * Lp * .8 + z * Lp * .4; fix.add(stemM, tube(spline([C[t], C[t] + (y + z) * Lp * .35, e], 8), .0011, 6)); ln = g.uniform(.066, .105) * (1 - .40 * (j / nl) ** 2); fix.add(leafM, blade(ln, ln * g.uniform(.62, .82), g.uniform(.3, 1.2), g.uniform(-.1, .35), j).move(mat4(x, y, z, e)), id=g.random())
a = np.linspace(0, TAU, 50); C = PP - grow * .035 + .0635 * (np.cos(a)[:, None] * PM[:3, 0] + np.sin(a)[:, None] * PM[:3, 1]); strap(C, C - PP + grow * .035, .022, strapO); C = np.array([PP - grow * .035 + PM[:3, 0] * .064 * k for k in (-1, 1)]); [strap(spline([c, (c * (1, .4, 1) + (0, .6 * (Y1 - .006), 0)) + (.03 * k, 0, 0), (c[0] + .09 * k, Y1 - .006, c[2])], 14), (0, 0, 1), .022, strapO) for c, k in zip(C, (-1, 1))]


# ------------------------------------------------------------------ books, toy, pockets, nets: what people live with
def bookcloth(k, c): return M.cloth("book " + k, c, weave=2200., sheen=.1, dirt=.5, rough=.75)
COV = [bookcloth(*x) for x in (("blue", (.165, .245, .315)), ("rust", (.23, .085, .05)), ("moss", (.10, .125, .085)), ("cream", (.42, .38, .29)), ("brown", (.15, .085, .05)), ("grey", (.20, .20, .19)))]
top = SZ + .010; y = 2.36
for i, (h, t, dp) in enumerate(((.172, .020, .106), (.205, .030, .118), (.215, .041, .120), (.185, .022, .112), (.195, .026, .115), (.178, .034, .112))): put(fix, book(dp, h, t, COV[(3, 0, 1, 2, 4, 5)[i]], i), mat4((-1, 0, 0), (0, 0, 1), (0, 1, 0), (X0 + .128 - R.uniform(0, .006), y + t / 2, top + h / 2)) @ turn("z", R.normal(0, .5)) @ turn("x", (0, 0, 0, 4, 5, 6)[i] * .0), i); y += t + .0015
bung = M.cloth("bungee", (.21, .10, .07), weave=3000., sheen=.1); fix.add(bung, tube(spline([(X0 + .006, 2.33, top + .085), (X0 + .110, 2.335, top + .092), (X0 + .142, 2.45, top + .098), (X0 + .143, y - .03, top + .093), (X0 + .110, y + .012, top + .088), (X0 + .006, y + .02, top + .085)], 60), .0032, 8))
MY = 2.215; enam = M.paint("mug enamel", (.50, .48, .41), under=(.05, .05, .055), primer=(.10, .08, .08), chips=.75, rough=.22); put(fix, mug(enam, M.plastic("mug lid", (.09, .13, .16), .4)), move(X0 + .072, MY, top) @ turn("z", -100)); strap(spline([(X0 + .004, MY - .065, top + .045), (X0 + .06, MY - .058, top + .047), (X0 + .116, MY, top + .046), (X0 + .06, MY + .058, top + .045), (X0 + .004, MY + .065, top + .045)], 40), np.stack([np.cos(np.linspace(-1.9, 1.9, 40)), np.sin(np.linspace(-1.9, 1.9, 40)), np.zeros(40)], 1), .016, strapG)
tin = can(M.metal("tin", (.45, .44, .41), .33, .7)); TY = 1.665; put(fix, tin, move(X0 + .066, TY, top))          # right of the rib, so that its shadow does not lie on it
for i, c in enumerate(((.30, .07, .05), (.07, .13, .22), (.10, .19, .08), (.35, .20, .11), (.05, .05, .06), (.30, .16, .20), (.40, .38, .33))): a = i * .9; put(fix, pencil(c, .15 + .02 * R.random()), aim((X0 + .066 + .016 * math.cos(a), TY + .016 * math.sin(a), top + .085 + .012 * R.random()), (.16 * math.cos(a), .16 * math.sin(a), 1)), i)
toyw = M.wood("carved ship", (.40, .24, .13), (.19, .095, .05), axis=1, rough=.55); q = lathe([(0, -.085), (.010, -.084), (.019, -.066), (.0235, -.02), (.0225, .030), (.0165, .064), (.006, .082), (0, .084)], 20).move(move(X0 + .070, 2.02, top + .050) @ turn("x", -90) @ turn("z", 12) @ size(1, .82, 1)); q.V += .0007 * np.stack([np.sin(q.V[:, 1] * 310), 0 * q.V[:, 0], np.sin(q.V[:, 1] * 270 + 1)], 1); fix.add(toyw, q, id=.3, edge=.45); [fix.add(toyw, rbox(.007, .046, .038, .002, 2).move(move(X0 + .070, 1.958, top + .050) @ turn("y", a_) @ move(0, 0, .030) @ turn("x", -24)), id=.8) for a_ in (0, 118, 242)]; fix.add(M.paint("ship window", (.12, .19, .24), chips=.8), join([lathe([(.0052, 0), (.0052, .0012, .7), (0, .0016)], 14).move(aim((X0 + .070 + .0195, 2.02 + u, top + .053), (1, 0, .15))) for u in (-.022, .004, .030)]))
fur = M.cloth("rabbit", (.42, .36, .29), weave=5200., sheen=.9, dirt=.55, fuzz=1.6); pat = M.cloth("rabbit patch", (.12, .17, .215), weave=4200., sheen=.4, dirt=.4); toy = Pile("toy"); TM = aim((X0 + .228, 1.575, -.165), (.30, -.25, 1)) @ turn("z", 212); put(toy, rabbit(fur, pat, M.plastic("button", (.03, .025, .022), .25), M.flat("thread", (.05, .03, .03))), TM); toy.done()

velc = M.cloth("velcro", (.13, .14, .14), weave=3000., sheen=.5, fuzz=1.4); g = np.random.default_rng(12)
for w, a, b in (("L", 1.02, .13), ("L", 1.06, .13), ("L", 1.30, .72), ("L", 1.335, .715), ("L", 1.52, .155), ("L", 1.70, .13), ("L", 2.02, .80), ("L", 2.20, .15), ("K", .02, .70), ("K", .06, .705), ("K", .30, .82), ("K", .98, -.38), ("K", 1.02, -.38), ("R", .72, -.10), ("R", 1.75, -.35), ("L", .88, .58), ("L", .88, .62), ("T", 1.9, .30), ("T", 1.9, .34)): soft.add(velc, rbox(.028 * g.uniform(.8, 1.3), .028, .0026, .0010, 2).move(on(w, a, b, .001, g.normal(0, 4))), id=g.random())
for i in range(9): z_ = -.62 + .118 * i + g.normal(0, .012); fix.add(M.flat("pencil mark", (.045, .045, .05), .5), rbox(.030 + .014 * g.random(), .0016, .0004, .0001, 1).move(on("K", -.036, z_ + .05, -.0094, g.normal(0, 3))))           # how tall she was

# a net full of things on the left wall near the window
nc = M.cloth("net cord", (.36, .345, .29), weave=3000., sheen=.0, fuzz=.4); NX, NZ = .20, .47; low = lambda x, y: .11 * np.clip(1 - np.abs(2.05 * x / .62) ** 4, 0, 1) * np.clip(1 - np.abs(2.05 * y / .50) ** 4, 0, 1) * (1 + .15 * np.sin(x * 14 + 1) * np.cos(y * 11)); put(soft, net(nc, .62, .50, .1, .046, .0017, 2, low), on("L", NX, NZ, .006), 3)
for i, (x, y_, z, d_, h, t, r_) in enumerate(((-.15, .03, .020, .15, .21, .030, 8), (-.14, .02, .052, .14, .19, .026, -14), (.06, -.06, .018, .16, .22, .026, 95), (.17, .05, .048, .13, .19, .034, 70), (.02, .10, .058, .12, .17, .022, -40))): put(fix, book(d_, h, t, COV[(i * 2 + 1) % 6], i), on("L", NX, NZ, .006) @ move(x, y_, z) @ turn("z", r_) @ turn("x", R.normal(0, 4)) @ move(-d_ / 2, 0, 0), i)
fix.add(M.plastic("ball", (.27, .085, .06), .6, .5), lathe(np.stack([np.cos(np.linspace(-1.57, 1.57, 24)), np.sin(np.linspace(-1.57, 1.57, 24))], 1) * .042, 36).move(on("L", NX + .20, NZ - .14, .05)))
for s in (-1, 1):
    for q in (-1, 1): fix.add(steel, tube(spline([(0, 0, 0), (.008, 0, .014), (.016, 0, .010), (.014, 0, .002)], 14), .0022, 7).move(on("L", NX + s * .305, NZ + q * .24)))

# pockets on the right wall near the window
SM, SB = M.cloth("sock grey", (.27, .26, .24), weave=1700., sheen=.5, fuzz=.4), M.cloth("sock rust", (.24, .10, .065), weave=1700., sheen=.5, fuzz=.4); back = rbox(.80, .66, .006, .003, 2, (8, 8, 1)); soft.add(cot, back.put(seam=0.).move(on("R", .16, .46, .046)), id=.4)
for k, x, y_, mt in (("pocketB", -.22, .04, cot), ("pocketA", .07, .05, cotB), ("pocketC", .29, .02, cot), ("pocketD", -.24, -.28, cotB), ("pocketB", .13, -.29, cot)):
    d = sim(k); Pp = d["P"]; W = on("R", .16, .46, .049) @ move(x, y_); soft.add(mt, shell(Pp, .0014, uv=np.stack([d["u"], d["v"]], -1), seam=np.exp(-np.minimum(d["v"], np.minimum(d["u"], d["u"].max() - d["u"])) / .004)).move(W), id=R.random()); H = Pp[:, -1]; soft.add(strapG if mt is cot else strapB, ribbon(H + (0, -.004, .0012), normals(Pp)[:, -1], .012, .0016, 5).move(W), id=R.random())
W = on("R", .16, .46, .049); put(fix, hairbrush(M.wood("brush wood", axis=2), rubber, M.flat("bristle", (.03, .025, .02))), W @ move(.07, .20, .034) @ turn("z", 82) @ turn("x", 70)); put(soft, sock(SM, SB, 2), W @ move(-.26, .26, .035) @ turn("z", 25) @ turn("x", -80)); put(fix, [(M.paper("roll", None, (.60, .56, .47)), tube(np.array([(0, -.16, 0), (0, .16, 0)]), .017, 24, False)), (M.paper("roll", None), tube(np.array([(0, -.158, 0), (0, .158, 0)]), .0145, 24, False).flip())], W @ move(.30, .22, .025) @ turn("z", -6)); put(fix, pencil((.07, .13, .22)), W @ move(.34, .20, .03) @ turn("x", -90)); put(fix, book(.12, .18, .02, COV[4], 3), W @ move(.13, -.12, .03) @ turn("z", 84) @ turn("x", 6))

def shirt():
    """hangs by its collar from a hook beside the hatch"""
    d = sim("shirt"); P, rest = d["P"][:, 0], d["rest"]; W_ = on("K", 1.165, .565, .004, 4); clothS = M.cloth("shirt", (.30, .385, .42), weave=1500., sheen=.35, dirt=.35, thick=.14); rib_ = M.cloth("shirt collar", (.47, .43, .35), weave=2600., sheen=.3, dirt=.45); H_ = []
    for k in ("f", "fl", "fr", "b", "bl", "br"):
        I = d["g_" + k]; Q = P[I]; n, m = I.shape; i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij"); e = np.minimum(np.minimum(i if k in "fb" else 9 + 0 * i, n - 1 - i), np.minimum(j, m - 1 - j)); H_.append(shell(Q, .0016, uv=np.stack([rest[I][..., 0], rest[I][..., 1]], -1), seam=np.exp(-e / .7) * .35).move(W_))
    obj("shirt", H_, clothS, sub=1); c = P[d["neck"]]; c = np.concatenate([c, c[:1]]); L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); ok = np.concatenate([[True], np.diff(L_) > 1e-4]); c, L_ = c[ok], L_[ok]; t = np.linspace(0, L_[-1], 90); soft.add(rib_, tube(np.stack([np.interp(t, L_, c[:, a]) for a in range(3)], 1), .0058, 8, flat=.55).move(W_), id=.5)
    for k in ("fl", "fr", "f"):                                  # hems: both sleeves and below
        a_, b_ = (d["g_" + k][-1], d["g_b" + k[1:]][-1]); ring = np.concatenate([P[a_], P[b_][::-1], P[a_][:1]]); soft.add(clothS, tube(ring, .0021, 6).move(W_), id=.4, seam=.3)
    fix.add(worn, tube(spline([(0, .02, .0), (0, .02, .016), (0, .004, .024), (0, -.006, .020)], 16), .0036, 8).move(W_)); fix.add(worn, lathe([(.014, 0), (.014, .003, .8), (.0, .004)], 20).move(W_ @ move(0, .02, 0)))

# a small wooden cupboard, a duct, vents, patches
CM = on("R", 1.13, .46, .002); oakC = M.wood("cupboard wood", (.33, .215, .13), (.215, .13, .075)); fix.add(oakC, rbox(.80, .60, .012, .003, 2).move(CM @ move(0, 0, .135)) if False else rbox(.80, .60, .135, .006, 3, (4, 3, 1)).move(CM @ move(0, 0, .0675)), id=.2)
for s in (-1, 1): fix.add(oakC, rbox(.380, .565, .016, .004, 3, (3, 4, 1)).move(CM @ move(s * .194, 0, .143) @ turn("z", R.normal(0, .25))), id=.5 + s * .3); fix.add(brass, lathe([(.004, 0), (.004, .010), (.011, .016, .5), (.011, .021, .8), (0, .024)], 20).move(CM @ move(s * .035, -.02, .151))); [fix.add(brass, rbox(.012, .045, .004, .001).move(CM @ move(s * .386, q * .2, .150))) for q in (-1, 1)]
fix.add(bung, tube(spline(np.array([(-.40, .10, .155), (-.02, .098, .158), (.03, .09, .158), (.40, .10, .155)]), 30), .003, 8).move(CM))
duct = M.cloth("duct cloth", (.40, .385, .33), weave=1500., dirt=.6, sheen=.1); soft.add(duct, hose([(X1 - .12, -.31, Z1 - .12), (X1 - .13, .5, Z1 - .125), (X1 - .12, 1.4, Z1 - .13), (X1 - .13, 2.3, Z1 - .12), (X1 - .12, 2.97, Z1 - .13)], .066))
for y in (.18, .98, 1.92, 2.62): a = np.linspace(0, TAU, 40); C = np.stack([X1 - .125 + .072 * np.cos(a), np.full(40, y), Z1 - .125 + .072 * np.sin(a)], 1); soft.add(strapG, ribbon(C, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), .025, .002, 5), id=R.random())
put(fix, louver(panelC, alu, .42, .26, 9), on("T", mid(0) + .08, .05, .012)); put(fix, louver(panelD, alu, .30, .16, 6), on("B", mid(1), COL[2], .012))
duckt = M.cloth("duct tape", (.23, .235, .235), weave=2400., sheen=0., rough=.48, dirt=.5)
for w, a, b, L, deg in (("L", 1.40, .80, .22, 12), ("L", 1.90, .845, .17, -70), ("T", 1.3, -.42, .26, 78), ("R", 2.0, -.52, .24, 30), ("B", 1.2, -.30, .20, -20), ("K", .20, -.70, .24, 8), ("L", .32, -.35, .26, 82), ("K", .95, .62, .18, 60)): t = np.linspace(-L / 2, L / 2, 14); soft.add(duckt, ribbon(np.stack([t, .0012 * np.sin(t * 30), .0014 + .0005 * np.sin(t * 90)], 1), (0, 0, 1), .050, .0005, 7).move(on(w, a, b, .001, deg)), id=R.random())
for w, a, b, sx, sy, deg in (("L", .92, .20, .17, .12, 1), ("K", .92, -.66, .22, .16, -2), ("R", 1.86, -.70, .20, .14, 2), ("B", .30, .45, .24, .15, 0)):
    m_ = on(w, a, b, .002, deg); fix.add(alu, rbox(sx, sy, .003, .0012, 2).move(m_), id=R.random()); [fix.add(steel, bolt(.0042, .0022).move(m_ @ move(u, v, .0015)), id=R.random()) for u, v in [(x, s * (sy / 2 - .012)) for x in np.linspace(-sx / 2 + .012, sx / 2 - .012, 6) for s in (-1, 1)] + [(s * (sx / 2 - .012), 0.) for s in (-1, 1)]]
d = sim("towel"); soft.add(M.cloth("towel", (.37, .345, .285), (.44, .41, .34), weave=900., sheen=.5, fuzz=.5, thick=.1), shell(d["P"], .003, uv=np.stack([d["u"], d["v"]], -1)).move(on("R", 2.50, .30, .05, -160)), id=.5); shirt()

# corridor: rails, cables, a closed door at its end
a = np.linspace(0, TAU, 40)
handr = [tube(np.array([(HX + sx * .50, 3.3, HZ + sz), (HX + sx * .50, 5.9, HZ + sz)]), .014, 12) for sx, sz in ((-1, -.12), (1, .16))]; [fix.add(rail, h.put(wear=.6), id=.4) for h in handr]; cables([(HX - .42, 3.1, HZ + .42), (HX - .43, 4.5, HZ + .43), (HX - .42, 6.15, HZ + .42)], 6, cab, 7, .02, 60); fix.add(panelD, lathe([(.44, 0, .5), (.44, .03, .9), (.40, .045, .6), (.36, .040), (.12, .052), (.0, .055)], 60).move(mat4((1, 0, 0), (0, 0, 1), (0, -1, 0), (HX - .03, 6.18, HZ + .02))), id=.2); fix.add(worn, tube(np.stack([.13 * np.cos(a), .13 * np.sin(a), np.full(len(a), .10)], 1), .012, 12, False).move(mat4((1, 0, 0), (0, 0, 1), (0, -1, 0), (HX - .03, 6.18, HZ + .02)))); [fix.add(worn, tube(np.array([(0, 0, .09), (.13 * math.cos(t), .13 * math.sin(t), .10)]), .008, 8).move(mat4((1, 0, 0), (0, 0, 1), (0, -1, 0), (HX - .03, 6.18, HZ + .02)))) for t in (.3, 2.4, 4.5)]


# ------------------------------------------------------------------ the front wall: a plate round the window, plates and a pad beside it
rc = rect(0, 0, 1.27, 1.27, .06); room.add(panelW, holed(rc, 0, 0, .523, Y0 + .007, 7).flip(), id=.62); q = np.concatenate([rc, rc[:2]]); room.add(panelW, tube(np.stack([q[:, 0], np.full(len(q), Y0 + .003), q[:, 1]], 1), .0050, 8, False, edge=.9), id=.62)
for u in np.linspace(0, len(rc), 25)[:-1].astype(int): e = rc[u] * (1 - .026 / np.linalg.norm(rc[u])); fix.add(steel if R.random() < .85 else brass, bolt(.006, .003).move(on("F", e[0], e[1], .007) @ turn("z", R.uniform(0, 360))), id=R.random())
for a_, b_, sx, sy, mt in ((-.985, .325, .60, .62, panelW), (-.985, -.325, .60, .62, panelC), (1.03, -.325, .70, .62, panelW), (-.72, .885, .70, .41, panelG), (.03, .885, .76, .41, panelW), (.80, .885, .72, .41, panelC), (-.72, -.885, .70, .41, panelC), (.03, -.885, .76, .41, panelG), (.80, -.885, .72, .41, panelW)): plate("F", a_, b_, sx, sy, mt, h=.004)
padded("F", 1.03, .325, .70, .62, "padE", padS, h=.0215); [room.add(panelC, rbox(sx, sy, .034, .0035, 2).move(on("F", a_, b_, .0135)), id=.3 + .1 * i) for i, (a_, b_, sx, sy) in enumerate(((1.03, .646, .748, .024), (1.03, .004, .748, .024), (.668, .325, .024, .62), (1.392, .325, .024, .62)))]; [fix.add(steel, bolt(.0045, .0025).move(on("F", 1.03 + u, .325 + v, .0305)), id=.5) for u, v in [(k * .118 - .354, s) for k in range(7) for s in (-.321, .321)] + [(s, k * .16 - .16) for k in range(3) for s in (-.362, .362)]]          # the pad sits in a frame
handrail("F", -.80, -.02, .46, 90); handrail("F", .81, -.33, .46, 90); handrail("F", .02, -.735, .60); put(fix, louver(panelD, alu, .30, .17, 6), on("F", -.72, .885, .016))
for a_, b_, L_, deg in ((-.95, .40, .22, 24), (.40, .575, .17, -8)): t = np.linspace(-L_ / 2, L_ / 2, 14); soft.add(duckt, ribbon(np.stack([t, .0012 * np.sin(t * 30), .0014 + .0005 * np.sin(t * 90)], 1), (0, 0, 1), .050, .0005, 7).move(on("F", a_, b_, .0085, deg)), id=R.random())
for a_, b_ in ((-.57, .56), (-.57, .52), (.56, -.57), (.96, -.20), (1.0, -.20), (-.90, -.55)): soft.add(velc, rbox(.030, .028, .0026, .0010, 2).move(on("F", a_, b_, .0085, R.normal(0, 4))), id=R.random())
sheet("note", .15, .20, "F", -.50, -.49, 9, None, (0, .5, 0, 0), 11, hh=.0095)          # an empty sheet, taped where one looks out


# ------------------------------------------------------------------ loose things in the air
PAPER_AT, PEN_AT, SOCK_AT = np.array([-1.075, 1.15, .024]), np.array([-1.12, 1.02, .085]), np.array([.255, 1.62, -.22])
pap = M.paper("scrap", None, (.76, .735, .66)); g = np.random.default_rng(9); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1); t = bpy.context.object; V = np.array([v.co[:] for v in t.data.vertices]); F = np.array([p.vertices[:] for p in t.data.polygons]); bpy.data.objects.remove(t); W_ = V + .16 * np.stack([np.sin(V[:, 1] * 5 + 1), np.sin(V[:, 2] * 4 + 2), np.sin(V[:, 0] * 6)], 1); C_ = g.normal(0, 1, (70, 3)); C_ /= np.linalg.norm(C_, axis=1, keepdims=True); hh = g.uniform(-.20, .16, 70); d_ = 1 - W_ @ C_.T / np.linalg.norm(W_, axis=1, keepdims=True); o_ = np.argsort(d_, 1)[:, :3]; w_ = 1 / (np.take_along_axis(d_, o_, 1) + 1e-3); w_ /= w_.sum(1, keepdims=True); tilt = g.normal(0, .55, (70, 3)); r = 1 + (w_ * (hh[o_] + np.einsum("nki,nki->nk", tilt[o_], V[:, None] - C_[o_]))).sum(1); f2 = np.sort(d_, 1); r -= .10 * np.clip(1 - (f2[:, 1] - f2[:, 0]) / .035, 0, 1) * g.uniform(0, 1, 70)[o_[:, 0]]; obj("crumpled paper", Part(V * r[:, None] * .037 * (1.05, .82, 1.0) + PAPER_AT, None, F), pap, smooth=False, origin=PAPER_AT)
pen = Pile("pencil"); put(pen, pencil((.30, .07, .05)), aim(PEN_AT, (.55, .35, .60))); pen.done(origin=PEN_AT)
sk = Pile("drifting sock"); put(sk, sock(SB, SM, 5, 80), move(*SOCK_AT) @ turn("z", 35) @ turn("y", 40)); sk.done(origin=SOCK_AT)

room.done(); fix.done(); soft.done()
for i in bpy.data.images:
    if i.source == "FILE" and not i.packed_file: i.pack()
c = coll(); tri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) * (4 if any(m.type == "SUBSURF" for m in o.modifiers) else 1) for o in c.objects if o.type == "MESH"); print("CABIN", len(c.objects), "objects", tri, "triangles")
OUT_ = next((a.split("=")[1] for a in sys.argv if a.startswith("out=")), "cabin")          # out=cabin_next writes beside the good one
os.makedirs(f"{ROOT}/assets", exist_ok=True); tmp = f"{ROOT}/assets/_{OUT_}.blend"; bpy.data.libraries.write(tmp, {c}, compress=True); os.replace(tmp, f"{ROOT}/assets/{OUT_}.blend"); print("SAVED", OUT_, os.path.getsize(f"{ROOT}/assets/{OUT_}.blend") / 1e6, "MB")
