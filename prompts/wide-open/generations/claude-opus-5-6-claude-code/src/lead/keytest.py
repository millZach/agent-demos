import sys, time; sys.path.insert(0, "/root/work/wideopen/src")
import bpy, numpy as np, look, eyes
look.empty(); c = look.camera(); t = time.time(); look.key_camera(c, eyes.eye, 0, 400); print("camera 400 frames", round(time.time() - t, 3), "s")
s = bpy.context.scene; bad = 0
for f in (0, 57, 290.5, 400):
    s.frame_set(int(f), subframe=f % 1); e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); bad = max(bad, float(np.abs(np.array(e.matrix_world.translation) - eyes.eye(f / 60)["pos"]).max())); print(f, tuple(round(x, 4) for x in e.location), round(e.data.lens, 3), round(e.data.dof.focus_distance, 3))
print("largest place error", bad); w = bpy.data.worlds.new("w"); w.use_nodes = True; n = w.node_tree.nodes.new("ShaderNodeValue"); n.name = "V"; look.keys(w.node_tree, 'nodes["V"].outputs[0].default_value', 10, np.arange(5.)); s.world = w; s.frame_set(12); print("node value at frame 12 (2 wanted)", n.outputs[0].default_value)
look.keys(c, "location", 100, np.zeros((3, 3))); print("points after a second write", len(c.animation_data.action.fcurve_ensure_for_datablock(c, "location", index=0).keyframe_points), "(403 wanted)")
