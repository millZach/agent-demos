"""Skeleton, flesh and poses of one person of any age. World: metres, person faces +y, right hand at +x, floor z = 0.
rest pose: standing, arms out and 40 degrees down, palms to the floor."""
import math
import numpy as np
from fcore import part, ball, rod, rot, chain
import fface as FACE

BONES = ["hips", "spine", "spine2", "chest", "neck", "head", "jaw"]
for _s in "RL":
    BONES += [b + _s for b in ("clav", "arm", "fore", "twist", "hand", "thigh", "shank", "foot", "toe")] + [f"f{i}{j}{_s}" for i in range(5) for j in "abc"]
IX = {b: i for i, b in enumerate(BONES)}
PARENT = {"hips": None, "spine": "hips", "spine2": "spine", "chest": "spine2", "neck": "chest", "head": "neck", "jaw": "head"}
for _s in "RL":
    PARENT.update({"clav" + _s: "chest", "arm" + _s: "clav" + _s, "fore" + _s: "arm" + _s, "twist" + _s: "fore" + _s, "hand" + _s: "fore" + _s, "thigh" + _s: "hips", "shank" + _s: "thigh" + _s, "foot" + _s: "shank" + _s, "toe" + _s: "foot" + _s})
    for _i in range(5):
        PARENT.update({f"f{_i}a{_s}": "hand" + _s, f"f{_i}b{_s}": f"f{_i}a{_s}", f"f{_i}c{_s}": f"f{_i}b{_s}"})

AGE = [1, 2, 4, 7, 10, 13, 16, 20, 60, 75, 90]
TAB = dict(H=[.75, .87, 1.03, 1.22, 1.39, 1.56, 1.70, 1.74, 1.73, 1.70, 1.66], head=[.737, .80, .86, .90, .925, .95, .985, 1, 1, 1, .99], leg=[.405, .435, .47, .50, .515, .53, .53, .529, .529, .525, .52],
           neck=[.034, .044, .055, .065, .075, .085, .092, .092, .090, .086, .080], arm=[.385, .395, .405, .41, .418, .424, .424, .424, .424, .424, .426], girth=[1.36, 1.24, 1.05, .93, .92, .92, .96, 1, 1.02, .93, .82],
           tw=[1.20, 1.15, 1.06, 1.0, .97, .96, .98, 1, 1.04, 1.02, .96], td=[1.40, 1.30, 1.12, 1.02, .96, .95, .97, 1, 1.10, 1.08, 1.0], child=[1, .88, .70, .50, .35, .20, .07, 0, 0, 0, 0], hand=[.93, .94, .96, .97, .98, 1, 1, 1, 1, 1, 1], foot=[.98, 1, 1.0, 1.02, 1.03, 1.04, 1.02, 1, 1, 1, 1])


