import bpy,math,os,pickle,sys,struct,json
from mathutils import Vector,Matrix,Quaternion,Euler
from math import pi,sin,cos
root='/path/to/kite/'
os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
scene.frame_start=1
scene.frame_end=25
sc=.00245
def co(v):return Vector((v[0]*sc,v[1]*sc,(752-v[2])*sc))
def direction(v):return Vector((v[0],v[1],-v[2])).normalized()
mat=bpy.data.materials.new('Sirocco  |  Painted twill, skin and leather')
mat.use_nodes=True
nt=mat.node_tree
p=nt.nodes.get('Principled BSDF')
p.inputs['Roughness'].default_value=.89
p.inputs['Specular IOR Level'].default_value=.13
tx=nt.nodes.new('ShaderNodeTexImage');tx.location=(-370,310)
tx.image=bpy.data.images.load(root+'atlas.png')
tx.image.name='Kite  |  Sunlit palette'
tx.image.pack()
nt.links.new(tx.outputs[0],p.inputs['Base Color'])
mat.use_backface_culling=True
meshes=[]
with open('mesh.dat','rb') as stream:meshdata=pickle.load(stream)
for name,(vs,ws,fs,uvs,sm) in meshdata.items():
 me=bpy.data.meshes.new(name)
 me.from_pydata([co(v) for v in vs],[],[q[::-1] for q in fs])
 me.materials.append(mat)
 uv=me.uv_layers.new(name='Illustration')
 uv.data.foreach_set('uv',[a for face in uvs for x,y in reversed(face) for a in (x/2048,1-y/2048)])
 me.polygons.foreach_set('use_smooth',sm)
 me.update()
 ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
 meshes.append(ob)
 for i,w in enumerate(ws):
  for bn,a in w.items():
   g=ob.vertex_groups.get(bn) or ob.vertex_groups.new(name=bn);g.add([i],a,'REPLACE')
if os.path.exists('rig.py') and 'noRig' not in args:exec(compile(open('rig.py').read(),'rig.py','exec'))
exec(compile(open('studio.py').read(),'studio.py','exec'))
if 'deliver' in args:exec(compile(open('deliver.py').read(),'deliver.py','exec'))
