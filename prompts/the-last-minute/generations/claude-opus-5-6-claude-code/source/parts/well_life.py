"""The Well: what tells the decades apart. Lamps of every decade, the cage round 2020 and the things people left on the walkways. Owner: well.
Everything is built standing on z = 0, facing -Y, and set down with Kit.take(). Used by parts/well.py only."""
from common import *
TAU = 2 * math.pi
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

# ------------------------------------------------------------------ lamps, one design per decade
KIND = {2020: 'tube', 2010: 'twin', 2000: 'fluo', 1990: 'jar', 1980: 'bell', 1970: 'globe', 1960: 'saucer', 1950: 'cone', 1940: 'bulb'}
DROP = dict(tube=.38, twin=.38, fluo=.40, jar=.68, bell=.66, globe=.66, saucer=.66, cone=.64, bulb=.62)      # the real light sits this far below the hook, just under the glass
def kind(dec): return KIND.get(dec, 'tube' if dec > 2020 else 'bulb')
def cage(K, r0, z0, r1, z1, r2, z2, mat='dark', n=8, hoops=2, w=.006):
    for q in np.arange(n) * TAU / n: K.tube([(r0 * math.cos(q), r0 * math.sin(q), z0), (r1 * math.cos(q), r1 * math.sin(q), z1), (r2 * math.cos(q), r2 * math.sin(q), z2), (0, 0, z2 - .025)], w, mat, 4, .05)
    for i in range(hoops): u = (i + .7) / (hoops + .3); r = r0 + (r1 - r0) * u + .003; z = z0 + (z1 - z0) * u; K.ring([(r - .005, z), (r + .005, z), (r, z + .008)], mat, 20, 'Z')
def roofed(K, L, half, y, z, r, glass=None):
    K.cyl((-half, y, z), (half, y, z), r, L, 14, .004); [K.cyl((sx * half, y, z), (sx * (half + .1), y, z), r + .016, 'paint2', 14, .01) for sx in (-1, 1)]
def wires(K, half, y, z, r, n=9):
    for x in np.linspace(-half, half, n): K.tube([(x, y + r * math.cos(a), z + r * math.sin(a)) for a in np.radians(np.linspace(-215, 35, 10))], .0045, 'dark', 4)
    for a in (-90, -40, -140): K.cyl((-half, y + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))), (half, y + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))), .0045, 'dark', 4)
