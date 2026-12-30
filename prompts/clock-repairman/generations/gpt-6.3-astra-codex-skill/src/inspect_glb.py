# Import the deliverable in an empty file and inspect the exported data, not the generator's scene
import os,bpy,sys,math,numpy as np
from mathutils import Vector, Matrix
from math import *
os.chdir('/path/to/build')
bpy.ops.wm.read_factory_settings(use_empty=True)
C=bpy.context;D=bpy.data;sc=C.scene
sc.render.fps=24;S=1/400
def world(t):return (t[0]*S,t[1]*S,(742-t[2])*S)
args=sys.argv[sys.argv.index('--')+1:]
exec(open('make.py').read().split("args=sys.argv[sys.argv.index('--')+1:]")[1].split("load('head')")[0])
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/clock.glb'))
arm=next(o for o in sc.objects if o.type=='ARMATURE');C.view_layer.objects.active=arm
meshes=[o for o in sc.objects if o.type=='MESH']
print('IMPORT',len(meshes),len(arm.data.bones),[(a.name,list(a.frame_range)) for a in D.actions])
# Cycles ignores the viewport cull flag. Pass transparent backfaces so the unlit surfaces have glTF semantics.
for m in list(D.materials):
 if not m.use_nodes:continue
 N=m.node_tree.nodes;L=m.node_tree.links;print('GLB material',m.name,list(N.keys()),m.use_backface_culling)
 tx=next((n for n in N if n.type=='TEX_IMAGE'),None)
 if not tx:continue
 em=N.new('ShaderNodeEmission');L.new(tx.outputs[0],em.inputs[0])
 o=next(n for n in N if n.type=='OUTPUT_MATERIAL')
 tr=N.new('ShaderNodeBsdfTransparent')
 geo=N.new('ShaderNodeNewGeometry')
 mx=N.new('ShaderNodeMixShader')
 L.new(geo.outputs['Backfacing'],mx.inputs[0]);L.new(em.outputs[0],mx.inputs[1]);L.new(tr.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o.inputs[0])
def act(name):
 arm.data.pose_position='POSE'
 a=next(a for a in D.actions if name in a.name)
 ad=arm.animation_data_create()
 for tr in ad.nla_tracks:tr.mute=True
 ad.action=a;ad.action_slot=a.slots[0];sc.frame_set(0)
 return a
def cam(x,y,d,W,H,a,b,p,k,ss=5):
 camera(x,y,d,W,H,a,b,p,'out/'+k,ss)
def pose(f):
 sc.frame_set(int(f));C.view_layer.update()
if "still" in args:
 arm.data.pose_position='REST'
 for k,(x,y,d,w,h,a,b,p) in shots.items():
  if k in ('front','rside','left','back','angle','bust','side','head','face','gear','rope','boots','pouch','tool','toolrear','toolhigh','toolsid','toolside','should','top','susp','bback','mid','sneck','topgear','lhand','rhand'):cam(x,y,d,w,h,a,b,p,k,8)
 cam(0,0,80,132,142,90,0,790,'profile',9)
 cam(0,0,380,505,794,147,11,980,'game',8)
if 'hand' in args:
 a=act('Hands');start=int(a.frame_range[0])
 for fr in (1,19,37,55):
  pose(fr-1+start)
  for s,l in [(1,'L'),(-1,'R')]:
   for k,t in [('palm',0),('back',180)]:
    cam(s*184,-20,335,163,198,t,0,598,l+k+str(fr))
  cam(0,0,337,509,216,0,0,500,'pair'+str(fr))
  cam(187,-20,356,143,146,-50,8,510,'oblique'+str(fr))
if 'walk' in args:
 a=act('Walk');start=int(a.frame_range[0])
 for i in range(0,24,2):
  pose(i+start)
  for k,t,w in [('front',0,400),('side',90,425)]:
   cam(0,0,380,w,775,t,0,758,'walk'+k+str(i+1),4)
  if i in (0,4,8,12,16,20):
   cam(0,0,379,446,807,155,12,905,'rear'+str(i+1))
   cam(0,0,351,264,246,-29,2,550,'waist'+str(i+1))
   cam(0,0,348,287,266,165,7,490,'rig'+str(i+1))
if 'eval' in args:
 a=act('Walk');start=int(a.frame_range[0])
 m=meshes[0];B=arm.pose.bones
 def coords():
  g=C.evaluated_depsgraph_get();o=m.evaluated_get(g);mesh=o.to_mesh()
  p=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',p);o.to_mesh_clear()
  W=np.array(o.matrix_world)
  return (p.reshape(-1,3)@W[:3,:3].T+W[:3,3])/S
 arm.data.pose_position="REST";C.view_layer.update();R=coords()
 arm.data.pose_position="POSE"
 ix=np.where((R[:,0]>5)&(R[:,2]<4))[0]
 for i in range(25):
  pose(i+start);P=coords()
  if i==0:P0=P
  O=P[ix];t=O[np.argmin(O[:,2])]
  bp=B['Foot.L'];Q=arm.matrix_world@bp.head/S
  print('stance',i+1, 'ankle',*(round(k,2) for k in Q),'bottom',*[round(float(k),3) for k in t],'heel & toe',round(float(O[R[ix,1]>3,2].min()),2),round(float(O[R[ix,1]<-38,2].min()),2))
 print('loop',np.max(abs(P0-P)))
 a=act('Hands');start=int(a.frame_range[0])
 for f in [0,18,36,54]:
  pose(f+start);P0=coords();pose(f+start+12);P1=coords()
  print('hold',f+1,np.max(abs(P0-P1)))

