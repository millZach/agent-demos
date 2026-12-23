"""The other four lamps: moderator, candle lantern, wall bracket, forged iron lamp."""
import math, random
import numpy as np


def register(g): globals().update({k: v for k, v in g.items() if not k.startswith('__')})


# ------------------------------------------------------------------ 3. moderator lamp, painted porcelain, frosted globe
def moderator():
    A = 'LMP_moderator'; col = new(A); B = MB(); b = M['brass']; p = M['porcelain']
    # brass mount with four pad feet
    B.lathe(prof([(.0002, .0140), (.050, .0140, .002), (.0590, .0120, .001), (.0605, .0126, .0008), (.0605, .0162, .0008), (.0560, .0180, .001), (.0550, .0225, .002), (.0490, .0270, .002), (.0470, .0320, .001), (.0480, .0332, .0005), (.0480, .0350, .0005), (.0440, .0358, .0008), (.0400, .0360)]), b, seg=112)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; c = (.0520 * math.cos(a), .0520 * math.sin(a), 0)
        B.lathe(prof([(.0002, .0002), (.0100, .0002, .002), (.0125, .0040, .003), (.0095, .0090, .003), (.0078, .0150)]), b, seg=28, c=c)
    # porcelain vase
    B.lathe(join(prof([(.0380, .0352), (.0415, .0360, .001), (.0420, .0400, .0015)]), curve([(.0420, .0400), (.0400, .0480), (.0385, .0600), (.0420, .0800), (.0520, .1080), (.0625, .1400), (.0665, .1680), (.0630, .1920), (.0530, .2120), (.0440, .2230), (.0415, .2290)], 8), prof([(.0415, .2290), (.0425, .2310, .001), (.0380, .2325)])), p, seg=112)
    # brass top mount, gallery of the lamp
    B.lathe(prof([(.0300, .2310), (.0440, .2310, .0006), (.0455, .2325, .0006), (.0455, .2350, .0006), (.0430, .2362, .001), (.0400, .2420, .003), (.0300, .2470, .003), (.0250, .2520, .002), (.0240, .2560, .001), (.0260, .2572, .0005), (.0260, .2592, .0005), (.0225, .2610, .001), (.0225, .2650, .001), (.0190, .2660)]), b, seg=96)
    # key for the clockwork
    d = np.array([math.cos(-.9), math.sin(-.9), 0]); o0 = d * .042 + [0, 0, .2395]
    B.tube([o0 - d * .01, o0 + d * .016], .0020, b, seg=10)
    kp = []
    for t in np.linspace(0, TAU, 40, endpoint=False):
        r = .0085 * abs(math.cos(t)) ** .5; kp.append(o0 + d * (.0195 + .0045 * math.sin(t) * abs(math.cos(t)) ** .3) + np.array([-d[1], d[0], 0]) * r * np.sign(math.cos(t)) + [0, 0, 0])
    B.tube(kp, .0016, b, seg=8, closed=True, squash=.8)
    # round burner: drum, pierced air band, globe gallery
    zb = .2650
    B.lathe(prof([(.0190, zb), (.0215, zb + .001, .0008), (.0225, zb + .006, .001), (.0225, zb + .0085)]), M['burner'], seg=72)
    B.pierced((.0225, zb + .0085), (.0225, zb + .0185), 32, 2, M['burner'], hole=.62)
    B.lathe(prof([(.0195, zb + .003), (.0195, zb + .022)]), M['void'], seg=32)
    B.lathe(prof([(.0180, zb + .0185), (.0225, zb + .0185, .0005), (.0390, zb + .0200, .002), (.0470, zb + .0240, .001), (.0480, zb + .0300, .0006), (.0470, zb + .0302, .0005), (.0455, zb + .0250, .001), (.0385, zb + .0220, .002), (.0240, zb + .0205, .001), (.0225, zb + .0330, .001), (.0215, zb + .0332, .0004), (.0212, zb + .0220)]), M['burner'], seg=96)
    for k in range(18):   # crown of small lobes round the globe gallery
        a = TAU * k / 18; c = np.array([.0476 * math.cos(a), .0476 * math.sin(a), zb + .0305]); t_ = np.array([-math.sin(a), math.cos(a), 0]); th = np.linspace(0, math.pi, 12)
        B.tube(c + np.outer(.0070 * np.cos(th), t_) + np.outer(.0065 * np.sin(th), [0, 0, 1]), .0010, M['burner'], seg=7)
    # round wick between two tubes
    zw = zb + .0390
    B.lathe(prof([(.0118, zb + .02), (.0118, zw - .0035, .0004), (.0110, zw - .0035, .0004), (.0110, zb + .02)]), M['burner'], seg=48, soot=lambda R, Z: ss(zw - .012, zw - .003, Z) * .9)
    B.lathe(prof([(.0075, zb + .02), (.0075, zw - .0030, .0004), (.0068, zw - .0030, .0004), (.0068, zb + .02)]), M['burner'], seg=48, soot=lambda R, Z: ss(zw - .012, zw - .003, Z) * .9)
    B.lathe(prof([(.0106, zb + .02), (.0106, zw, .0005), (.0082, zw, .0005), (.0082, zb + .02)]), M['wick'], seg=60, soot=lambda R, Z: ss(zw - .005, zw - .0003, Z), mod=lambda T, R, Z: (R, Z + .0004 * np.sin(9 * T) * (Z > zw - .002)))
    o = B.build(A, col, wob=.0004, wobscale=14, seed=21)
    chimney(A, col, o, zb + .0215, .0205, .500 - zb - .0215, .0250, .0165, .0150, t=.0014, bz=.19, nz=.34, seed=22, soot_top=.8)
    S = MB(); zc = zb + .0235 + .0690; R0 = .0755; zf = zb + .0232
    out = join(prof([(.0415, zf), (.0425, zf + .003, .001), (.0418, zf + .006)]), curve([(.0418, zf + .006), (.0540, zf + .0135), (.0680, zf + .0290), (.0752, zf + .0500), (.0762, zf + .0700), (.0715, zf + .0920), (.0610, zf + .1110), (.0475, zf + .1235), (.0390, zf + .1290), (.0365, zf + .1330)], 7), prof([(.0365, zf + .1330), (.0378, zf + .1365, .001), (.0415, zf + .1400)]))
    d2 = np.gradient(out, axis=0); d2 /= np.linalg.norm(d2, axis=1)[:, None]; inn = out - np.stack([d2[:, 1], -d2[:, 0]], -1) * .0021
    S.lathe(join(out, prof([out[-1], (out[-1] + inn[-1]) / 2 + [.0004, .0009], inn[-1]]), inn[::-1], [out[0]]), M['frost'], seg=96, soot=lambda R, Z: .16 * ss(zf + .11, zf + .142, Z))
    s = S.build(A + '__globe', col, wob=.0006, wobscale=11, seed=23); s.parent = o
    fl = flame(A, col, (0, 0, zw), o, M['flame'], w=.0205, d=.0200, h=.034, wick_w=.0205, wick_d=.0205, kind='round', ballr=.007)
    finish(A, col, 'standing', fl, light(A, col, fl, 14.0, dz=.016, near=(.040, .062), floor=.006), note='Moderator lamp: painted porcelain body, round burner, frosted globe. Origin bottom centre.')