def lampmesh(K, k, L):
    """origin = the hook at the end of the arm"""
    if k in ('tube', 'twin', 'fluo'):
        z = -.27
        if k == 'tube': roofed(K, L, .62, 0, z, .062); wires(K, .62, 0, z, .092); w, half = .105, .70
        if k == 'twin': [roofed(K, L, .44, sy * .085, z, .045) for sy in (-1, 1)]; [wires(K, .44, sy * .085, z, .068, 6) for sy in (-1, 1)]; w, half = .175, .56
        if k == 'fluo': [K.cyl((-.78, sy * .105, z), (.78, sy * .105, z), .034, L, 12, .004) for sy in (-1, 1)]; [K.box((.05, .29, .11), (sx * .80, 0, z + .02), 'white', .01) for sx in (-1, 1)]; w, half = .062, .84      # two bare tubes beside a slim body, so that they show from above too
        pr = [(-w, z + .02), (-w * .55, z + .10), (w * .55, z + .10), (w, z + .02), (w + .006, z + .028), (w * .6, z + .112), (-w * .6, z + .112), (-w - .006, z + .028)] if k == 'fluo' else [(w * math.cos(a), z + .09 * math.sin(a) + .015) for a in np.radians(np.linspace(35, 145, 9))] + [(w * 1.05 * math.cos(a), z + .097 * math.sin(a) + .02) for a in np.radians(np.linspace(145, 35, 9))]
        n = len(pr); i = np.arange(n); K.put([(x, u, v) for x in (-half, half) for u, v in pr], [np.stack([i, (i + 1) % n, (i + 1) % n + n, i + n], 1)], 'white' if k == 'fluo' else 'galv')
        for sx in (-1, 1): K.bar((sx * .32, 0, z + .1), (sx * .32, 0, 0), .04, .02, 'galv', .003)
        K.bar((-.38, 0, 0.0), (.38, 0, 0.0), .05, .03, 'galv', .004); return
    if k == 'jar':          # well-glass: cast cap, glass jar, wire guard
        K.cyl((0, 0, .02), (0, 0, -.20), .085, 'paint2', 16, .015); K.cyl((0, 0, -.17), (0, 0, -.23), .165, 'paint2', 20, .015); K.ring([(.12, -.23), (.128, -.30), (.125, -.42), (.10, -.50), (.05, -.545), (.004, -.555)], L, 24, 'Z', closed=False, smooth=True); cage(K, .155, -.22, .158, -.45, .10, -.575, 'galv')
    elif k == 'bell':       # ribbed gear box, spun aluminium skirt, a deep glass below it
        K.cyl((0, 0, .04), (0, 0, -.20), .115, 'galv', 18, .02); [K.box((.25, .014, .18), (0, 0, -.09), 'galv', .003, rz(a)) for a in np.arange(6) * math.pi / 6]; K.ring([(.10, -.19), (.15, -.205), (.235, -.27), (.25, -.30), (.243, -.297), (.15, -.215)], 'galv', 32, 'Z', smooth=True)
        K.ring([(.165, -.26), (.19, -.32), (.19, -.42), (.15, -.52), (.08, -.57), (.004, -.58)], L, 26, 'Z', closed=False, smooth=True); K.ring([(.19, -.36), (.20, -.355), (.20, -.375)], 'galv', 26, 'Z')
    elif k == 'globe':      # opal glass ball
        K.cyl((0, 0, .02), (0, 0, -.13), .03, 'galv', 12, .005); K.cyl((0, 0, -.11), (0, 0, -.19), .085, 'galv', 18, .02); t = np.radians(np.linspace(66, -90, 12)); K.ring([(max(.003, .195 * math.cos(a)), -.37 + .195 * math.sin(a)) for a in t], 'opal' if L == 'lens' else L, 28, 'Z', closed=False, smooth=True)
    elif k == 'saucer':     # flat milk-glass saucer with the bulb below it
        K.cyl((0, 0, .02), (0, 0, -.14), .032, 'galv', 12, .005); K.cyl((0, 0, -.12), (0, 0, -.17), .07, 'galv', 16, .01); K.ring([(.05, -.15), (.18, -.175), (.30, -.215), (.305, -.222), (.18, -.19), (.05, -.165)], 'milk' if L == 'lens' else 'white', 36, 'Z', smooth=True); K.cyl((0, 0, -.16), (0, 0, -.27), .036, 'galv', 12, .005)
        K.ring([(.036, -.26), (.05, -.30), (.092, -.38), (.098, -.43), (.075, -.485), (.004, -.51)], L, 22, 'Z', closed=False, smooth=True)
    elif k == 'cone':       # green enamel cone, white inside
        K.cyl((0, 0, .02), (0, 0, -.12), .04, 'enamel', 12, .01); K.ring([(.04, -.10), (.075, -.115), (.19, -.20), (.197, -.206), (.187, -.203), (.05, -.12)], 'enamel', 30, 'Z', smooth=True); K.ring([(.187, -.204), (.05, -.125)], 'white', 30, 'Z', closed=False, smooth=True); K.cyl((0, 0, -.12), (0, 0, -.25), .034, 'dark', 12, .005)
        K.ring([(.034, -.24), (.05, -.29), (.090, -.36), (.098, -.41), (.080, -.47), (.004, -.50)], L, 20, 'Z', closed=False, smooth=True)
    else:                   # naked filament bulb in a cage
        K.cyl((0, 0, .02), (0, 0, -.12), .045, 'enamel', 12, .01); K.ring([(.04, -.10), (.07, -.112), (.105, -.13), (.11, -.138), (.10, -.135), (.04, -.12)], 'enamel', 24, 'Z', smooth=True); K.cyl((0, 0, -.12), (0, 0, -.20), .04, 'dark', 12, .005)
        K.ring([(.036, -.19), (.046, -.245), (.084, -.31), (.100, -.375), (.090, -.425), (.05, -.465), (.004, -.475)], L, 20, 'Z', closed=False, smooth=True); cage(K, .10, -.135, .128, -.36, .08, -.50)

# ------------------------------------------------------------------ things people left
def slab(K, pts, y0, th, mat, rim=None):
    """flat shape cut from a board: outline [(x, z)], front face at y0"""
    n = len(pts); v = [(x, y, z) for y in (y0, y0 + th) for x, z in pts]; i = np.arange(n); K.put(v, [np.arange(n)[None], np.arange(n)[::-1][None] + n], mat); K.put(v, np.stack([i, i + n, (i + 1) % n + n, (i + 1) % n], 1), rim or mat, n > 16)
def wheel(K, x, z, r, rim, tyre='cable', w=.018, spokes=12, y=0.):
    K.ring([(r + w * math.cos(a), w * math.sin(a)) for a in np.arange(6) * TAU / 6], tyre, 28, c=(x, y, z), smooth=True); K.ring([(r - w, -.012), (r - w - .012, -.012), (r - w - .012, .012), (r - w, .012)], rim, 28, c=(x, y, z)); K.cyl((x, y - .03, z), (x, y + .03, z), .022, rim, 8)
    for a in np.arange(spokes) * TAU / spokes: K.cyl((x, y, z), (x + (r - w) * math.cos(a), y, z + (r - w) * math.sin(a)), .0035, rim, 4, .0001, caps=False)
