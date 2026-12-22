"""Storeyed pagodas in old vermilion timber, and the bracket sets they share with the temple hall and the gate. Local coordinates, ground at z = 0."""
from castle_roof import *

def arm(ln, h=.20, w=.15):
    """Side view of a bracket arm: flat top, ends rounded up from below."""
    a = ln / 2; return np.array([(-a, h), (-a, h * .55), (-a + .05, h * .28), (-a + .14, h * .06), (-a + .24, 0), (a - .24, 0), (a - .14, h * .06), (a - .05, h * .28), (a, h * .55), (a, h)])
def cluster(steps=3, tail=True, lod=0, red='red', reach=.42, up=.36):
    """A bracket set on a post head: x points out from the wall, z = 0 on the wall plate. Climbs `steps` times, `reach` out each time."""
    a = Acc(100 + steps); X, Y = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]); ch = .015 if lod == 0 else 0; h = .19
    blk = lambda P: a.boxes(np.array(P, float), (.23, .23, .155), None, red, ch); a.boxes([(0, 0, .13)], (.42, .42, .26), None, red, ch * 2); z = .24
    for i in range(steps):
        r = reach * (i + 1); ln = r + .55
        if lod == 0: a.plate(arm(ln, h), .15, (r + .12 - ln / 2, 0, z), X, UP, red)
        else: a.boxes([(r + .12 - ln / 2, 0, z + h / 2)], (ln, .15, h), None, red)
        for x in ([0] if i == 0 else [0, reach * i]):
            l2 = 1.18 + .22 * (x == 0) * i
            if lod == 0: a.plate(arm(l2, h), .15, (x, 0, z), Y, UP, red)
            else: a.boxes([(x, 0, z + h / 2)], (.15, l2, h), None, red)
            blk([(x, y, z + h + .078) for y in (-l2 / 2 + .12, 0, l2 / 2 - .12)])
        blk([(r, 0, z + h + .078)]); z += up
    r = reach * steps
    if lod == 0: a.plate(arm(1.18, h), .15, (r, 0, z), Y, UP, red)
    else: a.boxes([(r, 0, z + h / 2)], (.15, 1.18, h), None, red)
    blk([(r, y, z + h + .078) for y in (-.47, 0, .47)])
    if tail:                                                               # slanting lever arms, their pale cut ends showing under the eaves
        for k, (x, zz) in enumerate(((r + .42, z - .30), (r + .02, z - .66))[:2 if lod == 0 else 1]): p1, p0 = np.array([x, 0, zz]), np.array([-.2, 0, zz + (x + .2) * .36]); a.beams([p0], [p1], .145, .20, red); a.boxes([p1], (.02, .15, .205), frame(p1 - p0), 'tip')
    return a, z + h + .155
def ringbeam(acc, hx, hy, z, w, h, mat='red', ch=.015, ext=0.0):
    """Four beams round a rectangle, crossing at the corners when ext > 0."""
    acc.boxes([(0, -hy, z), (0, hy, z)], (2 * hx + w + 2 * ext, w, h), None, mat, ch); acc.boxes([(-hx, 0, z), (hx, 0, z)], (w, 2 * hy - w * (ext == 0) + 2 * ext, h * .995), None, mat, ch)
