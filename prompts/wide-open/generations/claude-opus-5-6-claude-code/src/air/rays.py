"""What do the pane's rays hit in the assembled room? Processor only: blender -b --factory-startup -t 4 -P air/rays.py -- 330"""
import importlib.util, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, eyes, numpy as np
from mathutils import Vector
f=int(look.args()[0]); look.empty(); look.RANGE=(f,f); sp=importlib.util.spec_from_file_location("room","/root/work/wideopen/room/scene.py"); R=importlib.util.module_from_spec(sp); sp.loader.exec_module(R); S=R.build("rough"); R.animate(S,f,f); s=bpy.context.scene; s.frame_set(f); d=bpy.context.evaluated_depsgraph_get()
M=s.camera.matrix_world; o=M.translation.copy(); t=np.tan(np.radians(eyes.eye(f/60)["hfov"]/2)); c={}; sun=Vector(eyes and __import__("parts").get("air").sun_dir(f/60)); first=[]
def chain(p,w,n=5,far=40.0):
    out=[]; p=p.copy(); L=0
    for _ in range(n):
        ok,h,nn,i,ob,mx=s.ray_cast(d,p+w*.0006,w)
        if not ok: break
        L+=(h-p).length; p=h
        if L>far: break
        out.append((ob.name,round(L,3), ob.data.materials[i and min(ob.data.polygons[i].material_index,len(ob.data.materials)-1)].name if hasattr(ob.data,"materials") and len(ob.data.materials) else "-"))
    return out
for y in np.linspace(-.35,.35,4):
    for x in np.linspace(-.9,.9,6):
        w=(M.to_3x3()@Vector((x*t,y*t,-1))).normalized(); print("VIEW",round(x,2),round(y,2),chain(o+w*.0053,w)[:4])
hit={}
for y in (.6,1.5,2.5,3.2):
    for x in (-1.5,-.7,0,.7,1.5):
        for z in (.4,.9,1.4,1.8):
            q=[k for k in chain(Vector((x,y,z)),sun,4,30.0) if not k[0].startswith("air")]; k=q[0][0].rstrip("0123456789_.") if q else "FREE"; hit[k]=hit.get(k,0)+1
print("SUN",hit)
