"""The race as numbers: trail, clock, dog, riders and camera for all 1080 pictures (45 s at 24 fps).
Units are metres and seconds. Heading 0 is +Y, left turns are positive, lateral l > 0 is to the right.
Used by layout.py (Blender) and can be checked without Blender:  python3 course.py"""
import numpy as np, os
FPS = int(os.environ.get("FPS", 24)); N = 45 * FPS; QF = FPS / 24          # QF = pictures per film picture
G = 9.81
t = np.arange(N) / FPS

def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def smoother(x):
    x = np.clip(x, 0, 1); return x ** 3 * (x * (6 * x - 15) + 10)
def gauss(a, sigma):
    """gaussian filter along axis 0, sigma in samples, edges held"""
    r = int(4 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    a = np.asarray(a, float); b = a.reshape(len(a), -1)
    p = np.concatenate([np.repeat(b[:1], r, 0), b, np.repeat(b[-1:], r, 0)])
    out = np.stack([np.convolve(p[:, i], k, "valid") for i in range(p.shape[1])], 1)
    return out.reshape(a.shape)
def gs(a, s): return gauss(a, s * QF)                    # sigma in film pictures, whatever the rate
def pchip(xk, yk):
    """monotone cubic through points (no overshoot)"""
    x, y = np.asarray(xk, float), np.asarray(yk, float)
    h = np.diff(x); d = np.diff(y) / h
    m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    def f(q):
        q = np.asarray(q, float); i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1)
        u = (q - x[i]) / h[i]; u = np.clip(u, 0, 1)
        return ((2*u**3-3*u**2+1)*y[i] + (u**3-2*u**2+u)*h[i]*m[i] + (-2*u**3+3*u**2)*y[i+1] + (u**3-u**2)*h[i]*m[i+1])
    return f

# ---------------------------------------------------------------- clock
T_LIP, T_OUT, T_IN = 17.0, 17.35, 24.55     # paws leave the lip, slow motion full, slow motion ends
K_SLOW = 0.080
def rate(q):
    return np.where(q < T_LIP, 1.0, np.where(q < T_OUT, 1 + (K_SLOW - 1) * smooth((q - T_LIP) / (T_OUT - T_LIP)),
           np.where(q < T_IN, K_SLOW, K_SLOW + (1 - K_SLOW) * smooth((q - T_IN) / 0.4))))
_q = np.arange(0, 45.5, 0.001); _c = np.concatenate([[0], np.cumsum(rate(_q))[:-1]]) * 0.001
def world(q): return np.interp(q, _q, _c)
tau = world(t)

# ---------------------------------------------------------------- trail
DS = 0.1
SEG = [(42, 0), (15, 1/11), (8, 0), (15, -1/11), (8, 0), (9, -1/36), (9, 1/36), (77, 0),
       (9.774, 1/14), (47.473, -1/34), (9.774, 1/14), (90, 0)]
S_START, S_PUD0, S_PUD1, S_LIP, S_A = 14.0, 108.0, 116.0, 156.0, 183.0
S_P = S_A + 9.774 + 47.473 + 9.774
S_TAIL = S_P + 48.6                                   # edge of the open tailgate
_k = np.concatenate([np.full(int(round(L / DS)), k) for L, k in SEG])
curv = gauss(_k, 1.3 / DS)
S = np.arange(len(curv)) * DS
theta = np.cumsum(curv) * DS
X = np.cumsum(-np.sin(theta)) * DS; Y = np.cumsum(np.cos(theta)) * DS
# height: slope profile without the jump, then the jump as its own shape
_sl = pchip([0, 40, 80, 99, 106, 118, 125, 140, 150, 160, 168, 183, 220, 250, 280, 292, 330], [-.05, -.08, -.08, -.08, -.004, -.004, -.09, -.08, -.03, -.13, -.17, -.12, -.10, -.09, -.05, 0, 0])
Z = np.cumsum(_sl(S)) * DS
KICK_L, KICK_H = 3.8, 0.95
def kick(s):
    """the dirt jump: ramp up to the lip, cut face behind it, then a landing ramp"""
    up = KICK_H * np.clip((s - (S_LIP - KICK_L)) / KICK_L, 0, 1) ** 1.7 * (s <= S_LIP)
    land = 0.62 * smooth((s - S_LIP - 2.6) / 1.6) * (1 - smooth((s - S_LIP - 4.6) / 4.2)) * (s > S_LIP)
    return up + land
def at(s, l=0.0, z=0.0):
    """world position on the trail"""
    x, y, h, zz = np.interp(s, S, X), np.interp(s, S, Y), np.interp(s, S, theta), np.interp(s, S, Z)
    a, b = x + l * np.cos(h), y + l * np.sin(h)
    return np.stack([a, b, zz + z + 0 * a], -1)