def railing(acc, hx, hy, z, lod, h=.78, mat='red', gapx=0.0, sides=(0, 1, 2, 3)):
    """Balcony rail with three bars; the hand rail runs past the corners and turns up."""
    HL, HO = (hx, hy, hx, hy), (hy, hx, hy, hx)
    for k in sides:
        L_ = HL[k]; o = -IN[k] * HO[k]; n = max(int(2 * L_ / 1.15), 3); s = np.linspace(-L_, L_, n + 1); acc.boxes(AL[k] * s[:, None] + o + UP * (z + h * .40), (.085, .085, h * .8), None, mat, .01 if lod == 0 else 0)
        for zz, w, hh in ((.10, .13, .13), (h * .56, .07, .10)): acc.beams([o - AL[k] * (L_ + .12) + UP * (z + zz)], [o + AL[k] * (L_ + .12) + UP * (z + zz)], w, hh, mat)
        t = np.linspace(-1, 1, 15); e = L_ + .42; x = np.sign(t) * np.abs(t) ** .6 * e; zz = z + h + .16 * np.clip((np.abs(x) - L_ + .15) / (e - L_ + .15), 0, 1) ** 1.8; acc.tubes(AL[k] * x[:, None] + o + UP * zz[:, None], .052, mat, 8 if lod == 0 else 5)
        if lod == 0: q = (s[:-1] + s[1:]) / 2; acc.boxes(AL[k] * q[:, None] + o + UP * (z + h * .76), (.09, .06, h * .36), frame(AL[k]), mat)
def body(acc, b, z0, zc, lod, first=False, lit=False, red='red', bays=3):
    """Posts, tie beams, doors, green slatted windows and white panels of one square storey, from floor z0 to the plate at zc."""
    x = np.linspace(-b, b, bays + 1); r = .21 if first else .17; acc.box(-b + .06, b - .06, -b + .06, b - .06, z0, zc, 'panel', tint=.5); P = [(p, s * b) for p in x for s in (-1, 1)] + [(s * b, p) for p in x[1:-1] for s in (-1, 1)]; acc.tubes(np.array([[(px, py, z0), (px, py, zc)] for px, py in P]), r, red, 12 if lod == 0 else 6)
    for z, w, h in ((z0 + .14, .16, .26), (zc - .16, .14, .24), (z0 + (zc - z0) * .30, .10, .15)): ringbeam(acc, b + r * .75, b + r * .75, z, w, h, red)
    ringbeam(acc, b, b, zc + .07, .42, .15, red, ext=.24); bw = 2 * b / bays; za, zb = z0 + (zc - z0) * .30 + .08, zc - .28
    for k in range(4):
        o = -IN[k] * (b - .03); R = frame(AL[k])[0]
        for i in range(bays):
            c = AL[k] * ((x[i] + x[i + 1]) / 2) + o; w = bw - 2 * r - .06
            if i == bays // 2:                                             # panelled double door
                acc.boxes([c + UP * (z0 + zb + .27) / 2 - IN[k] * .06], (w, .10, zb - z0 - .27), R[None], 'door'); d = -IN[k] * .13; zz = np.linspace(z0 + .32, zb, 5)
                for sg in (-1, 1): q = c + AL[k] * sg * w * .25 + d; acc.boxes(q + UP * ((zz[:-1] + zz[1:]) / 2)[:, None], (w * .36, .05, (zz[1] - zz[0]) * .72), R, 'door', .02 if lod == 0 else 0); acc.boxes(c + d + AL[k] * sg * w * .47 + UP * zz[1:-1, None], (w * .10, .07, .09), R, 'gold')
                if lod == 0: acc.boxes([c + d + UP * ((z0 + zb) / 2)], (.05, .08, zb - z0 - .3), R[None], 'door'); acc.lathe(c + d - IN[k] * .03 + UP * (z0 + (zb - z0) * .45), [(.07, 0), (.07, .02), (.03, .05), (0, .06)], 'gold', 8, -IN[k])
            else:
                acc.boxes([c + UP * (za + zb) / 2 - IN[k] * .02], (w, .05, zb - za), R[None], 'glow' if lit else 'dark'); n = max(int(w / .115), 4) if lod == 0 else 5; q = (np.arange(n) + .5) / n * w - w / 2; acc.boxes(c + AL[k] * q[:, None] + UP * (za + zb) / 2 - IN[k] * .07, (.072 if lod == 0 else w / n * .55, .06, zb - za), R, 'green')
                for zf in (za, zb): acc.boxes([c + UP * zf - IN[k] * .09], (w + .04, .10, .10), R[None], red)
