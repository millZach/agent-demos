"""World 8: the Galaxy. Pictures are baked by w8_maps*.py into assets/w8, parts come from w8_kit / w8_ships, materials from w8_mats.
Big things ('heroes') are placed by where they should stand in a given film frame: at(frame, x, y, depth, size), x and y from -1 to 1 across the picture,
depth as a multiple of the camera's distance to the center, size as a share of half the picture's height.
W8_SKIP=a,b leaves heroes or fields out by name; W8_SET="sun_w=5,..." overrides the look."""
from w8_mats import *
import w8_ships as SH, w8_kit as K, time as _time
from w8_kit import unit, frame, euler, rz, rx, ry, octo
ENV = os.environ.get; SKIP = set(ENV('W8_SKIP', '').split(',')); VT = math.tan(math.radians(28)); HT = VT * .8; PX = 1 / 1270
# the planet's rings: plane, reach and the moons that keep the gaps open
RN = unit([-.15, -.31, .94]); RB = frame(RN, (0, 1, 0)); RI, RO = .204, .436; RT = lambda t: RI + (RO - RI) * t
W_ = K.TAU

def cam_at(f):
    fr = FR[int(f) % len(FR)]
    if f % 1: b = FR[(int(f) + 1) % len(FR)]; fr = {k: fr[k] + (f % 1) * ((b[k] - fr[k] + m / 2) % m - m / 2) for k, m in (('tau', 8), ('az', 360), ('el', 360), ('roll', 360))}      # between two frames, for 60 fps
    u = (fr['tau'] - 7 + 4) % 8 - 4; d = R * math.exp(-u * LN); v = cam_dir(fr['az'], fr['el']); fwd = -v; rt = unit(np.cross(fwd, [0, 0, 1])); up = np.cross(rt, fwd); a = math.radians(fr['roll']); return d, d * v, fwd, rt * math.cos(a) + up * math.sin(a), up * math.cos(a) - rt * math.sin(a)
def at(f, x, y, k, size, lift=1.08):
    d, c, fwd, rt, up = cam_at(f); q = fwd + x * HT * rt + y * VT * up; D = min(k * d, c[2] / max(lift * size * VT - q[2], 1e-3)) if lift else k * d; return c + D * (fwd + x * HT * rt + y * VT * up), size * VT * D
def arm(r, side, off=0.0): return WIND * np.log(r) + side * math.pi + off
WIND = MP.WIND
def spiral(r, side, off=0.0, z=0.0): th = arm(r, side, off); return np.c_[r * np.cos(th), r * np.sin(th), np.broadcast_to(z, r.shape)]
def heading(p, inward=True, roll=None):
    """Rotations for ships that follow the spiral, nose along the lane, keel down."""
    r = np.hypot(p[:, 0], p[:, 1]); t = np.c_[p[:, 0] / WIND - p[:, 1], p[:, 1] / WIND + p[:, 0], p[:, 2] / WIND]; t = unit(t) * (-1 if inward else 1); z = np.tile([0, 0, 1.0], (len(p), 1)); y = unit(np.cross(z, t)); z = np.cross(t, y)
    if roll is not None: c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]; y, z = y * c + z * s, z * c - y * s
    return np.stack([t, y, z], -1)

