"""The listener's body with its arms, in its resting (bind) pose. Centimetres from the ground: x right, y ahead, z up, eyes at (0, 0, 280).
    python alien/body.py [out.jpg] [cell]      quick look with the head on"""
from kit import *
from arm import Arm, FORE
import hashlib
EYES = A(0, 0, 280.0)
SHOULDER = A(20.0, -17.5, 212.0); UPPER = 58.0
D1 = unit(A(.64, .03, -.77)); ELBOW = SHOULDER + UPPER * D1; Z_H = unit(A(.60, .26, -.755)); Y_H = unit(A(.78, 0, .62) - np.dot(A(.78, 0, .62), Z_H) * Z_H); X_H = np.cross(Y_H, Z_H); WRIST = ELBOW + FORE * Z_H; R_H = np.stack([X_H, Y_H, Z_H])
HIP, KNEE, HOCK, TOE = A(9.5, -18.0, 141), A(12.3, -3.5, 86), A(12.6, -26.5, 36.5), A(13.4, -12.5, 6.0)
NECK = np.array([(0, -9.2, 275), (0, -10.6, 264), (0, -13.4, 249), (0, -16.3, 234), (0, -17.8, 221)], float)
def to_hand(P): return (P - WRIST) @ R_H.T
def from_hand(Q): return Q @ R_H + WRIST
FR = unit(np.cross(Y_H, D1))                                                    # the front of the upper arm, where the elbow bends to; Y_H is its outer side
def far(R, lo, hi): q = np.maximum(np.maximum(lo - R, R - hi), 0); return np.sqrt((q * q).sum(1))
def put(d, R, t, k):
    """Join a piece to d, worked out only where it can matter: its box is never farther away than the piece itself."""
    m = far(R, t.lo, t.hi) < np.clip(d, 0, 7) + k + .1
    if m.any(): d[m] = smin(d[m], t(R[m]), k)
def egg(d, R, c, r, k, X=None):
    c, r = np.asarray(c, float), np.asarray(r, float); m = far(R, c - r.max(), c + r.max()) < np.clip(d, 0, 7) + k + .1
    if m.any(): d[m] = smin(d[m], ellip(R[m], c, r, X), k)
