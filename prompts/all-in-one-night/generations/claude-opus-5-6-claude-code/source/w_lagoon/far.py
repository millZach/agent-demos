"""the far lagoon: sea to the horizon, breaking reef, islands, a jagged mountain island and tall clouds. Two pictures: --state 0 before the sun, 1 after. Flat picture 3.0 x 2.1 globe metres on a plane 5.8 m from the eye, horizon .5 above the lower edge"""
import sys; sys.path.insert(0, "/root/work/christmas/w_lagoon"); from geo import *
a = args(state="1", w="2560", samples="96", out="pano", clouds="1"); ST_ = int(a["state"]); s = clean(); c = s.collection; W3 = "/root/work/christmas/w_lagoon/"
SX = .68; AZ = math.atan(SX / 5.8); sd = np.array([math.sin(AZ), math.cos(AZ), .010]); sd /= np.linalg.norm(sd); EYE = 6.0
HZ = ((.026, .028, .062), (.27, .24, .46))[ST_]; HS = ((.15, .075, .06), (1.05, .46, .24))[ST_]
def dirn(q): return q("VectorMath", dict(operation="NORMALIZE"), i0=q("VectorMath", dict(operation="SUBTRACT"), i0=q("NewGeometry").outputs["Position"], i1=(0, 0, EYE)).outputs[0]).outputs[0]
def sung(q, d, p): return q.math("POWER", q.math("MAXIMUM", q("VectorMath", dict(operation="DOT_PRODUCT"), i0=d, i1=tuple(sd)).outputs[1], 0.0), p)
def mixc(q, f, a_, b_, bt="MIX"): return q("Mix", dict(data_type="RGBA", blend_type=bt), i0=f, i6=a_, i7=b_).outputs[2]
def haze(q, sh, dens, k=1.0):
    dist = q("CameraData").outputs[2]; f = q.math("MULTIPLY", q.math("SUBTRACT", 1.0, q.math("EXPONENT", q.math("MULTIPLY", dist, -dens))), k); return q("MixShader", None, Fac=f, i1=sh, i2=q("Emission", None, Color=mixc(q, sung(q, dirn(q), 90), HZ, HS), Strength=1.0))
# sky
w = bpy.data.worlds.new("morning"); s.world = w; w.use_nodes = True
class NW(N):
    def __init__(q, t): q.t = t
