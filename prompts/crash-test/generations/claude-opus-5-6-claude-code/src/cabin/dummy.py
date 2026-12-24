"""The crash test dummy -> parts/dummy.blend.   nice -n 10 blender -b --factory-startup -t 8 -P cabin/dummy.py"""
import sys; sys.path.insert(0, '/work/crash/cabin')
from pose import *
fresh(); C = coll('dummy'); T0 = time.time(); GAP = .0020
def add(name, m, material, group='dummy', mover='body'): put(C, name, m, material, group, mover); print(f'{name:22s} {len(m.v):6d}  {time.time() - T0:5.1f} s', flush=True)
def bounds(pts, pad): p = np.asarray(pts); return p.min(0) - pad, p.max(0) + pad
def minus(d, *cuts, k=.004):
    for c in cuts: d = smax(d, -c, k)
    return d
def dowel(a, b, r, ball=None):
    """round peg from a to b, with a ball (centre, radius) on it"""
    def f(P):
        d = cyl(P, a, b, r, .003)
        return d if ball is None else smin(d, sph(P, *ball), .004)
    return f
PEGS = {}
def peg(name, a, b, r, ball=None, step=.0035, material='dummy_dark', mover='body'):
    a, b = np.asarray(a, float), np.asarray(b, float); f = dowel(a, b, r, ball); PEGS[name] = f; R = max(r, ball[1] if ball else 0); lo, hi = bounds([a, b] + ([ball[0]] if ball else []), R + .008); add('peg_' + name, nets(f, lo, hi, step), material, 'peg', mover); u_ = unit(b - a) * .004; f2 = dowel(a - u_, b + u_, r, ball); return lambda P: f2(P) - GAP

# ------------------------------------------------------------------ head. Local cm: a forward, s to the dummy's left, u up
def hl(P): Q = (P - HC) * 100; return np.stack([-Q[:, 0], -Q[:, 1], Q[:, 2]], 1)
def hw(a, s, u): return HC + V3(-a, -s, u) / 100
EYE = (6.10, 3.14, .55); ER = 1.27                                                             # eyeball: centre and radius
def head(P):
    q = hl(P); a, s, u = q.T; m = np.stack([a, np.abs(s), u], 1)
    d = ell(m, (-1.3, 0, 3.6), (9.7, 7.6, 9.35)); d = smin(d, ell(m, (3.0, 0, 4.4), (5.8, 6.3, 5.7)), 2.5)                # skull, forehead
    d = smin(d, ell(m, (2.0, 0, -2.6), (6.3, 5.8, 6.4)), 3.0)                                                             # face block
    d = smin(d, chain(m, [(-1.2, 4.9, -2.6), (.3, 4.65, -5.3), (4.9, 2.1, -7.5), (6.4, 0, -7.7)], [1.5, 1.45, 1.4, 1.5]), 2.3)   # jaw
    d = smin(d, ell(m, (7.0, 0, -7.45), (1.75, 2.1, 1.5)), 1.4)                                                           # chin
    d = smin(d, ell(m, (5.4, 4.2, -1.4), (2.3, 1.75, 1.45)), 1.8)                                                       # cheekbones
    d = smin(d, chain(m, [(8.15, .9, 2.15), (7.95, 2.6, 2.75), (6.5, 4.75, 2.25)], [.62, .72, .6]), 1.25)               # brow ridge
    d = smax(d, -ell(m, (8.90, 3.15, .68), (2.0, 2.10, 1.22)), .9)                                                        # eye sockets
    d = smin(d, ell(m, (6.03, EYE[1], EYE[2] + .06), (1.60, 1.78, 1.42)), .25)                                           # lids, a shell over the eyeball
    e = np.sqrt((a - EYE[0]) ** 2 + (np.abs(s) - EYE[1]) ** 2 + (u - EYE[2]) ** 2); x = np.abs(s) - EYE[1]; w = np.maximum(1 - (np.abs(x) / 1.52) ** 2.1, -.5)
    slit = np.maximum(np.maximum((u - EYE[2] - .53 * w) * .85, (EYE[2] - .52 * w - u) * .85), np.maximum(np.abs(x) - 1.52, EYE[0] + .3 - a)); d = smax(d, -slit, .07); d = smax(d, -(e - ER - .035), .05)   # almond opening, and the hollow the eyeball sits in
    d = smin(d, ell(m, (6.05, 0, -4.7), (2.35, 2.9, 2.3)), 1.3)                                                         # mouth area
    n = cap(m, (7.95, 0, 2.3), (9.75, 0, -1.5), .50, .84); n = smin(n, ell(m, (9.0, .98, -1.98), (.95, .66, .62)), .45); n = smin(n, ell(m, (9.75, 0, -1.75), (1.0, .92, .80)), .5); d = smin(d, n, .75)
    d = smax(d, -ell(m, (9.35, .52, -2.62), (.42, .26, .30)), .18)                                                      # nostrils, only a hint
    d = smin(d, ell(m, (7.95, .55, -4.08), (.74, 1.5, .50)), .35); d = smin(d, ell(m, (7.8, 0, -5.22), (.8, 1.75, .60)), .35); d = smax(d, -cap(m, (8.85, 0, -2.9), (8.95, 0, -3.55), .22, .26), .4)   # lips, groove under the nose
    s = np.abs(s); line = np.maximum(np.abs(u + 4.62) - .055, np.maximum(s - 2.35, 7.75 - .16 * s * s - a)); d = smax(d, -line, .30); d = smax(d, -sph(m, (7.50, 2.40, -4.645), .13), .30)          # level mouth
    ear = smin(ell(m, (-1.5, 7.2, .2), (1.75, .75, 2.7)), ell(m, (-1.2, 6.95, -1.7), (1.05, .8, 1.35)), .5); ear = smax(ear, -ell(m, (-.95, 8.2, .5), (1.05, .75, 1.65)), .3); ear = smax(ear, -ell(m, (-.6, 7.75, -.5), (.6, .5, .7)), .3); d = smin(d, ear, .4)
    return smax(d, -9.25 - u, .8) / 100
