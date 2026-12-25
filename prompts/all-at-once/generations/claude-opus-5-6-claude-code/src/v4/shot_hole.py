# since 24 Dec 21:50: up to H.T0 = 22.4 s as shot_filmd.py; then the worlds circle, become a black hole and it eats the forest (hole.py). Made by mk_shot.py
# the whole film: every drop has a resting place, a waking time, a way into the air and a way back into the one. STATE=film
import plan as PL, way, clock as CK
EXPO = .5; q = np.random.default_rng(21); N = PL.N; WT = np.zeros(PL.N); WT[np.load(ROOT + 'order_v1.npz')['order']] = CK.wake_times()      # who lights up when: wake_make.py takes those the camera sees at that beat
dg = bpy.context.evaluated_depsgraph_get()
def top1(x, y_, hi=.12):
    h = float(height(x, y_)); ok, p, *_ = S.ray_cast(dg, Vector((x, y_, h + hi)), Vector((0, 0, -1))); return min(max(p[2], h + .012), h + .062) if ok else h + .02
def top(x, y_, w=.0035): return float(np.sort([top1(x + a_, y_ + b_) for a_ in np.linspace(-w, w, 6) for b_ in np.linspace(-w, w, 6)])[-5])
# ---- the first drop and its neighbours, as in the still
NEAR = [(-.0098, -.006, .0036, 1), (.0215, .002, .0030, 2), (-.0060, -.004, .0022, 4), (-.0245, .010, .0021, 3), (.0145, .021, .0015, 5), (.0305, .008, .0019, 1), (-.0035, .024, .0013, 0), (.0085, -.020, .0026, 3), (-.0330, -.012, .0026, 4), (.0240, .020, .0012, 2), (-.0160, .022, .0010, 5), (-.0420, .004, .0024, 2), (.0430, -.012, .0026, 0), (.0110, -.040, .0030, 1), (-.0260, -.036, .0030, 5)]
CACHE = ROOT + 'rest_v1.npz'; KEPT = np.load(CACHE) if os.path.exists(CACHE) else None      # measuring the moss takes a minute: the first start writes it down, delete the file when the moss changes
HT = top(0, 0, .012) if KEPT is None else float(KEPT['HT']); RM = .0056; RE = .0086; C0 = np.array([.0064, .012, HT + .0121])
def stem(k, x, y_, h, sd):
    V, F, C, tip = moss.stalk(sd, h); F = [tuple(z) if len(z) == 4 else (*z, z[-1]) for z in F]; o = mesh(f"stalk_{k}", V, np.array(F), (MS,), C); o.location = (x, y_, float(height(x, y_)) + .006)
