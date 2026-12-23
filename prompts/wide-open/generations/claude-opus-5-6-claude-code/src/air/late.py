"""What of ours is still there late? Processor only. Sizes of instances at some times."""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, numpy as np, look, eyes, api
look.empty(); look.RANGE = (3570, 3990); cam = look.camera(); h = api.load(); api.animate(h, 3750, 3990)
for f in (3760, 3840, 3870, 3930, 3960, 3990):
    look.aim(cam, eyes.eye(f / 60)); bpy.context.scene.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); n = {}
    for i in d.object_instances:
        if i.is_instance and i.parent and i.parent.name.startswith("air"):
            s = i.object.dimensions.length * abs(i.matrix_world.to_scale()[0]); n.setdefault(i.parent.name, []).append(s)
    print("LATE", f, {k: (len(v), "larger than .1 mm:", int((np.array(v) > 1e-4).sum()), "largest mm", round(max(v) * 1000, 2)) for k, v in n.items()}, flush=True)
