"""What happens in the foam, and when. Times come from src/events.py, places are bubbles of still 1 (numbers of out/foam_d.npz)."""
import os, sys; sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")]
import numpy as np
from events import WHEN
W = lambda k: WHEN[k] + (57.6 if WHEN[k] < 6 else 0.)
STILL = 57.6; RIM = 107.                                    # mm: radius of the sheet of suds
# ---------------------------------------------------------------- still 1's camera, to turn a place in that picture (2560x1440) into millimetres
def still_camera():
    ax, az, d, lens, roll = -5., 1.5, 62., 92., np.radians(6); at = np.array([ax + .14 * d, -d, az - .05 * d]); f = np.array([ax, 5., az]) - at; f /= np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); return at, f, s * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - s * np.sin(roll), lens
def on_plane(x, y, depth=0.):
    """the point (mm) that pixel x, y of still 1 shows, on the plane y = depth"""
    at, f, s, u, lens = still_camera(); d = f + s * ((x - 1280) / 2560 * 36 / lens) - u * ((y - 720) / 2560 * 36 / lens); return at + d * ((depth - at[1]) / d[1])
_xz = lambda x, y: tuple(on_plane(x, y)[[0, 2]])
# ---------------------------------------------------------------- kind: split = one bubble of still 1 was two until then; front = a small extra one on the front bursts into the air;
#                                                                  burst = a bubble of still 1 bursts into the air; tunnel = the same, but a wet tube stays between its neighbours a and b (foam/tunnel.py) and breaks at `pinch`
POPS = [dict(name="pop_1", t=W("pop_1"), kind="front", at=_xz(470, 560), r=1.15),
        dict(name="pop_2", t=W("pop_2"), kind="split", of=154, normal=(1., .25, .45), off=.35, bend=.03),
        dict(name="pop_3", t=W("pop_3"), kind="front", at=_xz(880, 960), r=.80),
        dict(name="pop_4", t=W("pop_4"), kind="tunnel", of=285, a=262, b=164, pinch=W("tunnel"), dry=.55),
        dict(name="pop_5", t=W("pop_5"), kind="burst", of=12)]
HOLE = .045                                                 # seconds a hole needs from its first point to the edge
# ---------------------------------------------------------------- the breath
def breath(t):
    a, b = WHEN["breath"]; u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return np.sin(np.pi * u ** .8) ** 2
def _rate(t): return .0075 + .017 * breath(t)               # how much the whole foam grows in a second
_g = np.arange(48., 62.6, .01); _s = np.exp(np.r_[0, np.cumsum(_rate(_g[:-1] + .005)) * .01]); _s /= np.interp(STILL, _g, _s)
def grown(t): return float(np.interp(t, _g, _s))            # size of everything, 1 at 57.6 s
_WALL = 11.89, .08445, .008312, .001793, .001624, -.0003372; _MID = -4.172, 1.204        # where nest's wall runs (foam/wallfit.py works it out from nest/wall.py), in the frame of still 1, mm from the point the film backs away from
NEST = np.array([[.08571, .12975, -.98784], [-.13104, .98434, .11792], [.98766, .11934, .10137]]); UNIT = 1.2488       # nest's frame seen from the place foam (point @ NEST = right, away, up there), and its unit in metres
def under(P):
    """P: points in the place foam, metres -> 1 where nest leaves its wall away for my sheet, 0 where its wall is there: the same formula as in nest/place.py, build(), so that both edges fit together"""
    w = P @ NEST / UNIT; r = np.hypot(w[:, 0], w[:, 2]) + .004 * np.sin(150 * w[:, 0] + 2) * np.sin(170 * w[:, 2]) + .003 * np.sin(370 * w[:, 0] + 1) * np.sin(330 * w[:, 2] + 2); u = np.clip((.098 - r) / .018, 0, 1); return u * u * (3 - 2 * u)
def bend(V):
    """the sheet lies on a wall of the much larger bubble in nest; flat where still 1 is. Its outer part is stretched by a seventh, so that it reaches as far as nest's wall is left away (12 cm)"""
    x, z = V[:, 0] - _MID[0], V[:, 2] - _MID[1]; r = np.hypot(x, z); u = np.clip((r - 14.) / 76., 0, 1); k = _WALL; V[:, 1] += (u * u * (3 - 2 * u) * (k[0] + k[1] * x + k[2] * z + k[3] * x * x + k[4] * z * z + k[5] * x * z)).astype(V.dtype)
    u = np.clip((r - 30.) / 60., 0, 1); q = .15 * u * u * (3 - 2 * u); V[:, 0] += (q * x).astype(V.dtype); V[:, 2] += (q * z).astype(V.dtype); return V
WALL, MID = _WALL, _MID                                                                   # for foam/carry.c.txt, which does the same as bend()
