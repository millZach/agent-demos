"""The girl behind the bubble. b lead/still3.py -- tag WxH spp [ex=3.2 d=.37 lens=35 f=5 roll=-4 at=x,y,z look=x,y,z film=s2 front=.95 ball=1 hull=0 lamp=1 rim=1 out=..]"""
import bpy, sys, time; bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, "./lead")
from foam import *
a = sys.argv[sys.argv.index("--") + 1:]; tag = a[0]; W, H = map(int, a[1].split("x")); spp = int(a[2]); kw = dict(x.split("=") for x in a[3:]); num = lambda k, d: [float(q) for q in kw.get(k, str(d)).split(",")]; t0 = time.time()
sc = setup(W, H, spp, num("ex", 3.2)[0], bounces=32); sc.cycles.glossy_bounces = 24; giant(); surroundings(num("lamp", 1)[0], num("rim", 1)[0]); g_ = load("girl")
if num("hull", 0)[0]: load("hull")
if "thr" in kw: sc.cycles.adaptive_threshold = float(kw["thr"])
if "wb" in kw: sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature, sc.view_settings.white_balance_tint = num("wb", "")
if "crop" in kw: x0, x1, y0, y1 = num("crop", ""); q = sc.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, y0, y1
# the bubble on its wire: weather in belts and storms, thin at the top where it has drained. Light passes it freely, so it must not shade her face
SOFT = [(0., 58.), (.15, 78.), (.40, 97.), (.62, 112.), (.78, 126.), (.90, 143.), (.97, 160.), (1., 176.)]
bub = ball(pattern=lambda g, p: g.m("MAXIMUM", g.m("ADD", stormy(g, p, kw.get("film", "s2"), front=num("front", 1.1)[0], back=num("front", 1.1)[0], turn=num("turn", ".1,.05"), tones=SOFT), g.m("MULTIPLY", g.v("DOT_PRODUCT", p, (0, 0, 1)), -34.)), 14.))
bub.visible_diffuse = bub.visible_shadow = False
if num("ball", 1)[0]:                                                                       # the floating ball of soapy water she dips the wire into, with its clump of suds
    r = VIEW.cross(Vector((0, 0, 1))).normalized() * -1; u = r.cross(-VIEW).normalized(); c = Vector(num("where", "-.132,.022,-.050")); m, g = material("soapy water"); n, _ = g.noise(g.coord(), 26., 2, .5); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.93, .97, 1.), Roughness=.0, IOR=1.33, Transmission_Weight=1.)); R = num("size", .037)[0]; w = sphere(R, "water ball", m, 384); w.location = c
    co = np.empty(len(w.data.vertices) * 3, np.float32); w.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); q = co / R; k = 1 + .035 * np.sin(2.1 * q[:, 0] + 1.3 * q[:, 2] + .7) + .022 * np.sin(3.3 * q[:, 1] - 2.2 * q[:, 0] + 1.9) + .012 * np.sin(5.2 * q[:, 2] + 2.4 * q[:, 1]); w.data.vertices.foreach_set("co", (co * k[:, None]).astype(np.float32).ravel()); w.data.update()
    f, film_o, water_o = soap_foam("cap", 4); up = Vector(num("up", ".10,-.72,.68")).normalized()                                # the clump was built on a ball with its middle at (0, 46 mm, 0), its top looks to -y
    T = Matrix.Translation(c) @ up.to_track_quat("-Y", "Z").to_matrix().to_4x4() @ Matrix.Scale(R / .042, 4) @ Matrix.Translation((0, -.046, 0))
    for o in (film_o, water_o): o.matrix_world = T
    for o in (w, film_o, water_o): o.visible_diffuse = o.visible_shadow = False
for m in bpy.data.materials: m.cycles.emission_sampling = m.cycles.emission_sampling
if num("quiet", .55)[0]: sys.path.insert(0, f"{ROOT}/girl"); import quiet; quiet.inside("girl", behind=num("quiet", .55)[0]); sc.cycles.adaptive_min_samples = min(256, spp)      # the sun cannot reach her hair behind the hull, but Cycles kept trying it: bright specks
if num("hair", .45)[0] < 1: sys.path.insert(0, f"{ROOT}/girl"); import hair_mat; hair_mat.lamp(num("hair", .45)[0])
print(f"scene ready {time.time() - t0:.1f} s", flush=True); at = Vector(num("at", ",".join(f"{x:.4f}" for x in VIEW * num("d", .37)[0]))); camera(at, num("look", "0,.035,.012"), num("lens", 35)[0], roll=num("roll", -4)[0], fstop=num("f", 7)[0], focus=Vector(num("focus", "0,-.02,0"))); shoot(kw.get("out", f"look/lead/s3_{tag}.jpg"))
