import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from atlas import *
from action import *
def skinmat():
 m=mat('Ripple • Fen & marigold',(.27,.64,.29));m.use_backface_culling=True
 tree=m.node_tree;bs=tree.nodes.get('Principled BSDF');bs.location=(244,320)
 tree.nodes.get('Material Output').location=(594,320)
 def node(typ,name,loc):
  nd=tree.nodes.new(typ);nd.label=name;nd.location=loc;return nd
 def plug(src,o,dst,i):tree.links.new(src.outputs[o],dst.inputs[i])
 def image(file,loc,nc=True):
  nd=node('ShaderNodeTexImage',file,loc);im=bpy.data.images.load(base+'build/'+file+'.png')
  if nc:im.colorspace_settings.name='Non-Color'
  im.pack();nd.image=im;return nd
 color=image('Grove',(-668,504),False);plug(color,'Color',bs,'Base Color')
 normal=image('Scales',(-668,-288));norm=node('ShaderNodeNormalMap','Baked in tangent space',(-213,-231));plug(normal,'Color',norm,'Color');plug(norm,'Normal',bs,'Normal')
 orm=image('Surface',(-668,110))
 separate=node('ShaderNodeSeparateColor','AO • Roughness • Metalness',(-242,101));plug(orm,'Color',separate,'Color')
 plug(separate,'Green',bs,'Roughness');plug(separate,'Blue',bs,'Metallic')
 group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
 for socket in ('Occlusion','Thickness','Dispersion','Iridescence Factor','Iridescence Thickness Minimum'):
  plugIn=group.interface.new_socket(name=socket,in_out='INPUT',socket_type='NodeSocketFloat')
  if socket=='Iridescence Thickness Minimum':plugIn.default_value=100.
 group.nodes.new('NodeGroupInput');group.nodes.new('NodeGroupOutput')
 occ=node('ShaderNodeGroup','Occlusion',(21,-246));occ.node_tree=group
 plug(separate,'Red',occ,'Occlusion')
 return m
def model(animate=False):
 clean();low();readuv();m=skinmat()
 for c in parts.values():
  o=c.ob;o.data.materials.append(m)
 if animate:
  rig=attach();walk(rig,1.)
def test():
 model('pose' in sys.argv)
 sc=setup(clay=False,samples=18)
 views('paint')
 render('portrait',(2.1,-6.35,1.84),(0,-1.01,1.207),3.7,(941,735))
 render('chase',(-.54,6.77,4.43),(0,.45,.79),5.58,(825,778))
if __name__=='__main__':test()
