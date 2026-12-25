"""The six of September 2021, second version: every man stands like his model in the photograph, narrower trousers that break over the boot.
   one:  blender -b --factory-startup -P src/folk_c21.py -- one 5 [6 ...]    -> folk/out/c21n_5.blend
   all:  ... -- all [file]                                                   -> folk_c/out/folk_2021_new.blend (same names of objects, collections, materials as folk_2021.py)
   see:  ... -- see out.jpg all|file|1,2,3 x0,y0,x1,y1 [spp]                  that part (0..1 from top left) of the 2560x1440 picture of 37.9 s, foil as plain metal"""
import sys, os, math, inspect; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
B = dict; ROOT = "/root/work/holdstill/"; OUT = ROOT + "folk/out/c21n_%d.blend"
G_, YEL, RED = (.021, .033, .021), (.62, .37, .035), (.28, .022, .017)
HANGL = B(rel=(.10, -.07, -.50), fingers=(.02, -.25, -1), palm=(-1, .15, 0), curl=.35, pole=(.45, 1, 0))
# b: degrees right of the middle of the picture, d: metres from the camera, t: turn against the line of sight (+ = faces to our right).
# feet: (x, y, toes out, heel up); w: share of the weight on the left foot; off: hips against that point; knee: how straight each leg may get; pel, chest, look: (nod forward, left side down, turn to his own left) in degrees, all against the direction t
R = {
    1: B(b=-10.0, d=9.12, t=58, spec=B(body=B(age=.56, muscle=.55, weight=.44, height=1.80, seed=211, race=(.3, .7, 0)), foot_l=(.10, .31, 24, 30), foot_r=(-.07, -.13, 6, 0), w=.22, off=(0, -.02), knee=(.97, .985), pel=(10, 9, 6), chest=(17, 20, 14), look=(-14, 10, 18), hat=("hard_hat", 6, .022, .150, 1), gloves="lr", cargo=1, seed=1, belt=0, scalp=.8, cut=B(tuck=0, loose=.036)), mat=B(shirt=(.36, .222, .050), trousers=(.058, .056, .040), face="young_african_male", helmet=(.30, .040, .022), tan=.55, hair_=(.008, .006, .005))),
    2: B(b=-3.4, d=9.22, t=42, spec=B(body=B(age=.62, muscle=.55, weight=.70, height=1.78, seed=212, race=(.6, .2, .2)), foot_l=(.09, .05, 8, 0), foot_r=(-.08, -.05, 20, 0), w=.66, off=(0, .01), knee=(.992, .985), pel=(-1, -4, -3), chest=(4, 4, 2), look=(8, 2, -16), hand_l=HANGL, hand_r=B(at=(-.14, -.27, 1.02), fingers=(.62, -.62, -.30), palm=(.35, .75, -.35), curl=.55, pole=(-.85, .65, -.35)), hat=("hard_hat", 2, .022, .148, 0), gloves="lr", cargo=1, seed=2, belt=0, cut=B(loose=.046)), mat=B(shirt=(.285, .185, .080), trousers=G_, helmet=YEL, face="middleage_caucasian_male", tan=1.5, hair_=(.012, .009, .007))),
    3: B(b=-.4, d=9.90, t=-6, spec=B(body=B(age=.52, muscle=.55, weight=.47, height=1.77, seed=213), foot_l=(.17, .13, 26, 24), foot_r=(-.10, -.06, 8, 0), w=.16, off=(0, .0), knee=(.93, .99), pel=(10, 6, 2), chest=(23, -7, -13), look=(8, 5, -12), hat=("hard_hat", -2, .034, .140, 0), gloves="lr", cargo=1, seed=3, belt=0, straps="high"), press=B(l=(.24, 1.2, 1.62), r=(-.20, 1.2, 1.20)), clav_l=-9, mat=B(shirt=(.46, .255, .035), trousers=(.026, .038, .026), helmet=(.60, .36, .040))),
    4: B(b=3.3, d=9.62, t=10, spec=B(body=B(age=.53, muscle=.58, weight=.52, height=1.75, seed=214), foot_l=(.09, -.14, 6, 0), foot_r=(-.09, .15, 12, 50), w=.86, off=(0, -.02), knee=(.985, .97), pel=(20, 6, -4), chest=(33, 9, -10), look=(12, -5, 14), hat=("hard_hat", 4, .013, .138, 0), gloves="lr", cargo=1, seed=4, belt=0), rod=1, mat=B(shirt=(.33, .215, .095), trousers=G_, helmet=(.57, .33, .030), hair_=(.010, .008, .007))),
    5: B(b=11.8, d=9.95, t=-4, spec=B(body=B(age=.54, muscle=.62, weight=.49, height=1.82, seed=215), foot_l=(.10, .02, 10, 10), foot_r=(-.26, .10, 30, 0), w=.80, off=(.02, 0), knee=(.992, .985), pel=(4, -7, -3), chest=(8, -13, -8), look=(-12, 19, -14), hat=("hard_hat", -3, .036, .140, 1), cargo=1, seed=5, rolled=.86, belt=0, straps="pack"), press=B(l=(.24, .75, 2.10), r=(-.30, .9, 1.74)), clav_l=-18, clav_r=10, mat=B(shirt=(.41, .255, .060), trousers=(.022, .040, .024), helmet=RED, face="toigo_light_skin_male_freckles", hair_=(.050, .022, .010))),
    6: B(b=17.0, d=9.75, t=-64, spec=B(body=B(age=.52, muscle=.52, weight=.44, height=1.81, seed=216), foot_l=(.09, -.03, 16, 0), foot_r=(-.07, .05, 6, 0), w=.32, off=(0, .0), knee=(.985, .992), pel=(1, 3, 6), chest=(9, -3, 0), look=(8, 2, -8), hand_l=B(at=(.06, -.34, 1.08), fingers=(-.30, -.93, .05), palm=(-.7, 0, -.6), curl=(.45, .55, .6, .6), pole=(.55, .9, -.4)), hand_r=B(at=(-.15, -.50, 1.24), fingers=(.10, -.95, .10), palm=(.80, 0, -.60), curl=(.42, .50, .58, .62), thumb=.45, pole=(-.8, .5, -.7)), hat=("hard_hat", 2, .028, .142, 1), cargo=1, seed=6, rolled=.84, belt=0, cut=B(tuck=0, loose=.050, grow=.17)), mat=B(shirt=(.40, .245, .052), trousers=(.040, .054, .037), helmet=(.24, .030, .024), hair_=(.012, .008, .006)))}