def collar(P): r = np.hypot(P[:, 0] - PIV[0], P[:, 1] - PIV[1]); return smax(r - .0475, P[:, 2] - 1.099, .004)
pg_h = peg('neck_head', (PIV[0], Y0, 1.062), (PIV[0], Y0, 1.160), .013, ((PIV[0], Y0, 1.112), .021), .003)
def seam(P): a, s, u = hl(P).T; return smax(a + 4.9, -(u + .9), .5) / 100                    # < 0 inside the skull cap
def f_front(P): return smax(minus(head(P), collar(P), pg_h(P)), -(seam(P) - .0007), .0022)
def f_cap(P): return smax(minus(head(P), pg_h(P)), seam(P) + .0007, .0022)
EB = [(0, -ER)] + [(ER * math.sin(t), -ER * math.cos(t)) for t in np.linspace(.12, math.pi - .47, 20)] + [(.575, 1.115), (.550, 1.088), (.45, 1.140), (.35, 1.172), (.275, 1.188), (.255, 1.165), (.250, .98), (.247, .78), (.240, .60), (.18, .575), (.06, .57)]     # turned eyeball with a shallow iris and a drilled pupil
def steps(*seg): return np.unique(np.concatenate([np.arange(a, b, s) for a, b, s in seg]).round(6))
gx = steps((HC[0] - .118, HC[0] - .080, .0019), (HC[0] - .080, HC[0] - .055, .0013), (HC[0] - .055, HC[0] - .05, .0019), (HC[0] - .05, HC[0] + .125, .0036)); gy = Y0 + steps((-.092, -.054, .0032), (-.054, -.048, .0019), (-.048, -.014, .0013), (-.014, .014, .0019), (.014, .048, .0013), (.048, .054, .0019), (.054, .095, .0032)); gz = HC[2] + steps((-.10, -.09, .003), (-.09, -.004, .0019), (-.004, .016, .0012), (.016, .034, .0019), (.034, .14, .0036))
add('head_front', nets(f_front, (gx[0], gy[0], gz[0]), (gx[-1], gy[-1], gz[-1]), (gx, gy, gz)), 'dummy_yellow', mover='dummy_head')
add('head_cap', nets(f_cap, HC + V3(.03, -.09, -.03), HC + V3(.125, .09, .14), .0036), 'dummy_yellow', mover='dummy_head')
for s in (1, -1): add(f'eye_{"L" if s > 0 else "R"}', lathe([(r_ / 100, z_ / 100) for r_, z_ in EB], hw(EYE[0], EYE[1] * s, EYE[2]), (-1, 0, 0), 40), 'dummy_yellow', mover='dummy_head')
for s in (1, -1):
    add(f'disc_temple_{"L" if s > 0 else "R"}', disc(head, hw(2.6, 7 * s, 4.1), (-.10, -s, .10), .026), ['sticker_yellow', 'sticker_black'], mover='dummy_head')
