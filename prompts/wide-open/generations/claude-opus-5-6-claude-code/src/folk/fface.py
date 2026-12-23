"""One head from numbers. Head space: metres for a grown-up, origin between the ear holes, x = the person's right, y = out of the face, z = up.
chin z = -.098, top z = +.132, pupils z = +.018, mouth z = -.048."""
import math
import numpy as np
from fcore import part, ball, rod, noise, noise3, rot, chain

BASE = dict(child=0., age=30., female=0., wide=1., long=1., jaw=1., chin=1., nose_w=1., nose_l=1., nose_h=1., tip=0., lips=1., mouth_w=1., eye=1., eye_dx=0., tilt=0., open=1., hood=0., brow=1., cheek=1., fat=0.,
            sag=0., ear=1., smile=.25, gap=1., seed=0, neck=1., forehead=0.)


def params(**k):
    p = dict(BASE); p.update(k); return p


def marks(p):
    """Landmarks that the parts, the movements and the colours share."""
    s = p["smile"]; c = p["child"]; es = p["eye"] * (1 + .12 * c) * (1 + .03 * p["female"])
    m = dict(eye=np.array([.0315 * (p["wide"] * .5 + .5) + p["eye_dx"], .0692, .0175]), er=.0121 * es, half=.0163 * es, open=(.0050 * p["open"] * (1 - .42 * s) + .0006 * c) * es,
             mw=.0245 * p["mouth_w"] * (1 + .27 * s) * (1 - .10 * c), mz=-.0480 + .0015 * s, my=.1005 - .0012 * s, mb=.0165 + .0045 * s, mc=.0010 + .0075 * s, gap=.0016 * p["gap"], nose=np.array([0, .1135 + .006 * (p["nose_l"] - 1), -.0195]))
    return m


def arc(m, u):
    """The line between the lips, u from -1 (left corner) to 1."""
    return np.stack([u * m["mw"], m["my"] - m["mb"] * u * u, m["mz"] + m["mc"] * u * u - .0006 * np.cos(u * 9) * (1 - u * u)], -1)