rest = np.zeros((N, 3)); r0 = np.zeros(N); kind = q.integers(0, 6, N); turn = .06 * (q.random(N) - .5) % 1.; rest[0], r0[0], kind[0] = C0, RM, 0
for j, (x, y_, w, k) in enumerate(NEAR, 1): rest[j], r0[j], kind[j] = (x, y_, (min(top(x, y_), HT + .003) if KEPT is None else 0.) + w * .70), w, k
m = len(NEAR) + 1; n = N - m; rad = .045 + 11.5 * (np.arange(n) / n) ** 1.05 * q.uniform(.55, 1.3, n); th = -math.pi / 2 + q.normal(0, .95, n) * np.where(rad < .5, 2.2, 1.); x, y_ = rad * np.cos(th), rad * np.sin(th) + .02
for j in range(n if KEPT is None else 0): w = float(np.clip(.0021 * math.exp(q.normal(0, .35)) * (1 + min(rad[j], 5) * .55), .0010, .0095)); rest[m + j], r0[m + j] = (x[j], y_[j], (top1(x[j], y_[j]) if rad[j] < .9 else float(height(x[j], y_[j])) + .034 + .006 * math.sin(j * 2.4)) + w * .6), w
for k, v in enumerate(((-.026, -.016, .043, 5), (.034, -.030, .050, 8), (-.047, -.045, .052, 11), (.058, -.075, .056, 12), (-.014, -.085, .050, 14), (-.085, -.10, .05, 15), (.02, -.15, .05, 17), (.012, -.05, .046, 19))): stem(k, *v)
if KEPT is None: np.savez(CACHE + f".{os.getpid()}.npz", HT=HT, rest=rest, r0=r0); os.replace(CACHE + f".{os.getpid()}.npz", CACHE)
else: rest, r0 = KEPT["rest"], KEPT["r0"]
q = np.random.default_rng(22); say("resting places")
# ---- places in the air: seen from the camera at 26 to 34 s
cam_ = np.array([.0, 1.75, Z0 + .52]); look = np.array([.0, -4., Z0 + 1.10]); d_ = look - cam_; d_ /= np.linalg.norm(d_); rt = np.cross(d_, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, d_); F_ = 26.
at = lambda u, v, z: cam_ + np.asarray(z)[..., None] * (d_ + np.asarray(u)[..., None] * rt * 36 / F_ + np.asarray(v)[..., None] * up * 36 / F_)
m_ = int(N * .42); _K = np.array([(-.66, -.27, .95), (-.24, -.20, 1.6), (.17, -.10, 2.6), (.24, .03, 4.1), (.03, .08, 6.0), (-.13, .12, 8.6), (-.02, .19, 12.5), (.12, .30, 18.)]); _s = np.linspace(0, 1, len(_K)); s_ = q.random(m_) ** .85      # one long stream between the trunks, the rest is thin air
c_ = np.mean([np.stack([np.interp(np.clip(s_ + e, 0, 1), _s, _K[:, i]) for i in range(3)], 1) for e in np.linspace(-.09, .09, 9)], 0); g_ = q.normal(0, 1, (m_, 3)) * q.choice([.6, 1.4, 3.], (m_, 1), p=[.34, .40, .26]); pick = q.permutation(N)
z = np.r_[np.maximum(c_[:, 2] * np.exp(g_[:, 2] * .085), .75), .9 + 19 * q.random(N - m_) ** .60][pick]; u_ = np.r_[c_[:, 0] + g_[:, 0] * .050, q.uniform(-.68, .68, N - m_)][pick]; v_ = np.r_[c_[:, 1] + g_[:, 1] * .048, q.uniform(-.42, .46, N - m_)][pick]; air = at(u_, v_, z); r1 = np.minimum(np.clip(.0062 * np.exp(q.normal(0, .78, N)), .0018, .040), .013 * z)
BIG = [(.36, -.06, .90, .050, 1), (-.30, .10, .66, .052, 0), (.10, .27, 1.05, .042, 2), (-.12, -.20, 1.0, .030, 4), (.30, .30, 1.35, .046, 3), (-.42, -.22, 1.15, .036, 2), (.13, .02, 1.8, .044, 5), (-.16, .31, 1.6, .040, 5), (.45, .16, 1.7, .05, 3), (-.03, .10, 2.5, .05, 1)]
for j, (u, v, zz, w, k) in enumerate(BIG, 1): air[j], r1[j], kind[j] = at(u, v, zz), w, k
hz = height(air[:, 0], air[:, 1]) + .09; air[:, 2] = np.maximum(air[:, 2], hz + q.uniform(0, .5, N) * (air[:, 2] < hz)); air[0] = C0 + [0, 0, .20]; r1[0] = .030
for tx, ty, tr in TREES: v = air[:, :2] - (tx, ty); dd = np.hypot(*v.T); bad = dd < tr * 1.3; air[bad, :2] = (tx, ty) + v[bad] / dd[bad, None] * tr * 1.35
_f = np.load(ROOT + 'order_v1.npz'); KIND0 = kind.copy(); kind[_f['order'][:16]] = _f['first']      # the first sixteen days: winter, autumn, blossom, night, young forest, dusk ...
_w = np.load(ROOT + "ways_v2.npz"); rest, r0, air, r1, ls, fs = (_w[k] for k in ("rest", "r0", "air", "r1", "ls", "fs")); ONE = C0 + [0, 0, .20]; WAY = dict(rest=rest, r0=r0, air=air, r1=r1, ls=ls, fs=fs, ONE=ONE, TREES=np.array([tuple(map(float, z_[:3])) for z_ in TREES]))      # every drop has its own room and flows around the trunks: made by way_make.py from the places above
def fall(t): u = max(CK.LAND - t, 0.); return .055 * u + (.80 - .055 * CK.LAND) * (u / CK.LAND) ** 3
def fall_cam(t): b_ = .14 * float(PL.sm(.5, .95, t)); w = np.cos(np.linspace(-1, 1, 15) * 1.4) ** 2; return float(sum(w * [fall(t + b_ * c_) for c_ in np.linspace(-1, 1, 15)]) / w.sum())      # the eye comes to rest softly, after the drop
_ar = np.sort(fs[r1 > 0] + 2.2)                                                     # when each one arrives: the one grows from them
def drops(t):
    """places and radii of all drops at a time"""
    o_ = CK.old(t)
    P, R_ = way.places(o_, WAY if o_ > 32 else dict(WAY, r0=r0 * (1 + SWELL * PL.sm(-.05, .30, t - WT) * (1 - PL.sm(0, .30, (o_ - ls) / 2.6)))))
    up_ = float(PL.sm5(ls[0], ls[0] + 2.6, o_) * (1 - PL.sm5(PL.FLOW[1] - .2, PL.TOUCH, o_))); big = RE if o_ > PL.LIFT[1] else RM; grow = (.12 + .88 * float(np.interp(o_, _ar, np.linspace(0, 1, len(_ar))))) ** (1 / 3.); R_[0] = big + (r1[0] * grow - big) * float(PL.sm5(ls[0], ls[0] + 2.6, o_) * (1 - PL.sm5(PL.FLOW[1] - .3, PL.TOUCH - .35, o_)))          # all of them in one: it draws together while it comes down and hangs itself on the same capsule, heavier than before
    P[0] = C0 + (air[0] - C0) * up_; end = float(PL.sm(PL.FLOW[1] - .4, PL.TOUCH, o_)); P[0, 2] -= (RE - RM) * end
    if o_ > PL.TOUCH: P[0, 2] -= .0014 * math.exp(-(o_ - PL.TOUCH) / .45) * math.sin((o_ - PL.TOUCH) * 14)
    if t < CK.LAND: P[0] = C0 + [0, 0, fall(t)]
    elif t < 12: P[0] = P[0] + [0, 0, -.0042 * math.exp(-(t - CK.LAND) / .42) * math.sin((t - CK.LAND) * 13)]
    return P, R_
