"""Hold Still: everything green. For the lead:
    import green
    green.library()                              # links share/green_forest_lib.blend (once per scene)
    F = green.forest(year)                       # dict of arrays x, y, h, kind, model, spin, lean, fall, r  (any year, 181 BC to today)
    green.place(year, eye=(x, y, z), near=45, far=900, t=None)   # puts the trees into the scene (call again for the next picture: it only updates). t = film second: trees that die then fall over at real speed
    green.crown(year)                            # the great tree's own crown: grown (up to about 900) or today's
Coordinates and sizes as in film.py; ground from ground.py."""
import numpy as np, os, math, film
SHARE = '/root/work/holdstill/share'; GA = np.pi * (3 - 5 ** .5)
KINDS = ['white', 'red', 'sugar', 'jeffrey', 'cedar', 'youngfir', 'youngseq', 'oldseq', 'snag', 'giant']          # giant = a real neighbour, its crown grown from its own laser points
# heights of the models in the library (same order as green_lib.LIB)
MODELS = dict(white=[52, 44, 36, 58, 47], red=[48, 56, 38], sugar=[60, 50, 64], jeffrey=[42, 50], cedar=[40, 32, 46], youngfir=[1.2, 3., 6., 10., 15., 22.], youngseq=[2., 6.2, 18., 34.], oldseq=[76., 82., 70.], snag=[28, 40, 14])
FIRS2 = 'firs2=1' in __import__('sys').argv          # the young firs of 3, 6, 10, 15 and 22 m (flat plates, seen at the left edge of 1905 to 1913) as grown white firs with fans of twigs (green_firs2.py): same places, same heights. Off: everything as it was
if FIRS2: MODELS['zfir'] = [34.6, 15., 10., 6., 3., 34.1, 34.2, 34.3, 15.1, 15.2]; MODELS['zfirx'] = [10.1, 10.2]          # z: last in the alphabet, all other numbers stay
NG = 22; WIDE = dict(white=.105, red=.082, sugar=.17, jeffrey=.11, cedar=.10, youngfir=.25, youngseq=.12, oldseq=.10, snag=.03, giant=.10)          # crown radius as a share of the height
WIDE.update(zfir=.25, zfirx=.25); NAMES = sorted([f'green_{k}_{j}' for k, v in MODELS.items() for j in range(len(v))] + [f'green_giant_{j:02d}' for j in range(NG)])
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
CLEAR = 44., 7.5, 30.                # half width in degrees, from, to
GAP_AZ, GAP_W = film.END_AZ, 9.            # the open line for the last view


def ground(x, y):
    try: import ground as g; return g.height(x, y)
    except Exception: return np.asarray(x) * 0.


def early_ground(x, y, year):
    """in the first years the ground runs level at 0 right around the seedling (the scan has today's root mound there); from the year -160 on the scan as it is"""
    try: import land; h = land.height(x, y)
    except Exception: h = ground(x, y)
    r = np.hypot(x, y); k = 1 - smooth(-172, -150, year); return h * (1 - k * (1 - smooth(.8, 7., r)))


def _azr(x, y): return np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y)
def _da(a, b): return np.abs((a - b + 180) % 360 - 180)


def growth(kind_seq, tau):
    """share of its later height a tree has tau years after it sprouted: firs are tall after 150 years, sequoias a little faster"""
    return np.where(kind_seq, np.interp(tau, [0, 10, 30, 60, 100, 180, 300, 600, 3000], [0, .035, .17, .36, .52, .72, .88, .97, 1.]), np.interp(tau, [0, 5, 15, 30, 60, 100, 160, 300, 500], [0, .008, .05, .16, .42, .66, .86, .98, 1.]))


def _in_the_way(T, t0=4.6, t1=45., step=.05, room=1.2):
    """trees whose crown or stem the camera would touch at the moment it passes"""
    bad = np.zeros(len(T['x']), bool); seq = (T['kind'] >= 6) & (T['kind'] != 8); wide = np.array([WIDE[k] for k in KINDS])[T['kind']]
    te = np.interp(T['end'], film.YEAR[:, 1], film.YEAR[:, 0])
    for t in np.arange(t0, t1, step):
        (x, y, z), *_ = film.camera(t); yr = film.year(t); d = np.hypot(T['x'] - x, T['y'] - y); q = np.where((d < 13) & ~bad & (yr > T['born']) & ((yr < T['end'] + 1) | (T['kind'] == 2) & (t < te + 1.4)))[0]          # a pine takes three seconds to fall: still in the way
        if len(q): h = np.minimum(T['top'][q] * growth(seq[q], np.minimum(yr, T['end'][q]) - T['born'][q]), T['cap'][q]); rel = z / np.maximum(h, .01); pine = T['kind'][q] == 2; r = np.where(rel > 1.02, 0., np.where(rel < .25, .03 * h, np.maximum(wide[q] * h * np.minimum(1.25, 2.6 * (1.03 - rel)), .4))); r = np.where(pine & (rel > .6) & (rel < 1.05), np.maximum(r, .10 * h), r); bad[q[(d[q] < r + room) & (rel < np.where(pine, 1.05, 1.02))]] = True          # an old sugar pine ends in a wide flat top
    return bad


CREWS = ((film.polar(78, 9.5), 8., 27.5, 31.9), (film.polar(162, 9.), 5.5, 35.2, 38.4))            # where people and horses stand: middle, radius, from second, to second


def _fall_free(T, i, th):
    """room in metres between the lying stem of tree i, fallen towards the angles th, and every stem that stands at that moment"""
    seq = (T['kind'] >= 6) & (T['kind'] != 8); yr = T['end'][i]; h = np.minimum(T['top'] * growth(seq, np.maximum(yr - T['born'], 0)), T['cap']); rs = h * np.where(seq, .036, .012); d = np.hypot(T['x'] - T['x'][i], T['y'] - T['y'][i]); j = np.where((T['born'] < yr - 5) & (T['end'] > yr + 1) & (h > 9) & (d < h[i] + 4) & (np.arange(len(h)) != i))[0]
    if not len(j): return np.full(len(th), 9.)
    u = np.stack([np.cos(th), np.sin(th)], 1); P = np.stack([T['x'][j] - T['x'][i], T['y'][j] - T['y'][i]], 1); w = np.clip(P @ u.T, 0, .92 * h[i]); return (np.linalg.norm(P[:, None] - w[..., None] * u[None], axis=2) - rs[j][:, None] - rs[i] * (1 - .8 * w / h[i])).min(0)


def _storm(T):
    """HS_TOP=1: while the top of our tree breaks off, no other tall tree falls. Those that would, go down before the lightning (from 7.4 s on, all lie by 12.1 s): from the great fire on the forest is the one of the film without the break.
    A tree that was not yet there then: near ours it never grows, farther away it stands until the great fire burns it through"""
    if not film.HOLD: return
    te = np.interp(T['end'], film.YEAR[:, 1], film.YEAR[:, 0]); seq = (T['kind'] >= 6) & (T['kind'] != 8); he = np.minimum(T['top'] * growth(seq, np.maximum(T['end'] - T['born'], 0)), T['cap']); D = 1. + 1.9 * np.sqrt(np.maximum(he, .5) / 40.); m = np.where((te > 8.9) & (te < 11.9) & (te + D > 11.4) & (T['end'] < 9000))[0]; r = np.hypot(T['x'], T['y']); n = [0, 0, 0]
    for i in m:
        old = T['end'][i]; new = film.year(7.4 + (float(te[i]) - 8.9) * .6)
        if T['born'][i] < new - 60: T['end'][i] = new; n[0] += 1; continue
        if r[i] < 60: T['end'][i] = T['born'][i] + .1; n[1] += 1; continue
        T['end'][i] = film.year(12.0 + (float(te[i]) - 8.9) * .6); n[2] += 1
        for k in np.where((np.hypot(T['x'] - T['x'][i], T['y'] - T['y'][i]) < 2.4) & (T['born'] >= old - 5) & (T['born'] < T['end'][i] + .3) & (np.arange(len(T['x'])) != i))[0]: T['born'][k] = 700. + (T['born'][k] - old) * .5 + 1.; T['end'][k] = max(T['end'][k], T['born'][k] + 1.) if T['end'][k] < 9000 else T['end'][k]          # what sprouted in its place sprouts after the fire
    print('trees that would fall while the top breaks: down before it', n[0], 'left out near ours', n[1], 'wait for the great fire far away', n[2], flush=True)


