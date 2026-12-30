from mathutils.bvhtree import BVHTree
from collections import Counter
def geo(name):
 ob=bpy.data.objects[name]
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
 vv=[v.co.copy()/sc for v in ev.vertices]
 ff=[tuple(p.vertices) for p in ev.loop_triangles]
 tree=BVHTree.FromPolygons(vv,ff,all_triangles=True)
 return vv,ff,tree
def label(ob,i):
 v=ob.data.vertices[i]
 group=ob.vertex_groups[max(v.groups,key=lambda a:a.weight).group].name
 return group
def report1(F):
 scene.frame_set(F)
 p=rig.pose.bones
 def bd(name):
  obj=p[name]
  return obj.tail/sc
 boots,bf,bt=geo('Storm boots')
 pants,pf,pt=geo('Canvas cargos')
 hands,hf,ht=geo('Bare hands and forearms')
 gear,gf,gt=geo('Belt and field kit')
 def contact(f,t,hf,ht,other=None):
  d=Counter()
  for a,b in t.overlap(ht):
   i,j=f[a][0],hf[b][0]
   if f==hf and (a>=b or set(f[a])&set(f[b])):continue
   if other=='opposite' and ((pants[i].x>0)==(pants[j].x>0)):continue
   d[(i<len(pants)/2,j<len(pants)/2)]+=1
  return sum(d.values())
 k=p['Thigh.L'].vector
 l=p['Shin.L'].vector
 if gt.overlap(ht):print("WRIST",F,Counter(label(bpy.data.objects['Bare hands and forearms'],hf[b][0]) for a,b in gt.overlap(ht)))
 print('CHECK %02d'%F,'Knee %4.1f'%math.degrees(k.angle(l)),'ankle %5.1f %5.1f'%tuple(bd('Shin.L')[1:]),'ground %5.2f'%min(v.z for v in boots[:len(boots)//2]),'gear',contact(hf,ht,gf,gt),'arm',contact(hf,ht,hf,ht),'feet',contact(bf,bt,bf,bt),'legs',contact(pf,pt,pf,pt),'trousers vs hand',contact(hf,ht,pf,pt))
for i in range(1,26):report1(i)