def screw(name, f, c, n, r=.0055, mover='body', material='aluminum'):
    F = frame(n); w = np.asarray(c, float)[None] + F[:, 2] * .04
    for _ in range(60): w = w - F[:, 2] * f(w)[:, None] * .8
    add(name, lathe([(r * .75, -.004), (r, -.003), (r, .0006), (r * .9, .0014), (r * .55, .0014), (r * .5, -.0006), (r * .1, -.0006)], w[0], F[:, 2], 20), material, mover=mover)
for s in (1, -1): screw(f'head_screw_{s}', head, hw(-9, 3.6 * s, 4.0), (1, -s * .35, .1), .005, 'dummy_head'); screw(f'head_screw_low_{s}', head, hw(-8, 4.4 * s, .8), (1, -s * .6, -.1), .005, 'dummy_head')

# ------------------------------------------------------------------ neck: rubber discs between metal plates
nc = [V3(2.660, Y0, .970), V3(2.6535, Y0, .9945), V3(2.6435, Y0, 1.0185), V3(2.6315, Y0, 1.0415), V3(2.621, Y0, 1.0635), V3(2.615, Y0, 1.0875)]; na = [unit(V3(-math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) for a in (12, 17, 22, 24, 17, 0)]; np_ = nc
def neckf(P, grow=.0025): return np.minimum.reduce([cap(P, nc[i], nc[i + 1], .0455 + grow) for i in range(5)])
def neckd(P):
    d = np.minimum.reduce([cap(P, nc[i], nc[i + 1], .033) for i in range(5)])
    for c, a in zip(nc, na): d = smin(d, cyl(P, c - a * .0088, c + a * .0088, .0445, .0055), .003)
    return smax(smax(d, P[:, 2] - 1.0965, .002), -.0125 - (P - nc[0]) @ na[0], .002)
peg('neck_chest', nc[0] - na[0] * .05, nc[0] + na[0] * .03, .014, step=.0036)
neck = nets(lambda P: minus(neckd(P), pg_h(P), PEGS['neck_chest'](P) - GAP, k=.002), V3(2.56, Y0 - .055, .945), V3(2.715, Y0 + .055, 1.107), .0036)
for i in range(5): add(f'neck_plate_{i}', lathe([(.030, -.0016), (.0405, -.0016), (.0411, -.001), (.0411, .001), (.0405, .0016), (.030, .0016)], (nc[i] + nc[i + 1]) / 2, na[i] + na[i + 1], 40), 'aluminum')
add('neck', neck, 'dummy_dark')

# ------------------------------------------------------------------ arms: joints first
def two_bone(S, W, a, b, pole):
    d = W - S; L = np.linalg.norm(d); u = d / L; x = (L * L + a * a - b * b) / (2 * L); h = math.sqrt(max(a * a - x * x, 1e-6)); p = np.asarray(pole, float); p = unit(p - u * (p @ u)); return S + u * x + p * h
ARM = {}
for side, s in (('L', 1), ('R', -1)):
    th = math.radians(166 if s > 0 else 17); P = rim(th); o = unit(P - WC); T = unit(np.cross(WN, o)) * s * -1; T = T if T[2] > 0 else -T; W = P + WN * .099 + o * .031 - T * .008; S = tw(0, 19.2 * s, 31.6); E = two_bone(S, W, .285, .245, (.05, -.32 * s, -1)); ARM[side] = dict(P=P, o=o, T=T, W=W, S=S, E=E, s=s); print(side, 'elbow', E.round(3), 'wrist', W.round(3), 'shoulder', S.round(3))
def armf(q):
    """upper arm without its cuts"""
    S, E, s = q['S'], q['E'], q['s']; u = unit(E - S); out = V3(0, -s, 0)
    return lambda P: smin(smin(sph(P, S, .0575), cap(P, S + u * .05 + out * .004, S + u * .17, .050, .045), .03), cap(P, S + u * .16, E, .045, .0420), .03)
def joint_cut(P, J, d, off): return (J - P) @ d + off                                             # > 0 on the joint side of the plane: use with smax
def cutend(f, J, d, off, ball, k=.010):
    """f, cut square 'off' before the joint J (d points away from the joint into the limb), hollowed for the ball"""
    return lambda P: minus(smax(f(P), off - (P - J) @ d, k), sph(P, J, ball + GAP), k=.005)
# ------------------------------------------------------------------ torso
pc = peg('chest_abdomen', tw(0, 0, 15), tw(0, 0, 25.5), .018); pp = peg('abdomen_pelvis', tw(0, 0, 3.2), tw(0, 0, 9), .018)
P_neck = lambda P: PEGS['neck_chest'](P) - GAP
sho = {}
for side, q in ARM.items(): s = q['s']; sho[side] = peg(f'shoulder_{side}', tw(0, 10.5 * s, 31.0), q['S'] + V3(0, -s * .012, 0), .015, (tw(0, 13.6 * s, 31.2), .0235))
hipp = {s: peg(f'hip_{"L" if s > 0 else "R"}', tw(0, 1.5 * s, 0), hipj(s) + V3(0, -s * .02, 0), .016, (tw(0, 3.4 * s, 0), .022)) for s in (1, -1)}
def f_chest(P):
    d = minus(chest_raw(P), neckf(P, .0055), abdo(P) - .003, k=.006)
    for q in ARM.values(): d = smax(d, -(armf(q)(P) - .0035), .006)
    return minus(d, pc(P), P_neck(P), sho['L'](P), sho['R'](P), k=.003)
lo, hi = tw(0, 0, 25) - V3(.15, .20, .16), tw(0, 0, 25) + V3(.15, .20, .16); add('chest', nets(f_chest, lo, hi, (.0066, .0072, .0060)), 'dummy_yellow')
add('abdomen', nets(lambda P: minus(smax(smax(abdo(P), .003 - thighf(1)(P), .004), .003 - thighf(-1)(P), .004), pc(P), pp(P), k=.003), tw(0, 0, 11.6) - V3(.12, .145, .115), tw(0, 0, 11.6) + V3(.12, .145, .115), .0082), 'dummy_dark')
def f_pel(P):
    d = minus(pel_raw(P), abdo(P) - .003, thighf(1)(P) - .0035, thighf(-1)(P) - .0035, k=.006); return minus(d, pp(P), hipp[1](P), hipp[-1](P), k=.003)
add('pelvis', nets(f_pel, HIP - V3(.15, .2, .13), HIP + V3(.15, .2, .13), .0078), 'dummy_yellow')

# ------------------------------------------------------------------ arms and hands
for side, q in ARM.items():
    S, E, W, s = q['S'], q['E'], q['W'], q['s']; u, w = unit(E - S), unit(W - E); BE, BW = .0340, .0215; pe = peg(f'elbow_{side}', E - u * .085, E, .012, (E, BE)); fe = PEGS[f'elbow_{side}']; pew = lambda P, E=E, w=w: cyl(P, E, E + w * .085, .012, .003) - GAP
    f1 = lambda P, E=E, w=w, fe=fe: smin(fe(P), cyl(P, E, E + w * .08, .012, .003), .004); o = C.objects.get(f'peg_elbow_{side}'); bpy.data.objects.remove(o); lo, hi = bounds([E, E - u * .085, E + w * .085], .045); add(f'peg_elbow_{side}', nets(f1, lo, hi, .0038), 'dummy_dark', 'peg')
    ua = armf(q); uc = cutend(ua, E, -u, .014, BE); f = lambda P: minus(uc(P), pe(P), sho[side](P), k=.003); lo, hi = bounds([S, E], .068); add(f'upper_arm_{side}', nets(f, lo, hi, .0062), 'dummy_yellow')
    fa = lambda P: smin(cap(P, E, E + w * .09, .0415, .044), cap(P, E + w * .09, W, .042, .0275), .02); fc = cutend(fa, E, w, .012, BE); fd = cutend(fc, W, -w, .0115, BW); g = lambda P: minus(smax(fd(P), -(uc(P) - .003), .004), pew(P), cyl(P, W - w * .06, W, .009, .002) - GAP, k=.003); lo, hi = bounds([E, W], .055); add(f'forearm_{side}', nets(g, lo, hi, .0055), 'dummy_yellow')
    add(f'disc_shoulder_{side}', disc(ua, S + V3(0, -s * .03, .004), (-.12, -s, .16), .030), ['sticker_yellow', 'sticker_black'])
    # hand on the rim: t along the rim (up), n to the driver, o outwards
    P0, T, O = q['P'], q['T'], q['o']; at = lambda n, o, t: P0 + WN * n + O * o + T * t; hd = unit(at(.03, .033, 0) - W); fs = []
    for i, t in enumerate((.0325, .0108, -.0108, -.0315)):
        l = (.96, 1.06, 1.0, .84)[i]; r = (.0083, .0086, .0083, .0074)[i]; b = (0, .003, .001, -.004)[i]
        fs.append(([at(.042, .0335, t * .92), at(.019 - b, .0345, t), at(-.0235 - b, .0195 + b, t * 1.05), at(-.0255, -.0095 * l, t * 1.03), at(-.0085 / l, -.0245, t * .98)], [r * 1.02, r * 1.10, r * .99, r * .95, r * .84]))
    th_ = [([at(.074, .025, .022), at(.049, .013, .0405), at(.0245, .002, .052), at(.0165, -.0135, .0635), at(.0145, -.0225, .069)], [.0140, .0118, .0102, .0096, .0082])]
    def finger(P, p, r):
        d = chain(P, p, r, .003)
        for k in range(1, len(p) - 1): x = unit(p[k + 1] - p[k - 1]); e = np.abs((P - p[k]) @ x); near_ = np.linalg.norm(P - p[k], axis=1) < r[k] * 1.7; d = d + np.where(near_, .0009 * np.exp(-(e / .0016) ** 2), 0)      # a fine crease at every joint
        return d
    def handf(P):
        Q = P - P0; L = np.stack([Q @ WN, Q @ O, Q @ T], 1); k = np.clip((L[:, 0] - .015) / .07, 0, 1); L2 = L.copy(); L2[:, 2] = (L[:, 2] + .002 * k) / (1 - .22 * k); L2[:, 1] = L[:, 1] - .0315 + .0035 * (L[:, 2] / .04) ** 2; d = box(L2, (.0525, 0, .0), (.0375, .0135, .0405), .0125); d = smin(d, chain(L, [(.076, .032, -.001), (.100, .031, -.008)], [.0255, .0275]), .02); fd = None
        for p, r in fs: e = finger(P, p, r); fd = e if fd is None else np.minimum(fd, e)
        d = smin(d, fd, .005); return smin(d, finger(P, *th_[0]), .009)
    ring = lambda P: np.hypot(np.linalg.norm((P - WC) - ((P - WC) @ WN)[:, None] * WN, axis=1) - WR, (P - WC) @ WN) - RIM - .0024
    hf = lambda P: minus(smax(cutend(handf, W, hd, .0135, BW)(P), -(fc(P) - .003), .003), ring(P), cyl(P, W, W + hd * .05, .009, .002) - GAP, k=.0025); lo, hi = bounds(np.concatenate([p for p, _ in fs] + [th_[0][0], [W]]), .032); add(f'hand_{side}', nets(hf, lo, hi, .0029), 'dummy_yellow')
    f1 = lambda P: smin(smin(sph(P, W, BW), cyl(P, W - w * .055, W, .009, .002), .003), cyl(P, W, W + hd * .046, .009, .002), .003); lo, hi = bounds([W - w * .06, W, W + hd * .055], .032); add(f'peg_wrist_{side}', nets(f1, lo, hi, .003), 'dummy_dark', 'peg')

# ------------------------------------------------------------------ legs
for s, side in ((1, 'L'), (-1, 'R')):
    H, K = hipj(s), KNEE[s]; u = unit(K - H); O = V3(1.892, K[1] + (.012 if s > 0 else -.0), .325); d_, up = V3(-.894, 0, .447), V3(.447, 0, .894); fl = lambda P, O=O: np.stack([(P - O) @ d_, (P - O)[:, 1], (P - O) @ up], 1) * 100; A = O + d_ * .055 + up * .085; w = unit(A - K); BK, BA = .0465, .0275
    pk_ = lambda P, L=.11: smin(smin(sph(P, K, BK), cyl(P, K - u * L, K, .015, .003), .004), cyl(P, K, K + w * L, .015, .003), .004); pk = pk_; pkc = lambda P: pk_(P, .114) - GAP; lo, hi = bounds([K, K - u * .11, K + w * .11], .056); add(f'peg_knee_{side}', nets(pk, lo, hi, .0045), 'dummy_dark', 'peg')
    pa_ = lambda P, L=1: smin(smin(sph(P, A, BA), cyl(P, A - w * .075 * L, A, .011, .003), .004), cyl(P, A, A + (d_ * .02 - up * .045) * L, .011, .003), .004); pa = pa_; pac = lambda P: pa_(P, 1.06) - GAP; lo, hi = bounds([A - w * .08, A - up * .05], .04); add(f'peg_ankle_{side}', nets(pa, lo, hi, .0042), 'dummy_dark', 'peg')
    tf = thighf(s); tc = cutend(tf, K, -u, .018, BK); f = lambda P: minus(tc(P), hipp[s](P), pkc(P), k=.003); lo, hi = bounds([H, K], .09); add(f'thigh_{side}', nets(f, lo, hi, .0088), 'dummy_yellow')
    calf = unit(np.cross(w, [0, 1, 0])); calf = calf if calf[2] < 0 else -calf; sf = lambda P: smin(cap(P, K, A, .057, .0365), cap(P, K + w * .08 + calf * .010, K + w * .19 + calf * .004, .046, .036), .03); sc_ = cutend(cutend(sf, K, w, .016, BK), A, -w, .012, BA)
    def foot(P):
        q = fl(P); d = chain(q, [(3.0, 0, 3.6), (9, 0, 4.0), (17.5, 0, 2.9), (22.5, 0, 2.2)], [3.5, 3.4, 2.9, 2.3], 2); d = smin(d, ell(q, (17.2, 0, 2.2), (5.6, 4.7, 2.7)), 2); d = smin(d, cap(q, (5.0, 0, 5), (5.5, 0, 9.5), 3.7, 3.5), 2.5); return d / 100
    g = lambda P: minus(smax(sc_(P), -(tc(P) - .003), .004), pkc(P), pac(P), k=.003); lo, hi = bounds([K, A], .066); add(f'shin_{side}', nets(g, lo, hi, .0072), 'dummy_yellow')
    ff = lambda P: minus(smax(smax(smax(foot(P), (1.0 - fl(P)[:, 2]) / 100, .003), (fl(P)[:, 2] - 9.0) / 100, .005), -(sf(P) - .003), .004), sph(P, A, BA + GAP), pac(P), k=.003); lo, hi = bounds([O, O + d_ * .25, A], .06); add(f'foot_{side}', nets(ff, lo, hi, .0062), 'dummy_yellow')
    so = lambda P: smax(smax(foot(P) - .0015, (fl(P)[:, 2] - .95) / 100, .002), (-.25 - fl(P)[:, 2]) / 100, .003); add(f'sole_{side}', nets(so, lo, hi, .0055), 'dummy_dark')
fch = lambda P: chest_raw(P)
for s in (1, -1): screw(f'chest_screw_{s}', fch, tw(3, 7.6 * s, 35.0), TA * .55 + TS * s * .1 + TU * .8, .0065); screw(f'chest_screw_low_{s}', fch, tw(7, 11.0 * s, 17.6), TA + TS * s * .9 - TU * .2, .0065)
for side, q in ARM.items(): s = q['s']; w = unit(q['W'] - q['E']); x = unit(np.cross(w, TS * s)); fa = lambda P, q=q, w=w: smin(cap(P, q['E'], q['E'] + w * .09, .0415, .044), cap(P, q['E'] + w * .09, q['W'], .042, .0275), .02); screw(f'forearm_screw_{side}', fa, q['E'] + w * .062, TS * s * 1.0 + V3(0, 0, .25), .0055); u = unit(q['E'] - q['S']); screw(f'arm_screw_{side}', armf(q), q['S'] + u * .215, TS * s + V3(0, 0, .15), .0055)
for s, side in ((1, 'L'), (-1, 'R')): u = unit(KNEE[s] - hipj(s)); screw(f'thigh_screw_{side}', thighf(s), hipj(s) + u * .34, TS * s + V3(0, 0, .5), .0065)
n = sum(len(o.data.vertices) for o in C.objects); print('dummy', len(C.objects), 'parts', n, 'vertices', f'{time.time() - T0:.0f} s'); save(C, 'dummy')