def _fall_clear(T):
    """a tree that falls near the camera falls to a side where it touches neither the lens nor the people"""
    seq = (T['kind'] >= 6) & (T['kind'] != 8); te = np.interp(T['end'], film.YEAR[:, 1], film.YEAR[:, 0]); h = np.minimum(T['top'] * growth(seq, np.maximum(T['end'] - T['born'], 0)), T['cap']); D = 1.0 + 1.9 * np.sqrt(np.maximum(h, .5) / 40.); I = np.where((T['end'] > -170) & (T['end'] < 2022) & (te > 3.6) & (T['end'] - T['born'] > .3) & (h > .4))[0]; off = np.radians([0, 25, -25, 50, -50, 75, -75, 100, -100, 130, -130, 160, -160, 180]); n = 0; bad = []; turned = tight = 0
    for i in I:
        r_ = _fall_free(T, i, T['falldir'][i] + off); k = int(np.argmax(r_ > .4)) if (r_ > .4).any() else int(np.argmax(r_)); turned += k > 0; tight += r_[k] < 0; T['falldir'][i] = T['falldir'][i] + off[k]          # no stem falls through a standing one
        ts = te[i] + np.linspace(0, D[i] + LOG, 40); C = np.array([film.camera(min(t, 44.9))[0] for t in ts]); f = np.array([T['x'][i], T['y'][i], 0.])
        if np.min(np.hypot(C[:, 0] - f[0], C[:, 1] - f[1])) > h[i] + 4 and np.min([np.hypot(c[0] - f[0], c[1] - f[1]) - r for c, r, _, _ in CREWS]) > h[i]: continue
        a = np.clip((ts - te[i]) / D[i], 0, 1) ** 2.8 * 1.5708; th = T['falldir'][i] + off; stand = _fall_free(T, i, th); d = np.stack([np.sin(a)[None] * np.cos(th)[:, None], np.sin(a)[None] * np.sin(th)[:, None], np.broadcast_to(np.cos(a), (len(th), len(a)))], -1); u = np.linspace(0, 1, 9); P = f + d[:, :, None] * (h[i] * u)[None, None, :, None]; room = 1.0 + .11 * h[i] * (1.05 - u) * (u > .12); free = lambda m, up: m.min((1, 2)) - min(float(up.min()) - .5, 0.)          # measured against the same tree upright
        U = f + np.array([0, 0, 1.]) * (h[i] * u)[:, None]; gap = free(np.linalg.norm(P - C[None, :, None], axis=-1) - room, np.linalg.norm(U[None] - C[:, None], axis=-1) - room); own = free(np.hypot(P[..., 0], P[..., 1]) - 4.6 - room, np.hypot(U[:, 0], U[:, 1]) - 4.6 - room)
        for c, r, t0, t1 in CREWS:
            w = (ts > t0) & (ts < t1)
            if w.any(): gap = np.minimum(gap, free(np.hypot(P[:, w][..., 0] - c[0], P[:, w][..., 1] - c[1]) - r - room * .6, np.hypot(U[:, 0] - c[0], U[:, 1] - c[1]) - r - room * .6))
        s = np.minimum(gap, own); good = (s > .3) & (stand > 0); j = int(np.argmax(good)) if good.any() else int(np.argmax(s > .3)) if (s > .3).any() else int(np.argmax(s))
        if s[j] < .3: bad.append((round(float(te[i]), 2), KINDS[T['kind'][i]], round(float(h[i]), 1), round(float(s[j]), 1), i))
        n += j > 0; T['falldir'][i] = th[j]
    print('falling trees turned away from the camera and the people:', n, 'no room for', len(bad), bad[:12], '; turned past standing stems', int(turned), 'still touching one', int(tight), 'of', len(I))


WAS = None
def _as_before(T):
    """how the trees fell in the film without the breaking top. film.in_the_way leaves out the same trees as there: a giant that then fell towards the lens and was left out must not suddenly stand beside our tree"""
    global WAS
    if film.HOLD: S = {k: v.copy() for k, v in T.items()}; _fall_clear(S); WAS = {k: S[k] for k in ('x', 'y', 'kind', 'end', 'falldir')}


