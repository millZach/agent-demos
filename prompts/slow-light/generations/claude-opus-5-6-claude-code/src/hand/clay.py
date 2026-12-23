"""Plain clay look at the sculpt in its resting shape:  python tools/blend.py --gpu --who hand hand/clay.py -- R [views] [px] [samples]
views: any of back palm inner outer tip nail web knuckle wrist arm armpalm, joined with +"""
import bpy, pathlib, sys, math
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; import look
a = sys.argv[sys.argv.index("--") + 1:]; side = a[0] if a else "R"; views = (a[1] if len(a) > 1 else "back+palm+tip+web").split("+"); px = int(a[2]) if len(a) > 2 else 900; ns = int(a[3]) if len(a) > 3 else 48
sc = look.start(); z = np.load(HERE / "lab" / f"sculpt_{side}.npz")
def obj(name, V, Q, mat):
    tri = Q[:, 2] == Q[:, 3]; n = np.where(tri, 3, 4); loops = Q[np.stack([np.ones(len(Q), bool)] * 3 + [~tri], 1)]; me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel().astype("f4")); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype("i4")); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(Q), bool)); me.update(calc_edges=True); me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def mat(name, c, r):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
S = .1                                                                                       # decimetres, so the sun's softness reads as at the real size
obj("skin", z["v"] * S, z["q"], mat("skin", (.33, .30, .27), .55))
for k in z["digits"]: obj("nail_" + k, z[f"nail_{k}/v"] * S, z[f"nail_{k}/q"], mat("nail", (.05, .04, .035), .3))
bpy.ops.object.light_add(type="SUN"); L = bpy.context.object; L.data.energy = 4.2; L.data.angle = math.radians(.53); L.data.color = look.SUN_COLOR; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .07, .12, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.6
from mathutils import Vector
VW = dict(back=((0, 95, 20), (0, 0, 20), 60, (.75, .55, .55)), palm=((0, -95, 20), (0, 0, 20), 60, (.7, -.55, .6)), inner=((95, 10, 18), (0, 0, 19), 60, (.6, .8, .6)), outer=((-95, 25, 18), (0, 0, 19), 60, (-.2, .8, .5)), tip=((8, 26, 44), (3.2, -5.0, 37.6), 80, (.9, .35, .5)), nail=((-22, 22, 24), (-10.3, -2.6, 17.2), 80, (-.2, .9, .8)), web=((8, 34, 26), (4.2, -.8, 9.5), 70, (.95, .30, .35)), knuckle=((14, 34, 34), (0, 0, 16.5), 70, (.95, .32, .40)), wrist=((-16, 40, 4), (0, 0, 0), 62, (-.9, .45, .35)), arm=((20, 150, -12), (0, 0, -12), 55, (.8, .5, .45)), armpalm=((-20, -150, -12), (0, 0, -12), 55, (-.8, -.5, .45)), tippalm=((2, -34, 34), (3.0, -5.5, 36.5), 80, (.9, -.35, .5)), webback=((10, -34, 20), (4.4, -.8, 9.5), 70, (.75, -.4, .55)))
for v in views:
    e, t, mm, s = VW[v]; e, t, s = (Vector(q) for q in (e, t, s)); L.rotation_euler = (-s).to_track_quat("-Z", "Y").to_euler(); c = look.camera(e * S, t * S, mm); look.shoot(f"look/hand/clay_{side}_{v}.jpg", px, px, ns)
