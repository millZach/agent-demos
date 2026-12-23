"""World 4: the Snowflake Monasteries. Seven terraces, each a Koch snowflake and each a smaller, turned copy of the one below it, climb to an iron lantern whose flame is the way into world 5.
Terrace in w4_geo, buildings in w4_build, people and things in w4_life, lantern in w4_lantern, mountains and cloud in w4_back, materials in w4_mats.
Debug: W4_SET="sun_w=9,..." overrides the look, W4_SKIP=people,flags leaves things out."""
from w4_back import *
from w4_lantern import lantern
import w4_mats, time as _time
ENV = os.environ.get; SKIP = set(ENV('W4_SKIP', '').split(',')); SD = 1        # seed of the terrace mesh: heights are read from the same function
TIERS = range(1, 8); ROT = [rot2(turn4(j)) for j in range(9)]
MON = ['potala', 'dzong', 'pagoda', 'meteora', 'taktsang', 'stupa']; MTOP = {}

class Bag:
    """Collects placements per kind, then places each kind in one go."""
    def __init__(s): s.d = {}
    def put(s, kind, pos, scale, rot, pick=0, tint=1.0):
        pos = np.atleast_2d(np.asarray(pos, float)); n = len(pos)
        if not n: return
        sc = np.asarray(scale, float); sc = sc.reshape(-1, 1) if sc.ndim < 2 else sc; ro = np.asarray(rot, float); ro = np.c_[np.zeros((len(np.atleast_1d(ro)), 2)), np.atleast_1d(ro)] if ro.ndim < 2 else ro
        s.d.setdefault(kind, []).append((pos, np.broadcast_to(sc, (n, 3)), np.broadcast_to(ro, (n, 3)), np.broadcast_to(pick, (n,)), np.broadcast_to(tint, (n,))))
    def get(s, kind): return [np.concatenate([np.asarray(q[i], float) for q in s.d[kind]]) for i in range(5)]

def spot(j, P, lift=0.0):
    """Unit terrace coordinates -> world, standing on the snow of tier j."""
    P = np.atleast_2d(np.asarray(P, float)); rn = R4[j]; return np.c_[(P @ ROT[j].T) * rn, ztip(rn) + rn * (tread_h(P, SD, fine=False) + lift)]
def arm(k, Q): return np.atleast_2d(np.asarray(Q, float)) @ ARMS[k].T
def aim(j, d): d = np.atleast_2d(d) @ ROT[j].T; return np.arctan2(d[:, 0], -d[:, 1])      # turn about z that points a local -y front along d (unit coordinates)
def rel(j, k): return (k * 60 + 30 * ((j + 1) % 2) + 180) % 360 - 180                     # direction of an arm against the camera's side, degrees; 0 = towards us

