"""Hold Still, the moving film (rough version), picture by picture.
blender -b -P src/roll.py -- from=3.5 to=45 fps=30 out=out/roll pct=50 spp=24 [t=10,31.1 single seconds] [skip=1: pictures that are there already are left alone]
Linear EXR per picture, named by the 60th of a second (000210.exr = 3.5 s), with a .json for the finishing (src/roll_finish.py)."""
import bpy, sys, os, math, time, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film, look, land, ground, green, litter, trunk, light, weather, seed_film, relics, heap
from mathutils import Vector, Quaternion, Matrix
K = dict(fps=30., out="out/roll", pct=50, spp=24, t="", near=26., far=700., skip=1, blur=1, keep=0, noise=.05, people=1, fire=1, tris=.7e6, step=.0075, tex=1024, free=1, tree=0, tip2=0, firs2=0, low2=0, dense=0, half=0, r=""); K["from"] = 3.5; K["to"] = film.LENGTH + film.HOLD
for a in sys.argv[sys.argv.index("--") + 1:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
T = [float(x) for x in K["t"].split(",")] if K["t"] else [i / 60 for i in range(int(round(K["from"] * 60)), int(round(K["to"] * 60)), int(round(60 / K["fps"])))]
if K["r"]: T = [i / 60 for a, b in (q.split("-") for q in K["r"].split(",")) for i in range(int(round(float(a) * 60)), int(round(float(b) * 60)), int(round(60 / K["fps"])))]      # several stretches of the film in one program
if os.path.exists(K["out"] + "/HOP"): T = [t for t in T if int(round(t * K["fps"])) % int(open(K["out"] + "/HOP").read()) == 0]     # first pass over the whole film: every second picture, same shutter
if K["half"]: T = [t for t in T if int(round(t * 60)) % 2 == K["half"] - 1]      # the final in two halves: half=1 every second picture (a whole film at 30 a second), half=2 the pictures between them
name = lambda t: f"{K['out']}/{int(round(t * 60)):06d}"
if K["skip"]: T = [t for t in T if not os.path.exists(name(t) + ".json")]
if not T: print("nothing left to do"); sys.exit(0)
FAST = ((0., 6.1), (9.6, 22.6), (24.4, 28.9), (29.6, 37.2), (38.3, 41.7), (44.2, 45.1))                               # here things themselves fly or fall: real motion blur, twice as slow. Elsewhere only the camera moves fast and air.smear adds its blur afterwards
if K["blur"] == 1 and not any(a <= film.now(t) < b for t in T for a, b in FAST): K["blur"] = 0; print("blur of the camera is added afterwards", flush=True)
t0 = time.time(); rss = lambda: next(int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmRSS")) / 1048576; S = look.empty(); look.start(spp=K["spp"], pct=K["pct"], noise=K["noise"], blur=bool(K["blur"]), mist=(0., 200000.)); C = S.cycles; C.use_light_tree = bool(K["tree"]); C.max_bounces = 5; C.diffuse_bounces = 3; C.glossy_bounces = 2; C.transmission_bounces = 3; C.transparent_max_bounces = 24; S.render.use_persistent_data = bool(K["keep"]); f = S.render.image_settings; f.exr_codec = "DWAA"
sm = lambda lo, hi, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - lo) / (hi - lo), 0, 1))

if K["tex"]: S.render.use_simplify = True; C.texture_limit_render = str(K["tex"])      # pictures on surfaces no larger than the film can show

