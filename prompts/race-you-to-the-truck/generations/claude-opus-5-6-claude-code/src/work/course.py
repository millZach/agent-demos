"""The race as numbers: trail, clock, dog, riders and camera for all 1080 pictures (45 s at 24 fps).
Units are metres and seconds. Heading 0 is +Y, left turns are positive, lateral l > 0 is to the right.
Used by layout.py (Blender) and can be checked without Blender:  python3 course.py"""
import numpy as np
FPS, N = 24, 1080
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
K_SLOW = 0.035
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
    land = 0.42 * smooth((s - S_LIP - 2.6) / 1.6) * (1 - smooth((s - S_LIP - 4.6) / 4.2)) * (s > S_LIP)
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
TA = world(27.44); TP = world(34.05); TJ = world(39.0); T_LAND = T_LIP + 0.707
L_AIR = 6.2
s_dog = pchip([0, 1.2, 3, 9, 13, T_LIP, T_LAND, TA, TP, TJ, TJ + 0.36, TJ + 0.9, 60],
              [S_START, 19.0, 33, 85.5, 121, S_LIP, S_LIP + L_AIR, S_A, S_P, S_TAIL - 2.0, S_TAIL + 0.20, S_TAIL + 0.55, S_TAIL + 0.56])
_d = lambda q: float(s_dog(q))
T37, T_ST = world(37.4), world(40.7)
s_r1 = pchip([0, 3, 5.6, 8.3, 10, 13, 15.85, T_LIP, T_LAND, TA, TP, T37, TJ, T_ST, 60],
             [_d(0)+6.4, _d(3)+6.3, _d(5.6)+5.6, _d(8.3)+5.2, _d(10)+7.6, _d(13)+9.2, S_LIP, S_LIP+10.4, S_LIP+17.4, S_A+16.5, S_P+1.15, _d(T37)+0.15, _d(TJ)-2.2, S_TAIL-1.22, S_TAIL-1.21])
s_r2 = pchip([0, 3, 5.6, 8.3, 10, 13, 16.42, T_LIP, T_LAND, TA, TP, T37, TJ, T_ST+.35, 60],
             [_d(0)+2.9, _d(3)+2.9, _d(5.6)+2.5, _d(8.3)+2.0, _d(10)+3.7, _d(13)+4.6, S_LIP, S_LIP+5.2, S_LIP+12.0, S_A+11.6, S_P-3.6, _d(T37)-4.8, _d(TJ)-6.9, S_TAIL-1.42, S_TAIL-1.41])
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
    z, fly = air(s, KICK_H, 0.337); on[:, 2] = z + bank(s, l) * (~fly)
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

# ---------------------------------------------------------------- dog's eye and gaze
CAD = 3.0
ph = 2 * np.pi * CAD * tau
gal = np.where(fly_d, 0.0, 1.0) * np.where(tau > TJ + .3, 0.0, 1.0); gal = gauss(gal, 1.5)
FWD = lambda h: np.stack([-np.sin(h), np.cos(h), 0 * h], -1)
EYE_F, EYE_H = 0.40, 0.50                                # eye is this far in front of the body centre, above the ground
hd_s = gauss(np.unwrap(hd_d), 3)
TURN0, TURN1 = 39.55, 40.45                                # spins round on the tailgate
spin = np.pi * smoother((t - TURN0) / (TURN1 - TURN0))
body_h = hd_s + spin
duck = 0.17 * np.exp(-((s_d - (S_A + 0.40 * (S_P - S_A))) / 3.2) ** 2)
sit = 0.05 * smooth((t - 40.4) / 0.8)
eye = dog + FWD(body_h) * EYE_F * np.where(t > TURN0, 1, 1)[:, None]
eye[:, 2] = gauss(dog[:, 2], 1.6) + EYE_H - duck + sit + gal * 0.036 * np.sin(ph)
eye += FWD(body_h) * (gal * 0.028 * np.sin(ph + 2))[:, None]
eye[:, :2] = np.where((t < 17)[:, None] | (t > 25.2)[:, None], eye[:, :2], eye[:, :2])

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
yaw = gauss(yaw, 2.2); pit = gauss(np.clip(pit, -.5, .5), 2.6) - 0.035 + gal * 0.022 * np.sin(ph + 1.0)
roll = gal * 0.012 * np.sin(ph / 2) + gauss(-0.35 * np.interp(s_d, S, curv) * 1.4 * (t < 24), 4)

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
RAD, O0, O1 = 1.55, 17.75, 24.15
lens = 17.5 + 8.5 * smoother((t - 17.5) / 1.5) * (1 - smoother((t - 23.1) / 1.5))      # closer look while outside
OUT0, OUT1, BACK0, BACK1 = 17.12, 18.7, 23.25, 24.72
for i in np.where((t > OUT0) & (t < BACK1))[0]:
    q = t[i]; h = hd_s[i]; c = dog[i] + up1 * 0.36
    phi = 2 * np.pi * smoother((q - O0) / (O1 - O0) * .92 + .04) if q > O0 else 0.0
    phi = 2 * np.pi * np.clip((smoother(np.clip((q - O0) / (O1 - O0), 0, 1))), 0, 1)
    b = h - np.pi / 2 + phi                                                # starts behind, goes to his right side first
    ring = c + np.array([np.cos(b), np.sin(b), 0]) * RAD + up1 * (0.30 + 0.10 * np.cos(phi))
    a = smoother((q - OUT0) / (OUT1 - OUT0)) * (1 - smoother((q - BACK0) / (BACK1 - BACK0)))
    over = np.sin(np.pi * np.clip(a / .45, 0, 1)) * (a < .45) * 0.16            # rises over the head, between the ears
    cam_pos[i] = eye[i] * (1 - a) + ring * a + up1 * over
    f = c + up1 * 0.05 - cam_pos[i]; ya, pi_ = np.arctan2(-f[0], f[1]), np.arctan2(f[2], np.hypot(f[0], f[1]))
    m = basis(np.array([ya]), np.array([pi_]), np.array([0.0]))[0]
    cam_rot[i] = mat(slerp(quat(cam_rot[i]), quat(m), smooth(np.clip((a - .12) / .55, 0, 1))))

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
    print("dog speed by second:", " ".join("%.1f" % v[i * 24:(i + 1) * 24 - 1].mean() for i in range(45)))
    for n, r in (("yellow", R1), ("blue", R2)): print(n, "ahead of dog (m):", " ".join("%.1f" % x for x in (r["s"] - s_d)[::48]))
    dc = np.linalg.norm(np.diff(cam_pos, axis=0), axis=1); print("largest camera step per picture %.2f m at t = %.2f" % (dc.max(), t[dc.argmax()]))
    ang = np.degrees(np.arccos(np.clip([(np.trace(cam_rot[i].T @ cam_rot[i + 1]) - 1) / 2 for i in range(N - 1)], -1, 1)))
    k = np.argsort(-ang)[:6]; print("fastest turns (deg per picture):", [(round(float(t[i]), 2), round(float(ang[i]), 1)) for i in k])
