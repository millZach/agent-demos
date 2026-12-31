"""One place for where everything is. Metres. x right (east), y forward (the way the silk is pulled), z up, lake surface = 0."""
import os
import numpy as np

ROOT = os.environ.get('TDD') or os.path.join(os.environ.get('FILM') or os.path.expanduser('~/film'), 'projects/taking-the-day-down')          # TDD: another folder with its own data/ and out/
DATA = ROOT + '/data'
OUT = ROOT + '/out'

# Terrain levels: name -> (x0, y0, size x, size y, cell)
LEVELS = {
    'far': (-61440., -20480., 122880., 122880., 60.),
    'mid': (-9216., -3072., 18432., 18432., 9.),
    'near': (-3584., -512., 7168., 7168., 3.5),
    'hero': (-620., 120., 1536., 1408., 0.75),
    'lake': (-800., 1180., 1584., 1548., 0.9),
    'peak': (90., 4170., 1200., 1200., 0.75),
    'village': (40., 2180., 420., 420., 0.35),
}
FINE = ('hero', 'lake', 'peak', 'village')      # finest detail, each around one place of the flight
SUMMIT = (691., 4771., 1101.)

LAKE = dict(c=(-60., 1640.), r=(430., 360.), z=0.)
VILLAGE = (250., 2380., 22.)
CHURCH = (252., 2388., 34.)       # foot of the tower in plan, degrees the nave is turned

# Crest of the jagged ridge the silk catches on: (x, y, z)
RIDGE = np.array([(-1500, -330, 400), (-1100, -60, 290), (-700, 180, 205), (-380, 370, 150), (-150, 520, 122), (100, 680, 110),
                  (350, 850, 122), (620, 1030, 152), (950, 1250, 215), (1400, 1500, 330), (1900, 1850, 470)], float)
PEAK = (650., 4700., 1080.)
CRESTS = {
    'ridge': RIDGE,
    'right': [(1900, 1850, 470), (2300, 2700, 600), (2650, 3700, 690), (2700, 4700, 650), (2600, 5600, 700)],
    'peak_sw': [PEAK, (330, 4330, 700), (0, 3950, 460), (-250, 3550, 250)],
    'peak_se': [PEAK, (950, 4250, 690), (1250, 3800, 460), (1450, 3300, 280)],
    'peak_nw': [PEAK, (220, 5080, 740), (-450, 5450, 560), (-1200, 5700, 430)],
    'peak_ne': [PEAK, (1300, 4950, 730), (2000, 5200, 650), (2600, 5600, 700)],
    'west_s': [(-1500, -330, 400), (-2300, 200, 380), (-2800, 900, 290)],
    'west_n': [(-3000, 2900, 330), (-2500, 3500, 430), (-2100, 4200, 450), (-1200, 5700, 430)],
    'shore_n': [(-950, 2800, 150), (-600, 3150, 230), (-250, 3550, 250)],
    'south': [(-1500, -330, 400), (-1200, -1200, 330), (-400, -1500, 260), (600, -1300, 250), (1700, -900, 220)],
}
VALLEYS = {   # floor (x, y, z), side slope
    'night': ([(-900, -650, 10), (-300, -260, -60), (200, 60, -100), (700, 360, -140), (1300, 680, -200), (2200, 900, -290), (4200, 900, -400), (9500, 600, -520)], .22),
    'outlet': ([(-420, 1720, -2), (-1100, 1950, -40), (-2000, 2150, -90), (-3400, 2300, -170), (-9500, 2600, -380)], .24),
    'inlet': ([(250, 2050, 4), (450, 2700, 60), (620, 3400, 150)], .26),
}

# Teeth of the ridge the hem catches on: x, y, height above the crest, length along the crest, how far it leans towards the night side
TEETH = [(-560, 232, 40, 60, .10), (-425, 330, 52, 66, .12), (-300, 426, 34, 46, .06), (-205, 487, 66, 56, .16), (-62, 583, 98, 74, .20), (50, 647, 26, 40, .05), (128, 700, 44, 48, .14),
         (262, 792, 82, 66, .18), (372, 868, 32, 42, .10), (468, 930, 58, 54, .15), (600, 1018, 36, 56, .08), (742, 1110, 56, 66, .12)]

# Towards the sun, which is never in frame: from the left, a little behind the camera, low.
SUN_ELEV = 15.0
SUN_AZ = np.array([-.943, -.333])


def sun_dir(elev=SUN_ELEV, az=None):
    """az: degrees from straight ahead, negative to the left."""
    e = np.radians(elev); a = SUN_AZ / np.linalg.norm(SUN_AZ) if az in (None, 0) else np.array([np.sin(np.radians(az)), np.cos(np.radians(az))])
    return np.array([a[0] * np.cos(e), a[1] * np.cos(e), np.sin(e)])


