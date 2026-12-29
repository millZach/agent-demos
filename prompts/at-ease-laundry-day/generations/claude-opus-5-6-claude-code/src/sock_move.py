"""The ONE red sock and its two clothespins, 0 to 60 s (baked by sock_bake.py into sock_move.npz). Seconds t, picture f = 1 + 60 t.
Since 2026-12-28 the film stops the clock at t = 14.20 for 3.80 s (clock.py): that piece is insert(u). Up to and with 14.20 the table is the day, after it the night.
    sm.insert(u), sm.insert_pins(u)   the sock and its pin while it gets dark, u = 0 .. 3.8 (a little outside too: before 0 the day, after 3.8 the night); insert_pins = same dictionary as parts(t)
    sm.side = 'night'                 for scenes of the night: then cloth, pins, parts at t <= 14.20 give the end of the insert (the first night picture is t = 14.20 again) instead of the day
Numpy only until keypins() is called. Any second gives the same answer from any start.

    import sock_move as sm
    sm.cloth(t)     (61 * 36, 3) points in world metres, same order as sock/flight.npz (sock.RS + 1 rings of sock.CS), curve between the pictures
    sm.pins(t)      [(name, 4x4 of the pin's root, opened, visible), ...]; opened as in sock.clothespin (1.45 = shut on rope and wool)
                    'old'        the grey pin, whole, until 15.0
                    'old_L', 'old_R', 'old_spring'   its two boards and the spring, falling, from 15.0
                    'new'        the spare pin from 47.0 on (before that ox_move.grip(t) and ox_move.pin_gap(t); from 47.0 to 47.5 both are the same)
    sm.parts(t)     {part: (4x4, visible)} for objects made by sock.clothespin(K, name, 0.) and unparented: 'old_L', 'old_R', 'old_spring', 'new_L', 'new_R', 'new_spring'
    sm.drop(t)      (centre, radius, visible) of the drop that gathers at the lowest wool and falls at 50.14
    sm.keypins(K, f0, f1)   builds both pins with sock.clothespin and puts one key per picture on them (straight lines between)
In film.py: class Wool only needs   s.cloth = sm.cloth   instead of its own table; between 20.0 and 25.0 it is the approved cloth itself."""
import math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
FPS, BREAK, BITE, FALLS = 60, 15.0, 47.0, 50.14
_z = {}
CUT, D = 14.2, 3.8
side = 'auto'                                          # 'night': t <= 14.20 belongs to the end of the insert


def _d():
    if not _z:
        with np.load(os.path.join(HERE, 'sock_move.npz')) as d: _z.update({k: d[k] for k in d.files})
        P = _z['P']
        for a in (2, 1, 0): P = np.cumsum(P, axis=a, dtype=np.int16)                 # packed as differences
        _z['P'], _z['Q'] = P.reshape(len(P), -1, 3), float(_z['scale'])
    return _z


def _frame(k):
    """Picture k of the table (T0 + k / 60)."""
    d = _d(); k = min(max(k, 0), len(d['mid']) - 1)
    i = k - int(d['exact0'])
    if 0 <= i < len(d['exact']): return d['mid'][k] + d['exact'][i]
    return d['mid'][k] + d['P'][k] * d['Q']


def _cut(): return int(round((CUT - float(_d()['T0'])) * FPS))


def _ins(k):
    """Picture k of the insert (k / 60 = u); before it the day, after it the night."""
    d = _d(); n = len(d['insmid']) - 1
    if k < 0: return _frame(_cut() + k)
    if k > n: return _frame(_cut() + k - n)
    if 'insQ' not in d:
        P = d['insP']
        for a in (2, 1, 0): P = np.cumsum(P, axis=a, dtype=np.int16)
        d['insQ'] = P.reshape(len(P), -1, 3)
    return d['insmid'][k] + d['insQ'][k] * d['Q']


def _day(k):
    """As the table was before the night was cut in: the pictures after 14.20 are the old ones (only two are ever asked for)."""
    c = _cut(); return _frame(k) if k <= c or 'day2' not in _d() else _d()['day2'][min(k - c, 2) - 1].astype(float)


def _night(k):
    c = _cut(); return _frame(k) if k > c else _ins(len(_d()['insmid']) - 1 + k - c)


def _dark(t):
    """does t belong to the table after the cut?"""
    return 'insP' in _d() and side != 'day' and (t > CUT + 1e-7 or (side == 'night' and t > CUT - D))        # 'day': also the quarter picture after 14.20 that the blur of the last day picture asks for stays in the calm (it smeared the sock over 37 cm)


def _between(f, x, n):
    i = int(min(max(math.floor(x + 1e-6), 1), n - 3)); x -= i
    if abs(x) < 1e-6: return f(i)
    a, b, c, e = f(i - 1), f(i), f(i + 1), f(i + 2)
    return b + .5 * x * (c - a + x * (2 * a - 5 * b + 4 * c - e + x * (3 * (b - c) + e - a)))


def cloth(t):
    d = _d()
    f = _frame if t > CUT + .1 else _night if _dark(t) else _day
    return _between(f, (t - float(d['T0'])) * FPS, len(d['mid']))


def insert(u):
    d = _d()
    return _between(lambda k: _ins(k - 60), u * FPS + 60, len(d['insmid']) + 120)