q = NW(w.node_tree); q.t.nodes.clear(); d = q("TexCoord").outputs["Generated"]; e = q("SeparateXYZ", None, Vector=d).outputs[2]
R1 = [(0, (1.0, .44, .20)), (.030, (.92, .36, .28)), (.068, (.70, .27, .40)), (.120, (.30, .24, .56)), (.200, (.080, .20, .56)), (.32, (.035, .145, .50)), (1, (.02, .085, .34))]; R0 = [(0, (.150, .072, .070)), (.028, (.095, .058, .085)), (.075, (.046, .046, .105)), (.15, (.022, .034, .092)), (.32, (.010, .021, .064)), (1, (.005, .011, .036))]
col = q.ramp(e, (R0, R1)[ST_]); col = mixc(q, 1.0, col, mixc(q, q.math("MULTIPLY", sung(q, d, 130), 1.0), (0, 0, 0), ((.20, .065, .02), (.70, .24, .045))[ST_]), "ADD"); col = mixc(q, 1.0, col, mixc(q, sung(q, d, 900), (0, 0, 0), ((.22, .08, .025), (1.9, .80, .22))[ST_]), "ADD")
# thin high streaks and low bars
dv = q("SeparateXYZ", None, Vector=d); px = q.math("DIVIDE", dv.outputs[0], q.math("ADD", dv.outputs[1], .0)); pz = q.math("DIVIDE", e, q.math("MAXIMUM", dv.outputs[1], .05)); sv = q("CombineXYZ", None, X=q.math("ADD", q.math("MULTIPLY", px, 5.5), q.math("MULTIPLY", pz, 5.0)), Y=q.math("MULTIPLY", pz, 30.0), Z=2.4)
ci = q("TexNoise", None, Vector=sv, Scale=1.0, Detail=9, Roughness=.62, Distortion=.9).outputs[0]; cf = q.math("MULTIPLY", q.ramp(ci, [(.50, 0.0), (.78, 1.0)]), q.ramp(pz, [(.05, 0.0), (.13, .75), (.30, .55), (.5, .15)])); col = mixc(q, cf, col, ((.085, .050, .085), (1.05, .50, .46))[ST_])
sv = q("CombineXYZ", None, X=q.math("MULTIPLY", px, 9.0), Y=q.math("MULTIPLY", pz, 150.0), Z=7.7); lb = q("TexNoise", None, Vector=sv, Scale=1.0, Detail=7, Roughness=.6, Distortion=.4).outputs[0]; lf = q.math("MULTIPLY", q.ramp(lb, [(.53, 0.0), (.66, 1.0)]), q.ramp(pz, [(.004, 0.0), (.013, .85), (.045, .6), (.07, 0.0)])); col = mixc(q, lf, col, ((.060, .034, .050), (1.0, .38, .26))[ST_])
o = q("OutputWorld"); q.put(o, "Surface", q("Background", None, Color=col, Strength=1.0))
# sea: turquoise inside the reef, deep blue outside
n = N("sea"); P = n("NewGeometry").outputs["Position"]; sp = n("SeparateXYZ", None, Vector=P); y = sp.outputs[1]; wob = n("TexNoise", None, Vector=n("Mapping", None, Vector=P, Scale=(.006, .006, 0)), Scale=1.0, Detail=5).outputs[0]; ys = n.math("ADD", y, n.math("MULTIPLY", n.math("SUBTRACT", wob, .5), 260.0)); ys = n.math("SUBTRACT", ys, n.math("MULTIPLY", n.math("ABSOLUTE", sp.outputs[0]), .25))
pat = n("TexNoise", None, Vector=n("Mapping", None, Vector=P, Scale=(.05, .02, 0)), Scale=1.0, Detail=7, Roughness=.62).outputs[0]
deep = n.ramp(n.math("DIVIDE", ys, 1400.0), [(0, (.012, .36, .37)), (.22, (.016, .42, .42)), (.36, (.05, .52, .47)), (.42, (.010, .20, .30)), (.55, (.004, .055, .13)), (1, (.003, .035, .10))]); deep = mixc(n, n.ramp(pat, [(.50, 0.0), (.64, .55)]), deep, (.006, .12, .17))
b1 = n("TexNoise", None, Vector=n("Mapping", None, Vector=P, Scale=(.9, 1.6, 1)), Scale=1.0, Detail=6, Roughness=.65).outputs[0]; b2 = n("TexNoise", None, Vector=n("Mapping", None, Vector=P, Scale=(.06, .16, 1)), Scale=1.0, Detail=5, Roughness=.6).outputs[0]
bp = n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", b1, .30), n.math("MULTIPLY", b2, 1.6)), Strength=1.0, Distance=.55); wat = n("AddShader", None, i0=n("BsdfPrincipled", None, Base_Color=(.002, .012, .018), Roughness=.09, IOR=1.33, Normal=bp.outputs[0]), i1=n("Emission", None, Color=deep, Strength=(.055, .62)[ST_])); n.out(haze(n, wat, 1 / 30000.))
quads("sea", [[-60000, 6, 0], [60000, 6, 0], [60000, 90000, 0], [-60000, 90000, 0]], [[0, 1, 2, 3]], c, n.m)
# breaking reef: two broken rows of white water
r = np.random.default_rng(4); G = Geo(); S_ = 1 / S
def foam_row(y0, amp, hgt, seed, x0=-420, x1=420, gap=.45):
    x = np.linspace(x0, x1, 1400); yy = y0 + amp * (noise(x / 90, 0 * x + seed, seed) - .5) + .10 * np.abs(x); k = sm(gap, gap + .12, noise(x / 38, 0 * x + 3, seed + 5)) * (.5 + .7 * noise(x / 5, 0 * x, seed + 6)); v = np.linspace(0, 1, 9); H = hgt * k[:, None] * np.sin(v * pi) ** .7 * (.25 + 1.5 * noise(x[:, None] / .9, v * 7, seed + 7) * noise(x[:, None] / 3.1, v * 2, seed + 8)); G.grid("foam", np.stack([np.broadcast_to(x[:, None], (1400, 9)), yy[:, None] + v * 6 * k[:, None], H + .03], -1) * S_ * S)
