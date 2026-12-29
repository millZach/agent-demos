"""One clock for the whole film (numpy only). See STEP3B.md.
  G = film picture (1..3828), T = film second = (G - 1) / 60, t = movement second (all move files), u = second inside the insert (dusk to night).
  day: T <= 14.2, t = T.   dusk: 14.2 < T < 18.0, t stands at 14.2, u = T - 14.2.   night: T >= 18.0, t = T - 3.8.
  part(G) -> ('day' | 'dusk' | 'night', scene picture f)     scene picture = movement picture in day and night, film picture in dusk
  weather(p, x), night(p, x), wet(p, x), rain(p, x), storm(p, x), lit(p, x)         p = part, x = its second (t in day and night, u in dusk)"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_move
FPS, CUT, D = 60, 14.2, 3.8
GA, GB, SHIFT, LAST = 853, 1081, 228, 3828                        # last day picture, first night picture
s5 = lambda a, b, t: float(line_move.s5(a, b, t))


def part(G):
    return ('day', G) if G <= GA else ('dusk', G) if G < GB else ('night', G - SHIFT)


def film(p, x):
    """film second"""
    return x if p == 'day' else CUT + x if p == 'dusk' else x + D


def herm(u, h, y, m0):
    """from 0 with speed m0 to y with speed 0 in h seconds"""
    k = min(1., max(0., u / h)); return (k**3 - 2*k*k + k) * h * m0 + (3*k*k - 2*k**3) * y


def weather(p, x):
    """which second of the old weather tables: they hurry through the change while the light goes"""
    return x if p == 'day' else CUT + herm(x, 2.2, 2.4, 1.) if p == 'dusk' else max(16.6, x)


def night(p, x):
    return 0. if p == 'day' else s5(.25, 3.0, x) if p == 'dusk' else 1 - s5(47.6, 50.4, x)


def rain(p, x):
    return 0. if p == 'day' else s5(16.5, 18.9, film(p, x)) * (1 - (s5(47.5, 49.9, x) if p == 'night' else 0.))


def wet(p, x):
    if p == 'day': return 0.
    return s5(16.7, 23.8, film(p, x)) * (1 - .35 * (s5(49., 60., x) if p == 'night' else 0.))


gust = lambda t: min(1.25, max(0., (float(line_move._gust(t)) - .08) / .72))


def storm(p, x):
    """wind in the trees: one breath of calm while it gets dark, then it grows"""
    return gust(CUT) * (1 - .35 * math.sin(math.pi * x / D) ** 2) if p == 'dusk' else gust(x)


def lit(p, x):
    """0..1 how far the evening is in the windows; every window has its own moment (night.py)"""
    return 0. if p == 'day' else min(1., max(0., (x - .8) / 2.2)) if p == 'dusk' else 1 - min(1., max(0., (x - 48.4) / 2.6))


def clouds(p, x):
    """film second for the sky, hurried while it gets dark"""
    return film(p, x) + (0. if p == 'day' else 6. * s5(.1, 3.8, x) if p == 'dusk' else 6.)


def shutters(p, x):
    return 0. if p == 'day' else s5(1.9, 3.6, x) if p == 'dusk' else 1 - s5(51.5, 54.5, x)


def sway(u):
    """metres sideways (y) and up of rope, pin and sock together at the sock's place; still at both ends"""
    e = s5(0., 1.2, u) * (1 - s5(3.0, 3.8, u)); g = .5 + .5 * s5(.8, 3., u)
    return -.045 * e * g * math.sin(2 * math.pi * .55 * u + .4), .006 * e * g * math.sin(2 * math.pi * 1.1 * u + 1.)


if __name__ == '__main__':
    old = lambda t: s5(15.3, 20., t) * (1 - .35 * s5(49., 60., t)); worst = {}
    f = dict(weather=weather, night=night, rain=rain, wet=wet, storm=storm, clouds=clouds, lit=lit, shutters=shutters, film=film); last = None
    for G in range(1, LAST + 1):
        p, s = part(G); x = (s - 1) / FPS - (CUT if p == 'dusk' else 0.); v = {k: q(p, x) for k, q in f.items()}
        if last:
            for k in v: worst[k] = max(worst.get(k, (0, 0)), (round(abs(v[k] - last[k]), 4), G))
        last = v
        if G in (853, 900, 950, 1000, 1050, 1080, 1081, 1120, 1300, 1430, 3000, 3100, 3200, 3828): print(G, p, round(x, 3), {k: round(q, 3) for k, q in v.items()})
    print('largest step between two pictures', worst); print('film seconds even:', all(abs(film(*((q := part(G))[0], (q[1] - 1) / FPS - (CUT if q[0] == 'dusk' else 0.))) - (G - 1) / 60) < 1e-9 for G in range(1, LAST + 1)))
