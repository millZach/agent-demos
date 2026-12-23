"""World 3 helper: where things go. Towns sit on the ridge tops and shrink towards the centre; quay arcades line the walls that face the camera; the sand rivers stay
almost empty, with old statues, boats and rays; round the clam lies the shrine of the pearl tenders. One metre is MET times the distance from the centre."""
from w3_town import *
from w3_mats import LD
from w3_reef import *
import w3_reef as reef
MET = .0095                                          # metres -> share of the distance
MC = .0128                                           # metres at the clam
VIEW = math.radians(-90 - 12)                        # direction from the centre towards the camera, on the ground
RIM = np.array([np.cos(np.arange(10) * TAU / 10), np.sin(np.arange(10) * TAU / 10)]); OCC = []                                             # circles already built on: x, y, radius
def xy(lr, f, arm): th = theta(f, lr, arm); r = np.exp(lr); return r * np.cos(th), r * np.sin(th)
def along(lr, f, arm):
    """Heading of the ridge (towards the outside) and the direction pointing to lower f (the inner side)."""
    a, b = [np.array(xy(lr + d, f, arm)) for d in (-.01, .01)]; t = unit(b - a); p, q = [np.array(xy(lr, f + d, arm)) for d in (.01, -.01)]; n = unit(q - p); n = unit(n - t * (n @ t)); return t, n
_A = [np.zeros((4096, 3)), 0]
def free(x, y, rad, gap=1.0):
    if _A[1] > len(OCC): _A[1] = 0
    if _A[1] < len(OCC): _A[0][_A[1]:len(OCC)] = OCC[_A[1]:]; _A[1] = len(OCC)
    q = _A[0][:_A[1]]; return bool((np.hypot(q[:, 0] - x, q[:, 1] - y) > (rad + q[:, 2]) * gap).all())
def plan(rng):
    """Choose the town sites first: the ground is levelled there before it is built."""
    S = []
    for arm in (0, 1):
        for i, lr in enumerate(np.arange(math.log(1.02) + .30 * arm, math.log(32), .60)): S.append(dict(lr=float(lr), arm=arm, i=i, r=float(np.exp(lr))))
    for s in S:
        for d in (-.10, -.03, .04, .11): x, y = xy(s['lr'] + d, .645, s['arm']); reef.PADS.append((float(x), float(y), .165 * s['r'], 0.0))
    return S
def look_at(x, y, rng, jit=.25):
    """Turn so that the front (-y) faces roughly towards the camera."""
    return -math.radians(12) + rng.normal(0, jit)
def towns(W, B, rng, S, K, sight):
    kinds = ['dome', 'hall', 'palace', 'dome', 'tower', 'hall', 'dome', 'palace']; n_b = 0
    for s in S:
        r, m = s['r'], MET * s['r']; x, y = xy(s['lr'], .645, s['arm']); back = y / r; kind = kinds[(s['i'] * 3 + s['arm'] * 5) % 8]; kind = 'palace' if back > .55 and s['i'] % 2 == 0 else kind
        R_, hgt, sc = dict(dome=(17.5, 22, 1.0), hall=(13.5, 22, 1.12), palace=(17.5, 42, .55), tower=(11, 46, 1.25))[kind]
        for tries in range(60):
            d, f = rng.uniform(-.05, .05), rng.uniform(.60, .69); x, y = xy(s['lr'] + d, f, s['arm']); z = float(ground(x, y, fine=False)); q = 1 - .010 * tries
            if not any(sight(W, [[x, y, z + h * hgt * m]], R_ * m * .9)[0] for h in (.1, .5, .95)) and math.hypot(x, y, z + hgt * m) < 38.8 and free(x, y, R_ * m): break
        else: kind = None
        hub = None
        if kind: B(kind, (x, y, z - .3 * m), m * sc, look_at(x, y, rng), rng.integers(K[kind]), rng.random()); OCC.append((float(x), float(y), R_ * m)); hub = (float(x), float(y), z, R_ * m * .72); n_b += 1
        # smaller houses, tightest near the middle of town
        want = ([('tower', 7.0, 34, .74)] if kind != 'tower' else []) + [('small', 10.4, 13, 1.0)] * 3 + [('terrace', 7.0, 13, 1.12)] * 4 + [('spire', 4.2, 27, 1.0)] * 2 + [('terrace', 5.6, 11, .86)] * 5 + [('pod', 5.4, 8, 1.0)] * 7 + [('tower', 4.4, 20, .40)] + [('terrace', 4.0, 7, .60)] * 5 + [('pod', 3.6, 5, .66)] * 6
        for kd, rad, hh, sc in want:
            for tries in range(30):
                d = rng.normal(0, .045 + .0016 * tries); f = np.clip(rng.normal(.645, .055 + .004 * tries), .43, .865); x, y = xy(s['lr'] + d, f, s['arm']); x, y = float(x), float(y)
                if not free(x, y, rad * m, 1.02): continue
                z = float(ground(x, y, fine=False)); top = [[x, y, z + hh * m]]
                if z - float(ground(x + .85 * rad * m * RIM[0], y + .85 * rad * m * RIM[1], fine=False).min()) > (4.2 if kd in ('pod', 'tower') else 6.0) * m * sc: continue
                if sight(W, [[x, y, z]], rad * m)[0] or sight(W, top, rad * m * .6)[0] or math.hypot(x, y, z) > 38: continue
                B('dome2' if kd == 'small' else kd, (x, y, z - .3 * m), np.array([m * sc * rng.uniform(.9, 1.1)] * 2 + [m * sc * rng.uniform(.85, 1.2)])[None], look_at(x, y, rng, .5), rng.integers(K['dome2' if kd == 'small' else kd]), rng.random()); OCC.append((x, y, rad * m)); n_b += 1
                if hub and kd in ('small', 'pod') and rad > 5:          # glass walkway to the big house
                    a, b = np.array([x, y, z + 3.2 * m]), np.array([hub[0], hub[1], hub[2] + 3.2 * m]); v = b - a; L = np.linalg.norm(v); v /= L; a = a + v * rad * m * .8; L = L - rad * m * .8 - hub[3]; mid_ = a + v * L / 2
                    if m * 4 < L < 34 * m and not sight(W, [mid_], 2 * m)[0] and all(math.hypot(mid_[0] - p, mid_[1] - q) > c + 1.5 * m for p, q, c in OCC if (p, q) not in ((x, y), hub[:2])): B('tube', a, [[m, L, m]], [[math.asin(v[2]), 0, math.atan2(v[1], v[0]) - PI / 2]]); [B('leg', a + v * L * q - [0, 0, 1.6 * m], m * .8, 0.0) for q in (.33, .67)]
                break
        # people and lamps in the streets
        for nm, n, hh in (('diver', 46, 1), ('post', 11, 5)):
            d = rng.normal(0, .085, n); f = rng.uniform(.42, .87, n); x, y = xy(s['lr'] + d, f, s['arm']); z = ground(x, y); ok = np.array([free(a, b, .8 * m) for a, b in zip(x, y)]) & ~sight(W, np.c_[x, y, z + hh * m], m); c = int(ok.sum())
            if c: B(nm, np.c_[x, y, z][ok], m * (1.25 if nm == 'diver' else 1.0), rng.uniform(0, TAU, c), rng.integers(0, K[nm], c), rng.random(c))
        quay(W, B, rng, s, m, K, sight)
    return n_b
