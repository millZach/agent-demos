"""bk30_build.py: builds all parts of the two bikes -> lib/bk30.blend      ../blender/blender -b -P bk30_build.py -- [only groups for a quick test]"""
import sys, time, math; sys.path.insert(0, "/root/collie/work"); import bpy, numpy as np
import bk30 as K; from bk30_sdf import *; from bk30 import sa, A0, UU, FF, BB, RA, FA, P_, D_, R_, U_, S_, L_; import bk30_mat as MT
t00 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); PARTS = {}; rng = np.random.default_rng(5); X3 = np.array([1., 0, 0])
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def add(g, m, mat, mud=1., plus=0.):
    PARTS.setdefault(g, []).append((m, mat, mud, plus))
def both(g, m, mat, **k): add(g, m, mat, **k); add(g, mirror(m), mat, **k)
yz = lambda p, x=0.: np.array([x, p[0], p[1]])
STEER = np.stack([X3, FF, UU], 1)          # columns: x, forward, up along the steering axis
def st(m): return place(m, STEER, A0)
def say(*a): print("%6.1f" % (time.time() - t00), *a, flush=True)
# ================================================================= front triangle
v = Vol((-.052, -.345, .295), (.052, .405, .975), .00135)
ST = lambda z: -.154 - (z - .365) * .405
v.sweep([[0, ST(.350), .350, .022, .030], [0, ST(.42), .420, .0185, .0235], [0, ST(.50), .500, .0178, .0185], [0, ST(.60), .600, .0175, .0178], [0, ST(.737), .737, .0180, .0180]], n=2.2)
v.sweep([[0, .3435, .884, .0265, .0230], [0, .308, .816, .0315, .0262], [0, .20, .690, .0335, .0278], [0, .06, .541, .0330, .0290], [0, -.06, .421, .0290, .0320], [0, -.150, .348, .0240, .0360]], n=2.9, k=.016)
v.sweep([[0, .330, .908, .0225, .0215], [0, .23, .866, .0195, .0218], [0, .03, .791, .0162, .0192], [0, -.15, .733, .0150, .0168], [0, ST(.700), .700, .0160, .0165]], n=2.7, k=.018)
v.sweep(np.c_[np.stack([sa(s) for s in np.linspace(.527, .648, 7)]), np.interp(np.linspace(0, 1, 7), [0, .5, 1], [.0300, .0268, .0268])[:, None].repeat(2, 1)], n=2, k=.014)
v.put(*cyl(BB, 0, .0250, .0372), k=.012); v.put(*cyl(yz(P_), 0, .0140, .0185), k=.010); v.sweep([[0, -.168, .372, .015, .017], [0, P_[0], P_[1], .0135, .0165]], n=3, k=.012); v.put(*cyl(yz(R_), 0, .0135, .0235), k=.008)
for q in (-1, 1): v.sweep([[q * .0168, L_[0], L_[1], .0125, .0034], [q * .0175, -.100, .395, .020, .0036]], n=5, k=.008)
PORT = lambda q: [[*sa(.5832, .003, q * .0262), .0064, .0040], [*sa(.5842, -.008, q * .0250), .0062, .0040], [*sa(.5850, -.022, q * .0200), .0045, .0030]]
for q in (-1, 1): v.sweep(PORT(q), n=2, k=.009)          # raised cable ports
def axis_ds(x, y, z): o = [(y - F4(A0[1])) * F4(FF[1]) + (z - F4(A0[2])) * F4(FF[2]), (y - F4(A0[1])) * F4(UU[1]) + (z - F4(A0[2])) * F4(UU[2])]; return np.sqrt(x * x + o[0] ** 2), o[1]
def cut(s0, s1, r): return lambda x, y, z: (lambda q: np.maximum(q[0] - F4(r), np.maximum(F4(s0) - q[1], q[1] - F4(s1))))(axis_ds(x, y, z))
v.put(cut(.45, .535, .042), sa(.49) - .1, sa(.49) + .1, k=.002, op="s"); v.put(cut(.640, .74, .045), sa(.69) - .08, sa(.69) + .08, k=.002, op="s")
v.put(*cyl(BB, 0, .0205, .06), op="s", k=.001); v.put(*cyl(yz(L_), 0, .0045, .03), op="s", k=.001)
sax = np.array([0, -.405, 1]) / np.hypot(1, .405); ztop = np.array([0, ST(.735), .735]); v.put(lambda x, y, z: -((y - F4(ztop[1])) * F4(sax[1]) + (z - F4(ztop[2])) * F4(sax[2])), ztop - .03, ztop + .03, op="s", k=.001)
fr = v.mesh(.0); say("front triangle", len(fr["V"])); add("F", fr, "paint")
for q in (-1, 1):          # ports where the hoses go into the frame: a plate that lies on the head tube, and a rubber collar
    a_ = sa(.5829, .0068, q * .0274); d_ = sa(.5834, .0, q * .0256) - a_; d_ /= np.linalg.norm(d_); w_ = np.cross(UU, d_); w_ /= np.linalg.norm(w_); pt = Vol(a_ - .016, a_ + .016, .0007)
    def plate_(x, y, z): e_ = [(x - F4(a_[0])) * F4(k_[0]) + (y - F4(a_[1])) * F4(k_[1]) + (z - F4(a_[2])) * F4(k_[2]) for k_ in (UU, w_, d_)]; rr_, _ = axis_ds(x, y, z); return smax(smax(rr_ - F4(.0303), (np.sqrt((e_[0] / F4(.0125)) ** 2 + (e_[1] / F4(.0072)) ** 2) - F4(1.)) * F4(.0072), .0010), np.abs(e_[2]) - F4(.0100), .0005)
    pt.put(plate_); add("F", pt.mesh(.0), "plastic", mud=.6); add("F", tube(np.stack([a_ + d_ * .0030, a_ - d_ * .0040, a_ - d_ * .0046, a_ - d_ * .0050]), np.array([.0050, .0046, .0042, .0028]), 20), "rubber", mud=.5)
# rubber guard under the down tube
g = Vol((-.052, -.16, .30), (.052, .09, .56), .0015); g.sweep([[0, .20, .690, .0335, .0278], [0, .06, .541, .0330, .0290], [0, -.06, .421, .0290, .0320], [0, -.150, .348, .0240, .0360]], n=2.9, grow=.0022)
DTa = spline([[0, .20, .690], [0, .06, .541], [0, -.06, .421], [0, -.150, .348]], 40)[::-1]; g.put(lambda x, y, z: (z - np.interp(y[0, :, 0], DTa[:, 1], DTa[:, 2]).astype(F4)[None, :, None]) * F4(.70) + F4(.0035), k=.0030, op="i")
g.put(lambda x, y, z: np.maximum((y * F4(.72) + (z - F4(.541)) * F4(.70)) - F4(.0432 + .010), F4(-.125) - y) + 0 * x, k=.006, op="i")
for q in range(7): c = np.array([0, .045 - q * .021, 0]); c[2] = np.interp(c[1], [-.150, -.06, .06, .20], [.348, .421, .541, .690]) - .030; g.put(*box(c, (.017, .0018, .012), .0012, rx(.80).T), k=.002, op="s")
add("F", g.mesh(.0), "rubber", mud=1.0, plus=.0)
# head set, bottom bracket cups, seat collar, bolts, dropper, saddle
add("F", st(lathe([(.6405, 0), (.6405, .0262), (.6480, .0262), (.6505, .0205), (.6505, 0)][::-1], axis=2)), "black"); add("F", st(lathe([(.5275, .0), (.5275, .0288), (.5355, .0305), (.5355, 0)][::-1], axis=2)), "black")
for q in (-1, 1): m = lathe([(.0365, 0), (.0365, .0228), (.0440, .0228), (.0440, .0205), (.0465, .0195), (.0465, 0)], n=40); m = m if q > 0 else mirror(m); add("F", place(m, t=BB), "black", plus=.25)
for p, r in ((R_, .0095), (P_, .0098)):
    for q in (1, -1): add("F" if p is R_ else "C", bolt(yz(p, q * (.0318 if p is R_ else .0425)), (q, 0, 0), r, .0025, r * .45), "black", plus=.1)