def eye():
    import film
    return film.camera(37.9)


_foil = {}
def mem(what):
    import resource
    print("MEM %s: peak %.2f GB" % (what, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576), flush=True)


def foil(at, r=2.2):
    """triangles of the foil round one place"""
    from folk_tack import tree
    k = (round(float(at[0]), 3), round(float(at[1]), 3))
    if _foil.get("k") != k:                                               # the large file is read once and only the 4 m round this man are kept
        p = ROOT + "folk_c/tmp/foil_%s.npz" % _cur.get("k"); d = np.load(p if os.path.exists(p) else ROOT + "folk/tmp/foil.npz"); v, f = d["v"], d["f"]; ok = np.hypot(v[:, 0] - at[0], v[:, 1] - at[1]) < 4.; f = f[ok[f].all(1)]; u, i = np.unique(f, return_inverse=True); _foil.clear(); _foil.update(k=k, v=v[u].copy(), f=i.reshape(-1, 3).astype(np.int32)); del d, v, f, ok, u, i; mem("foil")
    v, f = _foil["v"], _foil["f"]
    if r not in _foil: ok = np.hypot(v[:, 0] - at[0], v[:, 1] - at[1]) < r; f = f[ok[f].all(1)]; u, i = np.unique(f, return_inverse=True); _foil[r] = (tree(v[u].astype(float), i.reshape(-1, 3)), v[u])
    return _foil[r]


def strip(at, side, lo, hi):
    """only the strip of the foil that a pole can meet: lo..hi metres to the right of the man. Points and tree (a tree of all 4 m would cost 0.6 GB)"""
    from folk_tack import tree
    v, f = _foil["v"], _foil["f"]; x = (v[:, :2] - np.asarray(at)[:2]) @ side[:2]; ok = (x > lo) & (x < hi); f = f[ok[f].all(1)]; u, i = np.unique(f, return_inverse=True); return tree(v[u].astype(float), i.reshape(-1, 3))