def quay(W, B, rng, s, m, K, sight):
    """Arcades along whichever wall of the ridge is turned to the camera, with stairs down to the sand."""
    step = 8.0 * MET / math.hypot(1, WIND / ARMS); n = int(.34 / step); lrs = s['lr'] - .17 + (np.arange(n) + .5) * step
    for f, side in ((S0 + .045, 1), (T1 - .035, -1)):
        row = []
        for j, lr in enumerate(lrs):
            x, y = [float(q) for q in xy(lr, f, s['arm'])]; t, nin = along(lr, f, s['arm']); out = nin * side
            if out @ np.array([math.cos(VIEW), math.sin(VIEW)]) < .35: continue
            r = math.exp(lr); mm = MET * r; top = float(ground(*(np.array([x, y]) - out * .11 * r), fine=False)); foot = float(ground(*(np.array([x, y]) + out * .07 * r), fine=False)); h = top - foot
            if h < .035 * r or sight(W, [[x, y, top]], 5 * mm)[0] or math.hypot(x, y) > 35: continue
            row.append((j, x, y, r, mm, top, foot, h, out))
        js = {q[0] for q in row}; run = lambda j: 1 + next(k for k in range(99) if j - k - 1 not in js) + next(k for k in range(99) if j + k + 1 not in js)
        for j, x, y, r, mm, top, foot, h, out in row:
            if run(j) < 4: continue          # no bay stands alone
            a = math.atan2(out[1], out[0]) + PI / 2; p = np.array([x, y]) + out * .004 * r
            if j % 13 == 6: B('stair', (p[0], p[1], top + .2 * mm), [[mm, mm * 1.1, mm * h / mm / 12.0]], a); OCC.append((p[0] + out[0] * .05 * r, p[1] + out[1] * .05 * r, 7 * mm))
            else: B('arcade', (p[0], p[1], foot - 1.3 * mm), [[mm * 1.0, mm, mm * (h + 1.5 * mm) / mm / 11.5]], a, rng.integers(K['arcade']), rng.random()); OCC.append((p[0], p[1], 5.2 * mm))
def farms(W, B, rng, S, K, sight):
    """Kelp in straight rows on the ridge tops between the towns."""
    for s in S:
        if s['r'] > 24: continue
        c = s['lr'] + .30;
        for q in range(6):
            f = .47 + .068 * q; lr = c - .085 + np.arange(0, .17, .0105) + rng.normal(0, .0008, 17)[:len(np.arange(0, .17, .0105))]; x, y = xy(lr, f, s['arm']); r = np.exp(lr); z = ground(x, y); h = r * rng.uniform(.115, .165, len(r)); ok = ~sight(W, np.c_[x, y, z + .5 * h], .06 * r) & np.array([free(a, b, .02 * e) for a, b, e in zip(x, y, r)]); n = int(ok.sum())
            if not n: continue
            B('kelp', np.c_[x, y, z - .002 * r][ok], np.c_[h, h, h][ok] * [.62, .62, 1], np.c_[rng.normal(0, .05, n), rng.normal(.10, .05, n), rng.uniform(0, TAU, n)], rng.integers(0, 4, n), rng.random(n)); k = rng.random(n) < .12; OCC.extend((float(a), float(b), .02 * float(e)) for a, b, e in zip(x[ok], y[ok], r[ok]))
            if k.any() and q % 2: x2, y2 = xy(lr[ok][k], f + .022, s['arm']); B('diver', np.c_[x2, y2, ground(x2, y2)], MET * 1.25 * r[ok][k], rng.uniform(0, TAU, int(k.sum())), rng.integers(0, K['diver'], int(k.sum())), rng.random(int(k.sum())))