# ------------------------------------------------------------------ 5. square candle lantern
def lantern():
    A = 'LMP_lantern'; col = new(A); B = MB(); m = M['tin']; W = .0560; z0, z1 = .0140, .1680
    # tray floor with a turned-up rim, four ball feet
    B.box((0, 0, .0105), (.1220, .1220, .0050), m, b=.0018); B.box((0, 0, .0145), (.1150, .1150, .0050), m, b=.0016)
    for sx in (-1, 1):
        for sy in (-1, 1): B.lathe(prof([(.0002, .0002), (.0045, .0006, .002), (.0055, .0040, .002), (.0035, .0085)]), m, seg=20, c=(sx * .053, sy * .053, 0))
    # corner posts: folded L of tin
    for k in range(4):
        a = k * math.pi / 2
        q = [(-W, -W + .0125), (-W, -W + .009), (-W, -W + .004), (-W, -W + .0012), (-W + .0004, -W + .0004), (-W + .0012, -W), (-W + .004, -W), (-W + .009, -W), (-W + .0125, -W)]
        zz = np.linspace(z0, z1, 16); bend = random.Random(k).uniform(-.0008, .0008)
        P = np.array([[(x + bend * math.sin(z * 24), y + bend * math.sin(z * 17 + 1), z) for z in zz] for x, y in q])
        B.sheet(rotz(P, a), .0011, m)
    # rails top and bottom, door frame on the front with hinge barrels and a turn latch
    for k in range(4):
        a = k * math.pi / 2; c, s = math.cos(a), math.sin(a)
        for z, h in ((z0 + .0070, .0130), (z1 - .0060, .0140)):
            p = rotz(np.array([[0, -W, z]]), a)[0]; B.box(p, (.1080, .0016, h), m, b=.0006, rot=a)
    fy = -W - .0022
    for x in (-.0405, .0405): B.box((x, fy, .0915), (.0095, .0018, .1300), m, b=.0007)
    for z in (.0305, .1525): B.box((0, fy, z), (.0905, .0018, .0095), m, b=.0007)
    for z in (.050, .132): B.lathe(prof([(.0002, -.009), (.0023, -.009, .0005), (.0023, .009, .0005), (.0002, .009)]), m, seg=16, c=(-.0475, fy - .0008, z))
    B.tube(curve([(.0400, fy - .001, .0930), (.0440, fy - .0060, .0930), (.0500, fy - .0060, .0915), (.0545, fy - .0030, .0890)], 5), .0013, M['iron'], seg=8)
    B.lathe(prof([(.0002, -.0005), (.0034, 0, .0008), (.0002, .0022)]), m, seg=18, c=(.0400, fy - .001, .0930), axis='y')
    # wire guards on the sides and back
    for k in (1, 2, 3):
        a = k * math.pi / 2
        for z in (.066, .117): B.tube(rotz(curve([(-W + .001, -W - .0010, z), (-.03, -W - .0052, z), (.0, -W - .0058, z + .0008), (.03, -W - .0052, z), (W - .001, -W - .0010, z)], 5), a), .00085, M['iron'], seg=7)
    # roof: eave, four-sided pitched cap with folded hips, pierced chimney, smoke cap, ring
    B.box((0, 0, z1 + .0010), (.1230, .1230, .0036), m, b=.0014)
    def sq(h, z, p=7.0):   # rounded square ring, 64 points
        t = np.linspace(0, TAU, 64, endpoint=False) + TAU / 128; c, s = np.cos(t), np.sin(t); k = (np.abs(c) ** p + np.abs(s) ** p) ** (-1 / p); return np.stack([h * k * c, h * k * s, 0 * t + z], -1)
    rows = [sq(h, z1 + z, p) for h, z, p in ((.0600, .0020, 12), (.0600, .0034, 12), (.0585, .0050, 12), (.0480, .0125, 11), (.0370, .0215, 9), (.0275, .0305, 6), (.0225, .0350, 3.5), (.0212, .0368, 2.2), (.0210, .0385, 2.0))]
    B.grid(np.stack(rows, 1), m, cu=True, soot=np.broadcast_to(np.linspace(.0, .25, 9), (64, 9)))
    zc = z1 + .0385
    B.lathe(prof([(.0208, 0), (.0222, .0004, .0004), (.0222, .0020, .0004), (.0210, .0026, .0004)]), m, seg=64, c=(0, 0, zc))
    B.pierced((.0208, zc + .0024), (.0208, zc + .0224), 20, 3, m, hole=.55, t=.0007, soot=.35)
    B.lathe(prof([(.0190, zc), (.0190, zc + .022)]), M['void'], seg=32)
    B.lathe(prof([(.0190, zc + .0222), (.0285, zc + .0206, .0006), (.0292, zc + .0218, .0005), (.0220, zc + .0275, .003), (.0090, zc + .0325, .003), (.0050, zc + .0345, .001), (.0002, zc + .0350)]), m, seg=64, soot=lambda R, Z: .3 * ss(.02, .028, R))
    zt = zc + .0345
    B.tube(curve([(-.0045, 0, zt - .002), (-.0045, 0, zt + .003), (0, 0, zt + .0062), (.0045, 0, zt + .003), (.0045, 0, zt - .002)], 5), .0013, M['iron'], seg=8)
    rr = (.2815 - zt - .0030) / 2; B.tube(np.stack([rr * np.cos(np.linspace(0, TAU, 48, endpoint=False)), .16 * rr * np.sin(np.linspace(0, TAU, 48, endpoint=False)), zt + .0030 + rr + rr * np.sin(np.linspace(0, TAU, 48, endpoint=False))], -1), .0019, M['iron'], seg=10, closed=True)
    # candle socket and stub
    B.lathe(prof([(.0002, .0172), (.0250, .0172, .001), (.0270, .0195, .0006), (.0265, .0200, .0004), (.0240, .0182, .001), (.0130, .0184, .001), (.0126, .0330, .0005), (.0119, .0330, .0004), (.0119, .0200)]), M['tin_plain'], seg=60)
    wt = candle(B, .0220, .0760, .0110, 8, [(-1.7, .040, .0024, .0034), (-.8, .026, .0021, .0028), (.6, .047, .0024, .0032), (2.0, .036, .0022, .0028), (3.4, .044, .0024, .0033)], seg=88, rows=70)
    for (a, r, s_, h) in ((-1.7, .019, .0055, .0022), (.6, .020, .0050, .0020), (3.3, .019, .0060, .0024)): blob(B, (r * math.cos(a), r * math.sin(a), .0184), s_, h, M['wax_cold'], seed=int(a * 50) + 100)
    o = B.build(A, col, wob=.0011, wobscale=11, dents=[((.040, -.030, .188), .016, (-.0028, .0016, -.0034)), ((-.052, -.050, .020), .015, (.0022, .0018, 0)), ((-.056, .02, .115), .016, (.0020, 0, 0)), ((.0, -.0285, zc + .024), .010, (0, .0022, -.0020))], seed=31)
    Gs = MB()
    for k in range(4):
        a = k * math.pi / 2; y = -W + .0016 if k else fy + .0014; h = .0500 if k else .0375; z_a, z_b = (.0200, .1600) if k else (.0330, .1500)
        U, V = np.meshgrid(np.linspace(-h, h, 9), np.linspace(z_a, z_b, 12), indexing='ij')
        Gs.sheet(rotz(np.stack([U, y + .0005 * np.sin(U * 60 + k) * np.sin(V * 45 + k), V], -1), a), .0014, M['pane'], soot=.10 + .55 * ss(.100, .165, V) * (.6 + .4 * np.cos(U * 40)))
    g = Gs.build(A + '__glass', col, seed=33); g.parent = o
    fl = flame(A, col, wt, o, M['flame'], w=.0086, d=.0082, h=.028, wick_w=.0026, wick_d=.0026, kind='round', ballr=.0065)
    finish(A, col, 'standing', fl, light(A, col, fl, 4.5, dz=.013, radius=.010, near=None), note='Japanned tin candle lantern, door in front (-Y), ring on top. Origin bottom centre; hang it by the ring at the top.')


