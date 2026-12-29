"""The clothes line through the whole film (numpy only). Seconds t.
  travel(t)        metres the front rope (y = -0.6) has run towards the Ox (from the woman's hands, people_move.travel, when that file exists)
  tight(t)         0 = hanging, 1 = stretched by the lifted guns
  strand(x, y, t)  -> (y, z) of the FRONT strand of a rope (y = -0.6 or +0.6 = middle of the loop; the front strand runs .155 nearer to -Y), sway in the wind included
  back(x, y, t)    -> the returning strand
  wind(t, x)       -> (power, roughness) for the cloth, the gust runs along the line from the Heron to the Ox
  wet(t)           0..1"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
X0, X1, ZL, SAG, OFF = -11.72, 11.72, 9.0, .35, .155
L = X1 - X0


def s5(a, b, t):
    k = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    return k * k * k * (10 - 15 * k + 6 * k * k)


def _pulls(t):
    """Stand-in: 10 pulls of .845 m between 6.5 and 14.04, a short rest after each."""
    n, a, b = 10, 6.5, 14.04
    k = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1) * n
    i = np.minimum(np.floor(k), n - 1)
    return 8.45 * (i + s5(0, .86, k - i)) / n


try:
    import people_move
    travel = people_move.travel
except Exception:
    travel = _pulls


def tight(t):
    t = np.asarray(t, float)
    up = .5 * s5(30.05, 31.15, t) + .5 * s5(30.85, 31.95, t)
    down = .5 * s5(49.05, 50.1, t) + .5 * s5(49.55, 50.75, t)
    q = np.where(t > 49.9, (t - 49.9), 0.)
    return up - down - .12 * np.sin(q * 5.2) * np.exp(-q * 1.5) * s5(49.9, 50.5, t)      # it swings down past its old place once


def _gust(t):
    """0..1 strength of the weather over the film, without the runner along the line."""
    t = np.asarray(t, float)
    g = .10 + .05 * np.sin(t * 1.1) + .10 * s5(7.4, 9.6, t)
    g = g + .95 * s5(9.75, 10.35, t) - .40 * s5(11.4, 13.6, t) + .28 * s5(14.1, 14.5, t) - .30 * s5(15.6, 18., t)
    g = g - .15 * s5(24., 30., t) - .28 * s5(40., 45.5, t) - .10 * s5(45.5, 47.5, t) + .06 * s5(49., 51., t)
    return np.maximum(g, .03)


def wet(t):
    return s5(15.3, 20., t) * (1 - .35 * s5(49., 60., t))


def wind(t, x=0.):
    late = (x - X0) / L * 1.15                                       # the front of the gust needs 1.15 s along the line
    late = late * float(s5(9., 9.7, t) * (1 - s5(13.2, 14., t)))
    g = float(_gust(t - late))
    p = 60. + 520. * max(0., g - .10)
    return p * (1 + .28 * math.sin(t * 2.1 + x * .22) + .16 * math.sin(t * 4.7 + x * .4 + 1)), 30. + 230. * max(0., g - .08)


def _sway(x, y, t):
    """sideways (m, -y = downwind) and a little up; nearly nothing once the rope is tight"""
    u = (np.asarray(x, float) - X0) / L
    b = 4 * u * (1 - u)
    g = float(_gust(t - .35)); k = 1 - .97 * float(np.clip(tight(t), 0, 1)); f = .6 if y > 0 else 0.
    a = .26 * g * (1 + .22 * math.sin(t * 5.1 + f) + .15 * math.sin(t * 7.9 + 2 + f)) * k
    w = .05 * g * k * np.sin(2 * math.pi * u * 2 - t * 6.3 + f) * b
    return -(a * b + w), .10 * a * b


def strand(x, y, t):
    x = np.asarray(x, float); u = (x - X0) / L
    d, h = _sway(x, y, t)
    return y - OFF + d, ZL - SAG * (1 - .85 * float(tight(t))) * 4 * u * (1 - u) + h


def back(x, y, t):
    x = np.asarray(x, float); u = (x - X0) / L
    d, h = _sway(x, y, t - .06)
    return y + OFF + d * .9, ZL - SAG * (1 - .85 * float(tight(t))) * 4 * u * (1 - u) + h + .03 * np.sin(u * math.pi)


if __name__ == '__main__':
    for t in (0, 5, 9, 9.8, 10.2, 11, 12.5, 14, 14.6, 16, 20, 28, 31, 32, 40, 46.9, 47, 49.5, 50, 50.3, 51, 55, 60):
        a, b = strand(-2.4, -.6, t), strand(10.5, -.6, t)
        print(f'{t:5.1f} travel {float(travel(t)):.2f} tight {float(tight(t)):.2f} gust {float(_gust(t)):.2f} wind {np.round(wind(t, 0.)).tolist()} rope at -2.4: {a[0]:.3f} {a[1]:.3f}  at 10.5: {b[0]:.3f} {b[1]:.3f}')
    T = np.arange(0, 60, 1 / 240); z = np.array([strand(-2.4, -.6, t) for t in T])
    print('largest rope speed', (np.abs(np.diff(z, axis=0)).max(0) * 240).round(2), 'between 39.4 and 47.6 it moves', np.ptp(z[(T > 39.4) & (T < 47.6)], axis=0).round(4))
