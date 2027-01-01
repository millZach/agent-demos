"""draw30.py: the film. Every picture is built and drawn in Blender: forest (scene30.py), riders (rd30 bodies and clothes, fc30 faces, hd30 helmets and hair) on their bikes (bk30), the dog (dg30), truck and jump (tw30), water and mud (sp30).
blender -b -P draw30.py -- OUT "n,n,n-n:step" SIZE SPP        SPP = looks, or "48;1034-1473:112" for more looks in a piece; n = film picture, 0..2699, 60 a second; the clock runs at 120 steps a second, picture n = step 2n
env: PART, PARTS   this program draws every PARTS-th picture;  TLIM  stop after so many seconds;  OFF  parts to leave out, for example "rd30,sp30";  SHARP=1  no movement blur;  NEED=1  stop if a part is missing"""
import os, sys, time, math; a = sys.argv[sys.argv.index("--") + 1:]; OUT, LST, SIZE, SPQ = a[0], a[1], a[2], a[3]; SPP = int(SPQ.split(";")[0]); os.environ["FPS"] = "120"; os.environ.setdefault("GAPW", "8"); E_ = os.environ.get; WORK = "/root/collie/work"; sys.path.insert(0, WORK)
def np_split(x, m):
    k = -(-len(x) // m) if x else 0; return [x[i * k:(i + 1) * k] for i in range(m)]
def nums(q):
    o = []
    for x in q.split(","):
        if "-" in x: u, v = x.split("-"); v, _, st = v.partition(":"); o += list(range(int(u), int(v) + 1, int(st or 1)))
        else: o.append(int(x))
    return o
SPL_ = [(u.split(":")[0].split("-"), int(u.split(":")[1])) for u in SPQ.split(";")[1:]]
def spp(n):
    """looks for picture n; SPP may be "48;1034-1473:112;2340-2699:144" (first the number for all others)"""
    for (u, v), m in SPL_:
        if int(u) <= n <= int(v): return m
    return SPP
MISS_ = [n for n in nums(LST) if E_("BLOCK") and not os.path.exists("%s/%04d.exr" % (OUT, n))]          # BLOCK=1: each program takes one unbroken piece of what is missing
NUMS_ = [int(x) for x in np_split(MISS_, int(E_("PARTS", 1)))[int(E_("PART", 0))]] if E_("BLOCK") else nums(LST)[int(E_("PART", 0))::int(E_("PARTS", 1))]; OFF_ = E_("OFF", "").split(","); T0_ = time.time()
if not any(not os.path.exists("%s/%04d.exr" % (OUT, n)) for n in NUMS_): print("DRAWN 0 pictures, nothing missing"); sys.exit()
def rss(): return int(open("/proc/self/statm").read().split()[1]) * 4096 / 2 ** 30
def have(m, k=None):
    """the module, if it is there and has the class k"""
    if m in OFF_: return None
    try: q = __import__(m)
    except Exception as e:
        print("WITHOUT", m, repr(e)[:300], flush=True)
        if E_("NEED"): raise
        return None
    if k and not hasattr(q, k):
        print("WITHOUT %s.%s" % (m, k), flush=True)
        if E_("NEED"): raise RuntimeError(m + "." + k)
        return None
    return q
sys.argv = ["x", "--", "--frames", "1-1", "--size", SIZE, "--spp", str(SPP), "--open", "--noown", "--exr", "--nat", "--fogl", E_("FOGL", "260"), "--foge", E_("FOGE", ".012"), "--horizon", E_("HORI", ".013"), "--out", OUT] + (["--cpu"] if "cpu" in a[4:] else [])
P_ = WORK + "/" + E_("SCENE", "scene30.py"); S_ = open(P_, encoding="utf-8").read(); S_ = S_[:S_.index('if __name__ == "__main__":')]; __file__ = P_
def line_(start, new):
    """the one line of the scene that begins like this becomes another one: the old figures are not built"""
    global S_; L = S_.split("\n"); i = [k for k, q in enumerate(L) if q.startswith(start)]; assert len(i) == 1, (start, len(i)); L[i[0]] = new; S_ = "\n".join(L)
line_('y, b = Rider("Yellow"', "y = b = None"); line_("import dog4; D3 = dog4.Dog3(col)", "D3 = dg = sn = lg = dp = None")
TW = have("tw30", "Truck"); JU = have("tw30", "Jump")
if JU: line_("kicker()", "JU.Jump(col)")
if TW: assert S_.count("import truck11; TRUCK = truck11.build(globals())") == 1; S_ = S_.replace("import truck11; TRUCK = truck11.build(globals())", "TRUCK = TW.Truck(T, col)")
exec(compile(S_, P_, "exec")); print("BUILT in %.0f s, memory %.1f GB" % (time.time() - T0_, rss()), flush=True); os.makedirs(OUT, exist_ok=True)
# ---------------------------------------------------------------- who is in the picture
import ride; NK = len(C.t); FIG = []; T1_ = time.time(); AWAY = {"man": float(E_("AWAYM", 0)), "woman": float(E_("AWAYW", 0))}; GRP = {}          # AWAY: at the end he and she stop so many metres further from the tailgate than ride.py says
def fig(m, k, f, who=None):
    q = have(m, k)
    if q:
        t = time.time(); old_ = set(bpy.data.objects.keys())
        try:
            x = f(q); FIG.append(x)
            if who:
                if who not in GRP: g_ = bpy.data.objects.new("GRP_" + who, None); g_.rotation_mode = "QUATERNION"; col.objects.link(g_); GRP[who] = g_
                for nm_ in set(bpy.data.objects.keys()) - old_ - {"GRP_man", "GRP_woman"}:
                    if bpy.data.objects[nm_].parent is None: bpy.data.objects[nm_].parent = GRP[who]
            print("with %s.%s %.1f s, memory %.1f GB" % (m, k, time.time() - t, rss()), flush=True); return x
        except Exception as e:
            print("WITHOUT %s.%s %r" % (m, k, e), flush=True)
            if E_("NEED"): raise
BK = {w_: fig("bk30", "Bike", lambda q: q.Bike(w_, col), w_) for w_ in ("man", "woman")}; RD = {w_: fig("rd30", "Rider", lambda q: q.Rider(w_, col), w_) for w_ in ("man", "woman")}; FC = {w_: fig("fc30", "Face", lambda q: q.Face(w_, col), w_) for w_ in ("man", "woman")} if os.path.exists(WORK + "/fc30.py") and "fc30" not in OFF_ else {}
def head_(q, w_):          # helmet, glasses and hair; the face comes from fc30 as soon as it is there
    try: return q.Head(w_, col, face=not FC.get(w_))
    except TypeError: return q.Head(w_, col)
HD = {w_: fig("hd30", "Head", lambda q: head_(q, w_), w_) for w_ in ("man", "woman")} if any(RD.values()) or E_("HEADS") else {}
DOG_ = fig("dg30", "Dog", lambda q: q.Dog(col)); OWN_ = fig("dg30", "Own", lambda q: q.Own(col)); SP_ = fig("wt30", "Water", lambda q: q.Water(col)) if os.environ.get("WT", "1") != "0" else fig("sp30", "Spray", lambda q: q.Spray(col))
for m_ in bpy.data.materials:
    if m_.name.startswith("bk30") and "spoke" in m_.name and m_.use_nodes:
        for b_ in [x for x in m_.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
            for i_, v_ in (("Base Color", (.55, .55, .56, 1)), ("Metallic", 1.0), ("Roughness", .28)):
                for l_ in list(b_.inputs[i_].links): m_.node_tree.links.remove(l_)
                b_.inputs[i_].default_value = v_
        print("bright spokes:", m_.name, flush=True)
TU_ = dict(collar=31, collarm=27, skinw=.68, skinm=.84, jspec=.18, jrough=.10, ncoat=.9, nrough=.18, whisk=.6, odark=.45, ospec=.10, ocoat=.32, ocrough=.18); TU_.update({q.split("=")[0]: float(q.split("=")[1]) for q in E_("TUNE", "").split(",") if "=" in q})
def tune_():
    """small corrections found by looking at finished pictures: collars, straps, pale faces, rubbery jackets, his dull nose and thick whiskers.  TUNE="skinw=1,jspec=.4" tries other numbers"""
    bs_ = lambda m: [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]
    import neck30
    for w_, h_, f_ in (("woman", TU_["collar"], 5.), ("man", TU_["collarm"], 2.)):          # clean round edges of the dark shirts, thinner straps under the chins
        if RD.get(w_) and h_ > 0: neck30.collar(RD[w_], h_ / 1000, front=f_ / 1000)
        if HD.get(w_) and h_ > 0: neck30.strap(HD[w_])
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        L = m.node_tree.links; N = m.node_tree.nodes
        for w_ in ("woman", "man"):
            g = TU_["skin" + w_[0]]
            if FC.get(w_) and m.name in [q.name for q in FC[w_].skin.data.materials if q] and g != 1:
                for b in bs_(m):
                    i = b.inputs["Base Color"]; x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = (g, g * (.94 if w_ == "woman" else .98), g * (.89 if w_ == "woman" else .96))
                    if i.is_linked: L.new(i.links[0].from_socket, x.inputs[0])
                    else: x.inputs[0].default_value = i.default_value[:3]
                    L.new(x.outputs[0], i); print("skin", m.name, g, flush=True)
            if m.name.startswith("rd30_%s_jacket" % w_):
                for b in bs_(m):
                    b.inputs["Specular IOR Level"].default_value = TU_["jspec"]; i = b.inputs["Roughness"]; x = N.new("ShaderNodeMath"); x.operation = "ADD"; x.use_clamp = True; x.inputs[1].default_value = TU_["jrough"]
                    if i.is_linked: L.new(i.links[0].from_socket, x.inputs[0])
                    else: x.inputs[0].default_value = i.default_value
                    L.new(x.outputs[0], i); print("jacket", m.name, TU_["jspec"], TU_["jrough"], flush=True)
        if m.name.startswith("dg30o nose"):
            for b in bs_(m): b.inputs["Coat Weight"].default_value = TU_["ncoat"]; b.inputs["Coat Roughness"].default_value = TU_["nrough"]; print("nose", m.name, flush=True)
        if m.name.startswith("dg30 nose"):          # his nose seen from outside: blacker, with a thin wet shine
            for b in bs_(m):
                i = b.inputs["Base Color"]; x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = (TU_["odark"],) * 3
                if i.is_linked: L.new(i.links[0].from_socket, x.inputs[0])
                else: x.inputs[0].default_value = i.default_value[:3]
                L.new(x.outputs[0], i); b.inputs["Specular IOR Level"].default_value = TU_["ospec"]; b.inputs["Coat Weight"].default_value = TU_["ocoat"]; b.inputs["Coat Roughness"].default_value = TU_["ocrough"]; print("nose outside", m.name, flush=True)
    for o in bpy.data.objects:
        if o.name.startswith("dg30o muzzlehair") and o.type == "CURVES":
            a = o.data.attributes.get("radius"); n = len(a.data); x = np.empty(n, np.float32); a.data.foreach_get("value", x); x[-112:] *= TU_["whisk"]; a.data.foreach_set("value", x); print("whiskers", n, x[-112:].max(), flush=True)          # the last 8 curves with 14 points each
tune_()
if DOG_ and os.environ.get("COAT", "1") != "0": import coat30; coat30.coat(DOG_.hair)          # black strands and bright strands instead of an even grey in the sun
if OWN_ and os.environ.get("COAT", "1") != "0": import own31; own31.build(OWN_)          # his own snout: the sculpted nose, fur in small damp strands
import gloss30; GLOSS_ = gloss30.build()          # wet gravel that glitters instead of one even white shine, on the sunny run to the pickup
cl = lambda k: min(max(int(k), 0), NK - 1)
def under_(p, f, r):
    """the same for a wheel of .365 m whose middle is over p, rolling along f; r = to the right"""
    d = np.repeat(np.arange(-.12, .121, .02), 3); l = np.tile([-.018, 0., .018], 13); P = p[None, :2] + d[:, None] * f[None, :2] + l[:, None] * r[None, :2]; return float((ride.surface(P[:, 0], P[:, 1]) - d ** 2 / .73).max())
def away_(w_, k):
    """moves the whole rider back along the road (steps 4440 to 4740, while nobody sees it) and keeps both wheels on the ground there"""
    if w_ not in GRP: return
    a = AWAY[w_] * float(C.smooth(np.clip((k - 4440) / 300., 0, 1))); g_ = GRP[w_]
    if a < 1e-4: g_.location = (0, 0, 0); g_.rotation_quaternion = (1, 0, 0, 0); return
    g = ride.args(w_, k); p = np.array(g["M"])[:3, 3]; h = g["heading"]; f = np.array([-math.sin(h), math.cos(h), 0.]); r = np.array([math.cos(h), math.sin(h), 0.]); s_ = {"man": C.R1, "woman": C.R2}[w_]["s"][k]; d = C.at(np.array([s_ - a]))[0] - C.at(np.array([s_]))[0]; d[2] = 0; q = p + d
    zf, zr = (under_(q + f * .61, f, r) - under_(p + f * .61, f, r)), (under_(q - f * .60, f, r) - under_(p - f * .60, f, r)); th = math.atan2(zf - zr, 1.21); q[2] = p[2] + (zf * .60 + zr * .61) / 1.21; R_ = Matrix.Rotation(th, 4, Vector(r.tolist())); m = Matrix.Translation(Vector(q.tolist())) @ R_ @ Matrix.Translation(Vector((-p).tolist())); g_.location = m.to_translation(); g_.rotation_quaternion = m.to_quaternion()
def pose_all(k):
    for j in (0, 1, 2):
        kk = cl(k + j - 1) if not E_("SHARP") else cl(k)
        for w_ in ("man", "woman"):
            g = ride.args(w_, kk)
            if BK.get(w_): BK[w_].pose_args(j, g)
            if RD.get(w_):
                RD[w_].pose(j, kk)
                if HD.get(w_) or FC.get(w_): hn_ = RD[w_].head(kk)
                if HD.get(w_): HD[w_].pose(j, ride.src(kk), *hn_)
                if FC.get(w_): FC[w_].pose(j, ride.src(kk), *hn_)
        if own_ and OWN_: OWN_.pose(j, kk)
        if not own_ and DOG_: DOG_.pose(j, kk)
    for w_ in GRP: away_(w_, k)
    if DOG_: DOG_.show(not own_)
    if OWN_: OWN_.show(own_)
    if SP_: SP_.pose(k)
# ---------------------------------------------------------------- camera
def pose_cam(i): i = cl(i); m = np.eye(4); m[:3, :3] = C.cam_rot[i]; m[:3, 3] = C.cam_pos[i]; return Matrix(m.tolist()), float(C.lens[i])
r.use_motion_blur = not E_("SHARP"); r.motion_blur_position = "CENTER"; cam.rotation_mode = "QUATERNION"; sc.frame_start = 0; sc.frame_end = 2; RUN_, SLOW_ = float(E_("SHUT", .42)), float(E_("SHUTS", .28)); c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"
def shutter_(P):
    """the shutter opens and closes softly: with a hard one a needle that moves sideways leaves a brown rectangle with sharp edges"""
    m = r.motion_blur_shutter_curve; m.initialize(); q = m.curves[0]
    while len(q.points) > 2: q.points.remove(q.points[1])
    q.points[0].location = P[0]; q.points[-1].location = P[-1]
    for x, y in P[1:-1]: q.points.new(x, y)
    for u in q.points: u.handle_type = "AUTO_CLAMPED"
    m.update(); print("shutter", [tuple(round(float(v), 2) for v in u.location) for u in q.points], [round(m.evaluate(q, x / 8), 2) for x in range(9)], flush=True)
MIX_ = [float(q) for q in E_("MIX", ".2,.3").split(",")]; MLIM_ = float(E_("MLIM", 1.6)); MX_ = None
def mix_():
    """MIX=.2,.3: gives back a share of the picture as it was before the noise filter, the first number while we look through his eyes, the second while the camera is outside.  The filter alone turns fur into clay and dirt into paint.  Single sparks are cut at MLIM times the filtered value.  MIX=0: only the filter"""
    bpy.context.view_layer.cycles.denoising_store_passes = True; g = bpy.data.node_groups.new("mix30", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g; r.use_compositing = True; N_ = g.nodes.new; rl = N_("CompositorNodeRLayers"); rl.scene = sc; o = N_("NodeGroupOutput")
    def mx(kind, f): m = N_("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = kind; m.clamp_factor = False; m.inputs[0].default_value = f; return m
    ga = mx("ADD", MLIM_ - 1); g.links.new(rl.outputs["Image"], ga.inputs[6]); g.links.new(rl.outputs["Image"], ga.inputs[7]); dk = mx("DARKEN", 1.0); g.links.new(rl.outputs["Noisy Image"], dk.inputs[6]); g.links.new(ga.outputs[2], dk.inputs[7]); m = mx("MIX", MIX_[0]); g.links.new(rl.outputs["Image"], m.inputs[6]); g.links.new(dk.outputs[2], m.inputs[7]); g.links.new(m.outputs[2], o.inputs[0]); print("unfiltered share", MIX_, "limit", MLIM_, flush=True); return m
CLEAN_ = E_("CLEAN", "1") != "0"; PO_ = None
def parts_():
    """CLEAN=1: Blender's noise filter (a trained network) stays off.  Every file holds the picture as it was drawn ("rgb") and, as a guide for the film's own arithmetic filter (gf30.py), the colour of the surfaces ("alb", with the gloss)"""
    vl = bpy.context.view_layer; vl.cycles.denoising_store_passes = True; c.use_denoising = False; g = bpy.data.node_groups.new("parts30", "CompositorNodeTree"); g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); sc.compositing_node_group = g; r.use_compositing = True; N_ = g.nodes.new; rl = N_("CompositorNodeRLayers"); rl.scene = sc; o = N_("NodeGroupOutput"); g.links.new(rl.outputs["Image"], o.inputs[0])
    m = N_("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "ADD"; m.clamp_factor = False; m.inputs[0].default_value = 1.; g.links.new(rl.outputs["Denoising Albedo"], m.inputs[6]); g.links.new(rl.outputs["Denoising Specular Albedo"], m.inputs[7])
    f = N_("CompositorNodeOutputFile"); f.directory = OUT + "/"; f.format.media_type = "MULTI_LAYER_IMAGE"; f.format.file_format = "OPEN_EXR_MULTILAYER"; f.format.color_depth = "16"; f.format.exr_codec = E_("CODEC", "DWAA"); f.format.quality = int(E_("CQ", 93)); f.file_output_items.clear()
    for nm, ty, q in (("rgb", "RGBA", rl.outputs["Image"]), ("alb", "RGBA", m.outputs[2])): f.file_output_items.new(ty, nm); g.links.new(q, f.inputs[nm])
    print("no trained filter: picture and surface colour in every file", flush=True); return f
if CLEAN_ and not E_("VARY"): PO_ = parts_()
elif max(MIX_) > 0: MX_ = mix_()
if not E_("HARD"): shutter_([(0., 0.), (.18, .62), (.36, .95), (.5, 1.), (.64, .95), (.82, .62), (1., 0.)])
def curves_(o):
    a_ = o.animation_data.action; return a_.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves if hasattr(a_, "layers") and len(a_.layers) else a_.fcurves
TILT_ = float(E_("TILT", 9.5))
def tilt_(k):
    """in the leap his gaze lifts for a moment (degrees): while his own muzzle and the dog seen from outside change places, no part of him is in the picture"""
    n = k / 2.; g = lambda x: min(max(x, 0.), 1.) ** 2 * (3 - 2 * min(max(x, 0.), 1.)); return TILT_ * (g((n - 1010) / 24.) * (1 - g((n - 1040) / 40.)) + g((n - 1428) / 36.) * (1 - g((n - 1475) / 23.)))
def pose_camera(k):
    cam.animation_data_clear(); cam.data.animation_data_clear(); q0 = None
    for fr, i in ((0, k - 1), (1, k), (2, k + 1)):
        M_, L_ = pose_cam(i if not E_("SHARP") else k); M_ = M_ @ Matrix.Rotation(np.radians(tilt_(i if not E_("SHARP") else k)), 4, "X"); lo_, ro_, _ = M_.decompose()
        if q0 is not None and ro_.dot(q0) < 0: ro_.negate()
        q0 = ro_; cam.location = lo_; cam.rotation_quaternion = ro_; cam.data.lens = L_; cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr); cam.data.keyframe_insert("lens", frame=fr)
    for D__ in (cam, cam.data):          # straight lines between the keys like everything else: with Blender's curved ones the camera ran ahead of his head inside the shutter time and smeared all that is near
        for c__ in curves_(D__):
            for p__ in c__.keyframe_points: p__.interpolation = "LINEAR"
    d_ = float(np.linalg.norm(np.array(C.cam_pos[k]) - np.array(C.eye[k]))); out_ = float(C.smooth((d_ - .25) / 1.2)); L_ = float(C.lens[k]); D_ = cam.data.dof; D_.use_dof = True; D_.focus_distance = 7.0 * (1 - out_) + max(d_, .3) * out_; rad = float(E_("RNEAR", .24)) * (1 - float(C.smooth((d_ - .03) / .10))) + .32 * float(C.smooth((d_ - .03) / .10)); rad = rad * (1 - out_) + out_ * L_ / (2 * float(E_("FNUM", 3.2))); D_.aperture_fstop = L_ / (2 * rad); return d_
# ---------------------------------------------------------------- the card: LOCK=file  the program builds without the lock, takes it for the drawing and lets it go every HOLD seconds; NMAX  pictures per program
import fcntl; LK_, HOLD_, NMAX_ = E_("LOCK"), float(E_("HOLD", 130)), int(E_("NMAX", 100000)); lk_, lt_ = None, 0.
def lock_():
    global lk_, lt_
    if LK_ and lk_ is None: lk_ = open(LK_, "a"); fcntl.flock(lk_, fcntl.LOCK_EX); lt_ = time.time()
def unlock_(now=False):
    global lk_
    if lk_ is not None and (now or time.time() - lt_ > HOLD_): fcntl.flock(lk_, fcntl.LOCK_UN); lk_.close(); lk_ = None; time.sleep(0 if now else 2.5)
def what_(n):
    """RAY="n:x,y;x,y|n:x,y"  no drawing: which object lies at these points of picture n (points of 2560 x 1440)"""
    dg_ = bpy.context.evaluated_depsgraph_get(); M_ = cam.evaluated_get(dg_).matrix_world; L_ = cam.data.lens; w_ = cam.data.sensor_width; o_ = M_.translation.copy()
    for q in E_("RAY").split("|"):
        if int(q.split(":")[0]) != n: continue
        for xy in q.split(":")[1].split(";"):
            x, y = map(float, xy.split(",")); d = (M_.to_3x3() @ Vector(((x / 2560 - .5) * w_, (.5 - y / 1440) * w_ * 1440 / 2560, -L_))).normalized(); O_ = o_.copy()
            for h in range(4):
                ok, P, N, i, ob, mx = sc.ray_cast(dg_, O_, d)
                if not ok: print("RAY %d (%d, %d) nothing" % (n, x, y), flush=True); break
                me = ob.data; mt = me.materials[me.polygons[i].material_index].name if me and len(me.materials) and i < len(me.polygons) else "-"; print("RAY %d (%d, %d) hit %d: %s | %s | %.2f m | at %.2f %.2f %.3f | copy %s" % (n, x, y, h, ob.name, mt, (P - o_).length, P.x, P.y, P.z, tuple(round(v, 3) for v in mx.translation)), flush=True); O_ = P + d * .002
t0 = time.time(); done = 0; busy_ = 0.
for n in NUMS_:
    f = "%s/%04d.exr" % (OUT, n)
    if os.path.exists(f): continue
    if float(E_("TLIM", 1e9)) < busy_ or done >= NMAX_ or os.path.exists(OUT + "/STOP"): break
    k = 2 * n; t1 = time.time(); tau_ = float(C.tau[k])
    for _z, _k in WAVES: _z.inputs["W"].default_value = tau_ * _k
    GLOSS_(n); pud_pose(tau_); d_ = pose_camera(k); own_ = d_ < .060; pose_all(k); r.motion_blur_shutter = SLOW_ + (RUN_ - SLOW_) * float(C.rate(np.array([C.t[k]]))[0]); c.samples = spp(n); c.seed = n; c.denoising_prefilter = "ACCURATE" if own_ else "NONE"; sc.frame_set(1)          # outside hardly anything is smeared, so the filter may trust the side pictures as they are: that keeps the single hairs
    if MX_: MX_.inputs[0].default_value = MIX_[0 if own_ else -1]
    if E_("RAY"): what_(n); done += 1; continue
    if E_("VARY"):          # tests: one picture drawn several times, "NAME:LOOKS:FILTER(1/0):x,y,w,h|..." -> NNNN_NAME.exr, the window in points of 2560 x 1440
        lock_()
        for v_ in E_("VARY").split("|"):
            na_, sp_, dn_, bx_ = v_.split(":"); x_, y_, wi_, he_ = map(float, bx_.split(",")); r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x_ / 2560, (x_ + wi_) / 2560, 1 - (y_ + he_) / 1440, 1 - y_ / 1440
            c.samples = int(sp_); c.use_denoising = dn_ != "0"; c.denoising_prefilter = {"F": "FAST", "N": "NONE"}.get(dn_, "ACCURATE"); t2 = time.time(); r.filepath = "%s/%04d_%s.exr" % (OUT, n, na_); bpy.ops.render.render(write_still=True); print("VARIANT %d %s %.1f s" % (n, na_, time.time() - t2), flush=True)
        unlock_(True); done += 1; continue
    t3 = time.time(); lock_(); t2 = time.time()
    r.filepath = f[:-4] + ".tmp.exr"
    if PO_: PO_.file_name = "%04d.tmp" % n
    bpy.ops.render.render(write_still=not PO_); os.rename(f[:-4] + ".tmp.exr", f); done += 1; busy_ += time.time() - t2 + t3 - t1; print("picture %d: posed %.2f s, waited %.0f s, drawn %.2f s, memory %.1f GB" % (n, t3 - t1, t2 - t3, time.time() - t2, rss()), flush=True); unlock_()
unlock_(True); print("DRAWN %d pictures, %.2f s each" % (done, busy_ / max(done, 1)), flush=True)
