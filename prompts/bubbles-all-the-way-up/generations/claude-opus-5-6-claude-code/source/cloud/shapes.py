"""Where everything in the cloud is. Unit: a tenth of the view at 41.2 s. x = right and z = up in the picture at 41.2 s, y = into the picture; the origin is the star we back away from, the camera leaves along -y."""
import numpy as np
OPT = dict(S1Y=9.5, S1L=480., S1R=1., S1G=.91, S1B=.78, S0L=26., WARM=80., NEW=1., BODY=1.15, EX=0., S2L=7., S3L=6., NP=1., SKY=.018, S6L=60000., S6E=.33, S7L=110.)                                       # to try things from the command line
#         place                 own small bubble  light (r g b)            soft   point
STARS = [((0, 0, 0),              .10, (1.00, .84, .60), 12.,  1.6, 1.0),          # 0 the sun of this film
         ((1.55, 2.6, 1.15),      .30, (.84, .91, 1.0), 170.,  2.2, 3.0),          # 1 the hottest: lights most of it
         ((-1.9, 3.4, -.45),      .22, (1.0, .92, .80), 26.,   1.8, 1.8),
         ((.55, 5.6, -1.35),      .22, (.80, .89, 1.0), 22.,   1.8, 1.6),
         ((-4.9, 8.6, 2.5),       .30, (1.0, .76, .50), 48.,   2.2, 1.5),          # 4, 5 deep in the gas, warm: lamps in fog
         ((6.4, 7.2, -1.7),       .30, (1.0, .80, .56), 48.,   2.2, 1.5),
         ((-190., -150., 130.),    1., (.90, .90, 1.0), 20000., 1.0, 0.),          # 6 not a star: the faint light of the galaxy's arm, from outside
         ((-21., -26., 9.5),      .60, (1.0, .88, .73), 90.,   5.0, 2.2)]          # 7 in a second hole, seen from outside
def stars():
    s = [list(q) for q in STARS]; s[0][3] = OPT['S0L']; s[1][3] = OPT['S1L']; s[1][0] = (1.55, OPT['S1Y'], 1.15); s[1][2] = (OPT['S1R'], OPT['S1G'], OPT['S1B']); s[4][3] = s[5][3] = OPT['WARM']; s[2][3] = OPT['S2L']; s[3][3] = OPT['S3L']; s[6][3] = OPT['S6L']; s[7][3] = OPT['S7L']; return s
def lights(): return np.array([[*p, b, *(np.array(c) * l), s, k, 0, 0, 0] for p, b, c, l, s, k in stars()], np.float32)
def tower(a, ra, b, rb, blend=1.): return [0, blend, *a, ra, *b, rb, 1, 0]
def finger(a, ra, b, rb, blend=1.): return [0, blend, *a, ra, *b, rb, 1, 1]                      # may reach into the way of the lens
def pillar(Y, deg, tip, root, rt, rr, far=1.55, fray=.9):
    """a dark column that reaches in from outside. Y: how far in front of the middle its tip stands; deg: where in the picture (0 right, 90 up); tip, root: how far beside the way of the lens, and rt, rr: how thick, all as parts of Y; far: the root stands far * Y in front; fray: how much it comes apart at the root"""
    c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg)); at = lambda y, r: (r * Y * c - .114 * y, -y, r * Y * s_ - .163 * y); return [0, 1., *at(far * Y, root), rr * Y, *at(Y, tip), rt * Y, fray, 2]
def pillars():
    """the first dark shapes, close to the star we leave; each turned by the golden angle, so that no two stand in line"""
    near = [pillar(.24, 214, .60, 1.5, .10, .42), pillar(.38, -14, .64, 1.6, .09, .44), pillar(.60, 118, .62, 1.6, .10, .46)] if OPT['NP'] else []
    return near + [pillar(.9, -70, .66, 1.5, .13, .6), pillar(1.4, 60, .60, 1.7, .13, .5), pillar(2.1, 197, .55, 1.7, .15, .62)]
