"""The stone giant, its desk and its hall. ./W -p -m 4 -t 6 src/wallb/build_giant.py [body] [hall] [h=.006]"""
import sys
import time
from rocks import *

arg = sys.argv[1:]
rng = np.random.default_rng(5)
opt = dict(a.split("=") for a in arg if "=" in a)
hb, hh = float(opt.get("h", .010)), float(opt.get("hh", .016))
FLOOR = -1.12


def skeleton():
    B = Body()
    y = 1.75
    # seat and lap
    B.ball((-.98, y, -.86), (.46, .46, .34), .05, 1)
    B.cone((-.80, y - .26, -.72), (.02, y - .30, -.60), .235, .185, .03, 1)      # near thigh
    B.cone((-.80, y + .26, -.72), (.05, y + .28, -.60), .235, .185, .03, 1)
    B.cone((.05, y - .30, -.62), (-.02, y - .32, -1.12), .165, .190, .02, 1)     # near shin
    B.cone((.08, y + .28, -.62), (.02, y + .28, -1.12), .165, .190, .02, 1)
    B.ball((.10, y - .33, -1.10), (.24, .17, .10), .02, 1)
    # the back: slabs that lean over each other like a cliff that has begun to slide
    B.cone((-1.08, y, -.62), (-1.20, y, -.20), .42, .45, .03, 2)
    B.cone((-1.20, y, -.22), (-1.05, y, .22), .45, .47, .03, 2)
    B.cone((-1.02, y, .18), (-.66, y, .46), .47, .42, .03, 2)
    B.ball((-.74, y, .16), (.36, .44, .42), .05, 2)                               # chest
    B.ball((-.70, y - .40, .40), (.27, .24, .25), .03, 3)                         # shoulders, pulled up beside the neck
    B.ball((-.70, y + .40, .42), (.27, .24, .25), .03, 3)
    B.ball((-1.10, y - .15, .46), (.25, .28, .16), .03, 2)
    # neck, pushed forward to the screen; the head is made of its own blocks in head()
    B.cone((-.60, y - .02, .36), (-.22, y - .05, .34), .225, .165, .03, 4)
    # arms on the desk
    B.cone((-.66, y - .52, .32), (-.42, y - .66, -.18), .180, .155, .02, 5)
    B.cone((-.42, y - .66, -.20), (.16, y - .52, -.33), .150, .115, .02, 5)
    B.cone((-.66, y + .52, .32), (-.38, y + .60, -.18), .180, .155, .02, 5)
    B.cone((-.38, y + .60, -.20), (.20, y + .34, -.33), .150, .115, .02, 5)
    return B, y


def fingers(y):
    B = Body()
    for s, bx, by in ((-1, .22, y - .50), (1, .26, y + .30)):
        for k in range(3):
            oy = (k - 1) * .082
            a = np.array([bx, by + oy, -.325])
            m = a + (.105, -.02 * s * (k - 1) + .03 * -s, .015)
            e = m + (.075, .012 * -s, -.050)
            B.cone(a, m, .048, .043, 0, 6)
            B.cone(m, e, .042, .034, 0, 6)
        B.cone((bx - .02, by - .10 * s * -1, -.335), (bx + .10, by + .135 * s, -.360), .046, .034, 0, 6)
    return B


HP = 17.                                                                 # the head looks down to the screen
HM = rot((0, 0, 1), -10) @ rot((0, 1, 0), HP)                            # forward, left, up
HC, HS = np.array([-.03, 1.67, .37]), 1.12


def head():
    """hewn blocks: forward x, left y, up z in the frame of the head. Profile: brow, deep eye, nose, lips, chin; an ear of rock"""
    F = Body()
    h = lambda *q: HC + HM @ np.array(q, float) * HS

    def block(c, r, tilt=0., turn=0., roll=0.):
        F.ball(h(*c), np.array(r) * HS, .0, 4, HM @ rot((0, 0, 1), turn) @ rot((0, 1, 0), tilt) @ rot((1, 0, 0), roll))
    block((-.070, 0, .070), (.225, .190, .190))                            # skull
    block((.070, 0, .150), (.128, .150, .085), 22)                        # forehead leans back
    block((.045, 0, -.060), (.138, .125, .165))                           # what lies behind the face
    block((.055, 0, -.200), (.105, .100, .090))
    for s in (-1, 1):
        block((.142, s * .074, .092), (.088, .086, .036), 8, s * -10, s * 12)  # brow: a roof over the eye
        block((.098, s * .088, -.056), (.080, .052, .062), 0, s * 12, s * -14) # cheek bone
        block((-.075, s * .190, .010), (.062, .032, .105), -16, s * 10)   # ear
        block((.005, s * .100, -.172), (.135, .052, .076), 18)            # jaw
    F.cone(h(.145, 0, .080), h(.246, 0, -.046), .036 * HS, .054 * HS, .0, 4)  # nose
    block((.205, 0, -.062), (.060, .062, .031), -6)                        # its wings
    block((.134, 0, -.119), (.086, .092, .037), 6)                         # upper lip
    block((.126, 0, -.183), (.084, .086, .038), -6)                        # lower lip
    block((.104, 0, -.252), (.092, .080, .066), -12)                       # chin
    return F


