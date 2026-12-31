"""The living cuttlefish: pose, colours and body as functions of the second t.
    from reef import animal
    animal.put(sc, t)                      the maker
    animal.far(sc, t, place, turn, seed)   a small one for the distance"""
import math

import numpy as np

from reef import place as pl
from reef.bl import data, ss

from reef.anatomy import BEND, EYE, EYE_R, ML, OUT, PAIR, RING, SLOPE, arms, bend as hang, taper, turn

NS = 240
BACK = .345                                      # so far it backs off, pulling the lid down with it; its hands come along and lie on the desk in front of the shell
BULGE = 1.35                                     # the cornea is rounder than the ball of the eye
DROOP = 30.0
REACH = (.158, .150, .200, .095)                 # where arm 5 meets the keys and where its end lies (right of the middle, from the hinge)
TIGHT = 2.4                                      # smallest radius of a bend, in radii of the arm


def smooth(a, b, t):
    return float(ss(a, b, t))


def gate(x, up=.22, down=.42):
    """0 .. 1 while x goes 0 .. 1: soft start, an even middle, a long soft end. Of all smooth ways the one that needs little top speed (1.47 times the mean)"""
    x = np.clip(x, 0, 1)
    S = lambda u: u**3 - u**4 / 2                                    # the area under a soft step
    y = np.where(x < up, up * S(x / up), np.where(x < 1 - down, x - up / 2, 1 - (up + down) / 2 - down * S((1 - x) / down)))
    return y / (1 - (up + down) / 2)


def bump(a, b, t):
    """a soft hill between a and b"""
    return math.sin(math.pi * min(max((t - a) / (b - a), 0), 1))**2


# the stretch after the clap of the lid. Every arm has its own second in which its root lets go; the tip follows LATE seconds later; it takes TAKES seconds at every place.
# order: the upper pair first, then side by side downwards, the two that pushed the lid when they are free
FROM = np.array([17.17, 17.22, 17.18, 17.31, 17.14, 17.18, 17.34, 17.28])
TAKES = np.array([1.27, 1.12, 1.20, 1.19, 1.28, 1.30, 1.06, 1.16])
LATE = .14
CLEAR = .085
BUD = (12, 34, .86)                               # degrees outwards at the root, more at the tip, length
SHORT = .3                                        # how far an arm draws itself together on the way before it reaches out (0 swings at full length, 1 straight across)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    x, y, z = axis
    return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s], [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s], [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])


def spline(P, n=NS):
    """smooth line through points (centripetal Catmull-Rom), evenly spaced"""
    P = np.asarray(P, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i-1:i+3]
        t0 = 0; t1 = t0 + max(np.linalg.norm(p1-p0), 1e-5)**.5; t2 = t1 + max(np.linalg.norm(p2-p1), 1e-5)**.5; t3 = t2 + max(np.linalg.norm(p3-p2), 1e-5)**.5
        t = np.linspace(t1, t2, 40, endpoint=False)[:, None]
        a1 = (t1-t)/(t1-t0)*p0 + (t-t0)/(t1-t0)*p1; a2 = (t2-t)/(t2-t1)*p1 + (t-t1)/(t2-t1)*p2; a3 = (t3-t)/(t3-t2)*p2 + (t-t2)/(t3-t2)*p3
        b1 = (t2-t)/(t2-t0)*a1 + (t-t0)/(t2-t0)*a2; b2 = (t3-t)/(t3-t1)*a2 + (t-t1)/(t3-t1)*a3
        out.append((t2-t)/(t2-t1)*b1 + (t-t1)/(t2-t1)*b2)
    Q = np.vstack(out + [P[-2:-1]])
    return even(Q, n)


def even(Q, n):
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s = np.linspace(0, l[-1], n)
    return np.stack([np.interp(s, l, Q[:, k]) for k in range(3)], 1)


def soft(a, b, t):
    """0 .. 1 between a and b, smooth also in its force: for what begins in the middle of a drift"""
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x**3 * (10 - 15 * x + 6 * x * x)


# after the film's own part (18.75 .. 21.9 it is one room in the wall, seen small): every arm folds again in its own time
PATS = 3
LOOK = 27                                           # degrees
FOLD = np.array([18.90, 19.10, 19.22, 18.98, 18.80, 19.05, 18.88, 19.15])


_T = np.linspace(17.8, 22.8, 1001)
_G = np.exp(-np.maximum(_T - 18.10, 0) / .42) * np.clip((_T - 17.90) / .36, 0, 1)**2 * (3 - 2 * np.clip((_T - 17.90) / .36, 0, 1))
_G = np.r_[0, np.cumsum((_G[1:] + _G[:-1]) / 2 * .005)]


def glide(t):
    """0 .. 1: it does not stop in the water, it glides on and gets slower and slower"""
    return float(np.interp(t, _T, _G / _G[-1]))


