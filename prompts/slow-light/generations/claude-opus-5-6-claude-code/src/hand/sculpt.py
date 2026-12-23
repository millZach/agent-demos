"""The listener's hand and forearm, sculpted to film size. Hand frame, centimetres: origin at the wrist, z along the fingers, y out of the back of
the hand, x towards the inner stout thumb, forearm down -z to the elbow at (0, 0, -59). Joints are those of alien/arm.py (copied in grey.py).
    python hand/sculpt.py R|L [cell]        writes lab/sculpt_<side>.npz: points, quads, masks, colours' raw material, and the fields that move with the pose."""
from kit import *
from kit import _h
from grey import Arm as Grey, JOINTS, UPS, FORE
DIG = ("f1", "f2", "t1", "t2")

@njit(**J)
def cells(P, seed, jit):
    """Cell pattern in scaled coordinates: distance to the border of the cell (0 on the crease, about .5 in the middle), the cell's own number 0..1, distance to its centre."""
    n = P.shape[0]; E = np.empty(n); ID = np.empty(n); F = np.empty(n)
    for q in prange(n):
        x, y, z = P[q, 0], P[q, 1], P[q, 2]; i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); b = 1e9; bx = by = bz = 0.0; bid = 0; X = np.empty((27, 3)); m = 0
        for a in range(-1, 2):
            for c in range(-1, 2):
                for d in range(-1, 2):
                    h = _h(i + a, j + c, k + d, seed); X[m, 0] = i + a + .5 + ((h & 1023) / 1023.0 - .5) * jit - x; X[m, 1] = j + c + .5 + (((h >> 10) & 1023) / 1023.0 - .5) * jit - y; X[m, 2] = k + d + .5 + (((h >> 20) & 1023) / 1023.0 - .5) * jit - z
                    r = X[m, 0] ** 2 + X[m, 1] ** 2 + X[m, 2] ** 2
                    if r < b: b = r; bx, by, bz = X[m, 0], X[m, 1], X[m, 2]; bid = h
                    m += 1
        e = 1e9
        for m in range(27):
            dx, dy, dz = X[m, 0] - bx, X[m, 1] - by, X[m, 2] - bz; l = math.sqrt(dx * dx + dy * dy + dz * dz)
            if l > 1e-6: e = min(e, (.5 * (X[m, 0] + bx) * dx + .5 * (X[m, 1] + by) * dy + .5 * (X[m, 2] + bz) * dz) / l)
        E[q] = e; ID[q] = (bid & 0xFFFF) / 65535.0; F[q] = math.sqrt(b)
    return E, ID, F
def pillow(e, w=.42, p=2.2): return 1 - (1 - np.clip(e / w, 0, 1)) ** p
def gauss(x, w): return np.exp(-(np.asarray(x) / w) ** 2)

