"""The other groups of the moving film. Every group is one file: share/folk_<group>.blend with a collection folk_<group> and children folk_<group>_<k>.
   one:  blender -b --factory-startup -P src/folk_past.py -- one camp 1 2 3      -> out/camp_1.blend ...
   all:  blender -b --factory-startup -P src/folk_past.py -- all camp            -> share/folk_camp.blend
Who walks when: src/folk.py."""
import sys, os, math, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, film, folk_today as TD
from folk_today import TEE_M, TEE_W, SHIRT, HIPS, POCKET, STRAP, st, phone1
B = dict; pol = film.polar
def slab(u, v):
    import things; x, y = things.slab_world(u, v); return np.array([float(x), float(y)])
def slabz(u, v):
    import things; return float(things.slab_height(u, v)[0])
NAT = B(race=(.12, 0, .88), tan=1.45, hc=(.008, .006, .005)); HIDE, HIDE2, FIBRE = (.30, .195, .105), (.215, .135, .070), (.27, .205, .115)
WOOL = (.060, .055, .050); DENIM = (.035, .050, .085)
# at: function -> (x, y); az: compass the body looks to; floor: function -> height of what it stands on (else the ground)
CAMP = {
    1: B(at=lambda: slab(0, -.50), floor=lambda: slabz(0, -.62), az=279, body=B(gender=0, age=.56, weight=.55, height=1.58), face="middleage_asian_female", top=TEE_W, shirt=HIDE, skirt=-.17, pants=HIDE2, long=.44, bare_feet=1, up=-14, pestle=(.135, .345), pose=B(kneel=1, lean=26, foot_l=(.10, .26, 4, 62), foot_r=(-.10, .26, 4, 62), hip=(0, -.10), hand_l=B(at=(.27, -.42, .085), fingers=(.15, -.9, -.25), palm=(0, -.2, -1), curl=.25)), **NAT),
    2: B(at=lambda: slab(1.98, .62), az=150, body=B(gender=0, age=.80, weight=.6, height=1.54), face="old_asian_female", top=TEE_W, shirt=FIBRE, skirt=-.24, pants=HIDE, long=.36, bare_feet=1, up=-10, tray=1, pose=B(hand_r=B(at=(-.20, -.36, .93), fingers=(.35, -.8, .1), palm=(.25, .1, .95), curl=.4), hand_l=B(at=(.20, -.36, .93), fingers=(-.35, -.8, .1), palm=(-.25, .1, .95), curl=.4), **st(2)), **{**NAT, "hc": (.20, .19, .18)}),
    3: B(at=lambda: pol(347., 8.4), az=232, body=B(age=.55, weight=.48, muscle=.68, height=1.70), face="young_asian_male", bare=1, skirt=.03, pants=HIDE2, long=.30, bare_feet=1, up=0, pose={**HIPS("l", 1), **st(4, 1.15)}, **NAT),
    4: B(at=lambda: pol(263., 5.75), az=236, body=B(age=.115, weight=.5, height=1.08), face="young_asian_male", bare=1, skirt=.02, pants=FIBRE, long=.16, bare_feet=1, up=6, pose=st(3, .9), **NAT),
    5: B(at=lambda: pol(300., 8.0), az=300, body=B(gender=0, age=.150, weight=.45, height=1.28), face="young_asian_female", top=TEE_W, shirt=HIDE, skirt=-.02, pants=FIBRE, long=.34, bare_feet=1, up=0, run=1, pose=B(lean=10, **st(0, .8)), **NAT),
    6: B(at=lambda: pol(306., 8.6), az=300, body=B(age=.165, weight=.42, height=1.36), face="young_asian_male", bare=1, skirt=.03, pants=HIDE, long=.18, bare_feet=1, up=0, run=1, pose=B(lean=12, **st(0, .8)), **NAT),
    7: B(at=lambda: pol(338., 7.4), az=250, body=B(age=.88, weight=.45, height=1.66), face="old_asian_male", top=TEE_M, shirt=HIDE2, skirt=-.05, pants=HIDE, long=.32, bare_feet=1, up=0, pose=B(kneel=1, lean=8, foot_l=(.10, .26, 4, 62), foot_r=(-.10, .26, 4, 62), hip=(0, .10), hand_l=B(at=(.12, -.26, .47), fingers=(-.1, -.9, -.4), palm=(0, .1, -1), curl=.3), hand_r=B(at=(-.12, -.26, .47), fingers=(.1, -.9, -.4), palm=(0, .1, -1), curl=.3)), **{**NAT, "hc": (.26, .25, .24)}),
}
# 1858: two men of the Western Mono guide a settler
BOOT = "mindfront_shoes_biker_boots_male"
GUIDES = {
    1: B(at=lambda: pol(322., 9.0), az=236, body=B(age=.57, weight=.5, muscle=.6, height=1.72), face="middleage_asian_male", top=SHIRT, shirt=(.33, .27, .19), pants=HIDE, long=.30, shoes=BOOT, shoe=(.16, .10, .055), up=0, pose=B(hand_r=B(rel=(-.10, -.40, .06), fingers=(-.15, -.95, .1), palm=(.2, 0, -1), curl=(.1, .3, .4, .5)), **st(4, 1.1)), **NAT),
    2: B(at=lambda: pol(330., 9.9), az=228, body=B(age=.52, weight=.46, muscle=.6, height=1.75), face="young_asian_male", top=SHIRT, shirt=(.075, .085, .13), pants=HIDE2, long=.26, shoes=BOOT, shoe=(.14, .09, .05), up=0, pose={**STRAP("l", 1), **st(2, 1.05)}, **NAT),
    3: B(at=lambda: pol(337., 10.9), az=222, body=B(age=.60, weight=.52, height=1.79), face="middleage_caucasian_male", top=SHIRT, tuck=1, shirt=(.30, .10, .075), pants=WOOL, hat=("campaign_hat", 3), felt=(.065, .050, .038), beard=.9, mous=1., braces=1, shoes=BOOT, up=16, pose={**POCKET("l", 1), **st(4, 1.15)}, tan=1.2),
}
# 1886: two men with the long saw, held between them (things.saw_at)
SAWP = B(hand_l=B(at=(.045, -.44, 1.02), fingers=(-.6, -.75, .1), palm=(-.3, .3, -.9), curl=.75), hand_r=B(at=(-.045, -.44, .92), fingers=(.6, -.75, .1), palm=(.3, .3, -.9), curl=.75))
SAW = {
    1: B(at=lambda: (0., 0.), floor=lambda: 0., az=0, body=B(age=.56, weight=.52, muscle=.68, height=1.78), face="middleage_caucasian_male", top=SHIRT, tuck=1, rolled=.55, shirt=(.42, .39, .33), pants=DENIM, hat=("campaign_hat", 2), felt=(.12, .09, .06), beard=.8, mous=1., braces=1, shoes=BOOT, up=14, pose={**SAWP, **st(4, 1.2)}, tan=1.2),
    2: B(at=lambda: (0., 0.), floor=lambda: 0., az=0, body=B(age=.52, weight=.46, muscle=.62, height=1.74), face="young_caucasian_male2", top=SHIRT, tuck=1, rolled=.60, shirt=(.13, .17, .24), pants=(.085, .070, .050), hat=("campaign_hat", 0), felt=(.05, .045, .04), mous=1.1, braces=1, shoes=BOOT, up=18, pose={**SAWP, **st(2, 1.2)}, tan=1.25),
}
# 2019: the four of the prescribed burn, each with a drip torch (left or right hand)
G_, YEL = (.021, .033, .021), (.66, .36, .012); TORCH = B(hand_r=B(rel=(-.10, -.16, -.44), fingers=(.1, -.45, -.9), palm=(.95, .1, -.1), curl=.8, pole=(-.5, 1., 0)))
FIRE = lambda **k: {**B(top=SHIRT, tuck=1, pants=G_, shoes=BOOT, hat=("hard_hat", 1), cargo=1, gloves="lr", torch=1, crew=1, pose={**TORCH, **st(3, 1.1)}), **k}
BURN = {
    1: FIRE(at=lambda: pol(150., 9.6), az=60, body=B(age=.54, weight=.5, height=1.81), face="young_caucasian_male", shirt=(.44, .26, .040), helmet=YEL, up=-8),
    2: FIRE(at=lambda: pol(159., 10.4), az=62, body=B(gender=0, age=.53, weight=.5, height=1.69), face="young_caucasian_female", shirt=(.42, .25, .045), helmet=YEL, long=.12, hc=(.12, .06, .025), up=-10),
    3: FIRE(at=lambda: pol(168., 9.8), az=66, body=B(age=.60, weight=.55, height=1.78, race=(.4, .1, .5)), face="middleage_asian_male", race=(.4, .1, .5), shirt=(.40, .24, .050), helmet=(.30, .014, .012), up=-6),
    4: FIRE(at=lambda: pol(177., 10.8), az=64, body=B(age=.52, weight=.46, height=1.84), face="young_african_male", race=(.1, .9, 0), shirt=(.45, .27, .040), helmet=YEL, up=-8),
}
# 1905: eight people on and before the roots, after the photograph (ref/1905-big.jpg). from_ = height above which nothing counts as footing
WHITE, DARK = (.50, .47, .41), (.032, .029, .027); TC = dict(spec=.24, mul=(.44, .325, .26), shaved=1); CAM5 = film.camera(27.9)[0]
def cam(at, off=0.):
    """compass from a place to the camera of 27.9, turned by off degrees to its right"""
    return lambda: math.degrees(math.atan2(CAM5[0] - at[0], CAM5[1] - at[1])) + off