def bicycle(K, col):
    z = .345; [wheel(K, x, z, .32, 'bare') for x in (-.51, .51)]; bb, st, hd, sd = (-.06, 0, .28), (-.20, 0, .74), (.34, 0, .80), (.38, 0, .68)
    for a, b, r in ((bb, st, .017), (bb, sd, .019), (st, hd, .016), ((-.51, 0, z), bb, .010), ((-.51, 0, z), st, .010), (hd, sd, .021), (sd, (.51, 0, z), .013)): K.cyl(a, b, r, col, 8, .002)
    K.cyl(st, (-.235, 0, .88), .013, 'bare', 8); K.box((.26, .12, .05), (-.24, 0, .90), 'cable', .02); K.cyl(hd, (.33, 0, .92), .013, 'bare', 8); K.tube([(.44, -.02, .96), (.40, -.24, .94), (.33, -.1, .93), (.33, .1, .93), (.40, .24, .94), (.44, .02, .96)], .012, 'cable', 6, .05); K.cyl((-.06, -.03, .28), (-.06, .03, .28), .085, 'bare', 16); K.tube([(-.06, -.05, .28), (.04, -.05, .14)], .012, 'bare', 6)
def kickscooter(K):
    K.box((.52, .11, .025), (0, 0, .10), 'bare', .01); [K.cyl((x, -.015, .06), (x, .015, .06), .06, 'c_60_12_8_40_0', 18, .01) for x in (-.33, .34)]; K.cyl((.33, 0, .06), (.26, 0, .92), .017, 'bare', 10); K.cyl((.26, -.2, .92), (.26, .2, .92), .015, 'bare', 8); [K.cyl((.26, s * .11, .92), (.26, s * .22, .92), .02, 'c_60_12_8_40_0', 10) for s in (-1, 1)]; K.bar((.2, 0, .10), (.31, 0, .22), .05, .02, 'bare')
def swivel(K):
    for a in np.arange(5) * TAU / 5: K.bar((0, 0, .09), (.29 * math.cos(a), .29 * math.sin(a), .07), .045, .035, 'cable', .01); K.cyl((.29 * math.cos(a) - .02, .29 * math.sin(a), .03), (.29 * math.cos(a) + .02, .29 * math.sin(a), .03), .03, 'cable', 10)
    K.cyl((0, 0, .08), (0, 0, .46), .028, 'bare', 10); K.box((.48, .46, .08), (0, 0, .49), 'c_9_13_19_80_0', .035); K.box((.44, .07, .52), (0, .23, .86), 'c_9_13_19_80_0', .03, rx(-.14)); K.bar((0, .16, .47), (0, .26, .70), .06, .02, 'cable'); [K.tube([(s * .25, .1, .5), (s * .29, .08, .70), (s * .29, -.14, .70)], .016, 'cable', 6, .05) for s in (-1, 1)]
def skateboard(K, col='c_45_16_7_45_0'):      # standing on its tail
    pts = [(-.10, .06)] + [(.10 * math.cos(a), .08 + .08 * math.sin(a)) for a in np.linspace(math.pi, TAU, 7)] + [(.10, .06), (.10, .72)] + [(.10 * math.cos(a), .72 + .08 * math.sin(a)) for a in np.linspace(0, math.pi, 7)]; slab(K, pts, 0, .014, col, 'timber')
    for z in (.20, .62): K.box((.13, .03, .03), (0, -.035, z), 'bare', .005); [K.cyl((s * .055, -.05, z), (s * .092, -.05, z), .028, 'c_62_58_48_40_0', 14) for s in (-1, 1)]
def crt(K):
    b = 'c_50_45_34_50_0'; K.box((.42, .10, .38), (0, 0, .24), b, .02); K.box((.34, .012, .27), (0, -.052, .255), 'c_2_3_3_8_0', .02); v = [(x * .19, .05, .24 + z * .17) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x * .11, .32, .23 + z * .10) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; K.put(v, [np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])], b); K.cyl((0, .08, 0), (0, .08, .05), .12, b, 18); K.box((.44, .16, .03), (.03, -.26, .015), b, .008, rz(.1)); K.box((.40, .11, .012), (.03, -.262, .034), 'c_36_33_26_60_0', .004, rz(.1)); K.box((.06, .1, .03), (.33, -.24, .015), b, .012)
def boombox(K):
    g = 'c_42_42_42_35_80'; K.box((.70, .17, .34), (0, 0, .17), g, .015)
    for s in (-1, 1): K.cyl((s * .225, -.085, .15), (s * .225, -.10, .15), .125, 'bare', 24, .006); K.ring([(.112, -.101), (.05, -.088), (.045, -.10), (.004, -.106)], 'cable', 24, c=(s * .225, 0, .15), closed=False, smooth=True); K.cyl((s * .12, -.085, .285), (s * .12, -.10, .285), .024, 'bare', 12)
    K.box((.17, .02, .12), (0, -.09, .13), 'c_4_4_4_20_0', .01); K.box((.40, .012, .045), (0, -.088, .29), 'c_12_12_12_30_0', .004); [K.box((.03, .02, .012), (-.09 + i * .036, -.09, .215), 'bare', .002) for i in range(6)]; K.tube([(-.31, 0, .33), (-.31, 0, .43), (.31, 0, .43), (.31, 0, .33)], .014, g, 8, .04); K.cyl((.3, .05, .34), (.52, .06, .82), .005, 'bare', 6)
