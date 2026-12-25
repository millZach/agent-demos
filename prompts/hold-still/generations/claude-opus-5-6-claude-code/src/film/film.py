"""Hold Still: the one clock, the one set of sizes. Only the lead changes this file.
Units are metres. Origin = centre of the General Sherman Tree at ground level. +X east, +Y north, +Z up.
year: a plain number, 2026.5 = summer 2026. BC years: 181 BC = -180.0, 1 BC = 0.0 (so differences are true years).
age = years since the fire of 181 BC = year + 180.
"""
import numpy as np

FPS, LENGTH = 60, 45.0
W, H = 2560, 1440
TODAY = 2026.45
AGE_TODAY = 2206.0

# --- how the tree grows ------------------------------------------------------------------------
# years since the fire -> height of the living tip in metres (published sizes up to 100 years and today, estimates between)
_H = np.array([(0.0, 0.0), (0.45, 0.02), (1.0, 0.09), (2.0, 0.28), (4.0, 0.8), (7.0, 1.9), (10.0, 3.2), (15.0, 6.2), (25.0, 12.5), (40.0, 21.5), (60.0, 32.0), (80.0, 40.0), (100.0, 46.0),
               (150.0, 57.0), (259.0, 70.0), (380.0, 76.5), (500.0, 80.0), (700.0, 82.8), (879.0, 83.8), (3000.0, 83.9)])


def height(a):
    return np.interp(a, _H[:, 0], _H[:, 1])


def tip_age(z):
    """age at which the tip passed height z: wood at height z only exists after that"""
    return np.interp(z, _H[:-1, 1], _H[:-1, 0])


# today's trunk, mean radius over bark at height z (31.1 m around at the ground, 7.7 m wide at chest height, 5.3 m at 18.3 m, 4.3 m at 54.9 m)
_R = np.array([(0.0, 4.95), (0.5, 4.45), (1.4, 3.85), (3.0, 3.45), (6.0, 3.10), (10.0, 2.88), (18.3, 2.65), (30.0, 2.45), (39.6, 2.33), (54.9, 2.15), (65.0, 1.55), (73.0, 0.95), (79.0, 0.52), (82.5, 0.24), (83.8, 0.10)])


def radius_today(z):
    return np.interp(z, _R[:, 0], _R[:, 1])


def radius(z, a):
    """mean trunk radius over bark at height z for a tree a years after the fire. Only ever grows; zero above the tip."""
    z = np.asarray(z, float); t0 = tip_age(np.minimum(z, 83.79)); k = np.clip((a - t0) / np.maximum(AGE_TODAY - t0, 1.0), 0.0, None)
    return radius_today(z) * k ** 0.625


# --- where things stand (compass degrees, clockwise from north, seen from the tree) --------------
HOLLOW_AZ = 199.0     # one-shot version: turned to the camera (it looks from compass 181), 18 degrees left of the middle as in the photographs of 1905 to 1913. In nature: the tall black fire hollow faces EAST: photograph of 2017 from compass 76 and a dent in the laser scan from compass 78 to 113, up to 9 m high
PHOTO_AZ = 78.0       # where the photographers of 1905, 1911 and 1913 stand: the hollow lies 18 degrees left of the middle of the trunk, as in the photographs
TODAY_AZ = 162.0      # downhill side; the foil photograph of 2021 was taken from here, 15 m from the centre, eye 2 m above the scanned ground (fitted by trunk)


def polar(az, r):
    b = np.radians(az)
    return np.array([np.sin(b) * r, np.cos(b) * r])


