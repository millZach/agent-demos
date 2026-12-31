"""./W -p -m 2 -t 4 src/wallc/hermit_build.py : hermit crab facing -x with an old valve radio on its back -> cache/wallc/hermit.npz"""
import time

import numpy as np

from wallc import sdf
from wallc.prims import Shape, sample, spline, unit
from wallc.sdf import J, cell1, fbm1, nb, smax, smin, sst

T0 = time.time()
rng = np.random.default_rng(21)
DESK, CRATE = -.42, -.62
Y = 1.17
# ---- radio: own coordinates x -.52...52, y (front -.29) , z -.36...36
RAD_AT, TILT = np.array([.93, 1.20, .06]), -9.0
HALF_ = np.array([.52, .29, .36])


def rot_y(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


RR = rot_y(TILT)


@nb.njit(inline="always", **J)
def rb(x, y, z, a, b, c, r):
    qx, qy, qz = abs(x) - a + r, abs(y) - b + r, abs(z) - c + r
    o = np.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2)
    return o + min(max(qx, max(qy, qz)), 0) - r


@nb.njit(parallel=True, **J)
def radio(P, out):
    for i in nb.prange(len(P)):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        # round shoulders on top
        e = np.sqrt(max(abs(x) - .40, 0) ** 2 + max(z - .24, 0) ** 2) - .12
        d = max(rb(x, y, z, .52, .29, .36, .030), e if (abs(x) > .40 and z > .24) else -1.0)
        d = max(d, -rb(x, y - .02, z, .495, .30, .333, .02))                     # hollow, open behind
        # broken hole in the left side for the animal
        n = .035 * fbm1(x * 9, y * 9, z * 9, 3, 3, .6) + .012 * np.sin(z * 90 + 6 * fbm1(x * 5, y * 5, z * 5, 7, 2, .5))
        h = np.sqrt(((x + .55) / .26) ** 2 + ((y + .0) / .235) ** 2 + ((z + .11) / .235) ** 2) - 1
        d = max(d, -(h * .22 + n))
        # openings in the front: cloth on the left, dial on the right
        if y < -.2:
            a = rb(x + .165, 0.0, z - .035, .265, 1.0, .235, .09)
            b = rb(x - .290, 0.0, z - .130, .150, 1.0, .110, .025)
            d = max(d, -a)
            d = max(d, -b)
            bev = min(abs(a), abs(b))
            d += .004 * np.exp(-(bev / .012) ** 2)
        out[i] = d


# ---- animal
def seg(s, p, r, name, k=.012, flat=(1, 1), up=(0, 0, 1)):
    s.line(np.asarray(p, float), np.asarray(r, float), k=k, flat=flat, up=up, name=name)


BIG = dict(palm=np.array([.055, .72, -.285]), tip=np.array([-.285, .745, -.385]))


def crab():
    s = Shape()
    # shield, head, soft body going into the box
    s.ball((.34, Y, -.075), (.215, .155, .125), rot_y(-14), k=.02, name="shield")
    s.ball((.60, Y, -.10), (.24, .15, .14), k=.08, name="soft")
    s.ball((.175, Y, -.055), (.085, .115, .070), rot_y(-10), k=.03, name="shield")
    s.ball((.12, Y, -.035), (.035, .022, .018), k=.02, name="shield")
    for sd in (-1, 1):
        s.line(EYE[sd], [.024, .017, .0165, .020], k=.02, name="stalk", n=14)
        # mouth feet, hanging between the claws
        for q in (0, 1):
            y = Y + sd * (.028 + .034 * q)
            s.line([(.155, y, -.095), (.085 - .02 * q, y + sd * .012, -.165), (.055, y + sd * .004, -.235 + .02 * q), (.075, y - sd * .01, -.275 + .02 * q)], [.022, .018, .013, .007], k=.008, name="mouth")
    # big claw, near the camera, rests on the bench
    s.line([(.33, Y - .11, -.13), (.36, .90, -.13), (.315, .80, -.10)], [.055, .070, .078], k=.015, name="arm")
    s.ball((.255, .755, -.135), (.105, .085, .090), rot_y(-32), k=.012, name="wrist")
    R = np.stack([unit(np.array([-1, .05, -.42])), (0, 1, 0), unit(np.array([-.42, 0, 1]))], 1)
    s.ball(BIG["palm"], (.195, .118, .148), R, k=.012, name="claw")
    s.line([(-.035, .725, -.350), (-.16, .735, -.388), (-.285, .75, -.392)], [.085, .055, .013], k=.05, flat=(1, .82), name="claw")
    s.line([(-.040, .725, -.235), (-.115, .735, -.222), (-.215, .745, -.268), (-.290, .75, -.355)], [.062, .062, .045, .012], k=.010, flat=(.85, 1), name="thumb")
    # small claw types
    s.line([(.33, Y + .11, -.13), (.27, Y + .25, -.10), (.17, Y + .29, -.03)], [.045, .050, .054], k=.012, name="arm")
    s.ball((.105, Y + .275, -.045), (.068, .054, .056), k=.010, name="wrist")
    s.line([(.06, Y + .25, -.085), (-.03, Y + .20, -.165), (-.09, Y + .165, -.225)], [.050, .066, .052], k=.010, name="claw2")
    s.line([(-.09, Y + .165, -.235), (-.15, Y + .13, -.305), (-.190, Y + .105, -.372)], [.036, .024, .0075], k=.022, name="claw2")
    s.line([(-.105, Y + .160, -.205), (-.185, Y + .12, -.235), (-.245, Y + .085, -.315)], [.034, .025, .0075], k=.008, name="thumb2")
    # two pairs of walking legs, knees up
    for sd in (-1, 1):
        for q, (kx, tx) in enumerate(((.42, .285), (.70, .60))):
            hip = np.array([.40 + .12 * q, Y + sd * .12, -.14])
            knee = np.array([kx + .02, Y + sd * (.50 - .03 * q), -.10 + .03 * q])
            w = np.array([kx - .075, Y + sd * (.585 - .02 * q), -.235])
            an = np.array([tx + .02, Y + sd * (.53 - .02 * q), -.47])
            tip = np.array([tx - .06, Y + sd * (.455 - .01 * q), CRATE + .004])
            m = (hip + knee) / 2 + (0, 0, .015)
            seg(s, [hip, m, knee], [.046, .060, .048], "leg", .012, (.75, 1.15))
            seg(s, [knee + (knee - hip) * .02, (knee + w) / 2, w], [.043, .050, .042], "leg", .006, (.8, 1.1))
            seg(s, [w, (w + an) / 2, an], [.040, .041, .029], "leg", .006, (.8, 1.1))
            seg(s, [an, (an + tip) / 2 + (-.012, 0, .01), tip], [.026, .020, .004], "tipleg", .005)
    return s