for q in (1, -1): add("F", bolt(yz(L_, q * .0200), (q, 0, 0), .0075, .0035, .0036), "black", plus=.2)
collar = Vol((-.030, ST(.72) - .040, .695), (.030, ST(.72) + .035, .755), .0009); c0 = np.array([0, ST(.726), .726])
def along(x, y, z): w = (y - F4(c0[1])) * F4(sax[1]) + (z - F4(c0[2])) * F4(sax[2]); u = (y - F4(c0[1])) * F4(sax[2]) - (z - F4(c0[2])) * F4(sax[1]); return np.sqrt(x * x + u * u), w, u
collar.put(lambda x, y, z: (lambda q: smax(q[0] - F4(.0212), np.abs(q[1]) - F4(.0078), .002))(along(x, y, z))); bk = c0 - np.array([0, .0235, .0095 * 1.0]); collar.put(*box(bk, (.0085, .0060, .0072), .002, np.stack([X3, [0, sax[2], -sax[1]], sax])), k=.003); collar.put(*box(bk - [0, .003, .001], (.0008, .012, .011), .0004, np.stack([X3, [0, sax[2], -sax[1]], sax])), op="s", k=.0005); add("F", collar.mesh(.0), "black"); add("F", bolt(bk + [.0085, 0, 0], (1, 0, 0), .0038, .003), "raw")
RS = np.stack([X3, np.cross(sax, X3), sax], 1); 
hd = np.array([0, ST(.8395), .8395]); Lp = np.linalg.norm(hd - ztop)
add("F", place(lathe([(-.01, 0), (-.01, .0158), (.0065, .0158), (.0065, .0182), (.0235, .0182), (.0262, .0165), (.0268, .0142), (.0268, 0)][::-1], axis=2, n=56), RS, ztop), "black", mud=.8); add("F", place(lathe([(.02, 0), (.02, .0134), (Lp, .0134), (Lp, 0)][::-1], axis=2, n=56), RS, ztop), "stanchion", mud=.35)
h = Vol((-.036, hd[1] - .035, .815), (.036, hd[1] + .038, .872), .0008); h.put(*cyl(hd, 0, .0118, .0290)); h.sweep([[*(hd - sax * .018), .0140, .0140], [*hd, .0120, .0150]], n=2.4, k=.006)
for q in (-1, 1): h.put(*box(hd + [q * .022, 0, .0088], (.0075, .019, .0042), .0022), k=.003); h.put(*cyl((q * .022, hd[1], .845), 1, .0039, .05), op="s", k=.0008)
h.put(*box(hd + [0, .0, .0040], (.0125, .05, .0012), .0004), op="s", k=.0005); add("F", h.mesh(.0), "black", mud=.8)
for q in (-1, 1): add("F", bolt(hd + [0, q * .0155, .013], (0, 0, 1), .0042, .004), "raw"); add("F", lathe([(hd[2] - .012, 0), (hd[2] - .012, .0028), (hd[2] + .013, .0028), (hd[2] + .013, 0)][::-1], n=12, axis=2, c=(0, hd[1] + q * .0155, 0)), "raw")
for q in (-1, 1): add("F", tube(spline([[q * .006, -.283, .8665], [q * .016, -.302, .8570], [q * .0215, -.330, .8462], [q * .022, -.36, .8450], [q * .0222, -.425, .8450], [q * .026, -.462, .8505], [q * .033, -.494, .8625]], 40), .0037, 14), "raw2", mud=1.); add("F", tube(np.array([[q * .0262, -.464, .8508], [q * .0263, -.466, .8512], [q * .0318, -.489, .8606], [q * .0345, -.500, .8650]]), np.array([.0052, .0068, .0074, .0076]), 18), "plastic", mud=1.)
sd = Vol((-.082, -.545, .835), (.082, -.243, .912), .0012); wy = np.array([-.540, -.527, -.518, -.500, -.475, -.45, -.42, -.39, -.36, -.33, -.30, -.27, -.2585, -.250, -.245]); wv = np.array([.0, .030, .046, .062, .0705, .0705, .0625, .0490, .0370, .0290, .0240, .0215, .0185, .010, 0])
def seat(x, y, z, grow=0., drop=0.):
    yy = y[0, :, 0]; w = np.interp(yy, wy, wv).astype(F4)[None, :, None] - F4(grow); zt = np.interp(yy, [-.54, -.50, -.46, -.44, -.40, -.34, -.28, -.25], [.9030, .8950, .8892, .8870, .8822, .8800, .8795, .8650]).astype(F4)[None, :, None]; zb = np.interp(yy, [-.54, -.50, -.44, -.38, -.30, -.25], [.8765, .8675, .8615, .8630, .8580, .8500]).astype(F4)[None, :, None]
    q = np.abs(x) / np.maximum(w, F4(.004)); zt = zt - F4(.0085) * np.minimum(q, 1.4) ** 2.2 - F4(.0042) * np.exp(-(x / F4(.0085)) ** 2) * sst(-.255, -.30, y) - F4(drop); return zt, zb, w
def sadd(x, y, z): zt, zb, w = seat(x, y, z); return smax(smax((np.abs(x) - w) * F4(.9), z - zt, .017), zb - z, .006)
def under(x, y, z): zt, zb, w = seat(x, y, z, .0085, .019); return np.maximum((np.abs(x) - w) * F4(.9), z - zt)
sd.put(sadd); sd.put(under, op="s", k=.004)
for q in (-1, 1): sd.sweep([[q * x_, y_, z_, .0011, .0011] for x_, y_, z_ in ((.030, -.533, .8985), (.047, -.505, .8900), (.050, -.47, .8820), (.041, -.42, .8765), (.024, -.36, .8750), (.0165, -.30, .8758), (.0135, -.262, .8670))], n=2, op="s", k=.0018, m=40)          # seams of the cover
s_ = sd.mesh(.0); low = s_["V"][:, 2] < seat(s_["V"][:, 0][:, None, None], np.array([0.])[None, :, None], 0)[0].min() - 1; add("F", s_, "saddle", mud=1.1); say("saddle", len(s_["V"]))
pl = Vol((-.075, -.54, .845), (.075, -.25, .885), .0015); pl.put(lambda x, y, z: (lambda q: smax((np.abs(x) - q[2]) * F4(.9), np.abs(z - (q[0] - F4(.0215)) - F4(.0)) - F4(.0016), .002))(seat(x, y, z, .0065))); pl.put(lambda x, y, z: y + F4(.282) + 0 * x + 0 * z, op="i", k=.002); 
add("F", pl.mesh(.02), "plastic", mud=1.2)
for w in (.030, -.034): c = np.array([0, .105 + w, 0]); c[2] = np.interp(c[1], [.06, .20], [.541, .690]); add("F", bolt(c + np.array([0, -.728, .685]) * .0332, (0, -.728, .685), .0045, .0030), "black")
# ================================================================= rear end
c = Vol((-.0945, -.640, .325), (.0945, -.170, .435), .0014); CS = [(.0310, P_[0] + .002, .3955, .0125, .0060), (.0385, -.228, .3870, .0125, .0058), (.0432, -.262, .3775, .0125, .0062), (.0505, -.320, .3700, .0120, .0072), (.0600, -.400, .3665, .0115, .0085), (.0715, -.500, .3655, .0120, .0085), (.0790, -.560, .3655, .0135, .0065), (.0800, -.592, .3650, .0150, .0058)]
for q in (-1, 1):
    c.sweep([[q * a[0], *a[1:]] for a in CS], n=2.8, m=30); c.put(*cyl((q * .0308, *P_), 0, .0138, .0105), k=.006); c.put(*cyl((q * .0805, *RA[1:]), 0, .0152, .0070), k=.006); c.put(*cyl((q * .0772, *D_), 0, .0098, .0032), k=.004); c.sweep([[q * .0775, -.597, .372, .013, .0030], [q * .0772, *D_, .0085, .0028]], n=4, k=.005)
c.sweep([[-.0290, -.2165, .392, .010, .0045], [0, -.2145, .394, .010, .0045], [.0290, -.2165, .392, .010, .0045]], side=(0, 1, 0), n=3, k=.006)
c.sweep([[.0845, -.600, .358, .010, .0030], [.0850, -.606, .338, .009, .0030]], n=4, k=.003)          # derailleur hanger
for y_, z_ in ((-.553, .392), (-.508, .390)): c.sweep([[-.0700, y_, .375, .0070, .0055], [-.0665, y_ + .004, z_, .0065, .0055]], n=3, k=.005)          # brake mounts
add("C", c.mesh(.0), "paint"); say("chain stays")
gd = Vol((.028, -.50, .355), (.080, -.225, .400), .0014)          # ribbed rubber guard on the right chain stay
gd.sweep([list(a) for a in CS[1:6]], n=2.8, m=30, grow=.0020); gd.put(lambda x, y, z: np.maximum(np.maximum(F4(-.470) - y, y - F4(-.236)), F4(.372) - z + 0 * x), k=.002, op="i")
for i in range(12): y_ = -.250 - .0185 * i; x_ = np.interp(-y_, [.228, .262, .32, .4, .5], [.0385, .0432, .0505, .060, .0715]); z_ = np.interp(-y_, [.228, .262, .32, .4, .5], [.3870, .3775, .370, .3665, .3655]) + .0140; gd.put(*box((x_, y_, z_), (.0070, .0055, .0028), .0018), k=.0015)
add("C", gd.mesh(.0), "rubber", mud=1.2, plus=.15)
add("C", place(lathe([(-.0925, 0), (-.0925, .0105), (-.0875, .0118), (-.0860, .0118), (-.0860, .0070), (.0860, .0070), (.0860, .0105), (.0895, .0105), (.0910, .0090), (.0910, .0042), (.0850, .0040), (.0850, 0)][::-1], n=32), t=RA), "black", plus=.2)
sv = Vol((-.096, -.612, .385), (.096, -.335, .645), .0014)
for q in (-1, 1):
    sv.sweep([[q * .0842, *D_, .0095, .0042], [q * .0815, -.560, .4300, .0098, .0062], [q * .0735, -.490, .4990, .0095, .0070], [q * .0610, -.420, .5660, .0095, .0066], [q * .0525, -.372, .6100, .0100, .0052], [q * .0515, *U_, .0110, .0042]], n=2.7, m=30); sv.put(*cyl((q * .0842, *D_), 0, .0112, .0046), k=.004); sv.put(*cyl((q * .0515, *U_), 0, .0122, .0046), k=.004)
