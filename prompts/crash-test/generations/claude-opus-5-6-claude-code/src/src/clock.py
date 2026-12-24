"""Crash Test clock: every time and position of the film in one place. Numpy only (works in Blender and outside).
t = film seconds (0..47). The way back runs at real speed: W(t) turns film seconds into the slower scene seconds (40 to 47.5) in which everything made of pieces is worked out; D, crush, pile, head take scene seconds, drive, hop, spring, change film seconds (up to 39.5 s both are the same).
Car space: x = metres back from the front bumper (0..5.715), y = right side +, driver's side NEGATIVE, z = up from the floor.
World space: the wall's face is the plane X = 0, the car comes from +X and drives towards -X. world = car + (D(t), 0, 0) for everything that is not crushed yet."""
import numpy as np
LEN, WIDTH, HEIGHT = 5.715, 2.037, 1.374
FPS, END = 60, 47.0
#            name     from  to (car x)  crush enters  leaves (s)
ZONES = [('steel', 0.00, 0.86, 1.5, 8.0), ('glass', 0.86, 1.90, 8.0, 15.5), ('wood', 1.90, 2.92, 15.5, 22.5),
         ('ice', 2.92, 3.76, 22.5, 28.5), ('butter', 3.76, 4.70, 28.5, 34.5), ('rubber', 4.70, 5.72, 34.5, 40.0)]
ZONE = {z[0]: z for z in ZONES}
def zone_of(x):
    """zone number 0..5 of car positions x"""
    return np.clip(np.searchsorted([z[2] for z in ZONES], x, side='right'), 0, 5)

def smooth(k): k = np.clip(k, 0, 1); return k * k * (3 - 2 * k)
def smoother(k): k = np.clip(k, 0, 1); return k ** 3 * (k * (k * 6 - 15) + 10)
def ease(t, a, b): return smoother((np.asarray(t, float) - a) / (b - a))
def pchip(xk, yk, m0=None, m1=None):
    """monotone cubic through the points; m0 and m1 force the end slopes"""
    x, y = np.asarray(xk, float), np.asarray(yk, float); h = np.diff(x); d = np.diff(y) / h; m = np.empty_like(y)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0); m[0], m[-1] = d[0], d[-1]
    if m0 is not None: m[0] = m0
    if m1 is not None: m[-1] = m1
    def f(t):
        t = np.clip(np.asarray(t, float), x[0], x[-1]); i = np.clip(np.searchsorted(x, t, side='right') - 1, 0, len(h) - 1); s = (t - x[i]) / h[i]
        return ((2 * s ** 3 - 3 * s ** 2 + 1) * y[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i] + (-2 * s ** 3 + 3 * s ** 2) * y[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1])
    return f

# ---- how far the crush has eaten into the car (car x). Everything with x > crush(t) is still whole
_KT, _KX = [1.5, 8.0, 15.5, 22.5, 28.5, 34.5], [0, .86, 1.90, 2.92, 3.76, 4.70]
_KW = [0, .20, .32, .46, .57, .74]             # how thick the wreck on the wall is at those moments
_cr = pchip(_KT, _KX); _bk = pchip([40.9, 42.2, 43.4, 44.9, 46.2, 47.5], _KX[::-1])
def crush(t): t = np.asarray(t, float); return np.where(t < 1.5, 0.0, np.where(t < 40.9, _cr(t), _bk(t)))