def bracketed(acc, b, zc, steps, lod, bays=3, red='red', hy=None):
    """Bracket sets on every post head, white panels and beams between them. Returns the height of the outer purlin's top and how far out it is."""
    A, top = cluster(steps, True, lod, red); bx, by = b, hy or b; nx, ny = bays if isinstance(bays, tuple) else (bays, bays); HL, HO, N = (bx, by, bx, by), (by, bx, by, bx), (nx, ny, nx, ny); pos, rot = [], []
    for k in range(4):
        for x in np.linspace(-HL[k], HL[k], N[k] + 1): pos.append(AL[k] * x - IN[k] * HO[k] + UP * zc); rot.append(np.stack([-IN[k], AL[k], UP], -1))
    acc.stamp(A, pos, np.array(rot)); C = [np.array([sx * bx, sy * by, zc]) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]; acc.stamp(A, C, np.concatenate([rotz(math.atan2(c[1] / by, c[0] / bx)) for c in C]), np.array([(1.414, 1, 1)] * 4)); out = .42 * steps; acc.box(-bx + .02, bx - .02, -by + .02, by - .02, zc, zc + top + .3, 'panel', tint=.5)
    for z in np.arange(1, steps + 1) * .36 + .24 + .10 + zc: ringbeam(acc, bx, by, z, .13, .17, red, 0)
    ringbeam(acc, bx + out, by + out, zc + top + .09, .20, .20, red, .015, ext=.35)
    if lod == 0:                                                           # short posts half way between the sets
        for k in range(4): x = np.linspace(-HL[k], HL[k], N[k] + 1); m = (x[1:] + x[:-1]) / 2; acc.boxes(AL[k] * m[:, None] - IN[k] * (HO[k] + .02) + UP * (zc + .32), (.16, .10, .5), frame(AL[k]), red); acc.boxes(AL[k] * m[:, None] - IN[k] * (HO[k] + .03) + UP * (zc + .62), (.26, .16, .14), frame(AL[k]), red)
    for k in range(4): e = HL[k]; p = [(-e, HO[k], top - .28), (e, HO[k], top - .28), (e + out, HO[k] + out, top + .02), (-e - out, HO[k] + out, top + .02)]; acc.add([AL[k] * a - IN[k] * o + UP * (zc + z) for a, o, z in p], np.array([(3, 2, 1, 0)]), 'panel', None, .4)
    return zc + top + .19, out
def eaves_red(R, acc, over, out, zp, lod, red='red', tip='tip'):
    """Two layers of rafters with painted ends, boards along the edge. zp, out = height and distance of the purlin they rest on."""
    m = over * .42; dp = over - out; d0 = .16; s2 = .30; zb = zp + .10 + s2 * -(dp - m)                                                      # middle of the lower rafters where they end
    k0 = float(R.z(0, 0.0, m)); drop2 = k0 - zb; e0 = float(R.z(0, 0.0, d0)); R.board(acc, .08, .07, .15, .13, red); R.board(acc, .13, .20, .10, .05, 'tipw')
    if lod < 2: g = .235 if lod == 0 else .40; R.rafters(acc, d0, m + .5, g, .105 if lod == 0 else .16, .115, .245, red, tip, 2, .20); R.rafters(acc, m, over + .05, g, .12 if lod == 0 else .18, .14, drop2 - .07, red, tip, 2, s2)
    R.board(acc, m + .05, drop2 - .20, .14, .10, red); R.soffit(acc, m + .1, .235, red, .10); 
    for k in R.sides():                                                    # boards over the lower rafters
        q = 25 if lod < 2 else 7; d = np.array([m, over + .1]); A = np.stack([R._along(k, x, q) for x in d]); P = R.pos(k, A, np.full(A.shape, m), drop2 - .09); P = P + IN[k] * (d - m)[:, None, None] + UP * (s2 * (d - m))[:, None, None]; n = A.shape[1]; acc.add(P, strip_faces(1, 2, n), red, np.c_[A.ravel(), np.repeat(d, n), 0 * A.ravel()], .3); u = R._along(k, m, q); T_ = R.pos(k, u, np.full(n, m + .06), .235); B_ = R.pos(k, u, np.full(n, m), drop2 - .09); acc.add(np.stack([B_, T_]), strip_faces(1, 2, n), red, np.c_[np.tile(u, 2), np.repeat([0, .3], n), np.zeros(2 * n)], .35)      # riser between the two layers
    E = R.hiprafters(acc, over, .22, .26, .26, red, 'gold' if lod < 2 else None); return E
