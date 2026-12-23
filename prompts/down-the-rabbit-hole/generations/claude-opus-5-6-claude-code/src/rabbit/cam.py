import bpy, sys, json
from bpy_extras.object_utils import world_to_camera_view as w
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/root/work/alice/build/sec/film_t12_2160_2399.blend"); s = bpy.context.scene; p = bpy.data.objects["I_ERT_passage"]; print("PASS", p.matrix_world, p.type, p.instance_type)
for f in (2220, 2240, 2262, 2290, 2320, 2350, 2366, 2399):
    s.frame_set(f); c = s.camera; M = p.matrix_world; e = M.inverted() @ c.matrix_world.translation; g = lambda x, y, z: tuple(round(v, 1) for v in (lambda q: (q.x*2560, (1-q.y)*1440, q.z))(w(s, c, M @ Vector((x, y, z)))))
    u = (f-2220)/138; print("CAM", f, [round(v, 3) for v in e], "rabbit feet", g(-.15+.5*u, 9.6+8.3*u, 0), "head", g(-.15+.5*u, 9.6+8.3*u, .64), "post", g(1.36, 17.33, .3), "door", g(1.5, 18.3, .3), "endR", g(1.5, 19.7, .3))
for o in bpy.data.objects:
    if o.type == "LIGHT" and o.animation_data: print("L", o.name, o.data.energy, o.data.color[:], o.data.shadow_soft_size)
print("LIGHTS", len([o for o in bpy.data.objects if o.type=="LIGHT"]), [ (o.name, o.parent.name if o.parent else None) for o in bpy.data.objects if "HANG" in o.name.upper()][:20])
