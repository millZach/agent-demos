"""When the blades cut, how the curls fall, where the camera is and what lights it. Everything is a function of the moment t in seconds.
The blades sit on a belt that speeds up and slows down again, so cuts come one, two, four, two and one a beat without crowding the picture."""
import numpy as np
from movie import DUR, HB, LATE, SE, T0, ease
FPS = 60; BEAT = .75; V0 = 2 * HB / BEAT; FEED = .022; TILT = np.radians(4.5); STEEP = np.radians(62); D = np.pi / 180; ROOM = .16; BLADE = .115; START = 60      # the finished video begins with this frame of the loop
C = np.array([k * BEAT for k in range(6)] + [4.5 + k * BEAT / 2 for k in range(12)] + [9 + k * BEAT / 4 for k in range(40)] + [16.5 + k * BEAT / 2 for k in range(16)] + [22.5, 23.25]); NC = len(C)      # the beats; below they become the moments a blade crosses the middle of the block
def pace(t): return 1 + ease((t - 7.4) / 2.2) - ease((t + LATE - 21.4) / 2.2)
T_ = np.arange(int(DUR * 400) + 1) / 400; v_ = V0 * pace(T_); S_ = np.concatenate([[0], np.cumsum((v_[1:] + v_[:-1]) / 800)]); SD_ = S_[-1]
def way(t): n = np.floor(t / DUR); return n * SD_ + np.interp(t - n * DUR, T_, S_)      # how far the belt has run
def when(s): n = np.floor(s / SD_); return n * DUR + np.interp(s - n * SD_, S_, T_)
C = when(way(C - BEAT / 2) + HB); C[0] = 0.      # what falls on the beat is the moment a blade enters the block, also while the belt is changing its speed
def speed(t): return V0 * pace(t % DUR)
def cut(k): return C[k % NC] + DUR * (k // NC)
def tau(k, end=False):      # the moment of the film each height of picture k was cut at. end: the last picture of all, which still belongs to the old film
    c = way(cut(k)); q = 1 - .7 * ease((cut(k) + LATE - 23.4) / 1.6); lo, hi = (0, DUR - 2e-3) if end or 0 <= k < NC else (DUR, DUR) if k >= NC else (T0, 0); return lambda y: np.clip(cut(k) + (when(c - y) - cut(k)) * q, lo, hi)      # near the end the pictures hold still a little more, so the block in the window keeps its shape
def blades(t, slot, end=False):
    B = []; live = -1; k0 = int(np.searchsorted(C, t % DUR)) + NC * int(np.floor(t / DUR)); G = 34.; s = way(t); v = speed(t)
    for k in range(k0 - 6, k0 + 7):
        if end and k > NC: break
        y = way(cut(k)) - s; th = FEED * (cut(k) - cut(k - 1)); f = th / (FEED * BEAT); last = end and k == NC
        if y > HB + .5: continue
        b = np.zeros(16); b[0] = y; b[3] = th; b[4] = .010 + .009 * f; b[5] = th * 1.20 + .0009; b[6] = .020 + .012 * f; b[15] = (k * 7919 % 97) / 9.7; b[1] = slot(k, last); b[2] = slot(k - 1, False); a = t - when(way(cut(k)) + HB + .10)
        full = 2 * HB / np.cos(TILT); Ro = np.sqrt(b[4] ** 2 + full * b[5] / np.pi)
        if last: live = len(B)
        if a > .75: b[7] = 1; b[14] = b[4]; b[8] = 1e3
        elif a > 0:
            b[7] = 1; b[14] = Ro; sk, ck = np.sin(STEEP), np.cos(STEEP); lift = max(b[6], (Ro * (1 - ck) + th * 1.3) / sk); b[8] = (HB + .10) * np.cos(TILT) - lift * ck + Ro * sk + v * .80 * a + .5 * G * a * a; b[9] = lift * sk + Ro * ck + .55 * a; b[10] = v * .80 + G * a; b[11] = .55; b[12] = -5.5 * a; b[13] = -5.5
        B.append(b)
    return np.array(B, 'f4'), live
def look(az, el, dist, span, tx, ty, tz, focus=0., lens=.030): return np.array([az, el, dist, span, tx, ty, tz, focus, lens])
KEYS = [(0., look(31, 15, 5.0, 1.58, .13, .05, -.16)), (6., look(18, 9, 5.0, 1.24, .04, .03, -.04)), (12., look(9, 5, 5.0, 1.06, .0, .0, 0.)), (15.5, look(3, 2, 5.0, 1.07, .0, .0, 0.)), (19., look(0, 0, 5.0, 1.00, .0, .0, 0.)), (23.4, look(0, 0, 5.0, SE, 0, 0, 0))]
def cam(t, W, H, still=None):
    k = np.array([x[0] for x in KEYS]); v = np.array([x[1] for x in KEYS]); t = np.clip(t, k[0], k[-1]); i = min(int(np.searchsorted(k, t, 'right')) - 1, len(k) - 2); m = np.gradient(v, k, axis=0); m[0] = m[-1] = 0; h = k[i + 1] - k[i]; u = (t - k[i]) / h
    p = still if still is not None else (2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * v[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]
    az, el, dist, span = p[0] * D, p[1] * D, p[2], p[3]; tg = p[4:7]; f = -np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)]); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u_ = np.cross(r, f); return tg - f * dist, r, u_, f, W * dist / span, p[8], dist + p[7]
def frame(t, W, H, slot, still=None, shutter=.5, end=False):      # end: the old film while its last blade uncovers the real block
    o, r, u, f, foc, lens, fd = cam(t, W, H, still); o2 = cam(t + 1 / FPS, W, H, still)[0]; B, live = blades(t, slot, end); G = np.zeros(40, 'f4'); G[0:3] = o; G[3:6] = r; G[6:9] = u; G[9:12] = f; G[12] = foc; G[13] = lens; G[14] = fd; G[15] = shutter / FPS / pace(t % DUR); G[16] = speed(t); G[17] = FEED; G[18] = np.sin(TILT); G[19] = np.cos(TILT); G[20] = np.tan(TILT); G[21] = HB; G[22] = np.sin(STEEP); G[23] = np.cos(STEEP); G[24] = BLADE; G[25] = .0070; G[26] = np.tan(24 * D); G[27] = t; G[28:31] = (o2 - o) * FPS; G[31] = ROOM; G[32] = live; G[33] = SE; G[34] = -T0; G[35] = DUR
    return G, B
def lamp(c, to, w, h, L, soft=.35, roll=0.):
    c = np.array(c, float); n = np.array(to, float) - c; n /= np.linalg.norm(n); u = np.cross([0, 1, 0], n); u /= np.linalg.norm(u); v = np.cross(n, u); u, v = u * np.cos(roll) + v * np.sin(roll), v * np.cos(roll) - u * np.sin(roll); return np.concatenate([c, u * w, v * h, n, L, [soft]])
def lamps(t):      # a big soft window on the left, a weaker one on the right, a strip above for the shine on the curls, one behind for the top edge
    return np.array([lamp((-2.5, 1.15, 2.7), (0, 0, 0), 1.0, 1.15, np.array([1., .945, .86]) * 14.), lamp((3.0, .75, .55), (.4, 0, -.25), .75, 1.3, np.array([.95, .98, 1.]) * 9.5), lamp((0., 2.7, .9), (0, .1, .05), 1.1, .16, np.array([1., .97, .92]) * 16.), lamp((.3, 3.2, -1.6), (.1, .3, -.5), 1.0, .5, np.array([1., .95, .9]) * 7.)], 'f4')