def parts(p, bone=5, fine=True, g=0):
    m = marks(p); P = []; w, j, c, f, s, age, fem = p["wide"], p["jaw"], p["child"], p["fat"], p["smile"], p["age"], p["female"]; old = min(1, max(0, (age - 45) / 40)); sag = p["sag"]
    jw = j * w * (1 - .12 * fem) * (1 - .06 * c)
    add = lambda q: P.append(q)
    # skull
    add(ball((0, -.003, .0475), (.0755 * w, .0965, .0845), k=.03)); add(ball((0, .026, .053 + p["forehead"]), (.064 * w, .066 - .003 * fem, .056), k=.03)); add(ball((0, -.050, .020), (.060 * w, .052, .050), k=.03))
    add(ball((0, .026, -.008), (.060 * w, .056, .060), k=.02)); add(ball((0, .056, -.044), (.036 * w, .0375, .034), k=.02))
    for x in (1, -1):
        X = lambda a, y, z: (x * a, y, z)
        add(rod(X(.0440 * jw, .016, -.053 - .004 * sag), X(.009 * jw, .070, -.0855), (.010 + .002 * f, .015 + .002 * f), (.0115, .0125), side=(0, 0, 1), k=.026))
        add(rod(X(.057 * w, .008, -.004), X(.0485 * jw, .013, -.050), (.010, .019), (.010, .018), side=(0, 1, 0), k=.02))
        add(ball(X(.0405 * jw, .034, -.040 - .006 * sag), (.0178 + .004 * f + .003 * c - .003 * old, .031, .034), k=.028)); add(ball(X(.038 * w, .036, -.018), (.0195 + .004 * f + .003 * c + .001 * s, .034, .028), k=.028))      # chewing muscle, side of the cheek
        add(ball(X(.0455 * w, .0535, -.0065), (.0165 * p["cheek"] ** .5, .0170 * p["cheek"], .0130), k=.022)); add(rod(X(.052 * w, .044, -.004), X(.0655 * w, .006, .002), .0060, k=.022))                               # cheekbone, arch
        add(ball(X(.033 * w + .003 * s, .0665 + .0055 * s, -.023 + .008 * s), (.0165 + .002 * s + .002 * c, .0135 + .0040 * s + .003 * c + .002 * f, .0145), k=.018))                                                     # apple of the cheek
        if sag > 0:
            add(ball(X(.036 * jw, .050, -.077), (.012, .016, .010 * sag + .004), k=.014)); add(ball(X(.0325, .0785, .0015), (.0115, .0045, .0050 * sag + .001), k=.004))                       # jowl, bag under the eye
        add(ball(X(.0195, .0760, -.0120), (.0120, .0125, .0170), k=.014))                                                              # between nose and cheek
        b = p["brow"] * (1 - .62 * fem) * (1 - .5 * c)
        add(rod(X(.012, .0880 + .0022 * b, .0325), X(.034 * w, .0812 + .0028 * b, .0365), .0062 * b + .001, k=.014)); add(rod(X(.034 * w, .0812 + .0028 * b, .0365), X(.0505 * w, .0620, .030), .0062 * b + .001, .0045, k=.016))
        # eye
        e = m["eye"] * (x, 1, 1); er = m["er"]; t = p["tilt"] + .012
        P.append(part(e + (0, .012, -.002), e + (0, .012, -.002), (1, 0, -x * t), (0, 1, 0), (.0180, .0125), None, .0120, .010, g, 1, bone))      # the socket
        add(ball(e, er + .0021, k=.0045)); add(rod(e + (-x * .012, .0105, .0095 - .002 * p["hood"]), e + (x * .014, .0055, .0085 - .003 * p["hood"]), (.0030, .0038 + .0020 * p["hood"]), k=.005))
        n = 11; us = np.linspace(-1, 1, n); ha = m["open"] * np.maximum(.10, 1 - np.abs(us * (1 + .10 * us)) ** 2.4)
        Q = [e + np.array([x * u * m["half"], er * math.sqrt(max(0, 1 - (u * .92) ** 2)) + .001, u * m["half"] * t - .0004 + .0026 * s * (1 - u * u)]) for u in us]
        P += chain([part(Q[i], Q[i + 1], (0, 1, 0), (0, 0, 1), (.0085, ha[i]), (.0085, ha[i + 1]), .0022, .0012, g, 1, bone) for i in range(n - 1)], 4 + (x > 0))
        add(ball(e + (-x * (m["half"] - .0010), .0070, -.0008), (.0020, .0030, .0016), k=.0015))                    # inner corner
    # chin, floor of the mouth
    add(ball((0, .0745 + .003 * (p["chin"] - 1) * 5, -.0835), ((.0165 - .002 * fem) * jw, .0150, .0135 * p["chin"]), k=.020)); add(ball((0, .030, -.071 - .006 * sag - .004 * f), (.040 * jw, .044, .018 + .004 * f), k=.025))
    # nose
    nw, nl, nh = p["nose_w"] * (1 - .08 * fem), p["nose_l"], p["nose_h"] * (1 - .30 * c) * (1 - .10 * fem); tip = m["nose"].copy(); tip[1] = .0945 + (tip[1] - .0945) * nh; tip[2] += .004 * p["tip"] + .003 * c - .002 * old * nl
    top = np.array([0, .0855 + .0035 * nh, .0225]); mid = (top + tip) / 2 + (0, .0012 + .0015 * (nh - 1), .001)
    add(rod(top, mid, (.0068 * nw ** .5, .0075), (.0076 * nw ** .5, .0080), k=.010)); add(rod(mid, tip, (.0076 * nw ** .5, .0080), (.0088 * nw ** .7, .0085), k=.008)); add(ball(tip, (.0098 * nw ** .7, .0090, .0088), k=.006))
    add(rod((0, .0770, .018), (0, .0860, -.016), (.0125, .0110), k=.012))
    for x in (1, -1):
        add(rod((x * .0080, .0800, .012), (x * .0115 * nw, .0905, -.018), .0085, k=.010)); add(ball((x * .0122 * nw, tip[1] - .0140, tip[2] - .0030), (.0062 * nw ** .5, .0098, .0072), k=.0050))
    add(ball((0, tip[1] - .0130, tip[2] - .0010), (.0135 * nw, .0120, .0078), k=.006)); add(rod(tip + (0, -.003, -.0050), (0, .0995, tip[2] - .0085), .0040, k=.005))
    for x in (1, -1):
        P.append(part((x * .0068 * nw, tip[1] - .0115, tip[2] - .0125), (x * .0052 * nw, tip[1] - .0110, tip[2] - .0055), (1, 0, 0), (0, 1, 0), (.0034 * nw ** .5, .0056), (.0018, .0030), .0020, .0016, g, 1, bone))
    # mouth
    L = p["lips"] * (1 + .12 * fem) * (1 - .38 * old) * (1 - .15 * s); n = 17; us = np.linspace(-1, 1, n); A = arc(m, us); t = np.maximum(0, 1 - us * us) ** .55; cup = np.exp(-((np.abs(us) - .20) / .14) ** 2) - .8 * np.exp(-(us / .09) ** 2)
    add(rod((-.017 * w, .0850, -.0385), (.017 * w, .0850, -.0385), (.0125, .0130), side=(0, 0, 1), k=.016)); add(ball((0, .0885, -.0310), (.0125, .0110, .0080), k=.012)); add(ball((0, .0865, -.0500), (.0235 * w, .0125, .0150), k=.014))
    hu, hl = .0042 * L * t + .0011, .0054 * L * t + .0012; up = A + np.stack([0 * us, -.0030 + .0022 * t, hu * .80 + m["gap"] + .0007 * L * cup * t], 1); lo = A + np.stack([0 * us, -.0042 + .0020 * t, -hl * .80 - m["gap"]], 1); C = lambda Q, r, d, k: [rod(Q[i], Q[i + 1], (d, r[i]), (d, r[i + 1]), side=(0, 0, 1), k=k, cap=.0045, bone=bone) for i in range(n - 1)]
    P += chain(C(up, hu + .0004 * cup * L, .0062, .0026), 1); P += chain(C(lo, hl, .0070, .0028), 2); add(ball((0, .0845, m["mz"] - .0165), (.019, .0085, .0070), k=.010))
    P += chain([part(A[i] + (0, -.006, 0), A[i + 1] + (0, -.006, 0), (0, 1, 0), (0, 0, 1), (.0165, m["gap"] * (.85 + .15 * t[i])), (.0165, m["gap"] * (.85 + .15 * t[i + 1])), .0016, .0010, g, 1, bone) for i in range(1, n - 2)], 3)
    P.append(ball((0, m["my"] - .034, m["mz"] - .001), (.0235, .0210, .0085), k=.004, cut=1))
    if fine:
        ear(P, p, g, bone)
    else:
        for x in (1, -1):
            add(ball((x * .0745 * w, -.010, .0), (.0065, .017 * p["ear"], .030 * p["ear"]), k=.006, U=(1, -x * .35, 0)))
    P = [warpchild(q, c) if c else q for q in P]
    P = np.array(P); P[:, 19] = g; P[:, 21:23] = bone; return P