add("S", sv.mesh(.0), "paint")
for q in (1, -1): add("S", bolt((q * .0888, *D_), (q, 0, 0), .0075, .0022, .0034), "black", plus=.2); add("S", bolt((q * .0561, *U_), (q, 0, 0), .0085, .0024, .0040), "black", plus=.1)
k = Vol((-.052, -.372, .580), (.052, -.168, .655), .0010)
for q in (-1, 1):
    k.sweep([[q * .0276, *R_, .0135, .0036], [q * .0350, -.298, .6170, .0095, .0040], [q * .0428, *U_, .0110, .0034]], n=4, m=16); k.sweep([[q * .0276, *R_, .0130, .0036], [q * .0215, -.207, .607, .0105, .0036], [q * .0168, *S_, .0110, .0032]], n=4, m=12, k=.004); k.put(*cyl((q * .0282, *R_), 0, .0155, .0036), k=.003); k.put(*cyl((q * .0425, *U_), 0, .0122, .0036), k=.003); k.put(*cyl((q * .0170, *S_), 0, .0118, .0036), k=.003)
k.sweep([[-.034, -.2870, .6135, .0070, .0072], [0, -.2855, .6130, .0060, .0062], [.034, -.2870, .6135, .0070, .0072]], side=(0, 1, 0), n=2.5, k=.007)
for q in (-1, 1): k.put(*box((q * .0405, -.272, .612), (.006, .012, .0042), .003), op="s", k=.002)
add("K", k.mesh(.0), "paint", mud=1.); 
for q in (1, -1): add("K", bolt((q * .0205, *S_), (q, 0, 0), .0070, .0026, .0034), "black")
# shock: own axis along z, built standing, then turned into the line S -> L
sdv = np.array([0, *(L_ - S_)]); sdl = np.linalg.norm(sdv); sdv /= sdl; RK = np.stack([X3, np.cross(-sdv, X3), -sdv], 1); S3, L3 = yz(S_), yz(L_)
def shk(g_, m, mat, o, **q): add(g_, place(m, RK, o), mat, **q)
shk("U", lathe([(.0115, .0), (.0115, .009), (-.0115, .009), (-.0115, 0)][::1], axis=0, n=28), "raw", S3); shk("U", lathe([(-.006, 0), (-.006, .0150), (-.012, .0200), (-.024, .0212), (-.026, .0225), (-.034, .0225), (-.0355, .0212), (-.112, .0212), (-.1135, .0226), (-.129, .0226), (-.1320, .0205), (-.1320, 0)], axis=2, n=56), "black", S3, mud=.9); shk("U", lathe([(-.060, 0), (-.060, .02135), (-.090, .02135), (-.090, 0)], axis=2, n=56), "decal", S3, mud=.9)
shk("U", bolt((.0150, -.013, -.0175), (1, -.6, 0), .0055, .010, .0022), "black", S3)
shk("V", lathe([(.0115, 0), (.0115, .0095), (-.0115, .0095), (-.0115, 0)], axis=0, n=28), "raw", L3); shk("V", lathe([(.1000, 0), (.1000, .0128), (.0280, .0128), (.0280, .0202), (.0260, .0212), (.0140, .0212), (.0085, .0150), (.0060, 0)], axis=2, n=56), "stanchion", L3, mud=.7); shk("V", lathe([(.0230, 0), (.0230, .0220), (.0185, .0220), (.0185, 0)], axis=2, n=40), "redano", L3)
# rear brake caliper + hose, derailleur
def caliper(slot=.0014):
    c = Vol((-.024, -.046, -.024), (.024, .046, .026), .0008); c.put(*box((0, 0, 0), (.0165, .0300, .0155), .0050)); c.put(*cyl((.0145, 0, -.002), 0, .0135, .0050, .0015), k=.004); c.put(*cyl((-.0145, 0, -.002), 0, .0135, .0050, .0015), k=.004); c.sweep([[0, -.026, .006, .009, .008], [0, .030, .006, .009, .008]], side=(0, 0, 1), n=3, k=.006)
    for q in (-1, 1): c.put(*cyl((0, q * .0365, -.004), 2, .0072, .0075, .001), k=.006)
    c.put(*box((0, 0, -.012), (.0024, .05, .020), .0005), op="s", k=.001); c.put(*box((0, 0, .012), (.0065, .0135, .012), .002), op="s", k=.002); ms = [(c.mesh(.0), "black")]
    fin = [box((q * .0040, 0, .0105), (.0018, .0125, .0080), .0006) for q in (-1, 1)]; f = Vol((-.008, -.016, -.0), (.008, .016, .022), .0006); [f.put(*b) for b in fin]; ms.append((f.mesh(.02), "raw2"))
    ms += [(bolt((0, q * .0365, .0035), (0, 0, 1), .0048, .0050), "raw2") for q in (-1, 1)] + [(bolt((.0192, 0, -.002), (1, 0, 0), .0085, .0012, .0030), "steel"), (lathe([(-.0295, 0), (-.0295, .0052), (-.0380, .0052), (-.0380, 0)], axis=1, n=20, c=(.010, 0, .010)), "raw2")]; return ms
def rot3(x, y, z): return np.stack([np.array(x, float), np.array(y, float), np.array(z, float)], 1)
ang = math.radians(40); rd = np.array([0, math.cos(ang), math.sin(ang)]); tg = np.array([0, -math.sin(ang), math.cos(ang)])
for m, mt in caliper(): add("C", place(m, rot3(X3, -tg * 1., rd) if np.linalg.det(rot3(X3, -tg, rd)) > 0 else rot3(X3, tg, rd), RA + [-.0585, 0, 0] + rd * .083), mt, plus=.15)
add("C", tube(spline([[-.0400, -.238, .408], [-.0470, -.29, .3890], [-.0590, -.36, .3830], [-.0690, -.44, .3830], [-.0740, -.490, .3950], [-.0720, -.512, .4180], [-.0650, -.522, .4300]], 50), .0025, 10), "hose", plus=.15)
XC = K.X_COG; add("C", bolt((.0905, -.607, .336), (1, 0, 0), .0080, .0040, .0034), "black", plus=.2)
dr = Vol((.034, -.650, .235), (.116, -.535, .362), .0008); dr.put(*cyl((.0905, -.607, .336), 0, .0125, .0045, .0012)); dr.sweep([[.0945, -.607, .336, .0110, .0050], [.0985, -.613, .315, .0115, .0055]], n=3.5, k=.003); dr.put(*cyl((.0975, -.613, .312), 0, .0098, .0090, .0012), k=.002)
dr.sweep([[.0885, -.613, .311, .0060, .0026], [.0790, -.581, .270, .0060, .0026]], n=4, k=.001); dr.put(*cyl((.0815, K.PU_[0], K.PU_[1] - .003), 0, .0185, .0115, .0022), k=.002); dr.sweep([[.0880, -.591, .272, .009, .008], [.0815, -.579, .280, .011, .009]], n=3, k=.003); dr.sweep([[.1015, -.622, .318, .006, .0045], [.1000, -.638, .328, .0055, .0045]], n=2.5, k=.003)
add("C", dr.mesh(.0), "black", mud=.62)
dl_ = Vol((.080, -.632, .245), (.116, -.560, .335), .0008); dl_.sweep([[.1065, -.6135, .3130, .0100, .0026], [.1035, -.599, .2920, .0090, .0026], [.0960, -.583, .2680, .0095, .0026]], n=4.5); dl_.put(*cyl((.1062, -.6135, .3130), 0, .0108, .0030, .001), k=.002); dl_.put(*cyl((.0960, -.583, .2680), 0, .0100, .0030, .001), k=.002); dl_.sweep([[.1040, -.6055, .3015, .0042, .010], [.0995, -.5915, .2800, .0042, .010]], n=3, op="s", k=.0012); add("C", dl_.mesh(.0), "raw2", mud=.55)
add("C", bolt((.0940, K.PU_[0], K.PU_[1] - .003), (1, 0, 0), .0130, .0018, .0040), "raw2", mud=.5); add("C", bolt((.1060, -.613, .312), (1, 0, 0), .0045, .0020), "raw2")
add("C", tube(spline([[.0785, -.545, .372], [.0880, -.590, .388], [.0975, -.640, .388], [.1015, -.672, .362], [.1010, -.664, .336], [.1000, -.640, .3285]], 50), .0023, 10), "hose", plus=.15); add("C", lathe([(.0, 0), (.0, .0030), (.012, .0030), (.012, 0)][::-1], n=16, axis=1, c=(.1000, -.6480, .3290)), "raw2")
cg = Vol((-.0125, -.022, -.128), (.0125, .022, .020), .0008)          # cage with its two pulleys, hanging down from the upper pulley
def plate(x, y, z, x0, holes=True):
    a = np.sqrt(y * y + z * z) - F4(.0125); b = np.sqrt(y * y + (z + F4(K.CAGE)) ** 2) - F4(.0125); t = np.clip(-z / F4(K.CAGE), 0, 1); d = np.sqrt((y - F4(.0035) * np.sin(t * np.pi)) ** 2 + (z + t * F4(K.CAGE)) ** 2) - F4(.0095); d = smin(smin(a, d, .006), b, .006)
    w = np.sqrt((y - F4(.0035)) ** 2 + (z + np.clip(-z, F4(.030), F4(K.CAGE - .030))) ** 2) - F4(.0045); d = smax(d, -w, .002) if holes else d; return smax(d, np.abs(x - F4(x0)) - F4(.0012), .001)
