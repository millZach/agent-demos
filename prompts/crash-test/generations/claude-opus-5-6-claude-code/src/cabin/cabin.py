"""The interior -> parts/cabin.blend.   nice -n 10 blender -b --factory-startup -t 8 -P cabin/cabin.py"""
import sys; sys.path.insert(0, '/work/crash/cabin')
from pose import *
fresh(); C = coll('cabin'); T0 = time.time(); TOT = {}
def add(name, m, material, group, mover='body'):
    m = join(m) if isinstance(m, list) else m; put(C, name, m, material, group, mover); TOT[group] = TOT.get(group, 0) + len(m.v)
def both(f):
    """run f for the left (-1) and the right (+1) side"""
    for s, n in ((-1, 'L'), (1, 'R')): f(s, n)
def rrect(cx, cy, w, h, r, step=.02):
    """points round a rounded rectangle, in the plane (a,b)"""
    p = []; r = min(r, w / 2 * .99, h / 2 * .99)
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)): t = np.radians(np.linspace(a0, a0 + 90, 5)); p += [(cx + sx * (w / 2 - r) + r * math.cos(k), cy + sy * (h / 2 - r) + r * math.sin(k)) for k in t]
    q = np.array(p + p[:1]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); n = max(12, int(s[-1] / step)); u = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
def pleat(t, p, a): return -a * (1 - np.abs(np.sin(np.pi * t / p)) ** .55)

# ================================================================== steering wheel
def sw(r, th, n): return rim(th, r, n)
wheel = []
def rimtube():
    n = 168; th = np.arange(n) * 2 * np.pi / n; p = np.stack([rim(t) for t in th]); m = tube(p, RIM, 12, True, up=WN); q = m.v - WC; nn = q @ WN; rad = np.linalg.norm(q - nn[:, None] * WN, axis=1); a = np.arctan2(q @ WE2, q @ WE1); back = np.clip(-nn / RIM, 0, 1); m.v = m.v - WN * (back * .0016 * (.5 + .5 * np.cos(a * 28)))[:, None]; return m
add('steer_rim', rimtube(), 'steer_white', 'steering')
sp = []
for s in (0, 1):
    R = []
    for k in np.linspace(0, 1, 13):
        r = .030 + k * (WR - .030); th = math.pi * s + (-.16 + .10 * k * k) * (1 if s == 0 else -1); c = rim(th, r, -.020 * (1 - k) ** 1.5 - .001); er = unit(rim(th, 1) - WC); et = np.cross(WN, er); w = .030 - .040 * k + .024 * k * k + .004 * (k > .9); t = .0095 - .003 * k; a = np.arange(14) * 2 * np.pi / 14; R.append(c + (np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .7 * w)[:, None] * et + (np.sin(a) * t)[:, None] * WN)
    sp.append(loft(R))
add('steer_spokes', sp, 'steer_white', 'steering')
add('steer_hub', lathe([(.034, -.052), (.040, -.046), (.043, -.030), (.0435, -.018), (.041, -.010), (.036, -.006)], WC, WN, 36), 'steer_white', 'steering')
add('steer_hub_ring', lathe([(.030, -.009), (.0365, -.007), (.0375, -.003), (.036, .001), (.030, .003)], WC, WN, 36), 'chrome', 'steering')
add('steer_hub_cap', lathe([(.028, -.004), (.0295, .002), (.027, .0062), (.019, .0095), (.009, .0112), (.002, .0116)], WC, WN, 32), 'dash_red', 'steering')
hr = [tube([rim(t, .137, .010) for t in np.arange(72) * 2 * np.pi / 72], .0046, 9, True)]
for th in (.42, math.pi - .42, -math.pi / 2): hr.append(tube(smooth_path([rim(th, .030, -.003), rim(th, .060, .002), rim(th, .105, .010), rim(th, .1375, .010)], .012), [.0052] * 3 + [.0046] * 20 if False else .0046, 8))
add('horn_ring', hr, 'chrome', 'steering')
col = lathe([(.022, -.52), (.0225, -.40), (.0225, -.215), (.034, -.200), (.0365, -.185), (.0365, -.110), (.0375, -.095), (.040, -.075), (.040, -.056), (.036, -.0535)], WC, WN, 28); add('steer_column', col, 'dash_red', 'steering')
add('steer_column_ring', lathe([(.0385, -.100), (.0412, -.099), (.0412, -.091), (.0385, -.090)], WC, WN, 32), 'chrome', 'steering')
def lever(name, th, r1, n0, n1, kr, km):
    a, b = rim(th, .034, n0), rim(th, r1, n1); p = smooth_path([a, a + (b - a) * .35 + WN * .004, a + (b - a) * .7 + WN * .002, b], .014); add(name, tube(p, np.linspace(.0062, .0040, len(p)), 9), 'chrome', 'steering'); d = unit(b - a); add(name + '_knob', lathe([(kr * .45, -.006), (kr * .8, 0), (kr, .010), (kr * .95, .020), (kr * .6, .027), (kr * .15, .0295)], b, d, 16), km, 'steering')
lever('gear_lever', math.radians(18), .235, -.150, -.062, .0125, 'steer_white'); lever('signal_lever', math.radians(196), .185, -.085, -.050, .0065, 'steer_white')

# ================================================================== dashboard
YD = .800; ends = lambda y: .075 * (np.abs(y) / .838) ** 4
def dloft(sec, step=.026, y0=-YD + .012, y1=YD - .012):
    """sweep a section (x,z) across the car, bent towards the seats at the ends"""
    s = np.asarray(sec, float); ys = np.linspace(y0, y1, max(3, int(round((y1 - y0) / step)) + 1)); f = np.clip((s[:, 0] - 1.70) / .2, 0, 1); return loft([np.stack([s[:, 0] + ends(y) * f, y * (1 - .085 * np.clip((1.86 - s[:, 0]) / .16, 0, 1)), s[:, 1]], 1) for y in ys])
