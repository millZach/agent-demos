"""The sky. Its brightness comes from the silk: a low glow over the day side, night to the right and overhead."""
import os
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

SHOT = os.environ.get('SHOT', 'ridge')


def ss(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


STOPS = np.array([0, 1.0, 2.6, 4.8, 7.4, 10.5, 15, 24, 45, 90.]); FINE = np.linspace(0, np.sqrt(90), 1800)      # degrees above the horizon


def even(c):
    """Colours between the stops without a bend that shows as a band in the sky."""
    return np.exp(gaussian_filter1d(PchipInterpolator(np.sqrt(STOPS), np.log(np.array(c)))(FINE), 26, axis=0, mode='nearest'))


DAY = even([(1.38, .68, .24), (1.22, .64, .28), (.82, .50, .32), (.40, .335, .33), (.185, .205, .285), (.080, .110, .200), (.034, .055, .125), (.016, .029, .074), (.009, .018, .050), (.007, .014, .042)])
NIGHT = even([(.034, .045, .074), (.032, .044, .074), (.028, .041, .072), (.024, .037, .068), (.020, .032, .062), (.0165, .028, .055), (.013, .023, .047), (.010, .018, .039), (.008, .014, .032), (.007, .012, .028)])


def parts(d, late=0.):
    """Glow of the day side, the night under it, and how much of each, for unit directions (..., 3). late: 0 the wide evening of the ridge, the lake and the village, 1 the little that is left at the summit."""
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])); el = np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1))); e = np.maximum(el, 0)
    s = np.sqrt(e); D, N = (np.stack([np.interp(s, FINE, c[:, k]) for k in range(3)], -1) for c in (DAY, NIGHT))
    a = (az + 180) % 360 - 180; side = ss(a, 27 + e * .4, -30 - e * .5) * ss(np.abs(a), 178, 105); far = .20 * ss(np.abs(a - 12), 40, 0) * np.exp(-e / 2.2)     # a last warm trace just past the hem
    last = .62 * np.exp(-np.abs((a + 21) / (13 + 1.0 * e))**1.7) * np.exp(-e / 4.6) + .055 * np.exp(-((a + 21) / 60)**2) * np.exp(-e / 7)      # all that is left of the evening, where the band leaves the earth
    if SHOT == 'band': side, far = last, 0
    elif late > 0: side, far = side * (1 - late) + last * late, far * (1 - late)
    if SHOT == 'moon': side = far = 0 * a
    w = np.clip(side + far * (1 - side), 0, 1)[..., None]; below = np.where((el < 0)[..., None], np.clip(1 + el / 14, .18, 1)[..., None], 1.); return D, N, w, below


def sky(d, late=0.): D, N, w, b = parts(d, late); return (N * (1 - w) + D * w) * b


WARM_EVENING = even([(1.70, 1.02, .48), (1.55, .98, .52), (1.22, .88, .58), (.86, .74, .62), (.58, .60, .64), (.42, .49, .61), (.30, .395, .56), (.215, .31, .49), (.15, .235, .41), (.11, .185, .35)])
COOL_EVENING = even([(1.10, .74, .52), (1.02, .72, .55), (.82, .65, .58), (.60, .56, .60), (.44, .48, .59), (.34, .41, .56), (.25, .335, .51), (.185, .27, .45), (.13, .205, .38), (.10, .165, .33)])


def sky_at(d, T):
    """The sky of the whole film, T in film seconds. While the silk lies over everything it is a bright evening; as the silk leaves it darkens, first overhead and last above the horizon, to the sky of the stills."""
    if T > 9.5: return sky(d, float(ss(T, 17.0, 19.5)))          # on the way up to the summit the wide silk leaves over the horizon, and the evening shrinks to the glow behind the last band
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])); el = np.maximum(np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1))), 0); s = np.sqrt(el); W, C = (np.stack([np.interp(s, FINE, c[:, k]) for k in range(3)], -1) for c in (WARM_EVENING, COOL_EVENING))
    a = (az + 180) % 360 - 180; k = ss(a, 75, -95)[..., None]; early = (C * (1 - k) + W * k) * parts(d)[3]; go = 5.4 - 2.8 * ss(el, 0, 40); e = (1 - ss(T, go, go + 3.8))[..., None]; return np.exp(np.log(np.maximum(sky(d), 1e-6)) * (1 - e) + np.log(np.maximum(early, 1e-6)) * e)


def dome(d, glow=.10, late=0.): D, N, w, b = parts(d, late); return (N * (1 - w) + (N + D * glow) * w) * b      # light that falls on the land where the silk has gone


def equirect(f=sky, w=1024):
    """As Blender's world texture wants it: rows from below to above."""
    h = w // 2; u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h; t = -(u - .5) * 2 * np.pi; p = (v - .5) * np.pi; T, P = np.meshgrid(t, p)
    return f(np.stack([np.cos(P) * np.cos(T), np.cos(P) * np.sin(T), np.sin(P)], -1))