_all = None
def trees():
    """every tree that ever stood here: x, y, top height, sprout year, death year, kind"""
    global _all
    if _all is not None: return _all
    g = np.random.default_rng(1864); L = []
    # today: the scan
    p = SHARE + '/forest_today.npz'
    if os.path.exists(p):
        d = np.load(p); x, y, h, r, k, gi = d['x'], d['y'], d['h'], d['r'], d['kind'].copy(), d['giant']; n = len(x); k = np.where(gi >= 0, 9, k); dist = np.hypot(x, y); born = np.where(k >= 6, np.where(g.random(n) < .55, g.uniform(-900, -560, n), g.uniform(720, 1000, n)), 0.); born = np.where((k >= 6) & (dist < 45), -179.6, born); fir = k < 6
        age = np.interp(h, [0, 4, 10, 20, 35, 50, 65], [8, 22, 45, 75, 125, 210, 320]) * g.uniform(.8, 1.2, n); born = np.where(fir, 2022 - age, born); born = np.where(fir & (dist < 40) & (born < 1864) & (h < 45), g.uniform(1864, 1890, n), born)
        full = h / np.maximum(growth(k >= 6, 2022 - born), .02); full = np.minimum(full, np.where(k == 9, 200, np.where(k >= 7, 86, 80))); L.append(np.stack([x, y, full, born, np.full(n, 9999.), k, r, gi], 1)); G9 = np.stack([x, y], 1)[k >= 7]
    NAMED = []; first = len(L)
    # named trees of the photographs of 1905 to 1913, seen from the photographers' side: angle from the middle of the picture, distance from the camera, height today, sprouted, gone, kind
    cx, cy = film.polar(film.PHOTO_AZ, 20.)
    for an, di, hh, b, e, kk in ((18.8, 25.5, 52, 1640, 1978, 0), (-17.4, 45, 58, 1640, 1986, 0), (-15.8, 17.6, 12, 1893, 1914.4, 5), (-13.2, 27, 9, 1889, 1929, 5), (-10.2, 46, 52, 1690, 1981, 1), (13.4, 48, 58, 1650, 1990, 0), (16.2, 47, 44, 1740, 1972, 4), (-19.6, 26, 12, 1886, 1979, 5), (14.6, 24.5, 11, 1890, 1984, 5), (20.4, 45, 62, 1640, 1969, 2), (10.4, 43, 50, 1650, 1995, 2), (-12.4, 45, 48, 1660, 1992, 0)):
        t = np.radians(film.PHOTO_AZ + 180 + an); NAMED.append(1); L.append(np.array([[cx + np.sin(t) * di, cy + np.cos(t) * di, hh / growth(False, max(1913 - b, 1)) * (1. if hh > 20 else .32), b, e, kk, hh * .1, -1.]]))
    _named = np.array([q[0, :2] for q in L[first:first + len(NAMED)]])
    # the thicket: without fire young firs crowd in from the 1870s on; the planned burn of 2019 takes them
    n = 300; r = 9 + 34 * g.random(n) ** .8; a = g.uniform(0, 360, n); b = np.where(g.random(n) < .25, g.uniform(1872, 1900, n), g.uniform(1900, 1968, n)); L.append(np.stack([np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r, g.uniform(16, 38, n), b, np.where(g.random(n) < .62, g.uniform(1979, 2004, n), g.uniform(2019.5, 2019.78, n)), np.full(n, 5.), np.full(n, 1.6), np.full(n, -1.)], 1))
    # behind the tree in the photographs of 1905 to 1913: young firs of the 1860s and 70s stand in the light between the big stems
    n = 110; r = 27 + 95 * g.random(n) ** .75; a = film.PHOTO_AZ + 180 + g.uniform(-38, 38, n); L.append(np.stack([np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r, g.uniform(26, 46, n), g.uniform(1863, 1884, n), g.uniform(1944, 2004, n), np.full(n, 5.), np.full(n, 1.6), np.full(n, -1.)], 1))
    # before: open forest, big trees far apart, generation after generation
    s = 15.5; m = int(330 / s); gx, gy = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1)); gx, gy = gx.ravel(), gy.ravel(); N = len(gx)
    for gen in range(9):
        x = (gx + g.uniform(-.5, .5, N)) * s; y = (gy + g.uniform(-.5, .5, N)) * s; b = -620. + gen * 330 + g.uniform(-150, 150, N); e = b + g.uniform(230, 430, N); k = g.choice([0, 1, 2, 3, 4], N, p=[.44, .08, .27, .09, .12]); f = np.where(k == 2, g.uniform(50, 66, N), np.where(k == 4, g.uniform(32, 46, N), g.uniform(40, 60, N)))
        e = np.minimum(e, g.uniform(1868, 1990, N)); ok = (g.random(N) < .80) & (b < 1700); a, r = _azr(x, y); ok &= r > np.where(b < 250, 9., 25.); ok &= ~((_da(a, GAP_AZ) < GAP_W) & (r < 130) & (e > 1500)); ok &= e > -181
        q = (b < -180) & (r < 34); ok &= ~q                                                         # the fire of 181 BC burned a hole in the forest right here
        ok &= np.min(np.hypot(x[:, None] - G9[None, :, 0], y[:, None] - G9[None, :, 1]), 1) > 7.; L.append(np.stack([x, y, f, b, e, k, f * .08, np.full(N, -1.)], 1)[ok])
    # sisters: hundreds of sequoias from the same fire
    n = 420; r = 1.6 + 37 * g.random(n) ** .60; a = g.uniform(0, 360, n); x, y = np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r; v = g.uniform(.55, .97, n); life = np.exp(g.uniform(np.log(14), np.log(420), n)) * (.35 + .9 * v); e = -180 + life; o = np.argsort(-v * (r > 12))[:7]; e[o] = [1180, 1240, 830, 1330, 900, 1500, 860]; v[o] = g.uniform(.86, .96, 7)
    e = np.where(r < 11, np.minimum(e, -180 + 40 + 9 * r * v), e); far_ = np.min(np.hypot(x[:, None] - G9[None, :, 0], y[:, None] - G9[None, :, 1]), 1); e = np.where(far_ < 8., np.minimum(e, -180 + 11 * far_), e)          # a real giant takes the light from every sister that stands too close
    L.append(np.stack([x, y, 82 * v, np.full(n, -179.6), e, np.full(n, 6.), 3 + 0 * v, np.full(n, -1.)], 1))
    # old giants that were here before
    n = 26; a = g.uniform(0, 360, n); r = g.uniform(38, 300, n); q = np.stack([np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r, g.uniform(68, 86, n), g.uniform(-2200, -900, n), g.uniform(300, 1800, n), np.full(n, 7.), np.full(n, 8.), np.full(n, -1.)], 1); L.append(q[np.min(np.hypot(q[:, None, 0] - G9[None, :, 0], q[:, None, 1] - G9[None, :, 1]), 1) > 9.])
    L = [np.concatenate([q, np.full((len(q), 1), 999.)], 1) for q in L]                       # last column: height it never passes

    def later(q, m, yr):
        """these trees sprout later than they really did; a tree that stands there today still reaches its real height in 2022"""
        t = m & (q[:, 4] > 9000); q[t, 8] = np.minimum((q[:, 2] * growth(False, 2022 - q[:, 3]))[t], q[t, 8]); q[m, 3] = yr[m]; q[t, 2] = q[t, 8] / growth(False, 2022 - q[t, 3])
    for j, q in enumerate(L):
        if first <= j < first + len(NAMED): continue
        dx, dy = q[:, 0] - cx, q[:, 1] - cy; an = np.abs((np.degrees(np.arctan2(dx, dy)) - film.PHOTO_AZ - 180 + 180) % 360 - 180); di = np.hypot(dx, dy); w = (q[:, 5] < 6) & (((an < 27) & (di < 27)) | (di < 7)) & (q[:, 3] < 1916) & (q[:, 4] > 1903); q[w, 4] = np.where(q[w, 4] < 1925, 1999, q[w, 4]); later(q, w, 1916 + 40 * ((q[:, 0] * 7.7) % 1))
    # the photographers' clearing: in the old photographs the ground east of the tree is open and trodden, so nothing small stands there from 1895 to 1990. Trees that stand there today shoot up after 1990
    for j, q in enumerate(L):
        if first <= j < first + len(NAMED): continue
        a, r = _azr(q[:, 0], q[:, 1]); z = (_da(a, film.PHOTO_AZ) < CLEAR[0]) & (r > CLEAR[1]) & (r < CLEAR[2]) & (q[:, 5] < 6) & (q[:, 3] < 1990) & (q[:, 4] > 1895); small = z & (q[:, 2] * growth(False, np.maximum(1895 - q[:, 3], 0)) < 32); late = small & (q[:, 4] > 2004); later(q, late, 1990 + 5 * ((q[:, 0] * 7.7) % 1)); q[small & ~late, 4] = -999.
    # the ring the camera rides in: young firs crowd in only after the photograph of 1913, and never between the camera and the tree or right at the lens
    for j, q in enumerate(L):
        if first <= j < first + len(NAMED): continue
        r = np.hypot(q[:, 0], q[:, 1]); w = (q[:, 5] == 5) & (r > 6) & (r < 23) & (q[:, 3] < 1916) & (q[:, 4] > 1880); later(q, w, 1916 + 45 * ((q[:, 0] * 7.7) % 1))
        w = (q[:, 5] == 5) & (r < 24) & (q[:, 4] < 9000)
        for t in np.arange(31.4, 38.4, .05): (ex, ey, _), *_x = film.camera(t); yr = film.year(t); dx, dy = q[:, 0] - ex, q[:, 1] - ey; d = np.hypot(dx, dy); me = np.hypot(ex, ey); an = np.degrees(np.arccos(np.clip(-(dx * ex + dy * ey) / (d * me + 1e-6), -1, 1))); h = q[:, 2] * growth(False, np.maximum(yr - q[:, 3], 0)); q[w & (yr > q[:, 3]) & (yr < q[:, 4]) & (h > .6) & ((d < 3.4 + .14 * h) | (an < 13 + 6 * (h > 6)) & (d < me)), 4] = -999.
    # the place where the limb of January 2006 comes down stays free of young firs, and so does the view to it
    import green_limb as GL; u = np.radians(GL.ALONG); e0 = GL.LAND; e1 = e0 + 27 * np.array([np.sin(u), np.cos(u)]); (ex, ey, _), *_x = film.camera(34.7)
    for j, q in enumerate(L):
        w = np.clip((q[:, :2] - e0) @ (e1 - e0) / 729., 0, 1); near = np.linalg.norm(q[:, :2] - e0 - w[:, None] * (e1 - e0), axis=1) < 5.; tri = [np.array([ex, ey]), e0 - [1.5, -3.], e0 + .62 * (e1 - e0)]; c = [(tri[(i + 1) % 3][0] - tri[i][0]) * (q[:, 1] - tri[i][1]) - (tri[(i + 1) % 3][1] - tri[i][1]) * (q[:, 0] - tri[i][0]) for i in range(3)]; inside = (np.sign(c[0]) == np.sign(c[1])) & (np.sign(c[1]) == np.sign(c[2])); q[(near | inside) & (q[:, 5] == 5) & (q[:, 4] < 9000) & (q[:, 4] > 1995), 4] = 1978.5 + 4 * ((q[(near | inside) & (q[:, 5] == 5) & (q[:, 4] < 9000) & (q[:, 4] > 1995), 0] * 7.7) % 1)
    A = np.concatenate(L); A = A[A[:, 4] > -900]; import green_fork as K; seg = K.F[:2] - K.N[:2]; w = np.clip(((A[:, :2] - K.N[:2]) @ seg) / (seg @ seg), 0, 1); A = A[(np.linalg.norm(A[:, :2] - K.N[:2] - w[:, None] * seg, axis=1) > 5.) | (A[:, 3] > 840) | (A[:, 4] < 250) & (np.hypot(A[:, 0], A[:, 1]) < 12)]; s = np.random.default_rng(3); _all = dict(x=A[:, 0], y=A[:, 1], top=A[:, 2], born=A[:, 3], end=A[:, 4], kind=A[:, 5].astype(int), r=A[:, 6], spin=s.uniform(0, 6.283, len(A)), rnd=s.random(len(A)), falldir=np.arctan2(A[:, 1], A[:, 0]) + s.uniform(-.85, .85, len(A)), giant=A[:, 7].astype(int), cap=A[:, 8]); _all['rnd'][(_all['kind'] == 5) & (np.min(np.hypot(_all['x'][:, None] - _named[None, :, 0], _all['y'][:, None] - _named[None, :, 1]), 1) < .01)] = .93; w = _in_the_way(_all) & (_all['end'] > 9000) & (_all['kind'] < 6); w &= _all['born'] < 1916; hh = np.minimum(_all['top'] * growth(False, 2022 - _all['born']), _all['cap']); _all['born'][w] = 1916.; _all['cap'][w] = hh[w]; _all['top'][w] = hh[w] / growth(False, 106.); _all['spin'][_all['kind'] == 9] = 0.; keep = ~_in_the_way(_all); print('taken out of the camera\'s way', int((~keep).sum()), 'of them real trees of today', [(round(float(A[i, 0]), 1), round(float(A[i, 1]), 1), round(float(A[i, 2]))) for i in np.where(~keep & (A[:, 4] > 9000))[0]]); _all = {k: v[keep] for k, v in _all.items()}; _as_before(_all); _storm(_all); _fall_clear(_all); Y = saplings(); print('young firs of today', len(Y['x'])); _all = {k: np.concatenate([v, Y[k].astype(v.dtype)]) for k, v in _all.items()}; Y = slope(); print('young trees on the slope behind', len(Y['x'])); _all = {k: np.concatenate([v, Y[k].astype(v.dtype)]) for k, v in _all.items()}; _low_trees(); Y = skirt(); print('young trees at the edge of the meadow', len(Y['x'])); _all = {k: np.concatenate([v, Y[k].astype(v.dtype)]) for k, v in _all.items()}; return _all


def saplings():
    """young white firs of today, half a metre to three metres, in loose groups on both sides of the tree and behind it. Rows as in trees(); they came up between 1990 and 2010 and stay small in the shade"""
    import green_floor as FL
    g = np.random.default_rng(613); T = _all; q = (T['end'] > 9000) & (T['cap'] > 3); X, Y, W = T['x'][q], T['y'][q], np.where(T['kind'][q] >= 6, 3.0, .5); C = np.array([film.camera(t)[0] for t in np.arange(26., 45., .1)]); L = []; here = [(236, 20), (251, 25), (268, 18.5), (285, 27), (304, 21), (322, 31), (340, 24), (121, 22), (136, 28), (101, 31), (62, 24)]          # these stand where the last picture sees the floor
    for j in range(400):
        if len(L) >= 104: break
        a, r = here[j] if j < len(here) else (g.uniform(0, 360), np.sqrt(g.uniform(19 ** 2, 60 ** 2))); cx, cy = np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r; big_ = g.uniform(.5, 1.)
        for _ in range(int(g.integers(3, 10))):
            x, y = cx + g.normal(0, 1.9), cy + g.normal(0, 1.9); h = np.clip(big_ * 3.1 * g.uniform(.25, 1.) ** .8, .5, 3.1); h = h if not 1.78 < h < 2.14 else (1.72 if h < 1.95 else 2.2); a1, r1 = np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y)
            if r1 < FL.outer_r(a1) + 1.8 or (_da(a1, 182.5) < 37 and r1 < 78 and g.random() < .96) or np.min(np.hypot(X - x, Y - y) - W) < .9 or (L and min(np.hypot(x - p[0], y - p[1]) for p in L) < .45 + .16 * h): continue
            if (np.hypot(C[:, 0] - x, C[:, 1] - y) + 1.5 * np.maximum(C[:, 2] - h, 0)).min() < 4.5: continue
            w = np.clip(1 - (x * C[:, 0] + y * C[:, 1]) / (C[:, 0] ** 2 + C[:, 1] ** 2), 0, 1); k = w < .97
            if k.any() and np.hypot(x - C[k, 0] * (1 - w[k]), y - C[k, 1] * (1 - w[k])).min() < 5.5: continue          # never between the lens and the stem
            b = g.uniform(1990, 2010); L.append((x, y, h / growth(False, 2023.5 - b), b, 9999., 5, .2 * h, -1., h))
    A = np.array(L); n = len(A); return dict(x=A[:, 0], y=A[:, 1], top=A[:, 2], born=A[:, 3], end=A[:, 4], kind=A[:, 5].astype(int), r=A[:, 6], spin=g.uniform(0, 6.283, n), rnd=np.full(n, .93), falldir=np.zeros(n), giant=A[:, 7].astype(int), cap=A[:, 8])