def sect(pts, step=.022, r=None): return smooth_path([(a, 0, b) for a, b in pts], step, True)[:, [0, 2]]
def poly(pts, step):
    p = np.asarray(pts, float); o = []
    for a, b in zip(p, np.roll(p, -1, 0)): n = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); o += [a + (b - a) * k / n for k in range(n)]
    return np.array(o)
FX = lambda z: 1.930 - .10 * (.92 - z) * (z < .92)
add('dash_body', dloft(poly([(1.71, .900), (1.80, .914), (1.915, .928), (1.926, .922), (FX(.90), .90), (FX(.82), .82), (FX(.745), .745), (FX(.70) - .003, .70), (1.885, .665), (1.865, .645), (1.84, .640), (1.70, .66)], .024)), 'dash_red', 'dash')
add('dash_pad', dloft(poly([(1.70, .909), (1.80, .921), (1.90, .930), (1.945, .924), (1.962, .926), (1.972, .934), (1.972, .942), (1.962, .948), (1.92, .951), (1.80, .938), (1.70, .923)], .022), y0=-.745, y1=.745), 'vinyl_red', 'dash')
def strip(name, z, h, t, material, y0=-YD + .01, y1=YD - .01, out=.0): x = FX(z) + out; add(name, dloft([(x - .006, z - h / 2), (x + t * .6, z - h / 2), (x + t, z - h * .3), (x + t, z + h * .3), (x + t * .6, z + h / 2), (x - .006, z + h / 2)], .022, y0, y1), material, 'dash')
strip('dash_chrome_low', .7075, .010, .007, 'chrome'); strip('dash_chrome_mid', .7625, .006, .005, 'chrome')
strip('dash_band', .735, .044, .0025, 'aluminum')
add('dash_band_ribs', [dloft([(FX(z) + .001, z - .0016), (FX(z) + .0050, z - .0009), (FX(z) + .0050, z + .0009), (FX(z) + .001, z + .0016)], .04, -YD + .012, YD - .012) for z in np.arange(.7185, .7545, .0066)], 'aluminum', 'dash')
# --- binnacle in front of the driver
BY, BZ, BW, BH = -.38, .846, .27, .064
def sbox(P, c, hw, hz, r): q = np.stack([np.abs(P[:, 1] - c[1]) - hw + r, np.abs(P[:, 2] - c[2]) - hz + r], 1); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def binn(P):
    x = P[:, 0]; o = smax(smax(sbox(P, (0, BY, BZ), BW, BH, .045), x - 1.985 - .22 * (P[:, 2] - BZ), .010), 1.905 - x, .004); i = smax(sbox(P, (0, BY, BZ), BW - .0135, BH - .0135, .035), 1.944 - x, .003); return smax(o, -i, .006)
add('binnacle', nets(binn, (1.89, BY - BW - .012, BZ - BH - .012), (2.012, BY + BW + .012, BZ + BH + .012), (.0055, .0075, .0062)), 'dash_red', 'dash')
def yz(pts, x): p = np.asarray(pts); return np.stack([np.full(len(p), x) if np.isscalar(x) else x(p[:, 1]), p[:, 0], p[:, 1]], 1)
add('binnacle_bezel', tube(yz(rrect(BY, BZ, 2 * BW - .020, 2 * BH - .020, .037, .012), lambda z: 1.984 + .22 * (z - BZ)), .0038, 8, True), 'chrome', 'dash')
add('gauge_plate', rbox((1.9455, BY, BZ), (.006, 2 * BW - .034, 2 * BH - .034), .0025, .03), 'gauge', 'dash')
SX = 1.949; SW = .155; sy = lambda v: BY - SW + 2 * SW * v / 120.0; ZS = BZ + .012
tk = []
for v in range(0, 121, 5): big = v % 20 == 0; tk.append(rbox((SX, sy(v), ZS - .002 + (.003 if big else 0)), (.0016, .0024 if big else .0014, .018 if big else .011), .0004, .03, 1))
DIG = {'0': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)]], '1': [[(.5, 0), (.5, 2)]], '2': [[(0, 2), (1, 2), (1, 1.05), (0, .95), (0, 0), (1, 0)]], '4': [[(.8, 0), (.8, 2), (0, .65), (1.1, .65)]], '6': [[(1, 2), (0, 2), (0, 0), (1, 0), (1, 1), (0, 1)]], '8': [[(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)], [(0, 1.02), (1, 1.02)]]}
for v in range(0, 121, 20):
    t = str(v)
    for i, ch in enumerate(t):
        for l in DIG[ch]: tk.append(tube([(SX, sy(v) + (i - len(t) / 2 + .15) * .0098 + a * .0065, ZS + .0125 + b * .0052) for a, b in poly(l if l[0] != l[-1] else l[:-1], 9)] if False else [(SX, sy(v) + (i - len(t) / 2 + .15) * .0098 + a * .0065, ZS + .0135 + b * .0052) for a, b in l], .0008, 5))
