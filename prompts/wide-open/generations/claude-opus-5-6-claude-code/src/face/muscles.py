"""What the muscles do: for points in the symmetric space (mm) the way each one goes at full strength. The same functions move skin, lashes, brows and beard.
The sculpt has its lips a little apart; "close" brings them together. pose = sculpt + sum of value x field."""
import numpy as np
from numba import njit, prange
import shape
from shape import EX, LIPZ, LIPY, W_, HU, HL

CHIN = (5.0, .9)                                    # the fold beside the chin: width and depth in mm. make.py takes a softer one for the stranger, whose beard drew a black line there
NAMES = ["close", "jaw", "smile_r", "smile_l", "teeth", "brow_r", "brow_l", "worry", "wide", "squint", "down", "blink", "blinkmid", "pucker", "press", "flare", "cover", "seal", "joy", "cheek_r", "cheek_l"]
JOY = False                                         # make.py sets it for the stranger: the muscle "joy" goes on top of an open smile


@njit(parallel=True)
def _mouth(ax, a):
    o = np.empty((len(ax), 6))
    for i in prange(len(ax)):
        o[i] = shape.mouth(ax[i], a)
    return o


@njit(parallel=True)
def _lids(ax, a):
    o = np.empty((len(ax), 3))
    for i in prange(len(ax)):
        o[i] = shape.lids(ax[i], a)
    return o


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def g(a, s):
    return np.exp(-(a / s) ** 2)


def line(P, A, B):
    A, B = np.array(A, float), np.array(B, float); u = B - A; h = np.clip(((P - A) @ u) / (u @ u), 0, 1); return np.linalg.norm(P - A - h[:, None] * u, axis=1), h


JAW = np.array([0., -68., -22.])            # the hinge in front of the ears


def swing(P, deg):
    """turn about the hinge of the jaw: mouth opens for positive degrees"""
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); q = P - JAW; o = P.copy(); o[:, 1] = JAW[1] + q[:, 1] * c + q[:, 2] * s; o[:, 2] = JAW[2] - q[:, 1] * s + q[:, 2] * c; return o