# --- stance --------------------------------------------------------------------------------------------------------------------------------
def stance(W):
    """feet as in Person.stand; then hips over the leg that carries, pelvis, chest and head each with their own turn, knees over the toes"""
    from folk_human import E, logm, expm
    h, q, k = W.h, W.spec, W.s; I = h.I; W.stand(); F = {s: (h.P[I["foot_" + s]].copy(), h.G[I["foot_" + s]].copy(), h.P[I["ball_" + s]].copy()) for s in "lr"}; ba = {s: h.L[I["ball_" + s]] for s in "lr"}; ln = {s: np.linalg.norm(h.J[I["calf_" + s]] - h.J[I["thigh_" + s]]) + np.linalg.norm(h.J[I["foot_" + s]] - h.J[I["calf_" + s]]) for s in "lr"}
    Pe, C = E(*q["pel"]), E(*q["chest"]); st = expm(logm(Pe.T @ C) / 3); h.root = np.zeros(3); h.set(pelvis=Pe, spine_01=st, spine_02=st, spine_03=st); mid = lambda s: F[s][0] * .6 + F[s][2] * .4; w = q["w"]; to = (mid("l") * w + mid("r") * (1 - w))[:2] + np.array(q["off"]) * k; hip = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; h.root = np.array([to[0] - hip[0], to[1] - hip[1], 0]); h.fk(); z = 9.
    for s, kn in zip("lr", q["knee"]): T = h.P[I["thigh_" + s]]; d2 = ((T - F[s][0])[:2] ** 2).sum(); z = min(z, F[s][0][2] + math.sqrt(max((kn * ln[s]) ** 2 - d2, .01)) - T[2])
    h.root = h.root + [0, 0, z]; h.fk()
    for s, sg in (("l", 1), ("r", -1)): o = math.radians(q["foot_" + s][2]); h.limb("thigh_" + s, "calf_" + s, "foot_" + s, F[s][0], np.array(q.get("knee_" + s, (sg * (math.sin(o) + .06), -math.cos(o), .1)), float), .9995); W.say.append("leg %s %.3f" % (s, h.reach)); h.glob("foot_" + s, F[s][1]); h.L = list(h.L); h.L[I["ball_" + s]] = ba[s]; h.fk()
    H_ = E(*q["look"]); h.glob("neck_01", C @ expm(logm(C.T @ H_) * .45)); h.glob("head", H_)
    for s, sg in (("l", 1), ("r", -1)):
        if q.get("clav_" + s): h.set(**{"clavicle_" + s: (0, q["clav_" + s], 0)})
        W.arm(s, sg)
    return W


# --- trousers ------------------------------------------------------------------------------------------------------------------------------
_cur = {}
def drape2():
    """folk_dress.drape with three more things: boots that move with the feet (h.boots), a rest shape (garment key 'rest': the cut of the cloth, longer than the leg), more time to settle"""
    import folk_dress as DR
    if "drape" in _cur: return _cur["drape"]
    s = inspect.getsource(DR.drape); a = '    mid = h.P[h.I["pelvis"]]\n'; assert a in s
    s = s.replace("def drape(", "def drape_c21(").replace(a, a + '''    for k, (v, F, W_) in enumerate(getattr(h, "boots", [])):
        o = L.mesh("sim_boot", v, F); pc2(f"{tmp}/{tag}_boot{k}.pc2", np.stack([sk(v, W_, a_) for a_ in A])); cached(o, f"{tmp}/{tag}_boot{k}.pc2"); o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .003; o.collision.thickness_inner = .01; o.collision.cloth_friction = 25; made.append(o)
'''); a = '        if "growmap" in g:\n'; assert a in s
    s = s.replace(a, '''        if "rest" in g: o.shape_key_add(name="Basis", from_mix=False); kb = o.shape_key_add(name="rest", from_mix=False); kb.data.foreach_set("co", np.asarray(g["rest"], np.float32).ravel()); kb.value = 0.; s.rest_shape_key = kb
''' + a); exec(s, DR.__dict__); _cur["drape"] = DR.drape_c21; return DR.drape_c21


def narrow(h, pa, ease, sho, end):
    """trouser legs come close to the leg: the air between them shrinks to ease(z); round the boot shaft they stay outside"""
    from folk_tack import tree, near; from folk_human import normals; import folk_dress as DR
    s = h.k / .1; b = h.v0[:13380]; T = tree(b, [h.b["F"][i] for i in h.b["body"]]); Ts = tree(sho.v, sho.F); v = pa.v.copy(); crotch = h.J[h.I["thigh_l"]][2] - .075 * s; an = h.J[h.I["foot_l"]]
    for it in range(3):
        for i, p in enumerate(v):
            c, n, d = near(T, p); e = ease(p[2]); g = (p - c) @ n
            if g < .006 * s: v[i] = c + n * .007 * s
            elif d > e: k = 1. if p[2] < crotch else float(np.clip(1 - (p[2] - crotch) / (.13 * s), 0, 1)) * .8; v[i] = p + (c + (p - c) * e / d - p) * k
        v = DR.relax(v, pa.F, 6, .5, pa.rim.astype(float) * .5)
    for i in np.flatnonzero(v[:, 2] < end + .10 * s):                    # outside the shaft
        sg = 1 if v[i, 0] > 0 else -1; o = np.array([an[0] * sg, an[1], v[i, 2]]); u = v[i] - o; r = np.linalg.norm(u); u /= r; q = o + u * .3; hit, n = DR.cast(Ts, q, -u, .3) if hasattr(DR, "cast") else __import__("folk_tack").cast(Ts, q, -u, .3)
        if hit is not None: v[i] = o + u * max(r, (hit - o) @ u + .011 * s)
    return v