# --- the clock ---------------------------------------------------------------------------------------
# HS_TOP=1: at 11.72 s the world stands still for HOLD seconds while the top of our tree breaks off and falls (topfall.py). Everything else keeps its old second t (0 to 45);
# only the pictures are counted in seconds T of the finished film (0 to 48.2). now(T) is called once for every picture and gives the old second
import os as _o
HOLD0, HOLD, CAM0 = 11.72, 3.2 if _o.environ.get("HS_TOP") == "1" else 0., 10.8; _pic = [-99., -99.]
def now(T): _pic[:] = [T if T <= HOLD0 else max(HOLD0, T - HOLD), T]; return _pic[0]
def now_t(): return _pic[0]
def real0(q): return np.where(np.asarray(q, float) <= HOLD0, q, np.asarray(q, float) + HOLD)
def real(q):
    """second of the finished film for the old second q; close to the picture being drawn it follows that picture through the time in which the world stands still"""
    t, T = _pic; return T + (q - t) if abs(q - t) < .3 else float(real0(q))


# --- the camera (flow plan by Astra, notes/flow.md) ---------------------------------------------
# Every curve runs through (second, value) points and eases with a half cosine in between. Speeds are summed up, so nothing ever jerks.
_ST = 600                                                                  # steps a second
_T = np.arange(int(LENGTH * _ST) + 1) / _ST


def ease(points, t):
    p = np.array(points, float); t = np.asarray(t, float); i = np.clip(np.searchsorted(p[:, 0], t, "right") - 1, 0, len(p) - 2); u = np.clip((t - p[i, 0]) / (p[i + 1, 0] - p[i, 0]), 0, 1)
    return p[i, 1] + (p[i + 1, 1] - p[i, 1]) * (1 - np.cos(np.pi * u)) / 2


def glide(points, t, s=.3):
    """like ease, but with an even middle: no hurry halfway"""
    p = np.array(points, float); t = np.asarray(t, float); i = np.clip(np.searchsorted(p[:, 0], t, "right") - 1, 0, len(p) - 2); u = np.clip((t - p[i, 0]) / (p[i + 1, 0] - p[i, 0]), 0, 1)
    f = lambda v: np.where(v < s, v / 2 - s / (2 * np.pi) * np.sin(np.pi * np.minimum(v, s) / s), v - s / 2); q = np.where(u <= .5, f(u), (1 - s) - f(1 - u)) / (1 - s)
    return p[i, 1] + (p[i + 1, 1] - p[i, 1]) * q


def _sum(points, start, t0):
    v = ease(points, _T) * (_T >= t0) * (_T <= points[-1][0] + 1e-9); return start + np.concatenate([[0.], np.cumsum((v[1:] + v[:-1]) / 2) / _ST])


CLICKS = (27.90, 29.50, 31.10, 43.90)                                      # shutters of 1905, 1911, 1913 and the phone
_k2 = (TODAY_AZ - PHOTO_AZ) / 120.                                          # from the photographers' side to the visitors' side
AZ = _sum([(3.5, 0), (6.0, 3), (12.5, 3), (14.2, 18), (15.75, 39), (17.95, 39), (18.45, 17.5), (21, 17.5), (22.45, 10), (24, 10), (24.65, 39), (27.15, 39), (27.8, 0), (31.35, 0), (32.15, 34 * _k2), (34.44375, 34 * _k2), (35.15, 10 * _k2), (36.5, 5 * _k2), (37.6, 0)], 0., 3.5)
AZ = AZ + PHOTO_AZ + 360. - AZ[int(28 * _ST)]                               # one lap that ends exactly where the photographers stand
# trees left out so that one can see: place, from year, to year. Four stand right before the last camera; the young giant hung yellow branches into the row of 1913
OUT = ((7.8, -55.8, 2022, 2100), (-5.8, -27.8, 2022, 2100), (12.8, -52.8, 2022, 2100), (12.2, -41.8, 2022, 2100), (-15.8, -19.8, 1866, 1990))


def out(F, year):
    """which trees of green.forest are left out in that year"""
    m = np.zeros(len(F["x"]), bool)
    for x, y, a, b in OUT: m |= (np.hypot(F["x"] - x, F["y"] - y) < .8) & (a <= year <= b)
    return m


