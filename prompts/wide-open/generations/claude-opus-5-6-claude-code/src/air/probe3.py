import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, stand
from nodes import *
look.empty(); look.setup((640,240),8); cam=look.camera(); bpy.context.scene.world=bpy.data.worlds.new("w")
ma,g=material("a"); finish(g,g.surface("ShaderNodeEmission",Color=(1,1,1),Strength=(g.attr("sf","Fac")+g.attr("sv","Fac")+g.attr("sc","Fac"))*.05))
q=lambda x,z,s=.1:[(x-s,-s,z),(x+s,-s,z),(x+s,s,z),(x-s,s,z)]
def card(x,kind,name,dom="POINT"):
    o=stand.mesh(name+str(x),q(x,-2),[(0,1,2,3)],ma); a=o.data.attributes.new(name,kind,dom)
    for d in a.data:
        if kind=="FLOAT": d.value=1.0
        elif kind=="FLOAT_VECTOR": d.vector=(1,1,1)
        else: d.color=(1,1,1,1)
card(-.75,"FLOAT","sf"); card(-.45,"FLOAT_VECTOR","sv"); card(-.15,"FLOAT_COLOR","sc"); card(.15,"BYTE_COLOR","sc","CORNER"); card(.45,"FLOAT_VECTOR","sv","CORNER")
v,g=material("v"); P=g.geo("Position"); tot=None
hit,d,n=g.ray(P,g.geo("Incoming")*-1.0,50.0)
for kind,name in (("FLOAT","sf"),("VECTOR","sv"),("RGBA","sc")): n.sample_attribute_items.new(kind,name)
print([(x.name,x.type) for x in n.outputs],[i.data_type for i in n.sample_attribute_items])
r=V(g,n.outputs["sf"],"f")+g.length(V(g,n.outputs["sv"],"v"))+g.length(V(g,n.outputs["sc"],"v"))
finish(g,g.surface("ShaderNodeEmission",Color=g.vec(r,hit*.15,V(g,n.outputs["Self Hit"],"f")),Strength=1.0))
o=stand.mesh("visor",[(-.05,-.05,-.005),(.05,-.05,-.005),(.05,.05,-.005),(-.05,.05,-.005)]+q(.75,-2),[(0,1,2,3),(4,5,6,7)],v); o.data.materials.append(ma); o.data.polygons[1].material_index=1
# a thread (curves) made by geometry nodes in the same object: does it count as self?
t=bpy.data.node_groups.new("mk","GeometryNodeTree"); t.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry"); t.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry"); N=t.nodes
i=N.new("NodeGroupInput"); out=N.new("NodeGroupOutput"); l=N.new("GeometryNodeCurvePrimitiveLine"); l.inputs[0].default_value=(-.9,-.3,-2); l.inputs[1].default_value=(.9,-.3,-2); r_=N.new("GeometryNodeSetCurveRadius"); r_.inputs["Radius"].default_value=.03; sm=N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value=ma; j=N.new("GeometryNodeJoinGeometry")
rs=N.new("GeometryNodeResampleCurve"); t.links.new(l.outputs[0],rs.inputs[0]); t.links.new(rs.outputs[0],r_.inputs[0]); t.links.new(r_.outputs[0],sm.inputs[0]); t.links.new(sm.outputs[0],j.inputs[0]); t.links.new(i.outputs[0],j.inputs[0]); t.links.new(j.outputs[0],out.inputs[0])
o.modifiers.new("mk","NODES").node_group=t
look.shoot("look/air/p_kinds.jpg")