class Person:
    def __init__(s, age=30, female=0., H=None, fat=0., muscle=0., stoop=None, seed=0, shoulders=1., hips=1., head=None, **facepars):
        t = {k: float(np.interp(age, AGE, v)) for k, v in TAB.items()}; grown = min(1, max(0, (age - 12) / 6)); s.age, s.fem, s.fat, s.mus, s.seed = age, female, fat, muscle, seed; s.t = t
        s.H = H or t["H"] * (1 - .068 * female * grown); s.hs = (head or t["head"] * (1 - .035 * female * grown)); s.stoop = float(np.interp(age, [50, 65, 75, 90], [0, 5, 14, 30])) if stoop is None else stoop
        s.child = t["child"]; s.u = u = s.H / 1.74; s.g = u * t["girth"] * (1 - .06 * female * grown) * (1 + .13 * fat); s.wx = u * t["tw"]; s.wy = u * t["td"]
        s.face = FACE.params(age=age, female=female, child=s.child, fat=max(0, fat) * .7, seed=seed, sag=max(0, min(1, (age - 48) / 35)), **facepars)
        sh = (1 - .09 * female * grown) * shoulders; hp = (1 + .05 * female * grown) * hips; J = {}
        leg = s.H * t["leg"]; an = .075 * u * t["foot"]; k = (leg - an) / (.92 - .075); s.leg = k; sz = s.H - .228 * s.hs - s.H / 1.74 * 0 - t["neck"] * (s.H / t["H"] if H else 1); s.st = (sz - leg) / .50     # torso length scale
        s.Z = lambda z: float(np.interp(z, [-1, 0, .075, .92, 1.42, 1.61, 1.75], [-1, 0, an, leg, sz, s.H - .132 * s.hs, s.H + .01]))
        Z = s.Z; J["hips"] = (0, -.010 * s.wy, Z(.95)); J["spine"] = (0, -.022 * s.wy, Z(1.03)); J["spine2"] = (0, -.030 * s.wy, Z(1.15)); J["chest"] = (0, -.045 * s.wy, Z(1.29)); J["neck"] = (0, -.036 * s.wy, Z(1.465)); J["head"] = (0, -.006 * s.hs, Z(1.61) - .022 * s.hs); J["jaw"] = (0, .010 * s.hs, Z(1.61))
        s.hc = np.array([0, .014 * s.hs, Z(1.61)]); a = math.radians(40); al = s.H * t["arm"] / .738; s.al = al; s.hand = al * t["hand"] * (1 - .02 * female)
        for S, x in (("R", 1), ("L", -1)):
            d = np.array([x * math.cos(a), 0, -math.sin(a)]); w = .175 * s.wx * sh; J["clav" + S] = (x * .018 * s.wx, .025 * s.wy, Z(1.435)); o = np.array([x * w, -.018 * s.wy, Z(1.415)]); J["arm" + S] = o; J["fore" + S] = o + d * .295 * al; J["twist" + S] = J["fore" + S] + d * .12 * al; J["hand" + S] = J["fore" + S] + d * .255 * al
            hx = .088 * s.wx * hp; J["thigh" + S] = (x * hx, 0, leg); J["shank" + S] = (x * (hx + .062 * k), .004 * u, an + (leg - an) * .497); J["foot" + S] = (x * (hx + .122 * k), -.012 * u, an); f = .262 * u * t["foot"] / 1.0; J["toe" + S] = (x * (hx + .122 * k + .015 * u), -.012 * u + f * .53, .016 * u); s.fl = f
            for i in range(5):
                for j, p in enumerate(fingers(i)[:3]):
                    J[f"f{i}{'abc'[j]}{S}"] = s.inhand(S, p)
        s.J = {k: np.asarray(v, float) for k, v in J.items()}

    def inhand(s, S, p):
        """hand space: along the fingers, towards the thumb, up from the back of the hand (metres for a grown-up)."""
        x = 1 if S == "R" else -1; a = math.radians(40); d = np.array([x * math.cos(a), 0, -math.sin(a)]); up = np.array([x * math.sin(a), 0, math.cos(a)]); return np.asarray(s.J["hand" + S] if hasattr(s, "J") else s._w(S)) + s.hand * (d * p[0] + np.array([0, 1., 0]) * p[1] + up * p[2])

    def _w(s, S):
        x = 1 if S == "R" else -1; a = math.radians(40); al = s.al; d = np.array([x * math.cos(a), 0, -math.sin(a)]); return np.array([x * .175 * s.wx * (1 - .09 * s.fem * min(1, max(0, (s.age - 12) / 6))) * 1., -.018 * s.wy, s.Z(1.415)]) + d * .55 * al

    # ------------------------------------------------------------ flesh
    def parts(s, head=True, hands="full", fine=True):
        """Everything in the rest pose. hands: full, simple."""
        J, wx, wy, g, u, Z, f, fem = s.J, s.wx, s.wy, s.g, s.u, s.Z, s.fat, s.fem * min(1, max(0, (s.age - 11) / 5)); B = IX; P = []; st = s.st; belly = f + .55 * s.child + .35 * max(0, min(1, (s.age - 45) / 25)); old = min(1, max(0, (s.age - 60) / 30))
        T = lambda c, r, k=.03, b="chest", **kw: P.append(ball((c[0] * wx, c[1] * wy, Z(c[2])), (r[0] * wx, r[1] * wy, r[2] * st), k=k * u, bone=B[b], **kw))
        wa = 1 - .13 * fem + .10 * max(0, f); hw = 1 + .07 * fem + .05 * f
        T((0, -.006, .945), (.150 * hw, .102 * (1 + .1 * f), .100), b="hips")
        for x in (1, -1):
            T((x * .070 * hw, -.070 * (1 + .1 * f), .900), (.076 * hw, .072 * (1 + .12 * f - .25 * old), .088), b="hips", k=.025)
        P.append(part((0, 0, Z(.99)), (0, -.004 * wy, Z(1.14)), (1, 0, 0), (0, 1, 0), (.136 * wx * wa, .092 * wy * (1 + .15 * max(0, f))), (.137 * wx * wa, .096 * wy * (1 + .08 * max(0, f))), .06 * st, .04 * u, 0, 0, B["spine"]))
        if belly > .02:
            T((0, .034 + .022 * belly, 1.045), (.118 * (1 + .15 * f), .066 * (1 + .55 * belly), .105), b="spine", k=.05)
        P.append(part((0, -.010 * wy, Z(1.19)), (0, -.020 * wy, Z(1.29)), (1, 0, 0), (0, 1, 0), (.147 * wx * (1 - .05 * fem), .106 * wy), (.146 * wx * (1 - .06 * fem), .107 * wy), .07 * st, .04 * u, 0, 0, B["spine2"]))
        P.append(part((0, -.022 * wy, Z(1.31)), (0, -.034 * wy, Z(1.385)), (1, 0, 0), (0, 1, 0), (.146 * wx * (1 - .05 * fem), .104 * wy), (.118 * wx * (1 - .05 * fem), .078 * wy), .06 * st, .04 * u, 0, 0, B["chest"]))
        for x in (1, -1):
            S = "R" if x > 0 else "L"
            if fem > .3:
                T((x * .072, .078 + .016 * f - .006 * old, 1.262 - .035 * old), (.054 + .008 * f, .044 + .010 * f, .056 + .010 * f), k=.032)
            else:
                T((x * .066, .062, 1.315), (.070, .034 + .012 * s.mus, .055), k=.03)
            T((x * .085, -.080, 1.33), (.062, .040, .080), k=.03)                                                                                              # shoulder blade
            sh = J["arm" + S]; nb = J["neck"]; P.append(rod((x * .030 * s.hs, nb[1] - .004 * u, nb[2] + .022 * u), sh + (-x * .030 * u, -.010 * u, .018 * u), (.030 * u, .034 * u * (1 + .15 * s.mus)), (.026 * u, .026 * u), side=(0, 0, 1), k=.03 * u, bone=B["chest"], bone2=B["clav" + S]))
            P.append(rod((x * .020 * u, J["clav" + S][1] + .006 * wy, Z(1.430)), sh + (-x * .045 * u, .000 * u, .016 * u), .0070 * u, .0060 * u, k=.022 * u, bone=B["chest"], bone2=B["clav" + S]))
            P.append(part(np.array([x * .082 * wx, -.014 * wy, Z(1.360)]), sh + (-x * .012 * u, -.004 * u, -.012 * u), (0, 1, 0), (0, 0, 1), (.058 * wy, .060 * u), (.044 * g, .046 * g), .03 * u, .035 * u, 0, 0, B["chest"], B["clav" + S]))   # folk: breast and shoulder muscle
            P.append(part(np.array([x * .108 * wx, -.050 * wy, Z(1.29)]), sh + (-x * .004 * u, -.026 * u, -.020 * u), (0, 1, 0), (1, 0, 0), (.040 * wy, .034 * wx), (.032 * g, .034 * g), .03 * u, .035 * u, 0, 0, B["chest"], B["clav" + S]))   # the big back muscle behind the armpit
            # arm
            g = s.g * (1 + .12 * s.child); q = 1 if S == "R" else 2; a, e, m, w = J["arm" + S], J["fore" + S], J["twist" + S], J["hand" + S]; d = (e - a) / np.linalg.norm(e - a); up = np.cross(d, (0, 1, 0)) * -x; up = up * np.sign(up[2]); ad = lambda r: P.append(r); y = np.array([0, 1., 0]); mu = 1 + .12 * s.mus - .12 * old
            ad(ball(a + d * .012 * u + up * .004 * u, (.050 * g, .049 * g * mu, .053 * g * mu), k=.02 * u, g=q, bone=B["arm" + S], U=d, V=y)); L = np.linalg.norm(e - a)
            P.extend(chain([rod(a, a + d * L * .55, (.041 * g, .043 * g), (.037 * g * mu, .041 * g * mu), k=.02 * u, g=q, bone=B["arm" + S]), rod(a + d * L * .55, e, (.037 * g, .040 * g), (.0275 * g, .0315 * g), k=.02 * u, g=q, bone=B["arm" + S])], 11 + q * 4))
            ad(ball(a + d * L * .52 + y * .014 * g, (.075 * u, .027 * g * mu, .027 * g), k=.02 * u, g=q, bone=B["arm" + S], U=d, V=y)); ad(ball(e - y * .015 * g, (.017 * u, .013 * u, .013 * u), k=.022 * u, g=q, bone=B["arm" + S], U=d, V=y))
            L = np.linalg.norm(w - e); P.extend(chain([rod(e, e + d * L * .30, (.0280 * g, .0315 * g), (.034 * g, .039 * g), k=.016 * u, g=q, bone=B["fore" + S]), rod(e + d * L * .30, e + d * L * .62, (.034 * g, .039 * g), (.026 * g, .031 * g), k=.016 * u, g=q, bone=B["fore" + S], bone2=B["twist" + S]), rod(e + d * L * .62, w, (.026 * g, .031 * g), (.0185 * g, .0270 * g), k=.016 * u, g=q, bone=B["twist" + S])], 12 + q * 4))
            ad(ball(w - d * .012 * u + up * .0085 * u - y * .017 * u, (.010 * u, .008 * u, .0075 * u), k=.008 * u, g=q, bone=B["twist" + S], U=d, V=y))                 # wrist bone
            s.handparts(P, S, q, hands)
            # leg
            q = 3 if S == "R" else 4; h, kn, an, to = J["thigh" + S], J["shank" + S], J["foot" + S], J["toe" + S]; v = lambda t: h + (kn - h) * t; fr = np.array([0, 1., 0]); tf = 1 + .06 * fem
            P.extend(chain([rod(v(.02), v(.35), (.079 * g * tf, .086 * g * tf), (.069 * g * tf, .076 * g), k=.02 * u, g=q, bone=B["thigh" + S]), rod(v(.35), v(.80), (.069 * g * tf, .076 * g), (.050 * g, .054 * g), k=.02 * u, g=q, bone=B["thigh" + S]), rod(v(.80), v(1), (.050 * g, .054 * g), (.0415 * g, .0455 * g), k=.02 * u, g=q, bone=B["thigh" + S])], 13 + q * 4))
            ad(ball(kn + (0, .024 * g, .004 * u), (.023 * g, .017 * g, .026 * u), k=.024 * u, g=q, bone=B["shank" + S])); v = lambda t: kn + (an - kn) * t
            P.extend(chain([rod(v(0), v(.28) - fr * .010 * u, (.0405 * g, .0435 * g), (.050 * g, .054 * g), k=.018 * u, g=q, bone=B["shank" + S]), rod(v(.28) - fr * .010 * u, v(.72), (.050 * g, .054 * g), (.031 * g, .035 * g), k=.018 * u, g=q, bone=B["shank" + S]), rod(v(.72), v(1), (.031 * g, .035 * g), (.0275 * g, .034 * g), k=.018 * u, g=q, bone=B["shank" + S])], 14 + q * 4))
            ad(ball(v(.27) - fr * .030 * g + (x * -.004 * u, 0, 0), (.036 * g, .030 * g * mu, .075 * s.leg), k=.025 * u, g=q, bone=B["shank" + S])); ad(rod(v(.12) + fr * .030 * g, v(.8) + fr * .022 * g, .010 * u, k=.015 * u, g=q, bone=B["shank" + S]))
            for z, r in ((1, .0125), (-1, .0115)):
                ad(ball(an + (x * z * .026 * u * .5 * (g / u + 1), -.002 * u, (.004 if z < 0 else -.004) * u), r * u, k=.010 * u, g=q, bone=B["shank" + S]))
            s.footparts(P, S, q)
        nb, hd = J["neck"], J["head"]; n = s.face["neck"] * (1 - .10 * fem) * (1 + .08 * f) * s.hs * (1 - .04 * old); P.append(part(nb + (0, -.010 * u, -.055 * u), hd + (0, .002, -.004), (1, 0, 0), (0, 1, 0), (.064 * n, .050 * n), (.058 * n, .062 * n), .03, .045 * u, 0, 0, B["neck"]))
        for x in (1, -1):                                                                                                                                          # neck cords
            P.append(rod(s.hc + s.hs * np.array([x * .052, -.014, -.022]), (x * .018 * u, J["clavR"][1] + .020 * wy, Z(1.440)), .0110 * n, .0065 * n, k=.030 * u, bone=B["neck"]))
        P.append(rod(hd + s.hs * np.array([0, .040, -.044]), (0, J["clavR"][1] - .006 * wy, Z(1.42)), (.013 * n, .011 * n), (.011 * n, .006 * n), k=.045 * u, bone=B["neck"]))
        P = np.array(P)
        if head:
            H = FACE.parts(s.face, B["head"], fine); H[:, 0:3] = H[:, 0:3] * s.hs + s.hc; H[:, 3:6] = H[:, 3:6] * s.hs + s.hc; H[:, 12:19] *= s.hs; P = np.concatenate([P[P[:, 19] == 0], H, P[P[:, 19] > 0]])
        G = np.zeros((20, 5)); G[:, 0] = .02 * u
        for i, S in ((1, "R"), (2, "L")):
            G[i] = (.045 * u, *(J["arm" + S] - (0, 0, .02 * u)), .13 * u); G[i + 2] = (.05 * u, *J["thigh" + S], .22 * u)
            for j in range(5):
                k = 5 + (i - 1) * 5 + j; G[k] = ((.0075 if j else .016) * s.hand, *J[f"f{j}a{S}"], (.030 if j else .042) * s.hand)
        return P[np.argsort(P[:, 19], kind="stable")], G

    def handparts(s, P, S, q, mode):
        h = s.hand; B = IX; b = B["hand" + S]; old = min(1, max(0, (s.age - 55) / 30)); fk = 1 + .10 * max(0, s.fat) + .22 * s.child - .05 * s.fem; r = lambda *a, **k: P.append(rod(*a, **k)); up = s.inhand(S, (0, 0, 1)) - s.inhand(S, (0, 0, 0)); up /= np.linalg.norm(up); th = np.array([0, 1., 0]); d = np.cross(th, up); at = lambda *p: s.inhand(S, p)
        for i in range(1, 5):
            k = fingers(i)[0]; r(at(.004, k[1] * .50, .000), at(k[0] - .006, k[1], -.001), (.0125 * h * fk, .0135 * h * fk), (.0110 * h * fk, .0118 * h * fk), side=up, k=.013 * h, g=q, bone=b)
        P.append(ball(at(.034, .026, -.010), (.032 * h, .0150 * h * fk, .0145 * h * fk), k=.012 * h, g=q, bone=b, U=(at(1, .55, 0) - at(0, 0, 0)), V=th)); P.append(ball(at(.040, -.026, -.009), (.034 * h, .0125 * h * fk, .0125 * h * fk), k=.012 * h, g=q, bone=b, U=d, V=th)); P.append(ball(at(.050, 0, -.0015), (.040 * h, .030 * h, .0105 * h), k=.012 * h, g=q, bone=b, U=d, V=th))
        for i in range(5):
            J3 = [at(*p) for p in fingers(i)]; rr = [(.0128, .0112), (.0102, .0098), (.0098, .0078)] if i == 0 else [(.0098, .0088), (.0088, .0078), (.0078, .0066)]; f = (1 if i in (0, 2) else .97 if i in (1, 3) else .86) * fk * h; gg = 5 + (0 if S == "R" else 5) + i
            for j in range(3):
                bb = B[f"f{i}{'abc'[j]}{S}"]; r(J3[j], J3[j + 1], (rr[j][0] * f, rr[j][0] * f * .97), (rr[j][1] * f, rr[j][1] * f * .92), side=up, k=.0035 * h, g=gg, bone=bb)
                if j:
                    P.append(ball(J3[j] + up * .0018 * h, ((rr[j][0] + .0010 + .0008 * old) * f, (rr[j][0] + .0006) * f, (rr[j][0] + .0002) * f), k=.003 * h, g=gg, bone=B[f"f{i}{'abc'[j - 1]}{S}"], U=th, V=(J3[2] - J3[1])))
                m = (J3[j] + J3[j + 1]) / 2 - up * .0022 * h; P.append(ball(m, (rr[j][1] * f * .95, np.linalg.norm(J3[j + 1] - J3[j]) * .42, rr[j][1] * f * .88), k=.003 * h, g=gg, bone=bb, U=th, V=(J3[j + 1] - J3[j])))
            if i:
                P.append(ball(J3[0] + up * .0045 * h - d * .002 * h, (.0085 * h, .0100 * h, .0072 * h), k=.006 * h, g=q, bone=b, U=th, V=d))                          # knuckle
                if mode == "full":
                    r(at(.012, fingers(i)[0][1] * .55, .0105), J3[0] + up * .0075 * h, (.0016 * h, .0016 * h), side=up, k=.0045 * h, g=q, bone=b)                 # tendon

    def footparts(s, P, S, q):
        x = 1 if S == "R" else -1; an, to = s.J["foot" + S], s.J["toe" + S]; f = s.fl / .262; b, t = IX["foot" + S], IX["toe" + S]; fk = 1 + .2 * s.child + .05 * s.fat; z0 = 0.0; at = lambda a, w, z: np.array([an[0] + x * w * f + (to[0] - an[0]) * max(0, a) / (.139), an[1] + a * f, z0 + z * f]); add = lambda q: P.append(q)
        add(ball(at(-.030, 0, .031), (.0285 * f * fk, .034 * f, .031 * f), k=.02 * f, g=q, bone=b)); add(rod(at(-.010, .000, .050), at(.050, -.004, .040), (.027 * f * fk, .030 * f), (.031 * f * fk, .026 * f), side=(0, 0, 1), k=.02 * f, g=q, bone=b)); add(rod(at(.050, -.004, .038), at(.120, -.002, .021), (.032 * f * fk, .025 * f), (.037 * f * fk, .017 * f), side=(0, 0, 1), k=.02 * f, g=q, bone=b)); add(rod(at(-.02, .016, .018), at(.110, .028, .015), (.014 * f * fk, .017 * f), (.015 * f * fk, .014 * f), side=(0, 0, 1), k=.02 * f, g=q, bone=b)); add(ball(at(.128, -.026, .018), (.0165 * f * fk, .022 * f, .0165 * f), k=.012 * f, g=q, bone=b))
        for i in range(5):
            w = [-.0285, -.0085, .0065, .0200, .0315][i]; a0 = [.139, .143, .139, .131, .120][i]; L = [.047, .044, .039, .033, .027][i]; r = [.0125, .0085, .0080, .0076, .0074][i] * fk
            add(rod(at(a0 - .012, w * 1.0, .0155), at(a0 + L * .5, w * 1.05, .0150 + (.002 if i else 0)), (r * f, r * f), side=(0, 0, 1), k=.004 * f, g=q, bone=t)); add(rod(at(a0 + L * .5, w * 1.05, .0150 + (.002 if i else 0)), at(a0 + L - r, w * 1.06, .0105), (r * f, r * f * .95), (r * f * 1.02, r * f * .85), side=(0, 0, 1), k=.004 * f, g=q, bone=t))