foam_row(395, 60, 1.0, 1); foam_row(432, 70, .8, 9, gap=.42); foam_row(372, 50, .35, 17, gap=.50); foam_row(470, 60, .9, 23, gap=.5)
q = N("foam"); q.out(haze(q, q("BsdfDiffuse", None, Color=(.85, .87, .88)), 1 / 30000.))
# low palm islands
def motu(cx, cy, L, W_, dens, seed):
    u, v = np.meshgrid(np.linspace(-1.25, 1.25, 160), np.linspace(-1.25, 1.25, 40), indexing="ij"); q_ = np.sqrt(u ** 2 + v ** 2) + .22 * (fbm(u * 3 + seed, v * 3, 4, seed) - .5); H = 2.6 * sm(1.02, .35, q_) if False else 2.6 * (1 - sm(.35, 1.02, q_)) - .4; G.grid("sand", np.stack([cx + u * L, cy + v * W_, H], -1))
    m = int(dens); a_ = r.uniform(0, 2 * pi, m); q = np.sqrt(r.random(m)) * .82; X, Y = cx + np.cos(a_) * q * L, cy + np.sin(a_) * q * W_
    for i in range(m):                                                                       # bushes below, palms above
        if i % 2 == 0: G.blob("leaf", (X[i], Y[i], 2.4), (r.uniform(2.5, 5), 3, r.uniform(1.6, 3.6)), (.035, .075, .025), 7, .5, 2.2, i)
        h = r.uniform(6, 17) * (1 - .45 * q[i]); le = r.uniform(-5, 5); t = np.linspace(0, 1, 6)[:, None]; T_ = np.array([X[i], Y[i], 1.6]) + np.array([le, 0, h]) * np.c_[t ** 1.6, t, t]; G.tube("leaf", T_, np.linspace(.24, .15, 6), 4, (.10, .075, .055))
        for b in r.uniform(0, 2 * pi, 13):
            f = np.linspace(0, 1, 6); R_ = r.uniform(3.0, 4.4); up = r.uniform(.1, .9); Q = T_[-1] + np.stack([np.cos(b) * R_ * f, np.sin(b) * R_ * f, R_ * (up * f - 1.15 * f ** 2)], -1); wd = np.array([-np.sin(b), np.cos(b), 0]) * .42; e_ = np.sin(np.clip(f * .92 + .08, 0, 1) * pi) ** .6; V = np.concatenate([Q + wd * e_[:, None] - [0, 0, .25], Q, Q - wd * e_[:, None] - [0, 0, .25]]); F = [[k, k + 1, k + 7, k + 6] for k in range(5)] + [[k + 6, k + 7, k + 13, k + 12] for k in range(5)]; G.add("leaf", V, np.array(F), (.045, .10, .025), None, False)
motu(168, 700, 52, 15, 80, 1); motu(-165, 860, 58, 18, 90, 2); motu(-70, 1500, 60, 15, 60, 3); motu(560, 2600, 140, 26, 110, 5); motu(60, 2900, 70, 18, 46, 7)
q = N("sand"); q.out(haze(q, q("BsdfDiffuse", None, Color=(.72, .62, .48)), 1 / 30000.)); q = N("leaf"); q.out(haze(q, q("AddShader", None, i0=q("BsdfDiffuse", None, Color=q("Attribute", dict(attribute_name="col")).outputs[0]), i1=q("BsdfTranslucent", None, Color=(.05, .09, .015))), 1 / 22000.))
for k_, d_ in G.b.items(): d_["V"] = [v_ / S for v_ in d_["V"]]
G.build(c, bpy.data.materials)
# the jagged island 9 km away
nx = 900; x = np.linspace(-3900, 900, nx); yy = np.linspace(8200, 11000, 520); X, Y = np.meshgrid(x, yy, indexing="ij")
def ridged(x, y, o=7, sd=3):
    rr = 0; a_ = 1; w_ = 1; t = 0
    for k in range(o): v = 1 - np.abs(2 * noise(x * 2 ** k + 31 * k, y * 2 ** k + 7 * k, sd + k) - 1); v = v ** 2 * w_; w_ = np.clip(v * 1.6, 0, 1); rr = rr + a_ * v; t += a_; a_ *= .52
    return rr / t
