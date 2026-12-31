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


def parts(d):
    """Glow of the day side, the night under it, and how much of each, for unit directions (..., 3)."""
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])); el = np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1))); e = np.maximum(el, 0)
    s = np.sqrt(e); D, N = (np.stack([np.interp(s, FINE, c[:, k]) for k in range(3)], -1) for c in (DAY, NIGHT))
    a = (az + 180) % 360 - 180; side = ss(a, 27 + e * .4, -30 - e * .5) * ss(np.abs(a), 178, 105); far = .20 * ss(np.abs(a - 12), 40, 0) * np.exp(-e / 2.2)     # a last warm trace just past the hem
    if SHOT == 'band': side = .62 * np.exp(-np.abs((a + 21) / (13 + 1.0 * e))**1.7) * np.exp(-e / 4.6) + .055 * np.exp(-((a + 21) / 60)**2) * np.exp(-e / 7); far = 0      # all that is left of the evening, where the band leaves the earth
    if SHOT == 'moon': side = far = 0 * a
    w = np.clip(side + far * (1 - side), 0, 1)[..., None]; below = np.where((el < 0)[..., None], np.clip(1 + el / 14, .18, 1)[..., None], 1.); return D, N, w, below


def sky(d): D, N, w, b = parts(d); return (N * (1 - w) + D * w) * b


def dome(d, glow=.10): D, N, w, b = parts(d); return (N * (1 - w) + (N + D * glow) * w) * b      # light that falls on the land where the silk has gone


def equirect(f=sky, w=1024):
    """As Blender's world texture wants it: rows from below to above."""
    h = w // 2; u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h; t = -(u - .5) * 2 * np.pi; p = (v - .5) * np.pi; T, P = np.meshgrid(t, p)
    return f(np.stack([np.cos(P) * np.cos(T), np.cos(P) * np.sin(T), np.sin(P)], -1))
