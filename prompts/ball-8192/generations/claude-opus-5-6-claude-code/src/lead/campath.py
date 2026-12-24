"""The camera of the whole film as one path. campath.py <run> [out npz]
Frame f shows film time (f + .25) / 60. Writes cam.npz: pos (F, 3) world, yaw, pitch, roll (degrees), lens, fstop, focus (m); campath.txt for the burst solver (drum-local); prints speeds and the smallest distances to everything solid."""
import sys, math, os, numpy as np
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, '/root/work/ball'); import geo
F = 3720; T = (np.arange(-60, F + 60) + .25) / 60; Z0 = geo.Z0; D = math.degrees; R_ = math.radians
TURN = dict(Y=[(52.7, 664, 30), (53.3, 678, -2), (54.0, 687, -10), (54.7, 690, -14), (55.3, 680, -20), (55.9, 652, -29), (56.4, 625, -30)], to_red=(54.9, 57.0))      # where the camera looks after the slow part (second, yaw, pitch), and when it goes over to the red ball: the stool falls at 55.5 s and stays in the picture until then (turn_try.py). Before 2026-12-23 02:35: Y (53.3, 678, -4) (54, 685, -20) (54.6, 687, -43) (55.2, 672, -54) (56, 622, -35), to_red (53.7, 55.7)
RISE = dict(old=((-.110, .030, .005), (-.060, .010, .000), (-.005, -.080, .000)), a=((-.080, .090, .005), (.020, .090, .000), (.090, .000, .000)), b=((-.075, .115, .006), (.040, .110, .000), (.110, .015, .000)), c=((-.098, .146, -.012), (.028, .157, -.033), (.104, .018, -.022)), d=((-.100, .140, -.012), (.018, .150, -.033), (.096, .012, -.022)))[os.environ.get('RISE', 'old')]      # where the camera looks at 5.35, 5.75 and 6.3 s while it rises through the opening in the lid
END = os.environ.get('END', 'new'); MID = os.environ.get('MID', 'new')      # 'old': the first film's path from 17 to 41 s (too close at 38 s, never straight above)
MIDP = [(16.4, -90, 26, .170, .006, -.205, .030, 38), (17.0, -91, 19, .168, .006, -.200, .030, 38), (18.0, -98, -22, .235, .012, -.125, .014, 27), (19.0, -95, -62, .285, .030, -.050, .008, 21), (20.0, -92, -79, .345, .035, -.012, .008, 21), (21.5, -90, -82, .385, .015, -.002, .008, 21), (22.8, -91, -78, .410, .004, 0, .008, 21), (23.7, -95, -55, .425, 0, -.004, .012, 22), (24.5, -100, -14, .450, 0, -.012, .020, 24), (25.2, -104, 26, .500, 0, -.008, .022, 26), (26.0, -105, 60, .580, 0, 0, .020, 27.5), (26.8, -104, 82, .650, 0, 0, .016, 28),
    (27.5, -102, 89, .685, 0, 0, .012, 28), (29.0, -98, 89.5, .690, 0, 0, .012, 28), (31.0, -93, 89.5, .685, 0, 0, .012, 28), (33.0, -88, 89.3, .680, 0, 0, .014, 28), (34.2, -85, 86, .675, 0, 0, .018, 28), (35.4, -82, 68, .655, 0, 0, .025, 28), (36.6, -80, 50, .640, 0, -.004, .030, 28), (38.0, -77, 41, .635, 0, -.008, .035, 28.5), (39.2, -72, 36, .635, 0, -.010, .045, 28.5), (40.0, -67, 31, .655, 0, -.012, .055, 28), (41.0, -58, 20, .715, 0, -.018, .070, 28), (42.2, -20, 20, .80, 0, 0, .09, 27.6)]