# --- the sky: two photographed skies that melt into each other, the sun as a lamp
D = "/root/work/holdstill/share/sky/"; INFO = {n: json.load(open(D + n + "_puresky.json")) for n in light.SKIES}; look.sky(170, 45); W = S.world; nt = W.node_tree; nt.nodes.clear(); tc = nt.nodes.new("ShaderNodeTexCoord"); E = []
for i in range(2): m = nt.nodes.new("ShaderNodeMapping"); e = nt.nodes.new("ShaderNodeTexEnvironment"); g = nt.nodes.new("ShaderNodeVectorMath"); g.operation = "SCALE"; nt.links.new(tc.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], g.inputs[0]); E.append((m, e, g))
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "VECTOR"; nt.links.new(E[0][2].outputs[0], mx.inputs[4]); nt.links.new(E[1][2].outputs[0], mx.inputs[5]); ti = nt.nodes.new("ShaderNodeVectorMath"); ti.operation = "MULTIPLY"; nt.links.new(mx.outputs[1], ti.inputs[0]); bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(ti.outputs[0], bg.inputs[0]); wo = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], wo.inputs[0])
IMG = {}
for n in light.SKIES: IMG[n] = bpy.data.images.load(D + n + "_puresky.exr"); IMG[n].colorspace_settings.name = "Linear Rec.709"; n in ("kloofendal_48d_partly_cloudy",) and IMG[n].scale(4096, 2048)


def sky(t):
    L = light.at(t); look.sky(L["az"], max(L["el"], -.5), 1., L["sun"], size=1.0) if False else None; q = bpy.data.objects["HS_sun"]; el, az = L["el"], L["az"]; e = max(el, -.8); mass = 1. / (math.sin(math.radians(max(e, 0.))) + .50572 * (max(e, 0.) + 6.07995) ** -1.6364) * math.exp(-2100 / 8000.); col = [math.exp(-k * mass) for k in (.075 + .036, .135 + .054, .29 + .084)]; fade = min(max((el + .8) / 1.6, 0.), 1.); l = q.data; l.energy = 6.2 * L["sun"] * fade * max(col) * weather.flash_sun(t); l.color = [x / max(col) for x in col]; l.angle = math.radians(1.); q.rotation_euler = look.sun_dir(az, max(el, .3)).to_track_quat("Z", "Y").to_euler(); q.hide_render = l.energy <= 1e-4
    for (m, e_, g), n, z in zip(E, (L["a"], L["b"]), (L["aza"], L["azb"])): i = INFO[n]; e_.image = IMG[n]; m.inputs["Rotation"].default_value = (0, 0, math.radians(z) - 2 * math.pi * (i["sun_u"] - .25)); g.inputs["Scale"].default_value = 1.05 / i["irr"]
    mx.inputs[0].default_value = L["mix"]; ti.inputs[1].default_value = L["tint"]; bg.inputs[1].default_value = L["gain"] * weather.flash_sky(t); return L


# --- the ground
def road(x, y):
    a, r = np.degrees(np.arctan2(x, y)) % 360, np.hypot(x, y); da = lambda p, q: np.abs((p - q + 180) % 360 - 180); band = sm(8.0, 9.6, r) * (1 - sm(14.5, 18.5, r)); off = np.where(da(a, 345) < 80, sm(9, 11, r) * (1 - sm(3., 5., np.abs(x * .97 + y * .26 - 6.5))), 0) + np.where(da(a, 165) < 80, sm(9, 11, r) * (1 - sm(3., 5., np.abs(x * .97 - y * .26 - 7.5))), 0); return np.clip(np.maximum(band, off), 0, 1)