def arcade(K):
    side = [(-.40, 0), (.34, 0), (.34, 1.72), (-.10, 1.80), (-.30, 1.72), (-.32, 1.50), (-.10, 1.42), (.02, 1.02), (-.40, .90), (-.42, .80)]; body = 'c_3_3_4_45_0'
    def pan(x, w, mat, k=1.): v = [(xx, y * k, z) for xx in (x - w / 2, x + w / 2) for y, z in side]; n = len(side); i = np.arange(n); K.put(v, [np.arange(n)[None], np.arange(n)[::-1][None] + n, np.stack([i, i + n, (i + 1) % n + n, (i + 1) % n], 1)], mat)
    pan(-.33, .03, 'c_7_16_26_45_0'); pan(.33, .03, 'c_7_16_26_45_0'); K.box((.63, .30, .86), (0, -.20, .44), body, .01); K.box((.63, .05, .95), (0, .30, 1.3), body, .01); K.box((.63, .36, .04), (0, -.20, .96), 'c_18_5_4_40_0', .01, rx(.28)); K.box((.60, .03, .46), (0, -.06, 1.22), 'c_2_2_3_6_0', .01, rx(-.28)); K.box((.63, .04, .20), (0, -.27, 1.61), 'c_52_40_14_40_0', .008, rx(.1)); K.box((.63, .3, .03), (0, -.14, 1.76), body, .006, rx(-.12))
    for i, col in enumerate(('c_55_30_6_45_0', 'c_48_12_5_45_0', 'c_52_45_30_45_0')): [K.box((.004, .10, .90), (s * .348, .02 + i * .07, .75), col, .001, rx(.28)) for s in (-1, 1)]
    K.cyl((-.16, -.24, .97), (-.16, -.26, 1.06), .008, 'bare', 6); K.cyl((-.16, -.262, 1.055), (-.16, -.268, 1.10), .022, 'red', 12, .012); [K.cyl((.05 + .07 * i, -.25, .97), (.05 + .07 * i, -.255, .995), .019, ('red', 'c_55_42_8_30_0', 'c_60_58_50_30_0')[i], 12) for i in range(3)]; [K.box((.10, .02, .14), (s * .1, -.36, .5), 'c_20_20_20_40_50', .008) for s in (-1, 1)]
def mirrorball(K, drop=.75, r=.30):
    """hangs from z = 0"""
    K.cyl((0, 0, 0), (0, 0, -drop + r), .006, 'dark', 5); K.cyl((0, 0, -drop + r - .02), (0, 0, -drop + r + .05), .05, 'bare', 14); n = 13; V = []; F = []
    for i in range(n):
        a0, a1 = -math.pi / 2 + math.pi * i / n, -math.pi / 2 + math.pi * (i + 1) / n; m = max(5, int(TAU * r * math.cos((a0 + a1) / 2) / .062))
        for j in range(m):
            b0, b1 = TAU * (j + .04) / m, TAU * (j + .96) / m; k = len(V); V += [(r * math.cos(a) * math.cos(b), r * math.cos(a) * math.sin(b), -drop + r * math.sin(a)) for a, b in ((a0 + .008, b0), (a0 + .008, b1), (a1 - .008, b1), (a1 - .008, b0))]; F.append((k, k + 1, k + 2, k + 3))
    K.put(V, np.array(F), 'c_74_74_72_16_100'); t = np.linspace(-math.pi / 2, math.pi / 2, 12); K.ring([(max(.002, (r - .006) * math.cos(a)), -drop + (r - .006) * math.sin(a)) for a in t], 'dark', 24, 'Z', closed=False, smooth=True)
def shellchair(K, col='c_58_20_4_38_0'):
    pr = [(-.24, .44), (-.20, .46), (.10, .43), (.17, .46), (.22, .56), (.29, .84)]; V = []; m = 9
    for u in np.linspace(-1, 1, m): V += [(u * .24 * (1 - .10 * (i == 5)), y - (.05 * u * u if i > 3 else 0), z + (.05 * u * u if i < 4 else 0)) for i, (y, z) in enumerate(pr)]
    n = len(pr); F = np.array([(a * n + i, a * n + i + 1, (a + 1) * n + i + 1, (a + 1) * n + i) for a in range(m - 1) for i in range(n - 1)]); K.put(V, F, col, True); K.put(np.array(V) + (0, .012, -.014), F, col, True); [K.cyl((sx * .15, sy * .13, .43), (sx * .22, sy * .22, 0), .011, 'bare', 7) for sx in (-1, 1) for sy in (-1, 1)]
def outline(P, n=4):
    """smooth closed outline through half the points of a body, mirrored"""
    P = np.array(P, float); t = np.arange(len(P)); u = np.linspace(0, len(P) - 1, (len(P) - 1) * n + 1); q = []
    for i in range(2):
        d = np.gradient(P[:, i]); j = np.minimum(u.astype(int), len(P) - 2); s = u - j; q.append((2 * s ** 3 - 3 * s ** 2 + 1) * P[j, i] + (s ** 3 - 2 * s ** 2 + s) * d[j] + (3 * s ** 2 - 2 * s ** 3) * P[j + 1, i] + (s ** 3 - s ** 2) * d[j + 1])
    r = np.stack(q, 1); return [tuple(p) for p in r] + [(-x, z) for x, z in r[::-1][1:-1]]