@nb.njit(parallel=True, **J)
def field(P, out, A, H, Q, H2, Q2, C):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        d = pile1(x, y, z, A, H, Q, .022)
        d2 = pile1(x, y, z, A, H2, Q2, .014)
        soft = 1.0 if d < d2 else .42
        d = min(d, d2)
        for j in range(len(C)):                                                    # eye hollows and mouth
            q = np.sqrt(((x-C[j, 0])/C[j, 3])**2 + ((y-C[j, 1])/C[j, 4])**2 + ((z-C[j, 2])/C[j, 5])**2)
            d = smax(d, (1 - q)*C[j, 5], .012)
        if d > .12 or d < -.14:
            out[i] = d
            continue
        out[i] = d + weather1(x, y, z, 3, .016, .22, 11.0)*soft


@nb.njit(parallel=True, **J)
def deskf(P, out, A, H, Q):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        d = pile1(x, y, z, A, H, Q, .012)
        top = max(z + .420, -.055 - (z + .420) - .035*noise1(x*3, y*3, 1.0, 4) - .02*noise1(x*9, y*9, 1.0, 5))
        ex = abs(x - .98) - .86 + .06*noise1(y*4, z*2, .5, 6) + .025*noise1(y*15, z*9, .5, 7)
        ey = abs(y - 1.62) - .56 + .05*noise1(x*4, z*2, .5, 8) + .022*noise1(x*15, z*9, .5, 9)
        t = smax(top, smax(ex, ey, .03), .018)
        w = weather1(x, y, z, 8, .007, .06, 34.0)
        d = min(d + w*1.6, t + w*sst(.0, -.02, z + .420) + .0012*noise1(x*30, y*30, z*30, 2))
        out[i] = d