def spire(acc, z, H, lod):
    """Bronze finial: dew basin, bowl, lotus, nine rings, water flame, jewels. H = its whole height."""
    f = H / 11.5; at = lambda h: (0, 0, z + h * f); sg = 20 if lod == 0 else 10; acc.box(-.95 * f, .95 * f, -.95 * f, .95 * f, z - .3, z + .55 * f, 'bronze', .04); acc.box(-1.12 * f, 1.12 * f, -1.12 * f, 1.12 * f, z + .55 * f, z + .72 * f, 'bronze', .03); L_ = lambda h, p, **k: acc.lathe(at(h), np.array(p, float) * f, 'bronze', sg, **k)
    L_(.72, [(.80, 0), (.82, .10), (.74, .34), (.52, .56), (.22, .66), (.16, .70)]); L_(1.36, [(.16, 0), (.30, .06), (.62, .26), (.70, .36), (.60, .34), (.14, .16)], lobes=8, amp=.10); acc.tubes([at(1.2), at(11.0)], .085 * f, 'bronze', 8)
    for i in range(9):
        h = 2.15 + i * .62; r = .74 - i * .036; L_(h, [(r, -.06), (r + .03, 0), (r, .06), (r - .10, .05), (r - .12, 0), (r - .10, -.05), (r, -.06)]); L_(h, [(.10, -.12), (.17, -.08), (.17, .08), (.10, .12)])
        if lod < 2: a = np.arange(4) * np.pi / 2; d = np.c_[np.cos(a), np.sin(a), 0 * a]; acc.beams(np.array(at(h)) + d * .1 * f, np.array(at(h)) + d * (r - .06) * f, .05 * f, .06 * f, 'bronze')
        if lod == 0: a = np.arange(8) * np.pi / 4 + .2; b = np.array(at(h - .15)) + np.c_[np.cos(a), np.sin(a), 0 * a] * r * f; acc.boxes(b, (.05, .05, .16), None, 'bronze', .01)
    o = np.array([(.10, 0), (.30, .05), (.55, .28), (.50, .45), (.72, .62), (.58, .80), (.66, 1.02), (.44, 1.12), (.42, 1.36), (.24, 1.40), (.10, 1.72), (.07, 1.2), (.24, .95), (.12, .70), (.30, .50), (.07, .30)]) * f
    for i in range(4): a = i * np.pi / 2 + .4; acc.plate(o, .04 * f, at(7.75), (math.cos(a), math.sin(a), 0), UP, 'gold' if i < 0 else 'bronze')
    L_(9.70, [(.05, -.05), (.20, .02), (.27, .16), (.20, .31), (.06, .38)]); L_(10.30, [(.06, -.06), (.24, .04), (.34, .24), (.27, .44), (.10, .62), (.02, .86), (0, .88)])
def bell(lod=0):
    """Wind bell with its flat clapper, hanging from the origin."""
    a = Acc(120); a.tubes([(0, 0, 0), (0, 0, -.16)], .012, 'bronze', 5); a.lathe((0, 0, -.52), [(.150, 0), (.135, .03), (.115, .20), (.095, .30), (.05, .36), (0, .37)], 'bronze', 12, tint=.4); a.tubes([(0, 0, -.45), (0, 0, -.72)], .006, 'bronze', 4); a.plate([(-.09, 0), (.09, 0), (.12, -.14), (0, -.10), (-.12, -.14)], .012, (0, 0, -.70), (1, 0, 0), UP, 'bronze'); return a