class Pose:
    """everything that depends on t. Head frame -> world: H (3x3), h"""

    def __init__(self, t, seed=0, lying=False, raw=False, stay=False):
        """lying: only how the arms lie on keys, desk and lid at this second (self.typing). raw: the arms before the smoothing over time.
        stay: it stays stretched out as at 18.8 (one of those in the distance)"""
        self.t, self.raw, self.stay = t, raw, stay
        on = self.on = min(t, 18.8) if stay else t
        st = self.stretch = float(gate((t - 17.15) / 1.30))      # the body: it lets go of the desk when the lid has shut and drifts up and towards us
        push = self.push = smooth(16.25, 16.64, t)                    # two arms at the lid; they stay there until the stretch takes them away
        w = 2 * np.pi * t
        early = 1 - smooth(15.0, 16.15, t)                           # it leans in for the click, before that the camera needs the room
        back = self.back = smooth(16.60, 17.16, t)                    # it backs off, so that the lid can swing down in front of its face
        near = 1 - smooth(15.0, 15.6, t)
        click = smooth(15.10, 15.55, t) * (1 - smooth(15.92, 16.40, t))     # the button must be seen when the tentacle hits it
        n = .515 + .085 * early + .055 * near + .052 * click + BACK * back - (BACK - .130) * st + .004 * math.sin(w * .31) - .016 * bump(16.26, 16.86, t)      # it leans forward while two arms reach for the lid
        z = -.262 - .022 * early - .035 * near - .028 * click + .020 * back * (1 - st) + .085 * st + .004 * math.sin(w * .42 + 1) - .016 * bump(17.02, 17.52, t)      # it ducks a little before it rises
        pitch = 9 - 24 * st + 1.2 * math.sin(w * .27)
        f, l = -pl.NH, -pl.U
        # when the show is over: it sinks back to its shell, looks round to us and away again, and lays one arm on the lid
        calm = self.calm = soft(18.80, 20.60, on)
        pat = self.pat = soft(19.25, 20.05, on) * (1 - soft(21.35, 22.3, on))
        look = soft(18.85, 19.95, on) - 1.5 * soft(20.35, 21.65, on)
        yaw = -3 - 33 * st - 4 * glide(t) + LOOK * look                                           # turns its side to us
        f, l = f * np.cos(np.radians(yaw)) + l * np.sin(np.radians(yaw)), l * np.cos(np.radians(yaw)) - f * np.sin(np.radians(yaw))
        H = np.stack([f, l, pl.Z], 1)
        pitch += 9 * calm - 5 * pat
        self.H = H @ rot((0, 1, 0), pitch) @ rot((1, 0, 0), 2.5 * math.sin(w * .23) + 17 * st + 3 * glide(t))
        self.h = np.array([pl.C[0], pl.C[1], 0]) + pl.NH * n + pl.Z * z + pl.U * (-.012 - .055 * click) + st * np.array([.27, -.42, .165]) + glide(t) * np.array([.030, -.044, .026]) + calm * np.array([-.24, .05, -.15]) + soft(18.8, 20, on) * np.array([.010 * math.sin(2.1 * t), 0, .014 * math.sin(2.9 * t + .6)])      # it lets go and drifts towards us
        self.pitch = pitch
        self.droop = DROOP * (1 - st)                                 # the crown hangs down to the keys
        self.lie()
        if not lying:
            self.lines()
        if not lying and not raw:
            self.spine()

    def world(self, P):
        return P @ self.H.T + self.h

    def matrix(self):
        from mathutils import Matrix
        return Matrix([[*map(float, self.H[i]), float(self.h[i])] for i in range(3)] + [[0, 0, 0, 1]])

    def local(self, P):
        return (np.asarray(P, float) - self.h) @ self.H

    # ---------------------------------------------------------------- arms
    def lie(self):
        B, D, N, L, R = self.A = arms()[:5]
        B, D, N = hang(B, self.droop), turn(D, self.droop), turn(N, self.droop)      # as it hangs now
        t = self.t
        typing = []
        # contact with the keys: x (outwards), m (from the hinge), where the lying end points to
        touch = {0: [(-.050, .125), (-.035, .080)], 1: [(-.140, .105), (-.110, .062)], 2: [(-.215, .150), (-.185, .098)], 3: [(-.150, .220), (-.128, .168)],
                 4: [(.020, .115), (.030, .072)], 5: [(.092, .118), (.070, .070)], 6: [(.205, .140), (.196, .090)], 7: [(.085, .225), (.070, .175)]}
        back = self.back
        for k in range(8):
            sg = 1 if k > 3 else -1                                  # world right +
            p = k % 4
            b, d = self.world(B[k]), self.H @ D[k]
            (x1, m1), (x2, m2) = touch[k]
            m1, m2 = m1 + BACK * back, m2 + BACK * back               # off the keys, onto the desk in front of the shell
            if k in (0, 4):                                           # the tips of the upper pair would lie where the edge of the lid comes down: they draw them back in time
                away = smooth(16.78, 17.12, t)
                m1, m2 = m1 + .045 * away, m2 + CLEAR * away
            air = .07 * math.sin(math.pi * back)
            hit = max(0, math.sin(2 * np.pi * (t * (2.6 + .3 * (k % 3)) + k * .37)))**3 * (1 - back) * (.5 if k == 3 else 1)
            out = [.045, .075, .085, .055][p] * (1 - .75 * self.push * (k == 7))      # makes room for the arm that goes to the lid
            up = [.030, .020, .000, -.02][p]
            q1 = b + d * .055
            mid = pl.shell(x1 + sg * out, .5 * m1 + .5 * (.25 + BACK * back) + .012, .062 + up + air)
            w1 = pl.shell(x1 + sg * out * .45, m1 + .030, .022 + .5 * up + air)
            c1 = pl.shell(x1, m1, .004 + .010 * hit + air)
            c2 = pl.shell(x2, m2, .002 + .020 * hit + air)
            end = pl.shell(x2 - sg * .030, m2 - .016, .016 + .02 * hit + air)
            if k == 5:                                               # the one we see from above at the screen: no knee, a long slope that runs out over the pearls
                # when it backs off this arm does not go down to the desk, it stays up and in front of the mouth: the next one lies across below it, on its way to the lid
                up5 = smooth(16.66, 17.04, t)
                x1, m1, x2, m2 = REACH[0] - .050 * up5, REACH[1] + BACK * back, REACH[2] - .085 * up5, REACH[3] + BACK * back
                mid = pl.shell(0.5 * REACH[0] + .035 - .020 * up5, m1 + 0.085, 0.095 + air + .075 * up5)
                w1 = pl.shell(0.8 * REACH[0] + .020 - .040 * up5, m1 + 0.048, 0.048 + air + .100 * up5)
                c1, c2 = pl.shell(x1, m1, .018 + .010 * hit + air + .110 * up5), pl.shell(x2, m2, .006 + .020 * hit + air + .115 * up5)
                end = pl.shell(x2 + .010 - .02 * up5, m2 - .026, .020 + .02 * hit + air + .125 * up5)
            typing.append(spline([b, q1, mid, w1, c1, c2, end]))
        if self.push > 0:                                            # two arms go up to the rim of the lid
            a = np.radians(pl.lid_angle(t))
            v = pl.V * np.cos(a) + pl.Nn * np.sin(a)
            nn = pl.Nn * np.cos(a) - pl.V * np.sin(a)
            # first they reach past the edge with the tip stretched out, then the tip rolls round it: never through the lid
            roll = smooth(16.50, 16.77, t)
            def hook(rim, away, length):
                """the last three points: a tip of this length that points away from the edge (0) and rolls round it onto the back (1)"""
                a1, a2 = np.radians(-14 + 90 * roll), np.radians(-20 + 192 * roll)      # the back is domed: it falls away from the edge by about 45 degrees
                q1 = rim + away * .008 + length * .40 * (away * np.cos(a1) - nn * np.sin(a1))
                return q1, q1 + length * .58 * (away * np.cos(a2) - nn * np.sin(a2))
            k, r, x = 1, .405, -.17                                  # the left one over the top edge
            rim = pl.HINGE + pl.U * x + v * r
            b, d = self.world(B[k]), self.H @ D[k]
            go = spline([b, b + d * .06, (b + rim) / 2 - pl.U * .085 + pl.Z * .05, rim + nn * .035 + v * .022 - pl.U * .01, rim + v * .010, *hook(rim, v, .078)])
            typing[k] = typing[k] * (1 - self.push) + go * self.push
            k = 6                                                    # a right one round the side edge, below the picture
            rim = pl.HINGE + pl.U * .318 + v * .175
            b, d = self.world(B[k]), self.H @ D[k]
            cl = smooth(45, 100, pl.lid_angle(t))                    # when the lid comes down this arm goes round it outside, not between lid and keys
            go = spline([b, b + d * .06, pl.shell(.200 + .080 * cl, .300 + .100 * cl, .050 + .010 * cl), pl.shell(.312 + .050 * cl, .185 + .070 * cl, .045 + .015 * cl), rim + nn * .030 * (1 - .7 * cl) + pl.U * (.012 + .006 * cl), rim + pl.U * .013 - nn * .004 + v * .02, *(q + v * w for q, w in zip(hook(rim - pl.U * .001, pl.U, .072), (.040, .075)))])
            typing[k] = typing[k] * (1 - self.push) + go * self.push
        self.typing = typing

    def lines(self):
        B, D, N, L, R = self.A
        t, typing = self.t, self.typing
        B0, N = hang(B, self.droop), turn(N, self.droop)
        self.CC, self.OO = [], []
        fan = []
        # the stretch: they open like a hand. Both upper arms rise and roll their tips back, the three of each side stay close together
        s = np.linspace(0, 1, NS)
        self.LAG = np.stack([gate((t - FROM[k] - LATE * s) / TAKES[k]) for k in range(8)])
        for k in range(8):
            sg = 1 if k < 4 else -1
            p = k % 4
            lag = self.LAG[k]
            if lag[0] <= 0:
                fan.append(typing[k]); continue
            a0, a1 = PAIR[p][0], [15, 62, 92, 121][p] + [0, 5, -3, 4, 6, -4, 2, -5][k]
            az = np.radians(a0 + (a1 - a0) * ss(0, .55, s))
            out = np.degrees(math.atan(SLOPE))
            open_ = [64, 41, 37, 33][p] + [4, 3, -4, 2, -6, 1, 3, -3][k]
            roll = [185, 95, 70, 105][p] * [1, 1.1, .8, 1, .82, .50, 1.3, 1.1][k]
            c_ = soft(FOLD[k], FOLD[k] + 1.45, self.on)
            open_, roll = open_ * (1 - .62 * c_), roll * (1 - .62 * c_)      # folded again, but not shut
            q = np.random.default_rng(40 + k).uniform(-1, 1, 8)        # no arm bends like its neighbour
            bend = (12 + 4 * q[0]) * np.sin(s * (6.2 + 1.6 * q[1]) + 3 * q[2] - 2.6 * t) * ss(.06, .45, s) + (9 + 3 * q[3]) * np.sin(s * (13 + 3 * q[4]) + 3 * q[5] - 3.8 * t) * ss(.30, .75, s)
            th = np.radians(out + (open_ - out) * ss(.04, .50, s) + roll * ss([.50, .52, .64, .60][p], 1.04, s)**1.35 + bend)
            side = (.16 + .08 * q[6]) * np.sin(s * (5.0 + 1.4 * q[7]) + k * 2.1 - 1.3 * t) * ss(.12, .6, s) + .13 * np.sin(s * 12.5 + 3 * q[2]) * ss(.35, .8, s) + [0, 0, 0, 0, 0, 1.7, 0, 0][k] * ss(.58, 1.03, s)**1.4      # the large one beside the eye rolls up in the plane of the picture
            rad = np.stack([0 * s, sg * np.sin(az), np.cos(az)], 1)
            tan = np.stack([0 * s, np.cos(az), -sg * np.sin(az)], 1)
            sd = np.arctan(side)
            step = np.full(NS, L[k] * (1.14 + .07 * q[1]) * [1, 1, 1, 1, 1, 1, .89, 1][k] / (NS - 1))            # a stretched arm gets longer and thinner
            c1 = None
            if lag[-1] < 1:                                          # on the way: the arm turns from how it lay to how it will stand, every piece of it by its own angle
                th1, sd1, st1 = th, sd, step
                th0, sd0, h0 = as_it_lay(k, rad, tan)
                a, b, m = (1 - lag)**2, lag * lag, 2 * lag * (1 - lag)          # over a bud: on the way they reach forwards, nearly straight and close together
                th = a * th0 + b * th + m * np.radians(BUD[0] + BUD[1] * s**1.5); sd = a * sd0 + b * sd; step = a * h0 + b * step + m * L[k] * BUD[2] / (NS - 1)
                d = np.cos(sd1)[:, None] * (np.cos(th1)[:, None] * np.array([1.0, 0, 0]) + np.sin(th1)[:, None] * rad) + np.sin(sd1)[:, None] * tan
                ds = d * st1[:, None]
                c1 = self.local(typing[k]) * (1 - lag[:, None]) + (B0[k:k+1] + np.vstack([[0, 0, 0], np.cumsum((ds[1:] + ds[:-1]) / 2, 0)])) * lag[:, None]
            d = np.cos(sd)[:, None] * (np.cos(th)[:, None] * np.array([1.0, 0, 0]) + np.sin(th)[:, None] * rad) + np.sin(sd)[:, None] * tan
            ds = d * step[:, None]
            c = B0[k:k+1] + np.vstack([[0, 0, 0], np.cumsum((ds[1:] + ds[:-1]) / 2, 0)])
            if c1 is not None:
                c = c * (1 - SHORT) + c1 * SHORT
            c = self.world(c)
            if k == PATS and self.pat > 0:                            # this one reaches down and pats the shut shell, three times
                tap = max(0, math.sin(2 * np.pi * (t - 19.98) / .72))**2 * (19.98 < t < 21.42)
                x, m = .02 + .05 * soft(20.4, 21.2, t), .235
                b, d1 = self.world(B0[k]), self.H @ D[k]
                top = .072 + .095 * tap
                go = spline([b, b + d1 * .07, (b + pl.shell(x, m, top)) / 2 + pl.U * .10 + pl.Z * .07, pl.shell(x + .10, m + .05, top + .060), pl.shell(x + .03, m, top + .012), pl.shell(x - .07, m - .035, top + .004), pl.shell(x - .12, m - .055, top + .022)])
                c = c * (1 - self.pat) + go * self.pat
            fan.append(c)
        if self.raw:                                                  # one sample of the track, see settle()
            self.world_lines = self.relax(np.array(fan), L, R)
            return
        from reef import fast
        X, phi = settle(t, self.stay)
        self.world_lines = X
        self.CC = self.local(X)
        T, o = fast.carry(self.CC, N)
        self.OO = o * np.cos(phi)[..., None] + np.cross(T, o) * np.sin(phi)[..., None]

    def turns(self, X):
        """by how much every place of an arm would have to turn round its own line until its suckers look down, and until they look at the camera [8, NS], one smooth angle
        along each arm; and how much of each it does. On the keys and the desk they look down, in the stretch some of the pale side is seen from the film's camera"""
        from common import film
        from reef import fast
        C = self.local(X)
        T, o = fast.carry(C, turn(self.A[2], self.droop))
        side = np.cross(T, o)
        k = np.exp(-(np.arange(-24, 25) / 9.0)**2 / 2); k /= k.sum()

        def angle(g):
            z = np.einsum("aij,aij->ai", g, o) + 1j * np.einsum("aij,aij->ai", g, side)
            z = np.array([np.convolve(np.pad(q, 24, mode="edge"), k, mode="valid") for q in z])
            return np.unwrap(np.angle(z), axis=1)

        # down, and where a piece hangs straight down: back towards the mouth, as if it had been bent down from lying
        see = self.local(film.cam("reef", self.t)[0]) - C
        s = np.linspace(0, 1, NS)
        w = ss(.10, .42, s) * (1 - self.LAG) * (1 - self.push * np.isin(np.arange(8), (1, 6)))[:, None]
        return angle(np.broadcast_to(self.H.T @ (.45 * pl.NH - pl.Z), C.shape)), angle(see / np.linalg.norm(see, axis=2, keepdims=True)), w, self.LAG * ss(.12, .70, s) * np.array([.50, .50, .50, .50, .42, .56, .60, .52])[:, None]

    def relax(self, X, L, R, m=60, rounds=46):
        """arms push each other away and rest on the keys, the desk and the screen"""
        from reef import fast
        i = np.linspace(0, NS - 1, m).round().astype(int)
        Y = X[:, i].copy()
        s = np.linspace(0, 1, m)
        r = R[:, None] * taper(s)[None]
        free1 = ss(.10, .28, s)
        free = free1[None, :, None]
        Hz = height()
        shut = float(ss(17.05, 17.24, self.t))                         # 0: the open shell with its keys, 1: the back of the lid
        for it in range(rounds):
            fast.shove(Y, r, .98, free1)
            q = pl.to_shell(Y)
            inside = (np.abs(q[..., 0]) < .30) & (q[..., 1] > .0) & (q[..., 1] < .44)
            flat = pl.DESK - pl.HINGE[2]
            g = 0
            if shut > 0:                                              # shut: they lie on the back of the lid
                e = np.clip(1 - (q[..., 0] / .322)**2 - ((q[..., 1] - .212) / .236)**2, 0, 1)
                g = np.where(e > 0, .012 + .058 * e**.55, flat) * shut
            if shut < 1:
                g = g + np.where(inside, Hz(q[..., 0], q[..., 1]), flat) * (1 - shut)
            zmin = g + r * .52
            Y[..., 2] += np.maximum(zmin - q[..., 2], 0) * free[..., 0]
            if self.t < 17:
                dist = (Y - pl.C) @ pl.Nn
                Y += (np.maximum(r + .012 - dist, 0) * free[..., 0] * (np.abs((Y - pl.C) @ pl.V) < .15))[..., None] * pl.Nn * (1 - smooth(16.33, 16.55, self.t))
            Z = Y.copy()
            Z[:, 1:-1] = (Y[:, :-2] + 2 * Y[:, 1:-1] + Y[:, 2:]) / 4
            Y = Y + (Z - Y) * .35 * free
        # no arm bends tighter than its own thickness allows: too tight places are smoothed over a long piece, the roots keep place and direction
        keep = 1 - self.LAG[:, i]
        if keep.max() > 0:
            fast.loosen(Y, r, ss(.015, .10, s), keep, TIGHT, 260)
        return np.stack([even(np.stack([np.interp(np.linspace(0, m - 1, NS), np.arange(m), Y[k, :, c]) for c in range(3)], 1), NS) for k in range(8)])

    def frames(self):
        """middle lines, their directions and sucker sides in the head frame, and the bend of the crown as a table: what fast.head needs"""
        T = np.gradient(self.CC, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True)
        g = np.linspace(BEND[0], BEND[1], 161)
        q = hang(np.stack([g, 0 * g, 0 * g + BEND[2]], 1), self.droop)
        k = np.clip((g - BEND[0]) / (BEND[1] - BEND[0]), 0, 1)
        return self.CC, T, self.OO, self.LAG, np.radians(self.droop) * k * k * (3 - 2 * k), q[:, 0], q[:, 2]

    # ---------------------------------------------------------------- mantle
    def spine(self):
        n = 200
        x = np.linspace(0, ML, n)
        st, w = self.stretch, 2 * np.pi * self.t
        neck = -(self.pitch - 1 - (-6) * st) * ss(0, .22, x)          # comes back to nearly level behind the neck
        pit = np.radians(neck + (-5 + 13 * st) * ss(.15, 1.1, x) + 1.2 * np.sin(w * .5 - x * 3))
        yaw = np.radians((9 - 16 * st) * ss(.1, 1.1, x) + 1.5 * np.sin(w * .4 - x * 3))
        # d points to the tail
        d = np.stack([-np.cos(pit) * np.cos(yaw), -np.cos(pit) * np.sin(yaw), np.sin(pit)], 1)
        dx = x[1]
        P = np.array([-.088, 0, -.004]) + np.vstack([[0, 0, 0], np.cumsum((d[1:] + d[:-1]) / 2 * dx, 0)])
        Zx = np.stack([np.sin(pit) * np.cos(yaw), np.sin(pit) * np.sin(yaw), np.cos(pit)], 1)
        self.sp = (x, P, d, Zx)

    def breath(self):
        """how wide the mantle is: calm breathing, a deep breath before the stretch and out again through the funnel"""
        return .012 * math.sin(2 * np.pi * .55 * self.t) + .030 * bump(16.95, 17.75, self.t) - .018 * bump(17.55, 18.45, self.t) + .012 * math.sin(2 * np.pi * .55 * self.t) * soft(18.8, 19.8, self.on)

    def mantle(self, V, aux, pap, raise_=1.0):
        from reef import fast
        out = np.empty((len(V), 3), np.float32)
        x, P, d, Zx = self.sp
        fast.mantle(V, aux, pap, raise_, self.t, self.stretch, self.breath(), 2 * np.pi * self.wave(), x, P, d, Zx, ML, self.H, self.h, out)
        return out

    def wave(self):
        """turns of the fin wave that have run through until now"""
        return 1.15 * self.t

    def head(self, V, W, pap, raise_=1.0):
        from reef import fast
        B, D, N, L, R = self.A
        C, T, O, lag, tb, tX, tZ = self.frames()
        out = np.empty((len(V), 3), np.float32)
        fast.head(V, W, pap, raise_, 1.3 * self.stretch, RING[0], B, D, N, L, R, C, T, C, O, lag, *BEND, tb, tX, tZ, self.H, self.h, out)      # the skin of the arms gets rough in the stretch
        return out

    def suckers(self, V, aux):
        from reef import fast
        B, D, N, L, R = self.A
        C, T, O, lag = self.frames()[:4]
        out = np.empty((len(V), 3), np.float32)
        fast.arm_points(aux[:, 0].round().astype(np.int32), V, L, R, C, T, O, lag, self.H, self.h, out)
        return out