ON = lambda az, r, top: B(at=lambda: pol(az, r), support=top); MAN5 = lambda **k: {**B(top=SHIRT, tuck=1, shoes=BOOT, braces=0, mt=TC), **k}
Y1905 = {
    1: MAN5(**ON(121., 3.72, 2.5), az=cam(pol(121., 3.72), -10), body=B(age=.56, weight=.5, muscle=.6, height=1.76), face="middleage_caucasian_male", shirt=WHITE, pants=DARK, up=4, seat=0, hathand="l", pose=B(lean=6, foot_l=(.13, -.40), foot_r=(-.12, -.34), hand_l=B(at=(.16, -.34, .30), fingers=(-.1, -.8, -.5), palm=(0, .1, -1), curl=.6), hand_r=B(at=(-.30, -.06, .22), fingers=(-.2, -.7, -.5), palm=(.3, 0, -1), curl=.35), head=(0, 0, -28))),
    2: MAN5(**ON(131., 5.55, .9), az=cam(pol(131., 5.55), 4), body=B(age=.52, weight=.5, height=1.75), face="young_caucasian_male", shirt=WHITE, over="jacket", overcol=(.040, .036, .034), pants=(.36, .33, .28), hat=("campaign_hat", 2), felt=(.040, .032, .026), up=0, pose=B(hand_l=B(at=(.05, -.24, .84), fingers=(-.75, -.45, -.45), palm=(.1, .5, -.8), curl=.45), hand_r=B(at=(-.05, -.25, .87), fingers=(.75, -.45, -.45), palm=(-.1, .5, -.8), curl=.45), **st(2))),
    3: MAN5(**ON(118.5, 4.72, .8), az=lambda: 118.5 + 196, body=B(age=.52, weight=.44, muscle=.6, height=1.78), face="young_caucasian_male2", shirt=(.40, .37, .31), pants=DARK, hat=("campaign_hat", -4), felt=(.060, .046, .034), up=14, press=B(l=(116., 3.70, 2.05), r=(119.5, 3.75, 2.0)), pose=B(lean=8, foot_l=(.12, -.20), foot_r=(-.12, .16, 12, 12), head=(0, 0, -30))),
    4: MAN5(**ON(72.5, 5.02, 1.35), az=cam(pol(72.5, 5.02), 8), body=B(gender=0, age=.54, weight=.5, height=1.66), face="young_caucasian_female", shirt=(.42, .37, .29), skirt=-.345, flare=.24, pants=(.40, .35, .27), shoe=(.03, .02, .015), hat=("sun_hat", 0), felt=(.10, .075, .05), hc=(.045, .026, .014), up=2, pose=B(hand_l=B(at=(.20, -.12, .80), fingers=(.1, -.5, -.9), palm=(-.8, .4, 0), curl=.35), **st(3))),
    5: MAN5(**ON(97., 4.35, 1.0), az=cam(pol(97., 4.35), -6), body=B(age=.54, weight=.52, height=1.74), face="middleage_caucasian_male", shirt=(.27, .23, .165), pants=(.115, .095, .066), hat=("campaign_hat", 0), felt=(.075, .056, .038), up=0, stick="l", pose={**HIPS("r", 1), "hand_l": B(at=(.30, -.20, .92), fingers=(.1, -.8, -.4), palm=(-.7, 0, -.6), curl=(.72, .74, .76, .78)), **st(4)}),
    6: MAN5(**ON(37., 4.24, 2.35), az=cam(pol(37., 4.24), 6), body=B(age=.53, weight=.45, height=1.77), face="young_caucasian_male", shirt=(.34, .31, .245), pants=(.10, .092, .080), hat=("campaign_hat", -6), felt=(.17, .13, .085), up=0, press=B(r=(47., 3.60, 3.05)), pose=B(lean=4, foot_l=(.13, -.10, 20), foot_r=(-.13, .10, 10), hand_l=B(rel=(.16, -.26, -.36), fingers=(.1, -.8, -.4), palm=(-.7, 0, -.6), curl=.6))),
    7: MAN5(**ON(8.5, 4.68, 1.6), az=cam(pol(8.5, 4.68), 10), body=B(gender=0, age=.55, weight=.5, height=1.64), face="middleage_caucasian_female", shirt=WHITE, over="jacket", overcol=(.045, .038, .034), skirt=-.32, flare=.26, pants=(.135, .115, .092), shoe=(.03, .02, .015), hc=(.040, .024, .014), up=0, long=.10, pose=B(hand_l=B(at=(.13, -.24, .86), fingers=(-.6, -.6, -.4), palm=(0, .5, -.8), curl=.4), **st(2))),
    8: MAN5(**ON(57., 5.0, 1.3), az=cam(pol(57., 5.0), -8), body=B(age=.58, weight=.55, height=1.76), face="middleage_caucasian_male", shirt=WHITE, over="vest", overcol=(.022, .020, .020), pants=DARK, mous=1., hc=(.030, .019, .012), up=0, pose={**HIPS("r", 1), **st(4)}),
}
# 1911: five people in the open car, built in the car's own frame (front = +Y); floor and seats from things.SPOTS
def SEAT(x, y, seat=1.12, **k): return B(at=lambda: (x, y), floor=lambda: .72, az=0, seat=seat - .72, **k)
IN = B(l=(.25, 1., -.5), r=(-.25, 1., -.5)); LAP = B(hand_l=B(pole=IN["l"], at=(.05, -.20, .64), fingers=(-.6, -.7, -.2), palm=(0, .2, -1), curl=.35), hand_r=B(pole=IN["r"], at=(-.04, -.21, .67), fingers=(.6, -.7, -.2), palm=(0, .2, -1), curl=.35)); FEET = B(hip=(0, .43), foot_l=(.085, -.44), foot_r=(-.085, -.42), knee_l=(.10, -1., .3), knee_r=(-.10, -1., .3)); ROUND = B(hand_l=B(pole=IN["l"], at=(.17, -.25, .76), fingers=(-.7, -.6, -.1), palm=(-.6, .2, -.6), curl=.35), hand_r=B(pole=IN["r"], at=(-.17, -.25, .76), fingers=(.7, -.6, -.1), palm=(.6, .2, -.6), curl=.35))
Y1911 = {
    1: MAN5(**SEAT(-.28, -.34), body=B(age=.57, weight=.52, height=1.74), face="middleage_caucasian_male", shirt=WHITE, over="jacket", overcol=(.16, .13, .095), pants=(.13, .105, .075), mous=.95, hc=(.030, .019, .012), up=0, wheel=1, pose=B(lean=-6, **FEET, twist=8, neck=(0, 0, 20), head=(0, 0, 38))),
    2: MAN5(**SEAT(.28, -.40), body=B(gender=0, age=.55, weight=.5, height=1.64), face="young_caucasian_female", shirt=(.40, .37, .32), over="jacket", overcol=(.030, .027, .030), skirt=-.28, pants=(.06, .05, .045), shoe=(.03, .02, .015), hc=(.060, .034, .018), long=.060, bun=1, up=0, pose=B(lean=-6, **FEET, **ROUND, twist=14, neck=(0, 0, 20), head=(0, 0, 38))),
    3: MAN5(**SEAT(.28, -.12, 1.27), body=B(gender=0, age=.105, weight=.5, height=1.08), face="young_caucasian_female", shirt=(.46, .43, .38), skirt=-.02, pants=(.42, .39, .34), hc=(.030, .018, .011), long=.13, fringe=1, up=0, pose=B(lean=-4, hip=(0, .59), foot_l=(.10, -.60), foot_r=(-.10, -.58), fz_l=.30, fz_r=.30, hand_l=B(pole=IN["l"], at=(.06, -.15, .665), fingers=(-.3, -.9, -.2), palm=(0, .2, -1), curl=.35), hand_r=B(pole=IN["r"], at=(-.06, -.15, .665), fingers=(.3, -.9, -.2), palm=(0, .2, -1), curl=.35), twist=14, neck=(0, 0, 20), head=(0, 0, 38))),
    4: MAN5(**SEAT(.28, -1.38), body=B(gender=0, age=.86, weight=.5, height=1.60), face="old_caucasian_female", shirt=(.42, .39, .34), over="jacket", overcol=(.36, .33, .28), skirt=-.28, pants=(.05, .045, .042), shoe=(.03, .02, .015), hc=(.42, .41, .39), long=.055, bun=1, up=0, pose=B(lean=-6, **FEET, **LAP, twist=14, neck=(0, 0, 20), head=(0, 0, 38))),
    5: MAN5(**SEAT(-.28, -1.38), body=B(age=.74, weight=.55, height=1.72), face="old_caucasian_male", shirt=WHITE, over="jacket", overcol=(.026, .024, .024), pants=DARK, mous=1., hc=(.11, .10, .09), up=0, pose=B(lean=-4, **FEET, **LAP, twist=14, neck=(0, 0, 20), head=(0, 0, 38))),
}
# 1903: the man who drives the freight wagon, built in the wagon's own frame (front = +Y)
Y1903 = {1: MAN5(at=lambda: (0., 1.42), floor=lambda: 1.16, az=0, seat=.57, body=B(age=.60, weight=.56, height=1.77), face="middleage_caucasian_male", rolled=.6, shirt=(.30, .27, .215), pants=(.045, .042, .040), braces=1, hat=("campaign_hat", 1), felt=(.055, .042, .030), beard=.7, mous=1., reins=1, up=4, pose=B(lean=8, hip=(0, .47), foot_l=(.14, -.52), foot_r=(-.14, -.46), hand_l=B(at=(.09, -.42, .88), fingers=(-.45, -.85, -.1), palm=(-.5, .1, -.8), curl=.72), hand_r=B(at=(-.09, -.40, .92), fingers=(.45, -.85, -.1), palm=(.5, .1, -.8), curl=.72)))}
GROUPS = dict(y1903=Y1903, y1905=Y1905, y1911=Y1911, camp=CAMP, guides=GUIDES, saw=SAW, burn=BURN)


