import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, eyes, stand, visor, api
from nodes import *
look.empty(); S=stand.build(3.6); look.setup((960,540),48); cam=look.camera()
o=visor.build(); bpy.context.scene.collection.objects.link(o); o.parent=cam
n=o.data.materials[0].node_tree.nodes
def st(**k):
    for a,b in k.items(): n[a.replace("_"," ")].outputs[0].default_value=float(b)
for t in (3.35,5.3,10.5,12.1):
    d=api.sun_dir(3.6); E=9
    st(time=t,sun_x=d[0],sun_y=d[1],sun_z=d[2],sun_r=E*1,sun_g=E*.62,sun_b=E*.30,amb_r=.10,amb_g=.12,amb_b=.17,haze=.05,smoke=.5)
    look.aim(cam,eyes.eye(t)); look.shoot(f"look/air/v{t:05.2f}.jpg")
o.location.x=1000; o.parent=None; look.shoot("look/air/v_none.jpg")
# which rays does the raycast node belong to
look.aim(cam,eyes.eye(3.35)); m,g=material("test"); P=g.geo("Position"); hit,d,_=g.ray(P-g.geo("Incoming")*.001, g.geo("Incoming")*-1.0, 1.2)
finish(g,g.surface("ShaderNodeEmission",Color=(1,1,1),Strength=hit)); bpy.context.view_layer.update(); M=cam.matrix_world.copy()
v=stand.mesh("visor",[(-.05,-.05,-.005),(.05,-.05,-.005),(.05,.05,-.005),(-.05,.05,-.005)],[(0,1,2,3)],m); v.matrix_world=M
ks=("camera","diffuse","glossy","transmission","shadow","volume_scatter")
for i in range(7):
    x=-.36+i*.12; q=stand.mesh(f"card{i}",[(x-.04,-.05,-.8),(x+.04,-.05,-.8),(x+.04,.05,-.8),(x-.04,.05,-.8)],[(0,1,2,3)],m); q.matrix_world=M
    for j,k in enumerate(ks): setattr(q,"visible_"+k,j==i)
look.shoot("look/air/vis_only.jpg")
