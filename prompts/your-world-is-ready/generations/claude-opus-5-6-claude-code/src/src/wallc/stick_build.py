"""./W -p -m 2 -t 4 src/wallc/stick_build.py : stick insect facing +x, sitting on a branch like a tired clerk -> cache/wallc/stick.npz"""
import time

import numpy as np

from wallc import sdf
from wallc.prims import Shape, sample, spline, unit

T0 = time.time()
rng = np.random.default_rng(31)
DESK = -.42
Y = 1.12
p3 = lambda L, y=Y: np.array([(x, y, z) for x, z in L])
ABD = p3([(-1.40, -1.02), (-1.22, -.985), (-1.08, -.88), (-1.035, -.70), (-1.03, -.45), (-1.03, -.20), (-1.01, .04)])
THO = p3([(-1.01, .04), (-.985, .22), (-.90, .40), (-.76, .525), (-.58, .575), (-.41, .55), (-.30, .485)])
HEAD = p3([(-.285, .475), (-.215, .405), (-.165, .335)])
LEGS = []                                                          # hip, knee, foot, side, kind
for sd in (-1, 1):
    LEGS.append(((-.34, Y + sd * .02, .50), (-.10, Y + sd * .30, .07), (.40 + .05 * sd, Y + sd * .085 - .03, DESK + .050), sd, "front"))
    LEGS.append(((-.74, Y + sd * .025, .52), (-.52, Y + sd * .40, .02), (.02, Y + sd * .33, DESK + .012), sd, "mid"))
    LEGS.append(((-.99, Y + sd * .025, .14), (-.62, Y + sd * .37, -.36), (-.70 + .10 * sd, Y + sd * .30, -1.165), sd, "hind"))


def main():
    s = Shape()
    n = 9                                                          # rings of the hind body
    q = spline(ABD, n * 4 + 1)
    u = np.linspace(0, 1, len(q))
    r = .018 + .020 * np.sin(np.pi * np.clip(u * .9 + .12, 0, 1)) + .0045 * (np.arange(len(q)) % 4 == 0)
    s.line(q, r, k=.004, name="abdomen", n=len(q) * 2)
    q = spline(THO, 40)
    u = np.linspace(0, 1, 40)
    r = .029 + .010 * np.exp(-((u - .06) / .06) ** 2) + .012 * np.exp(-((u - .42) / .05) ** 2) + .008 * np.exp(-((u - .97) / .05) ** 2) + .002 * np.sin(u * 60)
    s.line(q, r, k=.010, name="thorax", n=90)
    s.line(HEAD, [.026, .037, .024], k=.008, flat=(1.0, .82), name="head", n=14)
    d = unit(HEAD[-1] - HEAD[0])
    up = np.array([-d[2], 0, d[0]])
    if up[2] < 0:
        up = -up
    for sd in (-1, 1):
        s.ball(HEAD[1] + up * .012 + np.array([0, sd * .030, 0]), .0135, k=.002, name="eye")
        s.line([HEAD[-1] - (0, -sd * .010, 0), HEAD[-1] + d * .028 + (0, sd * .018, 0), HEAD[-1] + d * .045 + (-.012, sd * .012, 0)], [.006, .005, .003], k=.003, name="palp")
        s.line([HEAD[-1], HEAD[-1] + d * .022 + (0, sd * .006, 0)], [.016, .009], k=.006, name="jaw")
    for hip, knee, foot, sd, kind in LEGS:
        hip, knee, foot = map(np.array, (hip, knee, foot))
        a = unit(knee - hip)
        s.line([hip, hip + a * .05], [.024, .019], k=.010, name="coxa")
        m = (hip + knee) / 2 + (0, 0, .012)
        s.line([hip + a * .045, m, knee], [.0135, .0185, .0165], k=.006, flat=(.8, 1.15), name="femur", n=20)
        b = unit(foot - knee)
        e = knee + b * (np.linalg.norm(foot - knee) - .115)
        s.line([knee, (knee + e) / 2 + rng.normal(0, .006, 3), e], [.0150, .0115, .0105], k=.005, name="tibia", n=20)
        f = unit(np.array([b[0], b[1] * .5, 0]) + (.25, 0, 0)) if kind != "hind" else unit(np.array([.8, sd * .5, 0]))
        t = np.array([e, e + b * .045 + f * .012, foot + (0, 0, .006), foot + f * .045])
        s.line(t, [.0095, .0085, .0080, .0070], k=.004, name="tarsus", n=14)
        for w in (-1, 1):
            c = np.cross(f, (0, 0, 1)) * w
            s.line([t[-1], t[-1] + f * .016 + c * .008 + (0, 0, .004), t[-1] + f * .026 + c * .012 - (0, 0, .006)], [.004, .003, .001], k=.002, name="claw")
        # small leaves of skin on the thighs, thorns
        for w in np.linspace(.2, .9, 7):
            p = hip + (knee - hip) * w + (0, 0, .012 * (1 - abs(2 * w - 1)))
            o = unit(np.cross(a, unit(rng.normal(0, 1, 3))))
            s.line([p, p + o * rng.uniform(.022, .034)], [.007, .0012], k=.006, name="thorn")
    for q, m in ((spline(THO, 26), 26), (spline(ABD, 18), 18)):    # knobs along the back
        T = unit(np.gradient(q, axis=0))
        for i in range(1, m - 1):
            if rng.random() < .75:
                o = unit(np.cross(T[i], unit(rng.normal(0, 1, 3))))
                s.line([q[i], q[i] + o * rng.uniform(.038, .054)], [.012, .0018], k=.010, name="thorn")
    V, F = s.mesh(.0032, smooth=1, small=.001)
    N = sdf.normals(V, F)
    D, names = s.dist(V), np.array(s.names)
    who = names[D.argmin(1)]
    P = V.copy()
    # bark: furrows along the body
    line = np.vstack([spline(ABD, 80), spline(THO, 80)[1:], spline(HEAD, 20)[1:]])
    from scipy.spatial import cKDTree
    _, i = cKDTree(line).query(V)
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))][i]
    a = np.arctan2(V[:, 1] - line[i][:, 1], ((V - line[i]) * (1, 0, 1)).sum(1))
    f = sdf.fbm(np.stack([s_ * 9, np.cos(a) * 3, np.sin(a) * 3], 1), 1.0, 3, 4, .6)
    body = np.isin(who, ("abdomen", "thorax", "head"))
    V = V + N * (np.where(body, .0042, .0018) * f)[:, None]
    A = []
    for sd in (-1, 1):
        b = HEAD[1] + up * .026 + np.array([.012, sd * .016, 0])
        A.append(spline([b, b + (.10, sd * .035, .085), b + (.28, sd * .09, .120), b + (.47, sd * .15, .045), b + (.60, sd * .19, -.075)], 60))
    eyes = np.stack([HEAD[1] + up * .012 + np.array([0, sd * .034, 0]) for sd in (-1, 1)])
    sdf.save("stick", V=V, F=F, f=f, body=body.astype("f4"), A=np.array(A), eyes=eyes, seat=np.array([-1.04, Y, -.90]))
    print("stick", round(time.time() - T0), flush=True)


if __name__ == "__main__":
    main()