print("memory: sky", round(rss(), 1), flush=True)
GR = land.near("duff", eye=(0, 0), step=K["step"], r0=.002, mat=weather.floor(), pmask=road); GM = GR.data; V0 = np.empty(len(GM.vertices) * 3, np.float32); GM.vertices.foreach_get("co", V0); V0 = V0.reshape(-1, 3); R0 = np.hypot(V0[:, 0], V0[:, 1]); V0[R0 < R0.min() * 1.02, :2] *= .002; early = [None]          # the rings of the ground began 2 mm from the middle: in the first winter the sky shone through beside the thin stem (3.9 s)
print("memory: ground", round(rss(), 1), flush=True); FAR = land.far(242., 80.); green.library(hi=K["near"] > 0); print("memory: library", round(rss(), 1), flush=True); green.place(296, (15.8, 8.3, 78.), near=0, far=1400., t=10.); land.woods(242., 48., 1400., 8000., dens=(60., 26.)); WOODS = bpy.data.objects["lead_woods"]
print("memory: far woods", round(rss(), 1), flush=True); litter.scatter((0, 0), 0., half=180., far=24., mask=lambda x, y: .62 - .55 * road(x, y), dens=1.25, free=lambda x, y: np.hypot(x, y) < 3.4, big=.7); LIT = [o for o in bpy.data.objects if o.name.startswith("lead_litter") or o.name in ("lead_branch", "lead_bark", "lead_stone")]
print("memory: litter", round(rss(), 1), flush=True); extra = {}
import plates; plates.sideways(); import stage; extra = dict(things=stage.things)
print("ready after", round(time.time() - t0, 1), "s", flush=True)
CAM = look.camera((0, 0, 10), (0, 10, 10), lens=30., fstop=None); CAM.rotation_mode = "QUATERNION"


REL = {}


HIT, FALL_ = (34.80, 34.84, 34.93), 2.0                                       # the three pieces of the limb of 2006 touch the ground one after the other; the fall takes as long as it takes to be seen (30 m/s at the end), a short hop and a roll afterwards


def limb_at(i, p, r, size, t):
    from mathutils import Matrix, Euler
    import green_limb as GL
    t0 = GL.T_FREE + (.02, .10, .06)[i]; u = min(max((t - t0) / (HIT[i] - t0), 0.), 1.); q0 = Vector(((-2.3, -1.2, -2.9)[i], (-3.3, -3.6, -3.1)[i], (39.6, 40.9, 38.7)[i])); way = q0.lerp(p, u) - p; way.z = (q0.z - p.z) * (1 - u * u); way.y -= 1.5 * math.sin(math.pi * u); x = min(max((t - HIT[i]) / .24, 0.), 1.); hop = (.17, .24, .12)[i] * math.sin(math.pi * x) * (1 - x) ** .5; lean = (1 - u) * 1.9 + (.05, -.07, .10)[i] * math.sin(math.pi * x) * (1 - x)
    return Matrix.LocRotScale(p + way + Vector((0, 0, hop)), Euler((r[0] + lean * (.9 - .6 * i), r[1] + lean * (.55 - .5 * i), r[2] + lean * .5), "XYZ"), size)


def things_place(o, f, t):
    if "own" not in o: o.data = o.data.copy(); o["own"] = 1; o.rotation_mode = "XYZ"
    extra["things"]._place(o, f, t)


def left_behind(t):
    """2006 to 2021: the pieces of the fallen limb come down with it and stay, right of the crew as in the photograph; the raked soil inside today's fence"""
    if t < 32.4: return
    import green_limb as GL
    if "logs" not in REL: REL["logs"] = [(o, o.location.copy(), o.rotation_euler.copy()) for o in relics.logs(1)]; REL["clods"] = relics.clods(); REL["bump"] = None
    if "hits" not in REL:                                                      # for air.py (finishing): where the pieces lie, so that snow can be thrown up there
        REL["hits"] = []
        for i, (o, p, r) in enumerate(REL["logs"]):
            m = limb_at(i, p, r, o.scale, 40.); c = np.array([list(m @ Vector(q)) for q in o.bound_box]); ax = np.array(m.to_3x3() @ Vector((1, 0, 0))); k = max(range(3), key=lambda j: o.dimensions[j]); ax = np.array(m.to_3x3().col[k]); mid = c.mean(0); REL["hits"].append((HIT[i], float(mid[0]), float(mid[1]), float(land.ground_z(mid[0], mid[1])) + .2 if hasattr(land, "ground_z") else float(c[:, 2].min()) + .25, math.atan2(ax[1], ax[0]), float(o.dimensions[k]) / 2 * .9, (1., 1.1, .5)[i]))
        json.dump(REL["hits"], open("/root/work/holdstill/share/limb_hits.json", "w")); print("limb", [[round(v, 2) for v in h] for h in REL["hits"]], flush=True)
    for i, (o, p, r) in enumerate(REL["logs"]):
        o.hide_render = t < GL.T_FREE + (.02, .10, .06)[i]; things_place(o, lambda q, i=i, p=p, r=r: limb_at(i, p, r, o.scale, q), t)
    REL["clods"].hide_render = t < 36.3