cg.put(lambda x, y, z: plate(x, y, z, .0078)); cg.put(lambda x, y, z: plate(x, y, z, -.0078)); add("G", place(cg.mesh(.02), t=(XC, *K.PU_)), "raw2", mud=.8)
for T_, z_ in ((K.T_U, 0.), (K.T_L, -K.CAGE)):
    f2, rp = gear2d(T_, top=.0026); gv = Vol((-.0016, -rp - .006, -rp - .006), (.0016, rp + .006, rp + .006), (.0008, .0006, .0006)); gv.put(lambda x, y, z: smax(f2(np.sqrt(y * y + z * z), np.arctan2(z, y)) + 0 * x, np.abs(x) - F4(.0011), .0006)); add("G", place(gv.mesh(.03), t=(XC, K.PU_[0], K.PU_[1] + z_)), "plastic")
    for q in (1, -1): add("G", bolt((XC + q * .0090, K.PU_[0], K.PU_[1] + z_), (q, 0, 0), .0050, .0022), "raw2", plus=.1)
say("rear end")
def crisp(m):
    """stamped sheet: flat faces and a square edge"""
    N = m["N"]; f = np.abs(N[:, :1]) > .55; e = N * [0, 1, 1]; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9; return dict(m, N=np.where(f, np.sign(N[:, :1]) * [[1., 0, 0]], e * .97 + np.sign(N[:, :1]) * [[.24, 0, 0]]))
# ================================================================= cranks, ring, pedals, cassette
cr = Vol((.040, -.028, -.030), (.084, .190, .030), .0010); cr.sweep([[.0715, 0, 0, .0200, .0065], [.0725, .040, 0, .0155, .0072], [.0735, .10, 0, .0135, .0066], [.0735, .150, 0, .0140, .0062], [.0732, .170, 0, .0150, .0062]], n=3.4); cr.put(*cyl((.0675, 0, 0), 0, .0215, .0120, .002), k=.006); cr.put(*cyl((.0730, .170, 0), 0, .0155, .0068, .0015), k=.004); cr.sweep([[.0815, .034, 0, .0062, .0030], [.0820, .138, 0, .0050, .0030]], n=3, op="s", k=.003)
arm = cr.mesh(.0); add("R", arm, "crank", plus=.12); add("R", place(arm, np.diag([-1., -1, 1])), "crank", plus=.12)
for q in (1, -1): add("R", bolt((q * .0795, 0, 0), (q, 0, 0), .0140, .0025, .0048), "black"); add("R", bolt((q * .0795, q * .170, 0), (q, 0, 0), .0062, .0008, .0040), "steel")
add("R", lathe([(.062, 0), (.062, .0145), (-.062, .0145), (-.062, 0)][::1], n=32), "steel")
f2, rp = gear2d(K.T_RING); gv = Vol((-.0022, -.075, -.075), (.0022, .075, .075), (.0008, .0006, .0006))
def ring(x, y, z):
    r = np.sqrt(y * y + z * z); th = np.arctan2(z, y); d = f2(r, th); a = np.abs((th * 4 / 2 / np.pi + .5) % 1 - .5) * 2 * np.pi / 4 * r; w = np.maximum(np.maximum(F4(.0265) - r, r - F4(.0525)), F4(.0085) + (F4(.05) - r) * F4(.12) - a); d = smax(d, -w, .004); return smax(d + 0 * x, np.abs(x) - F4(.0012), .0006)
gv.put(ring); add("R", place(gv.mesh(.03), t=(K.X_RING, 0, 0)), "ring", plus=.2)
add("R", lathe([(.0545, 0), (.0545, .0270), (.0500, .0270), (.0500, 0)][::1], n=40), "black")
pd = Vol((-.054, -.054, -.013), (.054, .054, .013), .0011)
def ped(x, y, z):
    t = F4(.0072) + F4(.0026) * (np.abs(y) / F4(.05)) ** 2; o = smax((np.abs(x) ** 5 + np.abs(y) ** 5) ** F4(.2) - F4(.0500), np.abs(z) - t, .003); return o
pd.put(ped)
for a in (-1, 1):
    pd.put(*box((-.0215, a * .0275, 0), (.0190, .0140, .03), .005), op="s", k=.002); pd.put(*box((.0235, a * .0275, 0), (.0170, .0140, .03), .005), op="s", k=.002)
pd.put(*cyl((0, 0, 0), 0, .0100, .0480, .002), k=.004); pdm = pd.mesh(.0); pins = [(a * x_, y_) for a in (-1, 1) for x_, y_ in ((.0445, -.040), (.0445, -.014), (.0445, .014), (.0445, .040), (.022, .0455), (.022, -.0455))] + [(0, .0455), (0, -.0455)]
for g_, q in (("PR", 1), ("PL", -1)):
    add(g_, pdm, "pedal", plus=.18); add(g_, lathe([(-.0400, 0), (-.0400, .0070), (-.0560, .0070), (-.0565, 0)], n=20) if q > 0 else mirror(lathe([(-.0400, 0), (-.0400, .0070), (-.0560, .0070), (-.0565, 0)], n=20)), "steel", plus=.1)
    for x_, y_ in pins:
        for a in (1, -1): h0 = .0072 + .0026 * (abs(y_) / .05) ** 2 - .001; m = lathe([(h0, 0), (h0, .0021), (.0118, .0021), (.0125, .0015), (.0125, 0)][::-1], n=10, axis=2, c=(x_, y_, 0)); add(g_, m if a > 0 else place(m, np.diag([1., 1, -1])), "raw2", mud=1.5 if (int(x_ * 1e4) * 7 + int(y_ * 1e4) * 3 + a) % 5 < 2 else .7)
for i, T_ in enumerate((10, 12, 14, 16, 18, 21, 24, 28, 33, 39, 45, 51)):
    f2, rp = gear2d(T_); x0 = .0665 - 3.6e-3 * i; gv = Vol((-.0016, -rp - .006, -rp - .006), (.0016, rp + .006, rp + .006), (.0010, .0008, .0008)); arms = 6 if T_ > 30 else 5
    def cog(x, y, z):
        r = np.sqrt(y * y + z * z); th = np.arctan2(z, y); d = f2(r, th)
        if T_ > 24: a = np.abs(((th + r * F4(7.)) * arms / 2 / np.pi + .5 + .13 * i) % 1 - .5) * 2 * np.pi / arms * r; d = smax(d, -np.maximum(np.maximum(F4(max(.030, rp - .032)) - r, r - F4(rp - .0080)), F4(.0085) - a), .003)
        else: d = np.maximum(d, F4(.0165) - r)
        return smax(d + 0 * x, np.abs(x) - F4(.0010), .0005)
    gv.put(cog); add("Q", place(crisp(gv.mesh(.03)), t=(x0, 0, 0)), "cog", plus=.0)