def head(s): return np.interp(s, S, theta)
def bank(s, l):
    """berm height at lateral l: outer side of the turns is raised"""
    c = np.interp(s, S, curv) * 11
    return np.clip(np.abs(c), 0, 1) * 0.62 * smooth((-np.sign(c) * l - 0.25) / 1.15)

# ---------------------------------------------------------------- who is where (in world time)
TA = world(27.44); TP = world(34.05); TJ = world(39.0); T_LAND = T_LIP + 0.872
L_AIR = 7.65
s_dog = pchip([0, 1.2, 3, 9, 13, T_LIP, T_LAND, TA, TP, TJ, TJ + 0.36, TJ + 0.9, TJ + 1.55, 60],
              [S_START, 19.0, 33, 85.5, 121, S_LIP, S_LIP + L_AIR, S_A, S_P, S_TAIL - 2.0, S_TAIL + 0.20, S_TAIL + 0.95, S_TAIL + 1.52, S_TAIL + 1.53])
_d = lambda q: float(s_dog(q))
T37, T_ST = world(37.4), world(40.7)
s_r1 = pchip([0, 3, 5.6, 8.3, 10, 13, 15.85, T_LIP, T_LAND, TA, TP, T37, TJ, T_ST, 60],
             [_d(0)+6.4, _d(3)+6.3, _d(5.6)+5.6, _d(8.3)+5.2, _d(10)+7.6, _d(13)+9.2, S_LIP, S_LIP+10.4, S_LIP+18.9, S_A+16.5, S_P+1.15, _d(T37)+0.15, _d(TJ)-2.2, S_TAIL-1.22, S_TAIL-1.21])
s_r2 = pchip([0, 3, 5.6, 8.3, 10, 13, 16.42, T_LIP, T_LAND, TA, TP, T37, TJ, T_ST+.35, 60],
             [_d(0)+2.9, _d(3)+2.9, _d(5.6)+2.5, _d(8.3)+2.0, _d(10)+3.7, _d(13)+4.6, S_LIP, S_LIP+5.2, S_LIP+13.4, S_A+11.6, S_P-3.6, _d(T37)-4.8, _d(TJ)-6.9, S_TAIL-1.42, S_TAIL-1.41])
l_dog = pchip([0, 3, 5.5, 7.8, 9.5, 12, 15, T_LIP, 60], [0.12, 0.05, -0.22, 0.42, 0.10, 0.03, 0.05, 0.0, 0.0])
l_r1 = pchip([0, 5, 8, 11, 12.4, 16.2, 17.4, TA, TP - 1, TP + .4, TJ, 60], [-.56, -.56, -.56, -.50, -.46, -.46, -.20, -.30, -.7, -.72, -.72, -.44])
l_r2 = pchip([0, 5, 8, 11, 12.4, 16.2, 17.4, TA, TP, TJ, T_ST, 60], [.36, .34, .36, .32, .32, .32, .12, .22, -.1, .1, .52, .54])

def air(s, z0, vz_v):
    """height above the trail line while flying over the jump; z0 lip height, vz_v upward/forward speed"""
    u = s - S_LIP
    ground = np.interp(s, S, Z) + kick(s)
    zlip = np.interp(S_LIP, S, Z) + z0
    fly = zlip + vz_v * u - 0.5 * G * (u / 8.8) ** 2
    return np.where((u > 0) & (fly > ground), fly, ground), (u > 0) & (fly > ground)

# ---------------------------------------------------------------- dog path (trail, shortcut, trail, tailgate)
def dog_state():
    s = s_dog(tau); l = l_dog(tau)
    on = at(s, l); hd = head(s).copy()
    z, fly = air(s, KICK_H, 0.280); on[:, 2] = z + bank(s, l) * (~fly)
    A, P = at(S_A), at(S_P)
    # shortcut: straight down the slope with a small weave around trunks, joins at l = +0.6 right of the riders
    u = np.clip((s - S_A) / (S_P - S_A), 0, 1); cut = (s > S_A) & (s < S_P)
    w = np.sin(np.pi * u) ** 0.5 * 1.15 * np.sin(2 * np.pi * 2.1 * u)
    Lc = np.linalg.norm((P - A)[:2])
    sc = A + (P - A) * u[:, None]; sc[:, 0] += w + 0.6 * smooth((u - .8) / .2)
    sc[:, 2] += -0.55 * np.sin(np.pi * u)                  # a shallow dip on the way
    on[cut] = sc[cut]
    dw = np.gradient(np.where(cut, on[:, 0], np.nan), on[:, 1] + 1e-9)
    hd = np.where(cut & np.isfinite(dw), -np.arctan(np.nan_to_num(dw)), hd)
    aft = s >= S_P; on[aft] = at(s[aft], 0.6 + 0 * s[aft])
    # leap onto the tailgate (0.86 m)
    j = smooth((tau - TJ) / 0.36); up = 0.86 * j + 0.28 * np.sin(np.pi * np.clip((tau - TJ) / 0.36, 0, 1))
    mv = smooth((s - S_TAIL + 6) / 5)[:, None]
    on = np.where(aft[:, None], on * (1 - mv) + at(s, 0.0) * mv, on); on[:, 2] += up * aft
    fly = fly | ((tau > TJ) & (tau < TJ + 0.36))
    return s, on, hd, fly