def ruins(W, B, rng, K, sight):
    """Old kings in the sand rivers, and one fallen head at the edge of the court."""
    for r, off, sc in ((.98, -130, .145), (1.0, -124, .14), (1.04, -134, .13)):
        a = VIEW + math.radians(off); x, y = r * math.cos(a), r * math.sin(a); z = float(ground(x, y))
        if not sight(W, [[x, y, z + sc * .6]], sc * 1.1)[0]: B('idol', (x, y, z + sc * .62), sc, [[-.30, .24, VIEW + PI / 2 + .12]], 0, rng.random()); OCC.append((x, y, sc * 1.0)); break
    for nm, lr, arm, f, sc, tilt, sink in (('idol', math.log(1.55), 0, .13, .115, (-.35, .30), .55), ('king', math.log(5.2), 1, .20, .036, (.10, -.12), 1.2), ('idol', math.log(9.5), 0, .12, .120, (-.5, -.42), .50), ('king', math.log(2.5), 1, .235, .030, (-.05, .14), 1.0), ('idol', math.log(3.6), 0, .16, .10, (-.25, .5), .45), ('king', math.log(17), 0, .20, .036, (.06, .10), 1.2)):
        best = None
        for d in np.linspace(-.5, .5, 41):           # slide along the river until it is clear of the view and in the near half
            x, y = [float(q) for q in xy(lr + d, f, arm)]; r = math.exp(lr + d); z = float(ground(x, y)); rad = sc * r * (1.1 if nm == 'idol' else 2.4); hh = sc * r * (.5 if nm == 'idol' else 6)
            if sight(W, [[x, y, z + hh]], rad)[0] or not free(x, y, rad * .8): continue
            v = abs(d) + .6 * abs(math.cos(math.atan2(y, x) - VIEW) - .25)
            if best is None or v < best[0]: best = (v, x, y, z, r, rad)
        if best: _, x, y, z, r, rad = best; B(nm, (x, y, z + sc * r * ((1.2 if nm == 'idol' else 0) - sink)), sc * r, [[tilt[0], tilt[1], -.2 + rng.normal(0, .35)]], 0, rng.random()); OCC.append((x, y, rad * .8))
def causeway(W, B, rng, K, sight):
    """Stepping slabs and lamps up the sand river to the shrine, with the procession on it."""
    for arm in (0, 1):
        lr = math.log(.70)
        while lr < math.log(26):
            r = math.exp(lr); m = MET * r; x, y = [float(q) for q in xy(lr, .115, arm)]; t, n = along(lr, .115, arm); a = math.atan2(t[1], t[0]) + PI / 2; z = float(ground(x, y, fine=False))
            if free(x, y, 3 * m): B('slab', (x, y, z + .05 * m), m * .95, a + rng.normal(0, .06), rng.integers(K['slab']), rng.random())
            lr += 5.0 * MET / 2.926
        lr = np.arange(math.log(.74), math.log(20), .062); x, y = xy(lr, .115, arm); r = np.exp(lr)
        for sd in (-1, 1): x, y = xy(lr, .115 + sd * .026, arm); z = ground(x, y, fine=False); ok = ~sight(W, np.c_[x, y, z + .05 * r], .006 * r); B('post', np.c_[x, y, z][ok], MET * r[ok] * 1.05, 0.0)
        n = 190; k_ = rng.uniform(math.log(.72), math.log(16), 34); lr = rng.choice(k_, n) + rng.normal(0, .030, n); f = .115 + rng.normal(0, .008, n); x, y = xy(lr, f, arm); r = np.exp(lr); z = ground(x, y, fine=False); ok = ~sight(W, np.c_[x, y, z + .02 * r], .008 * r); e = np.array([math.atan2(*along(a, .115, arm)[0][::-1]) for a in lr]); B('diver', np.c_[x, y, z + .035 * MET * r][ok], MET * r[ok] * 1.3, (e - PI / 2 + rng.normal(0, .25, n))[ok], rng.integers(0, K['diver'], n)[ok], rng.random(n)[ok])

# ---------------------------------------------------------------- the shrine
def slab(seed):
    rng = np.random.default_rng(seed); a = np.arange(9) * TAU / 9; r = rng.uniform(.88, 1.05, 9); P = np.c_[2.6 * r * np.cos(a), 2.1 * r * np.sin(a)]; return Part(seed).add(prism(P, -.6, .22, P * .95), 'stone', rnd=rng.random(), a=.8)