def fingers(i):
    """Four joints of finger i in hand space (0 = thumb, 4 = little finger)."""
    if i == 0:
        return [(.022, .024, -.007), (.058, .049, -.016), (.087, .066, -.021), (.112, .078, -.024)]
    k = [(.088, .0300, 0), (.092, .0100, .0015), (.0865, -.0100, .0005), (.0775, -.0285, -.002)][i - 1]; L = [(.0410, .0250, .0215), (.0455, .0285, .0220), (.0420, .0265, .0220), (.0325, .0190, .0195)][i - 1]; sp = [.10, .02, -.06, -.15][i - 1]; out = [k]; drop = [.10, .20, .28]
    for j in range(3):
        p = out[-1]; out.append((p[0] + L[j] * math.cos(sp) * math.cos(drop[j]), p[1] + L[j] * math.sin(sp), p[2] - L[j] * math.sin(drop[j])))
    return out


# ---------------------------------------------------------------- poses
def frame(d, n):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); n = np.asarray(n, float); n = n - d * (n @ d); n = n / np.linalg.norm(n); return np.stack([d, n, np.cross(d, n)], 1)


def two(o, target, l1, l2, pole):
    """Two bones from o to target, bending towards pole. Returns the middle joint and the end."""
    v = target - o; D = np.linalg.norm(v); v = v / D; D = min(D, (l1 + l2) * .9985); D = max(D, abs(l1 - l2) * 1.02); a = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(0, l1 * l1 - a * a)); p = np.asarray(pole, float); p = p - v * (p @ v); p /= np.linalg.norm(p) + 1e-9; return o + v * a + p * h, o + v * D


