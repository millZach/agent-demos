"""The clock of the ending (film seconds 18.6 to 28.0): camera, and every value of the look that changes. Only numpy and scipy, so Blender can read it too."""
import numpy as np
from layout import SHOTS, MOON, WHOLE, cam_axes, CAM

import os
FIRST, LAST, FPS = 18.6, 28.0, float(os.environ.get('FPS', 30))          # pictures a second: 30 for the rough version, FPS=60 for the final
pic = lambda t: int(round(t * FPS)) + 1          # the picture at a film second
K0, K1, LATE = pic(FIRST), pic(LAST) - 1, pic(22.2667)          # first and last picture of the ending, first one of its late part
S = np.array([694.125, 4773.375, 1127.276])          # the summit, where the cloth is caught
T_TEAR, TEAR_TIME = 20.86, .11                       # the tear starts at the upper hem and runs to the lower one
T_SLIP, T_FREE = 21.95, 22.62                        # the hole creeps up the horn, and is off it
COOL = tuple(float(q) for q in os.environ.get('COOL', '24.45,26.15').split(','))          # the gold cools to ivory and then to silver: only once the edges have curled under. From 23.7 to 26.0 the scrap was cream while it was still a rag, and looked like whipped cream
T_MOON = 26.6                                        # from here on it is the moon of the still, in its place


def ss(t, a, b): t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def s5(t, a, b): t = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return t**3 * (t * (6 * t - 15) + 10)


def glide(t, a, b, up, down):
    """0 to 1 from a to b: speed rises over `up` seconds, stays, and falls over `down` seconds, all without a corner."""
    q = np.linspace(a, b, 2001); v = ss(q, a, a + up) * (1 - ss(q, b - down, b)); c = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)]; return np.interp(t, q, c / c[-1])


# ---------- the camera: once around the west side of the summit ----------
R_KEYS = np.array([(20.2, 202.), (20.45, 189.), (20.7, 177.), (21.0, 163.), (21.4, 143.), (21.9, 119.), (22.35, 108.), (22.8, 111.), (23.3, 134.), (24., 186.), (24.7, 236.), (25.4, 275.), (26.1, 299.), (26.7, 308.), (27.2, 310.5), (28., 313.), (30., 317.)])          # in towards the scrap while it is alone, out again as it rises
B0, B1 = 191.4, 335.4          # where the camera stands, seen from the summit (degrees from north, over west)
OFF0, OFF1 = 16.9, -25.6       # where the horn stands in the picture: degrees to the right of its middle


def orbit(t):
    from scipy.interpolate import PchipInterpolator
    e = float(glide(t, 20.75, 27.0, 2.0, 2.9)); e2 = float(glide(t, 20.95, 26.9, 2.0, 2.7)); slow = .55 * max(t - 26.2, 0)**2 / (max(t - 26.2, 0) + 1.2)
    r = float(PchipInterpolator(*R_KEYS.T)(t)); b = np.radians(B0 + (B1 - B0) * e + slow); z = 1092 + 3 * ss(t, 20.2, 20.7) + 13. * float(glide(t, 20.6, 27., 2.2, 2.6)) + .5 * max(t - 26.6, 0); yaw = np.degrees(b) - 180 - (OFF0 + (OFF1 - OFF0) * e2) - .25 * slow
    pitch = 1.5 + 9. * float(glide(t, 20.9, 23.2, 1.1, 1.0)) - 13.2 * float(glide(t, 23.1, 27.1, 1.6, 1.9)); lens = 29 - 5 * float(ss(t, 21.8, 26.4)); return S[0] + r * np.sin(b), S[1] + r * np.cos(b), z, yaw, pitch, lens


def keys():
    """The rows of WHOLE (layout.py) from 20.2 s on."""
    K = WHOLE[WHOLE[:, 0] <= 20.21]; T = np.r_[np.arange(20.4, 28.01, .2), 28.6, 29.2]; return np.vstack([K, [(t, *orbit(t)) for t in T]])


_T = {}


def cam(t):
    """As flight() in layout.py with FLY=whole, with the new keys."""
    if not _T:
        from scipy.interpolate import PchipInterpolator, Akima1DInterpolator; from scipy.ndimage import gaussian_filter1d
        K = keys(); q = np.arange(16., 29.2, 1 / 120); _T['t'], _T['v'] = q, gaussian_filter1d(PchipInterpolator(K[:, 0], K[:, 1:])(q), 30., axis=0, mode='nearest')
    v = [float(np.interp(t, _T['t'], _T['v'][:, k])) for k in range(6)]; return dict(pos=np.array(v[:3]), yaw=v[3], pitch=v[4], lens=v[5])


def way(az, el): a, e = np.radians(az), np.radians(el); return np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
def aim(v): v = np.asarray(v, float); return float(np.degrees(np.arctan2(v[0], v[1]))), float(np.degrees(np.arctan2(v[2], np.hypot(v[0], v[1]))))


# ---------- what changes in the look ----------
def run(t): x = max(float(t) - T_TEAR - TEAR_TIME / 2, 0); return 70 * x + 1300 * x**2 + 900 * x**3          # metres the torn end of the band has run
_far = {}


def values(t):
    """evening: what the band still gives of the evening. cool: 0 gold, 1 silver. ball: how much the scrap is already drawn as the moon. moon: moonlight on the land. glow: what light the scrap still throws on the rock. size, closed, moon_from: how much larger than life it is, how far the tear has fallen shut, where its light comes from (data/fin/shape/net.npz, by fin_shapes.py)."""
    if not _far:
        from layout import DATA; import os; p = f'{DATA}/fin/{os.environ.get("SHAPES", "shape")}/net.npz'
        if os.path.exists(p): q = np.load(p); _far.update(t=q['clock'], size=q['size'], way=q['way'])
        else: _far.update(t=np.array([0., 99.]), size=np.ones(2), way=np.array([way(192, 12.8)] * 2))
    mf = np.array([np.interp(t, _far['t'], _far['way'][:, k]) for k in range(3)])
    edge_on = float(ss(t, 22.95, 23.2) * (1 - ss(t, 23.5, 23.95)))          # as it tumbles the light only grazes it: it must not go grey for that half second
    return dict(evening=float(1 - s5(t, T_TEAR + .12, T_TEAR + 2.5)), cool=float(ss(t, *COOL)), ball=float(ss(t, 24.9, 26.6)), moon=float(ss(t, 24.0, 26.5)**1.4), seas=float(ss(t, 24.9, 26.6)), glow=float(1 - ss(t, T_FREE + .1, T_FREE + 1.7)), shine=(1. + .8 * float(ss(t, T_TEAR + .05, T_TEAR + .8))) * (1 + .65 * edge_on), open=.72 - .16 * edge_on - .24 * float(ss(t, T_TEAR + .1, T_TEAR + .9)) - .26 * float(ss(t, 23.6, 25.4)), size=float(np.interp(t, _far['t'], _far['size'])), closed=2.2 * float(ss(t, T_FREE + .05, T_FREE + .9)), moon_from=mf / np.linalg.norm(mf))
