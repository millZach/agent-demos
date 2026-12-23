"""The one camera of the film: how wide the view is at every moment, where the camera stands, how her time runs. Pure Python and numpy, no Blender.
  python src/zoom.py            prints the table

VIEW SPACE, the same for every place: the origin is the TARGET, the one point we fall into. x to the right of the picture, y up, z towards the camera.
The camera stands at distance D(t) from the target and always looks at it. A thing at z = +h is passed when D(t) = h.
Every place is built in its own unit (metres per Blender unit), so that its numbers are about .01 to 1000. The target is always at the origin."""
import math
import numpy as np

FPS, FRAMES = 60, 3000
T_LUB, T_BOTTOM, T_LAND, T_END = 3.0, 45.0, 46.3, 50.0

# calm stretches: name, from s, to s, width of the view in metres at both ends. Between them the zoom speeds up and slows down smoothly
CALM = [("person", 0.0, 3.3, .90, .42), ("skin", 5.0, 8.1, 18e-3, 4.2e-3), ("blood", 10.0, 12.9, 150e-6, 55e-6), ("white cell", 14.4, 17.2, 20e-6, 8.5e-6),
        ("inside the cell", 19.0, 22.0, 2.7e-6, .9e-6), ("dna", 24.1, 27.1, 60e-9, 18e-9), ("atoms", 28.6, 31.4, 2.4e-9, .8e-9), ("inside the atom", 32.5, 34.0, .2e-9, .1e-9),
        ("nucleus", 37.4, 39.5, 15e-15, 7e-15), ("proton", 40.2, 41.7, 2.4e-15, 1.3e-15), ("beyond", 43.2, 45.0, 1e-17, 4e-18)]

# joins: the inner place must be ready to be seen from the first time on; the outer place has left the picture at the second.
# z: how far in front of the target the rim of the opening lies (metres). wide: clear width of the opening when it is open (metres)
JOINS = {"pore": dict(outer="skin", inner="blood", a=7.2, b=9.6, z=.35e-3, wide=.34e-3), "cup": dict(outer="blood", inner="cell", a=16.3, b=18.7, z=4.4e-6, wide=1.8e-6),
         "gate": dict(outer="cell", inner="dna", a=21.2, b=24.0, z=120e-9, wide=46e-9), "cloud": dict(outer="dna", inner="atom", a=31.0, b=32.9, z=0, wide=.2e-9)}

_N = 1200                                                      # steps a second in the table


def _ramp(u):
    u = np.clip(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10)


def _table():
    t = np.arange(int(T_BOTTOM * _N) + 1) / _N; r = np.zeros_like(t); rate = [(math.log10(a) - math.log10(b)) / (t1 - t0) for _, t0, t1, a, b in CALM]
    for (n, t0, t1, a, b), k in zip(CALM, rate):
        r[(t >= t0 - 1e-9) & (t <= t1 + 1e-9)] = k
    for i in range(len(CALM) - 1):
        t0, t1 = CALM[i][2], CALM[i + 1][1]; m = (t > t0) & (t < t1); u = (t[m] - t0) / (t1 - t0); base = rate[i] + (rate[i + 1] - rate[i]) * _ramp(u); bump = _ramp(u / .36) * _ramp((1 - u) / .36)
        need = math.log10(CALM[i][4]) - math.log10(CALM[i + 1][3]); r[m] = base + bump * (need - base.sum() / _N) / (bump.sum() / _N)
    w = np.empty_like(t); w[0] = math.log10(CALM[0][3]); w[1:] = w[0] - np.cumsum((r[1:] + r[:-1]) / 2) / _N; return t, w, r


_T, _W, _R = _table()


def back(t):
    """The snap: which moment of the way in we pass at time t on the way out (45 at 45.0 s, 0 at 46.3 s). Soft at both ends, a longer landing than start."""
    u = min(max((t - T_BOTTOM) / (T_LAND - T_BOTTOM), 0), 1); u = u ** .93; e = u ** 3 * (u * (u * 6 - 15) + 10); return T_BOTTOM * (1 - e)


def logw(t):
    """log10 of the width of the view in metres, at the target."""
    if t > T_BOTTOM:
        t = back(t)
    return float(np.interp(max(t, 0), _T, _W))


def width(t):
    return 10 ** logw(t)


def rate(t):
    """How many times ten we come closer in a second (negative on the way out)."""
    return -(logw(t + .004) - logw(t - .004)) / .008


