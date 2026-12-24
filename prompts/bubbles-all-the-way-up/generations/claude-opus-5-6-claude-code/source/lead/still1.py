"""The first frame: wet soap foam. b lead/still1.py -- tag WxH spp [ex=3 foam=d seed=1 views=aimx,aimz,d,lens,f,focus,side,down,roll;...]   several views in one run -> look/lead/s1_<tag><n>.jpg"""
import bpy, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, "./lead")
from foam import *
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]; W, H = map(int, a[1].split("x")); spp = int(a[2]); kw = dict(x.split("=") for x in a[3:]); t0 = time.time()
sc = setup(W, H, spp, float(kw.get("ex", 3.)), bounces=40); sc.cycles.glossy_bounces = int(kw.get("gloss", 24)); giant(); surroundings(float(kw.get("lamp", .3)), float(kw.get("rim", .25)))
KEEP = [float(x) for x in kw.get("keep", ".25").split(",")]                    # several values = one picture each
if "veil" in kw: veil(float(kw["veil"]), KEEP[0])
if "sun" in kw: bpy.data.objects["sun"].data.energy *= float(kw["sun"])
if int(kw.get("hull", 0)): load("hull")
if "thr" in kw: sc.cycles.adaptive_threshold = float(kw["thr"])
if "wb" in kw: sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature, sc.view_settings.white_balance_tint = map(float, kw["wb"].split(","))
if "look" in kw: sc.view_settings.look = "AgX - " + kw["look"].replace("_", " ")
def place(v): x, z, d, lens, fs, fo, side, down, roll = map(float, v.split(",")); return Vector((x * MM + side * d * MM, -d * MM, z * MM + down * d * MM)), x, z, d, lens, fs, fo, roll
VIEWS = kw.get("views", "0,0,62,72,14,1.5,.30,-.10,6").split(";"); f, film_o, seams = soap_foam(kw.get("foam", "d"), int(kw.get("seed", 1)), eye=place(VIEWS[0])[0] if int(kw.get("calm", 1)) else None, golden=float(kw.get("golden", .5)), dim=[int(q) for q in kw.get("dim", "0").split(",")])
for m in bpy.data.materials: m.cycles.emission_sampling = m.cycles.emission_sampling
print(f"scene ready {time.time() - t0:.1f} s", flush=True)
if "crop" in kw: x0, x1, y0, y1 = map(float, kw["crop"].split(",")); q = sc.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, y0, y1
for i, v in enumerate(VIEWS): at, x, z, d, lens, fs, fo, roll = place(v); cam = camera(at, (x * MM, 5 * MM, z * MM), lens, roll=roll, fstop=fs, focus=(x * MM, fo * MM, z * MM)); "card" in kw and behind(cam, *map(float, kw["card"].split(","))); [("veil" in kw and next(n for n in bpy.data.materials["veil"].node_tree.nodes if n.type == "VALTORGB").color_ramp.elements[0].__setattr__("color", (k, k, k, 1)), shoot(kw.get("out", f"look/lead/s1_{tag}{i}{'' if len(KEEP) == 1 else '_k%g' % k}.jpg"))) for k in KEEP]
