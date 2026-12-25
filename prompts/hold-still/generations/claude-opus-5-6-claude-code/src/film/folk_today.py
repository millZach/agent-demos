"""Today: visitors on the path, two split-rail fences and the carved sign.
   one:  blender -b --factory-startup -P src/folk_today.py -- one 5 [6 ...]     -> out/ct_5.blend
   all:  blender -b --factory-startup -P src/folk_today.py -- all               -> share/folk_today.blend, collection folk_today with children folk_today_1.. (people), folk_today_fence, folk_today_sign"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
B = dict
JEANS, NAVY, KHAKI, BLACK, GREY, WHITE, STONE = (.045, .075, .135), (.012, .018, .040), (.30, .225, .125), (.012, .012, .013), (.12, .12, .125), (.62, .61, .58), (.36, .31, .23)
TEE_M, TEE_W, SHIRT = "elvs_crude_t-shirt_male", "joepal_crude_t-shirt_female", "elvs_male_shirt_untucked_bd1"
SNEAK = "punkduck_running_shoes_01"
# --- arms, measured from the shoulder in units of a person of 1.76 m
def phone(up=.02): return B(hand_r=B(rel=(.135, -.36, up), fingers=(.25, -.25, .94), palm=(.55, -.75, .1), curl=.45), hand_l=B(rel=(-.135, -.36, up), fingers=(-.25, -.25, .94), palm=(-.55, -.75, .1), curl=.45))
def phone1(up=.0): return B(hand_r=B(rel=(.10, -.37, up), fingers=(.2, -.25, .94), palm=(.5, -.8, .1), curl=.45))
HIPS = lambda q, sg: {"hand_" + q: B(rel=(sg * .015, .02, -.385), fingers=(-sg * .55, -.75, -.25), palm=(-sg * .6, .35, -.6), pole=(sg * 1., .55, 0), curl=.35)}
POCKET = lambda q, sg: {"hand_" + q: B(rel=(sg * .015, -.03, -.455), fingers=(-sg * .25, -.35, -1), palm=(-sg, .1, 0), pole=(sg * .8, .9, 0), curl=.3)}
POINT = B(hand_r=B(rel=(-.10, -.39, .30), fingers=(-.12, -.78, .62), palm=(.7, -.1, -.6), curl=(.02, .85, .9, .9), thumb=.7))
STRAP = lambda q, sg: {"hand_" + q: B(rel=(-sg * .055, -.17, -.11), fingers=(-sg * .55, -.1, .85), palm=(-sg * .2, .9, .1), curl=.8, pole=(sg * .5, .2, -1.))}
def st(a=0, w=1., f=.0): return B(foot_l=(.10 * w, -.03 - f, 10 + a, 0), foot_r=(-.10 * w, .05 + f, 14 - a, 0), hip=(.018, 0))
# az: compass from the tree, r: metres outside the inner fence, f: turn against looking at the tree (180 = back to the tree)
R = {
    1: B(az=147., r=1.0, f=8, body=B(age=.60, weight=.62, height=1.80), face="middleage_caucasian_male", top=TEE_M, shirt=(.10, .16, .24), short=.07, pants=KHAKI, hat=("cap", 2), cap=(.03, .05, .09), up=24, pose={**HIPS("l", 1), **HIPS("r", -1), **st(4, 1.25)}),
    2: B(az=149.7, r=1.2, f=-6, body=B(gender=0, age=.56, weight=.52, height=1.67), face="middleage_caucasian_female", top=TEE_W, shirt=WHITE, pants=JEANS, long=.36, hc=(.10, .050, .020), up=16, pose={**phone(.10), **st(-4)}),
    3: B(az=152.2, r=.75, f=12, body=B(age=.150, weight=.45, height=1.30), face="young_caucasian_male2", top=TEE_M, shirt=(.42, .030, .022), short=.05, pants=NAVY, up=26, pose=st(5)),
    4: B(az=157.6, r=2.1, f=4, body=B(age=.84, weight=.60, height=1.75), face="old_caucasian_male", top=SHIRT, rolled=.55, shirt=(.33, .30, .22), pants=STONE, hat=("sun_hat", 1), felt=(.36, .30, .20), up=14, pose={**POCKET("l", 1), **st(2)}),
    5: B(az=159.9, r=1.9, f=-14, body=B(gender=0, age=.82, weight=.58, height=1.62), face="old_caucasian_female", top=SHIRT, shirt=(.36, .27, .42), pants=(.33, .30, .26), long=.11, hc=(.48, .46, .43), up=16, pose=st(-3)),
    6: B(az=160.8, r=.80, f=174, body=B(age=.57, weight=.57, height=1.83), face="middleage_caucasian_male", top=TEE_M, shirt=(.018, .032, .085), pants=JEANS, up=0, pose=st(3)),
    7: B(az=162.9, r=.72, f=184, body=B(gender=0, age=.54, weight=.48, height=1.69), face="young_caucasian_female", top=TEE_W, shirt=(.55, .16, .10), short=.10, pants=(.10, .15, .22), long=.42, hc=(.22, .125, .045), up=0, pose={**POCKET("r", -1), **st(0)}),
    8: B(az=161.9, r=1.32, f=178, body=B(gender=0, age=.165, weight=.45, height=1.36), face="young_caucasian_female", top=TEE_W, shirt=(.62, .42, .035), short=.06, pants=(.06, .09, .15), long=.30, hc=(.24, .14, .05), up=0, pose=st(0, .9)),
    9: B(az=165.2, r=.95, f=190, body=B(age=.33, weight=.42, height=1.71), face="young_caucasian_male", top=TEE_M, shirt=(.020, .020, .022), short=.04, pants=GREY, hat=("cap", -3), cap=(.30, .03, .025), up=0, pose={**POCKET("l", 1), **POCKET("r", -1), **st(5)}),
    10: B(az=164.0, r=4.1, f=0, body=B(age=.51, weight=.5, height=1.77), face="young_asian_male", race=(.1, 0, .9), top=TEE_M, shirt=(.055, .16, .075), pants=(.050, .048, .042), pack=(.035, .045, .055), up=2, pose={**phone(.0), **st(0, 1.2)}),
    11: B(az=168.1, r=1.5, f=8, body=B(age=.53, weight=.52, height=1.85), face="young_caucasian_male2", top=TEE_M, shirt=(.50, .48, .43), short=.06, pants=(.07, .085, .06), up=22, pose={**HIPS("l", 1), **st(3, 1.1)}),
    12: B(az=170.5, r=1.25, f=-12, body=B(gender=0, age=.52, weight=.46, height=1.70), face="young_caucasian_female2", top=TEE_W, shirt=(.045, .21, .24), pants=BLACK, long=.34, hc=(.030, .018, .010), up=18, pose={**POINT, **st(-2)}),
    13: B(az=190.9, r=2.8, f=10, body=B(age=.58, weight=.5, height=1.81), face="jartur69_middleage_slavic_male_with_genitals_and_beard", top=SHIRT, rolled=.40, shirt=(.13, .155, .10), short=.08, pants=STONE, hat=("sun_hat", 3), felt=(.20, .175, .12), pack=(.33, .075, .020), beard=.6, up=20, pose={**STRAP("l", 1), **st(6, 1.15)}),
    14: B(az=188.6, r=1.0, f=-4, body=B(gender=0, age=.53, weight=.55, height=1.65), face="young_african_female", race=(.1, .9, 0), top=SHIRT, shirt=(.38, .022, .030), pants=NAVY, long=.20, hc=(.008, .006, .005), up=20, pose={**phone(.13), **st(0)}),
    15: B(az=193.6, r=1.35, f=6, body=B(age=.60, weight=.54, height=1.70), face="middleage_asian_male", race=(.05, 0, .95), top="namuhekam_male_polo_shirt", shirt=(.58, .57, .55), short=.05, pants=NAVY, up=15, pose={**phone1(.06), **st(3)}),
    16: B(az=196.3, r=1.1, f=-10, body=B(gender=0, age=.58, weight=.44, height=1.58), face="middleage_asian_female", race=(.05, 0, .95), top=SHIRT, shirt=(.30, .43, .55), pants=(.50, .49, .46), long=.16, hc=(.010, .008, .007), hat=("sun_hat", 2), felt=(.55, .49, .37), up=16, pose=st(-3)),
    17: B(az=202.8, r=2.4, f=70, body=B(age=.57, weight=.55, height=1.82), face="middleage_caucasian_male", top=SHIRT, tuck=1, shirt=(.22, .22, .20), pants=(.030, .040, .024), hat=("campaign_hat", 0), felt=(.33, .25, .15), shoes="mindfront_shoes_biker_boots_male", up=2, pose={**HIPS("l", 1), **st(4, 1.2)}),
    18: B(az=207.0, r=1.4, f=2, body=B(age=.55, weight=.56, height=1.84), face="young_african_male", race=(.05, .95, 0), top=TEE_M, shirt=(.60, .22, .030), pants=JEANS, up=22, pose={**POCKET("r", -1), **st(2)}),
    19: B(az=209.9, r=1.0, f=-8, body=B(gender=0, age=.135, weight=.45, height=1.20), face="young_african_female", race=(.05, .95, 0), top=TEE_W, shirt=(.60, .22, .33), short=.05, pants=(.30, .30, .34), long=.10, hc=(.008, .006, .005), up=26, pose=st(0, .9)),
    20: B(az=142.2, r=1.7, f=22, body=B(gender=0, age=.60, weight=.55, height=1.66), face="middleage_caucasian_female", top=TEE_W, shirt=(.16, .06, .20), short=.09, pants=KHAKI, long=.13, hc=(.34, .22, .09), hat=("cap", 0), cap=(.45, .43, .40), pack=(.03, .10, .11), up=12, pose={**STRAP("l", 1), **STRAP("r", -1), **st(2)})}


def muted(c, k=.50, d=.80): g = .3 * c[0] + .6 * c[1] + .1 * c[2]; return tuple((g + (x - g) * k) * d for x in c)          # film colours: nothing glows
for _q in R.values(): _q.update({x: muted(_q[x], *((.70, .95) if x == "pants" else ())) for x in ("shirt", "pants", "pack", "cap") if x in _q})
R[7]["hc"], R[8]["hc"], R[20]["hc"] = (.075, .045, .023), (.085, .052, .026), (.13, .085, .042)


def rail_r(az):
    """inner fence: same line as the rail of the moving film (things.rail_r)"""
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); az = np.asarray(az, float) % 360; return 9.3 + 7.2 * ss(118., 150., az) * (1 - ss(178., 206., az))


def outer_r(az): return rail_r(az) + 5.6 - 1.2 * np.exp(-((np.asarray(az, float) - 192) / 14) ** 2)


def long_hair(h, T, L, seed, cap=None, n=2600, K=13):
    """hair that falls over the back: strands grown from the scalp, kept outside the head and the shirt (T)"""
    import folk_human as H, folk_dress as DR; from folk_human import unit; from folk_tack import near
    DR.scalp_mask(h); r = np.random.default_rng(seed); b = h.b; s = h.k / .1; F = [b["F"][i][:4] if len(b["F"][i]) >= 4 else list(b["F"][i]) + [b["F"][i][-1]] for i in H._c["scalpF"]]; F = np.array([[int(x) for x in f] for f in F]); v = h.v0; A = np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1); j = r.choice(len(F), n, p=A / A.sum()); w = r.dirichlet([1, 1, 1, 1], n); P = (v[F[j]] * w[..., None]).sum(1)
    if cap is not None: ok = P[:, 2] < cap; P = P[ok]; n = len(P)
    i = h.I["head"]; G = h.G[i]; c = np.array([0, h.J[i][1] - .01 * s, h.J[i][2] + .09 * s]); d = unit(P - c); x = np.sign(P[:, 0] + r.normal(0, .004, n)); wish = np.stack([x * .75, np.full(n, .62), np.zeros(n)], 1); P = (P - h.J[i]) @ G.T + h.P[i]; d, wish = d @ G.T, wish @ G.T; Ln = L * s * (1 + r.normal(0, .07, n)); st_ = (Ln / (K - 1))[:, None]; X = np.zeros((n, K, 3)); X[:, 0] = P; lift = .003 + .013 * r.random(n) ** 1.3; cl = r.normal(size=(60, 3))[r.integers(0, 60, n)]
    for k in range(1, K):
        a = max(0, 1 - (k - 1) * L / (K - 1) / .10); d = unit(d * .45 + (np.array([0, 0, -1.]) * (1.1 - .5 * a) + wish * (.10 + .95 * a)) * .55 + cl * .035); q = X[:, k - 1] + d * st_
        for u in range(n):
            p, m, dd = near(T, q[u]); g = (q[u] - p) @ m
            if dd < .07 and g < lift[u]: q[u] += m * (lift[u] - g)
        d = unit(q - X[:, k - 1]); X[:, k] = X[:, k - 1] + d * st_
    q = (X - h.P[i]) @ G + h.J[i]; ez = v[14598:14742, 2].mean(); fy = v[14598:14742, 1].mean(); face = (np.abs(q[..., 0]) < .062 * s) & (q[..., 1] < fy + .025 * s) & (q[..., 2] < ez + .055 * s) & (q[..., 2] > ez - .13 * s); return X[~face.any(1)]          # the face stays free


def pack(W, col, mt, name):
    """day pack on the back with two straps"""
    import bpy, folk_lib as L, folk_mats as MT; from folk_tack import tree, cast, outward
    h, k = W.h, W.s; i = h.I["spine_03"]; G, T = h.G[i], tree(h.shirt[0], h.shirt[1]); o = h.P[i] + G @ np.array([0, 0, -.06 * k]); p, n = cast(T, o + G[:, 1] * .5, -G[:, 1], .6); p = o + G[:, 1] * .13 if p is None else p; w, d, hh = .150 * k, .085 * k, .225 * k; nu, nv = 28, 15; V = []
    for a in np.linspace(-np.pi / 2, np.pi / 2, nv):
        for b in np.arange(nu) * 2 * np.pi / nu: sp = lambda x, e: np.sign(x) * np.abs(x) ** e; V.append([w * sp(np.cos(a), .45) * sp(np.cos(b), .5) * (1 - .10 * np.sin(a)), d * sp(np.cos(a), .45) * sp(np.sin(b), .55) * (1.12 - .22 * np.sin(a)), hh * sp(np.sin(a), .7)])
    F = [[i_ * nu + j, i_ * nu + (j + 1) % nu, (i_ + 1) * nu + (j + 1) % nu, (i_ + 1) * nu + j] for i_ in range(nv - 1) for j in range(nu)]; V = np.array(V); V2 = V * [.72, .35, .42] + [0, d * 1.02, -hh * .38]; c = p + G[:, 1] * (d * 1.02 + .006); F2 = [[x + len(V) for x in f] for f in F]; V = np.concatenate([V, V2]) @ G.T + c; L.mesh(f"{W.name}_pack", W.w(V), outward(V[:nu * nv], F) + [[x + nu * nv for x in f] for f in outward(V[nu * nv:], F)], [mt["pack"]], col=col)
    W.braces(.050)


def look(yaw, pitch=0.):
    """a move: head (and a little of the neck and chest) turns by yaw to the person's own left, pitch down"""
    def f(W, h, u):
        from folk_human import axang
        for b, s in (("spine_03", .12), ("neck_01", .35), ("head", .53)): g = h.G[h.I[b]].copy(); h.glob(b, axang(np.array([0, 0, 1.]), math.radians(yaw * u * s)) @ axang(np.array([1., 0, 0]), math.radians(pitch * u * s)) @ g)
    return f