def ear(P, p, g, bone):
    e = p["ear"] * (1 + .10 * min(1, max(0, (p["age"] - 50) / 35)))
    for x in (1, -1):
        o = np.array([x * .0690 * p["wide"], -.004, .001]); back = np.array([x * .42, -.88, 0]); up = np.array([x * .10, -.22, .97]); back /= np.linalg.norm(back); up -= back * (up @ back); up /= np.linalg.norm(up); out = np.cross(back, up) * x; out *= np.sign(out[0] * x)
        at = lambda b, u, z=0: o + e * (back * b + up * u + out * z)
        rim = [(.001, .007), (.003, .018), (.010, .0285), (.020, .0305), (.0275, .024), (.029, .012), (.0265, -.001), (.021, -.012), (.014, -.021), (.008, -.0275), (.003, -.026), (.001, -.018)]
        R = []
        for i in range(len(rim) - 1):
            r = [.0027, .0028, .0030, .0031, .0031, .0030, .0028, .0027, .0032, .0042, .0040, .0032]
            R.append(rod(at(*rim[i], .003), at(*rim[i + 1], .003), r[i] * e, r[i + 1] * e, k=.0022, bone=bone))
        P += chain(R, 6 + (x > 0))
        P.append(part(at(.0135, .006, -.0005), at(.0095, -.012, -.0005), back, up, (.0135 * e, .0135 * e), (.0085 * e, .0085 * e), .0016 * e, .003, g, 0, bone))
        P[-1] = part(at(.0135, .008, -.001), at(.0100, -.012, -.001), out, back, (.0016, .0150 * e), (.0016, .0095 * e), .013 * e, .003, g, 0, bone)
        anti = [(.0195, .021), (.0205, .010), (.0175, .000), (.0125, -.009)]
        P += chain([rod(at(*anti[i], .0018), at(*anti[i + 1], .0018), .0027 * e, k=.003, bone=bone) for i in range(3)], 8 + (x > 0))
        P.append(rod(at(.012, .023, .001), at(.0195, .012, .001), .0022 * e, k=.003, bone=bone)); P.append(rod(at(.0015, .001, .003), at(.0025, -.006, .0035), .0030 * e, k=.003, bone=bone))
        P.append(ball(at(.0095, -.002, .005), (.0055 * e, .0055 * e, .0085 * e), k=.002, cut=1))