s_d, dog, hd_d, fly_d = dog_state()

def rider_state(sf, lf, vz):
    s = sf(tau); l = lf(tau); p = at(s, l); z, fly = air(s, KICK_H, vz); p[:, 2] = z + bank(s, l) * (~fly)
    v = np.gradient(sf(_c[::10]), _c[::10] + 1e-12 * np.arange(len(_c[::10])))
    dtau = 0.02; v = (sf(tau + dtau) - sf(tau - dtau)) / (2 * dtau)
    lean = np.arctan(np.clip(v * v * np.interp(s, S, curv) / G, -0.95, 0.95))      # left turn leans left (+)
    e = 0.6; za, zb = air(s + e, KICK_H, vz)[0], air(s - e, KICK_H, vz)[0]; pitch = np.arctan((za - zb) / (2 * e))
    pitch = np.where(fly, 0.55 * pitch, pitch)
    return dict(s=s, p=p, h=head(s), v=v, lean=lean, pitch=pitch, fly=fly)
R1, R2 = rider_state(s_r1, l_r1, 0.33), rider_state(s_r2, l_r2, 0.33)
# the end: he was faster.  From K_E on (nobody sees them then) both follow a way of their own: still far down the road when he turns round in the truck, and they come up to him until the film is over
T_E = 38.5; K_E = int(round(T_E * FPS)); _w0, _w1 = float(world(40.3)), float(world(45.0))
def end_way(d0, v0, v1, l0, f):
    """d0: metres from the tailgate at 40.3 s, v0 and v1: speed then and at 45 s, l0: place across the road"""
    sf = lambda q: S_TAIL - d0 + v0 * (q - _w0) + .5 * (v1 - v0) / (_w1 - _w0) * (q - _w0) ** 2; lf = lambda q: l0 + .07 * np.sin(1.15 * q + f) + .03 * np.sin(2.6 * q + 2 * f); r = rider_state(sf, lf, 0.33); dl = (lf(tau + .05) - lf(tau - .05)) / .1; r["h"] = r["h"] - np.arctan(dl / np.maximum(r["v"], 1.0)); r["lean"] = r["lean"] + np.arctan((lf(tau + .05) - 2 * lf(tau) + lf(tau - .05)) / .0025 / G) * -1.0; return r
for _R, _E in ((R1, end_way(25.5, 4.1, 2.9, -.78, .4)), (R2, end_way(28.2, 4.2, 3.0, .62, 2.1))):
    for _nm in _R: _R[_nm][K_E:] = _E[_nm][K_E:]

# ---------------------------------------------------------------- the real gallop (recorded dog, see gait.py)
GA = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gait.npz")); JN = [str(x) for x in GA["J"]]; JI = {n: i for i, n in enumerate(JN)}; CYC, LEAP = GA["gal"], GA["leap"]; KC = len(CYC)
def cyc(A, p):
    x = (np.asarray(p, float) % 1.0) * KC; i = np.floor(x).astype(int) % KC; f = (x - np.floor(x)).reshape(np.shape(p) + (1,) * (A.ndim - 1)); return A[i] * (1 - f) + A[(i + 1) % KC] * f
