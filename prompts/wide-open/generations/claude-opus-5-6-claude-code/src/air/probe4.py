import bpy, glob, os, numpy as np
for n in ("maloca","hands","people"):
    f=f"/root/work/wideopen/assets/{n}.blend"
    if not os.path.exists(f): print("no",f); continue
    bpy.ops.wm.open_mainfile(filepath=f)
    kinds={}
    for o in bpy.data.objects:
        if o.type!="MESH": continue
        k=o.name.rstrip("0123456789_."); kinds.setdefault(k,[]).append(o)
    for k,v in kinds.items():
        o=v[0]; print(n,k,len(v),"verts",len(o.data.vertices),"users",o.data.users,"mats",[m.name for m in o.data.materials if m],"attr",[a.name+":"+a.data_type for a in o.data.attributes if not a.name.startswith(".") and a.name not in("position","sharp_face","material_index","sharp_edge")],"mod",[m.type for m in o.modifiers],"anim",bool(o.animation_data and o.animation_data.action))