class Digit:
    """One finger or thumb: flesh as a tube with a changing section, then bone heads, hollows, pads, the bed of the nail and the groove round the touch pad."""
    def __init__(s, n, k, tipw, fat=1.0):
        J = JOINTS[n]; s.n, s.J, s.up, s.k, s.tipw = n, J, unit(UPS[n]), k, tipw; l = np.linalg.norm(np.diff(J, axis=0), axis=1); L1, L2, L3 = l; s1, s2, s3 = np.cumsum(l); s.l, s.s = l, (s1, s2, s3); th = n[0] == "t"
        T = [(0, 1.42, 1.10, 1.30, 2.2), (2.4, 1.20, .96, 1.34, 2.2), (.55 * L1, 1.00, .79, 1.25, 2.25), (L1 - 1.6, 1.08, .88, 1.13, 2.3), (L1 - .1, 1.31, 1.08, 1.02, 2.5), (L1 + 1.2, 1.07, .83, 1.10, 2.4), (L1 + .52 * L2, .92, .68, 1.07, 2.25), (s2 - 1.3, .98, .75, .97, 2.3), (s2 - .05, 1.16, .92, .87, 2.5), (s2 + 1.05, 1.02, .70, .93, 2.4)]
        if th: T = [(0, .85, .80, .80, 2.1), (.35 * L1, 1.22, 1.0, 1.28, 2.15), (.7 * L1, 1.13, .91, 1.32, 2.2), (L1 - 1.1, 1.20, .97, 1.19, 2.3), (L1, 1.37, 1.13, 1.08, 2.45), (L1 + 1.2, 1.13, .89, 1.16, 2.35), (L1 + .52 * L2, .97, .74, 1.12, 2.25), (s2 - 1.2, 1.04, .79, 1.00, 2.3), (s2 - .05, 1.21, .95, .90, 2.5), (s2 + 1.0, 1.06, .73, .96, 2.4)]
        T = [(q, a * k, b * k, c * k * fat, e) for q, a, b, c, e in T]; w = tipw; T += [(s2 + .32 * L3, .92 * k, .58 * k, .88 * k, 2.3), (s2 + .55 * L3, .86 * k, .46 * k, .74 * k, 2.3), (s2 + .8 * L3, .72 * k, .34 * k, .52 * k, 2.2), (s3 - .02, .5 * k, .20 * k, .30 * k, 2.1)]
        T = np.array(T); end = J[3] - unit(J[3] - J[2]) * 1.1; pts = [J[0], lerp(J[0], J[1], .5), J[1], lerp(J[1], J[2], .5), J[2], lerp(J[2], J[3], .5), end]; C, _ = curve(pts, 400); Lc = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); s.Lc = Lc; c1, c2 = (along([J[i]], C)[0] * Lc for i in (1, 2)); s.c = (c1, c2)
        cm = np.interp(T[:, 0], [0, s1, s2, s3], [0, c1, c2, Lc]); T[:, 1:4] *= 1.0; s.tube = Tube(pts, s.up, T[:, 1], T[:, 2], b0=T[:, 3], e=T[:, 4], m=84, caps=(1, .6), at=cm / Lc); s.lo, s.hi = s.tube.lo - 1, s.tube.hi + 1; s.ltip = L3; s.nq = (.29 * L3, .865 * L3); s.nw = .53 * k; ax = unit(J[3] - J[2]); u3 = unit(s.up - (s.up @ ax) * ax); s.ax3, s.end, s.pad = ax, s.tube.C[-1], (J[2] + ax * .60 * L3 + u3 * .02, np.stack([np.cross(u3, ax), u3, ax]), A(tipw, tipw), A(.80 * k, .50 * k), A(.50 * L3, .40 * L3 + .02))
    def local(s, P):
        """Distance, centimetres along the digit, offsets to the side (X) and to the back (Y)."""
        D, S, X, Y = s.tube.full(P); over = np.maximum((P - s.end) @ s.ax3, 0) * (S > .995); return D, S * s.Lc + over, X, Y
    def spatula(s, P):
        """The broad touch pad: wide and round at the end, running back into the finger."""
        c, R, a, b, l = s.pad; q = (P - c) @ R.T; X, Y, Z = np.abs(q[:, 0]) / a[0], np.abs(q[:, 1]) / np.where(q[:, 1] > 0, b[1], b[0]), np.abs(q[:, 2]) / np.where(q[:, 2] > 0, l[1], l[0]); ia, ib, il = 1 / a[0], 1 / np.where(q[:, 1] > 0, b[1], b[0]), 1 / np.where(q[:, 2] > 0, l[1], l[0]); p = 2.35; F = (X ** p + Y ** p + Z ** p + 1e-9) ** (1 / p); g = np.sqrt((X ** (p - 1) * ia) ** 2 + (Y ** (p - 1) * ib) ** 2 + (Z ** (p - 1) * il) ** 2) * F ** (1 - p); return np.where(F < .15, -.4, (F - 1) / np.maximum(g, .2))
    def half(s, z): x = np.linspace(0, s.Lc, len(s.tube.C)); return np.interp(z, x, s.tube.a1), np.interp(z, x, s.tube.b1), np.interp(z, x, s.tube.b0)
    def field(s, P):
        o = np.full(len(P), 40.0); m = ((P > s.lo - 1.5) & (P < s.hi + 1.5)).all(1)
        if not m.any(): return o
        e, z, X, Y = s.local(P[m]); k = s.k; c1, c2 = s.c; e = smin(e, s.spatula(P[m]), .55); ax = np.abs(X); back = smooth(-.15, .45, Y); belly = smooth(.1, -.45, Y); a, b, b0 = s.half(z)
        for c, g in ((c1, 1.0), (c2, .82)):                                              # each joint: paired heads of the bone with a groove for the tendon between, a dent behind and before them at the sides
            t = z - c; e -= .11 * g * k * gauss(ax - .60 * g * k, .36 * g) * gauss(t + .1, .66 * g) * back; e -= .05 * g * gauss(X, .30) * gauss(t, .8 * g) * back; e += .13 * g * k * gauss(np.abs(t) - 1.75 * g, .75 * g) * gauss(Y - .12, .5) * smooth(.45, .9, ax / a)
            e += .085 * g * gauss(t, .34 * g) * belly * gauss(X, .80 * k); e -= .05 * g * gauss(np.abs(t) - 1.2 * g, .75 * g) * belly * gauss(X, .85 * k)                                                        # crease pinch and the flesh that swells either side of it
        for z0, z1, h in ((.30 * c1, c1, .13), (c1, c2, .15)): u = np.clip((z - z0) / (z1 - z0), 0, 1); e -= h * k * np.sin(np.pi * u) ** 1.4 * belly * gauss(X, .72 * k)                                             # the pad of flesh on the inside of each bone
        e -= .07 * k * gauss(X, .22) * back * smooth(.4, 2.0, z) * smooth(c2 + .2, c2 - 1.2, z) * (1 - .6 * gauss(z - c1, .8))                                                                # tendon down the back
        e += .06 * k * gauss(ax / a - .92, .30) * gauss(Y + .12, .22) * smooth(1.8, 3.2, z) * smooth(c2 + .6, c2 - .6, z)                                                                      # line along the side where back skin meets palm skin
        q = z - c2; T = s.ltip; tip = smooth(.20 * T, .34 * T, q); q0, q1 = s.nq; wn = s.nw * lerp(1.0, .82, smooth(q0, q1, q))
        e += .060 * k * tip * gauss(Y - (.09 + .05 * np.sin(2.3 * X + 1.1 * q)), .125) * (.62 + .38 * np.sin(1.7 * q + 2.4 * X + 3 * k))                                                                                                                         # groove round the rim: touch pad below, plain skin above
        e -= .05 * k * tip * smooth(-.02, -.25, Y) * smooth(0, -.6, Y)
        fl = lerp(1.5, .60, smooth(.05 * T, .50 * T, q)) * k - .18 * smooth(.6 * T, 1.0 * T, q); e = smax(e, -Y - fl, .40)                                                                                                            # the pad is pressed flat
        in_ = smooth(q0 - .10, q0 + .10, q) * smooth(q1 + .12, q1 - .10, q); up = smooth(.05, .22, Y)
        e += up * (.0 * in_ + .07 * gauss(ax, wn * .9) * gauss(q - q1 - .06, .16))                                                                              # bed under the nail, hollow under its free end
        e -= up * .070 * gauss(ax - wn - .10, .15) * smooth(q0 - .35, q0 + .1, q) * smooth(q1 + .1, q1 - .7, q); e -= up * .085 * gauss(q - q0 + .10 - .9 * ax ** 2, .20) * smooth(wn + .40, wn - .05, ax)        # folds of skin at its sides and root
        e -= up * .045 * gauss(ax, .42 * k) * smooth(c2 * 0 + .5, 1.2, q) * smooth(q0 + .2, q0 - .3, q)                                                                                           # the last bone under the skin
        o[m] = e; return o
def web(P, A0, b, c, th, sag, bow=0.0):
    """A thin sheet of skin between a thumb and the hand: corner A0 deep in the fork, b on the thumb, c on the hand, free edge b-c pulled in by sag."""
    n = unit(np.cross(b - A0, c - A0)); u = unit((b + c) / 2 - A0); v = np.cross(n, u); Q = P - A0; h, p, q = Q @ n, Q @ u, Q @ v; B, C_ = np.array([(b - A0) @ u, (b - A0) @ v]), np.array([(c - A0) @ u, (c - A0) @ v]); w = np.linalg.norm(B - C_); mid = (B + C_) / 2
    def edge(a, d): t = unit(d - a); s_ = 1 if (mid - a) @ np.array([-t[1], t[0]]) > 0 else -1; return -((p - a[0]) * -t[1] + (q - a[1]) * t[0]) * s_
    O = np.zeros(2); R = (w * w / 4 + sag * sag) / (2 * sag); e = unit(mid); top = mid + e * (R - sag); cut = R - np.hypot(p - top[0], q - top[1]); d = np.maximum(np.maximum(edge(O, B) if False else -40.0, cut), p - max(B[0], C_[0]) - .5)
    f = np.clip((q - B[1]) / (C_[1] - B[1]), 0, 1); h = h - bow * 4 * f * (1 - f); t = th + .10 * np.clip(-cut - .4, 0, 9) ** 1.25 * .55; side = np.maximum(edge(O, B), edge(O, C_)) - .9; return smax(smax(d, np.abs(h) - t, .22), side, .3)