def smooth(a, b, x):
    x = min(max((x - a) / (b - a), 0), 1); return x * x * (3 - 2 * x)


def lens(t):
    """Focal length on a 36 mm wide sensor: a portrait lens outside, a wide natural one inside, so that we stand IN the small worlds."""
    return 85 - 53 * smooth(-1.0, -3.3, logw(t))              # 85 mm down to 10 cm of view, 32 mm from half a millimetre on


def distance(t):
    """Metres from the camera to the target."""
    return width(t) * lens(t) / 36


def _where(t):
    """A living camera: it leans a few degrees round the target and rolls a little, never fast. The same function of the DEPTH for everybody, so the way back is the same path."""
    s = -logw(t); on = smooth(0, 2.2, s); return on * 5.0 * math.sin(s * .83 + .4), on * 3.2 * math.sin(s * .61 + 1.9), on * 7.0 * math.sin(s * .37)


def matrix(t, unit=1.0):
    """4x4 matrix of the camera in view space (it looks along its own -z, as in Blender), in units of `unit` metres."""
    yaw, pitch, roll = (math.radians(a) for a in _where(t)); d = distance(t) / unit
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]); r = ry @ rx
    m = np.eye(4); m[:3, 3] = r @ np.array([0, 0, d]); m[:3, :3] = r @ rz; return m


OPEN = .010                                                    # radius of the lens opening divided by the distance: the same softness at every scale. A place may use another value, but goes back to this one near its joins


def view(t, unit=1.0, opening=OPEN, focus=None):
    """All the camera needs. focus: metres from the camera, default the target."""
    d = distance(t); f = focus or d; return dict(m=matrix(t, unit), lens=lens(t), focus=f / unit, fstop=lens(t) / 1000 / (2 * opening * d) * unit, distance=d / unit, width=width(t) / unit)


# ---- her time: real until the drop is about to go, then it stretches until it almost stands, and comes back to real time as we land
def _body():
    t = np.arange(int(T_END * _N) + 1) / _N; v = 1 - .97 * _ramp((t - 2.25) / .85); v = np.where(t > 3.1, .0002 + .0298 * np.exp(-(t - 3.1) / .35), v)
    v = np.where(t > 45.98, .0002 + .9998 * _ramp((t - 45.98) / .32), v); v = np.where(t >= T_LAND, 1.0, v); b = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) / _N]); return t, b, v


_BT, _B, _BV = _body()


def body(t):
    """Seconds of her life at film time t. Everything that belongs to her world (breath, eyes, pulse, water) runs on this clock."""
    return float(np.interp(t, _BT, _B))


def body_speed(t):
    return float(np.interp(t, _BT, _BV))


B_LUB, B_DUB = body(T_LUB), body(T_LAND)                       # the drop lets go / touches the water
BEATS = [.30, 1.20, 2.10]                                      # film seconds of the three quiet heartbeats before; the fourth is the lub at 3.0. After the dub at 46.3 the next beat starts at 46.9 and every .9 s


# ---- light: the window. Unit vector from the target TOWARDS the light, in view space, the same at every scale
KEY = np.array([-.80, .42, .43]); KEY = KEY / np.linalg.norm(KEY)

if __name__ == "__main__":
    print(" t      frame  width of view   camera distance  lens  x10/s  her time")
    for i in range(0, 101):
        t = i / 2; print(f"{t:5.1f}  {round(t * 60):5d}  {width(t):10.3e} m  {distance(t):10.3e} m  {lens(t):5.1f}  {rate(t):5.2f}  {body(t):6.3f}")
    print(f"the drop falls for {B_DUB - B_LUB:.3f} s of her time = {(B_DUB - B_LUB) ** 2 * 9.81 / 2 * 100:.1f} cm")
    for n, j in JOINS.items():
        print(f"{n}: {j['outer']} over {j['inner']}, frames {round(j['a'] * 60)} to {round(j['b'] * 60)}; opening is {j['wide'] / width(j['a']) * 100:.1f} % of the picture at the start")
        for t in np.arange(j["a"], j["b"] + .01, .2):
            d = distance(t) - j["z"]; print(f"   {t:5.2f} s: view {width(t):.2e} m, camera to rim {d:9.2e} m, rim spans {(j['wide'] / d * lens(t) / 36 * 100 if d > 0 else 999):6.1f} % of the picture width")