END_R, END_Z = 84.0, -4.1                                                 # the last view: 84 m away, a little above the grass of the meadow, looking up (3.4 m over the scanned ground)
END_AZ = 181.0                                                             # the only side from which the whole tree is free to see today: the meadow gap to the south (measured with rays through the laser scan)
AZ = AZ + ease([(38.45, 0), (40.05, END_AZ - TODAY_AZ)], _T)                # done before the tree that stands at (4, -35)
PITCH = ease([(0, -4), (.5, -4), (1.75, -14.5), (2.55, -12), (3.5, -6), (4.35, -4), (5.2, 0), (9, 0), (10.25, 5), (11.6, -5.5), (13.7, -6), (14.7, -10), (15.55, -2), (16.6, 2), (17, 2), (18.45, -5), (21, -6), (23.3, -9), (24, -9), (24.65, -5), (25.95, 1), (26.3, 0), (27.9, -.6), (29.5, -2.4), (31.1, -3.1), (31.35, -3.1), (32.4, -3.2), (33, 0), (34.15, 8), (34.95, 0), (36.3, -.5), (37.45, 8.5), (38.5, 8.5), (41.5, 22.3), (43.4, 21.9)], _T)
LENS = ease([(0, 44), (1, 44), (2, 39), (3.5, 33), (4.65, 25), (6, 30), (9, 30), (10.7, 23), (11.6, 24), (13, 26), (15.25, 20), (17, 23), (18.45, 22), (24, 22), (25.2, 25), (26, 25), (27.9, 46), (29.5, 47), (31.1, 48), (31.35, 48), (32.55, 32), (34.1, 22), (35.3, 24), (37.7, 28), (38.5, 28), (43.3, 18.9)], _T)
_c = lambda x: (1 - np.cos(np.pi * np.clip(x, 0, 1))) / 2


# how far the ground under the camera lies above the tree's foot, every half second from 14 s on (smoothed from the laser scan by lead_floor.py; blends in while the camera falls, stands still for the three photographs, blends out on the last rise)
FLOOR = np.array([0, .10, -.16, -.73, -1.21, -1.53, -1.68, -1.66, -1.54, -1.38, -1.20, -1.01, -.80, -.62, -.46, -.33, -.20, -.08, .05, .20, .38, .63, .95, 1.34, 1.70, 1.92, 1.95, 1.88, 1.82, 1.80, 1.80, 1.80, 1.80, 1.80, 1.80, 1.68, 1.28, .70, .05, -.53, -1.01, -1.39, -1.64, -1.78, -1.86, -1.90, -1.92, -1.94, -1.95, -1.95, -1.80, -1.40, -.95, -.50, -.20, 0, 0, 0])


def _floor(t):
    u = np.clip((float(t) - 14.) / .5, 0, len(FLOOR) - 1.001); i = int(u); s = u - i; a, b, c, d = (FLOOR[min(max(j, 0), len(FLOOR) - 1)] for j in (i - 1, i, i + 1, i + 2)); return b + .5 * s * (c - a + s * (2 * a - 5 * b + 4 * c - d + s * (3 * (b - c) + d - a)))