_ORB = [None]
_drops0 = drops
def drops(t):
    if t <= H.T0: return _drops0(t)
    o_ = CK.old(min(t, 27.)) + max(t - 27., 0.); P, R_ = way.places(o_, dict(WAY, fs=np.full(N, 1e9))); keep = _drops0(min(t, 25.8)); P[0], R_[0] = keep[0][0], keep[1][0]
    if _ORB[0] is None: b_ = way.places(CK.old(H.T0), dict(WAY, fs=np.full(N, 1e9)))[0]; b_[0] = _drops0(H.T0)[0][0]; _ORB[0] = H.Orbits(b_, R_)
    P, R_ = _ORB[0].at(t, P, R_); hz_ = height(P[:, 0], P[:, 1]) + .05 + R_; low = P[:, 2] - hz_; P[:, 2] = np.where(low < .12, hz_ + .12 * np.exp((low - .12) / .12), P[:, 2]); return way.around(P, np.full(N, float(PL.sm(H.T0, H.T0 + 2., t))), WAY['TREES'][:23]), R_
def awake(t):
    """dark water, then within a tenth of a second the whole day inside, a little too bright at first: half of the jump stands exactly on the note"""
    x = t - WT; w = PL.sm(-.05, .05, x) * (1 + FLASH * np.exp(-np.maximum(x, 0) / .30)); w[0] = max(w[0], .14); all_ = sum(PULSE[k] * float(PL.sm(-.05, .05, t - b_)) * math.exp(-max(t - b_, 0.) / .22) for k, b_ in enumerate(CK.BEATS)); return w * (1 + all_ * (x > .1))      # from the 6th beat on those already awake breathe with every note
PULSE = np.interp(np.arange(15), [0, 4, 5, 9, 13, 14], [0, 0, .12, .22, .35, .60])
flash_ = lambda: np.interp(WT, CK.BEATS, [.9, .9, .9, .9, .9, 1., 1.1, 1.2, 1.35, 1.5, 1.6, 1.7, 1.8, 1.9, 2.]); FLASH = flash_()      # the smaller they are in the picture, the harder they start
SWELL = np.load(ROOT + 'order_v1.npz')['swell']      # the later ones swell up to one and a half times when they wake, never into a neighbour: wake_make.py
OB = []
for j in range(N): o = bpy.data.objects.new("drop", bd if j < 420 else bs); o.location = rest[j]; o.scale = (r0[j],) * 3; o.color = (kind[j] / 100., turn[j], 0., 1.); S.collection.objects.link(o); OB.append(o)
# ---- the stalk bends when the drop arrives: three shapes of it
def stalk_mesh(dz):
    q0 = C0 - [.0012, 0, -.0004] + [0, 0, RM * 1.02 + dz]; a0 = np.array([-.0165, .004, HT - .022]); s_ = np.linspace(0, 1, 60)[:, None]; pk = np.array([-.0030, .009, HT + .0300 + dz * .8]); P_ = (1 - s_) ** 3 * a0 + 3 * (1 - s_) ** 2 * s_ * (a0 + [-.001, .001, .034]) + 3 * (1 - s_) * s_ ** 2 * (pk + [.0015, .001, .0005]) + s_ ** 3 * (q0 + [0, 0, .0016]); D_ = np.gradient(P_, axis=0); D_ /= np.linalg.norm(D_, axis=1, keepdims=True); V1, F1 = moss.tube(P_, D_, np.full(60, .00021), 9); u_ = np.linspace(0, 1, 18); ax = D_[-1] * .55 + np.array([0, 0, -.45]); ax /= np.linalg.norm(ax); c_ = P_[-1] + ax * (u_[:, None] * .0030); rr = .00021 + .00066 * np.sin(np.pi * np.clip(u_, 0, .97)) ** .8 * (1 - .3 * u_); V2, F2 = moss.tube(c_, np.repeat(ax[None], 18, 0), rr, 16); return np.concatenate([V1, V2]), [tuple(f) for f in F1] + [tuple(f + len(V1)) for f in F2], np.r_[np.full(len(V1), 2.), np.full(len(V2), 3.)]
V, F, C = stalk_mesh(0.); STEM = mesh("main_stalk", V, np.array(F), (MS,), C)
def bend_stalk(P0, r):
    """free, the tip stands 5.5 mm higher; it goes down with the drop as soon as the drop has taken it in"""
    V = stalk_mesh(min(.0055, float(P0[2] + r - C0[2] - RM)))[0]; STEM.data.vertices.foreach_set("co", V.astype("f4").ravel()); STEM.data.update()