def guitar(K):
    b = outline([(0, 0), (.13, .015), (.19, .10), (.165, .20), (.122, .28), (.135, .37), (.11, .46), (.03, .49), (0, .49)]); slab(K, b, 0, .10, 'c_42_22_8_28_0', 'c_14_5_2_30_0'); K.cyl((0, -.002, .31), (0, .001, .31), .05, 'c_2_1_1_60_0', 20, .0005); K.box((.13, .012, .03), (0, -.006, .13), 'c_4_2_1_40_0', .004); K.box((.052, .03, .50), (0, .012, .72), 'c_8_4_2_40_0', .008); K.box((.072, .02, .16), (0, .03, 1.04), 'c_14_5_2_30_0', .01, rx(.2)); [K.cyl((s * .036, .03, .99 + .045 * i), (s * .062, .03, .99 + .045 * i), .008, 'bare', 6) for s in (-1, 1) for i in range(3)]; K.box((.03, .001, .85), (0, -.012, .56), 'c_40_36_30_30_60', .0003)
def telescope(K):
    [K.cyl((0, 0, .92), (.42 * math.cos(a), .30 * math.sin(a), 0), .018, 'timber', 7, .003, .013) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]; K.cyl((0, 0, .88), (0, 0, 1.02), .045, 'bare', 12); d = np.array([.62, -.12, .78]); d /= np.linalg.norm(d); o = np.array([0, 0, 1.08]); K.cyl(o - d * .5, o + d * .62, .062, 'c_66_63_56_30_0', 20, .004); K.cyl(o + d * .60, o + d * .74, .072, 'c_66_63_56_30_0', 20, .004); K.cyl(o + d * .735, o + d * .742, .064, 'c_2_2_4_5_0', 20, .001); K.cyl(o - d * .60, o - d * .48, .032, 'cable', 12); K.cyl(o - d * .02, o + d * .05, .069, 'c_40_28_10_30_90', 20); K.cyl(o - d * .30 + (0, .0, .085), o + d * .02 + (0, 0, .085), .016, 'cable', 10)
def hoops(K):
    for i, (r, col, dx, tilt) in enumerate(((.46, 'c_52_9_5_35_0', -.05, .06), (.43, 'c_58_42_7_35_0', .06, -.05), (.47, 'c_10_26_36_35_0', .0, .02))):
        a = np.linspace(0, TAU, 45); K.tube([(dx + r * math.sin(q), -.03 * i + .05 * math.cos(q) * tilt, 1.62 - r + r * math.cos(q)) for q in a], .017, col, 7)
    K.tube([(0, .06, 1.70), (0, -.10, 1.66), (0, -.11, 1.60)], .012, 'dark', 6, .02)
def wagon(K):
    c = 'c_46_5_3_35_0'; K.box((.92, .42, .03), (0, 0, .24), c, .01); [K.box((.92, .02, .15), (0, s * .21, .31), c, .008) for s in (-1, 1)]; [K.box((.02, .42, .15), (s * .46, 0, .31), c, .008) for s in (-1, 1)]; [(K.cyl((x, y - .02, .12), (x, y + .02, .12), .12, 'cable', 20, .015), K.cyl((x, y - .025, .12), (x, y + .025, .12), .07, 'white', 16, .008)) for x in (-.30, .30) for y in (-.22, .22)]; K.tube([(.44, 0, .22), (.62, 0, .30), (.80, 0, .78)], .011, 'dark', 6, .06); K.cyl((.80, -.07, .79), (.80, .07, .79), .012, 'dark', 6)
def bass(K):
    b = outline([(0, 0), (.17, .01), (.31, .10), (.335, .26), (.27, .42), (.205, .52), (.215, .62), (.245, .74), (.20, .90), (.10, 1.03), (.03, 1.08), (0, 1.08)]); b = [(x, z + .12) for x, z in b]; slab(K, b, 0, .20, 'c_30_11_3_22_0', 'c_13_4_1_28_0'); K.cyl((0, .1, .12), (0, .1, 0), .012, 'bare', 8); K.box((.06, .05, .72), (0, -.03, 1.48), 'c_2_1_1_35_0', .015, rx(-.03)); K.box((.055, .05, .26), (0, 0, 1.94), 'c_12_4_1_28_0', .015, rx(.12)); K.cyl((-.035, .03, 2.08), (.035, .03, 2.08), .042, 'c_12_4_1_28_0', 14); K.box((.15, .03, .10), (0, -.03, .56), 'c_45_30_14_50_0', .01); K.box((.05, .02, .24), (0, -.025, .32), 'c_2_1_1_35_0', .008)
    for s in (-1, 1): K.tube([(s * .10, -.004, .49), (s * .125, -.004, .53), (s * .10, -.004, .62), (s * .13, -.004, .71), (s * .105, -.004, .75)], .008, 'c_1_1_1_60_0', 5, .04); [K.cyl((s * .03, 0, 1.88 + .08 * i), (s * .085, 0, 1.88 + .08 * i), .010, 'bare', 6) for i in range(2)]
    for x in (-.018, -.006, .006, .018): K.cyl((x, -.045, .42), (x * .8, -.05, 1.83), .0022, 'bare', 4, .0001)