class Hand:
    def __init__(s, side="R"):
        s.side = side; r = s.right = side == "R"; s.seed = 0 if r else 500; s.grey = Grey(); s.J = JOINTS; j = (lambda q: q) if r else (lambda q: 1 + (q - 1) * -.7)                         # the left hand is a sister of the right, not its mirror
        s.dig = {"f1": Digit("f1", 1.0 if r else .985, 1.58 if r else 1.52), "f2": Digit("f2", .95 if r else .965, 1.46 if r else 1.50), "t1": Digit("t1", 1.10 if r else 1.07, 1.60 if r else 1.55), "t2": Digit("t2", .92 if r else .93, 1.36 if r else 1.40)}
        M1, M2 = s.J["f1"][0], s.J["f2"][0]; s.M1, s.M2 = M1, M2
        s.palm = Tube([(0, 0, -1.5), (0, 0, 2.5), (.05, .0, 7), (.05, .0, 11.5), (0, -.05, 15.3)], (0, 1, 0), [2.45, 2.75, 3.05, 3.35, 3.1], [1.55, 1.42, 1.18, 1.02, .85], b0=[1.65, 1.70, 1.62, 1.55, 1.15], a0=[2.45, 2.7, 3.0, 3.2, 3.0], e=[2.2, 2.3, 2.4, 2.45, 2.3], m=40)
        z = -A(59, 55, 48, 38, 27, 16, 8, 3, 0); s.bone = Tube([(.2, .3, -59), (.35, .25, -45), (.1, .05, -25), (0, 0, -10), (0, 0, 1)], (0, 1, 0), A(4.0, 4.5, 4.85, 4.4, 3.45, 2.75, 2.5, 2.6, 2.6) - A(.25, .3, .4, .5, .5, .35, .18, .12, .1), A(3.9, 3.95, 3.8, 3.3, 2.65, 2.12, 1.9, 1.95, 1.9) - A(.25, .3, .4, .42, .42, .25, .15, .1, .1), a0=A(3.7, 4.3, 4.4, 3.8, 3.05, 2.6, 2.5, 2.7, 2.6) - A(.25, .3, .35, .42, .42, .3, .2, .15, .1), b0=A(3.6, 4.1, 4.35, 3.9, 3.0, 2.3, 1.95, 1.85, 1.8) - A(.25, .3, .4, .45, .45, .3, .15, .1, .1), e=[2.1, 2.1, 2.1, 2.15, 2.2, 2.3, 2.4, 2.4, 2.3], m=60, caps=(3, 1), at=(z + 59) / 60)
        Z = A(-56, -44, -30, -18, -8, -1); w = 1.0 if r else .96
        s.mus = [s._muscle(*q) for q in (
            (Z, [70, 72, 72, 68, 66, 66], [1.2, 1.7, 1.35, .62, .40, .36], A(.1, .62, .56, .24, .21, .15) * w), (Z, [108, 110, 113, 114, 114, 115], [1.2, 1.5, 1.2, .56, .37, .33], A(.1, .54, .48, .21, .19, .14) / w), (Z, [34, 36, 37, 34, 28, 24], [1.3, 1.7, 1.3, .56, .38, .34], A(.1, .62, .50, .18, .13, .08)),
            (Z, [-6, -2, -4, -8, -12, -14], [1.4, 1.9, 1.5, .72, .42, .35], A(.1, .70, .60, .18, .10, .05)), (Z, [148, 146, 146, 149, 152, 152], [1.2, 1.5, 1.1, .5, .38, .33], A(.1, .52, .42, .15, .13, .10)), (Z, [178, 181, 183, 183, 180, 178], [.6, .7, .7, .6, .55, .5], A(.05, .22, .20, .16, .14, .08)),
            (Z, [-50, -52, -56, -62, -66, -68], [1.4, 1.8, 1.3, .5, .36, .34], A(.1, .60, .46, .21, .20, .12)), (Z, [-90, -90, -90, -92, -95, -96], [1.3, 1.7, 1.4, .7, .36, .34], A(.1, .54, .44, .21, .22, .12)), (Z, [-132, -132, -130, -128, -126, -125], [1.3, 1.6, 1.2, .55, .40, .34], A(.1, .54, .42, .17, .16, .08)),
            (A(-27, -21, -14.5, -8, -3, 1), [80, 62, 44, 24, 10, 0], [.5, .8, .74, .5, .38, .34], A(-.05, .20, .28, .20, .13, .08)), (A(-25, -19, -13, -7.5, -3, 1), [98, 118, 136, 152, 164, 172], [.45, .68, .62, .46, .35, .32], A(-.05, .17, .23, .17, .11, .07)))]
        s.lines = []; s._plan()
    def _around(s, z, deg, lift=0.0):
        """A point on the forearm's bone shape at height z, deg round it (0 inner side, 90 back, -90 palm side)."""
        C = s.bone.C; t = np.interp(z, C[:, 2], np.linspace(0, 1, len(C))); return s.bone.on(t, math.cos(math.radians(deg)), math.sin(math.radians(deg)), lift)
    def _muscle(s, Z, deg, r, p):
        zz = np.linspace(Z[0], Z[-1], 14); D, R, Pp = (PchipInterpolator(Z, q)(zz) for q in (deg, r, p)); pts = np.array([s._around(z, d, pr - ra) for z, d, ra, pr in zip(zz, D, R, Pp)]); C, _ = curve(pts, 60); return C, np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, 14), R)
    def base(s, P, parts=False):
        """Bone, muscle and flesh, before any line is drawn on the skin."""
        M1, M2 = s.M1, s.M2; F = {n: d.field(P) for n, d in s.dig.items()}; z = P[:, 2]
        d = s.palm(P)
        for M, x, w in ((M1, 1, 1.0), (M2, -1, .95)):                                   # the two long bones of the palm with their heads
            d = smin(d, cone(P, (.95 * x, .62, .2), (1.45 * x, .60, 7.5), .80 * w, .62 * w), .75); d = smin(d, cone(P, (1.45 * x, .60, 7.5), M + A(-.05 * x, .28, -1.2), .62 * w, .86 * w), .75); d = smin(d, ellip(P, M + A(0, .34, -.15), (1.18 * w, 1.10 * w, 1.42)), .8)
        d = smin(d, ellip(P, (0, .15, 8.6), (1.1, .95, 4.6)), .9)                       # flesh between them
        f = smin(F["f1"], F["f2"], .55); d = smin(d, f, .95); d = smin(d, ellip(P, (0, -.15, 15.35), (1.6, .42, 1.35)), .8)
        for n, x, M, k in (("t1", 1, M1, 1.0), ("t2", -1, M2, .86)):                    # each thumb: its mound of muscle, the muscle in the fork, the web
            J = s.J[n]; ax = unit(J[1] - J[0]); U = unit(UPS[n]); t = ellip(P, lerp(J[0], J[1], .44) - U * .42 + A(-.75 * x, 0, -.2), (1.70 * k, 1.12 * k, 4.4 * k), axes(z=ax, y=U)); T = smin(F[n], t, 1.3)
            T = smin(T, ellip(P, lerp(J[0], J[1], .42) + A(-1.15 * x, .25, 1.55), (1.05 * k, .55 * k, 2.6 * k), axes(z=ax + A(-.28 * x, 0, .25), y=(0, 1, 0))), 1.2); d = smin(d, T, 2.0)
            w = web(P, J[0] + A(-.9 * x, .1, .8), lerp(J[1], J[2], .10) - A(.10 * x, .15, 0) - U * .25, M + A(.25 * x, -.45, -1.3), .13 if k == 1 else .115, 2.3 if k == 1 else 1.9); d = smin(d, w, .8)
        for x, k in ((1, 1.0), (-1, .88)): d = smin(d, ellip(P, (1.35 * x, -.82, 2.4), (1.45 * k, .95 * k, 2.7), axes(z=(.30 * x, -.10, 1), y=(0, 1, 0))), 1.6)          # heel of the hand
        for x, a, b, r0, r1 in ((1, (1.05, -.62, -2.6), (3.25, -1.55, 5.0), .92, 1.42), (-1, (-1.05, -.60, -2.2), (-3.0, -1.30, 5.2), .86, 1.18)): d = smin(d, cone(P, a, b, r0, r1), 1.7)          # the mounds run out into the wrist
        for x, k in ((1, 1.0), (-1, .9)): d = smin(d, ellip(P, (1.75 * x, -.75, 12.6), (1.45 * k, .85 * k, 2.0 * k)), 1.0)          # pads under the finger roots
        d += .30 * np.exp(-(((P - A(0, -1.75, 7.8)) / A(1.25, 1.3, 3.4)) ** 2).sum(1))   # hollow of the palm
        near = z < 6
        if near.any():
            Q = P[near]; b = s.bone(Q)
            for C, R in s.mus: dd, t = near_line(Q, C); b = smin(b, dd - np.interp(t, np.linspace(0, 1, len(R)), R), .30)
            b = smin(b, ellip(Q, s._around(-2.4, 152, -.50), (.98, .92, 1.2)), .55); b = smin(b, ellip(Q, s._around(-1.5, 10, -.52), (.95, .88, 1.6)), .6); b = smin(b, ellip(Q, s._around(-2.0, 84, -.42), (.55, .55, 1.0)), .4)       # bones of the wrist
            b = smax(b, Q[:, 2] - 3.0, 2.0); old = Q[:, 2] < -26.5
            if old.any(): g = s.grey.field(Q[old]); b[old] = lerp(g, b[old], smooth(-46, -27, Q[old, 2]))                          # today's shape at the elbow, so it joins the body
            d[near] = np.where(Q[:, 2] < -14, b, smin(d[near], b, 1.1))
        return (d, F) if parts else d
    def _plan(s):
        """Tendons and veins: lines dropped on to the skin of the plain shape."""
        f = lambda P: s.base(P); M1, M2, J = s.M1, s.M2, s.J; add = lambda kind, tag, r, h, L: s.lines.append((kind, tag, r, h, snap(f, L)))
        for M, x, n in ((M1, 1, "f1"), (M2, -1, "f2")): add("soft", "ten_" + n, [.46, .44, .42, .44, .46, .40, .34], [.03, .13, .15, .17, .12, .10, .02], [(.72 * x, 2.4, -2.4), (.80 * x, 2.2, 1.2), (1.08 * x, 2.2, 5.4), (1.52 * x, 2.2, 9.8), M + A(-.05 * x, 1.9, -1.5), M + A(0, 1.9, .3), lerp(M, J[n][1], .24) + A(0, 1.3, 0)])
        for n, x in (("t1", 1), ("t2", -1)): U = unit(UPS[n]); Jn = J[n]; add("soft", "ten_" + n, [.40, .42, .40, .38, .30], [.03, .13, .15, .10, .02], [(1.55 * x, 2.2, -1.6), (2.25 * x, 1.9, 1.6), lerp(Jn[0], Jn[1], .45) + U * 1.4, Jn[1] + U * 1.4, lerp(Jn[1], Jn[2], .45) + U * 1.1])
        q = .12 if s.right else -.18                                                      # the left hand's veins take other ways
        V = [(.115, .31, [(.1, 1.7, 14.0), (.2 + q, 1.7, 12), (-.35, 1.7, 9.6), (-1.35 - q, 1.7, 7.2), (-2.0, 1.7, 4.2), (-2.25, 1.6, 1.0), (-2.15, 1.6, -3.0), (-2.35, 1.4, -7)]), (.10, .27, [(-3.0, 1.2, 12.6), (-3.05, 1.3, 10), (-2.65, 1.4, 7.8 + q * 3), (-1.85, 1.7, 5.4)]), (.11, .30, [(.2 + q, 1.7, 12), (.95, 1.7, 10.2 - q * 3), (1.95, 1.7, 8.4), (2.6, 1.6, 6.0), (2.42, 1.7, 2.8), (2.15, 1.7, -1.2)]), (.09, .26, [(3.2, 1.0, 12.2), (3.15, 1.2, 9.6), (2.45, 1.5, 7.2)]), (.075, .24, [(-.35, 1.7, 9.6), (.3, 1.8, 8.9), (1.1, 1.8, 8.9 + q * 4), (1.95, 1.7, 8.4)])]
        for h, r, L in V: add("cord", "vein", r, [0] + [h] * (len(L) - 2) + [h * .3], L)
        g = lambda L: [s._around(z, d, .6) for z, d in L]
        for h, r, L in ((.15, .36, [(-46, 14), (-38, 28), (-31, 34), (-25, 50), (-19, 44), (-13.5, 38), (-9, 52), (-4.5, 55), (-1, 50)]), (.13, .33, [(-36, 104), (-29, 88), (-24, 92), (-19, 101), (-14, 90), (-10, 80), (-6.5, 60)]), (.13, .33, [(-47, 160), (-38, 146), (-31, 132), (-24, 124), (-17.5, 137), (-12, 141), (-7, 128), (-2.5, 124)]), (.11, .29, [(-25, 50), (-22, 66), (-20.5, 82), (-19, 101)]), (.10, .28, [(-19, 101), (-16, 112), (-14.5, 126), (-12, 141)]), (.12, .32, [(-46, -60), (-36, -76), (-28, -66), (-20, -80), (-13, -72), (-7, -84), (-3, -80)]), (.11, .30, [(-40, -120), (-30, -108), (-22, -112), (-14, -106), (-6, -110)]), (.09, .27, [(-28, -66), (-25, -86), (-22, -112)])): add("cord", "vein", r, [0] + [h] * (len(L) - 2) + [h * .4], g(L))
    def field(s, P):
        d = s.base(P); w = smooth(-46, -38, P[:, 2])
        D = np.zeros(len(P))
        for kind, tag, r, h, L in s.lines: stroke(D, P, L, r, h, kind, m=44)
        return d + D * w
