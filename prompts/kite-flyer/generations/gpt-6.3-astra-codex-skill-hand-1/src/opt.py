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
 for k,v in q.items():p[k+'.L'].rotation_quaternion=v@Quaternion((1.,*changes[k])).normalized()
 bpy.context.view_layer.update()
 e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
 mesh=e.data;V=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',V.ravel());V=V[:max(max(f)for f in faces)+1].tolist()
 tree=BVHTree.FromPolygons(V,faces,all_triangles=True)
 pairs=[tuple(sorted([names[i],names[j]]))for i,j in tree.overlap(tree) if i<j and not fs[i]&fs[j]]
 return Counter(pairs)
from math import exp,pi
import random
random.seed(3971)
np.random.seed(1234)
for frame in [19,37]:
 sc.frame_set(frame);q={b.name[:-2]:b.rotation_quaternion.copy() for b in p if b.name.endswith('.L') and b.name[-3].isdigit()}
 arm.animation_data.action=None
 names_b=list(q)
 t=np.zeros((15,3))
 for i,name in enumerate(names_b):
  if frame==37 and name.startswith('Index'):continue
  t[i,0]={'Thumb':[-3,-2,-3],'Index':[-3,-3,-1],'Middle':[-5.5,-4.5,-1],'Ring':[-2,-3,0],'Little':[-5,-2.7,-.9]}[name[:-1]][int(name[-1])-1]
 scale=np.array([[6.,5.,5.]if k[-1]=='1' else [4.5,1.,2.] if k[-1]=='2' else [5.,.5,2.]for k in names_b])
 def score(v):
  changes=dict(zip(names_b,v*(pi/360)))
  r=pose(q,changes)
  score=0
  for (a1,b1),n in r.items():
   score+=(15+n)*(2 if 'Hand'==a1 and b1.endswith('3') else 1)
  return (score+.78*(((v-t)/scale)**2).sum(),r)
 search=[n for n,k in enumerate(names_b) if not (k.startswith('Index') and frame==37)]
 elite_cost=1.e6
 for restart in range(5):
  v=elite.copy() if restart else t.copy()
  cost,r=score(v)
  for step in range(460):
   attempt=v.copy()
   if not r or random.random()<.33:j=random.choice(search)
   else:
    affected=[b[:-1]for pair in r for b in pair if b!='Hand']
    affected=[j for j in search if names_b[j][:-1] in affected]
    j=random.choice(affected or search)
   idx=[i for i in search if names_b[i][:-1]==names_b[j][:-1]] if random.random()<.41 else [j]
   amt=random.choice([.15,.33,.6,1.,1.4])*(1.-.45*step/460)
   attempt[idx]+=np.random.normal(0.,amt,size=(len(idx),3))*scale[idx]
   if np.max(abs(attempt))>15:continue
   new,r2=score(attempt)
   if new<cost or random.random()<exp(min(0,(cost-new)/(5.*(1.-step/460)**2+.15))):cost,v,r=new,attempt,r2
   if cost<elite_cost:elite_cost=cost;elite=v.copy();elite_r=r
  print(frame,restart,elite_cost,elite_r,flush=True)
 print('RESULT',frame,dict(zip(names_b,elite.round(4).tolist())),flush=True)
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
