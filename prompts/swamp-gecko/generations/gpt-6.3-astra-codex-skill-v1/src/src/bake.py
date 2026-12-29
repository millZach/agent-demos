import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from atlas import *
clean();low();readuv();gpu()
sc=bpy.context.scene;sc.cycles.samples=8;sc.cycles.use_denoising=False
sc.world=bpy.data.worlds.new('Swamp')
res=2048
def target(img):
 m=mat('Target',(.5,.5,.5))
 node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=img
 m.node_tree.nodes.active=node
 for c in parts.values():
  c.ob.data.materials.clear();c.ob.data.materials.append(m)
def newimg(name):
 img=bpy.data.images.new(name,res,res,alpha=False,float_buffer=True)
 img.colorspace_settings.name='Non-Color';target(img)
 return img
def write(img):
 data=np.empty(res*res*4,dtype='f')
 img.pixels.foreach_get(data)
 np.save(base+'build/'+img.name+'.npy',data.reshape(res,res,4)[::-1,:,:3].copy())
sc.render.bake.use_clear=False;sc.render.bake.margin=6;sc.render.bake.margin_type='EXTEND'
sc.cycles.samples=1
obmain=[o for o in bpy.context.scene.objects]
refs=[]
with bpy.data.libraries.load(base+'build/sculpt.blend',link=False) as (a,b):
 b.objects=[n for n in a.objects if n.startswith('Sculpt |')]
for o in b.objects:
 bpy.context.collection.objects.link(o);refs.append(o)
print('sculpt refs',len(refs),flush=True)
references={o.name[9:]:o for o in refs}
if not 'aoonly' in sys.argv:
 img=newimg('normals')
 for c in parts.values():
  if c.kind not in ('body','head','hood'):continue
  o=c.ob;src=references[o.name];only(o);src.select_set(True)
  ex={'body':.056,'head':.028,'hood':.024}[c.kind]
  print('normal',o.name,flush=True)
  bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT',use_selected_to_active=True,cage_extrusion=ex,max_ray_distance=ex*2.5,margin=6,margin_type='EXTEND',use_clear=False)
 write(img)
if not 'normonly' in sys.argv:
 sc.cycles.samples=20
 # Project ambient occlusion using the sculpt as a single source
 img=newimg('occlusion')
 sc.world.light_settings.distance=.37
 for o in obmain:o.hide_render=True
 for c in parts.values():
  if c.kind in ('eye','mouth','nose','gold','petals'):continue
  o=c.ob;src=references[o.name];only(o);o.hide_render=False;src.select_set(True)
  ex={'body':.055,'head':.026,'hood':.024}.get(c.kind,.02)
  print('ao',o.name,flush=True)
  bpy.ops.object.bake(type='AO',use_selected_to_active=True,cage_extrusion=ex,max_ray_distance=ex*2.5,margin=6,margin_type='EXTEND',use_clear=False)
  o.hide_render=True
 write(img)