FINGERS = [finger((7., -5.8, -6.), 2., (1.85, -3.7, -.95), .2), finger((-7.5, -6.8, .6), 2.1, (-2.2, -4.9, .62), .2), finger((-3.4, -8.4, -7.), 2.1, (-1.15, -6.3, -1.75), .2), finger((3.9, -10.4, 7.4), 2.2, (1.75, -8.1, 2.35), .24),
           finger((15., -13.5, -9.5), 3.8, (4.9, -11.2, -2.7), .5), finger((-16., -15.5, -6.5), 3.8, (-5., -13.2, -1.2), .5), finger((-10.5, -17.5, 12.5), 3.6, (-3.7, -15.7, 4.6), .42)]
def hole(c, r, squash=(1, 1, 1), blend=1.): return [1, blend, *c, r, *squash, 0, 1, 0]
def body(c, half, full=0.): r = min(half); return [2, full, *c, r, *half, 0, 1, 0]                 # full: 0 = many gaps, 1 = few
def shell(c, r, thick, much): return [3, 1, *c, r, 1, 1, 1, thick, much, 0]
EXIT, EXIT_R = (1.2, -19.5, .8), 15.6
def shapes():
    s = [hole((.4, 1.6, .2), 7.6, (1.15, 1., .92), 1.6), hole(EXIT, EXIT_R, (1, 1, 1), 1.2), hole((-3.5, 13.5, 4.), 5.6), hole((8.5, 13., 1.5), 4.6), hole((1., 22., 1.), 8.5, (1.2, 1, .9)),                      # rooms
         hole((-21., -27., 10.), 8.6), hole((20., -28., -13.), 6.6), hole((-10., -33., -17.), 4.8), hole((25., -19., 15.), 5.2), body((0, -1.5, 0), (45. * OPT['BODY'], 37. * OPT['BODY'], 34. * OPT['BODY'])),
         # towers behind the stars: lit from the front
         tower((-10., 10.5, -9.5), 2.9, (-3.5, 7.3, .7), .95), tower((-6.6, 9.4, -7.), 1.8, (-4.9, 6.6, -1.6), .7), tower((10.5, 12.5, -8.5), 2.6, (4.7, 8.8, -.7), .9), tower((2., 17., -11.), 3.2, (.2, 12.6, -2.4), 1.15), tower((-6.5, 14., 10.5), 2.2, (-2.2, 10.2, 4.1), .7), tower((12.5, 7., 5.5), 1.9, (5.6, 4.4, 2.75), .55),
         *pillars(), *FINGERS,                                                          # in front of the light: dark, with bright edges
         shell(EXIT, EXIT_R * 1.03, 1.1, 3.0), shell((-21., -27., 10.), 8.8, .8, 2.4), shell((20., -28., -13.), 6.8, .7, 2.4), shell((-10., -33., -17.), 4.9, .6, 2.2), shell((25., -19., 15.), 5.4, .6, 2.0)]
    return np.array(s, np.float32)

def small(n=150):
    """faint stars: most of them near the bright ones, some all through the cloud. place, colour, brightness"""
    r = np.random.default_rng(11); m = n * 3 // 5; p = np.r_[r.standard_normal((m, 3)) * [2.6, 2.6, 1.9] + [.6, 3.2, .3], r.standard_normal((n - m, 3)) * [17, 15, 13]]; T = r.random(n)[:, None]; c = np.where(T < .3, [1., .72, .46], np.where(T < .7, [1., .93, .82], [.76, .86, 1.])); b = .05 * r.pareto(1.5, n) + .02
    k = np.hypot(p[:, 0], p[:, 2]) > .07 * np.abs(p[:, 1]) + .12; return [(tuple(p[i]), tuple(c[i]), float(min(b[i], .8))) for i in range(n) if k[i]]
SMALL = small()
