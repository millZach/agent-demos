"""World 3, the Coral Kingdom: an atoll inside a drop of oil. Two reef ridges wind in to the centre with rivers of sand between them, towns of glass and mother-of-pearl
stand on the ridges, and at the middle an open giant clam holds the pearl that is the way into world 4."""
from w3_mats import *
from w3_plan import *
import w3_reef as reef, w3_clam, w3_coral, w3_town as T_, time as _time
ENV = os.environ.get
SKIP = set(ENV('W3_SKIP', '').split(','))

def sight(W, P, rad, gap=.02, _c={}):
    """True where a ball of size rad at P would come between the camera and the pearl, or too close to the camera."""
    if 'd' not in _c: d = np.linalg.norm(W.path, axis=1); _c['d'], _c['u'] = d[::2], (W.path / d[:, None])[::2]
    d, u = _c['d'], _c['u']; P = np.atleast_2d(np.asarray(P, float)); rad = np.broadcast_to(np.asarray(rad, float), len(P)); q = P @ u.T; k = np.clip(q, 0, d * 1.06); e = np.sqrt(np.maximum((P ** 2).sum(1)[:, None] - 2 * k * q + k * k, 0))
    return ((k > 0) & (e < rad[:, None] + np.maximum(.17 * (1 - k / d), 0) + gap * k + .035 * d * (k > .8 * d))).any(1)