def shrine(W, B, rng, rims, M_, K, sight):
    g = Part(9); m = MC; va = VIEW; R0 = .158
    # round pavement of pearl-shell and stone, half under the sand
    for r0, r1, h, mt in ((.515, .600, .0050, 'stone'), (.500, .520, .017, 'shell'), (.596, .612, .015, 'shell')):
        a = np.arange(181) * TAU / 180; z = np.array([float(ground(.555 * math.cos(q), .555 * math.sin(q), fine=False)) for q in a[:180]]); z = np.r_[z, z[:1]] + h * .4; pr = [(r0, -.03), (r0, h * .8), (r0 + .002, h), (r1 - .002, h), (r1, h * .8), (r1, -.03)]; g.add(grid(np.stack([np.stack([p * np.cos(a), p * np.sin(a), z + q], -1) for p, q in pr]).transpose(1, 0, 2)[:, ::-1]), mt, rnd=.5, a=.8)
    for r0, r1, k in ((.5215, .5475, 84), (.5505, .5725, 90), (.5755, .5945, 96)):       # three rings of worn slabs
        z = ground(.555 * np.cos(np.arange(k) * TAU / k), .555 * np.sin(np.arange(k) * TAU / k), fine=False) + .0105
        for q in range(k):
            a0, a1 = (q + .04) * TAU / k, (q + .96) * TAU / k; P = np.array([[r0 * math.cos(a0), r0 * math.sin(a0)], [r1 * math.cos(a0), r1 * math.sin(a0)], [r1 * math.cos((a0 + a1) / 2), r1 * math.sin((a0 + a1) / 2)], [r1 * math.cos(a1), r1 * math.sin(a1)], [r0 * math.cos(a1), r0 * math.sin(a1)], [r0 * math.cos((a0 + a1) / 2), r0 * math.sin((a0 + a1) / 2)]]); h = float(z[q]) + rng.uniform(-.0012, .0016); g.add(prism(P, h - .012, h, P.mean(0) + (P - P.mean(0)) * .955), 'paver', rnd=rng.random(), a=.8)
    # scaffolds either side of the pearl: posts, boards that follow its curve, ladders, braces
    skin = rims['flesh'].reshape(-1, 3)
    def floor_at(p): d = np.hypot(skin[:, 0] - p[0], skin[:, 1] - p[1]); return float(skin[np.argsort(d)[:6], 2].max())
    seats = []
    for sd in (-1, 1):
        angs = va + sd * np.radians(np.linspace(77, 133, 8)); lev = [(-.055, .0), (.012, .0), (.076, .0)]; ro = .226; top = .118
        for i, a in enumerate(angs):
            d = np.array([math.cos(a), math.sin(a)])
            for r_ in (.1775, ro): p = d * r_; g.add(rod([*p, floor_at(p) - .006], [*p, top + .012 * (i % 3)], .00125, 6), 'wood', rnd=.2 + .07 * i); g.add(cyl(.0042, -.004, .0025, 8), 'brass', t=[*p, floor_at(p)], a=.6)
            for z, _ in lev: ri = math.sqrt(max(R0 ** 2 - z ** 2, 0)) + .0085; g.add(rod([*(d * (ri - .001)), z - .0012], [*(d * (ro + .006)), z - .0012], .0010, 5), 'wood', rnd=.6)
            if i:
                d0 = np.array([math.cos(angs[i - 1]), math.sin(angs[i - 1])])
                for z, _ in lev:
                    for hh in (z - .0022, z + .0115): g.add(rod([*(d0 * ro), hh], [*(d * ro), hh], .0008, 5), 'wood', rnd=.4)
                if i % 2: g.add(rod([*(d0 * ro), lev[0][0]], [*(d * ro), lev[1][0]], .0008, 5), 'wood'); g.add(rod([*(d * ro), lev[1][0]], [*(d0 * ro), lev[2][0]], .0008, 5), 'wood')
                g.add(tube(np.array([[*(d0 * .1775), top], [*((d0 + d) * .0885), top - .006], [*(d * .1775), top]]), .0005, 4), 'rope')
        for z, _ in lev:              # boards
            ri = math.sqrt(R0 ** 2 - z ** 2) + .0085; A = np.linspace(angs[0] - sd * .03, angs[-1] + sd * .03, 25)
            for k in range(5):
                q0 = ri + (ro - ri + .004) * k / 5; q1 = ri + (ro - ri + .004) * (k + .88) / 5; pr = [(q0, -.0011), (q0, .0), (q1, .0), (q1, -.0011)]; P = np.stack([np.stack([p * np.cos(A), p * np.sin(A), np.full(25, z + h)], -1) for p, h in pr + pr[:1]]); s, F = grid(P); g.add((s, F if sd < 0 else [f[:, ::-1] for f in F]), 'wood', rnd=rng.random())
            for j in range(3 if z > 0 else 4): a = angs[0] + (angs[-1] - angs[0]) * (.02 + .30 * j + rng.uniform(0, .10)); seats.append((a, ri + .0115, z, rng.random() < .78))
        for (z0, _), (z1, _) in zip(lev, lev[1:]):      # ladders
            a = angs[-2] if z0 < 0 else angs[2]; d = np.array([math.cos(a), math.sin(a)]); e = np.array([-d[1], d[0]]); b0, b1 = [*(d * (ro + .016)), z0], [*(d * (ro - .002)), z1 + .012]
            for q in (-1, 1): g.add(rod(np.array(b0) + np.r_[e * q * .0034, 0], np.array(b1) + np.r_[e * q * .0034, 0], .0007, 5), 'wood', rnd=.8)
            for q in np.linspace(.05, .95, 13): c = np.array(b0) + (np.array(b1) - b0) * q; g.add(rod(c - np.r_[e * .0034, 0], c + np.r_[e * .0034, 0], .0005, 4), 'wood', rnd=.8)
    for a, r_, z, pol in seats: p = np.array([r_ * math.cos(a), r_ * math.sin(a), z]); B('polisher' if pol else 'diver', p, MC * .98, a - PI / 2 + rng.normal(0, .12), rng.integers(K['polisher' if pol else 'diver']), rng.random())
    # bosun's chairs let down from the rim of the upper valve, behind and above the pearl
    up = rims['up']; n = len(up)
    for q, h, back in ((.36, .118, .128), (.43, .168, .085), (.57, .172, .080), (.64, .112, .132)):
        c = up[int(q * n)]; d = np.array([math.cos(va + PI), math.sin(va + PI)]); side = np.array([-d[1], d[0]]); lat = float(c[:2] @ side) * .42; p2 = d * back + side * lat; e = np.r_[p2, h]; k = max(1.0, .188 / np.linalg.norm(e)); e = e * k; t = np.linspace(0, 1, 9)[:, None]; hook = c - unit(np.r_[c[:2] * 1.0, 0]) * .006
        for o in (-.0032, .0032): L = hook + (e + np.r_[side * o, .026] - hook) * t; g.add(tube(L - [0, 0, .010] * np.sin(t * PI), .00055, 5), 'rope')
        g.add(cbox(-.0052, .0052, -.0022, .0022, -.0008, .0, .0003), 'wood', rotz(math.atan2(side[1], side[0])), e); g.add(tube(np.array([hook + [0, 0, .004], hook - [0, 0, .004]]), .0035, 8, caps=True), 'brass'); [g.add(rod(e + np.r_[side * o, 0], e + np.r_[side * o, .026], .0005, 4), 'rope') for o in (-.0045, .0045)]
        B('polisher', e, MC * .95, math.atan2(p2[1], p2[0]) - PI / 2, rng.integers(K['polisher']), rng.random())
    # stairs over the lip, lamps on the pavement, tenders on lip and floor
    lo = rims['lo']; th = np.arctan2(lo[:, 1], lo[:, 0])
    for off in (-50, 47):
        a = va + math.radians(off); w = np.abs((th - a + PI) % TAU - PI) < .16; i = np.nonzero(w)[0]; i = i[np.argmin(lo[i, 2])]; p = lo[i]; d = unit(np.r_[p[:2], 0]); gz = float(ground(*(p[:2] + d[:2] * .10), fine=False)); H = (p[2] + .006 - gz) / m; run = H * 1.05; g.put(flight(4.2, H, run, 24), rotz(math.atan2(d[1], d[0]) + PI / 2) * m, p + d * .012 + [0, 0, .006]); q = p + d * (.016 + run * m)
        for k in range(9): s_ = p + d * (.012 + run * m * (k + .5) / 9); B('diver', s_ + np.r_[np.array([-d[1], d[0]]) * rng.uniform(-.014, .014), .0062 - (k + .5) / 9 * H * m], m, math.atan2(d[1], d[0]) - PI / 2 + (PI if k % 4 == 3 else 0) + rng.normal(0, .2), rng.integers(K['diver']), rng.random())
        W.steps = getattr(W, 'steps', []) + [q]
    a = np.arange(26) * TAU / 26 + .06; p = np.c_[.606 * np.cos(a), .606 * np.sin(a)]; z = ground(p[:, 0], p[:, 1], fine=False) + .016; ok = ~sight(W, np.c_[p, z + .05], .010); B('post', np.c_[p, z][ok], m * .95, 0.0)
    n = 120; a = rng.uniform(0, TAU, n); r_ = rng.uniform(.52, .60, n); p = np.c_[r_ * np.cos(a), r_ * np.sin(a)]; z = ground(p[:, 0], p[:, 1], fine=False) + .0145; ok = ~sight(W, np.c_[p, z + .012], .010); B('diver', np.c_[p, z][ok], m, np.where(rng.random(n) < .6, a - PI / 2, rng.uniform(0, TAU, n))[ok], rng.integers(0, K['diver'], n)[ok], rng.random(n)[ok])
    for i in np.linspace(.06, .94, 34): j = int(i * (len(lo) - 1)); p = lo[j]; (B('kneeler', p + [0, 0, .0045], m, math.atan2(p[1], p[0]) - PI / 2 + rng.normal(0, .4), rng.integers(K['kneeler']), rng.random()) if rng.random() < .40 and not sight(W, [p + [0, 0, .02]], .008)[0] else None)
    for i in rng.uniform(.04, .96, 70):          # barnacles crusting the lip itself, in clusters
        j = int((round(i * 11) / 11 + rng.normal(0, .016)) * (len(lo) - 1)); j = min(max(j, 0), len(lo) - 1); p = lo[j]; d = unit(np.r_[p[:2], 0]); s_ = rng.uniform(.0022, .0052); q = p + d * rng.uniform(.001, .006) - [0, 0, rng.uniform(.001, .012)]
        if not sight(W, [q], s_ * 1.5)[0]: B('barn', q, s_, euler(frames(np.array([d * .8 + [0, 0, .6]]), rng.uniform(0, TAU))), rng.integers(3), rng.random())
    # growth on the outside of the shell: barnacles, little sponges and corals on the lower flanks
    O = rims['outlo']; nr, na = O.shape[:2]; N_ = normals_out(O); k = 260; i = (nr * rng.uniform(.45, .97, k)).astype(int); j = (na * rng.uniform(.05, .95, k)).astype(int); p, nv = O[i, j], N_[i, j]; ok = p[:, 2] > ground(p[:, 0], p[:, 1], fine=False); e = euler(frames(nv, rng.uniform(0, TAU, k)))
    ba = ok & (np.arange(k) % 4 != 0); B('barn', p[ba], rng.uniform(.0035, .0085, k)[ba], e[ba], rng.integers(0, 3, k)[ba], rng.random(k)[ba]); co = ok & ~ba & ~sight(W, p, .02)
    for nm in ('stag', 'sponge', 'leafy', 'anem', 'pillar'): w = co & (rng.integers(0, 5, k) == ['stag', 'sponge', 'leafy', 'anem', 'pillar'].index(nm)); B(nm, p[w], rng.uniform(.012, .026, k)[w], e[w], rng.integers(0, 2, k)[w], rng.random(k)[w])
    # a garden round the foot of the shell, thickest where it meets the sand
    n = 420; a = rng.uniform(0, TAU, n); r_ = .20 + .29 * rng.random(n) ** .7; p = np.c_[r_ * np.cos(a), r_ * np.sin(a)]; z = ground(p[:, 0], p[:, 1], fine=False); Q = O.reshape(-1, 3)[::23]; roof = np.array([np.min(np.where(np.hypot(Q[:, 0] - x, Q[:, 1] - y) < .022, Q[:, 2], 9.0)) for x, y in p]); s_ = rng.uniform(.014, .046, n) * (1 - .45 * (r_ - .2) / .29); st = np.array([np.hypot(*(p - q[:2]).T) < .075 for q in W.steps]).any(0); ok = (roof - z > s_ * 1.15) & ~st & ~sight(W, np.c_[p, z + s_ * .8], s_); stand = (cnoise(a, 2 * r_, 7, 4, 2) * 12).astype(int) % 6; kinds = ['stag', 'brain', 'leafy', 'table', 'sponge', 'anem']
    for j, nm in enumerate(kinds): w = ok & (np.where(rng.random(n) < .7, stand, rng.integers(0, 6, n)) == j); B(nm, np.c_[p, z - .05 * s_][w], s_[w], np.c_[rng.normal(0, .08, (n, 2)), rng.uniform(0, TAU, n)][w], rng.integers(0, K[nm], n)[w], (.15 * j + rng.normal(0, .03, n))[w] % 1)
    # sea life on the sand of the court
    for nm, n, lo_, hi_ in (('star', 26, .009, .015), ('urchin', 5, .010, .015), ('rock', 16, .012, .034), ('anem', 12, .016, .030), ('grass', 26, .014, .026)): a = rng.uniform(0, TAU, n); r_ = rng.uniform(.62, .92, n) if nm != 'star' else rng.uniform(.46, .9, n); p = np.c_[r_ * np.cos(a), r_ * np.sin(a)]; z = ground(p[:, 0], p[:, 1]); s_ = rng.uniform(lo_, hi_, n); ok = ~sight(W, np.c_[p, z + s_], s_); B(nm, np.c_[p, z][ok], s_[ok], rng.uniform(0, TAU, n)[ok], rng.integers(0, K[nm], n)[ok], rng.random(n)[ok])
    return g