EYE = {-1: np.array([(.135, Y - .040, -.005), (.085, Y - .058, .075), (.035, Y - .070, .150), (-.005, Y - .076, .200)]),
       1: np.array([(.135, Y + .040, -.005), (.090, Y + .060, .085), (.050, Y + .075, .170), (.015, Y + .082, .228)])}


def main():
    V, F = sdf.mesh_sdf(radio, (-.54, -.31, -.38), (.54, .31, .38), .0062, 32)
    V, F = sdf.parts(V, F, .01)
    s = crab()
    W, G = s.mesh(.0050, smooth=1, small=.001)
    N = sdf.normals(W, G)
    D, names = s.dist(W), np.array(s.names)
    who = names[D.argmin(1)]
    hard = np.isin(who, ("claw", "wrist", "arm", "claw2", "thumb", "thumb2"))
    # warts: large and pale on the claws, small on legs and shield
    c = sdf.cell(W, 46, 3)
    wart = np.clip(1 - c[:, 0] / .42, 0, 1) ** 1.3 * (c[:, 2] > .25)
    c2 = sdf.cell(W, 95, 5)
    small = np.clip(1 - c2[:, 0] / .45, 0, 1) ** 1.3 * (c2[:, 2] > .45)
    bare = np.isin(who, ("stalk", "soft", "tipleg", "mouth"))
    h = wart * .0058 * hard + small * .0026 * ~bare + .0035 * sdf.fbm(W, 9, 4, 3) * ~bare
    W = W + N * h[:, None]
    # colour
    red, orange, cream, dark, blue = map(np.array, ((.30, .050, .022), (.46, .135, .045), (.62, .42, .26), (.075, .022, .018), (.16, .14, .17)))
    f = .5 + .5 * sdf.fbm(W, 5, 8, 4)
    col = red * (1 - f[:, None]) + orange * f[:, None]
    col = col * (1 - .75 * wart[:, None] * hard[:, None]) + cream * (.75 * wart * hard)[:, None]
    tip = np.zeros(len(W))
    for p, r in ((BIG["tip"], .10), (np.array([-.215, Y + .095, -.36]), .06)):
        tip = np.maximum(tip, np.exp(-(np.linalg.norm(W - p, axis=1) / r) ** 2))
    tip = np.maximum(tip, (who == "tipleg") * .7)
    col = col * (1 - tip[:, None]) + dark * tip[:, None]
    leg = who == "leg"
    band = .5 + .5 * np.sin(W[:, 2] * 46 + 4 * f)
    col = np.where((leg & (band > .72))[:, None], col * .3 + cream * .7, col)
    col = np.where((who == "soft")[:, None], np.array((.48, .26, .19)), col)
    col = np.where((who == "stalk")[:, None], np.array((.55, .20, .08)), col)
    # bristles
    P, Nn, t, b = sample(W, G, 9000, rng, np.where(np.isin(who, ("leg", "tipleg", "mouth", "wrist", "arm")), 1.0, .12) * (who != "soft") * (who != "stalk"))
    u = np.linspace(0, 1, 4)[None, :, None]
    d = unit(Nn + rng.normal(0, .35, Nn.shape) + (-.25, 0, -.15))
    B = P[:, None] + d[:, None] * u * rng.uniform(.012, .040, (len(P), 1, 1)) + np.array([-.004, 0, -.008]) * u ** 2
    # feelers
    A = []
    for sd in (-1, 1):
        A.append(spline([(.12, Y + sd * .075, -.03), (.02, Y + sd * .16, .10), (-.05, Y + sd * .30, .36), (.10, Y + sd * .42, .62), (.42, Y + sd * .50, .78)] if sd < 0 else
                        [(.12, Y + sd * .075, -.03), (.03, Y + sd * .13, .13), (-.14, Y + sd * .20, .36), (-.42, Y + sd * .24, .47), (-.72, Y + sd * .22, .40)], 60))
    for sd in (-1, 1):
        A.append(spline([(.115, Y + sd * .018, .0), (.045, Y + sd * .024, .055), (-.02, Y + sd * .030, .070), (-.075, Y + sd * .034, .035)], 60))
    sdf.save("hermit", V=V, F=F, W=W, G=G, col=np.c_[col, np.ones(len(col))], wart=wart * hard, B=B, A=np.array(A), eyes=np.stack([EYE[-1][-1], EYE[1][-1]]), eyedir=np.stack([unit(EYE[k][-1] - EYE[k][-2]) for k in (-1, 1)]), at=RAD_AT, R=RR)
    print("hermit", round(time.time() - T0), flush=True)


if __name__ == "__main__":
    main()