pk = lambda cx, cy, h_, r_, p=1.0: h_ * np.exp(-(np.hypot((X - cx), (Y - cy) * .8) / r_) ** p); base = pk(-1750, 9400, 640, 520, 1.25) + pk(-1330, 9300, 430, 330, 1.2) + pk(-2500, 9500, 330, 640, 1.4) + pk(-700, 9500, 150, 620, 1.6); H = base * (.30 + 1.35 * ridged(X / 620, Y / 620, 8, 5)) + 26 * fbm(X / 160, Y / 160, 5, 9) * sm(20, 120, base) - 14
i, j = np.meshgrid(np.arange(nx - 1), np.arange(519), indexing="ij"); a_ = i * 520 + j; q = N("mount"); z = q("SeparateXYZ", None, Vector=q("NewGeometry").outputs["Position"]).outputs[2]; nz = q("SeparateXYZ", None, Vector=q("NewGeometry").outputs["Normal"]).outputs[2]; f1 = q("TexNoise", None, Vector=q("NewGeometry").outputs["Position"], Scale=.02, Detail=9, Roughness=.7).outputs[0]
q.out(haze(q, q("BsdfDiffuse", None, Color=mixc(q, q.ramp(q.math("ADD", nz, q.math("MULTIPLY", q.math("SUBTRACT", f1, .5), .7)), [(.36, 0.0), (.52, 1.0)]), (.10, .085, .075), mixc(q, f1, (.018, .045, .014), (.075, .13, .035))), Normal=q("Bump", None, Height=f1, Strength=.8, Distance=14.0).outputs[0]), 1 / 42000.)); quads("mount", np.stack([X, Y, H], -1).reshape(-1, 3), np.stack([a_, a_ + 520, a_ + 521, a_ + 1], -1).reshape(-1, 4), c, q.m)
# clouds
if a["clouds"] == "1":
    v = bpy.data.volumes.new("clouds"); v.filepath = W3 + "clouds.vdb"; o = bpy.data.objects.new("clouds", v); c.objects.link(o); q = N("clouds"); at = q("Attribute", dict(attribute_name="density")).outputs["Fac"]; Pp = q("NewGeometry").outputs["Position"]; f1 = q("TexNoise", None, Vector=Pp, Scale=1 / 210., Detail=10, Roughness=.66).outputs[0]
    den = q.ramp(q.math("ADD", at, q.math("MULTIPLY", q.math("SUBTRACT", f1, .5), 1.15)), [(.49, 0.0), (.53, 1.0)]); den = q.math("MULTIPLY", den, q.math("GREATER_THAN", at, .03)); o_ = q("OutputMaterial"); q.put(o_, "Volume", q("VolumePrincipled", None, Color=(.97, .97, .98), Density=q.math("MULTIPLY", den, .045), Anisotropy=.25)); v.materials.append(q.m)
def sun(nm, d_, e_, col_, ang, vol=True, sea=True): l = bpy.data.lights.new(nm, "SUN"); l.energy = e_; l.color = col_; l.angle = ang; o = bpy.data.objects.new(nm, l); c.objects.link(o); o.rotation_euler = Vector(d_).normalized().to_track_quat("Z", "Y").to_euler(); o.visible_volume_scatter = vol; o.visible_glossy = sea; return o
if ST_ and 0: sun("glitter", (math.sin(AZ), math.cos(AZ), .022), .035, (1, .50, .18), .012, vol=False)
if ST_: sun("side", (.93, .06, .24), 10.0, (1.0, .42, .33), .06, sea=False)
else: sun("side", (.86, .20, .05), .22, (.75, .36, .52), .2, sea=False)
d = bpy.data.cameras.new("p"); d.lens_unit = "FOV"; d.angle = 2 * math.atan(1.5 / 5.8); d.clip_end = 200000; d.shift_y = .55 / 3.0; cam = bpy.data.objects.new("p", d); c.objects.link(cam); cam.location = (0, 0, EYE); cam.rotation_euler = (pi / 2, 0, 0); s.camera = cam
cycles(s, int(a["samples"]), False, noise=.015); s.cycles.volume_bounces = 12; s.cycles.max_bounces = 14; s.cycles.sample_clamp_indirect = 3; s.render.resolution_x = int(a["w"]); s.render.resolution_y = int(int(a["w"]) * .7); s.view_settings.view_transform = "Raw"; s.view_settings.look = "None"; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"; s.render.filepath = W3 + f"{a['out']}{ST_}.exr"; t0 = __import__("time").time(); bpy.ops.render.render(write_still=True); print("WROTE", ST_, round(__import__("time").time() - t0, 1), "s", flush=True)
s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.image_settings.file_format = "JPEG"; bpy.data.images["Render Result"].save_render(W3 + f"tmp/{a['out']}{ST_}.jpg")
