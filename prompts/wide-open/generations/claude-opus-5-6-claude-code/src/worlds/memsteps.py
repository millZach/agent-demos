"""How the memory grows, step by step: tools/b worlds/memsteps.py -- 2580"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts, gc
f = int(look.args()[0]); m = lambda s: print(f"STEP {s}: {look.memory('VmRSS'):.2f} GB", flush=True)
m("start"); look.empty(); look.RANGE = (f, f); P = parts.get("worlds", "scene"); S = P.build("final"); m("built"); s = look.setup((640, 360), 4); P.animate(S, f, f); m("animated"); gc.collect(); bpy.data.orphans_purge(do_recursive=True); m("orphans gone")
bpy.context.view_layer.update(); m("view layer"); s.frame_set(f); m("frame set"); n = sum(1 for _ in bpy.context.evaluated_depsgraph_get().object_instances); m(f"{n} instances walked"); s.render.filepath = "/tmp/worlds_m.jpg"
bpy.ops.render.render(write_still=True); m("rendered"); bpy.ops.render.render(write_still=True); m("rendered twice")
K = sum(len(k.key_blocks) * len(k.key_blocks[0].data) for k in bpy.data.shape_keys); print("shape key points", K, "=", round(K * 12 / 2 ** 20), "MB; meshes", len(bpy.data.meshes), sum(len(x.vertices) for x in bpy.data.meshes), "hair", len(bpy.data.hair_curves), sum(len(x.points) for x in bpy.data.hair_curves), "packed MB", sum(i.packed_file.size for i in bpy.data.images if i.packed_file) >> 20)
