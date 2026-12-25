"""the desert world, from nothing: WHO=christmas room 4 blender -b --factory-startup --python-exit-code 3 -P build.py -- [out.blend]"""
import sys, os, time; sys.path.insert(0, "/root/work/christmas/w_desert"); from glow import *; from camel import camels; from man import man
T0 = time.time(); s = clean(); c = coll("WORLD"); say = lambda x: print("==", x, round(time.time()-T0, 1), flush=True); OUT = sys.argv[-1] if sys.argv[-1].endswith(".blend") and "--" in sys.argv else "world.blend"
a, ze = build_land(c); say("land")
dome(c, a, ze, W+"sky2.exr"); say("sky")
roof, g2, zg, LX, LY = tent(c); say("tent")
rugs = [cloth(f"rug {i}", pic(f"rug art {i}", rug_art(20+i)), None, 520, .05) for i in range(4)]; an = np.radians(-26)
ground_sheet("rug inside", g2(-.035, -.045), an, .235, .150, c, rugs[0]); ground_sheet("rug front", g2(.004, -.197), an+.04, .142, .092, c, rugs[1], .0030); ground_sheet("rug side", g2(.165, -.035), an+1.45, .15, .085, c, rugs[2], .0045); zi = lambda p: zat(*p) + .006
def on(name, A, B, **k): p = g2(A, B); return prop(name, c, (p[0], p[1], zi(p)), **k)
on("throw_pillows_01", -.12, .035, L=.085, rot=an+.2); on("throw_pillows_01", .035, .055, L=.075, rot=an+2.6); on("treasure_chest", .195, .045, L=.062, rot=an+np.pi+.25); on("tea_set_01", -.035, -.055, L=.052, rot=an+.5); on("brass_goblets", .02, -.06, L=.02) if os.path.exists(W+"props/brass_goblets/brass_goblets.gltf") else None
on("wooden_bowl_01", -.095, -.075, L=.018); on("wicker_basket_01", .205, -.055, L=.040, rot=.4); on("wicker_basket_02", -.225, .06, L=.045, rot=1.4); on("brass_vase_01", .135, .085, h=.038); on("brass_vase_03", .165, .095, h=.030); on("brass_pot_02", .235, .0, L=.026, rot=.8); on("ceramic_vase_02", -.19, .09, h=.045, rot=2.0)
p = g2(-.262, -.178); v1 = prop("antique_ceramic_vase_01", c, p, h=.060, rot=.5, tilt=(.05, .03), sink=.006); p = g2(-.292, -.135); v2 = prop("ceramic_vase_01", c, p, h=.046, rot=1.9, tilt=(-.06, .04), sink=.005); p = g2(-.225, -.205); v3 = prop("ceramic_vase_02", c, p, L=.040, rot=2.2, tilt=(1.45, .2), sink=.004)
EARTH = [(v1, (.40, .20, .10)), (v2, (.55, .30, .16)), (v3, (.50, .30, .17))]
pt = (F0[0]+.082, F0[1]-.040); prop("brass_pot_01", c, pt, L=.030, rot=2.4, sink=.001); prop("wooden_bowl_01", c, (F0[0]-.090, F0[1]-.050), L=.017); prop("brass_pan_01", c, (F0[0]-.095, F0[1]+.045), L=.032, rot=1.2)
prop("dry_branches_medium_01", c, (F0[0]+.045, F0[1]-.190), L=.085, rot=.6); prop("dead_quiver_branch_01", c, (F0[0]-.16, F0[1]-.115), L=.075, rot=2.0, tilt=(1.5, .15), sink=.002); prop("Lantern_01", c, (.335, -.235), h=.030, rot=.3)
for k in range(16):
    r, q = .73*np.sqrt(R_.random()), R_.uniform(0, 6.28); x, y = r*np.cos(q), r*np.sin(q)-.02
    if y < .1 and x*x+y*y < .52 and np.hypot(x-WATER[0], y-WATER[1]) > .1 and np.hypot(*(np.array([x, y])-F0)) > .12 and np.hypot(*(np.array([x, y])-TENT)) > .32 and min(np.hypot(x-q_[0], y-q_[1]) for q_ in CAMELS) > .17 and np.hypot(*(np.array([x, y])-MAN)) > .10: prop(("namaqualand_boulder_02", "namaqualand_boulder_05")[k % 2], c, (x, y), L=R_.uniform(.012, .040), rot=q, tilt=(R_.uniform(-.5, .5), R_.uniform(-.5, .5)), sink=.006)