def radio(K):
    p = [(-.17, 0), (.17, 0), (.17, .22)] + [(.17 * math.cos(a), .22 + .20 * math.sin(a)) for a in np.linspace(.15, math.pi - .15, 11)] + [(-.17, .22)]; slab(K, p, 0, .22, 'c_26_11_4_25_0', 'c_18_7_2_25_0'); q = [(x * .68, .19 + (z - .19) * .74) for x, z in p[2:]]; slab(K, q, -.004, .004, 'c_42_30_15_85_0'); [K.box((.018, .012, .26), (x, -.008, .28), 'c_18_7_2_25_0', .004) for x in (-.055, 0, .055)]; K.box((.14, .008, .05), (0, -.006, .105), 'c_40_30_12_20_60', .004); [K.cyl((x, 0, .05), (x, -.025, .05), .016, 'c_5_2_1_30_0', 10) for x in (-.08, 0, .08)]
def fedora(K, col='c_16_13_10_85_0'):
    K.ring([(.17, .012), (.165, 0), (.105, .008), (.10, .02), (.098, .06), (.088, .11), (.05, .118), (.02, .10), (.003, .097)], col, 28, 'Z', closed=False, smooth=True); K.ring([(.102, .018), (.101, .045)], 'cable', 28, 'Z', closed=False, smooth=True)
