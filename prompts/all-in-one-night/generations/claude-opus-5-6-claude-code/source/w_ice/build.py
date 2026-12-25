"""World "ice": one go from nothing to world.blend.   nice -n 10 blender -b --factory-startup --python-exit-code 3 -P build.py -- --out world.blend"""
import sys, time; sys.path.insert(0, "/root/work/christmas/w_ice"); t0 = time.time()
from lib import *; import mats; from mats import *; import ice, sub, floor, wreck
A_ = args(out="world.blend", parts="all"); s = clean(); C = coll("WORLD"); P_ = A_["parts"]
cen = bpy.data.objects.new("ICE centre", None); cen.empty_display_size = .02; C.objects.link(cen); water_group(cen); G_["brass"] = brass_mat()
g = GN("sway"); h, ph, am = g.attr("h"), g.attr("ph"), g.attr("amp"); t = g.time; e = am * h ** 1.5; w1, w2 = (t * 1.05 + ph - h * 2.4).sin(), (t * 1.9 + ph * 1.7 - h * 4.2).sin(); px, py, pz = sep(g.t, g.t.nodes.new("GeometryNodeInputPosition").outputs[0]); px, py, pz = px + e * (w1 + w2 * .35 + (t * .37 + ph * .3).sin() * .5), py + e * ((t * .8 + ph * 1.3 - h * 2.0).sin() * .7 + w2 * .2), pz + e * h * (w1 * w1 * -.28)
rl = (px * px + py * py + pz * pz).sqrt(); lim = (rl.min(.72) + (1.0 - ((rl - .72).max(0.0) * -18.0).exp()) * .060) / rl.max(.001); g.position(px * lim, py * lim, pz * lim); G_["sway"] = g
# water and sky painted on the glass
def paint(n, d):
    t = n.t; w = W(n); x, y, z = sep(t, d); P = w["P"]; far = noise(n, vm(t, "MULTIPLY", P, (3.2, 3.2, 1.1)), 1.0, 4); pz = sep(t, P)[2]
    shaft = noise(n, comb(t, sep(t, P)[0] * 7.0 + pz * -3.4, sep(t, P)[1] * 2.0, 0.0), 1.0, 3).ss(.52, .74) * pz.ss(-.35, .32); hills = noise(n, vm(t, "MULTIPLY", P, (2.6, 2.6, .5)), 1.0, 5) * .30 - .40; dark = 1.0 - pz.ss(-.03, .02) if False else (pz - hills).ss(-.02, .07) * .55 + .45
    sea = vm(t, "ADD", vm(t, "SCALE", w["Color"], scale=dark), vm(t, "SCALE", (.010, .060, .050), scale=shaft * .30))
    az_ = X(t, n("Math", dict(operation="ARCTAN2"), i0=x.v, i1=y.v).outputs[0]); st = n("TexVoronoi", None, Vector=d, Scale=95); br = sep(t, st.outputs["Color"])[0]; star = (1.0 - X(t, st.outputs[0]).ss(.02, .075)) * br ** 5.0 * 6.0; st2 = n("TexVoronoi", None, Vector=d, Scale=210); star = star + (1.0 - X(t, st2.outputs[0]).ss(.03, .12)) * sep(t, st2.outputs["Color"])[1] ** 7.0 * 1.6
    tm = n("Value"); tm.outputs[0].default_value = 0; G_["aurora"] = tm; u = noise(n, comb(t, az_ * 1.6, X(t, tm.outputs[0]) * .05, 1.0), 1.0, 3) * .34; fold = (z - .50 - u + .17); ray = noise(n, comb(t, az_ * 11.0, z * 1.5, X(t, tm.outputs[0]) * .10), 1.0, 3); au = fold.ss(-.01, .03) * (fold * -7.0).exp() * (ray * .7 + .3) * noise(n, comb(t, az_ * 2.0, 3.0, X(t, tm.outputs[0]) * .04), 1.0, 2).ss(.38, .62)
    sky = vm(t, "ADD", mixc(n, z.ss(.36, .86), (.0170, .0370, .0480), (.0022, .0045, .0105)), vm(t, "ADD", vm(t, "SCALE", (.75, .88, 1.0), scale=star), vm(t, "SCALE", (.030, .26, .15), scale=au * .55)))
    dr = X(t, n("LightPath").outputs["Is Diffuse Ray"]); sky = vm(t, "SCALE", sky, scale=dr * 3.5 + 1.0)                 # skylight on the snow
    return mixc(n, pz.ss(.30, .34), sea, sky), 1.0
dm = off(dome_material("water and sky", paint)); do = ball("dome", .79, C, dm, 160, 100); do.visible_shadow = False; tm = G_["aurora"]; key(tm.outputs[0], "default_value", [(-2, 0.0), (56, 58.0)], interp="LINEAR")
ice.KEEP += [(HOLE[0], HOLE[1], .040, .010), (.33, -.40, .06, .012), (.42, -.06, .075, .10)] + [(x, sub.SY, .075, .13) for x in np.linspace(-.27, .12, 12)]
ice.build_ice(C); print("ice", time.time() - t0, flush=True)
fl = ice.plain_life(C); g.on(fl); ice.fir(C, .33, -.40); print("plain", time.time() - t0, flush=True)
R_ = floor.build_floor(C); floor.build_life(C, R_); floor.sledge(C); floor.swimmers(C); wreck.build_wreck(C); wreck.build_diver(C); print("floor", time.time() - t0, flush=True)
S = sub.build_sub(C); K = sub.animate(C, S); print("sub", time.time() - t0, flush=True)
import fx; fx.build(C); print("fx", time.time() - t0, flush=True)
import occ; occ.bake(C, G_["brass"]); print("occ", time.time() - t0, flush=True)
bad = [(m.name, n.bl_idname) for t_, m in [(m.node_tree, m) for m in bpy.data.materials if m.node_tree] + [(g_, g_) for g_ in bpy.data.node_groups] for n in t_.nodes if n.bl_idname in ("ShaderNodeAmbientOcclusion", "ShaderNodeBevel")]; assert not bad, bad
a = lamp("moon on the snow", C, (.50, -.30, .50), 3.4, (.62, .78, 1.0), 0, "AREA"); a.data.shape = "DISK"; a.data.size = .16; a.rotation_euler = Vector((.80, -.42, .10)).to_track_quat("Z", "Y").to_euler(); a.visible_camera = False; a.visible_glossy = False; a.data.spread = 1.35
tri = sum(len(m.polygons) for m in {o.data for o in C.objects if o.type == "MESH"}); print("TRIANGLES", tri, "objects", len(C.objects))
[setattr(o, 'visible_transmission', False) for o in C.objects if o.type == 'LIGHT']; bpy.context.preferences.filepaths.save_version = 0; o_ = os.path.abspath(A_["out"]); bpy.ops.wm.save_as_mainfile(filepath=o_ + ".new.blend", compress=False); os.replace(o_ + ".new.blend", o_); print("SAVED", o_, round(time.time() - t0, 1), flush=True)
