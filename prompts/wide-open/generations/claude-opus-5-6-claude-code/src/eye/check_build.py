"""CUDA_VISIBLE_DEVICES= blender -b --factory-startup -t 4 --python-exit-code 3 -P eye/check_build.py : builds the honey and the wave without rendering, no card needed; prints what drivers and keys give."""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/eye", "/root/work/wideopen"]
import bpy, look
import scene
t = time.time(); S = scene.build("rough"); scene.animate(S, 3420, 3514); s = bpy.context.scene; s.camera = S["cam"]; print("built", round(time.time() - t, 1), "s", len(bpy.data.objects), "objects")
for f in (3420, 3432, 3450, 3470, 3490, 3502, 3508, 3509, 3514):
    s.frame_set(f); D = bpy.context.evaluated_depsgraph_get(); o = lambda n: bpy.data.objects[n].evaluated_get(D)
    k = [o(n).data.shape_keys.key_blocks["part"].value if o(n).data.shape_keys else None for n in ("eye_curtain_0_1", "eye_curtain_1_1", "eye_curtain_2_1")]; nt = bpy.data.materials["eye_day"].node_tree
    print(f, "wave", o("eye_veil").scale[0], "last gold", o("eye_lastgold").scale[0], "wall", o("eye_way_out").scale[0], o("eye_beyond").scale[0], "curtains", [None if x is None else round(x, 2) for x in k], "eye open", round(nt.nodes["open"].outputs[0].default_value, 2), "lens", round(s.camera.data.lens, 1))
for n in ("eye_threads", "eye_throat", "eye_curtain_1_1"):
    m = bpy.data.objects[n].data; print(n, len(m.polygons), [x.name for x in m.materials])
print("materials with undefined nodes:", [m.name for m in bpy.data.materials if m.node_tree and any(x.bl_idname == "NodeUndefined" for x in m.node_tree.nodes)])