_hd, _he = CYC[:, JI["Head"]], CYC[:, JI["Head_end"]]; EYEC = _hd + .45 * (_he - _hd) + [0, 0, .045]; _f = (_he - _hd) / np.linalg.norm(_he - _hd, axis=1)[:, None]
HPC = np.arcsin(_f[:, 2]); HPM = HPC.mean(); EYM = EYEC.mean(0)                      # head pitch and eye place over one stride
DOWN = {"Right": .095, "Left": .205}                                                   # part of the stride at which this front paw lands
# stride count: longer and quicker strides at speed (recording 5.1 m/s: 2.05 m; full run 8.8 m/s: 2.84 m); hind feet push off at the lip, front feet land first after the jump
_v = np.zeros(N); _v[1:] = np.linalg.norm(np.diff(dog, axis=0), axis=1) / np.maximum(np.diff(tau), 1e-6); _v[0] = _v[1]; _v = gs(np.clip(_v, 0, 13), 1.5); _r = _v / (.947 + .215 * _v)
_cn = np.concatenate([[0], np.cumsum(.5 * (_r[1:] + _r[:-1]) * np.diff(tau))]); _at = lambda q: np.interp(q, tau, _cn)
U_AIR = (tau - T_LIP) / (T_LAND - T_LIP)                                                # share of the flight; in the air the stride almost stands still in its stretched part (.80 pushed off, 1.09 front feet down)
PH = np.where(tau < T_LIP, _cn - _at(T_LIP) + .80, np.where(tau < T_LAND, pchip([0, .15, .5, .85, 1, 2], [.80, .872, .955, 1.032, 1.09, 1.5])(np.clip(U_AIR, 0, 1)), _cn - _at(T_LAND) + 1.09)); PH = PH - np.floor(PH.min())
# ---------------------------------------------------------------- dog's eye and gaze
CAD = 3.0
ph = 2 * np.pi * PH
gal = np.where(fly_d, 0.0, 1.0) * np.where(tau > TJ + .3, 0.0, 1.0); gal = gs(gal, 1.5); gal = gal * np.clip(_v / 3.0, 0, 1)
FWD = lambda h: np.stack([-np.sin(h), np.cos(h), 0 * h], -1); RGT = lambda h: np.stack([np.cos(h), np.sin(h), 0 * h], -1)
EYE_F, EYE_H = 0.40, 0.46                                # eye is this far in front of the body centre, above the ground (head low while running)
hd_s = gs(np.unwrap(hd_d), 3)
TURN0, TURN1 = 39.55, 40.45                                # spins round on the tailgate
spin = np.pi * smoother((t - TURN0) / (TURN1 - TURN0))
body_h = hd_s + spin
duck = 0.14 * np.exp(-((s_d - (S_A + 0.40 * (S_P - S_A))) / 3.2) ** 2)
sit = 0.09 * smooth((t - 40.4) / 0.8)
EC = cyc(EYEC, PH) - EYM; HP = cyc(HPC, PH) - HPM
# landing jolts: a short shake each time a front paw comes down
jolt = np.zeros(N)
for _s, _d0 in DOWN.items():
    _p = (PH - _d0) % 1.0; _dt = _p / np.maximum(_r, .5); jolt += np.exp(-_dt / .045) * np.sin(2 * np.pi * 11 * _dt) * gal
eye = dog + FWD(body_h) * EYE_F
eye[:, 2] = gs(dog[:, 2], 1.6) + EYE_H - duck + sit + gal * (.85 * EC[:, 2]) - .008 * jolt
eye += FWD(body_h) * (gal * .8 * EC[:, 1])[:, None] + RGT(body_h) * (gal * .9 * EC[:, 0])[:, None]

# ---------------------------------------------------------------- the flight: the recorded gallop held in its stretched part, like a dog that clears a gap at full speed
_hi, _ne = JI["Hips"], JI["Neck"]; _LJ = cyc(CYC, PH); LCOM = (_LJ[:, _hi] + _LJ[:, _ne]) / 2; LCOM[:, 0] = 0
LTILT = np.radians(np.interp(U_AIR, [-.3, 0, .25, .5, .75, 1, 1.4], [6, 11, 8, 1, -7, -12, -4]))                          # nose up off the lip, nose down to the landing
LOFF = LCOM[:, 2] + np.interp(U_AIR, [-.4, 0, .5, 1, 1.4], [0, .05, .0, .09, 0])
def leap_frame(i):
    """world matrix (4x4) that carries the recorded leap onto the film's jump"""
    h, a = hd_s[i], LTILT[i]; c, s_, ca, sa = np.cos(h), np.sin(h), np.cos(a), np.sin(a); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.]]); Rx = np.array([[1., 0, 0], [0, ca, -sa], [0, sa, ca]]); M = np.eye(4); M[:3, :3] = Rz @ Rx; M[:3, 3] = np.array([*dog[i, :2], gsz[i] + LOFF[i]]) - M[:3, :3] @ LCOM[i]; return M
gsz = np.where((U_AIR > -.6) & (U_AIR < 1.5), dog[:, 2], gs(dog[:, 2], 1.6))
WL = smooth((tau - (T_LIP - .20)) / .16) * (1 - smooth((tau - (T_LAND + .02)) / .16))                  # share of the leap in the path of the eyes
for i in np.where(WL > 0)[0]:
    q = _LJ[i]; e = q[JI["Head"]] + .45 * (q[JI["Head_end"]] - q[JI["Head"]]) + [0, 0, .045]; e = leap_frame(i) @ np.array([*e, 1.0]); eye[i] = eye[i] * (1 - WL[i]) + e[:3] * WL[i]