add("Q", lathe([(.0690, 0), (.0690, .0135), (.0670, .0150), (.0655, .0165), (.0290, .0290), (.0250, .0290), (.0250, 0)][::1], n=40), "black")
say("drive", len(PARTS["Q"]))
# ================================================================= wheels
def lathe_x(p, **q): return lathe(np.array(p)[::-1] if p[0][0] < p[-1][0] else p, **q)
def wheel(g_, fl, disc_x, end, cass):
    rim = [(-.0150, .3185), (-.0150, .3130), (.0150, .3130), (.0150, .3185), (.0177, .3185), (.0177, .3090), (.0160, .3010), (.0095, .2948), (-.0095, .2948), (-.0160, .3010), (-.0177, .3090), (-.0177, .3185), (-.0150, .3185)]; m = lathe(rim, n=160)
    if (m["N"][:, 1:] * m["V"][:, 1:])[np.abs(np.hypot(m["V"][:, 1], m["V"][:, 2]) - .2948) < 1e-5].sum() > 0: m = dict(m, N=-m["N"], Q=m["Q"][:, ::-1])
    add(g_, m, "rim", mud=0, plus=.42); n = 32; fr = .0285 if g_ == "W1" else .0300; sp, ni = [], []
    for i in range(n):
        side = 1 if i % 2 else -1; lead = 1 if (i // 2) % 2 else -1; th = 2 * np.pi * (i + .5) / n; hb = th + lead * math.radians(67.5); x0 = fl[1] if side > 0 else fl[0]; x0 += lead * .0018; a = np.array([x0, fr * math.cos(hb), fr * math.sin(hb)]); b = np.array([side * .0025, .2965 * math.cos(th), .2965 * math.sin(th)]); sp.append(tube(np.stack([a, a + (b - a) * .5, b]), .00105, 6)); d = (b - a) / np.linalg.norm(b - a); ni.append(tube(np.stack([b - d * .0115, b - d * .0112, b + d * .002]), np.array([.0014, .0021, .0022]), 8))
    add(g_, join(sp), "spoke", mud=0, plus=.30); add(g_, join(ni), "raw", mud=0, plus=.35); th = 0.; add(g_, tube(np.array([[0, .262, 0], [0, .2625, 0], [0, .271, 0], [0, .2712, 0], [0, .296, 0]]), np.array([.0022, .0028, .0028, .0030, .0030]), 12, side=(1, 0, 0)), "black", mud=0, plus=.2)
    r0 = .0125; hub = [(-end, r0 * .8), (-end + .004, r0), (fl[0] - .0060, r0 + .001), (fl[0] - .0050, .0235 if disc_x else r0 + .003), (fl[0] - .0020, .0335), (fl[0] + .0020, .0335), (fl[0] + .0060, .0185), (fl[0] + .016, .0150), (fl[1] - .016, .0150), (fl[1] - .0060, .0190), (fl[1] - .0020, .0335), (fl[1] + .0020, .0335), (fl[1] + .0050, .020), (end - .004, r0), (end, r0 * .8)]; m = lathe(hub[::-1], n=48); add(g_, m, "black", mud=0, plus=.35)
    f = Vol((-.0014, -.093, -.093), (.0014, .093, .093), (.0007, .0006, .0006))
    def disc(x, y, z):
        r = np.sqrt(y * y + z * z); th = np.arctan2(z, y); band = np.maximum(F4(.0735) - r, r - F4(.0895) - F4(.0009) * np.cos(th * 12)); hub_ = np.maximum(r - F4(.0265), F4(.0165) - r); a = np.abs(((th - (r - F4(.02)) * F4(11.)) * 6 / 2 / np.pi + .5) % 1 - .5) * 2 * np.pi / 6 * r; arm_ = np.maximum(np.maximum(a - F4(.0042), r - F4(.078)), F4(.022) - r); d = smin(smin(band, arm_, .006), hub_, .006)
        for kk, (rr, sz, ph) in enumerate(((.0775, .0021, 0.), (.0818, .0023, .333), (.0860, .0021, .666))): c_ = (((th * 24 / 2 / np.pi) + ph + .5) % 1 - .5) * 2 * np.pi / 24 * F4(rr); d = smax(d, F4(sz) - np.sqrt((c_ * F4(.62)) ** 2 + (r - F4(rr)) ** 2), .0008)
        return np.maximum(d + 0 * x, np.abs(x) - F4(.0009))
    f.put(disc); add(g_, place(f.mesh(.02), t=(disc_x, 0, 0)), "disc", mud=0, plus=.08)
    for i in range(6): t_ = 2 * np.pi * i / 6 + .3; add(g_, bolt((disc_x - .0010, .0220 * math.cos(t_), .0220 * math.sin(t_)), (-1, 0, 0), .0045, .0022), "raw", mud=0, plus=.1)
wheel("W1", (-.0265, .0350), -.0395, .0545, False); wheel("W2", (-.0365, .0200), -.0585, .0735, True); say("wheels")
def tyre():
    N, q = 76, 36; nu = N * q; al = np.r_[np.linspace(-math.radians(142), -math.radians(80), 16, endpoint=False), np.linspace(-math.radians(80), math.radians(80), 125), np.linspace(math.radians(142), math.radians(80), 16, endpoint=False)[::-1]]; nv = len(al); w = sst(math.radians(95), math.radians(135), np.abs(al)); x = .0290 * np.sin(al); x = x * (1 - w) + np.sign(al) * .0150 * w; r = .3335 + .0270 * np.cos(al); n2 = np.stack([np.gradient(r), -np.gradient(x)], 1); n2 = -n2 if n2[nv // 2, 1] > 0 else n2; n2 = np.stack([-n2[:, 0], -n2[:, 1]], 1); n2 /= np.linalg.norm(n2, axis=1)[:, None]; n2 = n2 * np.sign(n2[nv // 2, 1])
    c = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(r)))]; c -= c[nv // 2]; u = np.arange(nu) / nu; s = u * N * 30.2; C, Sg = np.meshgrid(c * 1000, s, indexing="xy"); H = np.zeros((nu, nv)); g_ = np.random.default_rng(12)          # millimetres from here
    def knob(sc, cc, hs, hc, hh, rot=0., ramp=0., sipe=0.):
        j = np.arange(N); s0 = (j + sc) * 30.2; best = np.zeros((nu, nv)); ds = (Sg - sc * 30.2 + 15.1) % 30.2 - 15.1; idx = np.floor((Sg - sc * 30.2 + 15.1) / 30.2).astype(int) % N; wob = g_.normal(0, 1, (N, 5)); hc_ = hc * (1 + .05 * wob[idx, 0]); hs_ = hs * (1 + .05 * wob[idx, 1]); dc = C - cc - .25 * wob[idx, 2]; a = rot + .035 * wob[idx, 3]; e = ds * np.cos(a) + dc * np.sin(a); f = -ds * np.sin(a) + dc * np.cos(a)
        qx, qy = np.abs(e) - hs_, np.abs(f) - hc_; d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0); h = hh * (1 + .07 * wob[idx, 4]) * (1 - ramp * np.clip(e / hs_, -1, 1) * .5) * sst(.75, -.35, d); h = h - (sipe * sst(.55, .25, np.abs(e)) * sst(.2, -.6, d) if sipe else 0) - .35 * sst(-1.6, 0, d) * (h > .5); np.maximum(H, h, out=H)
    for q_ in (-1, 1):
        knob(.25, q_ * 5.5, 4.6, 4.0, 3.9, 0, .25, 1.4); knob(.75, q_ * 7.0, 3.7, 4.3, 4.0, q_ * .12, .2, 1.4); knob(.02 if q_ > 0 else .5, q_ * 15.0, 3.6, 3.1, 4.1, q_ * .15, .15); knob(.27, q_ * 24.3, 5.6, 4.4, 4.7, q_ * .06, 0, 1.6); knob(.77, q_ * 24.9, 4.4, 3.7, 4.6, -q_ * .10, 0, 1.6); knob(.77, q_ * 19.6, 1.9, 2.6, 3.2)
    def noise(cu, cv, seed):
        G = np.random.default_rng(seed).normal(0, 1, (cu, cv + 3)); a = u * cu; i = np.floor(a).astype(int); f = a - i; f = f * f * (3 - 2 * f); b = np.linspace(0, cv, nv); k_ = np.minimum(np.floor(b).astype(int), cv); h_ = b - k_; h_ = h_ * h_ * (3 - 2 * h_); A = G[i % cu] * (1 - f)[:, None] + G[(i + 1) % cu] * f[:, None]; return A[:, k_] * (1 - h_) + A[:, k_ + 1] * h_
    n = .55 * noise(24, 5, 1) + .5 * noise(90, 12, 2) + .4 * noise(300, 30, 3) + .28 * noise(900, 70, 4); fine = .6 * noise(1300, 90, 5) + .4 * noise(700, 55, 6); ac = np.abs(C); inn = sst(33, 27, ac); lev = (1.9 + .85 * n - .5 * sst(9, 0, ac)) * inn + .25 * fine * inn; side = sst(27, 33, ac) * sst(54, 40, ac); lev += side * (sst(.55, 1.5, .8 * n + .5 * fine) * 1.3); lev = np.maximum(lev, 0)
    kk = .8; h_ = np.maximum(kk - np.abs(H - lev), 0) / kk; Z = np.maximum(H, lev) + h_ * h_ * kk * .25; cov = sst(-.45, .35, lev - H + .28 * fine) * np.maximum(inn, sst(.02, .25, lev)); top = sst(.8, 2.2, H - lev) * .0 + sst(.1, 1.2, .6 * n + .8 * fine) * .6; mud = np.clip(np.maximum(cov, top * inn) + side * .34 + side * .25 * n, 0, 1); Z += .06 * fine
    R = np.stack([x[None] + n2[None, :, 0] * Z / 1000, r[None] + n2[None, :, 1] * Z / 1000], -1); th = 2 * np.pi * u; V = np.stack([R[..., 0], R[..., 1] * np.cos(th)[:, None], R[..., 1] * np.sin(th)[:, None]], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nu), np.arange(nv - 1), indexing="ij"); i, j = i.ravel(), j.ravel(); i2 = (i + 1) % nu; Q = np.stack([i * nv + j, i * nv + j + 1, i2 * nv + j + 1, i2 * nv + j], 1); N_ = fnormals(V, _E_(), Q)
    if (N_[:, 1:] * V[:, 1:]).sum() < 0: Q = Q[:, ::-1]; N_ = -N_
    say("tyre", len(V), "outside radius %.4f half width %.4f" % (np.hypot(V[:, 1], V[:, 2]).max(), np.abs(V[:, 0]).max())); return dict(V=V, T=_E_(), Q=Q, N=N_, cav=np.zeros(len(V))), mud.ravel()
