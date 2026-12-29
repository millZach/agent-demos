import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from make_blend import *
import make_blend
def initialize():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;configure(sc)
 bpy.ops.import_scene.gltf(filepath=path('final/heroine.glb'))
 rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
 print('Rig',rig.name,rig.animation_data.action.name,rig.animation_data.action.frame_range)
 skins=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==rig]
 print('Imported meshes:',[(o.name,len(o.data.vertices),len(o.data.loop_triangles))for o in skins])
 # Cycles is two-sided. Reproduce the exported single-sided glTF raster state explicitly.
 for mat in bpy.data.materials:
  assert mat.use_backface_culling
  nt=mat.node_tree
  mix=nt.nodes.new('ShaderNodeMixShader');back=nt.nodes.new('ShaderNodeNewGeometry');tr=nt.nodes.new('ShaderNodeBsdfTransparent')
  sh=next(n for n in nt.nodes if n.type=='EMISSION')
  out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
  nt.links.new(back.outputs['Backfacing'],mix.inputs[0]);nt.links.new(sh.outputs[0],mix.inputs[1]);nt.links.new(tr.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs[0])
 print([(k.name,k.value)for k in bpy.data.shape_keys[0].key_blocks])
 camera(sc)
 return sc,rig,skins
def record(sc,rig,skins):
 # Sample imported mesh coordinates every frame, including the repeated endpoint.
 a={}
 for frame in range(33):
  sc.frame_set(frame)
  bpy.context.view_layer.update()
  deps=bpy.context.evaluated_depsgraph_get()
  for i,o in enumerate(skins):
   mesh=o.evaluated_get(deps).data
   v=np.empty(3*len(mesh.vertices),dtype='f')
   mesh.vertices.foreach_get('co',v)
   q=v.reshape(-1,3)@reflect/S+[0,0,866]
   a.setdefault(o.name,[]).append(q.astype('f'))
 rig.data.pose_position='REST';bpy.context.view_layer.update()
 for o in skins:
  m=o.data
  faces=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',faces)
  uv=np.empty(len(m.loops)*2,'f');m.uv_layers.active.data.foreach_get('uv',uv)
  loops=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('loops',loops)
  U=uv.reshape(-1,2)[loops].reshape(-1,3,2);U[:,:,1]=1-U[:,:,1]
  a[o.name+'-uv']=U[:,::-1].copy();a[o.name+'-idx']=faces.reshape(-1,3)[:,::-1].copy()
  a[o.name+'-rest']=np.array([v.co[:]for v in m.vertices])@reflect/S+[0,0,866]
  print(o.name,'Endpoint max error',abs(a[o.name][0]-a[o.name][-1]).max())
 np.savez(path('tests/sample.npz'),**a)
 rig.data.pose_position='POSE'
def proof():
 sc,rig,skins=initialize()
 if 'motion' in args:record(sc,rig,skins)
 if 'rest' in args:
  rig.data.pose_position='REST';sc.frame_set(0)
  for n,a in [('front',0),('port',90),('starboard',-90),('rear',180),('three',38)]:
   render(sc,n,a,0,(0,0,449),904,444,904)
  render(sc,'beauty',0,0,(0,0,104),172,758,756)
  render(sc,'detail',42,-8,(0,0,134),204,700,814)
  render(sc,'top',0,90,(0,0,425),454,780,420)
  rig.data.pose_position='POSE'
 if 'game' in args:
  sc.frame_set(7)
  render(sc,'game',164,12,(0,0,449),1460,1180,824,True)
  sc.frame_set(16);render(sc,'hero',-29,1,(0,0,449),1000,670,1040,True)
 if 'expressions' in args:
  rig.data.pose_position='REST'
  for n,ds in [('blinktest',{'Blink.R':1,'Blink.L':1,'MouthOpen':.89}),('look',{'LookRight':1,'LookUp':.7,'MouthOpen':.35})]:
   for k in bpy.data.shape_keys[0].key_blocks:
    if k.name!='Basis':k.value=ds.get(k.name,0)
   render(sc,n,0,0,(0,0,110),129,620,530)
  for k in bpy.data.shape_keys[0].key_blocks:
   if k.name!='Basis':k.value=0
  rig.data.pose_position='POSE'
 if 'stress' in args:
  rig.animation_data_clear()
  make_blend.bones,an,examples=pickle.load(open(path('motion.bin'),'rb'))
  for n,a in [('reach',-8),('turn',57),('turnback',-62),('crouch',64),('run',-36)]:
   poses(rig,examples[n])
   bpy.context.view_layer.update()
   render(sc,'test_'+n,a,0,(0,0,395),1012,500,870)
if __name__=='__main__':proof()