dog = prop("dog", c, (.166, -.352), L=.112, rot=np.radians(200), src=W+"obj/c2e5e7c13e3f453aac2519a652995e2d.glb", sink=-.001); say("props")
# a small fir in a pot with glass balls
p = np.array([.262, -.224]); pot = prop("ceramic_pot", c, p, h=.026, sink=.002); fz = zat(*p)+.020; fir = prop("fir_sapling", c, (p[0], p[1], fz), h=.088, rot=1.0, only=0); gb = [N(f"tiny ball {i}") for i in range(3)]
for n, q in zip(gb, ((.55, .02, .015), (.60, .36, .08), (.03, .12, .32))): n.out(n("BsdfPrincipled", None, Base_Color=q, Roughness=.10, Metallic=.85))
bpy.context.view_layer.update(); FV = np.concatenate([np.array([(o.matrix_world @ v.co)[:] for v in list(o.data.vertices)[::7]]) for o in fir.children]); fa, fr_, fh = np.arctan2(FV[:, 1]-p[1], FV[:, 0]-p[0]), np.hypot(FV[:, 0]-p[0], FV[:, 1]-p[1]), FV[:, 2]
def twig(f, a):
    """tip of a real twig at height share f, direction a"""
    m = (np.abs(fh - (fh.min() + f*(fh.max()-fh.min()))) < .006) & (np.abs((fa-a+np.pi) % (2*np.pi)-np.pi) < .6); return FV[m][fr_[m].argmax()] if m.any() else None
wk = N("candle flame"); wk.out(wk("Emission", None, Color=(1.0, .45, .12), Strength=14.0)); wax = pbr("wax", (.75, .68, .55), .5)
for k in range(17):
    q = twig(.22 + .72*k/17, (k*2.4) % (2*np.pi) - np.pi)
    if q is not None: r = .0030*(1.1-.35*k/17); ball(f"tiny ball {k}", r, c, gb[k % 3].m, 16, 10, tuple(q - np.array([0, 0, r+.0006])))
for k in range(10):
    q = twig(.18 + .74*k/10, (k*2.4 + 1.2) % (2*np.pi) - np.pi)
    if q is not None: tube("tiny candle", [q, q+[0, 0, .0032]], .0005, c, wax, 6); o = ball(f"candle {k}", 1, c, wk.m, 8, 6, tuple(q+np.array([0, 0, .0046]))); o.scale = (.0007, .0007, .0016)