def fields(P, a):
    """P: (n, 3) in the symmetric space. Returns {name: (n, 3)} in mm."""
    P = np.asarray(P, float); x, y, z = P.T; ax = np.abs(x); sg = np.sign(x) + (x == 0); W, L = a[W_], a[LIPZ]; o = {}
    zc, gu, gl, ub, lb, yl = _mouth(ax, a).T; zu, zl, u = _lids(ax, a).T; q = np.clip(ax / W, 0, 1)
    V = lambda dx, dy, dz: np.stack(np.broadcast_arrays(np.asarray(dx, float), np.asarray(dy, float), np.asarray(dz, float)), 1).copy()
    A = np.stack([ax, y, z], 1); up = z > zc                                                          # side of the lip line
    front = ss(-14, 4, y); inmouth = ss(W + 3, W - 2, ax)
    # ---- lips together: each edge goes to the lip line and a hair past it
    e = np.where(up, z - (zc + gu), (zc - gl) - z); w = np.where(e < 0, 1, g(np.maximum(e, 0), 6.5)) * front * (ax < W - 1.0)
    o["close"] = V(0, -.25 * w * (1 - q), np.where(up, -(gu + .22), gl + .22) * w)
    # ---- jaw, 10 degrees: everything below a line from the corner of the mouth to the hinge
    k = np.clip((13 - y) / 81, 0, 1); ln = np.where(ax < W, zc, L - .3) + (JAW[2] - L) * k ** 1.15; soft = 9 + 9 * ss(0, 24, np.hypot(np.maximum(ax - W + 1, 0), np.maximum(12 - y, 0) * .5))
    w = ss(soft, -soft, z - ln); t = 1 - np.sqrt(np.clip(1 - (ax / (W - 1.2)) ** 2, 0, 1)); w = np.where((ax < W - 1.2) & (y > -10), np.where(up, w * t, 1 - (1 - w) * t), w)   # an oval opening: the lips meet half way at the corner
    below = (-111 + (7 - y) * .474) - z; w = w * (1 - ss(2, 34, below)) * ss(-82, -48, y); w *= 1 - .55 * ss(48, 64, ax) * ss(-72, -40, z)
    o["jaw"] = (swing(P, 10) - P) * w[:, None]
    # ---- the smile of one side
    d, h = line(A, (0, 24, L), (W + 2, 12, L)); wm = g(d, 15.0) * front; s = np.clip(ax / W, 0, 1.06)
    dx = 8.4 * s ** 1.15 * g(np.maximum(d - 2, 0), 23); dz = (12.0 * np.where(up, np.minimum(s, 1) ** 2.3, np.minimum(s, 1) ** 3.0) + np.where(up, .3, -1.2) * (1 - s ** 2).clip(0)) * g(np.maximum(d - 2, 0), 22); dy = -(5.2 * s ** 2 + 1.6 * (1 - s ** 2).clip(0)) * g(np.maximum(d - 2, 0), 20)
    S = V(dx * front, dy * front, dz * front)
    m0 = _mouth(np.full(1, .36 * W), a)[0]; flat = np.where(ax < .36 * W, (m0[0] + m0[1]) - (zc + gu), 0) * up * g(np.maximum(z - zc - gu, 0), 7) * front; ubf = np.where(ax < .36 * W, m0[3] - ub, 0) * up * ss(0, 5, z - zc - gu) * g(np.maximum(z - ub, 0), 5) * front
    S[:, 2] += .95 * flat * (1 - ss(0, 6, z - zc - gu)) + .6 * ubf - .20 * np.clip(z - zc - gu, 0, 9) * up * inmouth * g(np.maximum(z - ub, 0), 6) * front      # the upper lip is stretched wide, thin and straight: no bow, no point in the middle
    S[:, 2] += np.where(up, .10, -.05) * (z - zc) * inmouth * g(z - zc, 9) * -1.4                      # the red gets thinner as it is pulled wide
    S += o["close"] * (.92 * ss(.80, .985, q))[:, None]                                                 # the lips meet before the corner, so that it ends round and soft
    c = np.linalg.norm((A - [37, 8, -31]) / [17, 22, 15], axis=1); c = g(c, .95); S += V(1.7 * c, 6.3 * c, 7.3 * c)                       # the cheek lifts and rounds
    d, h = line(A, (19.5, 17, -40), (W + 9.5, 9, L + 3)); f = g(d, 5.0) * np.sin(np.pi * np.clip(h * .85 + .15, 0, 1)); S += V(.2 * f, -1.15 * f, 0)                    # the fold
    d, h = line(A, (25, 17, -38), (W + 16, 6, L + 5)); f = g(d, 8.0) * np.sin(np.pi * np.clip(h * .8 + .1, 0, 1)); S += V(1.0 * f, 1.6 * f, .5 * f)                                   # and the cheek hanging over it
    f = np.exp(-(((A - [16, 19, -42]) / [7, 9, 8]) ** 2).sum(1)); S += V(2.0 * f, -.6 * f, .9 * f)                                       # wings of the nose
    d, h = line(A, (W + 9, 8, L - 2), (W + 7, 4, L - 16)); f = g(d, CHIN[0]); S += V(0, -CHIN[1] * f, 0)                                        # a fold beside the chin
    # eyes in the smile: the lower lid comes up and bunches
    eye = (ax > 12) & (ax < 58) & (z > -26) & (z < 26) & (y > -14); ue = np.clip(u, 0, 1); mid = np.sin(np.pi * ue) ** .7 * ((u > -.02) & (u < 1.02)); r = np.sqrt((ax - EX) ** 2 + y ** 2 + z ** 2)
    zm = .5 * (zu + zl); upl = z > zm; low = eye & ~upl; hi = eye & upl

    def lid(du, dl, ru=5.2, rl=7.0):
        """slides the lid edges over the ball: du, dl in mm of height (up is +), fading out over ru, rl mm away from the edge"""
        wu = np.where(hi, np.where(z < zu + .6, 1, g(z - zu - .6, ru)), 0) * mid; wl = np.where(low, np.where(z > zl - .6, 1, g(zl - .6 - z, rl)), 0) * mid; m = du * wu + dl * wl
        t = m / 13.2; rr = np.hypot(y, z); D = np.zeros_like(P); on = eye & (y > 0) & (rr < 17.5)
        yy = y * np.cos(t) - z * np.sin(t); zz = y * np.sin(t) + z * np.cos(t); D[:, 1] = np.where(on, yy - y, 0); D[:, 2] = np.where(on, zz - z, np.where(eye, m * .9, 0)); return D
    S += lid(-.15, 2.2); d, h = line(A, (21, 13.4, -9.5), (43, 9.5, -9.0)); f = g(d, 2.8); S += V(0, 1.1 * f, 1.0 * f); d, h = line(A, (20, 13, -13.5), (46, 6, -13)); S += V(0, -.6 * g(d, 2.0), 0)
    f = np.exp(-(((A - [52, -3, -2]) / [8, 12, 11]) ** 2).sum(1)); S += V(-.4 * f, -.3 * f, .9 * f)
    S[:, 0] *= sg; side = ss(-7, 7, x); o["smile_r"] = S * side[:, None]; o["smile_l"] = S * (1 - side)[:, None]
    s1 = np.minimum(q, 1); du = 12.0 * s1 ** 2.3 + .3 * (1 - s1 ** 2) + .95 * np.where(ax < .36 * W, (m0[0] + m0[1]) - (zc + gu), 0); dl = 12.0 * s1 ** 3 - 1.2 * (1 - s1 ** 2); e = np.where(up, z - (zc + gu), (zc - gl) - z); w = np.where(e < 0, 1, g(np.maximum(e, 0), 6.5)) * front * (ax < W - 1.0)
    o["seal"] = V(0, 0, np.where(up, -.5, .5) * (du - dl) * w)                                         # what a smile opens, a smile with closed lips takes back
    # ---- upper lip lifted and lower lip dropped, so that teeth show
    w = np.where(up, 5.2 * g(np.maximum(z - zc - gu, 0), 11), -.5 * g(np.maximum(zc - gl - z, 0), 9)) * np.clip(1 - (ax / (W + 1)) ** 3.4, 0, 1) * front; o["teeth"] = V(0, np.where(up, .10, -.10) * np.abs(w), w)
    w = np.where(up, 0, 3.4 * g(np.maximum(zc - gl - z, 0), 9)) * np.clip(1 - (ax / (W + 1)) ** 4, 0, 1) * front; o["cover"] = V(0, .10 * w, w)                    # the lower lip hides the lower teeth, as in a laugh
    # ---- brows up, one side each: the arch rises in the middle and outside, the inner ends hardly
    w = ss(6.5, 19, z) * (1 - .92 * ss(26, 76, z)) * ss(74, 50, ax) * ss(-34, -2, y); w2 = g(z - 27, 7) * ss(56, 36, ax) * ss(-10, 6, y)
    B = V(0, .10 * 8 * w2 - 1.0 * w * ss(20, 60, z), 8.0 * w * (.50 + .56 * ss(9, 34, ax))); B += lid(.7, 0); o["brow_r"] = B * side[:, None]; o["brow_l"] = B * (1 - side)[:, None]
    # ---- worry: inner ends of the brows up and together
    w = ss(8, 17, z) * (1 - ss(24, 52, z)) * g(ax, 21) * ss(0, 14, y); o["worry"] = V(-2.6 * sg * w * ss(0, 7, ax), .7 * w * g(ax, 9), 5.0 * w)
    # ---- lids
    o["wide"] = lid(2.5, -.75, 4.2); o["squint"] = lid(-.7, 2.7) + V(0, .8 * g(line(A, (21, 13.4, -9), (43, 9.5, -8.5))[0], 3.2), 0); o["down"] = lid(-3.6, -1.1, 6.5)
    ap = zu - zl; o["blink"] = lid(0, 0); wu = np.where(hi, np.where(z < zu + .6, 1, g(z - zu - .6, 6.5)), 0) * (u > -.02) * (u < 1.02); wl = np.where(low, np.where(z > zl - .6, 1, g(zl - .6 - z, 4.0)), 0) * (u > -.02) * (u < 1.02)
    o["blink"] = V(0, .5 * wu, -(ap * .88) * wu + ap * .10 * wl); o["blinkmid"] = V(0, 1.7 * wu * mid, 0)
    # ---- lips forward and narrow, for the rim of the cup
    d, h = line(A, (0, 26, L), (W, 14, L)); f = g(np.maximum(d - 3, 0), 12) * front; o["pucker"] = V(-6.0 * np.clip(x / W, -1.2, 1.2) * f, (4.6 * (1 - .4 * q) + 1.0) * f, np.where(up, -.8, 1.0) * f * inmouth)
    # ---- lips pressed inwards (half smiles, holding a laugh)
    f = np.where(up, g(z - zc, 7), g(z - zc, 9)) * inmouth * front; o["press"] = V(0, -1.6 * f, np.where(up, -.9, 1.2) * f)
    f = np.exp(-(((A - [14, 21, -43]) / [6, 8, 6]) ** 2).sum(1)); o["flare"] = V(1.5 * f * sg, 0, .5 * f)
    # ---- joy, only for the stranger: both lips become one curve with the corners high, and "cheeks": they rise and round, a fold from the nose to the corner, small lines beside the eyes. "cheeks" also goes with a closed smile
    J, C = np.zeros_like(P), np.zeros_like(P)
    if JOY:
        s = np.clip(ax / W, 0, 1.06); s1 = np.minimum(s, 1); d, h = line(A, (0, 24, L), (W + 2, 12, L)); k = g(np.maximum(d - 2, 0), 17) * front
        J += V(2.4 * s * k, -1.2 * s ** 2 * k, np.where(up, 4.6 * s1 ** 1.7 - 1.5 * (1 - s1 ** 2), 4.8 * s1 ** 2.0 - 1.9 * (1 - s1 ** 2)) * k)
        J += o["close"] * (2.1 * ss(.56, .94, q))[:, None]                                                   # the opening ends round, before the corner
        c = np.linalg.norm((A - [36, 9, -30]) / [16, 21, 14], axis=1); c = g(c, .95); C += V(1.4 * c, 3.4 * c, 3.4 * c)
        d, h = line(A, (19.5, 17, -41), (W + 10.5, 9, L + 4)); f = np.sin(np.pi * np.clip(h * .85 + .13, 0, 1)); C += V(0, -.8 * g(d, 4.8) * f, 0); d, h = line(A, (26, 17, -38), (W + 17, 6, L + 7)); f = g(d, 6.5) * np.sin(np.pi * np.clip(h * .8 + .1, 0, 1)); C += V(.8 * f, 1.5 * f, .5 * f)
        for q_, w_ in (((56, -5, 8), .8), ((58.5, -8, .5), 1.0), ((56.5, -5, -7.5), .9)):
            d, h = line(A, (45.5, 5.5, -1), q_); f = np.sin(np.pi * np.clip(h, 0, 1)) ** .6 * (h > 0) * (h < 1); C += V(0, w_ * (-.75 * g(d, .95) + .35 * g(d - 2.0, .9)) * f, 0)
        d, h = line(A, (21, 13.4, -12.5), (45, 6, -11.5)); C += V(0, -.7 * g(d, 1.5) * np.sin(np.pi * np.clip(h, 0, 1)), 0); J[:, 0] *= sg; C[:, 0] *= sg
    o["joy"] = J; k = ss(-5, 5, P[:, 0])[:, None]; o["cheek_r"], o["cheek_l"] = C * k, C * (1 - k)      # his right and his left
    return o


def pose(P, a, values):
    F = fields(P, a); out = np.array(P, float)
    for k, v in values.items():
        out = out + v * F[k]
    return out


# faces to look at: {muscle: strength}
FACES = dict(
    sculpt={},
    calm=dict(close=1, down=.0),
    curious=dict(close=.9, brow_r=.12, brow_l=.05),
    wide=dict(close=.35, wide=1, brow_r=.75, brow_l=.62, jaw=.35),
    grin=dict(close=.0, smile_r=1.0, smile_l=.86, teeth=.75, jaw=.15, brow_r=.25, brow_l=.2, squint=.2),
    laugh=dict(close=0, smile_r=1.08, smile_l=1.0, teeth=.8, jaw=1.0, squint=.45, brow_r=.1),
    drink=dict(close=.1, pucker=.7, jaw=.45, down=.5, smile_r=.25, smile_l=.25),
    nervous=dict(close=1, press=.45, smile_r=.5, smile_l=.2, worry=.7, brow_r=.6, brow_l=.5),
)
