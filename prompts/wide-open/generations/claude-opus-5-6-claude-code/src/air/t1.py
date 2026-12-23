import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, eyes, stand
from nodes import *
look.empty(); S=stand.build(3.6); look.setup((960,540),32); cam=look.camera()
look.aim(cam,eyes.eye(3.35)); look.shoot("look/air/stand_a.jpg")
# what does the raycast node see? wall behind, a card in front with all sorts of visibility
m,g=material("test"); P=g.geo("Position"); hit,d,n=g.ray(P-g.geo("Incoming")*.001, g.geo("Incoming")*-1.0, 50.0)
finish(g,g.add(g.surface("ShaderNodeBsdfTransparent"),g.surface("ShaderNodeEmission",Color=(1,1,1),Strength=g.step(0.0,1.2,d,"LINEAR")*2.0)))
from mathutils import Matrix, Vector
M=cam.matrix_world.copy(); bpy.context.view_layer.update(); M=cam.matrix_world.copy()
v=stand.mesh("visor",[(-.05,-.05,-.005),(.05,-.05,-.005),(.05,.05,-.005),(-.05,.05,-.005)],[(0,1,2,3)],m); v.matrix_world=M
red,g=material("card"); finish(g,g.surface("ShaderNodeBsdfDiffuse",Color=(.8,.1,.1)))
for i,k in enumerate(("none","visible_camera","visible_diffuse","visible_glossy","visible_transmission","visible_shadow","visible_volume_scatter")):
    x=-.45+i*.15; o=stand.mesh("card"+k,[(x-.05,-.05,-.8),(x+.05,-.05,-.8),(x+.05,.05,-.8),(x-.05,.05,-.8)],[(0,1,2,3)],red); o.matrix_world=M
    if k!="none": setattr(o,k,False)
look.shoot("look/air/stand_b.jpg")