def near_line(P, C): return near(P, C)

# ---------- everything finer than the sculpt: folds, creases, skin, masks ----------
def crease(t, w, d): return -d * np.exp(-np.abs(t) / w)
def finish(H, V, Q):
    """Fine relief along the skin, how it changes with the pose, and masks. Returns moved points and a dict."""
    N = normals(V, Q); n = len(V); sd = H.seed; R = H.right; D = np.zeros(n); out = {}; moves = {}; dist = {k: d.field(V) for k, d in H.dig.items()}; names = list(dist); X_ = np.stack([dist[k] for k in names], 1); who = np.argmin(X_, 1); own = np.min(X_, 1); palmd = H.palm(V); z = V[:, 2]; W = V + .35 * np.stack([fbm(V, .55, sd + 31 + i, 3) for i in range(3)], 1)
    wob = fbm(V, .9, sd + 7, 3); fine = fbm(V, 3.1, sd + 8, 3); loc = {}; crev = np.zeros(n); bare = np.zeros(n); padm = np.zeros(n); phase = np.zeros(n); nailb = np.zeros(n); alongd = np.zeros(n); joint_dark = np.zeros(n); cre = np.zeros(n); seg = np.zeros(n)
    face = N @ A(0, 1, 0)                                                                   # 1 back of the hand, -1 palm
    def keep(tag, val, tol=.004): i = np.where(np.abs(val) > tol)[0]; moves[tag] = (i.astype(np.int32), val[i].astype(np.float32))
    for k in names:
        d = H.dig[k]; m = np.where((dist[k] < .9) & (dist[k] < own + .25))[0]; _, zc, X, Y = d.local(V[m]); a, b, b0 = d.half(zc); yn = np.where(Y > 0, Y / b, Y / b0); xn = X / a; c1, c2 = d.c; g0 = 1.0 if k[0] == "f" else 1.0; inside = smooth(.25, .0, dist[k][m] - own[m]) * smooth(.5, .15, dist[k][m]) * (smooth(.2, 1.8, zc) if k[0] == "f" else smooth(.35 * d.l[0], .62 * d.l[0], zc)); kk = d.k; seed = sd + 40 * names.index(k); dw = np.zeros(len(m)); PV = V[m]; w1, w2 = wob[m], fine[m]
        L = np.stack([X, Y, zc], 1); top = smooth(-.25, .35, yn); bot = smooth(.15, -.35, yn); loc[k] = (m, zc, X, Y)
        for j, c, hw, amp in ((1, c1, 1.05, .125), (2, c2, .78, .092)):                      # knuckles: slack skin in lens-shaped folds lying across the finger
            t = zc - c + .16 * xn ** 2 * np.sign(zc - c) + .10 * w1; env = gauss(t, hw) * top; e, _, _ = cells(np.stack([X / 1.25 + 5, Y / 1.25, (t + .06 * w2) / (.30 * kk) + 9.5], 1), seed + j, .85); e2, _, _ = cells(np.stack([X / .62 + 3, Y / .62, (t + .05 * w2) / (.15 * kk) + 4], 1), seed + 5 + j, .9)
            f = (pillow(e, .40, 2.4) - .62) * amp + (pillow(e2, .4, 2.0) - .6) * amp * .36; main = sum(crease(t - o * kk - .05 * np.sin(X * 2.1 + o * 9 + seed), .055, amp * q) * smooth(1.25, .5, np.abs(xn)) for o, q in ((-.52, .55), (-.08, 1.0), (.40, .75))) + .10 * amp; f = (f + main) * env * kk
            f = np.where(f < 0, -.070 * kk * np.tanh(-f / (.070 * kk)), f); dw += f * inside; e_ = np.zeros(n); e_[m] = f * inside; keep(f"slack_{k}_{j}", e_); knob = np.zeros(n); knob[m] = (.10 * gauss(np.abs(X) - .50 * kk, .42) + .06 * gauss(X, .5)) * gauss(zc - c, .85) * top * inside * (1.0 if j == 1 else .8); keep(f"knob_{k}_{j}", knob)
            jd = gauss(t, hw * 1.25) * top; joint_dark[m] = np.maximum(joint_dark[m], jd * inside)
            u = zc - c + .10 * w1 + .05 * np.sin(X * 2.4 + seed); q1, q2 = (-.20, .24) if j == 1 else (-.02, .42); fold = (crease(u - q1 - .05 * np.abs(X), .050, .105) + crease(u - q2 + .06 * X, .042, .075 if j == 1 else .05) + crease(u - q1 + .33 - .10 * X, .034, .045) * smooth(-.15, .35, w2) + crease(u - q2 - .30 - .08 * X, .034, .04) * smooth(.25, -.25, w2) + .030 * gauss(np.abs(u) - .55, .3)) * bot * smooth(1.02, .55, np.abs(xn)); dw += fold * inside; cre[m] = np.maximum(cre[m], np.clip(gauss(u - q1, .115) + (.8 if j == 1 else .6) * gauss(u - q2, .095) + .30 * gauss(u - .5 * (q1 + q2), .42), 0, 1) * bot * smooth(1.35, .85, np.abs(xn)) * inside); e_ = np.zeros(n); e_[m] = (fold * 1.1 + .16 * gauss(np.abs(zc - c) - 1.0, .55) * bot * gauss(X, 1.0) - .10 * gauss(u, .30) * bot) * inside; keep(f"fold_{k}_{j}", e_)
        for o, q in ((2.7, .11), (3.25, .07)) if k[0] == "f" else ((.60 * d.l[0], .06),): u = zc - o + .14 * w1; dw += crease(u, .055, q) * bot * smooth(1.2, .8, np.abs(xn)) * inside; cre[m] = np.maximum(cre[m], .7 * gauss(u, .10) * bot * inside)     # crease at the root
        e, _, _ = cells(np.stack([X / .24, Y / .24, zc / (.155 + .03 * w1)], 1) + 40, seed + 11, .95); skin = (pillow(e, .38, 2.0) - .62) * lerp(.012, .007, smooth(.3, .9, gauss(zc - c1, 1.4))) * smooth(-.35, .1, yn); dw += skin * inside                     # plates of dry skin on the back
        e, _, _ = cells(np.stack([(X + .05 * w2) / .34, Y / .5, zc / .62], 1) + 60, seed + 12, .95); dw += (pillow(e, .30, 2.0) - .7) * .020 * bot * smooth(c2 + 1.6, c2 + .2, zc) * inside                                               # long cracks on the inside of the finger
        q = zc - c2; T = d.ltip; tip = smooth(.18 * T, .32 * T, q); under = smooth(.09, -.03, Y); pad = tip * under * inside; padm[m] = np.maximum(padm[m], pad); qc = .60 * T; ph = np.sqrt(((X + .10 * w1) / (.92 * kk)) ** 2 + ((q - qc + .16 * w1) / (1.45 * kk)) ** 2 + .02); phase[m] = np.where(pad > .02, ph * 1.0 / .135, phase[m]); dw += -.012 * pad * (1 - np.abs(np.cos(np.pi * ph / .135 * 1.0)) ** .7) * 0
        e, _, _ = cells(np.stack([X / .55, Y / .4, q / .30], 1) + 80, seed + 13, .95); dw += (pillow(e, .28, 2.0) - .72) * .016 * tip * smooth(.12, .3, Y) * inside; dw -= .022 * gauss(np.abs(X) / d.tipw - .66, .035 + .02 * w2) * tip * smooth(.1, .25, Y) * smooth(.92 * T, .75 * T, q) * inside                          # fine wrinkles on the back of the tip, a fold running along beside the nail
        q0, q1 = d.nq; nb = smooth(q0 - .25, q0, q) * smooth(q1 + .25, q1 + .02, q) * smooth(d.nw + .10, d.nw - .02, np.abs(X)) * smooth(.05, .2, Y) * inside; nailb[m] = np.maximum(nailb[m], nb); cut = (smooth(d.nw + .34, d.nw + .10, np.abs(X)) * smooth(q0 - .50, q0 - .05, q) * smooth(q1 - .2, q1 - 1.6, q) * (1 - nb) * smooth(.05, .2, Y)); dw += cut * .018 * (w2 - .2) * inside; out.setdefault("cuticle", np.zeros(n))[m] = np.maximum(out["cuticle"][m] if "cuticle" in out else 0, cut * inside)
        D[m] += dw; seg[m] = np.maximum(seg[m], smooth(.10, -.55, yn) * smooth(1.05, .55, np.abs(xn)) * np.clip(1 - gauss(zc - c1, .62) - gauss(zc - c2, .55), 0, 1) * smooth(c2 + .9, c2 - .1, zc) * inside); bare[m] = np.maximum(bare[m], inside); alongd[m] = np.where(inside > .5, zc, alongd[m])
    # ---- palm and the inner side of the wrist
    hand = smooth(-21.0, -9.5, z + 4.0 * fbm(V, .28, sd + 78, 3) + 1.2 * wob) * (1 - bare); palmz = smooth(-1.2, 1.6, z + 1.1 * wob); back = smooth(-.12, .32, face); pal = (1 - back); pm = pal * hand; bow = lambda x, *c: np.polyval(c[::-1], x); x = V[:, 0]; y = V[:, 1]; w1 = wob
    def line(pts, w, d, soft=0.0, r=.9, fade=.14):
        C, _ = curve(pts, 60); C = C[:, [0, 2]]; P2 = np.stack([x + .16 * w1 + .03 * fine, z + .16 * wob[::-1] * 0 + .14 * fbm(V, .8, sd + 77, 2)], 1); t, s_ = near(np.c_[P2, np.zeros(n)], np.c_[C, np.zeros(60)]); env = smooth(0, fade, s_) * smooth(1, 1 - fade, s_); return (crease(t, w, d) - soft * gauss(t, .42) + .35 * soft * gauss(t - .62, .34)) * env * pm
    L = R; k = 0 if R else .35
    for pts, w, d, so in (([(3.5, 0, 11.9), (2.2, 0, 11.4 - k), (.4, 0, 9.6), (-.1, 0, 7.0), (.35, 0, 4.0), (1.1, 0, 1.4)], .050, .135, .05), ([(-3.3, 0, 11.5), (-2.0, 0, 10.9), (-.9, 0, 9.0 - k), (-.75, 0, 6.6), (-1.1, 0, 3.9), (-1.6, 0, 2.0)], .048, .12, .045), ([(3.6, 0, 13.0), (1.6, 0, 12.7), (-.4, 0, 12.0 + k), (-2.2, 0, 12.3), (-3.6, 0, 13.0)], .046, .11, .04), ([(.2, 0, 11.9), (.15, 0, 9.9), (.3, 0, 8.0)], .045, .07, .02), ([(2.6, 0, 9.2), (1.7, 0, 7.6 + k), (1.5, 0, 5.2)], .05, .07, .02), ([(-2.4, 0, 8.8), (-1.9, 0, 7.0), (-2.2, 0, 5.0)], .05, .06, .02), ([(1.9, 0, 10.6), (.9, 0, 10.9), (-.3, 0, 10.4)], .05, .055, .02)): D += line(pts, w, d, so)
    for j, (z0, d, sl, cx, hw) in enumerate(((-.15, .11, .05, .2, 2.6), (.62, .07, -.10, -.9, 1.5), (-1.05, .08, .09, .8, 1.6), (-1.75, .04, -.05, -.5, 1.2))): t = z - z0 - .035 * x * x - sl * x + .34 * w1; g = (crease(t, .05, d) - .02 * gauss(t, .3)) * pal * smooth(1, .55, np.abs(x - cx) / hw) * (z < 4); D += g
    e, idc, _ = cells(np.stack([W[:, 0] / .55, W[:, 1] / .8, (W[:, 2] + .25 * W[:, 0] * np.sign(x)) / .34], 1) + 20, sd + 60, .95); D += (pillow(e, .34, 2.0) - .68) * .034 * pm; e2, _, _ = cells(np.stack([V[:, 0] / .26, V[:, 1] / .3, V[:, 2] / .20], 1) + 30, sd + 61, .95); D += (pillow(e2, .36, 2.0) - .62) * .013 * pm
    f = np.abs(((x * np.cos(.5) * np.sign(x) + z * .55) + .35 * w1) ); phase = np.where((padm < .02) & (pm * palmz > .2), f / .15, phase); out['palm'] = pm * palmz * (padm < .02)
    # ---- webs: folds fanning out of the fork, tight fine lines at the rim
    webm = np.zeros(n)
    for nme, sx, M in (("t1", 1, H.M1), ("t2", -1, H.M2)):
        J0 = H.J[nme]; root = J0[0] + A(-.9 * sx, .1, .8); u = V - root; th = np.arctan2(u[:, 0] * sx, u[:, 2]); r = np.hypot(u[:, 0], u[:, 2]); a1 = math.atan2((J0[1] - root)[0] * sx, (J0[1] - root)[2]); a0 = .16; in_ = smooth(a0 - .10, a0 + .12, th) * smooth(a1 + .05, a1 - .16, th) * smooth(2.6, 5.0, r) * smooth(9.6, 8.6, r) * (np.minimum(dist["f1"], dist["f2"]) > .3); w = in_ * smooth(.0, .5, dist[nme]); webm = np.maximum(webm, w)
        e, _, _ = cells(np.stack([(th + .035 * w1) / .115, r / 3.4, np.full(n, .5) + np.sign(face) * .8], 1) + 70, sd + 70, .9); g = (pillow(e, .36, 2.0) - .62); D += g * .050 * w; e_ = np.zeros(n) + g * .15 * w; keep(f"gather_{nme}", e_); e, _, _ = cells(np.stack([(th + .02 * w1) / .035, r / .9, np.full(n, .5)], 1) + 10, sd + 71, .9); D += (pillow(e, .3, 2) - .7) * .014 * w
    # ---- back of the hand and wrist under the coat
    for j, (z0, cx, hw, sl) in enumerate(((-.4, .5, 1.7, .08), (.35, -.8, 1.4, -.10), (1.0, .9, 1.2, .06))): t = z - z0 + .03 * x * x - sl * x + .36 * w1; g = crease(t, .08, .035) * back * smooth(1, .4, np.abs(x - cx) / hw) * (z < 5); D += g; e_ = g * 2.0 + .07 * gauss(t - .35, .25) * back * (z < 5) * smooth(3, 2.2, np.abs(x)); keep(f"wrist_back_{j}", e_)
    for M, sx in ((H.M1, 1), (H.M2, -1)): t = V - M; en = gauss(t[:, 2] - .2, 1.5) * gauss(t[:, 0], 1.5) * back; e, _, _ = cells(np.stack([t[:, 0] / 1.3, t[:, 1] / 1.3, (t[:, 2] + .1 * w1) / .36], 1) + 15, sd + 80 + sx, .9); g = (pillow(e, .4, 2.2) - .62) * .10 * en; D += g; keep(f"slack_{'f1' if sx > 0 else 'f2'}_0", g); keep(f"knob_{'f1' if sx > 0 else 'f2'}_0", .20 * gauss(t[:, 2] + .15, 1.0) * gauss(t[:, 0], 1.0) * back)
    e, _, _ = cells(np.stack([W[:, 0] / .42, W[:, 1] / .42, W[:, 2] / .62], 1), sd + 90, .95); D += (pillow(e, .34, 2.0) - .68) * .016 * back * (1 - bare)
    for tag in ("ten_f1", "ten_f2", "ten_t1", "ten_t2"):                                      # how each tendon stands up when its digit lifts
        e_ = np.zeros(n)
        for kind, tg, r, h, L_ in H.lines:
            if tg == tag: stroke(e_, V, L_, np.asarray(r) * .85, np.asarray(h), kind, m=44)
        keep(tag, -e_ * smooth(-14, -3, z))
    # ---- scars
    scar = np.zeros(n); SC = [([(.7, 2.2, 11.4), (-.4, 2.2, 9.7), (-1.9, 2, 8.3), (-2.9, 1.4, 7.6)], .16, .045), ([(3.1, 1.6, -17), (2.3, 2.2, -19.5), (1.4, 2.6, -20.6)], .15, .04), ([(-3.0, 2, -27.5), (-2.4, 2.4, -26.4)], .13, .03)] if R else [([(2.4, 1.9, 9.8), (1.6, 2.1, 8.9), (1.2, 2.1, 7.2)], .15, .04), ([(-1.6, 2.5, -14), (-.2, 2.6, -15.4), (1.0, 2.5, -15.6)], .15, .04)]
    base = lambda P: H.base(P)
    for pts, r, h in SC: C, _ = curve(snap(base, pts), 40); t, s_ = near(V, C); g = np.clip(1 - (t / (r * (1 + .5 * wob))) ** 2, 0, 1) * smooth(0, .12, s_) * smooth(1, .88, s_); scar = np.maximum(scar, g); D += -h * g + h * 1.0 * gauss(t - r * 1.35, r * .35) * smooth(0, .1, s_) * smooth(1, .9, s_)
    for k, zc_, x_, l in ((("f1", 4.6, .35, .75), ("f2", 14.2, -.3, .5), ("t1", 10.0, .1, .6)) if R else (("f2", 6.0, .2, .8), ("t1", 6.9, -.3, .55))):          # old cuts across the fingers
        m, zc, X, Y = loc[k]; u = (zc - zc_) - .55 * (X - x_); v = (X - x_) + .55 * (zc - zc_); g = gauss(u, .085) * smooth(l, l * .6, np.abs(v)) * (Y > 0); scar[m] = np.maximum(scar[m], g); D[m] += -.035 * g + .02 * gauss(np.abs(u) - .16, .07) * smooth(l, l * .6, np.abs(v)) * (Y > 0)
    fadein = smooth(-46, -39, z); D *= fadein
    V2 = V + N * D[:, None]; N2 = normals(V2, Q)
    # ---- how deep each point lies in a crease (blurred height difference) and how sharp
    a = Q.ravel(); b = np.roll(Q, -1, 1).ravel(); mm = a != b; a, b = a[mm], b[mm]; deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    def blur(f, it):
        for _ in range(it): f = .5 * f + .5 * (np.bincount(a, f[b], n) + np.bincount(b, f[a], n)) / deg
        return f
    S = V2.copy(); cav = np.zeros(n)
    for it, g in ((3, 1.0), (14, 1.0), (50, .7)):
        S = np.stack([blur(V2[:, i], it) for i in range(3)], 1); cav += g * ((S - V2) * N2).sum(1) / (.012 if it == 3 else .03 if it == 14 else .07)
    out.update(cavity=np.clip(cav, -4, 6), bare=bare, pad=padm, phase=phase, nailbed=nailb, scar=scar * fadein, web=webm, back=back, joint=joint_dark, relief=D, crease=np.clip(cre, 0, 1), seg=np.clip(seg, 0, 1))
    # ---- where the coat grows: the back, thinning out raggedly over the knuckles and into the webs, short and sparse on the inner wrist
    kn = np.where(x > 0, H.M1[2], H.M2[2]); edge = z - (kn - 1.3) + 1.1 * wob + .5 * fine + .9 * gauss(x, .8); coat = smooth(1.0, -.9, edge) * smooth(-.38, .22, face + .16 * wob); coat = np.where(z < 1.5, lerp(coat, np.maximum(coat, .55 + .45 * smooth(-.6, .2, face)), smooth(-1.0, -8.5, z + 1.8 * wob + .5 * fine)), coat)
    th = np.maximum(smooth(.30, .62, [0]) * 0, 0); inner = np.maximum(bare * (z > 5), smooth(.05, .55, webm)); coat = coat * (1 - smooth(.05, .75, np.where((dist["t1"] < dist["f1"]) & (dist["t2"] > .2) | (dist["t2"] < dist["f2"]) & (dist["t1"] > .2), bare, bare * 1.0))) * (1 - .85 * smooth(.35, .8, webm)) * (1 - smooth(.15, .5, scar))
    srt = np.sort(np.maximum(X_, 0), 1); out['fork'] = smooth(1.25, .25, srt[:, 1]) * (z > 3); soft = blur(coat, 260); edge_ = 4 * soft * (1 - soft); coat = np.clip(lerp(coat, soft, .85) + edge_ * (.30 * fbm(V, 1.5, sd + 79, 3) + .22 * wob), 0, 1); few = bare * smooth(.3, .7, back) * np.where(who < 2, smooth(6.0, 2.0, alongd), smooth(8.5, 5.0, alongd)) * (1 - joint_dark) * .10; out["coat"] = np.clip(np.maximum(coat, few * (scar < .2)), 0, 1)
    return V2, N2, out, moves, dist