# ---- lamps: the drops that matter most at each moment carry one
camera((0, .13, HT + .0125), (0, 0, HT + .0125), 62, .1165, 30.); CAM = S.camera; MOOD["glow"] = 0.; light(.013); LAMP = []
for j in range(520): l = bpy.data.lights.new("day", "POINT"); o = bpy.data.objects.new("day", l); S.collection.objects.link(o); o.visible_camera = o.visible_glossy = o.visible_transmission = False; LAMP.append((o, l))
CAP = [1.25]; SH = [0.]; AV = np.array([AVG[k] for k in range(len(MOM))]); KEYS = "sky tint sun suncol fog exp glow see".split()
def lamps(P, R_, W, eye, power):
    p = 4 * math.pi ** 2 * (np.minimum(R_, .026) * .9) ** 2 * AV[kind].max(1) * W; d2 = ((P - eye) ** 2).sum(1); i = np.argsort(-p / (d2 + .25))[:len(LAMP)]; share = p.sum() / max(p[i].sum(), 1e-12); SH[0] = share; share = min(share, CAP[0])
    for n_, ((o, l), j) in enumerate(zip(LAMP, i)):
        if p[j] < 1e-9: o.location = (.05 * n_ - 13, 0, -45); l.energy = 0.; continue                             # hundreds of lamps in one point stop the drawing
        c = AV[kind[j]]; o.location = P[j]; l.color = tuple(c / c.max()); l.shadow_soft_size = max(R_[j] * .9, .0008); l.energy = float(p[j] * power * share)
# ---- camera
from numpy import interp
_ck = [(0., (.0040, .128, HT + .0125), (.0015, 0., HT + .0125), 56, .1165, 30.), (1.1, (.0040, .128, HT + .0125), (.0015, 0., HT + .0125), 62, .1165, 30.), (2.85, (.0030, .117, HT + .0131), (.0016, 0., HT + .0114), 61, .1050, 30.), (4.47, (-.0035, .121, HT + .0170), (.0010, 0., HT + .0088), 58, .109, 30.), (5.95, (.0000, .143, HT + .0270), (.0004, -.004, HT + .0062), 52, .134, 28.), (7.32, (.010, .200, HT + .048), (.0, -.012, HT + .004), 44, .195, 26.),
       (9.73, (.018, .38, HT + .130), (0., -.10, HT + .01), 35.5, .455, 20.), (11.77, (.016, .66, HT + .225), (0., -.32, HT + .05), 31, .73, 18.), (13.5, (.010, 1.0, HT + .335), (0., -.66, HT + .11), 28, 1.02, 16.), (16.4, (.0, 1.75, Z0 + .52), (0., -2.6, Z0 + .78), 26, 1.6, 14.), (20., (.0, 1.70, Z0 + .53), (0., -3.6, Z0 + 1.05), 26, 1.2, 12.), (27., (.0, 1.26, Z0 + .54), (0., -3.0, Z0 + .92), 27, 1.1, 12.),
       (31.6, (.0, .66, HT + .22), (0., -.20, HT + .195), 32, .66, 14.), (34.2, (.003, .30, HT + .040), (.003, 0., HT + .014), 38, .29, 22.), (35.8, (.0, .54, HT + .118), (0., -.95, HT + .125), 30, .62, 18.), (39.2, (.0, 1.42, Z0 + .42), (0., -4., Z0 + .86), 24, 1.9, 13.), (41.2, (.0, 1.36, Z0 + .405), (0., -3.6, Z0 + .78), 24, 1.7, 13.), (42.35, (.0035, .62, HT + .135), (.0045, -.55, HT + .050), 30, .62, 19.), (43.5, (.0060, .110, HT + .0110), (.0062, 0., HT + .0092), 46, .097, 30.), (45., (.0062, .0262, HT + .0092), (.0063, 0., HT + .0092), 40, .012, 60.)]
