"""Builds everything of the air without rendering (processor only, no queue): blender -b --factory-startup -t 4 -P air/check.py"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, api, stand
t0=time.time(); look.empty(); S=stand.build(3.6); cam=look.camera(); h=api.load(); t1=time.time()
api.infect([o for o in bpy.data.objects if o.name.startswith("stand") and o.type=="MESH"]); api.breathe(S["mats"]+S["posts"]+[S["floor"]],700,760); api.animate(h,700,760); t2=time.time()
s=bpy.context.scene; d=bpy.context.evaluated_depsgraph_get()
for f in (705,810,1440):
    api.set_time(h,f/60) if f!=705 else None; s.frame_set(f); d=bpy.context.evaluated_depsgraph_get()
    for k in [k for k in ("thin","jewels","petals","riders") if k in h]:
        e=h[k].evaluated_get(d); m=e.data; n=sum(1 for i in d.object_instances if i.is_instance and i.parent and i.parent.original==h[k]); import numpy as np; v=np.empty(len(m.vertices)*3,np.float32) if hasattr(m,"vertices") else np.zeros(3); v=v if len(v) else np.zeros(3); hasattr(m,"vertices") and len(m.vertices) and m.vertices.foreach_get("co",v); v=v.reshape(-1,3); print(f,k,"points",len(v),"instances",n,"box",v.min(0).round(2),v.max(0).round(2),"nan",int(np.isnan(v).sum()))
bad=[(t.name,l.from_node.name) for t in list(bpy.data.node_groups)+[m.node_tree for m in bpy.data.materials if m.node_tree] for l in t.links if not l.is_valid]; print("broken links",bad[:6]); print(f"CHECK load {t1-t0:.1f} s, rest {t2-t1:.1f} s, all {time.time()-t0:.1f} s")