# ---------------------------------------------------------------- where things stand, per tier
DENS = [1.0, .22, .80, .12, .92, .30]      # arms take turns: a village, then open snow
def dens(j, k): return DENS[(k + 2 * j + (j + 1) // 2) % 6]
def plan(j, rng):
    """Houses, trees, posts of one tier in unit coordinates."""
    H_, T_ = [], []
    for k in range(6):
        dn = dens(j, k)
        c = [np.array([0, .775])]; rad = [.200]; got = []
        for y, l in ((.455, .20), (.585, .30)):
            for s in (-1, 1):
                d = np.array([s * math.sin(math.pi / 3), math.cos(math.pi / 3)]); n = np.array([d[1], -d[0]])
                for q in np.arange(.062, l + .03, .080):
                    for sd in (-1, 1): got.append((np.array([0, y]) + d * (q + rng.uniform(-.008, .008)) + n * sd * (.052 + rng.uniform(0, .010)), -n * sd))
        for y in (.375, .50): got += [(np.array([s * .062, y]), np.array([-s, 0.0])) for s in (-1, 1)]
        for p, f in got:
            if rng.random() > dn * .92 or any(np.hypot(*(p - a)) < r for a, r in zip(c, rad)): continue
            u = arm(k, p); bad = sdq(u)[0] < .048 or upper_sdf(u)[0] > -.048 or path_dist(u)[0] < .030
            if bad: continue
            c.append(p); rad.append(.074); H_.append((u[0], arm(k, f)[0], k))
        m = 0
        for _ in range(60):      # firs in clumps, against the cliff and along the rim
            p0 = np.array([rng.uniform(-.34, .34), rng.uniform(.34, .74)]); cl = p0 + rng.normal(0, .026, (int(rng.integers(3, 8)), 2)); u = arm(k, cl); ok = (sdq(u) > .020) & (upper_sdf(u) < -.016) & ((upper_sdf(u) > -.075) | (sdq(u) < .055)) & (path_dist(u) > .012) & (np.min([np.hypot(*(cl - a).T) - (r * .62 if i else .155) for i, (a, r) in enumerate(zip(c, rad))], 0) > 0); T_ += list(u[ok]); m += ok.sum()
            if m > 3 + 9 * dn: break
    return H_, np.array(T_)

def build():
    t0 = _time.time(); say = lambda *a: print('  w4', *a, f'{_time.time() - t0:.1f}s', flush=True)
    look = dict(horizon='a9bad0', haze_len=76, haze_max=.64, sky='sunset', sky_strength=.44, sky_tint=(.74, .92, 1.24), sun_dir=(69, -60), sun=(1, .64, .33), sun_w=13.0, aperture=.0016, exposure=-.22); look.update(eval(f"dict({ENV('W4_SET', '')})")); look['sky_rot'] = math.radians(-35.9 - (look['sun_dir'][1] - 90))
    W = World(3, 'Snowflake monasteries', **look); w4_mats.haze4(W, look['sun_dir']); M = w4_mats.make4(W); B = Bag(); rng = np.random.default_rng(44); CAMZ = math.radians(AZ0)
    # ---- library
    L = {}; P = lambda name, g, smooth=35: to_mesh(W, name, g, M, smooth=smooth)
    mons = dict(potala=potala(1), dzong=dzong(2), pagoda=pagoda(3), meteora=meteora(4), taktsang=taktsang(5), stupa=stupa4(6)); tops = {k: g.tops for k, g in mons.items()}; msmoke = {k: g.smoke for k, g in mons.items()}; L['mon'] = [P(k, mons[k]) for k in MON]
    plans = [(10, 8, 2, 'gable'), (9, 9, 3, 'flat'), (12, 8, 2, 'gable'), (8, 9, 2, 'flat'), (11, 9, 3, 'gable'), (9, 8, 2, 'gable'), (8, 8, 3, 'flat'), (13, 9, 2, 'gable'), (9, 10, 2, 'gable'), (10, 9, 2, 'flat'), (8, 8, 3, 'gable'), (11, 8, 2, 'gable')]; hs = [house4(i, *q) for i, q in enumerate(plans)]; hsm = np.array([g.smoke for g in hs]); L['house'] = [P(f'house{i}', g) for i, g in enumerate(hs)]
    L['tree'] = [P(f'fir{i}', fir4(i)) for i in range(5)]; L['icicle'] = [P(f'icicles{i}', icicles4(i)) for i in range(5)]; L['fall'] = [P(f'fall{i}', fall4(i), 60) for i in range(3)]; L['stair'] = [P(f'switch{i}', switch4(i)) for i in range(2)]; L['bridge'] = [P(f'bridge{i}', bridge4(i)) for i in range(2)]
    L['chorten'] = [P(f'chorten{i}', chorten4(i)) for i in range(4)]; L['lamp'] = [P('lamppost', lamp_post4())]; L['sang'] = [P('sang', sang4())]; L['wheels'] = [P('wheels', wheels4())]; L['tent'] = [P(f'tent{i}', tent4(i)) for i in range(3)]; L['cairn'] = [P(f'cairn{i}', cairn4(i)) for i in range(2)]; L['boulder'] = [P(f'boulder{i}', boulder4(i)) for i in range(4)]; L['frame'] = [P('bellframe', bell_frame())]; L['bell'] = [P('bell', bell4())]
    walk = [monk(i, 'walk', lantern=i % 3 == 0, staff=i % 3 == 1) for i in range(9)]; laymen = [monk(20 + i, 'walk', staff=i % 2 == 0, lay=True) for i in range(4)]; still_ = [monk(40 + i, p, lantern=i == 1) for i, p in enumerate(('stand', 'stand', 'pray', 'sit', 'sit', 'stand'))] + [monk(50 + i, 'stand', lay=True, staff=i == 1) for i in range(4)]
    L['walk'] = [P(f'walk{i}', g) for i, g in enumerate(walk + laymen)]; L['still'] = [P(f'still{i}', g) for i, g in enumerate(still_)]; L['yak'] = [P(f'yak{i}', yak(i, i != 2)) for i in range(5)]; L['flag'] = [P(f'flag{i}', flag_one(i), 0) for i in range(20)]
    for nm in ('smoke', 'drift', 'mist', 'aval'): L[nm] = [card4(W, M, nm)]
    g = Geo(3); g.add(ball(1, 6, 4), 'flake'); L['flake'] = [P('flake', g)]; say('library')
    # ---- terraces
    (V1, F1, C1), (V2, F2, C2) = tread_mesh(SD), cliff_mesh(SD); tier = [W.mesh('tread', V1, F1, mats=(M['snow'],), smooth=True, proto=True, attrs={'col': ('FLOAT_COLOR', 'POINT', C1)}), W.mesh('cliff', V2, F2, mats=(M['cliff'],), smooth=True, proto=True, attrs={'col': ('FLOAT_COLOR', 'POINT', C2)})]
    tr = [R4[j] for j in TIERS]; pos = np.array([[0, 0, ztip(r)] for r in tr]); ro = np.array([turn4(j) for j in TIERS]); sat = []
    for ph, r, rn, zt, a in ((72, 19.6, 5.2, -12.0, .3), (59, 23.4, 3.0, -12.2, .9), (132, 19.4, 5.0, -12.4, .1), (144, 23.6, 3.3, -12.6, .6), (119, 22.8, 2.5, -12.4, .4), (12, 19.4, 5.0, -12.6, .2), (23, 22.8, 2.8, -12.6, .8), (155, 25.5, 4.0, -13.0, .5), (192, 19.6, 4.8, -13.0, .1), (203, 25.0, 4.0, -13.4, .7), (-48, 19.6, 4.6, -13.2, .4), (-108, 19.6, 4.4, -13.4, .0), (-80, 27, 4.2, -13.8, .3), (-30, 27, 4.6, -13.6, .6), (-130, 27, 4.4, -13.8, .2)): c = [r * math.cos(math.radians(ph)), r * math.sin(math.radians(ph))]; sat += [(c, rn, zt, a), (c, rn * Q4, zt + (SLOPE * (1 - Q4)) * rn, a + math.pi / 6)]
    pos = np.r_[pos, [[*c, z] for c, _, z, _ in sat]]; tr = np.r_[tr, [q[1] for q in sat]]; ro = np.r_[ro, [q[3] for q in sat]]; W.instances('treads', [tier[0]], pos, tr, ro); W.instances('cliffs', [tier[1]], pos, tr, ro); say('terraces')
    for c, rn, z, a in sat[1::2]: k = int(rng.integers(0, 5)); B.put('mon', [*c, z + TILT * rn * .8 + .03 * rn], MET * rn * 1.9, a + CAMZ, k)
    for c, rn, z, a in sat[0::2]:
        for k in range(6): d = rot2(a + k * math.pi / 3) @ [0, .78]; B.put('mon', [c[0] + d[0] * rn, c[1] + d[1] * rn, z + TILT * .22 * rn], MET * rn * rng.uniform(.7, 1.0), a + k * math.pi / 3 + math.pi, int(rng.choice([0, 1, 2, 4, 5])))
    # ---- towns, tier by tier
    RP, RN = ring4(8); paths, walkers = [], []; strings = []; smoke_at = []; rim_s = np.arange(len(RP))
    def path(pts, w): paths.append(np.array(pts)); return len(paths) - 1
    for j in TIERS:
        rn = R4[j]; m = MET * rn; rj = np.random.default_rng(500 + j); HS, TR = plan(j, rj)
        # monasteries on the points
        for k in range(6):
            dl = rel(j, k); near = abs(dl) < 100
            kind = 'none' if j == 1 and dl == 0 or j == 7 and abs(dl) == 180 else 'stupa' if dl == 0 or j == 5 and abs(dl) == 180 else {(1, 60): 'pagoda', (1, -60): 'taktsang', (2, 30): 'dzong', (2, -30): 'stupa', (2, -90): 'meteora', (3, -60): 'potala', (3, 60): 'pagoda', (4, -30): 'pagoda', (4, 30): 'potala', (4, 90): 'meteora', (4, -90): 'dzong', (5, -60): 'meteora', (5, 60): 'dzong', (6, -30): 'taktsang', (6, 30): 'stupa', (6, -90): 'potala', (6, 90): 'pagoda', (7, 60): 'potala', (7, -60): 'dzong'}.get((j, dl), MON[int(rj.integers(0, 5))])
            if kind == 'none': continue
            s = m * {'stupa': .86, 'meteora': .72, 'potala': .82, 'dzong': .84, 'taktsang': .78, 'pagoda': .84}[kind]; u = arm(k, [0, .772 if kind != 'meteora' else .80]); p = spot(j, u)[0]; th = aim(j, arm(k, [0, 1.0]))[0]; i = MON.index(kind); B.put('mon', p, s, th, i); MTOP[j, k] = p + rotz(th) @ tops[kind][0] * s; MTOP[j, k, 1] = p + rotz(th) @ tops[kind][-1] * s; smoke_at.append((p + rotz(th) @ msmoke[kind] * s, s * 1.5))
        # houses
        if HS:
            u = np.array([h[0] for h in HS]); f = np.array([h[1] for h in HS]); n = len(u); s = m * rj.uniform(.92, 1.14, n); pk = rj.integers(0, len(hs), n); p = spot(j, u); th = aim(j, f) + rj.normal(0, .05, n); B.put('house', p, s, th, pk); c_, s_ = np.cos(th), np.sin(th); sm = hsm[pk]
            for i in np.nonzero(rj.random(n) < .30)[0]: smoke_at.append((p[i] + np.array([c_[i] * sm[i, 0] - s_[i] * sm[i, 1], s_[i] * sm[i, 0] + c_[i] * sm[i, 1], sm[i, 2]]) * s[i], s[i]))
        if len(TR): B.put('tree', spot(j, TR), m * rj.uniform(.7, 1.25, len(TR)), rj.uniform(0, TAU, len(TR)), rj.integers(0, 5, len(TR)))
        # the six corners between the points: frozen falls or stairs; bridges from arm to arm over the drop
        for k in range(6):
            nd = math.radians(k * 60 + 30); out = np.array([-math.sin(nd), math.cos(nd)]); dl = (rel(j, k) + 30 + 180) % 360 - 180; e = out * .577; top = spot(j, [out * .560])[0]; th = aim(j, out)[0]; d3 = np.append(ROT[j] @ out, 0)
            fall = (k + j) % 2 == 0; q = top + d3 * .010 * rn; B.put('fall' if fall else 'stair', q + [0, 0, .004 * rn], m * (1.0 if fall else 1.02), th, int(rj.integers(0, 3 if fall else 2)))
            if not fall: b0 = q + d3 * 2.4 * m; s_ = np.array([-d3[1], d3[0], 0]); pts = [b0 + np.array([0, 0, -30 * m])] + [b0 + s_ * (1 if i % 2 else -1) * 5.0 * m + np.array([0, 0, (-30 + 5 * i) * m]) for i in range(7)]; path(pts, 1); walkers.append((len(paths) - 1, 7, 'walk', m * 1.25, .5))
            if j > 1 or abs(dl) > 70:
                c = out * .866; B.put('bridge', spot(j, [out * (.866 + .0)])[0] * [1, 1, 0] + [0, 0, ztip(rn) + rn * (TILT * (1 - .905) + .012)], m, th, k % 2); s_ = np.array([-out[1], out[0]]); tt = np.linspace(-1, 1, 15); zc = ztip(rn) + rn * (TILT * (1 - .905) + .012); pts = np.array([np.append(ROT[j] @ ((c + s_ * t * .163) * rn), zc - SPAN * .095 * (1 - t * t) * m + .05 * m) for t in tt]); path(pts, 1); walkers.append((len(paths) - 1, int(rj.integers(4, 9)), 'walk', m * 1.3, .8))
        # rims: icicles where the ice is, spindrift off the windward points
        e = np.arange(0, len(RP), 3); P2, N2 = RP[e], RN[e]; keep = noise3(p3(P2[:, 0] * 6, P2[:, 1] * 6, j * 2.0), 5) > -.12; P2, N2 = P2[keep], N2[keep]; p = np.c_[(P2 @ ROT[j].T) * rn, ztip(rn) + rn * (tread_h(P2 - N2 * .004, SD, fine=False) - .010)] + np.c_[N2 @ ROT[j].T, 0 * N2[:, 0]] * rn * .009; B.put('icicle', p, np.c_[np.full(len(p), .95), np.full(len(p), 1.0), rj.uniform(.5, 1.9, len(p))] * m * 1.05, aim(j, N2), rj.integers(0, 5, len(p)))
        wind = np.array([1.0, -.18]); Nw = N2 @ ROT[j].T; wc = np.nonzero(Nw @ wind > .55)[0]; wc = rj.permutation(wc)[:15]; B.put('drift', p[wc] + [0, 0, .004 * rn], np.c_[rj.uniform(.16, .40, len(wc)), np.ones(len(wc)), rj.uniform(.05, .11, len(wc))] * rn, rj.normal(-.12, .1, len(wc)))
        # things along the streets
        for k in range(6):
            ys = np.arange(.34, .60, .045); q = np.concatenate([np.c_[np.full(len(ys), s * .022), ys] for s in (-1, 1)]); q = q[rj.random(len(q)) < .30]; B.put('lamp', spot(j, arm(k, q)), m * 1.2, 0)
            for s in (-1, 1): q = np.array([s * .293, .742]); B.put('chorten', spot(j, arm(k, q)), m * rj.uniform(1.2, 1.7), aim(j, arm(k, [s * 1.0, 0])), int(rj.integers(0, 4)))
            B.put('cairn', spot(j, arm(k, [0, .945])), m * 1.3, rj.uniform(0, 6), k % 2); x = rj.choice([-1, 1]); q = [x * .085, .615]; B.put('sang', spot(j, arm(k, q)), m * 1.2, 0); smoke_at.append((spot(j, arm(k, q))[0] + [0, 0, 4.4 * m], m * 1.8))
            q = [-x * .105, .605]; B.put('wheels', spot(j, arm(k, q)), m, aim(j, arm(k, [x, -.3])))
            if (k + j) % 3 == 0: q = arm(k, [x * .20, .62]); B.put('frame', spot(j, q), m * 1.15, aim(j, arm(k, [0, 1.0]))); B.put('bell', spot(j, q) + [0, 0, 6.95 * m * 1.15], m * 1.15, aim(j, arm(k, [0, 1.0])))
            if (k + j) % 3 == 1: q = arm(k, np.array([x * .215, .52]) + rj.normal(0, .020, (4, 2))); q = q[(path_dist(q) > .02) & (upper_sdf(q) < -.03) & (sdq(q) > .03)]; B.put('tent', spot(j, q), m * 1.1, rj.uniform(0, 6, len(q)), rj.integers(0, 3, len(q)))
            q = arm(k, np.c_[rj.uniform(-.3, .3, 40), rj.uniform(.33, .97, 40)]); q = q[(sdq(q) > .006) & ((sdq(q) < .03) | (upper_sdf(q) > -.035)) & (upper_sdf(q) < -.008) & (path_dist(q) > .015)]; B.put('boulder', spot(j, q), m * rj.uniform(.4, 1.5, len(q)), rj.uniform(0, 6, len(q)), rj.integers(0, 4, len(q)))
            # people: processions up the street, caravans on the ring, knots of people standing about
            ax = np.array([[.004 * math.sin(q * 30), q] for q in np.linspace(.655, .335, 26)]); path(spot(j, arm(k, ax)), 1); walkers.append((len(paths) - 1, int(rj.integers(9, 17)), 'walk', m * 1.45, .9))
            br = np.array([[x * .866 * q, .585 + .5 * q] for q in np.linspace(.01, .285, 16)]); path(spot(j, arm(k, br)), 1); walkers.append((len(paths) - 1, int(rj.integers(3, 8)), 'walk', m * 1.4, .7))
            if (k + j) % 2 == 0: br = np.array([[-x * (.30 - .866 * .30 * q), .735 - .15 * q] for q in np.linspace(0, .97, 22)]); path(spot(j, arm(k, br)), 1); walkers.append((len(paths) - 1, 6, 'yak', m * 1.35, .6)); walkers.append((len(paths) - 1, 3, 'lay', m * 1.4, .6))
            q = arm(k, np.concatenate([np.array(c) + rj.normal(0, .016, (n, 2)) for c, n in (((x * .03, .60), 6), ((x * .10, .66), 3 + int(4 * dens(j, k))), ((-x * .25, .72), 3))])); q = q[(upper_sdf(q) < -.02) & (sdq(q) > .015)]; B.put('still', spot(j, q), m * 1.45, rj.uniform(0, TAU, len(q)), rj.integers(0, len(still_), len(q)))
    say('towns')
    # ---- prayer flags: roof to roof, roof to the lower ground, and from the lantern's finial out to the first points
    for j in TIERS:
        for k in range(6):
            if (j, k) not in MTOP: continue
            a = MTOP[j, k]; rn = R4[j]; b = MTOP.get((j, (k + 1) % 6)); s = 1 if k % 2 else -1; b is not None and (j % 2 or (k + j // 2) % 3 == 0) and strings.append((a, b, .10, rn * MET * 2.0)); dens(j, k) > .5 and strings.append((a, spot(j, arm(k, [s * .293, .742]))[0] + [0, 0, 6 * rn * MET], .06, rn * MET * 1.9))
    top = np.array([0, 0, .950]); [strings.append((top, MTOP[j, k], .07, .0105 * (1 + .5 * (j > 1)))) for j in (1, 2) for k in range(6) if (j, k) in MTOP and abs(rel(j, k)) > 75]; FL = []; rope = Geo(9); nd = 0
    for a, b, sag, s in strings:
        ln = np.linalg.norm(b - a); n = int(ln / (.80 * s)); t = (np.arange(n) + .5) / n; p = a + (b - a) * t[:, None] - np.array([0, 0, 1.0]) * (4 * sag * ln * t * (1 - t))[:, None]; far = np.linalg.norm(p, axis=1) < 1.2 * np.hypot(*a[:2]) + 9
        if W.clear(p[::3], s * .7, cone=.050).any(): nd += 1; continue
        d = np.gradient(p, axis=0); FL.append(np.c_[p, np.arctan2(d[:, 1], d[:, 0]), -np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])), np.full(n, s), np.arange(n)]); q = np.linspace(0, 1, 25); rope.add(tube(a + (b - a) * q[:, None] - np.array([0, 0, 1.0]) * (4 * sag * ln * q * (1 - q))[:, None], s * .035, 4), 'rope')
    FL = np.concatenate(FL); P(f'ropes', rope) if 0 else to_mesh(W, 'ropes', rope, M, smooth=0, proto=False); rf = np.random.default_rng(8); flp = rf.uniform(0, TAU, len(FL)); flo = W.instances('flags', L['flag'], FL[:, :3], FL[:, 5], np.c_[0 * flp, FL[:, 4], FL[:, 3]], (FL[:, 6].astype(int) % 5) + 5 * rf.integers(0, 4, len(FL))); say(f'flags {len(FL)} on {len(strings) - nd} of {len(strings)} strings')
    # ---- smoke
    sp = np.array([q[0] for q in smoke_at]); ss_ = np.array([q[1] for q in smoke_at]); B.put('smoke', sp, np.c_[ss_ * 6.5, ss_, ss_ * rng.uniform(11, 19, len(ss_))], CAMZ)
    # ---- put it all down, dropping only what would stand in the camera's way
    R_ = dict(mon=26, house=7, tree=5, bridge=5, fall=6, stair=6, frame=6, bell=2, tent=4, chorten=3, wheels=5, sang=2)
    for kind in B.d:
        if kind in SKIP: continue
        p, s, r, k, t = B.get(kind)
        if kind in R_: bad = W.clear(p + np.c_[0 * s[:, :2], s[:, 2] * R_[kind] * .9], s[:, 0] * R_[kind] * .7, cone=.06); p, s, r, k, t = (q[~bad] for q in (p, s, r, k, t)); bad.any() and print('  w4 dropped', kind, bad.sum())
        o = W.instances(kind, L[kind], p, s, r, k, t)
        if kind == 'bell': bells = (o, r.astype('f4'))
        if kind in ('smoke', 'drift'): o.visible_shadow = False
    say('placed ' + ' '.join(f'{k}:{sum(len(q[0]) for q in v)}' for k, v in B.d.items()))
    # ---- people on the move
    PT = np.zeros((len(paths), 64, 3), 'f4')
    for i, q in enumerate(paths): l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; PT[i] = np.stack([np.interp(np.linspace(0, l[-1], 64), l, q[:, c]) for c in range(3)], -1)
    dP = np.diff(PT, axis=1); HD = np.unwrap(np.arctan2(dP[:, :, 0], -dP[:, :, 1]), axis=1); HD = np.concatenate([HD[:, :1], HD, HD[:, -1:]], 1)      # heading of each leg, turned continuously round corners and landings
    plen = np.linalg.norm(np.diff(PT, axis=1), axis=2).sum(1); WK = {'walk': [], 'yak': []}; rw = np.random.default_rng(77)
    for i, n, kind, s, v in walkers:
        gap = {'walk': 2.3, 'yak': 5.0, 'lay': 4.6}[kind] * s; n = min(n, int(plen[i] / gap * .92)); f = rw.uniform(0, 1) + (np.arange(n) + rw.normal(0, .10, n)) * gap / plen[i]; WK['yak' if kind == 'yak' else 'walk'].append(np.c_[np.full(n, i), f, np.full(n, v * s / plen[i]), np.full(n, s) * rw.uniform(.93, 1.07, n), rw.integers(0, len(walk), n) if kind == 'walk' else rw.integers(0, 5, n) if kind == 'yak' else len(walk) + rw.integers(0, 4, n), rw.uniform(0, TAU, n)])
    mov = []
    for kind, q in WK.items():
        q = np.concatenate(q); ob = W.instances('movers_' + kind, L[kind], np.zeros((len(q), 3)), q[:, 3], np.zeros(len(q)), q[:, 4]); mov.append((ob, q))
    def put_people(t):
        for ob, q in mov:
            f = (q[:, 1] + q[:, 2] * t) % 1.0 * 62.999; i = f.astype(int); u = (f - i)[:, None]; k = q[:, 0].astype(int); a, b = PT[k, i], PT[k, i + 1]; p = a + (b - a) * u; x = f + .5; j = x.astype(int); hd = HD[k, j] + (HD[k, j + 1] - HD[k, j]) * ss(.08, .92, x - j); st = (t * 1.6 + q[:, 5] / TAU) * TAU; p[:, 2] += q[:, 3] * .035 * np.abs(np.sin(st)); ro = np.c_[0 * u[:, 0], .035 * np.sin(st), hd]; me = ob.data; me.vertices.foreach_set('co', p.astype('f4').ravel()); me.attributes['i_rot'].data.foreach_set('vector', ro.astype('f4').ravel()); edge = np.clip(np.minimum(f, 63 - f) / 1.2, .02, 1)[:, None]; me.attributes['i_scale'].data.foreach_set('vector', (q[:, 3:4] * edge * [1, 1, 1]).astype('f4').ravel()); me.update()
    # ---- mountains, cloud, mist, an avalanche on the great peak
    pk, (gx, gz) = peaks(W, M); cloud_sea(W, M); say('mountains')
    mi = []
    for ph, r, z, w, h in ((70, 24, -15.5, 9, 4.5), (95, 23, -15.6, 11, 4.2), (118, 23.5, -15.4, 10, 4.6), (140, 22.5, -15.4, 9, 4.2), (82, 29, -14.5, 10, 4.5), (106, 29.5, -14.2, 11, 5.0), (130, 29.5, -14.2, 10, 4.6), (50, 26, -15, 9, 4.2), (158, 25, -15, 9, 4.2), (30, 27, -15, 9, 4), (176, 26, -15, 8, 4)): mi.append((r * math.cos(math.radians(ph)), r * math.sin(math.radians(ph)), z, w, h))
    mi = np.array(mi); o = W.instances('mist', L['mist'], mi[:, :3], np.c_[mi[:, 3], np.ones(len(mi)), mi[:, 4]], CAMZ * np.ones(len(mi))); o.visible_shadow = False
    ra = np.random.default_rng(3); n = 70; t = np.sort(np.r_[ra.uniform(0, 1, 46) ** .85, ra.uniform(.86, 1.04, 24)]); w = .25 + 1.5 * t ** 1.5 + 1.6 * (np.arange(n) % 3 == 0) * (t > .86); az_ = np.radians(120.5 - 7.5 * t + ra.normal(0, .9, n) * w); zz = -2.2 - 8.2 * t + ra.normal(0, .22, n) * w; rr = np.linspace(20, 36, 320); ix = lambda q: np.clip(((q + 40) / 80 * 999).astype(int), 0, 999)
    zc = gz[ix(rr[None] * np.cos(az_)[:, None]), ix(rr[None] * np.sin(az_)[:, None])]; r = rr[np.argmax(zc > zz[:, None], axis=1)] - .30 - .35 * w + ra.uniform(-.4, .4, n); s = (.60 + 1.35 * t ** 1.3) * ra.uniform(.75, 1.2, n); o = W.instances('avalanche', L['aval'], np.c_[r * np.cos(az_), r * np.sin(az_), zz - .75 * s], np.c_[s * 1.5, s, s * 1.6], CAMZ * np.ones(n)); o.visible_shadow = False
    # ---- snowfall: the same number of flakes at every distance
    rs = np.random.default_rng(12); n = 2600; rr = .34 * (30 / .34) ** rs.uniform(0, 1, n); aa = rs.uniform(0, TAU, n); h0 = rs.uniform(0, 1, n); sw = rs.uniform(0, TAU, n); fs = rr * rs.uniform(.0006, .0013, n); snow = W.instances('snowfall', L['flake'], np.zeros((n, 3)), fs, None)
    def fall_snow(t, C): h = (h0 - .020 * t) % 1.0; p = np.c_[rr * np.cos(aa + .02 * t) + .03 * rr * np.sin(t * .9 + sw), rr * np.sin(aa + .02 * t) + .03 * rr * np.cos(t * .7 + sw), rr * (-.55 + 1.15 * h)]; p[(np.linalg.norm(p, axis=1) < .36) | (np.linalg.norm(p - C, axis=1) < .22 * np.linalg.norm(C))] = (0, 0, -30); snow.data.vertices.foreach_set('co', p.astype('f4').ravel()); snow.data.attributes['i_scale'].data.foreach_set('vector', np.repeat(fs * np.clip((rr / np.linalg.norm(C) - .15) / .35, 0, 1) * np.clip(np.minimum(h, 1 - h) * 14, 0, 1), 3).astype('f4')); snow.data.update()
    # ---- the lantern, its keepers, its light
    root = W.empty('lantern_root'); root.scale = (.01,) * 3; root.rotation_euler = (0, 0, CAMZ); keep_ = []; GK = [keeper(i, p) for i, p in enumerate(('reach', 'reach', 'stand', 'pray', 'sit', 'stand', 'reach'))]
    for i in (0, 1, 6): g = GK[i]; g.add(rod([.05, -.50, 1.70], [.02, -1.75, 3.05], .030, 6), 'timber'); g.add(lathe([(.02, 0), (.16, -.04), (.11, .16), (.02, .26)], 10), 'bronze', t=[.02, -1.75, 3.0])
    g = GK[2]; g.add(rod([.12, -.42, 1.1], [.02, -.95, 0.1], .03, 5), 'timber'); g.add(ball(.2, 8, 4, (1.3, .5, .8)), 'rope', t=[.02, -.98, .12]); g = GK[5]; g.add(lathe([(.02, 1.02), (.20, 1.05), (.24, 1.36), (.20, 1.37), (.02, 1.30)], 12), 'bronze', t=[0, -.42, 0]); g.add(ball(.07, 6, 4, (1, 1, 1.7)), 'lamp', t=[0, -.42, 1.46])
    KP = [to_mesh(W, f'keeper{i}', g, M, smooth=62) for i, g in enumerate(GK)]; ob, gl, (zr, rim, th, l0, l1) = lantern(W, M, KP, root); say('lantern')
    inw = lambda p: math.atan2(-p[0], p[1]); K = []
    for d, pick, dr in ((-101, 0, .15), (-90, 2, .05), (-79.5, 1, .2), (-68, 3, .1), (-113, 5, .1), (-56, 6, .2), (-126, 4, 0.0), (60, 0, .1), (128, 6, .1), (200, 1, .1), (12, 2, .1)): i = int((d % 360) / 360 * 240); r = rim[i] - .55 - dr; a = math.radians(d); p = np.array([r * math.cos(a), r * math.sin(a), zr[i] - .02]); K.append((*p, .74, inw(p), pick))
    q = l0 + (l1 - l0) * .45 + [0, -.28, 0]; K.append((*(q - [0, 0, .3]), .70, math.pi, 6))
    for d, r, pick, face in ((-94, 22.5, 5, 0), (-84, 23.4, 2, 2.6), (-99, 25.6, 3, 3.1), (-30, 19.6, 4, None), (-42, 23.2, 5, 1.8), (214, 19.8, 3, None), (222, 22.6, 2, -1.5), (4, 18.9, 0, None), (176, 18.9, 4, None), (30, 19.5, 3, None), (150, 19.5, 5, None), (66, 18.9, 3, None), (110, 18.9, 2, None)): a = math.radians(d); p = np.array([r * math.cos(a), r * math.sin(a), -28.46]); K.append((*p, .72, inw(p) if face is None else face, pick))
    for i, (x, pick) in enumerate(((-1.2, 3), (1.3, 5), (-.2, 3), (1.0, 2), (-1.5, 5), (.6, 3))): st = 2 + i * 4; K.append((x, -(30.4 + (st + .55) * .86), -28.6 - (st + 1) * .80 + .03, .72, math.pi, pick))
    K = np.array(K); kp = W.instances('keepers', KP, K[:, :3], K[:, 3], K[:, 4], K[:, 5]); kp.parent = root
    flame = lamp(W, .1592, (1, .60, .30)); halo = glow(W)
    gob = W.mesh('cloudshadow', *disc(), mats=(M['black'],)); [setattr(gob, f'visible_{q}', False) for q in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter')]; a, b = map(math.radians, look['sun_dir']); sd = np.array([math.sin(b) * math.sin(a), -math.cos(b) * math.sin(a), math.cos(a)]); gob.location = sd * 60; gob.rotation_euler = (a, 0, b)
    dome = filter_dome(W); fr0 = flp; bo, br = bells
    def tick(fr, u):
        t = fr['t']; [setattr(v.outputs[0], 'default_value', t) for v in W.times]; v = cam_dir(fr['az'], fr['el']); put_people(t); fall_snow(t, np.asarray(v) * 40 * math.exp(-u * LN))
        sw_ = .26 * np.sin(t * 2.1 + fr0) + .16 * np.sin(t * 5.3 + fr0 * 3) + .35 * math.sin(t * .8) + .45; flo.data.attributes['i_rot'].data.foreach_set('vector', np.c_[sw_, FL[:, 4], FL[:, 3] + .10 * np.sin(t * 3.1 + fr0 * 2)].astype('f4').ravel()); flo.data.update()
        sg = .34 * math.sin(math.pi * fr['beats'] / 2); rr_ = br.copy(); rr_[:, 0] = sg * np.where(np.arange(len(br)) % 2, 1, -1); bo.data.attributes['i_rot'].data.foreach_set('vector', rr_.ravel()); bo.data.update()      # great bells swing once every four beats
        near = float(ss(.40, .62, u)); fl = 1 + .05 * math.sin(t * 11.3) + .04 * math.sin(t * 17.9 + 1) + .07 * fr['beat']; flame.outputs[0].default_value = (1.9 + .5 * near) * fl
        dusk = float(ss(.44, .70, u) * (1 - ss(.838, .925, u))); dome[0].hide_render = dusk < .002; dome[1].inputs[0].default_value = (*(1 + dusk * (np.array([.26, .34, .54]) - 1)), 1)
        if hasattr(W, 'sun_ob'): W.sun_ob.data.color = tuple(np.array(look['sun']) * (1 - dusk) + np.array([1, .47, .27]) * dusk); W.sun_ob.data.energy = look['sun_w'] * (1 + .9 * dusk)      # the light goes as the music does: dusk outside, last sun on the peaks
        gob.scale = (max(.001, 1.9 * near),) * 3; gob.hide_render = near < .002      # a cloud takes the sun off the summit as we come close, and the flame takes over
        halo[0].rotation_euler = mathutils.Vector(v).to_track_quat('Z', 'Y').to_euler(); halo[1].outputs[0].default_value = .42 * (1 - float(ss(.42, .72, u))) * fl
    W.tick.append(tick); say('done'); return W

def disc(n=64):
    a = np.arange(n) * TAU / n; r = 1 + .10 * np.sin(3 * a) + .07 * np.sin(5 * a + 1); return np.r_[[[0, 0, 0]], np.c_[r * np.cos(a), r * np.sin(a), 0 * a]], np.array([[0, 1 + i, 1 + (i + 1) % n] for i in range(n)])
def filter_dome(W):
    """A clear sphere just inside the globe that all sky and sun must pass: tinting it turns day into dusk for this world alone."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=39.75); me = bpy.data.meshes.new('W4_dusk'); bm.to_mesh(me); bm.free(); m = bpy.data.materials.new('W4_dusk')
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); n = NT(m.node_tree); t = n('ShaderNodeBsdfTransparent'); n('ShaderNodeOutputMaterial', {0: t}); me.materials.append(m); return W.link(bpy.data.objects.new('W4_dusk', me)), t
def lamp(W, r, col):
    """The flame's light: a sphere just outside the flame that only lights, never shows. It lights this world alone."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r); me = bpy.data.meshes.new('W4_flamelight'); bm.to_mesh(me); bm.free(); me.shade_smooth(); m = bpy.data.materials.new('W4_flamelight')
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); n = NT(m.node_tree); v = n('ShaderNodeValue'); v.outputs[0].default_value = 8.0; e = n('ShaderNodeEmission', {0: (*col, 1), 1: v}); n('ShaderNodeOutputMaterial', {0: n('ShaderNodeMixShader', {0: n('ShaderNodeNewGeometry').outputs['Backfacing'], 1: e, 2: n('ShaderNodeBsdfTransparent')})}); m.cycles.emission_sampling = 'FRONT'; me.materials.append(m); ob = W.link(bpy.data.objects.new('W4_flamelight', me))
    ob.visible_camera = ob.visible_shadow = ob.visible_transmission = False; ob.light_linking.receiver_collection = W.col; ob.light_linking.blocker_collection = W.col; return v
def glow(W):
    """Soft light in the frosty air round the flame; clear over the flame itself."""
    n_ = 48; a = np.arange(n_) * TAU / n_; V = np.r_[np.c_[.16 * np.cos(a), .16 * np.sin(a), 0 * a], np.c_[.95 * np.cos(a), .95 * np.sin(a), 0 * a]]; i = np.arange(n_); ob = W.mesh('halo', V, np.c_[i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i]); m = bpy.data.materials.new('W4_halo')
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); m.cycles.emission_sampling = 'NONE'; n = NT(m.node_tree); h = w4_mats.H(n); v = n('ShaderNodeValue'); r = n('ShaderNodeVectorMath', {0: h.obj()}, operation='LENGTH').outputs['Value']; f = h.mr(r, .15, .95, 1, 0, False); f = h.m('MULTIPLY', h.m('POWER', f, 4.0), v.outputs[0]); n('ShaderNodeOutputMaterial', {0: n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfTransparent'), 1: n('ShaderNodeEmission', {0: srgb('ff9c4a'), 1: f})})}); ob.data.materials.append(m)
    for q in ('shadow', 'diffuse', 'glossy', 'transmission'): setattr(ob, f'visible_{q}', False)
    return ob, v