HANG = lambda sg: B(rel=(sg * .07, -.05, -.50), fingers=(sg * .02, -.12, -1), palm=(-sg, .15, 0), curl=.32, pole=(sg * .35, 1, 0))
def arms(**to):
    """a move: hands go from where the pose has them to the places given (hand_l=..., hand_r=...)"""
    def f(W, h, u):
        for n, b in to.items():
            q = n[-1]; sg = 1 if q == "l" else -1; a = W.spec0.get(n) or HANG(sg); d = {}
            for x in ("rel", "fingers", "palm", "pole"): v0, v1 = (np.array(y.get(x, (sg * .8, .6, -.6)), float) for y in (a, b)); d[x] = v0 * (1 - u) + v1 * u
            c0, c1 = (np.broadcast_to(np.array(y.get("curl", .35), float), (4,)) for y in (a, b)); d["curl"] = c0 * (1 - u) + c1 * u; d["thumb"] = a.get("thumb", .4); d["rel"] = d["rel"] + np.array([0, -.10 * math.sin(math.pi * u), 0]) * (abs(np.array(a.get("rel"))[2] - np.array(b["rel"])[2]) > .3); W.spec[n] = d; W.arm(q, sg)
        W.spec.update({n: W.spec0[n] for n in to if n in W.spec0}); [W.spec.pop(n, None) for n in to if n not in W.spec0]
    return f