tk.append(rbox((SX, BY, ZS - .013), (.0016, 2 * SW + .012, .0014), .0004, .03, 1)); add('gauge_marks', tk, 'steer_white', 'dash')
add('gauge_needle', [rbox((SX + .003, sy(35), ZS - .003), (.0016, .0022, .030), .0006, .01, 1)], 'lamp_red', 'dash')
for s, y in ((-1, BY - .213), (1, BY + .213)):
    add(f'gauge_small_{s}', lathe([(.028, 0), (.031, .001), (.031, .006), (.029, .0075), (.0272, .006), (.0268, .002), (.010, .002)], (1.9475, y, BZ), (1, 0, 0), 32), 'chrome', 'dash')
    m = [rbox((0, 0, 0), (.0012, .0012, .005), .0003, .01, 1).at((1.950, y + .0215 * math.sin(a), BZ + .0215 * math.cos(a)), np.array(Matrix.Rotation(-a, 3, 'X'))) for a in np.radians([-120, -80, -40, 0, 40, 80, 120])]; a = math.radians(-25 * s); m.append(rbox((0, 0, .007), (.0012, .0014, .019), .0004, .01, 1).at((1.9515, y, BZ - .003), np.array(Matrix.Rotation(-a, 3, 'X')))); m.append(lathe(knob(.003, .003, .0008), (1.949, y, BZ - .003), (1, 0, 0), 10)); add(f'gauge_small_marks_{s}', m, 'steer_white', 'dash')
gm = [rbox((SX, BY - .10 + i * .05, BZ - .030), (.0018, .026, .008), .0008, .02, 1) for i in range(5)]; add('gauge_lamps', gm, 'lamp_amber', 'dash')
def dknob(name, y, z, r=.0125, h=.022, material='chrome', x=None):
    X = (FX(z) if x is None else x) + ends(y); add(name + '_base', lathe([(r * 1.1, -.004), (r * 1.35, 0), (r * 1.3, .003), (r * .7, .004)], (X, y, z), (1, 0, 0), 20), 'chrome', 'dash'); add(name, lathe([(r * .5, .002), (r * .55, h * .35), (r * .95, h * .45), (r, h * .6), (r * .97, h * .92), (r * .75, h), (r * .2, h * 1.03)], (X, y, z), (1, 0, 0), 20), material, 'dash')
dknob('knob_lights', -.700, .858, .013); dknob('knob_wiper', -.705, .805, .011); dknob('knob_lighter', -.075, .800, .010); dknob('ignition', -.075, .858, .012, .012)
# --- radio, clock, glove box, vents
RY, RZ = .085, .838
def bez(name, cy, cz, w, h, r, rad, dx, group='dash', material='chrome'): add(name, tube(yz(rrect(cy, cz, w, h, r, .012), lambda z: FX(z) + dx + ends(cy)), rad, 7, True), material, group)
add('radio_plate', rbox((0, 0, 0), (.012, .205, .100), .004, .022).at((FX(RZ) + .002, RY, RZ)), 'aluminum', 'dash'); bez('radio_bezel', RY, RZ, .205, .100, .010, .0032, .007)
add('radio_dial', rbox((FX(RZ) + .009, RY, RZ + .020), (.004, .118, .032), .0015, .02), 'gauge', 'dash'); add('radio_dial_marks', [rbox((FX(RZ) + .0112, RY - .05 + i * .01, RZ + .025), (.001, .0012, .008 if i % 2 else .013), .0003, .02, 1) for i in range(11)], 'steer_white', 'dash'); add('radio_pointer', rbox((FX(RZ) + .012, RY + .017, RZ + .020), (.001, .0018, .028), .0004, .02, 1), 'lamp_red', 'dash')
add('radio_keys', [rbox((FX(RZ) + .013, RY - .048 + i * .024, RZ - .022), (.016, .0205, .016), .003, .012) for i in range(5)], 'steer_white', 'dash')
for s in (-1, 1): dknob(f'radio_knob_{s}', RY + s * .082, RZ - .008, .013, .024, x=FX(RZ) + .008)
CY = .262; add('clock_body', lathe([(.036, -.004), (.040, 0), (.0405, .008), (.038, .0105), (.0355, .008), (.035, .003), (.012, .003)], (FX(.845), CY, .845), (1, 0, 0), 36), 'chrome', 'dash'); X = FX(.845) + .004; add('clock_face', lathe(knob(.0345, .002, .0005), (X - .0015, CY, .845), (1, 0, 0), 32), 'gauge', 'dash')
def hand(a, l, w): return rbox((0, 0, l / 2 - .003), (.0010, w, l), .0004, .02, 1).at((X + .0022, CY, .845), np.array(Matrix.Rotation(-a, 3, 'X')))
add('clock_marks', [rbox((0, 0, .0285), (.001, .0018, .007), .0004, .02, 1).at((X + .001, CY, .845), np.array(Matrix.Rotation(-a, 3, 'X'))) for a in np.arange(12) * math.pi / 6] + [hand(math.radians(305), .018, .0024), hand(math.radians(48), .026, .0018)], 'steer_white', 'dash')
GY, GZ, GWI, GH = .535, .838, .40, .118
gd = rbox((0, 0, 0), (.014, GWI, GH), .005, .022); gd.warp(lambda x, y, z: (x + FX(z + GZ) + .003 + ends(y + GY), y + GY, z + GZ)); add('glovebox_door', gd, 'dash_red', 'glovebox'); p = rrect(GY, GZ, GWI + .004, GH + .004, .010, .014); add('glovebox_bezel', tube(np.stack([FX(p[:, 1]) + .009 + ends(p[:, 0]), p[:, 0], p[:, 1]], 1), .0028, 7, True), 'chrome', 'glovebox')
add('glovebox_latch', [lathe(knob(.012, .010, .002), (FX(GZ + .03) + .008 + ends(GY), GY, GZ + .030), (1, 0, 0), 24)], 'chrome', 'glovebox')
add('glovebox_bin', [rbox((1.80, GY, GZ - GH / 2 + .008), (.20, GWI - .03, .004), .0015, .035, 1), rbox((1.702, GY, GZ), (.004, GWI - .03, GH - .02), .0015, .035, 1)] + [rbox((1.80, GY + s * (GWI / 2 - .015), GZ), (.20, .004, GH - .02), .0015, .035, 1) for s in (-1, 1)], 'dark', 'glovebox')
def vent(s, n): y = s * .757; X = FX(.848) + ends(y) + .002; add(f'vent_{n}', [lathe([(.030, -.004), (.0345, 0), (.0345, .010), (.0315, .013), (.0290, .010), (.0285, .002), (.010, .001)], (X, y, .848), (1, 0, 0), 28)] + [rbox((X + .006, y, .848 + k), (.007, 2 * math.sqrt(.0275 ** 2 - k * k), .0022), .0008, .02, 1) for k in (-.018, -.009, 0, .009, .018)], 'chrome', 'dash')
vent(1, 'R')
add('dash_speaker', [rbox((1.800, 0, .9405), (.105, .300, .007), .003, .024).warp(lambda x, y, z: (x, y, z + (x - 1.8) * .14))] + [rbox((1.760 + i * .0133, 0, .9400 + i * .0019), (.0055, .280, .005), .0018, .03, 1) for i in range(7)], 'aluminum', 'dash')
for s, n in ((-1, 'L'), (1, 'R')): add(f'defroster_{n}', [rbox((1.722, s * .30, .9285), (.020, .260, .006), .0025, .024)], 'dark', 'dash')

