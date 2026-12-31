"""./W -p -m 3 -t 6 src/wallc/snail_build.py : big snail facing +x, its house, stones of the kitchen -> cache/wallc/snail_*.npz"""
import sys
import time

import numpy as np

from wallc import sdf
from wallc.prims import Shape, sample, spline, unit
from wallc.sdf import J, cell1, fbm1, nb, smax, smin, sst

T0 = time.time()
arg = sys.argv[1:]
DESK = -.42
# line of the body: tail on the seat, foot, over the edge of the desk, neck, head bent over the keys. y runs towards the camera
LINE = np.array([(-1.62, 1.62, -.955), (-1.36, 1.56, -.90), (-1.05, 1.48, -.84), (-.76, 1.40, -.74), (-.52, 1.33, -.53), (-.36, 1.28, -.26), (-.23, 1.23, -.02), (-.06, 1.18, .095), (.12, 1.13, .055), (.235, 1.10, -.055)])
RAD = np.array([.030, .080, .130, .175, .215, .210, .182, .155, .140, .108])
HEAD = np.array([.235, 1.10, -.055])


def body():
    s = Shape()
    s.line(LINE, RAD, k=.1, flat=(1.0, .92), name="body")
    # hem of the foot, spread on the seat and over the edge of the desk
    s.line(np.array([(-1.60, 1.61, -.975), (-1.30, 1.54, -.965), (-1.0, 1.47, -.965), (-.78, 1.41, -.95)]), [.05, .15, .20, .17], k=.10, flat=(1.45, .34), name="hem")
    s.line(np.array([(-.40, 1.26, -.60), (-.20, 1.21, -.435), (-.04, 1.17, -.405), (.045, 1.15, -.405)]), [.15, .19, .16, .10], k=.12, flat=(1.35, .24), name="hem2")
    s.ball(HEAD + (.045, -.01, -.045), (.105, .10, .085), k=.07, name="mouth")
    for sd in (-1, 1):
        s.ball(HEAD + (.075, sd * .055, -.105), (.055, .045, .035), k=.04, name="lip")
        P = EYES[sd]
        s.line(P, np.array([.046, .031, .025, .021, .021, .026]), k=.045, name="stalk", n=26)
        s.ball(P[-1], (.036, .036, .034), k=.02, name="bulb")
        P = FEEL[sd]
        s.line(P, np.array([.030, .019, .0150, .0145]), k=.035, name="feeler", n=14)
        s.ball(P[-1] + (0, 0, .004), (.0195, .0195, .0165), k=.012, name="tip")
    s.noise(.006, 7, 3, 3)
    return s


EYES = {-1: HEAD + np.array([(-.03, -.055, .08), (.03, -.075, .185), (.105, -.095, .265), (.20, -.105, .290), (.285, -.10, .265), (.335, -.095, .225)]),
        1: HEAD + np.array([(-.03, .055, .08), (.02, .085, .20), (.075, .115, .30), (.165, .135, .345), (.255, .14, .325), (.310, .135, .285)])}
FEEL = {-1: np.array([(.300, 1.055, -.130), (.365, 1.000, -.165), (.418, .960, -.255), (.425, .945, -.371)]),
        1: np.array([(.300, 1.145, -.130), (.385, 1.185, -.150), (.462, 1.200, -.215), (.492, 1.205, -.318)])}


def skin_detail(V, N, D, names):
    """the net of furrows of a snail: long warts between grooves, finer towards the head and gone on the stalks"""
    line = spline(np.c_[LINE], 200)
    from scipy.spatial import cKDTree
    _, i = cKDTree(line).query(V)
    T = unit(np.gradient(line, axis=0))[i]
    a = np.arctan2(((V - line[i]) * np.cross(T, (0, 0, 1))).sum(1), (V - line[i])[:, 2])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))][i]
    fine = sdf.ss(.02, -.01, np.minimum(D[:, names == "stalk"].min(1), D[:, names == "feeler"].min(1)))
    r = np.linalg.norm(V - line[i], axis=1)
    P = np.stack([s * 26, a * np.maximum(r, .06) * 44, 0 * s], 1)
    c = sdf.cell(P, 1, 5)
    ridge = np.clip((c[:, 1] - c[:, 0]) / .45, 0, 1) ** .6
    P2 = V * 90
    c2 = sdf.cell(P2, 1, 9)
    fineh = np.clip((c2[:, 1] - c2[:, 0]) / .5, 0, 1) ** .7
    h = (1 - fine) * (ridge * .0095) + fine * fineh * .0026
    return h, (1 - fine) * ridge + fine * (.5 + .5 * fineh), fine


# ---------------------------------------------------------------- house
C = np.array([-.62, 1.24, .02])
AXIS = unit(np.array([-.24, -.90, .36]))                          # towards the tip of the shell (to the camera, up and back)
UNIT = .355
GROW = np.log(1.95) / (2 * np.pi)
TURNS = 4.7
UPV = unit(np.array([0, 0, 1.0]) - AXIS * AXIS[2])
RIGHT = np.cross(UPV, AXIS)                                       # to the right as seen by the camera
if RIGHT[0] < 0:
    RIGHT = -RIGHT
END = np.radians(-62)


def house(theta, phi, bulge=0.0):
    """theta 0 (tip) .. 2 pi TURNS (mouth), phi round the tube. Clockwise as seen from the tip"""
    left = 2 * np.pi * TURNS - theta
    rho = np.exp(-GROW * left)
    g = END + left
    rad = np.cos(g)[..., None] * RIGHT + np.sin(g)[..., None] * UPV
    flare = 1 + .10 * sdf.ss(.35, 0, left)
    r = rho * .66 * flare * (1 + bulge)
    p = rho[..., None] * (rad * .96 - AXIS * 1.02) + r[..., None] * (np.cos(phi)[..., None] * rad * 1.0 + np.sin(phi)[..., None] * AXIS * 1.06)
    return C + UNIT * (p + AXIS * .95)


