"""16:30 version: simple bodies, sitting (t 4) and standing (t 60). tools/b light people/rough_asset.py"""
import sys, os; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/people"]
import bpy, numpy as np, look, clay
look.empty(); C = bpy.data.collections.new("people"); bpy.context.scene.collection.children.link(C); mats = [clay.clay("people_skin", (.36, .22, .15)), clay.clay("people_hair", (.03, .022, .018)), clay.clay("people_shirt", (.68, .64, .56), .85), clay.clay("people_trousers", (.35, .33, .30), .85), clay.clay("people_eye", (.03, .02, .015), .08)]
for tag, t in (("sit", "4"), ("stand", "60")):
    d = np.load(f"people/cache/rough_{t}.npz")
    for i, k in enumerate((2, 3, 4, 5, 6, 7, 8, 9)):
        o = clay.mesh(f"people_{k}_{tag}", d[f"v{i}"], d[f"f{i}"], d[f"k{i}"], mats); bpy.context.scene.collection.objects.unlink(o); C.objects.link(o)
bpy.data.libraries.write("/root/work/wideopen/assets/.people_new.blend", {C}, compress=True); os.replace("/root/work/wideopen/assets/.people_new.blend", "/root/work/wideopen/assets/people.blend"); print("SAVED", os.path.getsize("/root/work/wideopen/assets/people.blend") / 1e6)
