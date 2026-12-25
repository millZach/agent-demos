"""stills 3 to 5 at the foot of the tree.  blender -b -P src/still_base.py -- what=1913|2021|today out=... [pct= spp= near= folk=1 litter=1 save=]"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film, look, land, ground, green, litter, relics
K = dict(what="1913", out="", spp=192, pct=50, near=48., far=900., folk=1, litter=1, crown=0, save="", az=-1., el=-99., sky="", gain=1., lens=0., dist=0., fstop=8., step=.004, pitch=9.5, logs=1, comp=0., high=0., aim=41., crop="", crinkle=1, noise=.012)
for a in sys.argv[sys.argv.index("--") + 1:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
W = K["what"]; T = film.STILLS[W]; year = film.year(T); P, yaw, pitch, lens = film.camera(T); P = np.array(P, float); S = look.empty(); look.start(spp=K["spp"], pct=K["pct"], mist=(0, 2000), blur=W == "1913", noise=K["noise"]); pol = lambda x, y: (np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y)); da = lambda a, b: np.abs((a - b + 180) % 360 - 180); sm = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
trunk_r = lambda x, y: 5.6 + .8 * np.cos(np.radians(pol(x, y)[0] * 3))
if W == "1913":                                                            # the film's own camera: 20 m away, eye a little above the hats, as the slope and the photograph both say
    d = look.sun_dir(yaw, pitch); tgt = P + np.array(d) * 10; focus = float(np.hypot(P[0], P[1])) - 6.6
    if K["dist"]: a = math.radians(film.PHOTO_AZ); P = np.array([math.sin(a) * K["dist"], math.cos(a) * K["dist"], 0]); P[2] = float(ground.height(P[0], P[1])) + 1.6; tgt = np.array([math.sin(a) * 6.75, math.cos(a) * 6.75, 2.75]); focus = K["dist"] - 6.6
    sky, az, el = "kloofendal_43d_clear_puresky", 262., 36.; kinds = ("duff", "dust")
    def pm(x, y):                                                         # the wagon road: a dusty band around the front of the tree that runs off to both sides, trodden soil under the horses
        a, r = pol(x, y); band = sm(8.2, 9.6, r) * (1 - sm(12.5, 15.5, r)); off = np.where(da(a, 345) < 80, sm(9, 11, r) * (1 - sm(3., 5., np.abs(x * .97 + y * .26 - 6.5))), 0) + np.where(da(a, 165) < 80, sm(9, 11, r) * (1 - sm(3., 5., np.abs(x * .97 - y * .26 - 7.5))), 0); return np.clip(np.maximum(band, off), 0, 1)
    lm = lambda x, y: .70 - .72 * pm(x, y) + .25 * (1 - sm(7., 9., pol(x, y)[1]))
elif W == "2021":                                                          # the place of the Park Service photograph: compass 162, 15 m, looking up a little
    D = float(np.hypot(P[0], P[1])); tgt = P + np.array(look.sun_dir(yaw, pitch)) * 10; focus = D - 5.5; K["pitch"] = pitch
    sky, az, el = "kloofendal_misty_morning_puresky", 205., 38.; kinds = ("duff", "raked"); pm = lambda x, y: 1 - sm(16.5, 21., pol(x, y)[1]); lm = lambda x, y: .62 - .72 * pm(x, y)
else:
    tgt = P + np.array(look.sun_dir(yaw, pitch)) * 10
    if K["dist"]: a = math.radians(K["comp"] or film.END_AZ); P = np.array([math.sin(a) * K["dist"], math.cos(a) * K["dist"], K["high"] or 30.]); tgt = np.array([0, 0, K["aim"]])
    D = float(np.hypot(P[0], P[1])); focus = D
    sky, az, el = "kloofendal_43d_clear_puresky", 170., 48.; kinds = ("duff", "soil"); pm = lambda x, y: 0 * x; lm = lambda x, y: .6 + 0 * x
lens = K["lens"] or lens; look.camera(P, tgt, lens=lens, focus=focus, fstop=K["fstop"]); v = np.array(tgt) - P; yaw = math.degrees(math.atan2(v[0], v[1])) % 360; hv = math.degrees(math.atan(18. / lens)); az = az if K["az"] < 0 else K["az"]; el = el if K["el"] < -90 else K["el"]
print("camera", np.round(P, 2), "looks to", round(yaw, 1), "lens", round(lens, 1), "half width", round(hv, 1), "year", round(year, 2)); look.photo_sky(K["sky"] or sky, az, el, K["gain"], sun=.035 if W == "2021" else 1., tint=(.97, 1.01, .99) if W != "2021" else (1., .97, .90))
def load(f, names):
    q = land.S + f
    if not os.path.exists(q): print("MISSING", f); return []
    with bpy.data.libraries.load(q, link=False) as (a, b): b.collections = [c for c in a.collections if c in names]
    for c in b.collections: S.collection.children.link(c)
    return b.collections
t = {"1913": "trunk_1913", "2021": "trunk_2021", "today": "trunk_today"}[W]; got = load(t + ".blend", [t])
if not got and W == "2021": load("trunk_today.blend", ["trunk_today"])
if W == "2021": load("trunk_2021.blend", ["trunk_foil"]); load("folk_today.blend", ["folk_today_fence"])
if K["crown"]: load("green_crown_today.blend", ["green_crown_today"] + (["green_limb2006"] if W == "1913" else []))
if K["folk"]:
    f = load(f"folk_{W}.blend", [f"folk_{W}"])
    if f and W == "1913" and K.get("move", 0): import folk_1913; folk_1913.sixth(1, .5); S.frame_set(1)      # move=1: the sixth man turns his head while the shutter is open, as on the real plate. Off since 24 December: people see a broken face, not an old exposure
print("mended pictures", look.mend_pictures()); look.matt_horses(); look.calm_faces()
def away(F):                                                              # nothing grows in the photographers' clearing, no far sugar pines (their thin tops vanish)
    a, r = pol(F["x"], F["y"]); q = (F["kind"] == 2) & (r > 300)
    if W == "1913": q |= (F["kind"] == 5) & (da(a, film.PHOTO_AZ) < 44) & (r < 30) & (r > 7.5)
    if W == "2021": q |= (F["kind"] == 5) & (r < 16)
    q |= film.out(F, year)
    return q
green.place(year, eye=tuple(P), near=K["near"], far=K["far"], skip=away)
if W == "today": land.open_line(K["comp"] or film.END_AZ, D)
land.near(kinds[0], eye=(P[0], P[1]), step=K["step"], r0=.4, look=yaw, half=max(hv * 1.25 + 6, 40), path=kinds[1], pmask=pm, relief=(lambda x, y: relics.relief(x, y) * pm(x, y)) if W == "2021" else None)
if hasattr(green, "under"): green.under(year)
if K["litter"]: litter.scatter(P, yaw, half=hv + 5, far=46. if W == "1913" else 34., mask=lm, free=lambda x, y: pol(x, y)[1] < trunk_r(x, y), dens=2.2)
if W == "2021" and K["logs"]:                                              # what is left of the limb that fell in January 2006, lying right of the crew as in the photograph; clods of the raked soil
    relics.logs(); relics.clods()
if W == "2021" and K["crinkle"]: relics.crinkle()
if K["crop"]: c_ = [float(v) for v in K["crop"].split(",")]; R_ = S.render; R_.use_border = R_.use_crop_to_border = True; R_.border_min_x, R_.border_max_x, R_.border_min_y, R_.border_max_y = c_[0], c_[2], 1 - c_[3], 1 - c_[1]
if K["save"]: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(K["save"]), compress=False)
look.render(os.path.abspath(K["out"] or f"out/{W}.exr"))
