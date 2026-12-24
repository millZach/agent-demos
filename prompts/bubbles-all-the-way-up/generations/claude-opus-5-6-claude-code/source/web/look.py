"""All decisions about the web in one place: how it moves, how bright and how large its grains are, when the skin turns wet. Pure numpy, shared by web/splat.py (grains) and web/place.py (soap)."""
import numpy as np, cam
from cam import path
S = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
SLIDE = -cam.STILL[:3, 0] * .9 + cam.STILL[:3, 1] * .4            # towards this side the mirrored planet comes from
def mine(t):
    """HAND-OVER of the grains. galaxy and web draw the very same grains by the same rules. Until 50.2 s galaxy draws them all (it gives the large ones a shape), from 50.9 s on web does. In between each draws its share of their light:
    web multiplies it by mine(t), galaxy by 1 - mine(t), so the sum never changes"""
    return float(S(t, 50.2, 50.9))
def light(t): return float(.022 - .010 * S(t, 50.9, 52.4))       # light of a grain (still 5 had .040)
def exposure(t): return 4.35 + .05 * float(S(t, 52.4, 54.4))                                    # stops, the same as still 5 (still 1 has 4.4)
def size(w):
    """how large a grain is, against its size in still 5. w = width of the view in mm: far earlier the grains must stay grains, not balls"""
    return float(np.clip(w / 13.5, 1e-4, 1) ** .78)
def lift(t): return float(.75 * (1 - S(t, 50.6, 52.6)))          # early on the far web is a little brighter than distance allows, or the sky would be empty
def gather(t): return float(1 - S(t, 49.0, 51.8))                # 1 = grains still loose, 0 = all on their threads
def wide(t):
    """how much thicker a thread is while its grains are loose, beside 1 (galaxy/draw.py and web/splat.py multiply it by gather). Six times as thick until 48.9 s, as thin as at last from 50.7 s: so the knot has a heart at 50.0 s and the far strings show at 50.4 s, before that it looked like blowing sand. In between it shrinks by equal shares, always more slowly than everything shrinks anyway because we back away (1.5 against 1.6 a second): nobody sees threads shrink"""
    return float((6. ** (1 - S(t, 48.9, 50.7)) - 1) / max(gather(t), .02))
def dust(t): return float(.16 * S(t, 50.6, 52.0))                 # how much of the finest grains is there before the front comes: they make the walls visible
def colour(w):
    """blue and white in the threads, gold in the clusters (as lead/still5.py)"""
    x = np.array([0., .35, .60, 1.]); c = np.array([(.36, .58, 1.), (.66, .80, 1.), (1., .88, .68), (1., .60, .28)]); return np.stack([np.interp(w, x, c[:, i]) for i in range(3)], 1)
# ---------------------------------------------------------------- rooms that swell and press against each other, until the moving foam of foam/move.py is there. mm
_R = [(-4.6, 6.0, .6, 5.4), (5.6, 5.5, 3.6, 4.8), (4.6, 5.3, -5.6, 4.2), (-3.4, 5.4, -9.2, 3.9), (-13.6, 6., -3.4, 4.4), (-9.5, 3.5, 5.5, 3.4), (.8, 3.2, 6.6, 3.), (-1.2, 2.6, -3.4, 2.8), (-8.2, 2.6, -2.2, 2.6), (-7., 16., 9., 9.), (4., 20., -7., 10.), (-14., 24., -8., 11.)]
_P = [(.10, 7.1, .3), (.08, 6.2, 2.1), (.10, 6.8, 4.0), (.08, 5.9, 1.2), (.09, 7.6, 5.1), (.12, 5.2, 3.3), (.12, 5.6, .9), (-.10, 4.9, 2.6), (.12, 5.4, 4.6), (.09, 8.2, 1.), (.10, 9.1, 3.), (.08, 8.8, 5.)]
def rooms(): return np.array(_R, float)
def swell(t):
    """each room grows slowly to its size in still 1, one after the other, and is there when the skin begins to shine"""
    return np.array([-abs(a) * 1.25 * (1 - float(S(t, 49.4 + .25 * (f % 1.7), 52.3 + .35 * (f % 1.3)))) for a, p, f in _P])