def about(R, j, base=None):
    """4x4: turn by R about the point j, then base."""
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = j - R @ j; return M if base is None else base @ M


def twist_of(R, axis):
    """Angle in degrees of R's turn about axis."""
    tr = np.trace(R); q = np.empty(4); q[0] = math.sqrt(max(1e-9, 1 + tr)) / 2; q[1:] = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * q[0]); a = math.degrees(2 * math.atan2(q[1:] @ axis, q[0])); return (a + 180) % 360 - 180


def solve(P, pose):
    """pose (person space; metres for a 1.74 m grown-up, scaled here): 
    hips=(x, y, z) of the hip bone's joint, tilt=(forward, side, turn) degrees, spine=(forward, side, turn), neck=(..), head=(..), shrug=(right, left) up, reach=(right, left) forward degrees
    footR/L = ankle place, kneeR/L = where the knee points, toeR/L = toe direction, soleR/L = up out of the foot; handR/L = wrist place (from the chest if chest=True), elbowR/L, fingersR/L = direction, palmR/L = direction the palm faces, curlR/L = 5 numbers 0 to 1, spreadR/L.
    Places given with abs=True are metres as they are. Returns {bone: 4x4 from rest to pose}."""
    J, M = P.J, {}; g = lambda k, d=None: pose.get(k, d); sc = P.u; lc = P.leg if g("legscale", True) else 1.0; ac = P.al; X, Y, Zz = np.eye(3)
    def eul(a):
        return rot(Zz, -a[2]) @ rot(Y, a[1]) @ rot(X, -a[0])            # forward bend, lean to the right, turn to the right
    t = np.asarray(g("hips", (0, 0, .95)), float) * (1 if g("abs") else sc); R = eul(g("tilt", (0, 0, 0))); H = np.eye(4); H[:3, :3] = R; H[:3, 3] = t - R @ J["hips"]; M["hips"] = H
    b = np.array(g("spine", (0, 0, 0)), float); st = P.stoop; M["spine"] = about(eul(b * .34), J["spine"], M["hips"]); M["spine2"] = about(eul(b * .36 + (st * .45, 0, 0)), J["spine2"], M["spine"]); M["chest"] = about(eul(b * .30 + (st * .55, 0, 0)), J["chest"], M["spine2"])
    n = np.array(g("neck", (0, 0, 0)), float); M["neck"] = about(eul(n + (st * .15, 0, 0)), J["neck"], M["chest"])
    if g("look") is not None:                                                                                              # head by direction in person space: (yaw right, pitch up, roll)
        y, p, r = g("look"); Rh = rot(Zz, -y) @ rot(X, p) @ rot(Y, r); j = M["neck"][:3, :3] @ J["head"] + M["neck"][:3, 3]; h = np.eye(4); h[:3, :3] = Rh; h[:3, 3] = j - Rh @ J["head"]; M["head"] = h
        q = M["chest"][:3, :3].T @ Rh; mid = halfway(q); Rn = M["chest"][:3, :3] @ mid; j = M["chest"][:3, :3] @ J["neck"] + M["chest"][:3, 3]; h = np.eye(4); h[:3, :3] = Rn; h[:3, 3] = j - Rn @ J["neck"]; M["neck"] = h; j = Rn @ J["head"] + h[:3, 3]; M["head"][:3, 3] = j - Rh @ J["head"]
    else:
        M["head"] = about(eul(g("head", (-st * .8, 0, 0))), J["head"], M["neck"])
    M["jaw"] = about(rot(X, -g("jaw", 0)), J["jaw"], M["head"]); put = lambda B, j: B[:3, :3] @ j + B[:3, 3]
    for S, x, i in (("R", 1, 0), ("L", -1, 1)):
        # leg
        o = put(M["hips"], J["thigh" + S]); l1, l2 = np.linalg.norm(J["shank" + S] - J["thigh" + S]), np.linalg.norm(J["foot" + S] - J["shank" + S]); tar = np.asarray(g("foot" + S, (x * .10, -.012, .075)), float) * (1 if g("abs") else lc); k, e = two(o, tar, l1, l2, g("knee" + S, (x * .15, 1, 0)))
        d0 = (J["shank" + S] - J["thigh" + S]) / l1; d1 = (J["foot" + S] - J["shank" + S]) / l2; a = -np.cross(k - o, e - k); a0 = np.array([1., 0, 0])
        if np.linalg.norm(a) < 1e-3 * l1 * l2:
            a = np.cross(np.asarray(g("knee" + S, (x * .15, 1, 0)), float), -(k - o)) * -1; a = np.cross(k - o, g("knee" + S, (x * .15, 1, 0))) 
        F = lambda d, h: frame(d, h); Rt = F(k - o, a) @ F(d0, a0).T; M["thigh" + S] = np.eye(4); M["thigh" + S][:3, :3] = Rt; M["thigh" + S][:3, 3] = o - Rt @ J["thigh" + S]; Rs = F(e - k, a) @ F(d1, a0).T; M["shank" + S] = np.eye(4); M["shank" + S][:3, :3] = Rs; M["shank" + S][:3, 3] = k - Rs @ J["shank" + S]
        t0 = J["toe" + S] - J["foot" + S]; t0 = t0 * (1, 1, 0); td = g("toe" + S)
        Rf = Rs if td is None else frame(td, g("sole" + S, (0, 0, 1))) @ frame(t0, (0, 0, 1)).T; Rf = Rf if td is not None else Rs @ rot(X, -g("ankle" + S, 0)); M["foot" + S] = np.eye(4); M["foot" + S][:3, :3] = Rf; M["foot" + S][:3, 3] = e - Rf @ J["foot" + S]; M["toe" + S] = about(rot(X, g("toes" + S, 0)), J["toe" + S], M["foot" + S])
        # arm
        up, fw = g("shrug", (0, 0))[i], g("reach", (0, 0))[i]; M["clav" + S] = about(rot(Y, -x * up) @ rot(Zz, x * fw), J["clav" + S], M["chest"]); o = put(M["clav" + S], J["arm" + S]); l1, l2 = np.linalg.norm(J["fore" + S] - J["arm" + S]), np.linalg.norm(J["hand" + S] - J["fore" + S])
        w = g("hand" + S)
        w = o + np.array([x * .10, .03, -.53]) * ac if w is None else put(M["chest"], P.hc * 0 + np.asarray(w, float) * ac + (0, 0, J["chest"][2])) if g("chest" + S) else np.asarray(w, float) * (1 if g("abs") else sc)
        if g("arm" + S) is not None:                                                                                      # folk: by direction from the shoulder: degrees up from hanging, degrees forward, how far stretched
            q_, f_, r_ = g("arm" + S); q_, f_ = math.radians(q_), math.radians(f_); w = o + np.array([x * math.sin(q_) * math.cos(f_), math.sin(q_) * math.sin(f_), -math.cos(q_)]) * (l1 + l2) * r_
        if g("at" + S) is not None:                                                                                       # folk: a place in metres as it is
            w = np.asarray(g("at" + S), float)
        e, w = two(o, w, l1, l2, g("elbow" + S, (x * .5, -1, -.3))); d0 = J["fore" + S] - J["arm" + S]; d0 = d0 / l1; a0 = np.cross(d0, Y); a = np.cross(e - o, w - e)
        if np.linalg.norm(a) < 1e-3 * l1 * l2:
            a = np.cross(np.asarray(g("elbow" + S, (x * .5, -1, -.3)), float), e - o)
        Ra = frame(e - o, a) @ frame(d0, a0).T; M["arm" + S] = np.eye(4); M["arm" + S][:3, :3] = Ra; M["arm" + S][:3, 3] = o - Ra @ J["arm" + S]; Rf = frame(w - e, a) @ frame(d0, a0).T; M["fore" + S] = np.eye(4); M["fore" + S][:3, :3] = Rf; M["fore" + S][:3, 3] = e - Rf @ J["fore" + S]
        fd = g("fingers" + S); pal = np.array([-x * math.sin(math.radians(40)), 0, -math.cos(math.radians(40))])
        if fd is None:
            fd = (w - e) / l2 + np.array([0, 0, -.15])
        pd = g("palm" + S); Rh = frame(fd, pd if pd is not None else Rf @ pal) @ frame(d0, pal).T; tw = twist_of(Rf.T @ Rh, d0); M["twist" + S] = about(rot(d0, tw * .62), J["fore" + S], M["fore" + S]); M["hand" + S] = np.eye(4); M["hand" + S][:3, :3] = Rh; M["hand" + S][:3, 3] = w - Rh @ J["hand" + S]; M["_twist" + S] = tw
        c = g("curl" + S, (.15, .18, .2, .24, .28)); c = (c,) * 5 if np.isscalar(c) else c; sp = g("spread" + S, 0.); hinge = np.array([0, 1., 0])                 # fingers bend about the thumb-side axis
        for f in range(5):
            if f == 0:
                ax = np.array([d0[0] * .35, .55, 0]) * 1.0 + pal * -.75; ax = ax / np.linalg.norm(ax); q = [c[0] * 32, c[0] * 45, c[0] * 60]
                ax2 = np.cross(P.J["f0c" + S] - P.J["f0b" + S], pal); ax2 = ax2 / np.linalg.norm(ax2) * x; RR = [rot(ax * x, q[0] * 1.0), rot(ax2 * x, q[1]), rot(ax2 * x, q[2])]
            else:
                q = [c[f] * 78, c[f] * 98, c[f] * 62]; s0 = sp * [0, 9, 2, -5, -13][f]; RR = [rot(pal * x, -s0) @ rot(hinge * x, q[0]), rot(hinge * x, q[1]), rot(hinge * x, q[2])]
            base = M["hand" + S]
            for j in range(3):
                b = f"f{f}{'abc'[j]}{S}"; base = about(RR[j], J[b], base); M[b] = base
    return M