SPAN = (15.3, 22.3)                                # the film's part of this place: here the arms come from one track, worked out once
_track, _loose = {}, {}
_track_stay = {}


def _sample(j, stay=False):
    if (j, stay) not in _loose:
        while len(_loose) > 80:
            _loose.pop(next(iter(_loose)))
        _loose[j, stay] = Pose(j / 60, raw=True, stay=stay).world_lines
    return _loose[j, stay]


def track(stay=False):
    """arms at every sixtieth of a second: the middle lines [n, 8, NS, 3] and the turn of the sucker side as cosine and sine [n, 8, NS, 2]. Kept in cache/reef, with a mark of the scripts it was made with.
    stay: for the one in the distance that stays stretched, until 19.3"""
    kept, span = (_track_stay, (SPAN[0], 19.3)) if stay else (_track, SPAN)
    if kept:
        return kept
    import hashlib
    import inspect
    import os
    from common import film
    from reef import anatomy, bl, fast
    h = hashlib.sha1()
    for m in (anatomy, pl, fast):
        h.update(open(m.__file__, "rb").read())
    for q in (Pose.__init__, Pose.lie, Pose.lines, Pose.turns, Pose.relax, track, as_it_lay, smooth, soft, glide, gate, bump, spline, even):
        h.update(inspect.getsource(q).encode())
    h.update(repr((FROM, TAKES, LATE, SHORT, BUD, BACK, DROOP, REACH, TIGHT, span, stay, film.LAPTOP["reef"]["C"], [film.cam("reef", x)[0].tolist() for x in (16, 17, 18, 19, 20, 21.5)], FOLD, LOOK, PATS)).encode())
    p = f"{bl.CACHE}/track_{h.hexdigest()[:12]}.npz"
    n0, n1 = round(span[0] * 60) - 2, round(span[1] * 60) + 2
    if os.path.exists(p):
        d = np.load(p)
        X, F = d["X"], d["F"]
    else:
        P = [Pose(j / 60, raw=True, stay=stay) for j in range(n0, n1 + 1)]
        X = np.array([q.world_lines for q in P])
        S = X.copy(); S[1:-1] = (X[:-2] + 4 * X[1:-1] + X[2:]) / 6
        D, E, wd, we = [np.array(q) for q in zip(*[q.turns(x) for q, x in zip(P, S)])]
        # the angles go on smoothly in time from the moment the arms let go; before, they look down, and a whole turn more or less does not show
        for j in range(round(17.12 * 60) - n0, len(D)):
            D[j] += 2 * np.pi * np.round((D[j-1] - D[j]) / (2 * np.pi))
        for j in range(round(18.70 * 60) - n0, round(17.12 * 60) - n0, -1):
            E[j-1] += 2 * np.pi * np.round((E[j] - E[j-1]) / (2 * np.pi))
        for j in range(round(18.70 * 60) - n0 + 1, 0 if stay else len(E)):
            E[j] += 2 * np.pi * np.round((E[j-1] - E[j]) / (2 * np.pi))
        F = wd * D + we * E
        k = np.exp(-(np.arange(-15, 16) / 5.0)**2 / 2); k /= k.sum()
        F = np.stack([[np.convolve(np.pad(q, 15, mode="edge"), k, mode="valid") for q in f] for f in F])
        F = np.exp(1j * F)                                            # from here on as directions
        k = np.exp(-(np.arange(-6, 7) / 2.2)**2 / 2); k /= k.sum()
        F = np.apply_along_axis(lambda q: np.convolve(np.pad(q, 6, mode="edge"), k, mode="valid"), 0, F)
        F = np.stack([F.real, F.imag], -1)
        X, F = X.astype(np.float32), F.astype(np.float32)
        tmp = f"{p}.{os.getpid()}.npz"
        np.savez(tmp, X=X, F=F)
        os.replace(tmp, p)
    kept.update(X=X, F=F, n0=n0, n1=n1)
    return kept