# ================================================================== seats
_f = np.load(f'{ROOT}/cabin/floor.npz'); _Z = _f['Z'].copy(); _Z[(_f['X'] < 1.75)] = _Z[np.argmax(_f['X'] >= 1.75)]
for _ in range(60):                                                                       # fill the holes from the neighbours
    b = np.isnan(_Z)
    if not b.any(): break
    s_ = np.stack([np.roll(_Z, k, a) for k, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))]); c_ = (~np.isnan(s_)).sum(0); _Z = np.where(b & (c_ > 0), np.nansum(s_, 0) / np.maximum(c_, 1), _Z)
def FLO(x, y):
    """floor pan height"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); u = np.clip((x - _f['X'][0]) / .02, 0, _Z.shape[0] - 1.001); v = np.clip((y - _f['Y'][0]) / .02, 0, _Z.shape[1] - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; return (1 - a) * (1 - b) * _Z[i, j] + a * (1 - b) * _Z[i + 1, j] + (1 - a) * b * _Z[i, j + 1] + a * b * _Z[i + 1, j + 1]
FLD = lambda x, y: np.maximum.reduce([FLO(x + a, y + b) for a in (-.018, 0, .018) for b in (-.022, -.011, 0, .011, .022)])
near = lambda P: np.minimum.reduce([pel_raw(P), chest_raw(P), abdo(P), thighf(1)(P), thighf(-1)(P)])
def yield_to(m, axis, sign, gap=.0035, soft=.02):
    """press the cushion in where the dummy sits"""
    for _ in range(12): d = near(m.v); pen = np.maximum(gap - d, 0); m.v[:, axis] += sign * pen * .9
    return m
def quilt(w, d, t, p, a, r=.016, seam=.03, step=.010):
    """pleated pad: size d (x) x w (y) x t (z), pleats run along x, top at z = 0"""
    m = rbox((0, 0, -t / 2), (d, w, t), r, (seam, step, .02)); x, y, z = m.v.T; k = np.clip((z + t * .55) / (t * .5), 0, 1); e = np.clip((w / 2 - np.abs(y)) / .01, 0, 1) * 0 + 1; m.v[:, 2] = z + k * (pleat(y + w / 2, p, a) + .006 * (1 - (2 * y / w) ** 4) * (1 - (2 * x / d) ** 4)); return m
def seat(name, x0, x1, ytop, hw, zc, back, split, dummy=False, ct=.085):
    """bench: cushion x0..x1, zc(x,y) = height of its top; back = (foot x, foot z, top x, top z, thickness foot, thickness top)"""
    L = x1 - x0; g = name; cx = (x0 + x1) / 2; Y = lambda m: yield_to(m, 2, -1) if dummy else m; X = lambda m: yield_to(m, 0, 1) if dummy else m
    m = rbox((cx, 0, 0), (L, 2 * hw, ct), .030, (.026, .026, .022), 3); m.warp(lambda x, y, z: (x, y, z - ct / 2 + zc(x, y) - .006 * (np.abs(y) / hw) ** 6)); lowv = np.clip((zc(m.v[:, 0], m.v[:, 1]) - m.v[:, 2]) / ct, 0, 1); m.v[:, 2] = np.maximum(m.v[:, 2], np.minimum(FLD(m.v[:, 0], m.v[:, 1]) + .012, zc(m.v[:, 0], m.v[:, 1]) - .022) * lowv + (1 - lowv) * m.v[:, 2]); add(f'{name}_cushion', Y(m), 'vinyl_white', g)
    iw = hw - .085; halves = [(-1, -iw / 2 - .030, iw), (1, iw / 2 + .030, iw)]
    for s, yc, w in halves:
        n = 'L' if s < 0 else 'R'; d = L - .13; q = quilt(w, d, .036, w / round(w / .052), .0075); q.warp(lambda x, y, z: (x + cx + .005, y + yc, z + zc(x + cx, y + yc) + .013)); add(f'{name}_pleats_{n}', Y(q), 'vinyl_red', g)
        p = rrect(cx + .005, yc, d + .006, w + .006, .018, .016); p3 = np.stack([p[:, 0], p[:, 1], zc(p[:, 0], p[:, 1]) + .002], 1); add(f'{name}_piping_{n}', Y(tube(p3, .0045, 7, True)), 'vinyl_white', g)
    # frame, apron, springs: all stand on the floor pan and step over its tunnel
    zu = lambda x, y: zc(np.asarray(x, float), np.asarray(y, float)) - ct
    def ap(cx_, cy, sx, sy): m = rbox((cx_, cy, .5), (sx, sy, 1), .005, (.028, .028, .16)); return m.warp(lambda x, y, z: (x, y, (f := FLO(x, y) + .016) + np.maximum(z, 0) * (np.maximum(zu(cx_ * 0 + np.clip(x, x0, x1), y) + .02, f + .02) - f)))
    dl = min(L - .05, .40 if dummy else .21); add(f'{name}_apron', [ap(x0 + .022, 0, .014, 2 * hw - .03)] + [ap(x0 + .03 + dl / 2, s * (hw - .018), dl, .014) for s in (-1, 1)], 'vinyl_white', g)
    m = rbox((x0 + .013, 0, 0), (.006, 2 * hw - .034, .014), .002, (.03, .02, .03)); m.v[:, 2] += FLO(m.v[:, 0], m.v[:, 1]) + .036; add(f'{name}_apron_trim', m, 'stainless', g)
    fl_ = dl + .03; fr = rrect(x0 + .035 + fl_ / 2, 0, fl_, 2 * hw - .07, .03, .02); add(f'{name}_frame', [tube(np.stack([fr[:, 0], fr[:, 1], FLO(fr[:, 0], fr[:, 1]) + .024], 1), .008, 8, True)] + [tube(np.stack([q_ := np.linspace(x0 + .04, x0 + .03 + fl_, 12), np.full(12, y), FLO(q_, y) + .024], 1), .006, 7) for y in np.linspace(-hw + .2, hw - .2, 4)], 'iron', g)
    sp = []; nx, ny = max(2, int(L / .13)), int(2 * hw / .15)
    for i in range(nx):
        for j in range(ny):
            px, py = x0 + .075 + (L - .15) * i / (nx - 1), -hw + .09 + (2 * hw - .18) * j / (ny - 1); t = np.linspace(0, 3.5 * 2 * np.pi, 40); b0 = float(max(FLO(px + a, py + b) for a in (-.04, 0, .04) for b in (-.04, 0, .04))) + .012; h = float(zu(px, py)) - .006 - b0; top = near(np.array([[px, py, float(zu(px, py)) + ct]]))[0] if dummy else 1; h -= .02 if top < .03 else 0
            if h > .035: r = .036 - .010 * np.sin(np.pi * t / t[-1]); sp.append(tube(np.stack([px + r * np.cos(t), py + r * np.sin(t), b0 + h * t / t[-1]], 1), .0020, 5))
    add(f'{name}_springs', sp, 'iron', g)
    # backrest
    fx, fz, tx, tz, t0, t1 = back; H = tz - fz
    def lean(m, y0=0): m.warp(lambda x, y, z: (fx + (tx - fx) * (z / H) + x * (t0 + (t1 - t0) * np.clip(z / H, 0, 1)) + .010 * np.sin(np.pi * np.clip(z / H, 0, 1)) * 0 + .008 * (np.abs(y + y0) / hw) ** 4, y + y0, z + fz)); return m
    parts_ = [(-1, -hw / 2 - .0025, hw - .005), (1, hw / 2 + .0025, hw - .005)] if split else [(0, 0, 2 * hw)]
    for s, yc, w in parts_:
        n = {-1: '_L', 1: '_R', 0: ''}[s]; gb = g + '_back' + n
        m = rbox((.30, 0, H / 2), (.60, w, H), .05, (.12, .026, .026), 3); r0 = m.v.copy(); m.v[:, 0] = np.where(m.v[:, 0] < .3, m.v[:, 0], m.v[:, 0]); add(f'{name}_backrest{n}', X(lean(m, yc)), 'vinyl_white', gb)
        b = rbox((.90, 0, H / 2 - .005), (.14, w - .012, H - .02), .035, (.07, .03, .03), 2); add(f'{name}_backpanel{n}', lean(b, yc), 'vinyl_red', gb)
        wires = [tube(smooth_path([(.72 + .06 * math.sin(k * 1.9), y + (.022 if k % 2 else -.022), .05 + (H - .11) * k / 15) for k in range(16)], .012), .0018, 5) for y in np.linspace(-w / 2 + .08, w / 2 - .08, 5 if s else 9)]
        add(f'{name}_backsprings{n}', [lean(k, yc) for k in wires], 'iron', gb)
        for k, (yy, ww) in enumerate([(0, w - .15)] if s else [(-w / 4 - .01, w / 2 - .085), (w / 4 + .01, w / 2 - .085)]):
            hh = H - .175; q = quilt(ww, hh, .036, ww / round(ww / .052), .0075); v = q.v.copy(); q.v = np.stack([-v[:, 2] - .014, v[:, 1], v[:, 0] + hh / 2 + .055], 1); q.fix(); z = q.v[:, 2]; q.v = np.stack([fx + (tx - fx) * z / H + q.v[:, 0] + .008 * (np.abs(q.v[:, 1] + yc + yy) / hw) ** 4, q.v[:, 1] + yc + yy, z + fz], 1); add(f'{name}_backpleats{n}_{k}', X(q), 'vinyl_red', gb)
            p = rrect(yc + yy, .055 + hh / 2, ww + .006, hh + .006, .018, .016); p3 = np.stack([fx + (tx - fx) * p[:, 1] / H - .004 + .008 * (np.abs(p[:, 0]) / hw) ** 4, p[:, 0], p[:, 1] + fz], 1); add(f'{name}_backpiping{n}_{k}', X(tube(p3, .0045, 7, True)), 'vinyl_white', gb)
        if s: # grab cord on the back, for the people behind
            q = np.linspace(-1, 1, 25); zc_ = .335 - .035 * (1 - q ** 2); xb_ = fx + (tx - fx) * zc_ / H + t0 + (t1 - t0) * zc_ / H - .003 + .012 * (1 - q ** 6); add(f'{name}_cord{n}', [tube(np.stack([xb_, yc + q * (w / 2 - .10), zc_ + fz], 1), .0062, 8)] + [lathe(knob(.012, .012, .002), (xb_[k], yc + q[k] * (w / 2 - .10), zc_[k] + fz), (1, 0, 0), 14).at((-.006, 0, 0)) for k in (0, -1)], 'vinyl_white', gb)
        if s: # hinge plate and chrome side trim
            yy = yc + s * (w / 2 + .004); add(f'{name}_hinge{n}', [lathe(knob(.022, .008, .002), (fx + .075, yy, fz + .010), (0, s, 0), 24), rbox((fx + .080, yy + s * .002, fz - .03), (.030, .006, .09), .002, .02)], 'chrome', gb)
FT = lambda x, y: .553 - .030 * (x - 2.30) / .5 + .010 * (1 - (y / .74) ** 2)
seat('seat_front', 2.30, 2.835, 0, .735, FT, (2.725, .515, 2.812, .970, .155, .125), True, True)
RT = lambda x, y: .612 - .018 * (x - 3.27) / .4 
seat('seat_rear', 3.27, 3.72, 0, .640, RT, (3.625, .565, 3.735, .925, .140, .125), False, False, .064)

# ================================================================== lap belt
def lap(P): return smin(smin(smin(pel_raw(P), thighf(1)(P), .05), thighf(-1)(P), .05), abdo(P), .03)
ys = np.linspace(Y0 - .205, Y0 + .205, 40); th = np.radians(52 - 74 * (np.abs(ys - Y0) / .205) ** 3.2); mid = []
for y, a in zip(ys, th):
    c = np.array([2.60 + .03, y, .605]); d = V3(-math.cos(a) if a > -9 else 0, 0, math.sin(a)); d = V3(-math.cos(math.radians(52)), 0, math.sin(math.radians(52))); p = c + d * .22
    for _ in range(80): p = p - d * np.clip(lap(p[None])[0] - .0012, -.02, .02) * .8
    if lap(p[None])[0] < .004 and p[2] > .56: mid.append(p)
mid = np.array(mid); mid = np.array([mid[max(0, i - 2):i + 3].mean(0) for i in range(len(mid))]); print('belt over the lap', mid[0].round(3), mid[-1].round(3), len(mid)); anch = lambda s: V3(2.735, Y0 + s * .235, .530); path = smooth_path(np.concatenate([[anch(-1), V3(2.69, Y0 - .232, .56)], mid[1:-1:3], [V3(2.69, Y0 + .232, .56), anch(1)]]), .013); g = grad(lap, path, 2e-3); tn = np.gradient(path, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; g -= tn * np.einsum('ij,ij->i', g, tn)[:, None]; g /= np.linalg.norm(g, axis=1)[:, None]; wd = np.cross(tn, g); rows = []
for k in np.linspace(-1, 1, 7):
    p = path + wd * k * .0235
    for _ in range(6): d = lap(p); p = p + grad(lap, p, 1e-3) * np.maximum(.0016 - d, 0)[:, None]
    rows.append(p)
rows = np.stack(rows, 1); nn = grad(lap, rows.reshape(-1, 3), 2e-3).reshape(rows.shape); R = np.concatenate([rows + nn * .0014, rows[:, ::-1]], 1); belt = loft(R); add('lap_belt', belt, 'belt', 'belt')
i = 17 + len(path) // 2 - 12; o = path[i] + g[i] * .0075; F = np.stack([tn[i], wd[i], g[i]], 1); F[:, 1] = np.cross(F[:, 2], F[:, 0]); add('belt_buckle', [rbox((0, 0, .003), (.062, .056, .012), .004, .014).at(o, F), rbox((.004, 0, .0105), (.034, .040, .006), .0025, .014).at(o, F)], 'chrome', 'belt')

# ================================================================== doors
def door(s, n):
    g = f'door_{n}'; x0, x1, z0, z1 = 1.835, 2.968, .345, .905; cx, L = (x0 + x1) / 2, x1 - x0
    side = lambda m: m.flip(1) if s < 0 else m                                               # built on the right side (y > 0)
    A = lambda name, m, mt: add(f'{name}_{n}', side(join(m) if isinstance(m, list) else m), mt, g)
    bul = lambda x, z: .845 - .010 * np.sin(np.pi * np.clip((z - z0) / (z1 - z0), 0, 1))
    def trim(zc, h, r, t=.012, step=.028, xs=(x0, x1)): m = rbox(((xs[0] + xs[1]) / 2, 0, zc), (xs[1] - xs[0], t, h), r, (step, .02, step)); return m.warp(lambda x, y, z: (x, y + bul(x, z), z))
    A('door_trim_top', trim(.835, .135, .005), 'vinyl_white'); A('door_trim_kick', trim(.405, .115, .005), 'carpet')
    h = .285; m = rbox((0, 0, 0), (L, .020, h), .006, (.0105, .02, .028)); k = m.v[:, 1] < 0; m.v[:, 1] -= k * pleat(m.v[:, 0] + L / 2, L / 20, .007); m.warp(lambda x, y, z: (x + cx, y + bul(0, z + .6145) + .001, z + .6145)); A('door_trim_pleats', m, 'vinyl_red')
    for z, w in ((.7625, .007), (.4675, .007)): A(f'door_strip_{int(z * 1000)}', [rbox((cx, 0, z), (L - .004, .010, w), .0025, .03).warp(lambda x, y, z: (x, y + bul(x, z) - .008, z))], 'chrome')
    A('door_sill', rbox((cx, .8635, .9055), (L, .055, .024), .010, .026), 'vinyl_red'); A('door_window_felt', rbox((cx, .8925, .898), (L, .005, .022), .002, .03, 1), 'seal'); A('door_inner', rbox((cx, .8585, (z0 + z1) / 2), (L, .004, z1 - z0 - .01), .0015, .035, 1), 'chassis')
    ax0, ax1 = 2.36, 2.78; m = rbox(((ax0 + ax1) / 2, .794, .668), (ax1 - ax0, .078, .058), .022, (.022, .018, .018), 3); m.warp(lambda x, y, z: (x, y + .012 * np.clip((x - ax1 + .1) / .1, 0, 1) ** 2, z + .010 * np.sin((x - ax0) / (ax1 - ax0) * np.pi) * (z > .668))); A('armrest', m, 'vinyl_white'); A('armrest_base', rbox(((ax0 + ax1) / 2, .802, .634), (ax1 - ax0 - .012, .062, .014), .005, .025), 'chrome')
    def crank(x, z, a, l):
        o = V3(x, bul(x, z) - .004, z); d = V3(math.cos(a), 0, math.sin(a)); e = o + d * l + V3(0, -.034, 0); y = lambda k: V3(0, -k, 0)
        return [lathe([(.022, -.004), (.024, .002), (.021, .010), (.012, .016), (.009, .030), (.007, .033)], o, (0, -1, 0), 24), tube(smooth_path([o + y(.026), o + d * l * .4 + y(.032), o + d * l + y(.032)], .010), np.linspace(.0085, .006, len(smooth_path([o + y(.026), o + d * l * .4 + y(.032), o + d * l + y(.032)], .010))), 9, up=(0, 1, 0), flat=1.0)], lathe([(.0055, 0), (.0085, .003), (.0105, .012), (.010, .024), (.006, .030)], o + d * l + y(.034), (0, -1, 0), 16)
    a, b = crank(2.30, .700, math.radians(-160), .105); A('window_crank', a, 'chrome'); A('window_crank_knob', b, 'steer_white'); a, b = crank(1.985, .700, math.radians(-70), .070); A('vent_crank', a, 'chrome'); A('vent_crank_knob', b, 'steer_white')
    o = V3(2.86, bul(0, .80) - .006, .800); A('door_handle_in', [lathe([(.020, -.004), (.022, .002), (.019, .009), (.010, .012)], o, (0, -1, 0), 24), tube(smooth_path([o + V3(0, -.012, 0), o + V3(-.03, -.024, .003), o + V3(-.085, -.026, .002), o + V3(-.115, -.020, 0)], .010), .0065, 9)], 'chrome')
    A('lock_button', [lathe([(.004, 0), (.0042, .014), (.0062, .018), (.0062, .026), (.003, .029)], (2.90, .8455, .899), (0, 0, 1), 12)], 'chrome')
    # inside the door: window glass standing low, lifter arms, latch, rods
    m = rbox((2.40, .902, .668), (1.06, .0055, .445), .0022, .032, 1); A('door_glass', m, 'window')
    bar = lambda p, q, w=.024, t=.004: tube(smooth_path([p, q], .03), w / 2, 8, up=unit(np.cross(unit(np.subtract(q, p)), [0, 1, 0])), flat=t / w, sq=.4)
    A('lifter', [bar((2.13, .880, .480), (2.70, .880, .435)), bar((2.16, .884, .43), (2.66, .888, .60)), bar((2.66, .876, .43), (2.16, .876, .60)), bar((2.10, .893, .452), (2.76, .893, .452), .030, .006), lathe(knob(.055, .005, .001), (2.41, .870, .515), (0, 1, 0), 28), lathe(knob(.016, .022, .002), (2.30, .864, .700), (0, 1, 0), 16)], 'chassis')
    A('latch', [rbox((2.945, .872, .745), (.040, .022, .100), .004, .02), lathe([(.010, 0), (.0165, .001), (.0165, .009), (.010, .010)], (2.964, .878, .755), (1, 0, 0), 14)], 'iron')
    A('door_rods', [tube(smooth_path([(2.86, .868, .797), (2.90, .876, .792), (2.945, .876, .775)], .012), .003, 7), tube(smooth_path([(2.90, .866, .885), (2.901, .872, .85), (2.915, .878, .80), (2.945, .878, .785)], .014), .0028, 7), tube(smooth_path([(2.30, .872, .690), (2.35, .872, .60), (2.40, .870, .54)], .014), .005, 7)], 'stainless')
    A('door_hinges', [join([rbox((1.822, .880, z), (.030, .030, .060), .004, .02), lathe(knob(.007, .074, .001), (1.812, .892, z - .037), (0, 0, 1), 12)]) for z in (.48, .80)], 'iron')
both(door)
def quarter(s, n):
    side = lambda m: m.flip(1) if s < 0 else m; g = f'quarter_{n}'; x0, x1 = 3.072, 3.70; L = x1 - x0; cx = (x0 + x1) / 2; cut = lambda x: np.clip((x - 3.32) / .38, 0, 1)
    def low(m, y=.828): return m.warp(lambda x, yy, z: (x, yy + y - .115 * smooth01((x - 3.10) / .30), np.maximum(z, FLO(x, yy * 0 + .6) + .02 + .3 * (z - .49))))
    smooth01 = lambda k: (lambda c: c * c * (3 - 2 * c))(np.clip(k, 0, 1))
    m = rbox((cx, 0, .818), (L, .012, .105), .005, .028); add(f'quarter_top_{n}', side(low(m)), 'vinyl_white', g); m = rbox((0, 0, 0), (L, .020, .27), .006, (.0112, .02, .028)); k = m.v[:, 1] < 0; m.v[:, 1] -= k * pleat(m.v[:, 0] + L / 2, L / 12, .007); m.v += V3(cx, .001, .625); add(f'quarter_pleats_{n}', side(low(m)), 'vinyl_red', g); m = rbox((cx, 0, .7615), (L - .004, .010, .007), .0025, .03); m.v[:, 1] -= .008; add(f'quarter_strip_{n}', side(low(m)), 'chrome', g)
    m = rbox((cx, 0, .8755), (L, .046, .018), .008, .028); m.v[:, 1] += .015; add(f'quarter_sill_{n}', side(low(m)), 'vinyl_red', g)
both(quarter)

# ================================================================== roof lining, visors, mirror, shelf, carpet, pedals, window frame
def lining(x, y): return 1.334 - .055 * (np.abs(y) / .60) ** 2.6 - .050 * np.clip((2.62 - x) / .40, 0, 1) ** 2 - .030 * np.clip((x - 3.02) / .42, 0, 1) ** 2
m = rbox((2.83, 0, 0), (1.18, 1.18, .008), .003, (.029, .032, .02), 1); m.warp(lambda x, y, z: (x, y, z + lining(x, y) - .004 )); add('headliner', m, 'vinyl_white', 'roof_lining')
add('headliner_bows', [tube([(x, y, lining(x, y) - .0085) for y in np.linspace(-.575, .575, 30)], .0028, 6) for x in (2.358, 2.594, 2.83, 3.066, 3.302)], 'stainless', 'roof_lining')
def visor(s, n):
    m = rbox((0, 0, 0), (.150, .44, .016), .007, (.022, .026, .02)); m.warp(lambda x, y, z: (x + 2.335, y + s * .315, z + lining(x + 2.335, y + s * .315) - .030 + .004 * (x / .07) ** 2)); add(f'visor_{n}', m, 'vinyl_white', 'visor_' + n); zz = lambda x, y: float(lining(np.array([x]), np.array([y]))[0]); add(f'visor_rod_{n}', tube(smooth_path([(2.255, s * .06, zz(2.255, .06) - .012), (2.258, s * .075, zz(2.258, .075) - .028), (2.264, s * .11, zz(2.264, .11) - .030), (2.266, s * .30, zz(2.266, .3) - .030), (2.266, s * .52, zz(2.266, .52) - .029)], .014), .0042, 8), 'chrome', 'visor_' + n)
both(visor)
F = frame(unit(V3(1, -.25, -.12)), (0, 0, 1)); add('mirror_back', rbox((0, 0, -.006), (.058, .235, .016), .007, .02).at((2.225, 0, 1.222), F), 'chrome', 'mirror'); add('mirror_glass', rbox((0, 0, .0025), (.050, .226, .003), .0012, .02).at((2.225, 0, 1.222), F), 'stainless', 'mirror'); add('mirror_stem', tube(smooth_path([(2.216, 0, 1.226), (2.206, 0, 1.250), (2.222, 0, 1.284)], .008), .0055, 9), 'chrome', 'mirror')
add('rear_shelf', rbox((3.93, 0, .922), (.32, 1.26, .014), .005, .03), 'vinyl_red', 'shelf'); add('shelf_speaker', [rbox((3.94, 0, .930), (.115, .26, .007), .003, .02)] + [rbox((3.90 + i * .0135, 0, .935), (.005, .235, .005), .0015, .03, 1) for i in range(7)], 'aluminum', 'shelf')
def fl(x, y): return np.maximum(np.maximum(FLO(x, y), np.maximum(FLO(x, y - .012), FLO(x, y + .012))) + .014, .3135 + np.clip((1.872 - x) * .49, 0, 1))
m = rbox((2.585, 0, 0), (1.77, 1.54, .009), .003, .033, 1); m.warp(lambda x, y, z: (x, y, z + fl(x, y) - .0045)); add('carpet', m, 'carpet', 'carpet')
fo = V3(1.892, Y0 + .112, .325); fd_, fu = V3(-.894, 0, .447), V3(.447, 0, .894); PF = np.stack([fd_, V3(0, 1, 0), fu], 1); PF = PF if np.linalg.det(PF) > 0 else PF * [1, -1, 1]; add('pedal_gas', [rbox((0, 0, 0), (.165, .062, .008), .003, .02).at(fo + fd_ * .155 - fu * .0075, PF)] , 'seal', 'pedals')
bp = V3(1.790, Y0 - .03, .470); add('pedal_brake', [rbox((0, 0, 0), (.062, .125, .012), .005, .018).at(bp, PF)] + [rbox((k, 0, .0065), (.006, .112, .004), .0015, .03, 1).at(bp, PF) for k in (-.02, -.01, 0, .01, .02)], 'seal', 'pedals'); add('pedal_arms', [tube(smooth_path([bp - fu * .006, bp + V3(-.035, 0, .02), V3(1.728, Y0 - .02, .58), V3(1.735, Y0 - .02, .67)], .02), .008, 8, up=(0, 1, 0), flat=.6)], 'chassis', 'pedals')
# windshield inner frame
xb = lambda y: 1.600 + .392 * (np.abs(y) / .775) ** 2.3
base = [(xb(y) + .022, y, .982) for y in np.linspace(-.742, .742, 41)]; add('screen_frame_base', tube(smooth_path(base, .024), .010, 9, up=(0, 0, 1), flat=1.5), 'stainless', 'screen_frame')
head_ = smooth_path([(2.246 - .012 * (1 - (y / .57) ** 2), y, 1.283 - .036 * (abs(y) / .57) ** 3) for y in np.linspace(-.57, .57, 21)], .024); add('screen_frame_head', tube(head_, .011, 9, up=(0, 0, 1), flat=1.4), 'stainless', 'screen_frame')
def pillar(s, n): add(f'screen_pillar_{n}', tube(smooth_path([(2.008, s * .742, .982), (2.064, s * .712, 1.045), (2.136, s * .652, 1.138), (2.204, s * .588, 1.212), (2.250, s * .555, 1.244)], .022), .012, 9, up=(0, 1, 0), flat=1.3), 'stainless', 'screen_frame')
both(pillar)
n = sum(len(o.data.vertices) for o in C.objects); print(TOT); print('cabin', len(C.objects), 'parts', n, 'vertices', f'{time.time() - T0:.0f} s'); save(C, 'cabin')
