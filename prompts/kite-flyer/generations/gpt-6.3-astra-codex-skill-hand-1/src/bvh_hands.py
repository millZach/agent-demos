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
arm.data.pose_position='REST';print('rest',trial(0))
arm.data.pose_position='POSE'
walk=next(k for k in bpy.data.actions if 'Walk' in k.name)
arm.animation_data.action=walk;arm.animation_data.action_slot=walk.slots[0]
print('walk',sum((trial(i/2) for i in range(48)),Counter()))
arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
bad=0
for frame in [0,66]+[t+f/32 for t in (12,30,48)for f in range(193)]:
 pairs=trial(frame)
 if pairs:print('Frame',frame+1,pairs);bad+=1
print('hand overlaps',bad,'samples')
