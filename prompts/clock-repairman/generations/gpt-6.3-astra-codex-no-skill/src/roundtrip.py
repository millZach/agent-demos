import bpy,os,mathutils,math,sys,json,numpy as np
from math import radians,sin,cos
from mathutils import Vector as V
os.chdir('/path/to/build')
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/clock.blend'))
src=bpy.context.scene
S=.0025
def W(p):return V((p[0]*S,p[1]*S,(742-p[2])*S))
def field(frame):
 bpy.context.scene.frame_set(frame)
 dg=bpy.context.evaluated_depsgraph_get()
 results=[]
 for ob in bpy.context.scene.objects:
  if ob.type=='MESH' and any(mod.type=='ARMATURE' for mod in ob.modifiers):
   ev=ob.evaluated_get(dg)
   arr=np.empty(len(ev.data.vertices)*3,dtype=np.float32)
   ev.data.vertices.foreach_get('co',arr)
   world=np.array(ev.matrix_world)
   results.append(arr.reshape((-1,3))@world[:3,:3].T+world[:3,3])
 return np.vstack(results)
def play(rig,act):
 rig.animation_data.action=act
 if len(act.slots):rig.animation_data.action_slot=act.slots[0]
def check(t,x):
 print(t,len(x),np.round(x.min(0),4),np.round(x.max(0),4))
def stats():
 print('ACTIONS',[(a.name,list(a.frame_range),[slot.name_display for slot in a.slots]) for a in bpy.data.actions])
 print('TEXTURES',[(im.name,tuple(im.size),bool(im.packed_file)) for im in bpy.data.images])
 print('TRIANGLES',sum(len(ob.data.loop_triangles) for ob in bpy.context.scene.objects if ob.type=='MESH' and any(mod.type=='ARMATURE' for mod in ob.modifiers)))
 print('JOINTS',sum(len(ob.data.bones) for ob in bpy.context.scene.objects if ob.type=='ARMATURE'))
stats()
original={}
rig=bpy.data.objects['Clockmaker']
print('ACTIVE',rig.animation_data.action.name,src.frame_start,src.frame_end,src.render.fps)
frames={'Hands':list(range(1,74)),'Walk':list(range(1,26))}
for action,ts in frames.items():
 play(rig,bpy.data.actions[action])
 for t in ts:
  original[action,t]=field(t)
  if t in [1,25,41,61]:check(action+str(t),original[action,t])
for act,pairs in [('Hands',[(1,13),(21,33),(41,53),(61,73)]),('Walk',[(1,25)])]:
 for i,j in pairs:
  print('STILL',act,i,j,np.max(abs(original[act,i]-original[act,j])))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=24
scene.view_settings.view_transform='Standard'
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/clock.glb'))
stats()
rig=next(ob for ob in scene.objects if ob.type=='ARMATURE')
for tr in rig.animation_data.nla_tracks:tr.mute=True
print('FRAMES',scene.render.fps)
exec(open('review.py').read().split('if \'deliver\'')[0])
for action,ts in frames.items():
 act=next(a for a in bpy.data.actions if action in a.name)
 play(rig,act);off=round(act.frame_range[0])-1
 print('IMPORT',action,off,act.frame_range)
 worst=0.0
 for t in ts:
  x=field(t+off);ref=original[action,t]
  if t in (1,21,41,61):check(action+str(t),x)
  if t==ts[0]:
   tree=mathutils.kdtree.KDTree(len(ref))
   for idx,pt in enumerate(ref):tree.insert(pt,idx)
   tree.balance()
   ix=[tree.find(pt)[1] for pt in x]
  errs=np.linalg.norm(ref[ix]-x,axis=1)
  if errs.max()>1.e-4:
   bad=np.flatnonzero(errs>1.e-4)
   tree=mathutils.kdtree.KDTree(len(ref))
   for idx,pt in enumerate(ref):tree.insert(pt,idx)
   tree.balance()
   for row in bad:ix[row]=tree.find(x[row])[1]
   errs=np.linalg.norm(ref[ix]-x,axis=1)
  worst=max(worst,errs.max())
  if errs.max()>.0001:print('DELTA',t,errs.max(),(errs>.0001).sum())
 print('MAX ERROR metres',action,worst)
 if 'render' in args:
  if action=='Hands':
   for t in (1,21,41,61):
    shot('exportHand'+str(t),(193,-36,369),128,8,-2,512,512,False,t+off,9)
   shot('exportFront',(0,-10,377),780,0,0,680,1024,False,61+off,11)
   shot('exportHead',(0,-18,69),158,-22,3,744,740,True,61+off,13)
  if action=='Walk':
   for i,(t,az) in enumerate([(3,-26),(17,147),(21,90)]):
    shot('exportWalk'+str(i),(0,-18,380),782,az,5,620,960,False,t+off,11)
