import bpy,sys,numpy as np,os
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
from collections import Counter
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('test/candidate.blend'))
sc=bpy.context.scene;arm=bpy.data.objects['Kite'];p=arm.pose.bones
a=bpy.data.actions['Hands'];arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
obj=next(o for o in sc.objects if o.name.startswith('08 '))
labels=[obj.vertex_groups[max(v.groups,key=lambda k:k.weight).group].name.split('.')[0] for v in obj.data.vertices]
faces=[list(t.vertices) for t in obj.data.loop_triangles if t.material_index==1 and obj.data.vertices[t.vertices[0]].co.x>0]
fs=[set(i)for i in faces]
names=[Counter([labels[j] for j in t]).most_common(1)[0][0]for t in faces]
def pose(q,changes):
 for k,v in q.items():p[k+'.L'].rotation_quaternion=Quaternion().slerp(v,changes.get(k,1.0))
 bpy.context.view_layer.update()
 e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
 mesh=e.data;V=[v.co.copy() for v in mesh.vertices]
 tree=BVHTree.FromPolygons(V,faces,all_triangles=True)
 pairs=[tuple(sorted([names[i],names[j]]))for i,j in tree.overlap(tree) if i<j and not fs[i]&fs[j]]
 return Counter(pairs)
for frame in [19,37]:
 sc.frame_set(frame);q={b.name[:-2]:b.rotation_quaternion.copy() for b in p if b.name.endswith('.L') and b.name[-3].isdigit()}
 arm.animation_data.action=None
 print(frame,'start',pose(q,{}))
 for k in ('1','2','3','12','123'):
  for t in (.99,.975,.96,.945,.93,.90,.88,.85,.81):
   ch={name:t for name in q if name[-1] in k and 'Thumb' not in name}
   r=pose(q,ch)
   print(frame,k,t,' '.join(''.join(n[0]+n[-1]for n in key)+'='+str(v) for key,v in sorted(r.items())))
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