def build():
    t0 = _time.time(); look = dict(horizon='000000', haze_len=1e6, haze_max=0.0, sky='clear', sky_rot=0.0, sky_strength=.011, sky_tint=(.8, .9, 1.2), sun_dir=SUN_DIR, sun=(1, .95, .87), sun_w=6.2, aperture=.0012, exposure=0.0); look.update(eval(f"dict({ENV('W8_SET', '')})")); W = World(7, 'Galaxy', **look)
    W.shep = [(RT(.5275), 2.2, .0016), (RT(.8425), -1.15, .0010)]; M = make(W); rng = np.random.default_rng(808); heroes, shows, swell, drift = [], [], [], {}; say = lambda s: print(f'  w8 {s} {_time.time() - t0:.1f}s, {getattr(W, "polys", 0)} faces', flush=True)
    def quiet(ob, shadow=False):
        for a in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_volume_scatter'): setattr(ob, a, False)
        return ob
    def show(ob, lo, hi): shows.append((ob, lo, hi)); return ob
    def grow(ob, hi, full=.62):      # many small things: nothing at distance hi, whole size at hi * full
        v = np.zeros(3 * len(ob.data.vertices), 'f4'); ob.data.attributes['i_scale'].data.foreach_get('vector', v); show(ob, 0, hi); swell.append((ob, v, hi, hi * full)); return ob
    def copy(proto, name): ob = bpy.data.objects.new(f'W8_{name}', proto.data); return W.link(ob)
    ROUND = {'giant_rust', 'giant_gold', 'giant_slate', 'ringA', 'ringB', 'ringC', 'earth', 'air_blue', 'air_tan', 'moon0', 'moon1', 'corona'}      # planets and their rings shade each other inside their materials; they never eclipse what stands behind them
    def hero(name, obs, pos, size, rot=None, spin=0.0, grow=(1e9, 1e9), lo=0.0, go=None):
        """obs: objects of radius 1 (or pairs object, scale). spin: turns a second about its own z. It swells from a point while the camera comes from grow[0] to grow[1]; below distance lo it is gone. go: (frame, velocity a second): under way, and at pos on that frame."""
        if name in SKIP: return
        rot = np.eye(3) if rot is None else np.asarray(rot)
        for q in obs: o, k, sp = (q, 1.0, spin) if not isinstance(q, tuple) else q if len(q) == 3 else (*q, spin); ob = copy(o, name); ob.visible_shadow = o.name[3:] not in ROUND; drift.update({ob.name: go} if go else {}); heroes.append((ob, np.asarray(pos, float), size * k, rot, sp, grow, lo))
    part = {}; lib = lambda n, p, **k: part.setdefault(n, emit(W, n, p, **k))

    # ================================================================ sky, galaxy disc, dust
    ball = lambda mat, nu=96, nv=48: K.P(0).ball((0, 0, 0), 1.0, mat, nu, nv); quiet(emit(W, 'back', K.P(0).ball((0, 0, 0), 39.55, 'back', 128, 64), proto=False))
    rr = np.exp(np.linspace(math.log(.165), math.log(37.4), 70)); disc = quiet(emit(W, 'stars', K.P(0).lathe(np.c_[rr, 0 * rr], 128, 'stars'), proto=False)); dust = quiet(emit(W, 'dust', K.P(0).lathe(np.c_[rr[8:], .012 * rr[8:]], 128, 'dust'), proto=False))
    core = show(quiet(emit(W, 'core', K.P(0).ball((0, 0, 0), 3.4, 'core', 64, 32), proto=False)), 4.0, 1e9); core.scale = (1, 1, .62)
    card = K.P(0); card.add([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], [[0, 1, 2, 3]], 'cloud0', uv=np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float))
    cards = [emit(W, f'cloudcard{k}', card, remap={'cloud0': f'cloud{k}'}) for k in range(4)]; tiles = []
    for k in range(16): q = K.P(0); u, v = (k % 4) / 4, (k // 4) / 4; q.add([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], [[0, 1, 2, 3]], 'far', uv=np.array([[u, v, 0], [u + .25, v, 0], [u + .25, v + .25, 0], [u, v + .25, 0]])); tiles.append(emit(W, f'far{k}', q))
    n = 230; v = unit(rng.normal(size=(n, 3))); v = v[(v[:, 1] > -.45)]; n = len(v); s = .10 * (rng.pareto(1.9, n) + 1).clip(1, 9); quiet(W.instances('far', tiles, v * 38.6, s * 1.9, euler(np.array([frame(-q) @ rz(a) for q, a in zip(v, rng.uniform(0, W_, n))])), rng.integers(0, 16, n), rng.uniform(.25, 1.0, n) * np.where(s > .3, 1.1, .8)))
    # dust clouds along the arms: turned to the camera on every frame, faded when it comes near
    n = 30; r = np.exp(rng.uniform(math.log(2.4), math.log(30), n)); p = spiral(r, rng.integers(0, 2, n), rng.normal(.18, .20, n), 0) + np.c_[0 * r, 0 * r, r * rng.normal(.02, .022, n)]; sz = r * rng.uniform(.16, .34, n); keep = ~W.clear(p, sz * .25, .03); p, sz = p[keep], sz[keep]; nc = len(p); clouds = quiet(W.instances('clouds', cards, p, sz, None, rng.integers(0, 4, nc), np.ones(nc))); cloud_roll = rng.uniform(0, W_, nc); cloud_p, cloud_s = p, sz
    # single stars: always the same size in the picture, as in a photograph
    n = 6500; r = np.exp(rng.uniform(math.log(1.1), math.log(37.5), n)); a = rng.random(n) < .62; th = np.where(a, arm(r, rng.integers(0, 2, n), rng.normal(-.06, .26, n)), rng.uniform(0, W_, n)); p = np.c_[r * np.cos(th), r * np.sin(th), r * rng.normal(0, .06, n) * np.where(a, 1, 2.6)]; p = p[np.linalg.norm(p, axis=1) < 38.5]; n = len(p); mag = rng.pareto(2.2, n).clip(0, 8); col = np.where(rng.random(n) < .6, rng.uniform(.55, .97, n), rng.uniform(.02, .5, n)); sp_p = p; sp_s = (.46 + .20 * mag).clip(.46, 1.35) * PX; sp_q = np.random.default_rng(77).random(n)      # sp_q: which ones go first as we come in
    spark = emit(W, 'spark', K.P(0).ball((0, 0, 0), 1.0, 'spark', 8, 4)); sparks = quiet(W.instances('sparks', [spark], p, 1e-4, None, None, np.floor((1.2 + 2.6 * mag).clip(1, 26)) + col)); say('galaxy')

    # ================================================================ worlds
    for m in ('giant_rust', 'giant_gold', 'giant_slate', 'earth', 'moon0', 'moon1', 'star', 'corona', 'air_blue', 'air_tan', 'sand'): lib(m, ball(m, 128, 64))
    def rings(name, row, ri, ro):
        W.ringmat(name, row, ri, ro); t = np.linspace(ri, ro, 3); ob = lib(name, K.P(0).lathe(np.c_[t, 0 * t], 180, name)); return ob
    tilt = lambda a, b: frame(unit([a, b, 1.0]), (0, 1, 0))
    G = lambda n, air='air_tan': [part[n], (part[air], 1.016)]
    p, s = at(1625, -.62, .60, 3.5, .27); hero('rust', G('giant_rust') + [(rings('ringA', 1, 1.32, 2.15), 1.0, 0.0)], p, s, tilt(-.42, -.30), .004, (25, 12))
    p, s = at(1595, .70, -.60, .50, .185); hero('gold', G('giant_gold') + [(rings('ringB', 2, 1.25, 1.85), 1.0, 0.0)], p, s, tilt(-.36, -.26), .004, (21, 15), 7.4)
    p, s = at(1740, .64, .72, 2.6, .24); hero('slate', G('giant_slate') + [(rings('ringC', 3, 1.5, 1.95), 1.0, 0.0)], p, s, tilt(-.50, .06), .003, (9, 5))
    p, s = at(1665, -.02, .60, 2.3, .115); hero('earth', G('earth', 'air_blue'), p, s, tilt(.3, -.2), .003, (14, 8)); earth_p, earth_s = p, s
    p, s = at(1665, -.66, -.06, 1.0, .155); hero('moonD', [part['moon0']], p, s, tilt(.2, .1) @ rz(2.0), .002, (9, 6)); moon_p, moon_s = p, s
    p, s = at(1705, -.60, .30, 1.7, .085); hero('moonR', [part['moon1']], p, s, tilt(.1, .3) @ rz(.6), .002, (6, 4))
    p, s = at(1740, -.16, .42, 1.9, .05); hero('moonS', [part['moon0']], p, s, tilt(-.3, .2) @ rz(4.0), .002, (4, 2.6)); say('worlds')

    # ================================================================ built things
    lib('shell', SH.shell(), remap=dict(hull='hull1', accent='accent1')); p, s = at(1625, .60, .08, 1.12, .24); hero('shell', [part['shell'], (part['star'], .33, .01), (part['corona'], .80)], p, s, np.eye(3), .0, (27, 15))
    lib('hoop', SH.hoop(), remap=dict(hull='hull1', accent='accent1')); p, s = at(1665, -.30, .62, 1.9, .36, 1.0); hero('hoop', [part['hoop']], p, s, frame(unit([-.45, .78, .44]), (0, 1, 0)), .006, (15, 9))
    lib('rockbase', SH.rockbase(), remap=dict(rock='rockbig')); p, s = at(1625, -.50, -.46, .62, .25); hero('rockbase', [part['rockbase']], p, s, rz(-.35), .0, (16, 10), 2.4)
    lib('yard', SH.yard()); p, s = at(1665, .50, -.40, .64, .30); hero('yard', [(part['yard'], 1 / 55)], p, s, heading(p[None])[0] @ rx(-.25) @ rz(.35), .0, (11, 7), 1.2)
    lib('wheel', SH.wheel()); p, s = at(1705, .70, -.20, .82, .22); hero('wheel', [(part['wheel'], 1 / 54)], p, s, frame(unit([.30, -.62, .62]), (0, 0, 1)), .02, (7, 4.5)); p2, s2 = at(1665, .30, .45, 1.25, .075); hero('wheel2', [(part['wheel'], 1 / 54)], p2, s2, frame(unit([-.55, -.45, .70]), (0, 0, 1)), -.02, (8, 5)); p3, s3 = at(1625, -.21, -.17, .80, .07); hero('wheel3', [(part['wheel'], 1 / 54)], p3, s3, frame(unit([.60, -.50, .55]), (0, 0, 1)), .02, (14, 9))
    ships = dict(cruiser=SH.cruiser(), lancer=SH.lancer(), freighter=SH.freighter(), freighter2=SH.freighter(23), hauler=SH.hauler(), liner=SH.liner(), shuttle0=SH.shuttle(6), shuttle1=SH.shuttle(7), shuttle2=SH.shuttle(10)); [lib(k, q) for k, q in ships.items()]
    cold = lambda q: q.without('plume', 'halo', remap={'throat': 'dark'}); [lib(k + '_cold', cold(ships[k])) for k in ('lancer', 'freighter', 'hauler', 'liner', 'shuttle0', 'shuttle1')]; lib('outpost', SH.outpost()); lib('station', SH.station()); lib('pier', SH.pier())
    def flag(name, kind, f, x, y, k, size, to=(0, 0, 0), roll=0.0, grow=(9, 6), lo=0.0, drift=None):      # a single ship, nose towards 'to'
        p, s = at(f, x, y, k, size); t = unit(np.asarray(to, float) - p); yv = unit(np.cross([0, 0, 1.0], t)); hero(name, [(part[kind], 1 / 50)], p, s, np.c_[t, yv, np.cross(t, yv)] @ rx(roll), 0.0, grow, lo, (f, t * s * .10))
    flag('cruiserA', 'cruiser', 1705, -.44, -.50, .52, .36, (.25, .5, .12), .25, (7, 4.5), .95); flag('lancerA', 'lancer', 1705, .34, -.44, .66, .12, (-.1, .4, .1), -.15, (7, 4.5), .7); flag('linerA', 'liner', 1740, .46, -.10, .80, .13, (-.2, .1, .15), .2, (4, 2.8), .345); flag('cruiserB', 'cruiser', 1625, .38, -.56, .56, .16, (.3, 1.5, .4), -.1, (17, 11), 2.6); flag('lancerB', 'lancer', 1595, -.46, -.40, .62, .10, (0, 3, 1), .2, (22, 16), 4.5)
    def convoy(name, kinds, f, x, y, k, h, to, step, roll, grow, lo):      # freighters in line, half length h, 'step' half lengths apart, running in towards 'to'
        p = at(f, x, y, k, h / (VT * k * cam_at(f)[0]))[0]; t = unit(np.asarray(to, float) - p); yv = unit(np.cross([0, 0, 1.0], t)); B = np.c_[t, yv, np.cross(t, yv)]
        for i, kind in enumerate(kinds): hero(f'{name}{i}', [(part[kind], 1 / 50)], p + i * step * h * t, h, B @ rx(roll[i]), 0.0, grow, lo[i], (f, t * h * .10))
    convoy('convA', ('freighter', 'hauler', 'freighter2'), 1665, -.14, -.93, .36, .14, (-.05, .1, .12), 3.0, (.15, -.06, .10), (11, 7), [3.3, 2.75, 2.18]); convoy('convB', ('freighter2', 'freighter', 'hauler'), 1705, -.15, -.95, .36, .070, (.25, -.1, .15), 3.2, (.12, 0, .10), (6.2, 4.2), [1.75, 1.43, 1.12])
    # the great station in the foreground of the last approach, a smaller one behind the rings
    p, s = at(1740, -.66, -.50, .62, .27); hero('station', [(part['station'], 1 / 47)], p, s, frame(unit([-.18, -.25, .95]), (0, 1, 0)), .006, (4.2, 2.8), .30); p, s = at(1765, .74, .40, 1.15, .10); hero('station2', [(part['station'], 1 / 47)], p, s, frame(unit([.3, .1, .95]), (0, 1, 0)), .006, (3, 2))
    # necklaces of stations round the big moon and the living planet
    for nm, c, s, ro, nn, sc in (('neck0', moon_p, moon_s, 1.5, 34, .0042), ('neck1', earth_p, earth_s, 1.42, 44, .0034)):
        a = np.arange(nn) * W_ / nn; B = tilt(.35, -.55); q = c + s * ro * (np.cos(a)[:, None] * B[:, 0] + np.sin(a)[:, None] * B[:, 1]); RR = np.array([B @ rz(x) for x in a]); grow(W.instances(nm, [part['outpost']], q, s * sc, euler(RR), None, rng.random(nn)), 9)
    say('built')

    # ================================================================ fields along the two arms
    rocks = [emit(W, f'rock{i}', K.rock(50 + i, 24)) for i in range(5)] + [emit(W, f'rockL{i}', K.rock(70 + i, 64, rough=1.4, crat=16)) for i in range(2)]
    for i, (r0, r1) in enumerate(((.62, 1.3), (1.3, 2.7), (2.7, 5.6), (5.6, 11.5))):      # arm 0: a stream of rubble
        n = 9000; r = np.exp(rng.uniform(math.log(r0), math.log(r1), n)); w = rng.normal(0, 1, n); lump = .5 + .5 * np.sin(np.log(r) * 9 + 1.3) * np.sin(np.log(r) * 23); p = spiral(r, 0, w * .115 + .03 * np.sin(np.log(r) * 17), r * (.03 + .020 * rng.normal(0, 1, n))); s = r * (.00075 * (rng.pareto(1.5, n) + 1)).clip(0, .0125) * np.where(np.abs(w) < 1, 1, .7); k = (rng.random(n) < .35 + .65 * lump) & ~W.clear(p, s, .035); p, s = p[k], s[k]; n = len(p); pk = np.where(s > .0045 * np.hypot(p[:, 0], p[:, 1]), rng.integers(5, 7, n), rng.integers(0, 5, n)); sv = s[:, None] * rng.uniform(.75, 1.25, (n, 3)); ob = W.instances(f'belt{i}', rocks, p, sv, rng.uniform(0, W_, (n, 3)), pk, rng.random(n)); grow(ob, r1 * 1.5, .6)
    big = ['freighter', 'hauler', 'freighter2', 'liner', 'cruiser', 'lancer']; small = ['shuttle0', 'shuttle1', 'shuttle2']; lanes = []
    for j, (off, zz, inward) in enumerate(((-.07, .060, True), (.0, .105, True), (.075, .070, True), (.20, .050, False), (.27, .100, False))):      # arm 1: convoys, in on one side and out on the other
        lr = np.arange(math.log(.60), math.log(13), .150); lr = lr + rng.uniform(-.045, .045, len(lr)) + j * .06; r = np.exp(lr); p = spiral(r, 1, off + rng.normal(0, .008, len(r)), r * (zz + rng.normal(0, .006, len(r)))); s = r * rng.uniform(.034, .060, len(r)) / 100; k = ~W.clear(p, s * 60, .05) & (rng.random(len(r)) < .88); p, s = p[k], s[k]; n = len(p); lanes.append((grow(W.instances(f'lane{j}', [part[b] for b in big], p, s, euler(heading(p, inward, rng.normal(0, .12, n))), rng.choice(6, n, p=[.32, .22, .20, .12, .07, .07]), rng.random(n)), 15), -1 if inward else 1))
        n = 46; r = np.exp(rng.uniform(math.log(.5), math.log(11), n)); p = spiral(r, 1, off + rng.normal(0, .05, n), r * (zz + rng.normal(0, .035, n))); s = r * rng.uniform(.0055, .0100, n) / 12; k = ~W.clear(p, s * 8, .05); p, s = p[k], s[k]; n = len(p); lanes.append((grow(W.instances(f'craft{j}', [part[b] for b in small], p, s, euler(heading(p, inward, rng.normal(0, .3, n))), rng.integers(0, 3, n), rng.random(n)), 12), (-2 if inward else 2)))
    n = 34; r = np.exp(np.linspace(math.log(.8), math.log(9), n)); p = np.concatenate([spiral(r, 1, o, r * .085) for o in (-.16, .36)]); p = p[~W.clear(p, .02 * np.hypot(p[:, 0], p[:, 1]), .04)]; grow(W.instances('buoys', [part['outpost']], p, np.hypot(p[:, 0], p[:, 1]) * .0011, rng.uniform(0, W_, len(p)), None, rng.random(len(p))), 9)
    # small craft busy round the big things
    for nm, (f, x, y, k, size), n in (('yard', (1665, .50, -.40, .64, .30), 32), ('wheel', (1705, .70, -.20, .82, .22), 30), ('station', (1740, -.66, -.50, .62, .27), 46), ('rockbase', (1625, -.50, -.46, .62, .25), 26), ('shell', (1625, .60, .08, 1.12, .24), 34)):
        if nm in SKIP: continue
        c, s = at(f, x, y, k, size); v = unit(rng.normal(size=(n, 3)) * [1, 1, .6]); q = c + v * s * rng.uniform(1.15, 2.1, n)[:, None]; d = unit(np.cross(v, unit(rng.normal(size=3))) + .3 * rng.normal(size=(n, 3))); u_ = unit(np.cross([0, 0, 1.0], d)); RR = np.stack([d, u_, np.cross(d, u_)], -1); ok = ~W.clear(q, s * .02, .05); grow(W.instances(f'busy_{nm}', [part[b] for b in small], q[ok], s * rng.uniform(.0018, .0042, ok.sum()), euler(RR[ok]), rng.integers(0, 3, ok.sum()), rng.random(ok.sum())), 9 * s / size * .5)
    say('fields')

    # ================================================================ the planet's rings: sheet, ice, shepherds, docks, ships
    RW = lambda ro, ph, z=0.0: np.asarray(ro)[..., None] * (np.cos(ph)[..., None] * RB[:, 0] + np.sin(ph)[..., None] * RB[:, 1]) + np.asarray(z)[..., None] * RN
    if 'rings' not in SKIP:
        W.ringmat('ringH', 0, RI, RO, True); t = np.linspace(RI, RO, 4); sheet = emit(W, 'ringH', K.P(0).lathe(np.c_[t, 0 * t], 360, 'ringH'), proto=False); sheet.rotation_euler = euler(RB)[0]
        solid = lambda t: np.interp(t, [0, .02, .13, .16, .20, .48, .50, .505, .555, .56, .60, .83, .835, .850, .855, .925, .93, .963, .965, .972, .974, 1], [0, .10, .30, .55, .86, .97, .95, .03, .03, .74, .82, .72, 0, 0, .70, .60, 0, 0, .7, .7, 0, 0])
        n = 150000; t = rng.random(n); t = t[rng.random(n) < solid(t) * (RI + (RO - RI) * t) / RO]; n = len(t); ro, ph = RT(t), rng.uniform(0, W_, n); s = .00025 * (rng.pareto(2.0, n) + 1).clip(0, 8.5); icep = RW(ro, ph, rng.normal(0, .0010, n))
        bits = [emit(W, f'icebit{i}', K.rock(90 + i, 12, crat=0, flat=5), remap={'rock': 'ice'}) for i in range(4)]; grow(W.instances('ice', bits, icep, s[:, None] * rng.uniform(.7, 1.2, (n, 3)), rng.uniform(0, W_, (n, 3)), rng.integers(0, 4, n), rng.random(n)), 2.6)
        for i, (rr_, a0, _) in enumerate(W.shep): hero(f'shep{i}', [rocks[5 + i]], RW(np.array([rr_]), np.array([a0]))[0], (.0046, .0030)[i], None, .03, (6, 4))
        nb = 11; ph = np.array([-2.95, -2.35, -1.83, -1.42, -.86, -.30, .35, 1.0, 1.7, 2.5, 3.05]) ; q = RW(np.full(nb, RO + .0215), ph); RR = np.stack([np.c_[-np.sin(a) * RB[:, 0] + np.cos(a) * RB[:, 1], np.cos(a) * RB[:, 0] + np.sin(a) * RB[:, 1], RN] for a in ph]); RR[:, :, 0] *= -1; RR[:, :, 2] *= 1; RR = np.stack([np.c_[np.cross(m[:, 1], RN), m[:, 1], RN] for m in RR]); grow(W.instances('piers', [part['pier']], q, np.array([1.0, .85, 1.12, .9, 1.05, 1, .9, 1, .9, 1, 1]) * .00100, euler(RR), None, rng.random(nb)), 4)
        def park(name, kinds, n, ro, ph, z, sc, along=0.0, hi=3.0):      # ships lying over the ring or beside it
            e = np.cos(ph)[:, None] * RB[:, 0] + np.sin(ph)[:, None] * RB[:, 1]; tn = np.cross(RN, e); d = unit(tn + along * rng.normal(0, 1, (n, 1)) * e); RR = np.stack([d, np.cross(np.tile(RN, (n, 1)), d), np.tile(RN, (n, 1))], -1); grow(W.instances(name, [part[k] for k in kinds], RW(ro, ph, z), sc, euler(RR), rng.integers(0, len(kinds), n), rng.random(n)), hi)
        n = 46; park('harvest', ['hauler_cold', 'freighter_cold'], n, RT(rng.uniform(.22, .48, n)), rng.uniform(0, W_, n), rng.uniform(.0030, .0052, n), rng.uniform(.00011, .00019, n), .12); n = 30; park('wait', ['freighter_cold', 'hauler_cold', 'liner_cold', 'lancer_cold'], n, rng.uniform(RO + .055, RO + .11, n), rng.uniform(0, W_, n), rng.uniform(-.012, .014, n), rng.uniform(.00024, .00040, n), .25); n = 44; park('gap', ['shuttle0', 'shuttle1', 'shuttle2'], n, RT(rng.uniform(.51, .55, n)), rng.uniform(0, W_, n), rng.uniform(-.001, .002, n), rng.uniform(.00022, .0004, n), .05); n = 150; park('taxis', ['shuttle0', 'shuttle1', 'shuttle2'], n, rng.uniform(RI + .02, RO + .09, n), rng.uniform(0, W_, n), rng.uniform(.004, .022, n), rng.uniform(.00018, .00036, n), .8)
        n = 22; a = np.arange(n) * W_ / n; park('yoke', ['outpost'], n, np.full(n, RT(.5275)), a + .1, np.zeros(n), np.full(n, .00042), 0, 4)
    core_ball = W.link(bpy.data.objects.new('W8_planet', part['sand'].data)); core_ball.scale = (.15790,) * 3; say('rings')

    # ================================================================ what moves
    H = [(ob, p, s, rot, sp, g, lo) for ob, p, s, rot, sp, g, lo in heroes]; me_s, me_c = sparks.data, clouds.data; Mx = mathutils.Matrix
    def tick(fr, u):
        u8 = (fr['tau'] - 7 + 4) % 8 - 4; d = R * math.exp(-u8 * LN); v = cam_dir(fr['az'], fr['el']); eye = d * v; t = fr['t'] - 52.5; hidden = W.disc.hide_render; V = W.vals; st = lambda k, x: [setattr(q.outputs[0], 'default_value', float(x)) for q in V.get(k, [])]
        st('beat', fr['beat']); st('spin', t * .0012); st('lnd', math.log(min(d, 40))); st('inside', 1 - ss(6.0, 20.0, d)); st('far', .015 + .045 * ss(.75, 1.5, d) + .86 * ss(1.2, 9.0, d)); st('floor', .003 + .013 * ss(1.5, 9.0, d)); st('core', ss(9.0, 21.0, d) * .95); st('spark', .16 + .84 * ss(3.0, 13.0, d))
        for ob, p, s, rot, sp, g, lo in H:
            k = 1.0 if d < g[1] else float(ss(g[0], g[1], d)); on = k > .004 and d > lo; ob.hide_render = hidden or not on
            if on and ob.name in drift: f0, vel = drift[ob.name]; p = p + vel * (fr['t'] - f0 / 30)
            if on: ob.matrix_basis = Mx.Translation(p.tolist()) @ Mx((rot @ rz(W_ * sp * t)).tolist()).to_4x4() @ Mx.Diagonal((s * k, s * k, s * k, 1.0))
        for ob, lo, hi in shows: ob.hide_render = hidden or not (lo <= d <= hi)
        for ob, sv, g1, g0 in swell:
            k = round(float(ss(g1, g0, d)), 3)
            if k != ob.get('k', -1) and not ob.hide_render: ob['k'] = k; ob.data.attributes['i_scale'].data.foreach_set('vector', (sv * k).ravel()); ob.data.update(); ob.update_tag()
        for ob, w in lanes: a = w * .0026 * t; ob.rotation_euler = (0, 0, a); ob.scale = (math.exp(a / WIND),) * 3
        D = np.linalg.norm(sp_p - eye, axis=1) * np.clip((.16 + .90 * ss(4.0, 15.0, d) - sp_q) / .06, 0, 1); me_s.attributes['i_scale'].data.foreach_set('vector', np.repeat((D * sp_s * np.where(np.linalg.norm(sp_p - eye, axis=1) < .02 * np.linalg.norm(sp_p, axis=1), 0, 1)).astype('f4'), 3)); me_s.update(); sparks.update_tag()
        _, _, fwd, rt, up = cam_at(round(fr['t'] * 60) / 2); c, s_ = np.cos(cloud_roll), np.sin(cloud_roll); X_ = c[:, None] * rt + s_[:, None] * up; Y_ = c[:, None] * up - s_[:, None] * rt; me_c.attributes['i_rot'].data.foreach_set('vector', euler(np.stack([X_, Y_, np.tile(-fwd, (nc, 1))], -1)).astype('f4').ravel()); D = np.linalg.norm(cloud_p - eye, axis=1)
        me_c.attributes['tint'].data.foreach_set('value', (ss(.9, 2.2, D / cloud_s) * (.35 + .65 * ss(2.0, 12.0, d)) * ss(1.1, 3.0, np.linalg.norm(cloud_p, axis=1) / min(d, 10) * 2.2)).astype('f4')); me_c.update(); clouds.update_tag()
        core_ball.visible_camera = bpy.data.collections.get('World1') is None
    for ob, _, _ in shows:      # small craft far off would only throw blurred smudges on the rings
        if any(k in ob.name for k in ('busy', 'neck', 'craft', 'lane', 'buoys')): ob.visible_shadow = False
    W.heroes = H; W.disc = disc; W.tick.append(tick); say(f'done: {len(heroes)} heroes'); return W
