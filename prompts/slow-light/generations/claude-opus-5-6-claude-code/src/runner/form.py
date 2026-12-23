"""The runner with an anatomy anyone can read (ANATOMY.md, 22 December): head, neck, one spine, two pairs of legs, tail. Built for speed, a cousin of our own face.
The body is described once in its standing pose; every shape hangs on a bone, so Body(pose).sculpt() gives it in any pose. System Python, metres. Own frame: faces +y, x to its right, z up, ground at 0.

    python3 runner/form.py [voxel=.009] [out=look/design/R.jpg]        the four-picture sheet"""
import json, math, multiprocessing as mp, os, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE)); from sculpt import Sculpt, V3, unit, smooth, lerp, spline
import gait; from gait import X, rx, mat, bone, down, FW, UPW, EYES, H, CHEST, OFF, FRONT, HIND, along, skeleton, side, STAND, KNUCKLE
from scipy.interpolate import CubicSpline
TOES = dict(f=((-.043, -30, .165, -.008), (-.0170, -8, .280, .006), (.0170, 8, .280, .006), (.043, 30, .165, -.008)), h=((-.043, -27, .165, -.008), (-.0170, -7, .285, .006), (.0170, 7, .285, .006), (.043, 27, .165, -.008)))          # sideways, degrees, length, ahead
NECK = np.array([(.54, 1.235, .124, .252), (.72, 1.300, .107, .198), (.90, 1.362, .090, .155), (1.08, 1.432, .078, .127), (1.26, 1.505, .070, .107), (1.40, 1.562, .066, .096), (1.48, 1.592, .066, .092)])          # y, middle, half width, half height
LEGS = gait.FEET; RUN = .205                                          # the stretched flight, seconds into the stride
# ------------------------------------------------ flesh
class Body:
    N0 = {l: (lambda D, q: [(D[b] @ np.array([q * x, y, z, 1]))[:3] for b, x, y, z in (("up" + l, .170, -.385, .835), ("lo" + l, .150, -.480, .755))])(gait.standing()["M"], side(l)) for l in ("hR", "hL")}
    REST = None                                                       # muscle lengths in the standing pose, so that they swell when they shorten
    def __init__(s, m=None):
        """m: nothing (standing), a moment of the gait, or a pose in angles."""
        if m is None: m = gait.standing()
        elif "M" not in m: D, J = skeleton(m); m = dict(M=D, J=J)
        s.D, s.J = m["M"], m["J"]
    def M(s, b): return s.D[b] if isinstance(b, str) else sum(s.D[n] * w for n, w in b)
    def R(s, b): u, _, v = np.linalg.svd(s.M(b)[:3, :3]); return u @ v
    def belly(s, A, C, a0, c0, m0, b):
        """Middle of a muscle between its two ends: as far out as in the standing pose, less when the ends come together, so it never doubles back."""
        a0, c0, m0 = (np.asarray(q, float) for q in (a0, c0, m0)); o = m0 - (a0 + c0) / 2; k = np.linalg.norm(C - A) / np.linalg.norm(c0 - a0); return (A + C) / 2 + s.R(b) @ o * min(max(k, .35), 1.1)
    def at(s, b, p): M = s.M(b); return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
    def vec(s, b, v): return unit(s.M(b)[:3, :3] @ np.asarray(v, float))
    def sp(s, x, y, z): return s.at(along(y), (x, y, z))
    def sculpt(s):
        S = Sculpt(); put, mus, lens = S._put, S.muscle, []; S._put = lambda op, segs, k, seam=0.0, seamw=.05, pad=0.0: put(op, segs, k * 1.25, seam * .45, seamw * 1.2, pad)          # one skin over all of it: soft joints, less than half the depth between the muscles
        def muscle(P, r, **k): n = len(lens); L = float(np.linalg.norm(np.diff(spline(np.array(P, float), 24), axis=0), axis=1).sum()); lens.append(L); return mus(P, r, rest=Body.REST[n] if Body.REST else None, **k)
        S.muscle = muscle; s.trunk(S); s.neck(S)
        for l in LEGS: (s.front if l[0] == "f" else s.hind)(S, l)
        S._put, S.muscle = put, mus; s.lens = lens; s.lines(S); s.head(S); [S.ball(s.hub(q), (.024, .036, .036), None, k=.018) for q in (1, -1)]; s.face(S); return S
    def trunk(s, S):
        sp = s.sp; st = np.array([(-.78, 1.103, .070, .085), (-.64, 1.121, .104, .122), (-.46, 1.152, .108, .138), (-.28, 1.182, .106, .156), (-.10, 1.192, .122, .206), (.10, 1.176, .150, .275), (.30, 1.170, .165, .312), (.48, 1.183, .156, .300), (.62, 1.222, .130, .255), (.76, 1.300, .106, .198)])
        S.tube([sp(0, y, c) for y, c, _, _ in st], st[:, 2], st[:, 3], X, k=.05, n=34, p=2.1)
        S.tube([sp(0, .72, 1.080), sp(0, .58, .930), sp(0, .38, .868), sp(0, .17, .895), sp(0, -.06, .975)], [.040, .055, .052, .044, .032], [.05, .05, .042, .040, .030], X, k=.07, n=14)          # breastbone
        S.tube([sp(0, y, z) for y, z in ((.54, 1.476), (.30, 1.466), (.06, 1.426), (-.20, 1.358), (-.44, 1.280), (-.62, 1.223), (-.82, 1.145))], [.022, .024, .020, .020, .022, .022, .018], [.026, .026, .024, .022, .022, .022, .018], X, k=.04, n=20)          # line of the spine
        for q in (1, -1): S.tube([sp(q * .054, y, z) for y, z in ((.36, 1.438), (.10, 1.394), (-.14, 1.334), (-.36, 1.266), (-.56, 1.198), (-.80, 1.111))], [.040, .044, .046, .046, .042, .028], [.034, .036, .038, .036, .034, .026], X, k=.045, n=16)          # long muscles beside it, a furrow between
        P = [sp(0, y, z) for y, z in ((-.62, 1.131), (-.80, 1.095), (-1.00, 1.043), (-1.20, .998), (-1.40, .971), (-1.58, .965), (-1.70, .971))]; S.tube(P, [.084, .058, .038, .027, .019, .011, .005], [.108, .098, .092, .088, .076, .050, .014], X, k=.05, n=28)          # tail: short, flat and deep, a rudder for turning
    def neck(s, S):
        sp = s.sp; st = NECK; S.tube([sp(0, y, c) for y, c, _, _ in st], st[:, 2], st[:, 3], X, k=.06, n=24)
        S.tube([sp(0, .42, 1.466), sp(0, .64, 1.482), sp(0, .88, 1.502), sp(0, 1.12, 1.556), sp(0, 1.30, 1.612), sp(0, 1.44, 1.662)], [.026, .030, .028, .024, .022, .020], [.036, .034, .028, .025, .022, .020], X, k=.04, n=14)           # crest from the withers to the skull
        S.tube([sp(0, 1.490, 1.500), sp(0, 1.28, 1.405), sp(0, 1.06, 1.292), sp(0, .84, 1.148), sp(0, .69, 1.030)], [.028, .031, .035, .040, .040], None, X, k=.045, n=14)           # windpipe
        for q in (1, -1): S.muscle([sp(q * .054, 1.45, 1.566), sp(q * .086, 1.16, 1.400), sp(q * .120, .86, 1.235), s.at([("cf", .5), ("up" + ("fR" if q > 0 else "fL"), .5)], (q * .150, .60, 1.000))], .062, end=(.022, .032), flat=1.5, side=V3(0, .5, .86), k=.035, seam=.006, seamw=.016)          # strap from skull to upper arm
    def leg_name(s, l): return side(l)
    def front(s, S, l):
        q = s.leg_name(l); at = s.at; sc, u, lo, mt = "sc" + l, "up" + l, "lo" + l, "mt" + l; P = lambda x, y, z: V3(q * x, y, z); ax = P(.150, .60, 1.06) - P(.066, .335, 1.375); ac = s.vec(sc, np.cross(unit(ax), X)); SX = s.vec(u, X); A = [(sc, .5), (u, .5)]; E = [(u, .5), (lo, .5)]; Wr = [(lo, .5), (mt, .5)]
        with S.group(k=.045):
            S.tube([at(sc, P(.066, .335, 1.360)), at(sc, P(.088, .415, 1.290)), at(sc, P(.126, .525, 1.165)), at(sc, P(.150, .595, 1.065))], [.066, .078, .062, .050], [.016, .024, .034, .046], ac, k=.05, n=12, cap=.8)          # shoulder blade, under the skin
            S.tube([at(sc, P(.106, .355, 1.345)), at(sc, P(.140, .445, 1.255)), at(sc, P(.168, .560, 1.115))], [.008, .012, .013], None, X, k=.026, n=8)                                                                    # only its ridge shows
            S.muscle([at(sc, P(.092, .300, 1.330)), at(sc, P(.142, .405, 1.210)), at(A, P(.168, .575, 1.050))], .056, end=(.022, .026), flat=1.5, side=ac, k=.03, seam=.006, seamw=.014); S.muscle([at(sc, P(.080, .440, 1.360)), at(sc, P(.126, .545, 1.225)), at(A, P(.156, .625, 1.065))], .048, end=(.020, .026), flat=1.4, side=ac, k=.03, seam=.006, seamw=.014)
            S.ball(at([("cf", .5), (u, .5)], P(.118, .47, 1.02)), (.058, .125, .120), s.R([("cf", .5), (u, .5)]), k=.05)                                                                                            # no gap between arm and ribs
            S.tube([at(A, P(.150, .60, 1.06)), at(u, P(.162, .48, .93)), at(E, P(.172, .372, .805))], [.054, .046, .040], [.060, .050, .044], SX, k=.03, n=8)                                                                   # upper arm
            S.muscle([at(sc, P(.105, .275, 1.275)), at([(sc, .5), (u, .5)], P(.168, .345, 1.040)), at(u, P(.176, .318, .845))], .080, end=(.034, .020), flat=1.0, side=SX, k=.025, seam=.008, seamw=.018, peak=.45); S.muscle([at(A, P(.172, .545, 1.045)), at(u, P(.196, .425, .945)), at(u, P(.178, .328, .838))], .050, end=(.024, .016), flat=1.0, side=SX, k=.02, seam=.006, seamw=.014)          # triceps
            S.muscle([at(A, P(.152, .640, 1.075)), at(u, P(.166, .548, .930)), at(lo, P(.170, .405, .750))], .046, end=(.028, .014), side=SX, k=.025, seam=.006, seamw=.014)                                               # front of the arm
        S.muscle([at("cf", P(.030, .620, .960)), at("cf", P(.098, .560, .905)), at(u, P(.152, .450, .860))], .056, end=(.036, .022), k=.04); S.muscle([at("cf", P(.108, .02, 1.180)), at("cf", P(.158, .200, 1.090)), at(u, P(.158, .415, .960))], .060, end=(.030, .024), flat=2.2, side=V3(0, .35, .93), k=.04)          # chest and back to the arm
        with S.group(k=.03):
            S.tube([at(E, P(.172, .365, .800)), at(lo, P(.168, .390, .660)), at(lo, P(.157, .430, .490)), at(Wr, P(.150, .455, .375))], [.038, .034, .026, .029], [.044, .038, .028, .031], SX, k=.02, n=10); S.ball(at(u, P(.174, .318, .838)), (.022, .030, .036), s.R(u), k=.02)          # forearm, point of the elbow
            S.muscle([at(E, P(.182, .402, .806)), at(lo, P(.182, .438, .670)), at(lo, P(.158, .468, .440))], .037, end=(.018, .010), side=SX, k=.016, seam=.005, seamw=.012, peak=.36); S.muscle([at(E, P(.170, .335, .802)), at(lo, P(.166, .345, .665)), at(lo, P(.150, .418, .425))], .036, end=(.020, .010), side=SX, k=.016, seam=.005, seamw=.012, peak=.34)
            S.ball(at(Wr, P(.150, .458, .372)), (.031, .034, .034), s.R(Wr), k=.016); S.ball(at(Wr, P(.150, .412, .392)), (.016, .020, .022), s.R(Wr), k=.014)
            s.foot(S, l, FRONT, .30, (.150, .430, .360))
    def foot(s, S, l, G, L3, back):
        """The long foot bone, the tendon behind it, and the plan of our own hand: two long toes in the middle, a shorter one on each side."""
        q = s.leg_name(l); at = s.at; mt, to = "mt" + l, "to" + l; c, d = V3(*G["c"]) * (q, 1, 1), V3(*G["d"]) * (q, 1, 1); SX = s.vec(mt, X); B = [(mt, .5), (to, .5)]; t = V3(*back) * (q, 1, 1)
        S.tube([at(mt, c), at(mt, lerp(c, d, .30)), at(mt, lerp(c, d, .72)), at(B, d)], [.029, .023, .024, .034], [.030, .023, .022, .026], SX, k=.016, n=9); S.tube([at(mt, t), at(mt, lerp(t, d + V3(0, -.030, .02), .5)), at(B, d + V3(0, -.030, .006))], [.011, .0095, .014], None, SX, k=.013, n=8)
        S.ball(at(B, d + V3(0, -.004, -.034)), (.040, .046, .030), s.R(B), k=.016)
        for x0, ang, L, y0 in TOES[l[0]]:
            a = math.radians(ang); f = V3(math.sin(a), math.cos(a), 0); o = d * (1, 1, 0) + V3(x0, y0, 0); pt = lambda k, z: (lambda p: at(to if p[1] - d[1] < KNUCKLE - .02 else "tp" + l if p[1] - d[1] > KNUCKLE + .02 else [(to, .5), ("tp" + l, .5)], p))(o + f * L * k + V3(0, 0, z)); r = 1.0 if L > .2 else .86
            S.tube([at(B, o + V3(0, -.012, d[2] - .008)), pt(.20, .078), pt(.42, .066), pt(.66, .036), pt(.84, .018), pt(.92, .015)], np.array([.0185, .0175, .0170, .0150, .0140, .0120]) * r, np.array([.0195, .0180, .0170, .0150, .0140, .0115]) * r, s.vec(to, X), k=.007, n=16)
            for k, z in ((.36, .071), (.68, .035)): S.ball(pt(k, z), (.0195 * r, .021 * r, .0178 * r), s.R(to), k=.007)
            S.tube([pt(.88, .020), pt(.97, .015), pt(1.05, .005)], np.array([.0112, .0092, .0042]) * r, None, X, k=.003, n=5)
    def hind(s, S, l):
        q = s.leg_name(l); at = s.at; u, lo, mt = "up" + l, "lo" + l, "mt" + l; P = lambda x, y, z: V3(q * x, y, z); SX = s.vec(u, X); K = [(u, .5), (lo, .5)]; Hl = [(lo, .5), (mt, .5)]; HP = [("pf", .5), (u, .5)]; LX = s.vec(lo, X)
        S.ball(at("pf", P(.080, -.425, 1.368)), (.026, .042, .030), None, k=.035); S.ball(at(HP, P(.082, -.575, 1.170)), (.066, .165, .150), s.R(HP), k=.06)                                                                         # hip bone and sit bone
        with S.group(k=.05):
            S.tube([at(HP, P(.105, -.56, 1.20)), at(u, P(.132, -.43, 1.04)), at(K, P(.166, -.305, .876))], [.084, .076, .048], [.160, .132, .060], SX, k=.03, n=8)
            S.muscle([at("pf", P(.066, -.440, 1.335)), at(HP, P(.134, -.555, 1.265)), at(u, P(.140, -.560, 1.115))], .074, end=(.030, .034), flat=1.4, side=V3(0, .9, .4), k=.03, seam=.008, seamw=.020)                           # rump
            S.muscle([at("pf", P(.092, -.420, 1.310)), at(u, P(.150, -.318, 1.080)), at(K, P(.170, -.280, .900))], .080, end=(.034, .022), flat=1.0, side=SX, k=.03, seam=.008, seamw=.020, peak=.42)                                    # front of the thigh
            Z = V3(*OFF["h"]); T1, T2, C1, C2 = V3(q * .030, -.98, 1.043), V3(q * .036, -.830, 1.063), at(K, P(.170, -.385, .835)), at(lo, P(.150, -.480, .755)); N = Body.N0[l]; A1, A2 = s.sp(*T1), s.sp(*T2)
            S.muscle([A1, s.belly(A1, C1, T1, N[0], P(.124, -.715, 1.075) + Z, [("pf", .5), (u, .5)]), C1], .090, end=(.026, .020), flat=1.25, side=V3(0, .5, .87), k=.03, seam=.008, seamw=.020, peak=.42); S.muscle([A2, s.belly(A2, C2, T2, N[1], P(.112, -.660, .985) + Z, [("pf", .5), (u, .5)]), C2], .056, end=(.032, .014), flat=1.1, side=V3(0, .5, .87), k=.03, seam=.007, seamw=.018, peak=.40)          # back of the thigh, driven from the tail
            B1, B2 = (A1 + at(HP, P(.105, -.56, 1.20))) / 2, at(u, P(.132, -.43, 1.04)); S.tube([(A1 * .45 + at(HP, P(.100, -.575, 1.17)) * .55), (s.belly(A1, C1, T1, N[0], P(.110, -.690, 1.070) + Z, [("pf", .5), (u, .5)]) + B2) / 2, at(K, P(.166, -.335, .900))], [.052, .058, .040], [.120, .105, .050], SX, k=.05, n=8)
            S.ball(at(K, P(.170, -.272, .880)), (.030, .026, .038), s.R(K), k=.02)
        S.tube([s.sp(q * .078, -.20, 1.105), at([("pf", .30), (u, .70)], P(.120, -.262, 1.090)), at(K, P(.158, -.290, .945))], [.020, .024, .018], [.075, .062, .036], SX, k=.05, n=8)                                                        # fold from the knee to the flank
        with S.group(k=.03):
            S.tube([at(K, P(.168, -.305, .866)), at(lo, P(.160, -.430, .765)), at(lo, P(.146, -.640, .605)), at(Hl, P(.135, -.785, .492))], [.040, .034, .026, .027], [.046, .038, .026, .030], LX, k=.02, n=10)                       # shin
            S.muscle([at(K, P(.166, -.365, .880)), at(lo, P(.166, -.520, .770)), at(lo, P(.142, -.735, .580))], .056, end=(.026, .012), side=LX, k=.02, seam=.007, seamw=.016, peak=.34); S.muscle([at(K, P(.176, -.300, .850)), at(lo, P(.172, -.405, .725)), at(lo, P(.142, -.660, .560))], .034, end=(.018, .010), side=LX, k=.016, seam=.005, seamw=.012, peak=.32)
            S.tube([at(lo, P(.146, -.655, .665)), at(lo, P(.138, -.775, .565)), at(Hl, P(.135, -.832, .522))], [.013, .011, .014], None, LX, k=.014, n=7); S.tube([at(lo, P(.146, -.645, .640)), at(lo, P(.140, -.735, .565)), at(Hl, P(.135, -.808, .507))], [.011, .0105, .014], [.036, .036, .028], LX, k=.016, n=8); S.ball(at(Hl, P(.135, -.822, .512)), (.021, .026, .030), s.R(Hl), k=.018); S.ball(at(Hl, P(.135, -.786, .488)), (.029, .032, .032), s.R(Hl), k=.016)          # string of the heel, heel
            s.foot(S, l, HIND, .44, (.135, -.822, .490))
    def lines(s, S):
        """Ribs and folds, drawn on the finished skin."""
        for q in (1, -1):
            for i in range(8): y0 = .215 - .062 * i; t = np.linspace(0, 1, 7); S.ridge([s.sp(q * .30, y0 - .075 * k ** 1.3, 1.360 - .020 * i - (.44 - .026 * i) * k) for k in t], .015, [0, .0045, .0055, .0055, .005, .003, 0], n=14)
            pass
    # ---- head
    def h(s, x, f, u): return s.at("head", H(x, f, u))
    def head(s, S):
        h = s.h; HX = X; hu = s.vec("head", UPW); hf = s.vec("head", FW); R = np.stack([X, hf, hu], 1)
        with S.group(k=.03):
            st = np.array([(-.175, .000, .050, .058), (-.110, .014, .070, .078), (-.035, .014, .072, .080), (.035, .000, .061, .068), (.110, -.014, .046, .052), (.200, -.022, .036, .041), (.300, -.026, .0295, .034), (.385, -.029, .0265, .029), (.440, -.032, .022, .023)]); S.tube([h(0, f, u) for f, u, _, _ in st], st[:, 2], st[:, 3], HX, k=.02, n=28, p=2.15)          # skull and muzzle in one line
            S.ball(h(0, -.075, .052), (.050, .085, .046), R, k=.04)                                                                                                                                                        # crown
            S.tube([h(0, -.085, -.050), h(0, .02, -.066), h(0, .15, -.069), h(0, .30, -.064), h(0, .400, -.061)], [.046, .040, .027, .021, .016], [.030, .026, .021, .017, .013], HX, k=.0035, n=16)          # lower jaw
            for q in (1, -1):
                S.ball(h(q * .046, -.045, -.034), (.026, .062, .046), R, k=.022); S.tube([h(q * .066, -.090, .000), h(q * .071, -.020, -.030), h(q * .055, .050, -.030), h(q * .040, .115, -.024)], [.012, .015, .013, .008], None, X, k=.022, n=10)          # jaw muscle, cheekbone
                S.tube([h(q * .030, .085, .026), h(q * .050, .045, .045), h(q * .068, .000, .050), h(q * .074, -.045, .036), h(q * .070, -.080, .016)], [.008, .016, .022, .019, .011], [.008, .016, .021, .018, .010], hu, k=.016, n=14)          # brow
                S.ball(h(q * .0245, .425, -.030), (.011, .020, .013), R, k=.010)                                                                                                                                     # wings of the nose
    def face(s, S):
        h = s.h; hu = s.vec("head", UPW); hf = s.vec("head", FW)
        for q in (1, -1):
            S.ball(s.eye(q), .0315, None, k=.004, op="cut"); n = s.eye_axis(q); a, b = unit(hf - (hf @ n) * n), unit(hu - (hu @ n) * n); c = s.eye(q); t = np.linspace(0, 2 * np.pi, 20, endpoint=False)
            ring = lambda R, up, lo, out, dz=0: [c + n * (out - .007 * math.cos(k) ** 2) + a * math.cos(k) * R + b * (math.sin(k) * (up if math.sin(k) > 0 else lo) + dz) for k in t]
            S.tube(ring(.0400, .0290, .0270, .0120, .002), .0085, None, n, k=.012, n=24, closed=True); S.tube(ring(.0335, .0165, .0165, .0205, .000), .0058, None, n, k=.007, n=24, closed=True)          # soft swelling round the eye, then the lid itself
            S.ridge([c + a * x_ + b * y_ + n * .03 for x_, y_ in ((.040, .012), (.020, .030), (-.006, .034), (-.032, .024), (-.050, .004))], .0045, [0, -.0035, -.0045, -.0035, 0], n=14); S.ridge([c + a * x_ + b * y_ + n * .03 for x_, y_ in ((.026, -.026), (.002, -.034), (-.024, -.030))], .0045, [0, -.003, 0], n=10)          # fold above, fold below
            S.ridge([h(q * .012, .462, -.022), h(q * .030, .440, -.018), h(q * .036, .415, -.024)], .0055, [-.006, -.013, -.004], n=10)                                                                          # nostril
            S.ridge([h(q * .06, .060, -.010), h(q * .06, .110, .000), h(q * .05, .170, .000)], .010, [0, -.004, 0], n=10)
    def eye_axis(s, q): return s.vec("head", X * q * .90 + FW * .36 + UPW * .10)
    def eye(s, q): return s.h(q * .0490, .010, .014)
    # ---- ears: ribbed fans, folded back flat along the neck
    TIPS = ((.740, 1.612), (.650, 1.535), (.615, 1.455), (.640, 1.372), (.735, 1.298), (.890, 1.245))
    def hub(s, q): return s.h(q * .077, -.088, .020)
    LINES = None
    def lie(s):
        """Six ribs and the five valleys between them, right side, standing pose: pushed out until they lie on neck and shoulder."""
        if Body.LINES is None:
            b = Body(); S = Sculpt(); b.trunk(S); b.neck(S); [b.front(S, l) for l in ("fR", "fL")]; w = np.linspace(0, 1, 13); h0 = H(.077, -.088, .020); gx = np.linspace(.02, .34, 81); out = []; T = np.array(Body.TIPS)
            for i in np.arange(0, len(T) - .9, .5):
                y1, z1 = (np.interp(i, np.arange(len(T)), T[:, j]) for j in (0, 1)); y1 += .055 * (i % 1 > 0); y = lerp(h0[1], y1, w); z = lerp(h0[2] + .022 - .009 * i, z1, w ** .80) + .011 * np.sin(math.pi * w) * (1 - i / 2.5); G = np.stack(np.broadcast_arrays(gx[None], y[:, None], z[:, None]), -1); d = S.field(G.reshape(-1, 3)).reshape(len(w), -1); need = .017 if i % 1 == 0 else .006; near = d < need; last = np.where(near.any(1), near.shape[1] - 1 - np.argmax(near[:, ::-1], 1), 0); x = np.maximum(gx[np.minimum(last + 1, len(gx) - 1)], .050 + .020 * smooth((w - .5) / .5)); m = x.copy()
                for _ in range(3): m[1:-1] = np.maximum(m[1:-1], (m[:-2] + m[2:]) / 2 * .5 + m[1:-1] * .5)
                m = lerp(.077, m, smooth(w / .22)); out.append(np.column_stack([m, y, z]))
            Body.LINES = out
        return Body.LINES
    def sheet(s, q, na=42, nc=9):
        """One folded fan as a thin closed sheet in the standing pose: six ribs, pleated skin between them that ends in shallow bows, old tears. Returns points, quads, and for every point (rib coordinate 0..5, how far out 0..1, 1 outside or 0 against the neck, how much rib)."""
        L = np.stack(s.lie()); rng = np.random.default_rng(6 if q > 0 else 8); C = np.linspace(0, 10, 5 * nc + 1); A = CubicSpline(np.arange(11), L, axis=0)(C); A = CubicSpline(np.linspace(0, 1, L.shape[1]), A, axis=1); c = C / 2; f = c - np.floor(c); f = np.where(c >= 5, 1.0, f); cell = np.minimum(np.floor(c).astype(int), 4); near = np.minimum(f, 1 - f)
        top = 1 - rng.uniform(.055, .115, 5)[cell] * np.sin(np.pi * f) ** .75 - .012 * np.sin(C * 9.1 + q) * np.sin(np.pi * f) - .010 * np.abs(np.sin(C * 23.0)) * np.sin(np.pi * f); tear = {1: ((3, .42, .20, .10), (1, .60, .09, .07)), -1: ((2, .55, .16, .09), (4, .35, .08, .08))}[q]
        for k, m, dp, wd in tear: top = top - dp * np.clip(1 - np.abs(c - k - m) / wd, 0, 1) ** .8
        w = np.linspace(0, 1, na) ** .92; W = .012 + (top[:, None] - .012) * w[None]; P = np.stack([A(W[i])[i] for i in range(len(C))]); d1, d2 = np.gradient(P, axis=0), np.gradient(P, axis=1); N = unit(np.cross(d1, d2)); N *= np.sign((N[..., 0]).mean()); gap = np.linalg.norm(np.gradient(P, axis=0), axis=-1) / (C[1] - C[0]) * 2; off = near[:, None] * gap; r = lerp(.0100, .0042, W); rib = np.exp(-(off / (r * 1.05)) ** 2)
        pleat = .0030 * np.sin(2 * np.pi * 3 * f)[:, None] * smooth(W / .12) * (1 - .75 * smooth((W - .45) / .5)) * (1 - rib) + .0016 * np.sin(2 * np.pi * 7 * f + 1)[:, None] * smooth(W / .1) * (1 - smooth((W - .3) / .4)) * (1 - rib); edge = smooth((W / np.maximum(top[:, None], .1) - .80) / .20); lift = .016 * edge * (.5 + .5 * np.sin(C * 1.9 + 2 * q))[:, None] * np.sin(np.pi * f)[:, None] + .004 * edge * np.sin(C * 5.3)[:, None]; P = P + N * (pleat + lift)[..., None]; h = .0011 + .0012 * (1 - W); round_ = np.sqrt(np.clip(1 - w ** 14, 0, 1))[None]; out, inn = P + N * ((h + rib * r * .85) * round_)[..., None], P - N * ((h + rib * r * .35) * round_)[..., None]
        n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); j = i + n * m; g = lambda a: np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); st = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); F = np.concatenate([g(i), g(j)[:, ::-1], st(j[:, 0], i[:, 0]), st(i[:, -1], j[:, -1]), st(i[0], j[0]), st(j[-1], i[-1])]); V = np.concatenate([out.reshape(-1, 3), inn.reshape(-1, 3)]); uv = np.stack([np.tile(np.repeat(c, m), 2), np.tile(W.ravel(), 2), np.r_[np.ones(n * m), np.zeros(n * m)], np.tile(rib.ravel(), 2)], 1); Nn = np.concatenate([N.reshape(-1, 3)] * 2)
        fl = (np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]) * Nn[F[:, 0]])[: (n - 1) * (m - 1)].sum() < 0; F = F[:, ::-1] if fl else F; k = V3(q, 1, 1); return V * k, (F if q > 0 else F[:, ::-1]).astype(np.int32), uv, Nn * k
    def carry(s, P):
        """Points of the standing pose that go with spine and neck, taken along."""
        w = gait.along_w(P[:, 1]); M = np.stack([s.D[b] for b in gait.BONES]); A = np.einsum("nb,bij->nij", w, M); return np.einsum("nij,nj->ni", A[:, :3, :3], P) + A[:, :3, 3]
    # ---- whiskers and eyes, separate
    def fans(s): return [(s.carry(V), F, np.where((uv[:, 3] > .5)[:, None], .40, .26) * np.ones(3)) for V, F, uv, _ in (s.sheet(q) for q in (1, -1))]
    def extras(s, na=72, nb=108):
        out = []; rng = np.random.default_rng(4)
        for q in (1, -1):
            for f, u, L in [(f, u, L) for f, L in ((.395, .13), (.355, .17), (.310, .20), (.262, .21), (.212, .19)) for u in (-.018, -.034)] + [(.020, .062, .085), (-.020, .060, .095), (.055, .050, .075)]:
                f, u = f + rng.normal(0, .006), u + rng.normal(0, .003); x = np.interp(f, [0, .11, .2, .3, .4], [.055, .044, .034, .028, .024]); up = 1 if u > 0 else 0; d = unit(V3(q, .50 - .9 * (.40 - f) + rng.normal(0, .08) if not up else -.25, (-.30 + rng.normal(0, .10)) if not up else .75)); L *= rng.uniform(.85, 1.15); t = np.linspace(0, 1, 12)[:, None]; p0 = H(q * x, f, u)
                C = p0 + (X * d[0] + FW * d[1] + UPW * d[2]) * L * t - FW * .30 * L * t * t - V3(0, 0, 1) * .10 * L * t * t; out.append((*tube(np.array([s.at("head", c) for c in C]), np.interp(t[:, 0], [0, 1], [.0012, .0004])), .55))
            c, n = s.eye(q), s.eye_axis(q); a = np.linspace(0, np.pi, na + 1); b = np.linspace(0, 2 * np.pi, nb, endpoint=False); e1 = unit(s.vec("head", UPW) - (s.vec("head", UPW) @ n) * n); e2 = np.cross(n, e1); D = np.array([[n * math.cos(i) + (e1 * math.sin(j) + e2 * math.cos(j)) * math.sin(i) for j in b] for i in a]).reshape(-1, 3); r = .0308; V = c + D * r; i = np.arange(na)[:, None] * nb + np.arange(nb); j = np.arange(na)[:, None] * nb + (np.arange(nb) + 1) % nb; F = np.stack([i, j, j + nb, i + nb], -1).reshape(-1, 4)
            f_ = D @ n; up = D @ e1; an = np.degrees(np.arccos(np.clip(f_, -1, 1))); sd = D @ e2; g = smooth((47 - an) / 3)[:, None]; col = V3(.035, .028, .026) * (1 - g) + V3(.42, .165, .018) * g; g = smooth((1 - np.hypot(sd / .56, up / .17)) / .10 + .5)[:, None]; col = col * (1 - g) + V3(.006, .006, .006) * g; out.append((V, F.astype(np.int32), col))
        return out
    def soft(s, V):
        """Where the skin is drawn over the hollows: everywhere but head and feet."""
        q = (V - s.D["head"][:3, 3]) @ s.D["head"][:3, :3] - EYES; feet = smooth((np.minimum.reduce([np.linalg.norm(V - s.J[l][3], axis=1) for l in LEGS]) - .10) / .30); return smooth((np.linalg.norm(q - FW * .08, axis=1) - .34) / .10) * feet
    def skin(s, V, F, h):
        from sculpt import average
        w = s.soft(V); return V + (average(V, F, .5, max(1, int(round(5 * (.009 / h) ** 2)))) - V) * w[:, None]
    def colour(s, V):
        """Grey clay; only the dark stripe, nose and claws, and the pale ribs of the fans are marked."""
        q = (V - s.D["head"][:3, 3]) @ s.D["head"][:3, :3] - EYES; x, f, u = np.abs(q[:, 0]), q @ FW, q @ UPW; c = np.full(len(V), .27); w = np.interp(f, [-.10, -.02, .1, .3, .42], [.012, .021, .022, .020, .026]); on = smooth((w - x) / .004 + .5) * (u > -.012) * smooth((f + .11) / .02) * (f < .55); on = np.maximum(on, smooth((f - .418) / .012) * (u > -.046) * (f < .55)); on = np.where(np.abs(x) < .12, on, 0); c = c * (1 - on) + .055 * on
        e = lambda F, U, A, B: np.sqrt((x / np.interp(f, F, A)) ** 2 + ((u - np.interp(f, F, U)) / np.interp(f, F, B)) ** 2) * np.interp(f, F, B); up, lo = e([.035, .11, .2, .3, .385, .44], [0, -.014, -.022, -.026, -.029, -.032], [.061, .046, .036, .0295, .0265, .022], [.068, .052, .041, .034, .029, .023]) - np.interp(f, [.035, .11, .2, .3, .385, .44], [.068, .052, .041, .034, .029, .023]), e([.02, .15, .3, .4], [-.066, -.069, -.064, -.061], [.040, .027, .021, .016], [.026, .021, .017, .013]) - np.interp(f, [.02, .15, .3, .4], [.026, .021, .017, .013]); c = lerp(c, .05, smooth((.0065 - np.abs(up - lo)) / .0060) * (np.abs(up) < .012) * smooth((f - .085) / .03) * (f < .42) * (np.abs(x) < .08))
        for q in (1, -1):
            d = np.linalg.norm(V - s.eye(q), axis=1); c = lerp(c, .09, smooth((.060 - d) / .020))
        for l in LEGS:
            Q = (V - s.D["to" + l][:3, 3]) @ s.D["to" + l][:3, :3]; side = s.leg_name(l); d = V3(*(FRONT if l[0] == "f" else HIND)["d"]) * (side, 1, 1)
            for x0, ang, L, y0 in TOES[l[0]]: a = math.radians(ang); o = d * (1, 1, 0) + V3(x0, y0, 0); k = (Q - o) @ V3(math.sin(a), math.cos(a), 0); e = np.linalg.norm((Q - o - k[:, None] * V3(math.sin(a), math.cos(a), 0))[:, :2], axis=1); c = np.where((k > L * .92) & (k < L * 1.3) & (e < .02) & (np.abs(Q[:, 2]) < .06), .07, c)
        return c