def sway(W, h, u):
    """a move: the weight goes over to the other leg, feet stay"""
    I = h.I; F = {q: (h.P[I["foot_" + q]].copy(), h.G[I["foot_" + q]].copy()) for q in "lr"}; g = {b: h.G[I[b]].copy() for b in ("spine_02",)}; from folk_human import axang
    h.root = h.root + np.array([-.060, .004, -.010]) * u * W.s; h.fk(); h.glob("pelvis", axang(np.array([0, 1., 0]), math.radians(-4.5 * u)) @ h.G[I["pelvis"]]); h.glob("spine_02", axang(np.array([0, 1., 0]), math.radians(1.5 * u)) @ g["spine_02"])
    for q, sg in (("l", 1), ("r", -1)): h.limb("thigh_" + q, "calf_" + q, "foot_" + q, F[q][0], np.array([sg * .22, -1., .1]), .9995); h.glob("foot_" + q, F[q][1])


def bake_life(W, f, moves, n=7):
    """small movements as bone tables P_<move>[share, bone, 3, 4] added to the gait file f (played by folk_climb.Alive); things in the hand and on the back stay stiff"""
    h = W.h; L0, r0 = list(h.L), h.root.copy(); inv = [np.linalg.inv(np.r_[a, [[0, 0, 0, 1.]]]) for a in h.mats()]; T = np.eye(4); T[:3, :3] = W.M; T[:3, 3] = [*W.at, W.z0]; Ti = np.linalg.inv(T); d = dict(np.load(f)); say = list(W.say); W.spec0 = dict(W.spec); d["bones"] = np.array(h.N)
    for nm, fn in moves.items():
        P = np.zeros((n, len(h.N), 3, 4), np.float32)
        for j, u in enumerate(np.linspace(0, 1, n)):
            h.L = list(L0); h.root = r0.copy(); h.fk(); fn(W, h, float(u))
            for i, m in enumerate(h.mats()): P[j, i] = (T @ np.r_[m, [[0, 0, 0, 1.]]] @ inv[i] @ Ti)[:3]
        q = np.array([*W.at, W.z0 + 1.]); e = np.abs(P[0, :, :, :3] @ q + P[0, :, :, 3] - q).max(); say.append("%s from base %.1f mm" % (nm, e * 1000)); P[0] = np.eye(4)[:3]; d["P_" + nm] = P
    h.L, h.root = L0, r0; h.fk(); W.say[:] = say; W.spec.clear(); W.spec.update(W.spec0)
    for x in list(d):
        if x.startswith("i_") and x.split("_")[-1] in ("phone", "pack"): b = h.I["hand_r" if x.endswith("phone") else "spine_03"]; d[x] = np.full_like(d[x], b); w = np.zeros_like(d["w_" + x[2:]]); w[:, 0] = 1; d["w_" + x[2:]] = w
    np.savez_compressed(f, **d)