def settle(t, stay=False):
    """arms at second t: samples at full sixtieths of a second (there they push each other and rest on things, which can jump a little), laid through
    a cubic B-spline. Smooth in place, speed and force, and it depends on t alone"""
    n = int(math.floor(t * 60 + 1e-9)); u = max(t * 60 - n, 0)
    w = [(1 - u)**3 / 6, (3 * u**3 - 6 * u * u + 4) / 6, (-3 * u**3 + 3 * u * u + 3 * u + 1) / 6, u**3 / 6]
    if SPAN[0] <= t <= (19.3 if stay else SPAN[1]):
        d = track(stay)
        i = n - 1 - d["n0"]
        X, F = (np.tensordot(w, d[k][i:i+4].astype(float), 1) for k in ("X", "F"))
        return X, np.arctan2(F[..., 1], F[..., 0])
    X = sum(q * _sample(n - 1 + j, stay) for j, q in enumerate(w) if q > 1e-9)
    P = Pose(t, raw=True, stay=stay)
    D, E, wd, we = P.turns(X)
    return X, wd * D + we * E


_lay = {}


def as_it_lay(k, rad, tan):
    """the angles of every piece of arm k in the head frame at the second its stretch begins: outwards, sideways, and its step"""
    if k not in _lay:
        P = Pose(FROM[k], lying=True)
        e = np.gradient(P.local(P.typing[k]), axis=0); h = np.linalg.norm(e, axis=1); e /= h[:, None]
        z = e[:, 0] + 1j * np.einsum("ij,ij->i", e, rad)
        _lay[k] = np.unwrap(np.angle(z)), np.arcsin(np.clip(np.einsum("ij,ij->i", e, tan), -1, 1)), h
    return _lay[k]