def ss(a, b, t): x = np.clip((t - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
def spl(P, t, s=0.):
    P = np.array(P, float); y = make_interp_spline(P[:, 0], P[:, 1:], k=3, bc_type='natural')(np.clip(t, P[0, 0], P[-1, 0])); return gaussian_filter1d(y, s * 60, axis=0, mode='nearest') if s else y
def cyl(th, r, z): return np.stack([r * np.cos(th), r * np.sin(th), z], -1)
def look_at(d, up):
    """view directions and up hints (N, 3) -> quaternions w x y z (camera looks along -z, y is up)"""
    z = -d / np.linalg.norm(d, axis=1)[:, None]; x = np.cross(up, z); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(z, x); from scipy.spatial.transform import Rotation; q = Rotation.from_matrix(np.stack([x, y, z], -1)).as_quat()[:, [3, 0, 1, 2]]; return q * np.r_[1., np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1., 1.))][:, None]
def centre_of_balls(run):
    """middle of all balls over the drum part (drum-local x, y), kept in a file because this part never changes; only used up to 27.4 s"""
    fn = '/root/work/ball/cache/centre.npy'
    if not os.path.exists(fn):
        m = []; run = 't1' if os.path.exists('/root/work/ball/cache/t1/balls') else run
        for f in range(2340): b = np.array(np.load(f'/root/work/ball/cache/{run}/balls/{f:05d}.npy', mmap_mode='r')[:, [8, 9, 29]]); m.append(b[b[:, 2] > .5, :2].mean(0))
        np.save(fn, np.array(m))
    c = np.load(fn); k = np.clip(np.arange(-60, F + 60), 0, len(c) - 1); return c[k]
def red_path(run):
    """the red ball at times T, drum-local, a little smoothed; kept in cache/<run>/red.npy"""
    fn = f'/root/work/ball/cache/{run}/red.npy'
    if not os.path.exists(fn): np.save(fn, np.array([np.load(f'/root/work/ball/cache/{run}/balls/{f:05d}.npy', mmap_mode='r')[0, 8:11].copy() for f in range(F)]))
    r = np.load(fn)[np.clip(np.arange(-60, F + 60), 0, F - 1)].astype(float) - [0, 0, Z0]; g_ = gaussian_filter1d(r, 5, axis=0, mode='nearest'); return g_
def pin_yaw(run):
    """how far the piece with the pin lies turned at the end (degrees, 8 was planned), and where the red ball touches it (drum-local x, y)"""
    fn = f'/root/work/ball/cache/{run}/pieces.npz'
    if not os.path.exists(fn): return 8., None
    z = np.load(fn); i = [str(n) for n in z['names']].index('R3'); k = min(3665 - int(z['first_frame']), len(z['x']) - 1); w, x, y, s = z['q'][k, i].astype(float); com = np.array([p['com'] for p in __import__('json').load(open('/root/work/ball/breaking/shapes.json'))['pieces'] if p['name'] == 'R3'][0]); M = np.array([[1 - 2 * (y * y + s * s), 2 * (x * y - s * w), 2 * (x * s + y * w)], [2 * (x * y + s * w), 1 - 2 * (x * x + s * s), 2 * (y * s - x * w)], [2 * (x * s - y * w), 2 * (y * s + x * w), 1 - 2 * (x * x + y * y)]])
    e, f = np.array([*geo.e_dir(0), 0]), np.array([*geo.f_dir(0), 0]); return D(math.atan2(M[1, 0], M[0, 0])), (z['x'][k, i] + M @ (e * .183 - f * .012 - com))[:2]
