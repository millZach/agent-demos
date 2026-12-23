"""Does a closed ball round everything (the warm air of worlds/flower.py) take light away from our far lamps?   tools/b light time/ball.py -- <film frame>   -> out/ball/<on|off><0|1>/<frame>.jpg    on/off = lamps found by bounced rays too, 1 = with the ball"""
import sys, math, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time", "/root/work/wideopen"]
import bpy, look, film
a = look.args(); f = int(a[0]); u = film.own("time", f); look.empty(); look.RANGE = (math.floor(u), math.ceil(u)); import scene, tm_path
S = scene.build("rough", ["tree"]); s = look.setup((640, 360), 32); scene.animate(S, *look.RANGE); i = math.floor(u); s.frame_set(i, subframe=u - i); s.cycles.seed = f
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=420, location=tuple(tm_path.BUD)); o = bpy.context.object; m = bpy.data.materials.new("ball"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (.050, .034, .072, 1); e.inputs[1].default_value = 1; t.links.new(e.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; o.data.materials.append(m); o.visible_shadow = o.visible_camera = False
import tm_bud
for name, a, b in (("none", 9000, 9100), ("half", u - 30, u + 30), ("whole", 10, 20)):
    o.modifiers.clear(); tm_bud.closing(o, a, b); bpy.context.view_layer.update(); n = len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons); d = f"{look.HERE}/out/ball/{name}"; os.makedirs(d, exist_ok=True); s.render.filepath = f"{d}/{f:04d}.jpg"; bpy.ops.render.render(write_still=True); print("done", name, n, "of", len(o.data.polygons), "faces", flush=True)