def shell_mesh():
    nt, nf = 1500, 84
    u = np.linspace(.0, 1, nt)
    th = 2 * np.pi * TURNS * (1 - (1 - u) ** 1.25 * .985)
    f = np.linspace(0, 2 * np.pi, nf, endpoint=False)
    A, B = np.meshgrid(th, f, indexing="ij")
    q = np.stack([A * 14, np.cos(B) * 1.2, np.sin(B) * 1.2], -1)
    lines = sdf.fbm(q, 1.0, 4, 3, .6)
    fine = sdf.fbm(np.stack([A * 60, np.cos(B) * 1.5, np.sin(B) * 1.5], -1), 1.0, 14, 2, .6)
    V = house(A, B, .020 * lines + .009 * fine)
    return V.reshape(-1, 3), sdf.grid_faces(nt, nf, wrap_v=True), np.stack([A, B], -1).reshape(-1, 2), lines.reshape(-1)


def on_house(turn, phi):
    """point, normal and up on the shell"""
    a, b = np.array(2 * np.pi * (TURNS - turn)), np.array(np.radians(phi))
    p = house(a, b)
    e = 1e-3
    n = unit(np.cross(house(a + e, b) - p, house(a, b + e) - p))
    mid = house(a, b + np.pi)
    if n @ (p - mid) < 0:
        n = -n
    return p, n


def block(size, seed, n=9, power=6, rough=.05):
    """squared stone: a cube blown up to a round box, uneven"""
    g = np.linspace(-1, 1, n)
    A, B = np.meshgrid(g, g, indexing="ij")
    VV, FF, b = [], [], 0
    I, K = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    q = np.stack([I * n + K, (I + 1) * n + K, (I + 1) * n + K + 1, I * n + K + 1], -1).reshape(-1, 4)
    for ax in range(3):
        for sg in (-1, 1):
            P = np.zeros((n, n, 3))
            P[..., ax], P[..., (ax + 1) % 3], P[..., (ax + 2) % 3] = sg, A, B
            VV.append(P.reshape(-1, 3))
            FF.append((q if sg > 0 else q[:, ::-1]) + b)
            b += n * n
    P = np.concatenate(VV)
    P = P / (np.abs(P) ** power).sum(1, keepdims=True) ** (1 / power)
    P = P * (1 + rough * sdf.fbm(P * 1.6 + seed * 7.1, 1, seed, 3)[:, None])
    return P * np.asarray(size) / 2, np.concatenate(FF)


def wall_of_stones(rng, w, h, course=(.13, .24), deep=.16, gap=.012, holes=()):
    """[u 0..w, v 0..h, depth]: stones with their front at depth 0, courses of uneven height"""
    items, z, k = [], 0, 0
    while z < h:
        ch = rng.uniform(*course)
        x = -rng.uniform(0, .2)
        while x < w:
            cw = ch * rng.uniform(.9, 2.4)
            cx, cz = x + cw / 2, z + ch / 2
            if not any(a - .02 < cx < b + .02 and c - .02 < cz < d + .02 for a, b, c, d in holes):
                V, F = block((cw - gap, ch - gap, deep), k, 8, 7, .045)
                items.append((V + (cx, cz, deep / 2 + rng.uniform(-.012, .016)), F, rng.random()))
            x += cw
            k += 1
        z += ch
    return items


def main():
    B = body()
    V, F = B.mesh(.0062, smooth=1)
    N = sdf.normals(V, F)
    D, names = B.dist(V), np.array(B.names)
    h, ridge, fine = skin_detail(V, N, D, names)
    V = V + N * h[:, None]
    under = sdf.ss(.03, -.03, V[:, 2] + .96)
    sV, sF, sT, sL = shell_mesh()
    wins = []
    for turn, phi, w, hh in ((.36, 42, .105, .150), (.245, 58, .085, .120), (.60, 30, .080, .115), (.12, 28, .075, .105)):
        p, n = on_house(turn, phi)
        wins.append(np.r_[p, n, w, hh])
    ch = on_house(.40, -14)
    print("windows", np.round(wins, 2), "chimney", ch)
    sdf.save("snail", V=V, F=F, ridge=ridge, fine=fine, under=under, sV=sV, sF=sF, sT=sT, sL=sL, wins=np.array(wins), chimney=np.r_[ch[0], ch[1]], eyes=np.stack([EYES[-1][-1], EYES[1][-1]]), eyedir=np.stack([unit(EYES[-1][-1] - EYES[-1][-2]), unit(EYES[1][-1] - EYES[1][-2])]), feel=np.stack([FEEL[-1][-1], FEEL[1][-1]]))
    from wallc.masonry import masonry
    rng = np.random.default_rng(5)
    for k, w, hole, st, sd in (("back", 4.24, (2.60, 3.54, 1.19, 2.07), .0092, 1), ("right", 2.56, None, .0105, 2), ("left", 2.56, None, .018, 3)):
        v, f, t, m = masonry(rng, w, 2.386, st, hole=hole, seed=sd)
        sdf.save("kitchen_" + k, V=v, F=f, tone=t, mort=m)
    v, f, t, m = masonry(rng, 4.24, 2.56, .0115, (.34, .56), (.8, 1.7), .016, .012, .0035, .045, .006, None, .012, 7, .003)
    sdf.save("kitchen_floor", V=v, F=f, tone=t, mort=m)
    print("snail", round(time.time() - T0), flush=True)


if __name__ == "__main__":
    main()