def path(arm, arm_run='t3', goal=(.9, -1.0)):
    """arm: arm angle at T (radians, grows). -> position, view direction, up hint, lens, f-stop, focus"""
    G1 = lambda a, s: gaussian_filter1d(a, s * 60, axis=0, mode='nearest')
    # A: in the channel, behind finger and ball
    a = G1(arm, .13); back = np.interp(T, [0, 2.6, 3.6, 4.4, 5.2], [.054, .050, .046, .052, .06]); ph = a - (.002 + back) / .183
    A = cyl(geo.THETA_GATE - ph, np.full(len(T), .1833), .0165 + .003 * ss(3.7, 4.3, T)); La = cyl(geo.THETA_GATE - (a + .012 / .183), np.full(len(T), .1832), np.full(len(T), .0085))
    # B: everything outside the channel up to the burst's circle: t, theta, r, z, look x, y, z
    B = [(3.9, -92, .165, .027, -.150, -.045, .012), (4.5, -96, .142, .034, -.165, -.030, .012), (4.95, -94.5, .129, .044, -.150, .010, .010), (5.35, -93.2, .1250, .066, *RISE[0]), (5.75, -93, .1255, .105, *RISE[1]), (6.3, -92, .130, .180, *RISE[2]), (7.0, -90, .140, .250, .010, -.120, .000), (9.5, -90, .15, .33, 0, -.06, 0), (11.8, -84, .25, .42, 0, -.03, 0),
        (13.0, -76, .35, .50, 0, -.015, .000), (14.2, -68, .43, .50, 0, -.01, .000), (15.6, -76, .50, .29, .005, -.09, .010), (17.0, -90, .360, .085, .006, -.205, .030), (18.0, -97, .335, -.055, .01, -.13, .015), (18.9, -95, .215, -.150, 0, -.05, .02), (20.0, -90, .12, -.165, 0, -.04, .02), (25.4, -88, .10, -.170, 0, -.05, .02), (26.4, -80, .23, -.160, 0, -.05, .02), (27.2, -73, .37, -.055, 0, -.07, .02), (27.9, -71, .42, .105, 0, -.06, .02),
        (28.8, -72, .395, .255, 0, -.04, .02), (30.2, -66, .365, .345, 0, -.02, .02), (32.0, -68, .345, .365, 0, -.025, .03), (34.0, -82, .335, .350, 0, -.04, .04), (36.0, -92, .325, .315, .003, -.06, .05), (37.8, -88, .315, .255, .012, -.095, .06), (39.2, -83, .305, .215, .020, -.120, .062),
        (39.9, -78, .40, .235, .02, -.09, .07), (41.0, -58, .68, .29, 0, -.02, .07), (42.2, -17, .76, .35, 0, 0, .09), (43.4, 36, .82, .35, 0, 0, .12), (44.6, 93, .88, .27, 0, 0, .14), (45.8, 152, .92, .08, 0, 0, .15), (47.0, 212, .86, -.21, 0, 0, .13), (48.0, 267, .72, -.41, 0, 0, .12), (49.0, 327, .55, -.49, 0, 0, .14), (49.7, 368, .37, -.44, 0, .02, .2), (50.3, 400, .215, -.33, 0, .04, .4)]
    B = np.array(B, float); cb = B[:, :4].copy(); cb[:, 1] = np.radians(cb[:, 1]); y = spl(cb, T, .16); Pb = cyl(y[:, 0], y[:, 1], y[:, 2]); Lb = spl(B[:, [0, 4, 5, 6]], T, .22)
    # D: above the balls, looking down on them while they go round.  E: the same from below the glass
    c = G1(centre_of_balls(arm_run), .20); f_ = lambda k, z: np.concatenate([c * np.asarray(k)[:, None], np.asarray(z)[:, None]], 1)
    Pd = f_(np.interp(T, [6, 7, 9, 12.5], [.55, .60, .58, .50]), spl([(5.5, .16), (6.4, .205), (7.0, .220), (8.2, .235), (10.5, .255), (12.0, .330), (13.5, .46)], T, .2)[:, 0]); Ld = f_(np.interp(T, [6, 7, 12.5], [.80, .84, .70]), 0 * T)
    Pe = f_(np.interp(T, [18, 20, 26], [.62, .62, .60]), spl([(18, -.12), (19, -.150), (20.5, -.150), (23, -.158), (26, -.170), (27, -.17)], T, .2)[:, 0]); Le = f_(np.interp(T, [18, 26], [.86, .92]), 0 * T + .008)
    wd = ss(5.75, 7.0, T) * (1 - ss(11.7, 13.4, T)); we = ss(18.1, 19.6, T) * (1 - ss(25.7, 27.4, T)); Pb = Pb + (Pd - Pb) * wd[:, None] + (Pe - Pb) * we[:, None]; Lb = Lb + (Ld - Lb) * wd[:, None] + (Le - Lb) * we[:, None]
    # C: up through the middle, then with the red ball: down to the floor behind it, along with it and round it to the spike (x, y, z drum-local)
    red = red_path(arm_run); yw, gl = pin_yaw(arm_run) if END == 'new' else (8., None); goal = goal if gl is None else gl      # new end (Zach: "the red ball rolls toward the pin that doubles them but it misses it"): seen exactly from the side, so that the gap between ball and tip closes in full view
    AZ = [(55.2, 134), (55.8, 95), (56.4, 78), (57.4, 66), (58.2, 46), (59.0, 12), (59.8, -27), (60.5, -56), (61.0, -67), (61.6, -71), (62.2, -72)] if END == 'new' else [(55.2, 134), (55.8, 95), (56.4, 78), (57.4, 70), (58.4, 48), (59.3, 18), (60.2, -20), (61.0, -48), (62.2, -60)]; az = np.radians(spl(AZ, T, .2)[:, 0] + (yw - 8) * ss(57.5, 60., T)); di = spl([(55.2, .52), (55.8, .43), (56.4, .29), (57.2, .22), (58.4, .185), (59.3, .165), (60.2, .145), (61.0, .122), (62.2, .110)], T, .2)[:, 0]; hi = spl([(55.2, .81), (55.8, .40), (56.4, .165), (57.0, .085), (57.6, .060), (58.4, .046), (59.3, .040), (60.2, .036), (61.0, .032), (62.2, .029)], T, .2)[:, 0]
    G = np.array([*goal, geo.BALL_R - Z0]); aim_ = G1(red + (G - red) * np.interp(T, [55, 57, 60.2, 61.0, 62], [.0, .16, .30, .25, .25])[:, None], .12); Pr = np.c_[red[:, 0] + np.cos(az) * di, red[:, 1] + np.sin(az) * di, hi - Z0]; Pr = G1(Pr, .10)
    C = [(49.3, .335 * math.cos(R_(346)) + .12, .335 * math.sin(R_(346)) - .06, -.475), (50.3, .215 * math.cos(R_(40)), .215 * math.sin(R_(40)), -.33), (50.9, .080, .125, -.165), (51.4, .030, .112, -.005), (51.9, .008, .095, .160), (52.5, .010, .070, .350), (53.2, .040, .020, .540), (54.0, .170, -.030, .590), (54.6, .480, .190, .330), (55.2, .880, .410, -.140), (55.8, 1.180, .420, -.550), (56.4, 1.230, .160, -.785), (57.0, 1.2, 0., -.86)]
    Pc = spl(C, T, .16); w = ss(55.0, 56.6, T)[:, None]; Pc = Pc * (1 - w) + Pr * w; w = ss(49.6, 50.6, T)[:, None]; P = Pb * (1 - w) + Pc * w; w = ss(4.0, 4.75, T)[:, None]; P = A * (1 - w) + P * w; L = La * (1 - w) + Lb * w
    # S (Zach, 2026-12-23 22:54: "at 38 seconds it is zoomed in way to far", "several seconds directly above the contraption so we can see them all doubling"):
    # from below the glass the camera sinks until the whole track is in the picture, comes up the front past the counter, stands straight above the machine for hits 9 to 11 and then goes to a wide view for the last two.
    # second, azimuth, elevation, distance, look x y z (drum-local), lens. Azimuth and elevation of the camera seen from the look point, so straight down is not a special place
    if MID == 'new':
        sp_ = spl(MIDP, T, .20); az_, el_, di_ = np.radians(sp_[:, 0]), np.radians(sp_[:, 1]), sp_[:, 2]; Ls = sp_[:, 3:6]; Ps = Ls + di_[:, None] * np.stack([np.cos(el_) * np.cos(az_), np.cos(el_) * np.sin(az_), np.sin(el_)], 1); ws = ss(17.15, 18.75, T) * (1 - ss(39.9, 41.7, T)); P = P * (1 - ws)[:, None] + Ps * ws[:, None]; L = L * (1 - ws)[:, None] + Ls * ws[:, None]
    # direction: from the look point before 48.5, by hand after it (looking straight up needs a steady turn)
    d = L - P; f1 = np.linalg.norm(d, axis=1); d /= f1[:, None]; yaw = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))); pit = np.degrees(np.arcsin(d[:, 2])); k = np.searchsorted(T, 48.); yaw -= 360 * round((yaw[k] - 447) / 360)
    Y = spl([(47.0, 392, 20), (48.0, 447, 36), (49.0, 506, 50), (49.8, 548, 63), (50.6, 588, 76), (51.3, 618, 80), (52.0, 643, 64), *TURN['Y']], T, .2)
    dv = lambda y_, p_: np.stack([np.cos(np.radians(p_)) * np.cos(np.radians(y_)), np.cos(np.radians(p_)) * np.sin(np.radians(y_)), np.sin(np.radians(p_))], 1); uv = lambda y_, p_: np.stack([-np.sin(np.radians(p_)) * np.cos(np.radians(y_)), -np.sin(np.radians(p_)) * np.sin(np.radians(y_)), np.cos(np.radians(p_))], 1)
    dr = aim_ - P; yr = np.degrees(np.unwrap(np.arctan2(dr[:, 1], dr[:, 0]))); k = np.searchsorted(T, 55.6); yr += 360 * round((640 - yr[k]) / 360); pr = np.degrees(np.arcsin(dr[:, 2] / np.linalg.norm(dr, axis=1))); w = ss(*TURN['to_red'], T); Y = Y * (1 - w)[:, None] + np.c_[yr, pr] * w[:, None]
    w = ss(47.2, 48.8, T); yc = yaw * (1 - w) + Y[:, 0] * w; pc = pit * (1 - w) + Y[:, 1] * w; late = T > 47.1; d = np.where(late[:, None], dv(yc, pc), d)
    # up hint: the real one where the view is not steep; while following the balls (view almost straight down or up) north stays north
    steep = np.clip(ss(5.0, 6.2, T) * (1 - ss(12.6, 14.2, T)) + ss(17.6, 18.8, T) * (1 - ss(26.1, 27.9, T)), 0, 1); own = uv(np.where(late, yc, yaw), np.where(late, pc, pit)); fix = uv(np.full(len(T), 90.), np.where(T < 16, -82., 82.)); U = own * (1 - steep[:, None]) + fix * steep[:, None]
    if MID == 'new': ya_ = np.degrees(az_) + 180; ds = -np.stack([np.cos(el_) * np.cos(az_), np.cos(el_) * np.sin(az_), np.sin(el_)], 1); d = d * (1 - ws)[:, None] + ds * ws[:, None]; U = U * (1 - ws)[:, None] + uv(ya_, -np.degrees(el_)) * ws[:, None]
    d = G1(d, .08); U = G1(U, .10); d /= np.linalg.norm(d, axis=1)[:, None]
    lens = spl([(0, 30), (3.6, 30), (5.2, 24), (6.5, 24), (8, 27), (10.5, 28), (14, 30), (17, 38), (18.8, 24), (20, 21), (25.5, 21), (27.6, 28), (31, 31), (36, 34), (39.3, 34), (41, 28), (45, 27), (48, 24), (51, 21), (53, 21), (55, 24), (56.5, 30), (58.5, 36), (60.5, 42), (62.2, 45)], T, .3)[:, 0]
    from scipy.interpolate import PchipInterpolator; FS = np.array([(0, 32), (3, 32), (5, 28), (6.2, 15), (7.5, 9), (10.5, 8), (12, 5.8), (14, 4.2), (15.2, 6), (17, 15), (19, 11), (22.5, 10), (26, 10.5), (30, 11), (35, 15), (39.3, 13), (41, 6.3), (46, 6.3), (49, 8), (51.3, 13), (53, 9), (55, 6.3), (56.5, 10), (58.5, 16), (60.5, 22), (62.2, 25)]); fst = np.exp(gaussian_filter1d(PchipInterpolator(FS[:, 0], np.log(FS[:, 1]))(np.clip(T, 0, 62.2)), 24, mode='nearest'))   # (second, f-stop), no overshoot between points; until 2026-12-23: (7, 16) (10.5, 13) (14, 5.6) (17, 16) (19, 18) (26, 18), floor too sharp from above, roof too sharp from below
    if MID == 'new': lens = lens * (1 - ws) + spl(np.array(MIDP)[:, [0, 7]], T, .3)[:, 0] * ws; fs_ = np.exp(gaussian_filter1d(np.interp(T, [17, 19, 21, 24, 25.5, 27, 34, 36, 38, 40, 42], np.log([14, 11, 10, 9, 8, 8, 8, 8.5, 9, 9, 7])), 24, mode='nearest')); fst = np.exp(np.log(fst) * (1 - ws) + np.log(fs_) * ws)
    f2 = np.exp(spl([(47, np.log(.86)), (49, np.log(.58)), (50.3, np.log(.40)), (51.2, np.log(.34)), (52, np.log(.45)), (53, np.log(1.0)), (54, np.log(1.3)), (55, np.log(1.1)), (56, np.log(.4))], T, .15)[:, 0]); fr = np.linalg.norm(red - P, axis=1); w = ss(53.6, 54.8, T); f2 = np.exp(np.log(f2) * (1 - w) + np.log(np.maximum(fr, .05)) * w); w = ss(47.2, 48.8, T); foc = np.exp(np.log(f1) * (1 - w) + np.log(f2) * w)
    return P, d, U, lens, fst, foc