_H = None


def height():
    global _H
    if _H is None:
        z = data("shell_height")["z"]
        def f(x, m):                                                   # the lower valve is turned: its own x runs to the left
            i = np.clip((-x + .33) / .005, 0, z.shape[0] - 1.001); j = np.clip((m + .01) / .005, 0, z.shape[1] - 1.001)
            a, b = i.astype(int), j.astype(int); u, v = i - a, j - b
            return z[a, b]*(1-u)*(1-v) + z[a+1, b]*u*(1-v) + z[a, b+1]*(1-u)*v + z[a+1, b+1]*u*v
        _H = f
    return _H


def stride(F, shape, k):
    """thins a grid mesh for quick pictures"""
    nu, nv = shape
    i, j = np.arange(0, nu, k), np.arange(0, nv, k)
    if i[-1] != nu - 1:
        i = np.r_[i, nu - 1]
    idx = (i[:, None] * nv + j[None]).ravel()
    a, b = len(i), len(j)
    I, K = np.meshgrid(np.arange(a - 1), np.arange(b), indexing="ij")
    f = np.stack([I * b + K, (I + 1) * b + K, (I + 1) * b + (K + 1) % b, I * b + (K + 1) % b], -1).reshape(-1, 4)
    return idx, f


_poses = {}


def pose(t):
    """the pose at second t. The last few are kept: skin, suckers and eyes ask for the same one"""
    t = round(float(t), 6)
    if t not in _poses:
        while len(_poses) > 5:
            _poses.pop(next(iter(_poses)))
        _poses[t] = Pose(t)
    return _poses[t]


