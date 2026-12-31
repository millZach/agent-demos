"""The cat of the film as a file of its own: ./W -m 6 -t 4 model_cat.py [second] [q].  One pose, its own materials and hairs, nothing else."""
import math, os, sys
sys.path[:0] = ["/root/worlds/src"]
import bpy
import numpy as np
from mathutils import Matrix
from common import look, move
from kitchen import kit, cat, track

a = sys.argv[sys.argv.index("--") + 1:]
t, q = float(a[0]) if a else 8.3, a[1] if len(a) > 1 else "draft"
out = "/root/worlds/publish/models/cat.blend"
sc = look.fresh()
kit.begin(sc)
move.begin(t)
track.build(sc, t, q)
bpy.context.view_layer.update()
new = bpy.data.scenes.new("Cat")                                    # an empty scene: nothing of ours but the model
col = bpy.data.collections.new("Cat")
new.collection.children.link(col)
new.render.engine = "CYCLES"
new.unit_settings.system = "METRIC"
top = bpy.data.objects.new("Cat", None)
top.empty_display_size = .1
col.objects.link(top)
# the ledge under its paws is z = 0, the middle of the body x = y = 0, it looks along -Y (Blender's front view)
M = Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Translation(-cat.ORIGIN).to_4x4() if hasattr(cat.ORIGIN, "to_4x4") else Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Translation(tuple(-cat.ORIGIN))
names = {"cat_skin": "Cat skin", "cat_fur": "Cat fur", "cat_nose": "Cat nose", "cat_ear": "Cat ear", "cat_ear_back": "Cat ear fur back", "cat_ear_down": "Cat ear fur inside short", "cat_ear_in": "Cat ear fur inside long",
         "cat_ear_rim": "Cat ear fur rim", "cat_lid": "Cat eyelid", "cat_lid_fur": "Cat eyelid fur", "cat_eye": "Cat eye", "cat_whisker": "Cat whiskers"}
obs, seen = [o for o in sc.objects if o.type != "EMPTY"], {}
for o in obs:
    base = o.name.split(".")[0]
    k = seen[base] = seen.get(base, 0) + 1
    w = M @ o.matrix_world.copy()
    o.animation_data_clear(), o.data.animation_data_clear()
    o.parent = None
    o.constraints.clear()
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    o.parent = top
    o.matrix_world = w
    twice = sum(x.name.split(".")[0] == base for x in obs) > 1 or k > 1
    o["was"] = f"{names[base]}{(' right', ' left')[k - 1] if twice else ''}"
for o in obs:
    o.name = o.data.name = o["was"]
    del o["was"]
for m, n in {"CAT_SKIN": "Cat skin", "CAT_FUR": "Cat fur", "CAT_NOSE": "Cat nose", "CAT_EAR": "Cat ear skin", "CAT_EYE": "Cat eye", "WHISKER": "Cat whisker"}.items():
    bpy.data.materials[m].name = n
used = {s.material for o in obs for s in o.material_slots}
print("MATERIALS", sorted(m.name for m in used), "IMAGES", [i.name for i in bpy.data.images], "FONTS", [f.name for f in bpy.data.fonts])
print("PARTS", [(o.name, len(o.data.polygons) if o.type == "MESH" else f"{len(o.data.curves)} hairs") for o in obs])
print("FACES", sum(len(o.data.polygons) for o in obs if o.type == "MESH"), "HAIRS", sum(len(o.data.curves) for o in obs if o.type != "MESH"))
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.data.libraries.write(out + ".part", {new}, fake_user=True, compress=True)
os.replace(out + ".part", out)
print("WRITTEN", out, f"{os.path.getsize(out) / 1e6:.1f} MB", flush=True)