def hang(h, sh):
    """the end of an untucked shirt hangs round the hips and does not stand open like a bell: from the waist down it follows the pelvis"""
    import folk_dress as DR
    s = h.k / .1; q0 = h.sewn.v; new = h.shirt[0].copy(); F = h.shirt[1]; wz = h.J[h.I["spine_01"]][2]; t = np.clip((wz + .13 * s - q0[:, 2]) / (.15 * s), 0, 1); t = t * t * (3 - 2 * t) * (np.abs(q0[:, 0]) < .27 * s) * .88; to = h.skin(q0, h.sewn.W); v = new + (to - new) * t[:, None]; v = DR.relax(v, F, 5, .5, 1 - np.clip(t, 0, 1)); nv = sh[0].copy(); nv[:len(v)] = v; ex = np.arange(len(v), len(nv))
    if len(ex): nv[ex] = DR.ride_along(new, F, v, nv[ex])
    if hasattr(h, "buttons"): h.buttons = (DR.ride_along(new, F, v, h.buttons[0]), h.buttons[1])
    h.shirt = (v, F); return (nv, sh[1])


def drag(h, pa, pv, seed, amp=1.):
    """folds wide enough for this cloth (16 mm between points): behind and round the knee, from the crotch outwards, slanting over the thigh. Laid out on the leg at rest, pushed along the normal of the posed cloth"""
    from folk_human import normals
    s = h.k / .1; r = np.random.default_rng(seed + 700); v0 = pa.v; U, n = r.uniform, r.normal; H_ = np.zeros(len(v0))
    for q, sg in (("l", 1), ("r", -1)):
        p, k = h.J[h.I["thigh_" + q]], h.J[h.I["calf_" + q]]; ax = (k - p) / np.linalg.norm(k - p); ln = np.linalg.norm(k - p); f = np.array([0, -1., 0]); f = f - ax * (f @ ax); f /= np.linalg.norm(f); g = np.array([sg * 1., 0, 0]); g = g - ax * (g @ ax); g /= np.linalg.norm(g); d = v0 - p; t = d @ ax; th = np.arctan2(d @ g, d @ f); R_ = .080 * s; m = np.clip(v0[:, 0] * sg / (.02 * s), 0, 1) * np.clip((t / s + .03) / .06, 0, 1)
        L_ = [(x, n(180, 28), n(90, 13), U(.050, .075), U(.013, .017), U(.009, .013)) for x in (.90, .985, 1.07)] + [(U(.86, 1.02), n(10, 45), n(82, 20), U(.045, .07), U(.013, .017), U(.005, .009)) for _ in range(3)] + [(U(.03, .22), n(-95, 28), n(52, 14), U(.07, .11), U(.013, .018), U(.008, .012)) for _ in range(3)] + [(U(.02, .20), n(165, 25), -n(58, 12), U(.06, .09), U(.013, .017), U(.006, .010)) for _ in range(2)] + [(U(.35, .80), U(50, 200), n(22, 16), U(.09, .14), U(.015, .021), U(.006, .010)) for _ in range(4)] + [(U(1.15, 1.45), U(90, 260), n(60, 18), U(.05, .08), U(.014, .018), U(.006, .010)) for _ in range(3)]
        for a, b, an, l, w, hh in L_:
            da = t - a * ln; db = (th - np.radians(b) + np.pi) % (2 * np.pi) - np.pi; db = db * R_; c, z = np.cos(np.radians(an)), np.sin(np.radians(an)); u = da * c + db * z; e = -da * z + db * c; l, w, hh = l * s, w * s, hh * s * amp; e = e - n(0, 1.) * u * u; H_ += m * hh * np.exp(-(u / l) ** 2) * (np.exp(-(e / w) ** 2) - .38 * np.exp(-((e - 1.8 * w) / w) ** 2) - .22 * np.exp(-((e + 1.8 * w) / w) ** 2))
    return pv + normals(pv, pa.F) * np.clip(H_, -.006 * s, .020 * s)[:, None]