def load_arm(run):
    r = np.load(f'/root/work/ball/cache/{run}/rigid.npz'); a = r['arm'][:, 1].astype(float); n = len(a); return np.concatenate([np.linspace(a[0] - (a[1] - a[0]) * 60, a[0] - (a[1] - a[0]), 60), a, np.full(max(0, F - n) + 60, a[-1])])[:F + 120], r
def bars(p, A, h0, h1, lo, hi, bend=None):
    """distance from points p to a box given in the arm frame"""
    e = np.stack([np.cos(geo.THETA_GATE - A), np.sin(geo.THETA_GATE - A)], 1); f = np.stack([np.sin(geo.THETA_GATE - A), -np.cos(geo.THETA_GATE - A)], 1); x = (p[:, :2] * e).sum(1); y = (p[:, :2] * f).sum(1); q = np.stack([x, y, p[:, 2]], 1); a = np.array(lo); b = np.array(hi); d = np.maximum(np.maximum(a - q, q - b), 0); return np.linalg.norm(d, axis=1)
def check(P, arm, r, run):
    t = T[60:-60]; p = P[60:-60]; A = arm[60:-60]; rr = np.hypot(p[:, 0], p[:, 1]); phi = (geo.THETA_GATE - np.arctan2(p[:, 1], p[:, 0])) % (2 * math.pi); whole = t < 39.7; out = {}
    def ring(r0, r1, z0, z1): return np.hypot(np.maximum(np.maximum(r0 - rr, rr - r1), 0), np.maximum(np.maximum(z0 - p[:, 2], p[:, 2] - z1), 0))
    port = np.array(geo.pol(geo.PORT_RC, geo.PORT_PHI)); dp = np.hypot(p[:, 0] - port[0], p[:, 1] - port[1]); out['lid'] = np.where(dp < geo.PORT_R, np.hypot(geo.PORT_R - dp, np.maximum(np.maximum(.063 - p[:, 2], p[:, 2] - .075), 0)), ring(0, .212, .063, .0815)); out['glass floor'] = ring(0, .206, -.012, 0); out['wall'] = ring(.190, .212, 0, .063); out['base'] = ring(.184, .216, -.024, 0); out['hub'] = ring(0, .016, 0, .063); out['drive'] = ring(0, .031, -.058, -.012); out['rail'] = np.where(phi > geo.PHI_ROOT, ring(.174, .176, 0, .054), 9.)
    for n, (lo, hi) in dict(bar=((0, -.007, .0555), (.187, .007, .0615)), paddle=((.016, -.002, .0008), (.1725, .002, .0555)), finger=((.177, -.002, .0008), (.189, .0034, .0555))).items(): out[n] = bars(p, A, 0, 0, lo, hi)
    g = r['gate'][:, 1]; n = min(len(g), len(p)); e, f = np.array(geo.e_dir(0)), np.array(geo.f_dir(0)); x, y = p[:n, :2] @ e, p[:n, :2] @ f; top = -.055 + .054 + g[:n] * .055; dg = np.linalg.norm(np.stack([np.maximum(np.maximum(.1765 - x, x - .1895), 0), np.maximum(np.maximum(-.006 - y, y - .005), 0), np.maximum(p[:n, 2] - top, 0)], 1), axis=1); out['gate'] = np.r_[dg, np.full(len(p) - n, 9.)]
    s = np.full(len(p), 9.); sl = r['slats'][:, 1]
    for i in range(geo.N_SLATS): c, _ = geo.slat(i); d = np.hypot(np.hypot(p[:n, 0] - c[0], p[:n, 1] - c[1]) - .003, np.maximum(p[:n, 2] - (-.055 + .054 + sl[:n, i] * .055), 0)); s[:n] = np.minimum(s[:n], d)
    out['slats'] = s; legs = np.full(len(p), 9.)
    for a in (90, 210, 330):
        u = np.array([math.cos(R_(a)), math.sin(R_(a))]); q0 = np.r_[u * .2, -.034]; q1 = np.r_[u * .27, -.94]; v = q1 - q0; k = np.clip(((p - q0) @ v) / (v @ v), 0, 1); legs = np.minimum(legs, np.linalg.norm(p - q0 - k[:, None] * v, axis=1) - .008)
    out['legs'] = legs; sp = np.full(len(p), 9.)
    for a in (30, 150, 270): u = np.array([math.cos(R_(a)), math.sin(R_(a))]); al = np.clip(p[:, :2] @ u, .012, .206); sp = np.minimum(sp, np.linalg.norm(p - np.c_[al[:, None] * u, np.full(len(p), -.0264)], axis=1) - .004)
    out['spokes'] = sp; out['concrete'] = p[:, 2] + Z0; cth = np.abs((np.arctan2(p[:, 1], p[:, 0]) - geo.COUNTER_THETA + math.pi) % (2 * math.pi) - math.pi); out['counter'] = np.where(cth < .16, ring(.196, .229, .010, .050), 9.)
    keep = dict(legs=1, spokes=1, base=1, concrete=1, hub=1, drive=1)
    for k, v in out.items():
        m = np.ones(len(t), bool) if k in keep else whole; i = np.argmin(np.where(m, v, 9)); print(f'  {k:12s} closest {v[i]*1000:7.1f} mm at {t[i]:.2f} s')
    lo = np.full(len(p), 9.); sel = range(0, len(p), 2)
    for f in sel:
        fn = f'/root/work/ball/cache/{run}/balls/{f:05d}.npy'
        if not os.path.exists(fn): continue
        b = np.load(fn, mmap_mode='r'); al = b[:, 29] > .5; lo[f] = np.sqrt(((b[al, 8:11] - (p[f] + [0, 0, Z0])) ** 2).sum(1).min()) - .006
    for a, b in ((0, 5), (5, 39.5), (39.5, 53), (53, 57), (57, 62)): m = (t >= a) & (t < b); i = np.argmin(np.where(m, lo, 99)); print(f'  balls {a:4.1f}..{b:4.1f}: closest {lo[i]*1000:.1f} mm at {t[i]:.2f} s, under 25 mm in {(lo[m] < .025).sum()} of {m.sum()//2} pictures')
    pf = f'/root/work/ball/cache/{run}/pieces.npz'
    if os.path.exists(pf):
        import json; z = np.load(pf); X, Q_ = z['x'], z['q']; S = json.load(open('/root/work/ball/breaking/shapes.json'))['pieces']; best = []
        for f in range(2384, min(F, 2340 + len(X)), 3):
            q = Q_[f - 2340]; c = X[f - 2340]; d = p[f] + [0, 0, Z0] - c; nr = np.flatnonzero((d ** 2).sum(1) < .25)
            for b in nr:
                w_, u = q[b, 0], -q[b, 1:]; tt = 2 * np.cross(u, d[b]); l = d[b] + w_ * tt + np.cross(u, tt); com = np.array(S[b]['com'])
                for pr in S[b]['prisms']:
                    pl = np.array(pr['poly']) - com[:2]; nx = np.roll(pl, -1, 0) - pl; nn = np.stack([nx[:, 1], -nx[:, 0]], 1) / np.linalg.norm(nx, axis=1)[:, None]; e_ = ((l[:2] - pl) * nn).sum(1).max(); dz = max(pr['z0'] - com[2] - l[2], l[2] - pr['z1'] + com[2]); best.append((math.hypot(max(e_, 0), max(dz, 0)), f / 60, S[b]['name']))
        best.sort(); seen = set(); print('  pieces closest:', [(round(a * 1000, 1), round(b, 2), c) for a, b, c in best if not (c in seen or seen.add(c))][:8])