class Body:
    """Bones first, then each muscle as a piece of its own from where it starts to where it ends, then skin."""
    def __init__(s):
        import numba; n = numba.get_num_threads(); numba.set_num_threads(1); s.arm = Arm(); F = (0, 1, 0)          # thousands of tiny calls: one thread is far quicker on a busy machine
        s.neck = Tube(np.r_[[(0, -8.6, 281)], NECK, [(0, -17.6, 207), (0, -17.2, 192)]], F, [8.4, 7.4, 6.2, 5.7, 6.0, 7.2, 6.6, 4.0], [5.4, 6.2, 5.9, 5.4, 5.4, 5.6, 5, 4], b0=[6.4, 6.6, 6.3, 6.4, 7.6, 9.0, 7.4, 4], e=2.1, m=64, caps=(1, 4))     # runs on down inside the chest
        z = [239, 228, 219, 210, 200, 188, 176, 165, 155, 146, 138, 129]; s.torso = Tube([(0, y, k) for y, k in zip([-16.4, -17.5, -18.0, -17.8, -17.2, -16.8, -17.0, -17.6, -18.0, -18.2, -18.2, -18.2], z)], F, [2.6, 5.0, 8.6, 13.4, 16.4, 17.4, 16.4, 13.2, 11.0, 11.4, 11.2, 8.0], [2.8, 4.8, 7.4, 11.4, 14.9, 16.7, 15.9, 12.6, 10.2, 10.0, 9.0, 6.4], b0=[3.0, 6.0, 9.2, 12.4, 14.0, 13.6, 11.8, 10.0, 8.8, 9.4, 10.4, 7.8], e=[2.0, 2.0, 2.05, 2.1, 2.15, 2.15, 2.1, 2.05, 2.05, 2.1, 2.1, 2.0], m=70, caps=(9, 7))
        core = lambda P: smin(s.torso(P), s.neck(P), 5.0)
        def lay(pts, r, k, sink=None, m=30, e=2.0):
            """A muscle or bone along pts. sink: how deep its middle lies under the surface of the trunk, None = where it was put."""
            q = np.array(pts, float)
            if sink is not None:
                for i, h in enumerate(sink):
                    if h is not None: q[i] = snap(core, q[i][None], sink=h)[0]
            c = curve(q, m)[1].mean(0); return Tube(q, (0, 1, 0) if abs(unit(c)[1]) < .8 else (0, 0, 1), r, r, m=m, e=e, caps=(max(r[0] * .8, .3), max(r[-1] * .8, .3))), k
        S = lambda t, f, o: SHOULDER + D1 * t + FR * f + Y_H * o; s.S = S
        s.trunk = [
            lay([(5.5, -29, 163), (12.5, -27, 176), (18.0, -23.4, 190), (22.4, -20.8, 199), (25.4, -19.2, 203.6)], [.9, 2.2, 2.7, 2.2, 1.2], 3.0, (.4, 1.0, .6, None, None)),                                   # the broad muscle of the back: rear wall of the armpit
            lay([(10.5, -31, 190), (16.5, -27.5, 196.5), (23.0, -21.8, 203.0)], [1.2, 2.0, 1.2], 2.0, (.5, .6, None)), lay([(8.5, -31, 196), (12.5, -29.5, 204), (18.5, -23.0, 210.5)], [2.0, 2.6, 1.6], 2.4, (1.2, 1.3, None)),     # on the shoulder blade
            lay([(3.2, -10.8, 284), (3.0, -14.6, 273), (2.6, -17.0, 262), (3.6, -21.6, 248), (6.6, -24.2, 231), (11.8, -23.0, 221.5), (17.6, -20.4, 217.6)], [1.6, 2.0, 2.3, 2.6, 3.0, 2.5, 1.5], 5.0),                                                          # from the skull to the shoulder
            lay([(2.5, -31, 207), (2.7, -31, 190), (2.9, -29, 170), (3.1, -28, 154), (3.4, -29, 143)], [1.3, 1.7, 1.9, 2.1, 1.4], 2.2, (.75, 1.0, 1.1, 1.2, .9)),                                                # both sides of the spine
            lay([(3.2, -5.0, 170), (3.3, -8.6, 158), (3.1, -8.4, 146), (2.2, -9, 140)], [1.2, 1.8, 1.9, 1.2], 4.0, (1.0, 1.4, 1.7, 1.2)), lay([(13.6, -15, 168), (11.6, -14.5, 158), (11.0, -12.6, 150)], [1.2, 1.9, 1.2], 3.0, (.7, .9, .5)),       # belly, flank
            lay([(5.8, -30.6, 212.5), (11.5, -29.8, 214.6), (16.4, -25.0, 216.2), (19.0, -20.6, 216.4)], [1.1, 1.5, 1.7, 1.9], 3.0, (.35, .35, None, None)), lay([(5.6, -31, 211.5), (6.8, -31.5, 201), (9.8, -31, 188.5)], [1.0, 1.2, 1.7], 2.4, (.25, .25, .3)),       # ridge and inner edge of the shoulder blade
            lay([(2.6, -2.6, 173.0), (6.0, -4.8, 169.2), (10.5, -8.6, 165.0), (13.8, -14.5, 161.5), (13.0, -21.5, 160)], [1.0, 1.5, 1.6, 1.5, 1.2], 2.8, (.5, .6, .6, .7, .8)),                                 # lower edge of the rib cage
            lay([(0, -9.6, 214), (0, -6.6, 207.5), (0, -3.2, 199), (0, -1.2, 189), (0, -1.2, 180), (0, -2.4, 173.5)], [1.9, 2.3, 2.3, 2.2, 2.0, 1.4], 3.2, (1.0, 1.5, 1.6, 1.55, 1.4, 1.0)),                             # breast bone
            lay([(5.5, -8.8, 213.5), (12, -8.6, 210), (19.5, -11.0, 206.5), (29.0, -14.6, 200.8)], [1.1, 2.1, 2.2, 1.0], 1.8, (.6, 1.0, None, None)), lay([(2.4, -3.6, 203), (9.5, -5.0, 202), (18.0, -9.8, 202.0), (27.8, -14.2, 199.6)], [1.0, 2.2, 2.3, 1.0], 1.7, (.6, 1.1, None, None)), lay([(2.6, -1.6, 193), (9.5, -3.6, 192.5), (17.3, -9.6, 196.5), (26.4, -14.6, 198.4)], [.8, 1.9, 2.0, .9], 1.7, (.5, 1.0, None, None)),       # breast muscle in three strands, front wall of the armpit
            lay([(5.6, -8.6, 283), (5.8, -12.4, 271), (5.6, -14.6, 264), (5.4, -17.0, 254), (6.4, -20.0, 240), (9.0, -21.6, 226)], [1.6, 1.9, 2.0, 2.0, 2.0, 1.6], 4.0), lay([(0, -10.5, 284), (0, -14.6, 272), (0, -19.4, 251), (0, -24.4, 235), (0, -28.8, 219.5)], [1.6, 1.8, 2.0, 2.2, 2.2], 4.0),                       # side and back of the neck
            lay([(0, -5.2, 270), (0, -7.2, 257), (0, -10.4, 242), (0, -12.6, 229), (0, -12.0, 217)], [1.5, 2.0, 1.6, 1.5, 1.2], 1.5),                                                                              # windpipe
            lay([(6.6, -8.6, 279), (6.1, -10.2, 270), (5.5, -9.9, 259), (4.5, -10.2, 243), (3.0, -11.0, 228), (1.7, -10.2, 216.2)], [1.0, 1.5, 1.8, 1.85, 1.55, 1.0], 1.9), lay([(4.7, -10.6, 246), (5.9, -11.4, 232), (7.6, -11.0, 218.0)], [1.0, 1.3, 1.0], 2.2),       # from behind the ear to breast bone and collar bone
            lay([(1.6, -9.6, 213.6), (5.6, -9.4, 215.5), (10.4, -12.0, 217.4), (14.6, -15.8, 217.2), (18.2, -18.2, 215.4)], [1.7, 1.65, 1.6, 1.8, 2.2], 3.0),                                                       # collar bone
            lay([(9.0, -10.6, 146.0), (11.0, -13.4, 150.4), (11.5, -19.0, 152.2), (8.4, -25.6, 150.6), (3.8, -28.6, 146.6)], [1.9, 1.9, 1.8, 1.7, 1.4], 3.2)]                                                         # hip bone
        s.upper = Tube([S(-1, 0, 0), S(13, 0, 0), S(28, .2, 0), S(41, .1, 0), S(51, 0, 0), S(UPPER + .5, 0, 0)], Y_H, [5.3, 4.5, 4.8, 4.1, 3.2, 3.0], [5.0, 4.1, 4.7, 4.0, 3.15, 3.5], b0=[5.0, 4.15, 4.95, 4.2, 3.15, 3.3], e=2.1, m=34, caps=(4, 3)); W = lambda t, f, o: ELBOW + Z_H * t + FR * f + Y_H * o
        s.armpit = [lay(p, r, k) for p, r, k in (
            ([(15.0, -14.6, 218.0), S(8, 3.4, 3.0), S(17, 2.4, 3.2), S(26, .8, 2.8)], [1.1, 2.4, 2.1, .8], 1.3), ([(19.2, -18.6, 218.2), S(8, 0, 4.3), S(17, .1, 3.8), S(27, .3, 2.8)], [1.2, 2.6, 2.3, .8], 1.3), ([(14.6, -24.2, 216.4), S(7, -3.8, 2.6), S(16, -2.4, 3.0), S(26, -.4, 2.7)], [1.0, 2.3, 2.0, .8], 1.3),       # shoulder cap in three parts
            ([S(7, 3.0, .2), S(19, 3.2, .9), S(31, 3.4, .8), S(43, 2.5, .2), S(50, 2.1, 0), S(57, 2.0, -.2)], [.9, 2.0, 2.5, 1.4, .8, .7], 1.1), ([S(6, 2.6, -2.0), S(19, 2.4, -2.2), S(30, 2.3, -2.3), S(42, 1.9, -1.2), S(49, 1.8, -.5)], [.9, 1.8, 2.3, 1.2, .8], 1.1), ([S(28, 1.0, 2.2), S(42, 1.4, 1.9), S(55, 1.2, 1.0)], [.9, 1.5, .9], 1.4),       # benders of the elbow
            ([S(3, -3.4, -2.6), S(18, -3.2, -1.6), S(31, -3.0, -1.0), S(45, -2.5, -.4), S(56, -2.8, 0)], [1.3, 2.1, 2.1, 1.15, .8], 1.2), ([S(12, -2.0, 2.4), S(23, -2.6, 2.6), S(35, -2.5, 2.0), S(46, -2.4, .6)], [.9, 2.2, 1.9, .8], 1.2),       # stretchers of the elbow
            ([S(46, .8, 2.3), W(1.5, .9, 2.7), W(6.5, .5, 2.2)], [.9, 1.5, .7], 1.8))]
        s.thigh = Tube([HIP + A(-1.5, .5, 3), lerp(HIP, KNEE, .3) + A(1.0, -1.2, 0), lerp(HIP, KNEE, .7) + A(.8, 0, 0), KNEE], F, [6.8, 7.6, 6.0, 4.5], [8.2, 9.0, 6.8, 5.0], b0=[9.6, 9.8, 6.8, 4.6], e=2.1, m=30, caps=(6, 4))
        s.shank = Tube([KNEE, lerp(KNEE, HOCK, .28) + A(.4, 1.0, 0), lerp(KNEE, HOCK, .68) + A(0, .6, 0), HOCK], F, [4.4, 4.1, 2.9, 2.7], [4.6, 3.8, 2.9, 3.0], b0=[4.6, 5.6, 4.0, 3.7], e=2.15, m=30, caps=(4, 3))
        s.legs = [lay(p, r, k) for p, r, k in (
            ([(5.0, -28.0, 147), (10.6, -26.2, 138), (14.4, -20.0, 126)], [2.4, 4.8, 2.4], 2.6), ([(8.8, -10.2, 144), (10.8, -7.4, 126), (11.5, -3.0, 105), (12.2, -1.0, 92)], [1.2, 2.9, 2.6, 1.1], 1.5), ([(13.6, -17.5, 137), (16.4, -12.4, 120), (15.4, -7.2, 102), (14.0, -3.4, 91)], [1.2, 3.0, 2.6, 1.1], 1.5), ([(8.6, -8.4, 113), (9.0, -4.6, 97), (10.4, -2.6, 90)], [1.2, 2.2, 1.3], 1.4),       # seat, front of the thigh in three
            ([(3.6, -16, 131), (6.0, -14.4, 113), (9.0, -9.4, 95)], [2.4, 2.9, 1.3], 2.4), ([(7.6, -26.5, 131), (11.2, -24.4, 114), (13.8, -17.4, 97), (14.5, -11.2, 83)], [1.9, 3.0, 2.2, .9], 1.6), ([(5.8, -25.6, 130), (7.6, -22.2, 112), (9.4, -15.2, 95), (10.0, -10.6, 82)], [1.9, 2.7, 1.9, .9], 1.6),       # inside and back of the thigh
            ([(14.0, -10.0, 83), (15.0, -14.6, 72), (14.1, -20.2, 58), (12.9, -26.0, 44)], [1.1, 2.6, 1.7, .8], 1.4), ([(10.6, -10.0, 83), (10.3, -14.8, 71), (11.2, -20.4, 56), (12.4, -26.2, 44)], [1.1, 2.8, 1.6, .8], 1.4), ([(12.7, -17.6, 70), (12.7, -21.8, 60), (12.6, -27.2, 47), (12.6, -29.8, 38)], [.5, .9, .75, .9], 2.2))]       # calf and its tendon to the heel
        s.meta = Tube([HOCK, lerp(HOCK, TOE, .5) + A(0, .5, .5), TOE + A(0, .5, 0)], F, [2.7, 2.4, 3.6], [2.7, 2.4, 2.6], b0=[3.2, 2.5, 2.8], e=2.2, m=24, caps=(3, 2))
        s.toes = []                                                                  # broad soft feet: two long toes ahead, one to each side
        for tip, w, mid in ((A(17.0, 11.5, 1.6), 2.8, 3.4), (A(9.6, 10.0, 1.6), 2.7, 3.3), (A(25.0, -2.5, 1.5), 2.5, 2.9), (A(2.6, -4.5, 1.5), 2.35, 2.8)): a = TOE + A(0, 1.0, -1.0) + (tip - TOE) * A(.22, .1, 0); s.toes.append(Tube([a, lerp(a, tip, .45) + A(0, 0, mid * .55), lerp(a, tip, .8) + A(0, 0, .5), tip], (0, 0, 1), [w * .95, w * .82, w * 1.0, w * 1.12], [2.6, 2.0, 1.45, 1.05], b0=[2.4, 2.0, 1.6, 1.4], e=2.3, m=20, caps=(2, 2.1)))
        s.ribs = []; g = np.radians([24, 52, 82, 108, 130, 150]); hx = lambda k: np.interp(k, z[::-1], [7.4, 10.4, 10.2, 9.4, 12.2, 16.0, 17.2, 16.0, 12.8, 8.0, 4.7, 2.6])
        for i in range(9):                                                           # nine ribs: down from the spine round the side, then up again to the breast bone
            z0 = 214 - 5.5 * i + .5 * math.sin(i * 2.4); zz = z0 + np.array([0, -2.2, -5.4, -8.6, -9.6, -8.0]) * (1 + .03 * i); q = np.stack([hx(zz) * np.sin(g), -17.2 - 14 * np.cos(g), zz], 1); s.ribs.append((snap(core, q), .46 * (1, .75, 1.05, .9, 1.15, .95, 1.2, 1.0, .8)[i]))
        s.knuckles = snap(core, np.stack([np.zeros(16), np.full(16, -30.), np.linspace(214, 146, 16)], 1)); s.ax = [WRIST - A(20, 20, 60), WRIST + A(40, 30, 40)]; numba.set_num_threads(n)
    def raw(s, R, both=True):
        """Bones and muscles. R: x is the distance from the middle; with both=False a negative x sees the trunk only."""
        X = R if both else R * A(1, 1, 1); X = np.concatenate([np.abs(X[:, :1]), X[:, 1:]], 1); d = far(X, np.array([0, -36, 122.]), np.array([20, 4, 285.])) + 3.; up = X[:, 2] > 104
        if up.any():
            Y = X[up]; t = smin(s.torso(Y), s.neck(Y), 5.0); t = smin(t, cone(Y, (2.5, -19.6, 238), (17.2, -18.6, 212.5), 2.0, 3.8), 8.0); egg(t, Y, (17.8, -17.8, 209.5), (4.4, 5.6, 7.0), 5.0, axes(z=(-.55, 0, 1), y=(0, 1, 0)))
            egg(t, Y, (0, -12.4, 147.5), (11.2, 9.6, 17), 8.0); egg(t, Y, (0, -16.0, 131), (10.4, 10.2, 12), 8.0); egg(t, Y, (12.0, -25.4, 202), (6.6, 4.4, 10), 5.0, axes(z=(-.10, .08, 1), y=(.45, -1, 0))); egg(t, Y, (0, -24.4, 147), (8.6, 6.0, 12), 6.0); egg(t, Y, (8.0, -24.2, 136.5), (6.8, 7.4, 10), 6.0); egg(t, Y, (8.4, -15.4, 217.6), (8.4, 5.4, 5.2), 5.0); egg(t, Y, (3.4, -25.2, 222.5), (4.8, 4.4, 10), 4.0); egg(t, Y, (0, -27.6, 212.5), (6.0, 3.4, 8), 3.0); egg(t, Y, (12.0, -8.9, 200), (9.5, 4.4, 9.5), 4.5, axes(z=(0, .12, 1), y=(.42, 1, 0))); egg(t, Y, (9.0, -17.8, 146), (4.6, 8.2, 8.4), 5.0)                                                   # soft belly, muscle on the hip
            for q, k in s.trunk: put(t, Y, q, k)
            egg(t, Y, (0, -5.9, 257.5), (1.7, 1.6, 2.3), 1.6); egg(t, Y, (0, -30.4, 218.6), (1.3, 1.4, 1.5), 1.8); egg(t, Y, (9.2, -9.4, 146.4), (1.6, 1.5, 2.0), 1.8); d[up] = t         # voice box, last knob of the neck, front point of the hip
        X = R if not both else X; m = far(X, np.array([12, -30, 158.]), np.array([66, 2, 226.])) < 13
        if m.any():
            Y = X[m]; u = s.upper(Y)
            for q, k in s.armpit: put(u, Y, q, k)
            egg(u, Y, ELBOW - FR * 3.0 - D1 * .6, (1.3, 1.35, 2.4), 1.2, axes(z=D1, y=FR)); egg(u, Y, ELBOW - Y_H * 2.75 - D1 * 1.2, (1.4, 1.6, 2.4), 2.4, axes(z=D1, y=FR)); egg(u, Y, ELBOW + Y_H * 2.8 - D1 * 1.0, (1.3, 1.5, 2.3), 2.4, axes(z=D1, y=FR)); d[m] = smin(d[m], u, 2.6)          # point of the elbow, a knob on each side
        m = (X[:, 2] < 156) & (X[:, 0] > -2)
        if m.any():
            Y = X[m]; l = smin(s.thigh(Y), s.shank(Y), 2.4)
            for q, k in s.legs: put(l, Y, q, k)
            egg(l, Y, (10.8, -14.4, 113), (5.6, 6.8, 26), 4.0, axes(z=(-.05, -.27, 1), y=(0, 1, 0))); egg(l, Y, KNEE + A(0, 3.5, 1.2), (2.2, 1.5, 2.8), 1.2); egg(l, Y, KNEE + A(0, 2.6, -6.0), (1.1, 1.1, 2.0), 1.3); egg(l, Y, KNEE + A(3.2, -.6, -2.0), (1.2, 1.7, 1.9), 1.5); egg(l, Y, KNEE + A(-3.2, -.6, -2.2), (1.2, 1.8, 2.0), 1.5)          # knee cap, tendon, knobs
            l = smin(l, s.meta(Y), 1.8); egg(l, Y, HOCK + A(0, -3.6, 1.0), (1.6, 1.9, 2.6), 1.3); egg(l, Y, HOCK + A(2.5, .2, .4), (.9, 1.3, 1.4), 1.2); egg(l, Y, HOCK + A(-2.5, .2, .8), (.9, 1.3, 1.4), 1.2); d[m] = smin(d[m], l, 9.0)          # heel, ankles; belly and thighs run into each other
        return d
    def skin(s, h=.6, r=5.0, run=None):
        """How skin lies over the muscles: everything a ball of radius r cannot roll into is filled. A grid of distances, kept for the next run."""
        from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
        lo, hi = A(-9, -42, 22), A(69, 10, 282); n = np.ceil((hi - lo) / h).astype(int); key = hashlib.md5((HERE / "body.py").read_bytes() + (HERE / "kit.py").read_bytes() + (HERE / "bones.json").read_bytes()).hexdigest()[:10]; f = CACHE / f"skin_{key}.npz"
        if f.exists():
            try: s.C = np.load(f)["C"]; s.C_lo, s.C_h = lo, h; return
            except Exception: pass
        x, y, z = (lo[i] + h * np.arange(n[i]) for i in range(3)); d = np.empty(n, "f4")
        I = list(range(0, n[0], 4)); L = [np.stack(np.meshgrid(x[i:i + 4], y, z, indexing="ij"), -1).reshape(-1, 3) for i in I]; D = run(L) if run else [s.raw(G, both=False) for G in L]
        for i, q in zip(I, D): d[i:i + 4] = q.reshape(-1, n[1], n[2])
        D1_ = edt(d > 0) * h; fat = D1_ <= r; C = np.where(fat, r - edt(fat) * h, D1_); C = gf(C.astype("f4"), 1.3); s.C, s.C_lo, s.C_h = C, lo, h
        for old in CACHE.glob("skin_*.npz"):                                                             # never the half-written file of a second run
            if ".tmp" not in old.name and old != f: old.unlink(missing_ok=True)
        import os; g = f.with_name(f"{f.stem}.{os.getpid()}.tmp.npz"); np.savez(g, C=C); os.replace(g, f)
    def field(s, P):
        if not hasattr(s, "C"): s.skin()
        R = P.copy(); R[:, 0] = np.abs(R[:, 0]); d = s.raw(R); from scipy.ndimage import map_coordinates                                                              # both sides share one half; unevenness is added at the end
        m = (np.abs(d) < 9) & (R[:, 2] > 25)                                                             # below the shins the raw foot is enough, and the grid ends there
        if m.any(): d[m] = smin(d[m], map_coordinates(s.C, ((R[m] - s.C_lo) / s.C_h).T, order=1, mode="nearest").astype(float) + .30 + 7 * smooth(33, 25, R[m, 2]), 1.1)
        up = R[:, 2] > 118
        if up.any():
            X = R[up]; t = d[up]; f = np.abs(np.sin(np.pi * (X[:, 0] / 1.25 + .5 + .14 * np.sin(X[:, 2] * .16)))) ** .8; yc = np.interp(X[:, 2], [221, 234, 249, 264, 275], [-17.8, -16.3, -13.4, -10.6, -9.2]); t = t - .13 * (f - .55) * smooth(1.5, 3.5, X[:, 1] - yc) * smooth(226, 238, X[:, 2]) * smooth(276, 268, X[:, 2]) * smooth(4.4, 2.6, X[:, 0]) * (np.abs(t) < 2)          # fine pleats of the throat
            for L, h in s.ribs: stroke(t, X, L, [1.2, 1.5, 1.55, 1.45, 1.3, 1.1], h * np.array([.3, .7, 1.0, .9, .6, .2]))
            stroke(t, X, [(0, -31.4, 212), (0, -30.6, 188), (0, -28, 165), (0, -27.4, 146)], 1.9, [-.3, -.55, -.6, -.2])
            for i, q in enumerate(s.knuckles): stroke(t, X, [q + A(0, 0, 1.0), q, q - A(0, 0, 1.0)], 1.15, [.2, .55 + .12 * math.sin(i * 2.1), .2])          # the spine
            for z, r, h, w_ in ((241.5, 1.2, .12, 5.0), (235.0, 1.5, .18, 6.0), (229.0, 1.7, .22, 7.4)): stroke(t, X, [(-.6, -9.6 + (z - 223) * .02, z - 1.6), (w_ * .45, -10.4, z - 1.0 + .5 * np.sin(z)), (w_ * .8, -12.6, z + 1.4), (w_, -15.8, z + 4.2)], r, [h, h, h * .7, 0], "fold", side=(0, .1, 1))          # loose rings of skin low on the neck
            stroke(t, X, [(9.6, -9.6, 141.5), (6.2, -9.6, 134.5), (3.0, -11.0, 128.0)], [.9, 1.1, .9], [-.02, -.10, -.02], "soft"); d[up] = t                       # groin
        m = far(R, np.array([12, -30, 158.]), np.array([66, 2, 226.])) < 4
        if m.any():
            X = R[m]; u = d[m]
            for k, h in ((-3.4, .16), (-1.8, .28), (-.2, .32), (1.6, .22)): c = ELBOW + D1 * k; stroke(u, X, [c + Y_H * 3.2 + FR * .6, c + Y_H * 1.5 + FR * 3.0 + D1 * .4, c - Y_H * 1.5 + FR * 3.0 + D1 * .3, c - Y_H * 3.2 + FR * .5 - D1 * .3], [.4, .65, .65, .4], [.02, h, h, .02], "fold", side=D1)          # creases in the bend
            for k, h in ((-6.2, .16), (-4.4, .24), (-2.9, .18)): c = ELBOW + D1 * k; stroke(u, X, [c + Y_H * 2.6 - FR * 1.8, c - FR * 3.6 - D1 * .7, c - Y_H * 2.6 - FR * 1.9], [.5, .8, .5], [.02, h, .02], "fold", side=D1)          # loose skin above its point
            for a, b, h in (((16.6, -9.6, 199.5), (23.6, -13.6, 203.6), .30), ((16.4, -11.0, 196.2), (23.0, -14.6, 200.4), .34), ((16.6, -13.0, 192.4), (21.4, -16.4, 197.0), .28)): a, b = A(*a), A(*b); stroke(u, X, [a, (a + b) / 2 + A(.3, .5, -.4), b], [.6, 1.0, .6], [.03, h, .03])          # skin folds in the armpit
            d[m] = u
        m = R[:, 2] < 130
        if m.any():
            X = R[m]; l = d[m]; stroke(l, X, [(12.3, -.2, 77), (12.4, -7.6, 60), (12.6, -20.0, 43)], [.9, .9, .8], [.1, .45, .15])                                # shin
            for x_ in (-1.0, 1.1): stroke(l, X, [HOCK + A(x_ * .6, 2.4, -4), lerp(HOCK, TOE, .55) + A(x_ * 1.2, 2.9, .6), TOE + A(x_ * 2.4, 3.6, 1.6)], [.5, .6, .7], [.05, .30, .1], "cord")
            ft = ellip(X, TOE + A(.1, -.2, -2.2), (6.2, 7.2, 3.9))
            for t in s.toes: ft = smin(ft, t(X), 2.4)
            d[m] = smax(smin(l, ft, 2.4), -X[:, 2], .9)                                             # soles press flat on the ground
        q = to_hand(R); k = (q[:, 2] > -66) & (np.abs(q[:, 0]) < 17) & (np.abs(q[:, 1]) < 14)
        if k.any(): d[k] = smin(d[k], s.arm.field(q[k]), 2.0)
        k = (np.abs(d) < 2) & (q[:, 2] < -54)
        if k.any(): d[k] -= .22 * noise(P[k], .11, 71) + .10 * noise(P[k], .31, 72)                                  # no two sides alike
        return d
    def cell(s, P, h):
        """Fine at the throat, coarser on trunk and arms, coarsest on back and legs. My own hands are only a stand-in for those of hand/."""
        R = P.copy(); R[:, 0] = np.abs(R[:, 0]); z = to_hand(R)[:, 2]; hand = (np.abs(to_hand(R)[:, 0]) < 17) & (np.abs(to_hand(R)[:, 1]) < 14) & (z > -62); c = np.full(len(P), 6 * h); up = (R[:, 2] > 126) & ~hand; c[up] = 4 * h; c[hand] = np.where(z[hand] > -20, 2 * h, 4 * h); nk = (R[:, 2] > 206) & (R[:, 0] < 13) & (R[:, 1] > -16); c[nk] = 2 * h; return c
    def mesh(s, h=.12): from mesher import mesh; return mesh(s.field, A(-118, -45, -2), A(118, 34, 282), h, size=lambda P: s.cell(P, h), lmax=6, say="body")