# ------------------------------------------------------------------ 7. wall lamp on a hinged bracket
def bracket():
    A = 'LMP_bracket'; col = new(A); B = MB(); ir = M['iron']; b = M['brass_old']; ya = -.165; zr = -.105
    # wall plate: shaped, three screws
    V = np.linspace(-1, 1, 25); U = np.linspace(-1, 1, 9)
    hw = .0165 * (1 - .28 * np.cos(V * math.pi) ** 2 * (np.abs(V) > .35)) * np.sqrt(np.clip(1 - (np.abs(V).clip(.86) - .86) ** 2 / .0197, 0, 1)) + .0003
    B.sheet(np.array([[(u * w, -.0022, -.070 + .080 * v) for v, w in zip(V, hw)] for u in U]), .0040, ir)
    for z in (0, -.140): B.lathe(prof([(.0002, .0024), (.0030, .0020, .001), (.0046, .0002), (.0046, -.001)]), ir, seg=18, c=(0, -.0040, z), axis='y')
    # hinge knuckles and pin
    for z, h in ((-.045, .010), (-.0725, .008), (-.100, .010)): B.lathe(prof([(.0002, -h), (.0060, -h, .001), (.0060, h, .001), (.0002, h)]), ir, seg=24, c=(0, -.0120, z))
    B.lathe(prof([(.0002, -.0625), (.0022, -.0620, .001), (.0022, .0, .0005), (.0040, .002, .001), (.0030, .006, .001), (.0002, .0075)]), ir, seg=16, c=(0, -.0120, -.0330))
    # arm and scroll brace, square bar
    sq = dict(square=True)
    B.tube(curve([(0, -.014, -.0725), (0, -.050, -.0745), (0, -.085, -.0830), (0, ya + .0480, zr)], 7), .0042, ir, **sq)
    t = np.linspace(0, 1, 46); sp = []
    for q in t:
        a = -1.9 + q * 8.2; r = .0225 * (1 - q) ** .8 + .0040; sp.append((0, -.0640 + r * math.cos(a) * 1.05, -.1090 + r * math.sin(a)))
    B.tube(np.array(sp), .0030 - .0008 * t, ir, **sq); B.tube(curve([(0, -.014, -.100), (0, -.024, -.128), (0, -.050, -.1385), tuple(sp[0])], 7), .0032, ir, **sq)
    # ring that carries the font
    B.lathe(prof([(.0482, -.0060), (.0512, -.0060, .0008), (.0512, .0060, .0008), (.0482, .0060, .0006), (.0482, -.0060)]), ir, seg=80, c=(0, ya, zr))
    B.lathe(join(prof([(.0002, -.0560), (.0040, -.0550, .001), (.0055, -.0510, .001), (.0040, -.0470, .001), (.0080, -.0450, .001)]), curve([(.0080, -.0450), (.0260, -.0400), (.0420, -.0250), (.0475, -.0050), (.0478, .0040)], 6), prof([(.0478, .0040), (.0530, .0066, .0006), (.0532, .0084, .0006), (.0490, .0094, .0008)]),
                 curve([(.0490, .0094), (.0440, .0190), (.0330, .0260), (.0230, .0290)], 6), prof([(.0230, .0290), (.0195, .0300, .001), (.0192, .0345, .0006), (.0150, .0350)])), b, seg=96, c=(0, ya, zr))
    zw, zs, r0 = burner(B, zr + .0365, .92, wheel=-.8, c=(0, ya), wick_w=.0145, seed=17)
    # reflector: dished, ribbed, on a stalk from the ring
    yr = ya + .0640; zrf = zw + .020
    B.tube(curve([(0, ya + .0500, zr), (0, ya + .0700, zr + .012), (0, yr + .0140, zr + .050), (0, yr + .0100, zrf - .020)], 6), .0026, ir, seg=8, squash=.6)
    rib = lambda T, R, Z: (R, Z + .0010 * np.cos(R * 900) * ss(.012, .022, R) * (1 - ss(.056, .062, R)))
    f = join(prof([(.0002, 0), (.012, .0002)]), curve([(.012, .0002), (.022, .0010), (.032, .0026), (.044, .0055), (.056, .0098), (.0620, .0128)], 14))
    pr = join(f, prof([f[-1], (.0655, .0135, .0008), (.0668, .0128, .0006), (.0655, .0115, .0006), (.0620, .0112)]), f[::-1] * [1, 1] + [0, -.0013])
    B.lathe(pr, M['reflector'], seg=112, c=(0, yr + .0125, zrf), axis='y', mod=rib, soot=lambda R, Z: .10 * ss(.02, .06, R))
    o = B.build(A, col, wob=.0006, wobscale=13, dents=[((.045, yr, zrf + .030), .012, (0, .0022, 0))], seed=41)
    chimney(A, col, o, zs, r0 - .0004, .195, .0305, .0198, .0168, c=(0, ya), seed=42)
    fl = flame(A, col, (0, ya, zw), o, M['flame'], w=.0186, d=.0084, h=.032, wick_w=.0150, rot=.05)
    finish(A, col, 'wall', fl, light(A, col, fl, 9.0, dz=.0135, near=(.042, .120)), note='Origin at the upper screw on the wall plane (y=0). Hinge pin at x=0 y=-0.012; the lamp is built square to the wall and is one piece.')


