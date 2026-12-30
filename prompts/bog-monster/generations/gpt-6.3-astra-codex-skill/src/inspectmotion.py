import re,bpy,os,sys,numpy as np
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=os.path.abspath('final/bog.glb'))
arm=next(o for o in scene.objects if o.type=='ARMATURE');ob=next(o for o in scene.objects if o.type=='MESH')
m=ob.data;m.calc_loop_triangles()
def points():
 deps=bpy.context.evaluated_depsgraph_get()
 e=ob.evaluated_get(deps);data=e.data
 a=np.empty((len(data.vertices),3),'f');data.vertices.foreach_get('co',a.ravel())
 return a
def unvec(a):return tuple(np.round((a/[.0045,.0045,-.0045]+[0,662,674])).astype(int).tolist())
def pose(rest):
 arm.data.pose_position='REST' if rest else 'POSE';bpy.context.view_layer.update()
pose(True);r=points()
faces=np.array([t.vertices[:] for t in m.loop_triangles])
names=[g.name for g in ob.vertex_groups]
bone=[names[max(v.groups,key=lambda g:g.weight).group] for v in m.vertices]
def body(n):
 a=n.split('.')[0]
 for k,ns in [('Arm','UpperArm Forearm Shoulder'),('Hand','Palm Index Long Thumb Outer'),('Leg','Thigh Shin Hock Foot Toe'),('Head','Lid Eye Skull Mandible Tongue Neck'),('Tail','Tail'),('Moss','Moss')]:
  if a in ns.split():return k+('.'+n[-1] if n[-1] in 'LR' else '')
 return 'Core'
labels=[body(q) for q in bone]
from collections import Counter,defaultdict
parent=list(range(len(r)))
def root(i):
 while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
 return i
_,weld=np.unique(np.round(r,5),axis=0,return_inverse=True)
fw=weld.reshape(-1)[faces]
for a,b,c in fw.tolist():
 pa,pb,pc=root(a),root(b),root(c)
 parent[pb]=pa;parent[pc]=pa
isles=np.array([root(i) for i in fw[:,0]]);skin=Counter(isles).most_common(1)[0][0]
isbody=isles==skin
names=[Counter([bone[q] for q in t]).most_common(1)[0][0] for t in faces]
group=np.array([body(q) for q in names]);limbs=sorted(set(group))
fmid=r[faces].mean(1)
def crossings(p,rest=False):
 q=defaultdict(list)
 trees={};polys={}
 for g in limbs:
  if g.startswith('Moss') and 'moss' not in args:continue
  low=(group==g)
  if 'body' in args:low&=isbody
  f=polys[g]=np.where(low)[0]
  if not len(f):continue
  trees[g]=BVHTree.FromPolygons(p.tolist(),faces[f].tolist(),all_triangles=True)
 for gi,g in enumerate(trees):
  for gj,h in enumerate(trees):
   if gj<gi or (g==h and not g.startswith('Hand')):continue
   if g[:3]==h[:3] and g==h and g!='Hand.L':continue
   if not set([g.split('.')[0],h.split('.')[0]])&{'Hand','Leg','Arm','Moss'}:continue
   pairs=trees[g].overlap(trees[h])
   if not pairs:continue
   idx=np.array(pairs)
   a,b=polys[g][idx[:,0]],polys[h][idx[:,1]]
   far=np.linalg.norm(fmid[a]-fmid[b],axis=1)>.114
   if g==h:far&=(a<b)
   for x,y in zip(a[far],b[far]):
    n1,n2=names[x],names[y]
    if n1.split('.')[0]==n2.split('.')[0] and n1[-1]==n2[-1]:continue
    q[(g,h,n1.split('.')[0],n2.split('.')[0])].append((x,y))
 return q
pose(False)
for tr in arm.animation_data.nla_tracks:tr.mute=True
for act in bpy.data.actions:
 if 'attack' in args and not act.name.startswith('Attack'):continue
 arm.animation_data.action=act;arm.animation_data.action_slot=act.slots[0]
 print(act.name,act.frame_range[:],flush=True)
 hits=defaultdict(dict)
 for frame in range(int(act.frame_range[1])+1):
  scene.frame_set(frame);p=points();results=crossings(p)
  for k,v in results.items():hits[k][frame]=len(v)
 for k,v in sorted(hits.items()):
  worst=max(v,key=v.get)
  print('/'.join(k),'peak',v[worst],'at',worst,'frames',list(v.keys())[:32])
