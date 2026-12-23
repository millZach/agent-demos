import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, stand
from nodes import *
look.empty(); look.setup((640,240),8); cam=look.camera()
bpy.context.scene.world=bpy.data.worlds.new("w")
def card(x,z,name,mat,skip,dom="POINT",kind="FLOAT"):
    o=stand.mesh(name,[(x-.1,-.1,z),(x+.1,-.1,z),(x+.1,.1,z),(x-.1,.1,z)],[(0,1,2,3)],mat)
    if skip is not None:
        a=o.data.attributes.new("air_skip",kind,dom); 
        for d in a.data: d.value=skip
    return o
ma,g=material("a"); finish(g,g.surface("ShaderNodeEmission",Color=(1,1,1),Strength=g.attr("air_skip","Fac")*.2))
card(-.75,-2,"pt",ma,1.0); card(-.45,-2,"face",ma,1.0,"FACE"); card(-.15,-2,"none",ma,None)
o=card(.15,-2,"obj",ma,None); o["air_skip"]=1.0
mb,g=material("b"); finish(g,g.surface("ShaderNodeEmission",Color=(1,1,1),Strength=.1)); card(.45,-2,"unread",mb,1.0)
o=card(.75,-2,"passidx",ma,.5)
v,g=material("v"); P=g.geo("Position"); hit,d,n=g.ray(P,g.geo("Incoming")*-1.0,50.0); n.sample_attribute_items.new("FLOAT","air_skip"); print([x.name for x in n.outputs],[ (i.name,[p.identifier for p in i.bl_rna.properties]) for i in n.sample_attribute_items])
finish(g,g.surface("ShaderNodeEmission",Color=g.vec(V(g,n.outputs["air_skip"],"f"),hit*.3,g.step(3,1,d)*.5),Strength=1.0))
stand.mesh("visor",[(-.05,-.05,-.005),(.05,-.05,-.005),(.05,.05,-.005),(-.05,.05,-.005)],[(0,1,2,3)],v)
look.shoot("look/air/p_skip.jpg")
