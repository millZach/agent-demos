"""faces.py - what the faces do, and the lights in the gauntlets. Each function returns {shape key: f(t)}."""
import numpy as np

H = [  # time, expression (everything not named goes to 0)
    (0.0, dict()), (1.0, dict(determined=.3)), (1.6, dict(determined=.6)), (3.3, dict(determined=.4)), (3.75, dict(determined=.35)), (4.02, dict(determined=.95, press=.2)), (4.24, dict(determined=1, narrow=.45, squint=.2, press=.3)), (4.45, dict(determined=1, narrow=.65, squint=.35, press=.3)), (4.7, dict(determined=1, narrow=.55, squint=.25, press=.35)),
    (6.6, dict(determined=1, squint=.4)), (7.2, dict(determined=1, grit=.6)), (7.36, dict(determined=1, shout=.6)), (8.0, dict(determined=1, grit=.8)), (8.7, dict(determined=1, grit=.6)),
    (9.05, dict(determined=1, shout=.5)), (9.18, dict(determined=1, shout=1)), (9.30, dict(determined=1, shout=.9)), (9.6, dict(determined=1, grit=1)), (10.2, dict(determined=.8, grit=1, brow_inner=.2)),
    (10.36, dict(determined=.5, grit=.8)), (10.46, dict(wide=.9, jaw=.3)), (10.75, dict(wide=.4, grit=.6)), (10.95, dict(determined=1, grit=1)), (11.25, dict(determined=1, grit=.7)),
    (11.38, dict(determined=1, shout=1)), (11.60, dict(determined=1, grit=1)), (11.75, dict(determined=1, shout=.9)), (11.95, dict(determined=1, grit=1)), (12.12, dict(determined=1, shout=.8)),
    (12.4, dict(determined=1, grit=1)), (12.9, dict(determined=1, grit=.8)), (13.06, dict(determined=1, shout=1)), (13.35, dict(determined=1, grit=1)), (13.55, dict(determined=1, shout=.9)),
    (13.85, dict(determined=1, grit=1)), (14.20, dict(determined=1, grit=1)), (14.36, dict(determined=1, shout=1)), (14.48, dict(determined=.5, grit=1)), (14.62, dict(wide=.3, grit=.4)), (14.72, dict(wide=1, jaw=.18, brow_up=.3)), (14.86, dict(wide=1, jaw=.12, brow_up=.5)),
    (14.95, dict(wide=.7, shout=.9)), (15.3, dict(squint=.9, grit=1, brow_inner=.5)), (15.9, dict(squint=.8, grit=1, brow_inner=.4)), (16.6, dict(squint=.6, grit=1)), (16.9, dict(determined=.9, grit=1)),
    (17.5, dict(determined=.5, squint=.4, grit=.5)), (17.72, dict(pant=.45, squint=.3)), (17.95, dict(pant=1)), (18.2, dict(pant=.5, squint=.2)), (18.38, dict(pant=.55)),
    (18.55, dict(determined=1, press=.3)), (19.2, dict(determined=1, press=.6)), (19.4, dict(determined=1, grit=.5)), (19.52, dict(determined=1, grit=1)), (19.68, dict(determined=1, grit=1)),
    (19.80, dict(determined=.8, shout=1)), (20.30, dict(determined=.9, shout=1)), (20.50, dict(determined=1, grit=.7)), (20.9, dict(determined=1, press=.3)), (22.1, dict(determined=1)),
    (22.55, dict(determined=1, grit=.6)), (22.72, dict(determined=1, shout=.7)), (23.2, dict(determined=.7)), (23.9, dict(determined=1)), (24.15, dict(determined=1, shout=.8)), (25.4, dict(determined=1, shout=1)),
    (25.7, dict(determined=1, shout=.9)), (26.2, dict(determined=1, grit=1, look_l=.2)), (26.55, dict(determined=1, shout=.95, look_l=.4)), (26.9, dict(determined=1, shout=1, look_l=.5)), (27.15, dict(determined=1, shout=1, look_l=.5)), (27.3, dict(wide=.5, grit=.6)), (27.8, dict(determined=.8, grit=.8)),
    (28.15, dict(determined=1, grit=.8)), (28.30, dict(determined=1, shout=.9)), (28.5, dict(determined=1, grit=1)), (28.70, dict(determined=1, shout=1)), (29.0, dict(determined=1, grit=.7)),
    (29.13, dict(wide=.8, shout=.7)), (29.4, dict(squint=1, grit=1, brow_inner=.5)), (29.95, dict(squint=1, grit=1)), (30.3, dict(squint=.6, grit=.6)), (30.55, dict(determined=1, grit=.4)), (31.3, dict(determined=1, grit=.8)),
    (31.48, dict(determined=1, grit=1)), (31.57, dict(determined=1, shout=1)), (32.2, dict(determined=1, shout=.9)), (32.4, dict()), (35.4, dict(pant=.7)), (35.9, dict(pant=.35)), (36.3, dict(pant=.8)), (36.65, dict(pant=.15, gentle=.6)), (37.0, dict(gentle=1)), (41.0, dict(gentle=1))]