def _begin():
    global _ME; import numba; numba.set_num_threads(1); _ME = Body()
def _some(P): return Body.field(_ME, P)
def _bones(P): return _ME.raw(P, both=False)
def spread(B, n=16):
    """Works out B.field in n processes of one thread each. Its many small steps gain nothing from threads, and on a busy machine every start of 40 threads waits for the slowest."""
    import multiprocessing as mp, os, numba; numba.set_num_threads(min(4, numba.get_num_threads())); old = os.environ.get("NUMBA_NUM_THREADS"); os.environ["NUMBA_NUM_THREADS"] = "1"; pool = mp.get_context("spawn").Pool(n, _begin); B.skin(run=lambda L: pool.map(_bones, L, chunksize=1)); one = B.field
    if old: os.environ["NUMBA_NUM_THREADS"] = old
    def f(P):
        k = min(4 * n, len(P) // 1500 + 1)
        if k < 3: m = numba.get_num_threads(); numba.set_num_threads(1); d = one(P); numba.set_num_threads(m); return d
        return np.concatenate(pool.map(_some, np.array_split(P, k), chunksize=1))
    B.field = f; return B
if __name__ == "__main__":
    import sys; from head import Head, eyeballs; out = sys.argv[1] if len(sys.argv) > 1 else "look/alien/_body.jpg"; h = float(sys.argv[2]) if len(sys.argv) > 2 else .2
    t = time.time(); V, Q = Body().mesh(h); H = Head(thin=1.0); hv, hq = H.mesh(.5); c = (.36, .33, .30); S = Scene([(V, Q, c), (hv + EYES, hq, c)] + [(v + EYES, f, k) for v, f, k in eyeballs()], ground=0, amb=.8); key = (-.7, .6, .7); pics, lab = [], []
    for n, e, tg, f, sun in (("front", (0, 900, 170), (0, 0, 155), 23, key), ("side", (900, 0, 170), (0, -10, 155), 23, (.6, .6, .7)), ("back three-quarter", (-600, -680, 230), (0, -10, 155), 23, (-.7, -.4, .7))): pics.append(S.view(persp(e, tg, f), 760, 760, sun=sun, bg=(.05, .06, .09))); lab.append(n)
    sheet(out, pics, 3, lab); print(f"{time.time() - t:.0f} s")