def look(p, q):
    d = q - p; return np.arctan2(-d[:, 0], d[:, 1]), np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))
up1 = np.array([0, 0, 1.0])
c1, c2 = R1["p"] + up1 * 0.95, R2["p"] + up1 * 0.95
def rel(a, ref): return ref + (a - ref + np.pi) % (2 * np.pi) - np.pi
y1, p1 = look(eye, c1); y2, p2 = look(eye, c2)
y1, y2 = rel(y1, body_h), rel(y2, body_h)
w2 = pchip([0, 9, 14.5, 16.2, 17, 25, 45], [.6, .65, .45, .5, .5, .4, .4])(t)
yaw = y1 * (1 - w2) + y2 * w2; pit = p1 * (1 - w2) + p2 * w2
fwd_y, fwd_p = hd_s + spin, np.full(N, -0.10)
LOOKD = -.285; DOWNW = .66 * (1 - smooth((t - 39.2) / 1.0))          # he looks down along his nose at the trail, only partly up at the riders
# in the shortcut: glance left at the riders, snap forward, then keep a little to the left; later neck and neck with a glance up
g = lambda a, b, r=.22: smooth((t - a) / r) * (1 - smooth((t - b) / r))
wr = np.clip(1 - smooth((t - 27.1) / .3), 0, 1)
yaw_s = fwd_y + g(28.6, 33.0, .5) * 0.20
yaw = yaw * wr + yaw_s * (1 - wr); pit = pit * wr + fwd_p * (1 - wr)
gl = g(27.25, 28.05, .2); yaw = yaw * (1 - gl) + np.clip(y1, body_h - 1, body_h + 0.95) * gl; pit = pit * (1 - gl) + p1 * gl
gu = g(34.7, 36.0, .3); h1 = R1["p"] + up1 * 1.45 + FWD(R1["h"]) * .1; yh, ph1 = look(eye, h1); yh = rel(yh, body_h)
yaw = yaw * (1 - .55 * gu) + yh * .55 * gu; pit = pit * (1 - .5 * gu) + ph1 * .5 * gu
tr = S_TAIL * 1.0; Pt = at(tr + 1.0) + up1 * 1.35; yt, pt = look(eye, np.repeat(Pt[None], N, 0)); wt = g(36.6, 39.3, .6)
yaw = yaw * (1 - wt) + rel(yt, body_h) * wt; pit = pit * (1 - wt) + pt * wt
end = smooth((t - TURN0) / .5); hh = (R1["p"] + R2["p"]) / 2 + up1 * 1.42; ye, pe = look(eye, hh); ye = rel(ye, hd_s + np.pi)
ye = np.clip(ye, hd_s + np.pi - .6, hd_s + np.pi + .6); yaw = yaw * (1 - end) + (fwd_y * (1 - smooth((t - 40.2) / .5)) + ye * smooth((t - 40.2) / .5)) * end
pit = pit * (1 - end) + np.clip(pe, -.35, .3) * end
pit = pit * (1 - DOWNW) + LOOKD * DOWNW + .85 * np.arctan(gs(np.gradient(gs(dog[:, 2], 2.0)) / np.maximum(np.hypot(np.gradient(gs(dog[:, 0], 2.0)), np.gradient(gs(dog[:, 1], 2.0))), 1e-3), 2.0).clip(-.30, .4)) * DOWNW
_top = lambda R: look(eye, R["p"] + up1 * 1.62)[1]; _need = np.maximum(_top(R1), _top(R2)) - .52; pit = pit + .03 * np.log1p(np.exp(((_need - pit) / .03).clip(-40, 40))) * np.clip(1 - smooth((t - 26.8) / .3), 0, 1) * smooth((t - .0) / .01 + 1)          # their helmets stay in the picture
K_CAM, K_NOSE = .21, .26                                  # share of the real nodding: seen by the eyes, and of the snout against the view
yaw = gs(yaw, 2.2) + gal * .010 * np.sin(ph + 2.0); pit = gs(np.clip(pit, -.5, .5), 2.6) + gal * K_CAM * HP - .012 * jolt
roll = gal * (.020 * np.sin(ph + 1.2) + .008 * np.sin(2 * ph)) + gs(-0.35 * np.interp(s_d, S, curv) * 1.4 * (t < 24), 4) + .004 * jolt
nose_p = gal * K_NOSE * HP - .010 * jolt + (1 - gal) * .010 * np.sin(2 * np.pi * 4.2 * t) - .022 - .043 * gal; nose_y = gal * .035 * np.sin(ph + .6) + .012 * np.sin(2 * np.pi * .7 * t); nose_r = gal * .045 * np.sin(ph + 2.4)