_E_ = lambda: np.zeros((0, 3), np.int64); TY = tyre()
# ================================================================= fork, bar, controls (own axes: x, forward, up along the steering axis)
c = Vol((-.095, -.034, .472), (.095, .064, .532), .0011); c.put(*cyl((0, 0, .5130), 2, .0230, .0140, .003))
for q in (-1, 1): c.put(*cyl((q * .0655, .034, .5015), 2, .0222, .0180, .0050), k=.012); c.sweep([[0, .003, .5075, .0185, .0245], [q * .028, .014, .5065, .0180, .0235], [q * .0655, .034, .5020, .0150, .0190]], side=(0, 1, 0), n=2.8, k=.018)
add("T", st(c.mesh(.0)), "black", plus=.05)
for q in (-1, 1): add("T", st(lathe([(.300, 0), (.300, .0175), (.5165, .0175), (.5165, 0)][::-1], axis=2, n=64, c=(q * .0655, .034, 0))), "stanchion", mud=.45); add("T", st(lathe([(.5160, 0), (.5160, .0192), (.5215, .0190), (.5232, .0172), (.5232, .0085), (.5258, .0080), (.5266, .0066), (.5266, 0)][::-1] if q < 0 else [(.5160, 0), (.5160, .0192), (.5210, .0190), (.5222, .0168), (.5258, .0158), (.5272, .0140), (.5272, 0)][::-1], axis=2, n=40, c=(q * .0655, .034, 0))), "black" if q < 0 else "raw2")
add("T", st(lathe([(.640, 0), (.6500, .0177), (.6572, .0177), (.6572, 0)][::-1], axis=2, n=48)), "black"); add("T", st(lathe([(.6968, 0), (.6968, .0180), (.7010, .0180), (.7028, .0160), (.7028, 0)][::-1], axis=2, n=48)), "black"); add("T", st(bolt((0, 0, .7024), (0, 0, 1), .0055, .0022)), "raw")
sm = Vol((-.030, -.030, .648), (.030, .082, .708), .0008); sm.put(*cyl((0, 0, .677), 2, .0208, .0200, .002)); sm.put(*cyl((0, .050, .677), 0, .0248, .0230, .002), k=.006); sm.sweep([[0, .0, .677, .0170, .0185], [0, .025, .677, .0150, .0170], [0, .05, .677, .0190, .0200]], n=3.4, k=.006)
sm.put(*box((0, .024, .677), (.030, .0085, .0070), .005), op="s", k=.003); sm.put(*box((0, .024, .677), (.0095, .0085, .040), .005), op="s", k=.003); sm.put(*box((0, .0515, .677), (.04, .0008, .040), .0004), op="s", k=.0008); sm.put(*cyl((0, .050, .677), 0, .0176, .05), op="s", k=.0005); sm.put(*box((0, .0755, .677), (.0100, .0050, .0088), .003), op="s", k=.004); sm.put(*box((0, -.020, .677), (.0009, .008, .04), .0004), op="s", k=.0008)
for a in (-1, 1):
    for b in (-1, 1): sm.put(*cyl((a * .0168, .0560, .677 + b * .0208), 1, .0056, .0095, .0012), k=.003); add("T", st(bolt((a * .0168, .0650, .677 + b * .0208), (0, 1, 0), .0040, .0030)), "raw")
    add("T", st(bolt((a * .0165, -.0185, .677 + a * .010), (a, 0, 0), .0040, .0030)), "raw")