def _place():
    r1 = _sum([(0, 0), (.6, .002), (1.6, .015), (2.3, .025), (2.9, .03), (3.5, .10)], .0102, 0.); z1 = .005 + .85 * (1 - np.sin(np.pi / 2 * np.clip(_T / 1.65, 0, 1))) + .020 * _c((_T - 1.65) / 1.85)
    r2 = _sum([(3.5, .1), (4.1, .55), (4.6, 2.5), (5.3, 3.25), (8.6, 3.25), (10.2, 2.5), (11.65, 0)], .0888, 3.5); z2 = _sum([(3.5, 0), (4.1, .45), (4.5, 2.5), (4.95, 10), (5.55, 17), (9, 17), (9.9, 0), (10.75, -19.25), (11.6, 0)], .025, 3.5)
    q = np.clip(_T - 11.6, 0, 3.9); v = 9.81 * q * (1 - _c((q - 3.085996465) / .814003535)); fall = np.concatenate([[0.], np.cumsum((v[1:] + v[:-1]) / 2) / _ST])
    r3 = ease([(11.65, r2[int(11.65 * _ST)]), (16.6, 12.8), (20, 12.8), (23.7, 12.2), (27.9, 20), (31.35, 20), (34.55, 16.8), (37.3, 15.0)], _T); z0 = z2[int(round(11.6 * _ST))]; z3 = 1.6 + (z0 - 1.6) * (1 - fall / fall[int(15.5 * _ST)])
    v4 = (END_R - 15.) / 3.875; r4 = _sum([(38.5, 0), (39.6, v4), (42.4, v4), (43.45, 0)], 15.0, 38.5); u4 = np.clip((r4 - 15.) / (END_R - 15.), 0, 1); fl = np.array([_floor(x) if x >= 38.4 else 0. for x in _T]); z4 = 1.6 + _floor(38.5) + (END_Z - 1.6 - _floor(38.5)) * u4 + .6 * np.sin(np.pi * u4) ** 2 - fl      # back over the fence and the meadow, always about 3 m above the falling ground, while the eye climbs up the trunk to the crown
    R = np.where(_T < 3.5, r1, np.where(_T < 11.65, r2, np.where(_T < 38.5, r3, r4))); Z = np.where(_T < 3.5, z1, np.where(_T < 11.6, z2, np.where(_T < 38.5, z3, z4)))
    return R, Z


RAD, ZED = _place()
def camera(t):
    """film second -> (place xyz in metres, yaw = compass the camera looks to, pitch in degrees, lens in mm)"""
    i = np.clip(t, 0, LENGTH); az, r, z, p, f = (float(np.interp(i, _T, a)) for a in (AZ, RAD, ZED, PITCH, LENS)); x, y = polar(az, r); return np.array([x, y, z + _floor(i)]), az + 180., p, f


# --- what happens when (seconds) ---------------------------------------------------------------
BEATS = [(0.0, "seed"), (3.5, "rise"), (9.0, "sky"), (11.5, "storm"), (15.5, "hollow"), (18.45, "camp"), (24.0, "colony"),
         (26.6, "photos"), (31.35, "empty"), (35.0, "night"), (38.5, "dawn"), (45.0, "end")]

# film second -> year (straight lines between the points; only ever forward). From 3.5 to 9 the year follows the growing tip, which stays level with the camera.
_k = np.arange(3.55, 8.99, .05)
YEAR = np.array([(0.0, -180.45), (1.6, -180.35), (3.5, -179.5)] + [(float(s), float(tip_age(np.interp(s, _T, ZED)) - 180 + .010714286)) for s in _k] + [
    (9.0, 84.828), (10.3, 360.0), (11.35, 698.6), (11.5, 699.55), (15.5, 699.62), (15.95, 802.0), (16.4, 905.0), (16.85, 1005.0), (17.3, 1130.0), (17.8, 1297.0), (18.45, 1400.5), (19.8, 1400.75), (20.6, 1857.45), (21.0, 1858.15), (21.65, 1858.65),
    (21.9, 1864.4), (22.4, 1864.76), (22.9, 1865.4), (24.0, 1879.5), (24.45, 1885.5), (25.2, 1890.1), (25.5, 1890.8), (26.1, 1903.6), (26.6, 1903.75), (27.1, 1905.25), (28.25, 1905.65), (28.8, 1911.5), (29.85, 1911.7),
    (30.35, 1913.5), (31.35, 1913.65), (31.93, 1913.95), (32.08, 1924.3), (32.25, 1924.44), (32.62, 2005.7), (32.72, 2006.02), (35.0, 2006.08), (35.5, 2019.5), (36.8, 2019.8), (37.2, 2021.70), (38.5, 2021.75), (39.0, 2024.38), (41.0, 2024.42),
    (42.0, 2026.4), (45.0, 2026.45)])


def year(t):
    return float(np.interp(t, YEAR[:, 0], YEAR[:, 1]))


def age(yr):
    return float(yr) + 180.0