def pagoda(acc, n, lod, podium=True):
    """n storeys, built at the scale of the five-storey one (eave line of the first roof 6.3 above ground, 7.4 a storey). Returns where the bells hang."""
    B = [3.55, 3.28, 3.0, 2.72, 2.45]; E = [7.9, 7.4, 6.9, 6.4, 5.95]; bells = []; ZE = [6.35 + 7.4 * i for i in range(n)]; ch = .03 if lod == 0 else 0
    if podium:
        for h, z0, z1 in ((6.5, -1.0, .42), (5.7, .42, 1.05)):
            acc.box(-h + .15, h - .15, -h + .15, h - .15, z0, z1 - .03, 'ashlar')
            for k in range(4): m = 11; e = np.linspace(-h, h, m + 1); c = (e[1:] + e[:-1]) / 2; acc.boxes(AL[k] * c[:, None] - IN[k] * (h - .28) + UP * (z1 - .11), (2 * h / m - .012, .60, .22), frame(AL[k]), 'ashlar', ch); acc.boxes(AL[k] * c[:, None] - IN[k] * (h - .16) + UP * ((z0 + z1) / 2 - .1), (2 * h / m - .02, .16, z1 - z0 - .2), frame(AL[k]), 'ashlar', ch)
        for k in range(4): acc.boxes([-IN[k] * (5.55 + (5 - i) * .30) + UP * (.21 * i - .06) for i in range(5)], np.array([(2.5, .34, .24)] * 5), frame(AL[k]), 'ashlar', ch); acc.boxes([AL[k] * s * 1.42 - IN[k] * 6.4 + UP * .4 for s in (-1, 1)], (.3, 1.9, .5), frame(AL[k]), 'ashlar', ch)
    for i in range(n):
        b, e, ze, last = B[i], E[i], ZE[i], i == n - 1; steps = 3; zp = ze + .02; zc = zp - 2.115; z0 = 1.05 if i == 0 else ZE[i - 1] + 2.62; over = e - b
        if i:                                                              # balcony on its own row of small brackets
            hb = b + .82; acc.box(-b, b, -b, b, z0 - 1.2, z0, 'panel'); ringbeam(acc, b + .28, b + .28, z0 - .52, .18, .2); ringbeam(acc, b + .60, b + .60, z0 - .19, .16, .16)
            for k in range(4): x = np.linspace(-b, b, 7); acc.boxes(AL[k] * x[:, None] - IN[k] * (b + .36) + UP * (z0 - .32), (.15, .62, .17), frame(AL[k]), 'red'); acc.boxes(AL[k] * x[:, None] - IN[k] * (b + .60) + UP * (z0 - .30), (.20, .20, .13), frame(AL[k]), 'red')
            acc.box(-hb, hb, -hb, hb, z0 - .11, z0, 'red', ch); railing(acc, hb - .08, hb - .08, z0, lod)
        body(acc, b, z0, zc - .15, lod, i == 0, i == 0); zt, out = bracketed(acc, b, zc, steps, lod)
        if last: R = Roof(e, e, ze, e, 3.75, .34, .68, 3.4, None, (), .27, .27, lod, 60 + i)
        else: R = Roof(e, e, ze, e - B[i + 1] + .1, 2.45, .34, .66, 3.4, None, (), .27, .27, lod, 60 + i)
        R.cover(acc, 'tile'); R.ridges(acc, .92, .56, two_step=True); C = eaves_red(R, acc, over, out, zt, lod); bells += [c - UP * .16 for c in C]
    if n == 5: spire(acc, ZE[-1] + 3.75, 11.6, lod)
    else: spire(acc, ZE[-1] + 3.75, 9.5, lod)
    return np.array(bells)