class Bags:
    def __init__(s): s.d = {}
    def __call__(s, nm, p, sc, rot, pick=None, tint=None):
        p = np.atleast_2d(np.asarray(p, float)); n = len(p); sc = np.asarray(sc, float); sc = np.full((n, 3), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else np.broadcast_to(sc, (n, 3)); rot = np.asarray(rot, float); rot = np.c_[np.zeros((n, 2)), np.broadcast_to(rot, n)] if rot.ndim < 2 else np.broadcast_to(rot, (n, 3))
        if n: s.d.setdefault(nm, []).append((p, sc, rot, np.zeros(n, int) if pick is None else np.broadcast_to(pick, n), np.full(n, .5) if tint is None else np.broadcast_to(tint, n)))
    def get(s, nm): return [np.concatenate(q) for q in zip(*s.d[nm])]
def ico(): return Part(0).add(ball(1, 8, 6), 'mote')
def made():
    """Everything people built and everything that swims, in metres."""
    D, st = T_.diver, ['stand', 'walk', 'lamp', 'carry', 'walk', 'stand', 'push', 'kneel', 'lamp', 'walk']
    return dict(dome=[dome(1), dome(2)], dome2=[dome(5, 8.0, 2), dome(6, 8.0, 2)], hall=[nautilus_hall(1), nautilus_hall(2)], palace=[palace(1)], tower=[screw_tower(1, 36, 5.8, 8), screw_tower(2, 33, 6.2, 7)], pod=[pod(1), pod(2), pod(3)], terrace=[terrace(1), terrace(2), terrace(3, 4), terrace(4, 2)], spire=[spire(27, 3.6, 3), spire(22, 3.2, 5)], swimmer=[D(40 + i * 3, 'swim') for i in range(3)],
                tube=[glass_tube()], leg=[leg()], post=[lamp_post()], arcade=[arcade(i) for i in range(3)], stair=[stairs(5.2, 12.0, 13.5, 36)], slab=[slab(i) for i in range(4)], balloon=[balloon(0)], cable=[cable()], landing=[Part(0).add(lathe([(3.4, -2), (3.4, .4), (3.1, .6), (1e-3, .6)], 24), 'stone', a=.8)],
                bell=[bell(1), bell(2)], sub=[sub(1), sub(2)], diver=[D(i, q) for i, q in enumerate(st)], polisher=[D(20 + i, 'polish') for i in range(4)], kneeler=[D(30 + i, 'kneel') for i in range(3)],
                fish=[fish(1), fish(2, .55), fish(3, .22)], manta=[manta()], turtle=[turtle()], whale=[whale()], jelly=[jelly(1), jelly(2)], idol=[idol()], king=[king()], mote=[ico()], bubble=[Part(0).add(ball(1, 12, 8), 'bubble')])

def build():
    t0 = _time.time(); say = lambda *a: print('  w3', *a, f'{_time.time() - t0:.1f}s', flush=True)
    look = dict(horizon='3f7f86', haze_len=60, haze_max=1.0, sky='clear', sky_rot=2.6, sky_strength=.50, sky_tint=(.40, .86, 1.0), sun=(1, .95, .80), sun_w=24.0, aperture=.0009, exposure=.15, **SUN); look.update(eval(f"dict({ENV('W3_SET', '')})"))
    W = Sea(2, 'Coral kingdom', **look); M = make(W); im = light_sheet(W, caustic(512, rays=1536)); backdrop(W, im); say('water'); rng = np.random.default_rng(33); B = Bags(); reef.PADS.clear(); OCC.clear()
    lib = w3_coral.library(); lib.update(made()); say('library'); obs = {k: [obj(W, f'{k}{i}', g, M, 34 if k in ('dome', 'dome2', 'hall', 'palace', 'arcade', 'pod', 'stair', 'slab', 'terrace') else 50) for i, g in enumerate(v)] for k, v in lib.items()}; K = {k: len(v) for k, v in lib.items()}; say('to Blender')
    S = plan(np.random.default_rng(5)); land(W, M['ground']); say('ground')
    c = w3_clam.clam(); rims = c.rims; obj(W, 'clam', c, M, 50, proto=False); say('clam')
    used = []; inst = lambda nm, p, s, r, k, t: W.instances(f'go_{nm}_{used.append(nm) or used.count(nm)}', obs[nm], p, s, r, k, None if t is None else np.asarray(t) % 1)
    g = shrine(W, B, np.random.default_rng(1), rims, M, K, sight); obj(W, 'shrine', g, M, 34, proto=False); say('shrine')
    ruins(W, B, np.random.default_rng(2), K, sight); n = towns(W, B, np.random.default_rng(3), S, K, sight); say('towns', len(S), 'houses', n)
    n = lifts(W, B, np.random.default_rng(4), inst, K, sight); causeway(W, B, np.random.default_rng(6), K, sight); farms(W, B, np.random.default_rng(7), S, K, sight); say('lifts', n, 'farms, road')
    TALL = np.array([1.0, .5, .4, .5, .7, .6, 1.0, .7, .6]); O = np.array(OCC)
    def blocked(P, s, kind):
        s = np.asarray(s, float); bad = sight(W, P + np.c_[0 * s, 0 * s, s * TALL[np.clip(kind, 0, 8)]], s * .95) | (np.linalg.norm(P, axis=1) + s > 37.4) | ((P[:, 2] < -4.0) & (np.hypot(P[:, 0], P[:, 1]) > 22)) | (np.hypot(P[:, 0], P[:, 1]) < .62 + s)
        for i in range(0, len(P), 4000): q = P[i:i + 4000]; bad[i:i + 4000] |= (np.hypot(q[:, None, 0] - O[None, :, 0], q[:, None, 1] - O[None, :, 1]) < O[None, :, 2] * .95 + .6 * s[i:i + 4000, None]).any(1)
        return bad
    n = garden(W, rng, lib, B, blocked); say('garden', n)
    n = movers(W, np.random.default_rng(8), inst, K, sight); motes(W, np.random.default_rng(9), inst, sight); say('shoals', n); n = beams(W, M, np.random.default_rng(10), sight); say('sunbeams', n)
    tot = 0
    for nm in B.d:
        if nm not in SKIP: p, s, r, k, t = B.get(nm); W.instances(nm, obs[nm], p, s, r, k, t); tot += len(p)
    W.polys = sum(len(o.data.polygons) for v in obs.values() for o in v); say('instances', tot, 'library faces', W.polys, {k: len(B.get(k)[0]) for k in B.d})
    def tick(fr, u): d = 40 * math.exp(-u * LN); W.see(d, fr['t'], fr['beat']); W.sun_ob.data.angle = max(.00016 * d, 1e-5)
    W.tick.append(tick); return W