def dissolve(t):
    """burden basket and bowl belong to the people of the two camps: they melt in and out with them instead of standing there from one picture to the next"""
    k = max(float(green.smooth(18.26, 18.44, t) * (1 - green.smooth(19.72, 20.02, t))), float(green.smooth(20.64, 20.84, t) * (1 - green.smooth(21.60, 21.86, t))))
    for n in ("folkp_burden", "folkp_bowl"):
        o = bpy.data.objects.get(n)
        if o is None: continue
        if n not in REL:
            m = o.material_slots[0].material.copy(); o.material_slots[0].material = m; nt = m.node_tree; q = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output); a = q.inputs[0].links[0].from_socket; x = REL[n] = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); nt.links.new(a, x.inputs[2]); nt.links.new(x.outputs[0], q.inputs[0])
        REL[n].inputs[0].default_value = k; o.hide_render = k <= 0


def eye(t):
    p, yaw, pit, lens = film.view(t); d = look.sun_dir(yaw, pit); return Vector(p), d.to_track_quat("-Z", "Y"), lens


def camera(t):
    """camera with its real movement inside the open shutter"""
    CAM.animation_data_clear(); h = 1 / K["fps"]; last = None
    for i, s in enumerate((-1, 0, 1)):
        p, q, l = eye(min(max(t + s * h, 0.), 45.)); q = q if last is None or last.dot(q) >= 0 else -q; last = q; CAM.location = p; CAM.rotation_quaternion = q; CAM.data.lens = l
        if K["blur"]: CAM.keyframe_insert("location", frame=i); CAM.keyframe_insert("rotation_quaternion", frame=i)
    p, q, l = eye(t); CAM.data.lens = l; S.frame_set(1)
    if not K["blur"]: CAM.location = p; CAM.rotation_quaternion = q
    CAM.data.clip_start = .0006 if t < 3.6 or t > 44. else .005; CAM.data.dof.use_dof = t < 5.2; CAM.data.dof.focus_distance = max(math.hypot(p.x, p.y), .02); CAM.data.dof.aperture_fstop = 5.6 if t > 4.4 else 8.
    if t < 3.5: CAM.data.dof.focus_distance, CAM.data.dof.aperture_fstop = seed_film.lens(t)
    if t > 44.23: CAM.data.dof.use_dof = True; CAM.data.dof.focus_distance, CAM.data.dof.aperture_fstop = seed_film.tail_lens(t, l)
    return np.array(p), l