_t = np.array([c[0] for c in _ck]); _v = np.array([(*c[1], *c[2], math.log(c[3]), math.log(c[4]), math.log(c[5])) for c in _ck])
def pch(t):
    h = np.diff(_t); dl = np.diff(_v, axis=0) / h[:, None]; m_ = np.zeros_like(_v); ok = dl[1:] * dl[:-1] > 0; w1, w2 = (2 * h[1:] + h[:-1])[:, None], (h[1:] + 2 * h[:-1])[:, None]; m_[1:-1] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(dl[:-1] == 0, 1, dl[:-1]) + w2 / np.where(dl[1:] == 0, 1, dl[1:]), 1), 0); m_[0] = dl[0]; i = int(np.clip(np.searchsorted(_t, t, "right") - 1, 0, len(h) - 1)); u = (t - _t[i]) / h[i]; return (2 * u ** 3 - 3 * u ** 2 + 1) * _v[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m_[i] + (3 * u ** 2 - 2 * u ** 3) * _v[i + 1] + (u ** 3 - u ** 2) * h[i] * m_[i + 1]
def cam_old(t): w = np.exp(-.5 * (np.linspace(-1, 1, 13) * 2.2) ** 2); w /= w.sum(); b_ = .35 * float(PL.sm(1.2, 2.3, t) * (1 - PL.sm(41.2, 44.6, t))); return sum(a_ * pch(min(max(t + c_ * b_, 0.), 45.)) for a_, c_ in zip(w, np.linspace(-1, 1, 13)))
_ck2 = [(20., (.0, 1.66, Z0 + .54), (0., -3.4, Z0 + 1.20), 26, 1.5, 12.), (25.5, (.0, 1.16, Z0 + .72), (.0, -3.2, Z0 + 1.42), 26, 2.6, 11.), (29., (.0, .72, Z0 + .94), (.0, -3.2, Z0 + 1.55), 26, 3.5, 9.), (32., (.02, .34, Z0 + 1.08), (.0, -3.2, Z0 + 1.58), 26, 3.3, 8.), (35.2, (.03, .16, Z0 + 1.18), (.0, -3.2, Z0 + 1.60), 25, 3.0, 8.), (37.6, (.02, -.06, Z0 + 1.28), (.0, -3.2, Z0 + 1.62), 24, 2.6, 8.), (39.8, (.0, -.50, Z0 + 1.42), (.0, -3.2, Z0 + 1.62), 24, 2.2, 8.)]
_ta, _va = _t, _v; _tb = np.array([c[0] for c in _ck2]); _vb = np.array([(*c[1], *c[2], math.log(c[3]), math.log(c[4]), math.log(c[5])) for c in _ck2])
def cam_at(t):
    global _t, _v
    A_ = cam_old(min(t, 27.)); m_ = float(PL.sm5(H.T0 - 1.2, 26.5, t))
    if m_ <= 0: return A_
    _t, _v = _tb, _vb; B_ = pch(min(max(t, 20.), 39.8)); _t, _v = _ta, _va; return A_ * (1 - m_) + B_ * m_
# ---- the light of the film: before sunrise, then the light of all days, dark, then the sun
def blend(t):
    B, D, G_ = MOODS["blue"], MOODS["gold"], MOODS["gold"]; w = np.array([1., 0., 0.]); a_ = float(PL.sm(28.6, 32.4, t) * (1 - PL.sm(35., 39.2, t))); b_ = float(PL.sm(PL.TOUCH, 45.6, t)); L = [B, D, G_]; w = [(1 - a_) * (1 - b_), a_, b_]; dark = 1 - .30 * float(PL.sm(38.2, 39.6, t) * (1 - PL.sm(PL.TOUCH, 42.6, t))); mixv = lambda k: sum(wi * np.array(l[k] if l[k] is not None else (1., .7, .4), float) for wi, l in zip(w, L)); return {k: mixv(k) * (dark if k in ("sky", "sun") else 1.) for k in KEYS}
BASE = lambda t: (interp(t, [0, 14, 25, 40, 45], [.026, .024, .015, .012, .009]), interp(t, [0, 14, 19, 24, 27, 40, 45], [.60, .62, .98, 1.0, .76, .80, .78]), interp(t, [0, 13, 23, 27, 41.2, 45], [4.4, 3.8, 2.0, 1., 1.3, 5.5]))      # mist, brightness and sky of the approved stills
FRONT = lambda t: -9. if t < CK.TOUCH else 26. * float(np.clip((t - CK.TOUCH) / 4.2, 0, 1)) ** 1.7
_old = np.zeros(N)
def seasons_move(t):
    """snow, leaves and petals come down once the ring has let them in"""
    on = t >= CK.TOUCH - .02; s_ = max(t - CK.TOUCH, 0.)
    for o in FLOOR + [q_[0] for q_ in AIR]: o.hide_render != (not on) and setattr(o, "hide_render", not on)
    if on:
        for o, st, j in AIR: v, w = ((.55 + .10 * j, .05) if st == "snow" else (.42 + .07 * j, .16) if st == "autumn" else (.30 + .05 * j, .12)); ph_ = j * 1.9; o.location = (w * math.sin(s_ * (1.1 + .13 * j) + ph_) + .06 * s_, w * .7 * math.cos(s_ * (.9 + .11 * j) + ph_), -v * s_)
# ---- the black hole: a ball of space round H.B. A ray that meets it is carried along its true bent path (tables of hole.py) and goes on from the place where it leaves; where the path crosses the plane of the disc it sees the light of the circling worlds
HV = {}; [pull_mesh(o) for o in S.collection.objects if o.name.startswith(("stalk_", "main_stalk"))]
def m_hole():
    m, g, o = mat("hole"); val = lambda k, v: (lambda n: (setattr(n.outputs[0], "default_value", v), HV.__setitem__(k, n.outputs[0]), n.outputs[0])[-1])(g.n("ShaderNodeValue")); sc = lambda v, f: (lambda q: (g.L(f, q.inputs["Scale"]) if isinstance(f, bpy.types.NodeSocket) else setattr(q.inputs["Scale"], "default_value", f), q.outputs["Vector"])[-1])(g.n("ShaderNodeVectorMath", operation="SCALE", i={0: v})); M = g.m; V = g.v
    Rl, TH, OM, ON, Q = val("R", 1.), val("turn", 0.), val("om", 0.), val("on", 0.), val("q", .1); ge = g.n("ShaderNodeNewGeometry"); e1 = V("NORMALIZE", V("SUBTRACT", ge.outputs["Position"], tuple(H.B))); D = sc(ge.outputs["Incoming"], -1.); co = M("MAXIMUM", M("MULTIPLY", V("DOT_PRODUCT", D, e1), -1.), 0.); si = M("SQRT", M("MAXIMUM", M("SUBTRACT", 1., M("MULTIPLY", co, co)), 1e-6)); e2 = V("NORMALIZE", V("ADD", D, sc(e1, co)))
    def table(u, v, k): q = g.n("ShaderNodeTexImage", i={0: g.n("ShaderNodeCombineXYZ", i={0: u, 1: v}).outputs[0]}); q.extension = "EXTEND"; q.interpolation = "Linear"; HV.setdefault("img" + k, []).append(q); return g.n("ShaderNodeSeparateColor", i={0: q.outputs[0]}).outputs[0]
    ph = table(si, .5, "out"); gone = M("GREATER_THAN", ph, 0.); c_, s_ = M("COSINE", ph), M("SINE", ph); Po = V("ADD", sc(e1, c_), sc(e2, s_)); To = V("ADD", sc(e1, M("MULTIPLY", s_, -1.)), sc(e2, c_)); Do = V("ADD", sc(Po, co), sc(To, si)); pt = g.n("ShaderNodeBsdfRayPortal", i={"Position": V("ADD", sc(Po, M("MULTIPLY", Rl, 1.0015)), tuple(H.B)), "Direction": Do})
    ax = tuple(H.AX); p0 = M("ARCTAN2", M("MULTIPLY", V("DOT_PRODUCT", e1, ax), -1.), V("DOT_PRODUCT", e2, ax)); p0 = M("ADD", p0, M("MULTIPLY", M("LESS_THAN", p0, 0.), math.pi)); light, through = None, None
    cols = ((.80, .92, 1.), (1., .42, .09), (.22, .36, .85), (1., .50, .62), (.50, .80, .26), (1., .56, .24))
    def layer(r, th, NR, seed):
        x = M("MULTIPLY", r, float(NR)); i = M("FLOOR", x); fr = M("FRACT", x); ri = M("DIVIDE", M("ADD", i, .5), float(NR)); om = M("POWER", ri, -1.5); wn = lambda a_, b_: g.n("ShaderNodeTexWhiteNoise", noise_dimensions="3D", i={"Vector": g.n("ShaderNodeCombineXYZ", i={0: a_, 1: b_, 2: float(seed)}).outputs[0]}); w1 = g.n("ShaderNodeSeparateColor", i={0: wn(i, 0.).outputs["Color"]}).outputs; K = M("ADD", 5., M("FLOOR", M("MULTIPLY", w1[1], 14.))); an = M("ADD", M("DIVIDE", M("SUBTRACT", th, M("MULTIPLY", TH, om)), 6.283185), w1[0]); y = M("MULTIPLY", M("FRACT", an), K); j = M("FLOOR", y); fy = M("FRACT", y); w2 = g.n("ShaderNodeSeparateColor", i={0: wn(i, M("ADD", j, 1.)).outputs["Color"]}).outputs
        def pick(v):
            c = g.n("ShaderNodeValToRGB", i={0: v}); e = c.color_ramp; e.interpolation = "CONSTANT"; [e.elements.new(.5) for _ in range(4)]
            for n_, z in enumerate(cols): e.elements[n_].position = n_ / 6.; e.elements[n_].color = (*z, 1.)
            return c.outputs[0]
        arc = M("POWER", M("SINE", M("MULTIPLY", M("POWER", fy, 1.6), math.pi)), 2.); br = M("ADD", .12, M("MULTIPLY", M("POWER", w2[1], 3.), 3.4)); a_ = sc(pick(w2[0]), M("MULTIPLY", M("MULTIPLY", arc, br), 2.6)); mean = sc(g.mix(.60, pick(w1[2]), g.mix(g.n("ShaderNodeMapRange", i={0: r, 1: .80, 2: .36}).outputs[0], (1., .33, .07, 1), (1., .72, .42, 1))), M("ADD", .10, M("MULTIPLY", M("POWER", w1[1], 3.), 2.8))); rag = g.n("ShaderNodeMapRange", i={0: M("SUBTRACT", M("ADD", .66, M("MULTIPLY", w1[2], .32)), r), 1: 0., 2: .16}, interpolation_type="SMOOTHSTEP").outputs[0]; sp = M("MINIMUM", M("MULTIPLY", M("MULTIPLY", OM, om), M("MULTIPLY", K, .5 / 30. / 6.283185)), 1.); pr = M("SUBTRACT", 1., M("POWER", M("ABSOLUTE", M("SUBTRACT", M("MULTIPLY", fr, 2.), 1.)), 1.6)); return sc(g.mix(sp, a_, mean), M("MULTIPLY", pr, rag))
    through = None
    for k in range(3):
        pk = M("ADD", p0, k * math.pi); r = table(si, M("DIVIDE", pk, 3 * math.pi), "r"); c1, s1 = M("COSINE", pk), M("SINE", pk); u = V("ADD", sc(e1, c1), sc(e2, s1)); th = M("ARCTAN2", V("DOT_PRODUCT", u, tuple(H.E2)), V("DOT_PRODUCT", u, tuple(H.E1))); inn = M("MINIMUM", M("MULTIPLY", Q, 2.3), .74); win = M("MULTIPLY", g.n("ShaderNodeMapRange", i={0: r, 1: inn, 2: M("ADD", inn, .07)}, interpolation_type="SMOOTHSTEP").outputs[0], g.n("ShaderNodeMapRange", i={0: r, 1: .99, 2: .62}, interpolation_type="SMOOTHSTEP").outputs[0]); win = M("MULTIPLY", win, ON)
        L_ = V("ADD", V("ADD", sc(layer(r, th, 41, 3), .75), sc(layer(r, th, 118, 11), .95)), sc(layer(r, th, 310, 23), .8)); vel = V("CROSS_PRODUCT", ax, u); be = M("POWER", M("ADD", 1., M("MULTIPLY", M("MULTIPLY", V("DOT_PRODUCT", vel, D), M("POWER", M("DIVIDE", Q, M("MAXIMUM", r, .05)), .5)), -.62)), 3.); st = M("MULTIPLY", M("MULTIPLY", win, be), M("POWER", M("DIVIDE", .55, M("MAXIMUM", r, .08)), 1.6)); C = sc(L_, st); al = M("MULTIPLY", win, M("MINIMUM", M("ADD", .10, M("MULTIPLY", V("DOT_PRODUCT", L_, (.33, .33, .33)), .62)), .86)); light = C if light is None else V("ADD", light, sc(C, through)); through = M("SUBTRACT", 1., al) if through is None else M("MULTIPLY", through, M("SUBTRACT", 1., al))
    em = g.n("ShaderNodeEmission", i={0: light, 1: DISC}); g.L(sc(g.n("ShaderNodeCombineXYZ", i={0: 1., 1: 1., 2: 1.}).outputs[0], M("MULTIPLY", through, gone)), pt.inputs["Color"]); g.L(g.n("ShaderNodeAddShader", i={0: em.outputs[0], 1: pt.outputs[0]}).outputs[0], o.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
def fray(m):
    """what comes near the ball of the hole breaks up into strands that point inwards, so that nothing is ever cut off"""
    if m.get("fray"): return
    m["fray"] = 1; g = G(m.node_tree); out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; v = g.v("SUBTRACT", g.n("ShaderNodeNewGeometry").outputs["Position"], tuple(H.B)); L_ = g.v("LENGTH", v); u = g.v("NORMALIZE", v); q = g.n("ShaderNodeVectorMath", operation="ADD", i={0: u, 1: g.v("MULTIPLY", v, (.06, .06, .06))}).outputs["Vector"]; nz = g.n("ShaderNodeTexNoise", i={"Vector": q, "Scale": 26., "Detail": 5., "Roughness": .65}).outputs[0]; rv = g.n("ShaderNodeValue"); rv.outputs[0].default_value = 0.; FRAY.append(rv.outputs[0]); d = g.m("SUBTRACT", L_, rv.outputs[0]); a = g.n("ShaderNodeMapRange", i={0: g.m("SUBTRACT", g.m("DIVIDE", d, .55), g.n("ShaderNodeMapRange", i={0: nz, 1: .30, 2: .70}).outputs[0]), 1: -.04, 2: .06}).outputs[0]; g.L(g.n("ShaderNodeMixShader", i={0: a, 1: g.n("ShaderNodeBsdfTransparent").outputs[0], 2: old}).outputs[0], out.inputs[0])
FRAY = []; [fray(m) for o in S.collection.objects if "pull" in o.modifiers and o.name.startswith(("soil_", "trunk", "tree_stump", "dead_tree")) for m in o.data.materials if m]
DISC = float(os.environ.get("DISC", .42)); _v3, _f3 = moss.ball(1., 256, 128); HOLEO = mesh("hole", _v3, _f3, (m_hole(),)); HOLEO.location = tuple(H.B); HOLEO.visible_shadow = HOLEO.visible_diffuse = HOLEO.visible_volume_scatter = False; HOLEO.hide_render = True; RING = []
for j in range(18): l = bpy.data.lights.new("ring", "POINT"); o = bpy.data.objects.new("ring", l); S.collection.objects.link(o); o.visible_camera = o.visible_glossy = o.visible_transmission = False; l.shadow_soft_size = .16; l.energy = 0.; a_ = j / 18 * 6.28319; o.location = Vector(H.B) + (Vector(H.E1) * math.cos(a_) + Vector(H.E2) * math.sin(a_)) * H.RD * (.95 if j % 2 else .62); RING.append(l)
def hole_pose(t, eye):
    """size of the ball and of what has been swallowed: also for the quarter pictures of the blur"""
    on = t > H.HOLE - .3; HOLEO.hide_render != (not on) and setattr(HOLEO, "hide_render", not on); R_ = H.lens_r(t, float(np.linalg.norm(eye - H.B))); HOLEO.scale = (R_,) * 3; HV["R"].default_value = R_; [setattr(q, "default_value", R_ if on else -9.) for q in FRAY]; HV["turn"].default_value = H.turned(t); PULL["S"].default_value = H.swallow(t); [setattr(q, "default_value", float(x)) for q, x in zip(PULL["CAM"], eye - H.B)]; PULL["TW"].default_value = H.twist(t)
def hole_light(t):
    """new light tables for this picture"""
    if t <= H.HOLE - .3: return
    T_, o_ = H.geodesics(H.ratio(t)); HV["q"].default_value = H.ratio(t); HV["om"].default_value = H.omega(t); HV["on"].default_value = float(PL.sm(H.HOLE - .2, 32.2, t)) * (1 - .95 * float(PL.sm(37.3, 39.5, t)))
    for k, A_ in (("imgr", T_), ("imgout", np.repeat(o_[None], 2, 0))):
        im = bpy.data.images.new(k, A_.shape[1], A_.shape[0], float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"; q = np.ones((*A_.shape, 4), "f4"); q[..., :3] = A_[..., None]; im.pixels.foreach_set(q.ravel()); im.update(); old = HV[k][0].image; [setattr(n, "image", im) for n in HV[k]]; old and bpy.data.images.remove(old)
def ring_light(t, W, w, power):
    """when they are too fast to be seen one by one, the disc as a whole lights the forest"""
    p = 4 * math.pi ** 2 * (np.minimum(r1, .026) * .9) ** 2 * W; c = (AV[kind] * p[:, None]).sum(0); e_ = float(c.max()) * 8. * w * RINGK * (1 + 2.2 * float(PL.sm(30., 32.6, t))) * (1 - float(PL.sm(36.8, 39.2, t))) / len(RING)
    print("ring lamps", round(e_, 3)); 
    for l in RING: l.energy = e_; l.color = tuple(np.maximum(c / c.max(), 0) ** 1.3 * [1., .74, .46])
RINGK = float(os.environ.get("RINGK", .42))
def pose(t, nudge=0.):
    """everything that moves: drops, camera, what falls. Also called a quarter of a picture before and after, for the blur"""
    P, R_ = drops(t); P[0, 0] += nudge; v = cam_at(t); eye, tgt = v[:3], v[3:6]
    if t < CK.LAND + .3: eye = eye.copy(); tgt = tgt.copy(); h = fall_cam(t); eye[2] += h; tgt[2] += h * .997
    near = P - eye; dd = np.linalg.norm(near, axis=1); k = (dd < .20 + R_) & (np.arange(N) > 0) & (CK.old(t) > 24); P[k] = eye + near[k] / dd[k, None] * (.20 + R_[k])[:, None]                        # nothing flies into the lens
    gone = (R_ < 2e-5) & (np.arange(N) > 0); P[gone] = rest[gone] - [0, 0, 40.]
    for j in np.nonzero((P != _P).any(1) | (R_ != _R))[0]: OB[j].location = P[j]; s_ = max(float(R_[j]), 1e-5); OB[j].scale = (s_, s_, s_)
    _P[:], _R[:] = P, R_; CAM.location = eye; CAM.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); CAM.data.lens = math.exp(v[6]); CAM.data.dof.focus_distance = math.exp(v[7]); CAM.data.dof.aperture_fstop = math.exp(v[8]); hole_pose(t, eye); return P, R_, eye, tgt, v
_P, _R = np.full((N, 3), 1e9), np.zeros(N)
def on_frame(sc, dg=None): f = sc.frame_current + sc.frame_subframe; pose(f / FPS, 1e-6 * (f - round(f)) * 4)            # the first drop never stands perfectly still: kept data would draw it white
_kold = np.full(N, -1)
def update(t):
    global _old
    P, R_, eye, tgt, v = pose(t); W = awake(t); o_ = CK.old(t); W = np.where(o_ > 38, 1., W)
    o_ = min(o_, 34.)             # for a breath it is only water; then it holds the whole forest
    for j in np.nonzero((np.abs(W - _old) > 1e-4) | (kind != _kold))[0]: OB[j].color = (kind[j] / 100., turn[j], float(W[j]), 1.)
    _kold[:] = kind; _old = W.copy(); bend_stalk(P[0], R_[0])
    for s_ in TIMEV: s_.default_value = t + 20.
    st_ = [float(PL.sm(-.05, .05, t - b_)) for b_ in CK.BEATS]; CAP[0] = 1.25 + (sum(w_ * z_ for w_, z_ in zip(st_, [0] * 9 + [.15, .25, .40, .60, .90, 1.60])) + 1.5 * st_[14] * math.exp(-max(t - CK.BEATS[14], 0.) / .5)) * (1 - float(PL.sm(16.55, 18.2, t)))      # thousands give more light than the lamps we have: the forest itself grows brighter with each of the last beats
    M = blend(o_); M['tint'] = M['tint'] + (np.array([.84, .93, 1.]) - M['tint']) * float(PL.sm(41.2, 42.8, o_)); fg, ex, sk = map(float, BASE(o_)); fg *= 1 - .55 * float(PL.sm(29., 33., t)); hole_light(t); wr_ = float(PL.sm(26.5, 30.2, t)); lamps(P, R_, W * (R_ > 2e-4) * (1 - wr_), eye, float(M["glow"])); ring_light(t, W, wr_, float(M["glow"])); dl_ = H.daylight(t); LH["sun"].energy = SUNP * SEA[4] * float(M["sun"]) * dl_; LH["sun"].color = tuple(np.clip(M["suncol"], 0, 1)); LH["bgs"].inputs[1].default_value = WORLD * SEA[2] * float(M["sky"]) * sk * dl_; [setattr(LH["tint"].inputs[c_], "default_value", float(M["tint"][c_])) for c_ in range(3)]; LH["fog"].default_value = fg * float(M["fog"]); S.view_settings.exposure = ex + float(M["exp"]) ; f_ = -9.; print('reach', round(SH[0], 2), 'of', round(CAP[0], 2)); print('light', t, {k: (round(float(v_), 4) if np.ndim(v_) == 0 else [round(float(z_), 3) for z_ in v_]) for k, v_ in M.items()}, 'lamps', [([round(z_, 4) for z_ in o.location], round(l.energy, 5), round(l.shadow_soft_size, 5)) for o, l in LAMP[:3]], 'first drop', P[0].round(4), round(float(R_[0]), 5), flush=True); [setattr(s_, "default_value", f_) for s_ in FRONTV]; [setattr(s_, "default_value", float(M["see"]) * (1 + 1.1 * float(PL.sm(42., 45., o_)))) for s_ in SEE]
say("film ready", N, "drops")