def settle(h, pa, pv, seed, low=-.030, amp=1.):
    """the trouser leg that is too long: its end comes down on to the instep, the surplus lies above it in two or three slanting folds, deepest in front and behind"""
    s = h.k / .1; r = np.random.default_rng(seed + 900); v0 = pa.v; pv = pv.copy(); smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for q, sg in (("l", 1), ("r", -1)):
        a, b = h.P[h.I["calf_" + q]], h.P[h.I["foot_" + q]]; ax = (b - a) / np.linalg.norm(b - a); toe = h.P[h.I["ball_" + q]] - b; toe = toe - ax * (toe @ ax); toe /= np.linalg.norm(toe); sd = np.cross(ax, toe); m = (v0[:, 0] * sg > 0) & (v0[:, 2] < h.J[h.I["calf_l"]][2] - .06 * s); i = np.flatnonzero(m); z0 = v0[i, 2]; end = z0.min(); up = (z0 - end) / s; t = (pv[i] - b) @ ax; hem = np.median(t[up < .012]); o = pv[i] - b - t[:, None] * ax; th = np.arctan2(o @ sd, o @ toe); down = max(0., low * s - hem)
        print("  hem %s %.0f mm above its place" % (q, down * 1000)); k = smooth(1 - up / .27) ** .8; t2 = t + down * k - .012 * s * np.cos(th) * smooth(1 - up / .10); H_ = np.zeros(len(i)); x = up + .0
        for c, w, h_ in ((.030, .013, .012), (.070, .014, .013), (.112, .016, .009), (.160, .018, .005)):
            ph, sl, tw = r.uniform(-.6, .6) + (np.pi if r.random() < .4 else 0), r.uniform(.008, .018) * r.choice([-1, 1]), r.uniform(-.006, .006); d = x - c - sl * np.sin(th + ph) - tw * np.cos(2 * th + ph); H_ += h_ * amp * s * (.55 + .45 * np.cos(th - ph)) * (np.exp(-(d / w) ** 2) - .55 * np.exp(-((d + 1.7 * w) / (w * .8)) ** 2))
        n = o / np.maximum(np.linalg.norm(o, axis=1), 1e-6)[:, None]; pv[i] = b + t2[:, None] * ax + o * (1 - .15 * smooth(1 - up / .15))[:, None] + n * H_[:, None]
    return pv


def shirt_trousers(h, solids, o, tag):
    """folk_wear.shirt_trousers with trousers cut close to the leg and too long for it"""
    import folk_dress as DR, folk_wear as FW, folk_human as H
    s = h.k / .1; az, kz = h.J[h.I["foot_l"]][2], h.J[h.I["calf_l"]][2]; W = _cur["W"]; sho = W.sho; sim = drape2(); f0, d0 = DR.Wear, DR.drape; e_ = o.get("ease", 1.45)
    def Wear(name, h_, *a, **k):
        g = f0(name, h_, *a, **k)
        if name != o.get("pants", "toigo_wool_pants"):
            if o.get("tuck", 1) == 0:                                      # hangs over the trousers: longer, and closer at its end
                wz = h_.J[h_.I["spine_01"]][2]; z = g.v[:, 2].copy(); t = np.clip((wz + .02 * s - z) / (wz + .02 * s - z.min()), 0, 1) * (np.abs(g.v[:, 0]) < .27 * s); y0 = h_.J[h_.I["pelvis"]][1]; g.v[:, 2] -= o.get("tail", .07) * s * t; g.v[:, 0] *= 1 - .07 * t; g.v[:, 1] = y0 + (g.v[:, 1] - y0) * (1 - .07 * t)
            return g
        end = g.v[:, 2].min(); ease = lambda z: float(np.interp(z, [end, az + .22 * s, kz - .03 * s, kz + .08 * s, kz + .30 * s, kz + .42 * s], [.026, .017, .016, .017, .020, .024])) * s * e_; g.v = narrow(h_, g, ease, sho, end); return g
    def drape(tg, garments, h_, sol=(), **k):
        g = garments[0]; v = g["v"]; end = v[:, 2].min(); r = v.copy(); z = v[:, 2]; long_ = o.get("long", .085) * s; zs = az + .27 * s; t = np.clip((zs - z) / (zs - end), 0, 1); leg = np.clip((h.J[h.I["thigh_l"]][2] - .10 * s - z) / (.05 * s), 0, 1); r[:, 2] -= long_ * t ** 1.2 + .030 * s * leg * np.clip((kz + .14 * s - z) / (.28 * s), 0, 1); g.update(rest=r, grow=.015, bend=o.get("bendp", .10), mass=.34, stiff=22, selfc=True, quality=8); h_.boots = [(sho.v, sho.F, sho.W)]; e = np.array([(f[0], f[1]) for f in g["F"]]); print("CLOTH trousers", len(v), "edge %.1f mm" % (1000 * np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).mean()), "hem at %.3f" % end, "ankle %.3f" % az, flush=True)
        return sim(tg, garments, h_, sol, move=26, rest=34)
    DR.Wear, DR.drape = Wear, drape
    try:
        r = FW._shirt_trousers0(h, solids, {**o, "hem": .030, "bag": .0}, tag); pv = settle(h, h.sewn_t, drag(h, h.sewn_t, h.trousers[0], o.get("seed", 1), o.get("drag", 1.)), o.get("seed", 1), amp=o.get("stack", 1.6)); h.trousers = (pv, h.trousers[1]); sh = r[0]
        if o.get("tuck", 1) == 0: sh = hang(h, sh)
        return [sh, h.trousers]
    finally: DR.Wear, DR.drape = f0, d0