def groups():
    """the groups above, or as folk_camp.py, folk_work.py, folk_climb.py describe them (each has its own dict GROUPS)"""
    import importlib
    for m in ("folk_camp", "folk_work", "folk_climb"):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + ".py")): GROUPS.update(getattr(importlib.import_module(m), "GROUPS", {}))
    return GROUPS


def lathe(R, Z, n=40):
    """round vessel from radii and heights -> v, F"""
    th = np.arange(n) * 2 * np.pi / n; V = np.concatenate([np.stack([r * np.cos(th), r * np.sin(th), 0 * th + z], 1) for r, z in zip(R, Z)]); return V, [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(R) - 1) for j in range(n)]


def basketry(name="folk_basket"):
    import folk_lib as L
    m = L.M(name); o = m.obj(); w = m.n("ShaderNodeTexWave", dict(wave_type="BANDS", bands_direction="Z"), Scale=48., Distortion=2.5, Detail=2.); m.t.links.new(o, w.inputs["Vector"]); n = m.noise(26, 5); c = m.mix(m.map(n, .3, .7), (.20, .135, .065), (.36, .265, .14)); c = m.mix(m.math("MULTIPLY", w.outputs[1], .55), c, (.07, .042, .020)); m.set(Base_Color=c, Roughness=.8, Normal=m.bump(m.math("MULTIPLY", w.outputs[1], .004), 1.)); return m.m