# ---------- nails ----------
def nails(H, nu=44, nv=100):
    """Narrow dark blades, a thick closed plate each: {digit: (points, quads, along 0..1, across -1..1)}."""
    out = {}
    for i, (k, d) in enumerate(H.dig.items()):
        rng = np.random.default_rng(H.seed + 90 + i); q0, q1 = d.nq; q0 -= .28; x0 = np.linspace(0, d.Lc, len(d.tube.C)); C, U, Vv, T = d.tube.C, d.tube.U, d.tube.V, d.tube.T; at = lambda A_, z: np.stack([np.interp(z, x0, A_[:, j]) for j in range(3)], -1)
        u = np.linspace(-1, 1, nu); w = np.linspace(0, 1, nv); chip = np.zeros(nu); big = {"f1": (.35, .42, .30), "t1": (-.45, .30, .20), "f2": (.1, .25, .12), "t2": (.5, .28, .16)}[k]; big = big if H.right else (-big[0], big[1], big[2] * .6); chip += big[2] * np.clip(1 - ((u - big[0]) / big[1]) ** 2, 0, 1) ** .5 + .05 * np.abs(np.interp(u, np.linspace(-1, 1, 9), rng.normal(0, 1, 9))) + .85 * np.abs(u) ** 2.0
        out_ = []
        for top in (1, 0):
            WW, UU = np.meshgrid(w, u, indexing="ij"); end = q1 - chip[None] * 1.0; q = q0 + (end - q0) * WW; hw = d.nw * (1 + .06 * np.sin(np.pi * WW)) * lerp(1.0, .52, WW ** 2.2) * np.sqrt(np.clip(1 - np.clip((.34 - WW) / .36, 0, 1) ** 2, .02, 1)); X = UU * hw; b = lerp(np.interp(d.c[1] + q, x0, d.tube.b1), .50 * d.k * np.clip(1 - np.clip(.60 * d.ltip - q, 0, 9) ** 2.35 / (.5 * d.ltip) ** 2.35, 0, 1) ** (1 / 2.35), smooth(.25 * d.ltip, .5 * d.ltip, q)); rise = .105 + .125 * smooth(.25, 1, WW) - .27 * smooth(.20, 0, WW); arch = -.62 * X ** 2 / max(d.nw, .1); thick = lerp(.060, .105, WW) * (1 - .75 * np.abs(UU) ** 6); ridge = .0040 * np.cos(UU * 14 + 1.5 * np.sin(WW * 3 + i)) * (1 - UU ** 6) + .005 * np.sin(WW * 21 + UU * 2 + i) + .011 * np.interp(WW, np.linspace(0, 1, 9), rng.normal(0, 1, 9)) + .012 * np.exp(-(UU / .30) ** 2)
            if top: ln = np.linspace(q0, q1 + .05, 40); c_ = at(C, d.c[1] + ln); v_ = unit(at(Vv, d.c[1] + ln)); hh = np.linspace(.05, 1.1, 60); g_ = H.field((c_[:, None] + v_[:, None] * hh[None, :, None]).reshape(-1, 3)).reshape(40, 60); i_ = np.argmax(g_ > 0, 1); y_ = hh[i_ - 1] + (hh[1] - hh[0]) * (0 - g_[np.arange(40), i_ - 1]) / np.maximum(g_[np.arange(40), i_] - g_[np.arange(40), i_ - 1], 1e-6); y_ = np.convolve(np.r_[y_[:1].repeat(4), y_, y_[-1:].repeat(4)], np.ones(9) / 9, "valid"); prof = (ln, y_)
            b = np.interp(q, *prof); h = b + rise + arch + (thick + ridge if top else -thick * .3) - .10 * smooth(.86, 1.0, WW) * (1 if top else .25) * .35; Cc, Uc, Vc = at(C, d.c[1] + q), unit(at(U, d.c[1] + q)), unit(at(Vv, d.c[1] + q)); out_.append(Cc + Uc * X[..., None] + Vc * h[..., None])
        P = np.concatenate([o.reshape(-1, 3) for o in out_]); g = np.arange(nv * nu).reshape(nv, nu); g2 = g + nv * nu; f = lambda e: np.stack([e[:-1, :-1], e[:-1, 1:], e[1:, 1:], e[1:, :-1]], -1).reshape(-1, 4); st = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); Qd = np.concatenate([f(g), f(g2)[:, ::-1], st(g2[0], g[0]), st(g[-1], g2[-1]), st(g[:, 0], g2[:, 0]), st(g2[:, -1], g[:, -1])])
        N = normals(P, Qd); Qd = Qd if (N[: nv * nu] @ d.up).mean() > 0 else Qd[:, ::-1]; WW, UU = np.meshgrid(w, u, indexing="ij"); out[k] = (P, Qd, np.tile(WW.ravel(), 2), np.tile(UU.ravel(), 2))
    return out