# ---- D(t): how far the whole part of the car is shifted along X
V0 = 15.6; _VC = .104; SLOW = _VC / V0        # 56 km/h; on screen the car creeps at about 0.10 to 0.13 m/s, slow motion is about 1/130
def _speed(t): return V0 * np.exp(np.log(SLOW) * smooth((t - .60) / .90))      # 0..1.5 s, metres per film second
_T = np.arange(0, 1.5001, .001); _S = np.concatenate([[0], np.cumsum((_speed(_T[1:]) + _speed(_T[:-1])) / 2 * .001)]); _S -= _S[-1]
_push = pchip(_KT, [w - x for w, x in zip(_KW, _KX)], m0=-_VC, m1=-.128)
_R = np.arange(34.5, 40.001, .002); _rv = np.where(_R < 35.3, .128 + .064 * smooth((_R - 34.5) / .8), np.where(_R < 39.6, .192 * np.cos(np.pi / 2 * np.clip((_R - 35.3) / 4.3, 0, 1)), 0)); _RD = _KW[-1] - _KX[-1] - np.concatenate([[0], np.cumsum((_rv[1:] + _rv[:-1]) / 2 * .002)])
def _in(t): t = np.asarray(t, float); return np.where(t < 1.5, -np.interp(t, _T, _S), np.where(t < 34.5, _push(t), np.interp(t, _R, _RD)))
DSTOP = float(_in(39.9))                      # about -4.61: the car at full stop, rubber zone at about a third of its length
_reb = pchip([40.0, 41.0, 42.2, 43.4, 44.9, 46.2, 47.5], [DSTOP] + [float(_in(k)) for k in (34.5, 28.5, 22.5, 15.5, 8.0)] + [0.0], m0=0.0, m1=.62)
def D(t):
    t = np.asarray(t, float); return np.where(t < 40, _in(np.minimum(t, 40)), np.where(t < 47.5, _reb(t), 0.0))
def pile(t): t = np.asarray(t, float); return np.where((t > 34.5) & (t < 40.9), _KW[-1], crush(t) + D(t))      # world X of the crush front = thickness of the wreck on the wall (stays .74 while the rubber is squashed behind it)
# ---- the rebound at real speed (film seconds). The wreck stands still from 39.6 on, the film holds its breath until REL, then the rubber lets go: the car shoots out of the wall, is whole again half a second later, leaves the floor, lands and skids to a stop with its wheels locked
REL, LAND, STOPX, TOW = 40.30, 41.136, 3.75, 46.2                                             # let go, wheels touch the floor again, where the nose comes to rest (m from the wall), the cable pulls
_vk = pchip([REL, REL + .16, REL + .36, REL + .62, LAND], [0, 8.9, 8.9, 7.0, 5.7], m0=70., m1=-5.); _bt = np.arange(REL, LAND + 1e-6, 1 / 4800); _bv = _vk(_bt); _bd = DSTOP + np.concatenate([[0], np.cumsum((_bv[1:] + _bv[:-1]) / 2 / 4800)]); _DL, _VL = float(_bd[-1]), float(_bv[-1])
STAND = LAND + 2 * (STOPX - _DL) / _VL; BRAKE = _VL / (STAND - LAND)                             # moment it stands, metres per second squared of the skid (about .6 g)
def drive(t):
    """how far the car is from where it touches the wall, film seconds"""
    t = np.asarray(t, float); u = np.clip(t - LAND, 0, STAND - LAND); out = np.where(t < LAND, np.interp(t, _bt, _bd), _DL + _VL * u - .5 * BRAKE * u * u); return np.where(t < REL, D(W(t)), out - 3.2 * np.maximum(t - TOW, 0) ** 2)
_sc = np.linspace(40.0, 47.5, 15001); _sd = np.maximum.accumulate(_reb(_sc)); HOME = float(np.interp(0., _bd, _bt))               # HOME: the nose leaves the wall, every piece is back
def W(t):
    """film seconds -> scene seconds"""
    t = np.asarray(t, float); k = np.clip((t - 39.5) / (REL - 39.5), 0, 1); h = REL - 39.5; hold = 39.5 + (k ** 3 - 2 * k ** 2 + k) * h + (-2 * k ** 3 + 3 * k ** 2) * .5          # eases from the pace of the film to a stand at 40.0
    return np.where(t < 39.5, t, np.where(t < REL, hold, np.where(t < HOME, np.interp(np.interp(t, _bt, _bd), _sd, _sc), 47.5 + np.maximum(t - HOME, 0))))
# ---- the way back is the way in, run backwards: at scene second t > 40 every loose piece is where it was at second there(t), when the car was just as far in the wall
_ft = np.arange(1.5, 39.6001, .002); _fd = np.maximum.accumulate(-_in(_ft))
def there(t):
    t = np.asarray(t, float); d = -D(t); return np.where(t <= 40, t, np.minimum(np.interp(d, _fd, _ft) + .4 * np.exp(-np.maximum(-DSTOP - d, 0) / .02), 40.))