def moves(k):
    """what the visitor k can do besides standing"""
    q = R[k]["pose"]; m = dict(sway=sway, look=look((-38, 34, 30, 28, -40, 20, -25, 30, 36, 0, -36, 30, -34, 25, 30, -30, -58, 38, 25, 36)[k - 1], (4, 0, 0, 0, 6, 0, 0, 0, 2, 0, 5, 0, -8, 0, 0, 0, 0, 24, 0, -4)[k - 1]))
    if k in (2, 10, 14): m["low"] = arms(hand_r=B(rel=(.115, -.27, -.27), fingers=(.45, -.75, .30), palm=(.3, -.1, .9), curl=.45), hand_l=B(rel=(-.115, -.27, -.27), fingers=(-.45, -.75, .30), palm=(-.3, -.1, .9), curl=.45))
    if k == 15: m["low"] = arms(hand_r=B(rel=(.08, -.28, -.27), fingers=(.35, -.80, .25), palm=(.3, -.1, .9), curl=.45))
    if k == 12: m["low"] = arms(hand_r=HANG(-1))
    if k in (3, 8, 19): m["point"] = arms(hand_r=POINT["hand_r"] if k != 8 else B(rel=(-.16, -.16, .36), fingers=(-.1, -.1, 1), palm=(0, -1, 0), curl=.12))
    return m