def basis(yaw, pit, roll):
    """camera axes as matrix columns: right, up, back"""
    f = np.stack([-np.sin(yaw) * np.cos(pit), np.cos(yaw) * np.cos(pit), np.sin(pit)], -1)
    r = np.stack([np.cos(yaw), np.sin(yaw), 0 * yaw], -1); u = np.cross(r, f)
    c, s_ = np.cos(roll)[..., None], np.sin(roll)[..., None]
    return np.stack([r * c + u * s_, u * c - r * s_, -f], -1)
cam_pos, cam_rot = eye.copy(), basis(yaw, pit, roll)

# ---------------------------------------------------------------- the one move out of the eyes and round
def quat(m):
    w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2; x = np.sqrt(max(0, 1 + m[0, 0] - m[1, 1] - m[2, 2])) / 2
    y = np.sqrt(max(0, 1 - m[0, 0] + m[1, 1] - m[2, 2])) / 2; z = np.sqrt(max(0, 1 - m[0, 0] - m[1, 1] + m[2, 2])) / 2
    return np.array([w, np.copysign(x, m[2, 1] - m[1, 2]), np.copysign(y, m[0, 2] - m[2, 0]), np.copysign(z, m[1, 0] - m[0, 1])])
def mat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def slerp(a, b, u):
    d = a @ b
    if d < 0: b, d = -b, -d
    if d > .9995: return a + (b - a) * u
    o = np.arccos(d); return (np.sin((1 - u) * o) * a + np.sin(u * o) * b) / np.sin(o)
RAD, O0, O1 = 2.25, 17.75, 24.15
LENS0 = 13.0 + 7.0 * smooth((t - 39.5) / 1.6)
lens = LENS0 + 10.5 * smoother((t - 17.5) / 1.5) * (1 - smoother((t - 23.1) / 1.5))      # closer look while outside
OUT0, OUT1, BACK0, BACK1 = 17.12, 18.7, 23.25, 24.72
for i in np.where((t > OUT0) & (t < BACK1))[0]:
    q = t[i]; h = hd_s[i]; c = dog[i] + up1 * 0.36
    phi = 2 * np.pi * smoother((q - O0) / (O1 - O0) * .92 + .04) if q > O0 else 0.0
    phi = 2 * np.pi * np.clip((smoother(np.clip((q - O0) / (O1 - O0), 0, 1))), 0, 1)
    b = h - np.pi / 2 + phi                                                # starts behind, goes to his right side first
    ring = c + np.array([np.cos(b), np.sin(b), 0]) * RAD + up1 * (0.32 + 0.02 * np.sin(phi) ** 2)
    a = smoother((q - OUT0) / (OUT1 - OUT0)) * (1 - smoother((q - BACK0) / (BACK1 - BACK0)))
    over = .17 * smooth((q - 17.25) / .125) * (1 - smooth((q - 24.50) / .125)) * (1 - smooth((a - .15) / .40))          # straight up through the fur in two film pictures, never a black one            # rises over the head, between the ears
    cam_pos[i] = eye[i] * (1 - a) + ring * a + up1 * (over + .24 * np.sin(np.pi * np.clip((a - .10) / .90, 0, 1)) ** 1.5)          # over his back, not through the tail
    f = c + up1 * (0.05 - .16 * np.sin(phi) ** 2) - cam_pos[i]; ya, pi_ = np.arctan2(-f[0], f[1]), np.arctan2(f[2], np.hypot(f[0], f[1]))
    m = basis(np.array([ya]), np.array([pi_]), np.array([0.0]))[0]
    cam_rot[i] = mat(slerp(quat(cam_rot[i]), quat(m), smooth(np.clip((a - .12) / .55, 0, 1))))

