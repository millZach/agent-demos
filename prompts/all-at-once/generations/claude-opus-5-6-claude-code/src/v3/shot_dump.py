# the whole film: every drop has a resting place, a waking time, a way into the air and a way back into the one. STATE=film
import plan as PL
EXPO = .5; q = np.random.default_rng(21); N = PL.N; WT, _ = PL.wake_times()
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
ONE = C0 + [0, 0, .20]; far = np.linalg.norm(air - ONE, axis=1); ls = PL.LIFT[0] + (PL.LIFT[1] - PL.LIFT[0] - 2.6) * np.clip(np.hypot(rest[:, 0], rest[:, 1]) / 11, 0, 1) ** .8 * q.uniform(.7, 1.05, N) + q.uniform(0, .6, N); fs = PL.FLOW[0] + (PL.FLOW[1] - PL.FLOW[0] - 2.3) * np.clip(far / 17, 0, 1) ** .75 * q.uniform(.85, 1.05, N); fe = fs + 2.3; ph = q.uniform(0, 6.283, (N, 3)); wob = q.uniform(.5, 1.3, N)
def drops(t):
    """places and radii of all drops at a time"""
    u = PL.sm5(0, 1, np.clip((t - ls) / 2.6, 0, 1)); P = rest + (air - rest) * u[:, None]; P[:, 2] += .12 * np.sin(np.pi * u) * (air[:, 2] - rest[:, 2] > .2); drift = u * (1 - PL.sm(0, 1, (t - fs) / .8)); P += drift[:, None] * .022 * np.sin(ph + t * wob[:, None] * np.array([.7, .6, .85])); R_ = r0 + (r1 - r0) * PL.sm(.1, .95, u)
    f = np.clip((t - fs) / 2.3, 0, 1); s = 1 - f ** 2.4; a_ = 2.2 * f ** 1.6; v = P - ONE; c, w = np.cos(a_), np.sin(a_); v = np.stack([c * v[:, 0] - w * v[:, 1], w * v[:, 0] + c * v[:, 1], v[:, 2]], 1); P = np.where((f > 0)[:, None], ONE + v * s[:, None], P); R_ = R_ * np.where(f > 0, np.clip(s * 1.25, 0, 1) ** .55, 1.)
    up_ = float(PL.sm5(ls[0], ls[0] + 2.6, t) * (1 - PL.sm5(PL.FLOW[1] - .2, PL.TOUCH, t))); big = RE if t > PL.LIFT[1] else RM; R_[0] = big + (r1[0] - big) * float(PL.sm5(ls[0], ls[0] + 2.6, t) * (1 - PL.sm5(PL.FLOW[1] - .3, PL.TOUCH - .35, t)))          # all of them in one: it draws together while it comes down and hangs itself on the same capsule, heavier than before
    P[0] = C0 + (air[0] - C0) * up_; end = float(PL.sm(PL.FLOW[1] - .4, PL.TOUCH, t)); P[0, 2] -= (RE - RM) * end
    if t > PL.TOUCH: P[0, 2] -= .0014 * math.exp(-(t - PL.TOUCH) / .45) * math.sin((t - PL.TOUCH) * 14)
    if t < PL.LAND: h = 2.15 * (1 - t / PL.LAND) ** 1.35; P[0] = C0 + [0, 0, h]
    else: P[0] = P[0] + [0, 0, -.0030 * math.exp(-(t - PL.LAND) / .5) * math.sin((t - PL.LAND) * 13)] * np.array(1. if t < 12 else 0.)
    return P, R_
def awake(t): w = PL.sm(0, 1, (t - WT) / np.where(np.arange(N) < 16, 1.1, .45)); w[0] = 1.; return w                 # the first one brings its day with it, from the first picture on
np.savez(ROOT + 'dump.npz', rest=rest, r0=r0, air=air, r1=r1, ls=ls, fs=fs, ph=ph, wob=wob, kind=kind, C0=C0, HT=HT, Z0=Z0, RM=RM, RE=RE, TREES=np.array([tuple(map(float,z[:3])) for z in TREES]), hz=height(rest[:,0],rest[:,1])); say('dumped'); os._exit(0)