def trunk_near(at, top):
    """bark of 1913 near a place (tree in the world) and a function (x, y) -> height of the footing below `top`"""
    import ground; from folk_tack import tree; from mathutils import Vector
    d = np.load("/root/work/holdstill/folk/out/led05_mesh.npz"); V, F = d["V"], d["F"]; c = V[F].mean(1); m = (np.hypot(c[:, 0] - at[0], c[:, 1] - at[1]) < 1.7) & (c[:, 2] < top + 2.4); u, F = np.unique(F[m], return_inverse=True); T = tree(V[u].astype(float), F.reshape(-1, 3)); memo = {}
    def height(x, y):
        if np.ndim(x): return np.array([height(a, b) for a, b in zip(np.ravel(x), np.ravel(y))])
        q = (round(float(x), 2), round(float(y), 2))
        if q not in memo:
            z = []
            for a, b in ((0, 0), (.035, 0), (-.035, 0), (0, .035), (0, -.035)): r = T.ray_cast(Vector((q[0] + a, q[1] + b, top)), Vector((0, 0, -1)), 4.); z.append(max(r[0][2] if r[0] is not None else -9, float(ground.height(q[0] + a, q[1] + b))))
            memo[q] = float(np.sort(z)[3])
        return memo[q]
    return T, height


