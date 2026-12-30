import sys,os,bpy,math,numpy as np
from mathutils import Vector
from math import sin,cos,pi
os.chdir('/path/to/kite')
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
if 'blend' in args:
 bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/kite.blend'));scene=bpy.context.scene
else:
 bpy.ops.import_scene.gltf(filepath=os.path.abspath('work/test.glb' if 'stress' in args else 'final/kite.glb'))
scene=bpy.context.scene;scene.render.fps=24
arm=next(o for o in scene.objects if o.type=='ARMATURE')
meshes=[o for o in scene.objects if o.type=="MESH" and not any(c.name=="glTF_not_exported" for c in o.users_collection)]
print('SUMMARY',len(meshes),len(arm.data.bones),sum(len(o.data.loop_triangles) for o in meshes),[(a.name,tuple(a.frame_range),a.use_fake_user) for a in bpy.data.actions])
print('IMAGE',[(i.name,i.size[:],len(i.packed_files)) for i in bpy.data.images])
print('ACTION',arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None,scene.frame_start,scene.frame_end)
for t in arm.animation_data.nla_tracks:t.mute=True
if 'blend' not in args:
 # In Cycles use the backfacing socket to implement the GLB's single-sided materials.
 for m in bpy.data.materials:
  if not m.node_tree:continue
  nt=m.node_tree;print('NODES',m.name,[n.type for n in nt.nodes],m.use_backface_culling)
  t=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
  em=nt.nodes.new('ShaderNodeEmission');geo=nt.nodes.new('ShaderNodeNewGeometry');mix=nt.nodes.new('ShaderNodeMixShader');tr=nt.nodes.new('ShaderNodeBsdfTransparent')
  out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.new(t.outputs[0],em.inputs[0]);nt.links.new(geo.outputs['Backfacing'],mix.inputs[0]);nt.links.new(em.outputs[0],mix.inputs[1]);nt.links.new(tr.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],out.inputs[0])
scene.view_settings.view_transform='Standard'
scene.render.engine='CYCLES'
scene.cycles.samples=5;scene.cycles.use_denoising=False;scene.cycles.max_bounces=0;scene.cycles.transparent_max_bounces=32
world=bpy.data.worlds.new('Paper');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.716,.716,.716,1)
cam=bpy.data.objects.new('Exam',bpy.data.cameras.new('Exam'));scene.collection.objects.link(cam);scene.camera=cam
def pose(n,f=1):
 arm.data.pose_position='REST' if n=='Rest' else 'POSE'
 if n!='Rest':
  a=next(a for a in bpy.data.actions if n in a.name);arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
  scene.frame_set(int(a.frame_range[0])+f-1)
 bpy.context.view_layer.update()
def shot(n,yaw=0,c=(0,0,380),sz=(500,790),zoom=1.55,el=0,persp=None):
 a=math.radians(yaw);b=math.radians(el)
 target=Vector((c[0]*.00246,c[1]*.00246,(750.4-c[2])*.00246))
 cam.location=target+Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*(persp or 4)
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='PERSP' if persp else 'ORTHO';cam.data.ortho_scale=max(sz)*.00246
 if persp:cam.data.lens=persp*36/(max(sz)*.00246)
 scene.render.resolution_percentage=100;scene.render.resolution_x=int(sz[0]*zoom);scene.render.resolution_y=int(sz[1]*zoom)
 scene.render.filepath=os.path.abspath('work/'+n+'.png')
 bpy.ops.render.render(write_still=True)
if 'blend' in args:
 pose('Walk',7);shot('sourceWalk')
 pose('Hands',1);shot('sourceHands')
elif 'stress' in args:
 for f in range(1,8):
  pose('Range tests',f)
  if f==6:shot('tests6',0,(0,0,72),(120,120),5)
  else:shot('tests'+str(f),42 if f in (2,4,7) else 0,(0,0,340),(500,890),1)
else:
 pose('Hands',1)
 for y in (0,90,180,-90,37):shot('b'+str(y),y)
 shot('bFace',0,(0,0,94),(177,167),4.48)
 shot('bProfile',90,(0,0,74),(122,126),5)
 shot('bGear',-23,(0,0,325),(268,120),3,9)
 shot('bBoot',47,(0,-20,687),(329,166),2.5,12)
 shot('bTop',0,(0,0,162),(430,310),1.85,80)
 for f in [1,19,37,55]:
  pose('Hands',f)
  for s,l in [(1,'L'),(-1,'R')]:
   for y in [0,180]:shot('b'+l+str(f)+'_'+str(y),y,(s*179,-23,335),(119,148),2.72)
 pose('Walk',7);shot('glbWalk');shot('bGame',191,(0,0,344),(580,884),1.26,16,3.1)
 pose('Walk',1);shot('bStride',-67,(0,0,368),(500,790),1.5,3)
print('DONE')
