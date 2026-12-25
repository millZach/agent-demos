import sys; sys.path[:0] = ["/root/work/christmas/common", "/root/work/christmas/star"]; from room import *
a = args(out="star.blend", people="1"); s = clean(); c = coll("STAR"); build_shell(c); build_room(c)
if a["people"] == "1": from people import build_people; build_people()
import time; tr = sum(len(p.vertices) - 2 for o in c.all_objects if o.type == "MESH" for p in o.data.polygons); print("TRIANGLES", tr, "objects", len(c.all_objects))
for i in list(bpy.data.images):
    if not i.users: bpy.data.images.remove(i)
bpy.ops.file.pack_all(); print("PACKED", sum(1 for i in bpy.data.images if i.packed_file), "of", len([i for i in bpy.data.images if i.source == "FILE"]))
bpy.ops.wm.save_as_mainfile(filepath=R0 + "tmp_" + a["out"], compress=False); os.replace(R0 + "tmp_" + a["out"], R0 + a["out"]); print("SAVED", a["out"])