# ---- the change of material runs ahead of the damage: change(zone, t) = car x up to which this zone is already the new material
CHANGE = dict(glass=(5.9, 9.4), wood=(13.3, 17.0), ice=(20.3, 23.9), butter=(26.3, 30.0), rubber=(32.0, 35.5))          # sweeps front to back
RETURN = dict(rubber=(41.20, 41.40), butter=(41.30, 41.52), ice=(41.41, 41.61), wood=(41.50, 41.73), glass=(41.61, 41.84))      # the whole car lands in all six materials, then the paint runs back over it from tail to nose while it skids
_NEXT = dict(glass='wood', wood='ice', ice='butter', butter='rubber')
def change(zone, t):
    """the change stops 9 cm before the end of its zone, so its soft edge stays visible, and crosses the border when the next material starts"""
    a, b = ZONE[zone][1] - .12, ZONE[zone][2] + .12; (p, q), (r, s) = CHANGE[zone], RETURN[zone]
    if t >= 40.5: return a + (b - a) * (1 - np.clip((t - r) / (s - r), 0, 1))
    if zone not in _NEXT: return a + (b - a) * np.clip((t - p) / (q - p), 0, 1)
    n = CHANGE[_NEXT[zone]][0]; e = b - .21; k = np.clip((t - p) / (q - p), 0, 1); k = 1 - (1 - k) ** 1.25 if k < 1 else 1.; return a + (e - a) * k + .21 * smooth((t - n) / .9)

# ---- the dummy's head: rides along with the car until the wreck reaches it (what happens then is worked out in frac/hit.py). The camera keeps it in focus
HEAD_C = np.array([2.586, -.38, 1.181])          # centre on the car
def head(t):
    """where the dummy's face is as long as it sits in its seat"""
    return HEAD_C + np.array([float(D(min(float(t), 40.))), 0, 0])

# ---- the bounce at the end: whole car (hop, pitch about the rear axle) and the body on its springs, film seconds
_top = LAND - (2 * .17 / 9.81) ** .5
def hop(t): return max(0.0, .17 - .5 * 9.81 * (float(t) - _top) ** 2)          # thrown off the wall: a free flight of .37 s, 17 cm high
def _swing():
    """nose up while the locked wheels brake the car as it slides backwards, then it drops and rocks"""
    w0, z, h = 2 * np.pi * 1.15, .20, .001; x = v = 0.; out = [0.]
    for i in range(6000): v += (w0 * w0 * ((.021 if i * h < STAND - LAND else 0.) - x) - 2 * z * w0 * v) * h; x += v * h; out.append(x)
    return np.array(out)
_sw = _swing()
def spring(t):
    """(dz metres, pitch radians, nose up +) of the body on its wheels"""
    k = float(t) - LAND
    if k <= 0: return 0.0, 0.0
    a = np.exp(-1.35 * k); r = np.exp(-2.2 * max(0.0, float(t) - TOW)); return -.055 * a * np.sin(2 * np.pi * 1.5 * k), .014 * a * np.sin(2 * np.pi * 1.15 * k) + float(np.interp(k, np.arange(len(_sw)) * .001, _sw)) + (.035 * (1 - r) if t > TOW else 0)
TURN = (43.55, 44.75)           # the dummy turns its head to the camera, and keeps looking at it
if __name__ == '__main__':
    print(f'lets go {REL}, nose leaves the wall {HOME:.3f}, lands {LAND} at {_DL:.2f} m with {_VL:.1f} m/s, stands {STAND:.3f} ({BRAKE / 9.81:.2f} g)')
    for k in (0, .5, 1, 1.5, 4, 8, 12, 15.5, 19, 22.5, 25, 28.5, 31, 34.5, 37, 39.5, 39.6, 39.9, 40.2, 40.3, 40.35, 40.4, 40.5, 40.6, 40.7, 40.8, 40.9, 41, 41.136, 41.3, 41.6, 42, 42.3, 43, 46.2, 47): q = float(W(k)); print(f'{k:6.2f} s  scene {q:6.3f}  crush {float(crush(q)):.3f}  drive {float(drive(k)):+.3f}  D {float(D(q)):+.3f}  hop {hop(k):.3f}  body {spring(k)[0]:+.3f} m {np.degrees(spring(k)[1]):+.2f} deg')
