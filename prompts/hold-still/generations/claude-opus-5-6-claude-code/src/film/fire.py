"""Hold Still: where flames stand at every second of the film. Used twice: by weather.py (the light they throw) and by air.py (the flames themselves). Only numbers, no Blender. Changed only by the lead.
flames(t) -> array of rows: x, y, z (foot), width m, height m, sheet (1 low ground fire, 3 tall fire), phase (picture of the sheet), gain"""
import numpy as np, math
import film, ground, hero
CAMPFIRE = lambda x, y, d=math.radians(-55.): (x * math.cos(d) + y * math.sin(d), y * math.cos(d) - x * math.sin(d))      # the cooking fire of 1400 was turned to the front with the camp (stage.py)
sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
LAND = (np.sin(np.radians(325.)) * 12.6, np.cos(np.radians(325.)) * 12.6)                      # here the burning limb hits the ground at 15.0975 s
HOLLOW = np.radians(film.HOLLOW_AZ)


def _front(seed, t, peak, head, speed, span=13., gap=.55, half=.34, depth=1.5, tall=(.45, 1.1), about=(0., 0.), rmin=5.0, off=0.):
    """a line of low flames that sweeps over the ground towards compass `head` and passes `off` metres beyond the tree at its peak"""
    u = (t - peak) / half
    if abs(u) >= 1.6: return []
    g = np.random.default_rng(seed); n = int(2 * span / gap); s = np.linspace(-span, span, n) + g.uniform(-.3, .3, n); h = np.array([np.sin(np.radians(head)), np.cos(np.radians(head))]); w = np.array([h[1], -h[0]]); wave = 1.3 * np.sin(s * .55 + seed) + .7 * np.sin(s * 1.3 + 2 * seed); q = off + speed * (t - peak) + wave + g.uniform(-.5, .5, n) * depth
    x, y = about[0] + h[0] * q + w[0] * s, about[1] + h[1] * q + w[1] * s; r = np.hypot(x, y); env = float(np.exp(-(u / .75) ** 4)); life = np.clip(.55 + .6 * np.sin(g.uniform(0, 6.28, n) + 9 * t * g.uniform(.7, 1.3, n)), 0, 1); ok = np.clip((r - rmin) / .6, 0, 1) * np.clip((24 - r) / 1.5, 0, 1); e = g.uniform(*tall, n)
    return [(a, b, None, 1.1 * k + .25, k * (.55 + .45 * l), 1, p, env * (.35 + .65 * l) * o, seed * 100 + i // 5) for i, (a, b, k, p, l, o) in enumerate(zip(x, y, e, g.uniform(0, 64, n), life, ok)) if o > .02]


def flames(t, groups=False):
    """the last number of every row names the group of neighbours that shares one lamp: it belongs to the flame, not to the place where it stands, so no lamp jumps when a flame moves on"""
    L = []
    if t < 2.5:                                                                          # the fire of 181 BC all around, dying down while the first months pass
        g = np.random.default_rng(17); n = 150; a = np.radians(g.uniform(0, 360, n)); a = np.where(g.random(n) < .45, np.radians(215 + film.SHIFT + g.normal(0, 24, n)), a); r = g.uniform(3.4, 19., n); k = (1 - sm(1.65, 2.4, t)) * g.uniform(.5, 1.25, n); L += [(math.sin(p) * q, math.cos(p) * q, None, .9 + 1.3 * c, c * (1.1 + .5 * (q > 8)), 1 if j % 3 else 3, f, min(1., 1.2 * c), _part(p, q)) for p, q, c, f, j in zip(a, r, k, g.uniform(0, 64, n), range(n)) if c > .03]
    if False:                                                                # the burning end of the limb that breaks off the dead neighbour
        L += _limb(t)
    if 11.8 < t < 16.4:                                                                 # the duff catches where the limb has struck, and the fire runs outwards from there
        g = np.random.default_rng(5); n = 190; a = g.uniform(0, 2 * np.pi, n); k = np.sqrt(g.uniform(0, 1, n)); age = max(t - 11.8, 0); reach = .5 + 10.5 * age ** 1.15; ring = reach * (.72 + .28 * k); x, y = LAND[0] + np.cos(a) * ring, LAND[1] + np.sin(a) * ring; r = np.hypot(x, y); fade = float(sm(11.8, 12.1, t) * (1 - sm(14.6, 15.5, t))); size = .35 + .95 * min(age * .6, 1.)
        L += [(p, q, None, 1.1 * size + .25, size * (.45 + .65 * h), 1, f, fade * (.4 + .6 * h) * o, 600 + int(b % (2 * np.pi) / (2 * np.pi) * 9)) for p, q, h, f, o, b in zip(x, y, g.random(n), g.uniform(0, 64, n), np.clip((r - 4.7) / .6, 0, 1) * np.clip((44 - r) / 3., 0, 1), a) if o > .02]
    for i, (c, head, off, tall) in enumerate(((15.95, 200., -1., (.4, 1.0)), (16.40, 215., 1., (.35, .95)), (16.85, 190., 0., (.35, .9)), (17.30, 205., 1., (.3, .85)), (17.80, 215., 0., (.3, .75)))): L += _front(21 + i, t, c, head, 26., off=off, tall=tall)      # the low fires of 802, 905, 1005, 1130 and 1297; what they do at the tree itself comes from hero.py
    # fire inside the hollow: it eats deeper every time
    if False:
        for i, (da, r, k, p) in enumerate(((-6, 3.75, 1., 3), (3, 3.45, 1.25, 22), (10, 3.8, .85, 41))):
            a = HOLLOW + math.radians(da); L.append((math.sin(a) * r, math.cos(a) * r, None, 1.0 * k, 2.3 * k * h, 3, p, min(h, 1.) * .9, 900))
    if 18.0 < t < 20.1:                                                                  # cooking fire in front of the bark shelter
        L += [(*CAMPFIRE(-3.80 + d, 6.48 + e), None, .5, .55, 1, p, .8 * float(sm(18.0, 18.2, t) * (1 - sm(19.75, 20.05, t))), 910) for d, e, p in ((0, 0, 5), (.12, .08, 30))]
    if 35.52 < t < 37.0:                                                                  # the planned burn of June 2019: a knee-high line, lit by drip torches
        L += _front(31, t, 36.05, 150., 5.2, span=11., gap=.5, half=.75, depth=.9, tall=(.28, .55), off=9.0, rmin=6.5)
    if 36.75 < t < 38.6:                                                                 # September 2021: the great fire stands far off behind the trees, seen through smoke
        g = np.random.default_rng(9); n = 42; f = float(sm(36.75, 37.1, t) * (1 - sm(38.25, 38.6, t))); a = np.radians(g.uniform(300, 392, n)); r = g.uniform(62, 95, n); L += [(math.sin(p) * q, math.cos(p) * q, None, 2.2 * k + 1, 2.2 * k, 1, c, .55 * f, 920 + int((math.degrees(p) - 300) / 16)) for p, q, k, c in zip(a, r, g.uniform(.4, 1.1, n), g.uniform(0, 64, n))]
    if not L: return np.zeros((0, 9 if groups else 8))
    A = np.array([[*r[:2], np.nan if r[2] is None else r[2], *r[3:]] for r in L], float); q = np.isnan(A[:, 2]); A[q, 2] = ground.height(A[q, 0], A[q, 1]) + .02; A[:, 6] = (A[:, 6] + t * 30.) % 64; A = A[A[:, 7] > .02]
    if not (3. < t < 12.1 or t > 36.75): A[:, 7] *= np.clip(_free(A, t) / .35, 0, 1); A = A[A[:, 7] > .02]
    if 11.8 < t < 18.6 and film.VIEW == "B": q = film.view(t)[0]; A[:, 7] *= np.clip((np.hypot(A[:, 0] - q[0], A[:, 1] - q[1]) - 7.) / 3., 0, 1); A = A[A[:, 7] > .02]          # nothing burns right in front of the lens
    return A if groups else A[:, :8]


def _part(a, r):
    """part of the ring of fire around us in the first seconds: narrow parts where most flames stand (compass 215), wide ones elsewhere"""
    d = (math.degrees(a) - 215 - film.SHIFT + 180) % 360 - 180; e = (-120, -70, -36, -12, 12, 36, 70, 120) if r < 7 else (-90, -24, 0, 24, 90) if r < 12 else (-90, -24, 24, 90); return (0 if r < 7 else 20 if r < 12 else 40) + int(np.searchsorted(e, d))


_near = {}


def _free(A, t):
    """how many metres of air are between each place and the nearest other trunk: no flame and no lamp stands inside one"""
    k = round(film.year(t) / 60.)
    if k not in _near:
        t = {12: 14.1333, 34: 35.9}.get(k, float(np.interp(k * 60., film.YEAR[:, 1], film.YEAR[:, 0]))) if film.HOLD else t          # always the same moment for the same 60 years, not the first picture this program happens to make: small flames and one lamp came and went with it
        try: import green; F = green.forest(film.year(t), t); q = np.hypot(F["x"], F["y"]) < 30; h = F["h"][q]; _near[k] = np.stack([F["x"][q], F["y"][q], np.where(F["kind"][q] >= 9, 3.6, np.where(F["kind"][q] == 0, 1.6, .35 + h * .012))], 1)
        except Exception as e: print("no forest for the flames:", repr(e)[:100]); _near[k] = np.zeros((0, 3))
    N = _near[k]; return (np.hypot(A[:, 0:1] - N[None, :, 0], A[:, 1:2] - N[None, :, 1]) - N[None, :, 2]).min(1) if len(N) and len(A) else np.full(len(A), 99.)


def limb(t):
    """middle and burning end of the falling limb, from green_fork, None when it is not there"""
    try: import green_fork as G
    except Exception: return None
    m, R = G.pose(t, float(ground.height(G.F[0], G.F[1])))[:2]; m, R = np.array(m, float).ravel()[:3], np.array(R, float).reshape(3, 3); return m, m + R[:, 0] * G.LEN / 2, R


def _limb(t):
    p = limb(t)
    if p is None: return []
    m, e, R = p; g = np.random.default_rng(3); on = float(sm(11.55, 11.75, t) * (1 - sm(15.5, 15.75, t))); v = 9.81 * min(max(t - 11.6, 0), 3.5); out = []; n = 34; run = 1.6 + 5.0 * float(sm(11.7, 13.9, t)); eye = np.array(film.camera(t)[0], float) - m; eye[2] = 0; eye /= max(np.linalg.norm(eye), 1e-6)
    for i in range(n):                                                                   # the fire eats its way along the wood from the burning end; low flames wrap around the side we see, taller ones stand on top, in tongues with gaps between them that wander along the wood; towards the edge of the fire they get small and thin instead of ending in a line
        top = i % 3 == 0; k = float(np.clip((i + g.uniform(-1.6, 1.6)) / (n - 1), -.04, 1.)); a_, b_ = g.uniform(6., 12.), g.uniform(0, 6.28); lick = .5 + .5 * math.sin(t * a_ + b_); ph, w_, h_, side, q = float(g.uniform(0, 64)), 10 ** g.uniform(-.55, -.12), 10 ** g.uniform(-.32, .20), g.uniform(-.34, .16), g.uniform(.24, .74); c = e - R[:, 0] * max(k, 0.) * run + eye * (q if not top else .08)
        patch = .5 + .5 * math.sin(k * 15. + t * 2.3 + 1.) * math.sin(k * 7.3 - t * 1.7); end = float(1 - sm(.35, 1.0, k)); live = (.35 + .65 * end) * (.45 + .55 * lick) * (.35 + .65 * patch); size = (.25 + .75 * end) * (.45 + .55 * patch) * (.65 + .35 * lick)
        tall = (1.15 if top else .62) * h_ * size * (1 + min(v, 20) * (.045 if top else .015)); out.append((c[0], c[1], c[2] + (.10 if top else side), w_ * (.45 + .55 * end), tall, 3 if top and k < .45 else 1, ph, on * live * (.80 if top else .62), 500 + int(max(k, 0.) * 2.99)))      # the rush of air draws the flames out into a tail that stands above the limb
    return out


def lamps(t):
    """the light of all flames gathered into a few round lamps: x, y, z, power, radius. One lamp for every group of flames, in a fixed order. (Lamps by squares of the ground, only the 20 strongest used, dropped in and out from picture to picture: flashes in the night fire)"""
    F = flames(t, True)
    if not len(F): return hero.lamps(t)
    p = F[:, 3] * F[:, 4] * F[:, 7] * np.where((F[:, 8] >= 500) & (F[:, 8] < 503), 2.1, 1.) * (1 + .18 * np.sin(t * 41 + (F[:, 6] - t * 30) % 64)); out = {}
    for f, w in zip(F, p): a = out.setdefault(int(f[8]), [0., 0., 0., 0.]); a[0] += f[0] * w; a[1] += f[1] * w; a[2] += (f[2] + .35 + f[4] * .5) * w; a[3] += w
    K = sorted(k for k in out if out[k][3] > 1e-4); A = np.array([[out[k][0] / out[k][3], out[k][1] / out[k][3], out[k][2] / out[k][3], out[k][3], 1.] for k in K]).reshape(-1, 5)
    if 12.1 < t < 36.75 and len(A): u = np.where(np.array(K) >= 900, 1., np.clip(_free(A, t) / 1.1, 0, 1)); A[:, 3] *= u * u * (3 - 2 * u)
    A = A[A[:, 3] > 1e-4]; q = hero.lamps(t); return np.concatenate([A, q]) if len(q) else A


if __name__ == "__main__":
    for t in (11.8, 13, 15.0, 15.3, 15.6, 16.0, 16.4, 16.9, 17.4, 18.5, 36., 37.9, 40): f = flames(t); print(t, "flames", len(f), "lamps", len(lamps(t)), "" if not len(f) else (np.round(f[0], 2), "power", round(float(lamps(t)[:, 3].sum()), 1)))