# out of his eyes and back in: slowly up over his forehead, then low between his ears (film pictures 408..425 and the same way back 578..595)
_K = np.array([[408, 0, 0], [409, .0005, 0], [410, .005, 0], [411, .016, .001], [412, .033, .002], [413, .051, .006], [414, .065, .016], [415, .074, .032], [416, .080, .054], [417, .087, .084], [418, .097, .123], [419, .110, .172], [420, .127, .232], [421, .147, .304], [422, .170, .390], [423, .195, .490], [424, .220, .605], [425, .245, .735]]); _tf = t * 24; _fw = np.stack([-np.sin(yaw), np.cos(yaw), 0 * yaw], 1)
def _sm(x_, k_): w_ = np.hanning(k_ + 2)[1:-1]; w_ /= w_.sum(); return np.convolve(np.pad(x_, k_ // 2, mode="edge"), w_, "valid")
for sel_, x_, w_ in (((_tf >= 408) & (_tf <= 425), _tf, 1 - smooth((_tf - 418) / 7)), ((_tf >= 578) & (_tf <= 595), 1003 - _tf, smooth((_tf - 578) / 7))):
    u_ = _sm(np.interp(x_, _K[:, 0], _K[:, 1]), 5) + .032 * np.exp(-((_tf - 585.8) / 1.7) ** 2) * (_tf > 500);          # on the way back his head is raised: a little higher, or his fur closes the picture like a blink
    b_ = _sm(np.interp(x_, _K[:, 0], _K[:, 2]), 5); new_ = eye + np.stack([0 * u_, 0 * u_, u_], 1) - _fw * b_[:, None]; cam_pos[sel_] = (cam_pos * (1 - w_)[:, None] + new_ * w_[:, None])[sel_]

# ---------------------------------------------------------------- his front legs as he sees them (world positions of elbow, wrist, knuckles, toes)
def two_bone(a, w, l1, l2, pole):
    d = w - a; L = np.linalg.norm(d, axis=-1, keepdims=True); u = d / L; L = np.minimum(L, (l1 + l2) * .995); w = a + u * L; x = (l1 ** 2 - l2 ** 2 + L ** 2) / (2 * L); h = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0)); p = pole - (pole * u).sum(-1, keepdims=True) * u; p /= np.linalg.norm(p, axis=-1, keepdims=True) + 1e-9; return a + u * x + p * h, w
def legs():
    q = cyc(CYC, PH); e0 = cyc(EYEC, PH); out = {}; g_ = gal[:, None]
    slope = np.arctan(gs(np.gradient(gs(dog[:, 2], 1.0)) / np.maximum(np.hypot(np.gradient(dog[:, 0]), np.gradient(dog[:, 1])), 1e-3), 1.5).clip(-.30, .16)) * (1 - smooth((tau - TJ + .16) / .10)); F, R_ = FWD(body_h), RGT(body_h)
    for sd, x in (("Left", -1), ("Right", 1)):
        A_, E_, W_, T_ = (q[:, JI[sd + n]].copy() for n in ("Arm", "ForeArm", "Hand", "Hand_end")); l1, l2 = np.linalg.norm(A_ - E_, axis=1).mean(), np.linalg.norm(E_ - W_, axis=1).mean()
        d = ((PH - (DOWN[sd] - .115) + .5) % 1.0) - .5; reach = np.exp(-np.abs(d / .175) ** 2.6)          # the longer reach of a faster run
        hand = T_ - W_; tx = x * (.058 + .024 * reach); W2 = W_.copy(); W2[:, 0] = W_[:, 0] * .35 + tx * .65; W2 += np.stack([0 * reach, .185 * reach, (.032 if sd == "Left" else .052) * reach], -1); A2 = A_ + np.stack([0 * reach, .07 * reach, .015 * reach], -1); A2[:, 0] = x * .074; pol = E_ - A_; pol[:, 0] = x * .02; E2, W2 = two_bone(A2, W2, l1 * 1.10, l2 * 1.16, pol); h2 = hand.copy(); h2[:, 0] = hand[:, 0] * .4; T2 = W2 + h2 * 1.12; P4 = np.stack([A2, E2, W2, T2], 1)
        o = eye[:, None, :2] * 0; loc = P4 - np.stack([e0[:, 0] - EYM[0], e0[:, 1], 0 * e0[:, 0]], -1)[:, None]; fz = loc[..., 1:2]; wld = np.concatenate([eye[:, None, :2] + R_[:, None, :2] * loc[..., 0:1] + F[:, None, :2] * fz, (dog[:, 2] + EYE_F * np.tan(slope))[:, None, None] + np.tan(slope)[:, None, None] * fz + loc[..., 2:3] * (1 - 1.25 * duck / EYE_H - .24 * g(16.50, 17.02, .12))[:, None, None]], -1)
        out[sd] = wld
    return out
LEGS = legs()