def chest(W):
    """skin that shows in a wide neckline: chest and shoulders below the neck, 3 mm under the real skin so that it never comes through the shirt"""
    import folk_dress as DR, folk_human as H
    h, k = W.h, W.s; u, F, uv = DR.body_part(h, ["spine_03", "spine_02", "neck_01", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r"]); v0 = h.v0[u]; z = v0[:, 2] - h.J[h.I["neck_01"]][2]; ok = (z < -.070 * k) & (z > -.24 * k) & (np.abs(v0[:, 0]) < .155 * k); full = h.body(); P = full - H.normals(full, h.b["F"])[:len(full)] * .003 if len(h.b["F"]) else full; j = [i for i, f in enumerate(F) if ok[f].all()]; st_ = np.r_[0, np.cumsum([len(f) for f in F])]; uv = np.concatenate([uv[st_[i]:st_[i + 1]] for i in j]); q, G = np.unique(np.concatenate([F[i] for i in j]), return_inverse=True); n = np.r_[0, np.cumsum([len(F[i]) for i in j])]; W.P.append(("chest", P[u][q], [[int(x) for x in G[a:b]] for a, b in zip(n[:-1], n[1:])], "skin", dict(scalp=np.zeros(len(q))), uv))


def one(k, out):
    import bpy, time, folk_lib as L, folk_person as PE, folk_mats as MT, folk_dress as DR, film
    from folk_tack import tree
    t0 = time.time(); L.new(); q = R[k]; r = float(rail_r(q["az"])) + q["r"]; at = film.polar(q["az"], r); u = -q["up"]; race = q.get("race", (1, 0, 0)); bd = {**B(gender=1., muscle=.52, seed=300 + k, race=race, squint=.4), **q["body"]}; tee = q["top"] != SHIRT; ch = bd["age"] < .2
    sp = B(body=bd, lean=1, neck=(u * .35, 0, 0), head=(u * .65, 0, float(np.random.default_rng(k).normal(0, 5))), shoes=q.get("shoes", SNEAK), shaft=.2, fine=1, belt=0 if not q.get("tuck") else 1, seed=k, scalp=1, beard=q.get("beard", 0), hat=q.get("hat"), cut=B(shirt=q["top"], tuck=q.get("tuck", 0), placket=0 if tee else 1, pockets=0 if tee or not bd["gender"] else 1, loose=.030 if not bd["gender"] or ch else .036, grow=.05, bag=.018 if q.get("short") else .008 if bd["gender"] else .001, close=0 if tee else .4, even2=6, **({"short": q["short"]} if q.get("short") else {})), tee=tee, **({"rolled": q["rolled"]} if q.get("rolled") else {}), **q["pose"]); W = PE.Person(f"folkt_{k}", sp, at, (q["az"] + 180 + q["f"]) % 360); W.stand().dress().check(); chest(W) if tee else None
    hc = q.get("hc", [(.020, .013, .008), (.06, .036, .018), (.010, .008, .006)][k % 3] if race[0] > .5 else (.008, .006, .005)); mt = MT.person(f"t_{k}", 300 + k, dust=.04, shirt=q["shirt"], trousers=q["pants"], face=q["face"], hair_=hc, tan=.75, shoe=[(.35, .34, .33), (.05, .05, .055), (.16, .15, .14)][k % 3] if "shoes" not in q else (.05, .03, .018), **({"cap": q["cap"]} if "cap" in q else {}), **({"felt_": q["felt"]} if "felt" in q else {})); mt["pack"] = MT.cloth(f"folk_t_{k}_pack", q.get("pack", (.05, .05, .05)), dust=.05, weave=500.); mt["phone"] = MT.plastic("folk_phone", (.010, .010, .012), .15, .05); col = bpy.data.collections.new(f"folk_today_{k}")
    if q.get("pack"): pack(W, col, mt, k)
    W.put(col, mt)
    if q.get("long"):
        b = W.h.body(); fb = [[int(x) for x in W.h.b["F"][i]] for i in W.h.b["body"]]; sv, sF = W.h.shirt; T = tree(np.concatenate([b, sv]), fb + [[x + len(b) for x in f] for f in sF]); hb = DR.head_box(W.h); X = long_hair(W.h, T, q["long"], k, hb[3] + .010 * W.s if q.get("hat") else None); L.curves(f"folkt_{k}_long", W.w(X.reshape(-1, 3)).reshape(X.shape), np.linspace(.0011, .0006, X.shape[1]), mt["hair"], col)
    if any(k_ in q["pose"] and abs(q["pose"][k_].get("rel", (0, 0, -1))[2]) < .2 and q["pose"][k_]["curl"] == .45 for k_ in ("hand_r",)):
        h = W.h; c = h.P[h.I["middle_01_r"]]; c2 = h.P[h.I["middle_01_l"]]; two = "hand_l" in q["pose"]; c = (c + c2) / 2 if two else c + np.array([.035, -.01, .02]); c = c + [0, -.028, .035]; e = np.array([.078, .0045, .040]) if two else np.array([.038, .0045, .078]); V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * e @ np.array([[1, 0, 0], [0, .97, .24], [0, -.24, .97]]) + c; L.mesh(f"folkt_{k}_phone", W.w(V), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], [mt["phone"]], smooth=False, col=col)
    import folk_gait; bpy.context.view_layer.update(); g = out[:-6] + "_gait.npz"; folk_gait.bake(W, g, kind="walk", stride=1.42 * W.h.k / .1 * (.95 if ch else 1.), objects=[o for o in col.all_objects if o.type in ("MESH", "CURVES")]); bake_life(W, g, moves(k)); col["at"], col["az"], col["z"] = [float(x) for x in at], float((q["az"] + 180 + q["f"]) % 360), float(W.z0)
    L.save(out); print("BUILT", k, W.say, round(time.time() - t0, 1), "s", os.path.getsize(out) // 1000, "kB")


# --- fence and sign ------------------------------------------------------------------------------------------------
def split_log(a, b, r, seed, flat=.62, n=11, m=16):
    """one split rail from a to b: uneven, angular, a little bent. -> v, F, grain (along, around)"""
    g = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L_ = np.linalg.norm(d); d /= L_; x = np.cross(d, [0, 0, 1.]); x /= np.linalg.norm(x); z = np.cross(x, d); t = np.linspace(0, 1, m); th = np.arange(n) / n * 2 * np.pi; prof = 1 + g.normal(0, .10, n); prof = prof * np.where(np.sin(th) > .35, flat + .1, 1.); pn = g.normal(0, 1, (4, 6)); w = lambda i: sum(pn[i, j] * np.sin((j + 1) * 2.2 * t + pn[i, j] * 9) / (j + 1.5) for j in range(6)); V, C = [], []
    for i in range(m): c = a + d * L_ * t[i] + x * .020 * w(0)[i] + z * (.018 * w(1)[i] - .02 * math.sin(math.pi * t[i])); R_ = r * prof * (1 + .06 * w(2)[i] + g.normal(0, .02, n)); tw = .15 * w(3)[i]; V.append(c + x * (np.cos(th + tw) * R_)[:, None] + z * (np.sin(th + tw) * R_)[:, None] * .9); C.append(np.stack([np.full(n, t[i] * L_ + seed * 3.7), np.cos(th) * r + seed, np.sin(th) * r], 1))
    V = np.concatenate(V + [[a], [b]]); C = np.concatenate(C + [[[seed * 3.7, seed, 0]], [[L_ + seed * 3.7, seed, 0]]]); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)] + [[m * n, (j + 1) % n, j] for j in range(n)] + [[m * n + 1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n] for j in range(n)]; return V, F, C