def _inspin(k):
    d = _d(); n = len(d['inspin']) - 1
    return d['pin'][_cut() + k] if k < 0 else d['pin'][_cut() + k - n] if k > n else d['inspin'][k]


def _pinrow(x, dark):
    """The pin's matrices around row x of the table, on the right side of the cut."""
    d = _d(); c = _cut(); n = len(d['inspin']) - 1; i = int(min(max(math.floor(x + 1e-6), 0), len(d['pin']) - 2))
    row = (lambda k: d['pin'][k] if k > c else _inspin(n + k - c)) if dark else (lambda k: d['pin'][k] if k <= c else d['daypin2'][min(k - c, 2) - 1])
    return _mat(np.stack([row(i), row(i + 1)]), min(max(x - i, 0.), 1.))


def _mat(A, x):
    """Matrices one per picture: place on a curve, turn straight between two and made square again."""
    i = int(min(max(math.floor(x + 1e-6), 0), len(A) - 2)); x = min(max(x - i, 0.), 1.)
    M = A[i] * (1 - x) + A[i + 1] * x
    if x > 1e-6:
        u, _, v = np.linalg.svd(M[:3, :3]); M[:3, :3] = u @ v
    return M


def pins(t):
    d = _d(); a = float(d['T0']); out = []
    k = min(t, BREAK)
    x = (k - a) * FPS
    op = lambda x: float(np.interp(x, np.arange(len(d['open'])), d['open']))
    out.append(('old', _pinrow(x, _dark(k)) if 'insP' in d and k < CUT + .1 else _mat(d['pin'], x), op(x), t < BREAK))
    y = (max(t, BREAK) - BREAK) * FPS
    for n in ('old_L', 'old_R', 'old_spring'):
        M = _mat(d[n], y); out.append((n, M, 1.45, bool(t >= BREAK and M[2, 3] > -.1)))
    x = (max(t, BITE) - a) * FPS
    out.append(('new', _mat(d['pin'], x), op(x), t >= BITE))
    return out


def _board(M, s, opened):
    a = math.radians(opened * 7.5) * s; c, q = math.cos(a), math.sin(a)
    R = np.array([[c, 0, -q, .034 * q], [0, 1, 0, 0], [q, 0, c, .034 - .034 * c], [0, 0, 0, 1.]])       # about the spring at z = .034
    return M @ R


def insert_pins(u):
    """The old pin in the insert, as parts(t) gives it (the others are there too, not visible)."""
    d = _d(); x = u * FPS; i = math.floor(x + 1e-6); M = _mat(np.stack([_inspin(i), _inspin(i + 1)]), min(max(x - i, 0.), 1.)); out = parts(CUT - .1)
    for n, s in (('old_L', -1), ('old_R', 1), ('old_spring', 0)): out[n] = (_board(M, s, 1.45) if s else M, True)
    return out


def parts(t):
    p = {n: (M, o, v) for n, M, o, v in pins(t)}; out = {}
    for n in ('old', 'new'):
        M, o, v = p[n]
        out[n + '_L'], out[n + '_R'], out[n + '_spring'] = (_board(M, -1, o), v), (_board(M, 1, o), v), (M, v)
    if t >= BREAK:
        for n, s in (('old_L', -1), ('old_R', 1), ('old_spring', 0)):
            M, o, v = p[n]; out[n] = (_board(M, s, o) if s else M, v)
    return out


def drop(t):
    """Hangs from the lowest wool, grows from 48.4, falls at 50.14."""
    G = 2.6 ** 3
    grow = min(1., max(0., (t - 48.4) / (FALLS - 48.4)))
    r = .0026 * (max(grow, 1e-6) ** (1 / 3))
    def low(s):
        P = cloth(s); w = np.exp((P[:, 2].min() - P[:, 2]) / .0015); return (P * w[:, None]).sum(0) / w.sum()
    if t < FALLS: return low(t) - np.array([0, 0, .0020 + r * (.4 + .9 * grow ** 6)]), r, t > 48.45
    p = low(FALLS) - np.array([0, 0, .0020 + r * 1.3]); v = (low(FALLS) - low(FALLS - .02)) / .02; s = t - FALLS
    return p + v * s + np.array([-.10, -.22, -4.85]) * s * s, r, s < 1.35


def keypins(K, f0, f1):
    import bpy, sock
    from mathutils import Matrix
    obs = {}
    for n in ('old', 'new'):
        r = sock.clothespin(K, 'red' + n, 0.)
        for c in list(r.children):
            obs[n + '_' + c.name.split('.')[0].rsplit('_', 1)[1]] = c; c.parent = None; c.rotation_mode = 'QUATERNION'
        bpy.data.objects.remove(r)
    last = {}
    for f in range(f0, f1 + 1):
        for n, (M, v) in parts((f - 1) / FPS).items():
            o = obs[n]; m = Matrix(M.tolist()); q = m.to_quaternion()
            if n in last and q.dot(last[n]) < 0: q.negate()
            last[n] = q; o.location, o.rotation_quaternion, o.hide_render = m.translation, q, not v
            for p in ('location', 'rotation_quaternion', 'hide_render'): o.keyframe_insert(p, frame=f)
    for o in obs.values():
        a = o.animation_data.action
        for l in a.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for c in b.fcurves:
                        for k in c.keyframe_points: k.interpolation = 'CONSTANT' if c.data_path == 'hide_render' else 'LINEAR'
    return obs