def warpchild(q, c):
    q = q.copy()
    for a in (0, 3):
        z = q[a + 2]
        if z < .018:
            d = min(1, (.018 - z) / .06); q[a + 2] = .018 + (z - .018) * (1 - .20 * c); q[a + 1] -= .009 * c * d * (1 if q[a + 1] > .02 else 0)
        else:
            q[a] *= 1 + .07 * c; q[a + 1] *= 1 + .05 * c; q[a + 2] = .018 + (z - .018) * (1 + .13 * c)
    if q[2] > .02 and q[12] > .04:
        q[12:18] *= 1 + .08 * c
    return q


# ---------------------------------------------------------------- after meshing: bends, lines, colours, expressions
def side(X):
    """Unrolled face: how far round (metres) and height."""
    return np.arctan2(X[:, 0], X[:, 1] + .012) * .092, X[:, 2]


def asym(X, seed, amount=.0013):
    return X + noise3(X * (1, 1, 1) / .055 + seed * 3.7, seed) * amount


def G(X, c, r):
    r = (r, r, r) if np.isscalar(r) else r; return np.exp(-(((X - np.asarray(c)) / r) ** 2).sum(1))


def shut(X, p, k=.80):
    """The slit is cut wider than lips lie; this closes it again."""
    m = marks(p); u = np.clip(X[:, 0] / m["mw"], -1.2, 1.2); line = m["mz"] + m["mc"] * u * u; dz = X[:, 2] - line; e = np.maximum(0, np.abs(dz) - m["gap"]); Y = X.copy(); Y[:, 2] -= np.sign(dz) * np.minimum(m["gap"] * k, np.abs(dz) * k) * np.exp(-(e / .0055) ** 2) * ss(.050, .070, X[:, 1]) * (np.abs(u) < 1.05); return Y