def gramophone(K):
    K.box((.36, .36, .20), (0, 0, .10), 'c_22_9_3_25_0', .015); K.cyl((0, 0, .20), (0, 0, .215), .15, 'cable', 26, .003); K.tube([(.15, .12, .2), (.16, .13, .34), (.10, .08, .40)], .016, 'c_45_30_10_25_90', 8, .05); t = np.linspace(0, 1, 9); s = [(.018 + .26 * u ** 2.6, .55 * u) for u in t]; n = 16; o = np.array([.12, .10, .36]); d = np.array([-.42, -.62, .66]); d /= np.linalg.norm(d); x = np.cross(d, (0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(x, d); V = [o + d * h + r * (1 + .05 * (k % 2) * (h > .2)) * (math.cos(TAU * k / n) * x + math.sin(TAU * k / n) * y) for r, h in s for k in range(n)]; i = np.arange(8)[:, None] * n; j = np.arange(n)[None]; K.put(V, np.stack([i + j, i + (j + 1) % n, i + n + (j + 1) % n, i + n + j], -1).reshape(-1, 4), 'c_45_30_10_28_90', True)
def reel(K, col='c_60_22_4_45_0'):
    [K.cyl((s * .15 - .012, 0, .27), (s * .15 + .012, 0, .27), .24, col, 28, .006) for s in (-1, 1)]; K.cyl((-.14, 0, .27), (.14, 0, .27), .19, 'c_50_16_3_50_0', 28, .02, caps=False); K.tube([(-.2, .18, 0), (-.2, 0, .27), (-.2, -.18, 0), (.2, -.18, 0), (.2, 0, .27), (.2, .18, 0)], .012, 'dark', 6, .03); K.tube([(.02, -.19, .27), (.03, -.22, .03), (.35, -.25, .015), (.55, -.12, .015)], .012, col, 6, .06)
def hosecoil(K, col, r=.27, n=6):
    """hangs on a hook at z = 0"""
    K.tube([(0, .08, .03), (0, -.10, 0), (0, -.12, .05)], .014, 'dark', 6, .02)
    for i in range(n): q = np.linspace(0, TAU, 25); e = r + .012 * (i % 3); K.tube([(e * .8 * math.sin(a) + .008 * (i % 2), -.02 - .034 * (i % 3) , -e * 1.12 + e * 1.12 * math.cos(a) - .012 * i) for a in q], .019, col, 6)
def hardhat(K, col):
    K.ring([(.004, .145), (.06, .135), (.105, .10), (.125, .04), (.13, 0), (.165, -.012), (.166, -.018), (.125, -.012)], col, 20, 'Z', closed=False, smooth=True); K.box((.03, .22, .02), (0, 0, .138), col, .008)
def partyhat(K, h=.34, r=.115):
    K.cyl((0, 0, 0), (.02, -.02, h), r, 'c_62_40_8_40_0', 22, .001, .004); [K.ring([(r * (1 - u) + .003, h * u), (r * (1 - u) + .006, h * u + .012), (r * (1 - u - .05) + .003, h * u + .024)], c, 22, 'Z') for u, c in ((.10, 'c_50_8_5_50_0'), (.42, 'c_50_8_5_50_0'), (.70, 'c_50_8_5_50_0'))]; g = rng('tuft'); [K.cyl((.02, -.02, h), (.02 + .05 * g.normal(), -.02 + .05 * g.normal(), h + .05), .004, 'c_62_60_52_70_0', 4, .001) for _ in range(12)]
def valve(K, col='red', r=.21):
    """wheel faces -Y, centre at z = 0"""
    K.cyl((0, .5, 0), (0, 0, 0), .03, 'bare', 8); K.ring([(r + .024 * math.cos(q), .024 * math.sin(q)) for q in np.arange(6) * TAU / 6], col, 26, smooth=True); [K.bar((0, 0, 0), (r * math.cos(q), 0, r * math.sin(q)), .022, .02, col, .003, (0, 1, 0)) for q in (.5, 2.6, 4.7)]
def bars2020(K):
    """steel cage in front of the drum of 2020. Origin = centre of the front cap; the bars stand clear of the lamp arm"""
    w, h, y0, y1 = 2.92, 2.95, -.62, 2.4
    for x in np.linspace(-w, w, 13): K.cyl((x, y0, -h), (x, y0, h), .026, 'edge2', 8, .003)
    for z in (-h, -1.18, 1.18, h): K.box((2 * w + .12, .05, .09), (0, y0, z), 'edge2', .008)
    for sx in (-1, 1):
        for y in np.linspace(y0, y1, 8): K.cyl((sx * w, y, -h), (sx * w, y, h), .022, 'edge2', 6, .003)
        for z in (-h, 1.18, h): K.box((.06, y1 - y0, .09), (sx * w, (y0 + y1) / 2, z), 'edge2', .008)
        for z in (-h, h): K.box((.14, .14, .14), (sx * w, y0, z), 'paint2', .015)
    [K.cyl((x, y, h), (x + .001, y1, h), .02, 'edge2', 6) for x in np.linspace(-w, w, 9) for y in (y0,)]
    for sx in (-1, 1): [K.box((.09, .09, 4.35 - h), (sx * w, y, -(4.35 + h) / 2), 'edge2', .008) for y in (1.25, 2.2)]; K.bar((sx * w, y0 + .1, -h), (sx * w, 1.25, -4.2), .06, .06, 'edge2'); K.box((.2, .2, .02), (sx * w, 1.25, -4.34), 'edge2', .004)
    # tape wound round the bars, sagging a little, one end loose
    for (x0, z0), (x1, z1), k in (((-w, 1.75), (w, 1.15), 0), ((-w, -1.25), (w, -1.75), 1), ((-w, 2.55), (.4, 1.02), 2)):
        u = np.linspace(0, 1, 40); X = x0 + (x1 - x0) * u; Z = z0 + (z1 - z0) * u - .10 * np.sin(math.pi * u); Y = y0 - .036 - .012 * np.sin(u * 40 + k); d = np.stack([np.gradient(X), np.gradient(Z)], 1); d /= np.linalg.norm(d, axis=1)[:, None]; V = np.concatenate([np.stack([X - d[:, 1] * o, Y, Z + d[:, 0] * o], 1) for o in (-.085, .085)]); j = np.arange(39); K.put(V, np.stack([j, j + 1, j + 41, j + 40], 1), 'haz')
    u = np.linspace(0, 1, 12); V = np.concatenate([np.stack([.4 + .10 * np.sin(u * 5) + o, y0 - .05 - .05 * np.sin(u * 4), 1.02 - .8 * u], 1) for o in (-.08, .08)]); j = np.arange(11); K.put(V, np.stack([j, j + 1, j + 13, j + 12], 1), 'haz')
    K.box((.30, .10, .24), (0, y0 - .08, -1.18), 'c_42_31_10_35_80', .03); K.ring([(.095, -.02), (.125, -.02), (.125, .02), (.095, .02)], 'bare', 20, c=(0, y0 - .08, -1.04)); [K.ring([(.05, -.012), (.074, -.012), (.074, .012), (.05, .012)], 'bare', 12, c=(x, y0 - .05 - .02 * (i % 2), -1.18 - .05 * (i % 2))) for i, x in enumerate(np.linspace(-.7, -.2, 8))]

def things(K, at, rows, lamps):
    """at(year, dx) = point on the deck; dx = 3.25 is the gap to the next drum. lamps collects places for a small warm lamp above"""
    def put(f, year, dx, dy=0., dz=0., R=None, lamp=False, **k):
        if not rows[1] <= year // 10 * 10 <= rows[0]: return
        s = type(K)(); f(s, **k); p = at(year, dx) + np.array([0, dy, dz]); K.take(s, R, p)
        if lamp: lamps.append((year, at(year, dx)))
    def crate(k, w=.6, h=.42): k.box((w, .42, h), (0, 0, h / 2), 'timber', .012); [k.box((w + .02, .02, .07), (0, -.215, z), 'timber', .004) for z in (.06, h / 2, h - .06)]
    G = 3.25; C = -1.22       # C: against the column front
    hat = lambda k, col: hardhat(k, col)
    # 2020s: the party hat on a valve, hard hats in a row, a thermos on a crate
    put(valve, 2023, G, .44, 1.12, lamp=True, col='red'); put(partyhat, 2023, G, .40, 1.33); [put(hat, 2021, G - .42 + .42 * i, .42, 1.35, rx(-1.2), col=c) for i, c in enumerate(('c_60_58_52_35_0', 'hatpaint', 'c_10_22_40_35_0'))]; put(crate, 2024, 2.2); put(lambda k: (k.cyl((0, 0, 0), (0, 0, .27), .05, 'c_12_26_20_30_0', 14), k.cyl((0, 0, .27), (0, 0, .34), .046, 'bare', 14)), 2024, 2.1, 0, .42); put(hosecoil, 2028, G, .40, 1.5, col='c_40_36_10_45_0')
    # 2010s
    put(bicycle, 2013, G, -.05, 0, rx(.10), lamp=True, col='c_10_30_30_35_0'); put(hosecoil, 2016, G, .40, 1.55, col='c_9_20_36_45_0'); put(hosecoil, 2011, G, .40, 1.55, col='c_9_20_36_45_0'); put(shellchair, 2017, G, 0, 0, rz(.3), lamp=True, col='c_60_58_54_35_0'); put(crate, 2017, G + .52, .1, h=.38); put(lambda k: k.cyl((0, 0, 0), (0, 0, .11), .045, 'c_50_10_6_30_0', 14), 2017, G + .5, .1, .38)
    # 2000s
    put(kickscooter, 2007, G, 0, 0, rz(.12), lamp=True); put(reel, 2003, G - .2, 0, 0, rz(.4), lamp=True); put(swivel, 2006, G, .05, 0, rz(-.4), lamp=True); put(hosecoil, 2001, G, .40, 1.55, col='c_58_22_4_45_0'); put(hosecoil, 2008, G, .40, 1.55, col='c_58_22_4_45_0')
    # 1990s
    put(crate, 1997, G, 0, 0, w=.7, h=.55); put(crt, 1997, G, 0, .55, rz(-.15), lamp=True); put(skateboard, 1993, G - .1, .30, 0, rx(-.22) @ rz(.1), lamp=True); put(lambda k: k.ring([(max(.002, .11 * math.cos(a)), .11 + .11 * math.sin(a)) for a in np.linspace(-1.57, 1.57, 10)], 'c_60_58_54_45_0', 18, 'Z', closed=False, smooth=True), 1993, G + .42); put(hosecoil, 1995, G, .40, 1.55, col='c_40_7_4_45_0'); put(hosecoil, 1991, G, .40, 1.55, col='c_40_7_4_45_0')
    # 1980s
    put(arcade, 1982, G, .02, 0, rz(.18), lamp=True); put(crate, 1986, G, 0, 0, w=.8, h=.5); put(boombox, 1986, G, 0, .5, rz(-.12), lamp=True); put(hosecoil, 1988, G, .40, 1.55, col='c_5_5_5_45_0')
    # 1970s
    put(mirrorball, 1976, G, -.35, 7.86, lamp=False); put(shellchair, 1973, G, 0, 0, rz(-.35), lamp=True); put(shellchair, 1976, G, .05, 0, rz(.25), lamp=True, col='c_50_36_6_38_0'); put(hosecoil, 1978, G, .40, 1.55, col='c_12_24_12_45_0'); put(hosecoil, 1971, G, .40, 1.55, col='c_12_24_12_45_0')
    # 1960s
    put(telescope, 1968, G, -.05, 0, lamp=True); put(guitar, 1963, G - .05, .20, .02, rx(-.20) @ ry(.06), lamp=True); put(crate, 1965, G, .1); put(hosecoil, 1961, G, .40, 1.55, col='c_38_33_24_60_0')
    # 1950s
    put(hoops, 1957, G, .36, 0, lamp=True); put(wagon, 1953, G, -.05, 0, rz(.12), lamp=True); put(crate, 1955, 2.3, .1, 0, w=.45, h=.28); [put(lambda k: k.ring([(.034, 0), (.036, .02), (.036, .13), (.017, .19), (.019, .215), (.003, .215)], 'c_58_56_50_20_0', 12, 'Z', closed=False, smooth=True), 1955, 2.16 + .09 * i, .02, .28) for i in range(4)]; put(hosecoil, 1951, G, .40, 1.55, col='c_24_20_15_60_0')
    # 1940s and before
    put(bass, 1943, G - .25, .16, 0, rx(-.13) @ ry(-.05), lamp=True); put(crate, 1946, G, .05, 0, w=.55, h=.6); put(radio, 1946, G, -.08, .6, rz(.1), lamp=True); put(lambda k: fedora(k), 1948, G - .1, .30, 1.42, rx(1.15)); put(crate, 1948, G - .05, .15, 0, w=.7, h=.45); put(crate, 1941, G, .1, 0, w=.8, h=.5); put(crate, 1941, G + .1, .1, .5, rz(.2), w=.5, h=.4)
    put(crate, 1926, G, .05, 0, w=.55, h=.55); put(gramophone, 1926, G, 0, .55, rz(-.2), lamp=True); put(fedora, 1933, G - .2, .30, 1.42, rx(1.15), col='c_9_8_7_85_0')