def slope(n=430):
    """the young forest on the slope behind the tree (as seen from the south), 25 to 125 m away: firs, a few cedars and sequoias of 2 to 15 m in groups. They came up after the fires stopped, between 1916 and 1990, and stay small in the shade; from the meadow no bare ground shows between the big stems"""
    import green_floor as FL, green_limb as GL
    g = np.random.default_rng(5150); T = _all; q = (T['end'] > 9000) & (T['cap'] > 3); X, Y, big = T['x'][q], T['y'][q], T['kind'][q] >= 6; H = np.minimum(T['top'][q] * growth(big, 2022 - T['born'][q]), T['cap'][q]); W = np.where(big, 3.6, .9 + .02 * H); C = np.array([film.camera(t)[0] for t in np.arange(31.5, 45., .1)]); u = np.radians(GL.ALONG); e0 = np.asarray(GL.LAND, float); eu = np.array([np.sin(u), np.cos(u)]); L = []; P = np.zeros((0, 3))
    for _ in range(6000):
        if len(L) >= n: break
        a = (g.normal(0, 34) if g.random() < .8 else g.uniform(-75, 105)) % 360; r = g.uniform(25, 125); cx, cy = np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r; tall = g.uniform(.45, 1.); seq = g.random() < .28; b0 = g.uniform(1916, 1985)
        for _ in range(int(g.integers(2, 8))):
            x, y = cx + g.normal(0, 2.6), cy + g.normal(0, 2.6); a1, r1 = np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y); h = 2 + (13. if r1 > 42 else 7.) * tall * g.random() ** 1.15
            if not 24 < r1 < 128 or _da(a1, 15) > 95 or (_da(a1, film.PHOTO_AZ) < CLEAR[0] + 2 and r1 < CLEAR[2] + 2) or r1 < FL.outer_r(a1) + 2.5: continue
            if np.min(np.hypot(X - x, Y - y) - W) < .10 * h or (len(P) and np.min(np.hypot(P[:, 0] - x, P[:, 1] - y) - .10 * (P[:, 2] + h)) < .3) or np.hypot(C[:, 0] - x, C[:, 1] - y).min() < 5 + .2 * h: continue
            w = np.clip((np.array([x, y]) - e0) @ eu, 0, 27)
            if np.linalg.norm(np.array([x, y]) - e0 - w * eu) < 5 + .15 * h: continue
            b = np.clip(b0 + g.normal(0, 8), 1916, 1996); s_ = bool(seq and h > 2.5 and g.random() < .8); L.append((x, y, h / float(growth(s_, 2023.5 - b)), b, 9999., 6 if s_ else 5, .1 * h, -1., h)); P = np.concatenate([P, [[x, y, h]]])
    A = np.array(L); n = len(A); return dict(x=A[:, 0], y=A[:, 1], top=A[:, 2], born=A[:, 3], end=A[:, 4], kind=A[:, 5].astype(int), r=A[:, 6], spin=g.uniform(0, 6.283, n), rnd=g.random(n), falldir=np.zeros(n), giant=A[:, 7].astype(int), cap=A[:, 8])


LOW = .17                                                                                   # crown radius of a tree that is green to the ground, as a share of its height (up to 27 m, taller ones are slimmer)
def low_wide(h): return np.minimum(1, (27. / np.maximum(h, 1.)) ** .6)


def _free_of(x, y, h, born=None, seq=False, t0=15., slim=1.):
    """True where a tree that is green to the ground neither touches the camera nor stands between the lens and the stem of our tree. h = its height today"""
    ok = np.ones(len(x), bool); C = np.array([film.camera(t)[0] for t in np.arange(4.6, 45., .1)]); Tm = np.arange(4.6, 45., .1); top = h / np.maximum(growth(seq, 2022 - (born if born is not None else 1900.)), .02)
    for (ex, ey, ez), t in zip(C, Tm):
        yr = film.year(t); hh = h if born is None else np.minimum(h, top * growth(seq, np.maximum(yr - born, 0))); R = LOW * slim * hh * low_wide(hh); d = np.hypot(x - ex, y - ey); up = np.clip(1.08 - ez / np.maximum(hh, .1), 0, 1); ok &= (d > R * np.minimum(1, 1.6 * up) + 1.3) | (up <= 0)
        if t > t0: L2 = ex * ex + ey * ey; w = 1 - (x * ex + y * ey) / L2; side = np.abs(x * ey - y * ex) / np.sqrt(L2); ok &= ~((w > .02) & (w < 1) & (side < R + 5.2) & (hh > 1.2))
    return ok


END = film.camera(43.9)[0]          # tall trees near the last lens keep their real shape: the young model enlarged twice looks coarse there
def _low_trees():
    """the trees of today on the meadow side, up to 75 m away, are green to the ground as in the photographs of 2009 and 2013: they stand in full light. Two sugar pines whose bare poles stood beside the stem become what the photograph shows there: a fir of 42 m on the left and a slim young sequoia of 27 m on the right, with another one beside it"""
    T = _all; a, r = _azr(T['x'], T['y']); now = T['end'] > 9000; T['low'] = np.zeros(len(a), bool)
    for x0, y0, k, h, b in ((-17.2, -14.2, 5, 42., 1782.), (9.8, 15.2, 6, 27., 1921.), (23.2, 3.2, 6, 28., 1990.)):
        i = np.argmin(np.hypot(T['x'] - x0, T['y'] - y0) + 99. * ~now); assert np.hypot(T['x'][i] - x0, T['y'][i] - y0) < 1.; T['kind'][i] = k; T['born'][i] = b; T['cap'][i] = h; T['top'][i] = h / float(growth(k >= 6, 2022. - b)); T['low'][i] = k == 5
    h = np.minimum(T['top'] * growth(False, 2022 - T['born']), T['cap']); q = np.where(now & (T['kind'] < 6) & (_da(a, 181) < 103) & (r < 75) & (h > 14) & ((h < 27) | (np.hypot(T['x'] - END[0], T['y'] - END[1]) > 50)))[0]; f = _free_of(T['x'][q], T['y'][q], h[q], T['born'][q]); T['low'][q[f]] = True; print('green to the ground:', int(T['low'].sum()), 'left as they are:', [(round(float(T['x'][i]), 1), round(float(T['y'][i]), 1), round(float(h[i]))) for i in q[~f]])


def skirt(n=70):
    """young firs and sequoias of 5 to 17 m at the edge of the meadow, left and right of the open view: they close the dark gaps between the big stems from the grass up. Rows as in trees()"""
    import green_floor as FL, green_limb as GL
    g = np.random.default_rng(909); T = _all; q = (T['end'] > 9000) & (T['cap'] > 3); X, Y, big = T['x'][q], T['y'][q], T['kind'][q] >= 6; H = np.minimum(T['top'][q] * growth(big, 2022 - T['born'][q]), T['cap'][q]); W = np.where(big, 3.4, .9 + .02 * H); u = np.radians(GL.ALONG); e0 = np.asarray(GL.LAND, float); eu = np.array([np.sin(u), np.cos(u)]); L = []; P = np.zeros((0, 3))
    for _ in range(5000):
        if len(L) >= n: break
        left = g.random() < .55; a = g.uniform(222, 288) if left else g.uniform(72, 138); r = g.uniform(21, 66); cx, cy = np.sin(np.radians(a)) * r, np.cos(np.radians(a)) * r; tall = g.uniform(.5, 1.); seq = g.random() < (.15 if left else .5); b0 = g.uniform(1916, 1975)
        for _ in range(int(g.integers(2, 6))):
            x, y = cx + g.normal(0, 2.8), cy + g.normal(0, 2.8); a1, r1 = np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y); h = 5 + 12. * tall * g.random()
            if r1 < 20 or _da(a1, 181) < 36 or (_da(a1, film.PHOTO_AZ) < CLEAR[0] + 2 and r1 < CLEAR[2] + 2) or r1 < FL.outer_r(a1) + 2.5: continue
            if np.min(np.hypot(X - x, Y - y) - W) < .08 * h or (len(P) and np.min(np.hypot(P[:, 0] - x, P[:, 1] - y) - .10 * (P[:, 2] + h)) < .2): continue
            w = np.clip((np.array([x, y]) - e0) @ eu, 0, 27)
            if np.linalg.norm(np.array([x, y]) - e0 - w * eu) < 5 + .15 * h: continue
            b = float(np.clip(b0 + g.normal(0, 8), 1916, 1990)); s_ = bool(seq and g.random() < .8)
            if not _free_of(np.array([x]), np.array([y]), np.array([h + 0.]), np.array([b]), s_)[0]: continue
            L.append((x, y, h / float(growth(s_, 2023.5 - b)), b, 9999., 6 if s_ else 5, .1 * h, -1., h)); P = np.concatenate([P, [[x, y, h]]])
    A = np.array(L); n = len(A); return dict(x=A[:, 0], y=A[:, 1], top=A[:, 2], born=A[:, 3], end=A[:, 4], kind=A[:, 5].astype(int), r=A[:, 6], spin=g.uniform(0, 6.283, n), rnd=g.random(n), falldir=np.zeros(n), giant=A[:, 7].astype(int), cap=A[:, 8], low=np.ones(n, bool))