def halfway(R):
    c = (np.trace(R) - 1) / 2; a = math.degrees(math.acos(max(-1, min(1, c)))); v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); n = np.linalg.norm(v); return np.eye(3) if n < 1e-6 else rot(v / n, a * .5)


def matrices(M):
    return np.stack([M[b] for b in BONES])


def pose_parts(P, G, W):
    """Moves the parts (rest) with the bones. W: (bones, 4, 4)."""
    Q = P.copy(); a, b = P[:, 21].astype(int), P[:, 22].astype(int); Ra, Rb = W[a], W[b]; Q[:, 0:3] = np.einsum("nij,nj->ni", Ra[:, :3, :3], P[:, 0:3]) + Ra[:, :3, 3]; Q[:, 3:6] = np.einsum("nij,nj->ni", Rb[:, :3, :3], P[:, 3:6]) + Rb[:, :3, 3]
    U = np.einsum("nij,nj->ni", Ra[:, :3, :3], P[:, 6:9]); V = np.einsum("nij,nj->ni", Ra[:, :3, :3], P[:, 9:12]); ax = Q[:, 3:6] - Q[:, 0:3]; L = np.linalg.norm(ax, axis=1); rodlike = L > 1e-6; ax = ax / np.maximum(L, 1e-9)[:, None]
    par = np.abs((np.cross(P[:, 6:9], P[:, 9:12]) * (P[:, 3:6] - P[:, 0:3])).sum(1)) > .5 * np.linalg.norm(P[:, 3:6] - P[:, 0:3], axis=1); fix = rodlike & par
    V[fix] -= ax[fix] * (V[fix] * ax[fix]).sum(1)[:, None]; V /= np.linalg.norm(V, axis=1, keepdims=True); U = np.where(fix[:, None], np.cross(V, ax), U - V * (U * V).sum(1)[:, None]); s = np.sign((U * np.einsum("nij,nj->ni", Ra[:, :3, :3], P[:, 6:9])).sum(1)); U *= np.where(s == 0, 1, s)[:, None]; U /= np.linalg.norm(U, axis=1, keepdims=True); Q[:, 6:9], Q[:, 9:12] = U, V
    H = G.copy(); own = {1: "armR", 2: "armL", 3: "thighR", 4: "thighL"}; own.update({5 + j: f"handR" for j in range(5)}); own.update({10 + j: "handL" for j in range(5)})
    for g, b in own.items():
        m = W[IX[b]]; H[g, 1:4] = m[:3, :3] @ G[g, 1:4] + m[:3, 3]
    return Q, H