def normals_out(O): n = unit(np.cross(np.gradient(O, axis=1), np.gradient(O, axis=0))); c = O.reshape(-1, 3).mean(0) + [0, 0, .12]; return n * np.sign(((O - c) * n).sum(-1, keepdims=True))

# ---------------------------------------------------------------- everything that swims
def movers(W, rng, inst, K, sight):
    """Creatures and boats. inst(kind, pos, scale, rot, pick, tint) makes the instancer; every frame sets places and headings from the time alone."""
    def drive(ob, fn):
        def go(fr, u):
            p, r = fn(fr['t'], fr['beat']); ob.data.vertices.foreach_set('co', np.ascontiguousarray(p, 'f4').ravel()); ob.data.attributes['i_rot'].data.foreach_set('vector', np.ascontiguousarray(r, 'f4').ravel()); ob.data.update()
        W.tick.append(go)
    def clear(fn, rad): return ~np.any([sight(W, fn(t, 0)[0], rad) for t in np.arange(14, 23, 1.5)], 0)
    # shoals that turn together
    P, S_, C, pk, ti = [], [], [], [], []; n_s = 0
    for lr in np.arange(math.log(.75), math.log(26), .235):
        for tries in range(30):
            r = math.exp(lr); a = rng.uniform(0, TAU); c = np.array([r * math.cos(a), r * math.sin(a)]); z = float(ground(*c, fine=False)) + r * rng.uniform(.13, .34); R_ = r * rng.uniform(.06, .12)
            if not sight(W, [[*c, z]], .20 * r)[0] and math.hypot(*c, z) < 36: break
        else: continue
        n = int(rng.integers(70, 150)); e = rng.normal(0, 1, (n, 3)) * [.42, .95, .30]; e *= (rng.random(n) ** .25 / np.maximum(1, np.linalg.norm(e, axis=1) / 1.9))[:, None]; P.append(e * r * .070); S_.append(np.full(n, r) * rng.uniform(.022, .031, n)); C.append(np.tile([*c, z, R_, rng.uniform(0, TAU), rng.choice([-1, 1]) * rng.uniform(.28, .5)], (n, 1))); pk.append(np.full(n, rng.integers(K['fish']))); ti.append(np.full(n, rng.random()) + rng.normal(0, .02, n)); n_s += 1
    P, S_, C, pk, ti = map(np.concatenate, (P, S_, C, pk, ti)); lag = P[:, 1] / C[:, 3]; wob = rng.uniform(0, TAU, len(P))
    def shoal(t, beat):
        a = C[:, 4] + C[:, 5] * (t - 13) + .55 * np.sin(.9 * t + C[:, 4]); s = np.sign(C[:, 5]); b = a + s * lag * .55; w = C[:, 3] + P[:, 0] * (1 - .10 * beat); h = np.arctan2(s * np.cos(b), -s * np.sin(b)); q = np.c_[C[:, 0] + w * np.cos(b), C[:, 1] + w * np.sin(b), C[:, 2] + P[:, 2] * (1 - .10 * beat) + .16 * C[:, 3] * np.sin(1.1 * t + b)]; return q, np.c_[.12 * np.cos(1.1 * t + b), .25 * s + .08 * np.sin(9 * t + wob), h - PI / 2 + .10 * np.sin(11 * t + wob)]
    drive(inst('fish', *shoal(15, 0)[:1], S_, shoal(15, 0)[1], pk, ti % 1), shoal)
    # boats running up the sand rivers towards the centre
    n = 30; lr0 = rng.uniform(math.log(.95), math.log(24), n); arm = rng.integers(0, 2, n); f = rng.uniform(.05, .22, n); h = rng.uniform(.07, .24, n); v = rng.choice([-1, -1, 1], n) * rng.uniform(.010, .022, n); tn = rng.random(n)
    def track():         # each boat's line through the water, smoothed, with the length run along it
        e = np.linspace(-.34, .34, 341); L_ = lr0[:, None] + e; x, y = xy(L_, np.repeat(f[:, None], 341, 1), arm[:, None]); k = np.hanning(43); k /= k.sum(); P = np.stack([np.array([np.convolve(np.pad(q / np.exp(a), 21, mode='edge'), k, 'valid') * np.exp(a) for q, a in zip(c, L_)]) for c in (x, y)], -1); s_ = np.cumsum(np.r_['1', np.zeros((len(P), 1)), np.linalg.norm(np.diff(P, axis=1), axis=-1) / np.exp(L_[:, 1:])], 1); return P, s_ - s_[:, 170:171]
    def boats(t, beat):
        s = v * 2.9 * (t - 18); at = lambda d: np.array([[np.interp(a + d * np.sign(b), q, p[:, c]) for c in (0, 1)] for a, b, q, p in zip(s, v, AR, TR)]); p0, p1 = at(0.0), at(.03); r = np.exp(lr0); d = p1 - p0; return np.c_[p0, zb + h * r + .004 * r * np.sin(1.3 * t + tn * 9)], np.c_[0 * r, .05 * np.sin(1.1 * t + tn * 9), np.arctan2(d[:, 1], d[:, 0]) - PI / 2]
    x, y = xy(lr0, f, arm); zb = ground(x, y, fine=False); TR, AR = track(); ok = clear(boats, .06 * np.exp(lr0)); lr0, arm, f, h, v, tn, zb, TR, AR = [q[ok] for q in (lr0, arm, f, h, v, tn, zb, TR, AR)]; drive(inst('sub', boats(18, 0)[0], MET * np.exp(lr0) * 1.15, boats(18, 0)[1], rng.integers(0, K['sub'], len(v)), tn), boats)
    # rays, turtles and whales on long easy curves
    def gliders(kind, n, lo, hi, zlo, zhi, size, sp, rad):
        r = np.exp(rng.uniform(math.log(lo), math.log(hi), n)); a = rng.uniform(0, TAU, n); c = np.c_[r * np.cos(a), r * np.sin(a)]; z = ground(c[:, 0], c[:, 1], fine=False) + r * rng.uniform(zlo, zhi, n); hd = rng.uniform(0, TAU, n); k = rng.uniform(-.10, .10, n); tn = rng.random(n); s = size * r * rng.uniform(.8, 1.2, n)
        def go(t, beat): q = hd + k * (t - 18); d = sp * r * (t - 18); return np.c_[c[:, 0] + d * np.cos(q), c[:, 1] + d * np.sin(q), z + .012 * r * np.sin(.8 * t + tn * 9)], np.c_[.06 * np.cos(.8 * t + tn * 9), -k * 2.2 + 0 * q, q + k * (t - 18) - PI / 2]
        ok = clear(go, rad * r) & (np.linalg.norm(np.c_[c, z], axis=1) < 35); r, a, c, z, hd, k, tn, s = [q[ok] for q in (r, a, c, z, hd, k, tn, s)]
        if len(r): drive(inst(kind, go(18, 0)[0], s, go(18, 0)[1], np.zeros(len(r), int), tn), go)
    gliders('manta', 24, 1.1, 22, .16, .42, .0125, .022, .09); gliders('turtle', 30, .8, 14, .10, .30, .018, .015, .05)
    gliders('swimmer', 90, .75, 18, .05, .22, MET * 1.35, .012, .03)
    va = VIEW; e_ = [(a, r_, z_, h_) for a, r_, z_, h_ in ((-70, .40, .10, 2.4), (-96, .36, .22, 2.0), (66, .41, .06, -2.2), (88, .37, .19, -1.8), (118, .33, .30, -1.2), (-122, .34, .34, 1.2))]; c_ = np.array([[r_ * math.cos(va + math.radians(a)), r_ * math.sin(va + math.radians(a)), z_] for a, r_, z_, _ in e_]); h_ = np.array([va + math.radians(a) + PI + .9 * np.sign(a) for a, *_ in e_]); ph_ = np.arange(len(e_)) * 1.7
    def tend(t, beat): k = h_ + .5 * np.sin(.35 * t + ph_); return c_ + np.c_[.016 * np.sin(.35 * t + ph_), .016 * np.cos(.3 * t + ph_), .010 * np.sin(.8 * t + ph_)], np.c_[.15 * np.sin(.8 * t + ph_), 0 * k, k - PI / 2]
    ok = clear(tend, .02); c_, h_, ph_ = c_[ok], h_[ok], ph_[ok]
    if len(c_): drive(inst('swimmer', tend(18, 0)[0], np.full(len(c_), MC), tend(18, 0)[1], np.arange(len(c_)) % K['swimmer'], rng.random(len(c_))), tend)
    Q = np.array([[-8.5, -3.5, 3.4, .20, .55], [11.5, 13.5, 5.4, .33, 2.7], [-15, 17, 7.5, .40, .1], [2.9, 4.6, 1.85, .10, 2.2]]); ok = ~np.any([sight(W, Q[:, :3] + np.c_[np.cos(Q[:, 4]), np.sin(Q[:, 4]), 0 * Q[:, 4]] * (.30 * Q[:, 3] * (t - 17))[:, None], Q[:, 3] * 6) for t in (14.5, 16, 18, 20, 22)], 0); Q = Q[ok]
    def whales(t, beat): d = .30 * Q[:, 3] * (t - 17); return np.c_[Q[:, 0] + d * np.cos(Q[:, 4]), Q[:, 1] + d * np.sin(Q[:, 4]), Q[:, 2] + .25 * Q[:, 3] * np.sin(.6 * t + Q[:, 0])], np.c_[.07 * np.cos(.6 * t + Q[:, 0]), .10 * np.sin(.4 * t + Q[:, 1]), Q[:, 4] - PI / 2]
    if len(Q): drive(inst('whale', whales(17, 0)[0], Q[:, 3], whales(17, 0)[1], np.zeros(len(Q), int), None), whales)
    n = 44; r = np.exp(rng.uniform(math.log(1.0), math.log(24), n)); a = rng.uniform(0, TAU, n); c = np.c_[r * np.cos(a), r * np.sin(a)]; z = ground(c[:, 0], c[:, 1], fine=False) + r * rng.uniform(.22, .50, n); s = r * rng.uniform(.012, .026, n); ph = rng.uniform(0, 6, n)
    def drift(t, beat): return np.c_[c + .02 * r[:, None] * np.c_[np.sin(.3 * t + ph), np.cos(.26 * t + ph)], z + r * (.012 * np.sin(.7 * t + ph) + .0022 * beat)], np.c_[.2 * np.sin(.5 * t + ph), .2 * np.cos(.4 * t + ph), ph]
    ok = clear(drift, .06 * r) & (np.linalg.norm(np.c_[c, z], axis=1) < 36); r, c, z, s, ph = [q[ok] for q in (r, c, z, s, ph)]; drive(inst('jelly', drift(15, 0)[0], s, drift(15, 0)[1], rng.integers(0, K['jelly'], len(r)), rng.random(len(r))), drift)
    return n_s