_gh = None
def giant_heights():
    global _gh
    if _gh is None: d = np.load(SHARE + '/forest_today.npz'); _gh = np.full(NG, 80.); q = d['giant'] >= 0; _gh[d['giant'][q]] = d['h'][q]
    return _gh


STEPS = dict(youngfir=[1.9, 4.2, 7.7, 12.2, 18.2, 27.], youngseq=[3.6, 10.5, 25., 58.])          # heights at which a growing tree changes to the next model
LOG = 1.6                                                                                   # seconds a fallen tree takes to rot away in the film


def _models(k, h, top, rnd, giant, low=None, lb=.86):
    """a tree keeps its model for life and changes smoothly: (kind, model, share 0..1) for now and the next one"""
    n = len(k); fir = (k <= 5); seq = (k == 6) | (k == 7) | (k == 9); H = {j: np.array(MODELS[m], float) for j, m in enumerate(KINDS[:9])}; ak = np.where(k == 5, 0, k); ak = np.where(k == 6, 7, ak); am = np.zeros(n, int)
    for j in range(9):
        q = ak == j
        if q.any(): am[q] = (np.abs(np.log(np.maximum(top[q], 1)[:, None] / H[j][None])) + .30 * ((rnd[q][:, None] * 97.13 * (1 + np.arange(len(H[j])))[None]) % 1)).argmin(1)
    am = np.where(k == 9, giant, am); K1, M1, K2, M2, W = ak.copy(), am.copy(), ak.copy(), am.copy(), np.ones(n)
    for q0, name, jy in ((fir, 'youngfir', 5), (seq, 'youngseq', 6)):
        st = np.array(STEPS[name]); f = h / (.90 + .22 * rnd); stp = np.searchsorted(st, f); q = q0 & (stp < len(st)); K1[q], M1[q] = jy, stp[q]
        lo = np.clip(stp, 0, len(st) - 1); w = np.clip((f / st[lo] - lb) / (1 - lb), 0, 1); q = q0 & (stp < len(st)) & (w > 0); W[q] = 1 - w[q]; last = lo == len(st) - 1; K2[q] = np.where(last, ak, jy)[q]; M2[q] = np.where(last, am, lo + 1)[q]
        if jy == 5 and low is not None: q = q0 & low & (f > lb * st[-1]); K1[q], M1[q], W[q] = 5, len(st) - 1, 1.          # green to the ground for life: never changes to the tall model with the bare stem
    return K1, M1, K2, M2, W


FILM_NEAR = 26.; KEEP = ((-99., 4.4), (21., 32.))                    # stretches of the film that are drawn already (23 December, 23:03): there everything stays as it was
def _kept(t):
    """1 inside the stretches that stay as they are, 0 elsewhere, with a soft passage of .6 s; stills without a film second: 1"""
    return 1. if t is None else float(max(smooth(a - .6, a, t) * (1 - smooth(b, b + .6, t)) for a, b in KEEP))


def _hard(t):
    """how abruptly a growing tree changes its model: 1 as before, 0 softly over a long stretch of its growth. From 38 s on, when nothing grows any more, 1 again: otherwise trees of today would stand there as two models at once"""
    return 1. if t is None else max(_kept(t), float(smooth(35., 38., t)))


def _seen(P, h, w, cam, edge=40.):
    """P = points along the stems (9, n, 3), h height, w half width in metres -> in the picture (1280 x 720, with an edge) and higher than 3 % of it; share of the picture in per cent"""
    e, yaw, pit, lens = cam; a, b = np.radians(yaw), np.radians(pit); fw = np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)]); ri = np.array([np.cos(a), -np.sin(a), 0]); up = np.cross(ri, fw); f = lens / 36. * 1280; Q = P - np.asarray(e, float); z = Q @ fw; zz = np.maximum(z, .3); u, v, half = 640 + f * (Q @ ri) / zz, 360 - f * (Q @ up) / zz, f * w / zz
    on = (z > .3) & (u + half > -edge) & (u - half < 1280 + edge) & (v > -edge) & (v < 720 + edge); d = np.maximum(np.linalg.norm(Q, axis=2).min(0), .5); px = f * h / d; seen = on.any(0) & (px > 21.6)
    n = np.maximum(on.sum(0), 1); m = lambda A: (A * on).sum(0) / n; hf = f * w / np.maximum(d, 1.); return seen, np.where(seen, np.clip(np.minimum(m(u) + hf, 1280) - np.maximum(m(u) - hf, 0), 0, 1280) * np.minimum(px, 720) / 9216., 0.)


def _early(X, t): return X['h'] * np.where(X['slow'], X['base'] + (1 - X['base']) * np.clip((t - X['at']) / np.maximum(X['to'] - X['at'], .01), 0, 1) ** 1.2, 1.)


