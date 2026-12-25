"""builds world.blend: room 4 blender -b --factory-startup --python-exit-code 3 -P build.py -- --vdb clouds_r3.vdb --out world.blend --skip ''"""
import sys, time; sys.path[:0] = ["/root/work/christmas/common", "/root/work/christmas/w_balloon"]; from kit import *; import sky, balloon, places, os
a = args(vdb="clouds_r3.vdb", out="world.blend", skip=""); s = clean(); c = coll("WORLD"); T = time.time(); sky.sky(c)
if "cloud" not in a["skip"]: sky.cloud(c, sky.W_ + a["vdb"])
mt, h = balloon.hero(c); print("hero", round(time.time() - T, 1), flush=True)
if "far" not in a["skip"]:
    balloon.small(c, mt, "green balloon", "green", (.36, .22, .345), .120, 1.0); balloon.small(c, mt, "blue balloon", "blue", (-.31, .47, .445), .074, 2.0); balloon.small(c, mt, "orange balloon", "orange", (.13, .60, .185), .045, 3.0); places.mountain(c, mt); places.geese(c, mt); places.kite(c, mt); places.airship(c, mt); places.dust(c, mt); places.wisps(c)
# the last sun on everything that is not cloud
l = lamp("low sun", c, (.36, .60, .20), 9.0, (1.0, .40, .16), .03, "SPOT"); l.data.spot_size = 1.75; l.data.spot_blend = .6; l.rotation_euler = (Vector((.36, .60, .20)) - Vector((-.14, -.02, .14))).to_track_quat("Z", "Y").to_euler()
dg = bpy.context.evaluated_depsgraph_get(); tr = 0
for o in c.all_objects:
    if o.type == "MESH": e = o.evaluated_get(dg).to_mesh(); tr += sum(len(p.vertices) - 2 for p in e.polygons) if len(e.polygons) < 3000 else len(e.polygons) * 2
print("triangles", tr, "objects", len(c.all_objects)); f = os.path.join(sky.W_, a["out"]); bpy.ops.wm.save_as_mainfile(filepath=f + ".tmp.blend", compress=True, relative_remap=False); os.replace(f + ".tmp.blend", f); print("saved", f, round(time.time() - T, 1), flush=True)
