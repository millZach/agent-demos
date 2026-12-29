import bpy,os,numpy as np,surface
from PIL import Image
def attach_uv(parts):
 surface.layout(parts)
 for p in parts:
  me=p.ob.data
  uv=me.uv_layers.new(name='Pond')
  uv.data.foreach_set('uv',np.ascontiguousarray(surface.pack_uv(p).flatten(),dtype=np.float32))
  me.update()
def material(parts,ao=False):
 m=bpy.data.materials.new('Mallow  /  tidepool')
 m.use_nodes=True;m.use_backface_culling=True
 nd=m.node_tree.nodes;link=m.node_tree.links.new
 bs=nd.get('Principled BSDF');bs.location=(440,350)
 nd.get('Material Output').location=(750,350)
 def tex(src,name,y,data=False):
  im=bpy.data.images.load(os.path.abspath('work/'+src+'.png'))
  im.name='Mallow_'+name
  if data:im.colorspace_settings.name='Non-Color'
  im.pack()
  t=nd.new('ShaderNodeTexImage');t.location=(-480,y);t.label=name;t.image=im
  return t
 base=tex('Base','Albedo',445)
 orm=tex('ORM' if ao else 'ORM_raw','ORM',120,True)
 nm=tex('Normal','Normal',-198,True)
 sep=nd.new('ShaderNodeSeparateColor');sep.location=(-98,120)
 bump=nd.new('ShaderNodeNormalMap');bump.location=(-98,-225)
 link(base.outputs[0],bs.inputs['Base Color'])
 link(nm.outputs[0],bump.inputs[1]);link(bump.outputs[0],bs.inputs['Normal'])
 link(orm.outputs[0],sep.inputs[0])
 link(sep.outputs[1],bs.inputs['Roughness']);link(sep.outputs[2],bs.inputs['Metallic'])
 if ao:
  group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
  group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
  node=nd.new('ShaderNodeGroup');node.node_tree=group;node.location=(173,90)
  link(sep.outputs[0],node.inputs[0])
 nd.active=base
 for p in parts:p.ob.data.materials[0]=m
 return m
def combine(parts,asset,name):
 bpy.ops.object.select_all(action='DESELECT')
 for p in parts:p.ob.select_set(True)
 bpy.context.view_layer.objects.active=parts[0].ob
 bpy.ops.object.join()
 ob=parts[0].ob;ob.name=name;ob.data.name=name
 return ob
def bake_ambient(parts,asset,sc):
 floor=bpy.data.objects.get('Shadow stage');floor.hide_render=True
 m=bpy.data.materials.new('Occlusion capture');m.use_nodes=True
 nodes=m.node_tree.nodes;links=m.node_tree.links
 ao=nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.24
 ao.samples=16
 em=nodes.new('ShaderNodeEmission')
 links.new(ao.outputs['Color'],em.inputs[0])
 links.new(em.outputs[0],nodes.get('Material Output').inputs[0])
 target=bpy.data.images.new('AO',2048,2048,float_buffer=False,alpha=False)
 target.colorspace_settings.name='Non-Color'
 tex=nodes.new('ShaderNodeTexImage');tex.image=target;nodes.active=tex
 for p in parts:p.ob.data.materials[0]=m
 ob=combine(parts,asset,'Mallow • relief')
 sc.cycles.samples=3
 bpy.ops.object.bake(type='EMIT',margin=7,margin_type='EXTEND',use_clear=True)
 target.filepath_raw=os.path.abspath('work/AO.png');target.file_format='PNG';target.save()
def process_ao():
 from scipy.ndimage import gaussian_filter
 raw=np.array(Image.open('work/AO.png'))[:,:,0].astype(float)
 data=np.array(Image.open('work/ORM_raw.png')).copy()
 raw=gaussian_filter(raw,1.45)
 data[:,:,0]=np.round(255*.57+.43*raw).astype(np.uint8)
 Image.fromarray(data).save('work/ORM.png')