BLINK = [2.55, 3.40, 18.28, 36.05]          # closed at this moment
SHUT = [(37.55, 39.75)]                      # eyes closed in the bow

M = [(0, dict()), (32.3, dict()), (33.1, dict(wide=.4)), (33.75, dict(wide=.5, brow_up=.35)), (34.0, dict(brow_up=.2, kind=.3)), (34.30, dict(kind=.9, smile=.4)), (34.7, dict(kind=1, smile=.7)), (35.4, dict(kind=1, smile=.75)), (41, dict(kind=.9, smile=.5))]
MBLINK = [34.02]


def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def table(K, blinks, shut=()):
    names = {n for _, d in K for n in d}
    T = np.array([t for t, _ in K])

    def mk(n):
        v = np.array([d.get(n, 0.) for _, d in K])

        def f(t):
            i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2))
            return float(v[i] + (v[i + 1] - v[i]) * smooth((t - T[i]) / (T[i + 1] - T[i])))
        return f

    def lid(t):
        b = max([float(np.clip(1.45 - abs(t - x) / .075, 0, 1)) for x in blinks] + [0])
        for a, c in shut:
            b = max(b, float(smooth((t - a) / .3) * smooth((c - t) / .3)))
        return b
    d = {n: mk(n) for n in names}
    # the lids never close twice over
    for n in ('squint', 'determined', 'wide', 'shout'):
        if n in d:
            d[n] = (lambda g: lambda t: g(t) * (1 - lid(t) * (0 if g is None else 1) * .9))(d[n])
    d['blink_l'] = d['blink_r'] = lid
    return d


def hero():
    return table(H, BLINK, SHUT)


def master():
    return table(M, MBLINK, [(38.1, 40.2)])


def ramp(t, K):
    a = np.array(K, float)
    return float(np.interp(t, a[:, 0], a[:, 1]))


# the fire in the eyes of the mask: it flares with every crack and goes out just before the mask falls apart
MASK_EYES = [(0, 1), (9.18, 1), (9.24, 1.5), (9.8, 1), (31.56, 1), (31.62, 1.9), (31.9, .85), (32.38, .85), (32.42, 1.7), (32.62, .65), (32.70, .65), (32.74, 1.5), (32.88, .45), (32.96, 1.1), (33.07, .04), (41, .04)]


def mask_eyes(t):
    return ramp(t, MASK_EYES)


# the light in him: when hair and cloth stand up in its wind, and the tips of the hair glow
AWAKE = [(19.66, 0), (19.80, 1), (24.4, 1), (27.15, 1), (27.6, .55), (29.1, .45), (29.9, .15), (30.6, .5), (31.4, 1), (31.9, .9), (32.3, .5), (35.0, 0)]
CORE = [(0, .55), (3.9, .55), (4.32, 1.3), (6.6, 1.1), (7.2, 1.9), (7.5, 1.4), (9.0, 1.5), (9.2, 3), (9.7, 1.6), (10.3, 1.3), (11.38, 1.6), (11.42, 2.5), (11.6, 1.5), (11.76, 2.5), (11.95, 1.5), (12.12, 2.2), (12.3, 1.4), (14.0, 1.5),
        (14.3, 2.0), (14.9, 1.2), (15.6, .5), (17.7, .35), (18.5, .5), (19.3, .9), (19.5, 1.4), (19.54, 3.4), (20.9, 2.6), (22.0, 2.4), (24.5, 2.8), (25.5, 4), (27.1, 4), (27.4, 1.6), (28.7, 2.4), (29.2, 1.0), (30.4, .6), (31.3, 3.2), (31.58, 4), (32.3, 2.5), (35.4, .6), (41, .5)]


def core(t):
    return ramp(t, CORE)


def vent(t):
    return .8 * ramp(t, CORE) - .15


def vents_open(t):
    return ramp(t, [(0, 0), (6.8, 0), (7.15, 1), (7.8, .5), (9.0, .8), (9.21, 1), (9.7, .2), (10.4, .1), (11.0, .5), (14.0, .7), (15.0, 0), (19.4, 0), (19.54, 1), (27.3, 1), (28, .4), (30.7, .2), (31.2, 1), (32.3, .8), (35.4, 0), (41, 0)])