def lifts(W, B, rng, inst, K, sight):
    """Glass floats moored over the towns, each with a bell running up and down its cable."""
    L = []
    for lr in np.arange(math.log(1.25), math.log(22), .42):
        for tries in range(60):
            r = math.exp(lr + rng.uniform(-.1, .1)); m = MET * r; arm = rng.integers(2); f = rng.choice([.425, .86]) + rng.normal(0, .01); x, y = [float(q) for q in xy(math.log(r), f, arm)]; z = float(ground(x, y, fine=False)); H = r * rng.uniform(.34, .52)
            if free(x, y, 4 * m) and not any(sight(W, [[x, y, z + H * q]], 7 * m)[0] for q in (.1, .4, .7, 1.0)) and math.hypot(x, y, z + H) < 37: L.append((x, y, z, H, m, rng.random())); OCC.append((x, y, 4 * m)); break
    L = np.array(L); B('balloon', L[:, :3] + np.c_[0 * L[:, 3], 0 * L[:, 3], L[:, 3]], L[:, 4], L[:, 5] * 6, 0, L[:, 5]); B('cable', L[:, :3], np.c_[L[:, 4], L[:, 4], L[:, 3] - 8 * L[:, 4]], 0.0); B('landing', L[:, :3], L[:, 4], 0.0)
    def run(t, beat): q = .5 - .5 * np.cos(.42 * t + L[:, 5] * 9); return np.c_[L[:, :2], L[:, 2] + 3.0 * L[:, 4] + q * (L[:, 3] - 18 * L[:, 4])], np.c_[.03 * np.sin(1.2 * t + L[:, 5] * 5), 0 * q, L[:, 5] * 6]
    ob = inst('bell', run(15, 0)[0], L[:, 4], run(15, 0)[1], rng.integers(0, K['bell'], len(L)), L[:, 5])
    def go(fr, u): p, r = run(fr['t'], 0); ob.data.vertices.foreach_set('co', np.ascontiguousarray(p, 'f4').ravel()); ob.data.attributes['i_rot'].data.foreach_set('vector', np.ascontiguousarray(r, 'f4').ravel()); ob.data.update()
    W.tick.append(go); return len(L)