if __name__ == '__main__':
    run = sys.argv[1]; arm, r = load_arm(run); P, d, U, lens, fst, foc = path(arm, run); s = slice(60, -60); Q = look_at(d, U); v = np.gradient(P, 1 / 60, axis=0); a = np.linalg.norm(np.gradient(v, 1 / 60, axis=0), axis=1); sp = np.linalg.norm(v, axis=1); tr = np.r_[0, np.degrees(2 * np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(1)), 0, 1))) * 60]; ta = np.abs(np.gradient(gaussian_filter1d(tr, 2), 1 / 60))
    np.savez(f'/root/work/ball/cache/{run}/cam.npz', pos=(P + [0, 0, Z0])[s], rot=Q[s], fwd=d[s], lens=lens[s], fstop=fst[s], focus=foc[s]); np.savetxt('/root/work/ball/lead/campath.txt', np.c_[T[s], P[s]][2390:], fmt='%.5f')
    print('  ' + ' | '.join(f'{t}s {sp[60 + t * 60]:.2f} m/s {tr[60 + t * 60]:.0f} deg/s' for t in range(0, 62, 2)))
    for n, x, lo_ in (('turning deg/s', tr, 80), ('jerky turning deg/s2', ta, 260), ('push m/s2', a, 2.2)):
        i = [k for k in range(60, len(T) - 60) if x[k] > lo_ and x[k] == x[max(0, k - 20):k + 20].max()]; print('  strong', n, ', '.join(f'{x[k]:.1f} at {T[k]:.2f}' for k in i[:12]))
    check(P, arm, r, run)