LABEL = [((25.2, 25.68, 26.1), (1890.1, 1903.05, 1903.6)), ((31.35, 31.62, 31.90, 32.08), (1913.65, 1913.95, 1924.2, 1924.3))]       # the shown year arrives together with the wagon and with the bear; the clock of the scene stays


def label_year(t):
    for a, b in LABEL:
        if a[0] <= t <= a[-1]: return float(np.interp(t, a, b))
    return year(t)


def shown(t):
    """the year that is written in the picture: from the bear of 1924 it runs a little ahead of the forest, so the limb that breaks in January 2006 does not fall through the 1990s"""
    return label_year(t)


def label(t):
    y = shown(t)
    if y < 1: return f"{1 - min(0, int(np.floor(y + .5)))} BC"
    y = int(np.floor(y)); return f"AD {y}" if y < 1000 else f"{y}"


# --- the five stills: the same camera as the film at that second ----------------------------------
STILLS = {"seed": 0.5, "tip": 10.0, "1913": 31.10, "2021": 37.9, "today": 43.90}


# --- the ONE shot (Zach, 24 December): the old camera above only says where things were built for; the picture is taken from view() ----------------
# One side only. The seed close by, then straight back exactly as fast as the tree grows, so that the tree keeps its place and its size in the picture; when it is grown the camera stands still. HS_VIEW=B: walks up slowly to the people and back out
import os as _os
VIEW = _os.environ.get("HS_VIEW", "A"); VIEW_AZ = END_AZ; SHIFT = VIEW_AZ - float(AZ[0]) % 360.
_G = np.array([0, -.14, -.8, -1.32, -1.82, -2.26, -2.57, -2.88, -3.32, -3.54, -3.63, -4.06, -4.4, -4.64, -4.86, -5.04, -5.3, -5.47, -5.63, -5.83, -5.97, -6.15, -6.45, -6.62, -6.94, -7.13, -7.23, -7.37, -7.5, -7.61, -7.8])      # the ground along compass 181, every 3 m


NEAR_R = 29.                                                                # from here the people are seen
def _view():
    n = len(_T); i0 = int(3.5 * _ST); q = np.convolve(np.pad(_G, 3, mode="edge"), [.06, .24, .4, .24, .06], "same")[3:-3]; q[0] = 0; gr = lambda r: np.interp(r, np.arange(len(q)) * 3., q) * np.clip(r / 3., 0, 1); up = lambda r: .3 * r if False else 3.42 * (1 - np.exp(-r / 11.4)); eye_ = lambda r: gr(r) + up(r)
    H = height(np.interp(_T, YEAR[:, 0], YEAR[:, 1]) + 180.); H = np.maximum(H, 1e-3); L = LENS.copy(); k5, k1 = 10.125 / LENS[i0], 10.125 / 18.9
    ang = lambda r, e, h: (np.arctan2(-e, r), np.arctan2(h - e, r)); a1, a2 = ang(RAD[i0], ZED[i0], H[i0]); p5 = np.radians(PITCH[i0]); lo5, hi5 = np.tan(a1 - p5) / k5, np.tan(a2 - p5) / k5; h1 = H[-1]; e1 = eye_(END_R); a1, a2 = ang(END_R, e1, h1); p1 = np.radians(21.9); lo1, hi1 = np.tan(a1 - p1) / k1, np.tan(a2 - p1) / k1
    w = ease([(3.5, 0), (6.5, 1)], _T); lo, hi = lo5 + (lo1 - lo5) * w, hi5 + (hi1 - hi5) * w; c = np.where(_T < 25., glide([(10.8, 0), (14.7, 2.2), (17.05, 2.2), (19.65, 1), (30.1, 1)], _T), ease([(17., 1), (30.1, 1), (32.6, 0), (35.0, 0), (37.1, .72), (38.7, .72), (43.5, 0)], _T)) if VIEW == "B" else 0. * _T; f = np.where(_T < 3.5, LENS, ease([(3.5, LENS[i0]), (9., 18.9)], _T) + 3.1 * c); k = 10.125 / f; want = np.arctan(hi * k) - np.arctan(lo * k)
    lift = ZED[i0] - eye_(RAD[i0]); ey = lambda r: eye_(r) + lift * np.exp(-r / .5)
    a, b = np.full(n, .02), np.full(n, 400.)
    for _ in range(60): m = np.sqrt(a * b); x, y = ang(m, ey(m), H); far = (y - x) < want; b = np.where(far, m, b); a = np.where(far, a, m)
    R = np.log(np.sqrt(a * b)); s = int(.22 * _ST); g = np.exp(-(np.arange(-3 * s, 3 * s + 1) / s) ** 2 / 2); g /= g.sum(); S = np.convolve(np.pad(R, 3 * s, mode="edge"), g, "valid"); u = ease([(3.7, 0), (4.6, 1)], _T); R = np.exp(R * (1 - u) + S * u); R = np.where(_T < 3.5, RAD, R)
    R = R * np.exp(c * np.log(NEAR_R / END_R)); lo = lo + .14 * np.minimum(c, 1.) + .075 * np.maximum(c - 1., 0.)
    z = np.where(_T < 3.5, ZED, ey(R)); P = np.degrees(np.arctan2(-z, R) - np.arctan(lo * k)); P = np.where(_T < 3.5, PITCH, P); return R, z, P, f