def grid(name):
    x0, y0, sx, sy, d = LEVELS[name]
    nx, ny = int(round(sx / d)), int(round(sy / d))
    return x0, y0, d, nx, ny


def smooth_poly(p, step=8.):
    """Rounded version of a polyline (Catmull-Rom), evenly stepped."""
    p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        n = max(2, int(np.linalg.norm(q[i + 1, :2] - q[i, :2]) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t**2 + (-q[i - 1] + 3 * q[i] - 3 * q[i + 1] + q[i + 2]) * t**3))
    return np.vstack(out + [p[-1:]])


# The five stills, in the order the flight passes them. Yaw to the right, pitch up, degrees; 36 mm wide sensor. SHOT=lake python src/... picks one.
SHOT = os.environ.get('SHOT', 'ridge')
SHOTS = {
    'ridge': dict(tag='_t', pos=(30., -20., 300.), yaw=0., pitch=-5.5, lens=29.),
    'lake': dict(tag='_lake', pos=(-20., 1292., 42.), yaw=6., pitch=-4., lens=24.),
    'village': dict(tag='_village', pos=(209., 2313., 88.), yaw=9., pitch=0., lens=22.),
    'band': dict(tag='_band', pos=(659., 4599., 1095.), yaw=-5., pitch=1.5, lens=29.),
    'moon': dict(tag='_moon', pos=(565., 5055., 1108.), yaw=181., pitch=-2.7, lens=24.),
}
CAM = dict(SHOTS[SHOT], size=(2560, 1440)); TAG = CAM['tag']


def cam_axes(c=CAM):
    y, p = np.radians(c['yaw']), np.radians(c['pitch'])
    f = np.array([np.sin(y) * np.cos(p), np.cos(y) * np.cos(p), np.sin(p)]); r = np.array([np.cos(y), -np.sin(y), 0.]); return r, np.cross(r, f), f


# The flight over the ridge while the silk catches and slips (5 s). Forward all the time, a little faster when the silk lets us catch up. Passes through the place of the first still.
FLIGHT = dict(t=(-1., 0., 1., 2., 3., 4., 5., 6.), y=(-262., -193., -122., -50., 24., 100., 178., 258.), x=(18., 21., 24., 28., 33., 39., 46., 54.), z=(334., 326., 317., 308., 300., 293., 288., 285.), yaw=(-1.2, -1., -.7, -.3, .2, .8, 1.5, 2.2), pitch=(-7.4, -7.1, -6.7, -6.3, -5.9, -5.6, -5.4, -5.3))


# The same moment seen from nearer by: the silk is caught, we catch up with it. FLY=snag picks it.
FLIGHTS = {'': FLIGHT, 'snag': dict(t=(-1., 0., 1., 2., 3., 4., 5., 6., 7.), y=(-310., -205., -95., 25., 152., 280., 395., 500., 610.), x=(9., 10., 11., 12., 16., 28., 41., 52., 60.), z=(330., 322., 312., 298., 281., 265., 251., 237., 222.), yaw=(-1., -.5, .3, 1.5, 2.8, 3.6, 3.6, 3.2, 2.7), pitch=(-7.5, -7.2, -6.9, -6.4, -5.6, -5.2, -5.5, -6.2, -7.))}
FLY = os.environ.get('FLY', '')


# The whole film, in film seconds: t, x, y, z, yaw, pitch, lens. The ridge part begins at 3.6 s.
WHOLE = np.array([(-1., -84., -60., 96., -13., .5, 21.5), (0., -72., -18., 102., -11., 0., 21.5), (1.3, -55., 38., 122., -8., -1.5, 21.5), (2.6, -38., 92., 196., -5., -6.5, 21.5), (3.6, -27., 130., 286., -3., -13., 21.5), (4.6, -21., 164., 368., -1.2, -16.8, 21.2),          # low over the sunlit slope, so near the ridge that the hem is still behind us; then up, and it slides through under us
                  (5.4, -20., 200., 406., -.5, -18.8, 21.), (6.2, -20., 276., 408., -1.6, -20.4, 21.), (7., -17., 340., 398., -2.2, -21.4, 21.), (7.6, -13., 380., 390., -1.6, -20.6, 21.4), (8.6, 0., 462., 372., 1.4, -16., 22.6), (9.6, 14., 612., 306., 3., -11.8, 23.6), (10.6, 4., 930., 180., 3.4, -8.8, 24.2),          # up over the horn, from where the hem is seen as a V, then down after the silk
                  (11.6, -14., 1284., 70., 4.2, -6.4, 24.5), (12.6, -2., 1580., 48., 5.6, -4.8, 24.), (13.6, 78., 1918., 58., 7.4, -3.4, 23.), (14.6, 178., 2230., 80., 9., -1., 22.), (15.4, 206., 2300., 88., 9., 0., 22.), (16., 222., 2350., 100., 9.5, 1.5, 22.),
                  (16.8, 280., 2560., 190., 10., 4., 23.), (17.8, 430., 3280., 560., 9., 3., 26.), (18.6, 560., 4010., 900., 3., 0., 28.), (19.4, 632., 4440., 1060., -3., 1., 29.), (20.2, 655., 4575., 1092., -5., 1.5, 29.), (21., 661., 4612., 1096., -5.5, 1.6, 29.), (22., 663., 4630., 1097., -5.5, 1.6, 29.)])