def weathered(name, c1=(.105, .080, .058), c2=(.275, .235, .185)):
    """old split wood: grey on top, brown in the cracks"""
    import folk_lib as L
    m = L.M(name); a = m.attr("grain", "Vector"); ln = m.n("ShaderNodeMapping"); ln.inputs["Scale"].default_value = (2.2, 60., 60.); m.t.links.new(a, ln.inputs["Vector"]); f = m.noise(1., 6, .65, co=ln.outputs[0]); b = m.noise(1.3, 4, co=a); c = m.mix(m.map(f, .32, .66), c1, c2); c = m.mix(m.map(b, .4, .75, 0, .45), c, tuple(x * .5 for x in c1)); m.set(Base_Color=c, Roughness=.88, Specular_IOR_Level=.25, Normal=m.bump(m.math("MULTIPLY", f, .012), 1.)); return m.m


def fence(S):
    import bpy, folk_lib as L, film, ground
    V, F, C, o = [], [], [], 0
    def add(q):
        nonlocal o; V.append(q[0]); F.extend([[x + o for x in f] for f in q[1]]); C.append(q[2]); o += len(q[0])
    G = lambda p: float(ground.height(p[0], p[1])); s = 0; g = np.random.default_rng(7)
    for fn, a0, a1 in ((rail_r, 0., 360.), (outer_r, 122., 236.)):
        a = np.arange(a0, a1 + .1, .5); P = np.stack([np.sin(np.radians(a)), np.cos(np.radians(a))], 1) * fn(a)[:, None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(round(l[-1] / 2.95)); q = np.stack([np.interp(np.arange(n + 1) / n * l[-1], l, P[:, i]) for i in (0, 1)], 1); closed = a1 - a0 > 359
        for i in range(n + (0 if closed else 1)):
            p = q[i]; z = G(p); rad = p / np.linalg.norm(p); s += 1; h = 1.24 + g.uniform(-.05, .07); add(split_log([*p, z - .25], [*(p + g.normal(0, .012, 2)), z + h], .125 + g.uniform(-.012, .015), s, .8, 12, 9))
            if i == n: break
            e = q[(i + 1) % len(q)] if not closed or i + 1 < n else q[0]; ze = G(e); d = (e - p) / np.linalg.norm(e - p); side = (.17 if i % 2 else -.17) * np.array([d[1], -d[0]])
            for hh in (.30, .66, 1.02): s += 1; add(split_log([*(p - d * .22 + side), z + hh + g.normal(0, .02)], [*(e + d * .22 + side), ze + hh + g.normal(0, .02)], .092 + g.uniform(-.014, .014), s, .60))
    c = bpy.data.collections.new("folk_today_fence"); L.mesh("folkt_fence", np.concatenate(V), F, [weathered("folk_split_wood")], attr=dict(grain=np.concatenate(C)), col=c); return c


def sign(S, az=176., r=-1.9):
    """GENERAL SHERMAN: white capitals on a dark carved plank, on two short logs"""
    import bpy, folk_lib as L, film, ground, mathutils
    c = bpy.data.collections.new("folk_today_sign"); p = film.polar(az, float(rail_r(az)) + r); out = film.polar(az, 1); out = np.array([*out, 0]) / np.linalg.norm(out); X = np.array([-out[1], out[0], 0]); X = -X if np.cross(X, [0, 0, 1.]) @ out < 0 else X; z0 = min(float(ground.height(*(p + X[:2] * d))) for d in (-1.2, 0, 1.2)); at = np.array([*p, z0]); lean = np.array([[1, 0, 0], [0, math.cos(-.14), -math.sin(-.14)], [0, math.sin(-.14), math.cos(-.14)]]); A = np.stack([X, -out, [0, 0, 1.]], 1)
    wood = weathered("folk_sign_wood", (.030, .018, .011), (.085, .050, .030)); g = np.random.default_rng(3); V, F, C = split_log([-1.75, 0, .82], [1.75, 0, .84], .30, 41, .9, 26, 40); y = V[:, 1]; V[:, 1] = np.clip(y, -.075, .075); V[:, 2] = .83 + (V[:, 2] - .83) * 1.02; w = lambda v: (np.asarray(v) @ lean.T) @ A.T + at; L.mesh("folkt_sign", w(V), F, [wood], attr=dict(grain=C), col=c); base = weathered("folk_split_wood") if "folk_split_wood" not in bpy.data.materials else bpy.data.materials["folk_split_wood"]
    for i, x in enumerate((-1.1, 1.1)): V, F, C = split_log([x, .35, .28], [x + .03, -.55, .27], .21, 50 + i, .9, 14, 10); L.mesh(f"folkt_sign_foot{i}", (V * [1, 1, 1]) @ A.T + at, F, [base], attr=dict(grain=C), col=c); V, F, C = split_log([x, 0.03, .10], [x, .06, .66], .13, 60 + i, .9, 14, 6); L.mesh(f"folkt_sign_leg{i}", V @ A.T + at, F, [base], attr=dict(grain=C), col=c)
    cu = bpy.data.curves.new("folkt_letters", "FONT"); cu.body = "GENERAL SHERMAN"; cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"); cu.size = .40; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .004; cu.offset = .006; cu.space_character = 1.06; o = bpy.data.objects.new("folkt_letters", cu); S.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); W_ = np.ptp(v[:, 0]); v = v * [2.95 / W_, 1, 1]; fc = [list(q.vertices) for q in me.polygons]; bpy.data.objects.remove(o)
    m = L.M("folk_sign_white"); m.set(Base_Color=m.mix(m.map(m.noise(60, 5), .5, .8, 0, .5), (.62, .60, .54), (.30, .26, .20)), Roughness=.8); L.mesh("folkt_letters", w(np.stack([v[:, 0], -.0775 - v[:, 2], .83 + v[:, 1]], 1)), fc, [m.m], smooth=False, col=c); return c


def all_(out="/root/work/holdstill/share/folk_today.blend"):
    import bpy, folk_2021 as F21, folk_lib as L
    import shutil
    [shutil.copyfile(f"/root/work/holdstill/folk/out/ct_{k}_gait.npz", os.path.dirname(out) + f"/folk_today_{k}_gait.npz") for k in R]
    F21.all_(out, sorted(R), "ct", "folk_today"); C = bpy.data.collections["folk_today"]; S = bpy.context.scene; C.children.link(fence(S)); C.children.link(sign(S)); print("today", len(C.all_objects), "objects", sum(len(o.data.polygons) for o in C.all_objects if o.type == "MESH"), "faces"); L.save(out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "one":
        for k in a[1:]:
            try: one(int(k), f"/root/work/holdstill/folk/out/ct_{k}.blend")
            except Exception:
                import traceback; print("FAILED", k); traceback.print_exc()
    else: all_(*a[1:2])