def alive(name, V, F, attrs, points, colours, mat, coll=None, uv=None):
    """a skin that is moved: points(t) -> places, colours(t, X) -> {attribute: values}, both for every picture"""
    from common import move
    from reef.bl import mesh
    last = {}

    def where(t):
        X = points(t)
        while len(last) > 3:
            last.pop(next(iter(last)))
        last[t] = X
        return X

    X = where(move.NOW[0])
    ob = mesh(name, X, F, mat, {**attrs, **colours(move.NOW[0], X)}, coll=coll, uv=uv)
    move.pts(ob, where)

    def paint(t):
        if t == paint.t:
            return
        for k, a in colours(t, last[t] if t in last else points(t)).items():
            ob.data.attributes[k].data.foreach_set("vector" if a.shape[1] == 3 else "color", np.ascontiguousarray(a, np.float32).ravel())
        paint.t = t

    paint.t = move.NOW[0]
    move.call(paint)
    return ob


def put(sc, t, q="draft", coll=None):
    from common import move
    from reef import fast, skin
    from reef.bl import mesh
    m = skin.material("SKIN")
    # head and arms
    d = data("far_head" if q == "move" else "head")
    V, W, aux, pap, nz, F = [d[k] for k in ("V", "W", "aux", "pap", "nz", "F")]
    Mh = fast.Measure(V, F)

    def head_colours(t, X):
        c, mi = skin.pattern_head(V, aux, nz, pose(t))
        m0, m1 = Mh(X)
        return {"chro": c, "misc": mi, "m0": m0, "m1": m1}

    alive("CUTTLE_HEAD", V, F, {"rest": V}, lambda t: pose(t).head(V, W, pap, .9), head_colours, m, coll)
    # mantle
    d = data("far_mantle" if q == "move" else "mantle")
    V2, aux2, pap2, F2, nz2 = d["V"], d["aux"], d["pap"], d["F"], d["nz"]
    if q == "draft":
        i, G = stride(F2, d["shape"], 2)
        flip = F2[0][1] - F2[0][0] == 1 or F2[0][3] - F2[0][0] != 1
        F2 = G[:, ::-1] if flip else G
        V2, aux2, pap2, nz2 = V2[i], aux2[i], pap2[i], nz2[i]
    F2 = F2[:, ::-1]                                                  # the frame of the mantle (tail, left, up) is left handed
    Mm = fast.Measure(V2, F2)

    def mantle_colours(t, X):
        c, mi = skin.pattern_mantle(V2, aux2, nz2, pose(t))
        m0, m1 = Mm(X)
        return {"chro": c, "misc": mi, "m0": m0, "m1": m1}

    alive("CUTTLE_MANTLE", V2, F2, {"rest": V2 + [-3, 0, 0]}, lambda t: pose(t).mantle(V2, aux2, pap2, .9), mantle_colours, m, coll)
    # suckers
    d = data("suckers")
    V3, aux3 = d["V"], d["aux"]
    ob = mesh("CUTTLE_SUCKERS", V3, d["F"], skin.sucker_material(), {"rest": V3, "up": aux3[:, 1]}, coll=coll)
    move.pts(ob, lambda t: pose(t).suckers(V3, aux3))
    for sg in (1, -1):
        eye(sg, coll)
    tentacle(coll)
    return {"pose": pose(t)}