def tube(C, r, n=6): T = unit(np.gradient(C, axis=0)); a = unit(np.cross(T, V3(.31, .11, .94))); b = np.cross(T, a); q = np.linspace(0, 2 * np.pi, n, endpoint=False); V = (C[:, None] + r[:, None, None] * (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None])).reshape(-1, 3); m = len(C); i = np.arange(m - 1)[:, None] * n + np.arange(n); j = np.arange(m - 1)[:, None] * n + (np.arange(n) + 1) % n; return V, np.stack([i, j, j + n, i + n], -1).reshape(-1, 4).astype(np.int32)
def figure(at, turn=0):
    """Our own kind, 3 m tall, for size: the giants builder's figure (giant/reacher.py us), saved once by a process of its own because both folders have a sculpt.py."""
    f = HERE / "cache/us.npz"; z = np.load(f); a = math.radians(turn); c, s_ = math.cos(a), math.sin(a); R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]]); return [(z[f"v{i}"] @ R.T + V3(at[0], at[1], 0), z[f"f{i}"], .20 if i == 0 else .17) for i in range(int(z["n"]))]
Body.REST = (lambda b: (b.sculpt(), b.lens)[1])(Body())
# ------------------------------------------------ pictures
def note(im, t): import cv2; im = im.copy(); cv2.putText(im, t, (14, 30), cv2.FONT_HERSHEY_SIMPLEX, .7, (25, 25, 25), 1, cv2.LINE_AA); return im
SUN = (.785, -.366, .5)                                              # behind us and to the left, as in the film, seen from its right side
def shot(q):
    name, a = q; import numba as nb; nb.set_num_threads(int(a["threads"])); import quick; t0 = time.time(); W, Hh = int(a["w"]), int(a["h"]); vx = float(a["voxel"]); run = name in ("run", "runfilm"); close = name in ("head", "headside")
    b = Body(gait.moment(RUN) if run else STAND); S = b.sculpt(); V, F = S.mesh(vx * .55, box=(H(0, -.33, -.20), .86)) if close else S.mesh(vx); V = b.skin(V, F, vx * (.55 if close else 1))
    ms = [(V, F, np.repeat(b.colour(V)[:, None], 3, 1))] + b.fans() + b.extras()
    if name == "side": cam = quick.ortho((0, .58, 1.52), (-1, 0, 0), 3.40, W, Hh); ms += figure((-.9, 2.62), 0)
    elif name == "front": cam = quick.camera((4.3, 5.0, 2.65), (0, .36, .94), 58, W, Hh)
    elif name == "head": cam = quick.camera((1.10, 2.72, 1.86), (.02, 1.575, 1.560), 62, W, Hh)
    elif name == "headside": cam = quick.camera((2.2, 1.60, 1.68), (0, 1.55, 1.57), 60, W, Hh)
    else: cam = quick.camera((5.75, .10, 2.75), (0, .15, .92), 45, W, Hh)
    im = quick.picture(ms, cam, sun=SUN) if a["black"] != "1" else quick.outline(ms, cam); print(f"{name}: {len(V)} points, {time.time() - t0:.0f} s", flush=True); return note(im, dict(side="standing, exact side", front="three-quarter from the front, from our ledge", head="head", headside="head, side", run="full run, stretched out").get(name, name))
if __name__ == "__main__":
    if not (HERE / "cache/us.npz").exists(): import subprocess; subprocess.run([sys.executable, "-c", "import sys, numpy as np; sys.path.insert(0, 'giant'); from reacher import us; m = us(); np.savez('runner/cache/us.npz', n=len(m), **{f'v{i}': q[0] for i, q in enumerate(m)}, **{f'f{i}': q[1] for i, q in enumerate(m)})"], cwd=ROOT, check=True)
    a = dict(voxel=".009", out="look/design/R.jpg", w="1120", h="700", threads="6", views="side,front,head,run", cols="2", black="0"); a.update(x.split("=", 1) for x in sys.argv[1:] if "=" in x); os.environ["NUMBA_NUM_THREADS"] = a["threads"]; import quick; t0 = time.time(); vs = a["views"].split(",")
    with mp.get_context("spawn").Pool(len(vs)) as p: r = p.map(shot, [(v, a) for v in vs], chunksize=1)
    quick.save(ROOT / a["out"], quick.sheet(r, int(a["cols"]))); print(f"{time.time() - t0:.0f} s")