# ------------------------------------------------------------------ 8. forged iron cruse
def iron():
    A = 'LMP_iron'; col = new(A); B = MB(); m = M['iron']; rot = -.42
    def pan(z, s, dep, soot0):
        """leaf-shaped open pan: round at the back, drawn to a pinched spout at +X"""
        n = 72; th = np.linspace(0, TAU, n, endpoint=False)
        rim = []
        for a in th:
            c, sn = math.cos(a), math.sin(a); r = .0400
            k = max(0, c) ** 3.2; x = r * c + .050 * k; y = r * sn * (1 - .30 * ss(.2, 1, c))
            rim.append((x * s, y * s, z + .0085 * k * s + .0010 * math.sin(3 * a)))
        rim = np.array(rim); rows = []
        for q in np.linspace(0, 1, 13):    # q 0 rim, 1 floor centre
            k = 1 - .36 * ss(0, .55, q) - .64 * ss(.45, 1, q) ** 1.0; k = max(k, .0005)
            r2 = rim.copy(); r2[:, 0] = (rim[:, 0] - .002) * k + .002; r2[:, 1] *= k; dz = dep * ss(0, .72, q); r2[:, 2] = z + (rim[:, 2] - z) * (1 - q) ** 1.5 - dz; rows.append(r2)
        P = np.stack(rows, 1); Pi = P.copy(); Pi[:, :, 2] += .0017; Pi[:, :, :2] *= .965; Pi[:, 0, 2] -= .0012
        so = np.clip(ss(.045 * s, .085 * s, P[:, :, 0]) * soot0, 0, 1)
        lipm = (P[:, :1] + Pi[:, :1]) / 2; lipm[:, :, 2] += .0009
        B.grid(np.concatenate([rotz(P[:, ::-1], rot), rotz(lipm, rot), rotz(Pi, rot)], 1), m, cu=True, soot=np.concatenate([so[:, ::-1], so[:, :1], np.clip(so + .10, 0, 1)], 1))
        return rim
    zu, zl = -.2550, -.2920
    ru = pan(zu, .96, .0175, .8); pan(zl, 1.0, .0170, .25)
    # flat back bar from the lower pan, over the top, with a curled ratchet that holds the upper pan
    bar = curve([(-.0395, 0, zl - .004), (-.0420, 0, zl + .02), (-.0425, 0, zl + .07), (-.0415, 0, zl + .115), (-.0360, 0, zl + .1330), (-.0200, 0, zl + .1370), (0, 0, zl + .1365), (.0080, 0, zl + .1350)], 7)
    B.tube(rotz(bar, rot), .0075, m, seg=14, squash=.27, up=(0, 1, 0))
    B.tube(rotz(curve([(-.0400, 0, zu + .012), (-.0300, 0, zu + .0230), (-.0180, 0, zu + .0290), (-.0110, 0, zu + .0240), (-.0135, 0, zu + .0170), (-.0190, 0, zu + .0190)], 6), rot), .0026, m, square=True)
    B.tube(rotz(np.array([(-.0370, 0, zu - .004), (-.0400, 0, zu + .006), (-.0410, 0, zu + .020)]), rot), .0060, m, seg=10, squash=.35, up=(0, 1, 0))
    # swivel eye, twisted hanger with spike and side hook
    zt = zl + .1365
    B.lathe(prof([(.0002, -.0060), (.0036, -.0055, .001), (.0030, -.0030, .0006), (.0016, -.0025), (.0016, .0040), (.0002, .0045)]), m, seg=16, c=(0, 0, zt))
    B.tube(ring_path(.0072, plane='xz', cz=zt + .0105), .0019, m, seg=9, closed=True)
    B.tube(ring_path(.0070, plane='yz', c=(0, 0), cz=zt + .0215), .0020, m, seg=9, closed=True)
    z0 = zt + .0285
    B.tube(np.stack([np.zeros(60), .0004 * np.sin(np.linspace(0, 6, 60)), np.linspace(z0, -.030, 60)], -1), .0030, m, square=True, twist=15.0)
    B.tube(curve([(0, 0, -.034), (0, 0, -.016), (.001, 0, -.005), (.0065, 0, .0), (.0130, 0, -.0045), (.0150, 0, -.0140), (.0125, 0, -.0200)], 7), np.linspace(.0032, .0013, 43), m, square=True)
    # fish oil and a rush wick lying in the spout
    B.grid(np.stack([rotz(np.stack([.0355 * .96 * np.cos(np.linspace(0, TAU, 40, endpoint=False)) * k + .003, .0330 * .96 * np.sin(np.linspace(0, TAU, 40, endpoint=False)) * k, np.full(40, zu - .0075)], -1), rot) for k in (1, .5, .001)], 1), M['lampoil'], cu=True)
    w = curve([(-.012, .006, zu - .0085), (.012, -.003, zu - .0070), (.040, .001, zu - .0020), (.066, 0, zu + .0078), (.0805, 0, zu + .0128), (.0835, 0, zu + .0170)], 7)
    B.tube(rotz(w, rot), np.linspace(.0021, .0016, len(w)), M['wick'], seg=9, soot=np.broadcast_to(np.concatenate([[.0], ss(.62, .97, np.linspace(0, 1, len(w) + 2)), [1]]), (9, len(w) + 4)))
    o = B.build(A, col, wob=.0010, wobscale=24, seed=51)
    at = rotz(w[-1:], rot)[0]
    fl = flame(A, col, tuple(at - [0, 0, .001]), o, M['flame'], w=.0115, d=.0100, h=.038, wick_w=.0038, wick_d=.0034, kind='round', lean=(.0022, -.0008), rot=rot, ballr=.007)
    finish(A, col, 'hanging', fl, light(A, col, fl, 4.0, dz=.017, radius=.011, near=None), note='17th century double cruse of forged iron, open flame at the spout. Origin at the hook it hangs by, reaches down to about z=-0.32. Swings about its origin. Hangs free: it reaches 0.04 behind the hook, so keep a wall 0.05 or more behind it.')