for TT in T:
    t = film.now(TT); a = time.time(); y = film.year(t); L = sky(t); p, lens = camera(t); w = green.smooth(-172, -150, y); first = w < 1
    # the shape of the ground in this picture: flat young ground and the hollow of the seed, loosened soil in 2021 (footprints and heaps), snow that banks up against the roots
    raked = float(green.smooth(35.6, 36.7, t)) if t > 35.5 else 0.; bank = float(light.val(light.SNOW, t)) if t > 5 else 0.; lie = (w, t if t < 3.95 else 0., raked, round(bank, 3), round(y / 40) if bank else 0)
    if lie != early[0]:
        V = V0.copy(); early[0] = lie
        if w < 1: V[:, 2] *= 1 - (1 - w) * (1 - green.smooth(.8, 7., R0))
        if t < 3.95: V[:, 2] -= seed_film.dip(R0, t)
        if raked:
            if "relief" not in REL: REL["relief"] = relics.relief(V0[:, 0], V0[:, 1]) * (1 - green.smooth(16.5, 21., R0))
            V[:, 2] += REL["relief"] * raked
        if bank:
            if REL.get("bank_year") != lie[4]: REL["bank"] = weather.bank(V0[:, 0], V0[:, 1], y); REL["bank_year"] = lie[4]
            V[:, 2] += REL["bank"] * bank
        GM.vertices.foreach_set("co", V.ravel()); GM.update()
    high = False; FAR.hide_render = WOODS.hide_render = not high;      # from the first young needles until the smoke of the ground fire the whole country stands there. By camera height it came and went in single pictures (5.6, 6.3, 7.2, 13.4 and 14.8 s): holes in the horizon
    snow = light.val(light.SNOW, t)
    for o in LIT: o.hide_render = bool(t < 5.0 or snow > .92 or p[2] > 70)
    if t < 4.8: seed_film.film_(t, 1 / K["fps"] if K["blur"] else 0.); REL.pop("seed_away", None)
    elif seed_film.C and "seed_away" not in REL: seed_film.film_(4.79, 0.); REL["seed_away"] = 1          # a program that jumps from the seed to a later stretch: the warm lamps of the seed must not stay on
    weather.ground(t); q0 = time.time(); own = t < 9.; green.crown(y, t, detail=1, stem=own); q1 = time.time()
    if not own: trunk.film_build(y, p, lens, int(2560 * K["pct"] / 100), tris=K["tris"], threads=8, sec=t)
    else:
        for n in ("trunk", "trunk_strips"):
            if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
    heap.put(t)
    q2 = time.time(); clear = lambda F: ((F["kind"] == 2) & (np.hypot(F["x"], F["y"]) > 260)) | film.out(F, y) | film.in_the_way(F)
    FO = green.place(y, tuple(p), near=K["near"] + .01 if t > 4.4 else 0., far=1400. if high else 330., t=t, hi=K["near"] > 0, skip=clear)
    plates.put(FO, y)
    if False: land.open_line(film.END_AZ, film.END_R, say=False)               # in the dark of 2019, long before the camera draws back: at 39.8 s crowns changed in one picture
    q3 = time.time(); green.under(y, tuple(p), t=t); q4 = time.time()
    if K["people"]: stage.film(t)
    if 36.5 < t < 39.: relics.crinkle()
    if 18. < t < 22.: dissolve(t)
    weather.snowable()                                                           # once more: what was loaded for this very picture (stone, shelter, fence) gets its snow at once, not one picture later
    if len(bpy.data.images) != REL.get("pictures"): look.mend_pictures(); look.matt_horses(); look.calm_faces(); REL["pictures"] = len(bpy.data.images)
    left_behind(t); seed_film.tail(t, 1 / K["fps"] if K["blur"] else 0.)
    weather.snowable()                                                           # and what left_behind has just loaded (limb of 2006, hearth)
    if K["fire"]: weather.film(t, p, L)
    C.seed = int(round(TT * 60)) * 13 + 5                                           # its own grain for every picture, otherwise the rest of the noise sticks to the screen like dirt on a pane
    b = time.time(); S.frame_set(1); look.render(os.path.abspath(name(TT) + ".exr"), info=dict(t=t, T=TT, year=y, blur=int(K["blur"]), haze=light.val(light.HAZE, t), air=light.val(light.AIR, t), stop=light.val(light.STOP, t), sun=L["sun"], el=L["el"], wicks=weather.wicks(t))); [i_.buffers_free() for i_ in bpy.data.images if K["free"] and i_.has_data and i_.source == "FILE"]; print(f"PIC {TT:.3f} year {y:.0f} build {b - a:.1f} s (crown {q1 - q0:.1f} trunk {q2 - q1:.1f} forest {q3 - q2:.1f} plants {q4 - q3:.1f} rest {b - q4 + q0 - a:.1f}) draw {time.time() - b:.1f} s memory {rss():.1f} GB", flush=True)