def ss(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def express(X, p, jaw=0., smile=0., blink=0., brow=0., oo=0., look=0.):
    """Moves points of the face (skin, lips, teeth, beard). Each argument about 0 to 1; the same function makes the shape keys."""
    m = marks(p); Y = X.copy(); u = np.clip(X[:, 0] / m["mw"], -1.6, 1.6); line = m["mz"] + m["mc"] * np.minimum(1, u * u); beyond = np.maximum(0, np.abs(X[:, 0]) - m["mw"] * .96); inside = X[:, 1] < m["my"] - m["mb"] * np.minimum(1.2, u * u) - .004
    low = ss(.0007 + beyond * .9, -.0007 - beyond * .9, X[:, 2] - line); low = low * ss(-.012, .020, X[:, 1]) * ss(-.150, -.104, X[:, 2] + .35 * np.minimum(0, X[:, 1] - .05)); front = ss(.045, .075, X[:, 1])
    if smile:
        for x in (1, -1):
            g = G(X, (x * m["mw"], m["my"] - m["mb"], line.mean() if False else m["mz"] + m["mc"]), (.017, .024, .016)); Y += g[:, None] * np.array([x * .0068, -.0036, .0058]) * smile
            a = G(X, (x * .040, .070, -.018), (.017, .020, .015)); Y += a[:, None] * np.array([x * .0012, .0034, .0052]) * smile
            e = m["eye"] * (x, 1, 1); b = G(X, e + (0, .012, -.008), (.016, .010, .0055)); Y += b[:, None] * np.array([0, .0008, .0021]) * smile
            b = G(X, e + (0, .012, .010), (.017, .010, .0055)); Y += b[:, None] * np.array([0, 0, -.0008]) * smile
        lip = np.exp(-((X[:, 2] - line) / .009) ** 2) * front * (np.abs(u) < 1.1); Y[:, 0] += X[:, 0] * .10 * lip * smile; Y[:, 2] += .0013 * ss(0, .004, X[:, 2] - line) * lip * smile
        Y[:, 0] += np.sign(X[:, 0]) * G(np.abs(X), (.015, .101, -.024), .009) * .0012 * smile
    if oo:
        lip = np.exp(-((X[:, 2] - line) / .014) ** 2) * front * np.exp(-(X[:, 0] / .034) ** 2); Y[:, 0] -= X[:, 0] * .30 * lip * oo; Y[:, 1] += .0050 * lip * oo * np.exp(-(X[:, 0] / .02) ** 2)
    if jaw:
        a = math.radians(17) * jaw * low; py, pz = X[:, 1] - .004, X[:, 2] + .004; c, s = np.cos(a), np.sin(a); Y[:, 1] += (py * c + pz * s) - py; Y[:, 2] += (-py * s + pz * c) - pz
        up = np.exp(-((X[:, 2] - line - .004) / .010) ** 2) * front * np.exp(-(X[:, 0] / .022) ** 2) * (X[:, 2] > line); Y[:, 2] += .0014 * jaw * up
    if blink:
        for x in (1, -1):
            e = m["eye"] * (x, 1, 1); q = X - e; r = np.hypot(q[:, 1], q[:, 2]); a = np.degrees(np.arctan2(q[:, 2], q[:, 1])); on = np.exp(-(np.maximum(0, np.abs(q[:, 0]) - m["half"]) / .003) ** 2) * ss(m["er"] + .012, m["er"] + .005, np.linalg.norm(q, axis=1)) * (q[:, 1] > 0)
            hi = np.degrees(np.arcsin(np.clip((m["open"] - .001) / m["er"], 0, .9))); to = -7.0; k = np.clip(1 - (a - hi) / 42, 0, 1) * (a > to); d = np.minimum(0, to - np.maximum(a, to)) * 0 - (hi - to) * k * ss(to, to + 6, a) * on * blink
            b = np.radians(a + d); hit = d != 0; Y[hit, 1] = e[1] + r[hit] * np.cos(b[hit]) + (Y - X)[hit, 1]; Y[hit, 2] = e[2] + r[hit] * np.sin(b[hit]) + (Y - X)[hit, 2]
    if brow:
        b = np.exp(-((X[:, 2] - .037) / .013) ** 2) * front; Y[:, 2] += .0050 * brow * b; Y[:, 1] += .0006 * brow * b
    return Y


def line(X, pts, w, d, ridge=.35, fade=True):
    """A crease: pts in unrolled face coordinates (metres round, height), w wide, d deep. Returns how far to push in along the normal."""
    a, z = side(X); q = np.stack([a, z], 1); pts = np.asarray(pts, float); best = np.full(len(X), 9.0); pos = np.zeros(len(X)); L = np.linalg.norm(np.diff(pts, axis=0), axis=1); S = np.concatenate([[0], np.cumsum(L)]) / L.sum()
    for i in range(len(pts) - 1):
        v = pts[i + 1] - pts[i]; h = np.clip(((q - pts[i]) @ v) / (v @ v), 0, 1); r = np.linalg.norm(q - pts[i] - h[:, None] * v, axis=1); hit = r < best; best[hit] = r[hit]; pos[hit] = (S[i] + h * (S[i + 1] - S[i]))[hit]
    e = np.minimum(1, 5 * np.minimum(pos, 1 - pos) + .12) if fade else 1; return d * e * (np.exp(-(best / w) ** 2) - ridge * np.exp(-((best - 1.9 * w) / w) ** 2)) * (X[:, 1] > -.02)


def curve(pts, n=9, jig=0., seed=0):
    from scipy.interpolate import CubicSpline
    pts = np.asarray(pts, float); t = np.linspace(0, 1, len(pts)); u = np.linspace(0, 1, n); q = CubicSpline(t, pts)(u) if len(pts) > 2 else np.array([np.interp(u, t, pts[:, i]) for i in (0, 1)]).T
    r = np.random.default_rng(seed); return q + r.normal(0, jig, q.shape)


def lines(X, p):
    """All creases of a face of this age and this smile: push along the normal (minus = in)."""
    age, s = p["age"], p["smile"]; o = min(1, max(0, (age - 28) / 50)); r = np.random.default_rng(p["seed"] + 5); D = np.zeros(len(X)); m = marks(p)
    ma, mz = float(np.arctan2(m["mw"], m["my"] - m["mb"] + .012) * .092), m["mz"] + m["mc"]
    for x in (1, -1):
        j = lambda: r.normal(0, .0008)
        D -= line(X, curve([(x * .0165 + j(), -.018), (x * .025 + j(), -.029), (x * (ma + .006) + j(), mz + .004), (x * (ma + .0085), mz - .008 - .008 * o)], 12), .0026 + .0004 * o, .0003 + .0013 * o + .0011 * s * (.3 + o), .15 + .4 * o)      # nose to mouth
        if o > .25:
            D -= line(X, curve([(x * (ma + .001), mz - .004), (x * (ma + .002) + j(), mz - .016), (x * (ma - .002), mz - .030)], 9), .0017, .0011 * o, .4)                                                           # mouth to chin
            for i in range(int(2 + 3 * o)):                                                                                                                                                                            # smile folds on the cheek
                a = ma + .013 + .0075 * i + 2 * j(); D -= line(X, curve([(x * (a + j()), -.008 - .003 * i + 3 * j()), (x * (a + .004 + j()), -.024 + 3 * j()), (x * (a + .002 + 2 * j()), -.046 + .003 * i + 3 * j())], 11, .0006, i + 9 + int(x)), .0017, .0006 * o * (.3 + .7 * s) * r.uniform(.1, 1.1), .4)
        for i in range(5):                                                                                                                                                                                             # corner of the eye
            t = (i - 1.7) * .36 + r.normal(0, .05); a0 = .0495 + r.normal(0, .001); L = .013 + .010 * o * r.uniform(.5, 1.2); D -= line(X, curve([(x * a0, .016 + .0030 * (i - 1.7)), (x * (a0 + L * .5), .016 + .003 * (i - 1.7) + math.sin(t) * L * .55), (x * (a0 + L), .014 + .003 * (i - 1.7) + math.sin(t) * L * 1.2)], 8, .0003, i + 9 + int(x)), .0014, (.0002 + .0007 * o) * (.3 + .8 * s) * r.uniform(.4, 1.1), .4)
        for i in range(3 if o > .2 else 1):                                                                                                                                                                            # under the eye
            D -= line(X, curve([(x * (.019 + .001 * i), .006 - .0036 * i), (x * .030, .0005 - .0042 * i), (x * (.044 - .001 * i), .0050 - .0034 * i)], 9, .0002, i), .0014, (.0002 + .0006 * o) * r.uniform(.6, 1.1), .5)
        D -= line(X, curve([(x * .0165, .0250), (x * .030, .0312 - .002 * p["hood"]), (x * .0455, .0245)], 9), .0011, .0009 * (1 - .5 * p["hood"]), .2)                                                               # fold of the upper lid
        if o > .1:
            D -= line(X, [(x * .0045, .031), (x * .0055, .044)], .0010, .0009 * o, .5)
    if o > .1:
        for i in range(5):                                                                                                                                                                                             # forehead
            z = .048 + .0080 * i; q = np.stack([np.linspace(-.044, .044, 15), z + .0022 * np.cos(np.linspace(-6, 6, 15)) - .003 * (np.linspace(-1, 1, 15)) ** 2 + r.normal(0, .0005, 15)], 1); D -= line(X, q[r.integers(0, 6):15 - r.integers(0, 6)], .0016, .0009 * o * r.uniform(.4, 1), .5)
    if o > .5:
        for i in range(9):                                                                                                                                                                                             # lip edge
            a = (i - 4) * .0058 + r.normal(0, .0006); D -= line(X, [(a * .82, m["mz"] + .008), (a * .95, m["mz"] + .0165)], .0008, .0006 * (o - .3), .4); D -= line(X, [(a * .8, m["mz"] - .011), (a * .85, m["mz"] - .019)], .0008, .0004 * (o - .3), .4)
    D -= line(X, [(0, -.0305), (0, -.0385)], .0030, .0010, .5)                                                                                                                                                         # below the nose
    return D


def eyeball(m, x, h=.0009):
    """Eye as a fine ball. Returns points (head space), quads, kind (0 white, 1 iris, 2 pupil) and the angle from the middle of the iris in degrees."""
    n, k = 40, 26; a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.radians(np.concatenate([np.linspace(.5, 34, 14), np.linspace(37, 120, k - 14)])); B, A = np.meshgrid(b, a, indexing="ij"); r = 1 + .045 * np.exp(-(np.degrees(B) / 21) ** 4); V = np.stack([np.sin(B) * np.cos(A) * r, np.cos(B) * r, np.sin(B) * np.sin(A) * r], -1).reshape(-1, 3) * m["er"] * .985 + m["eye"] * (x, 1, 1)
    i = np.arange(n); F = np.concatenate([np.stack([j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n], 1) for j in range(k - 1)]); d = np.degrees(B).ravel(); return V, F, np.where(d < 10.5, 2, np.where(d < 29.5, 1, 0)), d