def beams(W, M, rng, sight):
    """Sunbeams standing in the water: soft cards along the light, turned to the camera, sized by their distance from the centre."""
    from base import cam_dir
    ax = -LD; e = unit(np.cross(ax, cam_dir(-13, 25))); V, F, C = [], [], []; n = 0; U, T = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 9))
    for lr in np.arange(math.log(.95), math.log(30), .060):
        for tries in range(12):
            r = math.exp(lr); a = rng.uniform(0, TAU); w = r * rng.uniform(.07, .20); L = r * rng.uniform(.9, 1.45); p = np.array([r * math.cos(a), r * math.sin(a), 0]); p[2] = float(ground(p[0], p[1], fine=False)) - .04 * r; q = p + ax * L * np.linspace(.05, .95, 9)[:, None]
            if np.linalg.norm(q[-1]) < 38.5 and not sight(W, q, w * .7, .03).any(): break
        else: continue
        s = rng.random(); P = p + ax * (L * T)[..., None] + e * ((U - .5) * 2 * w * (1.25 - .45 * T))[..., None]; m, f = grid(P); F.append(f[0] + 45 * n); V.append(m); C.append(np.stack([U, T, np.full(U.shape, s), np.ones(U.shape)], -1).reshape(-1, 4)); n += 1
    side = unit(np.cross(ax, cam_dir(-13, 25)))        # the great shaft that comes down towards the pearl and fades before it gets there
    for q, k, s in ((0, 1.0, .97), (-.10, .62, .80), (.12, .50, .90)):
        t = .85 * 40 ** (np.linspace(0, 1, 9))[:, None]; hw = (.08 + .085 * t) * k; P = (ax + side * q) * t[..., None] + side * ((U - .5) * 2 * hw)[..., None]; P = P * np.minimum(1, 38.6 / np.linalg.norm(P, axis=-1))[..., None]; m, f = grid(P); F.append(f[0] + 45 * n); V.append(m); C.append(np.stack([U, T, np.full(U.shape, s), np.ones(U.shape)], -1).reshape(-1, 4)); n += 1
    ob = W.mesh('beams', np.concatenate(V), np.concatenate(F), [M['beam']], attrs={'bm': ('FLOAT_COLOR', 'POINT', np.concatenate(C).astype('f4'))})
    for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'): setattr(ob, k, False)
    return n