_tab = None
def _table():
    """worked out once from the camera's path: (1) which trees are drawn fine (share 0..1 per picture; a tree keeps one version as long as it is in the picture), (2) at, to, h: trees that would shoot up in view stand there earlier, from a moment on when they are outside the picture"""
    global _tab
    if _tab is not None: return _tab
    T = trees(); N = len(T['x']); S = 4.4 + np.arange(int(round(40.6 * 30)) + 1) / 30; S = S[S < 45.]; n = len(S); cams = [film.camera(t) for t in S]; E = np.array([c[0] for c in cams], float); yr = np.array([film.year(t) for t in S]); seq = (T['kind'] >= 6) & (T['kind'] != 8); D2 = np.full(N, 1e9)
    for e in E[::6]: D2 = np.minimum(D2, (T['x'] - e[0]) ** 2 + (T['y'] - e[1]) ** 2)
    C = np.where((D2 < 92. ** 2) & (T['end'] > yr[0]))[0]; x, y, sq = T['x'][C], T['y'][C], seq[C]; z = early_ground(x, y, 2020.); W = np.array([WIDE[k] for k in KINDS])[T['kind'][C]]; te = np.interp(T['end'], film.YEAR[:, 1], film.YEAR[:, 0])[C]; he = np.minimum(T['top'] * growth(seq, np.maximum(T['end'] - T['born'], 0)), T['cap'])[C]; D = np.where(T['end'][C] == 1914.4, .75, 1. + 1.9 * np.sqrt(np.maximum(he, .5) / 40.)); fd = T['falldir'][C]; line = np.linspace(0, 1, 9)
    adult = np.where(T['kind'][C] == 9, FILM_NEAR, np.where(sq, 2.5 * FILM_NEAR, FILM_NEAR)); see = np.zeros((len(C), n), bool); wa, wb = see.copy(), see.copy(); H = np.zeros((len(C), n), np.float32); area = H.copy()
    def run(X=None):
        c = np.arange(len(C)) if X is None else np.flatnonzero(X['at'][C] < 900); q = C[c]; x_, y_, z_, fd_, sq_, te_, he_, D_, W_, ad = x[c], y[c], z[c], fd[c], sq[c], te[c], he[c], D[c], W[c], adult[c]; born, end = T['born'][q], T['end'][q]
        for j, t in enumerate(S):
            h = np.minimum(T['top'][q] * growth(sq_, np.maximum(yr[j] - born, 0)), T['cap'][q]); dt = t - te_; fl = (dt > 0) & (dt < D_ + LOG) & (end < 9000) & (end - born > .3); h = np.where(fl, he_, h); up = (yr[j] - born > .3) & (yr[j] < end) | fl
            if X is not None: pre = (t >= X['at'][q]) & (t < X['to'][q]) & ~fl; h = np.where(pre, np.maximum(h * up, _early(X, t)[q]), h); up |= pre
            up &= h > .15; d = np.sqrt((x_ - E[j, 0]) ** 2 + (y_ - E[j, 1]) ** 2 + np.maximum(E[j, 2] - z_ - h, 0) ** 2); a = np.where(fl, np.clip(dt / D_, 0, 1) ** 2.8, 0.) * 1.53; u = line[:, None] * h; P = np.stack([x_ + u * np.sin(a) * np.cos(fd_), y_ + u * np.sin(a) * np.sin(fd_), z_ + u * np.cos(a)], 2)
            s_, ar = _seen(P, h, W_ * h, cams[j]); see[c, j] = s_ & up; area[c, j] = ar * up; H[c, j] = h * (up & ~fl); wa[c, j] = up & sq_ & (d < .3 * FILM_NEAR); wb[c, j] = up & (d < (np.where(T['kind'][q] == 9, 2.5 * FILM_NEAR, ad) if t > KEEP[1][1] else ad))          # the real giants show their fine leaves up to 65 m after 32 s: in the last view the light ones look like willow leaves
    run()
    held = (S <= KEEP[0][1] + 1e-6) | ((S >= KEEP[1][0] - 1e-6) & (S <= KEEP[1][1] + 1e-6))
    # trees that shoot up in view
    X = dict(at=np.full(N, 999.), to=np.full(N, -1.), h=np.zeros(N), slow=np.zeros(N, bool), base=np.zeros(N)); L = []; fast = (np.diff(np.log(np.maximum(H, .3)), axis=1) > .045) & (H[:, 1:] > 1.) & (H[:, :-1] > .15) & ~held[1:] & (S[1:] > 14.) & (area[:, 1:] > 4.)
    for i in np.where(fast.any(1) & (T['kind'][C] != 9))[0]:
        j1 = int(np.flatnonzero(fast[i])[-1]) + 1; j2 = j1 + 9 if S[min(j1 + 9, n - 1)] < KEEP[1][0] or S[j1] > KEEP[1][1] else int(np.argmin(np.abs(S - KEEP[1][0]))); j2 = min(j2, n - 1); j2 = j1 + int(np.flatnonzero(H[i, j1:j2 + 1] > 0)[-1]); hr = float(H[i, j2]); w = W[i] * hr; ok = np.zeros(j2, bool)
        P = np.array([x[i], y[i], z[i]]) + line[:, None] * np.array([0, 0, hr]); out_ = np.array([not _seen(P[:, None], np.array([hr]), np.array([w]), cams[j])[0][0] for j in range(j2)]); d = np.hypot(E[:j2, 0] - x[i], E[:j2, 1] - y[i]); rel = (E[:j2, 2] - z[i]) / hr; free = d > np.where(rel > 1.02, 0, np.where(rel < .25, .03 * hr, np.minimum(1.25, 2.6 * (1.03 - rel)) * w)) + 1.2
        L2 = E[:j2, 0] ** 2 + E[:j2, 1] ** 2; q = 1 - (x[i] * E[:j2, 0] + y[i] * E[:j2, 1]) / L2; free &= ~((q > .02) & (q < 1) & (np.abs(x[i] * E[:j2, 1] - y[i] * E[:j2, 0]) / np.sqrt(L2) < w + 4.5)); gone = np.flatnonzero(~free); first = gone[-1] + 1 if len(gone) else 0; c = np.flatnonzero(out_[first:]) + first; c = c[(S[c] > 5.) & ~held[c]]; c = c[S[c] > 32.] if S[j2] > KEEP[1][1] else c
        slow = not len(c); at = float(S[c[-1]]) if len(c) else max(float(S[first]), float(S[j2]) - 2.4, 4.5 if S[j2] < 22 else 32.); m = C[i]
        if slow and S[j2] - at < .7: L.append((round(float(S[j1]), 2), KINDS[T['kind'][m]], round(float(x[i]), 1), round(float(y[i]), 1), 'stays, no room')); continue
        X['at'][m], X['to'][m], X['h'][m], X['slow'][m] = at, float(S[j2]), hr, slow; L.append((round(float(S[j1]), 2), KINDS[T['kind'][m]], round(float(x[i]), 1), round(float(y[i]), 1), f'{hr:.0f} m', 'grows from' if slow else 'stands from', round(at, 2)))
    i = int(np.argmin(np.hypot(x + 5.8, y - 7.2) + 99. * (T['end'][C] != 1978))); m = C[i]; j = int(np.argmin(np.abs(S - KEEP[1][0])))          # the white fir beside our tree: at 16.0 s its place lies exactly behind our stem, there it begins as a tree of half its height, and it grows on until 21 s
    if np.hypot(x[i] + 5.8, y[i] - 7.2) < .5: X['at'][m], X['to'][m], X['h'][m], X['slow'][m], X['base'][m] = 16.0, KEEP[1][0], float(H[i, j]), True, .5
    run(X)
    wa[:, S <= KEEP[0][1] + 1e-6] = False; wb[:, S <= KEEP[0][1] + 1e-6] = False; R = 45; ramp = np.linspace(0, 1, R + 2)[1:-1]; out = []
    for want in (wa, wb):
        sh = want.astype(np.float32)
        for i in np.where(want.any(1))[0]:
            g = see[i]; b = np.flatnonzero(np.diff(np.concatenate([[0], g.astype(np.int8), [0]])))          # the stretches in which it is in the picture
            for a0, a1 in zip(b[::2], b[1::2]):
                w = want[i, a0:a1]; k = held[a0:a1] & ~(FIRS2 & (S[a0:a1] > 14.) & (H[i, int(np.argmin(np.abs(S - 31.5)))] < 10.))          # firs2=1 is only for the final, where 21 to 32 s is drawn anew: the small trees of 1913 keep one version as long as one sees them (fir 2983 at the left edge jumped at 31.47 s)
                if not (w.any() and not w.all()): continue
                f = np.flatnonzero(k); v = np.full(a1 - a0, 1., np.float32)
                if len(f):          # part of it is drawn already: the rest follows, if need be in a slow passage from one version to the other
                    p, q = f[0], f[-1]; v[p:q + 1] = w[p:q + 1]; v[:p] = 1. if w[:p].any() else w[p]; v[q + 1:] = 1. if w[q + 1:].any() else w[q]
                    if p and v[p - 1] != w[p]: m = min(p, R); v[p - m:p] = ramp[::-1][-m:]
                    if q + 1 < len(v) and v[q + 1] != w[q]: m = min(len(v) - q - 1, R); v[q + 1:q + 1 + m] = ramp[:m]
                sh[i, a0:a1] = np.where(k, w, v)
        out.append((sh * 255 + .5).astype(np.uint8))
    row = np.full(N, -1); row[C] = np.arange(len(C)); print('trees that would shoot up in view:', len(L), 'left as they are:', [q[:4] for q in L if q[4] == 'stays, no room'], flush=True); _tab = dict(X, S=S, row=row, young=out[0], old=out[1]); return _tab


def _share(F, t):
    """share of the fine version for every tree of F in the film second t"""
    X = _table(); j = int(np.clip(round((t - X['S'][0]) * 30), 0, len(X['S']) - 1)); i = np.where(F['id'] < 10 ** 6, F['id'], 0); r_ = np.where(F['id'] < 10 ** 6, X['row'][i], -1); return np.where(r_ < 0, 0., np.where(F['kind'] == 6, X['young'][r_, j], X['old'][r_, j]) / 255.)


GROW = (18.8, 21.3)          # 450 years go by between 19.8 and 20.6 s: every fir shot up 4 to 5 m a picture. The trees that stay take the whole stretch from the camp of 1400 to the cattle for it
_begin = {}
def _soft(t, T, X, own, h, up, wide, fl, seq):
    """trees that stand there from one picture to the next. The table above lets them in while nobody sees their place, but it reckons with the camera of the first film, not with the steady one: in the final they came in full view (18.07, 19.33, 35.3 s ...)"""
    at = X['at']; q = ~X['slow'] & ~fl
    for a, b, c in ((14.0, 18.1, 1.1), (32.05, 32.35, .85)):          # those that come in this stretch take c seconds
        if not a - .1 < t < b + c + .1: continue
        i = np.flatnonzero(q & (at >= a) & (at <= b) & (t >= at) & (t < at + c))
        for k in i:
            k = int(k)
            if k in (9845, 11226): continue
            if k not in _begin: ya = film.year(float(at[k]) - 1 / 60) - T['born'][k]; _begin[k] = float(min(T['top'][k] * growth(seq[k:k + 1], np.array([max(ya, 0.)]))[0], T['cap'][k])) if ya > .3 else 0.
            w = float(smooth(at[k], at[k] + c, t))
            if _begin[k] > 1.: h[k] = _begin[k] * (1 - w) + h[k] * w          # it stands there already as a small one and grows
            else: wide[k] *= max(.04, w)                                      # its branches spread out from the stem
    for k, a, b in ((9845, 15.7, 18.3), (11226, 18.7, 20.5)):          # two firs on the left, one beside the dead giant: they shot up from nothing to 50 m in a third of a second (20.3 and 23.1 s)
        if a <= t < b: h[k] = float(min(T['top'][k] * growth(seq[k:k + 1], np.array([film.year(b) - T['born'][k]]))[0], T['cap'][k])) * ((t - a) / (b - a)) ** 1.25; up[k] = True
    return h, up, wide