@nb.njit(parallel=True, **J)
def hall(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        n = noise1(x*.9, y*.9, z*.9, 21)*.22 + noise1(x*2.1, y*2.1, z*2.1, 22)*.10
        side = 2.02 - abs(x) + n*.5*sst(.0, 1.2, y) + .10*sst(.6, -1.1, z)*(-1)
        back = 4.75 - y + n*1.5 - .35*sst(.3, 1.6, abs(x - .2))
        flo = z + 1.12 - .05*n - .10*sst(3.2, 4.8, y) - .12*sst(1.3, 2.1, abs(x))*sst(.0, 1.0, y)
        cei = .97 - z + n*.55*sst(.0, .8, y)
        side, back, flo, cei = min(side, 2.10 - abs(x)), min(back, 5.45 - y), min(flo, z + 1.175), min(cei, 1.165 - z)
        a = np.arctan2(y - 1.62, x + .22)
        r = np.sqrt((x + .22)**2*.60 + (y - 1.62)**2) - .98 - .16*noise1(np.cos(a)*1.7, np.sin(a)*1.7, z*1.4, 23) - .05*noise1(np.cos(a)*6, np.sin(a)*6, z*4, 24)
        r2 = np.sqrt(((x - 1.25)/1.3)**2 + ((y - 4.0)/.52)**2) - 1 - .25*noise1(x*3, y*3, z*2, 26)
        cei = max(cei, max(-r, -r2*.5))                                                       # the hole to the sky
        d = smin(smin(side, back, .5), smin(flo, cei, .35), .3)
        wx, wy, wz = x + .10*noise1(x*1.6, y*1.6, z*1.6, 41), y + .10*noise1(x*1.6, y*1.6, z*1.6, 42), z + .20*x + .06*y        # blocks between tilted layers
        c1, c2, rr = cell1(wx*1.9, wy*1.9, wz*2.9, 43)
        k1, k2, r3 = cell1(wx*5.2, wy*5.2, wz*8.0, 44)
        w = .15*(rr - .5) + .055*sst(.07, .0, c2 - c1) + .040*(r3 - .5) + .012*sst(.09, .0, k2 - k1)
        w += weather1(x*.42, y*.42, z*.42, 31, .026, .16, 6.5) + weather1(x*1.3, y*1.3, z*1.3, 35, .009, .16, 9.0) + .010*fbm1(x*13, y*13, z*13, 45, 4, .55)
        d = d + w*(1 - .75*sst(.10, .0, flo))
        zc = 1.186 - abs(z)
        if z > 0:
            zc = max(zc, max(-r, -r2*.5))
        d = min(d, min(2.112 - abs(x), zc))
        out[i] = d if y > .055 else max(d, .055 - y)


def snowed(V, F, s, thick):
    """snow with a thickness: lifts what lies under the open sky, thinner towards its edges"""
    n = fbm(V, 7, 60, 4, .6)
    k = ss(.42, .75, s + .55 * n)
    k = smoother(V, F) @ (smoother(V, F) @ k)
    V = V.copy()
    V[:, 2] += thick * k * (1 + .5 * fbm(V, 3, 61, 2))
    return V


def finish(name, V, F, smooth_n=0, thick=0., **k):
    V, F = parts(V, F, .0008)
    M = smoother(V, F)
    if smooth_n:
        V = smooth(V, F, smooth_n, .5, M)
    N = normals(V, F)
    if thick:
        V = snowed(V, F, k["snow"](V, N), thick)
        V[:, 2] = np.clip(V[:, 2], -1.192, 1.191)
        N = normals(V, F)
    save(name, V=V, F=F, N=N, cav=.6 * cavity(V, F, 5, M, N) + .4 * cavity(V, F, 24, M, N), **{a: f(V, N) for a, f in k.items()})
    return V, F, N


if __name__ == "__main__":
    t0 = time.time()
    B, y = skeleton()
    A = B.table()
    small = []
    # broken pieces in the joints and on the slopes
    if not arg or "body" in arg:
        V, F = mesh_sdf(body, (-2.1, .8, -1.2), (.6, 2.7, 1.1), .05, args=(A,))
        N = normals(V, F)
        pick = rng.choice(len(V), 150, replace=False)
        E = Body()
        for i in pick:
            if V[i, 0] > -.12 and V[i, 2] > .05:
                continue
            r = rng.uniform(.05, .13)
            E.ball(V[i] - N[i] * r * .45, r * rng.uniform(.7, 1.3, 3), .0, 7, rot(rng.normal(0, 1, 3), rng.uniform(0, 360)))
        A1 = np.vstack([A, E.table()])
        H, Q = boulders(A1, rng, 16, .88)
        H2, Q2 = boulders(fingers(y).table(), rng, 16, .92)
        r2 = np.random.default_rng(int(opt.get("face", 3)))
        H3, Q3 = boulders(head().table(), r2, 20, .92, hewn=True)
        H3[:, 4] += len(Q2)
        H2, Q2 = np.vstack([H2, H3]), np.vstack([Q2, Q3])
        e = [np.r_[HC + HM @ np.array([.175, s * .088, .024]) * HS, .070, .058, .040] for s in (-1, 1)]
        C = np.array(e + [np.r_[HC + HM @ np.array([.215, 0, -.157]) * HS, .11, .14, .012]])
        ar = (A1, H, Q, H2, Q2, C)
        if "peek" in arg:
            from peek import peek
            peek(field, ar, "peek_giant", -.75, .55, -.30, .85, .7, 2.6)
            sys.exit()
        V, F = mesh_sdf(field, (-2.06, .7, -1.2), (.75, 2.9, 1.15), hb, args=ar)
        print("body", len(V), round(time.time() - t0), flush=True)
        finish("giant_body", V, F, 0, .016, snow=lambda V, N: sky(V, N, A, far=.8) * ss(.35, .75, N[:, 2]))
    if not arg or "desk" in arg:
        D = Body()
        D.ball((.55, 1.5, -.82), (.27, .30, .40), .02)
        D.ball((1.45, 1.75, -.80), (.33, .34, .40), .02)
        D.ball((1.10, 1.95, -.98), (.40, .3, .22), .02)
        H, Q = boulders(D.table(), rng, 18, .9)
        V, F = mesh_sdf(deskf, (.0, .9, -1.2), (2.0, 2.4, -.35), hb * .8, args=(D.table(), H, Q))
        print("desk", len(V), round(time.time() - t0), flush=True)
        finish("giant_desk", V, F, 0)
    if not arg or "hall" in arg:
        V, F = mesh_sdf(hall, (-2.119, .04, -1.191), (2.119, 5.6, 1.191), hh)
        print("hall", len(V), round(time.time() - t0), flush=True)
        up = np.array([-.22, 1.62])
        finish("giant_hall", V, F, 0, .03, snow=lambda V, N: ss(1.25, .55, np.hypot(V[:, 0] - up[0], (V[:, 1] - up[1]))) * ss(.3, .8, N[:, 2]))
    print("all", round(time.time() - t0), "s", flush=True)
