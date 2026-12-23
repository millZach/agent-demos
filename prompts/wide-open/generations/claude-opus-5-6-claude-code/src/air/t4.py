import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, mathutils, look, eyes, stand, api, parts
a=look.args(); ts=[float(x) for x in a[0].split(",")]; res=tuple(int(x) for x in a[1].split("x")) if len(a)>1 else (960,540); spp=int(a[2]) if len(a)>2 else 40; tag=a[3] if len(a)>3 else "c"
look.empty(); S=stand.build(3.6); look.setup(res,spp); cam=look.camera(); h=api.load(); river=parts.get("river")
if max(ts)>=6.9: api.infect([o for o in bpy.data.objects if o.name.startswith("stand") and o.type=="MESH" and "river" not in o.name and "jungle" not in o.name])
crop=[float(x) for x in a[4].split(",")] if len(a)>4 else None
if crop:
    r=bpy.context.scene.render; r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_min_y,r.border_max_x,r.border_max_y=crop
for t in ts:
    look.aim(cam,eyes.eye(t)); api.set_time(h,t); river.light(None,int(t*60),int(t*60)); bpy.context.scene.frame_set(int(t*60))
    look.shoot(f"look/air/{tag}{t:05.2f}.jpg")