def weights(H, V, dist):
    """How far each point follows: twist of the forearm, bend of the wrist, then up to three joints of one digit. Shares 0..1 along the chain."""
    z = V[:, 2]; tw = np.interp(z, [-59, -50, -28, -7, 0], [.02, .08, .48, .90, 1.0]); wr = smooth(-3.6, 2.4, z); names = list(dist); pal = H.palm(V); fm = np.minimum(dist["f1"], dist["f2"]); G = np.zeros((len(V), 3), np.float32); who = np.full(len(V), -1, np.int32); best = np.zeros(len(V))
    for i, k in enumerate(names):
        J = H.J[k]; o = {"f1": "f2", "f2": "f1"}.get(k); ax0 = unit(J[1] - J[0])
        if k[0] == "f": share = smooth(-1.1, 1.1, dist[o] - dist[k]) * smooth(-1.7, 1.8, (V - J[0]) @ unit(ax0 + A(0, 0, 1))) * (1 - smooth(1.0, -.4, dist["t1"] - dist[k] + .6) * smooth(.8, 0, dist["t1"])) * (1 - smooth(1.0, -.4, dist["t2"] - dist[k] + .6) * smooth(.8, 0, dist["t2"]))
        else:                                                                                  # thumbs: the web between is shared out smoothly from the thumb to the hand
            sx = 1 if k == "t1" else -1; root = J[0] + A(-.9 * sx, .1, .8); u = V - root; th = np.arctan2(u[:, 0] * sx, u[:, 2]); a1 = math.atan2((J[1] - root)[0] * sx, (J[1] - root)[2]); share = smooth(.02, a1 * .93, th) * smooth(-2.4, 2.2, (V - J[0]) @ ax0) * (z > -.5) * (V[:, 0] * sx > -.3); r = np.linalg.norm(V - J[0] - ((V - J[0]) @ ax0)[:, None] * ax0, axis=1); share = np.where(((V - J[0]) @ ax0) > .75 * np.linalg.norm(J[1] - J[0]), np.where(dist[k] < fm, np.maximum(share, smooth(1.6, .3, dist[k])), share), share) * smooth(.4, 1.4, fm - np.minimum(dist[k], fm) + .55)
        b1 = smooth(-1.25, 1.25, (V - J[1]) @ unit(unit(J[1] - J[0]) + unit(J[2] - J[1]))); b2 = smooth(-1.0, 1.0, (V - J[2]) @ unit(unit(J[2] - J[1]) + unit(J[3] - J[2]))); near_ = smooth(1.2, .4, dist[k]); m = share > np.maximum(best, 1e-4); who[m] = i; best = np.maximum(best, share); G[m] = np.stack([share, share * b1 * near_, share * b1 * b2 * near_], 1)[m]
    return tw.astype(np.float32), wr.astype(np.float32), who, G