def cargo(W, w=.135, hh=.17):
    """Person.cargo on a narrow leg: a ray that passes beside the leg takes the nearest point of the cloth"""
    import folk_person as PE; c0 = PE.cast
    def cast(T, o, d, *a):
        p, n = c0(T, o, d, *a)
        if p is None:
            from folk_tack import near
            p, n, _ = near(T, (o[0] / .7 * .11, o[1], o[2])); n = n if n[0] * o[0] > 0 else -n
        return p, n
    PE.cast = cast
    try: return PE.Person._cargo0(W, w, hh)
    finally: PE.cast = c0


def patch():
    import folk_wear as FW, folk_person as PE
    if not hasattr(PE.Person, "_cargo0"): PE.Person._cargo0 = PE.Person.cargo; PE.Person.cargo = cargo
    if not hasattr(FW, "_shirt_trousers0"): FW._shirt_trousers0 = FW.shirt_trousers; FW.shirt_trousers = shirt_trousers


# --- straps --------------------------------------------------------------------------------------------------------------------------------
def straps(W, kind):
    """high: suspenders that cross at the neck and run apart to the sides; pack: Y in the middle of the back and two straps from the neck to the armpits"""
    import folk_dress as DR, folk_tack as TK; from folk_tack import tree, cast, near; from folk_human import unit
    h, k = W.h, W.s; sw = h.sewn; v0, F0, new = sw.v, sw.F, h.shirt[0]; tri = np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]); T = tree(v0, tri); Tn = tree(new, tri); wz = h.J[h.I["spine_01"]][2] + (.03 - .07) * k; top = h.J[h.I["upperarm_l"]][2] + .05 * k; ys = h.J[h.I["upperarm_l"]][1]; H_ = top - wz
    over = lambda x: [("f", x * 1.1, z) for z in np.linspace(wz, top - .03 * k, 12)] + [("t", x, y * k) for y in (-.04, 0, .04)]; back = lambda P: [("b", np.interp(u, np.linspace(0, 1, len(P)), [p[0] for p in P]) * k, top - .045 * k - np.interp(u, np.linspace(0, 1, len(P)), [p[1] for p in P]) * (H_ - .045 * k)) for u in np.linspace(0, 1, 22)]; L_ = []
    for sg in (1, -1):
        if kind == "high": L_.append((over(sg * .072 * k) + back([(sg * .062, 0), (-sg * .085, .42), (-sg * .150, 1.)]), .030))
        else: L_ += [(over(sg * .085 * k) + back([(sg * .082, 0), (sg * .035, .28), (sg * .004, .56)]), .034), (back([(sg * .030, .05), (-sg * .070, .18), (-sg * .150, .52)]), .024)]
    if kind == "pack": L_.append((back([(0, .54), (0, .78), (0, 1.)]), .036))
    for pts, w in L_:
        Q = []
        for t, a, b in pts:
            p, n = cast(T, (a, -.7, b), (0, 1, 0)) if t == "f" else cast(T, (a, .7, b), (0, -1, 0)) if t == "b" else cast(T, (a, ys + b, 3.), (0, 0, -1))
            if p is not None: Q.append(p)
        q = TK.smooth(DR.ride_along(v0, F0, new, np.array(Q)), 70); N = np.zeros_like(q)
        for it in range(16):                                               # a strap under tension runs straight over the creases, never through the cloth: smoothed and lifted in turns
            if it < 15:
                for _ in range(2): q[1:-1] = q[1:-1] * .4 + (q[:-2] + q[2:]) * .3
            for i in range(len(q)):
                c, n, d = near(Tn, q[i]); N[i] = n; g = (q[i] - c) @ n
                if g < .0065: q[i] += n * (.0065 - g)
        for it in range(12): N[1:-1] = unit(N[1:-1] + N[:-2] + N[2:])
        V, F = TK.ribbon(q, N, w * k, .0030); W.P.append(("braces", V, F, "braces", {}, None))


