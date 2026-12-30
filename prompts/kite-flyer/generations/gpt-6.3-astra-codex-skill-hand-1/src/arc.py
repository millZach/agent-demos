import os,sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from collections import Counter
file=os.path.abspath(sys.argv[-1])
if file.endswith('.glb'):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.scene.render.fps=24
 bpy.ops.import_scene.gltf(filepath=file)
else:bpy.ops.wm.open_mainfile(filepath=file)
sc=bpy.context.scene
arm=next(o for o in sc.objects if o.type=='ARMATURE')
a=next(a for a in bpy.data.actions if 'Hands' in a.name)
arm.animation_data_create();arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
obj=next(o for o in sc.objects if o.type=='MESH' and (o.name.startswith('08 ') or o.name.startswith('Kite')))
me=obj.data
idx=next(i for i,m in enumerate(me.materials) if m.name.startswith('Palm'))
def weld_key(i):return tuple(round(v,6)for v in me.vertices[i].co)
verts={};faces=[]
for t in me.loop_triangles:
 if t.material_index==idx:faces.append(tuple(verts.setdefault(weld_key(i),i) for i in t.vertices))
keys=sorted(verts.values());remap={v:i for i,v in enumerate(keys)}
faces=[tuple(remap[i]for i in f)for f in faces]
fs=[set(f)for f in faces]
names=[obj.vertex_groups[max(me.vertices[keys[f[0]]].groups,key=lambda g:g.weight).group].name for f in faces]
print('hand mesh',len(verts),len(faces),'triangles')
def trial(i):
 frame=a.frame_range[0]+i
 sc.frame_set(int(frame),subframe=frame-int(frame))
 ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.data
 v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel());V=v[keys].tolist()
 tree=BVHTree.FromPolygons(V,faces,all_triangles=True)
 pairs=Counter(tuple(sorted([names[i],names[j]])) for i,j in tree.overlap(tree) if i<j and not fs[i]&fs[j])
 return pairs
from mathutils import Quaternion
p=arm.pose.bones
def record(i):
 sc.frame_set(i)
 return {b.name:b.rotation_quaternion.copy()for b in p if b.name[-3:-2].isdigit()}
fist,point=record(19),record(37)
def setarc(amp,m,seq=(.04,.23,.53,.8,.96)):
 for t in [19,31,32,33,34,35,36,37,49]:
  alpha=0. if t<=31 else 1. if t>=37 else seq[t-32]
  for k in fist:
   if k.startswith("Thumb"):
    val=fist[k].slerp(point[k],alpha)
    val=Quaternion().slerp(val,1-amp*({32:.7,33:1,34:.76,35:.37,36:.11}.get(t,0)))
   elif k.startswith("Index"):val=fist[k].slerp(point[k],alpha)
   elif k.startswith("Middle2"):
    val=Quaternion().slerp(fist[k] if t<=31 else point[k],m)
    if t>31 and t<37:continue
   else:continue
   p[k].rotation_quaternion=val;p[k].keyframe_insert("rotation_quaternion",frame=t)
def test(amp,m):
 setarc(amp,m)
 counts=Counter()
 for f in [19,37]+[31+i*.25 for i in range(25)]:
  w=trial(f-1)
  for (a1,b1),v in w.items():
   counts[a1+'.'+b1]+=v
 print(amp,m,counts,flush=True)
for m in [1,.985,.978,.97,.965,.96,.95,.94]:
 test(.33,m)
for amp in (.1,.15,.2,.25,.28,.30,.35,.4,.45,.5,.55):
 test(amp,.975)