def run(side="R", h=.05):
    t = time.time(); H = Hand(side); print(f"{side}: planned, {time.time() - t:.0f} s", flush=True)
    V, Q = mesh(H.field, A(-15, -10, -52.0), A(16, 9, 45), h, size=lambda P: np.where(P[:, 2] < -9, 2 * h, h), lmax=5, say=f"{side} skin"); keep = V[:, 2] > -51.9; ok = keep[Q].all(1); Q = Q[ok]; used = np.unique(Q); re = np.full(len(V), -1); re[used] = np.arange(len(used)); V, Q = V[used], re[Q]
    N0 = normals(V, Q); V2, N2, M, moves, dist = finish(H, V, Q); tw, wr, who, G = weights(H, V, dist); d = dict(v=V2.astype("f4"), q=Q.astype("i4"), n0=N0.astype("f4"), twist=tw, wrist=wr, who=who, joint_w=G, digits=np.array(DIG)); d.update({"m_" + k: a.astype("f4") for k, a in M.items()})
    for k, (i, a) in moves.items(): d["i_" + k], d["a_" + k] = i, a
    for k, (p, q, w, u) in nails(H).items(): d[f"nail_{k}/v"], d[f"nail_{k}/q"], d[f"nail_{k}/w"], d[f"nail_{k}/u"] = p.astype("f4"), q.astype("i4"), w.astype("f4"), u.astype("f4")
    f = CACHE / f"sculpt_{side}.npz"; np.savez(f, **d); print(f"{side}: {len(V2):,} points, {len(Q):,} quads, {len(moves)} moving fields, {f.stat().st_size / 1e6:.0f} MB, {time.time() - t:.0f} s", flush=True)
if __name__ == "__main__":
    import sys; run(sys.argv[1] if len(sys.argv) > 1 else "R", float(sys.argv[2]) if len(sys.argv) > 2 else .05)