def forest(year, t=None, radius=330.):
    """the trees that stand in that year. fall: 0 upright .. 1 on the ground (only with the film second t). A tree between two models comes twice, one thin, one full (field wide)"""
    T = trees(); tau = year - T['born']; seq = (T['kind'] >= 6) & (T['kind'] != 8); top = T['top']
    if t is not None and film.HOLD and GROW[0] < t < GROW[1]: X = _table(); y0, y1 = film.year(GROW[0]), film.year(GROW[1]); q = (T['end'] > y1) & ~((X['at'] < 900) & (X['to'] > GROW[0] - .1)); tau = np.where(q, y0 + (y1 - y0) * float(smooth(*GROW, t)) - T['born'], tau)
    h = np.minimum(top * growth(seq, np.maximum(tau, 0)), T['cap']); fall = np.zeros(len(h)); wide = np.ones(len(h)); sink = np.zeros(len(h)); kp = _hard(t); cc = .04 + .26 * kp; up = (tau > .3) & (year < T['end'])
    if t is not None:
        te = np.interp(T['end'], film.YEAR[:, 1], film.YEAR[:, 0]); dt = t - te; he = np.minimum(top * growth(seq, np.maximum(T['end'] - T['born'], 0)), T['cap']); quick = T['end'] == 1914.4; D = np.where(quick, .75, 1.0 + 1.9 * np.sqrt(np.maximum(he, .5) / 40.)); dt = np.where((te <= film.HOLD0) & (te + D > film.HOLD0), film.real(t) - film.real0(te), dt) if film.HOLD else dt; lg = np.where(quick, .7, LOG); fl = (dt > 0) & (dt < D + lg) & (T['end'] - T['born'] > .3) & (T['end'] < 9000); q = np.clip(dt / D, 0, 1); fall = np.where(fl, q ** 2.8, 0.); h = np.where(fl, he, h); up |= fl; rot = smooth(0, 1, (dt - D) / lg); first = te + D < KEEP[0][1]; as_drawn = first | (te + D < KEEP[1][1]) & (te + D + lg > KEEP[1][0]); b = np.where(first, KEEP[0][1], KEEP[1][1]); last = np.where(t > b, smooth(0, 1, (t - b) / np.maximum(te + D + lg - b, .04)), 0.)
        wide = np.where(fl, np.where(as_drawn, (1 - .93 * rot) * (1 - .8 * last), 1 - .985 * rot), 1.); sink = np.where(fl, (he * np.where(seq, .036, .012) + .9) * np.where(as_drawn, last, smooth(.25, 1, rot)), 0.)          # a fallen tree grows thin and goes into the ground; between 21 and 32 s as it was already drawn
        X = _table(); pre = (t >= X['at']) & (t < X['to']) & ~fl; own = h * up; h = np.where(pre, np.maximum(own, _early(X, t)), h); up |= pre
        if film.HOLD: h, up, wide = _soft(t, T, X, own, h, up, wide, fl, seq)
        if film.HOLD and 14.4 < t < 15.8: wide[9877] *= max(.04, float(smooth(14.5, 15.75, t)))          # a fir behind our trunk: its branches spread out from behind it instead of being there at once
    ok = up & (h > .15) & ~((T['kind'] == 6) & (h < 1.5)) & (np.hypot(T['x'], T['y']) < radius); i = np.where(ok)[0]; h = h[i]; r = T['rnd'][i]; full = np.minimum(top[i] * growth(seq[i], np.minimum(T['end'][i], 2026.) - T['born'][i]), T['cap'][i]); K1, M1, K2, M2, W = _models(T['kind'][i], h, full, r, T['giant'][i], T['low'][i], .70 + .16 * kp); two = W < 1; j = np.concatenate([np.arange(len(i)), np.where(two)[0]]); k = np.concatenate([K1, K2[two]]); m = np.concatenate([M1, M2[two]]); bow = lambda v: cc + (1 - cc) * (kp * np.sqrt(np.clip(v, 0, 1)) + (1 - kp) * np.clip(2 * v, 0, 1)); w = np.concatenate([np.where(two, bow(W), 1.), bow(1 - W[two])]); mh = np.zeros(len(k))
    for n in range(9): q = k == n; mh[q] = np.array(MODELS[KINDS[n]], float)[m[q]]
    q = k == 9; mh[q] = giant_heights()[m[q]]; h = h[j]; i = i[j]
    w = w * np.where(T['low'][i] & (k == 5), low_wide(h), 1.)
    return dict(x=T['x'][i], y=T['y'][i], h=h, kind=k, model=m, scale=h / np.maximum(mh, .1), wide=w * wide[i], spin=T['spin'][i], fall=fall[i], falldir=T['falldir'][i], rnd=T['rnd'][i], r=T['r'][i], id=i, sink=sink[i])


def beyond(r0=320., r1=1500., spacing=11., seed=5):
    """forest outside the scan, all light models. Always worked out for the same large ring and then cut at r1, so that a tree keeps its place and number whatever r1 is: r1 may change from picture to picture"""
    global _beyond
    full = 1500. if r1 > 1400 else 1400.; K = (r0, full, spacing, seed)
    if K not in _beyond: _beyond[K] = _ring(*K)
    A = _beyond[K]; q = np.hypot(A['x'], A['y']) < r1; return {k: v[q] for k, v in A.items()}


NEW = 'tip2=1' in __import__('sys').argv          # the forest beyond 320 m as the second version of still 2 has it (far_trees). Off: everything as it was
_up = {}
def _ease(t): return 1. if t is None else float(smooth(5.9, 7.4, t))


def far_trees(F, z, t):
    """trees of the far ring (numbers from 10^6 on). 1. Between 900 and 1500 m the far surface (land.far) lies some 30 m above the laser scan on which they stand, only their tips looked out of a smooth green slope: they now stand on what one sees.
    2. The light old sequoias all had one build and stood out: darker, every one with its own width and height. Both come softly from 5.9 to 7.4 s (behind the near trees; they are in the middle of growing then). -> z, scale, wide, tint"""
    w = _ease(t); sc, wi, ti = F['scale'], F['wide'], (F['rnd'] - .5) * .8; q = F['id'] >= 10 ** 6
    if w <= 0 or not q.any(): return z, sc, wi, ti
    import land; i = np.where(q)[0]; i = i[np.hypot(F['x'][i], F['y'][i]) > 895.]; key = (np.round(F['x'][i] * 20).astype(np.int64) * 200003 + np.round(F['y'][i] * 20).astype(np.int64)).tolist(); new = np.array([n not in _up for n in key], bool)
    if new.any():
        j = i[new]; up = np.maximum(land.far_at(F['x'][j], F['y'][j])[0] - ground(F['x'][j], F['y'][j]) - .8, 0.)
        _up.update(zip([n for n, v in zip(key, new) if v], up.tolist()))
    z = z.copy(); z[i] += w * np.array([_up[n] for n in key]); k = q & (F['kind'] == 7); r = F['rnd'][k]; a, b, c = [(r * m) % 1. for m in (17.3, 41.9, 73.1)]; sc, wi = sc.copy(), wi.copy(); sc[k] *= 1 + w * (.74 + .42 * a - 1); wi[k] *= 1 + w * (.72 + .75 * b - 1); ti[k] += w * ((-.95 + .55 * c) - ti[k]); return z, sc, wi, ti


_woods = {}
def far_woods(t):
    """the same for the old sequoias of land.woods beyond 1400 m"""
    import bpy; o = bpy.data.objects.get('lead_woods'); w = _ease(t)
    if o is None or _woods.get('w') == w: return
    A = o.data.attributes; n = len(o.data.vertices)
    if 'k' not in _woods:
        i = np.empty(n, np.int32); A['idx'].data.foreach_get('value', i); s_ = np.empty(n * 3, np.float32); A['scl'].data.foreach_get('vector', s_); t_ = np.empty(n, np.float32); A['tint'].data.foreach_get('value', t_); _woods.update(k=np.isin(i, [NAMES.index(x) for x in NAMES if '_oldseq_' in x]), s=s_.reshape(-1, 3), t=t_)
    k = _woods['k']; g = np.random.default_rng(77).random((int(k.sum()), 3)); s_ = _woods['s'].copy(); t_ = _woods['t'].copy(); f = np.stack([.74 + .42 * g[:, 0]] * 3, 1); f[:, :2] *= (.72 + .75 * g[:, 1])[:, None]; s_[k] *= 1 + w * (f - 1); t_[k] += w * ((-.95 + .55 * g[:, 2]) - t_[k]); A['scl'].data.foreach_set('vector', s_.astype(np.float32).ravel()); A['tint'].data.foreach_set('value', t_.astype(np.float32)); o.data.update(); _woods['w'] = w


_beyond = {}
def _ring(r0, r1, spacing, seed):
    g = np.random.default_rng(seed); m = int(r1 / spacing); gx, gy = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1)); x = (gx.ravel() + g.uniform(-.48, .48, gx.size)) * spacing; y = (gy.ravel() + g.uniform(-.48, .48, gx.size)) * spacing; r = np.hypot(x, y); ok = (r > r0) & (r < r1) & (g.random(len(r)) < .82 - .25 * smooth(600, 1500, r)); x, y = x[ok], y[ok]; n = len(x)
    k = g.choice(9, n, p=[.52, .12, .14, .04, .08, .075, 0, .015, .01]); m = np.zeros(n, int); h = g.uniform(.72, 1.12, n)
    for j, nm in enumerate(KINDS[:9]): q = k == j; m[q] = g.integers(0 if nm != 'youngfir' else 4, len(MODELS[nm]), q.sum())
    return dict(x=x, y=y, h=h * 45, kind=k, model=m, scale=h, wide=np.ones(n), spin=g.uniform(0, 6.283, n), fall=np.zeros(n), falldir=np.zeros(n), rnd=g.random(n), r=np.full(n, 4.), id=np.arange(n) + 10 ** 6, sink=np.zeros(n))


# ------------------------------------------------------------------------------- Blender side
ZF = {'green_youngfir_4': ('green_zfir_1', 1.), 'green_youngfir_5': ('green_zfir_0', 22 / 34.6), 'green_youngfir_3': ('green_zfir_2', 1.), 'green_youngfir_2': ('green_zfir_3', 1.), 'green_youngfir_1': ('green_zfir_4', 1.)}          # new model, and its size (it was built 34.6 m high)
ZH = {'green_zfir_2': 'green_youngfir_3', 'green_zfir_3': 'green_youngfir_2', 'green_zfir_4': 'green_youngfir_1'}          # nearer than 26 m the firs up to 12 m high keep their real needles
_fine = _close = _loose = None
def _blinds():
    """the tall firs behind our tree that are green to the ground were one and the same model: against the bright sky of 1905 to 1932 its storeys looked like a venetian blind. All that never come close to the camera get one of three trees without storeys, by turns from left to right as one sees them in 1905, so no two neighbours carry the same steps. A tree keeps its model through the whole film"""
    X = _table(); T = trees(); N = len(T['x']); v = np.arange(N) % 3; e = film.camera(28.)[0]; ids = []
    for t in (28., 32.3): G = forest(film.year(t), t); d = np.hypot(G['x'] - e[0], G['y'] - e[1]); ids.append(G['id'][(G['kind'] == 5) & (G['model'] == 5) & (d < 150.)])
    i = np.unique(np.concatenate(ids)); a = np.arctan2(T['x'][i] - e[0], T['y'][i] - e[1]); i = i[np.argsort((a - np.radians(film.camera(28.)[1]) + np.pi) % (2 * np.pi))]; v[i] = np.arange(len(i)) % 3
    near = np.zeros(N, bool); q = X['row'] >= 0; near[q] = X['old'].any(1)[X['row'][q]]; near[_fine] = near[_close] = True; near[1276] = True; v[near] = -1; print('tall firs without storeys:', int((v[i] >= 0).sum()), 'of', len(i), flush=True); return v


