import bpy
bpy.ops.wm.open_mainfile(filepath="/root/work/alice/build/sec/film_t16_2160_2399.blend"); s=bpy.context.scene; import json
L=json.load(open('/root/work/alice/assets/rabbit.json'))[0]['light']; M=bpy.data.objects['I_ERT_passage'].matrix_world
from mathutils import Vector
for f in range(2230,2400,12):
    s.frame_set(f); c=s.camera; d=c.data.dof; p=M@Vector(L['position'][min(f,2372)-2160]); fd=(c.matrix_world.translation-d.focus_object.matrix_world.translation).length if d.focus_object else d.focus_distance
    print('FOC',f,'on' if d.use_dof else 'off','focus',round(fd,2),'rabbit',round((p-c.matrix_world.translation).length,2),'f',round(d.aperture_fstop,2),'lens',round(c.data.lens,1))