add("T", st(sm.mesh(.0)), "black", mud=.6); say("stem")
bx = np.array([0, .025, .040, .052, .064, .080, .100, .120, .136, .148, .160, .175, .21, .30, .398]); e = K.BAR_E; gc = np.array([.335, .32, 1.045]); end = lambda X: gc + e * (X - .335) / e[0]; cb = sa(.677, .050); t_ = np.interp(bx, [.040, .052, .064, .136, .148, .160], [0., .030, .120, .880, .970, 1.]); by = cb[1] * (1 - t_) + np.array([end(X)[1] for X in bx]) * t_; bz = cb[2] * (1 - t_) + np.array([end(X)[2] for X in bx]) * t_; br = np.interp(bx, [0, .040, .11, .16, .5], [.0175, .0175, .0135, .0111, .0111]); B = np.c_[bx, by, bz, br]; Bb = spline(np.r_[B[:0:-1] * [-1, 1, 1, 1], B], 120); add("T", tube(Bb[:, :3], Bb[:, 3], 28, side=(0, 0, 1)), "bar", mud=.6)
nz, na = 120, 60; tz = np.linspace(-.0615, .063, nz); an = np.linspace(0, 2 * np.pi, na, endpoint=False); rel = np.zeros((nz, na)); rib = .5 + .5 * np.sign(np.sin(tz * 2 * np.pi / .0052)); w1 = sst(-.056, -.050, tz) * sst(.056, .052, tz); half = sst(-.2, .2, np.sin(an + .6)); dia = (.5 + .5 * np.sign(np.sin(an[None] * 15 + tz[:, None] * 1400) * np.sin(an[None] * 15 - tz[:, None] * 1400) + .25)); rel = .0149 + w1[:, None] * .0011 * (rib[:, None] * half[None] + dia * (1 - half[None])); gp = tube(gc + e[None] * tz[:, None], rel, na, side=(0, 0, 1)); both("T", gp, "grip", mud=.7)
RB = np.stack([e, K.BAR_G, K.BAR_Q], 1); loc = lambda m, o=K.BAR_O: place(m, RB, o)
for z0, prof, mt in ((-.0655, [(.0055, 0), (.0055, .0172), (.0045, .0180), (-.0045, .0180), (-.0055, .0172), (-.0055, 0)], "black"), (.0640, [(.0030, 0), (.0030, .0105), (.0015, .0160), (-.0030, .0165), (-.0030, 0)], "plastic")): both("T", place(lathe(prof, n=40), RB, gc + e * z0), mt, mud=.6)
both("T", loc(bolt((.0275, .0125, -.0125), (0, .7, -.7), .0034, .003)), "raw")
lv = Vol((-.070, -.022, -.024), (.020, .050, .026), .0008); lv.put(*cyl((0, 0, 0), 0, .0165, .0065, .0015)); lv.sweep([[-.0600, .0255, -.0015, .0078, .0078], [-.050, .0262, -.0010, .0092, .0095], [-.015, .0272, .0, .0098, .0102], [.010, .0295, .0, .0085, .0090]], side=(0, 1, 0), n=2.6, k=.0); lv.put(*box((-.028, .0285, .0085), (.0215, .0100, .0055), .0040), k=.004); lv.sweep([[-.002, .0120, 0, .0075, .0075], [-.004, .024, 0, .0080, .0085]], n=3, k=.005); lv.put(*cyl((-.003, .0395, .0), 2, .0070, .0085, .0012), k=.004); lv.put(*cyl((0, 0, 0), 0, .0111, .03), op="s", k=.0005); lv.put(*box((0, -.012, 0), (.02, .012, .0006), .0003), op="s", k=.0005); lm = lv.mesh(.0)
bl = Vol((-.016, .028, -.010), (.120, .062, .010), .0008); bl.sweep([[-.0085, .0345, 0, .0056, .0040], [-.001, .0405, 0, .0062, .0052], [.010, .0465, 0, .0060, .0040], [.030, .0498, 0, .0064, .0031], [.052, .0486, 0, .0069, .0029], [.068, .0462, 0, .0070, .0030], [.077, .0466, 0, .0068, .0033], [.0830, .0505, 0, .0062, .0036], [.0855, .0550, 0, .0052, .0036]], side=(0, 1, 0), n=2.7, m=40)
for q in range(3): bl.put(*cyl((.022 + .012 * q, .049, 0), 1, .0024, .01), op="s", k=.001)
bm = bl.mesh(.0); both("T", loc(lm), "black", mud=.6); both("T", loc(bm), "lever", mud=.4); both("T", loc(bolt((-.003, .0395, .0085), (0, 0, 1), .0042, .0016)), "raw"); both("T", loc(bolt((-.044, .0275, .0125), (0, 0, 1), .0028, .0016)), "raw"); both("T", loc(lathe([(-.0590, 0), (-.0590, .0050), (-.0690, .0046), (-.0720, .0032), (-.0720, 0)], n=20, c=(0, .0258, -.0016))), "raw"); both("T", loc(bolt((-.001, -.0135, .0070), (0, -.2, 1), .0032, .0028)), "raw")
sh = Vol((-.062, -.045, -.044), (.048, .040, .020), .0009); sh.put(*cyl((-.020, 0, 0), 0, .0155, .0050, .0015)); sh.sweep([[-.046, .006, -.0235, .0085, .0105], [-.030, .003, -.0245, .0115, .0155], [-.008, .001, -.0245, .0110, .0150], [.004, -.002, -.0240, .0080, .0105]], side=(0, 1, 0), n=2.8, k=.0); sh.sweep([[-.020, .008, -.012, .0055, .007], [-.020, .004, -.022, .006, .008]], n=3, k=.004); sh.put(*cyl((-.020, 0, 0), 0, .0111, .03), op="s", k=.0005); add("T", loc(sh.mesh(.0)), "plastic", mud=.6)
for m_, mt in ((lathe([(-.045, 0), (-.045, .0042), (-.057, .0036), (-.057, 0)], n=16, c=(0, .0070, -.0238)), "black"),): both("T", loc(m_), mt)
pa = Vol((-.030, -.045, -.044), (.050, .020, -.010), .0009); pa.sweep([[-.012, -.008, -.0265, .0024, .0080], [.006, -.016, -.0325, .0024, .0092], [.026, -.0200, -.0350, .0026, .0092], [.038, -.0215, -.0345, .0026, .0070]], side=(0, 1, 0), n=3); pm = pa.mesh(.0); add("T", loc(pm), "lever", mud=.4)
pb = Vol((-.030, -.030, -.050), (.040, .040, -.020), .0009); pb.sweep([[-.014, .010, -.0340, .0020, .0065], [.006, .008, -.0355, .0022, .0070], [.022, .004, -.0345, .0022, .0055]], side=(0, 1, 0), n=3); add("T", loc(pb.mesh(.0)), "lever", mud=.4)
dl = Vol((-.052, -.045, -.044), (.050, .040, .020), .0009); dl.put(*cyl((-.020, 0, 0), 0, .0150, .0045, .0015)); dl.sweep([[-.040, .004, -.0215, .0060, .0070], [-.012, .001, -.0215, .0075, .0090]], side=(0, 1, 0), n=2.6, k=.004); dl.put(*cyl((-.020, 0, 0), 0, .0111, .03), op="s", k=.0005); add("T", mirror(loc(dl.mesh(.0))), "black", mud=.6); add("T", mirror(loc(pm)), "lever", mud=.4); say("controls")
# lowers
lo = Vol((-.098, -.012, -.032), (.098, .082, .428), .0014)
for q in (-1, 1): lo.sweep([[q * .0655, .034, .4120, .0222, .0222], [q * .0655, .034, .392, .0222, .0222], [q * .0655, .034, .340, .0210, .0210], [q * .0655, .0345, .100, .0205, .0205], [q * .0660, .0370, .030, .0195, .0185], [q * .0660, .0390, .000, .0180, .0150], [q * .0660, .0375, -.012, .0130, .0125]], n=2, m=30); lo.put(*cyl((q * .0665, .044, 0), 0, .0165, .0120, .0025), k=.007)
AR = [[-.0655, .046, .368, .0165, .0100], [-.0605, .058, .392, .0125, .0105], [-.0400, .0640, .4080, .0095, .0118], [0, .0660, .4130, .0088, .0125], [.0400, .0640, .4080, .0095, .0118], [.0605, .058, .392, .0125, .0105], [.0655, .046, .368, .0165, .0100]]; lo.sweep([[x_, y_, z_, a_, b_ * 1.14] for x_, y_, z_, a_, b_ in AR], side=(0, 1, 0), n=6, k=.012, m=44); lo.sweep([[x_, y_ + a_ + .0012, z_, .0034, b_ * .62] for x_, y_, z_, a_, b_ in AR[1:-1]], side=(0, 1, 0), n=5, op="s", k=.0015, m=30); lo.sweep([[x_, y_ - .0135, z_ - .001, max(a_ - .0048, .0030), .0075] for x_, y_, z_, a_, _ in AR[1:-1]], side=(0, 1, 0), n=3, op="s", k=.003, m=30)
for z_ in (.088, .040): lo.sweep([[-.0600, .020, z_, .0068, .0060], [-.0480, .002, z_ + .003, .0065, .0060]], side=(1, 0, 0), n=3, k=.006)
for q in (-1, 1): lo.put(*cyl((q * .0655, .034, .43), 2, .0177, .030), op="s", k=.0008)
add("L", st(lo.mesh(.0)), "lowers"); say("lowers")
for q in (-1, 1): add("L", st(lathe([(.4100, .0176), (.4100, .0222), (.4165, .0222), (.4190, .0200), (.4195, .0176)][::-1], axis=2, n=56, c=(q * .0655, .034, 0))), "rubber", mud=.8); add("L", st(lathe([(-.0290, 0), (-.0290, .0065), (-.0240, .0100), (-.010, .0100), (-.010, 0)][::-1], axis=2, n=24, c=(q * .0660, .0375, 0))), "black" if q < 0 else "redano")
add("L", place(lathe([(-.0800, 0), (-.0800, .0085), (-.0775, .0095), (-.0760, .0095), (-.0760, .0072), (.0760, .0072), (.0770, .0100), (.0805, .0100), (.0820, .0085), (.0820, .0038), (.0760, .0036), (.0760, 0)][::-1], n=32), t=FA), "black", plus=.1)
a_ = math.atan2(.064, -.043); rd = FF * math.cos(a_) + UU * math.sin(a_); tg = np.cross(X3, rd)
for m, mt in caliper(): add("L", place(m, rot3(X3, tg, rd), FA + [-.0395, 0, 0] + rd * .083), mt, plus=.05)
# ================================================================= hoses, chain link (templates)
hp = K.hose_paths(np.eye(4), np.eye(4)); HO = []
for P, (r, n, m) in zip(hp, K.HOSE_SPEC):
    V = K.hose_ring(np.array(P), r, n, m); j = np.arange(n); j2 = (j + 1) % n; Q = np.concatenate([np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], 1) for i in range(m - 1)]); N_ = fnormals(V, _E_(), Q); C_ = V.reshape(m, n, 3).mean(1)[:, None].repeat(n, 1).reshape(-1, 3)
    if (N_ * (V - C_)).sum() < 0: Q = Q[:, ::-1]; N_ = -N_
    HO.append(dict(V=V, T=_E_(), Q=Q, N=N_, cav=np.zeros(len(V))))
def link(outer):
    """one half pitch pair: own axes x = sideways, y = along the chain, z = up"""
    h_ = .00635; ms = []; n = 10; a = np.linspace(-np.pi / 2, np.pi / 2, n); r = .0041; o = np.r_[np.c_[h_ + r * np.cos(a), r * np.sin(a)], [[0, .0027]], np.c_[-h_ - r * np.cos(a), -r * np.sin(a)][:], [[0, -.0027]]]; o = np.r_[np.c_[h_ + r * np.cos(a), r * np.sin(a)], [[0., .0029]], np.c_[-h_ - r * np.cos(-a), r * np.sin(-a)], [[0., -.0029]]]; m = len(o); xs = (.0021, .0029) if outer else (.0011, .0019)
    for q in (-1, 1):
        V = np.concatenate([np.c_[np.full(m, q * xs[0]), o], np.c_[np.full(m, q * xs[1]), o], np.c_[np.full(m, q * xs[1]), o], np.c_[np.full(m, q * xs[0]), o]]); j = np.arange(m); j2 = (j + 1) % m; Q = np.stack([j, j2, m + j2, m + j], 1); f0, f1 = 2 * m, 3 * m; T = np.r_[np.stack([np.full(m - 2, f0), f0 + j[1:-1], f0 + j[2:]], 1), np.stack([np.full(m - 2, f1), f1 + j[2:], f1 + j[1:-1]], 1)]
        if q < 0: Q, T = Q[:, ::-1], T[:, ::-1]
        N_ = fnormals(V, T, Q); ms.append(dict(V=V, T=T, Q=Q, N=N_, cav=np.zeros(len(V))))
    for q in (-1, 1): ms.append(lathe([(.0034, 0), (.0034, .0017), (-.0034, .0017), (-.0034, 0)] if outer else [(.0010, 0), (.0010, .0038), (-.0010, .0038), (-.0010, 0)], n=10, c=(0, q * h_, 0)))
    return ms