# tea by the fire: a tray, three glasses, the pot
tp = np.array([.020, -.322]); tz = zat(*tp)+.0022; br_ = pbr("tray brass", (.62, .38, .13), .28, 1.0); a_ = np.linspace(0, 2*np.pi, 48); tube("tray", np.stack([tp[0]+.0125*np.cos(a_), tp[1]+.0125*np.sin(a_), 0*a_+tz+.0006], 1), .0007, c, br_, 8); o = ball("tray plate", 1, c, br_, 40, 12, (*tp, tz)); o.scale = (.0125, .0125, .0005); tea = pbr("tea", (.42, .115, .018), .06, 0.0, Coat_Weight=1.0); gl_ = pbr("glass rim", (.75, .70, .62), .08)
for q in (.4, 2.5, 4.6): x, y = tp[0]+.0066*np.cos(q), tp[1]+.0066*np.sin(q); tube("tea glass", [[x, y, tz+.0004], [x, y, tz+.0018], [x, y, tz+.0036], [x, y, tz+.0060]], [.0019, .0021, .0017, .0022], c, tea, 14); t = np.linspace(0, 2*np.pi, 20); tube("rim", np.stack([x+.0024*np.cos(t), y+.0024*np.sin(t), 0*t+tz+.0078], 1), .00028, c, gl_, 6); tube("glass side", [[x, y, tz+.0060], [x, y, tz+.0078]], [.0022, .0024], c, gl_, 14)
dv = F0 - MAN; man(c, MAN, float(np.arctan2(-dv[0], dv[1]))); ground_sheet("seat rug", MAN + [.004, -.004], .55, .092, .064, c, rugs[3], .0016)
# lantern in the tent mouth, swinging
hp = g2(-.079, -.128); hz = zg + .134; e = prop("brass_diya_lantern", c, (0, 0, 0), h=.034); piv = bpy.data.objects.new("lantern pivot", None); c.objects.link(piv); piv.location = (hp[0], hp[1], hz); e.parent = piv; e.location = (0, 0, -.050); tube("lantern cord", [[0, 0, .012], [0, 0, 0], [0, 0, -.017]], .0006, c, bpy.data.materials["rope"], 5).parent = piv
ll = lamp("lantern", c, (0, 0, -.034), .42, (1.0, .47, .15), .006); ll.parent = piv
for t in np.concatenate([np.arange(10.5, 18, .06), np.arange(18, 56.5, .25)]): g = gust(t); piv.rotation_euler = (.16*(g+.12)*np.sin(t*5.6), .24*(g+.12)*np.sin(t*5.1+.8)+.10*g, 0); piv.keyframe_insert("rotation_euler", frame=t*FPS)
op = g2(.10, .035); ol = on("vintage_oil_lamp", .10, .035, h=.036); il = lamp("tent lamp", c, (op[0], op[1], zi(op)+.050), .85, (1.0, .44, .13), .012)
# goat skin on a tripod, sandals
lea = N("leather"); ob = lea("TexCoord").outputs["Object"]; no = lea("TexNoise", None, Vector=ob, Scale=6, Detail=8, Roughness=.7).outputs[0]; lea.out(lea("BsdfPrincipled", None, Base_Color=lea.ramp(no, [(.3, (.05, .024, .012)), (.7, (.20, .105, .05))]), Roughness=.55, Normal=lea("Bump", None, Height=no, Strength=.5, Distance=.05).outputs[0])); wood = bpy.data.materials["pole wood"]
tp = np.array([.345, -.128]); z0 = zat(*tp)
for q in (0.3, 2.4, 4.5): d = np.array([np.cos(q), np.sin(q)])*.036; tube("tripod", [[tp[0]+d[0], tp[1]+d[1], zat(*(tp+d))-.004], [tp[0]-d[0]*.10, tp[1]-d[1]*.10, z0+.108]], [.0022, .0017], c, wood, 7)
u = np.linspace(0, 1, 30); sk = tube("goat skin", np.stack([tp[0]-.030+.062*u, tp[1]+.004*np.sin(u*3), z0+.062-.018*np.sin(np.pi*u)+.012*u], 1), .0145*np.sin(np.pi*np.clip(u*.93+.04, 0, 1))**.62*(1+.12*np.sin(u*17)), c, lea.m, 18)
for f in (.12, .85): tube("skin cord", [[tp[0]-.030+.062*f, tp[1], z0+.066], [tp[0], tp[1], z0+.104]], .0006, c, bpy.data.materials["rope"], 5)
for k, (A, B, q) in enumerate(((-.045, -.262, .3), (-.030, -.268, -.1))): p = g2(A, B); o = ball("sandal", 1, c, lea.m, 20, 10, (p[0], p[1], zat(*p)+.0022)); o.scale = (.0044, .0112, .0012); o.rotation_euler = (0, 0, an+q); t = np.linspace(0, np.pi, 9); st = tube("sandal strap", np.stack([1.0*np.cos(t), 0*t+.25, 3.2*np.sin(t)], 1), .16, c, lea.m, 6); st.parent = o
say("small things"); palms(c); water(c); say("palms")
L = camels(c); say("camels")
# in the cut: the buried jar and the fossil
di = lambda q: np.array([np.cos(q[1])*np.cos(q[0]), np.cos(q[1])*np.sin(q[0]), np.sin(q[1])]); d = di(JAR); jar = prop("ceramic_vase_01", c, tuple(d*.760 - np.array([.0, 0, .045])), h=.090, rot=.7, tilt=(.35, -.42)); 
[earthen(o_, q) for o_, q in EARTH]; d = di(FOS); th = np.linspace(0, 6*np.pi, 420); rr = .0056*np.exp(.1155*th); xy = np.stack([rr*np.cos(th), rr*np.sin(th), 0*th], 1); wr = rr*.40*(1+.12*np.sin(th*12)); fo = tube("ammonite", xy, wr, c, None, 14)
fm = N("fossil"); ob = fm("TexCoord").outputs["Object"]; no = fm("TexNoise", None, Vector=ob, Scale=160, Detail=6).outputs[0]; fo.data.materials.append(fm.out(fm("BsdfPrincipled", None, Base_Color=fm.ramp(no, [(.3, (.60, .51, .40)), (.7, (.95, .87, .74))]), Roughness=.6, Normal=fm("Bump", None, Height=no, Strength=.6, Distance=.002).outputs[0]))); fo.location = d*.7785; fo.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler(); fo.scale = (1, 1, .42)
for q in range(16): b = (np.radians(-90+R_.normal(0, 34)), np.radians(R_.uniform(-66, -33))); prop(("namaqualand_boulder_02", "namaqualand_boulder_05")[q % 2], c, tuple(di(b)*.7805), L=R_.uniform(.007, .018), rot=R_.uniform(0, 6), tilt=(R_.uniform(-1, 1), R_.uniform(-1, 1))) if min(np.hypot(b[0]-x[0], b[1]-x[1]) for x in (JAR, FOS)) > .14 else None
say("cut"); fire(c); firelight(c); sparks(c); sand_smoke(c); drift(c); say("fire")
m = lamp("moon inside", c, (-.675, .20, .27), 33.0, (.115, .315, 1.0), .013, "SPOT"); m.data.use_nodes = True; nt = m.data.node_tree; lf_ = nt.nodes.new("ShaderNodeLightFalloff"); lf_.inputs[0].default_value = 1.0; em_ = next(x for x in nt.nodes if x.type == "EMISSION"); nt.links.new(lf_.outputs["Constant"], em_.inputs["Strength"]); m.data.spot_size = np.radians(128); m.data.spot_blend = .45; m.rotation_euler = (Vector((-.675, .20, .27)) - Vector((.12, -.12, -.30))).to_track_quat("Z", "Y").to_euler()
pe, te = (.38, .54, .38), (.44, -.10, -.10); me_ = lamp("moon edge", c, pe, 36.0, (.13, .36, 1.0), .013, "SPOT"); me_.data.use_nodes = True; nt = me_.data.node_tree; lf_ = nt.nodes.new("ShaderNodeLightFalloff"); lf_.inputs[0].default_value = 1.0; em_ = next(x for x in nt.nodes if x.type == "EMISSION"); nt.links.new(lf_.outputs["Constant"], em_.inputs["Strength"]); me_.data.spot_size = np.radians(62); me_.data.spot_blend = .7; me_.rotation_euler = (Vector(pe) - Vector(te)).to_track_quat("Z", "Y").to_euler()        # cold edge from behind on palms, right dunes and water
for m_ in {m__ for o in c.all_objects if o.type == "MESH" and (o.name.startswith(("scarf", "cloak", "agal", "man", "dog")) or o is dog or o.parent is dog or np.hypot(o.matrix_world.translation.x-MAN[0], o.matrix_world.translation.y-MAN[1]) < .03) for m__ in o.data.materials if m__}:          # wool and fur catch the fire at their edge
    for q in m_.node_tree.nodes:
        if q.type == "BSDF_PRINCIPLED": q.inputs["Sheen Weight"].default_value = 1.0; q.inputs["Sheen Roughness"].default_value = .32; q.inputs["Sheen Tint"].default_value = (1, .42, .12, 1); print("== sheen", m_.name)