def eye(sg, coll=None):
    """ball with a painted front: uv = angles from the axis of the eye"""
    from common import move
    from reef import skin
    from reef.bl import mesh
    o = OUT * [1, sg, 1]
    f = np.array([1.0, 0, 0]); f -= o * (f @ o); f /= np.linalg.norm(f)
    u = np.cross(f, o) if np.cross(f, o)[2] > 0 else np.cross(o, f)
    n, m = 90, 160
    a = np.linspace(0, np.pi * .62, n)
    b = np.linspace(0, 2 * np.pi, m, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    dirs = np.cos(A)[..., None] * o + np.sin(A)[..., None] * (np.cos(B)[..., None] * f + np.sin(B)[..., None] * u)
    w = np.minimum(A * BULGE, np.pi * .75)
    bulge = np.cos(w)[..., None] * o + np.sin(w)[..., None] * (np.cos(B)[..., None] * f + np.sin(B)[..., None] * u)
    c = EYE * [1, sg, 1]
    uv = np.stack([.5 + A * np.cos(B) / 2.2, .5 + A * np.sin(B) / 2.2], -1).reshape(-1, 2)
    I, K = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij")
    F = np.stack([I * m + K, (I + 1) * m + K, (I + 1) * m + (K + 1) % m, I * m + (K + 1) % m], -1).reshape(-1, 4)
    out = []
    for name, r, mat in (("BALL", EYE_R - .0022, skin.eye_material()), ("CORNEA", EYE_R, skin.cornea_material())):
        V = (c + dirs * r).reshape(-1, 3)
        G = F
        nn = np.cross(V[F[2000, 1]] - V[F[2000, 0]], V[F[2000, 2]] - V[F[2000, 0]])
        if nn @ (V[F[2000, 0]] - c) < 0:
            G = F[:, ::-1]
        ob = mesh(f"CUTTLE_EYE_{name}_{'L' if sg > 0 else 'R'}", V, G, mat, {"bulge": bulge.reshape(-1, 3)}, uv=uv, coll=coll)      # rigid: it lives in the frame of the head
        move.obj(ob, lambda t: pose(t).matrix())
        out.append(ob)
    return out


def tentacle(coll=None):
    """one of the two long arms shoots out at the click and smacks the button. Before and after it lies in its pocket (100 m down)"""
    from common import move, post
    from reef import skin
    from reef.bl import mesh, tube
    u, v = np.array(post.PATHS["reef"][-1][1:3]) * post.scale("reef")
    hit = pl.screen(u, v, .008)
    s = np.linspace(0, 1, NS)
    r = .0062 - .001 * s + .0095 * np.exp(-((s - .93) / .055)**2)
    r[-6:] *= np.linspace(1, .35, 6)

    def where(t):
        P = pose(t)
        k = max(smooth(15.60, 15.74, t) * (1 - smooth(15.86, 16.25, t)), .012)
        b = P.world(hang(np.array([[.215, -.035, -.035]]), P.droop))[0]
        tip = b + (hit - b) * k
        mid = (b + tip) / 2 + pl.U * .05 * (1 - k * .5) + pl.Z * .02
        L = spline([b, b + (P.H @ np.array([1, -.1, 0])) * .03 * min(k * 6, 1), mid, tip - (hit - mid) / np.linalg.norm(hit - mid) * .05 * min(k * 4, 1), tip])
        V, F = tube(L, r, 28)
        return V - [0, 0, 0 if 15.6083 < t < 16.2417 else 100], F      # these seconds lie between two pictures, so nothing smears

    V, F = where(move.NOW[0])
    rest = np.concatenate([np.stack([np.repeat(s * .4, 28), np.tile(np.cos(np.arange(28) / 28 * 6.283), NS) * .01, np.tile(np.sin(np.arange(28) / 28 * 6.283), NS) * .01], 1), np.zeros((2, 3))])
    n = len(V)
    ob = mesh("CUTTLE_TENTACLE", V, F, skin.material("SKIN"), {"rest": rest, "chro": np.tile([.10, .12, .25, .25], (n, 1)), "misc": np.tile([0, .1, .0, 1], (n, 1))}, coll=coll)
    move.pts(ob, lambda t: where(t)[0])