_V = _view()
def view(t):
    """as camera(t), but the place from which the picture is taken"""
    if HOLD: t = real(t); t = t if t < CAM0 else max(CAM0, t - HOLD)
    i = np.clip(t, 0, LENGTH); r, z, p, f = (float(np.interp(i, _T, a)) for a in _V); x, y = polar(VIEW_AZ, r); return np.array([x, y, z]), VIEW_AZ + 180., p, f


def _wedge(x, y, more=0.):
    a = np.radians(VIEW_AZ); along = x * np.sin(a) + y * np.cos(a); side = np.abs(x * np.cos(a) - y * np.sin(a)); return (along > 1.) & (along < END_R + 9.) & (side < np.minimum(24., 3. + .45 * np.clip(END_R + 3. - along, 0, None)) + more)


_way = {}
def in_the_way(F):
    """a glade on the side of the camera: trees between the lens and our tree, and those that would fall into it, are left out for all time, so that none of them ever comes or goes"""
    import green
    if "id" not in _way:
        T = green.trees(); big = T["kind"] >= 6; m = _wedge(T["x"], T["y"], np.where(big, 4.5, 2.2)); f = T["end"] < 9000
        for k in range(1, 9): m |= f & (k * 8. <= np.where(big, 66., 42.)) & _wedge(T["x"] + np.cos(T["falldir"]) * k * 8., T["y"] + np.sin(T["falldir"]) * k * 8., 1.)
        if HOLD and green.WAS is not None:
            S = green.WAS; big0 = S["kind"] >= 6; m0 = np.zeros(len(big0), bool); f0 = S["end"] < 9000
            for k in range(1, 9): m0 |= f0 & (k * 8. <= np.where(big0, 66., 42.)) & _wedge(S["x"] + np.cos(S["falldir"]) * k * 8., S["y"] + np.sin(S["falldir"]) * k * 8., 1.)
            n = m.sum(); m |= np.isin(T["x"] + 1e4 * T["y"], (S["x"] + 1e4 * S["y"])[m0]); print("left out as in the film without the breaking top:", int(m.sum() - n), flush=True)
        r = np.hypot(T["x"], T["y"]); n = m.sum(); m |= (r > .3) & (r < np.where(T["kind"] == 6, 9.5, 11.5)) & (T["kind"] <= 6); print("room around our tree:", int(m.sum() - n), flush=True)      # among neighbours of the same height nobody could tell which one is ours
        _way["id"] = m; print("glade:", int(m.sum()), "trees left out", flush=True)
    i = F["id"]; near = i < len(_way["id"]); return near & _way["id"][np.where(near, i, 0)]