LI, LO = join(link(False)), join(link(True)); nm = max(len(LI["V"]), len(LO["V"]))
def padded(m): d = nm - len(m["V"]); return dict(V=np.r_[m["V"], np.zeros((d, 3))], T=m["T"], Q=m["Q"], N=np.r_[m["N"], np.tile([0, 0, 1.], (d, 1))], cav=np.zeros(nm))
LK = [padded(LI), padded(LO)]; say("link points", nm, "tris", sum(len(m["T"]) + 2 * len(m["Q"]) for m in LK) * K.NL // 2)
# ================================================================= mud, drops, meshes, materials
PIV = dict(F=(0, 0, 0), C=yz(P_), S=yz(D_), K=yz(R_), U=S3, V=L3, T=(0, 0, 0), L=(0, 0, 0), W1=(0, 0, 0), W2=(0, 0, 0), Q=(0, 0, 0), R=(0, 0, 0), PR=(0, 0, 0), PL=(0, 0, 0), G=(0, *K.PU_)); PLACE = dict(W1=FA, W2=RA, Q=RA, R=BB, PR=BB + [.13, 0, 0], PL=BB + [-.13, 0, 0])
def mudfield(g_, P, N, cav):
    """how much mud a place gets, 0..1 (bike frame, neutral)"""
    x, y, z = P.T; low = sst(.72, .30, z); rear = np.exp(-((y + .23) / .12) ** 2) * sst(.95, .45, z); dist = np.hypot(y + .60, z - .365); m = .16 + .52 * low + .22 * rear * (N[:, 1] < .2)
    under = sst(.1, -.7, N[:, 2]) * (y > -.16) * sst(-.2, .5, N[:, 1] * .72 - N[:, 2] * .69); m += .42 * under * sst(.95, .55, z) * (g_ == "F")
    if g_ in "SC": m += -.06 + .20 * sst(.02, -.02, np.abs(x) - .070) * sst(-.2, .8, -np.sign(x) * N[:, 0]) + .12 * sst(.3, .9, N[:, 2])
    if g_ == "S": m += .13 + .16 * sst(.60, .44, z)
    if g_ == "C": m += .08
    if g_ == "F": m = np.where((z > .835) & (y < -.24), .16 + .30 * sst(-.1, -.7, N[:, 2]) + .08 * (y < -.5), m); m -= .16 * sst(.70, .90, z) * (N[:, 2] > 0) * (y > -.2)
    if g_ == "L": m = .30 + .30 * sst(.75, .35, z) + .30 * sst(.2, -.7, N[:, 1]) + .22 * sst(-.1, -.8, N[:, 2])
    if g_ == "T": m = .13 + .30 * sst(.93, .82, z) + .40 * sst(-.2, -.8, N[:, 2]) * sst(1.0, .86, z)
    if g_ in ("PR", "PL"): m = m * 0 + .42
    if g_ == "R": m = m * 0 + .47
    if g_ == "Q": m = m * 0 + .10
    if g_ == "G": m = m * 0 + .36
    return m + .42 * cav
def finish(g_, extra=None):
    if g_ == "L":
        for m, *_ in PARTS[g_]: q_ = m["V"] - K.A0; s_ = q_ @ UU; m["V"] = m["V"] - UU[None] * (.022 * sst(.22, .36, s_) * (np.hypot(m["V"][:, 1] - FA[1], m["V"][:, 2] - FA[2]) > .2))[:, None]
    ms = PARTS[g_]; names = []; idT, idQ = [], []; J = join([m for m, *_ in ms]); mud = []; 
    for m, mt, a, b in ms:
        if mt not in names: names.append(mt)
        w = np.array(PLACE.get(g_, (0, 0, 0)), float); mud.append(np.clip(mudfield(g_, m["V"] + w, m["N"], m["cav"]) * a + b, 0, 1)); idT.append(np.full(len(m["T"]), names.index(mt))); idQ.append(np.full(len(m["Q"]), names.index(mt)))
    mud = np.concatenate(mud); J["V"] = J["V"] - np.array(PIV[g_], float); store("bk30_" + g_, J, np.concatenate(idT), np.concatenate(idQ), names, dict(mud=mud, cav=J["cav"]))
def store(name, m, iT, iQ, names, attrs):
    nT, nQ = len(m["T"]), len(m["Q"]); me = bpy.data.meshes.new(name); me.vertices.add(len(m["V"])); me.vertices.foreach_set("co", m["V"].astype(np.float32).ravel()); li = np.r_[m["T"].ravel(), m["Q"].ravel()]; me.loops.add(len(li)); me.loops.foreach_set("vertex_index", li.astype(np.int32)); me.polygons.add(nT + nQ); st_ = np.r_[np.arange(nT) * 3, nT * 3 + np.arange(nQ) * 4]; me.polygons.foreach_set("loop_start", st_.astype(np.int32)); me.polygons.foreach_set("material_index", np.r_[iT, iQ].astype(np.int32))
    for n in names: me.materials.append(MT.get(n))
    for k_, v_ in attrs.items(): a = me.attributes.new(k_, "FLOAT", "POINT"); a.data.foreach_set("value", v_.astype(np.float32))
    me.update(); bad = me.validate(verbose=False); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.normals_split_custom_set_from_vertices(m["N"].astype(np.float32)) if len(me.vertices) == len(m["N"]) and not name.endswith(("chain", "hoses")) else None; me.use_fake_user = True; tr = nT + 2 * nQ; TOT.append((name, tr)); say(name, "tris", tr, "REPAIRED" if bad else "")
TOT = []; import bk30_dirt as DI; DI.scatter(PARTS, PLACE, mudfield, add, rng, say)
for g_ in PARTS: finish(g_)
def words(text, size, side, start):
    """raised letters on the side of the tyre"""
    cu = bpy.data.curves.new("bk30_txt", "FONT"); cu.body = text; cu.size = size; cu.space_character = 1.12; cu.resolution_u = 3; ob = bpy.data.objects.new("bk30_txt", cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); V = np.array([v.co[:] for v in me.vertices]); T = np.array([t.vertices[:] for t in me.loop_triangles]); ob.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    al = np.radians(np.linspace(70, 125, 60)); w = sst(math.radians(95), math.radians(135), al); x = .0290 * np.sin(al) * (1 - w) + .0150 * w; r = .3335 + .0270 * np.cos(al); c = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(r)))]; c = np.interp(.3337, r[::-1], c[::-1]) - c; h = V[:, 1] - size * .35; X, R = (np.interp(h, c[::-1], q[::-1]) for q in (x, r)); nx, nr = -np.gradient(r, c), np.gradient(x, c); L_n = np.hypot(nx, nr); nx, nr = nx / L_n, nr / L_n; f = np.sign(nx[30]); NX, NR = (np.interp(h, c[::-1], (q * f)[::-1]) for q in (nx, nr))
    P = []
    for lift in (.0015, -.0006): a = start + side * V[:, 0] / .3337; P.append(np.stack([side * (X + NX * lift), (R + NR * lift) * np.sin(a), (R + NR * lift) * np.cos(a)], 1))
    a = start + side * V[:, 0] / .3337; N = np.stack([side * NX, NR * np.sin(a), NR * np.cos(a)], 1); fl = (np.cross(P[0][T[:, 1]] - P[0][T[:, 0]], P[0][T[:, 2]] - P[0][T[:, 0]]) * N[T[:, 0]]).sum() < 0; return dict(V=P[0], T=T[:, ::-1] if fl else T, Q=np.zeros((0, 4), np.int64), N=N, cav=np.zeros(len(V)))
LT = [words(t_, .0125, q, a_) for q in (1, -1) for a_, t_ in ((.3, "29 x 2.40    TUBELESS READY"), (2.4, "TRAIL  60 TPI"), (4.2, "29 x 2.40    MAX 40 PSI"))]
for q in (1, -1):
    for x0_, r0_ in ((.0262, .3168), (.0279, .3397)): b_ = np.linspace(0, np.pi, 5); LT.append(lathe(np.c_[q * (x0_ + .0012 * np.sin(b_)), r0_ + .0008 * np.cos(b_)], n=200))
nT_ = len(TY[0]["V"]); m = join([TY[0]] + LT); store("bk30_T1", m, np.ones(len(m["T"]), int), np.zeros(len(m["Q"]), int), ["tyre", "letter"], dict(mud=np.r_[TY[1], np.full(len(m["V"]) - nT_, .12)], cav=np.zeros(len(m["V"]))))
tem = np.stack([LK[0]["V"], LK[1]["V"]]); C_ = [K.chain(0., 0.)[0]]; V_, T_, Q_, N_ = [], [], [], []
for i in range(K.NL): m = LK[i % 2]; V_.append(m["V"]); T_.append(m["T"] + i * nm); Q_.append(m["Q"] + i * nm); N_.append(m["N"])
m = dict(V=np.concatenate(V_), T=np.concatenate(T_), Q=np.concatenate(Q_), N=np.concatenate(N_)); cm = np.random.default_rng(3).uniform(.0, .22, K.NL).repeat(nm); store("bk30_chain", m, np.zeros(len(m["T"]), int), np.zeros(len(m["Q"]), int), ["chain"], dict(mud=cm, cav=cm * 0))
m = join(HO); store("bk30_hoses", m, np.zeros(0, int), np.zeros(len(m["Q"]), int), ["hose"], dict(mud=np.full(len(m["V"]), .22), cav=np.zeros(len(m["V"])))); bpy.data.meshes["bk30_hoses"]["spec"] = [float(v) for s_ in K.HOSE_SPEC for v in s_]
for n in ("paint red", "paint black"): MT.get(n).use_fake_user = True
tot = sum(t for n, t in TOT) + [t for n, t in TOT if n == "bk30_T1"][0] * 0; bpy.data.orphans_purge() if False else None; bpy.ops.wm.save_as_mainfile(filepath=K.LIB, compress=True); import os; say("saved", K.LIB, "%.0f MB" % (os.path.getsize(K.LIB) / 1e6), "triangles per bike (one tyre counted once)", tot)
