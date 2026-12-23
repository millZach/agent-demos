import sys
import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/work/wideopen/assets/hands.blend")
for n in ("hands_L_skin","hands_R_skin"):
    o=bpy.data.objects[n]; m=o.data; k=len(m.vertices); v=np.empty(k*3); m.attributes["rest"].data.foreach_get("vector",v); v=v.reshape(-1,3); print(n,"rest box",v.min(0).round(3),v.max(0).round(3)); g={x.index:x.name for x in o.vertex_groups}; c={}
    for i in range(0,k,37):
        for q in m.vertices[i].groups:
            if q.weight>.7: c.setdefault(g[q.group],[]).append(v[i])
    for a in sorted(c): print("  ",a,np.mean(c[a],0).round(3))