# --- one man -------------------------------------------------------------------------------------------------------------------------------
def one(k, out):
    import bpy, time, folk_lib as L, folk_person as PE, folk_mats as MT, folk_tack as TK, film; from folk_human import unit; from folk_tack import near, cast
    t0 = time.time(); L.new(); patch(); q = R[k]; _cur["k"] = k; P, yaw, p_, l_ = eye(); at = P[:2] + film.polar(yaw + q["b"], q["d"]); sp = {**q["spec"], "blouse": q["spec"].get("blouse", 1), "lean": 6}; sp["cut"] = {**B(folds=1.9, seed=k), **sp.get("cut", {})}; T, fv = foil(at); W = PE.Person(f"folk21_{k}", sp, at, yaw + q["b"] + q["t"]); _cur["W"] = W; a = math.radians(yaw + q["b"]); view = np.array([math.sin(a), math.cos(a), 0]); side = np.array([view[1], -view[0], 0]); extra = []
    for s in "lr":
        if q.get("clav_" + s): sp["clav_" + s] = q["clav_" + s]
    mem("body"); stance(W); h = W.h; I = h.I
    for hh in (.3, .8, 1.2, 1.6, 2.): c, n = cast(T, np.array([*at, W.z0 + hh]) - view * .5, view, 4.); print("foil at %.1f: %.2f m" % (hh, (c - [*at, 0]) @ view) if c is not None else "foil at %.1f: none" % hh)
    for s, (x, y, z) in q.get("press", {}).items(): W.press(s, T, [*at, W.z0] + view * y - side * x + np.array([0, 0, z]), lift=.024)
    if k == 1:                                                        # pole: its tip holds the upper edge of the foil
        g = _foil["v"]; b = (np.degrees(np.arctan2(g[:, 0] - P[0], g[:, 1] - P[1])) - yaw + 180) % 360 - 180; m = np.abs(b + 6.4) < .5; tip = g[m][g[m][:, 2].argmax()] - view * .03; Tf = strip(at, side, -.25, 1.0); h.set(clavicle_r=(0, 20, 0)); sh = W.w(h.P[I["upperarm_r"]]); hr = sh + unit(np.array([0, 0, .88]) + view * .22 + side * .42) * .49 * W.s; 
        for _ in range(40):                                              # the pole stays in front of the foil all along
            X = hr + (tip - hr) * np.linspace(.1, 1, 40)[:, None]; g_ = [(c - x) @ view for x in X for c, n in [cast(Tf, x - view * 1.5, view, 3.)] if c is not None]
            if not g_ or min(g_) > .03: break
            tip = tip - view * .04
        print("pole tip %d steps nearer, foil behind it by %.2f m" % (_, min(g_) if g_ else 9)); ax = unit(tip - hr); pa = W.M.T @ view; W.grip("r", hr, ax, pa + [0, 0, .1]); W.spec["hand_l"] = dict(rel=(.13, -.20, -.44), fingers=(-.05, -.55, -.85), palm=(-1, .1, 0), curl=.40, pole=(.6, 1, 0)); W.arm("l", 1); a_, e = hr - ax * .42, tip; pole(extra, a_, e, TK, "pole")
    if k == 4:                                                        # red rod: both ends of his grip on it, its tip on the foil
        c, n = cast(T, np.array([*at, W.z0 + 2.05]) + side * .16 - view * .5, view, 4.); hl = W.w(h.P[I["upperarm_l"]]) + view * .36 + side * .24 + np.array([0, 0, -.06]); ax = unit(c - hl); W.grip("l", hl, ax, (-.5, -.2, -.8)); W.grip("r", hl - ax * .24, ax, (.5, -.2, -.8), pole=(-1, .3, -.2)); pole(extra, hl - ax * .42, c - ax * .01, TK, "pole")
    mem("pose"); W.dress().check(); mem("clothes"); straps(W, sp["straps"]) if sp.get("straps") else None; mt = MT.person(f"21_{k}", 210 + k, dust=.30, **q["mat"]); mt["pole"] = MT.plastic("folk_pole", (.03, .10, .42), .4) if k != 4 else MT.plastic("folk_pole_red", (.26, .045, .030), .45); col = bpy.data.collections.new(f"folk_2021_{k}"); W.put(col, mt)
    if k == 6:                                                         # roll of foil tape in the hand near us
        c = W.w(h.P[I["middle_01_l"]]) + W.M @ np.array([-.030, -.02, -.035]); th = np.linspace(0, 2 * np.pi, 33)[:-1]; ring = lambda r, z: np.stack([r * np.cos(th), 0 * th + z, r * np.sin(th)], 1) @ W.M.T + c; V = np.concatenate([ring(.048, -.024), ring(.048, .024), ring(.036, .024), ring(.036, -.024)]); F = [[a * 32 + j, a * 32 + (j + 1) % 32, ((a + 1) % 4) * 32 + (j + 1) % 32, ((a + 1) % 4) * 32 + j] for a in range(4) for j in range(32)]; extra.append(("tape", V, TK.outward(V, F), "steel"))
        a_ = c + W.M @ np.array([0, 0, .049]); e = (W.w(h.P[I["thumb_03_r"]]) + W.w(h.P[I["index_03_r"]])) / 2; e = e + unit(e - a_) * .035; u = np.linspace(0, 1, 24)[:, None]; Q = a_ * (1 - u) + e * u - np.array([0, 0, .035]) * np.sin(np.pi * u) ** 2; d = np.gradient(Q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.cross(d, W.M @ np.array([0, -1., 0])); N = N * np.sign(N[:, 2:]); N /= np.linalg.norm(N, axis=1)[:, None]; V, F = TK.ribbon(Q, N, .046, .0008); extra.append(("strip", V, F, "steel")); print("tape strip %.2f m from the roll to his fingers" % np.linalg.norm(e - a_))
    for n, V, F, m in extra: L.mesh(f"folk21_{k}_{n}", V, F, [mt[m]], col=col)
    print("MAN", k, W.say, round(time.time() - t0, 1)); fo = foil(at, 1.6)[0]
    for n, v, F, *_ in W.P:                                            # does anything stand inside the foil?
        w = W.w(v); w = w[::7]; bad = 0
        for p in w:
            c, m, d = near(fo, p); m = m if m[2] > 0 or m @ view < 0 else -m
            if d < .12 and (p - c) @ m < -.004: bad += 1
        if bad: print("  in the foil:", n, bad, "of", len(w))
    L.save(out); print("BUILT", k, round(time.time() - t0, 1), "s", os.path.getsize(out) // 1000, "kB", "peak %.2f GB" % (__import__("resource").getrusage(__import__("resource").RUSAGE_SELF).ru_maxrss / 1048576))


def pole(extra, a, e, TK, m):
    from folk_human import unit
    ax = unit(e - a); V, F = TK.tube(np.linspace(a, e, 12), .0145, 14); extra.append(("pole", V, F, m)); V, F = TK.tube(np.linspace(e - ax * .10, e, 3), .020, 14); extra.append(("pole_end", V, F, "steel")); print("pole %.2f m" % np.linalg.norm(e - a))


# --- test picture --------------------------------------------------------------------------------------------------------------------------
def see(out, who, crop, spp=32):
    import bpy, folk_lib as L, film, ground, look; from mathutils import Vector
    S = L.new(); L.stage((2560, 1440), int(spp), exposure=1.5, rot=0, floor=False)
    for f, c in ([(who, "folk_2021")] if who.endswith(".blend") else [(ROOT + "share/folk_2021.blend", "folk_2021")] if who == "all" else [(OUT % int(k), f"folk_2021_{k}") for k in who.split(",")]):
        with bpy.data.libraries.load(f) as (x, y): y.collections = [c]
        S.collection.children.link(y.collections[0])
    at, yaw, pitch, lens = eye(); look.photo_sky("kloofendal_misty_morning_puresky", 205., 38., 1., sun=.035); d = np.load(ROOT + "folk/tmp/foil.npz"); m = L.M("test_foil"); m.set(Base_Color=(.45, .45, .45), Metallic=1., Roughness=.30); L.mesh("test_foil", d["v"], d["f"], [m.m], smooth=False)
    g = np.linspace(-20, 20, 161); X, Y = np.meshgrid(g, g); Z = ground.height(X, Y); n = len(g); m = L.M("test_ground"); nz = m.noise(1.5, 8); m.set(Base_Color=m.mix(nz, (.13, .065, .035), (.20, .11, .065)), Roughness=.95, Normal=m.bump(m.noise(20, 8), .02)); L.mesh("test_ground", np.stack([X, Y, Z], -1).reshape(-1, 3), [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(n - 1) for j in range(n - 1)], [m.m])
    c = L.camera((0, 0, 0), (0, 1, 0), lens); y, p = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))); c.location = at; c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); q = [float(x) for x in crop.split(",")]; r = S.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = q[0], q[2], 1 - q[3], 1 - q[1]; L.shoot(out)


def all_(out=ROOT + "folk_c/out/folk_2021_new.blend"):
    import folk_2021 as F21
    F21.all_(out, sorted(R), "c21n", "folk_2021")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "one":
        for k in a[1:]:
            try: one(int(k), OUT % int(k))
            except Exception:
                import traceback; print("FAILED", k); traceback.print_exc()
    elif a[0] == "see": see(*a[1:])
    else: all_(*a[1:2])