def firs2(F, idx, scl, sh, t=None):
    """puts the new models in the place of the old ones, all but those of the far ring. A large one that stands within 45 m of the camera in 1913 (five trees) is the fine model through the whole film, so it never changes in view. The higher ones that stand within 10 m of the camera between 33.5 and 37.5 s keep the old model: the new twigs are too coarse for that"""
    global _fine, _close, _loose
    if _fine is None: G = forest(film.year(31.1), 31.1); e = film.camera(31.1)[0]; _fine = G['id'][(G['kind'] == 5) & (G['model'] == 5) & (np.hypot(G['x'] - e[0], G['y'] - e[1]) < 45.)]
    if _close is None: _close = np.unique(np.concatenate([(lambda G, e: G['id'][(G['kind'] == 5) & (np.hypot(G['x'] - e[0], G['y'] - e[1]) < 10.)])(forest(film.year(t), t), film.camera(t)[0]) for t in np.arange(33.5, 37.6, .5)])); _close = _close[~np.isin(_close, _fine)]; print('young firs close to the lens keep the old model:', len(_close), flush=True)
    if t is not None and t > 14.: q = (F['h'] < 10.) & (F['id'] < 10 ** 6); sh[q] = _share(F, t)[q]          # between 21 and 32 s place() goes by the distance alone; the small trees follow the table there too
    sh[(idx == NAMES.index('green_youngfir_5')) & np.isin(F['id'], _fine)] = 1.
    for old, (new, k) in ZF.items(): m = (idx == NAMES.index(old)) & (F['id'] < 10 ** 6) & ~((old[-1] in '45') & np.isin(F['id'], _close)); idx[m] = NAMES.index(new); scl[m] *= k
    if _loose is None: _loose = _blinds()
    v = np.where(F['id'] < 10 ** 6, _loose[np.where(F['id'] < 10 ** 6, F['id'], 0)], -1)
    for old, h, new in (('green_zfir_0', 34.6, (('green_zfir_5', 34.1), ('green_zfir_6', 34.2), ('green_zfir_7', 34.3))), ('green_zfir_1', 15., (('green_zfir_8', 15.1), ('green_zfir_9', 15.2))), ('green_zfir_2', 10., (('green_zfirx_0', 10.1), ('green_zfirx_1', 10.2)))):
        at = (idx == NAMES.index(old)) & (v >= 0); w = (v + (F['id'] // 3 if len(new) == 2 else 0)) % len(new)
        for j, (n, hn) in enumerate(new): m = at & (w == j); idx[m] = NAMES.index(n); scl[m] *= h / hn


def library(hi=True):
    import bpy
    for p in ('green_forest_lib.blend', 'green_giants.blend') + (('green_firs2.blend',) if FIRS2 else ()):
        with bpy.data.libraries.load(SHARE + '/' + p, link=True) as (a, b): b.collections = [c for c in a.collections if c in NAMES or (hi and c[:-3] in NAMES and c.endswith('_hi') and c[:-3] not in ZH)]
    for new, old in ZH.items() if FIRS2 else ():
        c = bpy.data.collections.new(new + '_hi'); [c.objects.link(o) for o in bpy.data.collections[old + '_hi'].all_objects]
    if FIRS2: miss = [n for n in NAMES if 'zfir' in n and n not in bpy.data.collections]; assert not miss, ('green_firs2.blend is too old', miss)
    lo = bpy.data.collections.new('green_pick_lo'); hi_ = bpy.data.collections.new('green_pick_hi')
    for n in NAMES:
        l = bpy.data.collections.get(n); q = bpy.data.collections.get(n + '_hi') or l
        if l is None: l = bpy.data.collections.new(n)
        lo.children.link(l); hi_.children.link(q or l)
    return lo, hi_


def _quat(spin, fall, fdir):
    """spin about Z, then tip over by fall (0..1 = 0..~88 degrees) towards fdir"""
    a = spin / 2; q1 = np.stack([np.cos(a), 0 * a, 0 * a, np.sin(a)], 1); b = fall * 1.53 / 2; ax = np.stack([-np.sin(fdir), np.cos(fdir), 0 * fdir], 1); q2 = np.concatenate([np.cos(b)[:, None], ax * np.sin(b)[:, None]], 1)
    w1, x1, y1, z1 = q2.T; w2, x2, y2, z2 = q1.T; return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], 1)


def place(year, eye=(0., 0., 80.), near=45., far=900., t=None, skip=None, keep=None, hi=True):
    """trees nearer than `near` to the eye get real needles. skip(F) -> mask of trees to leave out. keep = (compass, half width, from, to): no trees in that wedge"""
    import bpy, green_bpy as B
    F = forest(year, t); parts = [F]
    if far > 330: E = beyond(r1=far); parts.append(E)
    F = {k: np.concatenate([p[k] for p in parts]) for k in F}; m = np.ones(len(F['x']), bool)
    if skip is not None: m &= ~skip(F)
    if keep: a, r = _azr(F['x'], F['y']); m &= ~((_da(a, keep[0]) < keep[1]) & (r > keep[2]) & (r < keep[3]))
    F = {k: v[m] for k, v in F.items()}; z = early_ground(F['x'], F['y'], year); tint = (F['rnd'] - .5) * .8
    if NEW and far > 330: z, F['scale'], F['wide'], tint = far_trees(F, z, t); far_woods(t)
    big = np.where((F['kind'] == 9) | (F['kind'] == 7) & (F['h'] > 20))[0]; big = big[np.hypot(F['x'][big], F['y'][big]) < 160.]
    if len(big): w_ = np.arange(12) * math.pi / 6; R_ = .046 * F['h'][big]; low = early_ground((F['x'][big][:, None] + R_[:, None] * np.sin(w_)).ravel(), (F['y'][big][:, None] + R_[:, None] * np.cos(w_)).ravel(), year).reshape(-1, 12).min(1); z = np.array(z, float); z[big] = np.minimum(z[big], low) - .12
    e = np.array(eye, float); dz = np.maximum(e[2] - (z + F['h']), 0); d = np.sqrt((F['x'] - e[0]) ** 2 + (F['y'] - e[1]) ** 2 + dz ** 2); close = (d < np.where(F['kind'] == 6, .30 * near, np.where(F['kind'] == 7, 2.5 * near, near))) & hi; sh = close.astype(float); sh = _share(F, t) if hi and t is not None and near == FILM_NEAR and _kept(t) < 1 else sh; idx = np.array([NAMES.index(f'green_giant_{j:02d}' if k == 9 else f'green_{KINDS[k]}_{j}') for k, j in zip(F['kind'], F['model'])]); pos = np.stack([F['x'], F['y'], z - F['sink']], 1); q = _quat(F['spin'], F['fall'], F['falldir'])
    sx = F['scale'] * F['wide'] * np.where(F['kind'] == 9, 1., .9 + .25 * ((F['rnd'] * 37.7) % 1)); scl = np.stack([sx, sx, F['scale']], 1); FIRS2 and firs2(F, idx, scl, sh, t); C = bpy.data.collections.get('green_forest') or B.coll('green_forest')
    if 'green_pick_lo' not in bpy.data.collections: library()
    close = sh > 0          # from one version to the other: the new one grows inside the old one, then the old one shrinks inside the new one, so the stem always keeps its full width
    thin = lambda v: np.where(sh * (1 - sh) > 0, .04 + .96 * np.clip(2 * v, 0, 1), 1.)[:, None] ** [1, 1, 0]
    for n, w, v in (('lo', sh < 1, thin(1 - sh)), ('hi', close, thin(sh))):
        B.points('green_forest_' + n, C, bpy.data.collections['green_pick_' + n], pos[w], q[w], (scl * v)[w], idx[w], tint[w])
    import green_fork; green_fork.place(year, t, ground)
    print('forest', int(year), 'near', int(close.sum()), 'far', int((~close).sum()), flush=True); return F


def crown(year, t=None, stem=True, detail=1):
    """the great tree's own crown in that year; call it for every picture, it only updates. Up to the year 760 it is grown (with stem=False the trunk is left to trunk.py), later today's crown. t = film second: moves the limb that breaks in January 2006. detail: 1 for moving pictures, 2 for stills closer than 6 m"""
    import green_grow; return green_grow.crown(year, t, stem, detail, SHARE)


def under(year, eye=None, t=None):
    """ferns, lupine, brush, grass, the meadow in the south and the small sister seedlings around the tree in that year; call it for every picture"""
    import green_under; return green_under.put(year, lambda x, y: early_ground(x, y, year), t=t)