def motes(W, rng, inst, sight):
    """Drifting specks, and strings of bubbles from houses and helmets."""
    n = 5200; r = np.exp(rng.uniform(math.log(.25), math.log(30), n)); a = VIEW + rng.normal(0, 1.3, n); z = r * rng.uniform(-.1, .65, n); p = np.c_[r * np.cos(a), r * np.sin(a), z]; ok = (z > ground(p[:, 0], p[:, 1], fine=False) + .02 * r) & (np.linalg.norm(p, axis=1) < 37) & ~sight(W, p, .004 * r, .05); p, r = p[ok], r[ok]; ob = inst('mote', p, r * rng.uniform(.0007, .0016, len(r)), np.zeros((len(r), 3)), np.zeros(len(r), int), rng.random(len(r))); ph = rng.uniform(0, 6, (len(r), 3))
    def go(fr, u): ob.data.vertices.foreach_set('co', (p + .010 * r[:, None] * np.sin(.5 * fr['t'] + ph)).astype('f4').ravel()); ob.data.update()
    W.tick.append(go); k = 110; pick = [q for q in OCC if math.hypot(q[0], q[1]) > .8]; idx = rng.choice(len(pick), min(k, len(pick)), replace=False); src = np.array([pick[i] for i in idx]); R_ = np.hypot(src[:, 0], src[:, 1]); src[:, 0] += src[:, 2] * .9; zs = ground(src[:, 0], src[:, 1], fine=False); j = 14; ph2 = rng.random((len(src), 1)); e = (np.arange(j)[None] + .0) / j; wob = rng.uniform(0, 6, (len(src), j)); size = rng.uniform(.0011, .0030, (len(src), j))
    def rise(t): q = (e + ph2 + t * .11) % 1; h = .42 * q; return np.stack([src[:, :1] + R_[:, None] * .010 * np.sin(9 * q + wob), src[:, 1:2] + R_[:, None] * .010 * np.cos(8 * q + wob), zs[:, None] + R_[:, None] * (.02 + h)], -1).reshape(-1, 3)
    P = rise(15); bad = np.any([sight(W, rise(t), .004 * np.repeat(R_, j), .05) for t in (14, 16, 18, 20, 22)], 0).reshape(len(src), j).any(1); src, R_, zs, ph2, wob, size = [q[~bad] for q in (src, R_, zs, ph2, wob, size)]; o2 = inst('bubble', rise(15), (size * R_[:, None]).ravel(), np.zeros((len(src) * j, 3)), np.zeros(len(src) * j, int), rng.random(len(src) * j))
    def up(fr, u):
        q = (e + ph2 + fr['t'] * .11) % 1; g = (size * R_[:, None] * ss(0, .07, q) * (1 - ss(.86, 1.0, q))).ravel(); o2.data.vertices.foreach_set('co', rise(fr['t']).astype('f4').ravel()); o2.data.attributes['i_scale'].data.foreach_set('vector', np.repeat(g[:, None], 3, 1).astype('f4').ravel()); o2.data.update()
    W.tick.append(up)