# ---------------------------------------------------------------- water and mud thrown up by wheels and paws
def spray():
    r = np.random.default_rng(3); out = {}
    def emit(sf, lf, s0, s1, n, back, vf, vs, vu, rad, two):
        """n drops leave the ground while the wheel (or paw) passes s0..s1; speeds in m/s along, sideways, up"""
        se = r.uniform(s0, s1, n); te = np.interp(se, sf(_c[::20]), _c[::20]); side = r.choice([-1, 1], n) if two else r.normal(0, .5, n)
        l = lf(te); p = at(se - back, l + .05 * np.sign(side)); h = head(se - back); f = np.stack([-np.sin(h), np.cos(h), 0 * h], -1); q = np.stack([np.cos(h), np.sin(h), 0 * h], -1)
        v = f * r.uniform(*vf, n)[:, None] + q * (side * r.uniform(*vs, n))[:, None] + np.array([0, 0, 1.0]) * r.uniform(*vu, n)[:, None]
        p[:, 2] += .03; return te, p, v, r.uniform(*rad, n) * r.uniform(.5, 1, n)
    cat = lambda L: [np.concatenate(x) for x in zip(*L)]
    P0, P1 = S_PUD0 + .3, S_PUD1 - .3
    out["water"] = cat([emit(s_r1, l_r1, P0, P1, 700, .4, (1.5, 6), (1.2, 3.8), (1.5, 4.2), (.010, .045), True), emit(s_r2, l_r2, P0, P1, 800, .4, (1.5, 6), (1.2, 3.8), (1.5, 4.2), (.010, .045), True),
                        emit(s_dog, l_dog, P0, P1, 900, -.5, (5, 10.5), (.7, 2.6), (.8, 2.6), (.006, .026), True),
                        emit(s_dog, l_dog, P0, P0 + .9, 5000, -1.0, (5.5, 9.5), (.05, 1.9), (1.2, 3.8), (.004, .022), True), emit(s_dog, l_dog, P0 + 3.2, P0 + 4.2, 4500, -1.0, (5.5, 9.5), (.05, 1.9), (1.2, 3.8), (.004, .020), True)])
    out["mud"] = cat([emit(sf, lf, a, b, n, .6, (.5, 4.5), (.1, .9), (1.8, 4.6), (.006, .021), False) for sf, lf in ((s_r1, l_r1), (s_r2, l_r2)) for a, b, n in ((14.5, 34, 260), (34, 104, 520), (117, 150, 200), (176, 200, 160), (S_P - 6, S_TAIL - 6, 260))])
    te, p, v, rad = [], [], [], []
    for sd in DOWN:
        k = np.where(np.diff(np.floor(PH - DOWN[sd])) > 0)[0]
        for i in k:
            if gal[i] < .6 or t[i] > 38.5: continue
            n = 46; f, q = FWD(body_h[i]), RGT(body_h[i]); p0 = LEGS[sd][min(i + 1, N - 1), 3]; te.append(np.full(n, tau[i]) + r.uniform(0, .02, n)); p.append(p0 + f * r.normal(.03, .05, n)[:, None] + q * r.normal(0, .035, n)[:, None]); v.append(f * r.uniform(4.0, 10.5, n)[:, None] + q * (r.normal(0, .9, n) + (.5 if sd == "Right" else -.5))[:, None] + np.array([0, 0, 1.0]) * r.uniform(.5, 2.6, n)[:, None]); rad.append(.0012 + .0050 * r.random(n) ** 2.6)
    te, p, v, rad = map(np.concatenate, (te, p, v, rad)); p[:, 2] += .01; out["paw"] = [te, p, v, rad]
    return out
SPRAY = spray()
def drops(kind, q):
    """positions of all drops at world time q; those not in the air sit far below ground"""
    te, p, v, rad = SPRAY[kind]; a = q - te; x = p + v * a[:, None]; x[:, 2] -= .5 * G * a * a
    x[(a < 0) | (a > .95) | (x[:, 2] < p[:, 2] - .35)] = (0, 0, -500); return x, rad

if __name__ == "__main__":
    print("trail %.0f m, drop %.1f m; shortcut %.1f m against %.1f m on the trail" % (S[-1], Z[0] - Z[-1], np.linalg.norm((at(S_P) - at(S_A))[:2]), S_P - S_A))
    print("slow motion covers %.2f s of real flight, landing at t = %.2f s" % (world(25.0) - 17, np.interp(T_LAND, _c, _q)))
    v = np.linalg.norm(np.diff(dog, axis=0), axis=1) / np.maximum(np.diff(tau), 1e-6)
    print("dog speed by second:", " ".join("%.1f" % v[i * FPS:(i + 1) * FPS - 1].mean() for i in range(45)))
    print("strides per second:", " ".join("%.1f" % (PH[min((i + 1) * FPS, N - 1)] - PH[i * FPS]) for i in range(45)))
    for n, r in (("yellow", R1), ("blue", R2)): print(n, "ahead of dog (m):", " ".join("%.1f" % x for x in (r["s"] - s_d)[::2 * FPS]))
    dc = np.linalg.norm(np.diff(cam_pos, axis=0), axis=1); print("largest camera step per picture %.2f m at t = %.2f" % (dc.max(), t[dc.argmax()]))
    ang = np.degrees(np.arccos(np.clip([(np.trace(cam_rot[i].T @ cam_rot[i + 1]) - 1) / 2 for i in range(N - 1)], -1, 1)))
    k = np.argsort(-ang)[:6]; print("fastest turns (deg per picture):", [(round(float(t[i]), 2), round(float(ang[i]), 1)) for i in k])