for o in c.all_objects:                                                                                 # nothing may stick out of the glass
    if o.type == "MESH" and o.name not in ("dome",) and not o.name.startswith(("sparks", "sand")) and o.parent is None and len(o.data.vertices):
        M_ = np.array(o.matrix_world); v = np.array([(o.matrix_world @ Vector(b))[:] for b in o.bound_box]) if False else None
bpy.context.view_layer.update(); tri = 0; seen = set()
for o in c.all_objects:
    if o.type == "MESH":
        if o.data.name not in seen: seen.add(o.data.name); tri += sum(len(p.vertices)-2 for p in o.data.polygons) if len(o.data.polygons) < 300000 else 2*len(o.data.polygons)
        r = max((o.matrix_world @ Vector(b)).length for b in o.bound_box)
        if r > .80 and not o.name.startswith(("sand", "dome", "water")): print("  far out:", o.name, round(r, 3))
top_ = sorted(((sum(len(p.vertices)-2 for p in me.polygons) if len(me.polygons) < 300000 else 2*len(me.polygons), me.name) for me in bpy.data.meshes if me.name in seen), reverse=True)[:9]; print("==", top_); print("triangles", tri, "objects", len(c.all_objects)); 
for m_ in bpy.data.materials:
    if m_.name in ("charred", "spark", "candle flame", "desert dome"): m_.cycles.emission_sampling = "NONE"
for im in list(bpy.data.images):
    if im.source == "FILE" and im.users == 0: bpy.data.images.remove(im)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=W+OUT+".new.blend", compress=False, relative_remap=False); os.replace(W+OUT+".new.blend", W+OUT); say("saved " + OUT)
