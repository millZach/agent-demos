"""bash go.sh : builds world.blend from nothing"""
import sys, time; sys.path.insert(0, "/root/work/christmas/w_carousel"); T_ = time.time()
from ice import *; import carousel as K; import folk, hashlib
a = args(out="world.blend"); s = clean(); W = coll("WORLD"); L = coll("LIB"); HERE = os.path.dirname(os.path.abspath(__file__)); C = (CX, CY)
def step(m): print(f"{time.time() - T_:6.1f} {m}", flush=True)
# ---- everything above the lake lives in TOP and is placed twice: itself and its mirror image in the ice
TOP = coll("carousel TOP", L); key_ = hashlib.md5(b"".join(open(f"{HERE}/{f}.py", "rb").read() for f in ("carousel", "animals", "mats", "tl")) + str((U, ICE, C)).encode()).hexdigest()[:8]; hp = f"{HERE}/cache/hero_{key_}.blend"
if not os.path.exists(hp):
    H = coll("HERO", L); root, rides, M = K.carousel(H, U, (CX, CY, ICE)); K.animate(root, rides, U); bpy.data.libraries.write(hp + ".tmp", {H}, fake_user=True); os.replace(hp + ".tmp", hp); step("carousel made")
else: H = bring(hp, "HERO"); L.children.link(H); root = bpy.data.objects["carousel turn"]; step("carousel from cache")
TOP.children.link(H); wool = folk.cloth(); snow = snow_mat()
FAR = coll("carousel shore", L); o1 = ground(FAR, snow); trees(FAR); step("trees"); aurora(FAR); aurora(FAR, True); o4 = hills(FAR); o2 = palace(FAR, (-.48, .405, ICE + .012), math.radians(34), .029); o3 = stalls(FAR, STALLS, SS)
for o in (o1, o2, o3): mirrored(o, FAR)
m4 = mirrored(o4, FAR); m4.visible_shadow = m4.visible_diffuse = False
FAR.name = "carousel shore"; step("palace and stalls")
folk.line(TOP, wool, U, ICE, C); step("skaters"); import stories; stories.make(TOP, FAR, W, wool, snow); step("stories")
g, strip, mid = lines(TOP, C, U); w_ = .0402; t_ = np.gradient(mid, axis=0); t_ /= np.linalg.norm(t_, axis=1)[:, None]; nn = np.stack([-t_[:, 1], t_[:, 0]], 1); u_ = np.linspace(0, 1, len(mid)); fade = np.clip(np.minimum(u_, 1 - u_) * 9, 0, 1) ** .7
for sd in (-1, 1): strip(mid + nn * sd * w_, .0033 * fade * (1 + .45 * vn(np.c_[u_ * 34, 0 * u_ + sd, 0 * u_], 1.0, 2, 3)), 1, .0006)
g.obj("marks in the ice", TOP, [pbr("i skate mark", (.34, .37, .48), .6), pbr("i runner mark", (.70, .74, .86), .7)], 1.0)
# ---- light. warm under the canopy, violet from the board outwards
on = lambda d, e, k0=T0 + .12, k1=T0 + .5: key(d, "energy", [(0, 0.0), (k0, 0.0), (k0 + .10, e * .25), (k1, e), (57, e)])
o = lamp("KEYLIGHT carousel under", TOP, (CX, CY, ICE + 3.62 * U), 1.6, (1.0, .66, .38), kind="AREA"); o.data.shape = "DISK"; o.data.size = 9.6 * U; on(o.data, 1.6); o.visible_camera = o.visible_glossy = False
n = N("KEYLIGHT board"); v = n("Value").outputs[0]; key(v, "default_value", [(0, 0.0), (T0 + .08, 0.0), (T0 + .2, .3), (T0 + .5, 1.0), (57, 1.0)]); m = n.out(n("Emission", None, Color=COL.get("carousel", (.50, .10, 1.0)), Strength=n.math("MULTIPLY", v, 5.0))); rg = G(); rg.lathe([(7.2, 7.4), (7.0, 8.8)], ax="z", m=0, seg=48); o = rg.obj("KEYLIGHT carousel board", TOP, [m], U, (CX, CY, ICE)); o.visible_camera = o.visible_glossy = o.visible_shadow = False
n = N("KEYLIGHT warm rings"); v = n("Value").outputs[0]; key(v, "default_value", [(0, 0.0), (T0 + .14, 0.0), (T0 + .26, .3), (T0 + .56, 1.0), (57, 1.0)]); m = n.out(n("Emission", None, Color=(1.0, .62, .33), Strength=n.math("MULTIPLY", v, 18.0))); rg = G(); rg.lathe([(5.34, 3.42), (5.30, 3.56)], ax="z", m=0, seg=48); rg.lathe([(1.62, 1.2), (1.62, 2.6)], ax="z", m=0, seg=24); o = rg.obj("KEYLIGHT carousel rings", TOP, [m], U, (CX, CY, ICE)); o.visible_camera = o.visible_glossy = o.visible_shadow = False
for nm, x, y, e, cc in (("skater rim left", -.52, -.50, .016, (.62, .24, 1.0)), ("skater rim right", .45, -.56, .030, (1.0, .50, .30))): lamp(nm, W, (x, y, ICE + .20), e * 1.7, cc, .05)
lamp("stall light", FAR, (.50, .23, ICE + .075), .05, (1, .55, .22), .01); lamp("palace light", FAR, (-.45, .36, ICE + .10), .05, (.45, .30, 1.0), .03)
o = lamp("aurora light", FAR, (0, .30, .55), .46, (.70, .30, 1.0), kind="AREA"); o.data.shape = "RECTANGLE"; o.data.size = .9; o.data.size_y = .4; o.rotation_euler = (math.radians(-18), 0, 0); o.visible_camera = o.visible_glossy = False
for nm, mx, src_ in (("carousel above the ice", 1, TOP), ("carousel shore and sky", 1, FAR), ("carousel in the ice", -1, TOP)):
    e = bpy.data.objects.new(nm, None); W.objects.link(e); e.instance_type = "COLLECTION"; e.instance_collection = src_
    if mx < 0: e.location = (0, 0, ICE + MZ * ICE); e.scale = (1, 1, -MZ)
for l in bpy.data.objects:
    if l.type == 'LIGHT': l.visible_camera = l.visible_glossy = False
# ---- lake and what is in it
top(W); deep(W); cracks(W); bubbles(W); fish(W); sunk(W); d = ball("dome", .79, W, sky_material(), 128, 80); d.visible_shadow = False; q_ = np.empty(len(d.data.vertices) * 3, np.float32); d.data.vertices.foreach_get('co', q_); q_ = q_.reshape(-1, 3); q_ *= (1 - .013 * S(.68, .73, q_[:, 2]))[:, None]; d.data.vertices.foreach_set('co', q_.ravel()); step("ice"); o = lamp("ice light", W, (.0, -.15, -.60), .10, (.50, .56, 1.0), .12); o.visible_camera = o.visible_glossy = False
for x in (src for src in bpy.data.collections if src.name in ("k tree kinds", "i bubble kind", "LIB")):
    if x.name in s.collection.children: s.collection.children.unlink(x)
for x in bpy.data.collections: x.use_fake_user = False
for i in bpy.data.images:
    if not i.packed_file and i.type != "RENDER_RESULT": i.pack()
print("faces once", sum(len(m.polygons) for m in bpy.data.meshes)); bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/{a['out']}.new.blend", compress=False); os.replace(f"{HERE}/{a['out']}.new.blend", f"{HERE}/{a['out']}"); step("saved")
