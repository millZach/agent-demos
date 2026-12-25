"""ridge.blend from scratch. blender -b --factory-startup -P build.py -- --fine 1 --out ridge.blend"""
import sys, os; sys.path.insert(0, "/root/work/christmas/ridge"); import deer
from santa import *; import snow
a = args(fine="1", out="ridge.blend"); fine = float(a["fine"]); s = clean(); c = coll("RIDGE"); M = mats(); X0 = -.43; PATH = lambda k: (X0 + .16 * k + .155 * k * k, -144.30 + 2.72 * k - .02 * k * k);   # the team bends to the right
if True:  rng = np.random.default_rng(9); place = []; seeds = [11, 22, 33, 44, 55, 66, 77, 88]
for k in range(4):
    for sd in (0, 1): i = 2 * k + sd; cx, cy = PATH(k); h = -math.atan2(PATH(k + .2)[0] - PATH(k - .2)[0], PATH(k + .2)[1] - PATH(k - .2)[1]); o = .66 if sd else -.66; place.append((cx + o * math.cos(h) + rng.uniform(-.05, .05), cy + o * math.sin(h) + rng.uniform(-.12, .12), 0, h + rng.uniform(-.06, .06), k, seeds[i]))
TILT = math.radians(-6.0)
for x, y, z, h, k, q in place:                                       # trampled snow round every hoof, tracks under the runners
    for dx in (-.13, .13):
        for dy in (.05, .42, -.60, -.30): snow.DENTS.append((x + dx * math.cos(h) - dy * math.sin(h) + rng.uniform(-.04, .04), y + dx * math.sin(h) + dy * math.cos(h) + rng.uniform(-.05, .05), .065, .055))
    for _ in range(9): snow.DENTS.append((x + rng.normal(0, .35), y + rng.normal(0, .7), rng.uniform(.05, .075), rng.uniform(.03, .06)))
for x in (-.56, .56): snow.RUN.append((X0 + x, -166.0, -147.2))
place = [(x, y, float(snow.height(np.array([x]), np.array([y]), False)[0]) - .07, h, k, q) for x, y, z, h, k, q in place]
snow.STAND += [(x, y, h) for x, y, z, h, k, q in place]; snow.SL = (X0, -148.6); snow.make(c, snow.material())
deers = deer.make(c, place, M, tuple(int(n * fine) for n in (46000, 30000, 19000, 13000)))
for d in deers: d["turner"] = 7                                     # the right one of the front pair turns its head: no rein ahead of it
alive(deers); bpy.context.view_layer.update()
se = bpy.data.objects.new("sleigh", None); c.objects.link(se); se.location = (X0, -149.0, 33.0); se.rotation_euler = (TILT, 0, 0); import sleigh, santa; sleigh.make(c, se, M); bpy.context.view_layer.update()
# reins from the bridles through the collar rings back to the front rail, and the traces
W3 = lambda d, p: np.array(d["e"].matrix_world @ Vector(p)); rail = lambda x: np.array(se.matrix_world @ Vector((x, 2.30, 1.70)))
def sag(p, q, h, n=26): t = np.linspace(0, 1, n)[:, None]; return p + (q - p) * t - np.array([0, 0, h]) * (4 * t * (1 - t))
for i, d in enumerate(deers):
    sd = 1 if i % 2 else -1; k = i // 2
    for j in (0, 1):
        C_ = []
        for b in range(k, -1, -1):                                       # over the own back and over everyone's behind, never through
            e_ = deers[2 * b + i % 2]; up_ = np.array([0, 0, .016 * (k - b)]); st = [W3(e_, e_["collar"][j])] + [W3(e_, p) for p in e_["back"][j]]
            if C_: C_.append((C_[-1] + st[0]) / 2 - np.array([0, 0, .045]))
            C_ += [p + up_ for p in st]
        x_ = sd * .15 + .0125 * (2 * k + j - 3.5); over = lambda y, z: np.array(se.matrix_world @ Vector((x_, y, z + .07 * (1 - (x_ / .62) ** 2)))); q = over(2.67, 1.645); C_.append((C_[-1] + q) / 2 - np.array([0, 0, .07])); C_ += [q, over(2.50, 1.705), over(2.36, 1.672), over(2.24, 1.60)]; hd_ = santa.HIP + np.array([sd * .205 + .0122 * (2 * k + j - 3.5), .545, .120]); C_ += [(C_[-1] + hd_) / 2 - np.array([0, 0, .10]), hd_ + (0, .05, .004), hd_]; quads(f"rein {i}{j}", *band(spline(C_, 300), (1, 0, 0), .0115, .0035, False), c, M["leather"])
gl = np.array([(PATH(k)[0], PATH(k)[1], float(ground(*PATH(k))) + .74) for k in np.linspace(-.75, 3.1, 40)]); quads("centre line", *tb(gl, .016), c, M["leather"])
import back; fig = back.make(c, M)
import extra; extra.make(c, deers, se, fig, M)
print("objects", len(c.objects), "tris", sum(len(o.data.polygons) for o in c.objects if o.type == "MESH") * 2 // 1000, "k"); bpy.ops.file.pack_all() if False else None
bpy.ops.wm.save_as_mainfile(filepath=HERE + a["out"] + ".new.blend", compress=False, relative_remap=False); os.replace(HERE + a["out"] + ".new.blend", HERE + a["out"]); print("SAVED")