if os.environ.get('OPENING'): q_ = np.array([[float(v) for v in l.split(',')] for l in os.environ['OPENING'].split(';')]); WHOLE = np.vstack([q_, WHOLE[WHOLE[:, 0] > q_[-1, 0] + .05]])          # other camera keys for the beginning, to compare
_TABLE = {}


def flight(t, keys=None):
    """Where the camera is t seconds after the first picture: a smooth line through the keys, without a corner in speed."""
    from scipy.interpolate import CubicSpline, PchipInterpolator
    if keys is None and FLY == 'whole':
        if not _TABLE:
            from scipy.ndimage import gaussian_filter1d
            q = np.arange(WHOLE[0, 0] - 2, WHOLE[-1, 0] + 2, 1 / 120); v = PchipInterpolator(WHOLE[:, 0], WHOLE[:, 1:])(np.clip(q, WHOLE[0, 0], WHOLE[-1, 0])); d = (v[1:] - v[:-1]); out = q < WHOLE[0, 0]; first = int(out.sum()); v[:first] = v[first] - (first - np.arange(first))[:, None] * d[first]; _TABLE['t'], _TABLE['v'] = q, gaussian_filter1d(v, 30., axis=0, mode='nearest')          # a quarter of a second of inertia
        v = [float(np.interp(t, _TABLE['t'], _TABLE['v'][:, k])) for k in range(6)]; return dict(CAM, pos=tuple(v[:3]), yaw=v[3], pitch=v[4], lens=v[5])
    keys = keys or FLIGHTS[FLY]
    v = {k: float(CubicSpline(keys['t'], keys[k])(t)) for k in ('x', 'y', 'z', 'yaw', 'pitch')}; return dict(CAM, pos=(v['x'], v['y'], v['z']), yaw=v['yaw'], pitch=v['pitch'])


# The moon in the last still: where it stands and how wide it looks (degrees), how far away its cloth hangs (metres).
MOON = dict(az=192., elev=12.8, size=8.6, far=7000.)


# Hem of the silk in this still, seen from above. Daylight lies to the left of it as you follow the points.
HEM = np.array([(-1500, -420), (-1100, -140), (-700, 100), (-380, 300), (-150, 455), (60, 610), (260, 775), (400, 960), (455, 1250), (500, 1650), (560, 2150), (690, 2900),
                (900, 3900), (1200, 5200), (1800, 7600), (2900, 11500), (5200, 19000), (12000, 40000), (34000, 105000)], float)


# The hem while the silk slips off the village: across the middle of the first roofs, up to the tail of the weathercock, and away uphill.
VHEM = [(-900, 2262), (-400, 2312), (-140, 2350), (20, 2373), (96, 2384), (140, 2388.5), (170, 2391), (198, 2391), (222, 2395.5), (238, 2393.5), (250.6, 2388.8), (258.5, 2402), (272, 2427), (295, 2457), (324, 2489), (368, 2531), (430, 2594)]


def day_mask(x0, y0, sx, sy, n, hem=None, over=4, closed=False):
    """Picture from above: 1 under the silk (left of the hem), 0 where it has gone, soft over one cell. Rows go up in y."""
    import cv2
    p = np.asarray(HEM if hem is None else hem, float); p = smooth_poly(np.c_[p, np.zeros(len(p))], max(4., sx / n))[:, :2] if len(p) < 200 else p
    ring = p if closed else np.vstack([p, [(-3e5, p[-1, 1] + 1e5), (-3e5, p[0, 1] - 1e3)]]); m = int(round(n * sy / sx)); k = 256.
    q = np.c_[(ring[:, 0] - x0) / sx * n * over - .5, (ring[:, 1] - y0) / sy * m * over - .5]; q = np.clip(q, -30000, 30000)
    big = np.zeros((m * over, n * over), np.uint8); cv2.fillPoly(big, [np.round(q * k).astype(np.int32)], 255, lineType=cv2.LINE_8, shift=8)
    return cv2.resize(big, (n, m), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