def one(g, k, out):
    import bpy, time, folk_lib as L, folk_person as PE, folk_mats as MT, folk_dress as DR, ground
    from folk_tack import tree, tube, outward, smooth
    t0 = time.time(); L.new(); q = dict(groups()[g][k]); q["az"] = q["az"]() if callable(q["az"]) else q["az"]; at = np.array(q["at"](), float); u = -q.get("up", 0); race = q.get("race", (1, 0, 0)); bd = {**B(gender=1., muscle=.55, seed=400 + 37 * k + len(g), race=race, squint=.5), **q["body"]}; top = q.get("top", TEE_M); tee = top != SHIRT; ch = bd["age"] < .2; tuck = q.get("tuck", 0); name = f"folkp_{g}{k}"
    cut = B(shirt=top, tuck=tuck, placket=0 if tee else 1, pockets=2 if q.get("crew") else 0, loose=.036 if not tee else .028, grow=.13 if q.get("crew") else .06, bag=.012, close=0 if tee else .4, **({"skirt": q["skirt"], "skirtflare": q.get("flare", .10)} if "skirt" in q else {}), folds=q.get("folds", 1.6 if not tee else 0), seed=k + 7, **({} if q.get("crew") or not tuck else {"waist": 0.}))
    sp = B(body=bd, lean=1, neck=(u * .35, 0, 0), head=(u * .65, 0, float(np.random.default_rng(k).normal(0, 4))), shoes=None if q.get("bare_feet") else q.get("shoes", BOOT), belt=1 if tuck else 0, braces=q.get("braces"), cargo=q.get("cargo"), gloves=q.get("gloves", ""), seed=40 + k, beard=q.get("beard", 0), mous=q.get("mous", 0), hat=q.get("hat"), cut=cut, tee=tee, bare=q.get("bare"), **({"floor": q["floor"]()} if "floor" in q else {}), **({"rolled": q["rolled"]} if q.get("rolled") else {}))
    sp.update(q["pose"]); sp.update({x: q[x] for x in ("over", "seat") if x in q}); sp["shaved"] = "mt" in q and bd["gender"] > .5 and not ch and not q.get("beard"); Tt = None
    if "support" in q: Tt, sp["support"] = trunk_near(at, q["support"])
    def person(tag, extra={}):
        W = PE.Person(tag, {**sp, **extra}, at, q["az"]); W.stand(); return W
    W = person(name); alt = None
    for s_, (a_, r_, z_) in q.get("press", {}).items(): W.press(s_, Tt, [*pol(a_, r_), z_])
    if q.get("wheel"):
        for s_, sg in (("l", 1), ("r", -1)): W.grip(s_, np.array([-.38 - sg * .17, .075, 1.53]), (0, .55, .84), (sg * .8, 0, -.6), pole=(sg * .4, .9, -.7))
    if q.get("pestle"):                                                # both ends of the stroke
        import things; hx, hy = things.slab_world(0, 0); zt = slabz(.16, .0); P = lambda z: np.array([float(hx), float(hy), zt + z]); W.grip("r", P(q["pestle"][0]), (0, 0, 1), (.8, -.3, 0)); alt = person(name + "u"); alt.grip("r", P(q["pestle"][1]), (0, 0, 1), (.8, -.3, 0)); alt.dress()
    W.dress(); W.check() if "floor" not in q else None
    hc = q.get("hc", (.020, .013, .008) if race[0] > .5 else (.008, .006, .005)); mt = MT.person(f"{g}_{k}", 400 + k, dust=.30, shirt=q.get("shirt", HIDE), trousers=q["pants"], face=q["face"], hair_=hc, tan=q.get("tan", 1.), shoe=q.get("shoe", (.05, .03, .018)), **({"felt_": q["felt"]} if "felt" in q else {}), **({"helmet": q["helmet"]} if "helmet" in q else {}), over=q.get("overcol"), **({x: y for x, y in q.get("mt", {}).items() if x != "shaved"})); mt["basket"] = basketry(); mt["torch"] = MT.plastic("folk_torch", (.30, .022, .014), .4, .5); col = bpy.data.collections.new(f"folk_{g}_{k}"); W.put(col, mt)
    if alt is not None:
        for (n, v, F, *_), (n2, v2, *_2) in zip(W.P, alt.P):
            if len(v) != len(v2) or n != n2: print("no second pose for", n); continue
            o = bpy.data.objects[name + "_" + n]; o.shape_key_add(name="Basis", from_mix=False); x = o.shape_key_add(name="up", from_mix=False); x.data.foreach_set("co", W.w(v2).astype(np.float32).ravel()); x.value = 0.
    if "long" not in q and not q.get("hat") and "mt" in q: q["long"] = .036
    if q.get("long"):
        h = W.h; b = h.body(); fb = [[int(x) for x in h.b["F"][i]] for i in h.b["body"]]; sv, sF = h.shirt; T = tree(b, fb) if q.get("bare") else tree(np.concatenate([b, sv]), fb + [[x + len(b) for x in f] for f in sF]); hb = DR.head_box(h); X = TD.long_hair(h, T, q["long"], k, hb[3] + .010 * W.s if q.get("hat") else None); L.curves(name + "_long", W.w(X.reshape(-1, 3)).reshape(X.shape), np.linspace(.0011, .0006, X.shape[1]), mt["hair"], col)
    if q.get("bun"):                                                    # hair pinned up at the back of the head
        h = W.h; i_ = h.I["head"]; c, rx, ry, br, top_ = DR.head_box(h); r_ = np.random.default_rng(k); th, u_ = r_.uniform(0, 6.283, 900), r_.uniform(-1, 1, 900); X = np.zeros((900, 11, 3))
        for j_ in range(11): a_ = th + (j_ / 10 - .5) * 2.2; rr_ = np.sqrt(1 - u_ ** 2) * (1 + .03 * np.sin(th * 5)); X[:, j_] = np.stack([rr_ * np.sin(a_) * .048, u_ * .030, rr_ * np.cos(a_) * .042], 1) * W.s
        X = X + c + np.array([0, ry + .012 * W.s, .012 * W.s]); X = (X - h.J[i_]) @ h.G[i_].T + h.P[i_]; L.curves(name + "_bun", W.w(X.reshape(-1, 3)).reshape(X.shape), np.linspace(.0012, .0010, 11), mt["hair"], col)
    I = W.h.I; mid = lambda s: W.h.P[I["middle_01_" + s]]
    if q.get("hathand"):                                                # hat held on the knee
        s_ = q["hathand"]; V, F, m, sd = DR.campaign_hat(W.h, 5).get(); ce = DR.head_box(W.h)[0]; g_ = W.h.G[I["hand_" + s_]]; dn = np.array([.25, -.72, .65]); dn /= np.linalg.norm(dn); x_ = np.cross([0, 0, 1.], dn); x_ /= np.linalg.norm(x_); R_ = np.stack([x_, np.cross(dn, x_), dn], 1); V = (V - ce) @ R_.T + mid(s_) + dn * .012 + R_[:, 1] * -.165; names = list(mt); L.mesh(name + "_hat", W.w(V), F, [mt[i] for i in names], [names.index(i) for i in m], None, dict(shade=sd), col=col)
    if q.get("stick"):                                                 # walking stick from the hand to the ground
        s_ = q["stick"]; c = W.w(mid(s_)[None] + [0, -.02, -.02])[0]; f = W.w(mid(s_)[None] + [.05, -.10, 0])[0]; f[2] = float(sp.get("support", ground.height)(f[0], f[1])); up_ = (c - f) / np.linalg.norm(c - f); V, F = tube(np.array([f + up_ * x for x in np.linspace(0, np.linalg.norm(c - f) + .10, 12)]), np.linspace(.008, .011, 12), 10); L.mesh(name + "_stick", V, F, [mt["wood"]], col=col)
    if Tt is not None:                                                  # nobody goes through the bark
        for n in ("skin", "shirt", "trousers", "shoes"):
            o = bpy.data.objects.get(name + "_" + n)
            if o is None: continue
            v = np.array([x.co for x in o.data.vertices])[::3]; rd = v * [1, 1, 0]; rd /= np.linalg.norm(rd, axis=1)[:, None]; hit = [Tt.ray_cast(p, d_, 1.2) for p, d_ in zip(v, rd)]; dp = [x[3] for x in hit if x[0] is not None]; print("BARK", g, k, n, "behind bark %.1f %%, deepest %.1f cm" % (100 * len(dp) / len(v), 100 * max(dp, default=0)))
    if q.get("tray"):                                                  # flat winnowing basket between both hands
        c = (mid("l") + mid("r")) / 2 + [0, -.02, .018]; r = np.array([.02, .10, .17, .215, .235, .238, .230, .165, .10, .02]); z = np.array([.0, .002, .012, .035, .062, .066, .064, .020, .010, .008]); V, F = lathe(r, z, 48); L.mesh(name + "_tray", W.w(V + c), outward(V, F), [mt["basket"]], col=col)
    if q.get("torch"):                                                 # drip torch: can with handle, spout bent forward, burning wick
        c = mid("r") + np.array([.0, -.012, -.035]); V, F = lathe([.002, .062, .065, .065, .060, .02, .002], [-.30, -.30, -.29, -.06, -.045, -.03, -.03], 28); L.mesh(name + "_can", W.w(V + c), outward(V, F), [mt["torch"]], col=col)
        for n, P, r in (("handle", [[0, .05, -.05], [0, .055, .02], [0, 0, .035], [0, -.05, .02], [0, -.05, -.045]], .007), ("spout", [[0, -.03, -.06], [0, -.10, -.02], [0, -.13, .06], [0, -.19, .05], [0, -.27, -.05], [0, -.33, -.13]], .009)): V, F = tube(smooth(np.array(P, float), 26) + c, r); L.mesh(name + "_" + n, W.w(V), F, [mt["steel"]], col=col)
        col["wick"] = [float(x) for x in W.w(c + [0, -.335, -.135])]
    for s_ in "lr": col["hand_" + s_] = [float(x) for x in W.w(mid(s_)[None])[0]]
    if q.get("extra"): q["extra"](W, col, mt, name)                    # own additions of a group: function(person, collection, materials, name of the objects without the last part)
    if q.get("gait"): import folk_gait; bpy.context.view_layer.update(); folk_gait.bake(W, out[:-6] + "_gait.npz", kind=q["gait"], stride=q.get("stride", (1.9 if q["gait"] == "run" else 1.42) * W.h.k / .1 * (1. if not ch else .95)), hold=q.get("hold", ""), objects=[o for o in col.all_objects if o.type in ("MESH", "CURVES")])
    col["at"], col["az"], col["z"] = [float(x) for x in at], float(q["az"] % 360), float(W.z0); L.save(out); print("BUILT", g, k, W.say, round(time.time() - t0, 1), "s", os.path.getsize(out) // 1000, "kB")


def props(g):
    """things that belong to a group and to nobody's hands"""
    import bpy, folk_lib as L; from folk_tack import outward
    if g == "camp":                                                    # burden basket, a cone with a round bottom, and a bowl beside the stone
        c = bpy.data.collections.new("folk_camp_props"); m = basketry()
        for n, (x, y), z, s in (("burden", slab(.98, -.52), slabz(.98, -.52), 1.), ("bowl", slab(.46, .34), slabz(.46, .34, ), .55)):
            R, Z = ([.02, .06, .10, .17, .235, .255, .262, .250, .160, .09, .02], [.0, .004, .05, .20, .40, .47, .475, .468, .20, .06, .03]) if n == "burden" else ([.02, .10, .17, .215, .235, .225, .165, .10, .02], [0, .002, .04, .11, .20, .20, .05, .018, .014]); V, F = lathe(np.array(R) * s, np.array(Z) * s, 48); L.mesh(f"folkp_{n}", V + [x, y, z - .012], outward(V, F), [m], col=c)
        return c


def all_(g):
    import bpy, shutil, folk_lib as L, folk_2021 as F21
    out = f"/root/work/holdstill/share/folk_{g}.blend"; F21.all_(out, sorted(groups()[g]), g, f"folk_{g}"); c = props(g)
    for k in GROUPS[g]:                                                 # tables of the steps for src/folk.py
        f = f"/root/work/holdstill/folk/out/{g}_{k}_gait.npz"
        if GROUPS[g][k].get("gait") and os.path.exists(f): shutil.copyfile(f, f"/root/work/holdstill/share/folk_{g}_{k}_gait.npz")
    if c: bpy.data.collections[f"folk_{g}"].children.link(c); L.save(out)
    print("group", g, sum(len(o.data.polygons) for o in bpy.data.collections[f"folk_{g}"].all_objects if o.type == "MESH"), "faces")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "one":
        for k in a[2:]:
            try: one(a[1], int(k), f"/root/work/holdstill/folk/out/{a[1]}_{k}.blend")
            except Exception:
                import traceback; print("FAILED", a[1], k); traceback.print_exc()
    else:
        for g in a[1:]: all_(g)
